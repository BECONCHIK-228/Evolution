# Aurora courtyard stage source

Reconstruct the two RDS4 chunks into a clean output directory (must be separate from the Unity checkout):

    python3 -m pip install shapely==2.1.2 pillow
    python3 aurora_courts.py /tmp/aurora-court-repro

`reference.json` freezes the exact KMC1 survey geometry and physical entrance coordinates. The field layout is hand-designed against a georeferenced Esri orthophoto and historical street-level Google panorama per city-build. No third-party imagery is copied into the game. The 91 building's existing user offset is preserved; the drive is rerouted around it. Kindergarten fence, pre-existing school and 95/97 courtyard are excluded. Both chunks are generated from the same world-space geometry. The compiled runtime source lives at `Game/Assets/Scripts/CityAuroraCourts.cs`; if road axes or tree points change, update its frozen source guards and placement arrays.

The script intentionally regenerates the pre-trim base and replaces just the sidewalk group of chunk (0,1), leaving all unrelated groups byte-identical to the validated prior stage. The existing detailed avenue sidewalk directly serves the first 91 shop. Two compact sloping connectors meet the ramp and dental stair toes; their heights/lengths were measured with actual Unity Physics raycasts. No broad apron is overlaid. The exterior model/road graph itself is not edited.

Expected SHA-256:
- AuroraCourt_0_1.bytes: e3d2981ed5d6e3f2522b65705729bee9036c732f75140df0437767646c73e519
- AuroraCourt_0_2.bytes: ddfbb9ca077dd880fca82e743f63832a63c9b3f6a9724890ca280924486feb3f
