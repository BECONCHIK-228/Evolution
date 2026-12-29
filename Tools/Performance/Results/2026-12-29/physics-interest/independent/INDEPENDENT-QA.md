# Independent static physics / interest QA, Dec 29 2026

Scope: native Unity 6000.3.31f1 PlayMode on Mac Metal, disposable scratch copies only. No NPC, traffic or network code added. Existing project `PhysicsInterest` approved candidate limited to exact whitelisted static collider nodes. This report does not claim a performance improvement, multiplayer, or Windows Player test. Source baseline `/tmp/Evolution-PhysicsInterest-20261229/Baseline`, head `95b61c5087fc3f1db51b880ed3b8c72a28a1576b`. CandidateV2 exact manifest SHA `e69cdcbb4f1ea67797293496e395eb5d073474e3125ae278f4c49ebf36fe9184`; CandidateV3 frozen manifest SHA `c1f97e3ace512c0cde6ca5e3e6d5fe5cb93fb718c9d5bdf12a9224c96c2718a9`.

## Native baseline and V1/V2 broad regression

Harness `PhysicsInterestNativeQA.cs`, A `/tmp/Evolution-PhysicsInterestQA-A/result`, V1 `/tmp/Evolution-PhysicsInterestQA-B/result`, V2 `/tmp/Evolution-PhysicsInterestQA-V2/result`. Candidate policy ran in actual PlayMode, local camera controlled independently, explicit 2/3 positional sources within loaded area. Mismatches compare sorted actual Unity Physics ray/capsule hits (object path, collider type/material, hit distance, point, normal) rounded to 1e-4m; PNG pixel compare direct RGB.

- **V1 and V2 290/290 probe signatures identical**, all scenarios include independent park stairs/surfaces (17 samples × 3 passes), x/z grid, capsule sweeps, both Tom bridge north/mid/south, off-area false preserving second participant, inside source readiness and 36 exact TramJourney ≤4m substeps at 1000 cap. Bridge decks .092/.035m unchanged. Primary teleport requested from park to Kuznetsky, destination cell immediate valid ground, 7/25 cells ready at that instant (not complete render view), existing asynchronous outer fill unchanged. No-source release clears policy, Clear yields no active/warm tile.
- **V1 and V2 48/48 actual 960×540 images**: park, Kuznetsky, Kuzbassky × two camera heights (2m/160m) × eight yaws. No channel difference >1/255 (up to 73 one-bit pixels per frame). No significant changed pixel, no visual area removal. Combined `V2-comparison/summary.json`, `matched-images.csv`, `probe-differences.json`.
- Park square unchanged 25 loaded tiles. Enabled colliders 1697→1667 (30 whitelisted nodes far from these sources) and restored 1697 after release. Both bridge areas have no admitted nodes, so all 329 colliders unchanged and unaffected. The test explicitly does **not** demonstrate future physics-only chunks or distant third-player authority; remote outside current loaded square `Prepare` returns false, as scoped.

## Positive union on real enabled facade nodes

Harness `PhysicsInterestPositiveUnionQA.cs`; exact A `/tmp/Evolution-PhysicsInterestQA-A/positive3`, V2 `/tmp/Evolution-PhysicsInterestQA-V2/positive`. Source A x1234.15 z1872.00, B x896.98 z2136.70 (428.663m apart), C x1078.71 z1987.58. These derived from actual original collider world bounds of the four approved houses 68, 68A, 95, 97. Both independently require nodes; 10 A-only and 7 B-only at min128 compared against the other >280m. Independent lower-bound checks use min AABB distance, not collider/house center; far disabled check conservative min280. Overlap, invalid source, source movement/removal and final full no-source restoration explicitly tested.

| Stage | Required min128 | Enabled / disabled approved nodes V2 |
|---|---:|---:|
| Before / all released | 0 | 30 / 0 |
| A | 17 | 23 / 7 |
| A+B | 24 | 30 / 0 |
| A+B+C | 30 | 30 / 0 |
| B only after removing A,C | 7 | 12 / 18 |
| B overlap remains after original dropped | 7 | 12 / 18 |
| A + moved C | 28 | 30 / 0 |
| Invalid source fail-open | 0 | 30 / 0 |

**1080 direct facade rays, 766 hits**, exact A/V2 CSV SHA `1cc7653e1083d3b6eb147329636759bf0298b46d3d615fda5971e61995737e4e`; 30 unique collider nodes, no duplicated entity/geometry. Baseline first positive config at unoffset house centers failed the *test precondition* of disjoint requirements (too close); fixed test by choosing valid real bounds-near offsets, did not weaken positive/negative checks.

## Controller movement gates

V1 code review showed boolean readiness not used by walker and TramDriver prepare after advance; therefore V1 was **not accepted as a movement gate**. V2 updated actual callers. V2 positive native `PHYSICS_ACTUAL_HOLD_GATES_PASS` `/tmp/Evolution-PhysicsInterestQA-V2/result/gates.txt`: existing real test TramDriver, nominal 1000 km/h, StepControls(.5s); intentionally placed car-body transform in nonexistent cell (1e6,1e6), confirmed Journey edge, progress, speed and body pose unchanged; restore valid position, progression resumes. Existing `CityThirdPerson` test actor at unavailable geometry preserves body and camera under Update/LateUpdate. No game NPCs or cars spawned. Production behavior not a new geographical map boundary; full future authority and collision-only local lease separate.

## Documentation

`package/Docs/SIMULATION_INTEREST.md`, `package/AGENTS.md.anchor` are scoped documentation only, ready for integrator append (not overwrite). Design covers exact current stage limitation, next static physics lease/index, 1–3 source union, stable entity/route/versioned IDs, full/trajectory/logical tier handoff, control authority, snapshot/rejoin, readiness and deterministic logical replay; no actual netcode or actors. Rule new buildings: physically accurate separate collision hulls, skip visual lettering/trim, do not mass simplify legacy without per-site near collision/selection acceptance. Preserve map, rails and original camera/quality/fog.

## Final frozen V3 confirmation

Verified all 12 manifest-scope source files by SHA (manifest hash above) in disposable V3 scratch copied from V2, no changes to source candidate. `physicsPositiveIndependentV3` native Play exit0, `PHYSICS_POSITIVE_UNION_PASS`, `/tmp/Evolution-PhysicsInterestQA-V3/positiveV3/positive.csv` byte-identical to V2 across all 16 positive state rows (1/2/3 source union, release, overlap, invalid fail-open, each exact near house). All 1080 direct facade rays/766 hits A=V2=V3 byte-identical SHA `1cc7653e1083d3b6eb147329636759bf0298b46d3d615fda5971e61995737e4e`; exact same 428.663m source separation. `physicsGateIndependentV3` native Play exit0 `PHYSICS_ACTUAL_HOLD_GATES_PASS`; `/tmp/Evolution-PhysicsInterestQA-V3/gatesV3/gates.txt` confirms existing player and native 1000km/h tram unavailable-cell hold/resume. V3 adds registry mutation/retirement guard, no visual geometry changes, so I did not repeat the 48 full views after the same V2 visual PASS.

Minor API edge documented for future network-facing interfaces: invalid NaN source position proven false and all authored colliders restored; malformed registry radius/brake/maxSpeed during registration currently falls back to full static collision safety but an otherwise valid target cell may report ready based on terrain. This is not a collider-loss defect in valid existing controller paths; clarify or reject invalid input before exposing to networking. No new candidate required merely for malformed future external input.

Independent approval is for physical/visual behavior of tested valid static policy only, subject to integrator's separate measured performance decision. Do not equate correctness with performance gain.
