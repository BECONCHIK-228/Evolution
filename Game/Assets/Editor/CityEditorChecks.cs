using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        // Batch only. Bind the scene to an in-memory asset so Save and Undo cannot touch ManualEdits.
        public static void VerifyTools()
        {
            if (!Application.isBatchMode)
                throw new InvalidOperationException("Запускай проверку через -batchmode.");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city = FindFirstObjectByType<CityWorld>();
            var original = city.Edits;
            var scratch = CreateInstance<CityOverrides>();
            var window = CreateInstance<CityEditorWindow>();
            void Bind(CityOverrides value)
            {
                using var serialized = new SerializedObject(city);
                serialized.FindProperty("edits").objectReferenceValue = value;
                serialized.ApplyModifiedPropertiesWithoutUndo();
                if (city.Edits != value)
                    throw new InvalidOperationException("Не удалось переключить набор правок");
            }
            try
            {
                Bind(scratch);
                window.world = city;
                window.CheckTools();
                window.CheckStreet();
                window.CheckWireCatalog();
                window.CheckHiddenRoadPlanting();
                window.CheckStreamedRectangle();
            }
            finally
            {
                DestroyImmediate(window);
                Bind(original);
                Undo.ClearUndo(scratch);
                DestroyImmediate(scratch);
            }
        }

        private void CheckStreet()
        {
            var scratch = new List<ScriptableObject>();
            CityOverrides Empty()
            {
                var value = CreateInstance<CityOverrides>();
                scratch.Add(value);
                return value;
            }
            try
            {
                var common = Empty();
                common.props.Add(new CityOverrides.Prop { id = "source", kind = "Bench" });
                var a = Empty();
                var b = Empty();
                var merged = Empty();
                var index = new StreetRevision.Index();
                index.Load(common, a, Array.Empty<StreetRevision>());
                a.props[0].yaw = 33;
                a.props.Add(new CityOverrides.Prop { id = "first", kind = "Board" });
                var first = index.Diff(a);
                scratch.Add(first);
                index.Load(common, b, Array.Empty<StreetRevision>());
                b.props[0].yaw = 17;
                b.props.Add(new CityOverrides.Prop { id = "second", kind = "Garage" });
                var second = index.Diff(b);
                scratch.Add(second);
                index.Load(common, merged, new[] { first, second });
                if (merged.props.Count != 3 || index.Conflicts.Single() != "source")
                    throw new InvalidDataException("Потеря независимой правки или пропуск конфликта");
                merged.props.Single(p => p.id == "source").yaw = 17;
                var decision = index.Diff(merged, "source");
                scratch.Add(decision);
                index.Load(common, merged, new[] { second, decision, first });
                if (index.Conflicts.Any() || merged.props.Single(p => p.id == "source").yaw != 17)
                    throw new InvalidDataException("Повторный конфликт после явного выбора");
                var overlay = Resources.Load<Material>("StreetOverlay");
                if (!overlay || ShaderUtil.ShaderHasError(overlay.shader))
                    throw new InvalidDataException("Декали");
                world.ShowArea(new Vector3(700, 0, 500), 1);
                int before = world.Street.props.Count;
                tool = 5;
                sketch.AddRange(new[] { new Vector3(610, 0, 512), new Vector3(630, 0, 512), new Vector3(650, 0, 520) });
                BuildLine();
                if (world.Street.props.Count <= before + 5)
                    throw new InvalidDataException("Провода");
                var anchor = world.Street.props.Single(p => p.path is { Length: > 0 });
                var originalId = anchor.id;
                StartLineEdit(anchor);
                sketch[1] = new Vector3(630, 0, 515);
                BuildLine();
                var updated = world.Street.props.Single(p => p.id == originalId);
                if (world.Street.props.Select(p => p.id).Distinct().Count() != world.Street.props.Count ||
                    (updated.position + updated.Rotation * Vector3.Scale(updated.path[1], updated.Size) - new Vector3(630, 0, 515)).sqrMagnitude > .001f)
                    throw new InvalidDataException("Изменение опор линии");
                Debug.Log($"STREET_PASS: {Defaults.Length} моделей, декали, провода и совмещение версий.");
            }
            finally
            {
                foreach (var asset in scratch)
                    DestroyImmediate(asset);
            }
        }

        private void CheckWireCatalog()
        {
            foreach (string kind in new[] { "Pipe", "Cable" })
            {
                string key = "Panos.recent." + kind;
                bool hadRecent = EditorPrefs.HasKey(key);
                string recent = EditorPrefs.GetString(key);
                try
                {
                    int before = world.Street.props.Count;
                    tool = 5;
                    sketch.AddRange(new[] { new Vector3(680, 0, 530), new Vector3(700, 0, 530) });
                    Choose(kind);
                    if (tool != 5 || sketch.Count != 2 || propKind != kind)
                        throw new InvalidDataException("Потерян черновик проводов при выборе модели " + kind);
                    BuildLine();
                    var built = world.Street.props.Skip(before).ToArray();
                    if (built.Length == 0 || !built.Any(p => p.kind == kind) ||
                        (kind == "Pipe" && built.Any(p => p.kind != "Pipe")) ||
                        (kind == "Cable" && !built.Any(p => p.kind == "Pole")))
                        throw new InvalidDataException("Построена неверная линия " + kind);
                }
                finally
                {
                    if (hadRecent) EditorPrefs.SetString(key, recent);
                    else EditorPrefs.DeleteKey(key);
                }
            }
            Debug.Log("KEMEROVO_WIRE_CATALOG_PASS");
        }

        private void CheckHiddenRoadPlanting()
        {
            world.ShowArea(new Vector3(512, 0, 512), 1);
            // Ordinary asphalt within the base map, not a transient test object.
            var point = new Vector3(1011.35f, 0, 222.67f);
            Physics.SyncTransforms();
            var rayOrigin = point + Vector3.up * 1000;
            bool HasRoad() => Physics.RaycastAll(rayOrigin, Vector3.down, 1005)
                .Any(hit => hit.collider.name == "Дорожное полотно");
            if (!HasRoad() || TryPlant(ref point))
                throw new InvalidDataException("Проверка скрытой дороги: нет обычного асфальта");
            var soil = new Vector3(745, 0, 512);
            bool foundSoil = false;
            for (int z = -20; z <= 20 && !foundSoil; z += 5)
            for (int x = -20; x <= 20 && !foundSoil; x += 5)
            {
                var candidate = new Vector3(745 + x, 0, 512 + z);
                if (TryPlant(ref candidate)) { soil = candidate; foundSoil = true; }
            }
            if (!foundSoil) throw new InvalidDataException("Проверка скрытой дороги: нет грунта.");
            baseHidden.Add("Дороги");
            ApplyLayers();
            Physics.SyncTransforms();
            try
            {
                if (HasRoad() || TryPlant(ref point) || HasRoad())
                    throw new InvalidDataException("Скрытый асфальт должен запрещать посадку и оставаться скрытым.");
                if (!TryPlant(ref soil))
                    throw new InvalidDataException("Скрытие дорог запретило посадку на обычном грунте.");
                int before = world.Street.props.Count;
                erasePlants = false;
                lastPlant = null;
                vegetationRadius = 1;
                density = .25f;
                PaintPlants(point);
                FinishProps();
                if (world.Street.props.Count != before)
                    throw new InvalidDataException("Кисть разместила зелень на скрытой дороге.");
                propKind = "Birch";
                avoid = true;
                Scatter(point);
                FinishProps();
                if (world.Street.props.Count != before)
                    throw new InvalidDataException("Кисть объектов разместила объект на скрытой дороге.");
                ResetPropTool();
            }
            finally
            {
                baseHidden.Remove("Дороги");
                ApplyLayers();
                Physics.SyncTransforms();
            }
            if (!HasRoad())
                throw new InvalidDataException("Слой дороги не восстановился.");
            Debug.Log("KEMEROVO_HIDDEN_ROAD_PASS");
        }

        private void CheckStreamedRectangle()
        {
            var a = new Vector3(512, 0, 256);
            var b = new Vector3(3584, 0, 276);
            world.ShowArea(a, 2);
            if (!world.LoadedChunk(world.CellAt(a)))
                throw new InvalidDataException("Первый угол не загружен.");
            world.ShowArea(b, 2);
            var start = world.CellAt(a);
            if (world.LoadedChunk(start) || !world.LoadedChunk(world.CellAt(b)))
                throw new InvalidDataException("Ожидалась выгрузка первого угла.");
            var edits = world.Edits;
            int before = edits.surfaces.Count;
            Undo.IncrementCurrentGroup();
            material = 2;
            Paint((a + b) * .5f, new Vector2(b.x - a.x, b.z - a.z), false);
            Undo.FlushUndoRecordObjects();
            var cells = edits.surfaces.Skip(before).Select(s => s.cell).ToArray();
            if (!cells.SequenceEqual(Enumerable.Range(0, 4).Select(x => new Vector2Int(x, 0))))
                throw new InvalidDataException("Прямоугольник потерял выгруженные участки.");
            Undo.PerformUndo();
            if (edits.surfaces.Count != before)
                throw new InvalidDataException("Отмена прямоугольника.");
            Undo.PerformRedo();
            if (edits.surfaces.Count != before + 4)
                throw new InvalidDataException("Повтор прямоугольника.");
            world.ShowArea(a, 1);
            Physics.SyncTransforms();
            var sample = new Vector3(768, 5, 266);
            if (!Physics.RaycastAll(sample, Vector3.down, 10).Any(hit =>
                hit.collider.name == "Ручное покрытие" && hit.collider.GetComponentInParent<CityChunk>()?.Cell == start))
                throw new InvalidDataException("Покрытие не появилось при возвращении к первому углу.");
            Debug.Log("KEMEROVO_STREAMED_RECTANGLE_PASS");
        }

        private void CheckTools()
        {
            static void Require(bool ok, string step)
            {
                if (!ok)
                    throw new InvalidDataException("Проверка редактора города — " + step);
            }
            static Vector3 Point(float x, float z = 512) => new(x, 0, z);
            var edits = world.Edits;
            world.ShowArea(Point(920), 1);
            foreach (var item in Defaults)
            {
                var prefab = Resources.Load<GameObject>("Street/" + item.kind);
                Require(prefab && prefab.GetComponentInChildren<MeshRenderer>() &&
                    prefab.GetComponentsInChildren<MeshRenderer>().All(r => r.sharedMaterials.All(m => m && m.enableInstancing)), item.kind);
                var dimensions = ModelSize(prefab);
                Require(dimensions.sqrMagnitude > 0 && float.IsFinite(dimensions.sqrMagnitude), "размер " + item.kind);
            }

            propKind = "Bench";
            lineProps = true;
            StampProps(Point(1022, 524));
            StampProps(Point(1026, 524));
            Require(edits.props.Count == 3, "ряд между участками");
            Undo.PerformUndo();
            Require(edits.props.Count == 0, "отмена ряда");
            Undo.PerformRedo();
            world.ShowArea(Point(920), 1);
            Require(edits.props.Count == 3, "повтор ряда");
            foreach (var p in edits.props)
                p.group = "original";
            CopyProps(edits.props);
            propPaste = true;
            StampProps(Point(980, 540));
            Require(edits.props.Count == 6 && edits.props.Last().group != "original" &&
                edits.props.Select(p => p.id).Distinct().Count() == 6, "независимость копии");

            roadPath.AddRange(new[] { Point(965), Point(1005), Point(1075) });
            roadWidth = 10;
            newProfile = new CityOverrides.RoadProfile
            {
                lanes = 4,
                curbs = true,
                lamps = true,
                fences = true,
                signal = true,
                stop = true,
                sign = true,
                crossing = true,
                smooth = true,
                parking = true
            };
            CommitRoad();
            Undo.FlushUndoRecordObjects();
            Require(edits.roads.Count == 2 && edits.roads.Count(r => r.profile.crossing) == 1, "переход на стыке");
            foreach (var road in edits.roads)
            {
                var chunk = world.LoadedChunk(road.cell);
                var section = chunk.Roads.Single(r => r.Id == road.id);
                Require(section.LaneCount == 4, "полосы");
                var first = section.LaneRoute(0);
                var last = section.LaneRoute(3);
                Require(Vector3.Dot(first[^1] - first[0], last[^1] - last[0]) < 0, "направление полос");
                foreach (var kind in new[] { "Бордюры", "Lamp", "Fence", "Разметка" })
                    Require(chunk.transform.Find(kind), kind);
                foreach (var kind in new[] { "Stop", "Sign", "Signal" })
                    Require((chunk.transform.Find(kind) != null) == road.profile.crossing, kind);
            }

            Require(!Triangulate(new[] { Vector2.zero, Vector2.one, Vector2.up, Vector2.right }, out _), "самопересечение");
            plan.AddRange(new[] { Point(890, 490), Point(910, 490), Point(910, 510), Point(890, 510) });
            newFloors = 12;
            CommitPlan();
            Undo.FlushUndoRecordObjects();
            world.Clear();
            world.ShowArea(Point(920), 1);
            Require(world.LoadedChunk(Vector2Int.zero).Houses.Any(h => h.Id == houseId && h.Height == 36), "высота дома");
            Require(edits.props.All(p => world.LoadedChunk(world.CellAt(p.position)).Props.ContainsKey(p.id)), "повторная загрузка");
            var grass = new CityOverrides.Surface
            {
                cell = Vector2Int.zero,
                center = new Vector2(990, 512),
                size = Vector2.one * 10,
                material = 0
            };
            edits.surfaces.Add(grass);
            world.Rebuild(grass.cell);
            vegetationRadius = 1;
            PaintPlants(Point(990));
            PaintPlants(Point(900, 500));
            FinishProps();
            Require(edits.props.Count == 6, "посадка на дороге или на доме");
            vegetationRadius = 12;
            PaintPlants(Point(745));
            FinishProps();
            Require(edits.props.Count > 6, "кисть");
            erasePlants = true;
            vegetationRadius = 15;
            PaintPlants(Point(745));
            FinishProps();
            Require(edits.props.Count == 6, "ластик");
            Undo.PerformUndo();
            Require(edits.props.Count > 6, "отмена мазка");
            Undo.PerformRedo();
            Require(edits.props.Count == 6, "повтор мазка");
            world.ShowArea(Point(920), 1);
            Physics.SyncTransforms();
            var ray = new Ray(Point(900, 500) + Vector3.up * 100, Vector3.down);
            var roof = PlantTarget(ray).Value;
            plantSurface = 1;
            var ground = PlantTarget(ray).Value;
            Require(roof.y - ground.y > 35, "крыша и земля");
            plantYaw = 23.75f;
            plantScale = 1.35f;
            PlaceSinglePlant(roof);
            var tree = edits.props.Last();
            Require(edits.props.Count == 7 && tree.kind == "Linden" && tree.position == roof &&
                tree.scale == plantScale && tree.yaw == plantYaw, "точная посадка");
            string treeId = tree.id;
            Undo.PerformUndo();
            Require(edits.props.Count == 6, "отмена посадки");
            Undo.PerformRedo();
            world.ShowArea(Point(920), 1);
            Require(world.LoadedChunk(Vector2Int.zero).Props[treeId].position == roof, "повтор посадки");
            var shader = Resources.Load<Shader>("CityFinish");
            Require(shader && !ShaderUtil.ShaderHasError(shader), "шейдер поверхности");
            var finish = CityFinish.Preset(CityFinish.Pattern.Wood);
            var placed = edits.props.Single(p => p.id == treeId);
            var treePrefab = edits.Resolve(placed.kind);
            var original = treePrefab.GetComponentInChildren<MeshRenderer>().sharedMaterials;
            var slot = original.First().name;
            Modify(new() { placed }, p => p.finishes = ReplaceFinish(p.finishes, slot, finish));
            var copy = placed.Clone();
            copy.finishes = ReplaceFinish(copy.finishes, "", default);
            Require(placed.finishes.Length == 1 && copy.finishes.Length == 0, "фактура копии");
            var building = edits.buildings.First(b => b.id == houseId);
            building.wallFinish = CityFinish.Preset(CityFinish.Pattern.Brick);
            building.roofFinish = CityFinish.Preset(CityFinish.Pattern.Steel);
            foreach (var road in edits.roads)
            {
                road.pavement = CityFinish.Preset(CityFinish.Pattern.Asphalt);
                road.walk = CityFinish.Preset(CityFinish.Pattern.Concrete);
            }
            edits.surfaces.Last().finish = CityFinish.Preset(CityFinish.Pattern.Grass);
            world.Rebuild(Vector2Int.zero);
            var loaded = world.LoadedChunk(Vector2Int.zero);
            var applied = loaded.Props[treeId].GetComponentInChildren<MeshRenderer>();
            var slots = applied.sharedMaterials;
            for (int i = 0; i < slots.Length; i++)
                Require(original[i].name == slot ? slots[i].shader == shader : slots[i] == original[i], "отдельный материал");
            var block = new MaterialPropertyBlock();
            applied.GetPropertyBlock(block, 0);
            Require(Mathf.Approximately(block.GetVector("_Profile").y, .005f) &&
                treePrefab.GetComponentInChildren<MeshRenderer>().sharedMaterial.shader != shader, "зерно и исходная модель");
            var styled = loaded.GetComponentsInChildren<MeshRenderer>().Where(r => r.sharedMaterial && r.sharedMaterial.shader == shader).ToList();
            foreach (string label in new[] { "Фасады", "Крыши", "Дорожное полотно", "Тротуары и дорожки", "Ручное покрытие" })
                Require(styled.Any(r => r.name == label), label);
            Require(world.IsSoil(styled.First(r => r.name == "Ручное покрытие").GetComponent<Collider>()), "тип грунта");
            Debug.Log("KEMEROVO_FINISH_PASS");
            var prop = placed.Clone();
            var size = PropSize(prop);
            var target = new Vector3(3.75f, 7.5f, 2.25f);
            prop.stretch = Vector3.Scale(Stretch(prop), SizeRatio(size, target));
            prop.mirror = true;
            prop.yaw += 90;
            Require(Vector3.Distance(PropSize(prop), target) < .001f && PropSize(placed) == size, "размер копии по локальным осям");
            keepShape = true;
            Require(SizeRatio(Vector3.one, new Vector3(1, 2, 1)) == Vector3.one * 2, "сохранение пропорций");
            keepShape = false;

            var house = loaded.Houses.Single(h => h.Id == houseId);
            var resized = new Vector3(32, 18, 12);
            ResizeHouse(house, building, SizeRatio(HouseSize(house, building), resized));
            world.Rebuild(Vector2Int.zero);
            house = world.LoadedChunk(Vector2Int.zero).Houses.Single(h => h.Id == houseId);
            Require(Vector3.Distance(HouseSize(house, building), resized) < .001f, "габариты дома");
            Require(house.Roof.All(v => Mathf.Abs(v.x) <= 16.001f && Mathf.Abs(v.y) <= 6.001f), "крыша после масштабирования");

            building.model = Resources.Load<GameObject>("Street/Bench");
            building.blenderModel = true;
            world.Rebuild(Vector2Int.zero);
            house = world.LoadedChunk(Vector2Int.zero).Houses.Single(h => h.Id == houseId);
            float Bottom() => house.Model.GetComponentsInChildren<Renderer>().Min(r => r.bounds.min.y);
            var bottom = Bottom();
            var ratios = SizeRatio(HouseSize(house, building), target);
            ResizeHouse(house, building, ratios);
            ApplyModelSize(house, ratios);
            Require(Mathf.Abs(Bottom() - bottom) < .001f, "основание при растягивании");
            var snapshot = SnapshotHouse(house);
            Require(snapshot.modelScale == building.modelScale && snapshot.modelHeight == building.modelHeight, "копия модели");
            world.Rebuild(Vector2Int.zero);
            house = world.LoadedChunk(Vector2Int.zero).Houses.Single(h => h.Id == houseId);
            Require(house.Model.localScale.x < 0 && Mathf.Abs(Bottom() - bottom) < .001f &&
                Vector3.Distance(HouseSize(house, building), target) < .001f, "перезагрузка модели");
            Debug.Log("KEMEROVO_DIMENSIONS_PASS");
            Debug.Log("KEMEROVO_TOOLS_PASS");
        }
    }
}
