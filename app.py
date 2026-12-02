#!/usr/bin/env python3
"""USA/Mexico IPTV organizer and configurable XMLTV feed merger."""
import gzip
import json
import os
import re
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(os.getenv("DATA_DIR", "/data"))
PLAYLIST_SOURCES = {
    "USA": "https://iptv-org.github.io/iptv/countries/us.m3u",
    "Mexico": "https://iptv-org.github.io/iptv/countries/mx.m3u",
}
CATEGORY_MAP = {
    "news": "News", "sports": "Sports", "sport": "Sports",
    "movies": "Movies", "movie": "Movies", "cinema": "Movies",
    "entertainment": "Entertainment", "general": "Entertainment",
    "kids": "Kids", "children": "Kids", "animation": "Kids",
    "music": "Music", "documentary": "Documentaries",
    "documentaries": "Documentaries", "education": "Documentaries",
    "lifestyle": "Lifestyle", "cooking": "Lifestyle",
    "religious": "Religious", "religion": "Religious",
    "local": "Local TV", "legislative": "Government",
    "business": "Business", "weather": "Weather", "travel": "Lifestyle",
    "comedy": "Entertainment", "series": "Entertainment",
    "culture": "Culture", "outdoor": "Lifestyle", "auto": "Lifestyle",
    "shop": "Shopping", "shopping": "Shopping",
    "classic": "Entertainment", "science": "Documentaries",
}
ORDER = ["News", "Entertainment", "Sports", "Movies", "Kids", "Music",
         "Documentaries", "Local TV", "Lifestyle", "Religious", "Business",
         "Weather", "Culture", "Government", "Shopping", "Other"]
STATUS = {"playlist": None, "epg": None, "errors": {}}
LOCK = threading.Lock()


def fetch(url):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Only HTTP(S) sources are supported")
    timeout = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "90"))
    req = urllib.request.Request(url, headers={"User-Agent": "xlab-iptv-epg/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = response.read(80 * 1024 * 1024 + 1)
        if len(data) > 80 * 1024 * 1024:
            raise ValueError("Source exceeds 80 MiB")
        if data[:2] == bytes([0x1f, 0x8b]):
            data = gzip.decompress(data)
        return data


def atomic_write(filename, data):
        DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / filename
    tmp = DATA / (filename + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def attribute(line, name):
    match = re.search(r'(?<![\\w-])' + re.escape(name) + r'="([^"]*)"', line)
    return match.group(1) if match else ""


def category(line):
    raw = attribute(line, "group-title").split(";")[0].strip()
    return CATEGORY_MAP.get(raw.casefold(), raw.title() if raw else "Other")


def parse_playlist(content, country):
    lines = content.decode("utf-8-sig", errors="replace").splitlines()
    items = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line.startswith("#EXTINF:"):
            continue
        extras = []
        while i < len(lines) and lines[i].strip().startswith("#") and not lines[i].startswith("#EXTINF:"):
            extras.append(lines[i].strip())
            i += 1
        if i >= len(lines) or lines[i].startswith("#EXTINF:"):
            continue
        url = lines[i].strip()
        i += 1
        if not url.startswith(("http://", "https://")):
            continue
        group = category(line)
        if group not in ORDER:
            group = group if group else "Other"
        # Replace group-title without touching tvg-id, tvg-logo or display name.
        label = country + " | " + group
        if 'group-title="' in line:
            line = re.sub(r'group-title="[^"]*"', 'group-title="' + label + '"', line, count=1)
        else:
            head, sep, tail = line.partition(",")
            line = head + ' group-title="' + label + '"' + sep + tail
        items.append((country, group, line, extras, url))
    return items


def update_playlist():
    entries = []
    for country, url in PLAYLIST_SOURCES.items():
        entries.extend(parse_playlist(fetch(url), country))
    if not entries:
        raise ValueError("Both playlists returned no usable channels")
    seen = set()
    unique = []
    for entry in entries:
        # Deduplicate identical stream URLs within a country only.
        key = (entry[0], entry[4])
        if key in seen:
            continue
        seen.add(key)
        unique.append(entry)
    unique.sort(key=lambda e: (
        list(PLAYLIST_SOURCES).index(e[0]),
        ORDER.index(e[1]) if e[1] in ORDER else len(ORDER),
        e[1].casefold(), e[2].split(",")[-1].casefold()
    ))
    output = ["#EXTM3U"]
    for _, _, info, extras, url in unique:
        output.extend([info, *extras, url])
    atomic_write("us-mx.m3u", (chr(10).join(output) + chr(10)).encode())
    return len(unique)


def update_epg():
    urls = [u.strip() for u in os.getenv("EPG_URLS", "").split(",") if u.strip()]
    if not urls:
        return "not configured"
    root = ET.Element("tv", {"generator-info-name": "xLab IPTV EPG"})
    channel_ids = set()
    programme_ids = set()
    succeeded = 0
    for url in urls:
        try:
            source = ET.fromstring(fetch(url))
            if source.tag != "tv":
                raise ValueError("Not an XMLTV document")
            for child in source:
                cid = child.get("id") if child.tag == "channel" else child.get("channel")
                if not cid:
                    continue
                if child.tag == "channel":
                    if cid in channel_ids:
                        continue
                    channel_ids.add(cid)
                elif child.tag == "programme":
                    key = (cid, child.get("start"), child.get("stop"))
                    if key in programme_ids:
                        continue
                    programme_ids.add(key)
                else:
                    continue
                root.append(child)
            succeeded += 1
        except Exception as exc:
            print("EPG source failed:", urlsplit(url).hostname, exc, flush=True)
    if not succeeded or not programme_ids:
        raise ValueError("No usable XMLTV programme data; keeping previous guide")
    atomic_write("guide.xml", ET.tostring(root, encoding="utf-8", xml_declaration=True))
    return f"{len(channel_ids)} channels, {len(programme_ids)} programmes"


def worker():
    next_playlist = 0
    next_epg = 0
    while True:
        now = time.monotonic()
        for name, due, interval, fn in [
            ("playlist", next_playlist, max(1, int(os.getenv("PLAYLIST_INTERVAL_MINUTES", "360"))) * 60, update_playlist),
            ("epg", next_epg, max(1, int(os.getenv("EPG_INTERVAL_MINUTES", "30"))) * 60, update_epg),
        ]:
            if now < due:
                continue
            try:
                result = fn()
                with LOCK:
                    STATUS[name] = {"at": datetime.now(timezone.utc).isoformat(), "result": result}
                    STATUS["errors"].pop(name, None)
                print(name, result, flush=True)
            except Exception as exc:
                with LOCK:
                    STATUS["errors"][name] = str(exc)
                print(name, "failed:", exc, flush=True)
            if name == "playlist":
                next_playlist = now + interval
            else:
                next_epg = now + interval
        time.sleep(5)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DATA), **kwargs)

    def do_GET(self):
        if self.path.split("?")[0] == "/health.json":
            with LOCK:
                body = json.dumps(STATUS).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    # A valid but empty XMLTV document is served until a feed is configured.
    if not (DATA / "guide.xml").exists():
        atomic_write("guide.xml", b'<?xml version="1.0" encoding="UTF-8"?><tv/>')
    threading.Thread(target=worker, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
