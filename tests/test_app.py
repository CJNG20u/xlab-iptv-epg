import gzip
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import app
import regional_epg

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
        self.assertEqual(len(channels), 84)
        self.assertEqual(sum('group-title="USA | ' in entry.info for entry in channels.values()), 59)
        self.assertEqual(sum('group-title="Mexico | ' in entry.info for entry in channels.values()), 25)
        self.assertTrue({"Fox.us@WTVT", "ABC.us@WWSB", "LasEstrellas.mx@SD", "Canal5.mx@SD",
                         "AztecaUno.mx@SD", "Azteca7.mx@SD"} <= channels.keys())
        self.assertFalse(any(cid.startswith(("Multimedios", "Canal13", "TVP", "TVMar"))
                             and 'group-title="Mexico | ' in entry.info
                             for cid, entry in channels.items()))
        removed = set("""
            ClassicCinema.us@SD TCM.us@West BarkTV.us@SD Roar.us@WTVF IONPlus.us@East
            Roar.us@KOKITV YoutooAmerica.us@KVVBLD Roar.us@KCWX TrueCrimeNetwork.us@SD
            UnivisionTlnovelas.us@SD CameraSmileTV.us@SD RetroTV.us@East TVSFamilyChannel.us@SD
            ChefChampion.us@SD ChefRocShow.us@SD Create.us@SD FlowersTVUSA.us@SD KIIOLD101.us@HD
            DePeliculaPlus.mx@SD MyTimeMovieNetwork.mx@SD PopcornCentral.mx@SD GikTVMX.mx@SD
            ZAZ.mx@SD ElChavoTV.mx@HD ImagenTV.mx@SD MC.mx@SD TVMigrante.mx@SD
            ILCECanal15SummaSaberes.mx@SD
        """.split())
        self.assertFalse(removed & channels.keys())
        self.assertFalse({"PBS.us@KETS", "PBS.us@KQED", "PBS.us@KVIE"} & channels.keys())
        self.assertFalse(any('group-title="USA | Classic"' in entry.info or cid.startswith("TVS")
                             for cid, entry in channels.items() if 'group-title="USA | ' in entry.info))
        self.assertEqual(app.render_playlist(channels, {}).splitlines()[1:], raw.splitlines()[1:])

    def test_grabber_lookback_preserves_usa_dates_and_supports_mexico(self):
        workdir = app.DATA
        (workdir / "guide.xml").write_bytes(b"<tv/>")
        with patch.object(app.subprocess, "Popen") as process, patch.object(
                app, "wait_for_grabber", return_value=0), patch.object(Path, "unlink"):
            app.grab_compatible_guide({}, workdir, 1, START, usa=True)
            command, = process.call_args.args
            self.assertEqual(command[command.index("--days") + 1], "4")
            self.assertEqual(process.call_args.kwargs["env"]["CURR_DATE"], "2026-12-02T00:00:00Z")
            app.grab_compatible_guide({}, workdir, 1, START, previous_date=True)
            command, = process.call_args.args
            self.assertEqual(command[command.index("--days") + 1], "4")
            self.assertEqual(process.call_args.kwargs["env"]["CURR_DATE"], "2026-12-02T00:00:00Z")
            app.grab_compatible_guide({}, workdir, 1, START)
            command, = process.call_args.args
            self.assertEqual(command[command.index("--days") + 1], "3")
            self.assertEqual(process.call_args.kwargs["env"]["CURR_DATE"], "2026-12-03T00:00:00Z")

    def test_equivalent_mexican_provider_offsets_represent_the_same_airing(self):
        # Mi.tv's Golden Premier 05:32 UTC and GatoTV's 00:32 UTC-05 are the same airing.
        self.assertEqual(app.xmltv_time("20261203053200 +0000"),
                         app.xmltv_time("20261203003200 -0500"))
        # Buenos Aires and Mexico City presentation offsets do not change the instant.
        self.assertEqual(app.xmltv_time("20261203053200 +0000"),
                         app.xmltv_time("20261203023200 -0300"))
        self.assertEqual(app.xmltv_time("20261203053200 +0000"),
                         app.xmltv_time("20261202233200 -0600"))

    def test_mexico_provider_preference_does_not_change_usa_selection(self):
        mexico = "Azteca7.mx@SD"
        passport = ET.Element("channel", site_id="azteca-7/30990")
        gato = ET.Element("channel", site_id="azteca_7")
        both = {"tvpassport.com": {mexico: passport, FIRST: passport},
                "gatotv.com": {mexico: gato, FIRST: gato}}
        preferred = {mexico: ["gatotv.com", "azteca_7"], FIRST: ["gatotv.com", "azteca_7"]}
        batches = app.next_batches(both, {mexico, FIRST}, preferred, {})
        self.assertEqual(set(batches["tvpassport.com"]), {mexico})
        self.assertEqual(set(batches["gatotv.com"]), {FIRST})

    def test_mexican_schedule_placeholders_do_not_count_as_programmes(self):
        cid = "Azteca7.mx@SD"
        root = ET.fromstring(xml(cid))
        programme = root.find("programme")
        programme.find("title").text = "Programación de Azteca 7"
        self.assertFalse(app.select_programmes(root, {cid}, START, START + timedelta(days=3)))
        programme.find("title").text = "A confirmar"
        self.assertFalse(app.select_programmes(root, {cid}, START, START + timedelta(days=3)))
        programme.find("title").text = "Fútbol Mexicano Primera División"
        self.assertIn(cid, app.select_programmes(root, {cid}, START, START + timedelta(days=3)))

    def test_xmltv_rating_and_child_order_are_normalized(self):
        root = ET.fromstring(xml(start="20261202200000 -0500"))
        programme = root.find("programme")
        ET.SubElement(programme, "rating").text = "TV-PG"
        ET.SubElement(programme, "series-id", system="provider").text = "identifier"
        ET.SubElement(programme, "desc").text = "Original description"
        parsed = app.select_programmes(root, self.channels, START, START + timedelta(days=3))
        output = ET.fromstring(app.guide_xml(self.channels, parsed)).find("programme")
        self.assertEqual([child.tag for child in output], ["title", "desc", "rating"])
        self.assertEqual(output.findtext("rating/value"), "TV-PG")
        self.assertEqual(app.xmltv_time(output.get("start")), START + timedelta(hours=1))

    def test_known_international_mapping_is_rejected_for_cartoon_network_west(self):
        epg = app.DATA / "epg"
        channels = {"CartoonNetwork.us@West": None}
        for site, site_id in [("mi.tv", "cl#cartoon-network"),
                              ("tvpassport.com", "cartoon-network-usa--pacific-feed/1209")]:
            directory = epg / "sites" / site
            directory.mkdir(parents=True)
            (directory / f"{site}.config.js").touch()
            (directory / f"{site}.channels.xml").write_text(
                f'<channels><channel site="{site}" site_id="{site_id}" '
                'xmltv_id="CartoonNetwork.us@West">Cartoon Network</channel></channels>')
        with patch.object(app, "EPG", epg):
            providers = app.discover_providers(channels)
        self.assertEqual(list(providers), ["tvpassport.com"])

    def test_fnx_official_schedule_uses_pacific_date_and_actual_duration(self):
        page = """<select id="date" value="2026-12-03"></select>
        <input id="time_zone" value="America/Los_Angeles">
        <div channel="FNX NAT">
          <div class='channel-row__block--time schedule-grid__print-only'>
            <strong>6:30pm</strong>
          </div>
          <!-- Screen-only show block -->
          <a href='/fnx/airlist/4/1/detail'>
            <div data-duration='1800' class='channel-row__block--program'>
              <div class='channel-row__block--wrapper'>
                <div class='channel-row__block--title'>Native Shorts</div>
              </div>
            </div>
          </a>
        </div>"""
        start, stop, title, _ = next(regional_epg.events_from_fnx(page, START.date()))
        self.assertEqual(start, START + timedelta(days=1, hours=2, minutes=30))
        self.assertEqual(stop - start, timedelta(minutes=30))
        self.assertEqual(title, "Native Shorts")
        self.assertFalse(list(regional_epg.events_from_fnx(page, (START + timedelta(days=1)).date())))

    def test_usa_gap_at_measurement_tries_fallback_even_with_three_dates(self):
        primary = ET.fromstring(xml())
        airings = primary.find("programme")
        for day in (4, 5):
            copy = ET.fromstring(ET.tostring(airings))
            copy.set("start", f"2026120{day}010000 +0000")
            copy.set("stop", f"2026120{day}020000 +0000")
            primary.append(copy)
        fallback = ET.fromstring(xml(start="20261202233000 +0000"))
        fallback.find("programme").set("stop", "20261203003000 +0000")
        providers = {"a.test": {FIRST: ET.Element("channel", site_id="one")},
                     "b.test": {FIRST: ET.Element("channel", site_id="two")}}
        with (patch.object(app, "discover_providers", return_value=providers),
              patch.object(app, "now", return_value=START),
              patch.object(app, "grab_compatible_guide",
                           side_effect=[ET.tostring(primary), ET.tostring(fallback)]) as grab):
            stats = app.update_epg(self.channels)
        self.assertEqual(grab.call_count, 2)
        self.assertEqual(stats["by_country"]["USA"]["current_channels"], 1)
        self.assertEqual(stats["by_country"]["USA"]["three_day_channels"], 1)

    def test_reduced_master_prunes_existing_guide_before_upstream_refresh(self):
        old_root = ET.fromstring(xml())
        old_root.extend(ET.fromstring(xml(SECOND)))
        app.atomic_write("guide.xml.gz", gzip.compress(ET.tostring(old_root)))
        app.atomic_write("guide.xml", ET.tostring(old_root))
        preferred = {FIRST: ["kept.test", "1"], SECOND: ["removed.test", "2"]}
        failures = {"unavailable.test": 3}
        app.save_provider_history(preferred, failures)
        reduced = {FIRST: self.channels[FIRST]}
        with patch.object(app, "now", return_value=START):
            status = app.initialize(reduced)
        guide = ET.fromstring(app.load_guide())
        self.assertEqual([entry.get("id") for entry in guide.findall("channel")], [FIRST])
        self.assertEqual([entry.get("channel") for entry in guide.findall("programme")], [FIRST])
        self.assertEqual(status["epg"]["selected_channels"], 1)
        self.assertEqual(status["epg"]["covered_channels"], 1)
        self.assertFalse((app.DATA / "guide.xml").exists())
        self.assertEqual(app.provider_history(), ({FIRST: preferred[FIRST]}, failures))
        self.assertEqual(app.parse_playlist((app.DATA / "playlist.m3u").read_bytes()), reduced)

    def test_legacy_guide_recovery_prunes_removed_feeds(self):
        old_root = ET.fromstring(xml())
        old_root.extend(ET.fromstring(xml(SECOND)))
        app.atomic_write("guide.xml.gz", b"invalid gzip")
        app.atomic_write("guide.xml", ET.tostring(old_root))
        with patch.object(app, "now", return_value=START):
            app.initialize({FIRST: self.channels[FIRST]})
        self.assertEqual([e.get("channel") for e in ET.fromstring(app.load_guide()).findall("programme")],
                         [FIRST])
        self.assertFalse((app.DATA / "guide.xml").exists())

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

    def test_explicit_override_uses_unmapped_row_without_reassigning_other_feeds(self):
        epg = app.DATA / "epg"
        provider = epg / "sites" / "example.test"
        provider.mkdir(parents=True)
        (provider / "example.test.config.js").touch()
        (provider / "example.test.channels.xml").write_text("""
            <channels>
              <channel site="example.test" site_id="verified" xmltv_id="">A East</channel>
              <channel site="example.test" site_id="different" xmltv_id="A.us@West">A West</channel>
            </channels>""")
        overrides = app.DATA / "overrides.json"
        overrides.write_text(json.dumps([
            {"channel": FIRST, "site": "example.test", "site_id": "verified"}
        ]))
        with patch.object(app, "EPG", epg), patch.object(app, "OVERRIDES", overrides):
            match = app.discover_providers(self.channels)["example.test"][FIRST]
        self.assertEqual(match.get("xmltv_id"), FIRST)
        self.assertEqual(match.get("site_id"), "verified")

    def test_cached_mapping_wins_until_provider_has_repeated_404s(self):
        tvtv = ET.Element("channel", site_id="1")
        tvpassport = ET.Element("channel", site_id="2")
        candidates = {"tvtv.us": {FIRST: tvtv}, "tvpassport.com": {FIRST: tvpassport}}
        remembered = {FIRST: ["tvtv.us", "1"]}
        self.assertEqual(list(app.next_batches(candidates, {FIRST}, remembered, {})), ["tvtv.us"])
        self.assertEqual(list(app.next_batches(candidates, {FIRST}, remembered, {"tvtv.us": 3})),
                         ["tvpassport.com"])
        self.assertEqual(list(app.next_batches(candidates, {FIRST}, {FIRST: ["tvtv.us", "old"]}, {})),
                         ["tvpassport.com"])

    def test_regional_adapters_require_dated_events_and_preserve_offsets(self):
        document = """<script type="application/ld+json">{"@graph":[
          {"@type":"BroadcastEvent","name":"Wrong service","publishedOn":{"@id":"other"},
           "startDate":"2026-12-03T23:00:00-06:00","endDate":"2026-12-04T00:00:00-06:00"},
          {"@type":"BroadcastEvent","name":"Local news","publishedOn":{"@id":"expected"},
           "startDate":"2026-12-03T23:00:00-06:00","endDate":"2026-12-04T00:00:00-06:00"}
        ]}</script>"""
        events = list(regional_epg.events_from_json_ld(document, "expected"))
        self.assertEqual([row[2] for row in events], ["Local news"])
        self.assertEqual(events[0][0].astimezone(timezone.utc), START + timedelta(days=1, hours=5))
        tv4 = ('<div class="extvs-pro-width extvs-cr-end otdias 2026-12-03">'
               '<h4>11:30 pm - 12:00 am</h4><h3>Arte &amp; Cultura</h3>')
        start, end, title, _ = next(regional_epg.events_from_tvcuatro(tv4))
        self.assertEqual(end - start, timedelta(minutes=30))
        self.assertEqual(title, "Arte & Cultura")

    def test_roku_only_outputs_the_requested_service(self):
        source = b'<tv><programme channel="listed"><title>News</title></programme><programme channel="different"/></tv>'
        root = ET.Element("tv")
        regional_epg.select_xmltv(root, {"listed": FIRST}, gzip.compress(source))
        self.assertEqual([(entry.get("channel"), entry.findtext("title")) for entry in root],
                         [(FIRST, "News")])

    def test_coverage_counts_airings_instead_of_channel_definitions(self):
        parsed = app.read_programmes(xml(), self.channels, START, START + timedelta(days=3))
        stats = app.coverage(self.channels, parsed, START)
        self.assertEqual(stats["by_country"]["USA"]["future_channels"], 1)
        self.assertEqual(stats["by_country"]["Mexico"]["covered_channels"], 0)
        self.assertEqual(stats["three_day_channels"], 0)
        stats = app.coverage(self.channels, parsed, START + timedelta(minutes=90))
        self.assertEqual((stats["current_channels"], stats["future_channels"]), (1, 0))
        self.assertEqual(app.coverage(self.channels, parsed, START + timedelta(hours=3))
                         ["covered_channels"], 0)

    def test_azteca_delayed_feed_uses_documented_one_hour_delay(self):
        national = app.AZTECA_NATIONAL
        delayed = app.AZTECA_DELAYED
        end = START + timedelta(days=3)
        schedules = app.read_programmes(xml(national), {national}, START, end)
        app.apply_verified_delay(schedules, {national, delayed}, START, end)
        slot, entry = next(iter(schedules[delayed].items()))
        self.assertEqual(slot, START + timedelta(hours=2))
        self.assertEqual(app.xmltv_time(entry.get("stop")), START + timedelta(hours=3))
        self.assertEqual(entry.findtext("title"), "Morning news")
        self.assertEqual(entry.get("channel"), delayed)
        self.assertEqual(next(iter(schedules[national].values())).get("channel"), national)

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
        providers = {"z-failing": {FIRST: ET.Element("channel", {"site_id": "1"})}, "a-working": {FIRST: ET.Element("channel", {"site_id": "1"})}}
        with (patch.object(app, "now", return_value=START),
              patch.object(app, "discover_providers", return_value=providers),
              patch.object(app, "grab_compatible_guide", side_effect=[b"bad XML", xml()]) as grab):
            self.assertEqual(app.refresh(self.status, "epg", app.update_epg, self.channels), app.REFRESH)
        self.assertEqual(grab.call_count, 2)
        self.assertEqual(self.status["epg"]["state"], "partial")
        self.assertEqual(self.status["epg"]["missing_channel_ids"], [SECOND])
        preferred, _ = app.provider_history()
        self.assertEqual(preferred[FIRST], ["z-failing", "1"])
        cached = (app.DATA / "guide.xml.gz").read_bytes()
        with (patch.object(app, "discover_providers", return_value={"failure": {FIRST: ET.Element("channel", {"site_id": "1"})}}),
              patch.object(app, "grab_compatible_guide", side_effect=OSError("offline")),
              self.assertLogs(app.LOG, "WARNING")):
            self.assertEqual(app.refresh(self.status, "epg", app.update_epg, self.channels), app.RETRY)
        self.assertEqual(self.status["epg"]["state"], "error")
        self.assertEqual((app.DATA / "guide.xml.gz").read_bytes(), cached)

    def test_partial_refresh_preserves_available_cached_schedule(self):
        with (patch.object(app, "now", return_value=START),
              patch.object(app, "discover_providers", side_effect=[
                  {"first": {FIRST: ET.Element("channel", {"site_id": "1"})}}, {"second": {SECOND: ET.Element("channel", {"site_id": "2"})}}]),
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
            self.assertIn(f' url-tvg="{base}/guide.xml"'.encode(), playlist)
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
