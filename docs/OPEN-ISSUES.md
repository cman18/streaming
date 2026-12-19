# Open issues

Outstanding work and known limitations. Remove an item when it is done and record it in [HISTORY.md](HISTORY.md).

| Issue | Status | Notes |
|---|---|---|
| Merge and push `epg-reorg` | waiting for approval | The reorganization and these docs are not yet on `main`. |
| 24 new sports channels in the playlist | in progress (another agent, uncommitted) | Once committed, they need an EPG pass with `python3 epg/epg_refresh.py`; 9 have no tvg-id. |
| Broken link in `prompt.md` | waiting on the other agent | After the move to `epg/`, the link should be `epg/EPG-REVIEW.md`, or `../epg/EPG-REVIEW.md` once the file is in `search/`. The other agent's uncommitted change edits that line. |
| Player compatibility | not tested | Run the player test steps in [epg/EPG-REVIEW.md](../epg/EPG-REVIEW.md) and record the results. Some players may read only the first guide URL. |
| Single merged guide | proposal | 1.1 MB instead of 51.6 MB of source guides. Hosting it needs approval and regular refreshes. |
| Low playback verification | known limitation | 5 of 179 available ids are Confirmed. Add checks to `epg/epg-validation.json` over time. |
| Samsung TV Plus guide | experimental | 22 mappings deferred. Promote only after repeated healthy runs and more Confirmed checks. |
| NBC News NOW duplicate id | known limitation | Two entries share one target, so a deployed playlist shows 464 distinct ids instead of 465. |
| `epg-validation` branch | stale | Behind `main`. The other agent's checkout uses it. Delete it after their work lands. |
