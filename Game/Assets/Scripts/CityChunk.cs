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
            public CityOverrides.RoadProfile Profile;
            // Rendering-only alignment of the two Raduga carriageways.
            internal Vector3 joinCenter, joinForward;
            internal float joinStation;
            internal Vector3[] stationSource;
            internal Vector3[] alignedRoute;
            internal float[] stations;
            internal bool orderedStations;
            internal System.Func<Vector3,Vector3> laneAlignment;
            public int LaneCount => Kind == 0 ? 0 : Profile?.lanes ?? (Kind == 1 ? 1 : 2);

            // Ordered lane centres in chunk coordinates, for drawing and future traffic.
            public Vector3[] LaneRoute(int index)
            {
                if (index < 0 || index >= LaneCount) throw new System.ArgumentOutOfRangeException(nameof(index));
                var path = Route;
                var result = new Vector3[path.Length];
                float median = Profile?.avenue == true ? Profile.BedWidth : 0;
                float shift = (Width - median) * ((index + .5f) / LaneCount - .5f);
                shift += (index < LaneCount / 2 ? -.5f : .5f) * median;
                for (int i = 0; i < path.Length; i++)
                {
                    var tangent = path[Mathf.Min(path.Length - 1, i + 1)] - path[Mathf.Max(0, i - 1)];
                    result[i] = path[i] + Vector3.Cross(tangent, Vector3.up).normalized * shift;
                    if(laneAlignment!=null)result[i]=laneAlignment(result[i]);
                }
                if (Profile?.oneWay != true && index >= (LaneCount + 1) / 2) System.Array.Reverse(result);
                return result;
            }

            public Vector3[] Route => alignedRoute ?? (Profile?.smooth == true ? SmoothPath(Points) : Points);
        }

        public Vector2Int Cell { get; private set; }
        public List<House> Houses { get; } = new();
        public List<Road> Roads { get; } = new();
#if UNITY_EDITOR
        // Kept separate from Roads: sliced and generated surfaces must never
        // participate in junction detection or replace editable source records.
        public List<(Road road, bool start)> SurfaceEnds { get; } = new();
#endif
        private readonly List<Mesh> ownedMeshes = new();

#if UNITY_EDITOR
        // MeshCollider returns the source triangle index even after cooking.
        private readonly Dictionary<Collider, List<(int first, int end, Road road, Vector3[] corners)>> roadFaces = new();

        // Only for fixed geometry. Junctions edited after assembly keep explicit faces.
        private readonly Dictionary<Collider, (Vector3[] vertices, int[] indices, Vector3 origin,
            Quaternion rotation, System.Func<Vector3, Road> owner)> stageFaces = new();

        private void RegisterStageFaces(Collider collider, StagePart part, Vector3 origin,
            Quaternion rotation, System.Func<Vector3, Road> owner)
        {
            stageFaces.Add(collider, (part.vertices, part.triangles, origin, rotation, owner));
        }

        public bool TryRoadFace(RaycastHit hit, out Road road, out Vector3[] corners)
        {
            road = null;
            corners = null;
            int triangle = hit.triangleIndex;
            var collider = hit.collider;
            if (triangle < 0 || !collider) return false;
            if (!groundClearSourceMaps.TryGetValue(collider, out var cut))
                return OriginalRoadFace(collider, triangle, out road, out corners);
            if (triangle >= cut.source.Count || !OriginalRoadFace(collider, cut.source[triangle], out road, out _))
                return false;
            int k = triangle * 3;
            corners = new[] { cut.vertices[cut.indices[k]], cut.vertices[cut.indices[k+1]], cut.vertices[cut.indices[k+2]] };
            return true;
        }

        private bool OriginalRoadFace(Collider collider, int triangle, out Road road, out Vector3[] corners)
        {
            road = null;
            corners = null;
            if (quarterStageClips.TryGetValue(collider,out var clipped))
                return clipped(triangle,out road,out corners);
            if (stageFaces.TryGetValue(collider, out var stage))
            {
                if (triangle >= stage.indices.Length / 3) return false;
                int i = triangle * 3;
                var a = stage.origin + stage.rotation * stage.vertices[stage.indices[i]];
                var b = stage.origin + stage.rotation * stage.vertices[stage.indices[i + 1]];
                var c = stage.origin + stage.rotation * stage.vertices[stage.indices[i + 2]];
                road = stage.owner((a + b + c) / 3);
                if (road == null) return false;
                corners = new[] { a, b, c };
                return true;
            }
            if (!roadFaces.TryGetValue(collider, out var faces)) return false;
            int lo = 0, hi = faces.Count;
            while (lo < hi)
            {
                int mid = (lo + hi) / 2;
                if (faces[mid].end <= triangle) lo = mid + 1;
                else hi = mid;
            }
            if (lo == faces.Count || triangle < faces[lo].first) return false;
            road = faces[lo].road;
            corners = faces[lo].corners;
            return true;
        }
#endif

        private sealed class MeshBuffer
        {
            public readonly List<Vector3> Vertices = new();
            public readonly List<int> Triangles = new();
#if UNITY_EDITOR
            public Road source;
            public readonly List<(int first, int end, Road road, Vector3[] corners)> faces = new();
#endif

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
#if UNITY_EDITOR
                int start = Triangles.Count;
#endif
                Triangle(a, b, c, upward);
                Triangle(a, c, d, upward);
#if UNITY_EDITOR
                if (source != null && Triangles.Count > start)
                {
                    var corners = Triangles.Count == start + 6 ? new[] { a, b, c, d }
                        : new[] { Vertices[start], Vertices[start + 1], Vertices[start + 2] };
                    faces.Add((start / 3, Triangles.Count / 3, source, corners));
                }
#endif
            }
        }

        internal void Build(Vector2Int cell, BinaryReader reader, Material[] materials,
            PhysicsMaterial[] physics, CityOverrides edits, bool collision, CityData data, CityOverrides street = null)
        {
            Cell = cell;
            overrides = street ? street : edits;
            logovoeSourceEdits = edits;
            // Keep the original elevations in the file; the editable city uses a common ground plane.
            reader.BaseStream.Position += (CityData.TerrainSteps + 1) * (CityData.TerrainSteps + 1) * sizeof(float);
            BeginGroundClearance();
            MarkGroundClearProtectedFromHere();
            BuildTerrainAndWater(reader, materials, physics, collision);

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
                    road.Profile = changed.profile;
                    if (changed.width > 0) road.Width = changed.width;
                }
                if (changed == null || changed.points == null || changed.points.Length < 2) ApplyRoute10ApproachElevation(road);
                Roads.Add(road);
            }
            foreach (var changed in changedRoads.Values)
            {
                if (!changed.id.StartsWith("manual-") || changed.points is not { Length: >= 2 }) continue;
                var road = new Road { Id = changed.id, Width = changed.width, Kind = changed.footpath ? (byte)0 : (byte)2, Points = RoadPoints(changed), Profile = changed.profile };
                Roads.Add(road);
            }
            CenterKuznetskyApproach(edits);
            PrepareDkApproach(edits);
            PrepareVolkovaApproach(edits);
            if (RadugaEnabled(edits))
                AlignApproach(Roads.Find(r => r.Id == RadugaNorth), Roads.Find(r => r.Id == RadugaSouth), edits.raduga.start);
            PrepareRadugaSouthStage(edits, materials, physics, collision);
            PrepareTsimlyanskayaStage(edits, materials, physics, collision);
            PrepareMinersSouthStage(edits, materials, physics, collision, data);
            PrepareBarbarashaEastStage(edits, materials, physics, collision);
            PrepareRadugaFrontSite(edits, materials, physics, collision);
            PrepareRadugaMallRear(edits, materials, physics, collision);
            PrepareFriendshipPark(edits, materials, physics, collision);
            PrepareQuarter8183Stage(edits, materials, physics, collision);
            PrepareExpansionYardStage(edits, materials, physics, collision);
            PrepareQuarter7684Yard(edits, materials, physics, collision);
            PrepareSilverBorYard(edits, materials, physics, collision);
            PrepareRedDistrictYards(edits, materials, physics, collision);
            PrepareAuroraCourts(edits, materials, physics, collision);
            SealGroundClearProtected();
            BuildAuroraEastSite(materials, physics, collision);
            var yard = YardPrefab();
            // Intersections need the complete list, including roads drawn after this one.
            foreach (var road in Roads)
            {
                changedRoads.TryGetValue(road.Id, out var change);
                if (yard && change == null && YardDrive(road.Id)) continue;
                var walk = change?.walk ?? default;
                var pavement = change?.pavement ?? default;
                var walkMesh = walk.Active ? Styled(2, walk) : sidewalks;
                var roadMesh = pavement.Active ? Styled(3, pavement) : streets;
#if UNITY_EDITOR
                if (!Application.isPlaying) walkMesh.source = roadMesh.source = curbs.source = road;
#endif
                if (!TryDetailedRoad(road, edits, walkMesh, roadMesh, lines))
                    RenderRoad(road, walkMesh, roadMesh, lines);
            }
            BuildRoute10JoinedHighway(streets, sidewalks);
            BuildRoute10JunctionFillets(streets, sidewalks);
            BuildRoute10WalkwayConnections(sidewalks, streets, materials, physics, collision);
            FinishAvenues(materials, collision, physics[2]);
            AddMesh("Бордюры", curbs, materials[2], collision, tint: CityRoadKit.Tint(CityRoadKit.Style.Concrete));
            AddMesh("Тротуары и дорожки", sidewalks, materials[2], collision, physics[2]);
            AddMesh("Дорожное полотно", streets, materials[3], collision, physics[2], tint: CityRoadKit.Tint(CityRoadKit.Style.Asphalt));
            AddMesh("Разметка", lines, materials[4], false, tint: CityRoadKit.Tint(CityRoadKit.Style.Paint));
            BuildRadugaDetails(edits, materials, physics, collision);
            BuildLongShakhterov(data, edits, materials, physics, collision);
            BuildRakitRoad(data, edits, materials, physics, collision);
            BuildLogovoeDetails(edits, materials, physics, collision);
            MarkGroundClearProtectedFromHere();
            BuildRoute10Bridges(materials, physics, collision);
            BuildRoute10ContactWires(edits, materials);
            SealGroundClearProtected();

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
                if (FifthSites.TryGetValue(house.Id, out var district) && changed?.deleted != true &&
                    changed?.model == null && changed?.outline is not { Length: > 0 } && changed?.copy == null)
                {
                    if (!(changed?.height > 0)) house.Height = district.Height;
                    if (Mathf.Abs(house.Height - district.Height) < .01f && changed?.windows != true &&
                        changed?.wallColors is not { Length: > 0 } && changed?.facade is null or 0 && changed?.wallFinish.Active != true && changed?.pitched != true)
                        FifthFacade(house, district, house.Pivot + (changed?.offset ?? Vector3.zero),
                            Quaternion.Euler(0, changed?.rotationY ?? 0, 0), collision);
                }
                RenderHouse(house, changed, walls, roofs);
            }
            foreach (var changed in changedHouses.Values)
            {
                var copy = changed.copy;
                if (copy == null || CityData.CellAt(copy.pivot + changed.offset) != cell) continue;
                var house = new House
                {
                    Id = changed.id,
                    Pivot = copy.pivot - CityData.Origin(cell),
                    Height = changed.height > 0 ? changed.height : DefaultHouseHeight,
                    Roof = copy.roof
                };
                foreach (var ring in copy.rings) house.Rings.Add(ring.vertices);
                RenderHouse(house, changed, walls, roofs);
            }
            MarkGroundClearProtectedFromHere();
            BuildFifthCourts(materials, collision);
            BuildShakhterovYard(yard, collision, physics[2], materials);
            BuildMallSite(collision, physics[2], materials);
            FinishRadugaMallRear(materials, physics, collision);
            FinishQuarter8183Stage(edits);
            BuildRadugaKiosks(edits, physics[2], collision);
            SealGroundClearProtected();
            AddMesh("Фасады", walls, materials[5], collision);
            AddMesh("Крыши", roofs, materials[6], collision);
            foreach (var (key, buffer) in styled)
            {
                string label = key.index switch { 2 => "Тротуары и дорожки", 3 => "Дорожное полотно", 5 => "Фасады", _ => "Крыши" };
                AddMesh(label, buffer, materials[key.index], collision, key.index <= 3 ? physics[2] : null, key.finish, key.color);
            }
            styled.Clear();

            if (edits)
            {
                AddSurfaces(edits, materials, physics, collision);
                foreach (var prop in overrides.props)
                    if (CityData.CellAt(prop.position) == cell) SpawnProp(prop);
            }
            FinishDetails(materials);
            BuildYardPlan(materials, physics, collision);
            ApplyGroundClearance();
            if (reader.BaseStream.Position != reader.BaseStream.Length)
                throw new InvalidDataException($"Неверная длина участка {cell}.");
        }

        private void RenderHouse(House house, CityOverrides.Building changed, MeshBuffer walls, MeshBuffer roofs)
        {
            changed = FriendshipBuilding(house, changed);
            if (changed?.deleted == true) return;
            if (changed?.outline is { Length: > 0 } && changed.roof is { Length: > 0 })
            {
                house.Rings.Clear();
                foreach (var ring in changed.outline) house.Rings.Add(ring.vertices);
                house.Roof = changed.roof;
            }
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
                bool mirrored = changed.blenderModel || changed.model.name == $"House_{house.Id}";
                var size = changed.modelScale;
                if (size.x <= 0 || size.y <= 0) size = Vector2.one;
                house.Model.localScale = new Vector3(mirrored ? -size.x : size.x, 1, size.y);
                bool admitted = AdmissibleHousePrefab(house.Id, changed.model);
                bool stageInactive = admitted && staticCollisionInterest.Enabled;
                if(stageInactive)placement.SetActive(false);
                var model = Instantiate(changed.model, house.Model, false);
                // Same ordered renderer set as the original query: when only
                // the placement is inactive, ignore that staging root but not
                // any authored inactive descendants. Bounds are valid here.
                var renderers = stageInactive ? System.Array.FindAll(
                    model.GetComponentsInChildren<Renderer>(true), r => ActiveWithin(r.transform, model.transform)) :
                    model.GetComponentsInChildren<Renderer>();
                if (renderers.Length > 0)
                {
                    var bounds = renderers[0].bounds;
                    foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
                    float originalHeight = bounds.size.y;
                    if (originalHeight > .0001f)
                    {
                        house.Height = originalHeight;
                        if (changed.modelHeight > 0)
                        {
                            float factor = changed.modelHeight / originalHeight;
                            float bottom = bounds.min.y - house.Model.position.y;
                            var scale = house.Model.localScale;
                            scale.y = factor;
                            house.Model.localScale = scale;
                            // Keep the bottom fixed even when the FBX pivot is above the foundation.
                            house.Model.localPosition += Vector3.up * (bottom * (1 - factor));
                            house.Height = changed.modelHeight;
                        }
                    }
                }
                // Final scale and foundation offset are now known, including
                // negative X scale. Disable only audited optional colliders
                // before the model can activate; keep all renderer flags.
                if(admitted)RegisterStaticHouseColliders(house.Id, house.Model, model.transform);
                AttachRedEntry(house, changed.model);
                if(stageInactive)placement.SetActive(true);
                // Leave unmodified slots on their shared materials for the URP SRP Batcher.
                CityFinish.ApplyModel(house.Model, changed.finishes);
                if (house.Id == "350955214848") CityRadugaExteriorFinish.Apply(house.Model);
                return;
            }
            if (changed != null)
            {
                if (changed.facade > 0) walls = Detail(Facades[Mathf.Clamp(changed.facade - 1, 0, Facades.Length - 1)]);
                Decorate(house, changed, origin, rotation);
            }
            float height = house.Height;
            Vector3 At(Vector2 p, float y) => origin + rotation * new Vector3(p.x, y, p.y);
            foreach (var ring in house.Rings)
            {
                for (int p = 0; p < ring.Length; p++)
                {
                    var a = ring[p];
                    var b = ring[(p + 1) % ring.Length];
                    var wall = walls;
                    int facade = changed?.facade ?? 0;
                    if (ring == house.Rings[0] && changed?.wallColors != null && p < changed.wallColors.Length)
                    {
                        int color = changed.wallColors[p];
                        if (color > 0 && color <= Facades.Length) { facade = color; wall = Detail(Facades[color - 1]); }
                    }
                    if (changed?.wallFinish.Active == true)
                        wall = Styled(5, changed.wallFinish, facade > 0 ? (Color)Facades[Mathf.Min(facade, Facades.Length) - 1] : null);
                    wall.Quad(At(a, 0), At(a, height), At(b, height), At(b, 0));
                }
            }
            if (changed?.roofFinish.Active == true) roofs = Styled(6, changed.roofFinish);
            if (changed?.pitched == true && BuildRoof(house, roofs, origin, rotation)) return;
            for (int p = 0; p < house.Roof.Length; p += 3)
                roofs.Triangle(At(house.Roof[p], height), At(house.Roof[p + 1], height), At(house.Roof[p + 2], height), true);
        }

        private void AddSurfaces(CityOverrides edits, Material[] materials, PhysicsMaterial[] physics, bool collision)
        {
            const float size = 2;
            const int count = CityData.CellSize / (int)size;
            var painted = new Dictionary<Vector2Int, (int index, CityFinish finish)>();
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
                    painted[new Vector2Int(x, z)] = (Mathf.Clamp(surface.material, 0, 3), surface.finish);
                }
            }
            if (painted.Count == 0) return;
            var meshes = new Dictionary<(int index, CityFinish finish), MeshBuffer>();
            Vector3 Point(int x, int z) => new(x * size, GroundHeight + .13f, z * size);
            foreach (var (point, material) in painted)
            {
                int x = point.x, z = point.y;
                if (!meshes.ContainsKey(material)) meshes[material] = new MeshBuffer();
                meshes[material].Quad(Point(x, z), Point(x, z + 1), Point(x + 1, z + 1), Point(x + 1, z), true);
            }
            foreach (var (key, mesh) in meshes)
                AddMesh("Ручное покрытие", mesh, materials[7 + key.index], collision, physics[key.index], key.finish, soil: key.index < 2);
        }

        private void RenderRoad(Road road, MeshBuffer sidewalks, MeshBuffer streets, MeshBuffer lines)
        {
            if (TryRenderAuroraCourtRoad(road, sidewalks, streets, lines)) return;
#if UNITY_EDITOR
            if (road.Points.Length >= 2)
            {
                SurfaceEnds.Add((road, true));
                SurfaceEnds.Add((road, false));
            }
#endif
            Route10CrossingEndRepairs(road, streets);
            if (TryRenderRadugaSouthStageRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderTsimlyanskayaRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderMinersSouthStageRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderBarbarashaEastStageRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderFriendshipParkRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderRadugaFrontSiteRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderRadugaMallRearRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderExpansionYardStageRoad(road, sidewalks, streets, lines)) return;
            if (TryRenderQuarter8183StageRoad(road, sidewalks, streets, lines)) return;
            if (RenderBridgeSouthSeam(road, sidewalks, streets, lines)) return;
            if (road.Profile != null)
            {
                ProfileRoad(road, sidewalks, streets, lines);
                return;
            }
            if (TryRenderLogovoeRoad(road, sidewalks, streets, lines)) return;
            if (TryRoute10StockApproach(road, sidewalks, streets, lines)) return;
            if (TryRoute10RoundedFrontageWalk(road, sidewalks)) return;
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

        private static void Strip(MeshBuffer mesh, Vector3[] points, float halfWidth, float lift, float offset = 0)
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
                edges[i] = side * (1f / Mathf.Max(.45f, Mathf.Max(Vector3.Dot(side, previous), Vector3.Dot(side, next))));
            }
            for (int i = 0; i + 1 < points.Length; i++)
            {
                var a = points[i] + Vector3.up * lift;
                var b = points[i + 1] + Vector3.up * lift;
                mesh.Quad(a + edges[i] * (offset - halfWidth), a + edges[i] * (offset + halfWidth),
                    b + edges[i + 1] * (offset + halfWidth), b + edges[i + 1] * (offset - halfWidth), true);
            }
        }

        internal readonly HashSet<Collider> Soil = new();
        private readonly Dictionary<(int index, CityFinish finish, Color? color), MeshBuffer> styled = new();
        private MeshBuffer Styled(int index, CityFinish finish, Color? color = null)
        {
            var key = (index, finish, color);
            if (!styled.TryGetValue(key, out var buffer)) styled[key] = buffer = new MeshBuffer();
            return buffer;
        }

        private void AddMesh(string label, MeshBuffer data, Material material, bool collision,
            PhysicsMaterial physics, Color? tint, Transform parent)
            => AddMesh(label, data, material, collision, physics, default, tint, false, parent);

        private void AddMesh(string label, MeshBuffer data, Material material, bool collision,
            PhysicsMaterial physics = null, CityFinish finish = default, Color? tint = null, bool soil = false, Transform parent = null, CityGroundClearance.Layer groundLayer = 0)
        {
            if (data.Vertices.Count == 0) return;
            FitRoute10RailShoulder(label, data);
            // Only our generated surface meshes get the shared tangent-normal
            // variant. Preserve imported materials, user finishes and track colour.
            var detailedSurface=CityRoadSurfaceMaterials.ForGenerated(label,material,finish,groundLayer);
            bool roadDetail=detailedSurface!=material;
            material=detailedSurface;
            var projection=roadDetail?(parent?parent:transform).localToWorldMatrix:Matrix4x4.identity;
            // Reuse vertices on horizontal surfaces and coplanar vertical facade triangles.
            // Their UVs and normals coincide. Keep triangle order for road picking.
            var source = data.Vertices;
            var vertices = new List<Vector3>(source.Count);
            var indices = new int[source.Count];
            var uv = new List<Vector2>(source.Count);
            Vector3 previousNormal = default;
            for (int i = 0; i < source.Count; i += 3)
            {
                var a = source[i];
                var b = source[i + 1];
                var c = source[i + 2];
                var normal = Vector3.Cross(b - a, c - a);
                bool horizontal = Mathf.Abs(normal.y) >= Mathf.Max(Mathf.Abs(normal.x), Mathf.Abs(normal.z));
                // The two halves of a facade quad have the same unnormalised normal.
                var face = horizontal ? new Vector3(0, Mathf.Sign(normal.y), 0) : normal;
                bool planar = horizontal ? a.y == b.y && a.y == c.y : normal.y == 0;
                bool share = planar && i > 0 && face.Equals(previousNormal);
                for (int j = i; j < i + 3; j++)
                {
                    var p = source[j];
                    if (share)
                    {
                        int k = i - 3;
                        while (k < i && !source[k].Equals(p)) k++;
                        if (k < i)
                        {
                            indices[j] = indices[k];
                            continue;
                        }
                    }
                    indices[j] = vertices.Count;
                    vertices.Add(p);
                    var projected=roadDetail?projection.MultiplyPoint3x4(p):p;
                    uv.Add(horizontal ? new Vector2(projected.x, projected.z) * .2f :
                        new Vector2(Mathf.Abs(normal.z) >= Mathf.Abs(normal.x) ? projected.x : projected.z, projected.y) * .2f);
                }
                previousNormal = planar ? face : default;
            }
            var mesh = new Mesh { name = label, indexFormat = vertices.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(indices, 0);
            mesh.SetUVs(0, uv);
            mesh.RecalculateNormals();
            if(roadDetail)mesh.RecalculateTangents();
            ownedMeshes.Add(mesh);
            var child = new GameObject(label) { hideFlags = HideFlags.DontSave | HideFlags.NotEditable };
            child.transform.SetParent(parent ? parent : transform, false);
            var filter = child.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            RegisterGround(filter, groundLayer);
            var renderer = child.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            if (finish.Active) finish.Apply(renderer, 0, tint);
            else if (tint.HasValue)
            {
                var properties = MaterialProperties(material);
                properties.SetColor("_BaseColor", tint.Value);
                renderer.SetPropertyBlock(properties);
            }
            if (collision)
            {
                var collider = child.AddComponent<MeshCollider>();
                collider.sharedMesh = mesh;
#if UNITY_EDITOR
                if (data.faces.Count > 0) roadFaces.Add(collider, data.faces);
#endif
                if (soil) Soil.Add(collider);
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

        // CityWorld owns the generated chunk's lifetime. In Edit Mode
        // DestroyImmediate does not reliably invoke this non-ExecuteAlways
        // component's OnDestroy; a never-published build can also be inactive.
        // Explicitly release only this chunk's generated assets, and keep the
        // OnDestroy path as an idempotent fallback for external destruction.
        private bool buildAssetsReleased;
        internal void ReleaseBuildAssets()
        {
            if(buildAssetsReleased)return;
            buildAssetsReleased=true;
            ReleaseStaticCollisionRegistry();
            ReleaseMinersGlass();
            ReleaseGrassAssets();
            foreach(var cache in GetComponentsInChildren<CityStageMaterialCache>(true))
                if(cache)cache.Release();
            foreach(var mesh in ownedMeshes)
                if(mesh)
                {
                    if(Application.isPlaying)Destroy(mesh);
                    else DestroyImmediate(mesh);
                }
            ownedMeshes.Clear();
        }
        private void OnDestroy()=>ReleaseBuildAssets();
    }
}
