# Contact alignment after rail curve smoothing

The contact mesh remains driven by the existing streamed contact-line survey. This bounded refit uses the unchanged route-10 native edge identity and the precise old and new Bezier control points. It does not alter graph topology, pole ownership, automatic route logic, legacy author stage masks, or source geography. For the visual-only opposite track, reprojection is constrained to its directed chainage window, preventing jumps to other nearby rails. Coordinates derive from OSM contributor data, ODbL 1.0; game infrastructure dimensions are visual approximations.

## Reproduction

Use the existing staged Route 10 input tree from the first route build, including the original contact survey, its counter-loop contact refit, refined native rail asset, previous decorative rail JSON, and the final lamp/street fixture relocation packets. Run:

```
python3 realign_contact.py REPO WORK_DIR NEW_TRAM_ASSET NEW_DECOR_ASSET OUTPUT_DIR
```

The manifest saves every old/new input SHA256, changed native edge IDs, changed point and line counts, maximum contact-to-rail offset and support displacement, full conductor connectivity statistics, and the independent clearance audit. The original source SHA checks reject accidentally running the refit twice. Add `--audit-only` to compare without writing any new asset. No private reference imagery is required.

## Single necessary support adjustment

The full paired S-curve at Kuznetsky × Sovetsky intersects the former visual clearance of one ordinary ground cantilever. Its base at world XZ `(-2368.0751, -3094.3207)` is relocated by 1.00m to `(-2369.0410, -3094.0619)`. The staged roadway geometry, corner fillets, buildings, neighboring poles, and final street fixtures were independently checked in `find_pole.py`; `pole_relocation.json` records the selected candidate and measured distances. The refit revalidates the candidate against the final native curve and existing branch geometry. It never relocates other posts, and raises instead of silently publishing a newly unsafe one. The moved pole stays on the grass verge outside the carriageway.
