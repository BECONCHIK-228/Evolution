using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    /// <summary>Checks only exterior model 68Б, its atlas anchor and closed parking gate.</summary>
    public static class CityParking68BEditor
    {
        public const string Id = "191090318336";
        public static readonly Vector3 Centre = new(1094.1106262f, 0, 1901.5459595f);
        private static readonly Vector2Int Cell = new(1,1);
        private static readonly Vector2[] Ring = {
            new(-19.981676f,11.721996f), new(-9.371154f,-23.32154f), new(19.981676f,-14.438204f),
            new(15.953725f,-1.157728f), new(4.856306f,-4.508460f), new(-3.572673f,23.32154f),
            new(-16.105484f,19.536659f), new(-14.26540f,13.447456f)
        };
        public static Transform Load()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Выйдите из Play Mode.");
            var city=Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city=Object.FindFirstObjectByType<CityWorld>();
            }
            city.ShowArea(Centre,1);
            city.Rebuild(Cell);
            var house=city.LoadedChunk(Cell).Houses.Single(h=>h.Id==Id);
            var model=house.Model;
            if (!model || Vector3.Distance(model.position,Centre)>.04f ||
                Mathf.Abs(Mathf.DeltaAngle(model.eulerAngles.y,0))>.04f ||
                Vector3.Distance(model.localScale,Vector3.one)>.001f)
                throw new InvalidDataException("Проверьте точную привязку парковки 68Б.");
            return model;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 68Б — парковка")]
        public static void Focus()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;
            var model=Load();
            if (model && SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(model.TransformPoint(0,1.9f,0),Quaternion.Euler(28,-35,0),75);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров, 68Б")]
        public static void Verify()
        {
            if (Application.isBatchMode) CityProject.Verify();
            var model=Load();
            if (!model) return;
            Physics.SyncTransforms();
            var city=Object.FindFirstObjectByType<CityWorld>();
            var house=city.LoadedChunk(Cell).Houses.Single(h=>h.Id==Id);
            var meshes=model.GetComponentsInChildren<MeshRenderer>();
            var materials=meshes.SelectMany(m=>m.sharedMaterials).Distinct().ToArray();
            if (meshes.Length!=11 || materials.Any(m=>!m || !m.shader.name.StartsWith("Universal Render Pipeline/")) ||
                materials.Count(m=>m.mainTexture)<3)
                throw new InvalidDataException("Не все меши, URP-материалы и фактуры парковки загрузились.");
            var shell=model.GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="P68B_Shell");
            using(var data=MeshUtility.AcquireReadOnlyMeshData(shell.sharedMesh))
            using(var vertices=new NativeArray<Vector3>(data[0].vertexCount,Allocator.Temp))
            {
                data[0].GetVertices(vertices);
                var points=vertices.ToArray().Select(p=>shell.transform.TransformPoint(p)).ToArray();
                if (house.Rings.Count!=1 || house.Rings[0].Length!=8) throw new InvalidDataException("Контур KMC1 изменён.");
                foreach(var c in house.Rings[0])
                {
                    var q=Centre+new Vector3(c.x,0,c.y);
                    if(!points.Any(v=>Mathf.Abs(v.x-q.x)<.035f && Mathf.Abs(v.z-q.z)<.035f))
                        throw new InvalidDataException($"Вершина парковки не совпала: {q}.");
                }
            }
            var bounds=meshes[0].bounds;
            foreach(var m in meshes)bounds.Encapsulate(m.bounds);
            if(bounds.min.y<-.05f || bounds.max.y<3.8f || bounds.max.y>4.5f)
                throw new InvalidDataException($"Неверная высота парковки: {bounds}.");
            bool IsHouse(RaycastHit hit)=>hit.collider && hit.collider.transform.IsChildOf(model);
            Vector3 At(Vector2 p,float h)=>model.TransformPoint(p.x,h,p.y);
            Vector2 Tangent(int edge)=>(Ring[(edge+1)%Ring.Length]-Ring[edge]).normalized;
            Vector2 Normal(int edge){var t=Tangent(edge);return new Vector2(t.y,-t.x);}
            Vector2 Point(int edge,float t)=>Vector2.Lerp(Ring[edge],Ring[(edge+1)%Ring.Length],t);
            int closed=0;
            // Each original wall is continuous, even behind the closed roller door.
            for(int e=0;e<8;e++)
                foreach(float t in new[]{.17f,.50f,.83f})
                    foreach(float y in new[]{.35f,1.65f,3.35f})
                    {
                        var p=Point(e,t);var n=Normal(e);
                        var origin=At(p+n*1.4f,y);
                        var dir=(At(p-n,y)-origin).normalized;
                        if(!Physics.RaycastAll(origin,dir,2.4f).Any(h=>IsHouse(h)&&h.collider.name=="P68B_Shell"))
                            throw new InvalidDataException($"Щель внешней стены на ребре {e}, {t:F2}, высота {y}.");
                        closed++;
                    }
            foreach(var p in new[]{new Vector2(-7,15),new Vector2(-10,1),new Vector2(-5,-16),new Vector2(10,-10)})
                if(!Physics.RaycastAll(At(p,7),Vector3.down,8).Any(h=>IsHouse(h)&&h.collider.name=="P68B_Roof"&&h.point.y>3.76f))
                    throw new InvalidDataException($"Кровля имеет просвет в {p}.");
            // The one visible right-hand entry is not playable. Probe the gate
            // itself and the solid shell behind it independently.
            var g=Point(2,.53f);var u=Tangent(2);var nGate=Normal(2);
            int gateRays=0;
            foreach(float a in new[]{-3.1f,0,3.1f})
                foreach(float y in new[]{.48f,1.42f,2.78f})
                {
                    var p=g+a*u;var origin=At(p+nGate*4.8f,y);var dir=(At(p-nGate,y)-origin).normalized;
                    var hits=Physics.RaycastAll(origin,dir,6).Where(IsHouse).ToArray();
                    if(!hits.Any(h=>h.collider.name=="P68B_ClosedGate")||!hits.Any(h=>h.collider.name=="P68B_Shell"))
                        throw new InvalidDataException($"Въезд не закрыт: смещение {a}, высота {y}.");
                    gateRays++;
                }
            var foot=At(g+nGate*4.8f,.75f);var head=At(g+nGate*4.8f,1.68f);
            var inward=(At(g+nGate*.2f,.75f)-foot).normalized;
            if(!Physics.CapsuleCastAll(foot,head,.30f,inward,6).Any(h=>IsHouse(h)&&h.collider.name=="P68B_ClosedGate"))
                throw new InvalidDataException("Капсула проходит через закрытый въезд.");
            foreach(var (depth,h) in new (float,float)[]{(.5f,.049f),(3,.197f),(5.5f,.345f),(6.9f,.112f)})
                if(!Physics.RaycastAll(At(g+nGate*depth,1),Vector3.down,2).Any(r=>IsHouse(r)&&r.collider.name=="P68B_EntrySlope"&&Mathf.Abs(r.point.y-h)<.06f))
                    throw new InvalidDataException($"Нет плавного внешнего уклона у въезда: {depth}.");

            // Compare the actual outline and non-flush approach points against
            // drivable road corridors, not just against a centerline.
            var probes=new List<(Vector2 point,string source)>();
            for(int e=0;e<8;e++)
                for(int j=0;j<=16;j++)
                    probes.Add((Point(e,j/16f)+Normal(e)*.19f,"roof"));
            for(int k=0;k<=12;k++)
                for(int j=0;j<=12;j++)
                    probes.Add((g+u*(-4.49f+8.98f*k/12f)+nGate*(.25f+6.6f*j/12f),"approach"));
            float closestRoad=float.PositiveInfinity;string closestRoadId="",closestSource="";
            Vector2 closestPoint=default;
            foreach(var probe in probes)
            {
                var world=At(probe.point,0);
                foreach(var chunk in city.LoadedChunks)
                    foreach(var road in chunk.Roads.Where(r=>r.Kind>0))
                    {
                        var route=road.Route;
                        for(int i=1;i<route.Length;i++)
                        {
                            var aa=chunk.transform.TransformPoint(route[i-1]);var bb=chunk.transform.TransformPoint(route[i]);
                            var a=new Vector2(aa.x,aa.z);var b=new Vector2(bb.x,bb.z);
                            var w=new Vector2(world.x,world.z);var v=b-a;
                            var t=Mathf.Clamp01(Vector2.Dot(w-a,v)/Mathf.Max(.001f,v.sqrMagnitude));
                            float clearance=Vector2.Distance(w,a+t*v)-road.Width*.5f;
                            if(clearance<closestRoad){closestRoad=clearance;closestRoadId=road.Id;closestPoint=probe.point;closestSource=probe.source;}
                        }
                    }
                // Validate overlaid outline/approach against all neighboring
                // house footprints, including rendered detailed 68/68А.
                foreach(var chunk in city.LoadedChunks)
                    foreach(var neighbor in chunk.Houses.Where(h=>h.Id!=Id))
                    {
                        var pivot=chunk.transform.TransformPoint(neighbor.Pivot);
                        if(neighbor.Contains(new Vector2(world.x-pivot.x,world.z-pivot.z)))
                            throw new InvalidDataException($"Парковка соприкасается с контуром соседнего здания {neighbor.Id} у {probe.point}.");
                        if(neighbor.Model && Physics.RaycastAll(new Vector3(world.x,65,world.z),Vector3.down,65).Any(hit=>hit.collider&&hit.collider.transform.IsChildOf(neighbor.Model)))
                            throw new InvalidDataException($"Парковка соприкасается с детальной моделью {neighbor.Id} у {probe.point}.");
                    }
            }
            Debug.Log($"PARKING68B_CLEARANCE: min road margin={closestRoad:F3}m road={closestRoadId}, area={closestSource}, local={closestPoint}.");
            if(closestRoad<-.025f)throw new InvalidDataException($"Парковка или подъезд пересекает проезжую часть: {closestRoad:F2} м, {closestRoadId}, {closestSource}, {closestPoint}.");
            Debug.Log($"PARKING68B_PASS: 8 exact KMC1 vertices, {closed} sealed-wall rays, 4 roof probes, {gateRays} blocked-gate rays + blocked capsule, 4 slope probes, no neighboring buildings/road intersection, height {bounds.max.y:F3}m, {meshes.Length} meshes, {materials.Length} materials.");
        }
    }
}
