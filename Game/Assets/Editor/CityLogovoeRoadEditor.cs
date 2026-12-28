using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityLogovoeRoadEditor
    {
        private static Vector3 Position(double lon,double lat) =>
            new((float)((lon-86.106)*111320*Math.Cos(55.387*Math.PI/180)),0,(float)((lat-55.387)*111320));
        private static CityWorld Load()
        {
            var world=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!world)throw new InvalidOperationException("Сначала открой карту Кемерово.");
            return world;
        }
        private static void Focus(double lon,double lat,float size)
        {
            var p=Position(lon,lat);
            var world=Load();
            world.Clear();
            world.ShowArea(p,1);
            var view=SceneView.lastActiveSceneView;
            if(view){view.LookAtDirect(p,Quaternion.Euler(55,20,0),size);view.Repaint();}
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — от Радуги к Логовому")]
        private static void South()=>Focus(86.1153,55.3983,120);
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — начало Логового")]
        private static void Junction()=>Focus(86.089479,55.385714,140);
        [MenuItem("pAnos/Кемерово/Переходы по карте/Логовое — лесной участок")]
        private static void Forest()=>Focus(86.087568,55.380446,100);
        [MenuItem("pAnos/Кемерово/Переходы по карте/Кузнецкий мост — подход")]
        private static void Bridge()=>Focus(86.078814,55.371888,160);

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров — Логовое — Кузнецкий мост")]
        public static void Verify()
        {
            var world=Load();
            world.Clear();
            var probes=new[]{
                (86.1153,55.3983,252258539L),(86.1106,55.3934,252258540L),
                (86.103,55.3879,75552104L),(86.09632,55.386328,216909311L),
                (86.087568,55.380446,85041826L),(86.08383,55.376852,1314423502L),
                (86.078814,55.371888,1314423505L),(86.0757,55.3682,76922941L)
            };
            int rays=0;
            foreach(var (lon,lat,way) in probes)
            {
                var point=Position(lon,lat);
                world.ShowArea(point,1);
                Physics.SyncTransforms();
                var candidates=world.LoadedChunks.SelectMany(c=>c.Roads
                    .Where(r=>long.TryParse(r.Id,out long id)&&id/1024==way)
                    .SelectMany(r=>Enumerable.Range(1,r.Points.Length-1)
                        .Select(i=>c.transform.TransformPoint((r.Points[i-1]+r.Points[i])*.5f))))
                    .OrderBy(p=>(p-point).sqrMagnitude).Take(5).ToArray();
                if(candidates.Length==0)throw new InvalidDataException($"Не найдена ось OSM {way}.");
                foreach(var p in candidates)
                {
                    bool ok=Physics.RaycastAll(p+Vector3.up*2,Vector3.down,3)
                        .Any(h=>h.collider.name=="Дорожное полотно"&&h.collider.GetComponentInParent<CityChunk>());
                    if(!ok)throw new InvalidDataException($"Нет дорожного коллайдера на {way}: {p}.");
                    rays++;
                }
            }
            world.ShowArea(Position(86.087568,55.380446),1);
            if(!world.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<MeshFilter>())
                .Any(m=>m.name=="Логовое · двойная осевая"))
                throw new InvalidDataException("Нет двойной осевой на Логовом.");
            if(world.Edits.raduga.tramTracks && !world.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<MeshFilter>())
                .Any(m=>m.name=="Шахтёров — Логовое · рельсы OSM"))
                throw new InvalidDataException("Не построены отдельные оси трамвая.");
            foreach(var p in new[]{new Vector3(1576,0,1937),new Vector3(658,0,1365),
                new Vector3(-1797,0,-1825),new Vector3(1580,0,-2649),new Vector3(-1205,0,3753),new Vector3(1351,0,3852)})
            {
                world.ShowArea(p,1);Physics.SyncTransforms();
                if(!Physics.Raycast(p+Vector3.up*600,Vector3.down,out var hit,650)||!hit.collider.GetComponentInParent<CityChunk>())
                    throw new InvalidDataException($"Нет поверхности у {p}.");
            }
            world.ShowArea(Position(86.117144,55.400001),1);
            Debug.Log($"LOGOVOE_CORRIDOR_PASS: {rays} дорожных лучей, разметка, рельсы, 6/6 точек.");
        }
    }
}
