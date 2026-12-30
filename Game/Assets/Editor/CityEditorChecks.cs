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
                window.CheckFloorStamps();
            }
            finally
            {
                DestroyImmediate(window);
                Bind(original);
                Undo.ClearUndo(scratch);
                DestroyImmediate(scratch);
            }
        }

        private void CheckFloorStamps()
        {
            var normal = new Vector3(.1f, 1, .2f).normalized;
            var center = new Vector3(600, .1f, 850);
            floorAngle = 37;
            floorWidth = 2;
            floorLength = 3;
            floorKind = "image-test";
            sampleDiameter = .8f;
            floorOrigin = center;
            repeatFloor = true;
            for (int shape = 0; shape < 3; shape++)
            {
                floorShape = shape;
                var stamp = FloorStamp(center, normal);
                if (stamp.paintStyle != 6 + shape || stamp.kind != floorKind ||
                    stamp.Size != new Vector3(2, shape == 0 ? 2 : 3, 1) ||
                    Vector3.Dot(stamp.Rotation * Vector3.back, normal) < .9999f ||
                    Vector3.Distance(stamp.position, center + normal * .008f) > .0001f ||
                    stamp.floorTileMetres != .8f || stamp.floorOrigin != center ||
                    stamp.Clone().floorTileMetres != stamp.floorTileMetres)
                    throw new InvalidOperationException("Неверная форма или ориентация отпечатка пола");
            }
            repeatFloor = false;
            if (FloorStamp(center, normal).floorTileMetres != 0) throw new InvalidOperationException("Режим растягивания изменён");
            Debug.Log("FLOOR_STAMPS_PASS");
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
                var plants = new List<CityOverrides.Prop>
                {
                    new() { id = "lawn", kind = "LawnBlue", position = new Vector3(3, 0, 4), yaw = 23, scale = .98f },
                    new() { id = "pine", kind = "PineOld", stretch = new Vector3(.7f, 1, .7f) }
                };
                var stroke = StreetRevision.Planting(plants);
                scratch.Add(stroke);
                index.Load(common, merged, new[] { stroke });
                foreach (var item in plants)
                    if (JsonUtility.ToJson(item) != JsonUtility.ToJson(merged.props.Single(p => p.id == item.id)))
                        throw new InvalidDataException("Потеря параметров кисти " + item.kind);
                merged.props.RemoveAll(p => p.id == "lawn");
                merged.props.Single(p => p.id == "pine").yaw = 62;
                var edit = index.Diff(merged);
                scratch.Add(edit);
                index.Load(common, merged, new[] { edit, stroke });
                if (index.Conflicts.Any() || merged.props.Any(p => p.id == "lawn") ||
                    merged.props.Single(p => p.id == "pine").yaw != 62 || stroke.FindChange("pine").value.yaw != 0)
                    throw new InvalidDataException("История посадки, удаления и разворота дерева");
                Debug.Log("PLANT_HISTORY_PASS");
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

        private static void CheckRoadCurve()
        {
            var tip = new Vector3(762, 0, 915);
            foreach (float sign in new[] { -1f, 1f })
            foreach (float turn in new[] { -15f, 0f, 15f })
            {
                var direction = new Vector3(.45f, 0, .89f).normalized * sign;
                var side = Vector3.Cross(direction, Vector3.up);
                var target = tip + direction * 45 + side * turn;
                var extension = ExtensionPath(new[] { tip, target }, direction, 12);
                if (extension == null || extension[0] != tip || extension[^1] != target)
                    throw new InvalidDataException("Стык продолжения дороги.");
                var edge = Vector3.Cross((extension[1] - tip).normalized, Vector3.up);
                if ((edge-side).magnitude * 6 > .001f)
                    throw new InvalidDataException("Разрыв края полотна.");
                for (int i = 2; i < extension.Length; i++)
                    if (Vector3.Angle(extension[i-1]-extension[i-2], extension[i]-extension[i-1]) > 2.1f)
                        throw new InvalidDataException("Излом продолжения.");
            }
            if (ExtensionPath(new[] { tip, tip - Vector3.right * 3 }, Vector3.right, 12) != null)
                throw new InvalidDataException("Продолжение поверх исходной дороги.");
            var points = new[] { Vector3.zero, Vector3.right * 60, Vector3.right * 120 };
            var road = new CityChunk.Road { Points = points, Width = 12 };
            var span = RoadDrag.OnSpan(road, new Vector3(30, .075f, 4), 20);
            span.Follow(Vector3.forward * 2, false);
            span.Follow(Vector3.forward * 3, true);
            if (Mathf.Abs(span.preview.Points[span.anchor].z - 2.1f) > .0001f)
                throw new InvalidDataException("Shift изменил предыдущее смещение.");
            span.Follow(Vector3.forward * 4, false);
            if (span.source[span.anchor].x != 30 || Mathf.Abs(span.delta.z - 3.1f) > .0001f ||
                span.preview.Points.Any(p => (p.x <= 10 || p.x >= 50) && p.z != 0) ||
                road.Points.Length != 3 || road.Points.Any(p => p.z != 0))
                throw new InvalidDataException("Сдвиг участка между точками.");
            var bend = new RoadDrag(road, 1, 40);
            bend.Move(Vector3.forward * 3);
            var path = bend.preview.Points;
            if (path.Length < 20 || path[0] != points[0] || path[^1] != points[^1] ||
                path[bend.anchor].z != 3 || points[1].z != 0)
                throw new InvalidDataException("Изгиб дороги изменил исходник или концы.");
            for (int i = 1; i < path.Length; i++)
                if (path[i].x <= path[i-1].x || (i <= bend.anchor ? path[i].z < path[i-1].z : path[i].z > path[i-1].z))
                    throw new InvalidDataException("Нарушена плавность изгиба.");
            bend.Move(Vector3.forward * .01f);
            if (Mathf.Abs(path[bend.anchor].z - .01f) > .00001f)
                throw new InvalidDataException("Потерян сантиметровый сдвиг.");
            bend.Move(Vector3.zero);
            if (path.Any(p => p.z != 0)) throw new InvalidDataException("Остаточный сдвиг.");
            var single = new RoadDrag(road, 1, 0);
            single.Move(Vector3.up);
            if (single.preview.Points.Length != 3 || single.preview.Points[1].y != 1 ||
                single.preview.Points[0] != points[0] || single.preview.Points[2] != points[2])
                throw new InvalidDataException("Сдвиг одной точки.");
            float distance = ProjectRoad(new Vector3(75, 4, 5), points, out int segment, out Vector3 nearest);
            if (segment != 2 || nearest.x != 75 || distance != 5)
                throw new InvalidDataException("Выбор у края полотна.");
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
            CheckRoadCurve();
            static void Require(bool ok, string step)
            {
                if (!ok)
                    throw new InvalidDataException("Проверка редактора города — " + step);
            }
            static Vector3 Point(float x, float z = 512) => new(x, 0, z);
            var edits = world.Edits;
            world.ShowArea(Point(920), 1);
            var raduga = world.LoadedChunk(new Vector2Int(0, 1));
            var tram = raduga.SurfaceEnds.First(e => e.road.Profile?.avenue == true && e.start).road;
            var center = raduga.transform.localPosition + tram.Points[0];
            var lateral = Vector3.Cross(EndDirection(tram, true), Vector3.up).normalized;
            var savedProfile = newProfile;
            newProfile = new CityOverrides.RoadProfile { avenue = true, lanes = 4 };
            foreach (float offset in new[] { -7f, 0f, 7f })
            {
                var hit = NearbyEnd(center + lateral * offset);
                Require(hit.road == tram && hit.start, "привязка проспекта по рельсам");
            }
            Require(Mathf.Abs(tram.Width - tram.Profile.BedWidth - 18) < .001f, "ширина двух полотен Радуги");
            newProfile = savedProfile;
            joinChoices.Clear();
            foreach (var item in Defaults)
            {
                var prefab = Resources.Load<GameObject>("Street/" + item.kind);
                Require(prefab && prefab.GetComponentInChildren<MeshRenderer>() &&
                    prefab.GetComponentsInChildren<MeshRenderer>().All(r => r.sharedMaterials.All(m => m && m.enableInstancing)), item.kind);
                var dimensions = ModelSize(prefab);
                Require(dimensions.sqrMagnitude > 0 && float.IsFinite(dimensions.sqrMagnitude), "размер " + item.kind);
            }

            foreach (var kind in RoadKinds)
            {
                string key = CityRoadKit.PropPrefix + kind;
                var model = world.Street.Resolve(key);
                Require(Catalog.Count(x => x.kind == key) == 1 && model &&
                    model == Resources.Load<GameObject>(key) && ModelSize(model).sqrMagnitude > 0, key);
            }

            foreach (var model in RoadModels)
            {
                var road = new CityChunk.Road
                {
                    Kind = model.profile == null ? (byte)0 : (byte)2,
                    Profile = model.profile, Width = model.width, Points = new[] { Point(0), Point(36) }
                };
                if (road.Profile == null) continue;
                Require(road.Width >= road.Profile.MinimumWidth, model.title);
                for (int i = 0; i < road.LaneCount; i++)
                {
                    float distance = Mathf.Abs(road.LaneRoute(i)[0].z - 512);
                    Require(distance < road.Width / 2 && (!road.Profile.avenue ||
                        distance > CityOverrides.RoadProfile.TrackWidth / 2), "ось полосы " + model.title);
                }
            }

            Require(PlantNames.Distinct().Count() == PlantNames.Length, "повтор названия кисти");
            foreach (var group in PlantBrushes.GroupBy(b => b.path.Split('/')[0]))
            {
                if (group.Key == "Наборы") continue;
                var mixture = group.First().kinds;
                Require(mixture.Length > 1 && mixture.SequenceEqual(group.Skip(1).Select(b => b.kinds.Single())),
                    "состав смеси " + group.Key);
                foreach (var kind in mixture)
                {
                    var model = world.Street.Resolve(kind);
                    Require(CityChunk.Vegetation(kind) && MeasurePlant(model).radius > 0, "радиус " + kind);
                }
            }
            // Check the actual cloned objects as well as the source models.
            var testChunk = world.LoadedChunk(Vector2Int.zero);
            foreach (var brush in PlantBrushes.Where(b => b.kinds.Length > 1 &&
                b.path.Split('/')[0] is "Сосна" or "Поле" or "Газон" or "Лиственные" or "Хвойные"))
            foreach (var kind in brush.kinds)
            {
                var testPlant = new CityOverrides.Prop { id = "qa-" + kind, kind = kind, position = Point(745),
                    yaw = 23, scale = .87f, stretch = new Vector3(.75f, 1, .75f) };
                var root = testChunk.SpawnProp(testPlant);
                Require(root && root.gameObject.activeInHierarchy && root.localScale == testPlant.Size &&
                    root.GetComponent<Collider>() && root.GetComponent<LODGroup>().GetLODs()[0].renderers
                        .All(r => r && r.transform.IsChildOf(root)), "копия растения " + kind);
                var mesh = root.GetComponentInChildren<MeshFilter>().sharedMesh;
                var source = world.Street.Resolve(kind).GetComponentInChildren<MeshFilter>().sharedMesh;
                static long Indices(Mesh m) => Enumerable.Range(0, m.subMeshCount).Sum(i => (long)m.GetIndexCount(i));
                bool blades = CityChunk.FieldGrass(kind) || CityChunk.Lawn(kind);
                if (blades && SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null)
                    Require(mesh.bounds == source.bounds && Indices(mesh) < Indices(source) &&
                        !ShaderUtil.ShaderHasError(Resources.Load<Shader>("LawnBlade")), "геометрия травы " + kind);
                if (!blades) Require(mesh == source, "исходная крона " + kind);
                testChunk.Props.Remove(testPlant.id);
                DestroyImmediate(root.gameObject);
            }
            Debug.Log("PLANT_INSTANCES_PASS");
            var space = new PlantSpace();
            space.Add(Point(1021), new Footprint(6), true);
            Require(!space.Add(Point(1029), new Footprint(4)) && space.Add(Point(1032), new Footprint(4)) && !space.Add(Point(1032), new Footprint(1)),
                "перекрытие крон на границе участков и повторный мазок");

            var profile = Enumerable.Repeat(5f, Directions).ToArray();
            profile[0] = 2f;
            var narrow = new Footprint(5, profile);
            var rotated = new Footprint(5, profile, 90);
            Require(narrow.Reach(Vector2.right) < 2.1f && rotated.Reach(Vector2.right) > 4.9f,
                "расстояние с учётом поворота кроны");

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
                Require(chunk.SurfaceEnds.Any(e => e.road == section && e.start) &&
                        chunk.SurfaceEnds.Any(e => e.road == section && !e.start), "оба торца после разделения дороги");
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
            var samplePlant = edits.props.Last();
            var sampleCell = world.CellAt(samplePlant.position);
            bool VisiblePlant() => world.LoadedChunk(sampleCell).Props[samplePlant.id].gameObject.activeSelf;
            invisible.Add(Layer(samplePlant));
            ApplyLayers();
            ApplyLayers();
            Require(!VisiblePlant(), "скрытие зелени");
            world.Rebuild(sampleCell);
            ApplyLayers();
            Require(!VisiblePlant(), "скрытие зелени после перестройки");
            invisible.Clear();
            ApplyLayers();
            Require(VisiblePlant(), "возврат зелени");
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
            singleKind = "Linden"; // explicitly exercise the previous model; default is now approved 4K.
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
