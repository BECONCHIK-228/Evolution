# Systematic paired-track contact refit and flat bridge/flyover

The contact survey retains both directed, active route-10 lines and the visual-only secondary southern counter-loop. Every adjusted point is mapped to the same previous native edge identity/Bezier parameter, or a small directed chainage window for decorative track; this avoids jumping to the neighboring rail during a lateral pair fit. The vertical conductor datum remains actual raw rail base + 5.70m. The full survey is sampled against the final native graph and checked for duplicate/disconnected segments. Map data © OpenStreetMap contributors (ODbL 1.0); infrastructure dimensions are visual game approximations.

The common Kuznetsky bridge is flat; tram-only flyover support bases use the final, separately surveyed deck envelope. Existing original bridge masts receive new top and base Y elevations. Only conflicting native upright locations are moved to checked verge/bridge shoulder positions; one redundant cantilever on Lenina is removed because it has no safe span location. Its neighboring real paired supports are 36.973m each side, covering the uninterrupted ~73.946m span of both conductors. Exact relocation evidence is in `source/pole_relocations.json`. No extra posts added.

The native contact renderer is authoritative for stage0 contact conductors 1/2/6/7/8; the corresponding authored road renderers mask only their covered old longitudinal tubes and retain all authored cross-spans and street lamp masts. Detailed RDS stages 3/4/5 remain protected; native fallback supports show if authored stages are intentionally disabled. Conservative independent checks of 102 authored outer mast stations found a minimum actual new rail-axis separation 8.030m; no authored pole movement necessary.

Reproduce from the previous complete staged route build and final combined native/decorative assets:

```
python3 realign_pair_contact.py REPO WORK_DIR NEW_TRAM_ASSET NEW_DECOR_ASSET OUT --audit-only
python3 find_pair_poles.py REPO WORK_DIR NEW_TRAM_ASSET NEW_DECOR_ASSET OUT
python3 realign_pair_contact.py REPO WORK_DIR NEW_TRAM_ASSET NEW_DECOR_ASSET OUT
```

The saved relocation packet makes the last refit reproducible without searching again. Exact input/output checksums, degree histograms, bridge height updates, clearance and alignment results are in `source/wire_pair_manifest.json`. No private screenshots included.
