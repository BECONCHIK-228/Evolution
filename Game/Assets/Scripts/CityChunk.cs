using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    public sealed partial class CityChunk : MonoBehaviour
    {
        public const float DefaultHouseHeight = 3.5f;
        public const float GroundHeight = 0f;

        public sealed class House
        {
            public string Id;
            public Vector3 Pivot;
            public float Height;
            public readonly List<Vector2[]> Rings = new();
            public Vector2[] Roof;
            public Transform Model;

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
            PhysicsMaterial[] physics, CityOverrides edits, bool collision, CityData data)
        {
            Cell = cell;
            // Keep the original elevations in the file; the editable city uses a common ground plane.
            reader.BaseStream.Position += (CityData.TerrainSteps + 1) * (CityData.TerrainSteps + 1) * sizeof(float);
            var ground = new MeshBuffer();
            float size = CityData.CellSize;
            ground.Quad(new Vector3(0, GroundHeight, 0), new Vector3(0, GroundHeight, size),
                new Vector3(size, GroundHeight, size), new Vector3(size, GroundHeight, 0), true);
            AddMesh("Рельеф", ground, materials[0], collision, physics[0]);

            var water = new MeshBuffer();
            int waterTriangles = reader.ReadInt32();
            for (int i = 0; i < waterTriangles; i++)
                water.Triangle(OnPlane(ReadPoint(reader), .02f), OnPlane(ReadPoint(reader), .02f),
                    OnPlane(ReadPoint(reader), .02f), true);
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
                for (int p = 0; p < road.Points.Length; p++) road.Points[p] = OnPlane(ReadPoint(reader));
                if (changedRoads.TryGetValue(road.Id, out var changed))
                {
                    if (changed.points is { Length: >= 2 }) road.Points = RoadPoints(changed);
                    if (changed.width > 0) road.Width = changed.width;
                }
                Roads.Add(road);
                if (!TryDetailedRoad(road, edits, sidewalks, streets, lines))
                    RenderRoad(road, sidewalks, streets, lines);
            }
            foreach (var changed in changedRoads.Values)
            {
                if (!changed.id.StartsWith("manual-") || changed.points is not { Length: >= 2 }) continue;
                var road = new Road { Id = changed.id, Width = changed.width, Kind = 2, Points = RoadPoints(changed) };
                Roads.Add(road);
                RenderRoad(road, sidewalks, streets, lines);
            }
            AddMesh("Тротуары и дорожки", sidewalks, materials[2], collision, physics[2]);
            AddMesh("Дорожное полотно", streets, materials[3], collision, physics[2]);
            AddMesh("Разметка", lines, materials[4], false);
            BuildRadugaDetails(edits, materials, physics, collision);
            BuildLongShakhterov(data, edits, materials, physics, collision);
            BuildRakitRoad(data, edits, materials, physics, collision);

            var walls = new MeshBuffer();
            var roofs = new MeshBuffer();
            var changedHouses = new Dictionary<string, CityOverrides.Building>();
            if (edits)
                foreach (var house in edits.buildings)
                    if (!string.IsNullOrEmpty(house.id)) changedHouses[house.id] = house;
            int houseCount = reader.ReadInt32();
            for (int i = 0; i < houseCount; i++)
            {
                var house = new House { Id = reader.ReadInt64().ToString(), Pivot = OnPlane(ReadPoint(reader)) };
                reader.ReadSingle(); // OSM height remains in the source for future use.
                changedHouses.TryGetValue(house.Id, out var changed);
                house.Height = changed?.height > 0 ? changed.height : DefaultHouseHeight;
                int rings = reader.ReadUInt16();
                for (int r = 0; r < rings; r++) house.Rings.Add(ReadRing(reader, reader.ReadUInt16()));
                house.Roof = ReadRing(reader, reader.ReadUInt16() * 3);
                Houses.Add(house);
                var origin = house.Pivot + (changed?.offset ?? Vector3.zero);
                var rotation = Quaternion.Euler(0, changed?.rotationY ?? 0, 0);
                if (changed != null && changed.model)
                {
                    var placement = new GameObject($"Дом {house.Id}") { hideFlags = HideFlags.DontSave };
                    house.Model = placement.transform;
                    house.Model.SetParent(transform, false);
                    house.Model.SetLocalPositionAndRotation(origin, rotation);
                    // FBX exchanges handedness on X; retain the imported prefab's own up-axis rotation and scale.
                    if (changed.blenderModel || changed.model.name == $"House_{house.Id}")
                        house.Model.localScale = new Vector3(-1, 1, 1);
                    var model = Instantiate(changed.model, house.Model, false);
                    foreach (var renderer in model.GetComponentsInChildren<MeshRenderer>())
                    {
                        var slots = renderer.sharedMaterials;
                        for (int slot = 0; slot < slots.Length; slot++)
                            if (slots[slot] && slots[slot].HasProperty("_BaseColor"))
                                renderer.SetPropertyBlock(MaterialProperties(slots[slot]), slot);
                    }
                    continue;
                }
                float height = house.Height;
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
            Vector3 Point(int x, int z) => new(x * size, GroundHeight + .13f, z * size);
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

        private static Vector3 OnPlane(Vector3 position, float lift = 0)
        {
            position.y = GroundHeight + lift;
            return position;
        }

        private static Vector3[] RoadPoints(CityOverrides.Road edit)
        {
            if (edit.flatCoordinates) return edit.points;
            var points = new Vector3[edit.points.Length];
            for (int i = 0; i < points.Length; i++) points[i] = OnPlane(edit.points[i]);
            return points;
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
            PhysicsMaterial physics = null, Color? tint = null, Transform parent = null)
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
            mesh.RecalculateNormals();
            ownedMeshes.Add(mesh);
            var child = new GameObject(label) { hideFlags = HideFlags.DontSave };
            child.transform.SetParent(parent ? parent : transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = child.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            var properties = MaterialProperties(material);
            if (tint.HasValue) properties.SetColor("_BaseColor", tint.Value);
            renderer.SetPropertyBlock(properties);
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
