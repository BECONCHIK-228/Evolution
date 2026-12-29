# Runtime static collider interest: reviewed V3 registration and verification

The visual streaming horizon, authored geometry, materials, scene hierarchy, road-face IDs and Editor picking remain authoritative. Physics interest is a Play-only optimization, not a second geometry LOD. Exact `ShowArea`, `VerifyData`, editor work and an invalid/missing actor interest use all authored colliders.

## First reviewed scope

The initial registry intentionally admits only 30 verified legacy *building facade* mesh collider slots, not generic objects named `Collision`:

| House ID | Source FBX | Admitted slots | Original collision triangles |
|---|---|---:|---:|
| 191090321408 | `Shakhterov68.fbx` | 5 | 170,872 |
| 89918213120 | `Shakhterov68A.fbx` | 18 | 134,572 |
| 89918258176 | `Shakhterov95.fbx` | 4 | 133,152 |
| 89918229504 | `Shakhterov97.fbx` | 3 | 74,496 |
| **Total** | | **30** | **513,092** |

Names and semantics were matched against the source generators `Tools/City/shakhterov68.py`, `shakhterov68a.py`, `shakhterov95.py` and `shakhterov97.py`. In those exact houses the legacy mesh groups named `Avenue`/`Courtyard` are wall facades, not road or yard surfaces. Runtime guards additionally require the reviewed house ID, source-root name, collider leaf and sibling index, shared MeshFilter identity, original nonconvex cooking configuration, vertex/submesh/triangle counts and a pure static owner with no dynamic bodies, custom scripts or triggers. Other source assets and all generic or mixed mall/site/road/rail/bridge/terrain/park/playground/prop colliders remain unchanged. The audited sample contains 557 detailed building colliders with 1,428,247 collision triangles in total; 527 are outside this first policy.

`CityChunkStaticCollision` stores a conservative world-XZ AABB from actual local mesh bounds and placement matrix (valid before activation and while disabled), in a 64 m spatial cohort. Unknown/invalid shapes fail open. No renderer, source collider asset, shared mesh or material is modified. Only cloned, originally enabled, explicitly admitted static colliders can be temporarily disabled. Collision near any authoritative source is enabled synchronously; predictive soft-region work may enable one collider at a time under a frame budget, exit hysteresis retains recent colliders, and missing/invalid interests restore all. Registry lifetime belongs to the actual chunk, including warm-cache reactivation and explicit release. If a previously disabled owner unexpectedly changes matrix, mesh/bounds or acquires a dynamic body/trigger, the policy restores and permanently relinquishes that collider rather than using a stale bound. The world must keep the pre-physics safety barrier and exact-request override when adding new movement systems.

## How to add new models without widening collision risk

For an intentional static building model, author distinct, simple dedicated structural physics meshes (`HouseWall_Collision`, `HouseRoof_Collision`, `EntrySteps_Collision`, etc.) rather than cooking the entire decorative visual mesh. Names alone must **not** make a model eligible. First review the exact original model/prefab and source generator geometry; keep any road, curb, pavement, terrain, bridge, rail, soil, mixed/composite site or interactive/play equipment collision out of this policy. No changes to imported collider defaults solely for performance. Include a provenance entry with exact house ID, FBX/prefab path, source root and child path, original enabled/trigger/convex/cooking flags, MeshFilter/Collider identity, vertex/submesh/triangle counts, and measured bounds. Use the explicit policy only when the static, independently walkable hull's semantics are unambiguous. Unknown or changed signatures remain enabled until re-audited. Update the scoped native test manifest if adding reviewed slots; do not lower safety/visual thresholds or auto-admit by prefix, asset name or simply because a collider is static.

## Native regression gate

Run `CityStaticCollisionRegistryChecks.RunPlay` in isolated Unity projects, A exact and B with far interest, `-panosRegistryMode A|B -panosRegistryOut <empty output>`, without `-quit` (the harness exits itself). It exercises real cells `(0,1)`, `(1,1)`, `(0,2)`; expects 4, 23 and 3 registered slots respectively. The gate requires exact hierarchy/render and full near collision signatures, identical native ray results, unchanged source metadata and settled near/far screenshots (only the baseline-identical single-channel rounding tolerance measured in control is allowed). It exercises hard restore, soft single-collider progress, mutated trigger/body/transform fail-open and actual release. The world-level gate additionally tests multi-source union, pre-movement/teleport and maximum-speed safety, warm reactivation, actor registration/removal, exact editor mode, road/bridge/rail/terrain/park paths, real runtime horizon and settled visuals. Compare paired cold/warm runs on identical hardware; report measured maximum individual collider activation (it can exceed the soft budget; never weaken critical near safety) and total runtime improvement separately from the geometry/render gate.

## Valid-input contract and current release limits

The active V3 policy is only for the existing local Play area + the explicitly reviewed four model owners above. An active CityFlight, the walker, occupied tram and mode picker supply recognized local sources; arbitrary cameras are not authority. `PreparePhysicsInterest` must be checked before movement, including debug1000 and teleport. The caller must pass finite nonnegative radius, speed and braking parameters. A malformed registration restores full authored collision safety; an otherwise valid target cell may still return readiness based on terrain. Do not expose this as a network-facing unvalidated input contract. A non-primary source outside the currently loaded area returns not-ready, never extends render range. Tested native near safety is not a multiplayer guarantee. See `Docs/SIMULATION_INTEREST.md`.

The ordinary route A/B has mixed timing (one cab run slower; reversed matched run parity). No claim of universal FPS, temperature, or eliminated cold spikes. Only the exact reviewed collider slots are allowed; all other source colliders remain as authored.
