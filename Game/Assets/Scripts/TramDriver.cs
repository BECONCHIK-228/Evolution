using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed class TramDriver : MonoBehaviour
    {
        public const string PlayKey = "Panos.City.TramTest";
        public const float NormalMaxSpeed = (int)SpeedMode.Normal80 / 3.6f;
        public const float Test300MaxSpeed = (int)SpeedMode.Test300 / 3.6f;
        public const float Test1000MaxSpeed = (int)SpeedMode.Test1000 / 3.6f;
        // Compatibility: the former boolean entry point selects the first debug speed.
        public const float TestMaxSpeed = Test300MaxSpeed;
        public enum SpeedMode { Normal80=80, Test300=300, Test1000=1000 }
        const string StopsResource = "Kemerovo/Route10Stops";
        [Serializable] public sealed class Route10Stop
        {
            public string name;
            public int direction;
            public float x,z;
            public Vector3 Position => new(x,0,z);
        }
        [Serializable] sealed class StopCatalog
        {
            public int version,outboundStart,returnStart,endExclusive;
            public Route10Stop[] stops;
        }
        bool initialized;
        int entryFrame;
        Camera view;
        CityFlight flight;
        CityThirdPerson walker;
        bool flying, walking, cabin, orbitDragging;
        Vector3 oldPosition;
        Quaternion oldRotation;
        CursorLockMode oldCursor;
        bool oldCursorVisible;
        TramNetwork source;
        TramVisual rails;
        GameObject vehicle;
        TramCar car;
        CityWorld physicsWorld;
        int physicsInterest, pickerPhysicsInterest;
        StopCatalog catalog;
        int[] routeDirections;
        bool picker;
        int selectedDirection,counterStart=-1;
        public const int SouthernLoopDirection=2;
        static readonly string[] MainDirections={"К шахте «Северная»","К ж/д вокзалу"};
        static readonly string[] AllDirections={"К шахте «Северная»","К ж/д вокзалу","Южное кольцо"};
        Vector2 pickerScroll;
        CityFlight pickerFlight;
        CityThirdPerson pickerWalker;
        bool pickerFlying,pickerWalking,pickerCursorVisible;
        CursorLockMode pickerCursor;
        float orbitYaw=-12f,orbitPitch=19f,orbitDistance=18f;
        RaycastHit[] cameraHits = new RaycastHit[24];
        readonly CityTramHudText hud = new CityTramHudText();
        public TramJourney Journey { get; private set; }
        public SpeedMode Mode { get; private set; }=SpeedMode.Normal80;
        public bool TestMode => Mode!=SpeedMode.Normal80;
        public int SpeedLimitKmh => (int)Mode;
        public float CurrentMaxSpeed => SpeedLimitKmh / 3.6f;
        public string SpeedModeLabel => $"{(TestMode ? "Тест" : "Обычный")} · до {SpeedLimitKmh} км/ч";
        public SpeedMode NextSpeedMode => Mode switch
        {
            SpeedMode.Normal80=>SpeedMode.Test300,
            SpeedMode.Test300=>SpeedMode.Test1000,
            _=>SpeedMode.Normal80
        };
        public bool IsCabin => cabin;
        public int StopCount => catalog?.stops?.Length ?? 0;
        public Route10Stop StopAt(int i) => i>=0&&i<StopCount ? catalog.stops[i] : null;
        string message;
        float until;

        public void Setup(Camera camera, TramNetwork network)
        {
            view = camera;
            source = network;
            physicsWorld = GetComponent<CityWorld>();
            counterStart=source.edges.FindIndex(e=>e.route==TramNetwork.SouthernCounterLoop);
            rails = new TramVisual(network);
            var asset=Resources.Load<TextAsset>(StopsResource);
            if(asset)
            {
                try { var c=JsonUtility.FromJson<StopCatalog>(asset.text); if(c?.version==1&&c.stops!=null)catalog=c; }
                catch(ArgumentException error) { Debug.LogWarning("Остановки трамвая: "+error.Message); }
            }
            // Manually inserted curves are appended to the asset. Follow the
            // directed service through them instead of relying on array order.
            if(catalog!=null && network.HasRoute(TramNetwork.KemerovoRoute))
            {
                routeDirections=new int[network.edges.Count];
                Array.Fill(routeDirections,-1);
                var exits=new Dictionary<int,int>();
                for(int i=0;i<network.edges.Count;i++)
                    if(network.edges[i].route==TramNetwork.KemerovoRoute)
                        exits.TryAdd(network.edges[i].a,i);
                int edge=catalog.outboundStart, direction=0;
                while((uint)edge<(uint)routeDirections.Length && routeDirections[edge]<0)
                {
                    if(edge==catalog.returnStart)direction=1;
                    routeDirections[edge]=direction;
                    if(!exits.TryGetValue(network.edges[edge].b,out edge))break;
                }
            }
        }

        static float DistanceAtParameter(TramNetwork.Curve curve,float t)
        {
            float i=Mathf.Clamp01(t)*(curve.distances.Length-1);
            int a=Mathf.FloorToInt(i),b=Mathf.Min(a+1,curve.distances.Length-1);
            return Mathf.Lerp(curve.distances[a],curve.distances[b],i-a);
        }
        bool DirectionMatches(int edge,int direction)
        {
            if(source.edges[edge].route==TramNetwork.SouthernCounterLoop)return direction<0||direction==SouthernLoopDirection;
            if(direction==SouthernLoopDirection)return false;
            if(direction<0||catalog==null)return true;
            if(routeDirections!=null)return routeDirections[edge]==direction;
            if(edge<catalog.outboundStart||edge>=catalog.endExclusive)return false;
            return direction==0 ? edge<catalog.returnStart : edge>=catalog.returnStart;
        }
        // Exact world curve nearest, not a stop-to-road or straight-chord approximation.
        public bool FindNearestRoute(Vector3 world,int direction,out int index,out float parameter)
        {
            index=-1;parameter=0;if(!source)return false;
            float best=float.PositiveInfinity;
            bool route=counterStart>=0||source.HasRoute(TramNetwork.KemerovoRoute);
            for(int i=0;i<source.edges.Count;i++)
            {
                var e=source.edges[i];if(route&&(e.route!=TramNetwork.KemerovoRoute&&e.route!=TramNetwork.SouthernCounterLoop||!DirectionMatches(i,direction)))continue;
                var a=source.nodes[e.a].point;var b=source.nodes[e.b].point;
                int n=Mathf.Clamp(Mathf.CeilToInt((e.from.magnitude+e.to.magnitude+Vector3.Distance(a+e.from,b+e.to))/2),8,160);
                Vector3 p=a;
                for(int j=1;j<=n;j++)
                {
                    var q=source.Point(e,(float)j/n);
                    var d=new Vector2(q.x-p.x,q.z-p.z);var w=new Vector2(world.x-p.x,world.z-p.z);
                    float v=Mathf.Clamp01(Vector2.Dot(w,d)/Mathf.Max(.000001f,d.sqrMagnitude));
                    float err=(w-d*v).sqrMagnitude;
                    if(err<best){best=err;index=i;parameter=(j-1+v)/n;}
                    p=q;
                }
            }
            return index>=0;
        }
        float ApproxLength(int edge,float parameter=1)
        {
            var e=source.edges[edge];float length=0;
            var p=source.nodes[e.a].point;
            for(int i=1;i<=16;i++){var q=source.Point(e,parameter*i/16f);length+=Vector3.Distance(p,q);p=q;}
            return length;
        }
        int Previous(int edge)
        {
            var e=source.edges[edge];int best=-1;
            for(int i=0;i<source.edges.Count;i++)
            {
                var p=source.edges[i];if(p.b!=e.a||p.route!=e.route)continue;
                // Prefer the continuation of the chosen directed route at a branch.
                if(best<0||source.Next(p.b)==edge)best=i;
            }
            return best;
        }
        public static void SelectNativeRoute(TramNetwork map,int route)
        {
            // Changes affect only the temporary driving clone. A native route edge
            // is preferred at a shared switch; editor/network asset is untouched.
            var first=new Dictionary<int,int>();
            for(int i=0;i<map.edges.Count;i++)
            {
                var e=map.edges[i];
                if(!first.TryGetValue(e.a,out int f)){first[e.a]=i;if(e.route==route)map.nodes[e.a].second=false;}
                else if(e.route==route&&map.edges[f].route!=route)map.nodes[e.a].second=true;
            }
        }
        public static void RestoreConfiguredSwitchDefaults(TramNetwork map,TramNetwork authored)
        {
            // The picker chooses the directed track for initial placement, not the
            // route at every upcoming junction. The two configured turnout defaults
            // therefore survive boarding. A/D subsequently changes only the clone.
            for(int i=0;i<map.nodes.Count&&i<authored.nodes.Count;i++)
                if(authored.nodes[i].configuredSwitchDefault)
                    map.nodes[i].second=authored.nodes[i].second;
        }
        public bool BoardStop(int index)
        {
            var stop=StopAt(index);return stop!=null&&BoardNearest(stop.Position,stop.direction);
        }
        public bool BoardNearest(Vector3 world,int direction=-1)
        {
            if(Journey!=null||!FindNearestRoute(world,direction,out int edge,out float t))return false;
            int start=edge;float before=ApproxLength(edge,t);
            var seen=new HashSet<int>{edge};
            // The body centre should sit at exactly the selected point. Begin far
            // enough before it to retain a valid 13m trail for both bogies.
            while(before<TramJourney.Length*.5f+.5f)
            {
                int prev=Previous(start);if(prev<0||!seen.Add(prev))break;
                before+=ApproxLength(prev);start=prev;
            }
            return Begin(start,edge,t);
        }
        // Existing editor/QA entry API remains the ordinary edge-start entry.
        public bool Enter(int index) => Begin(index,-1,0);
        bool Begin(int index,int target,float parameter)
        {
            if(Journey!=null||!source||!view||index<0||index>=source.edges.Count)return false;
            if(picker)ClosePicker();
            var map=Instantiate(source);
            try
            {
                int route=source.edges[target>=0?target:index].route;
                if(target>=0&&(route==TramNetwork.KemerovoRoute||route==TramNetwork.SouthernCounterLoop))SelectNativeRoute(map,route);
                var journey=new TramJourney(map,index);
                if(target>=0)
                {
                    float dist=0;int e=index;var seen=new HashSet<int>();
                    while(e!=target&&e>=0&&seen.Add(e))
                    { dist+=journey.curves[e].Length;e=map.Next(map.edges[e].b); }
                    if(e!=target)throw new ArgumentException("Не удалось выбрать непрерывное направление.");
                    float desired=dist+DistanceAtParameter(journey.curves[target],parameter)+TramJourney.Length*.5f;
                    journey.Advance(Mathf.Max(0,desired-TramJourney.Length));
                }
                RestoreConfiguredSwitchDefaults(map,source);
                Journey=journey;
            }
            catch(ArgumentException error) { Destroy(map); Notice(error.Message); return false; }
            oldPosition=view.transform.position;oldRotation=view.transform.rotation;
            flight=view.GetComponent<CityFlight>();entryFrame=Time.frameCount;
            walker=FindFirstObjectByType<CityThirdPerson>();
            flying=flight&&flight.enabled;walking=walker&&walker.enabled;
            oldCursor=Cursor.lockState;oldCursorVisible=Cursor.visible;
            if(flying)flight.enabled=false;
            if(walking)walker.gameObject.SetActive(false);
            Cursor.lockState=CursorLockMode.None;Cursor.visible=true;
            Mode=SpeedMode.Normal80;cabin=false;ResetOrbit();
            vehicle=new GameObject("Испытательный трамвай");
            car=new TramCar(rails,vehicle.transform);car.Pose(Journey);Follow();
            return true;
        }

        public void Leave()
        {
            if(physicsWorld&&physicsInterest!=0)physicsWorld.UnregisterPhysicsInterest(physicsInterest);
            physicsInterest=0;
            if(Journey==null)return;
            StopOrbit();Destroy(Journey.map);Journey=null;Destroy(vehicle);Mode=SpeedMode.Normal80;
            if(view)view.transform.SetPositionAndRotation(oldPosition,oldRotation);
            if(flying&&flight)flight.enabled=true;
            if(walking&&walker)walker.gameObject.SetActive(true);
            Cursor.lockState=oldCursor;Cursor.visible=oldCursorVisible;
        }
        void OpenPicker()
        {
            picker=true;pickerScroll=Vector2.zero;
            pickerFlight=view.GetComponent<CityFlight>();pickerWalker=FindFirstObjectByType<CityThirdPerson>();
            pickerFlying=pickerFlight&&pickerFlight.enabled;pickerWalking=pickerWalker&&pickerWalker.enabled;
            pickerCursor=Cursor.lockState;pickerCursorVisible=Cursor.visible;
            if(pickerFlying)pickerFlight.enabled=false;
            if(pickerWalking)pickerWalker.enabled=false;
            // Picker is an explicit stationary spectator, not an unknown
            // detached camera that would temporarily reactivate all colliders.
            if(physicsWorld&&view&&Application.isPlaying)
            {
                pickerPhysicsInterest=physicsWorld.RegisterPhysicsInterest(view.transform,128f,0f,0f,false);
                physicsWorld.PreparePhysicsInterest(pickerPhysicsInterest,view.transform.position,0f);
            }
            Cursor.lockState=CursorLockMode.None;Cursor.visible=true;
        }
        void ClosePicker()
        {
            if(!picker)return;picker=false;
            if(physicsWorld&&pickerPhysicsInterest!=0)physicsWorld.UnregisterPhysicsInterest(pickerPhysicsInterest);
            pickerPhysicsInterest=0;
            if(pickerFlying&&pickerFlight)pickerFlight.enabled=true;
            if(pickerWalking&&pickerWalker)pickerWalker.enabled=true;
            Cursor.lockState=pickerCursor;Cursor.visible=pickerCursorVisible;
        }
        void Notice(string text){message=text;until=Time.unscaledTime+3;}
        public void SetTestMode(bool enabled)=>SetSpeedMode(enabled?SpeedMode.Test300:SpeedMode.Normal80);
        public void CycleSpeedMode()=>SetSpeedMode(NextSpeedMode);
        public void SetSpeedMode(SpeedMode mode)
        {
            if(Journey==null||!Enum.IsDefined(typeof(SpeedMode),mode))return;
            Mode=mode;
            // Instant speed limiting when stepping down is intentional for the editor/debug vehicle.
            // Never retain 1000 km/h while the ordinary physical-driving cap is active.
            Journey.speed=Mathf.Min(Journey.speed,CurrentMaxSpeed);
            PrepareStaticPhysics();
        }
        // Test acceleration is deliberately separate from real tram physics. Uphill/downhill,
        // throttle, reverse and braking for the ordinary 80 km/h mode still use Journey.Tick.
        public void StepControls(float dt,bool throttle,bool brake,bool emergency)
        {
            if(Journey==null||dt<=0||float.IsNaN(dt)||float.IsInfinity(dt))return;
            // Every debug step is at most 4m even at the 1000 limit. Advance follows the directed
            // route through every intermediate node, including loops, not a world-space teleport.
            // The bounded frame interval avoids a catch-up leap after an unusually long editor stall.
            float elapsed=Mathf.Min(dt,TestMode ? .5f : .2f);
            // Every possible next spline pose is within this conservative
            // swept XZ disk (bounded elapsed * speed + body + camera reach).
            // Before stepping, require the ordinary ground/near collider cells.
            if(car!=null&&!PrepareStaticPhysics(car.body.position,
                Mathf.Max(64f,CurrentMaxSpeed*elapsed+TramJourney.Length+44f)))return;
            float maxStep=Mathf.Min(.02f,4f/CurrentMaxSpeed);
            int steps=Mathf.Max(1,Mathf.CeilToInt(elapsed/maxStep));
            float step=elapsed/steps;
            for(int i=0;i<steps;i++)
            {
                if(!TestMode){Journey.Tick(step,throttle,brake,emergency);continue;}
                bool express=Mode==SpeedMode.Test1000;
                // The test gears intentionally accelerate/brake much harder: useful for inspecting
                // a 24km map, never imposed on the normal player or the usual driving model.
                float accel=emergency?(express?-160f:-48f):brake?(express?-70f:-22f):
                    throttle?(express?35f-Journey.speed*.025f:14f-Journey.speed*.02f):(express?-.8f:-.35f);
                Journey.speed=Mathf.Clamp(Journey.speed+accel*step,0,CurrentMaxSpeed);
                float delta=(Journey.reverse?-1:1)*Journey.speed*step;
                Journey.Advance(delta);
                if(Mathf.Abs(Journey.LastMove-delta)>.0001f){Journey.speed=0;break;}
            }
            if(car!=null)
            {
                // Exactly the centre used by TramCar.Pose, before camera or
                // physics queries at the new pose, without changing Journey.
                var next=(Journey.Behind(2.35f-.82f)+Journey.Behind(2.35f+.82f)+
                    Journey.Behind(10.65f-.82f)+Journey.Behind(10.65f+.82f))*.25f;
                if(PrepareStaticPhysics(next,64f))car.Pose(Journey);
            }
        }
        public void SetCabin(bool value){cabin=value;StopOrbit();if(Journey!=null)Follow();}
        public void SetThirdPersonOrbit(float yaw,float pitch,float distance)
        {
            orbitYaw=Mathf.Repeat(yaw+180f,360f)-180f;
            orbitPitch=Mathf.Clamp(pitch,5f,82f);orbitDistance=Mathf.Clamp(distance,7f,44f);
            if(Journey!=null&&!cabin)Follow();
        }
        void ResetOrbit(){orbitYaw=-12f;orbitPitch=19f;orbitDistance=18f;}
        void StopOrbit(){if(!orbitDragging)return;orbitDragging=false;Cursor.lockState=CursorLockMode.None;Cursor.visible=true;}
        void ReadOrbit()
        {
            // Reverse cabin requests preserve the third-person fallback.
            if(cabin&&!Journey.reverse){StopOrbit();return;}
            if(Input.GetMouseButtonDown(1)){orbitDragging=true;Cursor.lockState=CursorLockMode.Locked;Cursor.visible=false;}
            if(Input.GetMouseButtonUp(1)||Input.GetKeyDown(KeyCode.Escape))StopOrbit();
            if(orbitDragging){orbitYaw+=Input.GetAxisRaw("Mouse X")*2.7f;orbitPitch=Mathf.Clamp(orbitPitch-Input.GetAxisRaw("Mouse Y")*2.5f,5f,82f);}
            float wheel=Input.mouseScrollDelta.y;if(Mathf.Abs(wheel)>.001f)orbitDistance=Mathf.Clamp(orbitDistance-wheel*2.2f,7f,44f);
            if(Input.GetKeyDown(KeyCode.Home))ResetOrbit();
        }
        void Update()
        {
            if(!view||!source)return;
            if(!initialized)
            {
                initialized=true;
#if UNITY_EDITOR
                int index=UnityEditor.SessionState.GetInt(PlayKey,-1);UnityEditor.SessionState.EraseInt(PlayKey);
                if(index>=0)Enter(index);
#endif
            }
            if(Input.GetKeyDown(KeyCode.T))
            {
                if(Journey!=null)Leave();else if(picker)ClosePicker();else OpenPicker();return;
            }
            if(picker){if(Input.GetKeyDown(KeyCode.Escape))ClosePicker();return;}
            if(Journey==null)return;
            if(Input.GetKeyDown(KeyCode.C))SetCabin(!cabin);
            if(Input.GetKeyDown(KeyCode.F))CycleSpeedMode();
            if(Input.GetKeyDown(KeyCode.R))
            {
                if(Journey.speed<.02f)Journey.reverse=!Journey.reverse;
                else Notice("Остановитесь для реверса");
            }
            if(Input.GetKeyDown(KeyCode.A)||Input.GetKeyDown(KeyCode.D))
            {
                int node=Journey.SwitchAhead(out _);
                if(Journey.reverse)Notice("Реверс по пройденному пути");
                else if(node<0)Notice("Нет стрелки в пределах 250 м");
                else if(!Journey.Choose(node,Input.GetKeyDown(KeyCode.D)))Notice("Стрелка занята");
            }
            ReadOrbit();StepControls(Time.deltaTime,Input.GetKey(KeyCode.W),Input.GetKey(KeyCode.S),Input.GetKey(KeyCode.Space));
        }
        bool PrepareStaticPhysics() => car==null||PrepareStaticPhysics(car.body.position,64f);
        bool PrepareStaticPhysics(Vector3 target,float sweptRadius)
        {
            // Journey remains spline-driven. The world needs the actual body
            // (including the 44m external camera's collision reach), not a
            // detached orbit camera or a different tram speed model.
            if(!Application.isPlaying||car==null||Journey==null||!physicsWorld)return true;
            if(!physicsWorld.HasPhysicsInterest(physicsInterest))
                physicsInterest=physicsWorld.RegisterPhysicsInterest(car.body,128f,CurrentMaxSpeed,0f,true);
            return physicsInterest!=0&&physicsWorld.PreparePhysicsInterest(physicsInterest,target,CurrentMaxSpeed,sweptRadius);
        }
        void Follow()
        {
            if(car==null||Journey==null||!view)return;
            if(!PrepareStaticPhysics())return;
            var body=car.body;float sign=Journey.reverse?-1:1;
            if(cabin&&sign>0)view.transform.SetPositionAndRotation(body.TransformPoint(-.43f,2.1f,5.25f),body.rotation);
            else
            {
                var pivot=body.TransformPoint(0,1.3f,sign*3f);
                var forward=Vector3.ProjectOnPlane(body.forward*sign,Vector3.up).normalized;
                if(forward.sqrMagnitude<.1f)forward=Vector3.forward;
                var rotation=Quaternion.LookRotation(forward,Vector3.up)*Quaternion.Euler(orbitPitch,orbitYaw,0);
                var back=-(rotation*Vector3.forward);float distance=orbitDistance;
                if(vehicle)distance=CityCameraCollision.Distance(pivot,.18f,back,distance,2.5f,.22f,vehicle.transform,ref cameraHits);
                view.transform.SetPositionAndRotation(pivot+back*distance,rotation);
            }
        }
        void LateUpdate()
        {
            if(Journey!=null)
            {
                if(Time.frameCount==entryFrame&&!walker&&FindFirstObjectByType<CityThirdPerson>() is CityThirdPerson late)
                {
                    walker=late;walking=walker.enabled;oldPosition=view.transform.position;oldRotation=view.transform.rotation;
                    flying=false;oldCursor=Cursor.lockState;oldCursorVisible=Cursor.visible;
                    walker.gameObject.SetActive(false);Cursor.lockState=CursorLockMode.None;Cursor.visible=true;
                }
                Follow();
            }
            if(view)rails?.Draw(view);
        }
        void OnGUI()
        {
            if(!source||!view)return;
            float scale=Mathf.Clamp(Screen.width/1600f,.85f,2);var matrix=GUI.matrix;
            GUI.matrix=Matrix4x4.Scale(new Vector3(scale,scale,1));
            try{DrawControls(scale);}finally{GUI.matrix=matrix;}
        }
        void DrawPicker(float scale)
        {
            float w=Mathf.Min(500f,Screen.width/scale-24),h=Mathf.Clamp(Screen.height/scale-35,260f,530f);
            var panel=new Rect(12,12,w,h);GUI.Box(panel,"ВЫБОР СТАРТА ТРАМВАЯ №10");
            int dir=GUI.Toolbar(new Rect(panel.x+10,panel.y+28,w-20,28),selectedDirection,counterStart>=0?AllDirections:MainDirections);
            if(dir!=selectedDirection){selectedDirection=dir;pickerScroll=Vector2.zero;}
            if(GUI.Button(new Rect(panel.x+10,panel.y+63,w-20,30),"Начать у ближайших путей в этом направлении"))
            {var point=view.transform.position;if(BoardNearest(point,selectedDirection))return;Notice("Не найдено непрерывного пути");}
            if(GUI.Button(new Rect(panel.x+10,panel.y+99,(w-26)*.5f,28),selectedDirection==SouthernLoopDirection?"Начало кольца":"Начало маршрута")) {if(Enter(selectedDirection==SouthernLoopDirection?counterStart:source.start))return;}
            if(GUI.Button(new Rect(panel.x+16+(w-26)*.5f,panel.y+99,(w-26)*.5f,28),"Отмена (T / Esc)")){ClosePicker();return;}
            int count=0;for(int i=0;i<StopCount;i++)if(StopAt(i).direction==selectedDirection)count++;
            var bounds=new Rect(panel.x+10,panel.y+134,w-20,h-170);var content=new Rect(0,0,bounds.width-18,Mathf.Max(bounds.height,count*30+4));
            pickerScroll=GUI.BeginScrollView(bounds,pickerScroll,content);
            int k=0,chosen=-1;
            for(int i=0;i<StopCount;i++)
            {
                var stop=StopAt(i);if(stop.direction!=selectedDirection)continue;
                if(GUI.Button(new Rect(0,k++*30,content.width,27),stop.name))chosen=i;
            }
            if(count==0)GUI.Label(new Rect(0,0,content.width,28),selectedDirection==SouthernLoopDirection?"Встречное кольцо: стартуй с начала или с ближайшей точки.":"Остановки недоступны; выбери ближайшие пути.");
            GUI.EndScrollView();
            if(chosen>=0&&BoardStop(chosen))return;
            GUI.Label(new Rect(panel.x+12,panel.y+h-29,w-24,24),Time.unscaledTime<until?message:"Выберите остановку или положение на карте.");
        }
        void DrawControls(float scale)
        {
            if(picker){DrawPicker(scale);return;}
            if(Journey==null)
            {
                GUI.Box(new Rect(12,12,370,26),Time.unscaledTime<until?message:"T   •   Выбор старта / управление трамваем");return;
            }
            hud.Update(Journey,Mode,Time.unscaledTime<until,message);
            GUI.Box(new Rect(14,14,520,174),hud.Title);
            GUI.Label(new Rect(28,38,494,132),hud.Label);
            if(GUI.Button(new Rect(360,148,162,28),hud.Button))CycleSpeedMode();
        }
        void OnDestroy(){ClosePicker();Leave();rails?.Dispose();}
    }
}
