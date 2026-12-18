# Feed review tables — 2026-08-29

**Found 27/15 new feeds** (11 US + 16 international), from 144 LIVE candidates in a 19,080-row `streams.json` harvest.
Probed with `probe_final.py` (Chrome UA, `curl --insecure -L`, nested-manifest expansion).

**Family coverage after this pass:** ESPN ✅ (2 US + 9 intl) · CBS Sports ✅ (2 new) · HLN ✅ (1) · DAZN ✅ (3) · TNT Sports ⚠️ (2 geo-blocked US + 3 LatAm) · FOX Sports ⚠️ (1 new) · NBCSN ✅ (existing only) · **Sky Sports ❌ (0/12 URLs live — recommend dropping)** · NHL Network ✅ (1).

---

## Outcome — applied 2026-12-17

All 27 feeds were appended to `us-filtered-houston.m3u` at `tvg-chno` **544–570** and re-verified in place.

- **27 / 27 new entries live** — none dropped by the checker.
- **Final whole-file check: 880 alive / 0 dead.** The 17 entries that flipped dead across earlier runs (`LBC Great Britain`, `FilAmTV`, `MotorTrend`, `Bravo`, `TNT Series LatAm`, `Hmong Star TV`, …) all returned HTTP 200 under `curl --max-time 30` + browser UA, i.e. they were false negatives from flaky IPTV hosts, not dead streams. `checker.py` now retries each failure (`-r/--retries`, default 2) and defaults to `-t 20`; with those settings the dead list is empty. **Always pass `--keep-numbers`** — without it the checker renumbers survivors 1…N and destroys the two-list channel layout.
- **Pluto HTTP 414 resolved:** the 4 `jmp2.uk` entries (CBS News 24/7, DAZN Combat, DAZN Darts, DAZN Heldinnen) failed because `checker.py` resolved relative variant URIs against the *pre-redirect* URL. `fetch()` now returns `(body, effective_url)` and both fetch sites in `check()` use it — Pluto streams pass.
- **NBC News NOW (ch 554)** keeps the harvest query string `?ads.xumo_channelId=99984003`; the truncated bare `/hls/master.m3u8` form is not the working URL. It is a **distinct** feed from the ch 369/354 entries (`d1si3n1st4nkgb.cloudfront.net/10502/88896001/…`) — different origin and different xumo id.
- **NHL Network (ch 551)** duplicates the existing ch 110/119 `nhl-firetv.amagi.tv` feed — no second distinct NHL feed exists in the harvest, so the duplicate was left in place.
- **TNT East/West (ch 549/550)** retained with `[Geo-blocked]` tags; only `TNT Latin America` (ch 565) serves real content from this network.

---

## US feeds

| Name | Slug | Stream URL or manifest | Coverage and variant | Potential overlap or correction | Source |
|---|---|---|---|---|---|
| ESPN (United States) HD | `espn-us-hd` | `http://85.237.89.160:9590/usa-s/ESPN-HD/index.m3u8` | 720p · US national · multi-sport | Same host as **ESPNU HD** (ch109/118, `ESPN-U-HD`) — distinct stream, distinct channel. | iptv-org `streams.json` |
| ESPN 2 HD | `espn2-us-hd` | `http://85.237.89.160:9590/usa-s/ESPN-2-HD/index.m3u8` | 720p · US national · multi-sport | New US ESPN variant; same single-host risk as ESPN/ESPNU. | iptv-org `streams.json` |
| CBS Sports Golazo Network | `cbs-golazo` | `https://dai.google.com/linear/hls/event/7f3Wv6f7QEKfQna22jHqLQ/master.m3u8` | 720p · Google/DAI linear · soccer-led CBS Sports feed | Complement to **CBS Sports HQ** (ch121/130); HQ is news/talk, Golazo is match highlights. | iptv-org `streams.json` |
| CBS News 24/7 | `cbs-news-247` | `https://jmp2.uk/plu-6350fdd266e9ea0007bedec5.m3u8` | 720p · Pluto TV linear · news | Many *local* CBS News 24/7 clones exist on `cbsn-*.cbsnstream.cbsnews.com` — this national Pluto feed supersedes them. | iptv-org `streams.json` (Pluto TV) |
| HLN | `hln` | `http://23.237.104.106:8080/USA_HLN/index.m3u8` | 1080p · US national · news/crime | **Only live HLN source found** (single point of failure). Category `News`, not `Sports`. | iptv-org `streams.json` |
| TNT (US East) | `tnt-us-east` | `https://turnerlive.warnermediacdn.com/hls/live/2023168/tnteast/slate/VIDEO_0_3564000.m3u8` | 720p · Turner CDN · US East feed | **[Geo-blocked]** from this network. Serves a slate loop outside the US; keep only if you want a placeholder. | iptv-org `streams.json` (Warner Bros. Discovery) |
| TNT (United States) West | `tnt-us-west` | `https://turnerlive.warnermediacdn.com/hls/live/2023170/tntwest/slate/VIDEO_0_3564000.m3u8` | 720p · Turner CDN · US West feed | **[Geo-blocked]**. Both US TNT feeds are geo-blocked → no working US TNT Sports feed in the pool. | iptv-org `streams.json` (Warner Bros. Discovery) |
| NHL Network | `nhl-network` | `https://nhl-firetv.amagi.tv/playlist.m3u8` | 1080p · Amagi FAST · hockey | Adjacent to TNT Sports (Turner NHL rights). Was absent from `live_all.txt`; confirmed LIVE on re-probe. | iptv-org `streams.json` (Amagi) |
| FOX Live Now | `fox-live-now` | `https://fox-foxnewsnow-vizio.amagi.tv/playlist.m3u8` | 1080p · Vizio/Amagi FAST · news | **FOX News Now** rebrand, not Fox Sports — fills the FOX family only loosely. | iptv-org `streams.json` (Vizio/Amagi) |
| FOX 5 Atlanta WAGA-TV | `fox5-atlanta` | `https://amg00488-foxdigital-fox5atlantawaga-vizious-3m41r.amagi.tv/playlist/amg00488-foxdigital-fox5atlantawaga-vizious/playlist.m3u8` | 1080p · Amagi/Vizio FAST · FOX network affiliate (Atlanta) | Network affiliate, not a Fox Sports feed. Same host family as **FOX 26 Houston KRIV** (ch101). | iptv-org `streams.json` (Vizio/Amagi) |
| NBC News NOW | `nbc-news-now` | `https://d1bl6tskrpq9ze.cloudfront.net/hls/master.m3u8` | 1080p · Cloudfront · NBC News 24/7 | News sibling of **NBC Sports NOW** (ch100, `d4whmvwm0rdvi.cloudfront.net`) — different Cloudfront origin, no URL collision. | iptv-org `streams.json` |

### Already in `us-filtered-houston.m3u` (no action, listed for completeness)

| Name | Channel | Note |
|---|---|---|
| NBC Sports NOW (1080p) | 100 / 919 | `d4whmvwm0rdvi.cloudfront.net/10007/99993008/…` — the NBCSN successor feed. |
| FOX 26 Houston KRIV (1080p) | 101 / 921 | `KRIV-DT.us_locals1`, Amagi. |
| Fox Sports 1 (720p) | 102 / 923 | `85.237.89.160:9590/usa-s/FOX-SPORTS-1/index.m3u8`. **Fox Sports has no other LIVE US feed.** |
| ESPNU HD (720p) | 109 / 118 | `85.237.89.160:9590/usa-s/ESPN-U-HD/index.m3u8`. |
| CBS Sports HQ | 121 / 961 | Pluto `plu-5e9f2c05172a0f0007db4786`. |

---

## International feeds

| Name | Slug | Stream URL or manifest | Coverage and variant | Potential overlap or correction | Source |
|---|---|---|---|---|---|
| ESPN (Brazil) | `espn-br` | `http://181.78.197.59:8000/play/a07z/index.m3u8` | 1080p · Brazil · Portuguese-language multi-sport | Adds a language US ESPN feeds lack. | iptv-org `streams.json` |
| ESPN 3 | `espn-3` | `http://181.78.197.59:8000/play/a081/index.m3u8` | 720p · Brazil · multi-sport | No US ESPN 3 equivalent. Empty category field in source. | iptv-org `streams.json` |
| ESPN 4 | `espn-4` | `http://181.78.197.59:8000/play/a07n/index.m3u8` | 1080p · Brazil · multi-sport | Distinct from **ESPN 4 Latin America** below (different host/origin). | iptv-org `streams.json` |
| ESPN 3 Latin America | `espn3-latam` | `http://38.250.174.39:8199/play/a01l/index.m3u8` | 1080p · LatAm · Spanish multi-sport | Same `38.250.174.39:8199` host as ESPN 4/6 LatAm and TNT Novelas — shared origin, different play code. | iptv-org `streams.json` |
| ESPN 4 Latin America | `espn4-latam` | `http://38.250.174.39:8199/play/a03i/index.m3u8` | 1080p · LatAm · Spanish | ⚠️ **Play-code collision:** `…/play/a03i/…` is also TNT Latin America's code on a different host (`45.171.64.30:6060`). | iptv-org `streams.json` |
| ESPN 5 Latin America | `espn5-latam` | `http://181.78.12.119:16123/play/ch19/index.m3u8` | 1080p · LatAm · Spanish | URL uses `/play/ch19/` (no `.m3u8` in path) — token may expire; watch closely. | iptv-org `streams.json` |
| ESPN 6 Latin America | `espn6-latam` | `http://38.250.174.39:8199/play/a01a/index.m3u8` | 1080p · LatAm · Spanish | Shares host with ESPN 3/4 LatAm and TNT Novelas. | iptv-org `streams.json` |
| ESPN Latin America Colombia | `espn-latam-co` | `http://181.78.211.244:8005/play/a08q/index.m3u8` | 1080p · Colombia · Spanish | Country variant of ESPN LatAm; separate host from the generic LatAm feeds. | iptv-org `streams.json` |
| ESPN Premium HD | `espn-premium` | `http://45.184.109.10/live/69393EAE6ADBC65A68F942022362A202/116.m3u8` | 1080p · premium/LatAm · tokenised URL | Token in path (`69393EAE…`) — highest expiry risk of all candidates. | iptv-org `streams.json` |
| Fox Sports News | `fox-sports-news` | `https://skynewsau-live-premium.akamaized.net/hls/live/2105307/foxsportsnews/live_1080p.m3u8` | 1080p · Akamai · Australia/Asia-Pacific news ticker | **Only Fox Sports-branded feed beyond FS1.** Satisfies FOX Sports partially; no US equivalent. | iptv-org `streams.json` |
| TNT Latin America | `tnt-latam` | `http://45.171.64.30:6060/play/a03i/index.m3u8` | 1080p · LatAm · Spanish entertainment/sport | Only usable TNT feed (both US TNT variants geo-blocked). `group-title` empty in source → default per metadata rule. | iptv-org `streams.json` |
| TNT Series Latin America | `tnt-series-latam` | `https://cdnbarinas.tvzamora.com/tntseries/index.m3u8` | 1080p · `cdnbarinas.tvzamora.com` · Spanish | Independent CDN (not the `38.250.174.39` host) — good redundancy for the TNT family. | iptv-org `streams.json` |
| TNT Novelas | `tnt-novelas` | `http://38.250.174.39:8199/play/a01k/index.m3u8` | 1080p · LatAm · telenovela | Genre sub-feed, not sport — include only if non-sport TNT variants are in scope. | iptv-org `streams.json` |
| DAZN Combat | `dazn-combat` | `https://jmp2.uk/plu-64d626ac9b414d000820e2fc.m3u8` | 684p · Pluto TV · MMA/boxing | **Lowest resolution in the pool (684p)**; Pluto host is stable but bitrate is low. | iptv-org `streams.json` (Pluto TV) |
| DAZN Darts x Pluto TV | `dazn-darts` | `https://jmp2.uk/plu-64b67f0424ade50008a3be17.m3u8` | 1080p · Pluto TV · darts | One of DAZN's only sports verticals on Pluto; no US DAZN feed exists. | iptv-org `streams.json` (Pluto TV) |
| DAZN Heldinnen x Pluto TV | `dazn-heldinnen` | `https://jmp2.uk/plu-64afe50c5dc16600087f3227.m3u8` | 1080p · Pluto TV · women's football | Same Pluto DAZN block as Darts/Combat — stable host family. | iptv-org `streams.json` (Pluto TV) |

---

## Open questions for approval

Status legend — ✅ resolved in the 2026-12-17 apply pass · ⏳ still open.

1. ✅ **Sky Sports = 0 feeds.** 12 candidate URLs probed, none LIVE → dropped; family stays out of the playlist. (Recommendation: keep it dropped.)
2. ✅ **TNT Sports** — both US feeds are geo-blocked slates, so they were added with a `[Geo-blocked]` tag (ch 549/550) and the family counts via **TNT Latin America** (ch 565). ⏳ *A US TNT alternative is still worth hunting.*
3. ⏳ **FOX Sports** — only Fox Sports 1 (existing ch 102) + Fox Sports News (ch 564). Accept, or hunt more variants?
4. ✅ **NHL Network** — LIVE, added at ch 551. Note: it is a third copy of `nhl-firetv.amagi.tv` (existing ch 110/119) and no second distinct NHL feed exists in the harvest.
5. ✅ **Geo-blocked / `[Not 24/7]` entries** — included, with the tag kept in the channel name.
6. ⏳ **Duplicate block in `us-filtered-houston.m3u`** — lines ~2–60 and ~919–975 repeat the same sports entries under different channel numbers (100–128 vs 109–137). Duplicate-URL audit: **411 URLs appear more than once**. Intentional two-list layout, or remove one block?
7. ✅ **URLs without `.m3u8`** (`/play/a03i`, tokenised `69393EAE…/116.m3u8`, `/play/ch19/`) — all three were checked and all are LIVE, so all were kept.
8. ✅ **Empty `group-title`** — defaulted per `prompt.md` metadata rule: LatAm ESPN/TNT sport feeds → `Sports`, TNT Novelas → `Series`, FOX 5 Atlanta → `General`.
9. ✅ **New channel numbers** — appended at **544–570** with `--keep-numbers` (existing `tvg-chno` values untouched).
