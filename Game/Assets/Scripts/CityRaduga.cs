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
            float begin = road.Id == RadugaSouthNext ? 367 : profile.start;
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
            for (int i = 1; i < points.Length; i++)
            {
                float a = Station(points[i - 1]), b = Station(points[i]);
                if (station < Mathf.Min(a, b) || station > Mathf.Max(a, b) || Mathf.Abs(b - a) < .00001f) continue;
                return Vector3.Lerp(points[i - 1], points[i], (station - a) / (b - a));
            }
            return Mathf.Abs(Station(points[0]) - station) < Mathf.Abs(Station(points[^1]) - station) ? points[0] : points[^1];
        }

        private static Vector3 Across(Road road, float station)
        {
            Vector3 tangent = Sample(road, station + .2f) - Sample(road, station - .2f);
            return new Vector3(tangent.z, 0, -tangent.x).normalized;
        }

        private static Vector3 At(Road road, float station, float offset, float y)
        {
            return Sample(road, station) + Across(road, station) * offset + Vector3.up * y;
        }

        private static void Band(MeshBuffer mesh, Road road, float start, float end, float a, float b, float ya, float yb, float fadeStart = float.NaN, float fadeEnd = float.NaN)
        {
            if (end <= start) return;
            float H(float s, float y) => float.IsNaN(fadeStart) ? y : .075f + (y - .075f) * Mathf.Clamp01(Mathf.Min(s - fadeStart, fadeEnd - s) / 8);
            int sections = Mathf.Max(1, Mathf.CeilToInt((end - start) / 2));
            for (int i = 0; i < sections; i++)
            {
                float s = Mathf.Lerp(start, end, (float)i / sections), t = Mathf.Lerp(start, end, (float)(i + 1) / sections);
                mesh.Quad(At(road, s, a, H(s, ya)), At(road, s, b, H(s, yb)), At(road, t, b, H(t, yb)), At(road, t, a, H(t, ya)), true);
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

        private void BuildRadugaDetails(CityOverrides edits, Material[] m, PhysicsMaterial[] physics, bool collision)
        {
            if (!RadugaEnabled(edits)) return;
            Road north = Roads.Find(r => r.Id == RadugaNorth), south = Roads.Find(r => r.Id == RadugaSouth);
            if (north == null || south == null || north.Points.Length < 2 || south.Points.Length < 2) return;
            var p = edits.raduga;
            float start = p.start, end = p.extensionEnabled ? Mathf.Min(p.end, p.wideningStart) : p.end;
            if (end <= start) return;
            var root = RadugaGroup(transform, $"Шахтёров · Радуга — {end - start:0} м · детальный участок");
            Color asphalt = new(.34f, .34f, .32f), concrete = new(.55f, .53f, .48f);
            Color steel = new(.52f, .55f, .56f), rail = new(.29f, .29f, .28f);
            Color white = new(.84f, .83f, .75f);
            // The city is deliberately flat for now. Crossfall and curb relief are local.
            foreach (var road in new[] { north, south })
            {
                bool outbound = road == north;
                float side = outbound ? 1 : -1;
                float half = road.Width * .5f;
                var group = RadugaGroup(root, outbound ? "01 · В сторону школы" : "02 · В сторону центра");
                var asphaltMesh = new MeshBuffer();
                Band(asphaltMesh, road, start, end, -half, 0, .075f, .12f, start, end);
                Band(asphaltMesh, road, start, end, 0, half, .12f, .075f, start, end);
                AddMesh("Асфальт · две полосы", asphaltMesh, m[3], collision, physics[2], asphalt, group);

                var gutter = new MeshBuffer();
                Band(gutter, road, start, end, side * (half - .28f), side * half, .081f, .081f);
                AddMesh("Водоотводная кромка", gutter, m[2], false, null, concrete * .75f, group);

                var dash = new MeshBuffer(); var edge = new MeshBuffer(); var cross = new MeshBuffer();
                float crossing = Mathf.Clamp(p.crossing, start + 5, end - 5);
                if (p.markings)
                {
                    for (float s = start + 2; s < end - 2; s += 9)
                    {
                        if (s + 3 > crossing - 5 && s < crossing + 5) continue;
                        Band(dash, road, s, Mathf.Min(s + 3, end - 1), -.07f, .07f, .128f, .128f, start, end);
                    }
                    Band(edge, road, start, crossing - 2, -side * (half - .15f), -side * (half - .29f), .091f, .091f);
                    Band(edge, road, crossing + 2, end, -side * (half - .15f), -side * (half - .29f), .091f, .091f);
                    // Approximate signalized crossing from the 2018 panorama; stripes follow both carriageways.
                    for (float x = -half + .32f; x < half - .3f; x += .8f)
                    {
                        float x2 = Mathf.Min(x + .4f, half - .2f);
                        float Height(float v) => .132f - Mathf.Abs(v) / half * .045f;
                        Band(cross, road, crossing - 2, crossing + 2, x, x2, Height(x), Height(x2));
                    }
                    float stop = crossing + (outbound ? -4 : 4);
                    for (float x = -half; x < half; x += .5f)
                    {
                        float x2 = Mathf.Min(x + .5f, half);
                        Band(cross, road, stop - .20f, stop + .20f, x, x2, .134f - Mathf.Abs(x) / half * .045f, .134f - Mathf.Abs(x2) / half * .045f);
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
                            points[j] = At(road, Mathf.Lerp(start, end, outbound ? t : 1 - t), offset, .14f);
                        }
                        obj.gameObject.AddComponent<CityLanePath>().SetPoints(points);
                    }
                }
            }

            var median = RadugaGroup(root, "03 · Трамвайная зона");
            var bed = new MeshBuffer(); var rails = new MeshBuffer(); var grooves = new MeshBuffer();
            var beams = new MeshBuffer(); var posts = new MeshBuffer();
            Vector3 Inner(Road r, float s) => At(r, s, (r == north ? -1 : 1) * r.Width * .5f, .074f);
            Vector3 Tram(float s, float u, float lift) => Vector3.Lerp(Inner(south, s), Inner(north, s), u) + Vector3.up * lift;
            for (float s = start; s < end; s += 2)
            {
                float t = Mathf.Min(end, s + 2);
                bed.Quad(Tram(s, 0, -.006f), Tram(s, 1, -.006f), Tram(t, 1, -.006f), Tram(t, 0, -.006f), true);
                if (!p.tramTracks) continue;
                // Rail gauge in metres; fraction adjusted to the measured space between carriageways.
                float width = Vector3.Distance(Tram(s, 0, 0), Tram(s, 1, 0));
                if (width < 3.6f) continue;
                foreach (float offset in new[] { -2.0f, -.48f, .48f, 2.0f })
                {
                    float u = .5f + offset / width;
                    Box(grooves, Tram(s, u, .005f), Tram(t, u, .005f), .20f, .006f);
                    Box(rails, Tram(s, u, .013f), Tram(t, u, .013f), .065f, .02f);
                }
            }
            AddMesh("Бетонное основание трамвая", bed, m[2], collision, physics[2], concrete, median);
            AddMesh("Канавки рельсов", grooves, m[3], false, null, rail, median);
            AddMesh("Четыре рельса", rails, m[4], false, null, steel, median);
            if (p.guardrails)
            {
                float crossing = Mathf.Clamp(p.crossing, start + 5, end - 5);
                for (float s = start; s < Mathf.Min(end, p.guardrailEnd); s += 2)
                {
                    float t = Mathf.Min(Mathf.Min(end, p.guardrailEnd), s + 2);
                    if (s < crossing + 4 && t > crossing - 4) continue;
                    foreach (float u in new[] { .04f, .96f })
                    {
                        Box(beams, Tram(s, u, .62f), Tram(t, u, .62f), .12f, .22f);
                        Box(posts, Tram(s, u, .02f) - RadugaForward * .055f,
                            Tram(s, u, .02f) + RadugaForward * .055f, .10f, .65f);
                    }
                }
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
                        Tube(wires, Tram(s, u, 5.8f), Tram(t, u, 5.8f), .018f, 5);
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
