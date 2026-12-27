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
            Debug.Log("KEMEROVO_TOOLS_PASS");
        }
    }
}
