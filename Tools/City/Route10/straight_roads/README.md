# Kuznetsky avenue frontage walk

The source frontage carriageway (OSM 86188217, native KMC 88256734208) is a continuous 5.5 m road with stock 1.4 m sidewalk. The abrupt widened sidewalk edge shown in the screenshot is caused by a separate 1.8 m pedestrian way 1280534814, beginning at the shared node in the frontage road and turning approximately 90 degrees at (-2118.8165, -2575.5774) before it follows the frontage. Its later elevated approach is unrelated and remains unchanged.

The native rendering hook rounds only the first tangent bend, at the exact confirmed cell/road ID/width/source coordinates and approach bearings. It uses a 2.2 m tangent setback and approximately 2.2 m turning radius, sampled every ≤.25 m. This removes the square protruding corner while preserving the original sidewalk width, source endpoints, later path, native collision and road-editor selection. Custom moved/raised paths do not qualify. No carriageway axis, width, lane marking, rail track, building or other pedestrian path is changed.

The local geometry data and original survey are documented in walk_corners.json. The scan of ordinary isolated straight same-name/same-lane road seams found no unprotected abrupt width discontinuity; the 19 former transitions around junctions mostly reflect real lane-count and road-width changes and belong to the separate intersection package.

Source road/footway geometry: © OpenStreetMap contributors (ODbL), existing Kemerovo city importer. The local rounded join is a game design approximation.
