# Route 10 geometry provenance

**Game design:** complete ordinary historic loop via Шахта «Северная», КЭМЗ and Железнодорожный вокзал, not the current temporary passenger timetable. This restores the continuous physical track route in the game. It does not assert the reconstructed alignment is usable by passengers now.

**Public geodata:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0; [relation 4581087](https://www.openstreetmap.org/relation/4581087). Source snapshot checked 28 December 2026, 17:26 UTC. Overpass API queries, source JSON, exact projection and reconstruction inputs are included. No map tiles, satellite photos, panorama photos, or personally identifying contributor metadata are copied into these assets.

Queries:
- `[out:json][timeout:30];rel(4581087);(._;>>;);out body;`
- `[out:json][timeout:30];way["railway"~"^(tram|construction)$"](55.341,86.055,55.43,86.133);(._;>;);out body;`

**Projection:** match original city import: X=(longitude−86.106)×111320×cos(55.387°); Z=(latitude−55.387)×111320 metres. The initial directed route relation had two omitted connecting links. Both repaired along actual explicitly mapped one-way railway geometry: first way 1287255806, second 1193029061+311427342. No unsupported straight-line reconstruction. The original source GeoPackage (BBBike extract supplied by project owner) independently agrees with all repaired node positions within 0.00071m (rounding), and its entire circuit agrees to 0.01m. Physical stop_position nodes on the track, not obsolete member roles off the track, are used. Map geometry is not a land survey.

- Ordinary full geometry: approx. 12,310.75m from station to mine, 11,285.37m mine to station, 23,596.12m combined in horizontal projection; authored visual adjustments introduce metre-scale differences.
- June 2026 reported the temporary removal of the historical central section from КЭМЗ through Дзержинского/Ноградская and Ленина to the station. [Mayor statement reported by РИА Кузбасс, 15 June 2026](https://kuzbass.media/2026/06/15/148187.html) and [regional press-service report via НИА-Кузбасс](https://kuzzbas.ru/news/society/80077.html).
- [Yandex current temporary service](https://yandex.com/maps/64/kemerovo/routes/tramway_10/796d617073626d313a2f2f7472616e7369742f6c696e653f69643d32313235353537383536266c6c3d38362e30353030383325324335352e333831313337266e616d653d313026723d3930303026747970653d7472616d776179/) and [transphoto reference ordinary historic operation](https://relay.transphoto.org/city/227/) clarify the route scope. November 2026 mayor interview reported the station segment under work until 2027 ([source](https://ngs42.ru/text/transport/2026/11/23/76782757/)). Historical published driver/stop order around the asymmetric southern loop varies. The implementation uses OSM's actual directed physical loop and current stored map geometry, not an agency GTFS schedule.

Rebuild the source geometry:
```sh
python3 Tools/City/Route10/build_route.py Tools/City/Route10/source
```
This reads the two captured Overpass outputs and regenerates route.json. The shared source road extracts are project-local OSM derivatives, not live third-party map imagery. rail_axes.json documents old authored rail meshes/Logovoe geometry for conductor reuse, not extra railway ways.
