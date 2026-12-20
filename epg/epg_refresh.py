#!/usr/bin/env python3
"""Refresh guides, validate mappings, merge schedules, write a review playlist.

    python3 epg/epg_refresh.py                  # refresh + write epg/review/
    python3 epg/epg_refresh.py --dry-run        # no network, no writes
    python3 epg/epg_refresh.py --experimental   # include experimental sources

Writes the merged guide beside the playlist (us-main.m3u -> us-main.xml.gz) and, into --out-dir
(default epg/review/): review.m3u, epg-mappings.json (the mapping file to deploy with review.m3u), report.json,
report.md (human-readable coverage report) and, from the second run on,
report.previous.json (the run report.md compares against). The production playlist and epg-mappings.json are read, never
written. Every playlist entry is kept: EPG problems can change a tvg-id only
through an approved mapping and can never remove a stream. Stream checking
stays in checker.py at the repository root (run it on epg/review/review.m3u when needed).

Exit status: 0 all selected guides healthy, 1 degraded (some guide unusable),
2 no usable guide (the review playlist is still written, ids unchanged),
3 another refresh holds the lock (nothing done). --dry-run takes no lock.
"""
import argparse
import fcntl
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent      # epg/: code, configuration and mapping data
ROOT = HERE.parent                          # repository root: playlists and checker.py
sys.path.insert(1, str(ROOT))

import checker
import epg
import guides
import report

origin_region = epg.origin_region   # kept for callers of the old name


def acquire_lock(cache):
    """Exclusive non-blocking lock in the cache directory, or None if another run holds it.

    The lock is released when the returned file object is closed or the process exits,
    so a crashed run never leaves a stale lock behind.
    """
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    fh = open(cache / ".refresh.lock", "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        fh.close()
        return None
    return fh


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def review_playlist(header, entries, approved, urls, back=None, held=()):
    """Every entry, approved mappings applied, x-tvg-url naming the usable guides.

    `back` traces already-mapped ids to their original id, so a mapping that no
    longer revalidates is reverted to the original id instead of lingering.
    Entries whose original id is in `held` keep their current id unchanged.
    """
    back = back or {}
    if urls:
        tag = f'x-tvg-url="{",".join(urls)}"'
        header = re.sub(r'x-tvg-url="[^"]*"', tag, header) if "x-tvg-url=" in header else f"{header} {tag}"
    lines = [header]
    for h, url in entries:
        tid = checker.get_tvg_id(h)
        orig = back.get((tid, checker.name_of(h)), tid)
        new = tid if orig in held else approved.get(orig, orig)
        lines += [*(checker.set_tvg_id(h, new) if tid and new != tid else h), url]
    return "\n".join(lines) + "\n"


def promote(stored, decisions, rows):
    """The mapping file to deploy, under the same rules the review playlist used.

    Kept: stored mappings, including suspended ones (suspension is recomputed
    every run and lifts on Confirmed playback). Dropped: stored mappings whose
    playback Failed, and any the review rejected. Added: reviewed approvals
    that revalidated this run.
    """
    rejected = set(decisions.get("reject", {}))
    out = {t: m for t, m in stored.items()
           if t not in rejected and rows.get(t, {}).get("validation") != "Failed"}
    for t, d in decisions.get("approve", {}).items():
        if t not in out and rows.get(t, {}).get("approved"):
            out[t] = dict(target=d["target"], names=sorted(d["names"]), aliases=sorted(d["aliases"]))
    return dict(sorted(out.items()))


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
    ap.add_argument("playlist", nargs="?", default=str(ROOT / "us-main.m3u"))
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
                 (ROOT / "us-main.m3u").resolve()}
    guide_out = Path(a.playlist).with_suffix(".xml.gz")   # us-main.m3u -> us-main.xml.gz, beside the playlist
    targets = {out / n for n in ("review.m3u", "epg-mappings.json", "report.json",
                                 "report.md", "report.previous.json")} | {guide_out}
    if any(t.resolve() in protected for t in targets):
        ap.error("outputs would overwrite the playlist or stored mappings")
    lock = None if a.dry_run else acquire_lock(a.cache)
    if not a.dry_run and lock is None:
        print("another EPG refresh is running; nothing done", file=sys.stderr)
        return 3

    header, entries = checker.parse(a.playlist)
    stored = json.loads((HERE / "epg-mappings.json").read_text())
    dpath = HERE / "epg-mapping-decisions.json"
    decisions = json.loads(dpath.read_text()) if dpath.exists() else {}
    # Reviewed approvals join the stored mappings for the review playlist only;
    # a stored mapping always wins. Both go through the same revalidation.
    pending = {t: d for t, d in decisions.get("approve", {}).items() if t not in stored}
    mappings = {**pending, **stored}
    back = epg.originals([(checker.get_tvg_id(h), checker.name_of(h)) for h, _ in entries
                          if checker.get_tvg_id(h)], mappings)
    channels, missing, origins, info = {}, [], {}, {}
    for h, url in entries:
        tid = checker.get_tvg_id(h)
        tid = back.get((tid, checker.name_of(h)), tid)
        if not tid:
            missing.append(checker.name_of(h))
            continue
        channels.setdefault(tid, set()).add(checker.name_of(h))
        group = re.search(r'group-title="([^"]*)"', " ".join(h))
        rec = info.setdefault(tid, dict(url=url, group=group[1] if group else "?", entries=0))
        rec["entries"] += 1
        if origin_region(url):
            origins[tid] = origin_region(url)
    decided = set(stored) | set(decisions.get("approve", {})) | set(decisions.get("reject", {})) | set(decisions.get("defer", {}))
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
        rows = epg.evaluate(channels, usable, mappings, missing, [], validations, origins)
    else:
        rows = {t: dict(method="unmatched", candidates=[], listed=False, placeholder=False, source=None,
                        names=sorted(n), validation="Unverified", evidence={}) for t, n in channels.items()}
        print("no usable guide: review playlist keeps every tvg-id unchanged", file=sys.stderr)
    for tid, r in rows.items():
        if tid in stored:
            r["mapping_source"] = "stored"
        elif tid in pending:
            r["mapping_source"] = "pending"
    # A guide outage is not evidence against a mapping: when a selected guide is
    # unusable, a mapping whose only problem is a missing target or listings is
    # held as it is instead of being reverted.
    if len(usable) < len(results):
        defined = set().union(*(g.names for g in usable.values())) if usable else set()
        for t, r in rows.items():
            if r.get("rejected") and t in mappings and mappings[t]["target"] not in defined:
                r["held"] = "target's guide unavailable; mapping left as it was"
    held = {t for t, r in rows.items() if r.get("held")}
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
                if len(usable) == len(results)     # no proposals from incomplete evidence
                and r.get("target") and t not in decided and r["method"] in ("normalized", "display")
                and r["listed"] and not r["placeholder"] and r["validation"] != "Failed"
                and (not r.get("origin_region") or r["validation"] == "Confirmed")}
    previous = None
    if (out / "report.json").exists():
        try:
            previous = json.loads((out / "report.json").read_text())
        except ValueError:
            previous = None
    rep = report.build(results, rows, info, decisions, proposed, previous)
    summary = summarize(rows, len(channels))
    print(f"ids {summary['ids']}; available {rep['availability']['available']} "
          f"(placeholder {rep['availability']['placeholder']}); verified (Confirmed) {rep['verification']['Confirmed']}; "
          f"mappings: stored {len(rep['mappings']['stored_approved'])}, pending {len(rep['mappings']['pending_approved'])}, "
          f"suspended {len(rep['mappings']['suspended'])}, revalidation rejections {len(rep['mappings']['revalidation_rejected'])}, "
          f"held {len(rep['mappings']['held'])}; "
          f"new proposals {len(proposed)}")

    if a.dry_run:
        print("dry run: nothing written")
        return exit_code

    out.mkdir(parents=True, exist_ok=True)
    urls = [r["url"] for r in results if r["guide"] is not None]
    write_atomic(out / "review.m3u", review_playlist(header, entries, approved, urls, back, held))
    paths = [(r["name"], r["path"]) for r in results if r["guide"] is not None]
    n_ch, n_pr = guides.merge(paths, wanted, guide_out) if paths else (0, 0)
    # The mapping file to deploy alongside review.m3u. Without a usable guide
    # nothing could be revalidated, so the stored file is carried over as is.
    promoted = promote(stored, decisions, rows) if usable else dict(sorted(stored.items()))
    write_atomic(out / "epg-mappings.json", json.dumps(promoted, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    generated = now.isoformat(timespec="seconds")
    doc = dict(day=day, generated=generated,
               sources=[{k: v for k, v in r.items() if k != "guide"} for r in results],
               summary=summary, report=rep, merged=dict(channels=n_ch, programmes=n_pr),
               proposed_mappings=proposed, origins=origins, channels=rows)
    if previous:
        write_atomic(out / "report.previous.json", json.dumps(previous, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    write_atomic(out / "report.json", json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    write_atomic(out / "report.md", report.markdown(rep, day, generated))
    print(f"wrote {out}/review.m3u ({len(entries)} entries), {guide_out} ({n_ch} channels, {n_pr} programmes), "
          f"epg-mappings.json ({len(promoted)}: +{len(set(promoted) - set(stored))} -{len(set(stored) - set(promoted))}), "
          f"report.json, report.md")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
