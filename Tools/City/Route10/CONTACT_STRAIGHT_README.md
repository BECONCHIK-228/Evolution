# Contact alignment after centering straight tram tracks

This is the bounded follow-up to the previous paired-rail smoothing/refit. It takes the prior smoothed conductor survey, the frozen original/revised native Bezier asset, and the previous decorative track asset; each source SHA is recorded in `source/wire_straight_manifest.json`. Existing segment identities and the two-layer active/decorative tile ordering are preserved. No new routes, posts, or C# renderer changes.

The full route is independently checked for new interference. Exactly 581 affected active conductor records, 575 vertices, and 28 arm fields were aligned to the new centerline; all decorative conductor records remain unchanged. The only post changes are the 11 verified ground columns listed in `source/pole_relocations.json` (3.5m maximum move). The candidate search verifies both actual track axes, carriageway envelopes, existing building footprints, rounded junction patches, and existing street fixtures/poles; no column is added/removed. The global degree histogram is unchanged, and the maximum contact-to-track deviation remains 13.3cm active /16.5cm decorative. Real-world map data from © OpenStreetMap contributors, ODbL 1.0; visual infrastructure only.

To replay using the existing prior staged route build and `WORK_DIR` input tree, run:

```
python3 realign_straight_contact.py REPO WORK_DIR NEW_TRAM_ASSET DECOR_ASSET OUT --audit-only
python3 find_straight_poles.py REPO WORK_DIR NEW_TRAM_ASSET DECOR_ASSET OUT
python3 realign_straight_contact.py REPO WORK_DIR NEW_TRAM_ASSET DECOR_ASSET OUT
```

The audit-only stage writes an audit report, not any project asset. The final stage rejects unexpected source hashes, duplicate conductors, discontinuities, unresolved new conflicts, and legacy-stage edits; it only writes into `OUT`. `pole_relocations.json` is the recorded candidate selection for replay. Internal screenshot/reference files are not included.
