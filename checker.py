#!/usr/bin/env python3
"""Validate entries in an M3U/M3U8 channel list and drop dead streams.

Usage:
    python3 checker.py input.m3u   (cleans input in place, backup input.m3u.bak)
    python3 checker.py input.m3u [-o cleaned.m3u] [-d dead.txt]
                          [-w 20] [-t 20] [-r 2] [--shallow]
                          [--renumber START] [--keep-numbers]
                          [--epg EPG.xml[.gz]] [--epg-only] [--apply-epg-map]
                          [--epg-map-out MAP.json]

Checks per URL (stdlib only, no installs):
  1. GET playlist -> HTTP 200 and body starts with #EXTM3U
  2. If master playlist -> follow first variant to media playlist
  3. (default) GET first media segment -> must return bytes (real video data)
     --shallow skips step 3 (playlist-only check, faster, less accurate)

Repeat --epg for fallback guides. Only revalidated repository mappings can
be applied. Use --epg-only for read-only diagnostics, or add --apply-epg-map
and -o to generate a separate review copy without probing streams.
"""
import argparse
import sys
from pathlib import Path

EPG_DIR = Path(__file__).resolve().parent / "epg"   # EPG matching code and mapping data
sys.path.insert(0, str(EPG_DIR))
import epg
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
import json
import re
import shutil
import ssl
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

UA = "Mozilla/5.0 (compatible; m3u8-check/1.0)"
CTX = ssl.create_default_context()
CTX.check_hostname = False          # many IPTV hosts have bad certs
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, timeout, max_bytes=None):
    """GET url, following redirects. Returns (body, effective_url).

    The effective URL matters: services like Pluto redirect
    `jmp2.uk/plu-*.m3u8` to a host whose manifest holds *relative* variant
    URIs. Joining those against the original short URL rebuilds a >3000-char
    path and the origin answers `414 URI Too Long`, so relative URIs must be
    resolved against the post-redirect URL instead.
    """
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}")
        return (r.read(max_bytes) if max_bytes else r.read()), r.geturl()


def is_mpegts(data):
    """True when *data* is a raw (possibly gzip-wrapped) MPEG-TS segment.

    A few IPTV hosts answer playlist URLs directly with 188-byte TS packets.
    Decoding those bytes as text yields mojibake and a false "not an m3u8"
    verdict, so callers classify them instead. The gzip probe mirrors
    epg/epg.py; the two-packet check tolerates the truncated read cap.
    """
    if data[:2] == b"\x1f\x8b":
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError):
            return False
    return data[:1] == b"\x47" and data[188:189] == b"\x47"


def first_uri(text, base):
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return urljoin(base, line)
    return None


def check(url, timeout, shallow, retries=1):
    """Return (ok, reason). Retries transient failures before declaring dead.

    Several IPTV hosts answer one worker with 404/400/timeout and another
    worker with 200 on the same URL, so a single attempt produces churn
    between runs. Retrying with backoff (`retries` extra attempts) makes the
    alive/dead split stable; the last failure reason is reported when it stays
    down.
    """
    why = ""
    for attempt in range(retries + 1):
        ok, why = _check_once(url, timeout, shallow)
        if ok:
            return True, why
        if attempt < retries:
            time.sleep(1.5 * (attempt + 1))
    return False, why


def _check_once(url, timeout, shallow):
    """Single-attempt check. Return (ok, reason)."""
    try:
        text, base = fetch(url, timeout, 1_000_000)
        if is_mpegts(text):
            return True, "MPEG-TS segment (direct TS endpoint, not a playlist)"
        text = text.decode("utf-8", "replace")
        if not text.lstrip().startswith("#EXTM3U"):
            return False, "not an m3u8 (no #EXTM3U)"

        # master playlist -> descend to a media playlist (max 3 levels)
        for _ in range(3):
            if "#EXT-X-STREAM-INF" not in text:
                break
            base = first_uri(text, base)
            if not base:
                return False, "master playlist has no variants"
            text, base = fetch(base, timeout, 1_000_000)
            if is_mpegts(text):
                return True, "MPEG-TS media (direct TS endpoint, not a playlist)"
            text = text.decode("utf-8", "replace")
            if not text.lstrip().startswith("#EXTM3U"):
                return False, "variant is not an m3u8"

        seg = first_uri(text, base)
        if not seg:
            return False, "no segments listed"
        if shallow:
            return True, "playlist ok"

        data, _ = fetch(seg, timeout, 4096)
        if not data:
            return False, "segment empty"
        return True, "segment ok"
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"[:120]


def parse(path):
    """Yield entries as (header_lines, url). Keeps #EXTINF/#EXTVLCOPT etc."""
    entries, pending = [], []
    header = "#EXTM3U"
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            if not line.strip():
                continue
            if line.startswith("#EXTM3U"):
                header = line
                continue
            if line.startswith("#"):
                pending.append(line)
            elif re.match(r"^\w+://", line.strip()):
                entries.append((pending, line.strip()))
                pending = []
    return header, entries


def split_extinf(line):
    """Split '#EXTINF:...attrs,Name' at the first comma outside quotes."""
    q = False
    for i, c in enumerate(line):
        if c == '"':
            q = not q
        elif c == "," and not q:
            return line[:i], line[i:]
    return line, ""


def get_chno(header_lines):
    for h in header_lines:
        if h.startswith("#EXTINF"):
            m = re.search(r'tvg-chno="(\d+)"', h) or re.search(r'channel-number="(\d+)"', h)
            if m:
                return int(m.group(1))
    return None


def set_chno(header_lines, n):
    """Set tvg-chno and channel-number on the #EXTINF line (replace or add)."""
    out = []
    for h in header_lines:
        if h.startswith("#EXTINF"):
            attrs, name = split_extinf(h)
            for key in ("tvg-chno", "channel-number"):
                if re.search(rf'\b{key}="[^"]*"', attrs):
                    attrs = re.sub(rf'\b{key}="[^"]*"', f'{key}="{n}"', attrs)
                else:
                    attrs += f' {key}="{n}"'
            h = attrs + name
        out.append(h)
    return out


def name_of(header):
    for h in header:
        if h.startswith("#EXTINF"):
            return split_extinf(h)[1][1:].strip()
    return ""


# ---------------------------------------------------------------- EPG coverage

def get_tvg_id(header_lines):
    for h in header_lines:
        if h.startswith("#EXTINF"):
            m = re.search(r'tvg-id="([^"]+)"', h)
            if m:
                return m.group(1)
    return None


def set_tvg_id(header_lines, new_id):
    """Replace tvg-id on the #EXTINF line (replace or add)."""
    out = []
    for h in header_lines:
        if h.startswith("#EXTINF"):
            attrs, name = split_extinf(h)
            if re.search(r'\btvg-id="[^"]*"', attrs):
                attrs = re.sub(r'\btvg-id="[^"]*"', f'tvg-id="{new_id}"', attrs)
            else:
                attrs += f' tvg-id="{new_id}"'
            h = attrs + name
        out.append(h)
    return out


def report_epg(paths, entries, map_out, apply_map, day):
    mappings = json.loads((EPG_DIR / "epg-mappings.json").read_text())
    # Same rules as epg_refresh.py: trace already-mapped ids to their original.
    back = epg.originals([(get_tvg_id(h), name_of(h)) for h, _ in entries if get_tvg_id(h)], mappings)
    channels = defaultdict(set)
    missing = []
    origins = {}
    for h, url in entries:
        tid = get_tvg_id(h)
        tid = back.get((tid, name_of(h)), tid)
        if tid:
            channels[tid].add(name_of(h))
            if epg.origin_region(url):
                origins[tid] = epg.origin_region(url)
        else:
            missing.append(name_of(h))

    vpath = EPG_DIR / "epg-validation.json"
    validations = json.loads(vpath.read_text())["channels"] if vpath.exists() else {}
    guides = {path: epg.read(path, day) for path in paths}
    for path, g in guides.items():
        print(f"{path}: {len(g.names)} channels, {g.total} programmes, "
              f"{len(g.names.keys() & g.listed.keys())} with listings on {day}")
    no_id = []
    rows = epg.evaluate(channels, guides, mappings, missing, no_id, validations, origins)
    counts = Counter(r["method"] for r in rows.values())
    total = len(rows)
    listed = sum(r["listed"] for r in rows.values())
    print(f"unique IDs: {total}, entries without ID: {len(missing)}")
    for method in "exact normalized display prefix ambiguous review unmatched".split():
        print(f"{method}: {counts[method]}")
    print("exact IDs before fallback:", len(channels.keys() & next(iter(guides.values())).names.keys()))
    print("alternative with listings:", sum(r["alternative"] for r in rows.values()))
    print("matched without listings:", sum('target' in r and not r["listed"] for r in rows.values()))
    print(f"effective coverage (programme available): {listed}/{total} ({100 * listed / (total or 1):.2f}%)")
    # Availability is not accuracy: split listed targets by playback validation.
    verified = Counter(r["validation"] for r in rows.values() if r["listed"])
    print("  playback validation of available targets:",
          ", ".join(f"{k} {verified[k]}" for k in (*epg.VALIDATION, "Unverified")))
    print(f"verified accuracy (Confirmed): {verified['Confirmed']}/{total} "
          f"({100 * verified['Confirmed'] / (total or 1):.2f}%)")
    approved = {t: r["target"] for t, r in rows.items() if r.get("approved")}
    stored_ok = sum(t in mappings for t in approved)
    print(f"revalidated mappings: stored {stored_ok}, pending {len(approved) - stored_ok}; suspended (non-US origin, unconfirmed): "
          f"{sum('suspended' in r for r in rows.values())}; revalidation rejections: "
          f"{sum(bool(r.get('rejected')) and not r.get('held') for r in rows.values())}")
    if map_out:
        report = dict(day=day, guides=paths, channels=rows, approved=approved,
                      without_id=no_id)
        Path(map_out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    if apply_map:
        for i, (h, url) in enumerate(entries):
            tid = get_tvg_id(h)
            orig = back.get((tid, name_of(h)), tid)
            new = approved.get(orig, orig)
            if tid and new != tid:      # apply, or revert a mapping that stopped revalidating
                entries[i] = set_tvg_id(h, new), url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--out", default=None,
                    help="write cleaned list here instead of overwriting the input")
    ap.add_argument("-d", "--dead", default=None, help="dead report (default: <input>.dead.txt)")
    ap.add_argument("-w", "--workers", type=int, default=20)
    ap.add_argument("-t", "--timeout", type=float, default=20)
    ap.add_argument("-r", "--retries", type=int, default=2,
                    help="retry a failing URL this many times before calling it dead (default 2)")
    ap.add_argument("--shallow", action="store_true")
    ap.add_argument("--renumber", type=int, metavar="START", default=1,
                    help="first channel number (default 1). Always renumbers survivors in list order")
    ap.add_argument("--keep-numbers", action="store_true",
                    help="do NOT renumber; leave existing channel numbers as they are")
    ap.add_argument("--epg", metavar="EPG", action="append",
                    help="XMLTV guide (path or URL, .gz ok) to measure tvg-id coverage against")
    ap.add_argument("--epg-only", action="store_true",
                    help="measure EPG coverage and exit without checking streams")
    ap.add_argument("--apply-epg-map", action="store_true",
                    help="rewrite tvg-id values in the written list to the EPG's own ids")
    ap.add_argument("--epg-map-out", metavar="MAP.json", default=None,
                    help="write detailed identity and listing evidence to this JSON file")
    ap.add_argument("--epg-day", default=datetime.now(timezone.utc).strftime("%Y%m%d"),
                    help="listing start date as printed in XMLTV (YYYYMMDD, default today UTC)")
    a = ap.parse_args()
    try:
        datetime.strptime(a.epg_day, "%Y%m%d")
        if len(a.epg_day) != 8:
            raise ValueError
    except ValueError:
        ap.error("use YYYYMMDD for --epg-day")
    if (a.epg_only or a.apply_epg_map or a.epg_map_out) and not a.epg:
        ap.error("EPG options require --epg")
    if a.apply_epg_map and (not a.out or Path(a.out).resolve() == Path(a.input).resolve()):
        ap.error("--apply-epg-map requires a separate -o file")
    if a.epg_map_out and Path(a.epg_map_out).resolve() in {Path(a.input).resolve(), (EPG_DIR / "epg-mappings.json").resolve()}:
        ap.error("report cannot overwrite input or stored mappings")

    out = a.out or a.input          # default: clean the original file in place
    dead_path = a.dead or a.input + ".dead.txt"

    file_header, entries = parse(a.input)
    if not entries:
        sys.exit("no entries found")

    if a.epg:
        report_epg(a.epg, entries, a.epg_map_out, a.apply_epg_map, a.epg_day)
        if a.epg_only:
            if a.apply_epg_map:
                with open(out, "w", encoding="utf-8") as f:
                    print(file_header, file=f)
                    for h, url in entries:
                        print(*h, url, sep="\n", file=f)
            return

    print(f"checking {len(entries)} streams...")

    results = {}
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(check, u, a.timeout, a.shallow, a.retries): i
                for i, (_, u) in enumerate(entries)}
        for n, fut in enumerate(as_completed(futs), 1):
            i = futs[fut]
            ok, why = fut.result()
            results[i] = (ok, why)
            h, u = entries[i]
            print(f"[{n}/{len(entries)}] {'OK  ' if ok else 'DEAD'} {name_of(h) or u}  ({why})")

    alive = dead = 0
    if out == a.input:              # keep a backup of the untouched original
        shutil.copyfile(a.input, a.input + ".bak")
    with open(out, "w", encoding="utf-8") as fo, open(dead_path, "w", encoding="utf-8") as fd:
        fo.write(file_header + "\n")
        survivors = [i for i in range(len(entries)) if results[i][0]]
        for i, (h, u) in enumerate(entries):
            ok, why = results[i]
            if ok:
                alive += 1
                if not a.keep_numbers:
                    h = set_chno(h, a.renumber + survivors.index(i))
                fo.write("\n".join(h + [u]) + "\n")
            else:
                dead += 1
                fd.write(f"{name_of(h)}\t{u}\t{why}\n")
    print(f"\nalive: {alive}  dead: {dead}")
    print(f"cleaned list : {out}" + (f"  (backup: {a.input}.bak)" if out == a.input else ""))
    print(f"removed list : {dead_path}")


if __name__ == "__main__":
    main()
