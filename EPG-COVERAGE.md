# Live EPG coverage audit

The reduced playlist completed a clean Docker refresh at `2026-12-04T02:14:15.189026+00:00`.
The playlist contains all 100 USA feeds and 35 Mexican national or broadly distributed feeds. The 65 removed feeds served local or regional audiences within Mexico. The retained entries keep their original IDs, names, logos, groups, URLs, and relative order.

Las Estrellas, Canal 5, Azteca Uno, Azteca 7, and Imagen TV were already present and remain in the playlist. ADN 40 and Canal Once were absent from the original playlist. TV Migrante remains as a public network distributed across multiple parts of Mexico. [TV Migrante coverage](https://tvmigrante.tv/cobertura)

| Playlist group | Selected | Current or future | Coverage | Three UTC dates | Three-date coverage | Programmes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| USA | 100 | 82 | 82.0% | 61 | 61.0% | 5,611 |
| Mexico | 35 | 25 | 71.4% | 23 | 65.7% | 1,021 |
| Combined | 135 | 107 | 79.3% | 84 | 62.2% | 6,632 |

Three-date coverage means at least one valid airing on each of the three requested UTC dates. Some covered days may contain gaps.

114 retained feeds had an eligible provider mapping. 7 mapped feeds returned no valid current or future programmes. 21 feeds had no eligible mapping.

Providers that could not be reached during the run include gatotv.com.

## Retained channels without EPG

| Group | Exact playlist ID | Finding |
| --- | --- | --- |
| USA | `ClassicCinema.us@SD` | The selected Bozztv Classic Cinema feed has no dated entry; Tata Play’s Indian Classic Cinema listing identifies a different service. |
| USA | `TCM.us@West` | The TCM publisher confirms a distinct West feed. IPTV-org’s TCM candidates are East or international; the publisher’s West player exposes now/next only. |
| USA | `BarkTV.us@SD` | The eligible providers produced no valid current or future programmes in this run. |
| USA | `Roar.us@WTVF` | The selected Amagi feed has no verified station-specific ROAR listing; listings for WTVF CBS and NewsChannel 5+ refer to different feeds. |
| USA | `IONPlus.us@East` | The eligible providers produced no valid current or future programmes in this run. |
| USA | `Roar.us@KOKITV` | KOKI is listed as a ROAR affiliate, but the selected URL identifies a KOKI Breaking News stream. The cable broadcast listing cannot verify that digital lineup. |
| USA | `YoutooAmerica.us@KVVBLD` | National YouToo America and other affiliate listings do not identify the selected KVVB-LD feed. |
| USA | `Roar.us@KCWX` | KCWX listings include MyNetworkTV, 2 Plus and other subchannels; the selected KCWX streaming schedule was not confirmed. |
| USA | `TrueCrimeNetwork.us@SD` | The eligible providers produced no valid current or future programmes in this run. |
| USA | `UnivisionTlnovelas.us@SD` | The eligible providers produced no valid current or future programmes in this run. |
| USA | `CameraSmileTV.us@SD` | Selected Bozztv Camera Smile channel; no dated programme source identified. |
| USA | `RetroTV.us@East` | On TV Tonight has two generic Retro TV rows. Neither identifies the East FreeCast feed selected in the playlist. |
| USA | `TVSFamilyChannel.us@SD` | The selected TVS-owned stream is distinct from Canadian Family and US Family Channel listings. No dated lineup for this TVS feed was found. |
| USA | `ChefChampion.us@SD` | Selected Bozztv Chef Champion feed; no dated programme source identified. |
| USA | `ChefRocShow.us@SD` | Selected Bozztv Chef Roc Show feed; show and episode pages lack a schedule for the linear stream. |
| USA | `Create.us@SD` | The eligible providers produced no valid current or future programmes in this run. |
| USA | `FlowersTVUSA.us@SD` | The selected YuppTV US Flowers signal is separate from India-facing Flowers schedules; no US airtimes were verified. |
| USA | `KIIOLD101.us@HD` | The eligible providers produced no valid current or future programmes in this run. |
| Mexico | `DePeliculaPlus.mx@SD` | Mexican lineups identify De Película Plus separately; GatoTV’s De Película and De Película Multiplex could not be verified as the selected Plus feed. |
| Mexico | `MyTimeMovieNetwork.mx@SD` | The stream identifies Samsung Mexico; the Plex and Samsung listings found identify other countries. The checked Samsung Mexico XMLTV path returned 404. |
| Mexico | `PopcornCentral.mx@SD` | The Mexican movie stream is distinct from listings for similarly named movie rails. No dated linear lineup was found. |
| Mexico | `GikTVMX.mx@SD` | No matching provider catalog row or verified dated grid was found for GikTVMX. |
| Mexico | `ZAZ.mx@SD` | The current ZAZ broadcaster provides a live service and FAQ; no dated schedule was verified for this stream. |
| Mexico | `ElChavoTV.mx@HD` | Series episode listings and other El Chavo FAST variants do not verify the timetable of this feed. |
| Mexico | `ImagenTV.mx@SD` | The retained OTTera URL is separate from the Pluto Imagen TV+ URL that shares the IPTV-org feed ID. The publisher describes TV+ as a separate service; no exact OTTera schedule confirmed. |
| Mexico | `MC.mx@SD` | The eligible providers produced no valid current or future programmes in this run. |
| Mexico | `TVMigrante.mx@SD` | The broadcaster identifies a broadly distributed public network. No verified dated programme feed was found. |
| Mexico | `ILCECanal15SummaSaberes.mx@SD` | Canal 15 and educational TV names are ambiguous. No dated grid tied to the ILCE Summa Saberes stream was found. |

[Historical 200-feed audit](https://github.com/CJNG20u/xlab-iptv-epg/blob/894778e/EPG-COVERAGE.md)
