using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Geometry is shared by the Scene preview and Play. It never writes temporary objects into the scene.
    public sealed class TramVisual : System.IDisposable
    {
        readonly Dictionary<int, Material> materials = new();
        readonly List<(Mesh mesh, Material material)> batches = new();
        readonly Dictionary<int, Buffer> buffers = new();
        public const int Steel = 0xC9CED1, Iron = 0x39383A, Black = 0x1B2226, Red = 0xB63224, Cream = 0xF5E9CE;
        public Material Paint(int rgb)
        {
            if (materials.TryGetValue(rgb, out var mat)) return mat;
            mat = new Material(Shader.Find("Universal Render Pipeline/Lit")) { hideFlags = HideFlags.HideAndDontSave };
            mat.color = new Color32((byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb, 255);
            mat.SetFloat("_Metallic", rgb == Steel ? .85f : .08f);
            mat.SetFloat("_Smoothness", rgb == Steel ? .77f : .32f);
            return materials[rgb] = mat;
        }

        sealed class Buffer
        {
            readonly List<Vector3> vertices = new();
            readonly List<int> indices = new();
            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int n = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
                indices.Add(n); indices.Add(n + 1); indices.Add(n + 2);
                indices.Add(n); indices.Add(n + 2); indices.Add(n + 3);
            }
            public Mesh Build()
            {
                var m = new Mesh { name = "Трамвайный путь", indexFormat = IndexFormat.UInt32, hideFlags = HideFlags.HideAndDontSave };
                m.SetVertices(vertices); m.SetTriangles(indices, 0); m.RecalculateNormals();
                return m;
            }
        }

        Buffer Get(int color)
        {
            if (!buffers.TryGetValue(color, out var b)) buffers[color] = b = new Buffer();
            return b;
        }

        void Strip(Vector3 a, Vector3 b, Vector3 x, Vector3 y, float center, float width, float height, float depth, int top, int side)
        {
            var up = Vector3.up * height;
            var l = a + x * (center - width / 2) + up;
            var r = a + x * (center + width / 2) + up;
            var u = b + y * (center - width / 2) + up;
            var v = b + y * (center + width / 2) + up;
            Get(top).Quad(l, u, v, r);
            if (depth <= 0) return;
            var down = Vector3.down * depth;
            Get(side).Quad(l, l + down, u + down, u);
            Get(side).Quad(r, v, v + down, r + down);
        }

        public TramVisual(TramNetwork map)
        {
            if (!map) return;
            foreach (var edge in map.edges)
            {
                var c = new TramNetwork.Curve(map, edge);
                bool open = edge.Raised;
                int bed = edge.bed switch
                {
                    TramNetwork.Bed.Grass => 0x647D40,
                    TramNetwork.Bed.Ballast => 0x736D64,
                    TramNetwork.Bed.Separate => 0x81796E,
                    TramNetwork.Bed.Concrete => 0xACAAA3,
                    TramNetwork.Bed.Depot => 0x887F75,
                    _ => 0x505054
                };
                int rust = (int)Mathf.Round(70 + edge.rust * 72) * 65536 + 0x402D;
                float rail = edge.RailHeight;
                Vector3 Side(int i) => Vector3.Cross(Vector3.up, c.points[Mathf.Min(c.points.Length - 1, i + 1)] - c.points[Mathf.Max(0, i - 1)]).normalized;
                var x = Side(0);
                for (int i = 1; i < c.points.Length; i++)
                {
                    var y = Side(i);
                    var a = c.points[i - 1]; var b = c.points[i];
                    Strip(a, b, x, y, 0, edge.bed == TramNetwork.Bed.Separate ? 3.4f : 2.85f, .012f, .04f, bed, bed);
                    for (int sign = -1; sign <= 1; sign += 2)
                    {
                        float center = sign * (TramNetwork.Gauge + edge.width) / 2;
                        if (open)
                        {
                            Strip(a, b, x, y, center, .15f, .118f, .021f, rust, Iron);
                            Strip(a, b, x, y, center, .026f, .206f, .09f, rust, rust);
                        }
                        else
                        {
                            Strip(a, b, x, y, center - sign * (edge.width + edge.groove) * .5f, edge.groove, .014f, 0, Black, Black);
                            Strip(a, b, x, y, center - sign * (edge.width * .5f + edge.groove + .012f), .024f, .026f, .014f, Iron, rust);
                        }
                        Strip(a, b, x, y, center, edge.width, rail, .028f, Steel, rust);
                    }
                    x = y;
                }
                float interval = open ? Mathf.Max(.35f, edge.spacing) : 3;
                for (float s = interval / 2; s < c.Length; s += interval)
                {
                    var p = c.At(s);
                    var forward = c.Direction(s);
                    var side = Vector3.Cross(Vector3.up, forward).normalized;
                    if (open)
                    {
                        Strip(p - forward * .12f, p + forward * .12f, side, side, 0, 2.52f, .098f, .086f, 0x685346, Iron);
                        foreach (float dx in new[] { -.91f, -.68f, .68f, .91f })
                            Strip(p - forward * .055f, p + forward * .055f, side, side, dx, .075f, .132f, .035f, Iron, rust);
                    }
                    else if (edge.bed is TramNetwork.Bed.Concrete or TramNetwork.Bed.Depot)
                        Strip(p - forward * .012f, p + forward * .012f, side, side, 0, 2.85f, .014f, 0, Iron, Iron);
                }
            }
            foreach (var pair in buffers) batches.Add((pair.Value.Build(), Paint(pair.Key)));
            buffers.Clear();
        }

        public void Draw(Camera camera)
        {
            foreach (var batch in batches)
                Graphics.RenderMesh(new RenderParams(batch.material) { camera = camera, receiveShadows = true }, batch.mesh, 0, Matrix4x4.identity);
        }

        public static void Release(Object item)
        {
            if (!item) return;
            if (Application.isPlaying) Object.Destroy(item);
            else Object.DestroyImmediate(item);
        }

        public void Dispose()
        {
            foreach (var b in batches) Release(b.mesh);
            foreach (var material in materials.Values) Release(material);
            batches.Clear(); materials.Clear();
        }
    }

    public sealed class TramCar
    {
        public readonly Transform body, front, rear;
        readonly TramVisual paint;
        const int Glass = 0x243E49;
        public TramCar(TramVisual visual, Transform parent)
        {
            paint = visual;
            body = Part(parent, "Вагон");
            front = Bogie(parent); rear = Bogie(parent);
            Box(body, 0, .60f, 0, 2.4f, .42f, 12.85f, TramVisual.Iron);
            Box(body, 0, 1.08f, 0, 2.48f, .64f, 13, TramVisual.Red);
            Box(body, 0, 1.46f, 0, 2.5f, .14f, 13, TramVisual.Cream);
            Box(body, 0, 2.98f, 0, 2.49f, .31f, 13, TramVisual.Cream);
            Box(body, 0, 3.2f, 0, 2.25f, .14f, 12.65f, TramVisual.Steel);
            Box(body, 0, 3.36f, -1, 1.7f, .24f, 3.4f, TramVisual.Iron);
            for (int i = -1; i <= 1; i += 2)
            {
                Box(body, i * 1.215f, 2.16f, 0, .06f, 1.32f, 12.95f, Glass);
                for (int j = 0; j <= 11; j++)
                    Box(body, i * 1.226f, 2.16f, -6.43f + 1.17f * j, .09f, 1.35f, .094f, TramVisual.Cream);
                Box(body, 0, .67f, 6.52f * i, 2.37f, .17f, .18f, TramVisual.Black);
                Box(body, 0, 2.95f, 6.52f * i, 1.44f, .24f, .055f, TramVisual.Black);
                for (int j = -1; j <= 1; j += 2)
                    Box(body, j * .87f, 1.08f, 6.51f * i, .31f, .16f, .055f, i > 0 ? 0xFFF7B0 : 0xFF4020);
            }
            Box(body, 0, 2.17f, -6.45f, 2.39f, 1.33f, .08f, Glass);
            Box(body, 0, 2.16f, 6.45f, .06f, 1.33f, .06f, TramVisual.Black);
            Box(body, 0, 1.41f, 6.18f, 2.24f, .29f, .51f, TramVisual.Iron);
            foreach (float z in new[] { -5.26f, -.58f, 5.27f })
                foreach (int i in new[] { -1, 1 })
                {
                    Box(body, 1.27f, 1.79f, z + i * .29f, .045f, 2.07f, .54f, TramVisual.Cream);
                    Box(body, 1.30f, 2.12f, z + i * .29f, .025f, 1.17f, .43f, Glass);
                }
        }
        Transform Part(Transform parent, string title)
        {
            var t = new GameObject(title).transform;
            t.SetParent(parent, false);
            return t;
        }
        Transform Box(Transform root, float x, float y, float z, float w, float h, float d, int color, bool wheel = false)
        {
            var go = GameObject.CreatePrimitive(wheel ? PrimitiveType.Cylinder : PrimitiveType.Cube);
            var col = go.GetComponent<Collider>(); col.enabled = false; Object.Destroy(col);
            go.transform.SetParent(root, false);
            go.transform.localPosition = new Vector3(x, y, z);
            go.transform.localScale = new Vector3(w, h, d);
            go.GetComponent<Renderer>().sharedMaterial = paint.Paint(color);
            return go.transform;
        }
        Transform Bogie(Transform parent)
        {
            var t = Part(parent, "Тележка");
            Box(t, 0, .36f, 0, 1.54f, .33f, 2.24f, TramVisual.Black);
            foreach (int i in new[] { -1, 1 })
                foreach (int j in new[] { -1, 1 })
                    Box(t, .795f * i, .34f, .82f * j, .66f, .075f, .66f, TramVisual.Iron, true).localRotation = Quaternion.Euler(0, 0, 90);
            return t;
        }
        public void Pose(TramJourney journey)
        {
            void Place(Transform t, float back)
            {
                var a = journey.Behind(back - .82f); var b = journey.Behind(back + .82f);
                t.SetPositionAndRotation((a + b) * .5f, Quaternion.LookRotation(a - b));
            }
            Place(front, 2.35f); Place(rear, 10.65f);
            var heading = front.position - rear.position;
            float bend = Vector3.SignedAngle(rear.forward, front.forward, Vector3.up);
            float roll = Mathf.Clamp(bend * journey.speed * journey.speed * .001f, -3, 3);
            body.SetPositionAndRotation((front.position + rear.position) * .5f, Quaternion.LookRotation(heading) * Quaternion.Euler(0, 0, roll));
        }
    }
}
