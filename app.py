#!/usr/bin/env python3
"""Publish the curated playlist and an automatically generated XMLTV guide."""
import gzip
import json
import logging
import os
import re
import signal
import subprocess
import tempfile
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit

import regional_epg

DATA = Path(os.getenv("DATA_DIR", "/data"))
MASTER = Path(__file__).with_name("XLab-USA-Mexico-Tampa.m3u")
EPG = Path("/opt/epg")
OVERRIDES = Path(__file__).with_name("epg-mappings.json")
STREAMS = "https://iptv-org.github.io/api/streams.json"
REFRESH = int(os.getenv("REFRESH_SECONDS", "43200"))
RETRY = int(os.getenv("RETRY_SECONDS", "900"))
MAX_DOWNLOAD = 16 * 1024 * 1024
MAX_GUIDE = 64 * 1024 * 1024
GRAB_BUDGET = 90 * 60
PRIORITY_FEEDS = {"Fox.us@WTVT", "ABC.us@WWSB"}
# TV Azteca and Samsung identify this OTT feed as Azteca Uno delayed by one hour.
AZTECA_DELAYED = "AztecaUno.mx@Plus1"
AZTECA_NATIONAL = "AztecaUno.mx@SD"
PROVIDER_PRIORITY = {"tvpassport.com": 0, "gatotv.com": 0, "roku-local": 0, "fnx.org": 0,
                     "capital21.cdmx.gob.mx": 0, "tvcuatro.tv": 0, "epgshare-mx1": 0,
                     "ontvtonight.com": 1,
                     "mi.tv": 1, "tvtv.us": 3}
BULK_PROVIDERS = {"i.mjh.nz", "epg.iptvx.one", "epgshare01.online"}
# These upstream IDs point at international schedules, despite their USA feed IDs.
WRONG_USA_MAPPINGS = {
    ("CartoonNetwork.us@West", "mi.tv", "cl#cartoon-network"),
    ("CartoonNetwork.us@West", "gatotv.com", "cartoon_network_pacifico"),
    ("FoodNetwork.us@East", "chaines-tv.orange.fr", "90406"),
    ("HGTV.us@East", "web.magentatv.de", "3583"),
}
MEXICO_REPAIR_IDS = {
    "AzCinema.mx@SD", "CineLatino.mx@SD", "DePeliculaLatinAmerica.mx@SD",
    "GoldenPremier.mx@SD", "MultiPremier.mx@SD", "AzCorazon.mx@SD",
    "TlnovelasLatinAmerica.mx@SD", "TlnovelasMexico.mx@SD", "Azteca7.mx@SD",
    "LasEstrellasLatinAmerica.mx@SD", "DiscoveryHomeHealthLatinAmerica.mx@South",
}
UNVERIFIED_AZTECA7_SOURCES = {("mi.tv", "hn#azteca-7"), ("tvpassport.com", "azteca-7/30990")}
MEXICO_PLACEHOLDERS = {"a confirmar", "programación de azteca 7"}
CHANNEL_ID = re.compile(r"[A-Za-z0-9_-]+\.[a-z]{2}@[A-Za-z0-9_-]+")
EXTINF = re.compile(r'#EXTINF:-?\d+(?:\s+[\w-]+="[^"]*")*,\s*\S.*')
HOST = re.compile(r"(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]{1,5})?")
TIMESTAMP = re.compile(r"\d{14}(?: [+-]\d{4})?")
NETWORK_FAILURE = re.compile(r"ERR:.*(?:timed?\s*out|timeout|ENOTFOUND|EAI_AGAIN|ECONN|status code 429)",
                             re.IGNORECASE)
XMLTV_PROGRAMME_ORDER = {tag: index for index, tag in enumerate(
    "title sub-title desc credits date category keyword language orig-language length icon url "
    "country episode-num video audio previously-shown premiere last-chance new subtitles rating "
    "star-rating review image".split()
)}
LOG = logging.getLogger("xlab")
LOCK = threading.Lock()


@dataclass(frozen=True)
class Channel:
    id: str
    info: str
    options: tuple[str, ...]
    url: str


class ProviderUnavailable(ValueError):
    pass


def now():
    return datetime.now(timezone.utc)


def fetch(url, limit=MAX_DOWNLOAD):
    req = urllib.request.Request(url, headers={"User-Agent": "xlab-iptv-epg/1"})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Provider response exceeds the download limit")
    return data


def atomic_write(filename, content):
    path = DATA / filename
    temp = tempfile.NamedTemporaryFile(dir=DATA, delete=False)
    try:
        with temp:
            temp.write(content)
            temp.flush()
            os.fsync(temp.fileno())
        Path(temp.name).replace(path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def valid_url(url):
    if not isinstance(url, str) or any(c.isspace() or ord(c) < 32 for c in url):
        return False
    try:
        parts = urlsplit(url)
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def parse_playlist(content):
    lines = content.decode("utf-8-sig").splitlines()
    if not lines or lines[0].split()[0:1] != ["#EXTM3U"]:
        raise ValueError("Missing EXTM3U header")
    channels = {}
    info = None
    options = []
    for line in lines[1:]:
        if not line.strip():
            continue
        if info is None:
            if not EXTINF.fullmatch(line):
                raise ValueError("Expected an EXTINF channel entry")
            info = line
        elif line.startswith("#") and not line.startswith(("#EXTINF", "#EXTM3U")):
            options.append(line)
        else:
            attrs = re.match(r'#EXTINF:-?\d+((?:\s+[\w-]+="[^"]*")*)', info)[1]
            ids = re.findall(r'\s+tvg-id="([^"]*)"', attrs)
            if len(ids) != 1 or not CHANNEL_ID.fullmatch(ids[0]) or ids[0] in channels:
                raise ValueError(f"Invalid or duplicate playlist ID: {ids}")
            if not valid_url(line):
                raise ValueError(f"Invalid URL for {ids[0]}")
            channels[ids[0]] = Channel(ids[0], info, tuple(options), line)
            info, options = None, []
    if info is not None or not channels:
        raise ValueError("Incomplete or empty playlist")
    return channels


def render_playlist(channels, urls):
    lines = ['#EXTM3U x-tvg-url="/guide.xml" url-tvg="/guide.xml"']
    for channel in channels.values():
        lines.extend((channel.info, *channel.options, urls.get(channel.id, channel.url)))
    return ("\n".join(lines) + "\n").encode()


def cached_playlist(channels):
    try:
        cached = parse_playlist((DATA / "playlist.m3u").read_bytes())
        return {cid: entry.url for cid, entry in cached.items()
                if cid in channels and entry.options == channels[cid].options}
    except (OSError, ValueError):
        return {}


def update_playlist(channels):
    streams = json.loads(fetch(STREAMS))
    if not isinstance(streams, list) or not streams:
        raise ValueError("No stream records in IPTV-org catalog")
    candidates = defaultdict(set)
    for stream in streams:
        cid = f"{stream.get('channel')}@{stream.get('feed')}"
        url = stream.get("url")
        if (cid in channels and valid_url(url) and not channels[cid].options
                and not stream.get("user_agent") and not stream.get("referrer")):
            candidates[cid].add(url)

    if not candidates:
        raise ValueError("No usable exact feed matches in IPTV-org catalog")
    previous = cached_playlist(channels)
    urls = dict(previous)
    for cid, choices in candidates.items():
        current = previous.get(cid, channels[cid].url)
        urls[cid] = current if current in choices else min(
            choices, key=lambda url: (not url.startswith("https://"), url)
        )
    atomic_write("playlist.m3u", render_playlist(channels, urls))
    return {"channels": len(channels), "matched_channels": len(candidates),
            "replaced_urls": sum(url != channels[cid].url for cid, url in urls.items())}


def discover_providers(channels):
    overrides = defaultdict(list)
    if OVERRIDES.exists():
        for row in json.loads(OVERRIDES.read_text()):
            if row["channel"] in channels:
                overrides[row["site"], row["site_id"]].append(row["channel"])
    providers = defaultdict(dict)
    for path in sorted((EPG / "sites").glob("*/*.channels.xml")):
        site = path.parent.name
        # These adapters ingest bulk XMLTV feeds and can download very large schedules.
        if site in BULK_PROVIDERS:
            continue
        if not (path.parent / f"{site}.config.js").is_file():
            continue
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            LOG.warning("Skipping mappings in %s: %s", path.name, exc)
            continue
        for mapping in root.findall("channel"):
            key = mapping.get("site_id")
            if mapping.get("site") != site or not key or not (mapping.text or "").strip():
                continue
            official = mapping.get("xmltv_id")
            targets = dict.fromkeys([official, *overrides.get((site, key), [])])
            for cid in targets:
                if cid not in channels:
                    continue
                if (cid, site, key) in WRONG_USA_MAPPINGS:
                    continue
                if cid == "Azteca7.mx@SD" and (site, key) in UNVERIFIED_AZTECA7_SOURCES:
                    continue
                existing = providers[site].get(cid)
                language = "es" if cid.split("@")[0].endswith(".mx") else "en"
                if existing is None or (existing.get("lang") != language
                                        and mapping.get("lang") == language):
                    entry = ET.Element("channel", {**mapping.attrib, "xmltv_id": cid})
                    entry.text = mapping.text
                    providers[site][cid] = entry
    for site, (_, sources) in regional_epg.SOURCES.items():
        for cid in sources.keys() & channels.keys():
            providers[site][cid] = ET.Element("channel", site=site, site_id=sources[cid],
                                              xmltv_id=cid)
    return providers


def grab_compatible_guide(mappings, workdir, timeout, started, *, usa=False, previous_date=False):
    selected = ET.Element("channels")
    selected.extend(mappings.values())
    channels = workdir / "selected.channels.xml"
    output = workdir / "guide.xml"
    ET.ElementTree(selected).write(channels, encoding="utf-8", xml_declaration=True)
    output.unlink(missing_ok=True)
    # The preceding local listings date can still be on air after midnight UTC.
    lookback = usa or previous_date
    first_date = started - timedelta(days=1) if lookback else started
    command = ["node", "-r", "@swc-node/register", "scripts/commands/epg/grab.ts",
               "--channels", str(channels), "--output", str(output), "--days", "4" if lookback else "3",
               "--maxConnections", "2", "--timeout", "15000", "--delay", "250"]
    env = {**os.environ, "DATA_DIR": str(EPG / "temp/data"),
           "CURR_DATE": first_date.strftime("%Y-%m-%dT00:00:00Z")}
    log_path = workdir / "provider.log"
    with log_path.open("wb") as log, log_path.open(errors="replace") as progress:
        with subprocess.Popen(command, cwd=EPG, env=env, start_new_session=True,
                              stdout=log, stderr=subprocess.STDOUT) as process:
            try:
                result = wait_for_grabber(process, progress, timeout)
            except (subprocess.TimeoutExpired, ProviderUnavailable):
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                raise
            if result:
                raise subprocess.CalledProcessError(result, command)
    with output.open("rb") as handle:
        return handle.read(MAX_GUIDE + 1)


def wait_for_grabber(process, progress, timeout):
    deadline = time.monotonic() + timeout
    network_errors = 0
    successful = False
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(process.args, timeout)
        try:
            return process.wait(timeout=min(3, remaining))
        except subprocess.TimeoutExpired:
            for line in progress:
                if re.search(r"\([1-9]\d* programs\)", line):
                    successful = True
                if NETWORK_FAILURE.search(line):
                    network_errors += 1
            if network_errors >= 6 and not successful:
                raise ProviderUnavailable("six network failures without any programmes")


def xmltv_time(value):
    if not TIMESTAMP.fullmatch(value):
        raise ValueError("Invalid XMLTV timestamp")
    if len(value) == 14:
        value += " +0000"
    return datetime.strptime(value, "%Y%m%d%H%M%S %z").astimezone(timezone.utc)


def parse_guide(content):
    if len(content) > MAX_GUIDE:
        raise ValueError("XMLTV output exceeds the size limit")
    root = ET.fromstring(content)
    if root.tag != "tv":
        raise ValueError("Expected an XMLTV tv element")
    return root


def read_programmes(content, ids, start, end):
    return select_programmes(parse_guide(content), ids, start, end)


def select_programmes(root, ids, start, end):
    declared = {element.get("id") for element in root.findall("channel")}
    programmes = defaultdict(dict)
    for entry in root.findall("programme"):
        cid = entry.get("channel")
        if cid not in ids or cid not in declared:
            continue
        titles = {(title.text or "").strip().casefold() for title in entry.findall("title")}
        if cid in MEXICO_REPAIR_IDS:
            titles -= MEXICO_PLACEHOLDERS
        if not (titles - {""}):
            continue
        try:
            begins = xmltv_time(entry.get("start", ""))
            ends = xmltv_time(entry.get("stop", ""))
        except ValueError:
            continue
        if begins < ends and ends > start and begins < end:
            # Equivalent offsets and repeated entries describe the same airing.
            programmes[cid].setdefault(begins, entry)
    return programmes


def guide_xml(channels, programmes):
    root = ET.Element("tv", {"generator-info-name": "XLab IPTV EPG"})
    for cid, channel in channels.items():
        if cid not in programmes:
            continue
        element = ET.SubElement(root, "channel", {"id": cid})
        name = re.sub(r'^#EXTINF:-?\d+(?:\s+[\w-]+="[^"]*")*,', "", channel.info)
        ET.SubElement(element, "display-name").text = name
    for cid in channels:
        schedule = programmes.get(cid, {})
        for slot in sorted(schedule):
            programme = schedule[slot]
            for extension in programme.findall("series-id"):
                programme.remove(extension)
            for rating in programme.findall("rating"):
                if rating.find("value") is not None:
                    continue
                value = (rating.text or "").strip()
                if value:
                    rating.text = None
                    element = ET.Element("value")
                    element.text = value
                    rating.insert(0, element)
                else:
                    programme.remove(rating)
            programme[:] = sorted(programme, key=lambda entry:
                                  XMLTV_PROGRAMME_ORDER.get(entry.tag, len(XMLTV_PROGRAMME_ORDER)))
            root.append(programme)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def load_guide():
    with gzip.open(DATA / "guide.xml.gz", "rb") as handle:
        return handle.read(MAX_GUIDE + 1)


def cached_guide():
    try:
        return parse_guide(load_guide())
    except (OSError, ValueError, ET.ParseError, EOFError):
        pass
    try:
        with (DATA / "guide.xml").open("rb") as handle:
            return parse_guide(handle.read(MAX_GUIDE + 1))
    except (OSError, ValueError, ET.ParseError, EOFError):
        return None


def cache_programmes(channels, started, end):
    root = cached_guide()
    return {} if root is None else select_programmes(root, channels, started, end)


def schedule_days(schedule, started):
    midnight = started.replace(hour=0, minute=0, second=0, microsecond=0)
    return {day for day in range(3)
            if any(slot < midnight + timedelta(days=day + 1)
                   and xmltv_time(entry.get("stop")) > max(started, midnight + timedelta(days=day))
                   for slot, entry in schedule.items())}


def has_current_programme(schedule, started):
    return any(slot <= started < xmltv_time(entry.get("stop"))
               for slot, entry in schedule.items())


def merge_schedule(primary, fallback):
    intervals = [(slot, xmltv_time(entry.get("stop"))) for slot, entry in primary.items()]
    for slot, entry in fallback.items():
        stop = xmltv_time(entry.get("stop"))
        if not any(slot < other_stop and other_start < stop for other_start, other_stop in intervals):
            primary[slot] = entry


def apply_verified_delay(programmes, channels, started, end):
    if AZTECA_DELAYED not in channels or AZTECA_NATIONAL not in programmes:
        return
    shifted = {}
    delay = timedelta(hours=1)
    for slot, entry in programmes[AZTECA_NATIONAL].items():
        begin, stop = slot + delay, xmltv_time(entry.get("stop")) + delay
        if begin >= end or stop <= started:
            continue
        copy = ET.fromstring(ET.tostring(entry))
        copy.set("channel", AZTECA_DELAYED)
        copy.set("start", begin.strftime("%Y%m%d%H%M%S %z"))
        copy.set("stop", stop.strftime("%Y%m%d%H%M%S %z"))
        shifted[begin] = copy
    if shifted:
        merge_schedule(programmes.setdefault(AZTECA_DELAYED, {}), shifted)


def coverage(channels, programmes, started):
    programmes = {cid: current for cid, schedule in programmes.items()
                  if (current := {slot: entry for slot, entry in schedule.items()
                                  if xmltv_time(entry.get("stop")) > started})}

    def totals(ids):
        selected = list(ids)
        missing = [cid for cid in selected if cid not in programmes]
        covered = len(selected) - len(missing)
        return {
            "selected_channels": len(selected), "covered_channels": covered,
            "coverage_percent": round(100 * covered / max(1, len(selected)), 1),
            "current_channels": sum(has_current_programme(programmes.get(cid, {}), started)
                                    for cid in selected),
            "future_channels": sum(any(slot > started for slot in programmes.get(cid, {}))
                                   for cid in selected),
            "three_day_channels": sum(len(schedule_days(programmes.get(cid, {}), started)) == 3
                                      for cid in selected),
            "programmes": sum(len(programmes.get(cid, {})) for cid in selected),
            "missing_channel_ids": missing,
        }

    groups = defaultdict(list)
    for cid, channel in channels.items():
        group = re.search(r'group-title="([^"]+)"', channel.info)
        country = group[1].split(" | ", 1)[0] if group else "Other"
        groups[country].append(cid)
    return {**totals(channels), "measured_at": started.isoformat(),
            "by_country": {name: totals(ids) for name, ids in groups.items()}}


def provider_history():
    try:
        history = json.loads((DATA / "epg-providers.json").read_text())
        preferred, failures = history["preferred"], history["repeated_404"]
    except (OSError, ValueError, KeyError, TypeError):
        return {}, {}
    return (preferred if isinstance(preferred, dict) else {},
            failures if isinstance(failures, dict) else {})


def save_provider_history(preferred, failures):
    atomic_write("epg-providers.json", json.dumps(
        {"preferred": preferred, "repeated_404": failures}, sort_keys=True).encode())


def next_batches(providers, pending, preferred, failures):
    batches = defaultdict(dict)
    for cid in pending:
        choices = [site for site in providers if cid in providers[site]]
        if not choices:
            continue
        mexico_primary = ("tvpassport.com" if cid == "Azteca7.mx@SD" else
                          "mi.tv" if cid in MEXICO_REPAIR_IDS else None)
        site = min(choices, key=lambda name: (
            failures.get(name, 0) >= 3,
            name != mexico_primary,
            preferred.get(cid) != [name, providers[name][cid].get("site_id")],
            PROVIDER_PRIORITY.get(name, 2), name,
        ))
        batches[site][cid] = providers[site][cid]
    return batches


def publish_guide(channels, programmes):
    output = guide_xml(channels, programmes)
    if len(output) > MAX_GUIDE:
        raise ValueError("Merged XMLTV exceeds the size limit")
    atomic_write("guide.xml.gz", gzip.compress(output, mtime=0))


def update_epg(channels):
    started = now()
    end = started.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=3)
    providers = discover_providers(channels)
    mapped = set().union(*(mapping.keys() for mapping in providers.values()))
    LOG.info("EPG discovery: %s providers, %s/%s exact feed IDs",
             len(providers), len(mapped), len(channels))
    preferred, failures = provider_history()
    preferred = {cid: entry for cid, entry in preferred.items() if cid in channels}
    usa_ids = {cid for cid, channel in channels.items() if 'group-title="USA | ' in channel.info}
    require_current = usa_ids | MEXICO_REPAIR_IDS
    programmes = {}
    cached = cache_programmes(channels, started, end)
    initial = not cached
    pending = set(mapped)
    unavailable = []
    deadline = time.monotonic() + GRAB_BUDGET
    with tempfile.TemporaryDirectory() as directory:
        workdir = Path(directory)
        log = workdir / "provider.log"
        while pending:
            batches = next_batches(providers, pending, preferred, failures)
            remaining = deadline - time.monotonic()
            if not batches or remaining <= 0:
                break
            site = min(batches, key=lambda name: (
                failures.get(name, 0) >= 3,
                not bool(batches[name].keys() & PRIORITY_FEEDS),
                PROVIDER_PRIORITY.get(name, 2), -len(batches[name]), name,
            ))
            candidates = batches[site].keys()
            usa = site not in regional_epg.SOURCES and bool(candidates & usa_ids)
            if usa:
                candidates = candidates & usa_ids
            mexico_lookback = (not usa and site not in regional_epg.SOURCES
                               and bool(candidates & MEXICO_REPAIR_IDS))
            if mexico_lookback:
                candidates = candidates & MEXICO_REPAIR_IDS
            ordered = sorted(candidates, key=lambda cid: (cid not in PRIORITY_FEEDS, cid))
            batch = {cid: providers[site].pop(cid) for cid in ordered}
            LOG.info("Grabbing three days from %s for %s selected channels", site, len(batch))
            log.unlink(missing_ok=True)
            fresh = {}
            not_found = 0
            try:
                timeout = min(remaining, 90 + 35 * len(batch))
                if site in regional_epg.SOURCES:
                    xml = regional_epg.grab(site, batch, fetch, started)
                else:
                    xml = grab_compatible_guide(batch, workdir, timeout, started, usa=usa,
                                                previous_date=mexico_lookback)
                fresh = read_programmes(xml, batch, started, end)
            except (OSError, subprocess.SubprocessError, ValueError, ET.ParseError) as exc:
                not_found = int(isinstance(exc, HTTPError) and exc.code == 404)
                if isinstance(exc, ProviderUnavailable):
                    if usa or mexico_lookback:
                        attempted = usa_ids if usa else MEXICO_REPAIR_IDS
                        providers[site] = {cid: mapping for cid, mapping in providers[site].items()
                                           if cid not in attempted}
                    else:
                        providers[site].clear()
                    unavailable.append(site)
                LOG.warning("EPG provider %s failed: %s", site, exc)

            if log.exists():
                with log.open(errors="replace") as lines:
                    not_found += sum("ERR:" in line and "status code 404" in line for line in lines)
            if fresh:
                failures.pop(site, None)
            elif not_found:
                failures[site] = min(9, failures.get(site, 0) + not_found)
            LOG.info("%s returned programmes for %s/%s feeds, HTTP 404s: %s",
                     site, len(fresh), len(batch), not_found)
            for cid, schedule in fresh.items():
                if cid not in programmes:
                    preferred[cid] = [site, batch[cid].get("site_id")]
                    programmes[cid] = schedule
                else:
                    merge_schedule(programmes[cid], schedule)
                schedule = programmes[cid]
                if (len(schedule_days(schedule, started)) == 3
                        and (cid not in require_current
                             or has_current_programme(schedule, started))):
                    pending.discard(cid)
            if initial and fresh:
                publish_guide(channels, programmes)
                LOG.info("Initial guide now has %s channels; retrieval continues", len(programmes))

    save_provider_history(preferred, failures)
    if not programmes:
        raise ValueError(f"No usable schedules from {len(mapped)} mapped channels")
    apply_verified_delay(programmes, channels, started, end)
    fresh_ids = set(programmes)
    for cid, schedule in cached.items():
        if cid in programmes:
            if cid not in MEXICO_REPAIR_IDS:
                merge_schedule(programmes[cid], schedule)
        else:
            programmes[cid] = schedule
    stats = coverage(channels, programmes, now())
    stats.update(mapped_channels=len(mapped), fresh_channels=len(fresh_ids),
                 cached_channels=len(programmes) - len(fresh_ids),
                 no_mapping_ids=[cid for cid in channels if cid not in mapped],
                 mapped_without_programmes_ids=[cid for cid in stats["missing_channel_ids"] if cid in mapped],
                 unavailable_providers=unavailable,
                 provider_404s=failures)
    publish_guide(channels, programmes)
    return stats


def initialize(channels):
    DATA.mkdir(parents=True, exist_ok=True)
    atomic_write("playlist.m3u", render_playlist(channels, cached_playlist(channels)))
    started = now()
    root = cached_guide()
    legacy = DATA / "guide.xml"
    programmes = ({} if root is None else
                  select_programmes(root, channels, started, started + timedelta(days=3)))
    if (root is None or legacy.exists()
            or any(entry.get("id") not in channels for entry in root.findall("channel"))
            or any(entry.get("channel") not in channels for entry in root.findall("programme"))):
        publish_guide(channels, programmes)
    legacy.unlink(missing_ok=True)
    preferred, failures = provider_history()
    if preferred.keys() - channels.keys():
        save_provider_history({cid: entry for cid, entry in preferred.items() if cid in channels},
                              failures)
    stats = coverage(channels, programmes, started)
    return {
        "ready": True,
        "playlist": {"state": "initializing", "channels": len(channels)},
        "epg": {"state": "initializing", **stats},
    }


def refresh(status, name, action, channels):
    with LOCK:
        status[name] = {**status[name], "refreshing": True}
    try:
        result = action(channels)
        state = ("partial" if name == "epg" and (
            result["fresh_channels"] < len(channels) or result["three_day_channels"] < len(channels)
        ) else "success")
        with LOCK:
            status[name] = {"state": state, "refreshing": False, "updated_at": now().isoformat(),
                            **result}
        LOG.info("%s: %s", name, json.dumps(result))
        return REFRESH
    except Exception as exc:
        with LOCK:
            status[name] = {**status[name], "state": "error", "refreshing": False,
                            "error": str(exc), "failed_at": now().isoformat()}
        LOG.exception("%s update failed, retaining published output", name)
        return RETRY


def worker(status, name, action, channels):
    while True:
        started = time.monotonic()
        interval = refresh(status, name, action, channels)
        delay = interval - (time.monotonic() - started) if interval == REFRESH else interval
        time.sleep(max(0, delay))


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.serve_output(send_body=False)

    def do_GET(self):
        self.serve_output(send_body=True)

    def serve_output(self, send_body):
        route = self.path.partition("?")[0]
        try:
            if route == "/health.json":
                with LOCK:
                    body = json.dumps(self.server.status).encode()
                mime = "application/json"
            elif route in ("/playlist.m3u", "/us-mx.m3u"):
                body = (DATA / "playlist.m3u").read_bytes()
                host = self.headers.get("Host", "")
                if HOST.fullmatch(host):
                    header, separator, entries = body.partition(b"\n")
                    body = (header.replace(b'"/guide.xml"', f'"http://{host}/guide.xml"'.encode())
                            + separator + entries)
                mime = "audio/x-mpegurl"
            elif route == "/guide.xml":
                body = load_guide()
                mime = "application/xml"
            elif route == "/guide.xml.gz":
                body = (DATA / "guide.xml.gz").read_bytes()
                mime = "application/gzip"
            else:
                self.send_error(404)
                return
        except (OSError, EOFError):
            LOG.exception("Unable to read %s", route)
            self.send_error(503)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if send_body:
            self.wfile.write(body)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    channels = parse_playlist(MASTER.read_bytes())
    status = initialize(channels)
    LOG.info("Ready to serve %s selected channels", len(channels))
    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        server.status = status
        for name, action in (("playlist", update_playlist), ("epg", update_epg)):
            threading.Thread(target=worker, args=(status, name, action, channels), daemon=True).start()
        server.serve_forever()


if __name__ == "__main__":
    main()
