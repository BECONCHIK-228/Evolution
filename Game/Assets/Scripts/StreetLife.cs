using System;
using System.Collections.Generic;
using UnityEngine;
namespace Panos
{
    // Ambient vehicles only. The lane guides don't cross over into player driving logic.
    public sealed class StreetLife : MonoBehaviour
    {
        [Serializable] public sealed class Routes {public Lane[] routes;}
        [Serializable] public sealed class Lane {public float speed,spacing; [NonSerialized] public Vector3[] positions; public PointOfInterest[] points;}
        sealed class Car
        {
            public Lane lane;
            public float meters,speed;
            public Transform model;
            public bool bus;
            public Car ahead;
        }
        private readonly Mesh[] shapes=new Mesh[9];
        private readonly List<Car> cars=new List<Car>();
        private Transform walker;
        private Material paint;
        private Camera view;
        public void Create(Transform player,Camera camera,DistrictData district)
        {
            walker=player;view=camera;
            paint=new Material(Resources.Load<Shader>("Summer")) {enableInstancing=true};
            CityReader.Read(Resources.Load<TextAsset>("Vehicles").bytes,(k,l,s,v,t)=>{
                shapes[k]=District.MakeMesh("Bodywork "+k,v,t);
                shapes[k].UploadMeshData(true);
            });
            var routes=JsonUtility.FromJson<Routes>(Resources.Load<TextAsset>("Routes").text);
            var rng=new System.Random(481);
            for (int n=0;n<routes.routes.Length;n++)
            {
                var lane=routes.routes[n];
                lane.positions=Array.ConvertAll(lane.points,p=>new Vector3(p.x,district.Height(p.x,p.z)+p.lift+.117f,p.z));
                float len=(lane.points.Length-1)*4;
                int count=Mathf.Max(1,Mathf.FloorToInt(len/lane.spacing));
                int first=cars.Count;
                for(int i=0;i<count;i++)
                {
                    bool bus=(n==0||n==1||n==2||n==4) && (i+3)%8==0;
                    var obj=new GameObject(bus?"City bus":"Local traffic");
                    obj.transform.SetParent(transform,false);
                    obj.AddComponent<MeshFilter>().sharedMesh=shapes[bus?8:rng.Next(8)];
                    obj.AddComponent<MeshRenderer>().sharedMaterial=paint;
                    cars.Add(new Car{ lane=lane,meters=(i+.23f+.45f*(float)rng.NextDouble())*len/count,
                        model=obj.transform,speed=lane.speed,bus=bus});
                }
                for(int i=0;i<count;i++)cars[first+i].ahead=cars[first+(i+1)%count];
            }
            var font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            foreach(var stop in district.stops)
            {
                if(stop.name=="Остановка")continue;
                var sign=new GameObject("Stop · "+stop.name);
                sign.transform.SetParent(transform,false);
                var rotation=Quaternion.Euler(0,stop.yaw-90,0);
                sign.transform.SetPositionAndRotation(new Vector3(stop.x,district.Height(stop.x,stop.z)+2.695f,stop.z)+rotation*new Vector3(0,0,-1.15f),rotation);
                var text=sign.AddComponent<TextMesh>();
                text.font=font;text.fontSize=64;text.anchor=TextAnchor.MiddleCenter;
                text.text=stop.name.ToUpperInvariant().Replace("№","№ ");
                text.color=Color.white;
                text.characterSize=.019f*Mathf.Min(1,38f/text.text.Length);
                var r=sign.GetComponent<MeshRenderer>();r.sharedMaterial=font.material;
                r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            Simulate(0);
        }

        public void Simulate(float dt)
        {
            foreach(var car in cars)
            {
                var path=car.lane.positions;
                float length=4*(path.Length-1);
                int i=Mathf.Min(path.Length-2,(int)(car.meters*.25f));
                var p0=path[i];
                var p1=path[i+1];
                var pos=Vector3.Lerp(p0,p1,car.meters*.25f-i);
                Vector3 dir=(p1-p0).normalized;
                bool near=(pos-view.transform.position).sqrMagnitude<460*460;
                if(near!=car.model.gameObject.activeSelf)car.model.gameObject.SetActive(near);
                if(near)car.model.SetPositionAndRotation(pos,Quaternion.LookRotation(dir));
                float desired=car.lane.speed;
                var delta=walker.position-pos;
                float along=Vector3.Dot(dir,delta);
                if(along>0 && along<26 && (delta-dir*along).sqrMagnitude<2.9f)
                    desired=Mathf.Min(desired,Mathf.Max(0,along-(car.bus?7:4))*.85f);
                float gap=Mathf.Repeat(car.ahead.meters-car.meters,length);
                desired=Mathf.Min(desired,Mathf.Max(0,gap-(car.bus||car.ahead.bus?12:7))*.85f);
                car.speed=Mathf.MoveTowards(car.speed,desired,dt*(desired<car.speed?7:2.6f));
                car.meters=Mathf.Repeat(car.meters+car.speed*dt,length);
            }
        }
        private void OnDestroy()
        {
            foreach(var m in shapes)if(m)Destroy(m);
            if(paint)Destroy(paint);
        }
    }
}
