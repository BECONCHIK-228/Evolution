using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Prop = Panos.City.CityOverrides.Prop;

namespace Panos.CityEditor
{
    internal static partial class CityBlender
    {
        [Serializable]
        private class Geometry
        {
            public List<Part> parts = new();
        }
        [Serializable]
        private class Part
        {
            public string name;
            public Vector3[] vertices;
            public Vector2[] uv;
            public List<Slot> slots = new();
        }
        [Serializable]
        private class Slot
        {
            public int[] indices; public Color color;
        }
        private static void WriteGeometry(GameObject model, string folder)
        {
            var data = new Geometry();
            foreach (var filter in model.GetComponentsInChildren<MeshFilter>())
            {
                var mesh = filter.sharedMesh;
                if (!mesh || !filter.TryGetComponent<MeshRenderer>(out var renderer))
                    continue;
                var m = Matrix4x4.TRS(Vector3.zero, model.transform.localRotation, model.transform.localScale)
                    * model.transform.worldToLocalMatrix * filter.transform.localToWorldMatrix;
                var part = new Part { name = filter.name, vertices = mesh.vertices.Select(m.MultiplyPoint3x4).ToArray(), uv = mesh.uv };
                var materials = renderer.sharedMaterials;
                for (int i = 0; i < mesh.subMeshCount; i++)
                {
                    if (mesh.GetTopology(i) != MeshTopology.Triangles)
                        continue;
                    var indices = mesh.GetTriangles(i);
                    if (m.determinant >= 0)
                        Array.Reverse(indices);
                    var mat = materials.ElementAtOrDefault(i);
                    part.slots.Add(new Slot { indices = indices, color = mat && mat.HasProperty("_BaseColor") ? mat.GetColor("_BaseColor") : Color.white });
                }
                data.parts.Add(part);
            }
            if (data.parts.Count == 0)
                throw new InvalidDataException("Нет статической геометрии.");
            File.WriteAllText(Path.Combine(folder, "geometry.json"), JsonUtility.ToJson(data));
        }
    }

    internal sealed partial class CityEditorWindow
    {
        private const string HistoryRoot = "Assets/Resources/StreetHistory";
        private string author;
        private static string LocalAuthor()
        {
            const string key = "Panos.Street.Author";
            if (!EditorPrefs.HasKey(key))
                EditorPrefs.SetString(key, "Автор " + Guid.NewGuid().ToString("N").Substring(0, 6));
            return EditorPrefs.GetString(key);
        }
        private void PublishStreet(StreetRevision revision)
        {
            if (!AssetDatabase.IsValidFolder(HistoryRoot))
                AssetDatabase.CreateFolder("Assets/Resources", "StreetHistory");
            revision.created = DateTime.UtcNow.Ticks;
            revision.author = string.IsNullOrWhiteSpace(author) ? LocalAuthor() : author.Trim();
            var path = HistoryRoot + "/" + revision.name + ".asset";
            AssetDatabase.CreateAsset(revision, path);
            if (!AssetDatabase.Contains(revision))
                throw new IOException("Не удалось сохранить " + path);
            world.History.Accept(revision);
        }

        private void SaveStreet(string resolve = null)
        {
            var street = world.Street;
            if (world.History == null || street == world.Edits)
                return;
            var revision = world.History.Diff(street, resolve);
            if (revision.changes.Count > 0)
                PublishStreet(revision);
            else
                DestroyImmediate(revision);
        }

        private void WatchStreet(Prop p)
        {
            string key = CityBlender.PropKey(p);
            blenderFiles.RemoveAll(f => f.propId == p.id);
            blenderFiles.Add(new BlenderWatch { id = key, propId = p.id, edits = world.Edits, kind = p.kind, variant = p.variant, processed = CityBlender.SavedAt(key) });
        }

        private void OpenStreet(Prop p)
        {
            CityBlender.OpenProp(p, world.Street.Resolve(p.kind, p.variant));
            WatchStreet(p);
            ShowNotification(new GUIContent("Сохрани в Blender для обновления объекта"));
        }

        private void ApplyVariant(Prop p, string variant)
        {
            if (p == null || p.locked || p.variant == variant)
                return;
            dirtyCells.Add(world.CellAt(p.position));
            EditProps("Модель из Blender", new() { p }, item => item.variant = variant);
        }

        private string section = "Свои", tags = "";
        private bool filesPanel;
        private GameObject candidate;
        private void ImportModel(GameObject model)
        {
            if (!model || !EditorUtility.IsPersistent(model) || !model.GetComponentInChildren<MeshFilter>() ||
                model.GetComponentInChildren<SkinnedMeshRenderer>() || model.GetComponentsInChildren<MonoBehaviour>(true).Length > 0)
                throw new InvalidDataException("Выбери статический FBX или префаб с мешем без скриптов и скелета.");
            var revision = CreateInstance<StreetRevision>();
            revision.name = Guid.NewGuid().ToString("N");
            var entry = new CityOverrides.Entry
            {
                kind = revision.name,
                model = model,
                title = model.name,
                category = string.IsNullOrWhiteSpace(section) ? "Свои" : section.Trim(),
                tags = tags
            };
            revision.models.Add(entry);
            var street = world.Street;
            PublishStreet(revision);
            street.library.Add(entry);
            candidate = null;
            query = "";
            category = 0;
            Choose(entry.kind);
        }

        private bool past;
        private void DrawPast(Prop current)
        {
            past = EditorGUILayout.Foldout(past, "Версии выбранного предмета", true);
            if (!past)
                return;
            using var disabled = new EditorGUI.DisabledScope(current.locked);
            foreach (var revision in Resources.LoadAll<StreetRevision>("StreetHistory").OrderByDescending(x => x.created))
            {
                var old = revision.changes.Find(c => c.id == current.id);
                if (old == null || old.deleted)
                    continue;
                if (!GUILayout.Button($"Вернуть · {revision.author} · {new DateTime(revision.created, DateTimeKind.Utc).ToLocalTime():dd.MM HH:mm:ss} · {revision.name.Substring(0, 6)}"))
                    continue;
                BeginProps("Вернуть версию");
                var items = world.Street.props;
                dirtyCells.Add(world.CellAt(current.position));
                dirtyCells.Add(world.CellAt(old.value.position));
                items[items.IndexOf(current)] = old.value.Clone();
                FinishProps();
                break;
            }
        }

        private void DrawFiles()
        {
            author ??= LocalAuthor();
            var street = world.Street;
            if (world.History == null)
                return;
            foreach (string id in world.History.Conflicts.ToArray())
            {
                EditorGUILayout.HelpBox("Одновременные правки " + id + ". Выбери версию для карты. История сохранится.", MessageType.Warning);
                foreach (var revision in world.History.heads[id].ToArray())
                {
                    var c = revision.changes.Single(x => x.id == id);
                    var desc = c.deleted ? "удалить" : c.value.kind + " " + c.value.position.ToString("F1");
                    if (!GUILayout.Button(revision.author + " · " + desc + " · " + revision.name.Substring(0, 6)))
                        continue;
                    street.props.RemoveAll(p => p.id == id);
                    if (!c.deleted)
                        street.props.Add(c.value.Clone());
                    SaveStreet(id);
                    world.Clear();
                    SceneView.RepaintAll();
                    break;
                }
            }
            filesPanel = EditorGUILayout.Foldout(filesPanel, "Библиотека и версии", true);
            if (!filesPanel)
                return;
            EditorGUI.BeginChangeCheck();
            author = EditorGUILayout.TextField("Автор", author);
            if (EditorGUI.EndChangeCheck())
                EditorPrefs.SetString("Panos.Street.Author", author);
            section = EditorGUILayout.TextField("Категория", section);
            tags = EditorGUILayout.TextField("Теги", tags);
            candidate = (GameObject)EditorGUILayout.ObjectField("FBX / префаб", candidate, typeof(GameObject), false);
            if (candidate && GUILayout.Button("Добавить в каталог"))
                Handle(() => ImportModel(candidate));
            var area = GUILayoutUtility.GetRect(40, 38, GUILayout.ExpandWidth(true));
            GUI.Box(area, "Перетащи модели из Project");
            var evt = Event.current;
            if (area.Contains(evt.mousePosition) && evt.type is EventType.DragUpdated or EventType.DragPerform)
            {
                DragAndDrop.visualMode = DragAndDropVisualMode.Copy;
                if (evt.type == EventType.DragPerform)
                {
                    DragAndDrop.AcceptDrag();
                    foreach (var model in DragAndDrop.objectReferences.OfType<GameObject>())
                        Handle(() => ImportModel(model));
                }
                evt.Use();
            }
            if (GUILayout.Button("Перечитать правки после Git"))
            {
                FinishProps();
                Undo.ClearUndo(street);
                world.ReloadStreet();
                selectedProps.Clear();
                SceneView.RepaintAll();
            }
        }
    }
}
