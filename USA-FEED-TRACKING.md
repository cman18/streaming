# USA Network Feed Tracking

Keep this file as the permanent history of USA Network candidates. Do not reuse a number for a different URL after removal.

| ID | Label | Source/status when added |
|---|---|---|
| USA 1 | USA 1 1080p | Existing; reported working 2026-08-29 |
| USA 2 | USA 2 1080p | Existing; reported not working 2026-08-29 |
| USA 3 | USA 3 | Existing; resolution unknown; reported not working 2026-08-29 |
| USA 4 | USA 4 1080p | Added 2026-08-29; reported not working 2026-08-29 |
| USA 5 | USA 5 576p | Added 2026-08-29; iptv-org approved add request #41312 (USA Network East) |
| USA 6 | USA 6 | Added 2026-08-29; candidate from iptv-org discussion #1500; resolution unknown |

---

# Playlist consolidation — 2026-12-18

`m3u8.m3u` (421 unique URLs, the international/non-Houston side list) was merged into
`us-filtered-houston.m3u` (880 entries, 470 unique URLs). Result: one authoritative
playlist.

| Step | Result |
|---|---|
| Union by URL, first occurrence wins, Houston order preserved | **475** unique entries (470 Houston + 5 m3u8-only) |
| `tvg-chno` / `channel-number` renumbered from 100 | contiguous 100–574 before the liveness check |
| `python3 checker.py us-filtered-houston.m3u -d us-filtered-houston.m3u.dead.txt --renumber 100` | **470 alive, 5 dead** |
| Post-check | 470 entries, `tvg-chno` contiguous 100–569 |

Net-new URLs contributed by `m3u8.m3u`: **Belarus 5**, **CMC – Country Music Channel**,
**EBS Musika**, **Newsy**, **Placid**. Of these, Belarus 5, EBS Musika and Newsy died in
the check (matching their earlier dead-list records); CMC and Placid are LIVE and stay.

Dead after this run (`us-filtered-houston.m3u.dead.txt`):

| Channel | Reason |
|---|---|
| City TV Capital City Connection [Not 24/7] | HTTP 403 Forbidden |
| Hmong Star TV (720p) | HTTP 404 Not Found |
| Belarus 5 | RemoteDisconnected (host closes without responding) |
| EBS Musika (720p) | HTTP 404 Not Found (was already dead before the merge) |
| Newsy (1080p) | HTTP 403 Forbidden (was already dead before the merge) |

Housekeeping done in the same pass:

- `m3u8.m3u`, both `.bak`/`.dead.txt` side files and the pre-check playlist snapshot now
  live in `archive/` (`archive/m3u8.m3u.merged-in.m3u`, `us-filtered-houston.m3u.precheck.bak`).
- All stale `m3u8_check.py` references (the checker's former name) rewritten to `checker.py`
  in `checker.py`, `USA-FEED-TRACKING.md` and `search/feed-review-tables.md`.
- `checker.py` `parse()` fixed: entries are now anchored on their `#EXTINF` line, so the
  file-level comment block and any orphaned `#EXTVLCOPT` are no longer glued onto the first
  entry.

---

# Family coverage decisions — 2026-08-29

Recorded so the next session does not re-derive them. Full tables in `search/feed-review-tables.md`.

| Family | Decision | Rationale |
|---|---|---|
| ESPN | ✅ 2 US + 9 international feeds selected | 12 LIVE ESPN feeds found; US ones sit on a single host (`85.237.89.160:9590`) shared with ESPNU/Fox Sports 1. |
| CBS Sports | ✅ CBS Sports Golazo Network + CBS News 24/7 added | CBS Sports HQ already at ch121/961. The 38 grep "CBS" hits are locals + CBS News clones, not sports. |
| HLN | ✅ 1 feed (`23.237.104.106:8080/USA_HLN`) | Only live HLN source in the pool — single point of failure; re-check first if it breaks. |
| DAZN | ✅ 3 Pluto feeds (Combat, Darts, Heldinnen) | No US DAZN feed exists; Pluto `jmp2.uk` block is stable. Combat is only 684p. |
| TNT Sports | ⚠️ LatAm only — both US feeds geo-blocked | `turnerlive.warnermediacdn.com` East/West return slate loops here. **Open:** hunt a US TNT alternative? |
| FOX Sports | ⚠️ Thin — Fox Sports 1 (existing) + Fox Sports News | Only 2 real Fox Sports feeds in 144 LIVE candidates; the other 49 FOX hits are network affiliates. |
| NBCSN | ✅ Existing only (NBC Sports NOW, ch100/919) | NBCSN → USA Network rebrand; USA-Network feeds above are the direct successors. |
| Sky Sports | ❌ **Dropped — 0/12 candidate URLs LIVE** | Skyhunt probed all 12 Sky variants; none returned `#EXTM3U`. Recommend removing the family from scope. |
| NHL Network | ✅ 1 feed (`nhl-firetv.amagi.tv/playlist.m3u8`) | Absent from `live_all.txt`; confirmed LIVE on re-probe. Adjacent to TNT (Turner NHL rights). |

**Dropped rescue hosts** (fast-dying, from earlier rescue re-probe — 10 URLs NON-LIVE): `s.rocketdns.info`, `nocable.cc`, `mo-salah.net`, `bl.rutube.ru`, `tvsen7.aynascope.net`, `45.142.104.86`, `zzytv.ddns.net`, `160.119.77.116`, `138.59.227.20`.

**Stable host families** (prefer these when choosing): Amagi/Vizio `amg*-*.playouts.now.amagi.tv`, Pluto `jmp2.uk/plu-*`, Xumo, Plex, Uplynk, Fuel Streaming, Turner CDN, Akamai, Google DAI.

**Two known duplicate blocks in `us-filtered-houston.m3u`:** the sports block appears at lines ~2–60 and ~919–975 under different channel numbers (e.g. FOX 26 Houston KRIV at both `tvg-chno="101"` and `tvg-chno="110"`). Dedupe by whole entry, never by single line. **Open:** intentional two-list layout or a leftover copy?

**Apply command (after approval):** `python3 checker.py us-filtered-houston.m3u --keep-numbers -d us-filtered-houston.m3u.dead.txt` — writes `us-filtered-houston.m3u.bak` first. `--keep-numbers` preserves existing `tvg-chno`/`channel-number`; new entries continue from the current max (**543**).

---

# Applied — 2026-12-17

All 27 reviewed feeds were appended at `tvg-chno` **544–570** and then verified in place.

| Result | Count | Detail |
|---|---|---|
| Entries in `us-filtered-houston.m3u` | **880** | post-clean count |
| Live | **880 / 895** | 98.3 % |
| Dead (removed) | **15** | all pre-existing entries — `us-filtered-houston.m3u.dead.txt` |
| New block 544–570 | **27 / 27 live** | nothing in the new block was dropped |

Dead list (15, all pre-existing): EBS Musika ×2 (404), Newsy ×2 (403), TeleMIX (404), Whiplash (404), NBC Universo (404), Placid `[Not 24/7]` (404), WVCU-LP The Cure 97.7 (404), History (403), National Geographic (403), News12 Bronx `[Geo-blocked]` (408), Belarus 5 (remote disconnect), CMC-USA Country Music (timeout), IFC (400).

## Final verification run — 880 / 880 live

After the Pluto fix, three consecutive full runs still disagreed on **17 entries** (e.g. `LBC Great Britain`, `FilAmTV`, `MotorTrend`, `Bravo`, `TNT Series LatAm`, `Hmong Star TV`). A curl re-probe of all 17 with `--max-time 30` + a browser UA returned **HTTP 200 for every one**, so they were false negatives, not real failures.

Cause: **host flakiness, not dead streams.** Several IPTV origins answer one worker with 404/400/timeout and another worker with 200 on the same URL, and `checker.py`'s default `-t 10` is stricter than a 30 s curl. Each run therefore reaped ~15–17 valid entries.

**Checker hardening applied:**

| Change | Value | Why |
|---|---|---|
| Retry before declaring dead | `-r/--retries`, default **2** (backoff 1.5 s, 3 s) | Kills the run-to-run churn |
| Default timeout | `-t` **20 s** (was 10) | Matches slow IPTV origins |
| Browser `User-Agent` | already in `fetch()` | Avoids UA-gated hosts |

Final run (`python3 checker.py /tmp/final880.m3u -o us-filtered-houston.m3u -w 20 -t 20 -r 2 --keep-numbers`): **880 alive / 0 dead** — every feed in the playlist is live, `us-filtered-houston.m3u.dead.txt` is empty.

> ⚠️ `--keep-numbers` is **required** on this file. Without it the checker renumbers survivors 1…N in list order, which silently overwrites the two-list layout (it did so once here: all chno collapsed to 1–879). Verified after the final run: 880 entries, `tvg-chno` 1–570 with **93** entries ≥ 500 and **544–570 complete**.

## Checker bug found and fixed

The four Pluto entries on `jmp2.uk` (`CBS News 24/7`, `DAZN Combat`, `DAZN Darts`, `DAZN Heldinnen`) all failed with **HTTP 414 URI Too Long**. `curl -L` reproduced it, proving the origin rejects the long joined path.

- **Cause:** `checker.py` resolved a *relative* variant URI against the **pre-redirect** playlist URL. Pluto's master playlist redirects (`jmp2.uk` → long signed CDN path), so the relative child was joined onto the short original host and produced an over-long URI.
- **Fix:** `fetch()` now returns `(body, effective_url)` using `r.geturl()`; `check()` unpacks the tuple at both call sites (initial fetch and master→media descent), so relative variants resolve against the **post-redirect** URL.
- **Effect:** all four Pluto entries pass; no 414 remains in the log.

## Other applied notes

- **NBC News NOW (ch 554):** the harvest URL was truncated to `https://d1bl6tskrpq9ze.cloudfront.net/hls/master.m3u8`; the working URL keeps the query string `?ads.xumo_channelId=99984003`. The query param is retained in the playlist. It is **not** a duplicate of the older NBC News NOW entries at ch 369 / 354 (`d1si3n1st4nkgb.cloudfront.net/10502/88896001/…?ads.xumo_channelId=88896001`) — different Cloudfront origin **and** different xumo channel id. Three distinct entries, all live.
- **NHL Network ch 551** is a third copy of `nhl-firetv.amagi.tv/playlist.m3u8` (existing copies at ch 110 / ch 119). Left in place — it matches the pre-existing duplicate-block pattern, and no second distinct NHL feed exists in the harvest.
- **TNT East/West (ch 549/550)** kept with the `[Geo-blocked]` tag; they return slate loops from this network.
- **Empty `group-title`** resolved by metadata rule: LatAm ESPN/TNT sport feeds → `Sports`, TNT Novelas → `Series`, FOX 5 Atlanta → `General`.
- **Duplicate URL audit:** 411 URLs appear more than once across the file; all but the ch 551 case come from the pre-existing duplicated sports block (lines ~2–60 vs ~919–975). Still an open layout question.

## Still open

1. Duplicate sports block (~2–60 vs ~919–975) — intentional two-list layout or leftover copy? (Default: leave in place.)
2. Sky Sports — 0/12 candidate URLs live; recommend dropping the family from scope.
3. FOX Sports — only FS1 + Fox Sports News; accept or hunt more variants?
4. Truncated 14-byte harvest files (`live.m3u`, `Global.m3u`, `Others.m3u`, `IPTV.m3u`, `pluto.json`, `uk.json`) — optional re-fetch.
5. US alternative for the geo-blocked TNT slates (ch 549/550) — none exists in the harvest; keep as placeholders or drop?
6. Renumber the gaps left by the 15 removals? (Not needed while `--keep-numbers` is used; gaps are cosmetic.)
7. `23.237.104.106:8080` is a shared single point of failure — CMT returned 400 while HLN on the same host stayed OK. Watch for a host-wide outage.

## Re-check command (reproducible)

```bash
python3 checker.py us-filtered-houston.m3u -w 20 -t 20 -r 2 --keep-numbers
```

---

# Current playlist state — 2026-12-19

The numbers in the sections above are historical run snapshots (e.g. the 880-entry list
and the "470 alive, 5 dead" check predate the round-2 sports append). Current state of
`us-filtered-houston.m3u`:

- **494 entries**: the 470-entry consolidated list plus 24 round-2 sports channels at
  `tvg-chno` **570–593** (added 2026-12-19, commit `fb8603d`).
- Every entry carries `tvg-chno` (and `channel-number`), strictly ascending with no
  duplicates.
- 484 entries have a non-empty `tvg-id`, covering **480 distinct ids**: four ids each
  serve two entries (`AWE.Plus.us2`, `Newsmax.TV.HD.us2`, `plex.tv.FIFA+.plex`,
  `plex.tv.NBC.News.NOW.plex`); 10 entries have an empty `tvg-id` (chno 537, 539, 540,
  571, 574, 577, 578, 582, 588, 589).
- All URLs are unique. The only non-m3u8 URL is `http://181.78.79.131:8000/play/a0q9`,
  which answers as a raw MPEG-TS segment (`checker.py` classifies it as such).
- `epg/tests/test_playlist.py` pins the structural invariants: `#EXTM3U` header, 494
  entries, ascending unique `tvg-chno`, unique URLs.
- EPG proposals for four sports candidates live in `epg/epg-mapping-decisions.json`:
  UFC, Yahoo! Sports Network and DAZN Ringside approved **and their tvg-ids backfilled
  into the playlist** on 2026-12-19, keyed by tvg-id, so `epg_refresh.py` revalidates
  and applies them automatically. Cricket Gold is deferred pending regional evidence
  and remains the only decision keyed by channel number/name.

