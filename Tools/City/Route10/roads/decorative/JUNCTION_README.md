# Перекрёсток Ленина × Дзержинского и второй декоративный путь

Здесь находился один замкнутый небольшой травяной треугольник между фактически соединёнными автомобильными полосами. Native asphalt polygon computed from the exact KMC widths, mitered strip geometry and closed-component sampling gives an enclosed hole of 32.873 m²; the final 35.453 m² chamfered infill has a thin overlap with the adjacent road surface. It renders in the original `Дорожное полотно` mesh under a guard for the three source road IDs, cell and native widths. The true tram median and open grass east/west/north of the junction remain unchanged.

14 local road geometry/paint spans suppress the curbs, sidewalk slivers and longitudinal markings inside the intersection; the existing pedestrian zebras and traffic signal objects are not replaced. Four transverse stop lines sit before existing zebra footprints on incoming approaches. 30 additional clearance spans are tied to the exact mapped decorative rail/road intersections; the independent rail generator confirms all 30 coordinates. Native automotive width and surface remain continuous. All eight lamps within 2.4 m of the added opposing rail were refitted on safe exterior roadside positions, preserving every existing lamp ID and the original 220-lamp parent StreetRevision. Relocation is recorded as a child revision, not a duplicate lamp layer.

`manifest.json` stores the local polygon, 44 masks, stop bars, positive native-road and negative median samples. `lamp_relocations.json` stores the eight exact ID replacements. Reproduce in a separate temporary output using the last verified pre-decoration native sources (already containing the earlier approach refinements):

    python3 beautify_junction.py --replay manifest.json --details <pre-decoration CityDetails.cs> --crossings <pre-decoration CityRoute10RoadCrossings.cs> --out /tmp/route10-junction/Assets/Scripts --manifest /tmp/route10-junction/manifest.json
    python3 relocate_lamps.py --replay lamp_relocations.json --out /tmp/route10-lamps --manifest /tmp/route10-lamps/manifest.json

No project input is overwritten. Lamps and road corners are inferred aesthetic details, not a new survey of every pole and lane; use local physical checks after modifying these source roads.
