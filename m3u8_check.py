#!/usr/bin/env python3
"""Validate entries in an M3U/M3U8 channel list and drop dead streams.

Usage:
    python3 m3u8_check.py input.m3u   (cleans input in place, backup input.m3u.bak)
    python3 m3u8_check.py input.m3u [-o cleaned.m3u] [-d dead.txt]
                          [-w 20] [-t 10] [--shallow]
                          [--renumber START] [--keep-numbers]

Checks per URL (stdlib only, no installs):
  1. GET playlist -> HTTP 200 and body starts with #EXTM3U
  2. If master playlist -> follow first variant to media playlist
  3. (default) GET first media segment -> must return bytes (real video data)
     --shallow skips step 3 (playlist-only check, faster, less accurate)
"""
import argparse
import re
import shutil
import ssl
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

UA = "Mozilla/5.0 (compatible; m3u8-check/1.0)"
CTX = ssl.create_default_context()
CTX.check_hostname = False          # many IPTV hosts have bad certs
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, timeout, max_bytes=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}")
        return r.read(max_bytes) if max_bytes else r.read()


def first_uri(text, base):
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return urljoin(base, line)
    return None


def check(url, timeout, shallow):
    """Return (ok, reason)."""
    try:
        text = fetch(url, timeout, 1_000_000).decode("utf-8", "replace")
        if not text.lstrip().startswith("#EXTM3U"):
            return False, "not an m3u8 (no #EXTM3U)"

        base = url
        # master playlist -> descend to a media playlist (max 3 levels)
        for _ in range(3):
            if "#EXT-X-STREAM-INF" not in text:
                break
            base = first_uri(text, base)
            if not base:
                return False, "master playlist has no variants"
            text = fetch(base, timeout, 1_000_000).decode("utf-8", "replace")
            if not text.lstrip().startswith("#EXTM3U"):
                return False, "variant is not an m3u8"

        seg = first_uri(text, base)
        if not seg:
            return False, "no segments listed"
        if shallow:
            return True, "playlist ok"

        data = fetch(seg, timeout, 4096)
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
            return h.rsplit(",", 1)[-1]
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--out", default=None,
                    help="write cleaned list here instead of overwriting the input")
    ap.add_argument("-d", "--dead", default=None, help="dead report (default: <input>.dead.txt)")
    ap.add_argument("-w", "--workers", type=int, default=20)
    ap.add_argument("-t", "--timeout", type=float, default=10)
    ap.add_argument("--shallow", action="store_true")
    ap.add_argument("--renumber", type=int, metavar="START", default=1,
                    help="first channel number (default 1). Always renumbers survivors in list order")
    ap.add_argument("--keep-numbers", action="store_true",
                    help="do NOT renumber; leave existing channel numbers as they are")
    a = ap.parse_args()

    out = a.out or a.input          # default: clean the original file in place
    dead_path = a.dead or a.input + ".dead.txt"

    file_header, entries = parse(a.input)
    if not entries:
        sys.exit("no entries found")
    print(f"checking {len(entries)} streams...")

    results = {}
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(check, u, a.timeout, a.shallow): i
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
