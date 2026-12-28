# Rakitiyanskogo median correction after paired-route QA

Actual Unity collider cross-sections identified one remaining corridor where two
9m two-lane authored carriageways left only 3.8–5.8m between their inner edges.
The ordinary 3.45m paired track spacing and 2.85m ballast widths require 6.30m;
shifting one or both rail centers alone cannot solve the narrow median. The
coordinated authored road detail reclaims 1.5m from each inner asphalt edge over
station 1600–2068, with smooth tapers at 1570–1600 and 2068–2088. The two lanes
remain 3.75m wide each; the outer road/sidewalk/building boundaries stay fixed.
The existing Lineynaya platform facing edges are kept in place while the outer
platform edge reaches the now shifted inner asphalt boundary.

The `recenter_rakit_median.py` script applies a smooth common median-center fit
from the actual measured cross-section lane boundaries, not approximate OSM
road centerlines. It affects just 90 native curves/86 nodes, max 1.326m shift,
and does not change elevations, graph IDs, topology, or decorative tracks.
Existing Lineynaya boarding precincts (station 1725–1756 and 1768–1800) are
protected. All 90 changed edges stay above 20m planar radius. Then apply the
existing `retarget_paired_crossings.py` using this stage's `rakit_median_manifest.json`
and the earlier paired stage's `rail_crossing_checks.json`. Source input is
`239efcabd4eae7b5b91a42987f133df2b598742c3e06074062b1e4f9f1e42d88`; final native
geometry hash before metadata-only bedding changes is
`2a34fdabe37344e49bf520cb45f1ed46ad874c73bad2b35975142712311db8e8`.
Contact wire and bed metadata must use the final geometry.

The projected recheck of all 56 eligible previously measured native collider
cross-sections (52 in the full inset core) predicts minimum core bed-road margin
+0.111m, median +0.471m, zero worsening greater than 0.1m. Actual Unity collider
raycasts and gameplay validation are authoritative. See `source/rakit_median_projection_audit.json`.
