#!/usr/bin/env python3
"""Stream research pipeline: search, probe, dedupe, add. Saves results to local main, never pushes.

    python3 search/pipeline.py run [channel01] [minutes]   # default: channel01, 15

Runs in an isolated git worktree on a new branch `search/<channel>-<stamp>`:
  1. the search runs — with the claude CLI when it is installed and still has session
     left, otherwise with `search/nvagent.py`, a stdlib tool-calling agent that talks to
     the NVIDIA endpoint; either way it may only write under search/, a post-run guard
     reverts anything else, and it is killed when the budget plus a grace period is spent;
  2. staged feeds are deduped against the playlists and probed with checker.py;
  3. feeds that are live and new are placed in us-main.m3u (in that worktree) by guide order:
     USA Network (tvg-chno 1-19), NBCSN (20-39), other sports (40-99), everything else at the end, with a report under search/runs/<run>/;
  4. the playlist, the pinned entry count in epg/tests/test_playlist.py and the report are
     committed on the branch, which is then merged into your local main and removed.
     If that merge is not possible the branch is kept. Nothing is pushed.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "search"))  # so nvagent/nvllm import when pipeline is used as a module
import nvagent
PLAYLIST = "us-main.m3u"
OTHER_PLAYLISTS = ("m3u8.m3u",)
GRACE_MINUTES = 5
DEAD_FILE = "search/known-dead.tsv"   # url, date last found dead, name
RETRY_DAYS = 30                       # a dead feed is not probed again until this many days pass
PROBE_TIMEOUT = 900
ROUND_MINUTES = 10      # a budget longer than this is split into rounds
MIN_SEARCHES = 10       # a round that stops before this many web searches is sent back to keep going
EMPTY_ROUNDS = 3        # stop after this many rounds in a row find nothing new
# Where each round starts looking. Suggestions, not limits.
ANGLES = (
    "recently updated GitHub repositories and gists (look at commit dates, not only well-known lists)",
    "forums, Reddit and community pages where people post working stream links",
    "free ad-supported streaming services and their public playlists",
    "official network, affiliate and broadcaster pages that expose a public stream",
    "non-English searches and regional playlists that carry US or Canadian feeds",
    "IPTV aggregator and channel directory sites",
)
TOOLS = "WebSearch,WebFetch,Read,Write(search/**),Edit(search/**)"  # no Bash: it would bypass the path limit
BLOCKED = "Bash"  # also block read-only shell commands, so old results cannot be dug out of git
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


def fetch_cap(minutes):
    """Web-fetch limit written into the prompt: 2 per budget minute, never below 20."""
    return max(20, 2 * minutes)


def build_prompt(wt, channel, minutes, staging, angle=None, short=None):
    prompt = (ROOT / "search/prompt.md").read_text()
    prompt = re.sub(r"\*\*BUDGET:\*\* \d+ minutes", f"**BUDGET:** {minutes} minutes", prompt)
    prompt = re.sub(r"HARD STOP: \d+ web fetches", f"HARD STOP: {fetch_cap(minutes)} web fetches", prompt)
    chfile = (ROOT / f"search/channels/{channel}.md").read_text()
    rules = (f"**RUN RULES:** Your working directory is an isolated checkout. Write the staging "
             f"playlist to `{staging}` and append to `search/searched-sources.md`. You may create "
             f"or edit files under `search/` only; any change elsewhere is reverted. Do not edit "
             f"`{PLAYLIST}`. Use the next free tvg-chno placeholders; the pipeline renumbers. "
             f"Start from an empty staging file: do not copy feeds from earlier runs, old staging "
             f"files or git history; every feed you stage must come from a web search or fetch in "
             f"this run. Make at least {MIN_SEARCHES} web searches before you finish.")
    if angle:
        rules += (f" This is one of several rounds. Start with: {angle}. You may go wherever the "
                  f"leads take you. Sources earlier rounds added to the ledger are done.")
    if short is not None:
        rules += (f" The last round stopped after only {short} web searches. Keep searching: try "
                  f"new queries and sources, and stage what you find.")
    return f"{prompt}\n\n---\n\n{chfile}\n\n---\n\n{rules}\n"


def run_search(wt, prompt, minutes):
    """Run one research round: the claude CLI when it works, otherwise the NVIDIA agent.

    The claude CLI is session limited. When the limit is hit it exits 1 after a single
    turn, and now and then it answers in prose instead of using its tools; either way the
    round makes no web searches, so `nvagent.run` runs it instead.

    Returns (status, number of web searches made).
    """
    if shutil.which("claude"):
        status, searches = run_claude(wt, prompt, minutes)
        if searches:
            return status, searches
        print("claude made no web search (%s); retrying with the NVIDIA agent" % status, flush=True)
    return nvagent.run(wt, prompt, minutes)


def run_claude(wt, prompt, minutes):
    """Run claude with live one-line-per-step progress; kill it when the time is spent.

    Returns (status, number of web searches made).
    """
    limit = (minutes + GRACE_MINUTES) * 60
    try:
        claude = subprocess.Popen(["claude", "-p", prompt, "--allowedTools", TOOLS,
                                   "--disallowedTools", BLOCKED,
                                   "--output-format", "stream-json", "--verbose"],
                                  cwd=wt, stdout=subprocess.PIPE)
    except FileNotFoundError:
        sys.exit("claude CLI not found on PATH")
    render = subprocess.Popen([sys.executable, str(ROOT / "search/stream-progress.py")],
                              stdin=subprocess.PIPE)
    killed = threading.Event()

    def kill():
        killed.set()
        claude.kill()

    timer = threading.Timer(limit, kill)
    timer.start()
    searches = 0
    try:
        for line in claude.stdout:
            searches += line.count(b'"name":"WebSearch"') + line.count(b'"name": "WebSearch"')
            try:
                render.stdin.write(line)
                render.stdin.flush()
            except BrokenPipeError:
                pass
        code = claude.wait()
    finally:
        timer.cancel()
        try:
            render.stdin.close()
        except BrokenPipeError:
            pass
        try:
            render.wait(timeout=30)
        except subprocess.TimeoutExpired:
            render.terminate()
    if killed.is_set():
        return f"killed after {minutes + GRACE_MINUTES} min (budget {minutes} + {GRACE_MINUTES} grace)", searches
    return ("finished" if code == 0 else f"failed (claude exit {code})"), searches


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


def search(wt, channel, minutes, staging, skip):
    """Run one search round, or several until the budget is spent or rounds stop finding anything.

    `skip` holds URLs already in a playlist or known dead; they do not count as new.
    Returns (status, rounds run, staged entries, reverted paths).
    """
    deadline = time.monotonic() + minutes * 60
    found, reverted, rounds, empty, status = {}, [], 0, 0, "finished"
    many, short = minutes > ROUND_MINUTES, None
    staged_file = wt / staging
    while True:
        left = int((deadline - time.monotonic()) // 60)
        if rounds and left < 5:
            status = "time budget spent"
            break
        length = max(1, min(ROUND_MINUTES, left if rounds else minutes))
        angle = ANGLES[rounds % len(ANGLES)] if many else None
        rounds += 1
        if many or short is not None:
            print(f"\n--- round {rounds} ({length} min): {angle or 'keep searching'}", flush=True)
        staged_file.unlink(missing_ok=True)
        status, searches = run_search(wt, build_prompt(wt, channel, length, staging, angle, short), length)
        reverted += [p for p in revert_outside_search(wt) if p not in reverted]
        new = 0
        for e, u in entries(staged_file.read_text()) if staged_file.exists() else []:
            new += u not in found and u not in skip
            found.setdefault(u, (e, u))
        print(f"--- round {rounds} done: {searches} web searches, {new} new", flush=True)
        if status.startswith("failed"):
            break
        # A round that gave up early is sent back while time is left; it does not count as empty.
        short = searches if searches < MIN_SEARCHES and not status.startswith("killed") else None
        if short is not None:
            continue
        if not many:
            break
        empty = 0 if new else empty + 1
        if empty >= EMPTY_ROUNDS:
            status = f"stopped early: {EMPTY_ROUNDS} rounds in a row found nothing new"
            break
    # The staging file left behind holds everything from every round.
    staged = list(found.values())
    if staged:
        staged_file.write_text("#EXTM3U\n" + render(staged))
    return status, rounds, staged, reverted


def merge_into_main(branch, wt):
    """Merge a finished run into the local main checkout and remove its branch. Never pushes."""
    if git("branch", "--show-current").strip() != "main":
        return False
    try:
        git("merge", "-q", "--no-edit", branch)
    except subprocess.CalledProcessError:
        git("merge", "--abort", check=False)
        return False
    git("worktree", "remove", "--force", str(wt), check=False)
    git("branch", "-q", "-d", branch, check=False)
    return True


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
    known = {u for p in (PLAYLIST, *OTHER_PLAYLISTS) if (wt / p).exists()
             for _, u in entries((wt / p).read_text())}
    status, rounds, staged, reverted = search(wt, channel, minutes, staging, known | set(load_dead(wt)))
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
    other = len(duplicate) + len(skipped)
    counts = f"{len(staged)} found | {len(dead)} dead | {len(added)} alive"
    if other:
        counts += f" | {other} already known (skipped)"
    alive = [f"ch {chno(e):>3}  {name(e)}" + (f"   [{n}]" if n else "") for e, n in added] or ["(none)"]
    # one line, so it can be pasted into a terminal as is
    nxt = ("python3 epg/epg_refresh.py && "
           "{ git commit -m 'Update guide' us-main.m3u us-main.xml.gz; git push; }")
    lines = [f"# Search {channel} {stamp}", "", f"**{counts}**", "", f"Rounds: {rounds}. {status}.", "", "## Alive: how they appear in the playlist", ""]
    lines += [f"- {a}" for a in alive]
    if not staged:
        lines += ["", "The search staged no feeds; nothing added."]
    if reverted:
        lines += ["", "**Reverted changes outside `search/`:** " + ", ".join(f"`{x}`" for x in reverted)]
    lines += ["", "## Next", "", "```sh", nxt, "```", "", "The agent's tvg-ids are unverified; `epg_refresh.py` reports how they match the guide."]
    (out / "report.md").write_text("\n".join(lines) + "\n")

    git("add", "search", PLAYLIST, "epg/tests/test_playlist.py", cwd=wt)
    git("commit", "-q", "-m", f"Search run {channel} {stamp}: add {len(added)} live feeds", cwd=wt)
    merged = merge_into_main(branch, wt)
    if not merged:
        nxt = f"git merge {branch} && {nxt}"
    bar = "=" * 64
    print(f"\n{bar}\nSEARCH RESULT  {channel}  ({status})\n{bar}\n{counts}\n")
    print("ALIVE, as they appear in your playlist:")
    for a_ in alive:
        print(f"  {a_}")
    if reverted:
        print(f"\n! reverted changes outside search/: {', '.join(reverted)}")
    if merged:
        print("\nSaved to your local main (not pushed).")
    print(f"\nreport: {(ROOT if merged else wt) / rundir / 'report.md'}\n{bar}")
    print("NEXT: paste the command below to rebuild the guide and publish (goes live).\n")
    print(f"###########\n\n{nxt}\n\n###########\n\n")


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
