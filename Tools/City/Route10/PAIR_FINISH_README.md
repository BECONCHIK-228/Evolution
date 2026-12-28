# Systematic paired-track finishing

The existing native editable Route 10 graph remains the authority for driving. The
opposite display-only southern loop is still display-only. Real opposite geometry
is matched using normal sections of the native cubics at ~2 m intervals and
sub-metre polyline samples, opposing heading, monotone chainage, stable side and
track identity. A shared centerline, smoothed with a compact kernel, is offset to
nominal 3.45 m intertrack spacing. Actual carriageway inside edges determine the
available width; narrow medians use a smaller compatible spacing rather than
pushing steel/ballast into motor lanes. Adjacent separated side-road corridors use
lateral clearance. True branch/turnback, stage 1/2/3 friend-authored geometry,
most stop precincts, and common river crossing XY are protected. Three specifically
requested problem areas at Кузбасскомплект, ДК Шахтёров and Набережная have their
station protection released with coordinated platform/curb/sign/gallery refits.
No unknown physical path or extra driveable edge is invented.

## Reproduction on preceding complete baseline

The input active graph must be the end of the earlier median alignment stage
(`ba93723157696b30b5c1086e8d4a287c984b35b50314acc842e21f21e47a5850`), with its
native `Route10RailPlan.json`, decorative loop
(`eab73bbbedfa720995199f6690e9450b104d2ce58d89f62027094d26a3dc3ffb`), matching
`Tools/City/Route10/source` and road/streetscape manifests. First make an isolated
output directory containing the corresponding `Game/Assets/Resources/Kemerovo`,
`Game/Assets/Editor/Route10Data`, and `Tools/City/Route10/source` subdirectories.

1. `python3 Tools/City/Route10/pair_route_geometry.py --repo BASELINE_REPO --out OUTPUT`
   generates native horizontal asset/plan, paired decorative point overrides and
   `paired_geometry_manifest.json`. No live original is overwritten.
2. `python3 Tools/City/Route10/retarget_paired_crossings.py OUTPUT/Game/Assets/Resources/Kemerovo/TramNetwork.asset OUTPUT/Game/Assets/Editor/Route10Data/Route10RailPlan.json OUTPUT/Tools/City/Route10/source/paired_geometry_manifest.json BASELINE_REPO/Tools/City/Route10/source/rail_crossing_checks.json OUTPUT/Tools/City/Route10/source/rail_crossing_checks.json`.
   Moves 63 existing crossing references along the same surveyed road axes;
   unchanged width/elevation, zero shared-endpoint crossing weight gap.
3. `python3 Tools/City/Route10/flatten_bridge_rails.py OUTPUT/Game/Assets/Resources/Kemerovo/TramNetwork.asset OUTPUT/Game/Assets/Editor/Route10Data/Route10RailPlan.json OUTPUT/Tools/City/Route10/source/flat_bridge_rail_manifest.json OUTPUT/bridge_samples.json`.
   Flat common Kuznetsky bridge base y=.100. Independent elevated tram flyover
   uses `.100 + 5.70 * sin(pi * clamp((z+1642)/227)) ^ 1.5`. The corresponding
   bridge deck, lower terrain/water, platforms/gallery and road geometry must
   follow their independent delivery stages; this script changes rail Y only.
4. Run `prepare_decorative_rails.py` with the original surveyed loop, new native
   asset/plan, original two road manifests, original `rail_smoothing_fits.json`
   (optional 10th argument) and new `paired_decorative_points.json` as optional
   11th argument. This regenerates visual bedding and crossing spans from the
   new actual centerlines, same surveyed OSM way membership and original turnout
   overlap mask. It generates no collider or graph.
5. `python3 Tools/City/Route10/legacy_axis_reference.py BASELINE_REPO/Game/Assets/Resources/Kemerovo/TramNetwork.asset OUTPUT/Game/Assets/Resources/Kemerovo/Route10LegacyAxis.json`
   captures old ordinary native route ownership. Legacy road detailing uses
   `TramNetwork.CoversLegacy(...)` to suppress the old covered steel, bed and
   contact wire while the editable new route displays them; unrelated branches
   and authored stages remain retained. Do not recapture this mask from a moved
   graph unless intentionally revising the original legacy coverage.
6. Refit contact wires, road profiles, and affected props using their independent
   data pipelines. The metadata-only bedding stage may change the graph asset
   SHA but must not modify the paired native cubic coordinates or geometry.

Frozen **geometric** asset before metadata-only bedding stage SHA `239efcabd4eae7b5b91a42987f133df2b598742c3e06074062b1e4f9f1e42d88`;
decorative `db384540f902ae76a8a5ac39c775918374e57d9615de08b5df20f8dd1dd015e8`.

Changed 1505 ordinary horizontal cubics, 1463 node positions, and 3899 of the
7052 decorative-loop sampling positions. Vertical bridge alignment updates 489
cubics/483 nodes, horizontal coordinates exactly preserved by the post-pass.
Native graph IDs/topology and vertical profiles elsewhere remain unchanged.
The original OSM sources are preserved: this is a coherent game layout, not a
purported railway engineering survey.

`paired_spacing_audit.json` describes the independent sampled comparison.
Eligible ordinary/independent-flyover center-line spacing RMS error to 3.45 m
fell from .715 m to .099 m: 95.4% of samples are within ±.30 m, compared with
41.5% before. At the user-identified Logovoe/Suvorova pinch median separation was
2.062 m and is now 3.445 m, and the wide ДК Шахтёров crossing 6.10 m now 3.453 m.
The recently requested flyover's paired median spacing was 4.082 m, now 3.45 m.
Some smaller or larger protected gaps are intentional, not failed matches.
All 5433 native sample points in the bridge profile preserve exact flat river
base .1, independent rise to 5.8, max error from analytic profile 4.51 mm and
max local grade 6.889%. Actual Unity QA also checks gameplay/scene rendering.

The manual editor has a native paired alignment API `CanAlignPair`/`AlignPair`:
choose two corresponding adjacent segments with overlapping ends, adjust desired
intertrack spacing (2.9–8 m), and align as one undoable edit. It preserves Y and
connection IDs, corrects the nearby common tangent, rejects switches, authored
pieces, grade-crossing segments and moves that create unsafe curvature. For a
major road crossing or non-corresponding endpoints use existing individual curve
editing or split/lay a matched pair first; the editor does not infer a road
survey or move station furniture automatically.
