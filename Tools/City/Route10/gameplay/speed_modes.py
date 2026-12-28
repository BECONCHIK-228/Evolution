#!/usr/bin/env python3
'''Scoped three-level debug speed selector for the existing native TramDriver. No scene/network edits.'''
from pathlib import Path
import argparse,hashlib
BASE='848feb4bb91b74a49804c0527960351d6abc7dd256442a7f8c6baf95a53acb91'

def patch(s):
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b)
 rep('''        public const float NormalMaxSpeed = 22.22f;
        public const float TestMaxSpeed = 200f / 3.6f;''','''        public const float NormalMaxSpeed = 22.22f;
        public const float Test300MaxSpeed = 300f / 3.6f;
        public const float Test1000MaxSpeed = 1000f / 3.6f;
        // Compatibility: the former boolean entry point selects the first debug speed.
        public const float TestMaxSpeed = Test300MaxSpeed;
        public enum SpeedMode { Normal80=80, Test300=300, Test1000=1000 }''')
 rep('''        public bool TestMode { get; private set; }''','''        public SpeedMode Mode { get; private set; }=SpeedMode.Normal80;
        public bool TestMode => Mode!=SpeedMode.Normal80;
        public int SpeedLimitKmh => (int)Mode;
        public float CurrentMaxSpeed => Mode switch
        {
            SpeedMode.Test300=>Test300MaxSpeed,
            SpeedMode.Test1000=>Test1000MaxSpeed,
            _=>NormalMaxSpeed
        };
        public SpeedMode NextSpeedMode => Mode switch
        {
            SpeedMode.Normal80=>SpeedMode.Test300,
            SpeedMode.Test300=>SpeedMode.Test1000,
            _=>SpeedMode.Normal80
        };''')
 rep('''            TestMode=false;cabin=false;ResetOrbit();''','''            Mode=SpeedMode.Normal80;cabin=false;ResetOrbit();''')
 rep('''            StopOrbit();Destroy(Journey.map);Journey=null;Destroy(vehicle);TestMode=false;''','''            StopOrbit();Destroy(Journey.map);Journey=null;Destroy(vehicle);Mode=SpeedMode.Normal80;''')
 rep('''        public void SetTestMode(bool enabled)
        {
            if(Journey==null)return;
            TestMode=enabled;
            if(!enabled)Journey.speed=Mathf.Min(Journey.speed,NormalMaxSpeed);
            Notice(enabled?"Тестовый режим: до 200 км/ч":"Обычный режим: до 80 км/ч");
        }
        // Test acceleration is deliberately a separate in-game inspection mode.
        // Normal driving, braking, reverse and editable native curves are unchanged.
        public void StepControls(float dt,bool throttle,bool brake,bool emergency)
        {
            if(Journey==null||dt<=0)return;
            for(float left=Mathf.Min(dt,.2f);left>0;left-=.02f)
            {
                float step=Mathf.Min(.02f,left);
                if(!TestMode){Journey.Tick(step,throttle,brake,emergency);continue;}
                float accel=emergency?-28f:brake?-12f:throttle?9f-Journey.speed*.015f:-.35f;
                Journey.speed=Mathf.Clamp(Journey.speed+accel*step,0,TestMaxSpeed);
                float delta=(Journey.reverse?-1:1)*Journey.speed*step;
                Journey.Advance(delta);
                if(Mathf.Abs(Journey.LastMove-delta)>.0001f)Journey.speed=0;
            }
            car?.Pose(Journey);
        }''','''        public void SetTestMode(bool enabled)=>SetSpeedMode(enabled?SpeedMode.Test300:SpeedMode.Normal80);
        public void CycleSpeedMode()=>SetSpeedMode(NextSpeedMode);
        public void SetSpeedMode(SpeedMode mode)
        {
            if(Journey==null||!Enum.IsDefined(typeof(SpeedMode),mode))return;
            Mode=mode;
            // Instant speed limiting when stepping down is intentional for the editor/debug vehicle.
            // Never retain 1000 km/h while the ordinary physical-driving cap is active.
            Journey.speed=Mathf.Min(Journey.speed,CurrentMaxSpeed);
            Notice(Mode==SpeedMode.Normal80?"Обычный режим: до 80 км/ч":$"Тестовый режим: до {SpeedLimitKmh} км/ч");
        }
        // Test acceleration is deliberately separate from real tram physics. Uphill/downhill,
        // throttle, reverse and braking for the ordinary 80 km/h mode still use Journey.Tick.
        public void StepControls(float dt,bool throttle,bool brake,bool emergency)
        {
            if(Journey==null||dt<=0||float.IsNaN(dt)||float.IsInfinity(dt))return;
            // Every debug step is at most 4m even at the 1000 limit. Advance follows the directed
            // route through every intermediate node, including loops, not a world-space teleport.
            // The bounded frame interval avoids a catch-up leap after an unusually long editor stall.
            float elapsed=Mathf.Min(dt,TestMode?.5f:.2f);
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
            car?.Pose(Journey);
        }''')
 # Spacing removes visual ambiguity between the conditional and C# null-conditional operator.
 s=s.replace('Mathf.Min(dt,TestMode?.5f:.2f)','Mathf.Min(dt,TestMode ? .5f : .2f)')
 rep('''            if(Input.GetKeyDown(KeyCode.F))SetTestMode(!TestMode);''','''            if(Input.GetKeyDown(KeyCode.F))CycleSpeedMode();''')
 rep('''            GUI.Box(new Rect(14,14,520,166),"ТРАМВАЙ   /   "+(Journey.reverse?"РЕВЕРС":"ВПЕРЁД")+(TestMode?"   •   ТЕСТ 200":""));''','''            GUI.Box(new Rect(14,14,520,174),"ТРАМВАЙ   /   "+(Journey.reverse?"РЕВЕРС":"ВПЕРЁД")+(TestMode?$"   •   ТЕСТ {SpeedLimitKmh}":"   •   80 КМ/Ч"));''')
 rep('''A / D стрелка   C камера   T выйти   F тест 200''','''A / D стрелка   C камера   T выйти   F 80 / 300 / 1000''')
 rep('''            if(GUI.Button(new Rect(395,142,127,28),TestMode?"Обычный (F)":"Тест 200 (F)"))SetTestMode(!TestMode);''','''            if(GUI.Button(new Rect(360,148,162,28),$"Режим {(int)NextSpeedMode} (F)"))CycleSpeedMode();''')
 return s

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();raw=a.source.read_bytes();assert hashlib.sha256(raw).hexdigest()==BASE,'Wrong baseline TramDriver.cs';a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(patch(raw.decode()));print(hashlib.sha256(a.output.read_bytes()).hexdigest())
