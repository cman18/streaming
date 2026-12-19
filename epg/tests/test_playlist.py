import gzip
import unittest
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]  # epg/, repository root
from checker import parse, get_chno, is_mpegts

PLAYLIST = Path(__file__).resolve().parents[2] / "us-filtered-houston.m3u"


class PlaylistInvariants(unittest.TestCase):
    """Structural invariants of the deployed playlist (audit 2026-12-19).

    tvg-ids are deliberately not asserted unique: AWE.Plus.us2,
    Newsmax.TV.HD.us2, plex.tv.FIFA+.plex and plex.tv.NBC.News.NOW.plex each
    serve two entries in the two-list layout, and the EPG code treats that
    as valid.
    """

    @classmethod
    def setUpClass(cls):
        cls.header, cls.entries = parse(PLAYLIST)

    def test_extm3u_header(self):
        self.assertTrue(self.header.startswith("#EXTM3U"))

    def test_entry_count(self):
        self.assertEqual(len(self.entries), 494)

    def test_chno_ascending_and_unique(self):
        chnos = [get_chno(lines) for lines, _ in self.entries]
        self.assertEqual(chnos.count(None), 0)  # every entry carries tvg-chno
        numbered = [c for c in chnos if c is not None]
        self.assertEqual(len(set(numbered)), len(numbered))
        self.assertEqual(numbered, sorted(numbered))

    def test_unique_urls(self):
        urls = [url for _, url in self.entries]
        self.assertEqual(len(urls), len(set(urls)))


class IsMpegts(unittest.TestCase):
    """checker.is_mpegts must label direct-TS endpoints instead of decoding them."""

    def test_raw_ts(self):
        self.assertTrue(is_mpegts(b"\x47" + b"\x00" * 187 + b"\x47" + b"\x00" * 187))

    def test_gzip_wrapped_ts(self):
        ts = b"\x47" + b"\x00" * 187 + b"\x47" + b"\x00" * 187
        self.assertTrue(is_mpegts(gzip.compress(ts)))

    def test_playlist_and_truncated_body(self):
        self.assertFalse(is_mpegts(b"#EXTM3U\n#EXTINF:-1,t\nhttp://x/y.m3u8\n"))
        self.assertFalse(is_mpegts(b"\x47" + b"\x00" * 10))  # below the read cap


if __name__ == "__main__":
    unittest.main()