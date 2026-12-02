import unittest
from unittest.mock import patch
import app


class PlaylistTests(unittest.TestCase):
    def test_country_group_and_metadata(self):
        raw = b'#EXTM3U\n#EXTINF:-1 tvg-id="ABC.us" tvg-logo="https://logo.test/a.png" group-title="News",ABC\nhttps://stream.test/live\n'
        result = app.parse_playlist(raw, "USA")
        self.assertEqual(len(result), 1)
        self.assertIn('group-title="USA | News"', result[0][2])
        self.assertIn('tvg-id="ABC.us"', result[0][2])
        self.assertIn('tvg-logo="https://logo.test/a.png"', result[0][2])

    def test_missing_category(self):
        raw = b'#EXTM3U\n#EXTINF:-1 tvg-id="A.mx",Channel\nhttps://stream.test/a\n'
        self.assertIn('Mexico | Other', app.parse_playlist(raw, "Mexico")[0][2])

    def test_epg_merge_and_last_good_fallback(self):
        xml = b'<tv><channel id="ABC.us"><display-name>ABC</display-name></channel><programme channel="ABC.us" start="20261201010000 +0000" stop="20261201020000 +0000"><title>Test</title></programme></tv>'
        with patch.dict("os.environ", {"EPG_URLS": "https://example.test/guide.xml"}), patch.object(app, "fetch", return_value=xml), patch.object(app, "atomic_write") as write:
            result = app.update_epg()
            self.assertIn("1 channels, 1 programmes", result)
            self.assertEqual(write.call_args.args[0], "guide.xml")
        with patch.dict("os.environ", {"EPG_URLS": "https://example.test/guide.xml"}), patch.object(app, "fetch", side_effect=OSError("offline")), patch.object(app, "atomic_write") as write:
            with self.assertRaises(ValueError):
                app.update_epg()
            write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
