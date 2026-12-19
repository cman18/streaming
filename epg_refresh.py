#!/usr/bin/env python3
"""Refresh guides, validate mappings, merge schedules, write a review playlist.

    python3 epg_refresh.py                      # refresh + write review/
    python3 epg_refresh.py --dry-run            # no network, no writes
    python3 epg_refresh.py --experimental       # include experimental sources

Writes only into --out-dir (default review/): review.m3u, guide.xml.gz and
report.json. The production playlist and epg-mappings.json are read, never
written. Every playlist entry is kept: EPG problems can change a tvg-id only
through an approved mapping and can never remove a stream. Stream checking
stays in checker.py (run it on review/review.m3u when needed).

Exit status: 0 all selected guides healthy, 1 degraded (some guide unusable),
2 no usable guide (the review playlist is still written, ids unchanged).
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import checker
import epg
import guides

HERE = Path(__file__).resolve().parent

# Stream hosts that name a non-US playout region (FAST platform edge names).
# A feed from one of these may run a different schedule from a US guide, so
# its mapping is never proposed without a Confirmed playback record.
ORIGIN = re.compile(r"samsung-?(au|nz|gb|uk|ca|de|se|in)\b|rakuten-?(gb|uk|de|fr|es|it|nl)\b"
                    r"|(?:^|[-.])(au|gb|uk|nz)(?=[-.]|\d)|emea", re.I)


def origin_region(url):
    """Non-US playout region named by a stream URL's host, or None."""
    host = url.split("/")[2] if "://" in url else url
    m = ORIGIN.search(host)
    return next((g for g in m.groups() if g), "emea").lower() if m else None


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def review_playlist(header, entries, approved, urls):
    """Every entry, approved mappings applied, x-tvg-url naming the usable guides."""
    if urls:
        tag = f'x-tvg-url="{",".join(urls)}"'
        header = re.sub(r'x-tvg-url="[^"]*"', tag, header) if "x-tvg-url=" in header else f"{header} {tag}"
    lines = [header]
    for h, url in entries:
        tid = checker.get_tvg_id(h)
        lines += [*(checker.set_tvg_id(h, approved[tid]) if tid in approved else h), url]
    return "\n".join(lines) + "\n"


def summarize(rows, total):
    listed = [r for r in rows.values() if r["listed"]]
    return dict(
        ids=total,
        methods=dict(sorted(Counter(r["method"] for r in rows.values()).items())),
        available=len(listed),
        placeholder=sum(r["placeholder"] for r in listed),
        validation=dict(Counter(r["validation"] for r in listed)),
        confirmed=sum(r["validation"] == "Confirmed" for r in listed),
        by_source=dict(Counter(r["source"] for r in listed)),
        approved=sum(bool(r.get("approved")) for r in rows.values()),
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("playlist", nargs="?", default=str(HERE / "us-filtered-houston.m3u"))
    ap.add_argument("--config", default=str(HERE / "epg-sources.json"))
    ap.add_argument("--cache", default=str(HERE / ".epg-cache"))
    ap.add_argument("--out-dir", default=str(HERE / "review"))
    ap.add_argument("--experimental", action="store_true", help="include sources marked experimental")
    ap.add_argument("--dry-run", action="store_true", help="no network and no files written")
    ap.add_argument("--offline", action="store_true", help="use cached guides only, but write outputs")
    ap.add_argument("--day", default=None, help="listing day YYYYMMDD (default today UTC)")
    a = ap.parse_args(argv)

    now = datetime.now(timezone.utc)
    day = a.day or now.strftime("%Y%m%d")
    cfg = guides.load_config(a.config)
    out = Path(a.out_dir)
    protected = {Path(a.playlist).resolve(), (HERE / "epg-mappings.json").resolve(),
                 (HERE / "us-filtered-houston.m3u").resolve()}
    targets = {out / "review.m3u", out / "guide.xml.gz", out / "report.json"}
    if any(t.resolve() in protected for t in targets):
        ap.error("outputs would overwrite the playlist or stored mappings")

    header, entries = checker.parse(a.playlist)
    channels, missing, origins = {}, [], {}
    for h, url in entries:
        tid = checker.get_tvg_id(h)
        (channels.setdefault(tid, set()).add(checker.name_of(h)) if tid else missing.append(checker.name_of(h)))
        if tid and origin_region(url):
            origins[tid] = origin_region(url)
    mappings = json.loads((HERE / "epg-mappings.json").read_text())
    vpath = HERE / "epg-validation.json"
    validations = json.loads(vpath.read_text())["channels"] if vpath.exists() else {}

    budget = guides.Budget(cfg["limits"]["total_seconds"])
    results = []
    for source in guides.selected(cfg, a.experimental):
        r = guides.refresh(source, a.cache, day, now, cfg, budget,
                           network=not (a.dry_run or a.offline))
        results.append(r)
        print(f"{r['name']:<12} {r['status']:<11} {r['action']}"
              + (f"; listings to {r['info']['last'][:16]}" if r.get("info", {}).get("last") else ""))
    usable = {r["name"]: r["guide"] for r in results if r["guide"] is not None}
    exit_code = 0 if len(usable) == len(results) else 1 if usable else 2

    if usable:
        rows = epg.evaluate(channels, usable, mappings, missing, [], validations)
    else:
        rows = {}
        print("no usable guide: review playlist keeps every tvg-id unchanged", file=sys.stderr)
    for tid, region in origins.items():
        if tid in rows:
            rows[tid]["origin_region"] = region
    approved = {t: r["target"] for t, r in rows.items() if r.get("approved")}
    # Ids the review playlist will carry, and which guide's schedule serves each.
    wanted = {}
    for tid, r in rows.items():
        cid = approved.get(tid) or (tid if r["method"] == "exact" else None)
        if cid and r["listed"] and r["source"]:
            wanted[cid] = r["source"]
    proposed = {t: dict(target=r["target"], names=r["names"], aliases=r["evidence"].get(r["target"], []),
                        method=r["method"], source=r["source"], validation=r["validation"])
                for t, r in rows.items()
                if r.get("target") and t not in mappings and r["method"] in ("normalized", "display")
                and r["listed"] and not r["placeholder"] and r["validation"] != "Failed"
                and (not r.get("origin_region") or r["validation"] == "Confirmed")}
    foreign_approved = sorted(t for t in approved if rows[t].get("origin_region"))
    # Any available schedule (exact ids included) on a non-US playout origin is
    # unproven until playback confirms it.
    foreign_listed = sorted(t for t, r in rows.items()
                            if r.get("origin_region") and r["listed"] and r["validation"] != "Confirmed")
    summary = summarize(rows, len(channels))
    print(f"ids {summary['ids']}; available {summary['available']} "
          f"(placeholder {summary['placeholder']}); confirmed {summary['confirmed']}; "
          f"approved mappings {summary['approved']}; proposed {len(proposed)}; by source {summary['by_source']}")
    if foreign_approved:
        print(f"approved mappings on non-US playout origins (revalidate): {', '.join(foreign_approved)}")
    print(f"available schedules on non-US playout origins, unconfirmed: {len(foreign_listed)}")

    if a.dry_run:
        print("dry run: nothing written")
        return exit_code
    out.mkdir(parents=True, exist_ok=True)
    urls = [r["url"] for r in results if r["guide"] is not None]
    write_atomic(out / "review.m3u", review_playlist(header, entries, approved, urls))
    paths = [(r["name"], r["path"]) for r in results if r["guide"] is not None]
    n_ch, n_pr = guides.merge(paths, wanted, out / "guide.xml.gz") if paths else (0, 0)
    report = dict(day=day, generated=now.isoformat(timespec="seconds"),
                  sources=[{k: v for k, v in r.items() if k != "guide"} for r in results],
                  summary=summary, merged=dict(channels=n_ch, programmes=n_pr),
                  proposed_mappings=proposed, foreign_origin_approved=foreign_approved,
                  foreign_origin_unconfirmed=foreign_listed,
                  origins=origins, channels=rows)
    write_atomic(out / "report.json", json.dumps(report, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"wrote {out}/review.m3u ({len(entries)} entries), guide.xml.gz ({n_ch} channels, {n_pr} programmes), report.json")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
