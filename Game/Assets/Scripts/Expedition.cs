using UnityEngine;
using UnityEngine.SceneManagement;

namespace Panos
{
    public sealed class Expedition : MonoBehaviour
    {
        private Walker player;
        private StreetLife streetLife;
        private SummerWeather weather;
        private DistrictData district;
        private Texture2D atlas;
        private bool mapOpen = true;
        private int current;
        private GUIStyle label;
        private readonly Color amber = new Color(1,.74f,.38f);
        private readonly Color teal = new Color(.42f,.86f,.76f);
        private readonly Color slate = new Color(.07f,.115f,.15f,.97f);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartGame()
        {
            if (SceneManager.GetActiveScene().name=="Rudnichny")
                new GameObject("pAnos evolution").AddComponent<Expedition>();
        }

        void Awake()
        {
            Application.targetFrameRate=60;
            district=gameObject.AddComponent<District>().Load();
            atlas=Resources.Load<Texture2D>("Atlas");
            Camera cam=new GameObject("Third Person").AddComponent<Camera>();
            cam.tag="MainCamera";
            cam.nearClipPlane=.16f;
            cam.farClipPlane=900;
            cam.fieldOfView=63;
            cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new Color(.76f,.84f,.86f);
            var sun=new GameObject("July · 18:00").AddComponent<Light>();
            sun.type=LightType.Directional;
            sun.transform.rotation=Quaternion.Euler(36,-49,0);
            sun.color=new Color(1,.92f,.77f);
            sun.intensity=1.35f;
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight=new Color(.67f,.72f,.81f);
            weather=gameObject.AddComponent<SummerWeather>();
            weather.Initialize(cam,sun,district);
            player=new GameObject("Local player").AddComponent<Walker>();
            player.gameObject.layer=2;
            player.Create(cam,district);
            player.Teleport(district.spawns[0]);
            streetLife=gameObject.AddComponent<StreetLife>();
            streetLife.Create(player.transform,cam,district);
            OpenMap(true);
        }

        void OpenMap(bool open)
        {
            mapOpen=open;
            Cursor.lockState=open?CursorLockMode.None:CursorLockMode.Locked;
            Cursor.visible=open;
        }
        void Travel(int index)
        {
            current=index;
            player.Teleport(district.spawns[index]);
            OpenMap(false);
        }
        void OnApplicationFocus(bool focus) { if (!focus) OpenMap(true); }
        void OnDisable() { OpenMap(true); }

        void Update()
        {
            for(int i=0;i<district.spawns.Length;i++)
                if(Input.GetKeyDown((KeyCode)((int)KeyCode.Alpha1+i))) { Travel(i); return; }
            if (mapOpen && Input.GetKeyDown(KeyCode.Q))
            {
#if UNITY_EDITOR
                UnityEditor.EditorApplication.isPlaying = false;
#else
                Application.Quit();
#endif
                return;
            }
            if (Input.GetKeyDown(KeyCode.M) || Input.GetKeyDown(KeyCode.Escape)) OpenMap(!mapOpen);
            else if(Input.GetKeyDown(KeyCode.R)) Travel(current);
            else if(mapOpen && Input.GetKeyDown(KeyCode.Return)) OpenMap(false);
            else if(!mapOpen) { player.Tick(); weather.Tick(Time.deltaTime); streetLife.Simulate(Mathf.Min(Time.deltaTime,.06f)); }
        }

        private string NearestLocation()
        {
            float radius=360f*360f;
            string name=null;
            foreach (var poi in district.spawns)
            {
                var delta=player.transform.position-new Vector3(poi.x,district.Height(poi.x,poi.z)+poi.lift,poi.z);
                if(delta.sqrMagnitude>=radius) continue;
                radius=delta.sqrMagnitude;
                name=poi.name;
            }
            foreach (var stop in district.stops)
            {
                var delta=player.transform.position-new Vector3(stop.x,district.Height(stop.x,stop.z),stop.z);
                if(delta.sqrMagnitude<23*23) return "Ост. "+stop.name;
            }
            return name;
        }

        void Box(Rect r,Color color)
        {
            GUI.color=color;
            GUI.DrawTexture(r,Texture2D.whiteTexture);
            GUI.color=Color.white;
        }

        void Print(float x,float y,string text,int size,Color color,bool bold=false)
        {
            label.fontSize=size;
            label.fontStyle=bold?FontStyle.Bold:FontStyle.Normal;
            label.normal.textColor=color;
            GUI.Label(new Rect(x,y,700,size+14),text,label);
        }

        bool Button(int id, string text, float y)
        {
            var r=new Rect(46,y,366,52);
            bool hover=r.Contains(Event.current.mousePosition);
            Box(r,hover?amber:new Color(.15f,.21f,.25f));
            Print(62,y+11,id==0?"↵":id.ToString("00"),19,hover?slate:amber,true);
            Print(110,y+11,text,19,hover?slate:Color.white);
            return GUI.Button(r,GUIContent.none,GUIStyle.none);
        }

        void OnGUI()
        {
            if(player==null) return;
            if(label==null) label=new GUIStyle(GUI.skin.label);
            float scale=Mathf.Min(Screen.width/1280f,Screen.height/780f);
            float ox=(Screen.width/scale-1280)/2,oy=(Screen.height/scale-780)/2;
            var old=GUI.matrix;
            GUI.matrix=Matrix4x4.TRS(new Vector3(ox*scale,oy*scale,0),Quaternion.identity,Vector3.one*scale);
            if(mapOpen)
            {
                Box(new Rect(-ox,-oy,1280+2*ox,780+2*oy),slate);
                Print(44,40,"pAnos evolution",33,amber,true);
                Print(46,114,"КЕМЕРОВО    /    0.0.2",16,teal,true);
                Print(44,148,"Рудничный район",33,Color.white,true);
                Print(46,201,"СВОБОДНАЯ ИГРА   ·   СОЛО   ·   12 × 12 КМ",16,teal);
                for(int i=0;i<district.spawns.Length;i++)
                    if(Button(i+1,district.spawns[i].name,244+56*i)) Travel(i);
                if(Button(0,"Продолжить прогулку",583)) OpenMap(false);
                Print(46,645,"WASD   Ходьба     Shift   Бег",17,Color.white);
                Print(46,671,"Пробел   Прыжок     Мышь   Обзор",17,Color.white);
                Print(46,696,"Q   Выход      F5   Погода      F6   Время",16,teal);
                Print(46,723,"© OpenStreetMap contributors · ODbL",15,teal);
                Print(46,745,"openstreetmap.org/copyright",14,teal);
                GUI.DrawTexture(new Rect(476,16,748,748),atlas);
                var p=player.transform.position;
                float px=476+748*(p.x-district.extent[0])/(district.extent[2]-district.extent[0]);
                float py=16+748*(district.extent[3]-p.z)/(district.extent[3]-district.extent[1]);
                Box(new Rect(px-5,py-5,10,10),slate);
                Box(new Rect(px-3,py-3,6,6),teal);
            }
            else
            {
                Box(new Rect(948,26,307,54),slate);
                Print(965,40,weather.Status,19,Color.white,true);
                var here=NearestLocation();
                if (here!=null)
                {
                    Box(new Rect(26,26,314,54),slate);
                    Print(42,40,here,19,amber,true);
                }
                Box(new Rect(26,701,554,52),slate);
                Print(42,714,"M   Карта      1–6   Переход      R   Вернуться к точке",18,Color.white);
            }
            GUI.matrix=old;
        }
    }
}
