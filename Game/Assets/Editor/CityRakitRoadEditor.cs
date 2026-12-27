using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityRakitRoadEditor
    {
        private static readonly Vector3 Origin = new(675.1151f,0,1394.116f);
        private static readonly Vector3 Forward = new(.452590f,0,.891719f);
        private static float S(Vector3 p)=>Vector3.Dot(p-Origin,Forward);
        private static CityWorld Load()
        {
            var world=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!world)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            world.ShowArea(new Vector3(1360,0,2780),2);
            foreach(var cell in new[]{new Vector2Int(1,2),new Vector2Int(1,3)})world.Rebuild(cell);
            return world;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — развилка Ракитянского")]
        private static void Focus()
        {
            Load();
            var view=SceneView.lastActiveSceneView;
            if(view){view.LookAtDirect(new Vector3(1390,0,2741),Quaternion.Euler(55,20,0),110);view.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Ракитянского — остановка Линейная")]
        private static void Stop()
        {
            Load();
            var view=SceneView.lastActiveSceneView;
            if(view){view.LookAtDirect(new Vector3(1295,0,3054),Quaternion.Euler(48,-18,0),85);view.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров — Ракитянского")]
        public static void Verify()
        {
            CityRoadLibrary.EnsureCatalog();
            var world=Load();
            var paths=world.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<CityLanePath>()).ToArray();
            Vector3 First(CityLanePath q)=>q.transform.TransformPoint(q.Points[0]);
            Vector3 Last(CityLanePath q)=>q.transform.TransformPoint(q.Points[^1]);
            bool Rakit(CityLanePath q)
            {
                for(var t=q.transform;t;t=t.parent)if(t.name.StartsWith("Ракитянского ·"))return true;
                return false;
            }
            var detail=paths.Where(Rakit).ToArray();
            var through=detail.Where(q=>q.name.StartsWith("Полоса")).ToArray();
            Physics.SyncTransforms();
            int samples=0;
            foreach(var q in detail)
                foreach(var local in q.Points.Skip(1).Take(q.Points.Count-2))
                {
                    if(!Physics.RaycastAll(q.transform.TransformPoint(local)+Vector3.up*2,Vector3.down,3)
                        .Any(h=>h.collider.name=="Асфальт · Ракитянского"||h.collider.name=="Асфальт ответвления"||h.collider.name=="Асфальт перекрёстка и проездов"))
                        throw new InvalidDataException($"Нет дорожного коллайдера под {q.name} {local}.");
                    samples++;
                }
            foreach(float station in new[]{world.Edits.raduga.longEnd+10,1475,1590,1700,1800,1950,2060})
            {
                var crossing=through.Where(q=>station>Mathf.Min(S(First(q)),S(Last(q)))&&station<Mathf.Max(S(First(q)),S(Last(q)))).ToArray();
                int expected=station<1510?6:4;
                if(crossing.Length!=expected || crossing.Count(q=>S(Last(q))>S(First(q)))!=expected/2)
                    throw new InvalidDataException($"На {station} м ожидается {expected} полос, фактически {crossing.Length}.");
            }
            foreach(float station in new[]{world.Edits.raduga.longEnd,1780})
            {
                var ends=paths.SelectMany(q=>new[]{(q,p:First(q)),(q,p:Last(q))}).Where(x=>Mathf.Abs(S(x.p)-station)<4).ToArray();
                int expected=station<1500?12:8;
                if(ends.Length!=expected)throw new InvalidDataException($"Стык {station}: {ends.Length}/{expected} концов.");
                foreach(var e in ends)
                    if(!ends.Any(other=>other.q!=e.q&&Vector3.Distance(e.p,other.p)<.2f))
                        throw new InvalidDataException($"Разрыв на {station}: {e.q.name}");
            }
            var stops=world.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<Transform>())
                .Count(t=>t.name=="Трамвайная остановка Линейная");
            if(stops!=2)throw new InvalidDataException($"Ожидалось две остановки, получено {stops}.");
            foreach(var destination in new[]{new Vector3(1576,0,1937),new Vector3(658,0,1365),
                new Vector3(-1797,0,-1825),new Vector3(1580,0,-2649),new Vector3(-1205,0,3753),new Vector3(1351,0,3852)})
            {
                world.ShowArea(destination,1);Physics.SyncTransforms();
                if(!Physics.Raycast(destination+Vector3.up*600,Vector3.down,out var hit,650)||!hit.collider.GetComponentInParent<CityChunk>())
                    throw new InvalidDataException($"Нет поверхности у {destination}.");
            }
            world.ShowArea(new Vector3(1360,0,2780),2);
            Debug.Log($"RAKIT_ROAD_PASS: {samples} лучей, 3+3 → 2+2, стыки, 2 остановки, 6/6 точек.");
        }
    }
}
