# Shared Aurora court texture source

These are the original procedural sources of the two shared 4096 × 4096 courtyard textures. No photographs, downloaded textures or other proprietary imagery are used. The C++17 generators have fixed seeds and create raw RGB/RGBA; the Python builders set the exact color space, finish the PNG and copy the frozen Unity importer configuration. The three foliage silhouettes use the same atlas and shared runtime material. The V2 atlas has dense central foliage for rounded crowns and detailed leaf edges.

## Reproduce in a separate directory

From the Evolution repository root, use a C++17 compiler and Python 3 with NumPy (the Blender-bundled Python also works if it already has NumPy installed). If needed, install NumPy in your own virtual environment first. Example on macOS/Linux:

```sh
REPO="$PWD"
SRC="$REPO/Tools/City/AuroraCourts/Textures"
OUT="$(mktemp -d)"
PYTHON=python3  # change to a Python executable with numpy if needed

c++ -O3 -std=c++17 "$SRC/synthesize.cpp" -o "$OUT/synthesize"
"$OUT/synthesize" "$OUT/turf.raw"
"$PYTHON" "$SRC/finish_turf.py" --output-dir "$OUT" --repo "$REPO"

c++ -O3 -std=c++17 "$SRC/atlas.cpp" -o "$OUT/atlas"
"$OUT/atlas" "$OUT/atlas.raw"
"$PYTHON" "$SRC/finish_atlas.py" --output-dir "$OUT" --repo "$REPO"

printf 'Generated assets: %s\n' "$OUT/Game/Assets/Resources/Kemerovo"
```

The builders never write to `--repo`. They produce the PNGs and matching `.png.meta` files in `$OUT/Game/Assets/Resources/Kemerovo/`, plus diagnostic JSON and PNG previews at `$OUT`. Do not commit raw buffers, compiled generators, temporary files or previews. Review the generated content and compare it with the installed resources before replacing any shipped textures. The `.importer.yml` files are exact text templates, not Unity assets; the tools install them as `.png.meta` only in the output directory so the established GUIDs are preserved.

## Shipped on the current Mac toolchain

| Asset | SHA-256 | Desktop GPU format / complete mip budget |
|---|---|---|
| `CourtTurf4K.png` | `fab9f548afeca13f9b5824ae1fe028877588eb4245304f846c6436029e04cb24` | RGB BC1, 10.67 MiB |
| `CourtFoliageAtlas4K.png` (V2) | `9cce33ca8562dda998889d0299b44bbe94dede8f948269ceefa8a390051f0050` | RGBA BC3, 21.33 MiB |

Different compiler/libm, standard-library or compression implementations can change exact pixel rounding or PNG bytes even with the fixed seeds. Both assets use sRGB, trilinear filtering, anisotropy 8, mipmaps, streaming and disabled CPU readback. The turf is repeating, intended for a 5 × 5 m world-space repeat with a white material tint. The atlas clamps UVs and preserves alpha coverage at mip levels; the three dense foliage cells and the birch/brown bark cell are documented by their source and `CityCourtCanopy.cs` UV mapping. The complete-mip GPU budgets are upper bounds for the configured desktop block compression; actual streamed residency depends on the viewer.
