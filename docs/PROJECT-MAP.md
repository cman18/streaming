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
| `m3u8_check.py` | reference | Earlier version of `checker.py` under its former name, without EPG support. | [USA-FEED-TRACKING.md](../USA-FEED-TRACKING.md) (rename note) |
| `README.md` | active | Public description, player URL and contribution rules. | — |
| `AGENTS.md`, `CLAUDE.md` | active | Instructions for AI agents. `CLAUDE.md` only imports `AGENTS.md`. | — |
| `USA-FEED-TRACKING.md` | active | Permanent numbering and status history of USA Network feed candidates. Numbers are never reused. | itself |
| `usa-feed-watchlist.md` | reference | USA Network feeds removed as unreliable, kept for retesting. | itself |
| `plan.md` | reference | Brief for the sports channel and feed discovery research. | itself |
| `prompt.md` | reference | Prompt that runs the `plan.md` research. | itself |
| `prompt-remote-upload.md` | reference | Variant of `prompt.md` uploaded separately through GitHub, kept when the two were merged. | [HISTORY](HISTORY.md), 19 Dec 2026 |
| `prompt2.md`–`prompt4.md` | reference | Earlier sports-feed search prompts. | — |
| `analysis_summary.md` | reference | Summary of a sports-feed research pass. | itself |
| `feed-review-tables.md` | reference | Results of the 29 Aug 2026 feed harvest and probing. | itself |

**Pending move:** another agent is moving `analysis_summary.md`, `feed-review-tables.md`, `plan.md`, `prompt.md` and `usa-feed-watchlist.md` into `search/`, and adding `search/searched-sources.md`. Until that work is committed, these files are at the root on `main`. Update this table when it lands.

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
