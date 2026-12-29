from pathlib import Path
import json
W=Path(__file__).parent
T=json.load(open(W/'yard_validation.json'))['tests'];assert all(t['pass']for t in T)
rows=[]
for t in T:
 name=t['hit'][0][0];check=t['kind']=='road' or t['kind']=='shared-seam';rows.append('            new('+','.join(f'{t[k]:.6f}f'for k in ['x','t','expected','tolerance'])+','+json.dumps(name,ensure_ascii=False)+','+('true' if check else 'false')+'),')
s='''using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityShakhterovExpansionYardEditor
    {
        private const string Toggle="pAnos/Кемерово/Детализация/Шахтёров 85–81 — дворы и Ногинская";
        private const string Root="Шахтёров 85–81 · дополнение квартала";
        private static readonly Vector2Int Cell=new(0,1);
        private static readonly Vector3 O=new(667.3954f,0,1398.01343f),R=new(.877472765f,0,-.479626466f),F=new(.479626466f,0,.877472765f);
        private static readonly string[] Ids={"194199479296","194385466368","194385481728","826662403072","826662404096"};
        private static Vector3 W(float x,float t,float y=0)=>O+R*x-F*t+Vector3.up*y;
        private readonly struct Probe
        {
            public readonly float x,t,height,tol;public readonly string mesh;public readonly bool road;
            public Probe(float xx,float tt,float hh,float epsilon,string m,bool rr){x=xx;t=tt;height=hh;tol=epsilon;mesh=m;road=rr;}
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
            city.ShowArea(W(-155,1),1);city.Rebuild(Cell);return city;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров 85–81 — дворы и Ногинская")]
        public static void Focus(){if(!Prepare())return;CityEditorWindow.Open();var scene=SceneView.lastActiveSceneView;if(!scene)return;scene.LookAtDirect(W(-150,0,0),Quaternion.Euler(57,38,0),423);scene.Focus();scene.Repaint();}
        [MenuItem(Toggle)]public static void ToggleDetails(){EditorPrefs.SetBool(CityChunk.ExpansionYardPreference,!EditorPrefs.GetBool(CityChunk.ExpansionYardPreference,true));var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(city&&city.LoadedChunk(Cell))city.Rebuild(Cell);}
        [MenuItem(Toggle,true)]public static bool ValidateToggle(){Menu.SetChecked(Toggle,EditorPrefs.GetBool(CityChunk.ExpansionYardPreference,true));return true;}
        private static CityWorld TestWorld(GameObject test)
        {
            var city=test.AddComponent<CityWorld>();var palette=new[]{"Grass","Water","Sidewalk","Road","Marking","Wall","Roof","Paint-Grass","Paint-Dirt","Paint-Asphalt","Paint-Gravel"}.Select(n=>AssetDatabase.LoadAssetAtPath<Material>($"Assets/City/{n}.mat")).ToArray();
            var physics=new[]{"Grass","Dirt","Asphalt","Gravel"}.Select(n=>AssetDatabase.LoadAssetAtPath<PhysicsMaterial>($"Assets/City/Surface-{n}.physicMaterial")).ToArray();
            var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");city.Configure(null,palette,edits,physics);city.ShowArea(W(-155,1),0);return city;
        }
        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров 85–81 — дворы и Ногинская")]
        public static void Verify()
        {
            var test=new GameObject("Проверка дворов Шахтёров 85–81"){hideFlags=HideFlags.HideAndDontSave};
            try
            {
                var city=TestWorld(test);var chunk=city.LoadedChunk(Cell);
                if(!chunk||!chunk.Shakhterov8183YardActive||!chunk.ShakhterovExpansionYardActive)throw new InvalidDataException("Слой не активирован (проверьте 13 моделей, скрытие устаревшего серого пятна и предыдущий квартал). ");
                var root=chunk.transform.Find(Root);if(!root)throw new InvalidDataException("Нет корня расширения квартала.");
                Physics.SyncTransforms();int tested=0,bound=0;
                foreach(var p in Probes)
                {
                    var hits=Physics.RaycastAll(W(p.x,p.t,1.3f),Vector3.down,1.6f);
                    var mine=hits.Where(h=>h.collider.transform.IsChildOf(root)&&h.collider.TryGetComponent<MeshFilter>(out var mf)&&mf.sharedMesh&&mf.sharedMesh.name==p.mesh&&Mathf.Abs(h.point.y-p.height)<p.tol+.003f).ToArray();
                    if(mine.Length==0)throw new InvalidDataException($"Поверхность {p.mesh}: {p.x:F3}/{p.t:F3} не совпадает с проектом ({p.height:F3}).");
                    if(p.road)
                    {
                        if(!mine.Any(h=>chunk.TryRoadFace(h,out var owner,out _)&&owner!=null&&Ids.Contains(owner.Id)))throw new InvalidDataException("Дорога недоступна для выбора редактором: "+p.x+"/"+p.t);
                        if(hits.Any(h=>h.collider.transform.IsChildOf(chunk.transform)&&!h.collider.transform.IsChildOf(root)&&h.collider.name=="Дорожное полотно"&&Mathf.Abs(h.point.y-p.height)<.003f))throw new InvalidDataException("Старый дублирующий коллайдер дороги: "+p.x+"/"+p.t);
                        bound++;
                    }
                    tested++;
                }
                var old=chunk.transform.Find("Шахтёров 81–83 · квартал");if(!old)throw new InvalidDataException("Старый квартал потерян.");
                int seam=0;foreach(float x in new[]{-79.7f,-78.6f,-77.5f})foreach(float t in new[]{-35.58f,-35.29f})
                {if(!Physics.RaycastAll(W(x,t,1.3f),Vector3.down,1.6f).Any(h=>h.collider.transform.IsChildOf(old)&&h.collider.TryGetComponent<MeshFilter>(out var mf)&&mf.sharedMesh&&mf.sharedMesh.name.StartsWith("interior_road")&&Mathf.Abs(h.point.y-.075f)<.004f))throw new InvalidDataException("Стык старого северного хвоста: "+x+"/"+t);seam++;}
                var soil=root.GetComponentsInChildren<Collider>().FirstOrDefault(c=>c.name=="Ручное покрытие");if(!soil||!city.IsSoil(soil))throw new InvalidDataException("Газон нельзя редактировать кистью.");
                if(Ids.Any(id=>!chunk.Roads.Exists(r=>r.Id==id)))throw new InvalidDataException("Исходный дорожный объект потерян.");
                Debug.Log($"SHAKHTEROV_EXPANSION_YARD_PASS: {tested} физических лучей, {bound} source road-face, {seam} старых стыков; газон доступен кисти, дубли source дороги отсутствуют.");
            }
            finally{UnityEngine.Object.DestroyImmediate(test);}
        }
        // Independent, reversible fallback proof. Keep earlier site and every source road
        // while temporarily disabling only the new extension. Never alter ManualEdits.
        public static void VerifyFallback()
        {
            bool had=EditorPrefs.HasKey(CityChunk.ExpansionYardPreference),was=EditorPrefs.GetBool(CityChunk.ExpansionYardPreference,true);
            var test=new GameObject("Проверка возврата к исходному кварталу"){hideFlags=HideFlags.HideAndDontSave};
            try
            {
                EditorPrefs.SetBool(CityChunk.ExpansionYardPreference,false);var city=TestWorld(test);var chunk=city.LoadedChunk(Cell);
                if(!chunk||!chunk.Shakhterov8183YardActive||chunk.ShakhterovExpansionYardActive||chunk.transform.Find(Root))throw new InvalidDataException("Неверное отключение нового слоя.");
                Physics.SyncTransforms();bool hit=Physics.RaycastAll(W(-211.35f,-106.98f,1.3f),Vector3.down,1.6f).Any(h=>h.collider.transform.IsChildOf(chunk.transform)&&h.collider.name=="Дорожное полотно"&&Mathf.Abs(h.point.y-.075f)<.004f);
                if(!hit||Ids.Any(id=>!chunk.Roads.Exists(r=>r.Id==id)))throw new InvalidDataException("Исходная дорога не восстановилась.");
                Debug.Log("SHAKHTEROV_EXPANSION_FALLBACK_PASS: предыдущий квартал и все исходные ID сохранены.");
            }
            finally{UnityEngine.Object.DestroyImmediate(test);if(had)EditorPrefs.SetBool(CityChunk.ExpansionYardPreference,was);else EditorPrefs.DeleteKey(CityChunk.ExpansionYardPreference);}
        }
    }
}
'''
(W/'CityShakhterovExpansionYardEditor.cs').write_text(s)
