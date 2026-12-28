using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;
namespace Panos.CityEditor
{
    internal static class CityRadugaMallRearEditor
    {
        private const string TogglePath="pAnos/Кемерово/Детализация/Радуга — задняя парковка";
        private static readonly Vector2Int Cell=new(0,1);
        private static readonly Vector3 O=new(765.5341187f,0f,1468.4088135f);
        private static readonly Quaternion Q=Quaternion.Euler(0,117.96887f,0);
        private static Vector3 P(float x,float z,float h=0)=>O+Q*new Vector3(x,h,z);
        private static CityWorld Load()
        {
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!w)throw new InvalidOperationException("Сначала открой карту Кемерова.");
            w.ShowArea(P(12,91),1);w.Rebuild(Cell);return w;
        }
        [MenuItem(TogglePath)]private static void Toggle(){EditorPrefs.SetBool(CityChunk.RadugaMallRearPreference,!EditorPrefs.GetBool(CityChunk.RadugaMallRearPreference,true));Load();}
        [MenuItem(TogglePath,true)]private static bool Checked(){Menu.SetChecked(TogglePath,EditorPrefs.GetBool(CityChunk.RadugaMallRearPreference,true));return true;}
        [MenuItem("pAnos/Кемерово/Переходы по карте/Радуга — задняя парковка и двор")]
        public static void Focus(){Load();var s=SceneView.lastActiveSceneView;if(s){s.LookAtDirect(P(20,88),Quaternion.Euler(42,297.97f,0),92);s.Focus();s.Repaint();}}
        [MenuItem("pAnos/Кемерово/Переходы по карте/Радуга — внутри крытого паркинга")]
        public static void Garage(){Load();var s=SceneView.lastActiveSceneView;if(s){s.LookAtDirect(P(-34,79,1.55f),Q,8f);s.Focus();s.Repaint();}}
        [MenuItem("pAnos/Кемерово/Проверки/Радуга — двор и паркинг")]
        public static void Verify()
        {
            var temp=new GameObject("Проверка двора Радуги"){hideFlags=HideFlags.HideAndDontSave};
            try
            {
                var city=temp.AddComponent<CityWorld>();
                var palette=new[]{"Grass","Water","Sidewalk","Road","Marking","Wall","Roof","Paint-Grass","Paint-Dirt","Paint-Asphalt","Paint-Gravel"}
                    .Select(n=>AssetDatabase.LoadAssetAtPath<Material>($"Assets/City/{n}.mat")).ToArray();
                var physics=new[]{"Grass","Dirt","Asphalt","Gravel"}
                    .Select(n=>AssetDatabase.LoadAssetAtPath<PhysicsMaterial>($"Assets/City/Surface-{n}.physicMaterial")).ToArray();
                var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");
                city.Configure(null,palette,edits,physics);city.ShowArea(P(12,91),0);
                var chunk=city.LoadedChunk(Cell);
                if(!chunk||!chunk.RadugaMallRearActive)throw new InvalidDataException("Слой отключён или изменены исходные оси/модель; сохранена базовая карта.");
                var root=chunk.transform.Find(CityChunk.RadugaMallRearRoot);
                if(!root)throw new InvalidDataException("Отсутствует активный слой.");
                Physics.SyncTransforms();int count=0;
                RaycastHit[] Rays(float x,float z,float height=2.2f,float depth=3f)=>Physics.RaycastAll(P(x,z,height),Vector3.down,depth)
                  .Where(h=>h.collider.transform.IsChildOf(temp.transform)).ToArray();
                void Road(float x,float z,float height=.075f)
                {
                    var r=Rays(x,z).Where(h=>h.collider.name=="Дорожное полотно").ToArray();
                    if(r.Length!=1||!r[0].collider.transform.IsChildOf(root)||Mathf.Abs(r[0].point.y-height)>.009f)
                        throw new InvalidDataException($"Разрыв покрытия / дублирование: {x:F2},{z:F2} ({r.Length})");
                    if(!chunk.TryRoadFace(r[0],out var owner,out _)||owner==null)throw new InvalidDataException("Не сохранён исходный ID дороги.");
                    count++;
                }
                foreach(float z in new[]{28.03f,28.31f,29.24f})
                    foreach(float x in new[]{-66.7f,-64.1f,-61.32f,115.07f,125.09f,132.14f})Road(x,z);
                foreach(var k in new[]{new Vector2(-66f,54.32f),new Vector2(-66.2f,89.32f),new Vector2(-65.1f,117.12f),
                    new Vector2(-61f,129.22f),new Vector2(-35.5f,132.41f),new Vector2(-10.2f,131.2f),
                    new Vector2(11.3f,112.3f),new Vector2(10.5f,82.7f),new Vector2(27.1f,63.9f),
                    new Vector2(84.4f,67.1f),new Vector2(99.5f,42.4f),new Vector2(132.1f,45.3f),new Vector2(137.9f,62.4f)})Road(k.x,k.y);
                foreach(var k in new[]{new Vector2(-54.94f,96.65f),new Vector2(-54.94f,98.83f),new Vector2(-54.94f,101.45f),
                    new Vector2(.65f,104.25f),new Vector2(.65f,109.32f),new Vector2(.65f,114.02f),new Vector2(.65f,118.82f)})Road(k.x,k.y,.04f);
                var mall=chunk.Houses.Single(h=>h.Id=="350955214848");
                foreach(float floor in new[]{.04f,3.55f,7.1f})
                {
                    var hits=Rays(-26.27f,72.23f,floor+.8f,1.3f)
                        .Where(h=>h.collider.transform.IsChildOf(mall.Model)&&Mathf.Abs(h.point.y-floor)<.012f).ToArray();
                    if(hits.Length!=1)throw new InvalidDataException($"Нет единственной коллизии пола {floor:F2} ({hits.Length})");
                    count++;
                }
                bool Blocked(float z)=>Physics.RaycastAll(P(-57,z,1.3f),Q*Vector3.right,3.0f).Any(h=>h.collider.transform.IsChildOf(mall.Model));
                if(Blocked(98.98f)||!Blocked(115.0f))throw new InvalidDataException("Первый въезд должен быть открыт, дальние ворота закрыты.");
                count+=2;
                foreach(var r in mall.Model.GetComponentsInChildren<MeshRenderer>())
                {
                    if(!r.name.StartsWith("Двор · проезды и открытые места")&&!r.name.Contains("белая разметка"))continue;
                    if(r.name.Contains("белая разметка")&&!r.name.StartsWith("Крытая парковка · рампы и разметка")&&!r.name.StartsWith("Двор · проезды"))continue;
                    if(r.enabled||r.GetComponents<Collider>().Any(c=>c.enabled))throw new InvalidDataException("Старое пересекающееся покрытие не отключилось: "+r.name);
                }
                var soil=root.GetComponentsInChildren<MeshCollider>().FirstOrDefault(c=>c.name=="Ручное покрытие");
                if(!soil||!city.IsSoil(soil))throw new InvalidDataException("Потеряна возможность оформления газона.");
                var meshes=root.GetComponentsInChildren<MeshFilter>();
                if(!meshes.Any(x=>x.sharedMesh.name.StartsWith("garage_L2_stall_lines"))||
                    !meshes.Any(x=>x.sharedMesh.name.StartsWith("plaza_concrete_tiles"))||
                    !meshes.Any(x=>x.sharedMesh.name.StartsWith("temple_fence_diamonds")))
                    throw new InvalidDataException("Не найдена модель детализации.");
                Debug.Log($"RADUGA_MALL_REAR_PASS: {count} rays and portal checks; {meshes.Length} batches. No old paved court or double deck floor.");
            }
            finally{UnityEngine.Object.DestroyImmediate(temp);}
        }
    }
}
