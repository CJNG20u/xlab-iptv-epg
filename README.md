# xLab IPTV EPG

Self-hosted USA + Mexico IPTV playlist organizer and XMLTV guide aggregator for Docker / Proxmox.

## Features
- Downloads the [iptv-org](https://github.com/iptv-org/iptv) US and MX country playlists.
- Groups channels as `USA | News`, `Mexico | Kids`, etc., preserving logos and tvg-id values.
- Refreshes playlists every 6 hours and XMLTV every 30 minutes.
- Includes USA and Latino/Mexico community XMLTV feed defaults, and supports custom XMLTV URLs; keeps the last successful output on failure.
- Serves `/us-mx.m3u`, `/guide.xml` and `/health.json` on port 8080.

**Important:** The iptv-org/epg repository is a *guide grabber*, not a universal ready-made XMLTV URL. Add authorized XMLTV feed URLs to `EPG_URLS` in `.env` to populate guide.xml. Without them, the playlist works but the guide remains empty. Some channels will lack schedule data even with feeds configured. The project does not bypass geo restrictions or verify stream availability.

## Install

```bash
git clone https://github.com/CJNG20u/xlab-iptv-epg.git
cd xlab-iptv-epg
cp .env.example .env
# edit .env to configure EPG_URLS
docker compose up -d --build
```

Open `http://YOUR-LXC-IP:8080/us-mx.m3u` and `http://YOUR-LXC-IP:8080/guide.xml`.

## Operations

```bash
docker compose logs -f
docker compose pull && docker compose up -d --build
docker compose down
```

Data is stored in a named Docker volume. Use an unprivileged LXC with nesting enabled, or a small VM for stronger Docker compatibility. Keep port 8080 on a trusted LAN unless you add authentication.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `PORT` | `8080` | Web server port inside container |
| `PLAYLIST_INTERVAL_MINUTES` | `360` | Playlist refresh |
| `EPG_INTERVAL_MINUTES` | `30` | EPG check interval |
| `EPG_URLS` | empty | Comma-separated XMLTV or XMLTV.gz URLs |
| `REQUEST_TIMEOUT_SECONDS` | `90` | HTTP request timeout |

The default guide feeds come from [EPGTalk](https://epgtalk.com/) and are independent of iptv-org/epg. EPG feeds may impose rate limits or require less frequent downloads. The EPG interval is a check schedule, not permission to poll a provider faster than its terms allow. This is a starting implementation; direct iptv-org/epg grabber configuration and provider-specific minimum refresh intervals are future improvements.

## Sources and attribution

Channel metadata and publicly listed streams: [iptv-org/iptv](https://github.com/iptv-org/iptv). EPG source integration is configurable and independent. Respect upstream licenses and provider terms.
