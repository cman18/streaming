# Searched sources

Sources already searched in previous runs. **Skip anything listed here on subsequent searches** unless re-checking a specific gap. Append every *new* source consulted at the end of a run, before finishing.

| Source | What it provided | Last used | Status |
|---|---|---|---|
| iptv-org `streams.json` (github.com/iptv-org/iptv) | Primary harvest — 19,080-row pool; 27 feeds applied (ch 544–570) | 2026-12-17 | Exhausted |
| iptv-org approved add request #41312 (USA Network East) | USA 5 feed | 2026-08-29 | Exhausted |
| iptv-org discussion #1500 | USA 6 candidate | 2026-08-29 | Exhausted |
| Pluto TV (`jmp2.uk/plu-*`) | CBS News 24/7, DAZN Combat/Darts/Heldinnen | 2026-12-17 | Exhausted |
| Amagi/Vizio FAST (`*.amagi.tv`) | NHL Network, FOX 5 Atlanta, FOX Live Now | 2026-12-17 | Exhausted |
| Turner CDN (`turnerlive.warnermediacdn.com`) | TNT East/West — both geo-blocked | 2026-12-17 | Open: still hunt a working US TNT alternative |
| Sky Sports candidate pool (12 URLs) | 0 live — family dropped | 2026-12-17 | Exhausted (keep dropped) |
| Round-2 harvest from `streams.json` (19,019-row pool) | 22 feeds applied (ch 570–591) | 2026-12-19 | Exhausted |
| Pluto TV (`jmp2.uk/plu-*`, 7 live URLs) | Golazo Network, MLB, DAZN Ringside, DAZN TV, Sky Sport Max, Sky Sport Moto GP, UFC | 2026-12-19 | Exhausted |
| beIN Sports Xtra edge (`edge01.cdn.omxx.net`, 4 URLs) | beIN Sports 1 France, beIN Sports Xtra 1 (+ 2 dupes) | 2026-12-19 | Exhausted |
| Tubi live manifests (`live-manifest.production-public.tubi.io`) | FOX Sports en Espanol, NBA FAST Channel | 2026-12-19 | Exhausted |
| CloudFront direct FAST (`d1jzu95oc8fgt3`, `d3pnbvng3bx2nj`, `d7vulbd7rxo7j`, `dzz957bqk62e8`) | FOX Sports, TSN The Ocho, Yahoo! Sports Network, NASCAR Channel | 2026-12-19 | Exhausted |
| Amagi/Vizio FAST (round 3: `ttc-tennischannelus-firetv`, `amg19223-*` GolfPass/NBA) | T2 Tennis Channel, GolfPass, The NBA Channel | 2026-12-19 | Exhausted |
| yupptv on SoFast (`streams2.sofast.tv`) | Cricket Gold | 2026-12-19 | Exhausted |
| Regional/odd hosts (`dash4.antik.sk`, `stream1.antenaplay.ro`, `181.78.79.131:8000`) | Golf Channel, NHL AntenaPlay, TNT Sports Premium ArgentinaHD | 2026-12-19 | Exhausted |

| iptv-org issues #53080, #53935, #54336, #51013, #61178, #45156 (USA Network variants) | East ×3 (all dupes), West (108.181.20.255), LatAm (dupe), report of dead 190.11.225.124 | 2026-12-19 | Exhausted |
| BortKnox/norcaljohnny gist (usa-tv-next.m3u) | tvpass.org/live/USANetworkEast/sd (SD candidate, provider ID) | 2026-12-19 | Exhausted |
| Arkina1234/IPTV cable.m3u | tvnow.best URL with embedded credentials — skipped | 2026-12-19 | Exhausted (credential URL rejected) |
| CODERX24/tv USANETWORK.m3u8 | 7aser96.statics-cdnvice.com (dupe) | 2026-12-19 | Exhausted |
| iptvcat.net USA Network | 1 proxy URL (list.iptvcat.net redirect to cdnbarinas dupe) | 2026-12-19 | Exhausted |
| ktpm489/IPTV-2 North_America/USA.m3u8 | No USA Network entry | 2026-12-19 | Exhausted |
| M3UCurator/IPTV, slmans313/IPTV, Free-IPTV/Countries, tonkiang.us | HTTP 403/451 on all four | 2026-12-19 | Blocked |
| Free-TV/IPTV playlist_usa.m3u8 | No USA Network entry | 2026-12-19 | Exhausted |
| flossy07/FlossyIPTV1 USAIPTV.txt | Wowza session-token URL — stale, skipped | 2026-12-19 | Exhausted |
| smgrey/Countries 04_Usa_TV.m3u | No USA Network entry | 2026-12-19 | Exhausted |
| golubot/Free-IPTV US01_USA.m3u | `cdnak19.cast4u.info/channels/4/10804.m3u8` labeled "USA" — new candidate ch 602 | 2026-12-19 | Exhausted |
| shovo127/IPTV-By-Shovo USA.m3u | 404 | 2026-12-19 | Blocked |
| Romaxa55/world_ip_tv en_US.m3u | 404 | 2026-12-19 | Blocked |

| olivergiangvu/IPTV updated_usa_tv.m3u | `fl2.moveonjoy.com` East feed, source tvg-id="USA.Network.-.East.Feed.us" | 2026-12-19 | Exhausted |
| CurtisColby/704477172f8d5a1e1348d5a69f6b39be gist | `40.160.24.55/USA_NETWORK` (1080p East) + `40.160.24.55/USA_NETWORK_WEST` (1080p West); source had stub "NET.id" replaced with @East/@West | 2026-12-19 | Exhausted |
| iptv-org issue #44922 (Add: USA Network) | `gpuserver5.tier1streams.com/USA_NETWORK/index.m3u8`, tvg-id="USANetwork.us", approved + committed 2026-07-15 | 2026-12-19 | Exhausted |
| iptv-org issue #53077 (Report: USA Network East) | `4.30.180.36:8420` confirmed laggy, removed from iptv-org; ch 594 kept as candidate | 2026-12-19 | Exhausted |

## Open gaps worth re-searching

- ~~A working **US TNT Sports** feed~~ → round 3 closed it with **TNT Sports Premium ArgentinaHD** (`181.78.79.131:8000/play/a0q9`, raw MPEG-TS, not HLS; the only survivor of round 3).
- ~~Additional **FOX Sports** variants~~ → **FOX Sports** (CloudFront) and **Fox Sports en Espanol** (Tubi) added.
- A second distinct **NHL** feed → **NHL AntenaPlay** added, but the existing entry is still a third copy of the same `nhl-firetv.amagi.tv` stream; only a *US* NHL feed would fully close this.
- **Dead families with no alternative in `streams.json`** (403/404/timeout everywhere): Sky Sport News/Top Event/Mix/F1/Golf (single host `94.130.48.67:8042`), Olympic Channel(s), ESPN 3/4 HD, ESPN 3/4 Latin America, ESPN Deportes HD, Marquee Sports Network, TNT Sports Premium HD, Arena Sport 1, Azteca Deportes, Fox Sports 2.
- **USA Network West** (`108.181.20.255:27347/livehttpplay?channel_id=23112`) added as ch 600; TX EPG `USA.Network.HD.(Pacific).us2` is a probable but unverified match.
- **USA Network TVPass SD** (`tvpass.org/live/USANetworkEast/sd`) added as ch 601; tvpass provider-specific ID, no XMLTV match attempted.
- **USA Network moveonjoy** (`fl2.moveonjoy.com/USA_Network/index.m3u8`) added as ch 603; source tvg-id "USA.Network.-.East.Feed.us" kept as-is.
- **USA Network tier1streams** (`gpuserver5.tier1streams.com/USA_NETWORK/index.m3u8`) added as ch 604; iptv-org approved #44922.
- **USA Network East/West 40.160.24.55** (`40.160.24.55/USA_NETWORK` + `USA_NETWORK_WEST`) added as ch 605–606 (1080p); CurtisColby gist source.
- ch 594 (`4.30.180.36:8420`) flagged laggy by iptv-org #53077; kept as candidate, needs playback check.
- Dead: `190.11.225.124:5000/live/usa_hd/playlist.m3u8` — iptv-org issue #53080 confirmed not loading; do not add.