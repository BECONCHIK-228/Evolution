# Shakhtyorov 80, 82 and 82A: model sources

Source geometry, authored UV atlases, frontage logic, original building metadata and ten residential entrance map pins. The build tool creates an **independent empty/new working directory**. It does not open Unity, modify the active project, publish or commit. Props and roof detail affect only render meshes. Collider paths near each entrance have their own sampling positions, including a bent 15-point walking route at the salon.

## Build and validate
macOS: Python 3.9+, Pillow 11.x, NumPy 2.x, Arial Bold from the system Supplemental fonts; tested with Blender 5.3.1. On another system set Q7684_FONT to a Cyrillic/Latin font with equivalent metrics, preferably Arial Bold; substituting a font changes the atlas graphics. Start from this directory or pass an absolute path to the script:

    python3 rebuild.py --out ~/Desktop/north-model-review

If Blender is not on PATH or in the standard Mac location, pass --blender /path/to/blender. This produces three cleaned FBX files in models/, three original 2K PNGs in textures/, a manifest and local comparison/QA in reference/. Unity receives the staged assets only using the project's city override integration workflow. Mesh names are stable; FBX metadata may include a fresh timestamp. Rendering setup and saved check prints are Blender QA, not native Unity QA.

Handedness: local Blender X=world X-pivotX, Y=-(world Z-pivotZ), vertical Z=local elevation. FBX -Z forward/Y up. Actual CityChunk placement applies blenderModel and a negative X scale. Source/atlas artwork therefore appears horizontally reversed in direct Blender shots and reads correctly after project's placement. Never reverse the shipped atlas or FBX to fix authoring-camera thumbnails.

## Source files
- layout.py and house-*.json: KMC1 IDs/footprints, façade edges/stories, real entry pin projection, local / world access path samples. Entrances-world output y is relative to the house base. 
- paint.py: authored deterministic façade maps, curtains, glazing and signage. No external photos embedded.
- model.py: near/distant/collider FBX generation and manifest. 
- check.py: FBX roundtrip, material and UV assertions, footprint/roof and landing/stair physical ray tests.
- yandex-entrances.json: the public map pin coordinates/name/azimuth for all ten residential entrances. Address and imagery sources are in reference/sources.md in the delivery bundle.
