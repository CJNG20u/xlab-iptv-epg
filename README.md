# XLab IPTV EPG

Deploy the curated USA and Mexico playlist and its XMLTV guide from a single Docker Compose stack. The 84-feed playlist includes 59 USA feeds, with FOX 13 Tampa Bay and ABC7 Sarasota, and 25 Mexican national or broadly distributed feeds.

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

When updating an existing stack, startup removes retired feed IDs from its cached guide and provider preferences. Retained schedules stay available while the background refresh runs.

## Player and health URLs

| Output | URL |
| --- | --- |
| M3U playlist | `http://YOUR-LXC-IP:8080/playlist.m3u` |
| XMLTV guide | `http://YOUR-LXC-IP:8080/guide.xml` |
| Compressed XMLTV guide | `http://YOUR-LXC-IP:8080/guide.xml.gz` |
| Health and coverage | `http://YOUR-LXC-IP:8080/health.json` |

The M3U advertises the guide URL on the host and port used to fetch it using both `x-tvg-url` and `url-tvg`. The playlist is ready at startup. On a fresh volume, the guide serves an empty XMLTV document while schedule retrieval runs in the background.

The playlist refresh uses exact IPTV-org channel and feed IDs and retains the prior URL when a usable catalog match is unavailable. The original selection, metadata, and order come from `XLab-USA-Mexico-Tampa.m3u`. Stream listings are unverified for playback.

The official IPTV-org grabber requests the current UTC date and the next two dates for selected feeds. Reviewed mappings extend the upstream catalog with exact station, subchannel, and regional feed aliases. The service also reads dated listings from selected broadcasters and size-bounded Roku, Pluto UK, and Mexico-only sources. It retains provider choices that returned valid schedules and moves providers with repeated HTTP 404s behind available alternatives.

USA listings also look back one provider date for programmes still airing after midnight UTC. Coverage counts on-air, upcoming and three-date availability separately.

The health endpoint reports EPG coverage for USA and Mexico separately. It counts valid current and future programme entries, along with feeds represented on all three UTC dates, feeds with a mapping that returned no programmes, and feeds with no verified mapping. The EPG state is `initializing`, `success`, `partial`, or `error`, and `refreshing` indicates an update in progress. Docker health checks playlist readiness so temporary provider outages leave the service available.

See the [live coverage audit](EPG-COVERAGE.md) for measured results and the findings for each remaining feed.

Playlist and guide refresh independently every 12 hours. Failed refreshes keep the last published output and retry after 15 minutes. The Docker volume retains the outputs across container restarts.

Stream catalog and EPG adapters are provided by [IPTV-org IPTV](https://github.com/iptv-org/iptv) and [IPTV-org EPG](https://github.com/iptv-org/epg).
