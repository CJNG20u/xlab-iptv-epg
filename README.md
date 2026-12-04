# XLab IPTV EPG

Deploy the curated 200-channel USA and Mexico playlist, including Tampa Bay local stations, and its XMLTV guide from a single Docker Compose stack.

## Deploy with Dockge

1. Clone the repository into a new directory under Dockge’s configured stacks directory, for example `/opt/stacks/xlab-iptv-epg`.

   ```bash
   git clone https://github.com/CJNG20u/xlab-iptv-epg.git /opt/stacks/xlab-iptv-epg
   ```

2. In Dockge, scan the stacks directory, open **xlab-iptv-epg**, and click **Deploy**.

On an existing Docker-enabled Proxmox LXC, use the LXC’s LAN address for the endpoints below. Keep Docker and the LXC configured to start at boot. The container uses Docker’s `unless-stopped` restart policy.

## Deploy with Docker Compose

From the cloned repository, run:

```bash
docker compose up -d --build
```

Both deployment methods use the included defaults and create the persistent data volume automatically.

## Player and health URLs

| Output | URL |
| --- | --- |
| M3U playlist | `http://YOUR-LXC-IP:8080/playlist.m3u` |
| XMLTV guide | `http://YOUR-LXC-IP:8080/guide.xml` |
| Compressed XMLTV guide | `http://YOUR-LXC-IP:8080/guide.xml.gz` |
| Health and coverage | `http://YOUR-LXC-IP:8080/health.json` |

The M3U advertises the guide URL on the host and port used to fetch it. The playlist is ready at startup. On a fresh volume, the guide serves an empty XMLTV document while schedule retrieval runs in the background.

The playlist refresh uses exact IPTV-org channel and feed IDs and retains the prior URL when a usable catalog match is unavailable. The original selection, metadata, and order come from `XLab-USA-Mexico-Tampa.m3u`. Stream listings are unverified for playback.

The official IPTV-org grabber discovers providers from its bundled catalog and requests the current UTC date and the next two dates for selected feeds with exact mappings. Available schedules depend on provider reachability and coverage. Health and logs report mapped, freshly covered, cached, and missing feeds. The EPG state is `initializing`, `success`, `partial`, or `error`, and `refreshing` indicates an update in progress. Docker health checks playlist readiness so temporary provider outages leave the service available.

Playlist and guide refresh independently every 12 hours. Failed refreshes keep the last published output and retry after 15 minutes. The Docker volume retains the outputs across container restarts.

Stream catalog and EPG adapters are provided by [IPTV-org IPTV](https://github.com/iptv-org/iptv) and [IPTV-org EPG](https://github.com/iptv-org/epg).
