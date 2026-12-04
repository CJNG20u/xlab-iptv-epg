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
from urllib.parse import urlsplit

DATA = Path(os.getenv("DATA_DIR", "/data"))
MASTER = Path(__file__).with_name("XLab-USA-Mexico-Tampa.m3u")
EPG = Path("/opt/epg")
STREAMS = "https://iptv-org.github.io/api/streams.json"
REFRESH = int(os.getenv("REFRESH_SECONDS", "43200"))
RETRY = int(os.getenv("RETRY_SECONDS", "900"))
MAX_DOWNLOAD = 16 * 1024 * 1024
MAX_GUIDE = 64 * 1024 * 1024
MAX_PROVIDER_ATTEMPTS = 3
GRAB_BUDGET = 90 * 60
CHANNEL_ID = re.compile(r"[A-Za-z0-9_-]+\.[a-z]{2}@[A-Za-z0-9_-]+")
EXTINF = re.compile(r'#EXTINF:-?\d+(?:\s+[\w-]+="[^"]*")*,\s*\S.*')
HOST = re.compile(r"(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]{1,5})?")
TIMESTAMP = re.compile(r"\d{14}(?: [+-]\d{4})?")
LOG = logging.getLogger("xlab")
LOCK = threading.Lock()


@dataclass(frozen=True)
class Channel:
    id: str
    info: str
    options: tuple[str, ...]
    url: str


def now():
    return datetime.now(timezone.utc)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "xlab-iptv-epg/1"})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("Stream catalog exceeds the download limit")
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
    lines = ['#EXTM3U x-tvg-url="/guide.xml"']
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
    providers = defaultdict(dict)
    for path in sorted((EPG / "sites").glob("*/*.channels.xml")):
        site = path.parent.name
        # These adapters ingest bulk XMLTV feeds and can download very large schedules.
        if site in {"i.mjh.nz", "epg.iptvx.one"}:
            continue
        if not (path.parent / f"{site}.config.js").is_file():
            continue
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            LOG.warning("Skipping mappings in %s: %s", path.name, exc)
            continue
        for mapping in root.findall("channel"):
            cid = mapping.get("xmltv_id")
            if (cid in channels and mapping.get("site") == site and mapping.get("site_id")
                    and (mapping.text or "").strip()):
                existing = providers[site].get(cid)
                language = "es" if cid.split("@")[0].endswith(".mx") else "en"
                if existing is None or (existing.get("lang") != language
                                        and mapping.get("lang") == language):
                    providers[site][cid] = mapping
    return providers


def grab_compatible_guide(mappings, workdir, timeout, started):
    selected = ET.Element("channels")
    selected.extend(mappings.values())
    channels = workdir / "selected.channels.xml"
    output = workdir / "guide.xml"
    ET.ElementTree(selected).write(channels, encoding="utf-8", xml_declaration=True)
    output.unlink(missing_ok=True)
    command = ["node", "-r", "@swc-node/register", "scripts/commands/epg/grab.ts",
               "--channels", str(channels), "--output", str(output), "--days", "3",
               "--maxConnections", "2", "--timeout", "15000", "--delay", "250"]
    env = {**os.environ, "DATA_DIR": str(EPG / "temp/data"),
           "CURR_DATE": started.strftime("%Y-%m-%dT00:00:00Z")}
    with subprocess.Popen(command, cwd=EPG, env=env, start_new_session=True) as process:
        try:
            result = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            raise
        if result:
            raise subprocess.CalledProcessError(result, command)
    with output.open("rb") as handle:
        return handle.read(MAX_GUIDE + 1)


def xmltv_time(value):
    if not TIMESTAMP.fullmatch(value):
        raise ValueError("Invalid XMLTV timestamp")
    if len(value) == 14:
        value += " +0000"
    return datetime.strptime(value, "%Y%m%d%H%M%S %z").astimezone(timezone.utc)


def read_programmes(content, ids, start, end):
    if len(content) > MAX_GUIDE:
        raise ValueError("XMLTV output exceeds the size limit")
    root = ET.fromstring(content)
    if root.tag != "tv":
        raise ValueError("Expected an XMLTV tv element")
    declared = {element.get("id") for element in root.findall("channel")}
    programmes = defaultdict(dict)
    for entry in root.findall("programme"):
        cid = entry.get("channel")
        if cid not in ids or cid not in declared:
            continue
        if not any((title.text or "").strip() for title in entry.findall("title")):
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
        root.extend(schedule[slot] for slot in sorted(schedule))
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def load_guide():
    with gzip.open(DATA / "guide.xml.gz", "rb") as handle:
        return handle.read(MAX_GUIDE + 1)


def cache_programmes(channels, started, end):
    try:
        path = DATA / "guide.xml.gz"
        if path.exists():
            content = load_guide()
        else:
            with (DATA / "guide.xml").open("rb") as handle:
                content = handle.read(MAX_GUIDE + 1)
        return read_programmes(content, channels, started, end)
    except (OSError, ValueError, ET.ParseError, EOFError):
        return {}


def coverage(channels, programmes):
    return {"selected_channels": len(channels), "covered_channels": len(programmes),
            "programmes": sum(len(slots) for slots in programmes.values()),
            "missing_channel_ids": [cid for cid in channels if cid not in programmes]}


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
    attempts = defaultdict(int)
    programmes = {}
    cached = cache_programmes(channels, started, end)
    published = bool(cached)
    deadline = time.monotonic() + GRAB_BUDGET
    with tempfile.TemporaryDirectory() as directory:
        while providers:
            eligible = {site: {cid: mapping for cid, mapping in entries.items()
                               if cid not in programmes and attempts[cid] < MAX_PROVIDER_ATTEMPTS}
                        for site, entries in providers.items()}
            site = max(eligible, key=lambda name: (len(eligible[name]), name))
            batch = eligible[site]
            remaining = deadline - time.monotonic()
            if not batch or remaining <= 0:
                break
            del providers[site]
            for cid in batch:
                attempts[cid] += 1
            LOG.info("Grabbing three days from %s for %s selected channels", site, len(batch))
            try:
                timeout = min(remaining, 90 + 50 * len(batch))
                xml = grab_compatible_guide(batch, Path(directory), timeout, started)
                programmes.update(read_programmes(xml, batch, started, end))
            except (OSError, subprocess.SubprocessError, ValueError, ET.ParseError) as exc:
                LOG.warning("EPG provider %s failed: %s", site, exc)
            if programmes and not published:
                publish_guide(channels, programmes)
                published = True
                LOG.info("Initial guide available with %s channels; discovery continues", len(programmes))

    if not programmes:
        raise ValueError(f"No usable schedules from {len(mapped)} mapped channels")
    fresh = set(programmes)
    for cid, schedule in cached.items():
        programmes.setdefault(cid, schedule)
    stats = coverage(channels, programmes)
    stats.update(mapped_channels=len(mapped), fresh_channels=len(fresh),
                 cached_channels=len(programmes) - len(fresh),
                 no_mapping_ids=[cid for cid in channels if cid not in mapped])
    publish_guide(channels, programmes)
    return stats


def initialize(channels):
    DATA.mkdir(parents=True, exist_ok=True)
    atomic_write("playlist.m3u", render_playlist(channels, cached_playlist(channels)))
    started = now()
    programmes = cache_programmes(channels, started, started + timedelta(days=3))
    if not (DATA / "guide.xml.gz").exists():
        publish_guide(channels, programmes)
    stats = coverage(channels, programmes)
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
        state = "partial" if name == "epg" and result["fresh_channels"] < len(channels) else "success"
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
                    body = body.replace(b'x-tvg-url="/guide.xml"',
                                        f'x-tvg-url="http://{host}/guide.xml"'.encode(), 1)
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
