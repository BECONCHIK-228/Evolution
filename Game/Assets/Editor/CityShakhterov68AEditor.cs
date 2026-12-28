using System;
using System.IO;
using System.Linq;
using Panos.City;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    public static class CityShakhterov68AEditor
    {
        const string Id="89918213120";
        static readonly Vector3 Centre=new(1133.8210449f,0,1977.2491455f);
        static readonly Vector2Int Cell=new(1,1);
        static CityChunk.House Load()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Выйдите из Play Mode.");
            var city=Object.FindFirstObjectByType<CityWorld>();
            if(!city)
            {
                if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city=Object.FindFirstObjectByType<CityWorld>();
            }
            city.ShowArea(Centre,1);city.Rebuild(Cell);
            var house=city.LoadedChunk(Cell).Houses.Single(h=>h.Id==Id);
            if(!house.Model||Vector3.Distance(house.Model.position,Centre)>.05f||Mathf.Abs(Mathf.DeltaAngle(house.Model.eulerAngles.y,0))>.05f)
                throw new InvalidDataException("Неверная привязка модели Шахтёров, 68А.");
            return house;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 68А — жилой комплекс")]
        public static void Focus()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)return;
            var house=Load();if(house?.Model&&SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(house.Model.TransformPoint(0,14,0),Quaternion.Euler(22,55,0),92);
        }
        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров, 68А")]
        public static void Verify()
        {
            if(Application.isBatchMode)CityProject.Verify();
            var house=Load();if(house==null)return;var model=house.Model;Physics.SyncTransforms();
            var meshes=model.GetComponentsInChildren<MeshRenderer>();var mats=meshes.SelectMany(m=>m.sharedMaterials).Distinct().ToArray();
            if(meshes.Length<20||mats.Any(m=>!m||!m.shader.name.StartsWith("Universal Render Pipeline/"))||mats.Count(m=>m.mainTexture)<4)
                throw new InvalidDataException("Неполная геометрия или URP материалы 68А.");
            var shell=model.GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="S68A_Shell");
            using(var data=MeshUtility.AcquireReadOnlyMeshData(shell.sharedMesh))
            using(var pts=new NativeArray<Vector3>(data[0].vertexCount,Allocator.Temp))
            {
                data[0].GetVertices(pts);var verts=pts.ToArray().Select(p=>shell.transform.TransformPoint(p)).ToArray();
                if(house.Rings[0].Length!=9)throw new InvalidDataException("Изменился исходный OSM контур 68А.");
                foreach(var c in house.Rings[0])
                {
                    var p=Centre+new Vector3(c.x,0,c.y);
                    if(!verts.Any(v=>Mathf.Abs(v.x-p.x)<.035f&&Mathf.Abs(v.z-p.z)<.035f))throw new InvalidDataException($"Не совпала вершина 68А {p}.");
                }
            }
            var bounds=meshes[0].bounds;foreach(var m in meshes)bounds.Encapsulate(m.bounds);
            if(bounds.min.y<-.09f||bounds.min.y>.05f||bounds.max.y<30.7f||bounds.max.y>31.3f)throw new InvalidDataException($"Неверная высота/основание 68А: {bounds}.");
            bool IsHouse(RaycastHit h)=>h.collider&&h.collider.transform.IsChildOf(model);
            Vector3 At(float x,float d,float a,Vector2 q,float y)=>model.TransformPoint(x+q.x*Mathf.Cos(a)-q.y*Mathf.Sin(a),y,-(d+q.x*Mathf.Sin(a)+q.y*Mathf.Cos(a)));
            void Clear(Vector3 foot,Vector3 head,Vector3 dest,string label)
            {
                Vector3 v=dest-foot;if(v.sqrMagnitude<.000001f)return;
                var hit=Physics.CapsuleCastAll(foot,head,.32f,v.normalized,v.magnitude).Where(IsHouse).OrderBy(h=>h.distance).FirstOrDefault();
                if(hit.collider)throw new InvalidDataException($"{label}: перекрыт коллайдером {hit.collider.name}, {hit.point}.");
            }
            var entries = new (int number,int edge,float x,float d,float angle,Vector2 low,Vector2 high,Vector2 corner,Vector2 top,Vector2 lower,Vector2 exit,Vector2 planter,float run,bool bend)[]
            {
                (1,4,0.7278661f,-35.3909429f,1.2542314f,new Vector2(-8.3200000f,2.0400000f),new Vector2(-3.1200000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-8.8700000f,2.0400000f),new Vector2(-1.2200000f,2.0400000f),new Vector2(-2.5100000f,3.2500000f),5.2000000f,false),
                (2,4,14.3462897f,6.1816902f,1.2542314f,new Vector2(-8.3200000f,2.0400000f),new Vector2(-3.1200000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-8.8700000f,2.0400000f),new Vector2(-1.2200000f,2.0400000f),new Vector2(-2.5100000f,3.2500000f),5.2000000f,false),
                (3,5,18.9139840f,31.3716465f,1.9159299f,new Vector2(-8.7045539f,4.9275295f),new Vector2(-4.9964904f,2.0395778f),new Vector2(-4.9970324f,2.0400000f),new Vector2(-2.5200000f,2.0400000f),new Vector2(-9.0793050f,5.2193969f),new Vector2(-1.2200000f,2.0400000f),new Vector2(-2.5200000f,3.2500000f),4.7000000f,true),
                (4,7,-2.5112926f,37.2976755f,2.8211995f,new Vector2(-8.3200000f,2.0400000f),new Vector2(-3.1200000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-8.8700000f,2.0400000f),new Vector2(-1.2200000f,2.0400000f),new Vector2(-2.5100000f,3.2500000f),5.2000000f,false),
                (5,7,-26.1029946f,45.1260106f,2.8211995f,new Vector2(-8.3200000f,2.0400000f),new Vector2(-3.1200000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-2.5100000f,2.0400000f),new Vector2(-8.8700000f,2.0400000f),new Vector2(-1.2200000f,2.0400000f),new Vector2(-2.5100000f,3.2500000f),5.2000000f,false),
            };
            if(meshes.Count(m=>m.name.StartsWith("S68A_Entrance_"))!=5||meshes.Count(m=>m.name.StartsWith("S68A_EntranceRamp_"))!=5||meshes.Count(m=>m.name.StartsWith("S68A_Stairwell_"))!=5)
                throw new InvalidDataException("Ожидаются ровно пять дворовых подъездов с пандусами и лестничными полосами.");
            foreach(var e in entries)
            {
                if(e.edge<4||e.edge>7)throw new InvalidDataException("Жилой подъезд на наружном фасаде.");
                string ent=$"S68A_Entrance_{e.number}",ramp=$"S68A_EntranceRamp_{e.number}";
                Vector3 P(Vector2 q,float y)=>At(e.x,e.d,e.angle,q,y);
                Vector3 doorDir=(P(new(0,0),1.5f)-P(new(0,1),1.5f)).normalized;
                var door=Physics.RaycastAll(P(new(0,4.4f),1.5f),doorDir,4.4f).Where(IsHouse).OrderBy(h=>h.distance).FirstOrDefault();
                if(!door.collider||door.collider.name!=ent||door.distance<2.8f||door.distance>3.18f)throw new InvalidDataException($"Нет дворового входа №{e.number}, {door.distance}.");
                bool Floor(Vector2 q,float y,bool terrace=false)=>Physics.RaycastAll(P(q,1.30f),Vector3.down,1.4f).Any(h=>IsHouse(h)&&h.normal.y>.90f&&Mathf.Abs(h.point.y-y)<.035f&&(h.collider.name==ramp||(terrace&&h.collider.name==ent)));
                foreach(var (v,h) in new (float,float)[]{(3.59f,.04f),(3.30f,.14f),(2.96f,.28f),(2.10f,.42f)})
                    if(!Floor(new(0,v),h,true))throw new InvalidDataException($"Подъезд №{e.number}: отсутствует ступень {v}.");
                if(!Physics.RaycastAll(P(new(0,1.45f),2.85f),Vector3.up,.8f).Any(h=>IsHouse(h)&&h.collider.name==ent))throw new InvalidDataException($"Нет плоского козырька тамбура №{e.number}.");
                Vector2 vdir=(e.high-e.low).normalized,n=new(-vdir.y,vdir.x);
                foreach(float t in new[]{.04f,.15f,.25f,.40f,.50f,.60f,.75f,.85f,.96f})foreach(float across in new[]{-.36f,0,.36f})
                    if(!Floor(Vector2.Lerp(e.low,e.high,t)+n*across,Mathf.Lerp(.04f,.42f,t)))throw new InvalidDataException($"Разрыв уклона №{e.number}, {t}, {across}.");
                if(!Floor(e.lower,.04f)||!Floor(e.top,.42f))throw new InvalidDataException($"Нет площадок пандуса №{e.number}.");
                void Move(Vector2 from,float y,Vector2 to,float yy)=>Clear(P(from,y+.40f),P(from,y+1.49f),P(to,yy+.40f),$"Пандус №{e.number} {from} -> {to}");
                Move(e.lower,.04f,e.low,.04f);Move(e.low,.04f,e.high,.42f);
                var path=e.bend?new[]{e.high,e.corner,e.top}:new[]{e.high,e.top};
                for(int k=1;k<path.Length;k++)
                {
                    for(int j=0;j<=8;j++)if(!Floor(Vector2.Lerp(path[k-1],path[k],j/8f),.42f,true))throw new InvalidDataException($"Разрыв угловой площадки №{e.number}.");
                    Move(path[k-1],.42f,path[k],.42f);
                }
                Vector2 turn=new(e.top.x,2.24f),exit=new(e.exit.x,2.24f);
                Move(e.top,.42f,turn,.42f);Move(turn,.42f,exit,.42f);Move(exit,.42f,new(0,2.24f),.42f);
                bool Bed(Vector2 pt,float y)=>Physics.RaycastAll(P(pt,1),Vector3.down,1.1f).Any(h=>IsHouse(h)&&h.collider.name=="S68A_EntrancePlanters"&&Mathf.Abs(h.point.y-y)<.035f);
                if(!Bed(e.planter,.35f)||!Bed(e.planter+new Vector2(.44f,0),.42f))throw new InvalidDataException($"Клумба №{e.number} не вровень с площадкой.");
                Debug.Log($"SHAKHTEROV_68A_ENTRANCE_PASS: №{e.number}, точная дворовая привязка, ступени, навес, уклон {38f/e.run:F1}%, 27 лучей, подъём и выход капсулой, клумба.");
            }
            var soffits = new (string group,float x,float d,float angle,float centre,float width,float depth,float bottom)[]
            {
                ("S68A_ExteriorSoffits",-22.3315079f,58.2586993f,-0.2793945f,0.0000000f,4.3500000f,1.3800000f,3.3100000f),
                ("S68A_ExteriorSoffits",-22.3315079f,58.2586993f,-0.2793945f,-3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",-22.3315079f,58.2586993f,-0.2793945f,3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",1.5134875f,51.4175970f,-0.2793945f,0.0000000f,4.3500000f,1.3800000f,3.3100000f),
                ("S68A_ExteriorSoffits",1.5134875f,51.4175970f,-0.2793945f,-3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",1.5134875f,51.4175970f,-0.2793945f,3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",32.8173262f,37.9499710f,-1.1284739f,0.0000000f,4.3500000f,1.3800000f,3.3100000f),
                ("S68A_ExteriorSoffits",32.8173262f,37.9499710f,-1.1284739f,-3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",32.8173262f,37.9499710f,-1.1284739f,3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",27.6955860f,-2.6134027f,-1.9040942f,0.0000000f,4.3500000f,1.3800000f,3.3100000f),
                ("S68A_ExteriorSoffits",27.6955860f,-2.6134027f,-1.9040942f,-3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",27.6955860f,-2.6134027f,-1.9040942f,3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",14.6896404f,-40.1796288f,-1.9040942f,0.0000000f,4.3500000f,1.3800000f,3.3100000f),
                ("S68A_ExteriorSoffits",14.6896404f,-40.1796288f,-1.9040942f,-3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",14.6896404f,-40.1796288f,-1.9040942f,3.2205000f,2.0550000f,0.7200000f,3.3100000f),
                ("S68A_ExteriorSoffits",-10.0244135f,54.7278078f,-0.2793945f,0.0000000f,3.8200000f,0.2400000f,3.3100000f),
                ("S68A_ExteriorSoffits",18.8203390f,46.4522808f,-0.2793945f,0.0000000f,3.8200000f,0.2400000f,3.3100000f),
                ("S68A_ExteriorSoffits",34.5973260f,17.3215051f,-1.9040942f,0.0000000f,3.8200000f,0.2400000f,3.3100000f),
                ("S68A_ExteriorSoffits",21.4073340f,-20.7763186f,-1.9040942f,0.0000000f,3.8200000f,0.2400000f,3.3100000f),
                ("S68A_ExteriorSoffits",9.7510620f,-54.4441628f,-1.9040942f,0.0000000f,3.8200000f,0.2400000f,3.3100000f),
                ("S68A_StairSoffits",0.7278661f,-35.3909429f,1.2542314f,0.0000000f,4.3320000f,1.2700000f,3.3100000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_LoggiaSoffits",0.7278661f,-35.3909429f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_StairSoffits",14.3462897f,6.1816902f,1.2542314f,0.0000000f,4.3320000f,1.2700000f,3.3100000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,-2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_LoggiaSoffits",14.3462897f,6.1816902f,1.2542314f,2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_StairSoffits",18.9139840f,31.3716465f,1.9159299f,0.0000000f,3.4200000f,1.2700000f,3.3100000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,-2.3505000f,1.2450000f,0.7400000f,27.0650000f),
                ("S68A_LoggiaSoffits",18.9139840f,31.3716465f,1.9159299f,2.3505000f,1.2450000f,0.7400000f,27.0650000f),
                ("S68A_StairSoffits",-2.5112926f,37.2976755f,2.8211995f,0.0000000f,4.3320000f,1.2700000f,3.3100000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_LoggiaSoffits",-2.5112926f,37.2976755f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_StairSoffits",-26.1029946f,45.1260106f,2.8211995f,0.0000000f,4.3320000f,1.2700000f,3.3100000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,3.4650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,6.4150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,9.3650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,12.3150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,15.2650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,18.2150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,21.1650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,24.1150000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,-2.9785000f,1.5890000f,0.7400000f,27.0650000f),
                ("S68A_LoggiaSoffits",-26.1029946f,45.1260106f,2.8211995f,2.9785000f,1.5890000f,0.7400000f,27.0650000f),
            };
            int rays=0;
            foreach(var g in soffits)foreach(float u in new[]{-.40f,0,.40f})foreach(float t in new[]{.12f,.50f,.90f})
            {
                var o=At(g.x,g.d,g.angle,new(g.centre+g.width*u,g.depth*t),g.bottom-.20f);
                if(!Physics.RaycastAll(o,Vector3.up,.4f).Any(h=>IsHouse(h)&&h.collider.name==g.group&&h.normal.y<-.9f&&Mathf.Abs(h.point.y-g.bottom)<.035f))
                    throw new InvalidDataException($"Открытая нижняя плита {g.group} X={g.x}, D={g.d}, u={u}, t={t}.");
                rays++;
            }
            Debug.Log($"SHAKHTEROV_68A_SOFFIT_PASS: {soffits.Length} сплошных плит, {rays} лучей снизу и нормали вниз.");
            var roofs = new (int i,float x,float d,float angle,float y)[]
            {
                (1,6.9999145f,-37.4455497f,1.2542314f,30.9000000f),
                (2,20.6183381f,4.1270834f,1.2542314f,30.9000000f),
                (3,25.1247838f,33.6045742f,1.9159299f,30.9000000f),
                (4,-0.4326904f,43.5618125f,2.8211995f,30.9000000f),
                (5,-24.0243924f,51.3901476f,2.8211995f,30.9000000f),
            };
            foreach(var r in roofs)
            {
                foreach(float dx in new[]{-2.27f,0,2.27f})foreach(float dd in new[]{-2.27f,0,2.27f})
                    if(!Physics.RaycastAll(At(r.x,r.d,r.angle,new(dx,dd),40),Vector3.down,18).Any(h=>IsHouse(h)&&h.collider.name==$"S68A_RoofShaft_{r.i}"&&Mathf.Abs(h.point.y-r.y)<.035f))
                        throw new InvalidDataException($"Неполная кровельная надстройка №{r.i}.");
            }
            Debug.Log("SHAKHTEROV_68A_ROOF_PASS: пять надстроек, 45 лучей, темный верх, светлый пояс.");
            // Actual pedestrian through-passage near the corner, physically open.
            Vector2 ac=new Vector2(17.9216180f,17.0960088f),ax=new Vector2(0.3113041f,0.9503104f),av=new Vector2(0.9503104f,-0.3113041f);const float depth=15.6864421f;
            Vector3 Portal(float u,float v,float y)=>model.TransformPoint(ac.x+ax.x*u+av.x*v,y,-(ac.y+ax.y*u+av.y*v));
            var pd=(Portal(0,1,1.65f)-Portal(0,0,1.65f)).normalized;
            foreach(float u in new[]{-1.6f,0,1.6f})foreach(float y in new[]{1.65f,2.7f,3.10f})
                if(Physics.RaycastAll(Portal(u,-2,y),pd,depth+4).Any(IsHouse))throw new InvalidDataException($"Пешеходная арка перекрыта на высоте {y}, смещение {u}.");
            Clear(Portal(0,-2,.38f),Portal(0,-2,1.47f),Portal(0,depth+2,.38f),"Арка 68А");
            if(!Physics.RaycastAll(Portal(0,depth*.5f,1.0f),Vector3.down,2).Any(h=>IsHouse(h)&&h.collider.name=="S68A_PassagePaving"&&Mathf.Abs(h.point.y-.044f)<.035f))throw new InvalidDataException("Нет плитки внутри арки.");
            if(!Physics.RaycastAll(Portal(0,depth*.49f,2.4f),Vector3.up,1.4f).Any(h=>IsHouse(h)&&h.collider.name=="S68A_Shell"&&h.normal.y<-.9f&&Mathf.Abs(h.point.y-3.35f)<.06f))throw new InvalidDataException("Нет перекрытия пешеходной арки.");
            if(!Physics.RaycastAll(Portal(3.1f,-2,1.65f),pd,depth+4).Any(IsHouse))throw new InvalidDataException("Нет соседней стенки пешеходной арки.");
            Debug.Log("SHAKHTEROV_68A_ARCH_PASS: 9 лучей, капсула 1.75 м, фактическое перекрытие, покрытие и соседняя стена.");
            // Separate outpatient clinic, not an extra numbered residential entrance.
            const float cx=28.7691900f,cd=0.4875830f,ca=-1.9040942f,baseY=1.35f,vtop=1.42f,end=4.72f,ru=-2.795f;
            Vector3 M(float u,float v,float y)=>At(cx,cd,ca,new(u,v),y);
            for(int j=0;j<9;j++)
            {
                float y=baseY-(j+1)*.135f,v=vtop+.33f*(j+.5f);
                if(!Physics.RaycastAll(M(0,v,2),Vector3.down,2).Any(h=>IsHouse(h)&&h.collider.name=="S68A_Clinic"&&Mathf.Abs(h.point.y-y)<.035f))
                    throw new InvalidDataException($"Отсутствует ступень медцентра {j}.");
            }
            for(int i=0;i<9;i++)
            {
                float t=.05f+.90f*i/8f,v=Mathf.Lerp(vtop,end,t),y=Mathf.Lerp(baseY,.04f,t);
                if(!Physics.RaycastAll(M(ru,v,2),Vector3.down,2).Any(h=>IsHouse(h)&&h.collider.name=="S68A_ClinicRamp"&&Mathf.Abs(h.point.y-y)<.045f))
                    throw new InvalidDataException($"Разрыв красного пандуса медцентра {i}.");
            }
            Clear(M(ru,end,.47f),M(ru,end,1.56f),M(ru,vtop,baseY+.43f),"Медцентр красный пандус");
            Clear(M(ru,vtop,baseY+.43f),M(ru,vtop,baseY+1.52f),M(ru,.88f,baseY+.43f),"Медцентр верхняя площадка");
            Clear(M(ru,.88f,baseY+.43f),M(ru,.88f,baseY+1.52f),M(0,.88f,baseY+.43f),"Медцентр доступ к двери");
            Debug.Log("SHAKHTEROV_68A_CLINIC_PASS: отдельная широкая лестница, красный наклонный проход, верхняя площадка и подход к стеклянной двери.");
            Debug.Log($"SHAKHTEROV_68A_PASS: {house.Rings[0].Length} вершин контура, {meshes.Length} мешей, {mats.Length} URP материалов, высота {bounds.max.y:F2} м.");
        }
    }
}
