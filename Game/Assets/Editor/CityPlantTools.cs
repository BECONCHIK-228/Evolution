using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private int plantTool, plantSurface;
        private string singleKind = "Park4K_Leafy";
        private float plantYaw, plantScale = 1, plantLift;

        private readonly Dictionary<GameObject, Texture2D> catalogIcons = new();
        private PreviewRenderUtility catalogStudio;
        private readonly Dictionary<GameObject, Hash128> iconVersions = new();

        private static Hash128 IconVersion(GameObject model) =>
            AssetDatabase.GetAssetDependencyHash(AssetDatabase.GetAssetPath(model));

        private void RefreshCatalogIcons()
        {
            plantBounds.Clear();
            // Saving a placement creates a history asset. Keep the icons unless their sources changed.
            if (iconVersions.Any(pair => !pair.Key || IconVersion(pair.Key) != pair.Value))
            {
                ClearCatalogIcons();
                Repaint();
            }
        }

        private void ClearCatalogIcons()
        {
            foreach (var icon in catalogIcons.Values)
                if (icon) DestroyImmediate(icon);
            catalogIcons.Clear();
            if (largeIcon) DestroyImmediate(largeIcon);
            previewModel = null;
            iconVersions.Clear();
            catalogStudio?.Cleanup();
            catalogStudio = null;
        }

        // FBX previews can ignore the root rotation. Use the same transforms as the Scene tool.
        private Texture2D CatalogIcon(GameObject model)
        {
            if (catalogIcons.TryGetValue(model, out var cached)) return cached;
            iconVersions[model] = IconVersion(model);
            return catalogIcons[model] = RenderCatalogModel(model, Quaternion.Euler(12, 156, 0), 144);
        }

        private Texture2D RenderCatalogModel(GameObject model, Quaternion rotation, int resolution)
        {
            var filters = CatalogVisibleFilters(model);
            var view = Matrix4x4.Rotate(Quaternion.Inverse(rotation));
            var bounds = MeshBounds(filters, view);
            if (bounds.size == Vector3.zero) return null;

            var studio = catalogStudio ??= new PreviewRenderUtility();
            studio.BeginStaticPreview(new Rect(0, 0, resolution, resolution));
            var camera = studio.camera;
            camera.orthographic = true;
            camera.orthographicSize = Mathf.Max(.01f, bounds.extents.x, bounds.extents.y) * 1.09f;
            camera.transform.SetPositionAndRotation(rotation * (bounds.center - Vector3.forward * (bounds.extents.z + 1)), rotation);
            camera.nearClipPlane = .01f;
            camera.farClipPlane = bounds.size.z + 2;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.32f, .34f, .36f);
            studio.lights[0].transform.rotation = Quaternion.Euler(42, rotation.eulerAngles.y - 15, 0);
            studio.lights[0].intensity = 1.4f;
            studio.lights[1].intensity = .55f;
            foreach (var filter in filters)
            {
                if (!filter.sharedMesh || !filter.TryGetComponent<MeshRenderer>(out var renderer)) continue;
                var materials = renderer.sharedMaterials;
                for (int i = 0; i < Mathf.Min(materials.Length, filter.sharedMesh.subMeshCount); i++)
                    if (materials[i]) studio.DrawMesh(filter.sharedMesh, filter.transform.localToWorldMatrix, materials[i], i);
            }
            studio.Render(true);
            var icon = studio.EndStaticPreview();
            icon.hideFlags = HideFlags.HideAndDontSave;
            return icon;
        }

        private static MeshFilter[] CatalogVisibleFilters(GameObject model)
        {
            var filters=model.GetComponentsInChildren<MeshFilter>();
            if (!CityApprovedPool.Plant(model.name) && model.name is not ("YardBalance" or "YardSteps" or "YardBars"))
                return filters;
            var near = model.GetComponentInChildren<LODGroup>();
            if (!near) return filters;
            var lods=near.GetLODs();
            if (lods.Length==0 || lods[0].renderers==null || lods[0].renderers.Length==0) return filters;
            var first=new HashSet<Renderer>(lods[0].renderers);
            return filters.Where(f=>f.TryGetComponent<Renderer>(out var r)&&first.Contains(r)).ToArray();
        }
        [MenuItem("pAnos/Кемерово/Объекты/Утверждённый пул")]
        public static void OpenApprovedPool()
        {
            var window=GetWindow<CityEditorWindow>("Кемерово");
            window.FinishProps();
            window.world=FindFirstObjectByType<CityWorld>();
            window.SwitchCityMode(Mode.Objects);
            window.category=ApprovedCategory;
            window.query="";window.onlyStars=false;window.scroll=Vector2.zero;
            window.Repaint();SceneView.RepaintAll();
        }
        [MenuItem("pAnos/Кемерово/Зелень/4K · Парк/Сосны")]
        private static void BrushApprovedPine()=>OpenBrush("4K · Сосны/Смесь");
        [MenuItem("pAnos/Кемерово/Зелень/4K · Парк/Лиственные")]
        private static void BrushApprovedLeafy()=>OpenBrush("4K · Лиственные/Смесь");
        [MenuItem("pAnos/Кемерово/Зелень/4K · Парк/Кусты")]
        private static void BrushApprovedBush()=>OpenBrush("4K · Кусты/Смесь");

        private static void OpenPlantTool(string selection, bool brush)
        {
            var window = GetWindow<CityEditorWindow>("Кемерово");
            window.FinishProps();
            window.SwitchCityMode(Mode.Plants);
            window.plantTool = brush ? 1 : 0;
            window.erasePlants = false;
            if (brush)
            {
                window.plant = System.Array.IndexOf(PlantNames, selection);
                window.summerDensity = DefaultPlantDensity(PlantBrushes[window.plant].kinds[0]);
            }
            else window.singleKind = selection;
            window.scroll = Vector2.zero;
            window.Repaint();
            SceneView.RepaintAll();
        }

        private const string BrushMenu = "pAnos/Кемерово/Зелень/Архив · прежние кисти/";
        private static void OpenBrush(string path) => OpenPlantTool(path, true);

        [MenuItem(BrushMenu + "Сосна/Смесь сосен", false, 0)]
        private static void BrushPineForestMix() => OpenBrush("Сосна/Смесь сосен");
        [MenuItem(BrushMenu + "Сосна/Сосна лесная", false, 1)]
        private static void BrushPineForest() => OpenBrush("Сосна/Сосна лесная");
        [MenuItem(BrushMenu + "Сосна/Сосна раскидистая", false, 2)]
        private static void BrushPineWide() => OpenBrush("Сосна/Сосна раскидистая");
        [MenuItem(BrushMenu + "Сосна/Сосна старая", false, 3)]
        private static void BrushPineOld() => OpenBrush("Сосна/Сосна старая");
        [MenuItem(BrushMenu + "Поле/Смесь полевых трав", false, 0)]
        private static void BrushFieldFescueMix() => OpenBrush("Поле/Смесь полевых трав");
        [MenuItem(BrushMenu + "Поле/Овсяница", false, 1)]
        private static void BrushFieldFescue() => OpenBrush("Поле/Овсяница");
        [MenuItem(BrushMenu + "Поле/Тимофеевка", false, 2)]
        private static void BrushFieldTimothy() => OpenBrush("Поле/Тимофеевка");
        [MenuItem(BrushMenu + "Поле/Вейник", false, 3)]
        private static void BrushFieldReed() => OpenBrush("Поле/Вейник");
        [MenuItem(BrushMenu + "Газон/Смесь газонных трав", false, 0)]
        private static void BrushLawnBlueMix() => OpenBrush("Газон/Смесь газонных трав");
        [MenuItem(BrushMenu + "Газон/Газон мятлик", false, 1)]
        private static void BrushLawnBlue() => OpenBrush("Газон/Газон мятлик");
        [MenuItem(BrushMenu + "Газон/Газон тонкий", false, 2)]
        private static void BrushLawnFine() => OpenBrush("Газон/Газон тонкий");
        [MenuItem(BrushMenu + "Газон/Газон сочный", false, 3)]
        private static void BrushLawnFresh() => OpenBrush("Газон/Газон сочный");
        [MenuItem(BrushMenu + "Лиственные/Смесь лиственных", false, 0)]
        private static void BrushBirchMix() => OpenBrush("Лиственные/Смесь лиственных");
        [MenuItem(BrushMenu + "Лиственные/Берёза", false, 1)]
        private static void BrushBirch() => OpenBrush("Лиственные/Берёза");
        [MenuItem(BrushMenu + "Лиственные/Дуб", false, 2)]
        private static void BrushOak() => OpenBrush("Лиственные/Дуб");
        [MenuItem(BrushMenu + "Лиственные/Липа", false, 3)]
        private static void BrushLinden() => OpenBrush("Лиственные/Липа");
        [MenuItem(BrushMenu + "Лиственные/Тополь", false, 4)]
        private static void BrushPoplar() => OpenBrush("Лиственные/Тополь");
        [MenuItem(BrushMenu + "Лиственные/Рябина", false, 5)]
        private static void BrushRowan() => OpenBrush("Лиственные/Рябина");
        [MenuItem(BrushMenu + "Лиственные/Ива", false, 6)]
        private static void BrushWillow() => OpenBrush("Лиственные/Ива");
        [MenuItem(BrushMenu + "Хвойные/Смесь хвойных", false, 0)]
        private static void BrushPineMix() => OpenBrush("Хвойные/Смесь хвойных");
        [MenuItem(BrushMenu + "Хвойные/Сосна обыкновенная", false, 1)]
        private static void BrushPine() => OpenBrush("Хвойные/Сосна обыкновенная");
        [MenuItem(BrushMenu + "Хвойные/Ель", false, 2)]
        private static void BrushSpruce() => OpenBrush("Хвойные/Ель");
        [MenuItem(BrushMenu + "Кустарники/Смесь кустарников", false, 0)]
        private static void BrushBushMix() => OpenBrush("Кустарники/Смесь кустарников");
        [MenuItem(BrushMenu + "Кустарники/Куст", false, 1)]
        private static void BrushBush() => OpenBrush("Кустарники/Куст");
        [MenuItem(BrushMenu + "Кустарники/Сирень", false, 2)]
        private static void BrushLilac() => OpenBrush("Кустарники/Сирень");
        [MenuItem(BrushMenu + "Кустарники/Изгородь", false, 3)]
        private static void BrushHedge() => OpenBrush("Кустарники/Изгородь");
        [MenuItem(BrushMenu + "Травы/Смесь трав", false, 0)]
        private static void BrushGrassMix() => OpenBrush("Травы/Смесь трав");
        [MenuItem(BrushMenu + "Травы/Трава", false, 1)]
        private static void BrushGrass() => OpenBrush("Травы/Трава");
        [MenuItem(BrushMenu + "Травы/Разнотравье", false, 2)]
        private static void BrushMeadow() => OpenBrush("Травы/Разнотравье");
        [MenuItem(BrushMenu + "Цветы/Смесь цветов", false, 0)]
        private static void BrushDaisyMix() => OpenBrush("Цветы/Смесь цветов");
        [MenuItem(BrushMenu + "Цветы/Ромашки", false, 1)]
        private static void BrushDaisy() => OpenBrush("Цветы/Ромашки");
        [MenuItem(BrushMenu + "Цветы/Иван-чай", false, 2)]
        private static void BrushFireweed() => OpenBrush("Цветы/Иван-чай");
        [MenuItem(BrushMenu + "Наборы/Двор", false, 0)]
        private static void BrushYard() => OpenBrush("Наборы/Двор");
        [MenuItem(BrushMenu + "Наборы/Лес", false, 1)]
        private static void BrushForest() => OpenBrush("Наборы/Лес");
        [MenuItem(BrushMenu + "Наборы/Парк", false, 2)]
        private static void BrushPark() => OpenBrush("Наборы/Парк");
        [MenuItem(BrushMenu + "Наборы/Пустырь", false, 3)]
        private static void BrushLot() => OpenBrush("Наборы/Пустырь");
        [MenuItem(BrushMenu + "Наборы/Обочина", false, 4)]
        private static void BrushVerge() => OpenBrush("Наборы/Обочина");

        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Поле/Овсяница")]
        private static void SelectFieldFescue() => OpenPlantTool("FieldFescue", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Поле/Тимофеевка")]
        private static void SelectFieldTimothy() => OpenPlantTool("FieldTimothy", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Поле/Вейник")]
        private static void SelectFieldReed() => OpenPlantTool("FieldReed", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Газон/Мятлик")]
        private static void SelectLawnBlue() => OpenPlantTool("LawnBlue", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Газон/Тонкий")]
        private static void SelectLawnFine() => OpenPlantTool("LawnFine", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Газон/Сочный")]
        private static void SelectLawnFresh() => OpenPlantTool("LawnFresh", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Сосны/Лесная")]
        private static void SelectPineForest() => OpenPlantTool("PineForest", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Сосны/Раскидистая")]
        private static void SelectPineWide() => OpenPlantTool("PineWide", false);
        [MenuItem("pAnos/Кемерово/Зелень/Архив · прежние виды/Сосны/Старая")]
        private static void SelectPineOld() => OpenPlantTool("PineOld", false);

        float plantVariation=.1f;
        int plantSequence=System.Environment.TickCount;
        void PlantVariationPanel()
        {
            plantVariation=EditorGUILayout.Slider("Разброс формы",plantVariation,0,.24f);
            GUILayout.Label("0 — исходные пропорции. Вариант сохраняется с растением.",EditorStyles.wordWrappedMiniLabel);
        }
        Vector3 VariationSize(float x,float y,float z)=>Vector3.one+new Vector3(x*2-1,y*2-1,z*2-1)*plantVariation;
        int? sampledPlant;
        Vector4 plantSamples;
        // The ghost and the stamp share one random draw. Moving the pointer
        // does not change the plant, allocate a Random or create a history record.
        void NextPlantPose(out Vector3 stretch,out float yaw)
        {
            stretch=Vector3.one;
            yaw=plantYaw;
            if(plantVariation<=0||!CityApprovedPool.Plant(singleKind))return;
            if(sampledPlant!=plantSequence)
            {
                var rng=new System.Random(plantSequence);
                float Value()=>(float)rng.NextDouble();
                plantSamples=new Vector4(Value(),Value(),Value(),Value());
                sampledPlant=plantSequence;
            }
            stretch=VariationSize(plantSamples.x,plantSamples.y,plantSamples.z);
            yaw+=(plantSamples.w*2-1)*plantVariation*150;
        }
        CityOverrides.Prop NextPlant(Vector3 point)
        {
            NextPlantPose(out var stretch,out var yaw);
            return new CityOverrides.Prop{kind=singleKind,position=point,scale=plantScale,yaw=yaw,stretch=stretch};
        }

        private void SinglePlantPanel()
        {
            DrawCatalog(Catalog.Where(x => x.category == 3).ToArray(), true);
            if(CityApprovedPool.Plant(singleKind))PlantVariationPanel();
            plantSurface = EditorGUILayout.Popup("Основание", plantSurface, new[] { "Под курсором", "Уровень земли" });
            plantYaw = EditorGUILayout.Slider("Поворот, °", plantYaw, -180, 180);
            plantScale = EditorGUILayout.Slider("Масштаб", plantScale, .05f, 5);
            plantLift = EditorGUILayout.FloatField("Смещение Y, м", plantLift);
            GUILayout.Label("Один клик — одно растение. Можно ставить даже на дорогу или крышу. Esc — перейти к правке.", EditorStyles.wordWrappedMiniLabel);
            if (GUILayout.Button("Перейти к правке")) { ResetPropTool(); mode = Mode.Objects; }
            if (GUI.changed) SceneView.RepaintAll();
        }

        private Vector3? PlantTarget(Ray ray)
        {
            if (plantSurface == 0)
                foreach (var hit in Physics.RaycastAll(ray, 10000, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                {
                    if (hit.normal.y < .25f || !hit.transform.IsChildOf(world.transform)) continue;
                    var root = hit.transform;
                    while (root.parent && root.parent != world.transform && !root.parent.TryGetComponent<CityChunk>(out _))
                        root = root.parent;
                    if (CityChunk.Vegetation(root.name)) continue;
                    return world.transform.InverseTransformPoint(hit.point) + Vector3.up * plantLift;
                }
            return GroundUnder(ray) + Vector3.up * plantLift;
        }

        private void SinglePlantScene(SceneView view, Ray ray)
        {
            var evt = Event.current;
            if (evt.type is EventType.MouseMove or EventType.MouseLeaveWindow) view.Repaint();
            bool click = evt.type == EventType.MouseDown && evt.button == 0 && GUIUtility.hotControl == 0;
            if (!click && (evt.type != EventType.Repaint || mouseOverWindow != view)) return;
            var target = PlantTarget(ray);
            if (target is not Vector3 point || !world.HasCell(world.CellAt(point))) return;
            var model = world.Street.Resolve(singleKind);
            if (!model) return;
            if (click)
            {
                PlaceSinglePlant(point);
                evt.Use();
                return;
            }
            // Draw only into this camera. No scene objects or colliders to save or pick.
            NextPlantPose(out var stretch,out var yaw);
            var pose = world.transform.localToWorldMatrix * Matrix4x4.TRS(point,Quaternion.Euler(0,yaw,0),stretch*plantScale);
            var filters = CatalogVisibleFilters(model);
            // Approved plants use their authored pivot in CityChunk.Place,
            // not the lowest leaf of the near LOD. Existing models keep their grounding.
            if (!CityApprovedPool.Plant(singleKind))
            {
                float bottom = float.PositiveInfinity;
                foreach (var f in filters)
                    if (f.sharedMesh && f.TryGetComponent<MeshRenderer>(out var r))
                        bottom = Mathf.Min(bottom, r.bounds.min.y);
                if (!float.IsFinite(bottom)) return;
                pose *= Matrix4x4.Translate(Vector3.down * bottom);
            }
            foreach (var f in filters)
            {
                if (!f.sharedMesh || !f.TryGetComponent<MeshRenderer>(out var r)) continue;
                var slots = r.sharedMaterials;
                for (int i = 0; i < Mathf.Min(slots.Length, f.sharedMesh.subMeshCount); i++)
                    if (slots[i]) Graphics.RenderMesh(new RenderParams(slots[i]) { camera = view.camera },
                        f.sharedMesh, i, pose * f.transform.localToWorldMatrix);
            }
            Handles.color = Color.green;
            Handles.DrawWireDisc(point, Vector3.up, HandleUtility.GetHandleSize(point) * .15f);
        }

        private void PlaceSinglePlant(Vector3 point)
        {
            var next=NextPlant(point);
            next.elevation=point.y-OnSurface(point).y;
            PlaceBatch(new(){next});
            plantSequence++;
        }
    }
}
