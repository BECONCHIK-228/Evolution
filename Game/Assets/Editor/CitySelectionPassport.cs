using System;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        [MenuItem("pAnos/Кемерово/Скопировать паспорт дома или вида")]
        private static void CopySelectionPassport()
        {
            var view = SceneView.lastActiveSceneView;
            string text = null;
            foreach (var window in Resources.FindObjectsOfTypeAll<CityEditorWindow>())
            {
                if (!window || window.mode != Mode.House || !window.world || string.IsNullOrEmpty(window.houseId))
                    continue;

                var chunk = window.world.LoadedChunk(window.cell);
                if (!chunk) continue;
                var house = chunk.Houses.Find(h => h.Id == window.houseId);
                if (house == null) continue;

                var edits = window.world.Edits;
                var edit = edits ? edits.buildings.Find(e => e.id == house.Id) : null;
                var point = chunk.transform.position + house.Pivot + (edit?.offset ?? Vector3.zero);
                text = FormattableString.Invariant($"KMC ID={house.Id} | world X={point.x:F2} Z={point.z:F2} | cell=({window.cell.x},{window.cell.y})");
                if (house.Model)
                {
                    var path = edit?.model ? AssetDatabase.GetAssetPath(edit.model) : null;
                    // Встроенные замены без ручной привязки могут сохранить ссылку на меш FBX.
                    if (string.IsNullOrEmpty(path))
                    {
                        var filter = house.Model.GetComponentInChildren<MeshFilter>(true);
                        if (filter && filter.sharedMesh)
                            path = AssetDatabase.GetAssetPath(filter.sharedMesh);
                        if (!string.IsNullOrEmpty(path) && !path.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase))
                            path = null;
                    }
                    if (!string.IsNullOrEmpty(path)) text += " | модель=" + path;
                }
                break;
            }

            if (view)
            {
                var p = view.pivot;
                if (text != null) text += "\n";
                text += FormattableString.Invariant($"SceneView pivot XYZ=({p.x:F2},{p.y:F2},{p.z:F2}) | size={view.size:F2}");
            }
            if (text == null)
            {
                Debug.LogWarning("Откройте вид Scene или выберите дом в редакторе Кемерово. Буфер не изменён.");
                return;
            }
            GUIUtility.systemCopyBuffer = text;
            if (view) view.ShowNotification(new GUIContent("Паспорт скопирован"));
        }
    }
}
