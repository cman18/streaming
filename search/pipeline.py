#!/usr/bin/env python3
"""Stream research pipeline: search, probe, dedupe, add. Works on a branch, never in your checkout.

    python3 search/pipeline.py run [channel01] [minutes]   # default: channel01, 15

Runs in an isolated git worktree on a new branch `search/<channel>-<stamp>`:
  1. the claude CLI searches the web; it may only write under search/ (tool rules, then a
     post-run guard that reverts anything else), and is killed when the budget plus a grace
     period is spent;
  2. staged feeds are deduped against the playlists and probed with checker.py;
  3. feeds that are live and new are placed in us-main.m3u (in that worktree) by guide order:
     USA Network (tvg-chno 1-19), NBCSN (20-39), other sports (40-99), everything else at the end, with a report under search/runs/<run>/;
  4. the playlist, the pinned entry count in epg/tests/test_playlist.py and the report are
     committed on the branch. The checkout you work in is not touched.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYLIST = "us-main.m3u"
OTHER_PLAYLISTS = ("m3u8.m3u",)
GRACE_MINUTES = 5
DEAD_FILE = "search/known-dead.tsv"   # url, date last found dead, name
RETRY_DAYS = 30                       # a dead feed is not probed again until this many days pass
PROBE_TIMEOUT = 900
TOOLS = "WebSearch,WebFetch,Read,Write(search/**),Edit(search/**)"  # no Bash: it would bypass the path limit
# Guide order for new feeds: USA Network first, then NBCSN, then the rest of the sports.
# Each tier has its own tvg-chno range below the existing channels (which start at 100); a new
# feed takes the next free number in its range and is inserted in file order, so the guide shows it
# at the top. Anything else is appended after the last channel (numbered from 200).
TIERS = (
    ("USA Network", re.compile(r"\busa\b.*\bnetwork\b|\busa network\b", re.I), 1, 19),
    ("NBCSN", re.compile(r"\bnbcsn\b|\bnbc sports\b", re.I), 20, 39),
    ("Sports", re.compile(r'group-title="Sports"', re.I), 40, 199),
)
CHNO = re.compile(r'(tvg-chno|channel-number)="[^"]*"')


def git(*args, cwd=ROOT, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True).stdout


def entries(text):
    """(extinf line, url) pairs; other lines are ignored."""
    out, pending = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            pending = line
        elif line and not line.startswith("#") and pending:
            out.append((pending, line))
            pending = None
    return out


def chno(extinf):
    m = re.search(r'tvg-chno="(\d+)"', extinf)
    return int(m.group(1)) if m else 0


def tvgid(extinf):
    m = re.search(r'tvg-id="([^"]*)"', extinf)
    return m.group(1) if m else "(none)"


def name(extinf):
    return extinf.rsplit(",", 1)[-1].strip()


def tier_of(extinf):
    """The first matching tier (label, low, high) for an entry, or None. Name beats group."""
    title = name(extinf)
    for label, rx, lo, hi in TIERS:
        if rx.search(title if label != "Sports" else extinf):
            return label, lo, hi
    return None


def place(text, feeds):
    """Insert feeds into playlist text by tier; return (new text, [(extinf, note)])."""
    lines = text.rstrip("\n").split("\n")
    placed = []
    for e, u in feeds:
        used = {chno(l) for l in lines if l.startswith("#EXTINF")}
        tier = tier_of(e)
        number, note = None, ""
        if tier:
            free = [n for n in range(tier[1], tier[2] + 1) if n not in used]
            if free:
                number, note = free[0], tier[0]
            else:
                note = f"{tier[0]} range {tier[1]}-{tier[2]} is full; appended at the end"
        if number is None:
            number = max(used) + 1
        e = CHNO.sub(lambda m: f'{m.group(1)}="{number}"', e)
        at = next((i for i, l in enumerate(lines) if l.startswith("#EXTINF") and chno(l) > number), len(lines))
        lines[at:at] = [e, u]
        placed.append((e, note))
    return "\n".join(lines) + "\n", placed


def reorder_text(text):
    """Rebuild a playlist in guide order: USA Network, NBCSN, other Sports, then the rest.

    Order inside a tier is kept. Tiers are numbered from the start of their range, the rest
    from 200, all contiguous. Streams, URLs and all other lines are untouched.
    """
    lines = text.rstrip("\n").split("\n")
    first = next(i for i, l in enumerate(lines) if l.startswith("#EXTINF"))
    head, blocks = lines[:first], []
    for l in lines[first:]:
        if l.startswith("#EXTINF"):
            blocks.append([l])
        else:
            blocks[-1].append(l)
    groups = {t[0]: [] for t in TIERS}
    groups["rest"] = []
    for b in blocks:
        t = tier_of(b[0])
        groups[t[0] if t else "rest"].append(b)
    out = list(head)
    for label, lo, hi in (*((t[0], t[2], t[3]) for t in TIERS), ("rest", 200, 10**6)):
        for n, b in enumerate(groups[label], lo):
            if n > hi:
                sys.exit(f"{label} tier overflows its range {lo}-{hi}")
            out += [CHNO.sub(lambda m: f'{m.group(1)}="{n}"', b[0]), *b[1:]]
    if sorted(l for l in out if not l.startswith("#EXTINF")) != sorted(l for l in lines if not l.startswith("#EXTINF")):
        sys.exit("reorder would change non-EXTINF lines")
    return "\n".join(out) + "\n"


def cmd_reorder(a):
    play = ROOT / PLAYLIST
    before = entries(play.read_text())
    play.write_text(reorder_text(play.read_text()))
    after = entries(play.read_text())
    assert sorted(u for _, u in before) == sorted(u for _, u in after) and len(before) == len(after)
    print(f"reordered {len(after)} entries in {play}")


def load_dead(wt):
    path = wt / DEAD_FILE
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and not line.startswith("#"):
                out[parts[0]] = (parts[1], parts[2] if len(parts) > 2 else "")
    return out


def save_dead(wt, db):
    rows = sorted(db.items(), key=lambda kv: (kv[1][0], kv[0]))
    (wt / DEAD_FILE).write_text("# url<TAB>date last found dead<TAB>name. Skipped by pipeline.py until "
                                f"{RETRY_DAYS} days have passed.\n" +
                                "".join(f"{u}\t{d}\t{n}\n" for u, (d, n) in rows))


def render(pairs):
    return "".join(f"{e}\n{u}\n" for e, u in pairs)


def build_prompt(wt, channel, minutes, staging):
    prompt = (wt / "search/prompt.md").read_text()
    prompt = re.sub(r"\*\*BUDGET:\*\* \d+ minutes", f"**BUDGET:** {minutes} minutes", prompt)
    chfile = (wt / f"search/channels/{channel}.md").read_text()
    rules = (f"**RUN RULES:** Your working directory is an isolated checkout. Write the staging "
             f"playlist to `{staging}` and append to `search/searched-sources.md`. You may create "
             f"or edit files under `search/` only; any change elsewhere is reverted. Do not edit "
             f"`{PLAYLIST}`. Use the next free tvg-chno placeholders; the pipeline renumbers.")
    return f"{prompt}\n\n---\n\n{chfile}\n\n---\n\n{rules}\n"


def run_search(wt, prompt, minutes):
    """Run claude with live one-line-per-step progress; kill it when the time is spent."""
    limit = (minutes + GRACE_MINUTES) * 60
    try:
        claude = subprocess.Popen(["claude", "-p", prompt, "--allowedTools", TOOLS,
                                   "--output-format", "stream-json", "--verbose"],
                                  cwd=wt, stdout=subprocess.PIPE)
    except FileNotFoundError:
        sys.exit("claude CLI not found on PATH")
    render = subprocess.Popen([sys.executable, str(ROOT / "search/stream-progress.py")], stdin=claude.stdout)
    claude.stdout.close()
    try:
        claude.wait(timeout=limit)
        render.wait(timeout=30)
        return "finished"
    except subprocess.TimeoutExpired:
        claude.kill()
        render.terminate()
        return f"killed after {minutes + GRACE_MINUTES} min (budget {minutes} + {GRACE_MINUTES} grace)"


def revert_outside_search(wt):
    """Undo anything the search agent changed outside search/. Returns the reverted paths."""
    bad = []
    for line in git("status", "--porcelain", "-uall", cwd=wt).splitlines():
        path = line[3:].strip().strip('"')
        if not path.startswith("search/"):
            bad.append(path)
    for path in bad:
        if git("ls-files", path, cwd=wt).strip():
            git("checkout", "HEAD", "--", path, cwd=wt)
        elif (wt / path).is_file():
            (wt / path).unlink()
    return bad


def probe(candidates, tmp):
    """Run checker.py on the candidates; return the set of live URLs."""
    src, alive, dead = tmp / "candidates.m3u", tmp / "alive.m3u", tmp / "dead.txt"
    src.write_text("#EXTM3U\n" + render(candidates))
    try:
        subprocess.run([sys.executable, str(ROOT / "checker.py"), str(src), "-o", str(alive),
                        "-d", str(dead), "--keep-numbers"], cwd=ROOT, timeout=PROBE_TIMEOUT,
                       capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        sys.exit(f"probe exceeded {PROBE_TIMEOUT}s; nothing added")
    if not alive.exists():
        sys.exit("checker.py wrote no output; nothing added")
    return {u for _, u in entries(alive.read_text())}, (dead.read_text() if dead.exists() else "")


def cmd_run(a):
    channel, minutes = a.channel, a.minutes
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    branch, rundir = f"search/{channel}-{stamp}", f"search/runs/{channel}-{stamp}"
    if not (ROOT / f"search/channels/{channel}.md").exists():
        sys.exit(f"No such channel selection: {channel}")
    wt = Path(tempfile.gettempdir()) / f"streaming-{channel}-{stamp}"
    git("worktree", "add", "-q", "-b", branch, str(wt), "main")
    print(f"worktree {wt}\nbranch   {branch}\nsearching for {minutes} min (+{GRACE_MINUTES} grace)...")
    staging = f"search/staging/{channel}.m3u"
    (wt / "search/staging").mkdir(exist_ok=True)
    status = run_search(wt, build_prompt(wt, channel, minutes, staging), minutes)
    reverted = revert_outside_search(wt)

    staged_file = wt / staging
    staged = entries(staged_file.read_text()) if staged_file.exists() else []
    known = {u for p in (PLAYLIST, *OTHER_PLAYLISTS) if (wt / p).exists()
             for _, u in entries((wt / p).read_text())}
    seen, fresh, duplicate = set(), [], []
    for e, u in staged:
        (duplicate if u in known or u in seen else fresh).append((e, u))
        seen.add(u)

    tmp = Path(tempfile.mkdtemp(prefix="probe-"))
    dead_db, today = load_dead(wt), date.today()
    recent = {u for u, (d, _) in dead_db.items() if (today - date.fromisoformat(d)).days < RETRY_DAYS}
    skipped = [(e, u) for e, u in fresh if u in recent]
    fresh = [(e, u) for e, u in fresh if u not in recent]
    live, dead_report = (set(), "")
    if fresh:
        print(f"probing {len(fresh)} new feeds ({len(skipped)} skipped as known dead)...")
        live, dead_report = probe(fresh, tmp)
    live_feeds = [(e, u) for e, u in fresh if u in live]
    dead = [(e, u) for e, u in fresh if u not in live]
    for e, u in live_feeds:
        dead_db.pop(u, None)
    for e, u in dead:
        dead_db[u] = (today.isoformat(), name(e))
    save_dead(wt, dead_db)

    play = wt / PLAYLIST
    added = []
    if live_feeds:
        new_text, added = place(play.read_text(), live_feeds)
        play.write_text(new_text)
        test = wt / "epg/tests/test_playlist.py"
        total = len(entries(play.read_text()))
        test.write_text(re.sub(r"(len\(self\.entries\), )\d+\)", rf"\g<1>{total})", test.read_text()))

    out = wt / rundir
    out.mkdir(parents=True)
    (out / "dead.txt").write_text(dead_report or "\n".join(f"{name(e)}\t{u}" for e, u in dead) + "\n")
    lines = [f"# Search run {channel} {stamp}", "",
             f"- Search: {status}", f"- Branch: `{branch}`",
             f"- Staged by agent: {len(staged)}; already in a playlist or repeated: {len(duplicate)}; "
             f"skipped as known dead: {len(skipped)}; probed: {len(fresh)}; **live and added: {len(added)}**; dead: {len(dead)}"]
    if not staged:
        lines.append(f"- No staging file at `{staging}`; nothing added.")
    if reverted:
        lines.append("- **Reverted changes outside `search/`:** " + ", ".join(f"`{p}`" for p in reverted))
    lines += ["", f"## Added to `{PLAYLIST}`", ""]
    lines += [f"- {chno(e)} · {name(e)} · tvg-id `{tvgid(e)}` (unverified)" + (f" · {n}" if n else "")
              for e, n in added] or ["_none_"]
    lines += ["", "## Dead", ""] + ([f"- {name(e)}" for e, _ in dead] or ["_none_"])
    lines += ["", "## Still to do", "",
              "- tvg-ids are the agent's: check them with `python3 epg/epg_refresh.py` and `epg/EPG-REVIEW.md`.",
              "- Record new USA Network feeds in `USA-FEED-TRACKING.md`; numbers are never reused."]
    (out / "report.md").write_text("\n".join(lines) + "\n")

    git("add", "search", PLAYLIST, "epg/tests/test_playlist.py", cwd=wt)
    git("commit", "-q", "-m", f"Search run {channel} {stamp}: add {len(added)} live feeds", cwd=wt)
    bar = "=" * 60
    print(f"\n{bar}\nSEARCH SUMMARY  {channel}  ({status})\n{bar}")
    print(f"staged {len(staged)} | already known {len(duplicate)} | known dead {len(skipped)} | "
          f"probed {len(fresh)} | LIVE & ADDED {len(added)} | dead {len(dead)}")
    for e, n in added:
        print(f"  + ch {chno(e):>3}  {name(e)}  [{tvgid(e)}]")
    if not added:
        print("  (no new live feeds)")
    if reverted:
        print(f"  ! reverted changes outside search/: {', '.join(reverted)}")
    print(f"\nbranch:   {branch}\nplaylist: {play}\nreport:   {out / 'report.md'}")
    print(f"review:   git -C {wt} show --stat HEAD\n{bar}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("channel", nargs="?", default="channel01")
    r.add_argument("minutes", nargs="?", type=int, default=15)
    r.set_defaults(fn=cmd_run)
    ro = sub.add_parser("reorder", help="rebuild the playlist in guide order (one-off, renumbers channels)")
    ro.set_defaults(fn=cmd_reorder)
    a = ap.parse_args()
    if a.cmd == "run" and a.minutes < 1:
        ap.error("minutes must be positive")
    a.fn(a)


if __name__ == "__main__":
    main()
