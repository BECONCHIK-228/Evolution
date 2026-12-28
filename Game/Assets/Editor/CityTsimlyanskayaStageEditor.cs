using System;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityTsimlyanskayaStageEditor
    {
        private const string TogglePath="pAnos/Кемерово/Детализация/Цимлянская — перекрёсток 157 м";
        private static readonly Vector2Int Cell=new(0,1);
        private static readonly Vector3 O=new(667.3954f,0,1398.01343f);
        private static readonly Vector3 F=new(.479626466f,0,.877472765f);
        private static readonly Vector3 R=new(.877472765f,0,-.479626466f);
        private static CityWorld Load()
        {
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!w)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            return w;
        }
        private static void Show(CityWorld w){w.ShowArea(O-F*300,1);w.Rebuild(Cell);}
        [MenuItem(TogglePath)]
        private static void Toggle()
        {
            EditorPrefs.SetBool(CityChunk.JunctionStagePreference,!EditorPrefs.GetBool(CityChunk.JunctionStagePreference,true));
            Show(Load());
        }
        [MenuItem(TogglePath,true)]
        private static bool ToggleCheck()
        {
            Menu.SetChecked(TogglePath,EditorPrefs.GetBool(CityChunk.JunctionStagePreference,true));return true;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Цимлянская — новый перекрёсток")]
        private static void Focus()
        {
            Show(Load());var scene=SceneView.lastActiveSceneView;
            if(scene){scene.LookAtDirect(O-F*294,Quaternion.Euler(53,208,0),95);scene.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Проверки/Цимлянская — перекрёсток 157 м")]
        public static void Verify()
        {
            var w=Load();Show(w);Physics.SyncTransforms();
            var chunk=w.LoadedChunk(Cell);
            if(!chunk||!chunk.RadugaSouthStageActive||!chunk.TsimlyanskayaStageActive)
                throw new InvalidOperationException("Детализация не активна: проверьте выключатели и исходные профили.");
            int checkedRays=0;
            void RoadRay(float x,float t)
            {
                var p=O-F*t+R*x;
                var hits=Physics.RaycastAll(p+Vector3.up*3,Vector3.down,4)
                    .Where(h=>h.collider.name=="Дорожное полотно").ToArray();
                if(hits.Length!=1)throw new InvalidOperationException($"На дороге {x:0.00}/{t:0.00} найдено {hits.Length} коллайдеров вместо одного.");
                if(hits[0].collider.transform.parent.name.Contains("Цимлянская")&&!chunk.TryRoadFace(hits[0],out var owner,out _))
                    throw new InvalidOperationException("Потерян исходный дорожный ID.");
                if(Mathf.Abs(hits[0].point.y-.075f)>.0025f)throw new InvalidOperationException("Перепад асфальта.");
                checkedRays++;
            }
            foreach(var t in new[]{244.5f,251f,262f,275f,286f,301f,320f,340f,360f,380f,398f})
            {
                float west=t<277.6f?-7.5f:Mathf.Lerp(-7.59f,-6.01f,Mathf.Clamp01((t-277.6f)/122.4f));
                float east=t<268.1f?7.62f:Mathf.Lerp(7.62f,11.05f,Mathf.Clamp01((t-268.1f)/131.9f));
                RoadRay(west-2.0f,t);RoadRay(west+2.0f,t);RoadRay(east-1.6f,t);RoadRay(east+2.0f,t);
            }
            foreach(var x in new[]{-40f,-32f,-24f})RoadRay(x,278.35f);
            foreach(var x in new[]{20f,32f,45f,53f})RoadRay(x,266.8f);
            RoadRay(52f,280.8f);
            var names=chunk.GetComponentsInChildren<MeshFilter>().Select(f=>f.sharedMesh?f.sharedMesh.name:"").ToArray();
            foreach(string prefix in new[]{"tram_rails","east_tram_ballast","pedestrian_X_fence","junction_signals","west_bus_shelter","tram_platform_barrier","south_zebra","corner_curb"})
                if(!names.Any(n=>n.StartsWith(prefix)))throw new InvalidOperationException("Отсутствует модель "+prefix);
            var root=chunk.transform.Find("Цимлянская — детальный перекрёсток · 157 м");
            if(!root)throw new InvalidOperationException("Не найден слой.");
            var soil=root.GetComponentsInChildren<MeshCollider>().FirstOrDefault(c=>c.name=="Ручное покрытие");
            if(!soil||!w.IsSoil(soil))throw new InvalidOperationException("Газон не редактируется.");
            Debug.Log($"TSIMLYANSKAYA_STAGE_PASS: {checkedRays} дорожных лучей, непрерывные поверхности, исходные ID и модели, редактируемый газон.");
        }
    }
}
