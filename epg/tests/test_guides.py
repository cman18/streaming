"""Regression tests for guide management, merging and the refresh workflow."""
import gzip
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]  # epg/, repository root

import epg
import epg_refresh
import guides

NOW = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)
DAY = NOW.strftime("%Y%m%d")
RULES = guides.DEFAULTS["health"]


def stamp(dt):
    return dt.strftime("%Y%m%d%H%M%S +0000")


def xmltv(channels, hours=(-2, 20), step=30, title=lambda cid, i: f"{cid} show {i}", same=()):
    """Synthetic guide: channels = {id: display name}; programmes every `step` min.
    Channels in `same` repeat one identical programme (a placeholder schedule)."""
    out = ["<tv>"]
    out += [f'<channel id="{c}"><display-name>{n}</display-name></channel>' for c, n in channels.items()]
    for c in channels:
        t, i = NOW + timedelta(hours=hours[0]), 0
        while t < NOW + timedelta(hours=hours[1]):
            name = "Filler" if c in same else title(c, i)
            out.append(f'<programme channel="{c}" start="{stamp(t)}" stop="{stamp(t + timedelta(minutes=step))}">'
                       f"<title>{name}</title><desc>{'same' if c in same else i}</desc></programme>")
            t += timedelta(minutes=step)
            i += 1
    out.append("</tv>")
    return "\n".join(out).encode()


def guide_of(data):
    return epg.scan(io.BytesIO(data), DAY, NOW)


class Health(unittest.TestCase):
    def test_ok_empty_stale(self):
        self.assertEqual(guides.health(guide_of(xmltv({"A.us2": "A"})), NOW, RULES)[0], "ok")
        self.assertEqual(guides.health(guide_of(b'<tv><channel id="A"><display-name>A</display-name></channel></tv>'),
                                       NOW, RULES)[0], "empty")
        # Listings end 6 h from now: short of the 12 h minimum.
        short = guide_of(xmltv({"A.us2": "A"}, hours=(-2, 6)))
        self.assertEqual(guides.health(short, NOW, RULES)[0], "stale")
        # A per-source override accepts a short rolling guide.
        self.assertEqual(guides.health(short, NOW, {**RULES, "min_future_hours": 4})[0], "ok")

    def test_definitions_without_upcoming_listings_are_stale(self):
        # One channel listed, nine defined only: date coverage is what counts.
        chans = {f"C{i}.us2": f"C{i}" for i in range(10)}
        data = xmltv({"C0.us2": "C0"}).replace(b"<tv>", b"<tv>" + b"".join(
            f'<channel id="{c}"><display-name>{n}</display-name></channel>'.encode() for c, n in chans.items() if c != "C0.us2"))
        self.assertEqual(guides.health(guide_of(data), NOW, RULES)[0], "stale")

    def test_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.xmltv"
            bad.write_bytes(gzip.compress(xmltv({"A.us2": "A"}))[:200])   # truncated gzip
            self.assertEqual(guides.check(bad, DAY, NOW, RULES)[0], "malformed")
            bad.write_bytes(b"<tv><channel id='A'>")
            self.assertEqual(guides.check(bad, DAY, NOW, RULES)[0], "malformed")

    def test_placeholder_detection(self):
        g = guide_of(xmltv({"Real.us2": "Real", "Fake.us2": "Fake"}, same={"Fake.us2"}))
        self.assertEqual(g.placeholder, {"Fake.us2"})


class Refresh(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.cache = Path(self.dir.name)
        self.cfg = json.loads(json.dumps(guides.DEFAULTS))
        self.src = {"name": "G", "url": "https://example.invalid/g.xml.gz"}

    def tearDown(self):
        self.dir.cleanup()

    def seed(self, data, checked=NOW - timedelta(hours=1)):
        (self.cache / "G.xmltv").write_bytes(data)
        (self.cache / "G.meta.json").write_text(json.dumps({"checked_at": checked.isoformat()}))

    def run_refresh(self, fake=None, network=True):
        with mock.patch.object(guides, "download", side_effect=fake) as dl:
            r = guides.refresh(self.src, self.cache, DAY, NOW, self.cfg, guides.Budget(60), network)
        return r, dl

    def test_fresh_cache_skips_network(self):
        self.seed(xmltv({"A.us2": "A"}))
        r, dl = self.run_refresh()
        dl.assert_not_called()
        self.assertEqual(r["status"], "ok")
        self.assertIsNotNone(r["guide"])

    def test_failed_download_keeps_last_good(self):
        self.seed(xmltv({"A.us2": "A"}), checked=NOW - timedelta(days=1))
        r, _ = self.run_refresh(fake=OSError("connection refused"))
        self.assertIn("download failed", r["action"])
        self.assertEqual(r["status"], "ok")
        self.assertIn("A.us2", r["guide"].names)

    def test_unhealthy_download_never_replaces_last_good(self):
        good = xmltv({"A.us2": "A"})
        self.seed(good, checked=NOW - timedelta(days=1))

        def stale_download(url, dest, meta, limits, budget):
            Path(dest).write_bytes(xmltv({"B.us2": "B"}, hours=(-30, -10)))
            return "fetched", {}
        r, _ = self.run_refresh(fake=stale_download)
        self.assertIn("rejected (stale)", r["action"])
        self.assertEqual((self.cache / "G.xmltv").read_bytes(), good)
        self.assertIn("A.us2", r["guide"].names)

    def test_healthy_download_replaces_cache(self):
        self.seed(xmltv({"A.us2": "A"}), checked=NOW - timedelta(days=1))

        def fresh(url, dest, meta, limits, budget):
            Path(dest).write_bytes(xmltv({"B.us2": "B"}))
            return "fetched", {"ETag": '"v2"'}
        r, _ = self.run_refresh(fake=fresh)
        self.assertEqual(r["action"], "downloaded")
        self.assertIn("B.us2", r["guide"].names)
        self.assertEqual(json.loads((self.cache / "G.meta.json").read_text())["etag"], '"v2"')

    def test_stale_cache_is_excluded_not_trusted(self):
        self.seed(xmltv({"A.us2": "A"}, hours=(-30, -10)), checked=NOW - timedelta(days=2))
        r, _ = self.run_refresh(fake=OSError("down"))
        self.assertEqual(r["status"], "stale")
        self.assertIsNone(r["guide"])

    def test_offline_never_downloads(self):
        self.seed(xmltv({"A.us2": "A"}), checked=NOW - timedelta(days=1))
        r, dl = self.run_refresh(network=False)
        dl.assert_not_called()
        self.assertEqual(r["action"], "cache only")

    def test_no_cache_and_failed_download_is_unavailable(self):
        r, _ = self.run_refresh(fake=OSError("down"))
        self.assertEqual(r["status"], "unavailable")
        self.assertIsNone(r["guide"])


class Merge(unittest.TestCase):
    def test_dedup_priority_and_determinism(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.xmltv", Path(d) / "b.xmltv"
            # Same channel in both guides with different schedules; a duplicate
            # programme in A; and a distinct East channel that must stay apart.
            a.write_bytes(xmltv({"X.us2": "X", "X.East.us2": "X East"}, title=lambda c, i: f"A-{c}-{i}")
                          .replace(b"</tv>", f'<programme channel="X.us2" start="{stamp(NOW)}" stop="{stamp(NOW)}"><title>dup</title></programme></tv>'.encode()))
            b.write_bytes(xmltv({"X.us2": "X"}, title=lambda c, i: f"B-{i}"))
            wanted = {"X.us2": "B", "X.East.us2": "A"}
            out1, out2 = Path(d) / "m1.xml.gz", Path(d) / "m2.xml.gz"
            guides.merge([("A", a), ("B", b)], wanted, out1)
            guides.merge([("A", a), ("B", b)], wanted, out2)
            self.assertEqual(out1.read_bytes(), out2.read_bytes())
            text = gzip.decompress(out1.read_bytes()).decode()
            self.assertEqual(text.count('<channel id="X.us2"'), 1)
            self.assertEqual(text.count('<channel id="X.East.us2"'), 1)
            # X.us2 schedule comes only from B: never interleaved with A.
            self.assertNotIn("A-X.us2", text)
            self.assertIn("B-0", text)
            self.assertNotIn(">dup<", text)
            starts = [s for s in text.split("\n") if 'channel="X.us2"' in s]
            self.assertEqual(len(starts), len(set(starts)))


class Matching(unittest.TestCase):
    def guides(self, *defs):
        return {name: guide_of(xmltv(chans, same=same)) for name, chans, same in defs}

    def test_name_tie_break_uses_priority(self):
        g = self.guides(("PLEX", {"plex.tv.Antiques.Roadshow.UK.plex": "Antiques Roadshow UK"}, ()),
                        ("SAMSUNG", {"USBA123": "Antiques Roadshow UK"}, ()))
        row = epg.evaluate({"AntiquesRoadshowUK.us@SD": {"Antiques Roadshow UK"}}, g, {})["AntiquesRoadshowUK.us@SD"]
        self.assertEqual(row["method"], "display")
        self.assertEqual(row["target"], "plex.tv.Antiques.Roadshow.UK.plex")

    def test_priority_never_overrides_region_or_edition(self):
        for other in ({"Foo.ca2": "Foo"}, {"Foo.East.us2": "Foo East"}):
            g = self.guides(("A", {"Foo.us2": "Foo"}, ()), ("B", other, ()))
            rows = epg.evaluate({"Foo.x@SD": {"Foo", "Foo East"}}, g, {})
            self.assertNotEqual(rows["Foo.x@SD"]["method"], "display")
            self.assertNotIn("target", rows["Foo.x@SD"])

    def test_placeholder_never_beats_real_schedule(self):
        g = self.guides(("TX", {"Nosey.us2": "Nosey"}, {"Nosey.us2"}),
                        ("PLEX", {"plex.tv.Nosey.plex": "Nosey"}, ()))
        row = epg.evaluate({"Nosey.us2": {"Nosey"}}, g, {})["Nosey.us2"]
        self.assertEqual(row["target"], "plex.tv.Nosey.plex")
        self.assertEqual(row["placeholder_target"], "Nosey.us2")
        self.assertFalse(row["placeholder"])

    def test_placeholder_alone_is_flagged(self):
        g = self.guides(("TX", {"Cheddar.us2": "Cheddar"}, {"Cheddar.us2"}))
        row = epg.evaluate({"Cheddar.us2": {"Cheddar"}}, g, {})["Cheddar.us2"]
        self.assertTrue(row["listed"])
        self.assertTrue(row["placeholder"])

    def test_validation_records_may_be_a_list(self):
        v = {"C.us@SD": [{"status": "Failed", "target": "C.us2"}, {"status": "Likely", "target": "USX"}]}
        self.assertEqual(epg.validation_status("C.us@SD", "C.us2", v), "Failed")
        self.assertEqual(epg.validation_status("C.us@SD", "USX", v), "Likely")


class Workflow(unittest.TestCase):
    """End to end through epg_refresh.main with file:// sources."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        d = Path(self.dir.name)
        self.d = d
        live = datetime.now(timezone.utc)
        global NOW
        self._now, NOW = NOW, live
        (d / "tx.xml").write_bytes(xmltv({"Bounce.TV.us2": "Bounce"}))
        self.playlist = d / "in.m3u"
        self.playlist.write_text('#EXTM3U x-tvg-url="https://old.invalid/g.xml"\n'
                                 '#EXTINF:-1 tvg-id="Bounce.TV.us2",Bounce\nhttp://a.invalid/1.m3u8\n'
                                 '#EXTINF:-1 tvg-id="Nothing.us@SD",Nothing\nhttp://a.invalid/2.m3u8\n'
                                 '#EXTINF:-1,No Id\nhttp://a.invalid/3.m3u8\n')
        self.config = d / "sources.json"
        self.write_config((d / "tx.xml").as_uri())

    def tearDown(self):
        global NOW
        NOW = self._now
        self.dir.cleanup()

    def write_config(self, url):
        self.config.write_text(json.dumps({"sources": [{"name": "TX", "url": url}]}))

    def main(self, *extra, out="out"):
        args = [str(self.playlist), "--config", str(self.config), "--cache", str(self.d / "cache"),
                "--out-dir", str(self.d / out), *extra]
        with mock.patch("sys.stdout", new=io.StringIO()), mock.patch("sys.stderr", new=io.StringIO()):
            return epg_refresh.main(args)

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.main("--dry-run"), 2)       # no cache yet, no network
        self.assertFalse((self.d / "out").exists())
        self.assertFalse((self.d / "cache").exists())

    def test_refresh_outputs_and_idempotence(self):
        self.assertEqual(self.main(), 0)
        stable = ("review.m3u", "guide.xml.gz")   # reports carry timestamps and comparisons
        where = lambda n: self.playlist.with_suffix(".xml.gz") if n == "guide.xml.gz" else self.d / "out" / n
        first = {n: where(n).read_bytes() for n in stable}
        self.assertEqual(self.main("--offline"), 0)
        second = {n: where(n).read_bytes() for n in stable}
        self.assertEqual(first, second)
        m3u = first["review.m3u"].decode()
        self.assertEqual(m3u.count("#EXTINF"), 3)          # every entry kept
        self.assertIn((self.d / "tx.xml").as_uri(), m3u)    # header names the usable guide
        self.assertIn('channel="Bounce.TV.us2"', gzip.decompress(first["guide.xml.gz"]).decode())

    def test_overlapping_run_is_refused(self):
        held = epg_refresh.acquire_lock(self.d / "cache")
        try:
            self.assertEqual(epg_refresh.main([str(self.playlist), "--config", str(self.config),
                                               "--cache", str(self.d / "cache"), "--out-dir", str(self.d / "busy")]), 3)
            self.assertFalse((self.d / "busy").exists())
        finally:
            held.close()
        self.assertIsNotNone(epg_refresh.acquire_lock(self.d / "cache"))

    def test_rerun_on_deployed_playlist_is_stable(self):
        self.assertEqual(self.main(), 0)
        deployed = self.d / "deployed.m3u"
        deployed.write_bytes((self.d / "out" / "review.m3u").read_bytes())
        self.playlist = deployed
        self.assertEqual(self.main(out="out2"), 0)
        self.assertEqual((self.d / "out" / "review.m3u").read_bytes(), (self.d / "out2" / "review.m3u").read_bytes())
        self.assertTrue((self.d / "out2" / "epg-mappings.json").exists())

    def test_guide_failure_never_removes_streams(self):
        self.write_config((self.d / "missing.xml").as_uri())
        self.assertEqual(self.main(), 2)
        m3u = (self.d / "out" / "review.m3u").read_text()
        self.assertEqual(m3u.count("#EXTINF"), 3)
        self.assertIn('tvg-id="Bounce.TV.us2"', m3u)

    def test_refuses_to_overwrite_inputs(self):
        with mock.patch("sys.stderr", new=io.StringIO()), self.assertRaises(SystemExit):
            epg_refresh.main([str(self.d / "review.m3u"), "--config", str(self.config),
                              "--out-dir", str(self.d)])


class Mappings(unittest.TestCase):
    def setUp(self):
        chans = {"plex.tv.Fear.Factor.plex": "Fear Factor", "plex.tv.TMZ.plex": "TMZ"}
        self.g = {"PLEX": guide_of(xmltv(chans))}
        self.channels = {"FearFactor.us@US": {"Fear Factor"}, "TMZ.us@SD": {"TMZ"}}
        self.maps = {"FearFactor.us@US": dict(target="plex.tv.Fear.Factor.plex", names=["Fear Factor"], aliases=["Fear Factor"]),
                     "TMZ.us@SD": dict(target="plex.tv.TMZ.plex", names=["TMZ"], aliases=["TMZ"])}

    def test_foreign_origin_mapping_is_suspended_until_confirmed(self):
        rows = epg.evaluate(self.channels, self.g, self.maps, origins={"FearFactor.us@US": "au"})
        self.assertFalse(rows["FearFactor.us@US"]["approved"])
        self.assertIn("non-US playout origin (au)", rows["FearFactor.us@US"]["suspended"])
        self.assertTrue(rows["TMZ.us@SD"]["approved"])
        v = {"FearFactor.us@US": {"status": "Confirmed", "target": "plex.tv.Fear.Factor.plex"}}
        rows = epg.evaluate(self.channels, self.g, self.maps, validations=v, origins={"FearFactor.us@US": "au"})
        self.assertTrue(rows["FearFactor.us@US"]["approved"])
        self.assertNotIn("suspended", rows["FearFactor.us@US"])

    def test_rejection_reasons(self):
        maps = {**self.maps, "TMZ.us@SD": dict(self.maps["TMZ.us@SD"], names=["TMZ Live"])}
        v = {"FearFactor.us@US": {"status": "Failed", "target": "plex.tv.Fear.Factor.plex"}}
        rows = epg.evaluate(self.channels, self.g, maps, validations=v)
        self.assertEqual(rows["TMZ.us@SD"]["rejected"], ["playlist names changed"])
        self.assertEqual(rows["FearFactor.us@US"]["rejected"], ["playback validation Failed"])
        self.assertFalse(rows["TMZ.us@SD"]["approved"])


class Deployment(unittest.TestCase):
    MAPS = {"Newsmax-TV.us@HD": dict(target="Newsmax.TV.HD.us2", names=["Newsmax TV (HD)"], aliases=["Newsmax TV HD"]),
            "A.us@SD": dict(target="plex.tv.A.plex", names=["A (720p)"], aliases=["A"]),
            "B.us@SD": dict(target="plex.tv.A.plex", names=["A (720p)"], aliases=["A"])}

    def test_originals_traces_mapped_entries_only(self):
        back = epg.originals([("Newsmax.TV.HD.us2", "Newsmax TV (720p)"),   # native feed, same id
                              ("Newsmax.TV.HD.us2", "Newsmax TV (HD)"),     # deployed mapping
                              ("plex.tv.A.plex", "A (720p)"),               # two originals fit
                              ("Other.us2", "Other")], self.MAPS)
        self.assertEqual(back, {("Newsmax.TV.HD.us2", "Newsmax TV (HD)"): "Newsmax-TV.us@HD",
                                ("plex.tv.A.plex", "A (720p)"): "A.us@SD"})

    def test_review_playlist_reverts_mapping_that_stopped_revalidating(self):
        entries = [(['#EXTINF:-1 tvg-id="Newsmax.TV.HD.us2",Newsmax TV (HD)'], "http://a.invalid/1"),
                   (['#EXTINF:-1 tvg-id="Newsmax.TV.HD.us2",Newsmax TV (720p)'], "http://a.invalid/2")]
        back = {("Newsmax.TV.HD.us2", "Newsmax TV (HD)"): "Newsmax-TV.us@HD"}
        kept = epg_refresh.review_playlist("#EXTM3U", entries, {"Newsmax-TV.us@HD": "Newsmax.TV.HD.us2"}, [], back)
        self.assertEqual(kept.count('tvg-id="Newsmax.TV.HD.us2"'), 2)
        reverted = epg_refresh.review_playlist("#EXTM3U", entries, {}, [], back)   # mapping no longer approved
        self.assertIn('tvg-id="Newsmax-TV.us@HD",Newsmax TV (HD)', reverted)
        self.assertIn('tvg-id="Newsmax.TV.HD.us2",Newsmax TV (720p)', reverted)

    def test_held_mapping_keeps_current_id(self):
        entries = [(['#EXTINF:-1 tvg-id="Newsmax.TV.HD.us2",Newsmax TV (HD)'], "http://a.invalid/1")]
        back = {("Newsmax.TV.HD.us2", "Newsmax TV (HD)"): "Newsmax-TV.us@HD"}
        out = epg_refresh.review_playlist("#EXTM3U", entries, {}, [], back, held={"Newsmax-TV.us@HD"})
        self.assertIn('tvg-id="Newsmax.TV.HD.us2"', out)

    def test_promote_rules(self):
        stored = {"Keep": dict(target="k"), "Susp": dict(target="s"), "Fail": dict(target="f"), "Rej": dict(target="r")}
        decisions = {"approve": {"New": dict(target="n", names=["N"], aliases=["N"]),
                                 "Stale": dict(target="x", names=["X"], aliases=["X"])},
                     "reject": {"Rej": dict(target="r", reason="generic")}}
        rows = {"Keep": dict(approved=True, validation="Unverified"), "Susp": dict(approved=False, suspended="au"),
                "Fail": dict(approved=False, validation="Failed"), "Rej": dict(approved=True),
                "New": dict(approved=True), "Stale": dict(approved=False)}
        self.assertEqual(sorted(epg_refresh.promote(stored, decisions, rows)), ["Keep", "New", "Susp"])


class Reporting(unittest.TestCase):
    def rows(self):
        g = {"TX": guide_of(xmltv({"A.us2": "A", "P.us2": "P"}, same={"P.us2"}))}
        return epg.evaluate({"A.us2": {"A"}, "P.us2": {"P"}, "Z.us@SD": {"Zed"}}, g, {},
                            validations={"A.us2": {"status": "Confirmed", "target": "A.us2"}}), g

    def results(self, g, status="ok"):
        return [dict(name="TX", url="https://x.invalid/tx.xml.gz", status=status, action="cache only",
                     guide=g["TX"] if status == "ok" else None, info=dict(channels=2, programmes=10, last="2026-12-20T12:00",
                                                                          upcoming=2, placeholder=1))]

    def test_available_and_verified_are_separate(self):
        import report
        rows, g = self.rows()
        info = {t: dict(url="http://a.invalid/x", group="News", entries=1) for t in rows}
        rep = report.build(self.results(g), rows, info, {}, {})
        self.assertEqual(rep["availability"]["available"], 2)
        self.assertEqual(rep["availability"]["placeholder"], 1)
        self.assertEqual(rep["verification"]["Confirmed"], 1)
        self.assertEqual(rep["unresolved"]["unmatched"], 1)
        self.assertEqual(rep["placeholders"], [("P.us2", "P.us2", "TX")])
        md = report.markdown(rep, DAY, "now")
        self.assertIn("EPG data available | 2", md)
        self.assertIn("Verified accurate (playback Confirmed) | 1", md)
        self.assertIn("Availability says nothing about accuracy", md)

    def test_changes_since_previous_run(self):
        import report
        rows, g = self.rows()
        info = {t: dict(url="http://a.invalid/x", group="News", entries=1) for t in rows}
        prev_rows = json.loads(json.dumps(rows))
        prev_rows["A.us2"]["listed"] = False
        prev_rep = report.build(self.results(g, "stale"), prev_rows, info, {}, {})
        previous = dict(generated="earlier", channels=prev_rows, report=prev_rep)
        rep = report.build(self.results(g), rows, info, {}, {}, previous)
        c = rep["changes"]
        self.assertEqual(c["newly_available"], ["A.us2"])
        self.assertEqual(c["available"], [1, 2])
        self.assertEqual(c["source_status"], [("TX", "stale", "ok")])
        self.assertIn("Newly available: `A.us2`", report.markdown(rep, DAY, "now"))


class Origin(unittest.TestCase):
    def test_origin_region(self):
        cases = {
            "https://amg00627-amg00627c16-samsung-nz-2811.playouts.now.amagi.tv/p.m3u8": "nz",
            "https://drybar-drybarcomedy-1-au.samsung.wurl.tv/p.m3u8": "au",
            "https://lds-realwild-samsungau.amagi.tv/playlist.m3u8": "au",
            "https://amg00654-itv-amg00654c35-rakuten-gb-7598.playouts.now.amagi.tv": "gb",
            "https://amg01576-blueskyeenterta-lovepetsemea-samsungse-ctamh.amagi.tv/": "emea",
            "https://amg00793-amg00793c6-xumo-us-2669.playouts.now.amagi.tv/p": None,
            "https://d24l3uppudokci.cloudfront.net/p.m3u8": None,
            "http://23.237.104.106:8080/USA_BOUNCE/index.m3u8": None,
        }
        for url, region in cases.items():
            self.assertEqual(epg_refresh.origin_region(url), region, url)


if __name__ == "__main__":
    unittest.main()
