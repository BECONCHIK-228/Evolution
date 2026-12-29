# Evolution Kemerovo | Cold horizon audit
Native Unity 6000.3.31f1, separate APFS scratch copy. No changes to live, no production code candidate.

## Boundary status
- `Docs/MAP_BOUNDARIES.md` / `Docs/STATUS.md`: Stage 0 planned. The user’s red outline identifies the intended area but does not contain a digitized XZ polygon. **No gameplay restriction imposed; no new city background implemented.** Stage 1 must digitize the outline and verify all six starts, both Tom bridges and adjacent fringes before any movement rule.
- `CityData.CellSize = 1024 m`, `CityWorld.radius = 2`, a square 5×5 current working area (25 tiles = 26.2144 km²), not a 5 km circle. Original City.bytes: 924 cells (x=-15..12, z=-15..17, 28×33). Exact source hash unchanged in this scratch and immutable baseline: `b023c79adb145b3666b8d1e02389eef2ebe576d60376867c9dddedec506d4628`.
- As a player moves within the center tile, closest current square boundary = 2048–2560 m; furthest corner ≤4344.46 m horizontal. All 25 active cell AABBs intersect even a 3000 m circle, so distance trimming >4500 m cannot reduce cold load count. Expanding full-rate to 4500 m instead requires around 61–82 tiles at six representative positions (2.4–3.3× current); 5000 m requires 69–97.
- Camera fog and far clip are eye/view-depth rather than a global radial cutoff. Large AABBs and frustum corners can still have visible parts past nominal radial far range. Must preserve instant 360° camera rotation.

## Native test
- Exact helper: `/private/tmp/evolution-horizon-qa/CityHorizonNativeAudit.cs`. Unity batch scratch only; no scene save; all temporary quality changes restored. Ground checks use actual physics raycast hits inside CityChunk. Renderer census enumerates all active scene-root children and cross-checks each active chunk's direct component count (important for procedural DontSave renderers). Min distances use closest point on actual renderer AABB, not center. GeometryUtility checks eight overlapping yaw frusta, **potential candidates, not occlusion/draw count**.
- 15 poses: six starts, Raduga overview, tile edge, three actual positions per Kuznetsky and Kuzbassky bridges, NW bypass. All had 25 loaded tiles. All 13 ground probes hit a loaded chunk; at Kuznetsky three locations top y=.092 m; Kuzbassky three top y=.035 m; no loss of coverage.
- All six quality levels (Very Low, Low, Medium, High, Very High, Ultra): `CityPipeline`, near clip .3 m, far 4500 m, vertical FOV60°, Linear fog start1500/end3900 m. LOD bias .3/.4/.7/1/1.5/2 respectively. Thus requested 3–5 km view is already configured.
- `inventory2/quality.csv`, `sites.csv`, `headings.csv`, `renderer-outside.csv` are final exact data (`/tmp/Evolution-HorizonAudit/inventory2/`). `inventory2.log`: `HORIZON_NATIVE_COMPLETE 15 locations and 8 overlapping azimuths`.

| Example pose | Active chunk renderers | Total active mesh triangle sum incl. scene legacy | Potential frustum union (all scene + chunk) |
|---|---:|---:|---:|
| Raduga street | 6245 | 5,652,678 | 6251 |
| Raduga overview (160 m) | 6245 | 5,652,678 | 5593 |
| Kuznetsky mid | 2820 | 1,000,361 | 2826 |
| Kuzbassky mid | 175 | 316,894 | 181 |
| Northwest bypass | 118 | 229,188 | 118 |

**Actual objects beyond min3D 4.5 or 5 km**: Zero active CityChunk renderer AABBs at any audited pose (all 15). Six very low-cost legacy scene renderers (two groups of surface/marking primitives; 12 triangles each) have closest-point 4.742–4.751 km at Kuznetsky south; all six are still potential frustum candidates. Three additional legacy scene renderers are ~57–60 km below the geometry due to y≈-56667 m; they are already naturally offscreen and not chunk loads (36 triangles). NW has nine legacy objects far away. None justify production culling or removing unknown authored data.

## Native visual negative control: don't shrink radius
Four representative poses × eight yaw headings × two radii = 64 native 960×540 captures. Comparing radius 2 with arbitrary radius 1 (only used in scratch as a *negative control*):

| Pose | Heading with most changed pixels | Changed pixels of 518400 | Visible observation |
|---|---:|---:|---|
| Raduga overview | 135° | 23777 = 4.59% | clear V-shaped close square edge/green horizon cut, silhouette band disappears; unacceptable |
| Kuznetsky bridge mid | 90° | 879 | far bank geography and low silhouettes disappear, edges still faintly visible |
| Kuzbassky bridge mid | 225° | 868 | shoreline gaps and disappearance on distant bank |
| Raduga street | 225° | 804 | few distant pixels due existing near occlusion |

Native screenshots `/tmp/Evolution-HorizonAudit/result/`. Comparison montages `/private/tmp/evolution-horizon-qa/*-compare.jpg`. Fine near geometry is unchanged here, but horizon continuity is not. Keep radius 2 and preserve both banks.

## Recommendations for cold phase
1. Keep all existing active tiles and current camera/quality/fog defaults. Optimize actual cold construction through resumable processing, exact cache reuse, bounded work, and strict collision readiness; a peripheral renderer hidden by fog is still constructed so visibility switches alone are not cold-load optimization.
2. Evaluate a future **separate** cheap visual-only far ring of buildings/roof silhouettes, terrain, principal water/roads/forest. No individual façade/sign/prop meshes, no colliders, no detailed environment; distinct ownership, no duplicate adjacent fine tiles or artificial visible edge. Use real source coordinates and preserve both Tom bridges and connected banks, including periphery. Require panoramic A/B across turns, sensible fog transition, and actual lower cold loading / memory before shipping; do not make a speculative change now.
3. For an eventual boundary, first digitize Stage 1 from map data and compare user outline, all starts, routes, both bridges. Do not equate render/fog horizon with physical player movement limit, and do not infer coordinates from a red screenshot. Confirm Windows x64 on later build.

No production code or City.bytes edits recommended by this audit because the current radial distance opportunity is nil. No changes to live, current tram, user edits or existing detailed geometry. Native QA candidate delay comparison for the independently tested resumable scheduler should check 360 turns and partial chunks before integration.

## Independent provisional phased scheduler acceptance
Normal actual PlayMode route, 3.6 km (native Mac Metal): A/B 54 matched 1280×720 images (41 fixed transient frames + 12 settled horizon + route-settled). All 41 transient images pixel-identical; 24 candidate snapshots were pending and 23 had more missing tiles than baseline while remaining visually exact. Settled 0–8 pixels differ by 1/255 only. None of the 54 exceeded RGB delta 1; zero missing near chunks/ground. Thus ordinary driving and eventual geometry pass. `/private/tmp/evolution-horizon-qa/route-transient-provisional/matched.csv`.

Worst-case arbitrary turn while cold distant work still pending, separately native batch (no performance claims; explicit StreamArea calls with fixed 6ms budget and separate rendered panoramas): x=512, z=-1025→-1023 (2m crossing), heavy cell (0,1) becomes required at min XZ ~2047m. Two heights 2m (street) and 160m (free flight overview), eight yaw directions each. Captures at stream ticks 0,1,2,4,8,16,24,32,48 + exact synchronous and settled (176 images). Proven no missing near cells. Heavy not loaded through tick48, completes tick49; entire area settles tick51 (52 calls). Compare baseline atomic test at same boundary family: heavy ready tick1, entire area by tick3, i.e. more visible pending opportunities of provisional candidate despite improved individual frame budget.

- Tick0 worst: 9257/518400 pixels RGB>3, 1.79%, high view yaw0.
- Tick48 (and throughout ticks1–48): 6950/518400 pixels RGB>3 (1.34%, Δmax 103), high view yaw0. Direct visual comparison: far-right skyline and narrow green terrain band cut off and replaced by sky; distant buildings vanish. Not merely numerical noise.
- Tick48 near-eye height2 yaw45: 844/518400 pixels RGB>3 (0.16%, Δmax 146). Distant left-hand skyline/small buildings disappear, a narrow but real visible change. Close grass remains uninterrupted. 
- At settlement all 16 views byte/pixel-identical to synchronous exact target; no change in final visual or near collision.
- This confirms `native horizon pass` for final state but **fails strict no transient visible horizon loss under arbitrary 360° turn** for delayed complete-tile publication. Normal route was unaffected, so not a universal near visual defect. No production modification; either keep synchronous atomic path plus safe measured cold optimizations, or explicitly design a cheap visible far shell/visibility-aware guarded completion and run new native 360° + normal route tests. Do not mark the provisional scheduler as identical in all gameplay directions.
- Files: `/tmp/Evolution-HorizonTurnAudit/result/stream.csv`, `/tmp/Evolution-HorizonTurnAudit/turn2.log` (`HORIZON_TURN_NATIVE_PASS settled_ticks=52`); final comparison `/private/tmp/evolution-horizon-qa/turn-provisional/matched.csv`, montage `t048-h160.jpg` and `t048-h002.jpg`. Test helper: `/private/tmp/evolution-horizon-qa/CityHorizonTurnNativeAudit.cs`.

## Renderer bound safety data for guarded scheduler exploration
Separate exact native renderer-bounds census `/tmp/Evolution-HorizonAudit/bounds/bounds.csv`: 113 unique chunks, 11,157 enabled renderer components. Maximum over sampled areas: X lower outside tile 94.121m; X upper 99.051m; Z lower 111.845m; Z upper 77.256m. Y [-10,55.815]. Extremal authored meshes include Shakhterov97 lane and yard58–64 kerbs. Both bridges included. This is only sample coverage, not global guarantee.
Read-only complete `City.bytes` parse of 924/924 cells (`raw-kmc-bounds.txt`) confirms 48,601 house records, 24,719 roads, 19,357 water triangles and exact binary lengths/hash. Raw house outline/roof may extend outside assigned tile by west145.920, east80.450, south174.372, north80.144m; roads and water source coordinates clipped within tile. An additional conservative road source padding half-width+10 is at most 15.5m. This **rules out 128m as a safe global bound** even before authored overrides. A 256m pad covers all raw source geometry and our native sample, but is not a proven global bound for dynamic models, edited props or manually authored details. For a strict visible-geometry guard use exact current bounds/source-aware checks or fail-safe existing atomic behavior if unknown; never present sample maxima as a guarantee for future edited scenes.
