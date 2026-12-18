# Houston EPG review · 18 December 2026

Use TX plus [EPGShare PLEX1](https://epgshare01.online/epgshare01/epg_ripper_PLEX1.xml.gz) for review. Configure both guides in the player if adopting Plex IDs. The checker compares feeds and does not merge or distribute XMLTV schedules.

## Results

The current playlist contains 463 distinct nonempty IDs. Six additional entries lack IDs and are checked separately by name. The original checker left 376 unresolved on both snapshots. The earlier 374 figure did not reproduce.

| Guide and method | Exact | Normalized | Display | Unique prefix | Ambiguous | Review | Unmatched | Alternative listed | Effective |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TX original | 65 | 9 | — | 13 | — | — | 376 | — | 87 (18.79%) |
| Merged original | 66 | 9 | — | 12 | — | — | 376 | — | 86 (18.57%) |
| TX revised | 65 | 10 | 3 | 15 | 1 | 3 | 366 | 0 | 78 (16.85%) |
| Merged revised | 66 | 10 | 3 | 15 | 1 | 3 | 365 | 0 | 78 (16.85%) |
| TX + Plex | 65 | 10 | 92 | 10 | 0 | 20 | 266 | 89 | 167 (36.07%) |
| Merged + Plex | 65 | 10 | 92 | 11 | 0 | 20 | 265 | 89 | 167 (36.07%) |

Effective coverage counts distinct input IDs whose selected target has at least one titled programme starting on December 18 in the date printed by XMLTV. Alternative is a subset. Original results were joined back to listings and include the old prefix guesses. Revised results exclude prefix, ambiguity and review rows. Both combined runs recover 89 previously unresolved IDs. The 96 stored substitutions plus 65 retained exact IDs cover 161 input IDs (34.77%). Six additional display matches are diagnostic only. Several input IDs can share a target.

TX has 5,541 definitions with dated listings. Merged has listings for 5,546 of 5,562 definitions. Its exact CINEVAULT.Westerns.us2 has none that day. Plex supplies a named Westerns schedule instead, explaining the change from 66 raw exact IDs to 65 selected. Plex has 703 listed channels. Adding EPGShare US_LOCALS1, US2 and US_SPORTS1 together to either primary added zero effective IDs. [DISTROTV1](https://epgshare01.online/epgshare01/epg_ripper_DISTROTV1.xml.gz) had 90 definitions and zero dated listings. Including all five supplements yielded 163 because competing aliases created ambiguity.

## What to review

- HLN now resolves to HLN.HD.us2. Xplore, CBS Sports Golazo Network and Mediaset Italia USA have display evidence for former prefix guesses. Plex adds FOX Weather, PBS Nature and 24 Hour Free Movies.
- Keep KBPX-LD 46.5 separate from the station's main feed. UniMás Mountain needs timezone evidence. MovieSphere has two primary prefix candidates and a specific Plex name.
- Check exact IDs too. Channel One points at TV ONE HD, and NFL Channel and MLB Channel carry network IDs. An exact key with a schedule does not prove stream identity. Compare content and timing before adoption, especially across FAST platforms. No playback or simultaneous schedule comparison was performed.
- Unmatched means no candidate under these rules. Other spellings, callsigns and schedules may exist. Dates are feed-local strings, not a rolling 24-hour availability test.

## Decisions

Resolution semantics live in the `resolve()` docstring in `epg.py`: `exact` (the tvg-id is a channel in the guide) > `normalized` (tvg-id matches after platform, quality and country tags are stripped) > `display` (name-only match that also shares a prefix with the tvg-id, so both kinds of evidence agree and the row gets a `target`) > `prefix` > `review` (one plausible candidate but a qualifier, country or edition disagrees) > `ambiguous` > `unmatched`. Identity evidence outranks name evidence, which is why `normalized` and `display` auto-target while `review` and `prefix` only list candidates for a human.

Current per-entry coverage, 470 `#EXTINF` entries against TX + PLEX1 for 2026-12-18:

| Verdict | Unmatched | Normalized | Exact | Prefix | Review | Display | Ambiguous | No tvg-id |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Entries | 247 | 114 | 69 | 16 | 9 | 8 | 4 | 3 |

The old "376 unresolved" figure counted input IDs against the original checker, before the PLEX1 guide and before `identity()`/`fold()` existed. It is not comparable to the table above: 470 entries now include the 880-feed canonical set trimmed to the playlist. `us-filtered-houston.m3u` carries 470 entries; the 880 figure is the count of live streams tracked in `feed-review-tables.md`, not the playlist size.

Channels deliberately left without a `tvg-id`: TVRI Sport, World of Freesports and Trace Sport Stars. No guide defines them — TRACE only exists as `plex.tv.TRACE.Brazuca.plex`, `plex.tv.TRACE.Latina.plex` and `plex.tv.TRACE.Urban.plex`, and neither guide carries TVRI or Freesports names. A wrong id would schedule the wrong listings, so a blank tvg-id is the honest state.

The four ambiguous rows are `BloombergTV.us@LiveEvent`, `BloombergTV.us@PoliticsLiveEvent`, `CheddarNews.us@SD` and `Circle.us@SD`; each has both a native `*.us2` id and a `plex.tv.*` id in the merged guide. They stay ambiguous until the player's guide set is fixed, since the preferred id depends on which guide is loaded.

## Regeneration and review

Run from this directory with current guide files. Omit the second guide for a primary-only audit. Omit the date for today's UTC date.

```sh
python3 checker.py us-filtered-houston.m3u --epg-only \
  --epg /tmp/epg/TX.xml.gz --epg /tmp/epg/PLEX1.xml.gz \
  --epg-day 20261218 --epg-map-out /tmp/coverage.json
```

1. Start with the original source ID and full display name. Preserve existing corrections for unchanged streams. Exact IDs take priority. Compare normalized IDs and all display aliases, retaining collisions. Normalize case, separators, country and quality labels. Preserve plus signs and edition markers. Treat unsupported qualifiers, short aliases and conflicting labels cautiously. Unique prefixes are suggestions only.
2. Prefer primary identities. Search fallback guides together for unresolved IDs or missing listings. Inspect JSON candidates, aliases, selected source, listing status and name agreement. Check entries without IDs separately.
3. Maintain `epg-mappings.json` by original ID. Record the verified `target`, sorted original playlist `names` and sorted XMLTV `aliases`. Require evidence for the same edition and dated listings. Never copy an entire diagnostics report over this file. A mapping is eligible only if fresh resolution, names, aliases and listings still agree. A stored target with `approved: false` requires review. Retain the previous corrected ID pending review.
4. Add `--apply-epg-map -o /tmp/review.m3u` to the command on staged input. Only eligible mappings are written. Compare against production before publishing. Keep `--epg-only` for this operation so stream validation, pruning and renumbering do not run.
