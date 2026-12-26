using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    public sealed class CityChunk : MonoBehaviour
    {
        public sealed class House
        {
            public string Id;
            public Vector3 Pivot;
            public float Height;
            public readonly List<Vector2[]> Rings = new();
            public Vector2[] Roof;

            public bool Contains(Vector2 point)
            {
                bool inside = false;
                foreach (var ring in Rings)
                {
                    for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++)
                    {
                        Vector2 a = ring[i], b = ring[j];
                        if ((a.y > point.y) != (b.y > point.y) &&
                            point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x)
                            inside = !inside;
                    }
                }
                return inside;
            }
        }

        public sealed class Road
        {
            public string Id;
            public float Width;
            public byte Kind;
            public Vector3[] Points;
        }

        public Vector2Int Cell { get; private set; }
        public List<House> Houses { get; } = new();
        public List<Road> Roads { get; } = new();
        private readonly List<Mesh> ownedMeshes = new();
        private float[] heights;

        private const int Steps = CityData.TerrainSteps;
        private const float StepSize = (float)CityData.CellSize / Steps;

        private sealed class MeshBuffer
        {
            public readonly List<Vector3> Vertices = new();
            public readonly List<int> Triangles = new();

            public void Triangle(Vector3 a, Vector3 b, Vector3 c, bool upward = false)
            {
                var normal = Vector3.Cross(b - a, c - a);
                if (normal.sqrMagnitude < 1e-10f) return;
                if (upward && normal.y < 0) (b, c) = (c, b);
                int start = Vertices.Count;
                Vertices.Add(a);
                Vertices.Add(b);
                Vertices.Add(c);
                Triangles.Add(start);
                Triangles.Add(start + 1);
                Triangles.Add(start + 2);
            }

            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, bool upward = false)
            {
                Triangle(a, b, c, upward);
                Triangle(a, c, d, upward);
            }
        }

        internal void Build(Vector2Int cell, BinaryReader reader, Material[] materials,
            PhysicsMaterial[] physics, CityOverrides edits, bool collision)
        {
            Cell = cell;
            heights = new float[(Steps + 1) * (Steps + 1)];
            for (int i = 0; i < heights.Length; i++) heights[i] = reader.ReadSingle();

            var ground = new MeshBuffer();
            for (int z = 0; z < Steps; z++)
            for (int x = 0; x < Steps; x++)
            {
                Vector3 Point(int px, int pz) => new(px * StepSize, heights[pz * (Steps + 1) + px], pz * StepSize);
                ground.Quad(Point(x, z), Point(x, z + 1), Point(x + 1, z + 1), Point(x + 1, z), true);
            }
            AddMesh("Рельеф", ground, materials[0], collision, physics[0], true);

            var water = new MeshBuffer();
            int waterTriangles = reader.ReadInt32();
            for (int i = 0; i < waterTriangles; i++) water.Triangle(ReadPoint(reader), ReadPoint(reader), ReadPoint(reader), true);
            AddMesh("Вода", water, materials[1], false);

            var streets = new MeshBuffer();
            var sidewalks = new MeshBuffer();
            var lines = new MeshBuffer();
            int roadCount = reader.ReadInt32();
            var changedRoads = new Dictionary<string, CityOverrides.Road>();
            if (edits)
                foreach (var road in edits.roads)
                    if (road.cell == cell && !string.IsNullOrEmpty(road.id)) changedRoads[road.id] = road;
            for (int i = 0; i < roadCount; i++)
            {
                var road = new Road { Id = reader.ReadInt64().ToString(), Width = reader.ReadSingle(), Kind = reader.ReadByte() };
                road.Points = new Vector3[reader.ReadUInt16()];
                for (int p = 0; p < road.Points.Length; p++) road.Points[p] = ReadPoint(reader);
                if (changedRoads.TryGetValue(road.Id, out var changed))
                {
                    if (changed.points is { Length: >= 2 }) road.Points = changed.points;
                    if (changed.width > 0) road.Width = changed.width;
                }
                Roads.Add(road);
                RenderRoad(road, sidewalks, streets, lines);
            }
            foreach (var changed in changedRoads.Values)
            {
                if (!changed.id.StartsWith("manual-") || changed.points is not { Length: >= 2 }) continue;
                var road = new Road { Id = changed.id, Width = changed.width, Kind = 2, Points = changed.points };
                Roads.Add(road);
                RenderRoad(road, sidewalks, streets, lines);
            }
            AddMesh("Тротуары и дорожки", sidewalks, materials[2], collision, physics[2]);
            AddMesh("Дорожное полотно", streets, materials[3], collision, physics[2]);
            AddMesh("Разметка", lines, materials[4], false);

            var walls = new MeshBuffer();
            var roofs = new MeshBuffer();
            var changedHouses = new Dictionary<string, CityOverrides.Building>();
            if (edits)
                foreach (var house in edits.buildings)
                    if (!string.IsNullOrEmpty(house.id)) changedHouses[house.id] = house;
            int houseCount = reader.ReadInt32();
            for (int i = 0; i < houseCount; i++)
            {
                var house = new House { Id = reader.ReadInt64().ToString(), Pivot = ReadPoint(reader), Height = reader.ReadSingle() };
                int rings = reader.ReadUInt16();
                for (int r = 0; r < rings; r++) house.Rings.Add(ReadRing(reader, reader.ReadUInt16()));
                house.Roof = ReadRing(reader, reader.ReadUInt16() * 3);
                Houses.Add(house);
                if (changedHouses.TryGetValue(house.Id, out var changed) && changed.model)
                {
                    var model = Instantiate(changed.model, transform);
                    model.transform.SetLocalPositionAndRotation(house.Pivot + changed.offset, Quaternion.Euler(0, changed.rotationY, 0));
                    model.name = $"Дом {house.Id}";
                    foreach (var renderer in model.GetComponentsInChildren<MeshRenderer>())
                    {
                        var slots = renderer.sharedMaterials;
                        for (int slot = 0; slot < slots.Length; slot++)
                            if (slots[slot] && slots[slot].HasProperty("_BaseColor"))
                                renderer.SetPropertyBlock(MaterialProperties(slots[slot]), slot);
                    }
                    continue;
                }
                float height = changed?.height > 0 ? changed.height : house.Height;
                var origin = house.Pivot + (changed?.offset ?? Vector3.zero);
                var rotation = Quaternion.Euler(0, changed?.rotationY ?? 0, 0);
                Vector3 At(Vector2 p, float y) => origin + rotation * new Vector3(p.x, y, p.y);
                foreach (var ring in house.Rings)
                {
                    for (int p = 0; p < ring.Length; p++)
                    {
                        var a = ring[p];
                        var b = ring[(p + 1) % ring.Length];
                        walls.Quad(At(a, 0), At(a, height), At(b, height), At(b, 0));
                    }
                }
                for (int p = 0; p < house.Roof.Length; p += 3)
                    roofs.Triangle(At(house.Roof[p], height), At(house.Roof[p + 1], height), At(house.Roof[p + 2], height), true);
            }
            AddMesh("Фасады", walls, materials[5], collision);
            AddMesh("Крыши", roofs, materials[6], collision);

            if (edits) AddSurfaces(edits, materials, physics, collision);
            if (reader.BaseStream.Position != reader.BaseStream.Length)
                throw new InvalidDataException($"Неверная длина участка {cell}.");
        }

        private void AddSurfaces(CityOverrides edits, Material[] materials, PhysicsMaterial[] physics, bool collision)
        {
            const float size = 2;
            const int count = CityData.CellSize / (int)size;
            var painted = new Dictionary<Vector2Int, int>();
            foreach (var surface in edits.surfaces)
            {
                if (surface.cell != Cell) continue;
                var half = surface.size * .5f;
                int minX = Mathf.Max(0, Mathf.FloorToInt((surface.center.x - half.x) / size));
                int maxX = Mathf.Min(count - 1, Mathf.FloorToInt((surface.center.x + half.x) / size));
                int minZ = Mathf.Max(0, Mathf.FloorToInt((surface.center.y - half.y) / size));
                int maxZ = Mathf.Min(count - 1, Mathf.FloorToInt((surface.center.y + half.y) / size));
                for (int z = minZ; z <= maxZ; z++)
                for (int x = minX; x <= maxX; x++)
                {
                    var q = new Vector2((x + .5f) * size, (z + .5f) * size) - surface.center;
                    if (surface.round && new Vector2(q.x / half.x, q.y / half.y).sqrMagnitude > 1) continue;
                    painted[new Vector2Int(x, z)] = Mathf.Clamp(surface.material, 0, 3);
                }
            }
            if (painted.Count == 0) return;
            var meshes = new[] { new MeshBuffer(), new MeshBuffer(), new MeshBuffer(), new MeshBuffer() };
            Vector3 Point(int x, int z) => new(x * size, HeightAt(x * size, z * size) + .13f, z * size);
            foreach (var (point, material) in painted)
            {
                int x = point.x, z = point.y;
                meshes[material].Quad(Point(x, z), Point(x, z + 1), Point(x + 1, z + 1), Point(x + 1, z), true);
            }
            for (int i = 0; i < meshes.Length; i++)
                AddMesh("Ручное покрытие", meshes[i], materials[7 + i], collision, physics[i]);
        }

        private static void RenderRoad(Road road, MeshBuffer sidewalks, MeshBuffer streets, MeshBuffer lines)
        {
            if (road.Kind == 0)
            {
                Strip(sidewalks, road.Points, road.Width * .5f, .04f);
                return;
            }
            if (road.Kind >= 2) Strip(sidewalks, road.Points, road.Width * .5f + 1.4f, .035f);
            Strip(streets, road.Points, road.Width * .5f, .075f);
            if (road.Kind >= 2) Strip(lines, road.Points, .055f, .09f);
        }

        public float HeightAt(float x, float z)
        {
            float gx = Mathf.Clamp(x / StepSize, 0, Steps);
            float gz = Mathf.Clamp(z / StepSize, 0, Steps);
            int i = Mathf.Min((int)gx, Steps - 1), j = Mathf.Min((int)gz, Steps - 1);
            float a = heights[j * (Steps + 1) + i], b = heights[j * (Steps + 1) + i + 1];
            float c = heights[(j + 1) * (Steps + 1) + i], d = heights[(j + 1) * (Steps + 1) + i + 1];
            float u = gx - i, v = gz - j;
            return v >= u ? a + (c - a) * v + (d - c) * u : a + (b - a) * u + (d - b) * v;
        }

        private static void Strip(MeshBuffer mesh, Vector3[] points, float halfWidth, float lift)
        {
            if (points.Length < 2) return;
            Vector3 Side(Vector3 a, Vector3 b)
            {
                var direction = b - a;
                return new Vector3(-direction.z, 0, direction.x).normalized;
            }
            var edges = new Vector3[points.Length];
            for (int i = 0; i < points.Length; i++)
            {
                var previous = Side(points[Mathf.Max(0, i - 1)], points[i]);
                var next = Side(points[i], points[Mathf.Min(points.Length - 1, i + 1)]);
                var side = (previous + next).normalized;
                edges[i] = side * (halfWidth / Mathf.Max(.45f, Mathf.Max(Vector3.Dot(side, previous), Vector3.Dot(side, next))));
            }
            for (int i = 0; i + 1 < points.Length; i++)
            {
                var a = points[i] + Vector3.up * lift;
                var b = points[i + 1] + Vector3.up * lift;
                mesh.Quad(a - edges[i], a + edges[i], b + edges[i + 1], b - edges[i + 1], true);
            }
        }

        private void AddMesh(string label, MeshBuffer data, Material material, bool collision,
            PhysicsMaterial physics = null, bool smoothGround = false)
        {
            if (data.Vertices.Count == 0) return;
            var mesh = new Mesh { name = label, indexFormat = data.Vertices.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            mesh.SetVertices(data.Vertices);
            mesh.SetTriangles(data.Triangles, 0);
            var uv = new List<Vector2>(data.Vertices.Count);
            for (int i = 0; i < data.Vertices.Count; i += 3)
            {
                var normal = Vector3.Cross(data.Vertices[i + 1] - data.Vertices[i], data.Vertices[i + 2] - data.Vertices[i]);
                bool horizontal = Mathf.Abs(normal.y) >= Mathf.Max(Mathf.Abs(normal.x), Mathf.Abs(normal.z));
                for (int j = i; j < i + 3; j++)
                {
                    var p = data.Vertices[j];
                    uv.Add(horizontal ? new Vector2(p.x, p.z) * .2f :
                        new Vector2(Mathf.Abs(normal.z) >= Mathf.Abs(normal.x) ? p.x : p.z, p.y) * .2f);
                }
            }
            mesh.SetUVs(0, uv);
            if (smoothGround)
            {
                var normals = new List<Vector3>(data.Vertices.Count);
                foreach (var vertex in data.Vertices)
                {
                    float x0 = Mathf.Max(0, vertex.x - StepSize);
                    float x1 = Mathf.Min(CityData.CellSize, vertex.x + StepSize);
                    float z0 = Mathf.Max(0, vertex.z - StepSize);
                    float z1 = Mathf.Min(CityData.CellSize, vertex.z + StepSize);
                    float dx = (HeightAt(x1, vertex.z) - HeightAt(x0, vertex.z)) / (x1 - x0);
                    float dz = (HeightAt(vertex.x, z1) - HeightAt(vertex.x, z0)) / (z1 - z0);
                    normals.Add(new Vector3(-dx, 1, -dz).normalized);
                }
                mesh.SetNormals(normals);
            }
            else mesh.RecalculateNormals();
            ownedMeshes.Add(mesh);
            var child = new GameObject(label) { hideFlags = HideFlags.DontSave };
            child.transform.SetParent(transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = child.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.SetPropertyBlock(MaterialProperties(material));
            if (collision)
            {
                var collider = child.AddComponent<MeshCollider>();
                collider.sharedMesh = mesh;
                collider.sharedMaterial = physics;
            }
        }

        private static MaterialPropertyBlock MaterialProperties(Material material)
        {
            var properties = new MaterialPropertyBlock();
            properties.SetColor("_BaseColor", material.color);
            if (material.mainTexture) properties.SetTexture("_BaseMap", material.mainTexture);
            return properties;
        }

        private static Vector3 ReadPoint(BinaryReader reader) => new(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());

        private static Vector2[] ReadRing(BinaryReader reader, int count)
        {
            var ring = new Vector2[count];
            for (int i = 0; i < count; i++) ring[i] = new Vector2(reader.ReadSingle(), reader.ReadSingle());
            return ring;
        }

        private void OnDestroy()
        {
            foreach (var mesh in ownedMeshes)
                if (Application.isPlaying) Destroy(mesh);
                else DestroyImmediate(mesh);
        }
    }
}
