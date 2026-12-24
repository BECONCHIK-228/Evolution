using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Panos.Editor
{
    internal static class SeverMapJump
    {
        const string LayoutPath = "Assets/Resources/StreetLayouts/TRC_Sever.asset";

        [MenuItem("pAnos/Перейти к ТЦ Север")]
        static void Open()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode ||
                SceneManager.GetActiveScene().path != "Assets/Scenes/Rudnichny.unity") return;

            var layout = AssetDatabase.LoadAssetAtPath<StreetLayout>(LayoutPath);
            if (!layout || layout.items.Count == 0 || !layout.items[0].prefab)
            {
                Debug.LogError("Не найден слой ТЦ Север: " + LayoutPath);
                return;
            }

            var item = layout.items[0];
            StreetPainter.OpenMap(true);
            EditorApplication.delayCall += () =>
            {
                StreetPainter.MoveCamera(item.position + Vector3.up * 3, item.yaw - 15, 97, 40);
                SceneView.lastActiveSceneView?.Focus();
            };
        }
    }
}
