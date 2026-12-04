# Live EPG coverage audit

The fresh Docker refresh completed at `2026-12-04T03:29:36.636087+00:00`. The served playlist and guide used the same 84 exact IDs. The plain and compressed guides matched byte for byte after decompression. The guide passed the official XMLTV DTD. The original playlist file and USA provider mappings were unchanged. [XMLTV DTD](https://github.com/XMLTV/xmltv/blob/master/xmltv.dtd)

| Lineup | Current | Upcoming | All three UTC dates | Programmes |
| --- | ---: | ---: | ---: | ---: |
| USA | 59/59 | 59/59 | 59/59 | 5,584 |
| Mexico | 24/25 | 25/25 | 25/25 | 1,223 |
| Combined | 83/84 | 84/84 | 84/84 | 6,807 |

Current means a valid programme enclosed the measurement instant. Upcoming means a programme starts after it. Three-date coverage requires an airing on each requested UTC date.

## Mexican provider dates and regional identities

The previous XMLTV had future entries for the 11 reported feeds and no current entry for any of them at its audit instant. The affected per-day providers now request the preceding listings date. The published guide still covers the current UTC date and the next two dates, including airings already in progress. The affected feeds keep trying eligible alternatives when current data is missing.

The Golden Premier cross-check paired Mi.tv Colombia’s 05:32 UTC entry with GatoTV’s 00:32 at UTC−05. That instant is 02:32 in Buenos Aires and 23:32 on the preceding date in Mexico City. The published guide preserves source offsets and compares instants in UTC. TLNovelas Mexico and TLNovelas Latin America use separate listings. Discovery Home & Health South uses an Argentina listing. Azteca 7 uses the verified XHIMT Mexico City schedule with individual programme titles. The generic station listing and Honduras variant are excluded, and schedule placeholders are excluded from coverage. [Golden Premier listing](https://www.gatotv.com/canal/golden_premier) · [Argentina guide](https://mi.tv/ar/programacion) · [Mexico guide](https://mi.tv/mx/programacion)

The live XHIMT guide listed Monterrey vs. Chivas de Guadalajara beginning at 02:45 UTC, ahead of the broadcaster’s announced 03:00 UTC kickoff. [TV Azteca’s match announcement](https://www.tvazteca.com/azteca7/chismes-deportivos/partidos-que-transmitira-azteca-7-de-las-semifinales-de-la-liga-bbva-mx/)

## All 25 Mexican feeds

| Feed ID | Previous current | Current title | Upcoming | UTC dates | Primary provider and key |
| --- | --- | --- | --- | ---: | --- |
| `AzCinema.mx@SD` | No | Río escondido | Yes | 3/3 | mi.tv / cl#az-cinema |
| `CineLatino.mx@SD` | No | Las Zetas | Yes | 3/3 | mi.tv / ar#cine-latino |
| `ClaroCinema.mx@SD` | Yes | Persíguelas Y Alcánzalas | Yes | 3/3 | siba.com.co / 985 |
| `DePeliculaLatinAmerica.mx@SD` | No | El fugitivo | Yes | 3/3 | mi.tv / ar#de-pelicula |
| `Filmex.mx@SD` | Yes | El hijo del palenque | Yes | 3/3 | roku-local / 1e2a4ec82eb65f729ad7484337c0bcd4 |
| `FilmexClasico.mx@SD` | Yes | Contra viento y marea | Yes | 3/3 | roku-local / 50cd4d6c632d5172834eb5b77fa395c6 |
| `GoldenPremier.mx@SD` | No | El poderoso Victoria | Yes | 3/3 | mi.tv / co#golden-premier-hd |
| `GoldenPremier2.mx@SD` | Yes | Sin señas particulares | Yes | 3/3 | epgshare-mx1 / Canal.Golden.Premier.2.mx |
| `MultiPremier.mx@SD` | No | Inglés chapurreado | Yes | 3/3 | mi.tv / gt#multipremier |
| `AztecaInternacional.mx@SD` | Yes | Mujeres rompiendo el silencio | Yes | 3/3 | roku-local / 5e709cfe55d955ec899903cde681a5a4 |
| `bitMe.mx@SD` | Yes | Dragon Ball GT | Yes | 3/3 | epgshare-mx1 / Canal.BitMe.mx |
| `bitMeLatinAmerica.mx@SD` | Yes | Dragon Ball GT | Yes | 3/3 | programacion.tcc.com.uy / 266 |
| `AzCorazon.mx@SD` | No | Cosas de la vida | Yes | 3/3 | mi.tv / ar#az-corazon |
| `TlnovelasLatinAmerica.mx@SD` | No | El privilegio de amar | Yes | 3/3 | mi.tv / ar#tlnovelas |
| `TlnovelasMexico.mx@SD` | No | El privilegio de amar | Yes | 3/3 | mi.tv / mx#tlnovelas |
| `NationalGeographic.mx@SD` | Yes | Tucci en Italia | Yes | 3/3 | epgshare-mx1 / Canal.National.Geographic.(México).mx |
| `DistritoComedia.mx@SD` | Yes | Una familia de diez | Yes | 3/3 | epgshare-mx1 / Canal.Distrito.Comedia.mx |
| `Azteca7.mx@SD` | No | Fútbol Mexicano Primera División | Yes | 3/3 | tvpassport.com / azteca-xhimt-mexico-city-mexico/14828 |
| `AztecaUno.mx@SD` | Yes | La granja VIP | Yes | 3/3 | epgshare-mx1 / Canal.Azteca.Uno.mx |
| `AztecaUno.mx@Plus1` | No | — | Yes | 3/3 | — |
| `Canal5.mx@SD` | Yes | Liga MX Apertura 2026 | Yes | 3/3 | epgshare-mx1 / Canal.5.de.México.(XHGC).mx |
| `LasEstrellas.mx@SD` | Yes | Sabor a ti | Yes | 3/3 | epgshare-mx1 / Canal.2.de.México.(Canal.Las.Estrellas.-.XEW).mx |
| `LasEstrellasLatinAmerica.mx@SD` | No | Burócratas | Yes | 3/3 | mi.tv / ar#canal-de-las-estrellas |
| `MVSTV.mx@SD` | Yes | Sin filtros | Yes | 3/3 | epgshare-mx1 / MVS.TV.mx |
| `DiscoveryHomeHealthLatinAmerica.mx@South` | No | Dra. Sandra Lee: especialista en piel | Yes | 3/3 | mi.tv / ar#discovery-home-and-health |

## Remaining gaps

- `AztecaUno.mx@Plus1` had no current airing at the measurement instant. Its first upcoming entry began at 03:30 UTC, and it had airings on all three dates. This feed was outside the 11 requested repairs.

[Previous USA repair audit](https://github.com/CJNG20u/xlab-iptv-epg/blob/569fb20/EPG-COVERAGE.md)
