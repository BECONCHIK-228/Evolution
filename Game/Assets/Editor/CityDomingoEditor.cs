using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityDomingoEditor
    {
        private static readonly Vector2Int Cell = new(0, 1);
        private static readonly Vector3 Centre = new(648.443f, 0, 1745.342f);

        [MenuItem("pAnos/Кемерово/Переходы по карте/Доминго — Шахтёров 89А")]
        public static void Focus()
        {
            var city = Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city = Object.FindFirstObjectByType<CityWorld>();
            }
            if (!city) return;
            city.ShowArea(Centre, 2);
            city.Rebuild(Cell);
            CityEditorWindow.Open();
            var view = SceneView.lastActiveSceneView;
            if (!view) return;
            // Look along the entrance from the Rio side of the access road.
            view.LookAtDirect(Centre + new Vector3(38, 4.8f, -20.5f),
                Quaternion.Euler(12, 274, 0), 22);
            view.Repaint();
        }
    }
}
