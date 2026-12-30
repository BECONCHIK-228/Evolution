# West sector — editable procedural source
This folder rebuilds the two approved FBXs without reference photos, copied fonts, a live checkout, an Internet connection, or a Unity instance. All coordinates derive from the two fixed project KMC1 samples under source/. Preserve their IDs and pivots. Dependencies: Python 3, Pillow, Blender 5.x with FBX support; Cyrillic Arial family or typographically similar local fonts. No game dependencies added. On Linux and Windows use installed Arial or set WEST_FONT_DIR; alternative local Liberation/DejaVu variants are accepted but will not precisely match Mac lettering.

In this folder:
1. `python3 source/atlas.py` (prepares editable swatches and an original 2048×1024 atlas).
2. `blender -b --factory-startup --threads 2 --python-exit-code 5 --python source/build_west.py` (both metric FBXs + integration_manifest.json).
3. `blender -b --factory-startup --threads 2 --python-exit-code 5 --python source/check_west.py` (fresh import; normal-aware front-face BVH probes, road-facing aperture, walls, deck levels, 2.14 m of free vertical space above both spirals).
4. `python3 source/probes.py` (garage-unity-probes.json for native physics, in metres with exact world XYZ rays). Native Unity remains a separate acceptance step.

Each model: 1 texture/material for near detail; independent LOD0, LOD1 and unrendered coarse _Collision. FBX -Z forward, Y up. For Shakhterov78 use a non-convex static collider (not convex hull of garage); for both keep exact live mirrored-import convention and identity overrides. No real photos, transient cars/people or speculative branded signs as game assets. QA does not claim road-network connectivity or surgical measurements of interiors.

Final polish: two low concrete foundation disks within spiral footprints, 16 new ray samples under both towers, and fully front-/back-facing sun relief without duplicate internal letters. The surrounding grass remains intact. Frozen local FBX reimport: 101/101 normal-aware checks, world-space garage table: 162/162. The output FBX/PNG files remain outside authoring/ to avoid repository duplication.
