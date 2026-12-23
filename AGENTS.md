# Instructions for AI agents

Read this first, then [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md). Before finishing a task, update the files in `docs/` (see the last section).

## What this project is

A hand-curated IPTV playlist, `us-main.m3u`, centered on Houston locals, US sports and free streaming channels. The playlist is served to players straight from GitHub (`https://raw.githubusercontent.com/cman18/streaming/main/us-main.m3u`), so whatever is on `main` is live. Everything is run by hand; nothing is scheduled.

## Production files

- `us-main.m3u` is the live playlist.
- `epg/epg-mappings.json` is the reviewed tvg-id mapping database. It is the only one.

Changing either one changes what players see.

## Rules

1. Do not change production files, merge into `main`, push, or tag without the owner's explicit approval for that action. Approval for one action does not carry over to the next.
2. Other agents work in this repository, often with uncommitted changes in the main checkout. Work in a separate git worktree, commit only your own files with path-limited commits, and never stage, revert or move someone else's changes.
3. `origin/main` can move without warning: GitHub uploads and an automated discovery job (`cman18/streaming-worker`) commit there. Fetch and check before pushing. Never force-push.
4. Never remove a stream, or change its URL or order, as a side effect of EPG or documentation work.
5. A tvg-id change needs evidence: same channel, same edition and region, and guide listings for it. A wrong id is worse than none. The procedure is in [epg/EPG-REVIEW.md](epg/EPG-REVIEW.md).
6. Keep external research and network checks within the time limit the owner sets, and report partial results rather than overrunning.

## Common commands

Run them from the repository root.

```sh
python3 checker.py us-main.m3u -o /tmp/checked.m3u   # probe every stream; never write production in place without approval
python3 epg/epg_refresh.py                 # refresh guides, write a review playlist and report to epg/review/
python3 epg/epg_refresh.py --dry-run       # report only; writes nothing
python3 -m unittest discover -s epg/tests  # EPG tests
python3 -m unittest discover -s search/tests  # search agent tests (46)
```

## Keeping docs current

When you finish a task:

- Add a dated entry at the top of [docs/HISTORY.md](docs/HISTORY.md): what changed, why, and the commit ids.
- Update [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md) if you added, moved, removed or repurposed a file.
- Update [docs/OPEN-ISSUES.md](docs/OPEN-ISSUES.md): close what you finished and add what you found.

Put details in the topic document they belong to, such as `epg/EPG-REVIEW.md` or `USA-FEED-TRACKING.md`. Link to it from `docs/` instead of copying it.
