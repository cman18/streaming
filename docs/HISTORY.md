# Project history

Newest first. One entry per piece of work: what changed, why, and the commit ids. Details belong in the linked topic documents.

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
