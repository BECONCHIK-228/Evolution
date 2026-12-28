from pathlib import Path
import json
W=Path(__file__).parent
T=json.load(open(W/'yard_validation.json'))['tests'];assert all(t['pass']for t in T)
rows=[]
for t in T:
 name=t['hit'][0][0];rows.append('            new('+','.join(f'{t[k]:.6f}f'for k in ['x','t','expected','tolerance'])+','+json.dumps(name,ensure_ascii=False)+'),')
s='''using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityShakhterov8183YardEditor
    {
        private const string Toggle="pAnos/Кемерово/Детализация/Шахтёров 81–83 — квартал";
        private static readonly Vector2Int Cell=new(0,1);
        private static readonly Vector3 O=new(667.3954f,0,1398.01343f),R=new(.877472765f,0,-.479626466f),F=new(.479626466f,0,.877472765f);
        private static Vector3 W(float x,float t,float y=0)=>O+R*x-F*t+Vector3.up*y;
        private readonly struct Probe
        {
            public readonly float x,t,height,tol;public readonly string mesh;
            public Probe(float xx,float tt,float hh,float epsilon,string m){x=xx;t=tt;height=hh;tol=epsilon;mesh=m;}
        }
        private static readonly Probe[] Probes={\n'''+ '\n'.join(rows)+'''
        };
        private static CityWorld Prepare()
        {
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city)
            {
                if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            }
            if(!city)throw new InvalidDataException("Карта Кемерово не найдена.");
            city.ShowArea(W(-78,125),1);city.Rebuild(Cell);return city;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров 81–83 — квартал")]
        public static void Focus(){if(!Prepare())return;CityEditorWindow.Open();var scene=SceneView.lastActiveSceneView;if(!scene)return;scene.LookAtDirect(W(-76,122,0),Quaternion.Euler(55,38,0),265);scene.Focus();scene.Repaint();}
        [MenuItem(Toggle)]public static void ToggleDetails(){EditorPrefs.SetBool(CityChunk.Quarter8183Preference,!EditorPrefs.GetBool(CityChunk.Quarter8183Preference,true));var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(city&&city.LoadedChunk(Cell))city.Rebuild(Cell);}
        [MenuItem(Toggle,true)]public static bool ValidateToggle(){Menu.SetChecked(Toggle,EditorPrefs.GetBool(CityChunk.Quarter8183Preference,true));return true;}
        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров 81–83 — квартал")]
        public static void Verify()
        {
            var test=new GameObject("Проверка квартала 81–83"){hideFlags=HideFlags.HideAndDontSave};
            try
            {
                var city=test.AddComponent<CityWorld>();var palette=new[]{"Grass","Water","Sidewalk","Road","Marking","Wall","Roof","Paint-Grass","Paint-Dirt","Paint-Asphalt","Paint-Gravel"}.Select(n=>AssetDatabase.LoadAssetAtPath<Material>($"Assets/City/{n}.mat")).ToArray();
                var physics=new[]{"Grass","Dirt","Asphalt","Gravel"}.Select(n=>AssetDatabase.LoadAssetAtPath<PhysicsMaterial>($"Assets/City/Surface-{n}.physicMaterial")).ToArray();
                var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");city.Configure(null,palette,edits,physics);city.ShowArea(W(-78,125),0);
                var chunk=city.LoadedChunk(Cell);if(!chunk||!chunk.Shakhterov8183YardActive)throw new InvalidDataException("Слой квартала не активирован (проверьте шесть исходных префабов и настройки дороги). ");
                var root=chunk.transform.Find("Шахтёров 81–83 · квартал");if(!root)throw new InvalidDataException("Нет корня квартала.");
                Physics.SyncTransforms();int tested=0;
                foreach(var p in Probes)
                {
                    var hits=Physics.RaycastAll(W(p.x,p.t,1.1f),Vector3.down,1.4f);
                    if(!hits.Any(h=>h.collider.transform.IsChildOf(root)&&h.collider.TryGetComponent<MeshFilter>(out var mf)&&mf.sharedMesh&&mf.sharedMesh.name==p.mesh&&Mathf.Abs(h.point.y-p.height)<p.tol+.002f))
                        throw new InvalidDataException($"Поверхность {p.mesh}: {p.x:F3}/{p.t:F3} не совпадает с проектом ({p.height:F3}).");
                    tested++;
                }
                var soil=root.GetComponentsInChildren<Collider>().FirstOrDefault(c=>c.name=="Ручное покрытие");if(!soil||!city.IsSoil(soil))throw new InvalidDataException("Газон нельзя редактировать кистью.");
                var legacy=chunk.transform.Find("Радуга — южная детализация · 243 м");
                foreach(var f in legacy.GetComponentsInChildren<MeshFilter>(true))if(f.sharedMesh&&(f.sharedMesh.name=="west_parking_apron_Road"||f.sharedMesh.name=="west_shop_walk_Pavers"||f.sharedMesh.name=="west_walk_Walk"||f.sharedMesh.name=="west_verge_Grass"||f.sharedMesh.name=="west_curb_CurbRose"||f.sharedMesh.name.StartsWith("shop_podium_")||f.sharedMesh.name.StartsWith("shop_steps_")||f.sharedMesh.name.StartsWith("shop_ramp_")||f.sharedMesh.name.StartsWith("shop_railings_")||f.sharedMesh.name.StartsWith("shop_pavement_tiles_")))
                    if(f.GetComponents<Collider>().Any(c=>c.enabled)||f.GetComponents<MeshRenderer>().Any(r=>r.enabled))throw new InvalidDataException("Дублируется старое покрытие: "+f.sharedMesh.name);
                string[] ids={"191038891008","191038892032","194199480320","194199484416","194199489536","194199490560","194199497728","194199479296"};
                if(ids.Any(id=>!chunk.Roads.Exists(r=>r.Id==id)))throw new InvalidDataException("Исходный дорожный объект потерян.");
                Debug.Log($"SHAKHTEROV_8183_YARD_PASS: {tested} физических лучей; все исходные ID сохранены, газон доступен кисти, дубли старого подиума отключены.");
            }
            finally{UnityEngine.Object.DestroyImmediate(test);}
        }
    }
}
'''
(W/'CityShakhterov8183YardEditor.cs').write_text(s)
