# Project map

Every file and folder, what it is for, and where its details live. Keep this current when files are added, moved or retired.

**Status:** *production* = served to players · *active* = in current use · *reference* = kept for history or reuse · *archived* = retired.

## Root

| Path | Status | Purpose | Details |
|---|---|---|---|
| `us-filtered-houston.m3u` | production | The playlist players load. Each entry is an `#EXTINF` line and a stream URL. | [README.md](../README.md) |
| `checker.py` | active | General stream checker. Probes every URL, drops dead streams and renumbers. With `--epg` options it also reports guide coverage and applies reviewed EPG mappings. | Usage in its docstring; EPG use in [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md) |
| `us-filtered-houston.m3u.dead.txt` | active | Dead-stream report from the last `checker.py` run. | — |
| `m3u8.m3u` | reference | A separate 424-entry playlist uploaded through GitHub. Not linked from the main playlist. | — |
| `README.md` | active | Public description, player URL and contribution rules. | — |
| `AGENTS.md`, `CLAUDE.md` | active | Instructions for AI agents. `CLAUDE.md` only imports `AGENTS.md`. | — |
| `USA-FEED-TRACKING.md` | active | Permanent numbering and status history of USA Network feed candidates. Numbers are never reused. | itself |

## `search/`: stream research

| Path | Status | Purpose |
|---|---|---|
| `searched-sources.md` | active | Ledger of sources already searched. Research prompts read it first, skip what is listed, and append new sources. |
| `plan.md` | active | Brief for the sports channel and feed discovery research. |
| `prompt.md` | active | Concise research prompt: points at a channel selection file (default `channels/channel01.md`), carries one editable time budget plus a hard fetch-count stop, and keeps the ledger rule and mandatory M3U output format. |
| `channels/` | active | Channel selection files (`channel01.md`, …). Each lists the networks one research run should hunt for; `channel01.md` is USA Network, `channel02.md` is the original sports line-up (ESPN, FOX Sports, NBCSN, DAZN, CBS Sports, Sky Sports, HLN, TNT Sports). Pick one per run and name it in the prompt. |
| `run.sh` | active | Runner: bundles `prompt.md` with a channel selection file (default `channel01`) and runs the search itself via the `claude` CLI (`claude -p` with `WebSearch,WebFetch,Read,Bash,Write,Edit` allowed), printing results to stdout and appending to the ledger. Falls back to a clipboard copy when `claude` is not installed. Usage: `./search/run.sh [channel0X] [minutes]` (default 15). |
| `pipeline.py` | active | Safer research workflow: `python3 search/pipeline.py run [channel] [minutes]` searches in an isolated git worktree and branch (`claude` may write only under `search/`, killed after the budget plus 5 minutes, anything changed elsewhere is reverted), dedupes the staged feeds against the playlists, probes the rest with `checker.py`, and writes `search/runs/<run>/proposed-additions.m3u` (next free `tvg-chno`) and `report.md`. `apply <worktree>` appends the additions on the branch only. Never changes the playlist on `main`. |
| `stream-progress.py` | active | Renders the `claude` stream-json event stream into one readable line per step (search, fetch, read, edit, write, run) plus failed steps and a final turn count. Used by `run.sh`; skips CLI-internal tools. Needs `python3`, which `run.sh` checks before using it. |
| `channel01-usa-network-staging.m3u` | staging | Staging M3U written by a `run.sh` search (the agent's draft output, e.g. found USA Network candidates). Not production; review before merging into `us-filtered-houston.m3u`. |
| `prompt-remote-upload.md` | reference | Variant of `prompt.md` uploaded separately through GitHub, kept when the two were merged. |
| `prompt2.md`–`prompt4.md` | reference | Earlier sports-feed search prompts. |
| `feed-review-tables.md` | reference | Results of the 29 Aug 2026 feed harvest and probing. |
| `analysis_summary.md` | reference | Summary of a sports-feed research pass. |
| `usa-feed-watchlist.md` | reference | USA Network feeds removed as unreliable, kept for retesting. See also [USA-FEED-TRACKING.md](../USA-FEED-TRACKING.md). |

## `epg/`: programme guide matching

| Path | Status | Purpose |
|---|---|---|
| `EPG-REVIEW.md` | active | **Main EPG documentation**: matching rules, validation evidence, workflow, reporting, approval, deployment, rollback and player compatibility. |
| `epg_refresh.py` | active | The one command: refresh guides, revalidate mappings, merge schedules, and write a review playlist and report. |
| `epg.py` | active | Matching core: id normalization, resolution, placeholder detection, stream-origin regions and mapping evaluation. |
| `guides.py` | active | Guide sources: configuration, download with cache, health checks and deterministic merging. |
| `report.py` | active | Builds `report.json` and `report.md`, keeping available schedules apart from playback-verified ones. |
| `epg-sources.json` | active | Guide sources in priority order (TX, PLEX1; Samsung is experimental) and limits. |
| `epg-mappings.json` | production | Reviewed mapping database, keyed by original tvg-id. |
| `epg-mapping-decisions.json` | active | Review decisions (approve, reject, defer) on proposed mappings. |
| `epg-validation.json` | active | Playback validation records (Confirmed, Likely, Inconclusive, Failed). |
| `tests/` | active | Unit and end-to-end tests. |
| `review/` | generated | Output of each refresh. Ignored by git. |
| `.epg-cache/` | generated | Downloaded guides and the refresh lock. Ignored by git. |

## Other folders

| Path | Status | Purpose |
|---|---|---|
| `docs/` | active | This map, [HISTORY.md](HISTORY.md) and [OPEN-ISSUES.md](OPEN-ISSUES.md). |
| `archive/` | archived | Old playlist backups and dead-stream reports from earlier `checker.py` runs. Local checkouts may also have an ignored `archive/epg-legacy-20261219/` holding pre-reorganization EPG output. |
