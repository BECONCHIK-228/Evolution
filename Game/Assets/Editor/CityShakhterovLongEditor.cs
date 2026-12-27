using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityShakhterovLongEditor
    {
        private static readonly Vector3 Origin = new(675.1151f,0,1394.116f);
        private static readonly Vector3 Forward = new(.452590f,0,.891719f);
        private static float Station(Vector3 p)=>Vector3.Dot(p-Origin,Forward);
        private static CityWorld Load()
        {
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            city.ShowArea(Origin+Forward*900,2);
            foreach(var cell in new[]{new Vector2Int(0,1),new Vector2Int(1,1),new Vector2Int(0,2),new Vector2Int(1,2)})city.Rebuild(cell);
            return city;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — продолжение 1,45 км")]
        private static void Focus()
        {
            Load();
            var view=SceneView.lastActiveSceneView;
            if(view){view.LookAtDirect(Origin+Forward*1030,Quaternion.Euler(38,29,0),185);view.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — вид с дороги у школы")]
        private static void Street()
        {
            Load();
            var view=SceneView.lastActiveSceneView;
            if(view){view.LookAtDirect(Origin+Forward*1110+new Vector3(30,2.1f,-8),Quaternion.Euler(1,29,0),12);view.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Проверки/Длинный участок Шахтёров")]
        public static void Verify()
        {
            var world=Load();
            var p=world.Edits.raduga;
            if(!p.longEnabled||!p.extensionEnabled||!p.trafficPaths)throw new InvalidOperationException("Включи длинный участок и траектории.");
            var paths=world.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<CityLanePath>()).ToArray();
            Vector3 First(CityLanePath path)=>path.transform.TransformPoint(path.Points[0]);
            Vector3 Last(CityLanePath path)=>path.transform.TransformPoint(path.Points[^1]);
            var longPaths=paths.Where(q=>q.transform.parent.parent.parent.name.StartsWith("Шахтёров · продолжение")).ToArray();
            if(longPaths.Length!=12)throw new InvalidDataException($"Ожидалось 12 сегментов траекторий; получено {longPaths.Length}.");
            Physics.SyncTransforms();
            int samples=0;
            foreach(var path in longPaths)
                foreach(var pos in path.Points.Skip(1).Take(path.Points.Count-2))
                {
                    if(!Physics.RaycastAll(path.transform.TransformPoint(pos)+Vector3.up*2,Vector3.down,3)
                        .Any(h=>h.collider.name=="Асфальт · продолжение три полосы"))
                        throw new InvalidDataException($"Нет дорожного коллайдера под траекторией {path.name} {pos}.");
                    samples++;
                }
            foreach(float s in new[]{p.extensionEnd+25,720f,755f,900f,1125f,p.longEnd-25})
            {
                var crossing=longPaths.Where(q=>s>Mathf.Min(Station(First(q)),Station(Last(q)))&&s<Mathf.Max(Station(First(q)),Station(Last(q)))).ToArray();
                if(crossing.Length!=6||crossing.Count(q=>Station(Last(q))>Station(First(q)))!=3)
                    throw new InvalidDataException($"На {s} м не 3+3 полосы.");
            }
            // Pair endpoints at the original 560 m boundary and the inter-tile 735 m seam.
            foreach(float s in new[]{p.extensionEnd,735f})
            {
                var ends=paths.SelectMany(q=>new[]{(path:q,position:First(q)),(path:q,position:Last(q))})
                    .Where(e=>Mathf.Abs(Station(e.position)-s)<3).ToArray();
                if(ends.Length!=12)throw new InvalidDataException($"На стыке {s} м ожидалось 12 концов, получено {ends.Length}.");
                foreach(var e in ends)
                    if(!ends.Any(other=>other.path!=e.path&&Vector3.Distance(e.position,other.position)<.2f))
                        throw new InvalidDataException($"Разрыв на стыке {s} м у {e.path.name}.");
            }
            // Same six project control points, including the two previously verified crossings.
            foreach(var destination in new[]{new Vector3(1576,0,1937),new Vector3(658,0,1365),
                new Vector3(-1797,0,-1825),new Vector3(1580,0,-2649),new Vector3(-1205,0,3753),new Vector3(1351,0,3852)})
            {
                world.ShowArea(destination,1);Physics.SyncTransforms();
                if(!Physics.Raycast(destination+Vector3.up*600,Vector3.down,out var hit,650)||!hit.collider.GetComponentInParent<CityChunk>())
                    throw new InvalidDataException($"Нет поверхности у контрольной точки {destination}.");
            }
            world.ShowArea(Origin+Forward*900,2);
            Debug.Log($"SHAKHTEROV_LONG_PASS: 3+3 полосы, 12 сегментов, {samples} лучей, стыки {p.extensionEnd} и 735 м; 6/6 контрольных точек.");
        }
    }
}
