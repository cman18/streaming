import io
import unittest
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]  # epg/, repository root
from epg import Guide, evaluate, identity, scan, key, resolve


class Coverage(unittest.TestCase):
    def test_names(self):
        self.assertEqual(key("Foo, TV (1080p) [US]"), key("FOO.TV HD"))
        for suffix in (" +1", " West", " Alt", " 2", " +", " Houston"):
            self.assertNotEqual(key("Foo"+suffix), key("Foo"))

    def test_normalization(self):
        # Accents, punctuation and plus-sign spelling must not invent new channels.
        self.assertEqual(key("AMC en Español (720p)"), key("AMC en Espanol"))
        self.assertEqual(key("FIFA+"), key("FIFA Plus"))
        self.assertEqual(key("Shout! TV"), key("Shout TV"))
        self.assertEqual(identity("plex.tv.ACCDN.plex"), "accdn")
        self.assertEqual(identity("ESPN-BR.br"), identity("ESPN.HD.us2"))
        # Feed editions are not silently dropped.
        self.assertNotEqual(identity("Bravo.us@East"), identity("Bravo.HD.us2"))

    def test_id_evidence_precedes_name_evidence(self):
        guide = scan(io.BytesIO(b"""<tv><channel id="plex.tv.FIFA+.plex">
        <display-name>FIFA+</display-name></channel><channel id="plex.tv.ACCDN.plex">
        <display-name>ACCDN</display-name></channel><channel id="plex.tv.Powernation.plex">
        <display-name>PowerNation</display-name></channel></tv>"""), "20261218")
        # A foreign feed against an untagged (Plex) id has an unknown region:
        # review until playback confirms the schedule, then normalized.
        row = resolve("FIFAPlus.uk@UnitedStates", {"FIFA Plus"}, guide)
        self.assertEqual(row["method"], "review")
        self.assertNotIn("target", row)
        row = resolve("FIFAPlus.uk@UnitedStates", {"FIFA Plus"}, guide,
                      compatible={"FIFAPlus.uk@UnitedStates"})
        self.assertEqual(row["method"], "normalized")
        self.assertEqual(row["target"], "plex.tv.FIFA+.plex")
        # One name match is a decision, not a collision.
        row = resolve("PowerNationTV.us@SD", {"PowerNation"}, guide)
        self.assertEqual(row["method"], "display")
        self.assertEqual(row["target"], "plex.tv.Powernation.plex")
        # A name that shares no prefix with the tvg-id stays a judgement call.
        row = resolve("ACCDigitalNetwork.us@SD", {"ACCDN"}, guide)
        self.assertEqual(row["method"], "review")
        self.assertEqual(row["candidates"], ["plex.tv.ACCDN.plex"])
        self.assertNotIn("target", row)

    def test_alias_and_collision(self):
        guide = scan(io.BytesIO(b"""<tv><channel id="a"><display-name>First</display-name>
        <display-name>Other Name</display-name></channel><channel id="b">
        <display-name>First</display-name></channel><programme channel="a"
        start="20261218010000 +0000"><title>News</title></programme></tv>"""), "20261218")
        def match(tid, name):
            return resolve(tid, {name}, guide)
        self.assertEqual(match("unknown", "Other Name")["method"], "display")
        self.assertEqual(match("unknown", "First")["method"], "ambiguous")
        self.assertFalse(match("b", "First")["listed"])
        self.assertEqual(match("unknown@West", "Other Name")["method"], "review")

    def test_mapping_revalidation(self):
        guide = Guide()
        guide.add("Foo.TV.us2", ["Foo TV"])
        source = "FooTV.us@SD"
        saved = {source: dict(target="Foo.TV.us2", names=["Foo TV"], aliases=["Foo TV"])}

        def check(name="Foo TV"):
            return evaluate({source: {name}}, {"feed": guide}, saved)[source]

        self.assertFalse(check()["approved"])
        guide.listed["Foo.TV.us2"] = 1
        self.assertTrue(check()["approved"])
        self.assertFalse(check("Foo TV East")["approved"])
        guide.add("Foo.TV.us2", ["Different"])
        self.assertFalse(check()["approved"])
        guide.add("FooTV.us", ["Foo TV"])
        self.assertEqual(check()["method"], "ambiguous")
        self.assertFalse(check()["approved"])

    def test_prefix_and_fallback(self):
        primary, alt = Guide(), Guide()
        primary.add("Cinema.us", ["Cinema"])
        primary.listed["Cinema.us"] = 1
        channels = {"CinemaWesterns.us": {"Cinema Westerns"}}
        row, = evaluate(channels, {"primary": primary}, {}).values()
        self.assertEqual(row["method"], "prefix")
        self.assertFalse(row["listed"])
        alt.add("123", ["Cinema Westerns"])
        alt.listed["123"] = 1
        row, = evaluate(channels, {"primary": primary, "alt": alt}, {}).values()
        self.assertTrue(row["alternative"])
        self.assertEqual(row["target"], "123")


def guide_of(*ids):
    xml = "".join(f'<channel id="{c}"><display-name>{n}</display-name></channel>' for c, n in ids)
    return scan(io.BytesIO(f"<tv>{xml}</tv>".encode()), "20261218")


class Rules(unittest.TestCase):
    def test_edition_feed_never_auto_targets_national(self):
        g = guide_of(("Bravo.HD.us2", "Bravo HD"))
        row = resolve("Bravo.us@East", {"Bravo"}, g)
        self.assertEqual(row["method"], "review")
        self.assertEqual(row["candidates"], ["Bravo.HD.us2"])
        self.assertNotIn("target", row)
        # A matching edition id is a normal match.
        g = guide_of(("Bravo.East.us2", "Bravo East"))
        self.assertEqual(resolve("Bravo.us@East", {"Bravo"}, g)["method"], "normalized")

    def test_foreign_feed_against_other_country_id(self):
        g = guide_of(("ESPN.HD.us2", "ESPN HD"))
        self.assertEqual(resolve("ESPN-BR.br", {"ESPN Brasil"}, g)["method"], "review")
        g = guide_of(("CRIME.+.INVESTIGATION.de", "Crime + Investigation"))
        self.assertEqual(resolve("CrimePlusInvestigation.us@SD", {"Crime + Investigation"}, g)["method"], "review")
        # A US qualifier only vouches for a US-tagged target, and an untagged
        # playlist id is not license to take a foreign-tagged one.
        g = guide_of(("Red.Bull.TV.in", "Red Bull TV"))
        self.assertEqual(resolve("RedBullTV.at@US", {"Red Bull TV"}, g)["method"], "review")
        self.assertEqual(resolve("redbull_tv", {"Red Bull TV"}, g)["method"], "review")

    def test_us_distribution_qualifier_with_us_tagged_target(self):
        g = guide_of(("Mediaset.Italia.us2", "Mediaset Italia"))
        row = resolve("MediasetItalia.it@USA", {"Mediaset Italia"}, g)
        self.assertEqual(row["method"], "normalized")

    def test_untagged_target_is_unknown_region(self):
        g = guide_of(("plex.tv.Real.Wild.plex", "Real Wild"))
        self.assertEqual(resolve("RealWild.uk@SD", {"Real Wild"}, g)["method"], "review")
        self.assertEqual(resolve("RealWild.uk@SD", {"Real Wild"}, g,
                                 compatible={"RealWild.uk@SD"})["method"], "normalized")

    def test_primary_tie_break_never_upgrades(self):
        g = guide_of(("Cheddar.us2", "Cheddar"), ("plex.tv.Cheddar.plex", "Cheddar"))
        row = resolve("CheddarNews.us@SD", {"Cheddar News"}, g, prefer={"Cheddar.us2"})
        self.assertEqual(row["method"], "prefix")
        self.assertEqual(row["candidates"], ["Cheddar.us2"])
        self.assertNotIn("target", row)
        # Without a preference the two guides stay ambiguous.
        self.assertEqual(resolve("CheddarNews.us@SD", {"Cheddar News"}, g)["method"], "ambiguous")

    def test_validation_status_is_pair_specific(self):
        from epg import validation_status
        v = {"A.us@SD": {"status": "Confirmed", "target": "A.us2"}}
        self.assertEqual(validation_status("A.us@SD", "A.us2", v), "Confirmed")
        self.assertEqual(validation_status("A.us@SD", "B.us2", v), "Unverified")
        self.assertEqual(validation_status("Z.us@SD", "A.us2", v), "Unverified")
