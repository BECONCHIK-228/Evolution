using System;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityRadugaSouthStageEditor
    {
        private const string TogglePath="pAnos/Кемерово/Детализация/Радуга — южный участок 243 м";
        private static readonly Vector2Int Cell=new(0,1);
        private static CityWorld Load()
        {
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!w)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            return w;
        }
        private static readonly Vector3 Origin=new(667.3954f,0,1398.01343f);
        private static readonly Vector3 Forward=new(.479626466f,0,.877472765f);
        private static readonly Vector3 Right=new(.877472765f,0,-.479626466f);
        private static void Show(CityWorld w)
        {
            w.ShowArea(Origin-Forward*120,1);w.Rebuild(Cell);
        }
        [MenuItem(TogglePath)]
        private static void Toggle()
        {
            bool on=!EditorPrefs.GetBool(CityChunk.SouthStagePreference,true);
            EditorPrefs.SetBool(CityChunk.SouthStagePreference,on);Show(Load());
        }
        [MenuItem(TogglePath,true)]
        private static bool ToggleCheck()
        {
            Menu.SetChecked(TogglePath,EditorPrefs.GetBool(CityChunk.SouthStagePreference,true));
            return true;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Радуга — новый южный участок")]
        private static void Focus()
        {
            var world=Load();Show(world);
            var scene=SceneView.lastActiveSceneView;
            if(scene){scene.LookAtDirect(Origin-Forward*112,Quaternion.Euler(53,208,0),100);scene.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Проверки/Радуга — южный участок 243 м")]
        public static void Verify()
        {
            var w=Load();Show(w);Physics.SyncTransforms();
            var chunk=w.LoadedChunk(Cell);
            if(!chunk||!chunk.RadugaSouthStageActive)
                throw new InvalidOperationException("Детализация не активна: проверьте выключатель и исходные ручные дороги.");
            int samples=0;
            foreach(float d in new[]{.5f,6f,25f,40f,76f,110f,149.5f,150.5f,166f,208f,233f,242.5f})
                foreach(float lateral in new[]{-9.37f,-4.87f,4.87f,9.37f})
                {
                    var p=Origin-Forward*d+Right*lateral;
                    var hits=Physics.RaycastAll(p+Vector3.up*2,Vector3.down,3)
                        .Where(h=>h.collider.name=="Дорожное полотно").ToArray();
                    if(hits.Length!=1)
                        throw new InvalidOperationException($"На полосе {d:0.0}/{lateral:0.0}: {hits.Length} коллайдеров, ожидается один.");
                    samples++;
                }
            foreach(string id in new[]{"manual-4067670d53f44dcda484b83d687f7184","manual-d85f80352cfe49448618ece47bcdb5a2"})
                if(!chunk.Roads.Exists(r=>r.Id==id))throw new InvalidOperationException("Потерян исходный ручной профиль.");
            var names=chunk.GetComponentsInChildren<MeshFilter>().Select(f=>f.sharedMesh?f.sharedMesh.name:"").ToArray();
            foreach(string key in new[]{"four_continuous_rails","bus_shelter","rounded_driveway_curbs","west_parking_apron","east_walk"})
                if(!names.Any(n=>n.StartsWith(key)))throw new InvalidOperationException("Не найдена модель: "+key);
            Debug.Log($"RADUGA_SOUTH_STAGE_PASS: {samples} лучей без наложений, обе ручные дороги сохранены, модели присутствуют.");
        }
    }
}
