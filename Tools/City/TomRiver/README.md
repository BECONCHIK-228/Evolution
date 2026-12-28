# Tom River terrain

The original editable city retains its flat ground at 0 m outside the mapped main river. Two source OSM relations (127201, 127202) define the continuous Tom, including holes/islands. The original KMC water face order and x/z coordinates are retained; only faces of the Tom move to y = −6.40 m. Lakes and other rivers retain the former height. The bed descends smoothly to −9.50 m over the first 9 m inside the bank, so the very edge of the original surface is intentionally covered by the sloping bank.

The compressed resource stores adaptive quads expressing a reference −5.50 m height shape in cm precision; runtime scales the stored height by 9.50 / 5.50, preserving the original bank grid, dry-ground datum and exact seams. The binary resource is deliberately unchanged. A 2 m grid resolves the transition; elsewhere larger, provably level squares preserve stable joins and avoid constructing large uniform terrain grids. Unity uses indexed vertices and the ordinary terrain collider name (Рельеф), so the ground editor and physics work as before. Water has no collider. The editor's Water layer still controls visibility of both water meshes.

All nine original bridge-tagged street/path centerlines over the Tom retain their original x/z and use flat playable road heights at the common datum: the four related to the new Kuznetsky bridge keep their existing bridge module (supports extended down to the local bed), and simple merged structural plates/columns are placed beneath the two other paired-road crossings, including the Kuzbass bridge. There is no second drivable asphalt layer. Non-bridge roads do not intersect the depression on the source KMC road-center samples.

## Regenerate
From the repository root, using Python 3 (standard library):
```
python3 Tools/City/TomRiver/generate.py
python3 Tools/City/TomRiver/crossing_tables.py
```
Add `--check` to validate the existing artifacts. `generate.py` reads the original KMC1 mesh in Game/Assets/Resources/Kemerovo/City.bytes and the checked-in source ring coordinates. If the city source is regenerated, rerun these tools. External map imagery is not stored. `crossing_tables.py` updates only the data block in the native structure module. The terrain hook in CityChunk.Build runs directly after skipping the former DEM floats.

Sources: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0; original Kemerovo GeoPackage, river relations [127201](https://www.openstreetmap.org/relation/127201), [127202](https://www.openstreetmap.org/relation/127202); source bridge ways 374799117, 1296213578, 1190404653, 1062254681 and 1231657325, with original KMC road widths and projection. Heights, support placement and structural appearance are game approximations, not survey or construction data.
