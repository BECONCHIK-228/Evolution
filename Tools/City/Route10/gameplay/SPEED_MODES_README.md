# Tram inspection speed modes

In the existing tram-driving view, **F** (or the HUD button) cycles 80 → 300 → 1000 → 80 km/h. The HUD shows the current mode and the next step. Board/leave always resets to 80. W drives, S brakes, Space applies emergency braking, R reverses only when stationary; the existing C camera, right-button orbit and T boarding/stop picker do not change.

The 80 km/h mode still invokes the native `TramJourney.Tick` physics and cap. The two higher modes are intentionally nonphysical map-inspection gears: independently scaled acceleration and braking, immediate clamp when selecting a lower limit. In every debug step the tram advances at most four metres along the actual directed network, rather than teleporting in world space; the test frame interval is bounded at 0.5 seconds to avoid excessive catch-up after an editor freeze. The ordinary frame bound remains 0.2seconds. The route and ground-control scripts are unchanged.

Replay against the previous 200km/h version (exact SHA256 guarded):

```
python3 speed_modes.py /path/to/old/TramDriver.cs /stage/TramDriver.cs
```

Native QA entry: `TramDriver.SetSpeedMode`, `CycleSpeedMode`, `CurrentMaxSpeed`, `StepControls`; previous `SetTestMode(true)` is equivalent to the 300km/h gear. SHA256 output `c4d9666034ca87115ec3d2db1a0d795fa0e01865dd6f5d25bcda9c1fc42c6007`.
