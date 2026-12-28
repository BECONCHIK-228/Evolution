# Local road junction continuity along route 10

The road corner manifest is a conservative set of candidate turn radii at actual shared OSM vertices. It is not a new road layout or a blanket fill of intersections. For an angular pair of connected native road arms, the two outside road edges meet at the existing concave corner. A small circular fillet connects them tangentially. Candidates are bounded by the current native road widths, available road-arm length, mapped medians, railway footprint, nearby fixtures and protected authored/raised road corridors. Typical proposed radius is 2.6–5.5 m. The 219 candidates are spread across 12 streamed cells; runtime can reject any that no longer match their source roads or are obstructed.

Three independently identified narrow, fully enclosed road-surface gaps are stored separately in `slivers.json`: the two user screenshot gaps at the divided Kuznetsky / Soviet junction and one additional physically bounded divided-junction gap. The surrounding long landscaped medians remain unchanged. The intended pavement is the original .075 m road surface, including the actual crossing approach, not a second rail surface.

## Runtime
`CityRoute10JunctionFillets` checks the existing native road IDs/cells, exact current width/profile and actual connected source vertex. It subtracts the actual already rendered asphalt triangles from each candidate polygon; only missing pavement is appended to the ordinary road mesh/collider. A proposed fillet is rejected if the remaining area hits a raised curb/sidewalk or active obstacle fixture. Existing low sidewalk triangles are clipped only where accepted road triangles actually replace their area, retaining all other geometry and the editor's road-face mapping. No road centerline/width, rail axis, bridge approach or user asset is altered.

The subsequent companion walkway builder can connect the matched outer sidewalk strips around the new edge and verifies them against the resulting actual pavement. The diagnostics `CityChunk.Route10AcceptedFillets` and `Route10FilletArea` report what really rendered, rather than relying solely on the source candidate count.

## Regenerate
From repository root:

    python3 Tools/City/Route10/junctions/generate.py --check
    python3 Tools/City/Route10/junctions/generate.py

The JSON contains world x/z in metres, native KMC IDs and width/profile guards. It is a self-contained snapshot of the planned local additions, based on the source Kemerovo street graph. Re-evaluate the exact physical road strips before changing candidate geometry. Manual edits remain authoritative. Adjacent author-specific scenes and grade-separated roads are intentionally excluded.

Source geometry © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0; original Kemerovo city source and route 10 corridor. Radius/fillet shape is an approximate game design improvement, not a surveyed roadway specification.
