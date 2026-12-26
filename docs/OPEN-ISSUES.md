# Open issues

Outstanding work and known limitations. Remove an item when it is done and record it in [HISTORY.md](HISTORY.md).

| Issue | Status | Notes |
|---|---|---|
| TNT Sports feeds not found | open | The Turner CDN streams are geo-blocked from this machine, so a run cannot probe them. Find a US alternative (or a proxy) before the next sports run. |
| `claude` session limit | mitigated | The CLI exits 1 after one turn, so rounds fell back to `search/nvagent.py` (see HISTORY, 2026-12-23). Keep `nvagent` as the working path until sessions return. |
| Search providers | open | `search/searchback.py` has DuckDuckGo HTML, Bing and RSS. Consider adding Mojeek and DDG-lite when a run gets no usable results. |
| Fox Deportes mapping proposal | waiting for review | `FoxDeportes.us` to `Fox.Deportes.HD.us2` (TX, normalized id). Approve or reject in `epg/epg-mapping-decisions.json`. |
| Guide coverage for the 24 round-2 sports channels | known gap | Only Fox Deportes matched on the 2026-12-19 EPG pass. Proposals recorded in `epg/epg-mapping-decisions.json`: UFC, Yahoo! Sports Network and DAZN Ringside approved and their tvg-ids backfilled into the playlist (so `epg_refresh.py` applies them); Cricket Gold (`CricketGold.au`) and Golf Channel (`.cz`) deferred pending regional evidence. Cricket Gold is the only decision still keyed by channel number/name. 10 entries still have an empty tvg-id (chno 537, 539, 540, 571, 574, 577, 578, 582, 588, 589). |
| Player compatibility | not tested | Run the player test steps in [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md) and record the results. Some players may read only the first guide URL. |
| Single merged guide | proposal | 1.1 MB instead of 51.6 MB of source guides. Hosting it needs approval and regular refreshes. |
| Low playback verification | known limitation | 5 of 179 available ids are Confirmed. Add checks to `epg/epg-validation.json` over time. |
| Samsung TV Plus guide | experimental | 22 mappings deferred. Promote only after repeated healthy runs and more Confirmed checks. |
| Duplicate tvg-ids | known limitation | Four ids each serve two entries (`AWE.Plus.us2`, `Newsmax.TV.HD.us2`, `plex.tv.FIFA+.plex`, `plex.tv.NBC.News.NOW.plex`), so the deployed playlist shows 480 distinct ids over 484 non-empty tvg-id entries. `epg/tests/test_playlist.py` asserts URLs and channel numbers are unique, but ids deliberately are not. |
| `MMA-UFC.us` self-mapping rejected | investigate | Approved in decisions but fails revalidation with `guide aliases changed` on cached guides; check the alias drift before backfilling anything. |
| 15 stored keys absent from `m3u8.m3u` | decision needed | Keep, drop or redirect. |
| `Newsmax.TV.HD.us2` serves two streams | decision needed | 720p and HD share one tvg-id; consider per-channel ids. |
| Entries without tvg-id | known gap | 10 empty in the Houston playlist (see `USA-FEED-TRACKING.md`). |
| Player URL after rename | decision needed | Players load `https://raw.githubusercontent.com/cman18/streaming/main/us-filtered-houston.m3u`. After the rename that URL returns 404 once pushed. Options: keep a copy at the old name, or tell every player to switch to `.../main/us-main.m3u`. |
| Reelhouse shows a shared guide id on one channel only | fix pending in Reelhouse | Seen 2026-12-26: channel 3 had listings, channel 4 with the same `USA.Network.HD.us2` did not. Cause inferred (one channel per id); the app code has not been checked. Channels 1, 3, 4 and 6 share the id. |
| USA Network Latin America has no guide listings | known gap | Channels 2 and 5 (`USANetworkLatinAmerica.us@Panregional`). |
