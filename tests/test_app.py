import gzip
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import app

FIRST = "A.us@East"
SECOND = "B.mx@SD"
START = datetime(2026, 12, 3, tzinfo=timezone.utc)
MASTER = b'''#EXTM3U
#EXTINF:-1 tvg-id="A.us@East" tvg-logo="https://logo.test/a" group-title="USA | News",A, East
https://streams.test/old
#EXTINF:-1 tvg-id="B.mx@SD" group-title="Mexico | Local TV",B
https://streams.test/b
'''


def xml(cid=FIRST, start="20261203010000 +0000"):
    return f'''<tv>
    <channel id="{cid}"><display-name>A, East</display-name></channel>
    <programme channel="{cid}" start="{start}" stop="20261203020000 +0000">
        <title>Morning news</title>
    </programme>
    </tv>'''.encode()


class AppTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(app, "DATA", Path(temporary) / "data"))
        self.channels = app.parse_playlist(MASTER)
        self.status = app.initialize(self.channels)

    def test_master_metadata_and_order(self):
        raw = app.MASTER.read_bytes()
        channels = app.parse_playlist(raw)
        self.assertEqual(len(channels), 200)
        self.assertEqual(app.render_playlist(channels, {}).splitlines()[1:], raw.splitlines()[1:])

    def test_invalid_or_duplicate_master_entries(self):
        for bad in (MASTER.replace(b"#EXTM3U", b"bad"), MASTER + MASTER.split(b"\n", 1)[1],
                    MASTER.replace(b"A.us@East", b""), MASTER.replace(b"B.mx@SD", b"foo"),
                    MASTER.rsplit(b"https://", 1)[0]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                app.parse_playlist(bad)

    def test_urls_change_only_for_exact_feeds(self):
        streams = [
            {"channel": "A.us", "feed": "West", "url": "https://streams.test/wrong-feed"},
            {"channel": "A.us", "feed": "East", "url": "https://streams.test/new"},
            {"channel": "B.mx", "feed": "SD", "url": "https://streams.test/headers",
             "referrer": "https://provider.test"},
            {"channel": "Other.mx", "feed": "SD", "url": "https://streams.test/unrelated"},
        ]
        with patch.object(app, "fetch", return_value=json.dumps(streams).encode()):
            result = app.update_playlist(self.channels)
        self.assertEqual(result, {"channels": 2, "matched_channels": 1, "replaced_urls": 1})
        published = app.parse_playlist((app.DATA / "playlist.m3u").read_bytes())
        self.assertEqual(list(published), list(self.channels))
        self.assertEqual(published[FIRST].url, "https://streams.test/new")
        self.assertEqual(published[FIRST].info, self.channels[FIRST].info)
        self.assertEqual(published[SECOND], self.channels[SECOND])
        app.initialize(self.channels)
        self.assertEqual(app.parse_playlist((app.DATA / "playlist.m3u").read_bytes()), published)
        streams = [{"channel": "B.mx", "feed": "SD", "url": "https://streams.test/new-b"}]
        with patch.object(app, "fetch", return_value=json.dumps(streams).encode()):
            app.update_playlist(self.channels)
        self.assertEqual(app.cached_playlist(self.channels)[FIRST], "https://streams.test/new")

    def test_discovery_requires_exact_id_and_adapter(self):
        epg = app.DATA / "epg"
        provider = epg / "sites" / "example.test"
        provider.mkdir(parents=True)
        (provider / "example.test.channels.xml").write_text("""
            <channels>
              <channel site="example.test" site_id="1" xmltv_id="A.us@West">A, East</channel>
              <channel site="example.test" site_id="2" xmltv_id="A.us@East">A, East</channel>
              <channel site="other.test" site_id="3" xmltv_id="B.mx@SD">B</channel>
            </channels>""")
        with patch.object(app, "EPG", epg):
            self.assertFalse(app.discover_providers(self.channels))
            (provider / "example.test.config.js").touch()
            mappings = app.discover_providers(self.channels)
        self.assertEqual(list(mappings["example.test"]), [FIRST])
        self.assertEqual(mappings["example.test"][FIRST].get("site_id"), "2")

    def test_xmltv_validation_and_deduplication(self):
        root = ET.fromstring(xml())
        root.extend(ET.fromstring(xml(start="20261202200000 -0500")))
        root.extend(ET.fromstring(xml("A.us@West")))
        root.extend(ET.fromstring(xml(start="20261203030000 +0000")))
        root.extend(ET.fromstring(xml(start="invalid")))
        entries = app.read_programmes(ET.tostring(root), self.channels, START,
                                      START.replace(day=6))
        self.assertEqual(list(entries), [FIRST])
        self.assertEqual(len(entries[FIRST]), 1)
        output = ET.fromstring(app.guide_xml(self.channels, entries))
        self.assertEqual(len(output.findall("programme")), 1)
        self.assertEqual(output.find("channel/display-name").text, "A, East")

    def test_epg_fallback_partial_and_failed_refresh(self):
        providers = {"z-failing": {FIRST: None}, "a-working": {FIRST: None}}
        with (patch.object(app, "now", return_value=START),
              patch.object(app, "discover_providers", return_value=providers),
              patch.object(app, "grab_compatible_guide", side_effect=[b"bad XML", xml()]) as grab):
            self.assertEqual(app.refresh(self.status, "epg", app.update_epg, self.channels), app.REFRESH)
        self.assertEqual(grab.call_count, 2)
        self.assertEqual(self.status["epg"]["state"], "partial")
        self.assertEqual(self.status["epg"]["missing_channel_ids"], [SECOND])
        cached = (app.DATA / "guide.xml.gz").read_bytes()
        with (patch.object(app, "discover_providers", return_value={"failure": {FIRST: None}}),
              patch.object(app, "grab_compatible_guide", side_effect=OSError("offline")),
              self.assertLogs(app.LOG, "WARNING")):
            self.assertEqual(app.refresh(self.status, "epg", app.update_epg, self.channels), app.RETRY)
        self.assertEqual(self.status["epg"]["state"], "error")
        self.assertEqual((app.DATA / "guide.xml.gz").read_bytes(), cached)

    def test_partial_refresh_preserves_available_cached_schedule(self):
        with (patch.object(app, "now", return_value=START),
              patch.object(app, "discover_providers", side_effect=[
                  {"first": {FIRST: None}}, {"second": {SECOND: None}}]),
              patch.object(app, "grab_compatible_guide", side_effect=[xml(), xml(SECOND)])):
            app.update_epg(self.channels)
            stats = app.update_epg(self.channels)
            app.initialize(self.channels)
        self.assertEqual(stats["fresh_channels"], 1)
        self.assertEqual(stats["cached_channels"], 1)
        self.assertEqual([e.get("id") for e in ET.fromstring(app.load_guide()).findall("channel")],
                         [FIRST, SECOND])

    def test_failed_stream_refresh_recovers(self):
        original = (app.DATA / "playlist.m3u").read_bytes()
        with patch.object(app, "fetch", side_effect=OSError("offline")), self.assertLogs(app.LOG):
            self.assertEqual(app.refresh(self.status, "playlist", app.update_playlist, self.channels),
                             app.RETRY)
        self.assertEqual((app.DATA / "playlist.m3u").read_bytes(), original)
        self.assertEqual(self.status["playlist"]["state"], "error")
        streams = b'[{"channel":"A.us","feed":"East","url":"https://streams.test/recovered"}]'
        with patch.object(app, "fetch", return_value=streams):
            self.assertEqual(app.refresh(self.status, "playlist", app.update_playlist, self.channels),
                             app.REFRESH)
        self.assertEqual(self.status["playlist"]["state"], "success")

    def test_first_run_endpoints_before_any_network_updates(self):
        with app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler) as server:
            server.status = self.status
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join)
            self.addCleanup(server.shutdown)
            base = f"http://127.0.0.1:{server.server_port}"

            def get(path):
                with urllib.request.urlopen(base + path, timeout=5) as response:
                    return response.read()

            playlist = get("/playlist.m3u")
            self.assertIn(f'x-tvg-url="{base}/guide.xml"'.encode(), playlist)
            self.assertEqual(app.parse_playlist(playlist), self.channels)
            data = get("/guide.xml")
            self.assertEqual(data, gzip.decompress(get("/guide.xml.gz")))
            self.assertEqual(ET.fromstring(data).tag, "tv")
            status = json.loads(get("/health.json"))
            self.assertTrue(status["ready"])
            self.assertEqual(status["epg"]["state"], "initializing")
            with self.assertRaises(urllib.error.HTTPError) as response:
                get("/selected.channels.xml")
            self.assertEqual(response.exception.code, 404)
            server.shutdown()
