# Houston Streaming Playlist

> AI agents: read [AGENTS.md](AGENTS.md) first.

A curated extended M3U playlist centered on Houston-area local television, U.S. sports, and supporting news, weather, business, culture, and free ad-supported streaming channels.

The main playlist is [`us-main.m3u`](./us-main.m3u). It can be opened by IPTV applications and media players that support extended M3U playlists and HLS streams.

## Commands

Run from the repository root. Nothing runs on a schedule.

| Command | What it does |
| --- | --- |
| `python3 search/pipeline.py run channel01 15` | Searches the web for new feeds (channel list and minutes are optional). On its own git branch it drops duplicates, tests every stream, and adds the live ones to `us-main.m3u` in guide order: USA Network first (`tvg-chno` 1-19), then NBCSN (20-39), then other sports (40-99). Your checkout is not changed; review `search/runs/<run>/report.md`. |
| `python3 epg/epg_refresh.py` | Downloads the TV guides and writes `us-main.xml.gz` (the merged guide to use as a player's EPG URL) plus a review playlist and report in `epg/review/`. Add `--offline` to use cached guides or `--dry-run` to write nothing. |
| `python3 checker.py us-main.m3u -o /tmp/checked.m3u` | Tests every stream in the playlist and writes the live ones to a separate file. |
| `python3 -m unittest discover -s epg/tests` | Runs the test suite. |

Merging a search branch into `main` and pushing are separate steps that need the owner's approval.

## How this project works

- The playlist is hand-curated around Houston locals, US sports and free streaming channels.
- Players read it straight from GitHub, so whatever is on `main` is live.
- Everything is run by hand; nothing is scheduled.
- Two files are production: `us-main.m3u` and `epg/epg-mappings.json`. Changing either changes what players see, so changes need the owner's approval. The rules for working here are in [AGENTS.md](AGENTS.md).

## Use the playlist

Add this URL to your compatible player:

```text
https://raw.githubusercontent.com/cman18/streaming/main/us-main.m3u
```

You can also download the file and open it locally. The playlist header lists two XMLTV guides (the Texas guide and EPGShare's Plex guide), so players with EPG support can match schedule data by `tvg-id`. Some players read only the first guide URL; see [the EPG notes](epg/EPG-REVIEW.md#operations-and-deployment--19-december-2026) for testing steps.

## EPG workflow

Guide matching, mapping review and the guide refresh live in [`epg/`](epg/). Full documentation, including approval, deployment and rollback, is in [`epg/EPG-REVIEW.md`](epg/EPG-REVIEW.md). Run commands from the repository root:

```sh
python3 epg/epg_refresh.py                 # refresh guides and write a review playlist and report to epg/review/
python3 epg/epg_refresh.py --offline       # same, from cached guides only
python3 epg/epg_refresh.py --dry-run       # report from cache; writes nothing
python3 -m unittest discover -s epg/tests  # EPG test suite
```

Nothing runs on a schedule: run the refresh whenever you work on the playlist. Guides are downloaded only when the cache is over 6 hours old. A refresh never changes the production playlist or `epg/epg-mappings.json`. Copying reviewed output into production is a separate, manual step.

## Playlist format

The file uses the extended M3U format. A typical entry contains a metadata line followed by its stream URL:

```m3u
#EXTINF:-1 tvg-id="KUHT-DT.us_locals1" group-title="Houston Locals" tvg-chno="49" channel-number="49",PBS 8 Houston KUHT (1080p)
https://example.com/live/playlist.m3u8
```

Entries may include:

- `tvg-id` for EPG matching
- `tvg-logo` for channel artwork
- `group-title` for player categories
- `tvg-chno` and `channel-number` for ordering
- Resolution, trial, or geographic availability notes in the display name

## Repository contents

| File | Purpose |
| --- | --- |
| `us-main.m3u` | Primary channel playlist |
| `us-main.xml.gz` | Merged guide (XMLTV) for the playlist, written by `epg/epg_refresh.py`; use it as a player's EPG URL once hosted |
| `AGENTS.md`, `docs/` | Instructions for AI agents, project map, history and open issues; see [Documentation](#documentation) |
| `checker.py` | Stream checker: probes every URL and drops dead entries; also applies reviewed EPG mappings |
| `epg/` | EPG matching code, guide sources, mapping database, review decisions, playback validation records, tests and documentation |
| `m3u8.m3u` | A separate 424-entry playlist uploaded through GitHub |
| `USA-FEED-TRACKING.md` | Permanent numbering and status history for USA Network candidates |
| `search/` | Stream research: plans, prompts, swappable channel selections (`search/channels/`), the `run.sh` runner, harvest results, the searched-sources ledger and the USA Network watchlist |

Channels 570–593 are the round-2 sports block added on 2026-12-19 (24 channels; see [docs/HISTORY.md](docs/HISTORY.md)). Its EPG proposals live in `epg/epg-mapping-decisions.json`: UFC, Yahoo! Sports Network and DAZN Ringside are approved **and their tvg-ids are backfilled into the playlist**, so `epg_refresh.py` revalidates and applies them automatically; Cricket Gold is deferred pending regional evidence and remains the only decision keyed by channel number/name. `epg/tests/test_playlist.py` pins the playlist invariants: 494 entries, ascending unique `tvg-chno`, unique URLs.

## Documentation

| Document | Read it for |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Rules for AI agents: what not to change, worktrees, common commands |
| [docs/PROJECT-MAP.md](docs/PROJECT-MAP.md) | What every file and folder is for |
| [docs/OPEN-ISSUES.md](docs/OPEN-ISSUES.md) | Known problems and pending decisions |
| [docs/HISTORY.md](docs/HISTORY.md) | What changed, when and why, newest first |
| [epg/EPG-REVIEW.md](epg/EPG-REVIEW.md) | EPG matching, review, approval, deployment and rollback |
| [USA-FEED-TRACKING.md](USA-FEED-TRACKING.md) | USA Network feed numbering and status |

## Reliability notes

The playlist points to streams operated by third parties. Availability can change without notice, and some entries may be offline, geo-blocked, rate-limited, or restricted to certain networks or regions. Labels such as resolution and availability are descriptive and are not guarantees.

Some sources use unencrypted HTTP. Use the playlist only in environments where that is acceptable, and expect HTTPS-only players or networks to reject those entries.

## Contributing

When proposing a playlist change:

1. Confirm that the URL is a direct, playable stream and that you are permitted to access it.
2. Preserve the two-line `#EXTINF` plus stream URL structure.
3. Include accurate `tvg-id`, logo, group, channel number, and resolution metadata when known.
4. Avoid duplicate channels unless the entry is intentionally an alternate feed.
5. Do not reuse an existing USA Network feed number for a different URL; update the tracking or watchlist document when appropriate.
6. Clearly label feeds that are experimental, geo-blocked, or unreliable.

## Disclaimer

This repository is a playlist index and does not host or retransmit the referenced video streams. Stream availability, ownership, licensing, and permitted use are controlled by their respective providers. Users are responsible for complying with applicable laws, provider terms, and content restrictions.
