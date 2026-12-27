using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        public readonly Dictionary<string, Transform> Props = new();
        private readonly Dictionary<Color32, MeshBuffer> details = new();
        private readonly MeshBuffer curbs = new();
        private static readonly Color32[] Facades =
        {
            new(191, 110, 82, 255), new(208, 206, 194, 255), new(214, 181, 124, 255), new(147, 177, 190, 255)
        };

        public static bool Vegetation(string kind) => kind is "Oak" or "Birch" or "Spruce" or "Pine" or "Grass" or "Bush" or "Linden" or "Poplar" or "Rowan" or "Willow" or "Lilac" or "Hedge" or "Meadow" or "Daisy" or "Fireweed";

        private CityOverrides overrides;
        public readonly Dictionary<Transform, string> Fixtures = new();

        public Transform SpawnProp(CityOverrides.Prop prop)
        {
            if (prop.kind == "@paint" || (prop.kind?.StartsWith("image-") ?? false))
                return AddPaint(prop);
            var root = Place(prop.kind, prop.position - transform.position, prop.yaw, prop.scale, prop.variant);
            if (!root)
                return null;
            Props[prop.id] = root;
            root.localRotation = prop.Rotation;
            root.localScale = prop.Size;
            CityFinish.ApplyModel(root, prop.finishes);
            if (!string.IsNullOrEmpty(prop.caption))
            {
                var text = new GameObject("Надпись");
                text.transform.SetParent(root, false);
                text.transform.localPosition = new Vector3(0, .5f, -.08f);
                var label = text.AddComponent<TextMesh>();
                label.text = prop.caption;
                label.anchor = TextAnchor.MiddleCenter;
                label.fontSize = 64;
                label.characterSize = Mathf.Min(.095f, .72f / Mathf.Max(1, prop.caption.Length));
                label.color = prop.tint;
            }
            return root;
        }

        private Transform AddPaint(CityOverrides.Prop prop)
        {
            var surface = GameObject.CreatePrimitive(PrimitiveType.Quad);
            surface.name = "Декаль";
            surface.hideFlags = HideFlags.DontSave | HideFlags.NotEditable;
            var t = surface.transform;
            t.SetParent(transform, false);
            t.SetPositionAndRotation(prop.position, prop.Rotation);
            t.localScale = prop.Size;
            surface.GetComponent<Collider>().enabled = !Application.isPlaying;
            var renderer = surface.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = Resources.Load<Material>("StreetOverlay");
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var block = new MaterialPropertyBlock();
            block.SetColor("_Tint", prop.tint);
            block.SetFloat("_Style", prop.paintStyle);
            block.SetFloat("_Soft", prop.soft);
            var entry = overrides.library.Find(x => x.kind == prop.kind);
            if (entry?.texture)
                block.SetTexture("_MainTex", entry.texture);
            renderer.SetPropertyBlock(block);
            Props[prop.id] = t;
            return t;
        }

        private Transform Place(string kind, Vector3 local, float yaw, float size = 1, string variant = null)
        {
            var prefab = overrides ? overrides.Resolve(kind, variant) : null;
            if (!prefab && !string.IsNullOrEmpty(variant))
                prefab = Resources.Load<GameObject>("StreetVariants/" + variant);
            if (!prefab)
                prefab = Resources.Load<GameObject>("Street/" + kind);
            if (!prefab)
                return null;
            var root = new GameObject(kind) { hideFlags = HideFlags.DontSave | HideFlags.NotEditable }.transform;
            root.SetParent(transform, false);
            root.SetLocalPositionAndRotation(local, Quaternion.Euler(0, yaw, 0));
            root.localScale = Vector3.one * size;
            var visual = Instantiate(prefab, root, false);
            var renderers = visual.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0)
                return root;
            var bounds = renderers[0].bounds;
            foreach (var renderer in renderers)
                bounds.Encapsulate(renderer.bounds);
            visual.transform.position += Vector3.up * (root.position.y - bounds.min.y);
            if ((!Application.isPlaying || kind is not ("Grass" or "Bush" or "Meadow" or "Daisy" or "Fireweed" or "Lilac")) && !visual.GetComponentInChildren<Collider>())
            {
                var collider = root.gameObject.AddComponent<BoxCollider>();
                var box = new Bounds();
                bool first = true;
                foreach (var renderer in renderers)
                {
                    var b = renderer.localBounds;
                    var m = root.worldToLocalMatrix * renderer.localToWorldMatrix;
                    for (int i = 0; i < 8; i++)
                    {
                        var v = m.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                        if (first)
                            box = new Bounds(v, Vector3.zero);
                        box.Encapsulate(v);
                        first = false;
                    }
                }
                collider.center = box.center;
                collider.size = Vector3.Max(box.size, Vector3.one * .015f);
                if (string.IsNullOrEmpty(variant) && (kind is "Oak" or "Birch" or "Spruce" or "Pine" or "Linden" or "Poplar" or "Rowan" or "Willow" or "Lamp"))
                {
                    collider.center = new Vector3(0, collider.size.y * .5f, 0);
                    collider.size = new Vector3(.35f, collider.size.y, .35f);
                }
            }
            if (Vegetation(kind))
            {
                var lod = root.gameObject.AddComponent<LODGroup>();
                lod.SetLODs(new[] { new LOD(kind == "Grass" ? .012f : .009f, renderers) });
                lod.RecalculateBounds();
            }
            return root;
        }

        private MeshBuffer Detail(Color32 color)
        {
            if (!details.TryGetValue(color, out var buffer))
                details[color] = buffer = new MeshBuffer();
            return buffer;
        }

        private void FinishDetails(Material[] materials)
        {
            foreach (var pair in details)
            {
                if (pair.Value.Vertices.Count == 0)
                    continue;
                bool wall = System.Array.IndexOf(Facades, pair.Key) >= 0;
                AddMesh(wall ? "Фасады" : "Детали", pair.Value, materials[5], wall);
                var renderer = transform.GetChild(transform.childCount - 1).GetComponent<Renderer>();
                var block = MaterialProperties(materials[5]);
                block.SetColor("_BaseColor", pair.Key);
                renderer.SetPropertyBlock(block);
            }
            details.Clear();
        }

        private void Decorate(House house, CityOverrides.Building edit, Vector3 origin, Quaternion rotation)
        {
            if (!edit.windows && !edit.balconies && !edit.entrances)
                return;
            int floors = Mathf.Clamp(edit.floors > 0 ? edit.floors : Mathf.RoundToInt(house.Height / 3), 1, 80);
            float level = house.Height / floors;
            var glass = Detail(new Color32(56, 83, 106, 255));
            var trim = Detail(new Color32(238, 232, 213, 255));
            var door = Detail(new Color32(51, 65, 66, 255));
            var ring = house.Rings[0];
            float longest = 0;
            int entrance = 0;
            for (int i = 0; i < ring.Length; i++)
            {
                float distance = Vector2.Distance(ring[i], ring[(i + 1) % ring.Length]);
                if (distance > longest)
                {
                    longest = distance;
                    entrance = i;
                }
            }
            Vector3 At(Vector2 v) => origin + rotation * new Vector3(v.x, 0, v.y);
            for (int i = 0; i < ring.Length; i++)
            {
                Vector3 a = At(ring[i]), edge = At(ring[(i + 1) % ring.Length]) - a;
                int columns = Mathf.Min(200, Mathf.FloorToInt(edge.magnitude / 3));
                if (columns == 0)
                    continue;
                var along = edge.normalized;
                var outwards = Vector3.Cross(Vector3.up, along);
                void Panel(MeshBuffer mesh, Vector3 center, float width, float height, float depth)
                {
                    var p = center + outwards * depth - along * (width / 2);
                    var up = Vector3.up * height;
                    mesh.Quad(p, p + up, p + up + along * width, p + along * width);
                }
                for (int c = 0; c < columns; c++)
                    for (int f = 0; f < floors; f++)
                    {
                        var p = a + edge * ((c + .5f) / columns) + Vector3.up * (level * f);
                        if (edit.entrances && f == 0 && i == entrance && c % 5 == columns % 5 / 2)
                        {
                            Panel(trim, p, 2, 2.55f, .06f);
                            Panel(door, p, 1.65f, 2.3f, .09f);
                            var top = p + Vector3.up * 2.6f - along * 1.25f;
                            trim.Quad(top, top + along * 2.5f, top + along * 2.5f + outwards * 1.6f, top + outwards * 1.6f, true);
                            continue;
                        }
                        if (edit.windows)
                        {
                            Panel(trim, p + Vector3.up * (level * .25f), 1.75f, level * .56f, .04f);
                            for (int side = -1; side <= 1; side += 2)
                                Panel(glass, p + Vector3.up * (level * .28f) + along * (side * .41f), .75f, level * .49f, .07f);
                        }
                        if (edit.balconies && f > 0 && c % 3 == 1)
                        {
                            Panel(trim, p, 2.6f, 1, 1);
                            var start = p - along * 1.3f;
                            trim.Quad(start, start + outwards, start + outwards + along * 2.6f, start + along * 2.6f, true);
                            foreach (var side in new[] { start, start + along * 2.6f })
                            {
                                var v = side == start ? outwards : -outwards;
                                var b = side == start ? side : side + outwards;
                                trim.Quad(b, b + Vector3.up, b + Vector3.up + v, b + v);
                            }
                        }
                    }
            }
        }

        private static bool BuildRoof(House house, MeshBuffer roofs, Vector3 origin, Quaternion rotation)
        {
            var ring = house.Rings[0];
            if (house.Rings.Count != 1 || !house.Contains(Vector2.zero))
                return false;
            for (int i = 0; i < ring.Length; i++)
            {
                var a = ring[i];
                var b = ring[(i + 1) % ring.Length];
                if (a.x * b.y - b.x * a.y <= 0)
                    return false;
            }
            Vector3 At(Vector2 p) => origin + rotation * new Vector3(p.x, house.Height, p.y);
            for (int i = 0; i < ring.Length; i++)
                roofs.Triangle(At(ring[i]), At(ring[(i + 1) % ring.Length]), origin + Vector3.up * (house.Height + 2.5f), true);
            return true;
        }

        private static Vector3[] SmoothPath(Vector3[] points)
        {
            if (points.Length < 3)
                return points;
            var result = new List<Vector3> { points[0] };
            for (int i = 1; i < points.Length - 1; i++)
            {
                var a = Vector3.Lerp(points[i], points[i - 1], .25f);
                var b = Vector3.Lerp(points[i], points[i + 1], .25f);
                for (int j = 0; j <= 6; j++)
                {
                    float t = j / 6f;
                    result.Add(Vector3.Lerp(Vector3.Lerp(a, points[i], t), Vector3.Lerp(points[i], b, t), t));
                }
            }
            result.Add(points[^1]);
            return result.ToArray();
        }

        private List<(float start, float end)> Junctions(Road road, Vector3[] path)
        {
            static float Cross(Vector3 a, Vector3 b) => a.x * b.z - a.z * b.x;
            var gaps = new List<(float start, float end)>();
            float at = 0;
            for (int i = 1; i < path.Length; i++)
            {
                var a = path[i - 1];
                var v = path[i] - a;
                float length = v.magnitude;
                foreach (var other in Roads)
                {
                    if (other == road || other.Kind == 0)
                        continue;
                    var route = other.Route;
                    for (int j = 1; j < route.Length; j++)
                    {
                        var b = route[j - 1];
                        var w = route[j] - b;
                        float det = Cross(v, w);
                        if (Mathf.Abs(det) < .0001f)
                            continue;
                        float t = Cross(b - a, w) / det, u = Cross(b - a, v) / det;
                        if (t < -.0001f || t > 1.0001f || u < -.0001f || u > 1.0001f)
                            continue;
                        if (Mathf.Abs((a + t * v - b - u * w).y) > .3f)
                            continue;
                        float sin = Mathf.Abs(det) / (length * w.magnitude);
                        float radius = (other.Width * .5f + .35f) / Mathf.Max(.35f, sin);
                        float center = at + t * length;
                        gaps.Add((center - radius, center + radius));
                    }
                }
                at += length;
            }
            gaps.Sort((a, b) => a.start.CompareTo(b.start));
            return gaps;
        }

        // Slice the original polyline in metres, keeping its bends between junctions.
        private static IEnumerable<Vector3[]> OpenSpans(Vector3[] path, List<(float start, float end)> gaps)
        {
            if (gaps.Count == 0)
            {
                yield return path;
                yield break;
            }
            float from = 0;
            for (int i = 0; i <= gaps.Count; i++)
            {
                float to = i < gaps.Count ? gaps[i].start : float.PositiveInfinity;
                if (to > from)
                {
                    var span = new List<Vector3>();
                    float at = 0;
                    for (int j = 1; j < path.Length && at < to; j++)
                    {
                        var a = path[j - 1];
                        var v = path[j] - a;
                        float next = at + v.magnitude;
                        if (next > from && next > at)
                        {
                            if (span.Count == 0)
                                span.Add(a + v.normalized * Mathf.Max(0, from - at));
                            span.Add(a + v.normalized * (Mathf.Min(next, to) - at));
                        }
                        at = next;
                    }
                    if (span.Count > 1)
                        yield return span.ToArray();
                }
                if (i < gaps.Count)
                    from = Mathf.Max(from, gaps[i].end);
            }
        }

        private void RoadEdges(Road road, Vector3[] path, MeshBuffer walks, MeshBuffer lines)
        {
            var style = road.Profile;
            float half = road.Width * .5f;
            float left = style.left, right = style.right;
            if (left > 0)
                Strip(walks, path, left / 2, .055f, half + left / 2);
            if (right > 0)
                Strip(walks, path, right / 2, .055f, -half - right / 2);
            if (style.curbs)
                foreach (int side in new[] { -1, 1 })
                {
                    float edge = side * half;
                    Strip(curbs, path, .09f, .19f, edge);
                    for (int i = 1; i < path.Length; i++)
                    {
                        var v = Vector3.Cross(path[i] - path[i - 1], Vector3.up).normalized;
                        var a = path[i - 1] + v * (edge - side * .09f);
                        var b = path[i] + v * (edge - side * .09f);
                        curbs.Quad(a, b, b + Vector3.up * .19f, a + Vector3.up * .19f);
                        curbs.Quad(b, a, a + Vector3.up * .19f, b + Vector3.up * .19f);
                    }
                }
            if (style.markings)
                for (int lane = 1; lane < style.lanes; lane++)
                    Strip(lines, path, .055f, .095f, road.Width * lane / style.lanes - half);
        }

        private void ProfileRoad(Road road, MeshBuffer walks, MeshBuffer streets, MeshBuffer lines)
        {
            var indexes = new Dictionary<string, int>();
            void Fixture(string kind, Vector3 position, float angle)
            {
                indexes.TryGetValue(kind, out int index);
                indexes[kind] = index + 1;
                string key = $"{Cell.x}/{Cell.y}/{road.Id}/{kind}/{index}";
                if (overrides && overrides.props.Exists(p => p.roadSource == key))
                    return;
                var item = Place(kind, position, angle);
                if (item)
                    Fixtures[item] = key;
            }
            var style = road.Profile;
            var path = road.Route;
            float half = road.Width / 2;
            if (road.Kind == 0)
            {
                Strip(walks, path, half, .04f);
                return;
            }
            Strip(streets, path, half, .075f);
            float left = style.left, right = style.right;
            var gaps = Junctions(road, path);
            foreach (var span in OpenSpans(path, gaps))
                RoadEdges(road, span, walks, lines);
            bool AtJunction(float distance) => gaps.Exists(g => distance >= g.start && distance <= g.end);
            float length = 0;
            for (int i = 1; i < path.Length; i++)
                length += Vector3.Distance(path[i - 1], path[i]);
            float travelled = 0, nextLamp = 4, nextFence = 1;
            float crossing = length * style.crossingAt;
            for (int i = 1; i < path.Length; i++)
            {
                var start = path[i - 1];
                var delta = path[i] - start;
                if (delta.sqrMagnitude < .0001f)
                    continue;
                var forward = delta.normalized;
                var side = Vector3.Cross(forward, Vector3.up).normalized;
                float yaw = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg;
                float end = travelled + delta.magnitude;
                Vector3 Point(float distance, float offset) => start + forward * (distance - travelled) + side * offset;
                if (style.lamps)
                    for (; nextLamp < end; nextLamp += 28)
                        if (!AtJunction(nextLamp))
                            Fixture("Lamp", Point(nextLamp, half + Mathf.Max(.45f, left * .55f)), yaw - 90);
                if (style.fences)
                    for (; nextFence < end; nextFence += 2)
                        if (!AtJunction(nextFence) && (!style.crossing || Mathf.Abs(nextFence - crossing) > 2.6f))
                            Fixture("Fence", Point(nextFence, -half - .35f), yaw + 90);
                if (travelled <= crossing && crossing < end)
                {
                    if (style.crossing)
                        for (float j = -half + .25f; j < half - .4f; j += .95f)
                        {
                            var a = Point(crossing, j) + Vector3.up * .11f;
                            lines.Quad(a - forward * 1.6f, a + forward * 1.6f, a + forward * 1.6f + side * .48f, a - forward * 1.6f + side * .48f, true);
                        }
                    if (style.signal)
                        Fixture("Signal", Point(crossing - 2.5f, -half - .7f), yaw);
                    if (style.sign)
                        Fixture("Sign", Point(crossing + 3, half + .65f), yaw + 180);
                    if (style.stop)
                        Fixture("Stop", Point(crossing + 6, -half - right - 1), yaw - 90);
                    if (style.parking)
                    {
                        var p = Point(crossing, half) + Vector3.up * .08f;
                        streets.Quad(p - forward * 9, p + forward * 9, p + forward * 6 + side * 2.6f, p - forward * 6 + side * 2.6f, true);
                    }
                }
                travelled = end;
            }
        }
    }
}
