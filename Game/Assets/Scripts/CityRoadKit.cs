using System;
using UnityEngine;

namespace Panos.City
{
    // Common component geometry for generated street furniture and persistent editor prefabs.
    public static class CityRoadKit
    {
        public enum Kind
        {
            Road2, Road3, RoadLane, Sidewalk, Verge, Curb, Ramp, Driveway, LaneDash, EdgeLine, StopLine, Zebra,
            ArrowStraight, ArrowLeft, ArrowRight, TramBed, Rail, TramPlatform, Guardrail, ContactWire, ContactSpan,
            Lamp, TrafficLight, CrossingSign, LaneLeft, LaneStraight, LaneRight, TramSign, BusSign, Shelter, Manhole, Gutter, RailGroove, SignSpan, TrafficLightHead, PedestrianFence, Pine, StreetTree, Bench, DrainGrate, GravelShoulder
        }
        public enum Style { Asphalt, Concrete, Grass, Paint, Steel, Dark, Blue, Amber, Red, Glass, Bark, Needles, Leaves, Gravel }
        public const string ResourceFolder = "RoadKit";
        public const string PropPrefix = ResourceFolder + "/";
        public static bool IsProp(string key) => key != null && key.StartsWith(PropPrefix, StringComparison.Ordinal);

        public static CityGroundClearance.Layer SurfaceLayer(string kind)=>kind switch
        {
            "RoadKit/Road2" or "RoadKit/Road3" or "RoadKit/RoadLane" or "RoadKit/Driveway" or "RoadKit/GravelShoulder"=>CityGroundClearance.Layer.Roads,
            "RoadKit/Sidewalk" or "RoadKit/Ramp"=>CityGroundClearance.Layer.Walks,
            "RoadKit/Verge"=>CityGroundClearance.Layer.Paint,
            "RoadKit/Curb" or "RoadKit/Gutter"=>CityGroundClearance.Layer.Curbs,
            "RoadKit/LaneDash" or "RoadKit/EdgeLine" or "RoadKit/StopLine" or "RoadKit/Zebra" or
            "RoadKit/ArrowLeft" or "RoadKit/ArrowRight" or "RoadKit/ArrowStraight"=>CityGroundClearance.Layer.Markings,
            _=>0
        };

        public static bool IsDeck(string kind) => kind is "RoadKit/Road2" or "RoadKit/Road3" or "RoadKit/RoadLane" or
                    "RoadKit/Driveway" or "RoadKit/Sidewalk" or "RoadKit/Verge" or
                    "RoadKit/Ramp" or "RoadKit/TramBed" or "RoadKit/GravelShoulder";

        public static string Label(Kind kind) => kind switch
        {
            Kind.GravelShoulder=>"Гравийная обочина · 5 м",Kind.Road2=>"Дорога · 2 полосы · 10 м",Kind.Road3=>"Дорога · 3 полосы · 10 м",Kind.RoadLane=>"Асфальт · 1 полоса · 10 м",
            Kind.Sidewalk=>"Тротуар · 5 м",Kind.Verge=>"Газон · 5 м",Kind.Curb=>"Бордюр · 2 м",Kind.Ramp=>"Пониженный подход",
            Kind.Driveway=>"Въезд · 5 м",Kind.LaneDash=>"Прерывистая линия · 3 м",Kind.EdgeLine=>"Сплошная линия · 10 м",
            Kind.StopLine=>"Стоп-линия",Kind.Zebra=>"Пешеходная зебра",Kind.ArrowStraight=>"Стрелка прямо",Kind.ArrowLeft=>"Стрелка влево",Kind.ArrowRight=>"Стрелка вправо",
            Kind.TramBed=>"Трамвайное основание · 5 м",Kind.Rail=>"Рельс · 5 м",Kind.TramPlatform=>"Трамвайная платформа · 5 м",
            Kind.Guardrail=>"Ограждение · 2 м",Kind.ContactWire=>"Контактный провод · 5 м",Kind.ContactSpan=>"Растяжка · 20 м",
            Kind.Lamp=>"Фонарь · два кронштейна",Kind.TrafficLight=>"Светофор на опоре",Kind.CrossingSign=>"Знак перехода",
            Kind.LaneLeft=>"Знак полосы · прямо и влево",Kind.LaneStraight=>"Знак полосы · прямо",Kind.LaneRight=>"Знак полосы · прямо и вправо",
            Kind.TramSign=>"Знак трамвайной остановки",Kind.BusSign=>"Знак автобусной остановки",Kind.Shelter=>"Павильон остановки",
            Kind.Manhole=>"Дорожный люк",Kind.Gutter=>"Водоотводная полоса · 5 м",Kind.RailGroove=>"Рельсовая канавка · 5 м",Kind.SignSpan=>"Опоры и растяжка над дорогой",Kind.TrafficLightHead=>"Подвесной светофор",Kind.PedestrianFence=>"Пешеходное ограждение · ромб 2 м",Kind.Pine=>"Сосна уличная",Kind.StreetTree=>"Лиственное дерево",Kind.Bench=>"Скамейка",Kind.DrainGrate=>"Ливневая решётка",_=>kind.ToString()
        };

        public static Color Tint(Style style) => style switch
        {
            Style.Gravel=>new(.44f,.42f,.37f),Style.Asphalt=>new(.34f,.34f,.32f),Style.Concrete=>new(.55f,.53f,.48f),Style.Grass=>new(.46f,.58f,.33f),
            Style.Paint=>new(.84f,.83f,.75f),Style.Steel=>new(.52f,.55f,.56f),Style.Dark=>new(.19f,.20f,.19f),
            Style.Blue=>new(.05f,.24f,.61f),Style.Amber=>new(.9f,.65f,.14f),Style.Red=>new(.55f,.28f,.14f),Style.Glass=>new(.37f,.54f,.56f),Style.Bark=>new(.35f,.25f,.16f),Style.Needles=>new(.22f,.36f,.20f),Style.Leaves=>new(.34f,.48f,.22f),_=>Color.white
        };
        public static int PaletteIndex(Style style)=>style switch {Style.Asphalt=>3,Style.Concrete=>2,Style.Gravel=>2,Style.Grass=>0,Style.Needles=>0,Style.Leaves=>0,_=>4};

        public static GameObject Spawn(Kind kind, Material[] palette, PhysicsMaterial[] physics, bool collision)
        {
            var prefab=Resources.Load<GameObject>($"{ResourceFolder}/{kind}");
            if(!prefab) return Build(kind,palette,physics,null,collision);
            var obj=UnityEngine.Object.Instantiate(prefab);
            if(!collision)foreach(var c in obj.GetComponentsInChildren<Collider>()) c.enabled=false;
            return obj;
        }

        public static GameObject Build(Kind kind, Material[] palette, PhysicsMaterial[] physics, Func<Style,Material> resolver=null, bool collision=true)
        {
            var root=new GameObject(Label(kind));
            void Part(string name,PrimitiveType type,Vector3 position,Vector3 scale,Quaternion rotation,Style style,bool solid)
            {
                var obj=GameObject.CreatePrimitive(type);obj.name=name;obj.transform.SetParent(root.transform,false);
                obj.transform.SetLocalPositionAndRotation(position,rotation);obj.transform.localScale=scale;
                var rend=obj.GetComponent<MeshRenderer>();
                var surface=CityRoadSurfaceMaterials.ForKitPart(kind,name);
                rend.sharedMaterial=surface?surface:resolver!=null?resolver(style):palette[PaletteIndex(style)];
                if(resolver==null&&!surface)
                {
                    var props=new MaterialPropertyBlock(); props.SetColor("_BaseColor",Tint(style));rend.SetPropertyBlock(props);
                }
                var collider=obj.GetComponent<Collider>();
                if(collider)
                {
                    if(!solid||!collision)
                    {
                        collider.enabled=false;
                        if(Application.isPlaying)UnityEngine.Object.Destroy(collider);else UnityEngine.Object.DestroyImmediate(collider);
                    }
                    else if(physics!=null&&physics.Length>2)collider.sharedMaterial=physics[style==Style.Grass?0:style==Style.Gravel?3:2];
                }
            }
            void Cube(string name,Vector3 pos,Vector3 scale,Style style,bool solid=false,Quaternion? rotation=null)=>
                Part(name,PrimitiveType.Cube,pos,scale,rotation??Quaternion.identity,style,solid);
            void Cylinder(string name,Vector3 from,Vector3 to,float radius,Style style,bool solid=false)
            {
                var d=to-from;
                if(d.sqrMagnitude<.000001f)return;
                Part(name,PrimitiveType.Cylinder,(from+to)*.5f,new(radius*2,d.magnitude*.5f,radius*2),Quaternion.FromToRotation(Vector3.up,d.normalized),style,solid);
            }
            void Surface(float width,float length,Style style,bool solid=true,float thickness=.08f)=>
                Cube("Поверхность",new(0,-thickness*.5f,length*.5f),new(width,thickness,length),style,solid);
            void Stripe(float x,float z,float width,float length)=>Cube("Разметка",new(x,.006f,z+length*.5f),new(width,.012f,length),Style.Paint);
            // White arrows consist of segments, so no external image/font or temporary mesh is required.
            void Segment(Vector3 a,Vector3 b,float width,Style style)
            {
                Vector3 d=b-a;
                Cube("Штрих",(a+b)*.5f,new(width,d.magnitude,.018f),style,false,Quaternion.FromToRotation(Vector3.up,d.normalized));
            }
            void PlateArrow(float cx,float cy,float angle)
            {
                Vector3 o=new(cx,cy,.052f),v=Quaternion.Euler(0,0,angle)*Vector3.up,q=new(-v.y,v.x,0);
                Segment(o-v*.21f,o+v*.17f,.045f,Style.Paint);
                Segment(o+v*.17f,o+v*.06f+q*.10f,.045f,Style.Paint);
                Segment(o+v*.17f,o+v*.06f-q*.10f,.045f,Style.Paint);
            }
            void RoadArrow(float angle)
            {
                Vector3 v=Quaternion.Euler(0,angle,0)*Vector3.forward,q=Quaternion.Euler(0,angle,0)*Vector3.right;
                Vector3 o=new(0,.01f,0);
                // Cubes lie flat on the pavement, not vertical.
                void Bar(Vector3 a,Vector3 b)
                {
                    var d=b-a;
                    Cube("Штрих стрелки",(a+b)*.5f,new(.16f,.018f,d.magnitude),Style.Paint,false,Quaternion.LookRotation(d.normalized));
                }
                Bar(o-Vector3.forward*1.5f,o+v*1.2f);Bar(o+v*1.2f,o+v*.75f+q*.36f);Bar(o+v*1.2f,o+v*.75f-q*.36f);
            }
            void SignPlate(float height,bool post)
            {
                if(post)Cylinder("Опора",Vector3.zero,new(0,height+.35f,0),.035f,Style.Steel,true);
                Cube("Щит",new(0,height,0),new(.70f,.70f,.06f),Style.Blue);
            }
            switch(kind)
            {
                case Kind.Road2:Surface(9,10,Style.Asphalt);Stripe(0,1,.14f,3);Stripe(0,7,.14f,3);break;
                case Kind.Road3:Surface(10.95f,10,Style.Asphalt);foreach(float x in new[]{-1.825f,1.825f}){Stripe(x,1,.14f,3);Stripe(x,7,.14f,3);}break;
                case Kind.GravelShoulder:Surface(1.15f,5,Style.Gravel);break;
                case Kind.Gutter:Surface(.28f,5,Style.Dark,false);break;
                case Kind.RailGroove:Surface(.18f,5,Style.Dark,false);break;
                case Kind.RoadLane:Surface(3.65f,10,Style.Asphalt);break;
                case Kind.Sidewalk:Surface(3.2f,5,Style.Concrete);break;
                case Kind.Verge:Surface(2.2f,5,Style.Grass);break;
                case Kind.Curb:Cube("Бетон",new(0,.075f,1),new(.18f,.15f,2),Style.Concrete,true);break;
                case Kind.Ramp:Surface(3.2f,4.4f,Style.Concrete);break;
                case Kind.Driveway:Surface(6,5,Style.Asphalt);break;
                case Kind.LaneDash:Stripe(0,0,.14f,3);break;
                case Kind.EdgeLine:Stripe(0,0,.14f,10);break;
                case Kind.StopLine:Stripe(0,0,9,.38f);break;
                case Kind.Zebra:for(float x=-4.1f;x<4.2f;x+=.82f)Stripe(x,0,.42f,4);break;
                case Kind.ArrowStraight:RoadArrow(0);break;
                case Kind.ArrowLeft:RoadArrow(0);RoadArrow(-42);break;
                case Kind.ArrowRight:RoadArrow(0);RoadArrow(42);break;
                case Kind.TramBed:Surface(5,5,Style.Concrete);break;
                case Kind.Rail:Cube("Канавка",new(0,.005f,2.5f),new(.18f,.01f,5),Style.Dark);Cube("Рельс",new(0,.02f,2.5f),new(.065f,.025f,5),Style.Steel);break;
                case Kind.TramPlatform:Cube("Платформа",new(0,.12f,2.5f),new(.85f,.24f,5),Style.Concrete,true);break;
                case Kind.Guardrail:
                    Cube("Стойка",new(0,.34f,0),new(.10f,.68f,.11f),Style.Dark,true);
                    Cube("Балка",new(0,.73f,1),new(.12f,.22f,2),Style.Steel,true);
                    Cube("Ребро",new(0,.77f,1),new(.14f,.038f,2),Style.Steel);
                    break;
                case Kind.ContactWire:Cylinder("Провод",Vector3.zero,new(0,0,5),.017f,Style.Dark);break;
                case Kind.ContactSpan:Cylinder("Растяжка",new(-10,0,0),new(10,0,0),.014f,Style.Dark);break;
                case Kind.Lamp:
                    Vector3 top=new(0,8.5f,0);Cylinder("Мачта",Vector3.zero,top,.095f,Style.Steel,true);
                    foreach(float side in new[]{-1f,1f})
                    {
                        Vector3 last=top;
                        for(int j=1;j<=7;j++){float t=j/7f;Vector3 v=top+new Vector3(side*2.1f*t*t,1.7f*t,0);Cylinder("Кронштейн",last,v,.047f,Style.Steel);last=v;}
                        Cube("Светильник",last+Vector3.up*.065f,new(.56f,.13f,.22f),Style.Steel);
                    }break;
                case Kind.SignSpan:
                    foreach(float x in new[]{-10f,10f})
                        Cylinder("Опора",new(x,0,0),new(x,6.1f,0),.09f,Style.Steel,true);
                    Cylinder("Трос",new(-10,6.05f,0),new(10,6.05f,0),.025f,Style.Dark);
                    break;
                case Kind.TrafficLightHead:
                    Cube("Корпус",new(0,0,0),new(.30f,.84f,.24f),Style.Dark);
                    for(int i=0;i<3;i++){float y=-.26f+i*.26f;Cylinder("Линза",new(0,y,.126f),new(0,y,.16f),.09f,Style.Dark);}
                    break;
                case Kind.TrafficLight:
                    Cylinder("Опора",Vector3.zero,new(0,3.4f,0),.06f,Style.Red,true);
                    Cube("Корпус",new(0,3.02f,0),new(.30f,.84f,.24f),Style.Dark);
                    for(int i=0;i<3;i++){float y=2.75f+i*.26f;Cylinder("Линза",new(0,y,.126f),new(0,y,.16f),.09f,Style.Dark);}
                    break;
                case Kind.CrossingSign:
                    SignPlate(2.8f,true);
                    Segment(new(-.23f,2.55f,.052f),new(0,3.04f,.052f),.045f,Style.Paint);
                    Segment(new(0,3.04f,.052f),new(.23f,2.55f,.052f),.045f,Style.Paint);
                    Segment(new(-.23f,2.55f,.052f),new(.23f,2.55f,.052f),.045f,Style.Paint);
                    for(int i=0;i<5;i++)Cube("Зебра",new(-.16f+i*.08f,2.6f,.054f),new(.035f,.055f,.018f),Style.Paint);
                    Cylinder("Голова",new(0,2.91f,.052f),new(0,2.91f,.07f),.045f,Style.Paint);
                    Segment(new(0,2.86f,.055f),new(-.045f,2.70f,.055f),.04f,Style.Paint);
                    Segment(new(-.045f,2.70f,.055f),new(-.12f,2.62f,.055f),.035f,Style.Paint);
                    Segment(new(-.045f,2.70f,.055f),new(.06f,2.62f,.055f),.035f,Style.Paint);
                    break;
                case Kind.LaneLeft:case Kind.LaneStraight:case Kind.LaneRight:
                    SignPlate(0,false);PlateArrow(0,0,0);
                    if(kind!=Kind.LaneStraight)PlateArrow(0,0,kind==Kind.LaneLeft?55:-55);break;
                case Kind.BusSign:case Kind.TramSign:
                    SignPlate(2.6f,true);Cube("Белая вставка",new(0,2.6f,.035f),new(.48f,.44f,.025f),Style.Paint);
                    Cube("Транспорт",new(0,2.6f,.055f),new(.35f,.20f,.018f),Style.Dark);
                    Cube("Окно",new(0,2.64f,.068f),new(.25f,.07f,.01f),Style.Paint);break;
                case Kind.Shelter:
                    Cube("Площадка",new(0,.06f,0),new(4.5f,.12f,1.7f),Style.Concrete,true);
                    Cube("Крыша",new(0,2.55f,0),new(4.5f,.16f,1.65f),Style.Steel);
                    foreach(float x in new[]{-2f,2f})foreach(float z in new[]{-.68f,.68f})
                        Cube("Стойка",new(x,1.27f,z),new(.075f,2.55f,.075f),Style.Steel,true);
                    Cube("Задняя стенка",new(0,1.35f,-.68f),new(4,.016f+1.9f,.035f),Style.Glass,true);
                    Cube("Скамейка",new(0,.46f,-.28f),new(3.2f,.09f,.48f),Style.Steel,true);
                    break;
                case Kind.PedestrianFence:
                    foreach(float z in new[]{0f,2f})Cylinder("Стойка",new(0,0,z),new(0,1.05f,z),.027f,Style.Steel,true);
                    foreach(float y in new[]{.14f,.93f})Cylinder("Перекладина",new(0,y,0),new(0,y,2),.019f,Style.Steel);
                    Vector3[] diamond={new(0,.54f,.26f),new(0,.92f,1),new(0,.54f,1.74f),new(0,.15f,1)};
                    for(int i=0;i<4;i++)Cylinder("Ромб",diamond[i],diamond[(i+1)%4],.014f,Style.Steel);
                    break;
                case Kind.Pine:
                    Cylinder("Ствол",Vector3.zero,new(0,7.6f,0),.13f,Style.Bark,true);
                    for(int i=0;i<5;i++)
                    {
                        float y=3.0f+i*1.08f,r=1.65f-i*.24f;
                        Part("Хвоя",PrimitiveType.Sphere,new(0,y,0),new(r*2,1.65f,r*2),Quaternion.identity,Style.Needles,false);
                        for(int j=0;j<3;j++)
                        {
                            float angle=(j*120+i*43)*Mathf.Deg2Rad;
                            var q=new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                            Part("Ветви",PrimitiveType.Sphere,new Vector3(0,y-.25f,0)+q*r*.56f,new(r*1.15f,.7f,r*1.1f),Quaternion.identity,Style.Needles,false);
                        }
                    }
                    break;
                case Kind.StreetTree:
                    Cylinder("Ствол",Vector3.zero,new(0,4.2f,0),.13f,Style.Bark,true);
                    Part("Крона",PrimitiveType.Sphere,new(0,4.5f,0),new(3.3f,3.8f,3.1f),Quaternion.identity,Style.Leaves,false);
                    for(int i=0;i<3;i++)
                    {
                        float angle=i*120*Mathf.Deg2Rad;
                        var q=new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                        Part("Крона",PrimitiveType.Sphere,new Vector3(0,3.75f,0)+q*.9f,new(2.2f,2.4f,2.15f),Quaternion.identity,Style.Leaves,false);
                    }
                    break;
                case Kind.Bench:
                    foreach(float x in new[]{-.78f,.78f})
                    {
                        Cube("Ножка",new(x,.23f,0),new(.09f,.46f,.42f),Style.Steel,true);
                        Cube("Стойка спинки",new(x,.66f,-.21f),new(.06f,.64f,.06f),Style.Steel,true);
                    }
                    for(int i=0;i<4;i++)Cube("Доска сиденья",new(0,.48f,-.19f+i*.12f),new(1.95f,.055f,.1f),Style.Bark,true);
                    for(int i=0;i<3;i++)Cube("Доска спинки",new(0,.65f+i*.13f,-.24f),new(1.95f,.1f,.055f),Style.Bark,true);
                    break;
                case Kind.DrainGrate:
                    Cube("Рама",new(0,.008f,0),new(.5f,.016f,.65f),Style.Dark);
                    for(int i=0;i<7;i++)Cube("Решётка",new(0,.019f,-.27f+i*.09f),new(.43f,.01f,.025f),Style.Steel);
                    break;
                case Kind.Manhole:
                    Cylinder("Крышка",Vector3.zero,new(0,.023f,0),.32f,Style.Dark);
                    Cylinder("Кольцо",new(0,-.006f,0),new(0,.003f,0),.35f,Style.Steel);
                    for(int i=-2;i<=2;i++)Cube("Рёбра",new(i*.10f,.025f,0),new(.022f,.005f,.39f),Style.Steel);break;
            }
            return root;
        }
    }
}
