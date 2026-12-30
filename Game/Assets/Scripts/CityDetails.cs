using System.Collections.Generic;
using System.Linq;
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

        public static bool Lawn(string kind) => kind is "LawnBlue" or "LawnFine" or "LawnFresh";
        public static bool FieldGrass(string kind) => kind is "FieldFescue" or "FieldTimothy" or "FieldReed";
        public static bool TallPine(string kind) => kind is "PineForest" or "PineWide" or "PineOld";
        private static bool Tree(string kind) => CityApprovedPool.Tree(kind) || TallPine(kind) ||
            kind is "Oak" or "Birch" or "Spruce" or "Pine" or "Linden" or "Poplar" or "Rowan" or "Willow";
        public static bool Vegetation(string kind) => CityApprovedPool.Plant(kind) || Lawn(kind) || FieldGrass(kind) || Tree(kind) ||
            kind is "Grass" or "Bush" or "Lilac" or "Hedge" or "Meadow" or "Daisy" or "Fireweed";

        private CityOverrides overrides;
        public readonly Dictionary<Transform, string> Fixtures = new();

        public Transform SpawnProp(CityOverrides.Prop prop)
        {
            if (prop.kind == "@paint" || (prop.kind?.StartsWith("image-") ?? false))
                return AddPaint(prop);
            if ((Lawn(prop.kind) || FieldGrass(prop.kind) || Tree(prop.kind))
                && string.IsNullOrEmpty(prop.variant) && string.IsNullOrEmpty(prop.caption)
                && prop.finishes is not { Length: > 0 })
                return SpawnPlantInstance(prop);
            var root = Place(prop.kind, prop.position - transform.position, prop.yaw, prop.scale, prop.variant);
            if (!root)
                return null;
            Props[prop.id] = root;
            root.localRotation = prop.Rotation;
            root.localScale = prop.Size;
            CityRoadSurfaceMaterials.ScaleKitSurface(root,prop);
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
            block.SetFloat("_FloorTileMetres", prop.floorTileMetres);
            block.SetVector("_FloorOrigin", prop.floorOrigin);
            var entry = overrides.library.Find(x => x.kind == prop.kind);
            if (entry?.texture)
                block.SetTexture("_MainTex", entry.texture);
            renderer.SetPropertyBlock(block);
            Props[prop.id] = t;
            return t;
        }

        private MaterialPropertyBlock plantInstance;
        private readonly Dictionary<string, GameObject> plantModels = new();
        private readonly Dictionary<GameObject, Bounds> plantBoxes = new();
        private HashSet<string> replacedFixtures;

        private Transform Place(string kind, Vector3 local, float yaw, float size = 1, string variant = null)
        {
            bool plant = Vegetation(kind) && string.IsNullOrEmpty(variant);
            GameObject prefab = null;
            if (plant) plantModels.TryGetValue(kind, out prefab);
            if (!prefab)
                prefab = overrides ? overrides.Resolve(kind, variant) : CityRoadKit.IsProp(kind) ? Resources.Load<GameObject>(kind) : null;
            if (!prefab && !string.IsNullOrEmpty(variant))
                prefab = Resources.Load<GameObject>("StreetVariants/" + variant);
            if (!prefab)
                prefab = Resources.Load<GameObject>("Street/" + kind);
            if (!prefab)
                return null;
            if (plant) plantModels[kind] = prefab;
            var root = new GameObject(kind) { hideFlags = HideFlags.DontSave | HideFlags.NotEditable }.transform;
            root.SetParent(transform, false);
            root.SetLocalPositionAndRotation(local, Quaternion.Euler(0, yaw, 0));
            root.localScale = Vector3.one * size;
            var visual = Instantiate(prefab, root, false);
            // RoadKit surfaces extend below their pivot. Preserve prefab colliders,
            // including deliberately non-solid paint and overhead wires.
            if (CityRoadKit.IsProp(kind) && string.IsNullOrEmpty(variant))
            {
                var layer=CityRoadKit.SurfaceLayer(kind);
                if(layer!=0&&groundClearProtectedMeshes!=null)
                    foreach(var part in visual.GetComponentsInChildren<MeshFilter>())
                        RegisterGround(part,part.name.StartsWith("Разметка",System.StringComparison.Ordinal)?CityGroundClearance.Layer.Markings:layer);
                if (CityRoadKit.IsDeck(kind))
                    visual.transform.localPosition += Vector3.up * .08f;
                else if (kind is "RoadKit/Gutter" or "RoadKit/RailGroove")
                    visual.transform.localPosition += Vector3.up * .004f;
                return root;
            }
            // The approved templates have an exact ground pivot, authored near/far LOD,
            // a lightweight trunk (tree) and/or a walkable box (surface).
            // Do not add a competing LODGroup, re-align their pivot or create a crown collider.
            if (string.IsNullOrEmpty(variant) && CityApprovedPool.TryEntry(kind,out var approved))
            {
                if (approved.Step>0 && visual.TryGetComponent<MeshFilter>(out var slab))
                    RegisterGround(slab,CityGroundClearance.Layer.Walks);
                if (approved.Plant)
                {
                    // In game shrubs do not block movement. In Edit mode preserve picking.
                    if (!Application.isPlaying && !approved.Tree)
                    {
                        var pick=root.gameObject.AddComponent<BoxCollider>();
                        pick.center=Vector3.up*(approved.Height*.5f);
                        pick.size=new Vector3(approved.Radius,approved.Height,approved.Radius);
                    }
                    if (SystemInfo.supportsInstancing)
                    {
                        if (plantInstance == null) {plantInstance=new MaterialPropertyBlock();plantInstance.SetFloat("_PlantInstance",1f);}
                        foreach(var r in visual.GetComponentsInChildren<Renderer>())
                            if(r.sharedMaterials.All(m=>m&&m.enableInstancing))r.SetPropertyBlock(plantInstance);
                    }
                }
                return root;
            }
            var renderers = visual.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0)
                return root;
            var bounds = renderers[0].bounds;
            foreach (var renderer in renderers)
                bounds.Encapsulate(renderer.bounds);
            visual.transform.position += Vector3.up * (root.position.y - bounds.min.y);
            if ((!Application.isPlaying || (!Lawn(kind) && !FieldGrass(kind) && kind is not ("Grass" or "Bush" or "Meadow" or "Daisy" or "Fireweed" or "Lilac"))) && !visual.GetComponentInChildren<Collider>())
            {
                var collider = root.gameObject.AddComponent<BoxCollider>();
                // The box is local to the root, independent of the brush yaw and scale.
                if (!plant || !plantBoxes.TryGetValue(prefab, out var box))
                {
                    box = LocalBox(root, renderers);
                    if (plant) plantBoxes[prefab] = box;
                }
                collider.center = box.center;
                collider.size = Vector3.Max(box.size, Vector3.one * .015f);
                if (string.IsNullOrEmpty(variant) && (Tree(kind) || kind == "Lamp"))
                {
                    collider.center = new Vector3(0, collider.size.y * .5f, 0);
                    float width = TallPine(kind) ? .55f : .35f;
                    collider.size = new Vector3(width, collider.size.y, width);
                }
            }
            if (plant && (Lawn(kind) || FieldGrass(kind) || Tree(kind)) && SystemInfo.supportsInstancing)
            {
                // A renderer block opts repeated plants out of the SRP Batcher.
                // Keep Lit inputs untouched so identical meshes can use GPU instancing.
                if (plantInstance == null)
                {
                    plantInstance = new MaterialPropertyBlock();
                    plantInstance.SetFloat("_PlantInstance", 1f);
                }
                foreach (var renderer in renderers)
                    if (renderer.sharedMaterial && renderer.sharedMaterial.enableInstancing && !renderer.HasPropertyBlock())
                        renderer.SetPropertyBlock(plantInstance);
            }
            if (Vegetation(kind))
            {
                var lod = root.gameObject.AddComponent<LODGroup>();
                lod.SetLODs(new[] { new LOD(Lawn(kind) ? .055f : FieldGrass(kind) ? .04f : kind == "Grass" ? .012f : .009f, renderers) });
                lod.RecalculateBounds();
            }
            return root;
        }

        private static Bounds LocalBox(Transform root, Renderer[] renderers)
        {
            var box = new Bounds();
            bool first = true;
            var inverse = root.worldToLocalMatrix;
            foreach (var renderer in renderers)
            {
                var b = renderer.localBounds;
                var m = inverse * renderer.localToWorldMatrix;
                for (int i = 0; i < 8; i++)
                {
                    var v = m.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents,
                        new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                    if (first) box = new Bounds(v, Vector3.zero);
                    else box.Encapsulate(v);
                    first = false;
                }
            }
            return box;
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
            static bool AtEnd(Vector3[] route, int segment, Vector3 hit) =>
                (segment == 1 && (hit-route[0]).sqrMagnitude < .000001f) ||
                (segment == route.Length-1 && (hit-route[^1]).sqrMagnitude < .000001f);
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
                        // Rounding at a tangent seam must not cut a gap in the curbs.
                        if (sin < .014f && AtEnd(path, i, a + t*v) && AtEnd(route, j, b + u*w)) continue;
                        if (AtEnd(path, i, a + t*v) && AtEnd(route, j, b + u*w) && Route10Continuation(road, other, a+t*v)) continue;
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

        // A portable cross-section of Shakhterov. The surveyed junctions stay in their source cells.
        private readonly MeshBuffer avenueGrass = new(), avenueGrooves = new(), avenueSteel = new(), avenueWires = new();
        private readonly MeshBuffer avenueBeam = new(), avenueBed = new(), avenueGutter = new();

        private void FinishAvenues(Material[] palette, bool collision, PhysicsMaterial asphalt)
        {
            AddMesh("Ограждение проспекта", avenueBeam, palette[4], collision, asphalt, CityRoadKit.Tint(CityRoadKit.Style.Steel), transform);
            AddMesh("Трамвайное основание", avenueBed, palette[2], collision, asphalt, CityRoadKit.Tint(CityRoadKit.Style.Concrete), transform);
            AddMesh("Водоотводная кромка", avenueGutter, palette[2], false, null, CityRoadKit.Tint(CityRoadKit.Style.Concrete) * .75f, transform);
            AddMesh("Газон проспекта", avenueGrass, palette[0], collision);
            AddMesh("Канавки рельсов", avenueGrooves, palette[3], false, null, new Color(.22f,.22f,.21f), transform);
            AddMesh("Рельсы", avenueSteel, palette[4], false, null, new Color(.55f,.57f,.59f), transform);
            AddMesh("Контактная сеть", avenueWires, palette[3], false, null, new Color(.17f,.18f,.18f), transform);
            FinishCustomCurbs(palette,collision,asphalt);
        }

#if UNITY_EDITOR
        internal void BuildRoadSample(Road road, Material[] palette)
        {
            var walks = new MeshBuffer();
            var asphalt = new MeshBuffer();
            var paint = new MeshBuffer();
            RenderRoad(road, walks, asphalt, paint);
            FinishAvenues(palette, false, null);
            AddMesh("Бордюры", curbs, palette[2], false, tint: CityRoadKit.Tint(CityRoadKit.Style.Concrete));
            AddMesh("Тротуары и дорожки", walks, palette[2], false);
            AddMesh("Дорожное полотно", asphalt, palette[3], false, tint: CityRoadKit.Tint(CityRoadKit.Style.Asphalt));
            AddMesh("Разметка", paint, palette[4], false, tint: CityRoadKit.Tint(CityRoadKit.Style.Paint));
        }
#endif

        private void AvenueSurface(Vector3[] path, float half, float edge, MeshBuffer streets)
        {
            Strip(avenueBed, path, edge, .068f);
            foreach (int side in new[] { -1, 1 })
            {
                Strip(streets, path, (half - edge) / 2, .075f, side * (half + edge) / 2);
                foreach (float offset in new[] { .48f, 2f })
                {
                    Strip(avenueGrooves, path, .09f, .08f, side * offset);
                    Strip(avenueSteel, path, .0325f, .103f, side * offset);
                }
                for (int i = 1; i < path.Length; i++)
                {
                    var offset = Vector3.Cross(path[i] - path[i-1], Vector3.up).normalized * (1.24f * side) + Vector3.up * 5.8f;
                    Tube(avenueWires, path[i-1] + offset, path[i] + offset, .017f, 5);
                }
            }
        }

        private static void LaneDivider(MeshBuffer lines, Vector3[] path, float offset, bool dashed)
        {
            if (!dashed) { Strip(lines, path, .055f, .095f, offset); return; }
            float travelled = 0;
            for (int i = 1; i < path.Length; i++)
            {
                var delta = path[i] - path[i-1];
                var forward = delta.normalized;
                var side = Vector3.Cross(forward, Vector3.up);
                float end = travelled + delta.magnitude;
                for (float at = Mathf.Floor(travelled / 9) * 9; at < end; at += 9)
                {
                    float from = Mathf.Max(at, travelled), to = Mathf.Min(at + 3, end);
                    if (to <= from) continue;
                    var a = path[i-1] + forward * (from - travelled) + side * offset + Vector3.up * .095f;
                    var b = a + forward * (to - from);
                    var w = side * .07f;
                    lines.Quad(a-w, a+w, b+w, b-w, true);
                }
                travelled = end;
            }
        }

        private void AvenueGuard(Vector3[] path, float offset)
        {
            float post = 0;
            for (int i = 1; i < path.Length; i++)
            {
                var delta = path[i] - path[i-1];
                var forward = delta.normalized;
                var start = path[i-1] + Vector3.Cross(forward, Vector3.up) * offset;
                var beam = start + Vector3.up * .62f;
                Box(avenueBeam, beam, beam + delta, .12f, .22f);
                for (; post < delta.magnitude; post += 2)
                {
                    var center = start + forward * post;
                    Box(avenueBeam, center - forward * .055f, center + forward * .055f, .1f, .65f);
                }
                post -= delta.magnitude;
            }
        }

        private void RoadEdges(Road road, Vector3[] path, MeshBuffer walks, MeshBuffer lines, bool geometry=true, bool paint=true, int geometrySide=0, float spanStart=0, float totalLength=0)
        {
            var style = road.Profile;
            float half = road.Width * .5f;
            float left = style.left, right = style.right;
            float verge = style.Boulevard ? style.verge : 0;
            float lip = style.Boulevard && style.curbs ? .18f : 0;
            float curbHeight = style.Boulevard ? .23f : .19f;
            bool Allowed(int sign)=>geometrySide==0||geometrySide==sign;
            if (geometry)
            {
            if (verge > 0)
                foreach (int sign in new[] { -1, 1 })
                {
                    if (!Allowed(sign) || style.CustomCurbs(sign) || (style.carriageway && sign > 0)) continue;
                    Strip(avenueGrass, path, verge / 2, .19f, sign * (half + lip + verge / 2));
                    Strip(avenueGutter, path, .14f, .081f, sign * (half - .14f));
                }
            if (left > 0 && Allowed(1) && !style.CustomCurbs(1))
                Strip(walks, path, left / 2, style.Boulevard ? .2f : .055f, half + (style.carriageway ? 0 : lip + verge) + left / 2);
            if (right > 0 && Allowed(-1) && !style.CustomCurbs(-1))
                Strip(walks, path, right / 2, style.Boulevard ? .2f : .055f, -half - lip - verge - right / 2);
            if (style.curbs)
                foreach (int side in new[] { -1, 1 })
                {
                    if (!Allowed(side) || style.CustomCurbs(side) || (style.carriageway && side > 0)) continue;
                    float edge = side * (half + lip * .5f);
                    Strip(curbs, path, .09f, curbHeight, edge);
                    for (int i = 1; i < path.Length; i++)
                    {
                        var v = Vector3.Cross(path[i] - path[i - 1], Vector3.up).normalized;
                        var a = path[i - 1] + v * (edge - side * .09f);
                        var b = path[i] + v * (edge - side * .09f);
                        curbs.Quad(a, b, b + Vector3.up * curbHeight, a + Vector3.up * curbHeight);
                        curbs.Quad(b, a, a + Vector3.up * curbHeight, b + Vector3.up * curbHeight);
                    }
                }
            foreach(int side in new[]{-1,1})if(Allowed(side)&&style.CustomCurbs(side))
                CustomCurbEdge(road,path,walks,side,spanStart,totalLength);
            if (style.guardrail && style.Boulevard)
            {
                if (style.carriageway) { if(Allowed(1))AvenueGuard(path, half + .2f); }
                else
                {
                    if(Allowed(1))AvenueGuard(path, style.BedWidth / 2 - .2f);
                    if(Allowed(-1))AvenueGuard(path, -style.BedWidth / 2 + .2f);
                }
            }
            }
            if (!paint || !style.markings) return;
            if (style.carriageway) Strip(lines, path, .07f, .095f, half - .22f);
            float median = style.avenue ? style.BedWidth : 0;
            if (style.avenue)
                foreach (int sign in new[] { -1, 1 })
                    Strip(lines, path, .07f, .095f, sign * (median / 2 + .22f));
            for (int lane = 1; lane < style.lanes; lane++)
            {
                if (style.avenue && lane * 2 == style.lanes) continue;
                float offset = (road.Width - median) * lane / style.lanes - half;
                if (lane * 2 > style.lanes) offset += median;
                LaneDivider(lines, path, offset, style.dashed);
            }
        }

        private void ProfileRoad(Road road, MeshBuffer walks, MeshBuffer streets, MeshBuffer lines)
        {
            var indexes = new Dictionary<string, int>();
            void Fixture(string kind, Vector3 position, float angle)
            {
                indexes.TryGetValue(kind, out int index);
                indexes[kind] = index + 1;
                string key = $"{Cell.x}/{Cell.y}/{road.Id}/{kind}/{index}";
                if (overrides && replacedFixtures == null)
                {
                    replacedFixtures = new HashSet<string>();
                    foreach (var p in overrides.props)
                        if (!string.IsNullOrEmpty(p.roadSource)) replacedFixtures.Add(p.roadSource);
                }
                if (replacedFixtures != null && replacedFixtures.Contains(key))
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
            if (style.avenue) AvenueSurface(path, half, style.BedWidth * .5f, streets);
            else Strip(streets, path, half, .075f);
            Route10JoinFill(road, streets);
            Route10StationCorners(road, streets);
            Route10GaugeInfill(road, streets);
            Route10LeninaConflict(road, streets);
            Route10LeninaStopBars(road, lines);
            float left = style.left, right = style.right;
            var gaps = Junctions(road, path);
            if (style.guardrail && style.crossing)
            {
                float distance = 0;
                for (int i = 1; i < path.Length; i++) distance += Vector3.Distance(path[i-1], path[i]);
                distance *= style.crossingAt;
                gaps.Add((distance - 4, distance + 4));
                gaps.Sort((a,b) => a.start.CompareTo(b.start));
            }
            Route10CrossingGaps(road,path,gaps);
            var paintGaps=Route10WithApproach(Route10PaintGaps(road,path,gaps),Route10PairApproach(road,path,0));
            var sidePlus=Route10PairApproach(road,path,1);var sideMinus=Route10PairApproach(road,path,-1);
            if(style.HasCustomCurbs)
            {
                // Preserve both original junction/stop gaps and absolute arc-length
                // stationing when applying a local curb interval (even on a curved road).
                var stations=LogovoeDistances(path);float total=stations[^1];
                void Edges(List<(float start,float end)> open,int side)
                {
                    foreach(var span in LogovoeOpen(total,open))
                    {
                        var piece=LogovoeSlice(path,stations,span.start,span.end);
                        if(piece.Length>=2)RoadEdges(road,piece,walks,lines,true,false,side,span.start,total);
                    }
                }
                Edges(Route10WithApproach(gaps,sidePlus),1);
                Edges(Route10WithApproach(gaps,sideMinus),-1);
                foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);
            }
            else if(sidePlus.Count==0&&sideMinus.Count==0)
            {
                foreach(var span in OpenSpans(path,gaps))RoadEdges(road,span,walks,lines,true,paintGaps==gaps);
                if(paintGaps!=gaps)foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);
            }
            else
            {
                foreach(var span in OpenSpans(path,Route10WithApproach(gaps,sidePlus)))RoadEdges(road,span,walks,lines,true,false,1);
                foreach(var span in OpenSpans(path,Route10WithApproach(gaps,sideMinus)))RoadEdges(road,span,walks,lines,true,false,-1);
                foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);
            }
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
                    for (; nextLamp < end; nextLamp += style.Boulevard ? 40 : 28)
                        if (!AtJunction(nextLamp))
                        {
                            if (style.avenue)
                            {
                                var a = Point(nextLamp, half + .8f);
                                var b = Point(nextLamp, -half - .8f);
                                Fixture("RoadKit/Lamp", a, yaw);
                                Fixture("RoadKit/Lamp", b, yaw + 180);
                                Tube(avenueWires, a + Vector3.up * 5.8f, b + Vector3.up * 5.8f, .018f, 5);
                            }
                            else if (style.carriageway) Fixture("RoadKit/Lamp", Point(nextLamp, -half - .8f), yaw);
                            else Fixture("Lamp", Point(nextLamp, half + Mathf.Max(.45f, left * .55f)), yaw - 90);
                        }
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
        // Route №10: exact same-name, equal-lane OSM continuations. Never affect other road profiles.
        private sealed class Route10Join
        {
            public readonly string a,b; public readonly Vector2Int cell; public readonly Vector2 xz,dirA,dirB; public readonly float width; public readonly int lanes; public readonly bool oneWay; public readonly int endA,endB; public readonly Vector2[] fill;
            public Route10Join(string a,string b,int cx,int cz,float x,float z,float width,int lanes,bool oneWay,int endA,int endB,float ax,float az,float bx,float bz,params Vector2[] fill) { this.a=a;this.b=b;cell=new(cx,cz);xz=new(x,z);this.width=width;this.lanes=lanes;this.oneWay=oneWay;this.endA=endA;this.endB=endB;dirA=new(ax,az);dirB=new(bx,bz);this.fill=fill; }
        }
        private static readonly Route10Join[] route10Joins = {
            new("332830229504","295962730496",-3,-5,-2794.7980f,-4764.3180f,12.0000f,4,true,-1,0,0.0255f,0.9997f,0.0296f,-0.9996f,new Vector2(-2794.7980f,-4764.3180f),new Vector2(-2800.7960f,-4764.1650f),new Vector2(-2800.7950f,-4764.4960f)),
            new("332830229504","769596689408",-3,-5,-2793.8240f,-4724.1980f,12.0000f,4,true,0,-1,-0.0242f,-0.9997f,0.4188f,0.9081f),
            new("1363123831808","1523276628992",-3,-5,-2790.6180f,-4521.4290f,9.7500f,3,true,-1,0,-0.0164f,0.9999f,0.0126f,-0.9999f),
            new("625698149376","769596689408",-3,-5,-2788.9360f,-4713.6000f,12.0000f,4,true,-1,0,-0.0267f,0.9996f,-0.4188f,-0.9081f),
            new("1523276630016","53283414016",-3,-5,-2781.2600f,-4433.0960f,9.7500f,3,true,-1,0,0.0308f,-0.9995f,-0.0138f,0.9999f,new Vector2(-2781.2600f,-4433.0960f),new Vector2(-2786.1330f,-4433.2460f),new Vector2(-2786.1350f,-4433.1630f)),
            new("1523276630016","1523276631040",-3,-5,-2778.5470f,-4521.4060f,9.7500f,3,true,0,-1,-0.0307f,0.9995f,0.0136f,-0.9999f),
            new("1007198236672","1523276631040",-3,-5,-2778.2500f,-4543.2920f,9.7500f,3,true,-1,0,-0.0134f,-0.9999f,-0.0136f,0.9999f),
            new("1363123831808","295962729472",-3,-5,-2760.3990f,-4096.0310f,9.7500f,3,true,0,-1,-0.3822f,-0.9241f,0.3610f,0.9326f),
            new("53283409920","1602224948224",-3,-5,-2760.2730f,-4771.1310f,12.0000f,4,true,-1,0,-0.2355f,-0.9719f,0.1076f,0.9942f),
            new("1007198235648","1602224948224",-3,-5,-2758.6980f,-4748.4880f,12.0000f,4,true,0,-1,-0.2444f,0.9697f,-0.0565f,-0.9984f),
            new("1363123829760","53283414016",-3,-5,-2750.2690f,-4100.0270f,9.7500f,3,true,0,-1,0.3784f,0.9257f,-0.3884f,-0.9215f),
            new("1012049265664","1220332477440",-3,-5,-2685.4170f,-4753.2420f,9.7500f,3,true,-1,0,0.9998f,0.0189f,-0.9999f,-0.0123f),
            new("1012049266688","1602627134464",-3,-5,-2667.9080f,-4770.2180f,9.7500f,3,true,-1,0,-0.9999f,-0.0102f,0.9999f,0.0162f),
            new("1005159147520","1012049265664",-3,-5,-2655.3370f,-4752.6740f,9.7500f,3,true,-1,0,0.9999f,0.0131f,-0.9998f,-0.0189f),
            new("1005159147520","1340939713536",-3,-5,-2498.0830f,-4750.6140f,9.7500f,3,true,0,-1,-0.9999f,-0.0133f,0.9995f,0.0312f),
            new("1602627134464","34903931904",-3,-5,-2324.8550f,-4764.6960f,9.7500f,3,true,-1,0,-0.9999f,-0.0161f,0.9999f,0.0163f),
            new("1340939713536","77477235712",-3,-5,-2324.7230f,-4748.0540f,9.7500f,3,true,0,-1,-0.9999f,-0.0132f,0.9999f,0.0164f),
            new("1246192400384","77477235712",-3,-5,-2136.8700f,-4744.9700f,9.7500f,3,true,-1,0,0.9999f,0.0158f,-0.9999f,-0.0165f),
            new("410922758144","410922759168",-3,-4,-2625.0360f,-3764.4970f,9.7500f,3,false,0,-1,-0.3623f,-0.9320f,0.3642f,0.9313f),
            new("767259726848","1407210543104",-3,-4,-2622.8420f,-3758.8870f,9.0000f,2,true,-1,0,0.9209f,-0.3898f,-0.9271f,0.3748f),
            new("1214600506368","767259727872",-3,-4,-2512.1710f,-3516.6540f,9.7500f,3,true,-1,0,-0.3711f,-0.9286f,0.3749f,0.9271f),
            new("448884218880","997888185344",-3,-4,-2467.1490f,-3376.8030f,9.7500f,3,true,0,-1,-0.3763f,-0.9265f,0.3625f,0.9320f),
            new("1405947523072","767259727872",-3,-4,-2403.0940f,-3242.7520f,9.7500f,3,true,0,-1,0.3974f,0.9176f,-0.3655f,-0.9308f),
            new("1405947521024","997888185344",-3,-4,-2357.9900f,-3094.7410f,9.7500f,3,true,-1,0,0.3698f,0.9291f,-0.3542f,-0.9352f),
            new("1405947521024","34903496704",-3,-4,-2353.3290f,-3083.0300f,9.7500f,3,true,0,-1,-0.3697f,-0.9291f,0.1248f,0.9922f),
            new("1405947522048","1405947523072",-3,-4,-2342.2380f,-3102.5440f,9.7500f,3,true,0,-1,0.4036f,0.9150f,-0.4034f,-0.9150f),
            new("1405947522048","78769107968",-3,-4,-2336.7430f,-3090.0870f,9.7500f,3,true,-1,0,-0.4036f,-0.9149f,0.6020f,0.7985f),
            new("1210750901248","1603400482816",-2,-5,-1981.1070f,-4376.4900f,7.0000f,2,true,0,-1,0.0526f,-0.9986f,-0.0185f,0.9998f),
            new("1040442494976","1246192400384",-2,-5,-1975.9220f,-4741.1300f,9.7500f,3,true,-1,0,1.0000f,0.0063f,-0.9986f,-0.0521f),
            new("1623524230144","1629064752128",-2,-5,-1975.9220f,-4741.1300f,7.0000f,2,true,0,-1,0.0024f,-1.0000f,0.0311f,0.9995f),
            new("1623524229120","1629064752128",-2,-5,-1975.7580f,-4735.8530f,7.0000f,2,true,-1,0,-0.0008f,1.0000f,-0.0311f,-0.9995f),
            new("1210750901248","1623524229120",-2,-5,-1975.7640f,-4728.0160f,7.0000f,2,true,-1,0,-0.0137f,0.9999f,0.0008f,-1.0000f),
            new("1361424433152","1623945510912",-2,-5,-1964.5660f,-4277.6940f,7.0000f,2,true,-1,0,0.0237f,-0.9997f,-0.0204f,0.9998f),
            new("1361424433152","1629064751104",-2,-5,-1962.2890f,-4374.0300f,7.0000f,2,true,0,-1,-0.0236f,0.9997f,0.0148f,-0.9999f),
            new("1339458398208","1629064751104",-2,-5,-1956.3710f,-4736.0310f,7.0000f,2,true,-1,0,0.0178f,-0.9998f,-0.0198f,0.9998f),
            new("1603400482816","34903701504",-2,-4,-1985.4830f,-4028.3930f,7.0000f,2,true,0,-1,-0.0585f,-0.9983f,0.0477f,0.9989f),
            new("1264133540864","1603400481792",-2,-4,-1985.4830f,-4028.3930f,8.0000f,3,true,-1,0,-0.9338f,0.3577f,0.9287f,-0.3708f),
            new("1040442493952","1623945510912",-2,-4,-1969.3080f,-4006.1730f,7.0000f,2,true,0,-1,-0.0296f,0.9996f,0.0405f,-0.9992f),
            new("1040442493952","1007198286848",-2,-4,-1942.3960f,-3430.6820f,7.0000f,2,true,-1,0,-0.3596f,-0.9331f,0.3600f,0.9330f),
            new("101240768512","1102299803648",0,3,295.5260f,3772.0890f,8.0000f,2,false,0,-1,-0.9546f,0.2980f,0.9546f,-0.2979f),
            new("1102299802624","1102299803648",0,3,599.4190f,3678.2580f,8.0000f,2,false,-1,0,0.9558f,-0.2939f,-0.9523f,0.3050f),
        };
        private bool Route10Valid(Route10Join j,Road a,Road b)
        {
            if (j.cell!=Cell || a==null || b==null || a.Profile==null || b.Profile==null || a.Profile.smooth || b.Profile.smooth || a.Kind==0 || b.Kind==0 || a.Points.Length<2 || b.Points.Length<2) return false;
            if (a.Profile.lanes!=j.lanes || b.Profile.lanes!=j.lanes || a.Profile.oneWay!=j.oneWay || b.Profile.oneWay!=j.oneWay || Mathf.Abs(a.Width-j.width)>.05f || Mathf.Abs(b.Width-j.width)>.05f) return false;
            var x=a.Points[j.endA==0?0:a.Points.Length-1];var y=b.Points[j.endB==0?0:b.Points.Length-1];
            var p=new Vector3(j.xz.x-Cell.x*CityData.CellSize,0,j.xz.y-Cell.y*CityData.CellSize);
            var aa=(a.Points[j.endA==0?1:a.Points.Length-2]-x).normalized;var bb=(b.Points[j.endB==0?1:b.Points.Length-2]-y).normalized;
            return (x-p).sqrMagnitude<.015f && (y-p).sqrMagnitude<.015f && Vector2.Dot(new(aa.x,aa.z),j.dirA)>.999f && Vector2.Dot(new(bb.x,bb.z),j.dirB)>.999f;
        }
        private bool Route10Continuation(Road a,Road b,Vector3 position)
        {
            if(BridgeSouthContinuation(a,b,position))return true;
            foreach(var j in route10Joins)
            {
                if (Cell!=j.cell || (new Vector2(position.x+Cell.x*CityData.CellSize,position.z+Cell.y*CityData.CellSize)-j.xz).sqrMagnitude>.015f) continue;
                if (a.Id==j.a && b.Id==j.b && Route10Valid(j,a,b)) return true;
                if (a.Id==j.b && b.Id==j.a && Route10Valid(j,b,a)) return true;
            }
            return false;
        }
        private void Route10JoinFill(Road road,MeshBuffer streets)
        {
            foreach(var j in route10Joins)
            {
                if (j.cell!=Cell || j.a!=road.Id || j.fill.Length==0) continue;
                var other=Roads.Find(r=>r.Id==j.b);
                if(!Route10Valid(j,road,other))continue;
                Vector3 P(Vector2 p)=>new(p.x-Cell.x*CityData.CellSize,.075f,p.y-Cell.y*CityData.CellSize);
                for(int i=0;i<j.fill.Length;i+=3)streets.Triangle(P(j.fill[i]),P(j.fill[i+1]),P(j.fill[i+2]),true);
            }
        }

    }
}
