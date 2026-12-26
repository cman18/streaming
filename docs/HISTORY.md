# Project history

Newest first. One entry per piece of work: what changed, why, and the commit ids. Details belong in the linked topic documents.

## 2026-12-26: Guide id for USA Network channels 1 and 6

Owner-approved: `USANetwork.us@East` (no listings) changed to
`USA.Network.HD.us2` (TX guide, East; Pacific has its own id). Streams and order
unchanged. Commit: "Fix USA Network guide id".

## 2026-12-26: AGENTS.md reformatted

At the owner's request: grouped rules (numbers unchanged), a production files
table, "Working rules" moved up beside them, and the outdated search test count
removed. Not committed.

## 2026-12-23: Search no longer uses claude

At the owner's request, search rounds run only with the NVIDIA agent
(`search/nvagent.py`). `search/pipeline.py` no longer calls the `claude` CLI
(removed `run_claude` and its tool settings), `search/run.sh` needs only `python3`
and an `NVIDIA_API` key, and the `RunSearchTests` now check that no subprocess is
started. `search/stream-progress.py` is no longer used. The trigger was a
`channel02` run on 2026-12-23 where `claude` exited 1 before making any search.

`BudgetTests.test_deadline_stops_the_run_before_the_budget_is_spent` fails in a
checkout without `.env` (no `NVIDIA_API` key); it failed the same way before this
change.

## 2026-12-23: A second search agent — stdlib `nvagent` — and its first live run

`claude` is session limited: it now exits 1 after a single turn, and sometimes
answers in prose instead of using its tools, so a round made no web searches.
`search/nvllm.py` (streaming client for the NVIDIA OpenAI-compatible endpoint),
`search/searchback.py` (DuckDuckGo/Bing/RSS providers, stdlib only) and
`search/nvagent.py` (tool-calling agent: search, fetch, read, write, edit)
implement the same research round with no dependencies beyond the standard
library. `run_search()` in `search/pipeline.py` tries `claude` first and falls
back to `nvagent.run` when it is missing, out of sessions or makes no search;
`search/run.sh` treats an `NVIDIA_API` key in `.env` as sufficient to run.
`search/tests/` covers the stream reassembly, argument parsing, budgets and
caps, and one end-to-end run in a temporary worktree — 46 tests.

The key is read from `.env`, so `.gitignore` now ignores it.

Live run 2026-12-23 (`run.sh channel02 8`, commit `6cf98ae`): 30 turns, 11 web
searches, 11 feeds staged, 7 dead, 4 alive and added to `us-main.m3u` —
Premier Sports 1/2 (ch 141/142) and ITV1 London/ITV4 (ch 600/601). Tool
calling, the fetch cap and the merge all worked end to end.

## 2026-12-23: Two more NBC local news streams relabelled

Channels 598 and 599, added by a search run, are NBC local news streams
(`nbculocallive`), not the broadcast stations. Renamed them to "NBC 7 San Diego
News" and "NBC 6 Miami News" and cleared their tvg-ids (`KNSDDT1.us@SD`,
`WTVJ-DT1.us@SD`), which point at the stations' broadcast guides. URLs, numbers
and order are unchanged.

## 2026-12-23: Search runs keep searching

A 30-minute run on 2026-12-23 made no web searches: the agent read the previous
staging file out of git, copied its 22 old feeds back, and stopped after 14
turns. Changes to `search/pipeline.py`:

- `claude` runs with the shell blocked (`--disallowedTools Bash`), and the prompt
  says to start from an empty staging file and stage only feeds found in this run.
- Budgets over 10 minutes run as 10-minute rounds (was 30), each with a new
  starting angle.
- The pipeline counts web searches per round. A round that stops before 10 is
  sent back with a "keep searching" note while time is left, and does not count
  toward the 3-empty-rounds stop.

Tested with a stub `claude` and a simulated clock; no real search run.

## 2026-12-20: NBC local news streams relabelled

Channels 135-137 are NBC local news streams (Xumo), not the full broadcast
stations. Renamed them to "NBC Bay Area News", "NBC 5 Chicago News" and
"NBC DFW News", moved them from Sports to News, and cleared their tvg-ids
(`NBC.us@KNTV`, `NBC.us@WMAQTV`, `NBC.us@KXASTV`), which point at the broadcast
stations' guides. URLs, channel numbers and order are unchanged.

## 2026-12-20: Search runs save to local main by themselves

At the owner's request, `search/pipeline.py` now merges a finished run into the
local `main` and removes its branch and worktree. It never pushes. If the merge
is not possible (not on `main`, or uncommitted changes to a file the run
changes), the branch is kept and the summary says how to merge. The prompt and
channel list are now read from the checkout, so uncommitted edits are used.
The next-step commands print without numbering or comments, ready to paste.

## 2026-12-20: Named repositories in the search prompt

`search/prompt.md` now lists repositories to check first (Free-TV/IPTV and
iptv-org/iptv), limited to free-to-air, free ad-supported and official
broadcaster streams.
It also names other code hosts to search (GitLab, Codeberg, Bitbucket,
SourceForge, Gitee, GitFlic).

## 2026-12-19 · Long searches run in rounds; looser source rules

- An overnight `channel01 240` run on the mac-mini ended after 18 turns with nothing new: a run was one `claude` session, which stops when the agent thinks it is done. `search/pipeline.py` now splits budgets over 30 minutes into rounds with different starting angles, until the time is spent, 3 rounds in a row find nothing new, or `claude` fails. Results from all rounds are probed together at the end.
- `search/prompt.md`: ledger entries expire after 7 days and cover a page, not a whole site; suggested places to look without restricting to them; at least 15 searches before reporting nothing.
- Fixed the report line that said "No staging file" when the staging file existed but had no feeds.
- Tested with a stub `claude` only; no real search run.

## 2026-12-19 · Fetch cap scales with the search budget

- `search/pipeline.py` now rewrites the prompt's `HARD STOP: N web fetches` to `max(20, 2 x minutes)`, so a 5-minute run keeps 20, a 15-minute run now allows 30 (was 20) and a 240-minute overnight run allows 480. The wording in `search/prompt.md` is unchanged (it still says 20 as the default) and the number is substituted at run time.

## 2026-12-19 · Search results merged: USA Network at channels 1 and 2; guide rebuilt

- Merged search run `channel01-20261219-183042` (13 found, 11 dead, 2 alive): `USA Network East (720p)` at `tvg-chno` 1 (tvg-id `USANetwork.us@East`) and `USA Network Latin America (1080p)` at 2 (`USANetworkLatinAmerica.us@Panregional`). The playlist now has 496 entries; the pinned count in `epg/tests/test_playlist.py` was updated by the run.
- Rebuilt `us-main.xml.gz` with fresh guides (167 channels, 14,733 programmes). Neither new tvg-id matches a guide channel yet (East: review, Latin America: prefix, no target), so both play but show no schedule. A wrong id is worse than none, so no mapping was added; matching `USA.Network.HD.us2` to the East feed needs edition evidence per `epg/EPG-REVIEW.md`.

## 2026-12-19 · Search result summary rewritten

- The end-of-run output and `report.md` now lead with `N found | N dead | N alive`, list only the alive feeds as they appear in the playlist (channel number and name), and no longer list dead feeds (they are still recorded in `search/known-dead.tsv` and the run's `dead.txt`). The "Still to do" block is replaced by the real next steps: merge the branch, run `python3 epg/epg_refresh.py` to rebuild `us-main.xml.gz`, then commit and push. Tested with a stub.

## 2026-12-19 · Search run ends with a summary block

- `search/pipeline.py run` now finishes with a short `SEARCH SUMMARY`: counts (staged, already known, known dead, probed, live and added, dead), each added channel with its number and tvg-id, the branch, playlist and report paths, and a review command. Tested with a stub.

## 2026-12-19 · Pipeline remembers dead feeds

- `search/pipeline.py` keeps `search/known-dead.tsv` (url, date, name). A staged feed found dead is skipped for 30 days instead of being probed again; after that it is retried, and a feed that comes back is removed from the list. The report counts how many were skipped.
- Source-level skipping is unchanged: the ledger `search/searched-sources.md` tells the agent which sites to skip, but it is only a prompt instruction.
- Seeded with the one dead URL the ledger records (iptv-org #53080). The four dead USA Network URLs from the discarded run were not recorded and will be probed once more.
- Tested with a stub: a recently dead feed was skipped, a 40-day-old one was retried, and dates refreshed.

## 2026-12-19 · Playlist reordered into guide order

- `python3 search/pipeline.py reorder` rebuilt `us-main.m3u`: USA Network feeds (none yet) at `tvg-chno` 1-19, NBCSN (`NBC Sports NOW`) at 20, the other 95 `Sports`-group channels at 40-134 in their old relative order, and all remaining channels from 200, contiguous and in their old order. Sports range is 40-199 so new sports fit. **Every channel number changed;** streams, URLs, names, tvg-ids and all other attributes are identical (494 entries, same URL set, checked).
- Entries that are sports but sit in another group (for example `Big Ten Network` in `Undefined`) were not moved; only the `Sports` group counts as sports.
- Re-keyed the deferred Cricket Gold decision from `592 Cricket Gold` to `133 Cricket Gold`.
- Players that saved channels by number will see different numbers; the stream URLs are unchanged.

## 2026-12-19 · Search pipeline places new feeds in guide order

- `search/pipeline.py` no longer appends new feeds at the end. Tiers with reserved `tvg-chno` ranges below the existing channels (which start at 100): USA Network 1-19, NBCSN 20-39, other Sports 40-99. A feed takes the next free number in its tier and is inserted in file order, so it shows at the top of the guide; other feeds go after the last channel. A full range is reported and the feed is appended instead. No existing channel is renumbered.
- Existing sports channels (for example `NBC Sports NOW` at 100) stay where they are; moving them into the top block would renumber channels players may have saved and is a separate decision.

## 2026-12-19 · Merged guide written beside the playlist

- `epg/epg_refresh.py` now writes the merged guide next to the playlist, named after it (`us-main.m3u` gives `us-main.xml.gz`), instead of `epg/review/guide.xml.gz`. Everything else still goes to `epg/review/`. The guide path is also covered by the overwrite protection. `epg/tests/test_guides.py` and `epg/EPG-REVIEW.md` updated.
- Generated `us-main.xml.gz` from cached guides (167 channels, 15,470 programmes). It is not committed: hosting it for players needs approval, and it expires with the guide data, so it needs regular refreshes.

## 2026-12-19 · Playlist renamed to `us-main.m3u`; search writes feeds straight into it

- Renamed `us-filtered-houston.m3u` to `us-main.m3u` and updated every live reference: `AGENTS.md`, `README.md`, `docs/PROJECT-MAP.md`, `epg/EPG-REVIEW.md`, `epg/epg_refresh.py`, `epg/tests/test_playlist.py` and `search/pipeline.py`. Older history entries and `USA-FEED-TRACKING.md` keep the old name because they describe past work. **The raw GitHub URL players use changes with the file name** (`.../main/us-main.m3u`); see `docs/OPEN-ISSUES.md`.
- `search/pipeline.py run` now appends the live, new feeds directly to `us-main.m3u` on its run branch, bumps the pinned entry count and commits with a report. `proposed-additions.m3u` and the `apply` command were removed. Feeds are still probed first; their tvg-ids are the agent's and are flagged unverified.

## 2026-12-19 · `run.sh` now runs the isolated pipeline

- `search/run.sh` is a thin wrapper: with `claude` and `python3` on PATH it execs `search/pipeline.py run <channel> <minutes>`; otherwise it copies the prompt bundle to the clipboard. The in-place search that could write anywhere in the checkout is gone.
- `search/pipeline.py` streams the search through `search/stream-progress.py`, so each step prints as it happens, and `Bash` stays disallowed for the search agent.
- First real run (`search/channel01-20261219-172622`): 6 feeds staged, 5 dead, 1 live and new (USA Network East D, `USA.Network.HD.us2`, proposed tvg-chno 594). Applied on that branch only (495 entries, tests pass); not merged. The tvg-id exists in the TX guide with listings (`USA Network HD`, method exact) but playback is Unverified.

## 2026-12-19 · Isolated search pipeline (`search/pipeline.py`)

- Added `search/pipeline.py`: one command runs the research in a separate worktree and branch (`search/<channel>-<stamp>`), so the main checkout and the production playlist are never touched. The agent is limited to `WebSearch`, `WebFetch`, `Read` and `Write`/`Edit` under `search/`; a post-run guard reverts any change outside `search/`; the run is killed after the budget plus 5 minutes.
- After the search it dedupes staged feeds against `us-filtered-houston.m3u` and `m3u8.m3u`, probes the new ones with `checker.py`, and writes `proposed-additions.m3u` (next free `tvg-chno`) and `report.md` under `search/runs/`, committed on the branch. `apply <worktree>` appends the additions to the playlist on that branch and updates the entry count pinned in `epg/tests/test_playlist.py`. Merging and pushing remain separate owner approvals.
- Tested with a stub `claude`: tampering with the playlist was reverted, duplicates and dead URLs were filtered, live feeds were numbered from 594 and applied (tests passed). The sandbox blocks loopback, so the probe's live path was tested with a stubbed probe. A real search run has not been done with this pipeline.
- `search/run.sh` is unchanged; it is being edited by another agent and still uses the older in-place flow.

## 2026-12-19 · `run.sh` prints each search step to the console

- Problem: `./search/run.sh channel01 5` printed one line and then went silent for the whole run. `claude -p` in its default `text` mode emits only the final answer, so every web search, fetch and file write happened invisibly.
- Fix: `run.sh` now passes `--output-format stream-json --verbose` and pipes the event stream through a new `search/stream-progress.py`, which prints one line per step as it occurs (`  search <query>`, `  fetch <url>`, `  read <path>`, `  edit/write <path>`, `  run <command>`), flags failed steps with `! step failed:`, and ends with `Search complete — N turn(s).` Lines are flushed immediately, so progress is visible during a multi-minute run rather than after it.
- `describe()` skips CLI-internal tools (`ToolSearch`) that would add noise. `NARRATE` controls which tools are shown.
- Added `Read` and `Bash` to `--allowedTools`: a live run showed the agent was using them and failing on approval prompts ("This command requires approval"), wasting turns.
- The renderer degrades gracefully: with no `python3` on PATH `run.sh` falls back to plain `text` output, and unparseable stream lines are skipped rather than crashing the run.
- Verified live: channel01 5-minute run narrated all 18 turns (searches, fetches of `iptv-org` issues, gist fetches, ledger and staging-file edits) with no approval failures, and found 13 USA Network candidates.

## 2026-12-19 · `run.sh` executes the search via the claude CLI

- `search/run.sh` now *runs* the research instead of only copying the prompt to the clipboard: it invokes `claude -p "<bundle>" --allowedTools "WebSearch,WebFetch,Write,Edit"` so the search, staging-file write and ledger append happen in one command. Clipboard copy remains as a fallback when `claude` is not installed.
- Findings that drove it: in headless mode web search silently degrades to training knowledge unless tools are explicitly allowed, and the prompt argument must precede `--allowedTools` or `--print` rejects the invocation.
- `search/prompt.md`: ledger rule made explicit ("append to the file directly… do not just print the rows") — the agent was printing rows instead of writing them.
- Verified with live runs: channel01 and channel02 searches complete end-to-end (results to stdout, `channel01-usa-network-staging.m3u` written, `searched-sources.md` updated).

## 2026-12-19 · `run.sh` minutes argument + channel02

- `search/run.sh` now takes a second argument: `./search/run.sh [channel0X] [minutes]` (default 15). It validates the number and substitutes it into the bundled prompt's BUDGET line, so each run carries its own time limit without editing `prompt.md`. `search/prompt.md`'s BUDGET note now points at the argument as the override.
- Added `search/channels/channel02.md` with the original sports line-up (ESPN, FOX Sports, NBCSN, DAZN, CBS Sports, Sky Sports, HLN, TNT Sports), recovered from the old prompt variants.
- Docs: `docs/PROJECT-MAP.md` rows for `channels/` and `run.sh` updated. Commit `8fc95e0` (channel02), this change follows.

## 2026-12-19 · Reusable search prompt: channel selections + hard budget

- Rewrote `search/prompt.md` from three stacked prompt variants into one concise prompt. It points at a channel selection file (default `search/channels/channel01.md`, created with **USA Network**), carries a single editable time budget (15 minutes) plus a hard 20-fetch stop, and keeps the source-ledger and EPG rules. Searches no longer run forever: the budget is checked between search batches and the fetch cap forces delivery.
- Added `search/run.sh`: `./search/run.sh [channel0X]` bundles the prompt with the chosen channel file and copies the combined prompt to the clipboard (prints instead when `pbcopy` is unavailable). Swappable channel files mean the same prompt runs against different network sets without editing it.
- Commit ids: `e504419` (mechanism), this docs close-out follows in the next commit.

## 2026-12-19 · README overview and documentation index

- `README.md` gained "How this project works" (live-from-`main`, manual workflow, production files) and a "Documentation" table linking `AGENTS.md`, `docs/`, `epg/EPG-REVIEW.md` and `USA-FEED-TRACKING.md`, so a reader of the README alone finds the rules and project docs. Removed "scheduled" from the EPG section, which contradicted the manual workflow. Commit `1b49c2c`.

## 2026-12-19 · Removed obsolete `m3u8_check.py`

- Deleted `m3u8_check.py`, the earlier EPG-less copy of `checker.py`; nothing imported it. Removed its rows from `README.md` and `docs/PROJECT-MAP.md`. It stays in git history. The note in `USA-FEED-TRACKING.md` about the old name is historical and was left as is.

## 2026-12-19 · EPG summary accounting and id-count reconciliation

- `epg/epg.py`: an exact-method mapping whose target equals its own tvg-id is no longer rejected with `method is exact`, so such self-mappings can be approved. Other exact mappings are still refused.
- Renamed the report bucket `not_revalidated` to `revalidation_rejected` (`epg/report.py`, `epg/epg_refresh.py` CLI line, `checker.py` summary). `checker.py` now splits revalidated into stored and pending and excludes held rows from the rejection count, matching the refresh report.
- Reconciled counts in `epg/EPG-REVIEW.md` ("Counting ids and entries"): dry-run `ids 481` is 480 playlist ids plus one traced key; scopes are 494/484/480 (Houston) and 424/413 (`m3u8.m3u`).
- Offline dry run after the fix: stored 100, pending 2, suspended 6, revalidation rejections 1 (`MMA-UFC.us`, `guide aliases changed`).
- Commit ids: `e7b5da9`.

## 2026-12-19 · Playlist audit, round-2 sports EPG proposals, tvg-id backfill, and tooling fixes (`dd05fbf`)

- Audited the deployed playlist: **494 entries**, every one carrying a strictly ascending, unique `tvg-chno`; no duplicate URLs; 484 non-empty `tvg-id` values covering **480 distinct ids** (four ids are each shared by two entries: `AWE.Plus.us2`, `Newsmax.TV.HD.us2`, `plex.tv.FIFA+.plex`, `plex.tv.NBC.News.NOW.plex`); 10 empty tvg-ids; one non-m3u8 URL (`http://181.78.79.131:8000/play/a0q9`, which answers as a raw MPEG-TS segment).
- Recorded EPG mapping proposals for four round-2 sports channels in `epg/epg-mapping-decisions.json`: UFC → `MMA-UFC.us`, Yahoo! Sports Network → `plex.tv.Yahoo!.Sports.Network.plex`, DAZN Ringside → `plex.tv.DAZN.Ringside.plex` (all approved); Cricket Gold deferred pending regional evidence (its tvg-id is `CricketGold.au`). The three approved tvg-ids were backfilled into the playlist and the decisions re-keyed by tvg-id, so `epg_refresh.py` picks them up automatically; only Cricket Gold remains keyed by channel number/name (the file's `about` string documents the exception).
- `checker.py` gained `is_mpegts()`: raw (gzip-aware) MPEG-TS responses are now classified as `MPEG-TS segment` instead of being decoded as text and reported as `not an m3u8`.
- Added `epg/tests/test_playlist.py`: asserts the `#EXTM3U` header, 494 entries, ascending unique `tvg-chno`, unique URLs, and the `is_mpegts()` classification.
- Refreshed stale entry counts in `README.md`, `epg/EPG-REVIEW.md` and `docs/OPEN-ISSUES.md` (470/478/481/464/465 → 494/484/480) and documented the sports block (chno 570–593) plus the current playlist state in `README.md` and `USA-FEED-TRACKING.md`.

## 2026-12-19 · Research files to `search/` and round-2 sports feeds (`fb8603d`, merged into `main`)

- Work by the feed-research agent, committed on its behalf once it finished. It moved the research notes into `search/`, added the `search/searched-sources.md` ledger, and gave the research prompts a 15-minute budget and a skip-what-was-searched rule.
- Added 24 sports channels (channels 570 to 593) to the end of the playlist, which now has 494 entries. The first 470 entries are unchanged.
- On merging into `main`, also moved `prompt-remote-upload.md` and `prompt2.md` to `prompt4.md` into `search/`, and fixed the `prompt.md` link to `epg/EPG-REVIEW.md`.
- EPG pass on the new channels: Fox Deportes matches `Fox.Deportes.HD.us2` (proposed, not applied). Golf Channel (.cz) and Cricket Gold (.au) are flagged for review. The others have no guide match, and 9 have no tvg-id. No ids changed.

## 2026-12-19 · EPG reorganization and AI docs (branch `epg-reorg`, merged into `main`)

- Moved all EPG code, data, tests and documentation into `epg/`. `checker.py` and the playlist stay at the root. Removed the unused Part 1 diagnostic snapshot `epg-review-20261218.json`. (`08fe3d0`)
- Added a lock so two refreshes cannot run at once. A launchd schedule was built and then dropped, because the project is run by hand. (`08fe3d0`, `b55316b`)
- Added `AGENTS.md`, `CLAUDE.md` and this `docs/` folder.
- Verified: 44 tests pass; online, offline and dry-run all work; all 470 streams unchanged; coverage unchanged (179 ids available, 5 Confirmed). The deployed playlist and both guide URLs are reachable.

## 2026-12-19 · Merge with GitHub `main` and push (`8b09fe5`, `680b8d8`)

- GitHub `main` had 12 commits not in the local history: README, `m3u8.m3u`, `m3u8_check.py`, prompts and playlist edits. Merged them instead of force-pushing.
- Playlist conflict: kept the EPG ids and guide header, took the remote's removal of the NBC News NOW logo (channel 551), and set the channel count to 470. The two `prompt.md` versions became `prompt.md` and `prompt-remote-upload.md`.
- Rollback procedure rewritten, because `git revert` of the deployment now conflicts. See [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md), Rollback.

## 2026-12-19 · EPG deployment (`64c7281`, tag `epg-predeploy-20261219`)

- 101 playlist entries got new tvg-ids. No streams changed. The mapping database went to 107 entries: 13 approved, 2 removed after Failed playback checks, and 6 foreign-origin mappings kept but suspended.
- Players can now find guide listings for 169 of 470 entries, up from 69.

## 2026-12-18 to 19 · EPG audit and workflow (`0785184` to `c911d56`)

1. Audited tvg-id matching against the TX and Plex guides. Stricter matching rules; prefix and fuzzy guesses are no longer applied.
2. Checked playback against listings on sampled channels, and introduced the Confirmed, Likely, Inconclusive and Failed classes. Cross-country matches are rejected.
3. Built `epg_refresh.py`: guide health checks, cache with last known good copy, placeholder detection, cross-guide tie-break, merged guide. Samsung TV Plus stays experimental.
4. Coverage reporting that keeps *available* separate from *verified*. Foreign-origin mappings are suspended until Confirmed. 36 proposals reviewed individually: 13 approved, 1 rejected, 22 deferred.
5. Final testing, operations documentation and deployment.

All findings and numbers: [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md).

## Before December 2026

USA Network feed tracking and testing (from September 2026), the repository stripped down to playlist and docs (31 Oct), sports-feed research prompts and harvests, and automated stream discovery commits from `cman18/streaming-worker`. See [USA-FEED-TRACKING.md](../USA-FEED-TRACKING.md), `feed-review-tables.md` and the git log.
