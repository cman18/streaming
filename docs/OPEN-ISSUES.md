# Open issues

Outstanding work and known limitations. Remove an item when it is done and record it in [HISTORY.md](HISTORY.md).

| Issue | Status | Notes |
|---|---|---|
| Fox Deportes mapping proposal | waiting for review | `FoxDeportes.us` to `Fox.Deportes.HD.us2` (TX, normalized id). Approve or reject in `epg/epg-mapping-decisions.json`. |
| Guide coverage for the 24 round-2 sports channels | known gap | Only Fox Deportes matches. 9 have no tvg-id. Golf Channel (.cz) and Cricket Gold (.au) need regional evidence before any mapping. |
| Player compatibility | not tested | Run the player test steps in [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md) and record the results. Some players may read only the first guide URL. |
| Single merged guide | proposal | 1.1 MB instead of 51.6 MB of source guides. Hosting it needs approval and regular refreshes. |
| Low playback verification | known limitation | 5 of 179 available ids are Confirmed. Add checks to `epg/epg-validation.json` over time. |
| Samsung TV Plus guide | experimental | 22 mappings deferred. Promote only after repeated healthy runs and more Confirmed checks. |
| NBC News NOW duplicate id | known limitation | Two entries share one target, so a deployed playlist shows 464 distinct ids instead of 465. |
| Old branches | cleanup | `epg-validation`, `epg-reorg` and `search-sports-round2` are fully merged into `main` and can be deleted. |
