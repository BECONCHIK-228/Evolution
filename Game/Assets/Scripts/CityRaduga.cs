using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // One edit-friendly detail layer over the two source OSM carriageways.
    public sealed partial class CityChunk
    {
        private const string RadugaNorth = "258312743936";
        private const string RadugaSouth = "1363121982464";
        private static readonly Vector3 RadugaOrigin = new(675.1151f, 0, 370.116f);
        private static readonly Vector3 RadugaForward = new(.452590f, 0, .891719f);
        private static float Station(Vector3 p) => Vector3.Dot(p - RadugaOrigin, RadugaForward);
        private static bool IsRaduga(string id) => id == RadugaNorth || id == RadugaSouth;
        private bool RadugaEnabled(CityOverrides edits) => Cell == new Vector2Int(0, 1) &&
            edits && edits.raduga != null && edits.raduga.enabled;

        private static Vector3[] Slice(Vector3[] source, float start, float end)
        {
            var result = new List<Vector3>();
            for (int i = 1; i < source.Length; i++)
            {
                Vector3 a = source[i - 1], b = source[i];
                float sa = Station(a), sb = Station(b);
                if (Mathf.Abs(sa - sb) < .001f) continue;
                float lo = Mathf.Max(start, Mathf.Min(sa, sb)), hi = Mathf.Min(end, Mathf.Max(sa, sb));
                if (hi - lo < .001f) continue;
                float t0 = (lo - sa) / (sb - sa), t1 = (hi - sa) / (sb - sa);
                if (t0 > t1) (t0, t1) = (t1, t0);
                var p = Vector3.Lerp(a, b, t0);
                if (result.Count == 0 || (result[^1] - p).sqrMagnitude > .000001f) result.Add(p);
                result.Add(Vector3.Lerp(a, b, t1));
            }
            return result.ToArray();
        }

        // A tram extension towards the mall covers two legacy OSM strips.
        // Trim only their rendered overlap. Keep the underlying axes editable.
        private float VisibleApproachEnd(Road source, float start)
        {
            float limit = Station(At(source, start, 0, 0));
            foreach (var extension in Roads)
            {
                if (extension.Profile?.avenue != true || extension.Profile.measuredBed <= 0) continue;
                var path = extension.Route;
                int step = Station(path[0]) > Station(path[^1]) ? 1 : -1;
                int first = step > 0 ? 0 : path.Length-1;
                var a = path[first];
                if (Mathf.Abs(Station(a)-limit) > 1.5f) continue;
                for (int i = first + step; i >= 0 && i < path.Length; i += step)
                {
                    var b = path[i];
                    var tangent = (a-b).normalized;
                    if (Vector3.Dot(tangent, RadugaForward) < .85f) break;
                    var side = Vector3.Cross(tangent, Vector3.up);
                    float reach = extension.Width * .5f;
                    if (Mathf.Abs(Vector3.Dot(Sample(source, Station(a))-a, side)) > reach ||
                        Mathf.Abs(Vector3.Dot(Sample(source, Station(b))-b, side)) > reach) break;
                    // Project the cut onto the end plane on each side independently.
                    var end = Sample(source, Station(b));
                    limit = Mathf.Min(limit, Station(end + tangent * Vector3.Dot(b-end, tangent)));
                    a = b;
                }
            }
            return limit;
        }

        private bool TryDetailedRoad(Road road, CityOverrides edits, MeshBuffer sidewalks, MeshBuffer streets, MeshBuffer lines)
        {
            if (TryRakitRoad(road, edits, sidewalks, streets, lines)) return true;
            if (LongRoadEnabled(edits) && LongRoadCell(Cell) &&
                (road.Id == RadugaNorth || road.Id == RadugaSouthNext) && Cell != new Vector2Int(0,1))
            {
                var shift = CityData.Origin(Cell) - CityData.Origin(new Vector2Int(0,1));
                var reference = Array.ConvertAll(road.Points, v => v + shift);
                foreach(var piece in new[]{Slice(reference,-10000,edits.raduga.extensionEnd),Slice(reference,edits.raduga.longEnd,10000)})
                    if(piece.Length>=2) RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,
                        Points=Array.ConvertAll(piece,v=>v-shift)},sidewalks,streets,lines);
                return true;
            }
            if (!RadugaEnabled(edits)) return false;
            var profile = edits.raduga;
            if (profile.extensionEnabled && road.Id == JunctionMiddle) return true;
            if (!IsRaduga(road.Id) && !(profile.extensionEnabled && road.Id == RadugaSouthNext)) return false;
            float limit = LongRoadEnabled(edits) ? profile.longEnd : profile.extensionEnabled ? profile.extensionEnd : profile.end;
            float begin = road.Id == RadugaSouthNext ? 367 : VisibleApproachEnd(road, profile.start);
            foreach (var piece in new[] { Slice(road.Points, -10000, begin), Slice(road.Points, limit, 10000) })
            {
                if (piece.Length < 2) continue;
                RenderRoad(new Road { Id = road.Id, Kind = road.Kind, Width = road.Width, Points = piece }, sidewalks, streets, lines);
            }
            return true;
        }

        private static Vector3 Sample(Road road, float station)
        {
            var points = road.Points;
            // Each cross section samples the same axis for lanes, curbs, rails and wires.
            // Road construction replaces the points array when the alignment changes.
            if (road.stationSource != points)
            {
                road.stations = new float[points.Length];
                road.orderedStations = true;
                for (int i = 0; i < points.Length; i++)
                {
                    road.stations[i] = Station(points[i]);
                    if (i > 0 && road.stations[i] - road.stations[i - 1] < .00001f)
                        road.orderedStations = false;
                }
                road.stationSource = points;
            }
            var stations = road.stations;
            int first = 1;
            if (road.orderedStations)
            {
                // Lower bound preserves the earlier segment at a shared endpoint.
                int end = points.Length;
                while (first < end)
                {
                    int mid = (first + end) / 2;
                    if (stations[mid] < station) first = mid + 1;
                    else end = mid;
                }
                if (station < stations[0]) return points[0];
            }
            for (int i = first; i < points.Length; i++)
            {
                float a = stations[i - 1], b = stations[i];
                if (station < Mathf.Min(a, b) || station > Mathf.Max(a, b) || Mathf.Abs(b - a) < .00001f) continue;
                return Vector3.Lerp(points[i - 1], points[i], (station - a) / (b - a));
            }
            return Mathf.Abs(stations[0] - station) < Mathf.Abs(stations[^1] - station) ? points[0] : points[^1];
        }

        private static Vector3 Across(Road road, float station)
        {
            Vector3 tangent = Sample(road, station + .2f) - Sample(road, station - .2f);
            return new Vector3(tangent.z, 0, -tangent.x).normalized;
        }

        // The station line cuts the two carriageways obliquely. Measure the
        // longitudinal direction along their median, not across that cut.
        private static void AlignApproach(Road north, Road south, float start)
        {
            if (north == null || south == null || north.Points.Length < 2 || south.Points.Length < 2) return;
            Vector3 Median(float s) => (Sample(north,s) - Across(north,s) * (north.Width * .5f) +
                                        Sample(south,s) + Across(south,s) * (south.Width * .5f)) * .5f;
            var center = Median(start);
            var heading = Vector3.zero;
            for (int distance = 10; distance <= 200; distance += 10)
            {
                float s = start - distance;
                if (Mathf.Abs(Station(Sample(north,s))-s) > .1f || Mathf.Abs(Station(Sample(south,s))-s) > .1f) break;
                var delta = center - Median(s);
                delta.y = 0;
                // Stop at a turn rather than aiming across it.
                if (heading != Vector3.zero && Vector3.Cross(delta, heading).magnitude > 1f) break;
                heading = delta.normalized;
            }
            if (heading == Vector3.zero)
            {
                heading = Median(start + 5) - center;
                heading.y = 0;
                heading.Normalize();
            }
            north.joinStation = south.joinStation = start;
            north.joinCenter = south.joinCenter = center;
            north.joinForward = south.joinForward = heading;
        }

        private static Vector3 At(Road road, float station, float offset, float y)
        {
            var point = Sample(road, station) + Across(road, station) * offset + Vector3.up * y;
            if (road.joinForward == Vector3.zero) return point;
            // Square the rail, road and curb ends together. Keep the centre
            // of the existing track fixed and fade the adjustment over 5 m.
            float distance = station - road.joinStation;
            if (Mathf.Abs(distance) >= 5) return point;
            float skew = Vector3.Dot(point - road.joinCenter, road.joinForward) - distance;
            return point - road.joinForward * (skew * Mathf.SmoothStep(1, 0, Mathf.Abs(distance) / 5));
        }

#if UNITY_EDITOR
        // Both carriageways share one socket at the actual midpoint of the four rails.
        private void TramEnd(Vector3 southEdge, Vector3 northEdge, bool start, float carriageWidth,
            int lanes, CityOverrides.RadugaProfile style)
        {
            if (!style.tramTracks) return;
            var across = northEdge - southEdge;
            across.y = 0;
            float bed = across.magnitude;
            if (bed < 4.1f) return;
            var tip = (southEdge + northEdge) * .5f + (CityData.Origin(ReferenceCell) - CityData.Origin(Cell));
            var inside = tip + Vector3.Cross(across.normalized, Vector3.up) * (start ? 5 : -5);
            var walk = style.sidewalks ? style.sidewalkWidth : 0;
            var road = new Road
            {
                Id = "tram-end", Kind = 2, Width = 2 * carriageWidth + bed,
                Points = start ? new[] { tip, inside } : new[] { inside, tip },
                Profile = new CityOverrides.RoadProfile
                {
                    avenue = true, measuredBed = bed, lanes = lanes, left = walk, right = walk,
                    verge = style.grassWidth, curbs = style.sidewalks, lamps = style.streetLights,
                    guardrail = style.guardrails && lanes == 4, markings = style.markings, dashed = true
                }
            };
            SurfaceEnds.Add((road, start));
        }

        // The detailed avenues widen outwards from a fixed inner edge. Derive
        // the centre and tangent from the same cross-section as the ribbon.
        private void AvenueEnd(Road source, float station, float width, bool outbound, bool low,
            int lanes, CityOverrides.RadugaProfile style, float medianInset = 0)
        {
            var profile = new CityOverrides.RoadProfile
            {
                carriageway = true, oneWay = true, lanes = lanes, left = 0,
                right = style.sidewalks ? style.sidewalkWidth : 0, verge = style.grassWidth,
                markings = style.markings, dashed = true, guardrail = style.guardrails,
                lamps = style.streetLights, curbs = style.sidewalks
            };
            DetailEnd(source, station, width-medianInset, low, low == outbound,
                (width-source.Width+medianInset) * (outbound ? .5f : -.5f), 0, profile);
        }

        private void DetailEnd(Road source, float station, float width, bool low, bool start,
            float offset, float lift, CityOverrides.RoadProfile profile)
        {
            var across = Across(source, station);
            if (across.sqrMagnitude < .5f) return;
            var center = At(source, station, offset, lift)
                + (CityData.Origin(ReferenceCell) - CityData.Origin(Cell));
            var direction = source.joinForward != Vector3.zero && Mathf.Abs(station - source.joinStation) < 1
                ? source.joinForward : Vector3.Cross(across, Vector3.up);
            var inside = center + direction * (low ? 5 : -5);
            var road = new Road
            {
                Id = source.Id, Width = width, Kind = 2, Profile = profile,
                Points = start ? new[] { center, inside } : new[] { inside, center }
            };
            SurfaceEnds.Add((road, start));
        }
#endif

        private static void Band(MeshBuffer mesh, Road road, float start, float end, float a, float b, float ya, float yb, float fadeStart = float.NaN, float fadeEnd = float.NaN, System.Func<float,float,float> offset = null)
        {
            if (end <= start) return;
            float X(float s, float x) => offset == null ? x : offset(s, x);
            float H(float s, float y) => float.IsNaN(fadeStart) ? y : .075f + (y - .075f) * Mathf.Clamp01(Mathf.Min(s - fadeStart, fadeEnd - s) / 8);
            int sections = Mathf.Max(1, Mathf.CeilToInt((end - start) / 2));
            for (int i = 0; i < sections; i++)
            {
                float s = Mathf.Lerp(start, end, (float)i / sections), t = Mathf.Lerp(start, end, (float)(i + 1) / sections);
                mesh.Quad(At(road, s, X(s, a), H(s, ya)), At(road, s, X(s, b), H(s, yb)), At(road, t, X(t, b), H(t, yb)), At(road, t, X(t, a), H(t, ya)), true);
            }
        }

        private static void Box(MeshBuffer mesh, Vector3 a, Vector3 b, float width, float height)
        {
            var d = b - a;
            d.y = 0;
            if (d.sqrMagnitude < .000001f) return;
            Vector3 side = new Vector3(d.z, 0, -d.x).normalized * (width * .5f), up = Vector3.up * height;
            Vector3 p = a - side, q = a + side, r = b + side, s = b - side;
            mesh.Quad(p + up, q + up, r + up, s + up, true);
            mesh.Quad(p, s, s + up, p + up); mesh.Quad(q, q + up, r + up, r);
            mesh.Quad(p, p + up, q + up, q); mesh.Quad(s, r, r + up, s + up);
        }

        private static void Tube(MeshBuffer mesh, Vector3 a, Vector3 b, float radius, int sides = 8)
        {
            Vector3 axis = (b - a).normalized;
            if (axis.sqrMagnitude < .01f) return;
            Vector3 u = Vector3.Cross(axis, Mathf.Abs(axis.y) > .9f ? Vector3.forward : Vector3.up).normalized;
            Vector3 v = Vector3.Cross(axis, u);
            for (int i = 0; i < sides; i++)
            {
                float angle = 2 * Mathf.PI * i / sides, next = 2 * Mathf.PI * (i + 1) / sides;
                Vector3 p = (u * Mathf.Cos(angle) + v * Mathf.Sin(angle)) * radius;
                Vector3 q = (u * Mathf.Cos(next) + v * Mathf.Sin(next)) * radius;
                mesh.Quad(a + p, a + q, b + q, b + p);
                mesh.Triangle(a, a + q, a + p);
                mesh.Triangle(b, b + p, b + q);
            }
        }

        private Transform RadugaGroup(Transform parent, string label)
        {
            var group = new GameObject(label) { hideFlags = HideFlags.DontSave };
            group.transform.SetParent(parent, false);
            return group.transform;
        }

        // A broad hand-laid tangent runs close to the west edge as the avenue
        // changes from two lanes to three. Use one continuous inset on both sides
        // of the rendering seam at station 230; the outer curb remains fixed.
        static float SchoolWestShoulder(CityOverrides.RadugaProfile p,float station,float width)
        {
            if (!p.tramTracks || !p.extensionEnabled || Mathf.Abs(width-9f)>.05f) return 0;
            return 1f*Mathf.SmoothStep(0,1,(station-145f)/47f)
                *Mathf.SmoothStep(0,1,(393f-station)/28f);
        }

        private void BuildRadugaDetails(CityOverrides edits, Material[] m, PhysicsMaterial[] physics, bool collision)
        {
            if (!RadugaEnabled(edits)) return;
            Road north = Roads.Find(r => r.Id == RadugaNorth), south = Roads.Find(r => r.Id == RadugaSouth);
            if (north == null || south == null || north.Points.Length < 2 || south.Points.Length < 2) return;
            var p = edits.raduga;
            float start = p.start, end = p.extensionEnabled ? Mathf.Min(p.end, p.wideningStart) : p.end;
            if (end <= start) return;
            // The authored station tracks pass close to the old 5 m median. Borrow only
            // the inner shoulder on the two wide carriageways; taper to the original
            // fixed sockets, preserve the outer gutter, sidewalks and street furniture.
            float fenceEnd = Mathf.Min(end, p.guardrailEnd);
            float shoulder = p.tramTracks && (p.guardrails || stageActive) && fenceEnd > start + 16f
                ? Mathf.Clamp(Mathf.Min(north.Width, south.Width) - 7.8f, 0, 1.2f) : 0;
            // The authored 6.70 m Raduga median meets both of these source roads.
            // Keep the outside curbs and the four traffic lanes at the same socket.
            const float wideMedianHalf = 3.35f;
            float socketInset = stageActive && Mathf.Abs(start) < .05f
                ? wideMedianHalf - StageBed * .5f : 0f;
            // The median at MZhK serves two staggered boarding locations, not four.
            // Measure the actual native rail pair so a later spline correction cannot leave
            // widened lanes over sleepers. Keep the 6.70m author-built southern socket,
            // external road edges, and the existing lane count completely unchanged.
            Vector2 stopOrigin=new(667.3954f,1398.01343f),stopForward=new(.479626466f,.877472765f);
            Vector2 stopNormal=new(stopForward.y,-stopForward.x);
            var stopRailSections=new List<(Vector2 a,Vector2 b)>();
            if(stageActive && p.tramTracks && p.stopDetails && p.guardrails && Mathf.Abs(start)<.05f)
            {
                var network=Resources.Load<TramNetwork>(TramNetwork.Resource);
                Vector2 StopCoords(Vector3 q)
                {
                    var d=new Vector2(q.x,q.z)-stopOrigin;
                    return new Vector2(Vector2.Dot(d,stopForward),Vector2.Dot(d,stopNormal));
                }
                if(network&&network.HasRoute(TramNetwork.KemerovoRoute))foreach(var e in network.edges)
                {
                    if(e.authoredStage!=0||(e.route!=TramNetwork.KemerovoRoute&&e.route!=TramNetwork.SouthernCounterLoop)||
                        (uint)e.a>=(uint)network.nodes.Count||(uint)e.b>=(uint)network.nodes.Count)continue;
                    var a=network.nodes[e.a].point;var d=network.nodes[e.b].point;var b=a+e.from;var c=d+e.to;
                    var v0=StopCoords(a);var v1=StopCoords(b);var v2=StopCoords(c);var v3=StopCoords(d);
                    if(Mathf.Min(Mathf.Min(v0.x,v1.x),Mathf.Min(v2.x,v3.x))>111f||
                       Mathf.Max(Mathf.Max(v0.x,v1.x),Mathf.Max(v2.x,v3.x))<-.2f)continue;
                    int n=Mathf.Clamp(Mathf.CeilToInt((e.from.magnitude+(c-b).magnitude+e.to.magnitude)/.45f),3,768);
                    var prev=a;var from=v0;
                    for(int i=1;i<=n;i++)
                    {
                        var next=network.Point(e,(float)i/n);var to=StopCoords(next);var dv=to-from;
                        if(Mathf.Min(from.x,to.x)<=111f&&Mathf.Max(from.x,to.x)>=-.2f&&
                           Mathf.Max(Mathf.Abs(from.y),Mathf.Abs(to.y))<4f&&Mathf.Abs(dv.x)>.92f*dv.magnitude&&
                           Mathf.Abs(prev.y-.1f)<.5f&&Mathf.Abs(next.y-.1f)<.5f)
                            stopRailSections.Add((from,to));
                        from=to;prev=next;
                    }
                }
            }
            float TightenStopMedian(Road r,float s,float side,float half,float inset)
            {
                if(stopRailSections.Count==0||s<start||s>fenceEnd+19f||Mathf.Abs(r.Width-9f)>.05f)return inset;
                var world=At(r,s,side*(inset-half),0)+CityData.Origin(ReferenceCell);
                var rel=new Vector2(world.x,world.z)-stopOrigin;
                float along=Vector2.Dot(rel,stopForward),lateral=side*Vector2.Dot(rel,stopNormal);
                float axis=float.NegativeInfinity;
                foreach(var seg in stopRailSections)
                {
                    if(along<Mathf.Min(seg.a.x,seg.b.x)-.001f||along>Mathf.Max(seg.a.x,seg.b.x)+.001f)continue;
                    float x=side*Mathf.Lerp(seg.a.y,seg.b.y,Mathf.InverseLerp(seg.a.x,seg.b.x,along));
                    if(x>.6f&&x<3.6f&&x<lateral+.4f)axis=Mathf.Max(axis,x);
                }
                if(float.IsNegativeInfinity(axis))return inset;
                // The two actual protected platforms remain on opposite sides of the zebra.
                float crossing=Mathf.Clamp(p.crossing,start+5,end-5);
                float first=shoulder>0?start+14f:start;
                float lo=side>0?first:crossing+4f,hi=side>0?Mathf.Min(fenceEnd,crossing-4f):fenceEnd;
                float boarding=hi-lo>=4f?Mathf.SmoothStep(0,1,(s-lo+6f)/6f)*Mathf.SmoothStep(0,1,(hi+6f-s)/6f):0;
                // 1.65m leaves a 22.5cm shoulder next to a 2.85m concrete rail bed.
                // 1.98m leaves a usable buffer behind the retained platform guardrail.
                float target=axis+Mathf.Lerp(1.65f,1.98f,boarding);
                var across=Across(r,s);
                float d=Vector2.Dot(new Vector2(across.x,across.z),stopNormal);
                if(d<.9f)return inset;
                float fade=Mathf.SmoothStep(0,1,(s-start)/8f)*Mathf.SmoothStep(0,1,(fenceEnd+19f-s)/19f);
                // A narrowing must never expand the existing shoulder or move the outer curb.
                // Keep the carriageway within 0.75m of the ordinary 9m source width.
                return inset+Mathf.Max(Mathf.Min(0,(target-lateral)/d)*fade,-.75f-inset);
            }
            float Offset(Road r, float s, float x)
            {
                float school = r == south ? SchoolWestShoulder(p,s,r.Width) : 0;
                if (shoulder <= 0 && school <= 0 && socketInset <= 0) return x;
                float side = r == north ? 1f : -1f, half = r.Width * .5f;
                float weight = Mathf.Clamp01((half - .30f - side * x) / (r.Width - .30f));
                float amount = Mathf.SmoothStep(0, 1, (s-start)/14f)
                    * Mathf.SmoothStep(0, 1, Mathf.Min(end-s, fenceEnd+24f-s)/24f);
                // On the east the road converges on a genuinely straight track.
                // Widen only the inner shoulder, beyond the southern socket fade.
                float kiosk = 0;
                if (shoulder > 0 && r == north && Mathf.Abs(start) < .05f && Mathf.Abs(r.Width - 9f) < .05f)
                    kiosk = .75f * Mathf.SmoothStep(0, 1, (s-12f)/42f) * Mathf.SmoothStep(0, 1, (145f-s)/23f);
                float portal = socketInset * Mathf.SmoothStep(1, 0, (s-start)/14f);
                float baseInset=portal + shoulder * amount + school + kiosk;
                if(stageActive && p.tramTracks && Mathf.Abs(start)<.05f && Mathf.Abs(r.Width-9f)<.05f)
                {
                    // Preserve the exactly matched 6.70m authored socket. Both inner
                    // road edges follow the same measured widening immediately north.
                    var q=At(r,s,side*(baseInset-half),0)+CityData.Origin(ReferenceCell);
                    float fit=CenteredMedianDelta(q,side*Across(r,s),new Vector2(667.3954f,1398.01343f),
                        new Vector2(.479626466f,.877472765f),16f,69f,16f,3.60f,.006f);
                    baseInset+=Mathf.Clamp(fit,-1.30f,r.Width-6.95f-baseInset);
                }
                baseInset=TightenStopMedian(r,s,side,half,baseInset);
                return x + side * baseInset * weight;
            }
            var root = RadugaGroup(transform, $"Шахтёров · Радуга — {end - start:0} м · детальный участок");
            Color asphalt = CityRoadKit.Tint(CityRoadKit.Style.Asphalt), concrete = new(.55f, .53f, .48f);
            Color steel = new(.52f, .55f, .56f), rail = new(.29f, .29f, .28f);
            Color white = new(.84f, .83f, .75f);
            // The city is deliberately flat for now. Crossfall and curb relief are local.
            foreach (var road in new[] { north, south })
            {
                bool outbound = road == north;
                float side = outbound ? 1 : -1;
                float half = road.Width * .5f;
                var group = RadugaGroup(root, outbound ? "01 · В сторону школы" : "02 · В сторону центра");
#if UNITY_EDITOR
                AvenueEnd(road, start, road.Width, outbound, true, 2, p, socketInset);
                AvenueEnd(road, end, road.Width, outbound, false, 2, p, outbound ? 0 : SchoolWestShoulder(p,end,road.Width));
#endif
                float StationOffset(float s, float x) => Offset(road,s,x);
                void RoadBand(MeshBuffer mesh, float lo, float hi, float a, float b, float ya, float yb,
                    float fadeStart = float.NaN, float fadeEnd = float.NaN)
                    => Band(mesh, road, lo, hi, a, b, ya, yb, fadeStart, fadeEnd, StationOffset);
                var asphaltMesh = new MeshBuffer();
                RoadBand(asphaltMesh, start, end, -half, 0, .075f, .12f, start, end);
                RoadBand(asphaltMesh, start, end, 0, half, .12f, .075f, start, end);
                AddMesh("Асфальт · две полосы", asphaltMesh, m[3], collision, physics[2], asphalt, group);

                var gutter = new MeshBuffer();
                // The native service road at station 32 crosses this gutter strip.
                // Use the very same explicit driveway openings as the existing curb/verge,
                // instead of retaining a thin concrete line across the asphalt approach.
                float gutterFrom = start;
                foreach (float drive in outbound ? new[] {179f} : new[] {32f,189f})
                {
                    if (drive < start + 5 || drive > end - 5) continue;
                    float cutStart=Mathf.Clamp(drive-4.5f,start,end),cutEnd=Mathf.Clamp(drive+4.5f,start,end);
                    if(cutStart>gutterFrom+.001f)
                        Band(gutter,road,gutterFrom,cutStart,side*(half-.28f),side*half,.081f,.081f);
                    gutterFrom=Mathf.Max(gutterFrom,cutEnd);
                }
                if(end>gutterFrom+.001f)
                    Band(gutter,road,gutterFrom,end,side*(half-.28f),side*half,.081f,.081f);
                AddMesh("Водоотводная кромка", gutter, m[2], false, null, concrete * .75f, group);

                var dash = new MeshBuffer(); var edge = new MeshBuffer(); var cross = new MeshBuffer();
                float crossing = Mathf.Clamp(p.crossing, start + 5, end - 5);
                if (p.markings)
                {
                    for (float s = start + 2; s < end - 2; s += 9)
                    {
                        if (s + 3 > crossing - 5 && s < crossing + 5) continue;
                        RoadBand(dash, s, Mathf.Min(s + 3, end - 1), -.07f, .07f, .128f, .128f, start, end);
                    }
                    RoadBand(edge, start, crossing - 2, -side * (half - .15f), -side * (half - .29f), .091f, .091f);
                    RoadBand(edge, crossing + 2, end, -side * (half - .15f), -side * (half - .29f), .091f, .091f);
                    // Approximate signalized crossing from the 2018 panorama; stripes follow both carriageways.
                    for (float x = -half + .32f; x < half - .3f; x += .8f)
                    {
                        float x2 = Mathf.Min(x + .4f, half - .2f);
                        float Height(float v) => .132f - Mathf.Abs(v) / half * .045f;
                        RoadBand(cross, crossing - 2, crossing + 2, x, x2, Height(x), Height(x2));
                    }
                    float stop = crossing + (outbound ? -4 : 4);
                    for (float x = -half; x < half; x += .5f)
                    {
                        float x2 = Mathf.Min(x + .5f, half);
                        RoadBand(cross, stop - .20f, stop + .20f, x, x2, .134f - Mathf.Abs(x) / half * .045f, .134f - Mathf.Abs(x2) / half * .045f);
                    }
                }
                AddMesh("Прерывистая разметка полос", dash, m[4], false, null, white, group);
                AddMesh("Кромка трамвайной зоны", edge, m[4], false, null, white, group);
                AddMesh("Переход и стоп-линии", cross, m[4], false, null, white, group);

                if (p.sidewalks)
                {
                    var curb = new MeshBuffer(); var grass = new MeshBuffer(); var walk = new MeshBuffer();
                    var ramps = new MeshBuffer(); var drives = new MeshBuffer();
                    // Open the verge at mapped driveways, preserving the original access roads.
                    var breaks = outbound ? new[] { crossing, 179f } : new[] { 32f, crossing, 189f };
                    var cuts = new List<float> { start, end };
                    if (outbound && radugaFrontActive) { cuts.Add(165f); cuts.Add(193f); }
                    if (!outbound && quarter8183Active) cuts.Add(27.5f);
                    foreach (float b in breaks)
                    {
                        cuts.Add(Mathf.Clamp(b - 4.5f, start, end));
                        cuts.Add(Mathf.Clamp(b + 4.5f, start, end));
                    }
                    cuts.Sort();
                    for (int i = 1; i < cuts.Count; i++)
                    {
                        float a = cuts[i - 1], b = cuts[i], mid = (a + b) * .5f;
                        bool gap = Array.Exists(breaks, v => Mathf.Abs(mid - v) < 4.49f);
                        if (gap || b - a < .01f) continue;
                        if (outbound && radugaFrontActive && mid > 165f && mid < 193f) continue;
                        if (!outbound && quarter8183Active && mid < 27.5f) continue;
                        float c = side * half, g = side * (half + .18f + p.grassWidth);
                        if (side > 0) Band(curb, road, a, b, c, c, .23f, .076f);
                        else Band(curb, road, a, b, c, c, .076f, .23f);
                        Band(curb, road, a, b, c, c + side * .18f, .23f, .23f);
                        Band(grass, road, a, b, c + side * .18f, g, .19f, .19f);
                        Band(walk, road, a, b, g, g + side * p.sidewalkWidth, .2f, .2f);
                    }
                    // The sidewalk ends at a lowered curb, not at a strip of grass.
                    float inner = side * half, outer = side * (half + .18f + p.grassWidth + p.sidewalkWidth);
                    Band(ramps, road, crossing - 2.2f, crossing + 2.2f, inner, outer, .08f, .20f);
                    float sidewalkInner = side * (half + .18f + p.grassWidth);
                    Band(walk, road, Mathf.Max(start, crossing - 4.5f), Mathf.Min(end, crossing + 4.5f),
                        sidewalkInner, outer, .201f, .201f);
                    foreach (float b in breaks)
                    {
                        if (Mathf.Abs(b - crossing) < 9 || b < start + 5 || b > end - 5) continue;
                        if (outbound && radugaFrontActive && Mathf.Abs(b - 179f) < .01f) continue;
                        drives.Quad(At(road, b - 4.2f, inner, .085f), At(road, b + 4.2f, inner, .085f),
                            At(road, b + 1.8f, outer, .10f), At(road, b - 1.8f, outer, .10f), true);
                    }
                    AddMesh("Пониженные подходы к переходу", ramps, m[2], collision, physics[2], concrete, group);
                    AddMesh("Расширения въездов", drives, m[3], collision, physics[2], asphalt, group);
                    AddMesh("Бордюр", curb, m[2], collision, physics[2], concrete, group);
                    AddMesh("Газон", grass, m[0], collision, physics[0], null, group);
                    AddMesh("Тротуар", walk, m[2], collision, physics[2], null, group);
                }

                if (outbound)
                {
                    var covers = new MeshBuffer();
                    foreach (float s in new[] { 137f, 226f })
                    {
                        if (s <= start + 5 || s >= end - 5) continue;
                        Vector3 center = At(road, s, 1.8f, .104f);
                        Tube(covers, center, center + Vector3.up * .016f, .32f, 24);
                    }
                    AddMesh("Крышки дорожных люков", covers, m[4], false, null, new Color(.21f, .22f, .21f), group);
                }

                if (p.trafficPaths)
                {
                    var paths = RadugaGroup(group, "Траектории движения");
                    float lane = Mathf.Min(p.laneWidth, half) * .5f;
                    for (int i = 0; i < 2; i++)
                    {
                        var obj = RadugaGroup(paths, i == 0 ? "Левая полоса" : "Правая полоса");
                        float offset = (i == 0 ? -side : side) * lane;
                        int steps = Mathf.CeilToInt((end - start) / 5);
                        var points = new Vector3[steps + 1];
                        for (int j = 0; j <= steps; j++)
                        {
                            float t = (float)j / steps;
                            float station = Mathf.Lerp(start, end, outbound ? t : 1 - t);
                            points[j] = At(road, station, Offset(road, station, offset), .14f);
                        }
                        obj.gameObject.AddComponent<CityLanePath>().SetPoints(points);
                    }
                }
            }

            var median = RadugaGroup(root, "03 · Трамвайная зона");
            var bed = new MeshBuffer(); var rails = new MeshBuffer(); var grooves = new MeshBuffer();
            var beams = new MeshBuffer(); var posts = new MeshBuffer();
            Vector3 Inner(Road r, float s) => At(r, s, Offset(r,s,(r == north ? -1 : 1) * r.Width * .5f), .074f);
            Vector3 Tram(float s, float u, float lift) => Vector3.Lerp(Inner(south, s), Inner(north, s), u) + Vector3.up * lift;
#if UNITY_EDITOR
            TramEnd(Tram(start, 0, -.074f), Tram(start, 1, -.074f), true, north.Width - socketInset, 4, p);
            TramEnd(Tram(end, 0, -.074f), Tram(end, 1, -.074f), false, north.Width, 4, p);
#endif
            for (float s = start; s < end; s += 2)
            {
                float t = Mathf.Min(end, s + 2);
                bed.Quad(Tram(s, 0, -.006f), Tram(s, 1, -.006f), Tram(t, 1, -.006f), Tram(t, 0, -.006f), true);
                if (!p.tramTracks) continue;
                // Rail gauge in metres; fraction adjusted to the measured space between carriageways.
                float width = Vector3.Distance(Tram(s, 0, 0), Tram(s, 1, 0));
                float endWidth = Vector3.Distance(Tram(t, 0, 0), Tram(t, 1, 0));
                if (Mathf.Min(width, endWidth) < 3.6f) continue;
                if (!TramNetwork.Covers(root.TransformPoint(Tram((s+t)*.5f,.5f,0)),root.TransformDirection(Tram(t,.5f,0)-Tram(s,.5f,0)),4.5f))
                foreach (float offset in new[] { -2.0f, -.48f, .48f, 2.0f })
                {
                    float u = .5f + offset / width, v = .5f + offset / endWidth;
                    Box(grooves, Tram(s, u, .005f), Tram(t, v, .005f), .20f, .006f);
                    Box(rails, Tram(s, u, .011f), Tram(t, v, .011f), .065f, .018f);
                }
            }
            AddMesh("Бетонное основание трамвая", bed, m[2], collision, physics[2], concrete, median);
            AddMesh("Канавки рельсов", grooves, m[3], false, null, rail, median);
            AddMesh("Четыре рельса", rails, m[4], false, null, steel, median);
            if (p.guardrails)
            {
                float crossing = Mathf.Clamp(p.crossing, start + 5, end - 5);
                // Do not run fencing through the socket's tight swept envelope or
                // the pedestrian crossing. Lower both tips of each continuous run.
                void Fence(float lo, float hi, float u)
                {
                    if (hi-lo < 4f) return;
                    int count = Mathf.CeilToInt((hi-lo)/2f);
                    float Height(float s) => Mathf.Lerp(.25f,.62f,Mathf.SmoothStep(0,1,Mathf.Min(s-lo,hi-s)/3.2f));
                    for (int i = 0; i <= count; i++)
                    {
                        float s = Mathf.Lerp(lo,hi,(float)i/count);
                        float t = Mathf.Lerp(lo,hi,(float)(i+1)/count);
                        if (i < count) Box(beams, Tram(s,u,Height(s)), Tram(t,u,Height(t)), .12f, .22f);
                        Box(posts, Tram(s,u,.02f) - RadugaForward*.055f,
                            Tram(s,u,.02f) + RadugaForward*.055f, .10f, Height(s)+.03f);
                    }
                }
                float first = shoulder > 0 ? start+14f : start;
                // Two opposite-direction boarding sites at MZhK, not four islands.
                // Mall side before the zebra (north); kiosk side after it (south).
                // This is the requested left-top/right-bottom pair when seen from the kiosks.
                Fence(first,Mathf.Min(fenceEnd,crossing-4f),.96f);
                Fence(Mathf.Max(first,crossing+4f),fenceEnd,.04f);
            }
            AddMesh("Секции металлического ограждения", beams, m[4], collision, physics[2], steel, median);
            AddMesh("Стойки ограждения", posts, m[4], collision, physics[2], rail, median);

            // Road furniture is grouped by actual object, rather than combined into the road mesh.
            if (p.streetLights)
            {
                var lighting = RadugaGroup(root, "04 · Уличное освещение");
                float spacing = Mathf.Max(25, p.lampSpacing);
                foreach (var road in new[] { north, south })
                {
                    float sign = road == north ? 1 : -1;
                    for (float s = start + 15; s < end - 7; s += spacing)
                    {
                        if (Mathf.Abs(s - p.crossing) < 6 || (sign > 0 && Mathf.Abs(s - 179) < 6)) continue;
                        Vector3 basePoint = At(road, s, sign * (road.Width * .5f + .8f), .19f);
                        Vector3 outward = Across(road, s) * sign;
                        var lamp = RadugaGroup(lighting, $"Фонарь {(road == north ? "С" : "Ю")} · {s:0} м");
                        var pole = new MeshBuffer(); var heads = new MeshBuffer();
                        Vector3 top = basePoint + Vector3.up * 8.5f;
                        Tube(pole, basePoint, top, .095f);
                        foreach (float direction in new[] { -1f, 1f })
                        {
                            Vector3 last = top;
                            for (int j = 1; j <= 7; j++)
                            {
                                float t = j / 7f;
                                Vector3 next = top + outward * direction * (2.1f * t * t) + Vector3.up * (1.7f * t);
                                Tube(pole, last, next, .047f);
                                last = next;
                            }
                            Box(heads, last - outward * .28f, last + outward * .28f, .22f, .13f);
                        }
                        AddMesh("Мачта и кронштейны", pole, m[4], collision, physics[2], steel * .7f, lamp);
                        AddMesh("Светильники", heads, m[4], false, null, steel, lamp);
                    }
                }
            }
            if (p.markings)
            {
                var signals = RadugaGroup(root, "06 · Светофоры перехода");
                float crossing = Mathf.Clamp(p.crossing, start + 5, end - 5);
                foreach (var road in new[] { north, south })
                {
                    bool direction = road == north;
                    float side = direction ? 1 : -1;
                    float station = crossing + (direction ? -2.6f : 2.6f);
                    Vector3 origin = At(road, station, side * (road.Width * .5f + .42f), .19f);
                    Vector3 facing = RadugaForward * (direction ? -1 : 1);
                    var signal = RadugaGroup(signals, direction ? "Светофор · к школе" : "Светофор · к центру");
                    var pole = new MeshBuffer(); var housing = new MeshBuffer(); var lenses = new MeshBuffer();
                    Tube(pole, origin, origin + Vector3.up * 3.4f, .06f);
                    Vector3 bottom = origin + Vector3.up * 2.6f;
                    Box(housing, bottom - facing * .12f, bottom + facing * .12f, .30f, .84f);
                    for (int j = 0; j < 3; j++)
                    {
                        Vector3 lens = bottom + Vector3.up * (.15f + j * .26f) + facing * .125f;
                        Tube(lenses, lens, lens + facing * .035f, .09f, 12);
                    }
                    AddMesh("Опора", pole, m[4], collision, physics[2], new Color(.55f, .28f, .14f), signal);
                    AddMesh("Корпус", housing, m[4], false, null, new Color(.12f, .13f, .12f), signal);
                    AddMesh("Линзы · без логики светофора", lenses, m[4], false, null, new Color(.20f, .22f, .20f), signal);
                }
            }
            if (p.contactWires && p.tramTracks)
            {
                var overhead = RadugaGroup(root, "05 · Контактная сеть");
                var wires = new MeshBuffer(); var spans = new MeshBuffer();
                // Visual reference, not electrically simulated. Two contact wires track the two rail axes.
                for (float s = start; s < end; s += 4)
                {
                    float t = Mathf.Min(s + 4, end);
                    foreach (float u in new[] { .27f, .73f })
                    {
                        var wa=Tram(s,u,5.8f);var wb=Tram(t,u,5.8f);
                        if(!Route10NativeConductorReplaces(1,root,wa,wb))Tube(wires,wa,wb,.018f,5);
                    }
                }
                for (float s = start + 15; s < end; s += Mathf.Max(25, p.lampSpacing))
                    Tube(spans, At(south, s, -south.Width * .5f - .8f, 6.2f),
                        At(north, s, north.Width * .5f + .8f, 6.2f), .012f, 5);
                AddMesh("Продольные провода", wires, m[4], false, null, rail, overhead);
                AddMesh("Поперечные растяжки", spans, m[4], false, null, rail, overhead);
            }
            if (p.extensionEnabled) BuildShakhterovExtension(north, south, p, m, physics, collision, end);
        }
    }
}
