# Live EPG coverage audit

The clean Docker refresh completed at `2026-12-04T03:07:59.008144+00:00`. I compared the HTTP playlist and guide using case-sensitive feed IDs, validated the XMLTV against the official DTD, and checked timestamps and programmes in both the plain and compressed guide. Both guide URLs in the M3U header resolved to the same feed. The client device was outside this test. [XMLTV schema](https://github.com/XMLTV/xmltv/blob/master/xmltv.dtd)

| Playlist group | Selected | On air at measurement | Upcoming | All three UTC dates | Programmes |
| --- | ---: | ---: | ---: | ---: | ---: |
| USA | 59 | 59/59 | 59/59 | 59/59 | 5,565 |
| Mexico | 25 | 13/25 | 25/25 | 23/25 | 1,012 |
| Combined | 84 | 72/84 | 84/84 | 82/84 | 6,577 |

Current coverage means a programme start and stop enclose the measurement time. Upcoming coverage means at least one programme starts after it. Three-date coverage means an airing intersects each UTC date, even if the schedule has gaps.

## Cause and repairs

The previous downloaded XMLTV contained matching channel IDs and upcoming airings for the reported feeds, but 33 of 33 had no on-air programme at the earlier audit time. Many first airings were at 11:00 UTC. The USA grabber now requests the preceding provider date to include programmes still airing after midnight UTC.

The previous XMLTV also had text-only ratings, unsupported series identifiers, and child elements out of schema order. The service now serializes those programme records in XMLTV order and retains the rating value in the standard element. Mexican playlist entries and provider mappings are unchanged.

Cartoon Network East and West use distinct U.S. feeds. The verified Pacific mappings for Cartoon Network West and Cinemax West take precedence over fallback listings. The fallback catalog excludes known non-U.S. mappings for Cartoon Network West, Food Network East, and HGTV East. FNX uses its broadcaster’s FNX NAT listings in Pacific time. [FNX schedule](https://fnx.org/schedule)

## Reported USA feeds

| Feed | Exact ID | On-air title at measurement | Upcoming | UTC dates | Provider |
| --- | --- | --- | --- | ---: | --- |
| Charge! | `Charge.us@SD` | Law & Order: Criminal Intent | Yes | 3/3 | tvpassport.com |
| Cinemax Classics | `CinemaxClassics.us@East` | Flashpoint | Yes | 3/3 | tvpassport.com |
| Cinemax Hits | `CinemaxHits.us@East` | Dawn of the Planet of the Apes | Yes | 3/3 | tvpassport.com |
| Cinemax West | `Cinemax.us@West` | Batman Returns | Yes | 3/3 | tvpassport.com |
| IFC | `IFC.us@East` | Two and a Half Men | Yes | 3/3 | tvpassport.com |
| Movies! | `Movies.us@SD` | Party Girl | Yes | 3/3 | tvpassport.com |
| Movies! KPVM-LD | `Movies.us@KPVMLD` | It Happened on Fifth Avenue (1947) | Yes | 3/3 | ontvtonight.com |
| Comet | `Comet.us@SD` | The X-Files | Yes | 3/3 | tvpassport.com |
| E! | `E.us@East` | Couples Retreat | Yes | 3/3 | tvpassport.com |
| Fuse | `Fuse.us@East` | Cheaters | Yes | 3/3 | tvpassport.com |
| Great Entertainment Television | `GreatEntertainmentTelevision.us@SD` | House | Yes | 3/3 | ontvtonight.com |
| MTV | `MTV.us@East` | The Wolf of Wall Street | Yes | 3/3 | tvpassport.com |
| Roar | `Roar.us@SD` | Saturday Night Live | Yes | 3/3 | ontvtonight.com |
| The Nest | `TheNest.us@SD` | Cajun Pawn Stars | Yes | 3/3 | tvpassport.com |
| American Heroes Channel | `AmericanHeroesChannel.us@SD` | Codes and Conspiracies | Yes | 3/3 | tvpassport.com |
| Animal Planet | `AnimalPlanet.us@East` | Pit Bulls and Parolees | Yes | 3/3 | tvpassport.com |
| Investigation Discovery | `InvestigationDiscovery.us@East` | My Brother's Killer | Yes | 3/3 | tvpassport.com |
| We TV | `WeTV.us@East` | NCIS | Yes | 3/3 | tvpassport.com |
| Boomerang | `Boomerang.us@SD` | Clarence | Yes | 3/3 | tvpassport.com |
| Disney Junior | `DisneyJunior.us@East` | Bluey | Yes | 3/3 | tvpassport.com |
| Starz Kids & Family | `StarzKidsFamily.us@East` | Centurion: The Dancing Stallion | Yes | 3/3 | tvpassport.com |
| Cartoon Network | `CartoonNetwork.us@East` | Family Guy | Yes | 3/3 | tvpassport.com |
| Cartoon Network West | `CartoonNetwork.us@West` | Bob's Burgers | Yes | 3/3 | tvpassport.com |
| MeTV Toons | `MeTVToons.us@SD` | Cartoon All-Stars | Yes | 3/3 | tvinsider.com |
| Laff | `Laff.us@SD` | The Middle | Yes | 3/3 | tvpassport.com |
| Starz Comedy | `StarzComedy.us@East` | Phat Beach | Yes | 3/3 | tvpassport.com |
| Positiv TV | `PositivTV.us@SD` | Christmas With the Karountzoses | Yes | 3/3 | tvpassport.com |
| Showtime Family Zone | `ShowtimeFamilyZone.us@East` | Race for Your Life, Charlie Brown! | Yes | 3/3 | tvpassport.com |
| Cooking Channel | `CookingChannel.us@SD` | Cheap Eats | Yes | 3/3 | tvpassport.com |
| Food Network | `FoodNetwork.us@East` | Holiday Wars | Yes | 3/3 | tvpassport.com |
| FNX | `FNX.us@SD` | Cheyenne and Arapaho Productions Podcast | Yes | 3/3 | fnx.org |
| Fun Roads | `FunRoads.us@SD` | Chasin' the Sun | Yes | 3/3 | tvpassport.com |
| HGTV | `HGTV.us@East` | House Hunters International | Yes | 3/3 | tvpassport.com |

33 of the 33 reported feeds had both a current and an upcoming programme.

## Removed USA feeds

| Feed | Exact ID |
| --- | --- |
| TCM | `TCM.us@East` |
| TVS Drive In Movie | `TVSDriveInMovie.us@SD` |
| TVS Film Noir Network | `TVSFilmNoirNetwork.us@SD` |
| TVS Flashback Network | `TVSFlashbackNetwork.us@SD` |
| TVS Vintage Network | `TVSVintageNetwork.us@SD` |
| TVS Hi Tops | `TVSHiTops.us@SD` |
| TVS Pinball Network | `TVSPinballNetwork.us@SD` |
| TVS Comedy Network | `TVSComedyNetwork.us@SD` |
| TVS Cipher Network | `TVSCipherNetwork.us@SD` |
| TVS Classic Movies | `TVSClassicMovies.us@SD` |
| TVS Hollywood History | `TVSHollywoodHistory.us@SD` |
| TVS Mainstreet | `TVSMainstreet.us@SD` |
| TVS Nostalgia | `TVSNostalgia.us@SD` |
| TVS Nostalgia Movies | `TVSNostalgiaMovies.us@SD` |
| TVS Pet Parade Network | `TVSPetParadeNetwork.us@SD` |
| TVS Quiz Show Network | `TVSQuizShowNetwork.us@SD` |
| TVS Talk Network | `TVSTalkNetwork.us@SD` |
| TVS Tally Ho | `TVSTallyHo.us@SD` |
| TVS Tavern | `TVSTavern.us@SD` |
| TVS Western Movie | `TVSWesternMovie.us@SD` |
| Arkansas PBS | `PBS.us@KETS` |
| KQED-DT2 | `PBS.us@KQED` |
| KVIE-DT2 | `PBS.us@KVIE` |

[Previous 107-feed audit](https://github.com/CJNG20u/xlab-iptv-epg/blob/39613e9/EPG-COVERAGE.md)
