using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.Editor
{
    // PE01 stores triangles by sector. District.json supplies the anchors for
    // the lamps and shelters baked by Tools/City/city.py and streetscape.py.
    internal sealed class MapFurnitureSelection
    {
        const float CellSize = 8f;
        static readonly HashSet<int> TallLamp = Palette("536268 747b7c e6dbc0", "414c51 46545b ffedc5");
        static readonly HashSet<int> SmallLamp = Palette("304449", "455354 fff0c7 304449");
        static readonly HashSet<int> Shelter = Palette("",
            "a7a5a0 537984 303b48 e9b64d edf0e7 205193 6b7074 384957 c8ad66 236890 ffbd4f 6c99a2 2c4b60 bd8048 c28c54 344355 647680 1362a7 e6eeed 253743");
        const int Rail = 0x65787c, RailPost = 0x35484a;
        readonly Dictionary<Vector2Int, List<Item>> cells = new();
        readonly Dictionary<(int, Vector2Int), Item> rails = new();
        readonly List<Item> items = new();
        readonly Dictionary<Vector2Int, Sector> sectors = new();
        readonly HashSet<int> colors = new(TallLamp);

        sealed class Sector
        {
            public Bounds bounds;
            public readonly List<Item> items = new();
        }

        internal sealed class Item
        {
            public string Name;
            internal Vector3 anchor;
            internal float radius, height;
            internal HashSet<int> palette;
            internal Bounds bounds;
            internal readonly List<Vector3> triangles = new();
            internal readonly List<(int tile, int index)> source = new();

            public Mesh CreateSelectionMesh()
            {
                var mesh = new Mesh { name = Name, hideFlags = HideFlags.HideAndDontSave };
                mesh.SetVertices(triangles);
                var indices = new int[triangles.Count];
                for (int i = 0; i < indices.Length; i++) indices[i] = i;
                mesh.SetTriangles(indices, 0);
                return mesh;
            }
        }

        static HashSet<int> Palette(string flat, string slabs)
        {
            var result = new HashSet<int>();
            foreach (var color in flat.Split(' ', StringSplitOptions.RemoveEmptyEntries))
                result.Add(Convert.ToInt32(color, 16));
            foreach (var color in slabs.Split(' ', StringSplitOptions.RemoveEmptyEntries))
            {
                int rgb = Convert.ToInt32(color, 16);
                foreach (float shade in new[] { 0.8f, 1f, 1.08f })
                {
                    int Channel(int shift) => Mathf.Min(255, Mathf.RoundToInt(((rgb >> shift) & 255) * shade));
                    result.Add((Channel(16) << 16) | (Channel(8) << 8) | Channel(0));
                }
            }
            return result;
        }

        static Vector2Int Cell(float x, float z) =>
            new(Mathf.FloorToInt(x / CellSize), Mathf.FloorToInt(z / CellSize));

        public MapFurnitureSelection(DistrictData district)
        {
            colors.UnionWith(SmallLamp);
            colors.UnionWith(Shelter);
            colors.Add(Rail);
            colors.Add(RailPost);
            void Register(PointOfInterest point, string name, float radius, float height, HashSet<int> palette)
            {
                var item = new Item
                {
                    Name = name,
                    anchor = new Vector3(point.x, district.Height(point.x, point.z) + point.lift, point.z),
                    radius = radius, height = height, palette = palette
                };
                items.Add(item);
                var first = Cell(point.x - radius, point.z - radius);
                var last = Cell(point.x + radius, point.z + radius);
                for (int x = first.x; x <= last.x; x++)
                    for (int z = first.y; z <= last.y; z++)
                    {
                        var cell = new Vector2Int(x, z);
                        if (!cells.TryGetValue(cell, out var list)) cells.Add(cell, list = new List<Item>());
                        list.Add(item);
                    }
            }
            foreach (var lamp in district.lamps ?? Array.Empty<PointOfInterest>())
                Register(lamp, "Фонарь", lamp.small ? .45f : 3.2f, lamp.small ? 3.37f : 8.36f,
                    lamp.small ? SmallLamp : TallLamp);
            foreach (var stop in district.stops ?? Array.Empty<PointOfInterest>())
                Register(stop, string.IsNullOrEmpty(stop.name) || stop.name == "Остановка"
                    ? "Остановка" : "Остановка · " + stop.name, 3.65f, 3.73f, Shelter);
        }

        public bool AcceptsColor(int rgb) => colors.Contains(rgb);

        public bool Add(int rgb, Vector3 a, Vector3 b, Vector3 c, int tile, int index)
        {
            if (rgb == Rail || rgb == RailPost)
            {
                var middle = (Vector3.Min(a, Vector3.Min(b, c)) + Vector3.Max(a, Vector3.Max(b, c))) * .5f;
                var key = (rgb, Vector2Int.RoundToInt(new Vector2(middle.x, middle.z) * 100f));
                if (!rails.TryGetValue(key, out var rail))
                {
                    rail = new Item { Name = rgb == Rail ? "Секция ограждения" : "Стойка ограждения" };
                    rails.Add(key, rail);
                    items.Add(rail);
                }
                AddTriangle(rail, a, b, c, tile, index);
                return true;
            }
            var center = (a + b + c) / 3f;
            if (!cells.TryGetValue(Cell(center.x, center.z), out var candidates)) return false;
            Item nearest = null;
            float distance = float.PositiveInfinity;
            foreach (var item in candidates)
            {
                if (!item.palette.Contains(rgb)) continue;
                var delta = center - item.anchor;
                float planar = delta.x * delta.x + delta.z * delta.z;
                if (planar > item.radius * item.radius || planar >= distance ||
                    delta.y < -2f || delta.y > item.height + 2f) continue;
                nearest = item;
                distance = planar;
            }
            if (nearest == null) return false;
            AddTriangle(nearest, a, b, c, tile, index);
            return true;
        }

        static void AddTriangle(Item item, Vector3 a, Vector3 b, Vector3 c, int tile, int index)
        {
            if (item.triangles.Count == 0) item.bounds = new Bounds(a, Vector3.zero);
            item.bounds.Encapsulate(a);
            item.bounds.Encapsulate(b);
            item.bounds.Encapsulate(c);
            item.triangles.Add(a);
            item.triangles.Add(b);
            item.triangles.Add(c);
            item.source.Add((tile,index));
        }

        public void Finish()
        {
            foreach (var item in items)
            {
                if (item.triangles.Count == 0) continue;
                var center = item.bounds.center;
                var key = new Vector2Int(Mathf.FloorToInt(center.x / 300f), Mathf.FloorToInt(center.z / 300f));
                if (!sectors.TryGetValue(key, out var sector))
                    sectors.Add(key, sector = new Sector { bounds = item.bounds });
                else sector.bounds.Encapsulate(item.bounds);
                sector.items.Add(item);
            }
            cells.Clear();
            rails.Clear();
            items.Clear();
        }

        public Item Pick(Ray ray, ref float nearest)
        {
            Item result = null;
            foreach (var sector in sectors.Values)
            {
                if (!sector.bounds.IntersectRay(ray, out float sectorEntry) || sectorEntry > nearest) continue;
                foreach (var item in sector.items)
                {
                    if (!item.bounds.IntersectRay(ray, out float entry) || entry > nearest) continue;
                    for (int i = 0; i < item.triangles.Count; i += 3)
                    {
                        if (!StreetPreview.IntersectTriangle(ray, item.triangles[i], item.triangles[i+1],
                            item.triangles[i+2], out float distance) || distance >= nearest) continue;
                        nearest = distance;
                        result = item;
                    }
                }
            }
            return result;
        }
    }
}
