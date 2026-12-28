# Paired median alignment

This intentionally local visual correction uses the existing editable native tram graph and actual native motor-road profiles on Kuznetskiy Prospekt. OpenStreetMap provides an approximate guide, not engineering precision. The source corridor is between carriageway ways 34085446 and 76922957; frontage way 86188217 identifies the user's screenshot. Two non-overlapping smooth lateral corrections are applied identically to both active directions. The three stop anchors, platforms, existing at-grade crossing records, and elevated bridge approach stay fixed; gradual tapers preserve access to the stops.

To regenerate after the earlier `smooth_route_geometry.py` stage and the associated crossing retargeting:

```sh
python3 Tools/City/Route10/center_route_median.py \
  INPUT/TramNetwork.asset INPUT/Route10RailPlan.json \
  Tools/City/Route10/source/median_alignment_spec.json \
  OUTPUT/TramNetwork.asset OUTPUT/Route10RailPlan.json \
  OUTPUT/median_alignment_manifest.json
```

Expected input native graph SHA-256 `b2fa51b1c4fcc5e92a3219003f5cf906f251d36306f2d2d9a26136a479bab650`; expected output `ba93723157696b30b5c1086e8d4a287c984b35b50314acc842e21f21e47a5850`.

The transformation uses a differentiable monotone Hermite displacement profile, evaluated in planar corridor coordinates. Cubic handles are transformed using the same Jacobian at each endpoint (preserving shared tangent direction). It guards against any movement of an authored, elevated, or existing at-grade crossing section, and does not change nodes' vertical coordinates, IDs, physical connectivity, bedding, or any of the earlier decorative counter-loop. Native `Route10Rails` installer reads the corresponding `customCurve` handles. The overhead contact data must be refitted separately to the final graph, and existing props checked for safe clearance.

The exact 116 modified native curves and 112 moved nodes are listed in `source/median_alignment_manifest.json`. `source/median_alignment_audit.json` records numerical before/after checks against physical road-axis sections (not a substitute for in-engine validation). Along the user screenshot's 165m section, maximum pair-center offset from the geometric median midpoint decreased from 2.406m to 0.144m; minimum centerline distance to the carriageway inner edge increased from 0.510m to 2.738m. On the adjacent wide-median main 141m area, maximum offset 4.117m to 0.172m. The protected station tapers intentionally retain some local offset. Minimum planar radius among modified cubics improved from 39.75m to 41.59m; unchanged edges and all crossing records are byte-for-byte identical. The scope was deliberately restricted to the two clearly mismatched corridors: smaller offsets on separated streets are not necessarily errors, especially near platform, bridge, junction, and pre-authored geometry.
