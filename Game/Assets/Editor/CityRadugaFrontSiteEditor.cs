using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityRadugaFrontSiteEditor
    {
        private const string Toggle="pAnos/Кемерово/Детализация/ТЦ Радуга — передняя парковка";
        private static readonly Vector2Int Cell=new(0,1);
        private static readonly Vector3 Origin=new(765.5341f,0,1468.4088f);
        private static readonly Quaternion Rot=Quaternion.Euler(0,117.96887f,0);
        private static Vector3 W(float x,float z,float h=0)=>Origin+Rot*new Vector3(x,h,z);
        private static CityWorld Prepare()
        {
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city)
            {
                if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            }
            if(!city)throw new InvalidDataException("Карта Кемерово не найдена.");
            city.ShowArea(W(24,-28),1);city.Rebuild(Cell);return city;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/ТЦ Радуга — передняя парковка")]
        public static void Focus()
        {
            if(!Prepare())return;CityEditorWindow.Open();var scene=SceneView.lastActiveSceneView;
            if(!scene)return;scene.LookAtDirect(W(24,-25,0),Quaternion.Euler(40,117.97f,0),110);scene.Focus();scene.Repaint();
        }
        [MenuItem(Toggle)]public static void ToggleDetails()
        {
            EditorPrefs.SetBool(CityChunk.RadugaFrontPreference,!EditorPrefs.GetBool(CityChunk.RadugaFrontPreference,true));
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(city&&city.LoadedChunk(Cell))city.Rebuild(Cell);
        }
        [MenuItem(Toggle,true)]public static bool ValidateToggle(){Menu.SetChecked(Toggle,EditorPrefs.GetBool(CityChunk.RadugaFrontPreference,true));return true;}
        [MenuItem("pAnos/Кемерово/Проверки/ТЦ Радуга — передняя парковка")]
        public static void Verify()
        {
            var test=new GameObject("Проверка площадки Радуги"){hideFlags=HideFlags.HideAndDontSave};
            try
            {
                var city=test.AddComponent<CityWorld>();var palette=new[]{"Grass","Water","Sidewalk","Road","Marking","Wall","Roof","Paint-Grass","Paint-Dirt","Paint-Asphalt","Paint-Gravel"}.Select(n=>AssetDatabase.LoadAssetAtPath<Material>($"Assets/City/{n}.mat")).ToArray();
                var physics=new[]{"Grass","Dirt","Asphalt","Gravel"}.Select(n=>AssetDatabase.LoadAssetAtPath<PhysicsMaterial>($"Assets/City/Surface-{n}.physicMaterial")).ToArray();
                var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");city.Configure(null,palette,edits,physics);city.ShowArea(W(24,-28),0);
                var chunk=city.LoadedChunk(Cell);if(!chunk||!chunk.RadugaFrontSiteActive)throw new InvalidDataException("Не активирован слой передней парковки.");
                var root=chunk.transform.Find("Радуга · передняя парковка (FrontSite)");if(!root)throw new InvalidDataException("Нет корня площадки.");
                Physics.SyncTransforms();int tested=0;
                foreach(float x in new[]{-50f,-35f,-15f,8f,33f,51f,69f,89f,103f,117f})
                    foreach(float z in new[]{-33.7f,-28.6f,-23.25f})
                    {
                        var hits=Physics.RaycastAll(W(x,z,1.3f),Vector3.down,1.6f);
                        if(!hits.Any(h=>h.collider.transform.IsChildOf(root)&&h.collider.name=="Дорожное полотно"&&Mathf.Abs(h.point.y-.075f)<.006f))
                            throw new InvalidDataException($"Нет парковочной поверхности: {x:F2}/{z:F2}");tested++;
                    }
                foreach(var p in new[]{new Vector2(-64,23),new Vector2(-64,-8),new Vector2(132,22),new Vector2(120,12),new Vector2(132,27.8f)})
                {
                    if(!Physics.RaycastAll(W(p.x,p.y,1.3f),Vector3.down,1.6f).Any(h=>h.collider.transform.IsChildOf(root)&&h.collider.name=="Дорожное полотно"))throw new InvalidDataException($"Нет проезда {p}");tested++;
                }
                var soil=root.GetComponentsInChildren<Collider>().FirstOrDefault(c=>c.name=="Ручное покрытие");if(!soil||!city.IsSoil(soil))throw new InvalidDataException("Газон нельзя редактировать кистью.");
                var renders=root.GetComponentsInChildren<MeshRenderer>();if(renders.Length<24)throw new InvalidDataException("Не все элементы площадки созданы.");
                var pavers=renders.FirstOrDefault(r=>r.name.Contains("facade_pavers"));if(!pavers)throw new InvalidDataException("Нет мощения фасада.");
                var glass=renders.FirstOrDefault(r=>r.name.EndsWith("_Glass"));if(!glass||glass.sharedMaterial.renderQueue!=3000)throw new InvalidDataException("Стекло остановки не прозрачно.");
                Debug.Log($"RADUGA_FRONT_SITE_PASS: {tested} парковочных/уличных лучей, покрытие, газон и прозрачность.");
            }
            finally{UnityEngine.Object.DestroyImmediate(test);}
        }
    }
}
