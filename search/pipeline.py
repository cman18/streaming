#!/usr/bin/env python3
"""Stream research pipeline: search, probe, dedupe, propose. Never touches production.

    python3 search/pipeline.py run [channel01] [minutes]   # default: channel01, 15
    python3 search/pipeline.py apply <worktree>            # append proposed feeds on the run branch

`run` does everything in an isolated git worktree on a new branch `search/<channel>-<stamp>`:
  1. the claude CLI searches the web; it may only write under search/ (tool rules, then a
     post-run guard that reverts anything else), and is killed when the budget plus a grace
     period is spent;
  2. staged feeds are deduped against the playlists and probed with checker.py;
  3. live, new feeds get the next free tvg-chno and are written to
     search/runs/<run>/proposed-additions.m3u with a report;
  4. everything under search/ is committed on the branch. The playlist is not changed.

`apply` appends proposed-additions.m3u to the playlist inside that worktree and commits it on
the branch. Merging and pushing stay manual and need the owner's approval.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYLIST = "us-filtered-houston.m3u"
OTHER_PLAYLISTS = ("m3u8.m3u",)
GRACE_MINUTES = 5
PROBE_TIMEOUT = 900
TOOLS = "WebSearch,WebFetch,Read,Write(search/**),Edit(search/**)"  # no Bash: it would bypass the path limit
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
        sys.exit(f"probe exceeded {PROBE_TIMEOUT}s; nothing proposed")
    if not alive.exists():
        sys.exit("checker.py wrote no output; nothing proposed")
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
    live, dead_report = (set(), "")
    if fresh:
        print(f"probing {len(fresh)} new feeds...")
        live, dead_report = probe(fresh, tmp)
    proposed_src = [(e, u) for e, u in fresh if u in live]
    dead = [(e, u) for e, u in fresh if u not in live]

    start = max(chno(e) for e, _ in entries((wt / PLAYLIST).read_text())) + 1
    proposed = [(CHNO.sub(lambda m: f'{m.group(1)}="{start + i}"', e), u)
                for i, (e, u) in enumerate(proposed_src)]

    out = wt / rundir
    out.mkdir(parents=True)
    (out / "proposed-additions.m3u").write_text(render(proposed))
    (out / "dead.txt").write_text(dead_report or "\n".join(f"{name(e)}\t{u}" for e, u in dead) + "\n")
    lines = [f"# Search run {channel} {stamp}", "",
             f"- Search: {status}", f"- Branch: `{branch}`",
             f"- Staged by agent: {len(staged)}; already in a playlist or repeated: {len(duplicate)}; "
             f"probed: {len(fresh)}; **live and new: {len(proposed)}**; dead: {len(dead)}"]
    if not staged:
        lines.append(f"- No staging file at `{staging}`; nothing to propose.")
    if reverted:
        lines.append("- **Reverted changes outside `search/`:** " + ", ".join(f"`{p}`" for p in reverted))
    lines += ["", f"## Proposed additions (tvg-chno {start}+, not yet in `{PLAYLIST}`)", ""]
    lines += [f"- {chno(e)} · {name(e)} · `{tvgid(e)}`" for e, _ in proposed] or ["_none_"]
    lines += ["", "## Dead", ""] + ([f"- {name(e)}" for e, _ in dead] or ["_none_"])
    lines += ["", "## Before promoting", "",
              "- tvg-ids are the agent's, unverified: run `python3 epg/epg_refresh.py` and follow `epg/EPG-REVIEW.md`.",
              "- Record new USA Network feeds in `USA-FEED-TRACKING.md`; numbers are never reused.",
              f"- `python3 search/pipeline.py apply {wt}` appends the additions on this branch only."]
    (out / "report.md").write_text("\n".join(lines) + "\n")

    git("add", "search", cwd=wt)
    git("commit", "-q", "-m", f"Search run {channel} {stamp}: {len(proposed)} proposed feeds",
        cwd=wt)
    print("\n".join(lines))
    print(f"\nreview: {wt / rundir / 'report.md'}")


def cmd_apply(a):
    wt = Path(a.worktree).resolve()
    runs = sorted((wt / "search/runs").glob("*/proposed-additions.m3u"))
    if not runs:
        sys.exit("no proposed-additions.m3u in that worktree")
    add = entries(runs[-1].read_text())
    play = wt / PLAYLIST
    text = play.read_text()
    have = {u for _, u in entries(text)}
    add = [(e, u) for e, u in add if u not in have]
    if not add:
        sys.exit("nothing to add")
    play.write_text(text.rstrip("\n") + "\n" + render(add))
    test = wt / "epg/tests/test_playlist.py"
    total = len(entries(play.read_text()))
    test.write_text(re.sub(r"(len\(self\.entries\), )\d+\)", rf"\g<1>{total})", test.read_text()))
    git("add", PLAYLIST, "epg/tests/test_playlist.py", cwd=wt)
    git("commit", "-q", "-m", f"Add {len(add)} reviewed search feeds to the playlist", cwd=wt)
    print(f"appended {len(add)} feeds on the run branch ({total} entries). Not merged or pushed.\n"
          f"Run `python3 -m unittest discover -s epg/tests` in {wt}, update docs/HISTORY.md and "
          f"the entry counts in the docs, then ask the owner to approve the merge.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("channel", nargs="?", default="channel01")
    r.add_argument("minutes", nargs="?", type=int, default=15)
    r.set_defaults(fn=cmd_run)
    p = sub.add_parser("apply")
    p.add_argument("worktree")
    p.set_defaults(fn=cmd_apply)
    a = ap.parse_args()
    if a.cmd == "run" and a.minutes < 1:
        ap.error("minutes must be positive")
    a.fn(a)


if __name__ == "__main__":
    main()
