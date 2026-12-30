using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private static readonly string[] Patterns = { "Исходная", "Асфальт", "Бетон", "Дерево", "Сталь", "Краска", "Кирпич", "Камень", "Земля", "Трава", "Резина", "Пластик", "Ткань" };
        private bool finishOpen;
        private string finishTarget, finishSlot;
        private CityFinish draft, initial, brushFinish;
        private CityFinish? copiedFinish;

        private static CityFinish.Slot[] ReplaceFinish(CityFinish.Slot[] slots, string name, CityFinish finish)
        {
            var list = (slots ?? Array.Empty<CityFinish.Slot>()).Where(s => name != "" && s.name != name).ToList();
            if (finish.Active || list.Any(s => string.IsNullOrEmpty(s.name)))
                list.Add(new CityFinish.Slot { name = name, finish = finish });
            return list.ToArray();
        }

        private void ModelFinish(string key, GameObject model, CityFinish.Slot[] slots, Action<string, CityFinish> save)
        {
            if (!model || !FinishPanel(key)) return;
            var materials = model.GetComponentsInChildren<MeshRenderer>().SelectMany(r => r.sharedMaterials)
                .Where(CityFinish.Supports).GroupBy(CityFinish.SlotName).Select(g => g.First()).ToArray();
            var names = materials.Select(CityFinish.SlotName).ToArray();
            var options = new[] { "Все непрозрачные" }.Concat(names).ToArray();
            int index = EditorGUILayout.Popup("Материал", Array.IndexOf(names, finishSlot) + 1, options);
            var name = index == 0 ? "" : names[index - 1];
            if (index > 0 && materials[index - 1].HasProperty("_BaseColor"))
                using (new EditorGUI.DisabledScope(true))
                    EditorGUILayout.ColorField("Базовый цвет", materials[index - 1].color);
            var current = CityFinish.ForSlot(slots, name);
            FinishFields(name, current, f => save(name, f));
        }

        private bool FinishPanel(string key)
        {
            finishOpen = EditorGUILayout.Foldout(finishOpen, "Поверхность", true);
            if (!finishOpen) return false;
            if (finishTarget != key) { finishTarget = key; finishSlot = null; }
            return true;
        }

        private void FinishFields(string slot, CityFinish value, Action<CityFinish> save)
        {
            if (finishSlot != slot || !initial.Equals(value))
            {
                finishSlot = slot;
                draft = initial = value;
            }
            var pattern = (CityFinish.Pattern)EditorGUILayout.Popup("Фактура", (int)draft.pattern, Patterns);
            if (pattern != draft.pattern) draft = CityFinish.Preset(pattern);
            if (draft.Active)
            {
                draft.tint = EditorGUILayout.ColorField("Оттенок", draft.tint);
                draft.grainMM = EditorGUILayout.Slider("Зерно, мм", draft.grainMM, .5f, 100);
                draft.contrast = EditorGUILayout.Slider("Контраст зерна", draft.contrast, 0, 1);
                draft.relief = EditorGUILayout.Slider("Рельеф", draft.relief, 0, 1);
                draft.roughness = EditorGUILayout.Slider("Шероховатость", draft.roughness, 0, 1);
                draft.metallic = EditorGUILayout.Slider("Металличность", draft.metallic, 0, 1);
                draft.wetness = EditorGUILayout.Slider("Влажность", draft.wetness, 0, 1);
                draft.dirt = EditorGUILayout.Slider("Грязь", draft.dirt, 0, 1);
                draft.fade = EditorGUILayout.Slider("Выцветание", draft.fade, 0, 1);
                draft.wear = EditorGUILayout.Slider("Потёртости", draft.wear, 0, 1);
                draft.rust = EditorGUILayout.Slider("Ржавчина", draft.rust, 0, 1);
                draft.direction = EditorGUILayout.Slider("Направление, °", draft.direction, -180, 180);
                draft.seed = EditorGUILayout.IntSlider("Вариант", draft.seed, 0, 100);
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Скопировать фактуру")) copiedFinish = draft;
                using (new EditorGUI.DisabledScope(!copiedFinish.HasValue))
                    if (GUILayout.Button("Вставить")) draft = copiedFinish.Value;
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Применить")) save(draft);
                if (GUILayout.Button("Вернуть исходную")) { draft = default; save(default); }
            }
        }
    }
}
