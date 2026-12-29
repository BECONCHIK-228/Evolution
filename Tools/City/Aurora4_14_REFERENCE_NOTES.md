# Авроры 4 и 4А — reference evidence and model notes

## Exact registration
- Детсад №14, Авроры 4А: KMC1 194199488512, original 12-point cross footprint, world pivot (734.585876,0,1923.921326).
- Residential Авроры 4: KMC1 89918318592, original 22-point L footprint, world pivot (672.718567,0,1875.190979). Both cell (0,1).
- Measurements in Tools/City/aurora4_14_geometry.json. Site enclosure digitized from provided map and Esri imagery, not a survey; roughly ±2–3 m. Main gate (796.209782,1918.894230), service gate (694.873360,1964.467846).

## Source observations and limitations
- User map screenshots, personally inspected.
- Exact Yandex gallery https://yandex.com/maps/org/tsentr_razvitiya_rebenka_detsky_sad_14/1741075615/gallery/ and exact card https://yandex.com/maps/org/detskiy_sad_14_korpus_1/1741075615/ : personally inspected ten unique downloaded gallery photos (indexed in reference/gallery-index.json). New exterior pastel pink/yellow, colorful Радужная Карусель lettering, circular gable feature, yellow entrance, white canopy, maroon plaque, double glazing, side stair/ramp and red railing, black metal fence with circles, red/green veranda roofs and playground.
- Exact June 2025 Yandex panorama card, pano 1587446982_676902687_23_1750404046, 55.404491/86.116538, viewed actual still preview; vegetation masks facade, interactive full pane stayed blank. Do not claim a full modern panorama inspection.
- Google panorama July 2012, https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=55.404491,86.116538&heading=112&pitch=6 : personally saw kindergarten under construction, validates massing only.
- Google panorama July 2012, https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=55.403845,86.11628&heading=102&pitch=14 : personally saw Авроры 4 southwest, grey exposed brick and narrow rust bands, plinth, glazed balconies, white split-oval ornament on end, circular stair tower window.
- Google panorama July 2012 https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=55.40424,86.11625&heading=155&pitch=12 : personally saw northwest street facade, second entrance, balcony and upper oculus details. Third entrance based on verified count and footprint; exact precise current entrance and rear elevation not fully observed.
- Historical aerial photo 2015: https://i0.wp.com/photos.wikimapia.org/p/00/04/04/31/32_big.jpg : inspected actual image. Cross roof footprint and verandas, older colors. Use current pink/yellow photo evidence rather than old blue palette.
- Public Esri World Imagery export, reference/satellite_esri_url.txt and satellite-esri.jpg: personally inspected actual 1400x1400 imagery and crops. Roofs, veranda structures, fence, paths, tree rows, placement confirmed; image date not exposed.
- Авроры 4 building record: https://dompassport.ru/dom/kemerovo/avrory-2-4/ (10 floors, 3 entrances, 2004–05; material descriptor panel inconsistent with visible brick); https://kemerovo.cian.ru/dom/kemerovskaya-oblast-kemerovo-ulica-avrory-dom-4-1807230/ supports brick/10 floors. No invented storefronts/interiors.

## Model / performance
- Final FBX and editable Blender sources in candidate. KG near 92,490/far 12,383/collision 1176 triangles; A4 near 74,026/far 11,970/collision 336. Twelve covered verandas with connected access walks; 19 existing shared vegetation instances, no duplicate 4K leaf atlas.
- Five reusable 1024² albedos + five reusable matching normal textures, compressed with mips; no source photo reused in final textures.
- References were used for visual/geometric interpretation, not copied into assets. All 105 deliverable files verified against candidate/MANIFEST.sha256.
- Integration wrapper builder and validator: Panos.CityEditor.CityAurora4And14Editor.BuildPrefabs / Verify. Actual Unity import, scene tests and final screenshots are parent integration responsibilities.
