# Project map

Every file and folder, what it is for, and where its details live. Keep this current when files are added, moved or retired.

**Status:** *production* = served to players · *active* = in current use · *reference* = kept for history or reuse · *archived* = retired.

## Root

| Path | Status | Purpose | Details |
|---|---|---|---|
| `us-main.m3u` | production | The playlist players load. Each entry is an `#EXTINF` line and a stream URL. | [README.md](../README.md) |
| `checker.py` | active | General stream checker. Probes every URL, drops dead streams and renumbers. With `--epg` options it also reports guide coverage and applies reviewed EPG mappings. | Usage in its docstring; EPG use in [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md) |
| `us-main.xml.gz` | generated | Merged XMLTV guide for the playlist, written beside it by `epg/epg_refresh.py` (only the ids the review playlist uses, about 1.1 MB). Not committed until hosting it is approved. | [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md) |
| `us-main.m3u.dead.txt` | active | Dead-stream report from the last `checker.py` run. | — |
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
| `channels/` | active | Channel selection files (`channel01.md`, …). Each lists the networks one research run should hunt for; `channel01.md` is USA Network, `channel02.md` is the original sports line-up plus the UK/Ireland feeds one run may find (Sky Sports family, TNT Sports 1-4, Premier Sports 1/2, BBC Scotland/ALBA/One, ITV1/ITV4). Pick one per run and name it in the prompt. |
| `run.sh` | active | Entry point for a research run: with `python3` and an `NVIDIA_API` key in `.env` it execs `pipeline.py run [channel0X] [minutes]` (default `channel01`, 15); otherwise it copies the prompt bundle to the clipboard. |
| `nvllm.py` | active | stdlib client for the NVIDIA OpenAI-compatible endpoint: streaming chat-completions, tool-call fragment reassembly (truncated JSON is handed back as `_raw` text rather than lost) and a model fallback ladder. Reads the key from `.env`. |
| `nvagent.py` | active | stdlib tool-calling agent over `nvllm.py`: `search`, `fetch`, `read`, `write` and `edit` tools driven by the prompt bundle, with a fetch cap and budget timer. This is the search that runs when `claude` is absent, rate-limited or prose-only. |
| `searchback.py` | active | Web search providers for `nvagent.py`, stdlib only: DuckDuckGo HTML plus Bing/RSS backends, tried in order. |
| `tests/` | active | `python3 -m unittest discover -s search/tests` (46 tests): SSE stream reassembly, `_parse_arguments`, budget/cap/refusal paths, the fetch and tool layers, and a full end-to-end run in a temporary worktree. Test classes subclass `_Quiet`, which redirects stdout, so **every subclass `setUp` must call `super().setUp()` first**. |
| `known-dead.tsv` | active | Feeds the pipeline found dead, with the date. `pipeline.py` skips them without probing for 30 days, then tries again; a feed that comes back to life is removed. Updated on every run, on the run's branch. | — |
| `pipeline.py` | active | Research workflow (budgets over 10 minutes run as 10-minute rounds with a different starting angle each, until the time is spent, 3 rounds in a row find nothing new, or the agent fails; a round that stops before 10 web searches is sent back to keep searching while time is left; each round starts from an empty staging file; the search uses only the NVIDIA agent (`nvagent.py`), never the `claude` CLI; the fetch cap is 2 per minute, minimum 20): `python3 search/pipeline.py run [channel] [minutes]` searches in an isolated git worktree and branch (`claude` when it still has sessions, otherwise `nvagent.py`; either way only under `search/`, killed after the budget plus 5 minutes, anything changed elsewhere is reverted), dedupes staged feeds against the playlists and `known-dead.tsv`, probes the rest with `checker.py`, places the live new ones in `us-main.m3u` by guide order (USA Network `tvg-chno` 1-19, NBCSN 20-39, other sports 40-199, anything else after the last channel, numbered from 200). `pipeline.py reorder` rebuilds the whole playlist in that order, bumps the entry count pinned in `epg/tests/test_playlist.py`, and writes `search/runs/<run>/report.md`. All on the branch; the playlist in your checkout is untouched. |
| `stream-progress.py` | unused | No longer called: the search no longer runs the `claude` CLI. Renders the `claude` stream-json event stream into one readable line per step (search, fetch, read, edit, write, run) plus failed steps and a final turn count. Used by `run.sh`; skips CLI-internal tools. Needs `python3`, which `run.sh` checks before using it. |
| `channel01-usa-network-staging.m3u` | staging | Staging M3U written by a `run.sh` search (the agent's draft output, e.g. found USA Network candidates). Not production; review before merging into `us-main.m3u`. |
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
