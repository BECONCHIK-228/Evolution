using System;
using System.IO;
using System.Linq;
using Panos.City;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Panos.CityEditor
{
    public static class CityShakhterov68Editor
    {
        private const string Id = "191090321408";
        private static readonly Vector3 Centre = new(1085.03667f, 0, 1981.29565f);
        private static readonly Vector2Int Cell = new(1, 1);
        private const float Yaw = 111.9f;
        private static readonly float[] PassageCentres = { -49.3367f, 39.2654f };
        private static CityChunk.House Load()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Выйдите из Play Mode.");
            var city = Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city = Object.FindFirstObjectByType<CityWorld>();
            }
            city.ShowArea(Centre, 1);
            city.Rebuild(Cell);
            var house = city.LoadedChunk(Cell).Houses.Single(h => h.Id == Id);
            if (!house.Model || Vector3.Distance(house.Model.position, Centre) > .05f ||
                Mathf.Abs(Mathf.DeltaAngle(house.Model.eulerAngles.y, Yaw)) > .05f)
                throw new InvalidDataException("Проверьте точную привязку дома на Шахтёров, 68.");
            return house;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 68 — жилой комплекс")]
        public static void Focus()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;
            var house = Load();
            if (house?.Model && SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(house.Model.TransformPoint(0, 14, -25),
                    house.Model.rotation * Quaternion.Euler(16, 2, 0), 115);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров, 68")]
        public static void Verify()
        {
            if (Application.isBatchMode) CityProject.Verify();
            var house = Load();
            if (house == null) return;
            var model = house.Model;
            Physics.SyncTransforms();
            var meshes = model.GetComponentsInChildren<MeshRenderer>();
            var materials = meshes.SelectMany(m => m.sharedMaterials).Distinct().ToArray();
            if (meshes.Length < 10 || materials.Any(m => !m || !m.shader.name.StartsWith("Universal Render Pipeline/")) ||
                materials.Count(m => m.mainTexture) < 4)
                throw new InvalidDataException("Нет полного набора мешей, URP-материалов и процедурных фактур дома 68.");
            var shell = model.GetComponentsInChildren<MeshFilter>().Single(m => m.name == "S68_Shell");
            using (var data = MeshUtility.AcquireReadOnlyMeshData(shell.sharedMesh))
            using (var positions = new NativeArray<Vector3>(data[0].vertexCount, Allocator.Temp))
            {
                data[0].GetVertices(positions);
                var worldVertices = positions.ToArray().Select(p => shell.transform.TransformPoint(p)).ToArray();
                // KMC1/pivot remain original; only the visible acute corner at
                // entrance 5 has been corrected along the actual adjoining sides.
                var oldApex=model.TransformPoint(-31.58939717f,0,-4.56841787f);
                var newApex=model.TransformPoint(-31.58939717f,0,-6.99019040f);
                int matchedOriginal=0, matchedCorrected=0;
                foreach (var corner in house.Rings[0])
                {
                    var p = Centre + new Vector3(corner.x, 0, corner.y);
                    if (Mathf.Abs(p.x-oldApex.x)<.035f && Mathf.Abs(p.z-oldApex.z)<.035f)
                    { p=newApex; matchedCorrected++; }
                    else matchedOriginal++;
                    if (!worldVertices.Any(v => Mathf.Abs(v.x - p.x) < .035f && Mathf.Abs(v.z - p.z) < .035f))
                        throw new InvalidDataException($"Вершина исправленного контура не совпала: {p}.");
                }
                if(matchedOriginal!=35||matchedCorrected!=1||worldVertices.Any(v=>Mathf.Abs(v.x-oldApex.x)<.035f&&Mathf.Abs(v.z-oldApex.z)<.035f))
                    throw new InvalidDataException("Проверьте 35 неизменных вершин и отсутствие прежнего треугольного угла.");
                Debug.Log("SHAKHTEROV_68_CORRECTED_RING_PASS: 35 original vertices and one locally corrected exterior, raw KMC1 unchanged.");
            }
            var bounds = meshes[0].bounds;
            foreach (var mesh in meshes) bounds.Encapsulate(mesh.bounds);
            if (bounds.min.y < -.08f || bounds.min.y > .05f || bounds.max.y < 34.8f || bounds.max.y > 36.5f)
                throw new InvalidDataException($"Неверная высота/основание: {bounds}.");
            bool IsHouse(RaycastHit hit) => hit.collider && hit.collider.transform.IsChildOf(model);
            foreach (float x in PassageCentres)
            {
                foreach (float dx in new[] { -2.5f, 0, 2.5f })
                {
                    // Both portals must remain physically open at adult and vehicle heights.
                    foreach (float y in new[] { 1.65f, 3.2f, 5f })
                    {
                        var origin = model.TransformPoint(x + dx, y, -34);
                        if (Physics.RaycastAll(origin, model.forward, 65).Any(IsHouse))
                            throw new InvalidDataException($"Проезд {x} перекрыт на высоте {y}, смещение {dx}.");
                    }
                }
                var foot = model.TransformPoint(x, .38f, -34);
                var head = model.TransformPoint(x, 1.40f, -34);
                if (Physics.CapsuleCastAll(foot, head, .32f, model.forward, 65).Any(IsHouse))
                    throw new InvalidDataException($"Персонаж не проходит арку {x}.");
                // D=14 lies inside both exact footprint cross sections.
                var asphalt = model.TransformPoint(x, 1, -14);
                if (!Physics.RaycastAll(asphalt, Vector3.down, 2).Any(h => IsHouse(h) &&
                    h.collider.name == "S68_PassagePaving" && h.point.y > .015f && h.point.y < .06f))
                    throw new InvalidDataException($"Нет асфальта внутри проезда {x}.");
                var above = model.TransformPoint(x, 45, -14);
                if (!Physics.RaycastAll(above, Vector3.down, 40).Any(IsHouse))
                    throw new InvalidDataException($"Нет перекрытия над аркой {x}.");
                var side = model.TransformPoint(x + 5.3f, 2, -34);
                if (!Physics.RaycastAll(side, model.forward, 65).Any(IsHouse))
                    throw new InvalidDataException($"Отсутствует соседняя коллизия у арки {x}.");
                Debug.Log($"SHAKHTEROV_68_ARCH_PASS: {x}, 9 лучей, капсула 1.75 м, асфальт, крыша и стенка.");
            }
            // The former isolated triangle is now genuinely straight across the
            // entire #5 wall, independently of the visible stairwell/window meshes.
            Vector2 fifthA=new(-27.12073941f,7.44720148f),fifthB=new(-39.09492611f,6.22259753f);
            Vector2 fifthT=(fifthB-fifthA).normalized,fifthN=new(-fifthT.y,fifthT.x);
            foreach(float t in new[]{.08f,.23f,.37319092f,.50f,.76f,.92f})
                foreach(float y in new[]{1.1f,9.7f,25.5f})
                {
                    var q=Vector2.Lerp(fifthA,fifthB,t);var p=q+fifthN*3;
                    var origin=model.TransformPoint(p.x,y,-p.y);var end=model.TransformPoint(q.x,y,-q.y);
                    var hit=Physics.RaycastAll(origin,(end-origin).normalized,3.15f).Where(IsHouse)
                        .Where(h=>h.collider.name=="S68_Shell").OrderBy(h=>h.distance).FirstOrDefault();
                    if(!hit.collider||Mathf.Abs(hit.distance-3)>.035f)
                        throw new InvalidDataException($"Прежний угловой выступ остался: t={t}, y={y}, distance={hit.distance:F3}.");
                }
            Debug.Log("SHAKHTEROV_68_STRAIGHT_ENTRY5_PASS: 18 wall collider rays confirm one straight wall without the triangular fold.");
            // User's courtyard map projected onto the original boundary. These are
            // reference anchors, not surveyed coordinates. X increases from #7 to #1;
            // D faces the avenue, so all seven door normals lead toward the courtyard.
            var entries = new (int number,float x,float d,float cos,float sin)[]
            {
                (7,-88.68f,-5.57393f,-.63081372f,-.77593431f),
                (6,-63.11f,5.46278f,-.99949985f,-.03162343f),
                (5,-33.10783276f,6.83489950f,-.99481106f,-.10173965f),
                (4,-4.49f,7.68146f,-.99994643f,-.01035078f),
                (3,22.39f,7.95970f,-.99994643f,-.01035078f),
                (2,54.25f,8.28950f,-.99994643f,-.01035078f),
                (1,83.15f,-.69734f,-.78551831f,.61883842f)
            };
            if (meshes.Count(m => m.name.StartsWith("S68_Entrance_")) != entries.Length)
                throw new InvalidDataException("Дом должен иметь семь отдельных дворовых подъездов.");
            foreach(var e in entries)
            {
                string meshName=$"S68_Entrance_{e.number}";
                Vector3 At(float offset,float y) => model.TransformPoint(e.x-offset*e.sin,y,-(e.d+offset*e.cos));
                bool ThisEntrance(RaycastHit hit) => IsHouse(hit)&&hit.collider.name==meshName;
                var doorDirection=(At(0,1.3f)-At(1,1.3f)).normalized;
                var door=Physics.RaycastAll(At(3.2f,1.3f),doorDirection,3.2f).Where(IsHouse).OrderBy(h=>h.distance).FirstOrDefault();
                if(!ThisEntrance(door)||Mathf.Abs(door.distance-2.74f)>.22f)
                    throw new InvalidDataException($"Подъезд {e.number}: дверь не соответствует дворовой точке на карте.");
                foreach(var (offset, elevation) in new (float,float)[]{(2.29f,.04f),(2.00f,.14f),(1.66f,.28f),(1.2f,.42f),(.78f,.42f)})
                    if(!Physics.RaycastAll(At(offset,1),Vector3.down,1).Any(h=>ThisEntrance(h)&&Mathf.Abs(h.point.y-elevation)<.035f))
                        throw new InvalidDataException($"Подъезд {e.number}: отсутствует ступень или площадка ({offset}).");
                if(!Physics.RaycastAll(At(.90f,2.4f),Vector3.up,1).Any(h=>ThisEntrance(h)&&Mathf.Abs(h.point.y-2.995f)<.05f))
                    throw new InvalidDataException($"Подъезд {e.number}: отсутствует навес над входом.");
                var foot=At(3.2f,.82f);
                var head=At(3.2f,1.91f);
                var towardDoor=At(1.0f,.82f)-foot;
                if(Physics.CapsuleCastAll(foot,head,.32f,towardDoor.normalized,towardDoor.magnitude).Any(IsHouse))
                    throw new InvalidDataException($"Подъезд {e.number}: подход к двери перекрыт.");
                Debug.Log($"SHAKHTEROV_68_ENTRANCE_PASS: №{e.number}, X={e.x:F2} D={e.d:F2}, дверь, ступени, навес, подход капсулой.");
            }
            // The courtyard left-side wheelchair ramps use solid sloped concrete,
            // low kerbs and supported upper / lower landings. Test the actual mesh
            // collider, cross-section and the complete route all the way to the door.
            var entryRamps = new (int number,float x,float d,float angle,Vector2 low,Vector2 high,Vector2 corner,Vector2 top,Vector2 lower,Vector2 exit,Vector2 planter,float run)[]
            {
                (7,-88.680000f,-5.573934f,-2.25339778f,new Vector2(-9.095000f,0.780000f),new Vector2(-3.895000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-9.645000f,0.780000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.285000f,1.990000f),5.200f),
                (6,-63.110000f,5.462779f,-3.10996395f,new Vector2(-8.375000f,0.780000f),new Vector2(-3.675000f,0.780000f),new Vector2(-3.175000f,0.780000f),new Vector2(-3.175000f,0.780000f),new Vector2(-8.850000f,0.780000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.175000f,1.990000f),4.700f),
                (5,-33.10783276f,6.83489950f,-3.03967666f,new Vector2(-9.095000f,1.280000f),new Vector2(-3.895000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-9.645000f,1.280000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.285000f,1.990000f),5.200f),
                (4,-4.490000f,7.681460f,-3.13124169f,new Vector2(-9.095000f,0.780000f),new Vector2(-3.895000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-9.645000f,0.780000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.285000f,1.990000f),5.200f),
                (3,22.390000f,7.959703f,-3.13124169f,new Vector2(-9.095000f,0.780000f),new Vector2(-3.895000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-9.645000f,0.780000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.285000f,1.990000f),5.200f),
                (2,54.250000f,8.289497f,-3.13124169f,new Vector2(-9.095000f,0.780000f),new Vector2(-3.895000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-9.645000f,0.780000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.285000f,1.990000f),5.200f),
                (1,83.150000f,-0.697345f,2.47432956f,new Vector2(-9.095000f,0.780000f),new Vector2(-3.895000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-3.285000f,0.780000f),new Vector2(-9.645000f,0.780000f),new Vector2(-1.995000f,0.780000f),new Vector2(-3.285000f,1.990000f),5.200f),
            };
            if(meshes.Count(m=>m.name.StartsWith("S68_EntranceRamp_"))!=entries.Length)
                throw new InvalidDataException("Нужно семь отдельных дворовых пандусов.");
            foreach(var r in entryRamps)
            {
                string rampName=$"S68_EntranceRamp_{r.number}",entryName=$"S68_Entrance_{r.number}";
                Vector3 At(Vector2 q,float y)=>model.TransformPoint(r.x+q.x*Mathf.Cos(r.angle)-q.y*Mathf.Sin(r.angle),y,
                    -(r.d+q.x*Mathf.Sin(r.angle)+q.y*Mathf.Cos(r.angle)));
                Vector2 v=(r.high-r.low).normalized,normal=new(-v.y,v.x);
                float Height(float t)=>Mathf.Lerp(.04f,.42f,t);
                bool Floor(Vector2 q,float y,bool terrace=false)=>Physics.RaycastAll(At(q,1.30f),Vector3.down,1.4f)
                    .Any(h=>IsHouse(h)&&h.normal.y>.90f&&Mathf.Abs(h.point.y-y)<.035f&&
                        (h.collider.name==rampName||(terrace&&h.collider.name==entryName)));
                foreach(float t in new[]{.04f,.15f,.25f,.40f,.50f,.60f,.75f,.85f,.96f})
                    foreach(float across in new[]{-.36f,0,.36f})
                        if(!Floor(Vector2.Lerp(r.low,r.high,t)+normal*across,Height(t)))
                            throw new InvalidDataException($"Пандус №{r.number}: отсутствует сплошной уклон, t={t}, поперечник={across}.");
                if(!Floor(r.lower,.04f)||!Floor(r.top,.42f))
                    throw new InvalidDataException($"Пандус №{r.number}: нет верхней/нижней площадки.");
                void ClearMove(Vector2 from,float floorFrom,Vector2 to,float floorTo)
                {
                    var foot=At(from,floorFrom+.40f);var head=At(from,floorFrom+1.49f);
                    var delta=At(to,floorTo+.40f)-foot;
                    var hit=Physics.CapsuleCastAll(foot,head,.32f,delta.normalized,delta.magnitude).Where(IsHouse).OrderBy(h=>h.distance).FirstOrDefault();
                    if(hit.collider)
                        throw new InvalidDataException($"Пандус №{r.number}: проход капсулой перекрыт: {from} -> {to}, {hit.collider.name}, {hit.point}.");
                }
                ClearMove(r.lower,.04f,r.low,.04f);
                ClearMove(r.low,.04f,r.high,.42f);
                // All ramps, including #5, follow the adjoining straight wall.
                var path=new[]{r.high,r.top};
                for(int k=1;k<path.Length;k++)
                {
                    for(int j=0;j<=8;j++)
                        if(!Floor(Vector2.Lerp(path[k-1],path[k],j/8f),.42f,true))
                            throw new InvalidDataException($"Пандус №{r.number}: разрыв угловой площадки.");
                    ClearMove(path[k-1],.42f,path[k],.42f);
                }
                // Turn across the level platform just clear of protruding service-door
                // handles; the left opening is genuinely traversable at this offset.
                Vector2 turn=new(r.top.x,1.02f),exit=new(r.exit.x,1.02f);
                for(int j=0;j<=8;j++)
                    if(!Floor(Vector2.Lerp(turn,exit,j/8f),.42f,true))
                        throw new InvalidDataException($"Пандус №{r.number}: разрыв верхней площадки и входа.");
                ClearMove(r.top,.42f,turn,.42f);
                ClearMove(turn,.42f,exit,.42f);
                ClearMove(exit,.42f,new Vector2(0,1.02f),.42f);
                bool Bed(Vector2 pt,float level)=>Physics.RaycastAll(At(pt,1),Vector3.down,1.1f)
                    .Any(h=>IsHouse(h)&&h.collider.name=="S68_EntrancePlanters"&&Mathf.Abs(h.point.y-level)<.035f);
                if(!Bed(r.planter,.35f)||!Bed(r.planter+new Vector2(.44f,0),.42f))
                    throw new InvalidDataException($"Клумба №{r.number}: бортик не вровень с площадкой или нет грунта.");
                Debug.Log($"SHAKHTEROV_68_ENTRY_RAMP_PASS: №{r.number}, уклон {38f/r.run:F1}%, 27 лучей, обе площадки, подъем и поворот к двери капсулой.");
            }
            // Gallery geometry is genuinely walkable: raised paving, roof clearance,
            // no wall, glass or columns occupying the route behind the outer pillars.
            var galleryRoutes = new (Vector2 from, Vector2 to)[]
            {
                (new(-75.0f, 26.49f), new(-65.0f, 27.20f)),
                (new(-9.0f, 27.75f), new(0.0f, 27.41f)),
                (new(53.0f, 27.50f), new(61.0f, 27.35f))
            };
            foreach (var route in galleryRoutes)
            {
                Vector3 At(Vector2 p, float y) => model.TransformPoint(p.x, y, -p.y);
                for (int i = 0; i <= 8; i++)
                {
                    var p = Vector2.Lerp(route.from, route.to, i / 8f);
                    if (!Physics.RaycastAll(At(p, 1.0f), Vector3.down, 1).Any(h => IsHouse(h) &&
                        h.collider.name == "S68_GalleryFloor" && Mathf.Abs(h.point.y - .42f) < .04f))
                        throw new InvalidDataException($"Нет пола под навесом: {p}.");
                    if (!Physics.RaycastAll(At(p, 2.45f), Vector3.up, 1.0f).Any(h => IsHouse(h) &&
                        h.collider.name == "S68_GalleryCanopy" && h.point.y > 3.0f))
                        throw new InvalidDataException($"Нет навеса либо недостаточная высота: {p}.");
                }
                var foot = At(route.from, .77f);
                var head = At(route.from, 1.86f);
                var v = At(route.to, .77f) - foot;
                if (Physics.CapsuleCastAll(foot, head, .32f, v.normalized, v.magnitude).Any(IsHouse))
                    throw new InvalidDataException($"Галерея перекрыта: {route.from} → {route.to}.");
                Debug.Log($"SHAKHTEROV_68_GALLERY_PASS: {route.from} → {route.to}, {v.magnitude:F2} м, проход капсулой.");
            }
            // The central shop gallery spans the residential recess with one
            // uninterrupted outside line. It must not follow the recessed windows.
            const float galleryA=-40.56678696f,galleryB=5.06991243f;
            float LineD(float x)=>Mathf.LerpUnclamped(29.44166567f,29.35872287f,(x-galleryA)/(galleryB-galleryA));
            Vector3 Central(float x,float d,float y)=>model.TransformPoint(x,y,-d);
            foreach(float x in new[]{-24f,-22f,-20f,-18f,-16f,-14f,-12f})
            {
                float d=LineD(x);var origin=Central(x,d+2,3.11f);
                var hit=Physics.RaycastAll(origin,(Central(x,d,3.11f)-origin).normalized,2.4f).Where(IsHouse)
                    .Where(h=>h.collider.name=="S68_GalleryFascia").OrderBy(h=>h.distance).FirstOrDefault();
                if(!hit.collider||Mathf.Abs(hit.distance-2)>.045f)
                    throw new InvalidDataException($"Галерея всё ещё имеет излом наружного фриза: x={x}, hit={hit.distance:F3}.");
                foreach(var (offset,level,name) in new (float,float,string)[]{(-.22f,.42f,"S68_GalleryFloor"),(.16f,.28f,"S68_GallerySteps"),(.55f,.14f,"S68_GallerySteps"),(.95f,.045f,"S68_GalleryLanding")})
                    if(!Physics.RaycastAll(Central(x,d+offset,1),Vector3.down,1.05f).Any(h=>IsHouse(h)&&h.collider.name==name&&Mathf.Abs(h.point.y-level)<.035f))
                        throw new InvalidDataException($"Разрыв выпрямленной площадки/ступеней у x={x}, d={offset}, y={level}.");
                if(!Physics.RaycastAll(Central(x,d-1,2.45f),Vector3.up,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryCanopy"&&Mathf.Abs(h.point.y-3.10f)<.035f))
                    throw new InvalidDataException($"Нет сплошного навеса над выпрямленной площадкой у x={x}.");
            }
            // Actual walk behind the aligned columns; the original inner shop front
            // remains recessed and has empty usable space beneath the widened roof.
            var centralFoot=Central(-28f,27.1f,.78f);var centralHead=Central(-28f,27.1f,1.87f);
            var move=Central(-4f,27.1f,.78f)-centralFoot;
            if(Physics.CapsuleCastAll(centralFoot,centralHead,.32f,move.normalized,move.magnitude).Any(IsHouse))
                throw new InvalidDataException("Выпрямленная галерея перекрыта на основном проходе.");
            foreach(float x in new[]{-20.0f,-17.5f,-15.0f})
            {
                if(!Physics.RaycastAll(Central(x,24.0f,1),Vector3.down,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryFloor"&&Mathf.Abs(h.point.y-.42f)<.04f))
                    throw new InvalidDataException("Глубина площадки у утопленной стены потеряна.");
                if(!Physics.RaycastAll(Central(x,24.0f,2.45f),Vector3.up,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryCanopy"))
                    throw new InvalidDataException("Отсутствует перекрытие внутренней части галереи.");
            }
            // The straight canopy is carried by ten actual aligned outer posts.
            foreach(float wallX in new[]{-36.4f,-32.0f,-28.5f,-23.25f,-18f,-14.25f,-10.5f,-6.75f,-3f,1.3f})
            {
                float t=(wallX+38.39094253f)/(3.36895068f+38.39094253f);
                float x=Mathf.LerpUnclamped(-40.21865185f,4.79775855f,t), d=Mathf.LerpUnclamped(28.79557212f,28.72889485f,t);
                var origin=Central(x,d+1,1.8f);
                if(!Physics.RaycastAll(origin,(Central(x,d,1.8f)-origin).normalized,1.5f).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryColumns"&&Mathf.Abs(h.distance-.62f)<.06f))
                    throw new InvalidDataException($"Колонна не в общей линии галереи: {x}, {d}.");
            }
            foreach(var (x,d) in new (float,float)[]{(-24.0243f,29.4326f),(-14.1844f,29.4146f),(-5.9844f,29.3996f)})
            {
                var origin=Central(x,d+1,3.49f);
                if(!Physics.RaycastAll(origin,(Central(x,d,3.49f)-origin).normalized,1.1f).Any(h=>IsHouse(h)&&h.collider.name=="S68_RetailSigns"&&Mathf.Abs(h.distance-.88f)<.05f))
                    throw new InvalidDataException($"Вывеска оторвана от выпрямленного наружного фриза: {x}, {d}.");
            }
            Debug.Log("SHAKHTEROV_68_CENTRAL_GALLERY_PASS: 7 aligned fascia probes, complete floor, 2 step levels, landing, solid canopy, 10 posts, 3 signs and traversable 24m corridor.");
            // Second recess at BirMa: straight outside edge from the exact V13
            // endpoint to the next bow, without altering the recessed building shell.
            float BirmaD(float x)=>Mathf.LerpUnclamped(29.35872287f,29.36848302f,(x-5.06991243f)/(32.01496154f-5.06991243f));
            foreach(float x in new[]{5.35f,6.6f,8f,10f,12f,14f,16f,18f,21f,24f,27f,30f})
            {
                float d=BirmaD(x);var origin=Central(x,d+2,3.11f);
                var hit=Physics.RaycastAll(origin,(Central(x,d,3.11f)-origin).normalized,2.4f).Where(IsHouse)
                    .Where(h=>h.collider.name=="S68_GalleryFascia").OrderBy(h=>h.distance).FirstOrDefault();
                if(!hit.collider||Mathf.Abs(hit.distance-2)>.045f)
                    throw new InvalidDataException($"Остался излом фриза у Бирмы: x={x}, hit={hit.distance:F3}.");
                foreach(var (offset,level,name) in new (float,float,string)[]{(-.22f,.42f,"S68_GalleryFloor"),(.16f,.28f,"S68_GallerySteps"),(.55f,.14f,"S68_GallerySteps"),(.95f,.045f,"S68_GalleryLanding")})
                    if(!Physics.RaycastAll(Central(x,d+offset,1),Vector3.down,1.05f).Any(h=>IsHouse(h)&&h.collider.name==name&&Mathf.Abs(h.point.y-level)<.035f))
                        throw new InvalidDataException($"Разрыв выпрямленной площадки/ступеней у Бирмы: x={x}, d={offset}, y={level}.");
                if(!Physics.RaycastAll(Central(x,d-1,2.45f),Vector3.up,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryCanopy"&&Mathf.Abs(h.point.y-3.10f)<.035f))
                    throw new InvalidDataException($"Нет сплошного навеса у Бирмы: x={x}.");
            }
            // Four probes straddle the join with the previously delivered V13
            // terrace; the two pieces must meet at every level, not leave a seam.
            foreach(float x in new[]{4.8f,5.0f,5.15f,5.4f})
                foreach(var (d,y,name) in new (float,float,string)[]{(29.12f,.42f,"S68_GalleryFloor"),(29.54f,.28f,"S68_GallerySteps"),(29.90f,.14f,"S68_GallerySteps"),(30.29f,.045f,"S68_GalleryLanding")})
                    if(!Physics.RaycastAll(Central(x,d,1),Vector3.down,1.05f).Any(h=>IsHouse(h)&&h.collider.name==name&&Mathf.Abs(h.point.y-y)<.035f))
                        throw new InvalidDataException($"Разрыв стыка двух торговых галерей: x={x}, d={d}.");
            var birmaFoot=Central(5.5f,27.1f,.78f);var birmaHead=Central(5.5f,27.1f,1.87f);
            var birmaMove=Central(30.0f,27.1f,.78f)-birmaFoot;
            if(Physics.CapsuleCastAll(birmaFoot,birmaHead,.32f,birmaMove.normalized,birmaMove.magnitude).Any(IsHouse))
                throw new InvalidDataException("Галерея у Бирмы перекрыта на основном проходе.");
            foreach(float x in new[]{8f,10f,12f,14f})
            {
                if(!Physics.RaycastAll(Central(x,24.5f,1),Vector3.down,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryFloor"&&Mathf.Abs(h.point.y-.42f)<.04f)||
                   !Physics.RaycastAll(Central(x,24.5f,2.45f),Vector3.up,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryCanopy"))
                    throw new InvalidDataException("Утрачено перекрытие или пол под глубокой выемкой Бирмы.");
                float wallD=Mathf.LerpUnclamped(22.13503546f,21.45080228f,(x-6.71462627f)/(15.19796536f-6.71462627f));
                var origin=Central(x,31.0f,8f);var target=Central(x,wallD,8f);
                var hit=Physics.RaycastAll(origin,(target-origin).normalized,31-wallD+.10f).Where(IsHouse)
                    .Where(h=>h.collider.name=="S68_Shell").OrderBy(h=>h.distance).FirstOrDefault();
                if(!hit.collider||Mathf.Abs(hit.distance-(31-wallD))>.035f)
                    throw new InvalidDataException($"Утопленная жилая стена Бирмы ошибочно перемещена: x={x}.");
            }
            foreach(float wallX in new[]{5.3f,9.8f,14.4f,19.1f,23.7f,28.2f})
            {
                float t=(wallX-3.36895068f)/(30.58631026f-3.36895068f);
                float x=Mathf.LerpUnclamped(4.79775855f,31.78637734f,t), d=Mathf.LerpUnclamped(28.72889485f,28.73006427f,t);
                var origin=Central(x,d+1,1.8f);
                if(!Physics.RaycastAll(origin,(Central(x,d,1.8f)-origin).normalized,1.5f).Any(h=>IsHouse(h)&&h.collider.name=="S68_GalleryColumns"&&Mathf.Abs(h.distance-.62f)<.06f))
                    throw new InvalidDataException($"Колонна не в новой общей линии Бирмы: {x}, {d}.");
            }
            foreach(var (x,d) in new (float,float)[]{(1.59718228f,29.38575476f),(13.27660469f,29.38244445f),(21.29513849f,29.38543300f)})
            {
                var origin=Central(x,d+1,3.49f);
                if(!Physics.RaycastAll(origin,(Central(x,d,3.49f)-origin).normalized,1.1f).Any(h=>IsHouse(h)&&h.collider.name=="S68_RetailSigns"&&Mathf.Abs(h.distance-.88f)<.05f))
                    throw new InvalidDataException($"Вывеска оторвана от выпрямленного фриза Бирмы: {x}, {d}.");
            }
            Debug.Log("SHAKHTEROV_68_BIRMA_GALLERY_PASS: 12 fascia probes, four levels, seamless join to V13, six posts, three signs, original recessed shell and 24.5m corridor.");
            // Northern end: five real enclosed glass/door bays and a short capped
            // terrace. The tip must not project past the uncontinued OSM edge.
            Vector2 northA = new(-108.62335f, -5.92732f), northB = new(-91.51287f, 17.53522f);
            var northT = (northB - northA).normalized;
            var northN = new Vector2(-northT.y, northT.x);
            Vector3 NorthAt(float t, float depth, float y)
            {
                var point = Vector2.LerpUnclamped(northA, northB, t) + northN * depth;
                return model.TransformPoint(point.x, y, -point.y);
            }
            foreach (float t in new[] {.086f, .24f, .40f, .56f, .733f})
            {
                var origin = NorthAt(t, 3.2f, 1.35f);
                var direction = (NorthAt(t, 0, 1.35f) - origin).normalized;
                var hit = Physics.RaycastAll(origin, direction, 3.25f).Where(IsHouse)
                    .OrderBy(h => h.distance).FirstOrDefault();
                if (!hit.collider || hit.collider.name != "S68_ShopFronts" || hit.distance < 2.4f || hit.distance > 3.05f)
                    throw new InvalidDataException($"Северная витрина не закрыта остеклением: {t:F3}, {hit.collider?.name}, {hit.distance:F2}.");
                if (!Physics.RaycastAll(NorthAt(t, 1.05f, 1), Vector3.down, 1).Any(h => IsHouse(h) &&
                    h.collider.name == "S68_GalleryFloor" && Mathf.Abs(h.point.y - .42f) < .04f))
                    throw new InvalidDataException($"Нет площадки перед северной витриной: {t:F3}.");
            }
            foreach (float t in new[] { -.02f, -.06f, -.10f })
                foreach (float depth in new[] {.8f, 1.5f, 2.3f})
                    if (Physics.RaycastAll(NorthAt(t, depth, 5), Vector3.down, 5).Any(h => IsHouse(h) &&
                        h.collider.name.StartsWith("S68_Gallery")))
                        throw new InvalidDataException($"Острый торец навеса или пола выступает за фасад: {t}, {depth}.");
            foreach (float t in new[] {.86f, .92f, .98f})
                if (!Physics.RaycastAll(NorthAt(t, 1.0f, 1), Vector3.down, 1).Any(h => IsHouse(h) &&
                    h.collider.name == "S68_GalleryFloor" && Mathf.Abs(h.point.y - .42f) < .04f))
                    throw new InvalidDataException($"Щель пола на стыке северного торца с галереей: {t}.");
            Debug.Log("SHAKHTEROV_68_NORTH_FRONT_PASS: 5 glazed bays, 5 supporting terrace probes, 9 cap clearance probes and 3 corner junction probes.");
            // Residential glazing starts above the storefront, with three broad ray probes.
            foreach(float t in new[]{.44f,.50f,.56f})
            {
                var origin=NorthAt(t,1.0f,6.40f);
                var hit=Physics.RaycastAll(origin,(NorthAt(t,0,6.40f)-origin).normalized,1.05f).Where(IsHouse)
                    .OrderBy(h=>h.distance).FirstOrDefault();
                if(!hit.collider||hit.collider.name!="S68_EndWalls"||hit.distance>.84f)
                    throw new InvalidDataException($"Нет нового северного остеклённого пояса: {t}, {hit.collider?.name}, {hit.distance:F2}.");
            }
            Debug.Log("SHAKHTEROV_68_NORTH_UPPER_PASS: three broad residential glazing probes above the untouched shop frontage.");
            // Corrected south end: the shop finishes in a gray side cap and the
            // large gable is solid, not another red retail canopy and window wall.
            foreach (var name in new[]{ "S68_BegemagEndCap","S68_SouthUtilityCage","S68_SouthServiceHatch","S68_SouthServicePaving"})
                if (!meshes.Any(m => m.name==name))throw new InvalidDataException($"Нет детали южного торца: {name}.");
            Vector2 southA=new(105.95586f,-.70825f),southB=new(98.25961f,-12.60083f);
            var southT=(southB-southA).normalized;var southN=new Vector2(-southT.y,southT.x);
            Vector3 SouthAt(float t,float v,float y)
            {
                var point=Vector2.Lerp(southA,southB,t)+southN*v;return model.TransformPoint(point.x,y,-point.y);
            }
            foreach(float t in new[]{.22f,.50f,.78f})
            {
                foreach(float y in new[]{5.1f,10.3f,20.0f})
                {
                    var begin=SouthAt(t,2,y);
                    var hit=Physics.RaycastAll(begin,(SouthAt(t,0,y)-begin).normalized,2.4f).Where(IsHouse)
                        .OrderBy(h=>h.distance).FirstOrDefault();
                    if(!hit.collider||(hit.collider.name!="S68_Shell"&&hit.collider.name!="S68_FacadeBands"))
                        throw new InvalidDataException($"Южный глухой торец должен быть сплошной стеной: {t}, {y}, {hit.collider?.name}.");
                }
                if(Physics.RaycastAll(SouthAt(t,3.8f,5.1f),Vector3.down,5.1f).Any(h=>IsHouse(h)&&
                    (h.collider.name.StartsWith("S68_Gallery")||h.collider.name=="S68_ShopFronts")))
                    throw new InvalidDataException($"Галерея всё ещё загибается за глухой южный торец, {t}.");
            }
            var cageStart=SouthAt(.43f,1.8f,3.16f);
            if(!Physics.RaycastAll(cageStart,(SouthAt(.43f,0,3.16f)-cageStart).normalized,2).Any(h=>IsHouse(h)&&h.collider.name=="S68_SouthUtilityCage"))
                throw new InvalidDataException("Нет наружной решётчатой клетки на южном торце.");
            if(!Physics.RaycastAll(SouthAt(.69f,.46f,1),Vector3.down,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_SouthServiceHatch"))
                throw new InvalidDataException("Нет низкого технического люка на южном торце.");
            foreach(float t in new[]{.14f,.88f})
                if(!Physics.RaycastAll(SouthAt(t,.53f,1),Vector3.down,1).Any(h=>IsHouse(h)&&h.collider.name=="S68_SouthServicePaving"))
                    throw new InvalidDataException("Нет узкой сервисной дорожки у торца.");
            Debug.Log("SHAKHTEROV_68_SOUTH_END_PASS: 9 blank-wall rays, no red wraparound gallery, utility cage, hatch and narrow paving.");
            // Real terraced entrance: all three risers support the player and connect to paving.
            Vector3 StairPoint(float offset, float y) =>
                model.TransformPoint(56f + .0175414f * offset, y, -(25.60088f + .99984614f * offset));
            foreach (var (offset, elevation) in new (float,float)[] { (3.62f,.42f),(4.12f,.28f),(4.52f,.14f),(4.93f,.045f) })
            {
                if (!Physics.RaycastAll(StairPoint(offset, 1), Vector3.down, 1).Any(h => IsHouse(h) &&
                    h.collider.name.StartsWith("S68_Gallery") && Mathf.Abs(h.point.y - elevation) < .035f))
                    throw new InvalidDataException($"Разрыв покрытия ступеней: {offset}, {elevation}.");
            }

            // Supported modern-shop ramp: exact local plane of the southern frontage.
            const float ox=95.99529706f, od=10.25441983f, cos=.6672078512f, sin=-.7448715885f;
            Vector3 Ramp(float u,float d,float y) =>
                model.TransformPoint(ox + u*cos - d*sin, y, -(od + u*sin + d*cos));
            // One storefront plane across the three former kinked facades:
            // all frontal fascia hits must share its true outward distance.
            for(int i=0;i<10;i++)
            {
                float u=Mathf.Lerp(-5.65f,12.85f,i/9f);
                var from=Ramp(u,5.25f,3.49f);
                var hit=Physics.RaycastAll(from,(Ramp(u,3.0f,3.49f)-from).normalized,2.25f)
                    .Where(h=>IsHouse(h)&&h.collider.name=="S68_GalleryFascia").OrderBy(h=>h.distance).FirstOrDefault();
                if(!hit.collider||Mathf.Abs(hit.distance-(5.25f-3.96409722f))>.035f)
                    throw new InvalidDataException($"Фасад Бегемага не лежит на одной прямой, {u}, {hit.distance}.");
            }
            // The new gray return is one opaque wall on the gable axis, not
            // a second shop face or wraparound red fascia. Preserve the cage.
            foreach(float depth in new[]{.9f,1.9f,2.9f})
                foreach(float y in new[]{.9f,2.0f,3.30f})
                {
                    float t=-depth/Vector2.Distance(southA,southB);
                    var from=SouthAt(t,1.2f,y);
                    var hit=Physics.RaycastAll(from,(SouthAt(t,0,y)-from).normalized,1.4f)
                        .Where(IsHouse).OrderBy(h=>h.distance).FirstOrDefault();
                    if(!hit.collider||hit.collider.name!="S68_BegemagEndCap")
                        throw new InvalidDataException($"Боковая стена Бегемага должна быть глухой: {depth},{y}, {hit.collider?.name}.");
                }
            Debug.Log("SHAKHTEROV_68_BEGEMAG_LINE_PASS: 10 aligned fascia + 9 opaque end-wall rays.");
            float Elevation(float u) => Mathf.Lerp(.42f,.045f,Mathf.InverseLerp(-2.7f,2.7f,u));
            for (int i=0;i<9;i++)
            {
                float u = Mathf.Lerp(-2.6f,2.6f,i/8f);
                if (!Physics.RaycastAll(Ramp(u,6.22f,1), Vector3.down, 1).Any(h => IsHouse(h) &&
                    h.collider.name=="S68_RetailRamp" && Mathf.Abs(h.point.y-Elevation(u))<.035f))
                    throw new InvalidDataException($"Пандус не образует непрерывный уклон: {u}.");
            }
            var lowFoot=Ramp(2.55f,6.22f,Elevation(2.55f)+.39f);
            var lowHead=Ramp(2.55f,6.22f,Elevation(2.55f)+1.48f);
            var highFoot=Ramp(-2.55f,6.22f,Elevation(-2.55f)+.39f);
            var slope=highFoot-lowFoot;
            if(Physics.CapsuleCastAll(lowFoot,lowHead,.32f,slope.normalized,slope.magnitude).Any(IsHouse))
                throw new InvalidDataException("Пандус перекрыт коллизией.");
            foreach(var (u,level) in new (float,float)[]{(-3.0f,.42f),(3.0f,.045f)})
                if(!Physics.RaycastAll(Ramp(u,6.20f,1),Vector3.down,1).Any(h=>IsHouse(h)&&
                    h.collider.name=="S68_RetailRamp"&&Mathf.Abs(h.point.y-level)<.035f))
                    throw new InvalidDataException("Площадка пандуса не соединена с уровнем.");
            for(int i=0;i<6;i++)
            {
                float offset=Mathf.Lerp(6.20f,4.45f,i/5f);
                if(!Physics.RaycastAll(Ramp(-3.35f,offset,1),Vector3.down,1).Any(h=>IsHouse(h)&&
                    (h.collider.name=="S68_RetailRamp"||h.collider.name=="S68_GalleryFloor")&&
                    Mathf.Abs(h.point.y-.42f)<.035f))
                    throw new InvalidDataException("Разрыв верхней площадки и террасы.");
            }
            var landingFoot=Ramp(-3.35f,6.20f,.81f);
            var landingHead=Ramp(-3.35f,6.20f,1.9f);
            var landingMove=Ramp(-3.35f,4.45f,.81f)-landingFoot;
            if(Physics.CapsuleCastAll(landingFoot,landingHead,.32f,landingMove.normalized,landingMove.magnitude).Any(IsHouse))
                throw new InvalidDataException("Выход с пандуса на площадку перекрыт.");
            Debug.Log("SHAKHTEROV_68_ACCESS_PASS: четыре уровня лестницы, 9 точек уклона, две площадки, подъем и выход на террасу капсулой.");
            // The rounded tower glazing used to be open from underneath. Verify
            // the entire curved footprint, not just a single point on a metal rail.
            var bows = new (float x,float d,float angle,float width,float depth,float bottom)[]
            {
                (-70.064069f,25.003359f,0.07087226f,9.300f,1.550f,3.630f),
                (-31.819667f,25.290354f,-0.01722882f,9.300f,1.550f,3.630f),
                (-3.966157f,25.709688f,-0.03916007f,9.300f,1.550f,3.630f),
                (24.185460f,25.423082f,-0.00698580f,9.300f,1.550f,3.630f),
                (58.469260f,25.557557f,-0.01754231f,9.300f,1.550f,3.630f),
            };
            var loggias = new (float x,float d,float angle,float centre,float width,float depth,float bottom,int floors)[]
            {
                (-88.680000f,-5.573934f,-2.25339778f,-3.510500f,1.799000f,0.900000f,3.804000f,9),
                (-88.680000f,-5.573934f,-2.25339778f,3.510500f,1.799000f,0.900000f,3.804000f,9),
                (-63.110000f,5.462779f,-3.10996395f,-3.510500f,1.799000f,0.900000f,3.804000f,11),
                (-63.110000f,5.462779f,-3.10996395f,3.510500f,1.799000f,0.900000f,3.804000f,11),
                (-33.10783276f,6.83489950f,-3.03967666f,-3.510500f,1.799000f,0.900000f,3.804000f,11),
                (-33.10783276f,6.83489950f,-3.03967666f,3.510500f,1.799000f,0.900000f,3.804000f,11),
                (-4.490000f,7.681460f,-3.13124169f,-3.510500f,1.799000f,0.900000f,3.804000f,11),
                (-4.490000f,7.681460f,-3.13124169f,3.510500f,1.799000f,0.900000f,3.804000f,11),
                (22.390000f,7.959703f,-3.13124169f,-3.510500f,1.799000f,0.900000f,3.804000f,11),
                (22.390000f,7.959703f,-3.13124169f,3.510500f,1.799000f,0.900000f,3.804000f,11),
                (54.250000f,8.289497f,-3.13124169f,-3.510500f,1.799000f,0.900000f,3.804000f,11),
                (54.250000f,8.289497f,-3.13124169f,3.510500f,1.799000f,0.900000f,3.804000f,11),
                (83.150000f,-0.697345f,2.47432956f,-3.510500f,1.799000f,0.900000f,3.804000f,9),
                (83.150000f,-0.697345f,2.47432956f,3.510500f,1.799000f,0.900000f,3.804000f,9),
            };
            var stairwells = new (float x,float d,float angle,float width,float depth,float bottom)[]
            {
                (-88.680000f,-5.573934f,-2.25339778f,5.162000f,1.420000f,3.582000f),
                (-63.110000f,5.462779f,-3.10996395f,5.162000f,1.420000f,3.582000f),
                (-33.10783276f,6.83489950f,-3.03967666f,5.162000f,1.420000f,3.582000f),
                (-4.490000f,7.681460f,-3.13124169f,5.162000f,1.420000f,3.582000f),
                (22.390000f,7.959703f,-3.13124169f,5.162000f,1.420000f,3.582000f),
                (54.250000f,8.289497f,-3.13124169f,5.162000f,1.420000f,3.582000f),
                (83.150000f,-0.697345f,2.47432956f,5.162000f,1.420000f,3.582000f),
            };
            if(meshes.Count(m=>m.name.StartsWith("S68_Stairwell_"))!=entries.Length)
                throw new InvalidDataException("Семь белых лестничных полос должны находиться над семью входами.");
            int undersideRays=0;
            void CheckSoffit(string name,float x,float d,float angle,float u,float v,float y)
            {
                var origin=model.TransformPoint(x+u*Mathf.Cos(angle)-v*Mathf.Sin(angle),y-.20f,
                    -(d+u*Mathf.Sin(angle)+v*Mathf.Cos(angle)));
                if(!Physics.RaycastAll(origin,Vector3.up,.40f).Any(h=>IsHouse(h)&&h.collider.name==name&&
                    h.normal.y<-.9f&&Mathf.Abs(h.point.y-y)<.035f))
                    throw new InvalidDataException($"Открыта нижняя часть {name} у X={x}, u={u}, v={v}, высота {y}.");
                undersideRays++;
            }
            foreach(var bow in bows)
            {
                float central=bow.width*.54f,side=(bow.width-central)*.5f;
                var spans=new (float center,float width,int segments,float bump)[]
                {
                    (-bow.width*.5f+side*.5f,side,2,bow.depth*.75f),
                    (0,central,5,bow.depth),
                    (bow.width*.5f-side*.5f,side,2,bow.depth*.75f)
                };
                foreach(var span in spans)
                    for(int i=0;i<span.segments;i++)
                    {
                        float u=span.center+((i+.5f)/span.segments-.5f)*span.width;
                        float A(float t)=>.28f+span.bump*Mathf.Pow(Mathf.Max(0,Mathf.Sin(Mathf.PI*t)),.68f);
                        float depth=(A((float)i/span.segments)+A((float)(i+1)/span.segments))*.5f;
                        foreach(float t in new[]{.16f,.48f,.87f})
                            CheckSoffit("S68_BowSoffits",bow.x,bow.d,bow.angle,u,depth*t,bow.bottom);
                        Vector3 Pane(float v,float y)=>model.TransformPoint(bow.x+u*Mathf.Cos(bow.angle)-v*Mathf.Sin(bow.angle),y,
                            -(bow.d+u*Mathf.Sin(bow.angle)+v*Mathf.Cos(bow.angle)));
                        var eye=Pane(depth+.40f,5.25f);
                        if(!Physics.RaycastAll(eye,(Pane(0,5.25f)-eye).normalized,depth+.45f).Any(h=>IsHouse(h)&&h.collider.name=="S68_BowTowers"))
                            throw new InvalidDataException($"Нет нижнего остекления эркера X={bow.x}, u={u}.");
                    }
            }
            Debug.Log("SHAKHTEROV_68_BOW_BOTTOM_PASS: 45 lower pane probes and five sealed soffits at 3.63m.");
            foreach(var g in loggias)
                for(int i=0;i<g.floors;i++)
                    foreach(float u in new[]{-g.width*.43f,0,g.width*.43f})
                        foreach(float t in new[]{.12f,.50f,.90f})
                            CheckSoffit("S68_LoggiaSoffits",g.x,g.d,g.angle,g.centre+u,g.depth*t,g.bottom+i*2.82f);
            for(int j=0;j<stairwells.Length;j++)
            {
                var g=stairwells[j];var e=entries[j];
                if(Mathf.Abs(g.x-e.x)>.015f||Mathf.Abs(g.d-e.d)>.015f)
                    throw new InvalidDataException($"Лестничная полоса №{e.number} не над соответствующим входом.");
                if(!meshes.Any(m=>m.name==$"S68_Stairwell_{e.number}"))
                    throw new InvalidDataException($"Отсутствует лестничная полоса №{e.number}.");
                foreach(float u in new[]{-g.width*.43f,0,g.width*.43f})
                    foreach(float t in new[]{.12f,.5f,.9f})
                        CheckSoffit("S68_StairBaySoffits",g.x,g.d,g.angle,u,g.depth*t,g.bottom);
                Vector3 Opening(float offset,float y)=>model.TransformPoint(g.x-offset*Mathf.Sin(g.angle),y,-(g.d+offset*Mathf.Cos(g.angle)));
                var toward=(Opening(0,5.25f)-Opening(1,5.25f)).normalized;
                if(!Physics.RaycastAll(Opening(2,5.25f),toward,2.1f).Any(h=>IsHouse(h)&&h.collider.name==$"S68_Stairwell_{e.number}"))
                    throw new InvalidDataException($"Нет объемной лестничной полосы над подъездом №{e.number}.");
                // The exact requested bilateral step profile is verified against the
                // actual visible colliders, not the generator's nominal parameters.
                Vector3 At(float u,float v,float y)=>model.TransformPoint(g.x+u*Mathf.Cos(g.angle)-v*Mathf.Sin(g.angle),y,
                    -(g.d+u*Mathf.Sin(g.angle)+v*Mathf.Cos(g.angle)));
                float VisibleDepth(float u)
                {
                    var origin=At(u,2.8f,5.25f);
                    var first=Physics.RaycastAll(origin,toward,3.8f).Where(IsHouse).OrderBy(h=>h.distance).FirstOrDefault();
                    if(!first.collider)throw new InvalidDataException($"Пустое ребро профиля №{e.number}, u={u}.");
                    return 2.8f-first.distance;
                }
                float centre=VisibleDepth(0);
                var left=loggias.Single(l=>Mathf.Abs(l.x-g.x)<.01f&&l.centre<0);
                var right=loggias.Single(l=>Mathf.Abs(l.x-g.x)<.01f&&l.centre>0);
                float leftDepth=VisibleDepth(left.centre),rightDepth=VisibleDepth(right.centre);
                float outerU=5.18f;
                float outerLeft=VisibleDepth(-outerU),outerRight=VisibleDepth(outerU);
                if(centre<1.30f||centre-leftDepth<.27f||centre-rightDepth<.27f||
                    leftDepth-outerLeft<.30f||rightDepth-outerRight<.30f||Mathf.Max(outerLeft,outerRight)>.40f)
                    throw new InvalidDataException($"Нет двустороннего ступенчатого профиля №{e.number}: {outerLeft:F2}/{leftDepth:F2}/{centre:F2}/{rightDepth:F2}/{outerRight:F2} м.");
                // Closed roof surfaces and pale raised perimeter of the local step.
                float hRoof=e.number==1||e.number==7?29.19f:34.83f;
                foreach(var (u,v,level) in new (float,float,float)[]{(0,g.depth*.55f,hRoof+.62f),
                            (left.centre,left.depth*.55f,hRoof+.62f),(right.centre,right.depth*.55f,hRoof+.62f),
                            (0,g.depth+.005f,hRoof+.69f)})
                    if(!Physics.RaycastAll(At(u,v,42),Vector3.down,23).Any(h=>IsHouse(h)&&
                        h.collider.name==$"S68_Stairwell_{e.number}"&&h.normal.y>.90f&&Mathf.Abs(h.point.y-level)<.04f))
                        throw new InvalidDataException($"Открыта ступенчатая крыша или нет светлой кромки №{e.number}.");
                Debug.Log($"SHAKHTEROV_68_PROFILE_PASS: №{e.number}, отступы слева направо {outerLeft:F2} / {leftDepth:F2} / {centre:F2} / {rightDepth:F2} / {outerRight:F2} м.");
            }
            // #5 now shares the normal 8.90 m stepped specification. Probe
            // the entire centre horizontal band, beyond the old 2.24m core.
            var fifth=stairwells[2];
            foreach(float u in new[]{-2.20f,-1.75f,0f,1.75f,2.20f})
            {
                Vector3 At5(float v)=>model.TransformPoint(fifth.x+u*Mathf.Cos(fifth.angle)-v*Mathf.Sin(fifth.angle),
                    5.25f,-(fifth.d+u*Mathf.Sin(fifth.angle)+v*Mathf.Cos(fifth.angle)));
                var start=At5(2.9f);var hit=Physics.RaycastAll(start,(At5(0)-start).normalized,3).Where(IsHouse)
                    .OrderBy(h=>h.distance).FirstOrDefault();
                if(!hit.collider||hit.collider.name!="S68_Stairwell_5"||2.9f-hit.distance<1.30f)
                    throw new InvalidDataException($"Подъезд №5 не совпадает с полной шириной лестничной полосы: {u}.");
            }
            Debug.Log("SHAKHTEROV_68_ENTRY5_WIDE_PASS: full-width horizontal stairwell 5.162m, 5 front probes, identical flanking loggias and straight access.");
            Debug.Log($"SHAKHTEROV_68_SOFFIT_PASS: {bows.Length} эркеров со сплошной нижней плитой, {loggias.Sum(g=>g.floors)} лоджий, {stairwells.Length} лестничных полос, {undersideRays} лучей снизу и нормали вниз.");
            // The satellite shows seven square shaft caps, 4–5 m each. Preserve the
            // historic roof elevations and the existing 21 small ventilation stacks.
            var roofCentres = new (float x,float d,float h)[]
            {
                (-94.3117f,.3361f,30.145f),(-66.35f,15.1146f,35.785f),
                (-37.85f,15.4768f,35.785f),(-8.2f,16.577f,35.785f),
                (21.1f,16.5205f,35.785f),(51.35f,16.7967f,35.785f),
                (86.5279f,5.9653f,30.145f)
            };
            var caps=meshes.Single(m=>m.name=="S68_RoofShafts");
            if(!caps.sharedMaterials.Any(m=>m.name=="S68_Roof")||!caps.sharedMaterials.Any(m=>m.name=="S68_LightWall"))
                throw new InvalidDataException("Нет темного покрытия и светлой кромки кровельных надстроек.");
            foreach(var roof in roofCentres)
            {
                Vector3 At(float dx,float dd)=>model.TransformPoint(roof.x+dx,45,-(roof.d+dd));
                bool Cap(RaycastHit hit)=>IsHouse(hit)&&hit.collider.name=="S68_RoofShafts";
                foreach(float dx in new[]{-2.20f,0,2.20f})
                    foreach(float dd in new[]{-2.20f,0,2.20f})
                        if(!Physics.RaycastAll(At(dx,dd),Vector3.down,24).Any(h=>Cap(h)&&Mathf.Abs(h.point.y-roof.h)<.035f))
                            throw new InvalidDataException($"Неполная квадратная кровля у {roof.x} ({dx},{dd}).");
                foreach(var (dx,dd) in new (float,float)[]{(-2.40f,0),(2.40f,0),(0,-2.40f),(0,2.40f)})
                    if(Physics.RaycastAll(At(dx,dd),Vector3.down,24).Any(Cap))
                        throw new InvalidDataException($"Кровельная надстройка шире 4.62 м: {roof.x}.");
            }
            Debug.Log("SHAKHTEROV_68_ROOF_PASS: 7 надстроек, 4.62×4.62 м, темный верх, светлая кромка, прежние отметки высот.");
            var city = Object.FindFirstObjectByType<CityWorld>();
            var front = model.TransformPoint(0, 0, -25);
            float DistanceToRoad(params string[] ids)
            {
                float best = float.PositiveInfinity;
                foreach (var chunk in city.LoadedChunks)
                    foreach (var road in chunk.Roads.Where(r => ids.Contains(r.Id)))
                        for (int i = 1; i < road.Points.Length; i++)
                        {
                            var a = chunk.transform.position + road.Points[i - 1];
                            var b = chunk.transform.position + road.Points[i];
                            var v = b - a;
                            float t = Mathf.Clamp01(Vector3.Dot(front - a, v) / Mathf.Max(.001f, v.sqrMagnitude));
                            best = Mathf.Min(best, Vector3.Distance(front, a + t * v));
                        }
                return best;
            }
            float approach = DistanceToRoad("190430601216");
            float avenue = DistanceToRoad("101240769536", "258312743936");
            if (Mathf.Abs(approach - 22.61f) > .2f || Mathf.Abs(avenue - 57.31f) > .2f)
                throw new InvalidDataException($"Проверьте привязку к дороге ({approach:F2} / {avenue:F2}).");
            Debug.Log($"SHAKHTEROV_68_PASS: {house.Rings[0].Length} вершин контура (35 исходных, 1 визуально выпрямлена), {meshes.Length} мешей, {materials.Length} материалов, " +
                      $"два открытых проезда, высота {bounds.max.y:F2} м, привязка к подъездной дороге {approach:F2} м/проспекту {avenue:F2} м.");
        }
    }
}
