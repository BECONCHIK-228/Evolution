# Shared tram beds, controlled material joins and local roadway transitions

Run **after** the paired horizontal and flyover tools, and on the emitted pre-bed `TramNetwork.asset`, `Route10RailPlan.json` and `Route10DecorativeRails.json` (not the already-corrected asset). Source axes © OpenStreetMap contributors (ODbL), existing road profiles and authored Logovoe detail. No photographs copied.

```
repo=/path/to/Evolution-Git
base="$repo/Tools/City/Route10"
code="$base/pair_surfaces"
python3 "$code/sync_beds.py" --repo "$repo" --root "$base" --plan /staging/Route10RailPlan.json --asset /staging/TramNetwork.asset --out /output --manifest /output/bed_manifest.json
python3 "$code/sync_decorative.py" --root "$base" --plan /output/Game/Assets/Editor/Route10Data/Route10RailPlan.json --source /staging/Route10DecorativeRails.json --out /output/Game/Assets/Resources/Kemerovo/Route10DecorativeRails.json --manifest /output/decorative_bed_manifest.json
```

Only nominal bed scalars are replaced in the native graph (146), and the native coordinates, controls, topology, route start/stops and crossings are asserted unchanged. Geometrical bridge/author stage exclusions are mandatory. The decorative section uses nearest opposing actual flat active rails in the same road context, keeps XZ, road crossing masks, bed width and rail omission mask unchanged, and recomputes eased exposure/head height near changed nominal material only. Modelled head stays .1 m at full crossings. `Route10PairedSurface` records spatially guarded pairs to synchronize both already-eased base looks, not repaint the real diagonal road boundary. The serialized bridge/friend stages are not auto-paired. All later manual changes may detach an exact guarded pair; individual artist edits remain allowed.

`approach_masks.json` / `approach_probes.json` document the two exact local merge conflicts, computed from the actual mitered motorway strips (fixed original IDs, cell, native widths, profile state and spatial station). Geometry of the asphalt is unchanged. Trim only the conflicting side of the sidewalk and the centre marking inside separate overlapping carriageways. Preserve actual landscaped separation and opposite-side sidewalk. To independently recheck the 65 world probes, use the audit and `approach_probes.py` with `ROUTE10_INPUT_ROOT=$base` and `ROUTE10_REPO=$repo`.

The `patch_*` scripts are deterministic source transformations of exact previous sources. They assert the target pattern exists once, and are not intended to reapply a patch to already-corrected C#. Apply visual/editor transformation, then for CityLogovoeRoad apply `patch_legacy`, preserving the separately delivered joined highway centreline; then `patch_approach` and `patch_legacy_wires`. Merge `CityRaduga.cs` on top of the separately delivered gutter correction. Only longitudinal old conductor segments whose corresponding current native same-mode row is present are masked; old masts and spans stay intact. The four author renderer modes are 1,6,7,8. SHA records in bed_manifest validate input and output.
