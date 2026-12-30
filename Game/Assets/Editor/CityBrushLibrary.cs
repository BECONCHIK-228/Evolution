using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEditor;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        [Serializable]
        private class Weight
        {
            public string kind;
            public float weight = 1;
        }
        [Serializable]
        private class ScatterSet
        {
            public string title = "Моя кисть";
            public List<Weight> models = new();
            public float clearance, radius, density, scatter, scale;
            public bool soil;
        }
        [Serializable]
        private class ScatterLibrary
        {
            public List<ScatterSet> sets = new();
        }
        private ScatterSet mix = new();
        private ScatterLibrary brushes;
        private bool mixMode;
        private int chosenSet;

        private void BrushSettings()
        {
            mixMode = EditorGUILayout.Toggle("Своя смесь", mixMode);
            if (!mixMode)
                return;
            string key = "Panos.Brush." + Application.dataPath;
            brushes ??= JsonUtility.FromJson<ScatterLibrary>(EditorPrefs.GetString(key, "{}")) ?? new ScatterLibrary();
            if (propKind != null && mix.models.All(m => m.kind != propKind) && GUILayout.Button("Добавить выбранную модель"))
                mix.models.Add(new Weight { kind = propKind });
            foreach (var model in mix.models.ToArray())
            {
                using var row = new EditorGUILayout.HorizontalScope();
                model.weight = EditorGUILayout.Slider(Catalog.FirstOrDefault(x => x.kind == model.kind).title ?? "Нет модели", model.weight, .1f, 10);
                if (GUILayout.Button("×", GUILayout.Width(24)))
                    mix.models.Remove(model);
            }
            mix.title = EditorGUILayout.TextField("Набор", mix.title);
            if (mix.models.Count > 0 && GUILayout.Button("Сохранить набор"))
            {
                mix.radius = vegetationRadius;
                mix.density = density;
                mix.clearance = clearance;
                mix.scatter = scatter;
                mix.scale = stampScale;
                mix.soil = avoid;
                brushes.sets.Add(JsonUtility.FromJson<ScatterSet>(JsonUtility.ToJson(mix)));
                chosenSet = brushes.sets.Count - 1;
                EditorPrefs.SetString(key, JsonUtility.ToJson(brushes));
            }
            if (brushes.sets.Count == 0)
                return;
            using var buttons = new EditorGUILayout.HorizontalScope();
            chosenSet = EditorGUILayout.Popup(Mathf.Clamp(chosenSet, 0, brushes.sets.Count - 1), brushes.sets.Select(s => s.title).ToArray());
            if (GUILayout.Button("Загрузить"))
            {
                mix = JsonUtility.FromJson<ScatterSet>(JsonUtility.ToJson(brushes.sets[chosenSet]));
                mix.models.RemoveAll(x => !world.Street.Resolve(x.kind));
                propKind = mix.models.FirstOrDefault()?.kind;
                vegetationRadius = mix.radius;
                density = mix.density;
                clearance = mix.clearance;
                scatter = mix.scatter;
                stampScale = mix.scale;
                avoid = mix.soil;
            }
            if (GUILayout.Button("×", GUILayout.Width(24)))
            {
                brushes.sets.RemoveAt(chosenSet);
                EditorPrefs.SetString(key, JsonUtility.ToJson(brushes));
            }
        }

        private string PickWeighted(string fallback)
        {
            if (!mixMode || mix.models.Count == 0)
                return fallback;
            float remaining = Rand() * mix.models.Sum(m => m.weight);
            foreach (var model in mix.models)
            {
                remaining -= model.weight;
                if (remaining <= 0)
                    return model.kind;
            }
            return mix.models[^1].kind;
        }

        private string draggingKind;
        private Vector2 dragStart;
        private const string DragKey = "Panos.Street.Model";
        private void ModelButton((string kind, string title, int category) item, GUIContent content, Rect rect)
        {
            var evt = Event.current;
            if (evt.type == EventType.MouseDown && rect.Contains(evt.mousePosition) && evt.button == 0)
            {
                draggingKind = item.kind;
                dragStart = evt.mousePosition;
            }
            if (evt.type == EventType.MouseDrag && draggingKind == item.kind && (evt.mousePosition - dragStart).sqrMagnitude > 16)
            {
                GUIUtility.hotControl = 0;
                DragAndDrop.PrepareStartDrag();
                DragAndDrop.objectReferences = Array.Empty<UnityEngine.Object>();
                DragAndDrop.SetGenericData(DragKey, item.kind);
                DragAndDrop.StartDrag(item.title);
                draggingKind = null;
                evt.Use();
            }
            if (GUI.Toggle(rect, propKind == item.kind, content, "Button") && propKind != item.kind)
                Choose(item.kind);
        }

        private bool DropModel(Event input)
        {
            if (input.type != EventType.DragUpdated && input.type != EventType.DragPerform)
                return false;
            if (DragAndDrop.GetGenericData(DragKey) is not string key || !world.Street.Resolve(key))
                return false;
            var point = GroundUnder(HandleUtility.GUIPointToWorldRay(input.mousePosition));
            if (!point.HasValue)
                return false;
            DragAndDrop.visualMode = DragAndDropVisualMode.Copy;
            if (input.type == EventType.DragPerform)
            {
                DragAndDrop.AcceptDrag();
                ResetPropTool();
                float elevation = DefaultElevation(key);
                var position=point.Value;
                float angle=stampYaw;
                bool snapped=CityApprovedPool.Coverage(key)&&ParkPlacement(key,ref position,input.command||input.control,out angle);
                if(snapped)elevation=position.y-OnSurface(position,key).y;
                else
                {
                    if(!CityApprovedPool.Coverage(key))position=SnapPoint(position,false);
                    position=OnSurface(position,key)+Vector3.up*elevation;
                }
                PlaceBatch(new(){new CityOverrides.Prop{kind=key,position=position,elevation=elevation,scale=stampScale,yaw=angle,
                    caption=key=="Board"?caption:null,tint=letterColor}});
            }
            input.Use();
            return true;
        }
    }
}
