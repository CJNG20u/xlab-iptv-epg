# Live EPG coverage audit

The clean Docker deployment completed its first refresh at `2026-12-04T02:03:31.961388+00:00`. The preceding deployment supplied an aggregate baseline of 85/200. Baseline feed IDs and country totals were unavailable, so the audit checked every selected ID.

| Playlist group | Selected | Current or future | On air at measurement | Future start | All three UTC dates represented | Programmes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| USA | 100 | 82 | 44 | 82 | 61 | 5615 |
| Mexico | 100 | 32 | 18 | 32 | 27 | 1462 |
| Total | 200 | 114 | 62 | 114 | 88 | 7077 |

121 feeds had eligible mappings. 7 mapped feeds returned zero valid current or future entries. Three-date coverage means at least one real airing intersected each date; a day can still contain gaps.

The Roku XMLTV listing supplied 48 programmes for FOX LOCAL Tampa Bay and 117 for ABC7 Sarasota. The local streams carry digital news schedules, which differ from the stations’ full over-the-air lineups.

GatoTV timed out before returning programmes in this environment. TVTV returned HTTP 404 for all 15 attempted requests. A different network or later refresh can change availability.

## How the feed IDs were investigated

The IPTV-org revision contains 541 mapping XML files with 180,680 provider rows, including 149,001 unmapped rows. Each of the 200 feed IDs was checked for exact XMLTV IDs, station calls, aliases in IPTV-org channel metadata, and similar provider labels. Where a label was ambiguous, the playlist URL, specific market, broadcaster information, subchannel or platform’s own identifier determined eligibility. A label match alone was insufficient. The bounded XMLTV sources were limited to Roku, Pluto UK and Mexico-only listings. Only selected IDs were imported.

## Remaining feeds

| Playlist group | Exact playlist ID | Finding |
| --- | --- | --- |
| USA | `ClassicCinema.us@SD` | The selected Bozztv Classic Cinema feed has no dated entry; Tata Play’s Indian Classic Cinema listing identifies a different service. |
| USA | `TCM.us@West` | The TCM publisher confirms a distinct West feed. IPTV-org’s TCM candidates are East or international; the publisher’s West player exposes now/next only. |
| USA | `BarkTV.us@SD` | Eligible sources (xumo.tv) produced no validated current or future programme in this run. |
| USA | `Roar.us@WTVF` | The selected Amagi feed has no verified station-specific ROAR listing; listings for WTVF CBS and NewsChannel 5+ refer to different feeds. |
| USA | `IONPlus.us@East` | Eligible sources (ionplustv.com, tvtv.us) produced no validated current or future programme in this run. |
| USA | `Roar.us@KOKITV` | KOKI is listed as a ROAR affiliate, but the selected URL identifies a KOKI Breaking News stream. The cable broadcast listing cannot verify that digital lineup. |
| USA | `YoutooAmerica.us@KVVBLD` | National YouToo America and other affiliate listings do not identify the selected KVVB-LD feed. |
| USA | `Roar.us@KCWX` | KCWX listings include MyNetworkTV, 2 Plus and other subchannels; the selected KCWX streaming schedule was not confirmed. |
| USA | `TrueCrimeNetwork.us@SD` | Eligible sources (tvtv.us) produced no validated current or future programme in this run. |
| USA | `UnivisionTlnovelas.us@SD` | Eligible sources (gatotv.com, tvtv.us) produced no validated current or future programme in this run. At least one candidate was unreachable. |
| USA | `CameraSmileTV.us@SD` | Selected Bozztv Camera Smile channel; no dated programme source identified. |
| USA | `RetroTV.us@East` | On TV Tonight has two generic Retro TV rows. Neither identifies the East FreeCast feed selected in the playlist. |
| USA | `TVSFamilyChannel.us@SD` | The selected TVS-owned stream is distinct from Canadian Family and US Family Channel listings. No dated lineup for this TVS feed was found. |
| USA | `ChefChampion.us@SD` | Selected Bozztv Chef Champion feed; no dated programme source identified. |
| USA | `ChefRocShow.us@SD` | Selected Bozztv Chef Roc Show feed; show and episode pages lack a schedule for the linear stream. |
| USA | `Create.us@SD` | Eligible sources (tvtv.us) produced no validated current or future programme in this run. |
| USA | `FlowersTVUSA.us@SD` | The selected YuppTV US Flowers signal is separate from India-facing Flowers schedules; no US airtimes were verified. |
| USA | `KIIOLD101.us@HD` | Eligible sources (tvtv.us) produced no validated current or future programme in this run. |
| Mexico | `DePeliculaPlus.mx@SD` | Mexican lineups identify De Película Plus separately; GatoTV’s De Película and De Película Multiplex could not be verified as the selected Plus feed. |
| Mexico | `MyTimeMovieNetwork.mx@SD` | The stream identifies Samsung Mexico; the Plex and Samsung listings found identify other countries. The checked Samsung Mexico XMLTV path returned 404. |
| Mexico | `PopcornCentral.mx@SD` | The Mexican movie stream is distinct from listings for similarly named movie rails. No dated linear lineup was found. |
| Mexico | `GikTVMX.mx@SD` | No matching provider catalog row or verified dated grid was found for GikTVMX. |
| Mexico | `IERTBCSCanal82.mx@SD` | Selected Baja California Sur service; national stations using virtual 8.2 cannot establish a match. |
| Mexico | `TeleplaySureste.mx@SD` | The operator publishes a live channel, clips and an app for its southeast Mexico service. No dated forward schedule was verified. |
| Mexico | `VBMediaTV.mx@SD` | No matching provider catalog row or verified dated grid was found for VB Media TV. |
| Mexico | `ZAZ.mx@SD` | The current ZAZ broadcaster provides a live service and FAQ; no dated schedule was verified for this stream. |
| Mexico | `ElChavoTV.mx@HD` | Series episode listings and other El Chavo FAST variants do not verify the timetable of this feed. |
| Mexico | `15TV.mx@SD` | No matching provider catalog row or verified dated grid was found for 15TV. |
| Mexico | `8NTV.mx@SD` | The broadcaster exposes the NTV live stream; listings examined did not supply dated programme entries for this feed. |
| Mexico | `AntenaTV.mx@SD` | The same-name IPTV-org candidate is a foreign Antena TV; no Mexican schedule verified. |
| Mexico | `AsiSucedeGuanajuato.mx@SD` | Searches under Canal 71 Celaya and Así Sucede found the local service and individual news times, without a verified full grid. |
| Mexico | `B15Fresnillo.mx@SD` | The operator publishes a dedicated Canal 15 Fresnillo live page without a dated programme grid. |
| Mexico | `B15Zacatecas.mx@SD` | The operator publishes a separate Canal 15 Zacatecas live page without a dated programme grid. |
| Mexico | `CaliforniaMediosTV.mx@SD` | No matching provider catalog row or verified dated grid was found for California Medios TV. |
| Mexico | `XHTTGTDT.mx@SD` | No provider row or dated local grid identified the XHTTG-TDT call sign; a generic channel number is ambiguous. |
| Mexico | `Canal13Bajio.mx@SD` | Telsusa lists a dedicated Bajío stream. The broadcaster’s single network timetable has no Bajío-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Campeche.mx@SD` | Telsusa lists a dedicated Campeche stream. The broadcaster’s single network timetable has no Campeche-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Chiapas.mx@SD` | Telsusa lists a dedicated Chiapas stream. The broadcaster’s single network timetable has no Chiapas-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Guadalajara.mx@SD` | Telsusa lists a dedicated Guadalajara stream. The broadcaster’s single network timetable has no Guadalajara-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Michoacan.mx@SD` | Telsusa lists a dedicated Michoacán stream. The broadcaster’s single network timetable has no Michoacán-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Oaxaca.mx@SD` | Telsusa lists a dedicated Oaxaca stream. The broadcaster’s single network timetable has no Oaxaca-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Puebla.mx@SD` | Telsusa lists a dedicated Puebla stream. The broadcaster’s single network timetable has no Puebla-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Tabasco.mx@SD` | Telsusa lists a dedicated Tabasco stream. The broadcaster’s single network timetable has no Tabasco-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal13Tapachula.mx@SD` | Telsusa lists a dedicated Tapachula stream. The broadcaster’s single network timetable has no Tapachula-specific local inserts or dates to verify for this feed. |
| Mexico | `Canal30Cintalapa.mx@SD` | No matching provider catalog row or verified dated grid was found for Canal 30 Cintalapa. |
| Mexico | `Canal5TVCozumel.mx@SD` | The Cozumel station has no verified provider grid; national XHGC Canal 5 is a different listing. |
| Mexico | `Canal5.mx@XETTDT` | The selected XET-TDT retransmitter is distinct from XETV in Tijuana and XHGC in Mexico City. No exact retransmitter grid was verified. |
| Mexico | `CBTVMichoacan.mx@SD` | No matching provider catalog row or verified dated grid was found for CB TV Michoacan. |
| Mexico | `CreaLaTV.mx@SD` | The Mexicali broadcaster publishes a generic weekly page with template placeholders and no effective dates. A current three-day lineup could not be confirmed. |
| Mexico | `DespiertaTV.mx@SD` | No matching provider catalog row or verified dated grid was found for Despierta TV. |
| Mexico | `EclipseTV.mx@SD` | No matching provider catalog row or verified dated grid was found for Eclipse TV. |
| Mexico | `ExpresaTV.mx@SD` | No matching provider catalog row or verified dated grid was found for Expresa TV. |
| Mexico | `XHBZCTDT.mx@SD` | The apparent On TV Tonight Canal 8 hit identifies XHNSS in Nogales, a different call sign. |
| Mexico | `ImagenTV.mx@SD` | The retained OTTera URL is separate from the Pluto Imagen TV+ URL that shares the IPTV-org feed ID. The publisher describes TV+ as a separate service; no exact OTTera schedule confirmed. |
| Mexico | `MC.mx@SD` | Eligible sources (gatotv.com) produced no validated current or future programme in this run. At least one candidate was unreachable. |
| Mexico | `MultimediosBajio.mx@SD` | The broadcaster’s stream selector confirms Bajío. The tested schedule URL serves the Monterrey grid, and no independent Bajío programme response was verified. |
| Mexico | `MultimediosCDMX.mx@SD` | The broadcaster’s stream selector confirms Ciudad de México. The tested schedule URL serves the Monterrey grid, and no independent Ciudad de México programme response was verified. |
| Mexico | `MultimediosCiudadJuarez.mx@SD` | The broadcaster’s stream selector confirms Ciudad Juárez. The tested schedule URL serves the Monterrey grid, and no independent Ciudad Juárez programme response was verified. |
| Mexico | `MultimediosGuadalajara.mx@SD` | The broadcaster’s stream selector confirms Guadalajara. The tested schedule URL serves the Monterrey grid, and no independent Guadalajara programme response was verified. |
| Mexico | `MultimediosLaguna.mx@SD` | The broadcaster’s stream selector confirms Laguna. The tested schedule URL serves the Monterrey grid, and no independent Laguna programme response was verified. |
| Mexico | `MultimediosPuebla.mx@SD` | The broadcaster’s stream selector confirms Puebla. The tested schedule URL serves the Monterrey grid, and no independent Puebla programme response was verified. |
| Mexico | `MultimediosSaltillo.mx@SD` | The broadcaster’s stream selector confirms Saltillo. The tested schedule URL serves the Monterrey grid, and no independent Saltillo programme response was verified. |
| Mexico | `NayaritComunica.mx@SD` | No matching provider catalog row or verified dated grid was found for Nayarit Comunica. |
| Mexico | `XHFGLTDT.mx@SD` | The candidate is WWL NewsChannel 15 in Louisiana, a different call sign and market. |
| Mexico | `NueveTV.mx@SD` | The broadcaster identifies the selected stream as XHSLS, San Luis Potosí. Its show pages lack a dated grid; XEQ/Televisa El Nu9ve is distinct. |
| Mexico | `Radiotele.mx@SD` | Catalog name hits identify services such as Croatian Radio-Television. No matching Mexican programme lineup verified. |
| Mexico | `RalyTV.mx@SD` | No matching provider catalog row or verified dated grid was found for Raly TV. |
| Mexico | `SIPSETV81.mx@SD` | SIPSE identifies the Mérida stream separately, with programme clips and announcements but no dated multi-day grid found. |
| Mexico | `SIPSETVCUN81.mx@SD` | SIPSE identifies Cancún’s TVCUN separately; listing shared shows does not establish the Cancún lineup. |
| Mexico | `XHZHZTDT.mx@SD` | The selected signal is SIZART Canal 24 Zacatecas. Similar Canal 24 candidates identify unrelated markets and no dated SIZART grid was verified. |
| Mexico | `SuperChannel12.mx@SD` | The broadcaster advertises a weekly grid in its app. An independently usable public dated source for the selected Piedras Negras feed was not verified. |
| Mexico | `Super9TV.mx@SD` | No matching provider catalog row or verified dated grid was found for Super9 TV. |
| Mexico | `TELE4Ojocaliente.mx@SD` | No matching provider catalog row or verified dated grid was found for TELE 4 Ojocaliente. |
| Mexico | `TVGuanajuato.mx@SD` | The selected Ours Network stream differs from the state broadcaster’s verified TVCUATRO 4.1 signal. |
| Mexico | `TVIndependencia.mx@SD` | No matching provider catalog row or verified dated grid was found for TV Independencia. |
| Mexico | `TVLibertad.mx@SD` | The catalog TVLIBERTAD candidate belongs to a Peruvian lineup; no exact Mexican source verified. |
| Mexico | `TVMarLaPaz.mx@SD` | TV Mar publishes a La Paz live page and programme information; a dated multi-day grid for La Paz was not verified. |
| Mexico | `TVMarLosCabos.mx@SD` | TV Mar publishes a Los Cabos live page and programme information; a dated multi-day grid for Los Cabos was not verified. |
| Mexico | `TVMarPuertoVallarta.mx@SD` | TV Mar publishes a Puerto Vallarta live page and programme information; a dated multi-day grid for Puerto Vallarta was not verified. |
| Mexico | `TVMigrante.mx@SD` | No matching provider catalog row or verified dated grid was found for TV Migrante. |
| Mexico | `TVPCuliacan.mx@SD` | TV Pacífico identifies a separate Culiacán service and offers show pages; no dated Culiacán grid was found. |
| Mexico | `TVPLosMochis.mx@SD` | TV Pacífico identifies a separate Los Mochis service and offers show pages; no dated Los Mochis grid was found. |
| Mexico | `TVPMazatlan.mx@SD` | TV Pacífico identifies a separate Mazatlán service and offers show pages; no dated Mazatlán grid was found. |
| Mexico | `TVPObregon.mx@SD` | TV Pacífico identifies a separate Ciudad Obregón service and offers show pages; no dated Ciudad Obregón grid was found. |
| Mexico | `ILCECanal15SummaSaberes.mx@SD` | Canal 15 and educational TV names are ambiguous. No dated grid tied to the ILCE Summa Saberes stream was found. |
| Mexico | `ElSonorense.mx@SD` | No matching provider catalog row or verified dated grid was found for El Sonorense. |

## Public sources checked

- [IPTV-org EPG catalog at the image’s revision](https://github.com/iptv-org/epg/tree/d551d6552680b080c063de573ce61c056001f17c/sites)
- [FOX LOCAL distribution and programming](https://www.fox13news.com/fox-local)
- [WWSB streaming feed information](https://www.mysuncoast.com/livestream/)
- [Roku listings and station IDs in the IPTV-org catalog](https://github.com/iptv-org/epg/blob/d551d6552680b080c063de573ce61c056001f17c/sites/i.mjh.nz/i.mjh.nz_roku.channels.xml)
- [Capital 21 weekly grid](https://www.capital21.cdmx.gob.mx/en-vivo)
- [TVCUATRO 4.1 dated programme grid](https://tvcuatro.tv/4-1/)
- [UDG TV broadcaster page](https://udgtv.com/canal44/programacion)
- [UDG TV dated listings](https://programaciontv.com.mx/canal/canal-44-udgtv/)
- [Canal 6 Multimedios schedule and region selector](https://www.multimediostv.com/programacion)
- [EPGShare Mexico-only listing](https://epgshare01.online/epgshare01/epg_ripper_MX1.xml.gz)
- [Samsung’s confirmation of the Azteca Uno delayed service](https://news.samsung.com/mx/en-samsung-tv-plus-sabemos-lo-que-te-gusta-y-por-eso-traemos-mas-contenido-de-tv-azteca-para-los-hogares-mexicanos)
- [TCM East and West streaming services](https://tcmdigitalhelp.zendesk.com/hc/en-us/articles/38986146637207-Can-I-watch-a-live-broadcast-of-TCM-on-Watch-TCM)
- [Telsusa’s regional streams](https://canal13mexico.com/online/)
- [Telsusa’s network grid](https://canal13mexico.com/programacion/)
- [Nueve TV San Luis Potosí](https://www.nuevetvslp.gob.mx/)
- [SIPSE regional streams](https://www.sipseplay.com/television/)
- [TV Pacífico’s station roster](https://tvpacifico.mx/somos)
- [TV Mar’s regional programme pages](https://tvmar.tv/programas)
- [B15 Canal 15 Zacatecas](https://b15.com.mx/canal15zacatecas/)
- [B15 Canal 15 Fresnillo](https://b15.com.mx/canal15fresnillo/)
- [CreaLaTV weekly timetable](https://www.creala.tv/horarios/)
- [Super Channel 12 official app and schedule information](https://superchannel12.com/app)
- [8NTV live channel](https://www.ntv.com.mx/envivo/)
- [ZAZ broadcaster FAQ](https://www.zaztv.com/faq)
