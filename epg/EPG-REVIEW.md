# Houston EPG review · 18 December 2026

> **Layout (19 December 2026).** All EPG code, configuration, mapping data, tests and this document live in `epg/`. Commands below run from the repository root. The playlist stays at `us-filtered-houston.m3u` and `checker.py` stays at the root. Generated output goes to `epg/review/` and cached guides to `epg/.epg-cache/`, both ignored by git. Sections dated before 19 December name files without the `epg/` prefix.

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

- HLN now resolves to HLN.HD.us2. Xplore and CBS Sports Golazo Network have display evidence for former prefix guesses. Mediaset Italia USA is now a normalized match: its `@USA` qualifier marks the US distribution, so the `.it` tag does not block `Mediaset.Italia.us2`. Plex adds FOX Weather, PBS Nature and 24 Hour Free Movies.
- Keep KBPX-LD 46.5 separate from the station's main feed. UniMás Mountain needs timezone evidence and is now `review` against `UniMas.us2` rather than a prefix guess. MovieSphere has two primary prefix candidates and a specific Plex name.
- Edition feeds are offered but never auto-targeted. `TNT-East.us`, `TNT-West.us`, `Bravo.us@East`, `IONTV.us@East`, `IONPlus.us@East`, `Heartland.us@Eastern` and `ShowtimeFamilyZone.us@East` resolve to the national id as `review`. A national schedule runs on Eastern time, so it can be adopted for an East feed only after timing is checked. `E.us@East`, `PBS.us@East`, `NBCUniverso.us@East`, `NTDTV.us@West`, `ToonamiAftermath.us@East` and `Placid.us@EastHD` remain unmatched because of naming (`E!.Entertainment.Television.HD.us2`, `UNIVERSO.HD.us2`), not because of the qualifier.
- `ESPN-BR.br` used to auto-target `ESPN.HD.us2`. That is ESPN Brasil matched to US ESPN, a different channel. A foreign country tag now forces `review` when the target carries a different country tag. US-distribution qualifiers (`@US`, `@USA`, `@UnitedStates`) are exempt only against a US-tagged target. Untagged Plex targets are handled under Playback validation.
- `BloombergTV.us@LiveEvent` and `@PoliticsLiveEvent` are event feeds. Neither `Bloomberg.HD.us2` (US dayparting: Surveillance, Open Interest) nor `plex.tv.Bloomberg.TV.plex` (international: The China Show, Horizons Middle East & Africa) is the feed. They are now `review`, not ambiguous. Those two Bloomberg ids are different schedules, not aliases.
- `Circle.us@SD` resolves only by prefix to Circle Country. The playlist logo is the Circle Network mark. Confirm by content before adopting the Circle Country schedule. `CheddarNews.us@SD` resolves by prefix to the primary guide's Cheddar id.
- Do not use fuzzy name similarity to recover unmatched ids. In the spot-check, every candidate in the 0.67-similarity band was the wrong channel: `TVSQuizShowNetwork.us@SD` to `Impossible.-.Quiz.Show.plex`, `TBNPacific.us@SD` to `USA.Network.HD.(Pacific).us2`, `StarChannelInternational.gr@HD` to Lone Star, `Survivor.us@SD` to Designated Survivor.
- Check exact IDs too. Channel One points at TV ONE HD, and NFL Channel and MLB Channel carry network IDs. An exact key with a schedule does not prove stream identity. Compare content and timing before adoption, especially across FAST platforms. No playback or simultaneous schedule comparison was performed.
- Unmatched means no candidate under these rules. Other spellings, callsigns and schedules may exist. Dates are feed-local strings, not a rolling 24-hour availability test.

## Playback validation · 19 December 2026

Until this check, no playback had been compared with listings. Thirteen channels were sampled by risk: exact TX ids, normalized Plex ids, foreign feeds that matched untagged Plex ids, the newly promoted Mediaset row and the Cheddar tie-break. One HLS frame per channel was captured at 15:02 UTC and a second at 15:11 UTC for six channels, straddling listed programme changes. Records are in `epg-validation.json`; frames were not kept.

| tvg-id | Mapping | Listed | Observed | Result |
|---|---|---|---|---|
| `Bounce.TV.us2` | exact | The Bernie Mac Show | Bernie Mac Show scene, Bounce bug | Confirmed |
| `Bloomberg.HD.us2` | exact | Bloomberg Wall Street Week | Wall St Week set and lower-third | Confirmed |
| `KHOU-DT.us_locals1` | exact | KHOU 11 Morning News Sat | KHOU newscast, clock 9:01 CST | Confirmed |
| `RealWild.uk@SD` | Plex | Desert Heart to 15:10, then Southern Seas | Outback aerials at 15:02, coral reef at 15:11 | Confirmed, regional schedule supported |
| `FoxWeather.us@SD` | Plex | Weather Command Weekend | Live FOX Weather, 10:01A ET; no title on screen | Likely |
| `AMCenEspanol.us@SD` | Plex | The Walking Dead | Walking Dead-style scene | Likely |
| `XITEClassicCountry.nl@SD` | Plex | Country Gems All Day | XITE country music video | Likely |
| `HistoryHit.uk@SD` | Plex | Nazi Collaborators | 1940s archive portrait | Likely |
| `TheGrahamNortonShow.uk@SD` | Plex | Graham Norton S20E9 | Graham Norton on set, then show break bumper | Likely |
| `DontTellTheBride.uk@SD` | Plex | Don't Tell the Bride UK | Break slate, then an unidentifiable scene | Inconclusive |
| `HallmarkMoviesMore.us@SD` | Plex | Memories of Christmas, then Signed, Sealed, Delivered for Christmas | Office scenes, title not identifiable | Inconclusive |
| `MediasetItalia.it@USA` | normalized TX | Beautiful (14:51-15:13) | Video-call segment, then a news studio | Failed: right channel, wrong listing |
| `CheddarNews.us@SD` | prefix TX | NYC Revealed, repeated 10:00-17:30 | Defense News segment, then a dark frame | Failed: placeholder schedule |

Classes: **Confirmed** means the frame identifies the listed programme, or content changes at the listed boundary. **Likely** means consistent but not identifying. **Inconclusive** means a slate, a break or an unidentifiable frame. **Failed** means a different programme from the listing. Coverage reports now separate *programme available* (a listed target exists) from *verified accuracy* (Confirmed). On 2026-12-18 data: 180 of 465 ids available, 4 Confirmed.

Limitations: single frames, no audio, no reference stream and no title-card OCR. Times were compared against listings downloaded on 18 December. The sample is 13 of 465 ids, so it bounds no error rate. Genre-consistent frames are Likely at best. One capture tool (AVFoundation) was used, because no ffmpeg was installed. External validation took about 11.5 of the 15 minutes allowed.

Findings that changed rules:

- **Untagged targets have an unknown region.** PLEX1 is the US Plex lineup, but several feeds that matched it play other regions. `RealWild` and `DontTellTheBride` come from Samsung AU origins, `TheGrahamNortonShow` from Rakuten GB, and `LovePets.ca@US` from Samsung EMEA despite its `@US` qualifier. A foreign-tagged tvg-id matched to an untagged id is now `review`, even with a US qualifier. It is promoted only when its validation record is Confirmed for that target. Nine rows moved from `normalized` to `review`, and `RealWild.uk@SD` returned on Confirmed evidence.
- **A Failed validation blocks mapping approval.** `MediasetItalia.it@USA` keeps its target for diagnostics, but `--apply-epg-map` no longer writes it. Revalidated mappings went from 96 to 95.
- **The Cheddar tie-break is moot.** Both guides list the same placeholder schedule, and it did not match playback.
- **A US or untagged feed matched to a foreign-tagged id is `review`, and a US-distribution qualifier only vouches for a US-tagged target.** Part 2 found `CrimePlusInvestigation.us@SD` auto-targeting the German `CRIME.+.INVESTIGATION.de`, and `RedBullTV.at@US` and `redbull_tv` auto-targeting the Indian `Red.Bull.TV.in`.
- **Edition qualifiers with a matching edition id are normal matches.** Previously any `@East` qualifier forced `review`, even against an East id.

## Coverage gaps and candidate sources · 19 December 2026

Baseline for this section: TX + PLEX1 with the rules above, listings starting 2026-12-19, giving 178 of 465 ids available. 245 ids are unmatched and 41 more are weak (prefix or review, no target). Three entries have no tvg-id.

Unmatched ids are mostly long-tail independents, not major FAST channels. By stream host, the largest groups are 40 bozztv restreams, 13 direct CloudFront streams and 12 direct Akamai streams. Next come 11 30A-TV and 4 TripSmarter local-tourism feeds, 9 Publica, 6 VegasPlus and 6 Wowza, then 8 Samsung TV Plus and 7 other Amagi FAST streams. By group, the largest are General (39), Sports (31), Undefined (23), News (22), Entertainment (21), Classic (12), Music (11) and Legislative (8). By region, 213 carry `.us` and about 25 are foreign. The foreign ones include nine LatAm ESPN/TNT ids, three DAZN, and one each from Brazil, Germany, Spain, Austria, Armenia, India, Lebanon, Russia, Italy, Greece and Haiti. Families: ESPN LatAm/Brasil (8), Beach TV (4), DAZN (3), News of the World (3), TNT LatAm (3).

Sources were evaluated under the limits in `search/prompt2.md`: 30 s per request, one retry, 3 minutes per source, 15 minutes total. Two passes used about 2 minutes of external time. Each was measured for listings starting 2026-12-19 and combined with TX + PLEX1:

| Source | Channels with listings | Gained | Lost to ambiguity | Note |
|---|---:|---:|---:|---|
| i.mjh.nz Samsung TV Plus US | 592 / 593 | +24 | -2 | All gains are display-name matches; ids are opaque |
| i.mjh.nz Roku | 744 / 745 | +15 | -2 | Mostly overlaps Samsung |
| i.mjh.nz Pluto TV US | 466 / 466 | +10 | -2 | Mostly overlaps Samsung |
| EPGShare DE1 | 251 / 266 | +1 | 0 | The gain was a wrong channel (German C+I); now rejected |
| EPGShare RAKUTEN1, AMCCHANNELS1, PEACOCK1, AR1, MX1, BR1 | listed | 0 | 0 | No matching ids or names |
| EPGShare TBNPLUS1 | 1 / 17 | 0 | 0 | Nearly stale |
| EPGShare WHALETVPLUS1 | 0 / 139 | 0 | -7 | Stale; definitions without listings create ambiguity |
| i.mjh.nz Stirr | — | — | — | HTTP 404 |
| i.mjh.nz Samsung TV Plus, all regions | 2,700 / 2,708 | +15 | -2 | Worse than the US file: more same-name copies |
| epg.pw US | 5,548 / 5,550 | 0 | 0 | Mirrors TX ids; nothing new |
| i.mjh.nz PBS | 146 / 146 | 0 | 0 | No matching PBS ids or names |
| EPGShare IN1 | 704 / 946 | +2 | 0 | Both gains were wrong (`RedBullTV.at@US` and `redbull_tv` to `Red.Bull.TV.in`); now rejected |
| EPGShare UK1, IT1, ES1, GR1, AT1, NL1, CA2, CO1 | listed | 0 | 0 | No matches for the foreign ids |
| open-epg.com US | — | — | — | HTTP 404 |

Combined: TX + PLEX1 + Samsung gives 200 (43.0%). Adding Roku gives 197, and adding Pluto as well gives 190. Their opaque ids give each guide's copy of a channel a different `identity()`, so the primary-guide tie-break cannot apply and shared names become ambiguous. `AntiquesRoadshowUK.us@SD` and `PowerNationTV.us@SD` are lost this way in every combination.

Conclusions:

- Samsung TV Plus US is the only supplement worth adding now. It adds 24 ids with net +22. All of its gains are name-only `display` matches and none has been playback-validated, so they count as available, not verified.
- Do not stack FAST guides until source priority can break ties between candidates with equal names across guides, not only equal identities. That belongs in the workflow part (source priority).
- Reject stale guides automatically. A guide whose definitions have no listings for the day only creates ambiguity.
- About 220 ids have no public XMLTV source under these limits. They are local, legislative, restream and foreign feeds. Leaving them unmapped is the honest state, so coverage near 43% is the realistic ceiling for this playlist without per-channel guide work.
- Every foreign country guide tried (UK, IT, ES, GR, AT, NL, CA, CO, IN, DE, AR, MX, BR) added no correct match. The foreign ids in this playlist are niche international feeds that those guides do not carry.
- These results are partial. Only EPGShare, i.mjh.nz and epg.pw were reachable; open-epg.com and Stirr returned 404. Each was tested once, on one day's listings, and none was checked against playback.

## Decisions

Resolution semantics live in the `resolve()` docstring in `epg.py`: `exact` (the tvg-id is a channel in the guide) > `normalized` (tvg-id matches after platform, quality and country tags are stripped) > `display` (name-only match that also shares a prefix with the tvg-id, so both kinds of evidence agree and the row gets a `target`) > `prefix` > `review` (one plausible candidate but a qualifier, country or edition disagrees) > `ambiguous` > `unmatched`. Identity evidence outranks name evidence, which is why `normalized` and `display` auto-target while `review` and `prefix` only list candidates for a human.

Current per-entry coverage, 470 `#EXTINF` entries against TX + PLEX1 for 2026-12-18 (TX primary, with `epg-validation.json`). 180 of 465 distinct ids have an available programme (38.71%); 4 are playback-Confirmed:

| Verdict | Unmatched | Normalized | Exact | Prefix | Review | Display | Ambiguous | No tvg-id |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Entries | 245 | 108 | 69 | 17 | 23 | 5 | 0 | 3 |

The old "376 unresolved" figure counted input IDs against the original checker, before the PLEX1 guide and before `identity()`/`fold()` existed. It is not comparable to the table above: 470 entries now include the 880-feed canonical set trimmed to the playlist. `us-filtered-houston.m3u` carried 470 entries at review time; the 880 figure is the count of live streams tracked in `search/feed-review-tables.md`, not the playlist size.

Update 2026-12-19: the playlist now carries **494 entries** after the round-2 sports block (chno 570–593) was appended — 484 non-empty `tvg-id` values covering **480 distinct ids**. The table above still describes the 470-entry state at review time. Four sports candidates have proposals in `epg-mapping-decisions.json`: UFC, Yahoo! Sports Network and DAZN Ringside approved and backfilled into the playlist (their tvg-ids are now on the entries, keyed by tvg-id); Cricket Gold deferred pending regional evidence and the only decision still keyed by channel number/name.

### Counting ids and entries

- **Two playlists, two scopes.** `us-filtered-houston.m3u` (the review tooling's default) has 494 `#EXTINF` entries, 484 non-empty `tvg-id` values and 480 distinct ids. `m3u8.m3u` has 424 entries and 413 distinct ids. Quote the scope with any count.
- **Dry-run `ids 481` = 480 + 1.** `originals()` traces stored mappings back to playlist ids. `Newsmax-TV.us@HD` exists only in `m3u8.m3u`, is traced, and gains a row; `Newsmax.TV.HD.us2` is untouched. Not a bug.
- **Shared stored target.** `NBCNewsNOW.us@SD` and `NBC-News-NOW.us` both map to `plex.tv.NBC.News.NOW.plex`. `originals()` assigns the first sorted original, so `NBCNewsNOW.us@SD` has no row (107 stored keys vs 106 stored-tagged rows).
- **`stored` vs `pending`.** *Stored* approvals are in `epg-mappings.json`, which is authoritative (100 approved). *Pending* approvals come from `epg-mapping-decisions.json` and are not stored yet. The decisions file holds only 16 approvals, so it is not a mirror of the mapping file.
- **Exact self-mappings** (`plex.tv.DAZN.Ringside.plex`, `plex.tv.Yahoo!.Sports.Network.plex`) now count as pending approvals. `MMA-UFC.us` is also a self-mapping but is still rejected with `guide aliases changed` on the cached guides, which is a real revalidation result.
- Always count from a fresh dry run; a stale `epg/review/report.json` gives old figures.

Channels deliberately left without a `tvg-id`: TVRI Sport, World of Freesports and Trace Sport Stars. No guide defines them — TRACE only exists as `plex.tv.TRACE.Brazuca.plex`, `plex.tv.TRACE.Latina.plex` and `plex.tv.TRACE.Urban.plex`, and neither guide carries TVRI or Freesports names. A wrong id would schedule the wrong listings, so a blank tvg-id is the honest state.

Ties go to the primary guide. When every candidate has the same `identity()`, meaning one channel is defined by several guides, the primary guide's id is kept and the normal checks run on it. Guide order is the order of `--epg` arguments. A tie-break never upgrades the verdict. A prefix tie stays `prefix` and an edition or qualifier mismatch stays `review`. Candidates with different identities are still `ambiguous`. No rows are ambiguous now.

`identity()` drops every `@` qualifier and every two-letter country suffix. Edition qualifiers (`@East`, `@EastHD`, `@Eastern`, `@West`, `@Mountain`, `@Pacific`) remain as a trailing marker, so `Bravo.us@East` becomes `bravoeast`. If the guide has no matching edition id, the national id is offered and the edition check forces `review`. Non-plain qualifiers such as `@LiveEvent`, `@EN` and `@America` are not part of identity, but they still force `review`.

Deliberately unmapped and matching nothing in either guide: `ETVTelugu.in@USA`, `Armenia1.am@America`, `TNT-LatAm`, `ESPN-LatAm-CO` and `DAZN-Combat`. They keep their original ids. Hyphenated `-LatAm` ids are tagged `latam` for the country check, so a future US match goes to `review` instead of auto-targeting. Same reasoning as above: a wrong id is worse than none.

## Automated workflow · 19 December 2026

One command refreshes guides, validates mappings, merges schedules and writes a review playlist. It uses only the standard library and writes nothing outside `epg/review/` and `epg/.epg-cache/`, both ignored by git.

```sh
python3 epg/epg_refresh.py                  # refresh guides, write epg/review/
python3 epg/epg_refresh.py --experimental   # also use experimental sources (Samsung TV Plus US)
python3 epg/epg_refresh.py --dry-run        # no network, no files written; reports from cache
python3 epg/epg_refresh.py --offline        # cached guides only, outputs written
python3 checker.py epg/review/review.m3u -o /tmp/checked.m3u   # stream validation, unchanged
```

Outputs in `epg/review/`:

- `review.m3u` contains every input entry. The only changes are tvg-ids from approved mappings and an `x-tvg-url` header listing the usable guides in priority order.
- `guide.xml.gz` is a merged XMLTV file holding only the ids the review playlist uses.
- `epg-mappings.json` is the mapping file to deploy with `review.m3u`: stored mappings minus rejected and Failed ones, plus reviewed approvals that revalidate.
- `report.json` and `report.md` hold source health, a summary, per-channel evidence, proposed mappings and foreign-origin flags (see Reporting below).

Exit status is 0 when every selected guide is healthy, 1 when degraded and 2 when no guide is usable. The playlist is written in every case. Exit 3 means another refresh holds the lock in `epg/.epg-cache/`, and nothing was done. `--dry-run` takes no lock.

**Configuration** lives in `epg-sources.json`. List order is priority. Each source has `name`, `url`, `enabled`, and optionally `experimental`, `refresh_hours` and `health` overrides. The global `health` settings are `min_future_hours` (12) and `min_upcoming_fraction` (0.5). `limits` are a 30 s request timeout, one retry, 180 s per source and a 900 s total budget. Samsung TV Plus US is experimental and runs only with `--experimental`. Its guide is a rolling window about 11 hours ahead, so it uses `refresh_hours: 3` and `min_future_hours: 6`.

**Caching and failure handling.** A source is fetched only when its cache is older than `refresh_hours`. Fetches are conditional on ETag and Last-Modified. A download is parsed and health-checked before it replaces the cache, so a failed, malformed, empty or stale download keeps the last known good copy. The cached copy is re-checked on every run, and if it has gone stale the source is excluded rather than trusted. Network errors never stop the run. With no usable guide, the review playlist keeps every tvg-id unchanged. EPG problems can never remove a stream.

**Guide health** is judged from programme times, not file dates:

- `empty`: no channels or programmes.
- `stale`: listings end before now plus `min_future_hours`, or fewer than `min_upcoming_fraction` of channels have a titled programme in the next 24 h.
- `malformed`: gzip or XML errors.
- `unavailable`: no download and no cache.

In earlier research, WHALETVPLUS1 (0 of 139 channels listed) and TBNPLUS1 (1 of 17) would have been rejected as stale.

**Placeholder schedules.** A channel is flagged when it has at least 12 programmes, at most 10% distinct (title, sub-title, description) entries, and at least half its programmes in runs of four or more identical entries. Cheddar (5% distinct, 60% in runs) and MTV Live (9%, 91%) qualify. Re-air blocks on NHL Network (40%, 30%), GSN (64%, 20%) and Big Ten (27%, 42%) do not. A placeholder never beats a real schedule for the same channel: `Nosey.us2` has a placeholder in TX, so the workflow selects `plex.tv.Nosey.plex` and proposes that mapping. Seven rows are placeholder-only and are reported as such.

**Deduplication.** Each id appears once in the merged guide and takes its whole schedule from one source, the highest-priority guide with a real listing. Schedules are never interleaved, and duplicate programmes (same channel and start) are dropped. Distinct ids are never merged, so East/West, country and time-shifted channels stay separate.

**Cross-guide tie-break.** Candidates that share an `identity()`, or that share a display name across guides with opaque ids (Samsung `USBA…`, Roku hashes), go to the highest-priority guide. This applies only when no two candidates differ in country tag or edition marker, and the usual review checks still run on the winner. This removed the five ambiguities Samsung caused before.

**Stream origin.** Hosts that name a non-US playout region are recorded as `origin_region`. Examples are `samsung-au`, `samsunguk`, `rakuten-gb`, `-au.samsung.wurl.tv` and `…emea…`. 32 playlist entries have one. A mapping for such an entry is proposed only with a Confirmed validation. The report lists available schedules on these origins that have not been confirmed (20), and approved mappings on them (8: `AreWeThereYet.us@SD`, `DealorNoDeal.us@SD`, `FearFactor.us@US`, `MadeInHollywood.us@SD`, `PeopleAreAwesome.us@SD`, `TrueCrimeNow.us@SD`, `WipeoutXtra.us@SD`, `YuGiOh.us@SD`). Those eight are kept but should be revalidated.

**Persistent mappings** in `epg-mappings.json` are revalidated on every run with the existing rules. Names, aliases, target, listings and method must still agree, and a Failed validation blocks approval. New candidates go to `report.json` under `proposed_mappings`, in the `epg-mappings.json` format. They are never written automatically, and none are proposed while any guide is unusable.

### Before and after

Same guide files (TX and PLEX1 fetched 2026-12-19 15:26 UTC, Samsung US 15:27 UTC), listings for 2026-12-19, 465 distinct ids (the playlist now carries 494 entries with 480 distinct ids over 484 non-empty tvg-ids):

| Run | Available | Ambiguous | Placeholder flagged | Confirmed | Approved mappings |
|---|---:|---:|---:|---:|---:|
| `37747e7`, TX + PLEX1 | 180 | 0 | — | 4 | 95 |
| `37747e7`, TX + PLEX1 + Samsung | 202 | 5 | — | 4 | 95 |
| Workflow, TX + PLEX1 | 180 | 0 | 7 | 4 | 95 |
| Workflow, TX + PLEX1 + Samsung (`--experimental`) | 204 | 0 | 7 | 7 | 95 |

The workflow changed one TX + PLEX1 row: `Nosey.us2` moved from its TX placeholder to the Plex schedule. With Samsung, the tie-break recovered `AntiquesRoadshowUK.us@SD` and `PowerNationTV.us@SD`.

### Samsung TV Plus validation

Samsung served 24 ids, net +24 against the same baseline, all display-name matches. Twelve were captured at 15:31 UTC, questionable mappings first. Records are in `epg-validation.json` (source `SAMSUNG_US`).

| tvg-id | Listed | Observed | Result |
|---|---|---|---|
| `Localish.us@SD` | The Magnificent Mile Lights Festival | Chicago rooftop light-switch ceremony | Confirmed |
| `NBCLXHome.us@HD` | Open House NYC | "Open House" on-screen branding | Confirmed |
| `SamsungWildlife.us@SD` | Second Chance Pets | "Second Chance Pets" logo | Confirmed |
| `Survivor.us@SD` | Survivor: Tubby Lunchbox | Survivor-branded footage; Samsung NZ origin | Likely |
| `DryBarComedyPlus.us@SD` | Paul Morrissey (stand-up) | Stand-up set, performer not identified; Samsung AU origin | Likely |
| `HollyWire.us@SD` | Celebrity Interviews | HollyWire celebrity question wheel | Likely |
| `WorldPokerTour.us@US` | Professional Poker Tour | WPT table and graphics; generic listing title | Likely |
| `Hungry.us@SD` | Pati's Mexican Table | Mexican food segment | Likely |
| `OutsideTV.us@SD` | Race Across the World | Backpacker in a terminal | Likely |
| `OuterSphere.us@SD` | Dinocroc vs. Supergator | Domestic interior, not identifying | Inconclusive |
| `Clarity4K.us@SD` | Animal Empires | No playback (geo-blocked) | Inconclusive |
| `CheddarNews.us@SD` | NYC Revealed | Consistent now, but failed at 15:02 against the same schedule | Inconclusive |

None failed. **Recommendation:** keep Samsung TV Plus US as an opt-in source for now and propose its mappings one by one. Do not make it a default yet, for three reasons. Every match is name-only. Its guide only reaches about 11 hours ahead, so it needs refreshes at least every 3 hours. Two of the twelve sampled streams play AU and NZ feeds, where regional alignment is unproven. Promote it to default after Part 4 reporting tracks its freshness across several runs, or once a second capture at a programme boundary confirms the Likely rows. Adding it changes no playlist ids by itself, because only approved mappings are applied.

### Limitations

- The placeholder thresholds and origin patterns were tuned on this playlist and these guides.
- Origin detection only covers hosts that name a region. A Rakuten host without one (`lds-timeline-rakuten`) is not flagged.
- Validation uses single frames, and 25 pairs have been checked in total.
- Part 3 external time was about 5.6 of the 15 minutes allowed.

## Reporting and mapping review · 19 December 2026

Each `epg_refresh.py` run now writes `review/report.md`, a human-readable report, next to `report.json`. From the second run on, it also writes `report.previous.json`, the run being compared against. Two quantities are kept apart throughout. **Available** means a selected guide lists a titled programme for the channel that day; it says nothing about accuracy. **Verified** means playback validation classed the channel's current target as Confirmed. The report sections are:

- **Headline:** available (real versus placeholder), verified, and unresolved.
- **Coverage by source:** health, listing horizon, upcoming channels and placeholders per guide, plus how many available and Confirmed channels each guide serves.
- **Programme availability:** counts by resolution method, and matches without listings.
- **Playback validation confidence:** Confirmed, Likely, Inconclusive, Failed and Unverified among available channels, plus available schedules on non-US playout origins that are not yet confirmed.
- **Mappings:** stored and revalidated, approved by review (pending deployment), suspended, rejected during revalidation (with reasons), rejected by review, deferred, and new proposals.
- **Guide health:** unusable sources and why, such as stale, empty, malformed or unavailable.
- **Placeholder schedules:** each channel whose only listing is a placeholder.
- **Unresolved channels:** unmatched and weak counts, by provider and by playlist group.
- **Changes since the previous run:** availability, Confirmed and unmatched counts; newly available or lost channels; target and method changes; suspension changes; source status changes.

`checker.py` prints the same mapping split: revalidated (stored / pending), suspended and revalidation rejections.

**Mapping states.** A stored mapping is applied only when the target, listings, names, aliases and method still agree and playback has not Failed. Otherwise it is a *revalidation rejection*, and the report says why. An exact-method self-mapping (target equals the playlist tvg-id) is not refused for its method: it changes nothing. A mapping whose stream comes from a non-US playout origin is *suspended* until playback is Confirmed for that target. Suspension and rejection are computed on every run from `epg-validation.json` and the stream URL. `epg-mappings.json` is never edited, so new evidence lifts a suspension automatically.

**Foreign-origin revalidation.** Two capture rounds were taken at 15:47 and 16:01 UTC, spanning listed boundaries at 15:55 and 16:00:

| tvg-id | Origin | Listed | Observed | Result | Mapping |
|---|---|---|---|---|---|
| `DealorNoDeal.us@SD` | Samsung AU | Deal or No Deal USA | US set in both captures | Confirmed | Applied |
| `TrueCrimeNow.us@SD` | Samsung AU | True Crime Now (placeholder) | Octopus footage, then a Paul-the-Octopus World Cup story | Failed | Not revalidated |
| `MadeInHollywood.us@SD` | Samsung NZ | Named films from 16:00 | Bob Marley biopic feature, then a "#4" countdown | Inconclusive | Suspended |
| `YuGiOh.us@SD` | Rakuten GB | Yu-Gi-Oh! episodes | Yu-Gi-Oh!, then a German/English break card | Likely | Suspended |
| `FearFactor.us@US` | Samsung AU | Fear Factor 2.0 USA | Stunts, then a Banijay break bumper; edition unknown | Likely | Suspended |
| `WipeoutXtra.us@SD` | Samsung AU | Total Wipeout UK | Wipeout footage; edition unknown | Likely | Suspended |
| `PeopleAreAwesome.us@SD` | Samsung AU | Exhibition Awesome | Viral stunt clips | Likely | Suspended |
| `AreWeThereYet.us@SD` | Samsung UK | Are We There Yet? | Sitcom scenes; episodes unknown | Likely | Suspended |

Stored mappings: 88 applied, 6 suspended, 2 not revalidated (`MediasetItalia.it@USA` and `TrueCrimeNow.us@SD`, both Failed). External time was about 14 of the 15 minutes allowed.

**Proposal review.** The 36 proposals were reviewed individually and recorded in `epg-mapping-decisions.json`. The criteria were channel-identity evidence (a normalized id, or an exact display name plus id-prefix agreement, with name differences no more than cosmetic) and regional compatibility (no non-US playout origin, or Confirmed playback for that target).

- Approved, 13, all Plex: `AMCenEspanol.us@SD`, `AnimationPlus.us@SD`, `AntiquesRoadshowUK.us@SD`, `CineRomantico.us@SD`, `DocumentaryPlus.us@US`, `FilmRiseWestern.us@SD`, `Journy.us@SD`, `NashBridges.us@SD`, `PBSAntiquesRoadshow.us@SD`, `RealWild.uk@SD`, `RuntimeEspanol.us@SD`, `TMZ.us@SD`, `Wired2FishTV.us@SD`.
- Rejected, 1: `ClassicCinema.us@SD`, a generic name on a 240p, not-24/7 restream.
- Deferred, 22: every Samsung-target match, because Samsung stays experimental and the matches are name-only. Localish, NBC LX Home and Samsung Wild Life are Confirmed and come first if Samsung is promoted.

**Where approvals take effect.** `epg_refresh.py` applies the 13 approvals to `review/review.m3u` and `review/guide.xml.gz`, after the same revalidation as stored mappings. The production path, `checker.py --apply-epg-map`, reads only `epg-mappings.json` and applies none of them. They reach production only when `review/epg-mappings.json` is copied over `epg-mappings.json` at deployment (see Operations and deployment).

## Operations and deployment · 19 December 2026

Production is `us-filtered-houston.m3u` and `epg/epg-mappings.json`. Everything else is review tooling. `epg_refresh.py` and `checker.py --apply-epg-map` apply the same revalidation, suspension and rejection rules: on the same guides, `checker.py --apply-epg-map` over a deployed playlist reproduces `epg/review/review.m3u` id for id.

**Default configuration.** TX (primary) and PLEX1 are enabled. Samsung TV Plus US is experimental and used only with `--experimental`. Never deploy a playlist from an `--experimental` run, because its header adds the Samsung guide, which is not approved for production.

**When to refresh.** This project is run by hand, so nothing is scheduled. Kick off a refresh whenever you work on the playlist, and always before reviewing mappings or deploying:

```sh
python3 epg/epg_refresh.py
```

A guide is downloaded again only when its cached copy is more than 6 hours old (`refresh_hours`), so running it often costs nothing. After a gap of days, the first run downloads both guides, about 52 MB. If a download fails or is unhealthy, the last known good guide is kept and the run exits 1. If two runs start together, the second exits 3 and does nothing. A refresh only writes `epg/review/` and `epg/.epg-cache/`. It never changes the production playlist or `epg/epg-mappings.json`; deployment is a separate, deliberate step. If the project ever moves to unattended runs, a launchd or cron job running the same command at 00:17, 06:17, 12:17 and 18:17 is enough, because the lock and cache handling already cover overlap and failures.

**Routine checks.**

| Command | Purpose |
|---|---|
| `python3 epg/epg_refresh.py --dry-run` | Health and coverage from cache; writes nothing. |
| `python3 epg/epg_refresh.py --offline` | Rebuild `epg/review/` from cache without network. |
| `less epg/review/report.md` | Read the headline, guide health, mapping states and changes since the last run. |
| `python3 -m unittest discover -s epg/tests` | Full test suite; run after any code or config change. |
| `shasum us-filtered-houston.m3u epg/epg-mappings.json` | Record production checksums before and after a deployment. |

**Troubleshooting by exit status.**

- `0`: every selected guide is healthy.
- `1`: degraded. `report.md` › Guide health names the source and reason (`stale`, `empty`, `malformed`, `unavailable`). The last good cache is kept, stored mappings whose target guide is missing are *held* (their deployed ids are kept, not reverted), and no proposals are made. Do not deploy from a degraded run. If a source stays stale for a day, check its URL in a browser and, if it has moved, update `epg-sources.json`.
- `2`: no usable guide. The review playlist keeps every id unchanged. Check network access and `epg/.epg-cache/`.
- A corrupt cache can be cleared with `rm -rf epg/.epg-cache/<NAME>.*`. The next online run downloads it again.

**Approving a mapping.**

1. Find the candidate in `report.md` › Mappings › Proposed, or in `report.json` › `proposed_mappings`.
2. Check identity (normalized id, or exact display name plus id-prefix agreement) and region (no non-US origin, or Confirmed playback). For a playback check, record the result in `epg-validation.json` with status, target, guide, observed, captured and note.
3. Record the decision in `epg/epg-mapping-decisions.json` as `approve`, `reject` or `defer`, with a reason.
4. Re-run `python3 epg/epg_refresh.py`. The approval appears under *approved by review* and in `epg/review/epg-mappings.json` only if it revalidates.

**Suspension and rejection** need no file edits. A mapping on a non-US playout origin stays suspended until `epg-validation.json` has a Confirmed record for its target. A Failed record, or a change in target, listings, names, aliases or method, marks it a *revalidation rejection*, and the next `review/epg-mappings.json` drops Failed and rejected entries. Either way the entry keeps or regains its original id. To lift a suspension, add the Confirmed record and re-run. To withdraw an approved mapping, add a `reject` decision or a Failed record and re-run.

**Reading coverage.** *Available* (a titled programme exists for the id that day) is not *verified* (playback Confirmed). Report the two separately. A placeholder schedule counts as available but carries no programme information. *Held* rows mean an outage, not a bad mapping.

**Deployment.** Only these two files change:

- `us-filtered-houston.m3u`: tvg-ids of 101 entries change. Entry count, order, names, URLs, other attributes and the `x-tvg-url` header are unchanged.
- `epg/epg-mappings.json` (at the root before the reorganization): 107 entries. That is the 96 stored mappings, plus the 13 approved, minus `MediasetItalia.it@USA` and `TrueCrimeNow.us@SD` (Failed). The six suspended foreign-origin mappings stay in the file and stay unapplied.

Steps:

1. Run `python3 epg/epg_refresh.py` online without `--experimental`, and require exit 0.
2. Read `report.md`. Confirm that no guide is unusable, nothing is held, and the mapping counts are as expected.
3. Record checksums with `shasum us-filtered-houston.m3u epg/epg-mappings.json > /tmp/predeploy.sha`, and tag the commit with `git tag epg-predeploy-YYYYMMDD`.
4. Run `cp epg/review/review.m3u us-filtered-houston.m3u` and `cp epg/review/epg-mappings.json epg/epg-mappings.json`.
5. Check `git diff --stat`, which should show only those two files. Every changed line in `git diff us-filtered-houston.m3u` should differ only in its `tvg-id` value.
6. Commit, then publish the playlist the usual way.
7. Re-run `python3 epg/epg_refresh.py --offline`. `epg/review/review.m3u` and `epg/review/epg-mappings.json` must be byte-identical to the deployed files.

**Rollback.** The deployment is commit `64c7281`, tagged beforehand as `epg-predeploy-20261219`. Merge `8b09fe5` then brought in the GitHub commits, which removed the logo from one NBC News NOW entry (`tvg-chno="551"`), the same line the deployment re-ids. So `git revert 64c7281` now stops with a conflict on that line. Roll back by restoring both files from the tag and re-applying that one remote edit:

```sh
git checkout epg-predeploy-20261219 -- us-filtered-houston.m3u
git show epg-predeploy-20261219:epg-mappings.json > epg/epg-mappings.json   # the tag predates epg/
sed -i '' '/tvg-chno="551"/s| tvg-logo="https://i.imgur.com/JZt2qh5.png"||' us-filtered-houston.m3u
shasum us-filtered-houston.m3u epg/epg-mappings.json
#   401d1de2fc2054cb3113e7ba623c7a88b86f6a27  us-filtered-houston.m3u
#   c87c4b3710af15f250bab88417f75496f959fd29  epg/epg-mappings.json
git commit -m "Roll back EPG deployment" -- us-filtered-houston.m3u epg/epg-mappings.json
```

Only change channel 551. The second NBC News NOW entry keeps the same logo URL. This was rehearsed on the merged history, and again after the move to `epg/`. The rollback changed exactly 101 lines, each only in its `tvg-id`, and kept all 470 URLs in order, the remote logo removal and the 470 header count. The expected checksums above hold only while no later commit changes these files. After a later change, restore from the tag and re-apply every later edit that is not part of the EPG deployment, or revert the later commits first.

A rollback needs no change to the tooling. After a rollback, `epg_refresh.py` again proposes the deployed ids in `epg/review/`, because the 13 approvals and the revalidated stored mappings still apply. That is expected, and production stays rolled back until the copy step is repeated. Before any future deployment, tag the pre-deployment commit and record checksums, as in the steps above.

**Client compatibility.** None of this has been confirmed in a player.

- The header lists two guide URLs separated by commas. Clients differ in how they handle this. A client that reads only the first URL loses the Plex-sourced listings (90 guide channels serving 103 playlist ids). For such clients, add PLEX1 by hand.
- Guide size is the bigger risk. Measured on 19 December 2026, TX is 46.7 MB compressed and 414 MB uncompressed for 5,541 channels, of which the playlist uses 77. PLEX1 is 4.9 MB compressed and 51 MB uncompressed. Low-memory players and streaming sticks may time out or refuse to load TX.
- Some ids from both guides contain `&`, backticks, curly apostrophes or accented letters (``plex.tv.Women`s.Sports.Network.plex``, `Bon.Appétit.TV.us2`). Clients that match ids byte for byte handle them. Clients that normalize ids may not, and a missing guide is the only effect.
- Clients that key favourites, recordings or channel history by tvg-id lost those for the 101 entries changed by the deployment, and will again after a rollback.
- Samsung ids are opaque (`USBA…`). This is another reason not to deploy Samsung mappings until they are reviewed.

**A single merged guide (proposal, not implemented).** `epg/review/guide.xml.gz` holds only the 165 channels the playlist uses: 1.1 MB compressed and 11 MB uncompressed, about 2% of the two source downloads. Hosting it behind one `x-tvg-url` would remove the multi-URL question and the size risk. It would also need a refresh and upload at least daily, which this hand-run project does not do, so the hosted guide would age between sessions. Publishing it needs your approval, because it is generated output. The safest form is a guide built from the production playlist (`python3 epg/epg_refresh.py us-filtered-houston.m3u`), published by a reviewed step, for example as a GitHub release asset or on a separate branch, and never on `main` automatically. Do this only if the player test below shows that the two-URL header is a problem.

**Testing in a player.**

1. Add `https://raw.githubusercontent.com/cman18/streaming/main/us-filtered-houston.m3u` as a playlist. Check that the channel count is 470.
2. Leave the EPG source blank or set to "from playlist", and refresh the guide. Note whether the player loaded one URL or both, and how long it took.
3. Spot-check one channel of each kind:
   - TX exact: `KUHT-DT.us_locals1`, PBS 8 Houston.
   - Plex mapping: `plex.tv.NBC.News.NOW.plex`, NBC News NOW channel 551.
   - Recent approval: TMZ.
   - Suspended: Deal or No Deal, applied; Yu-Gi-Oh!, which should have no guide.
4. If Plex channels show no guide, add `https://epgshare01.online/epgshare01/epg_ripper_PLEX1.xml.gz` as a second EPG source. If TX fails to load, test the merged guide from a local file: copy `epg/review/guide.xml.gz` to the device or serve it with `python3 -m http.server -d epg/review 8000`, and use `http://<mac-ip>:8000/guide.xml.gz` as the EPG URL.
5. Record the player, its version and the results in this document before claiming compatibility.

## Regeneration and review

Prefer `python3 epg/epg_refresh.py` (above). The manual audit below still works, run from the repository root with current guide files. Omit the second guide for a primary-only audit. Omit the date for today's UTC date.

```sh
python3 checker.py us-filtered-houston.m3u --epg-only \
  --epg /tmp/epg/TX.xml.gz --epg /tmp/epg/PLEX1.xml.gz \
  --epg-day 20261218 --epg-map-out /tmp/coverage.json
```

1. Start with the original source ID and full display name. Preserve existing corrections for unchanged streams. Exact IDs take priority. Compare normalized IDs and all display aliases, retaining collisions. Normalize case, separators, country and quality labels. Preserve plus signs and edition markers. Treat unsupported qualifiers, short aliases and conflicting labels cautiously. Unique prefixes are suggestions only.
2. Prefer primary identities. Search fallback guides together for unresolved IDs or missing listings. Inspect JSON candidates, aliases, selected source, listing status and name agreement. Check entries without IDs separately.
3. Maintain `epg/epg-mappings.json` by original ID. Record the verified `target`, sorted original playlist `names` and sorted XMLTV `aliases`. Require evidence for the same edition and dated listings. Never copy an entire diagnostics report over this file. A mapping is eligible only if fresh resolution, names, aliases and listings still agree. A stored target with `approved: false` requires review. Retain the previous corrected ID pending review.
4. Add `--apply-epg-map -o /tmp/review.m3u` to the command on staged input. Only eligible mappings are written. Compare against production before publishing. Keep `--epg-only` for this operation so stream validation, pruning and renumbering do not run.
