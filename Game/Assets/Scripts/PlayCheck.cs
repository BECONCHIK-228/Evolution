#if UNITY_EDITOR
using System;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
namespace Panos
{
    // Activated only by the explicit batch check. Runs normal player code in Play Mode.
    [DefaultExecutionOrder(-200)]
    public sealed class PlayCheck : MonoBehaviour
    {
        private Walker pawn;
        private SummerWeather weather;
        private Camera view;
        private RenderTexture target;
        private DistrictData district;
        private int frame,shots,lastFrame;
        private Vector3 start;
        private float peak;
        private string folder;
        private int renders, clip=-1;
        private bool record;
        private const float StepTime=1f/60f;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            if(Array.IndexOf(Environment.GetCommandLineArgs(),"-panosReport")>=0)
                new GameObject("Play check").AddComponent<PlayCheck>();
        }
        void Start()
        {
            try
            {
                record=Array.IndexOf(Environment.GetCommandLineArgs(),"-recordWalk")>=0;
                view=Camera.main;
                pawn=FindFirstObjectByType<Walker>();
                weather=FindFirstObjectByType<SummerWeather>();
                var game=FindFirstObjectByType<Expedition>();
                game.enabled=false;
                district=JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
                target=new RenderTexture(1600,900,24,RenderTextureFormat.ARGB32);
                target.Create();
                view.targetTexture=target;
                folder=Path.GetFullPath(Path.Combine(Application.dataPath,"../../work/frames"));
                Directory.CreateDirectory(folder);
                RenderPipelineManager.endCameraRendering+=OnEndCamera;
                Debug.Log("CHECK Running on "+SystemInfo.graphicsDeviceName);
                Debug.Log($"CHECK pipeline {GraphicsSettings.currentRenderPipeline} / {QualitySettings.renderPipeline} / {Shader.globalRenderPipeline}");
                var mat=Shader.Find("Panos/Summer");Debug.Log($"CHECK shader {mat} {mat.isSupported}");

            } catch(Exception e){ Fail(e); }
        }
        void OnEndCamera(ScriptableRenderContext context,Camera cam)
        {
            if(cam==view)renders++;
        }
        void Fail(Exception ex){Debug.LogException(ex);enabled=false;EditorApplication.Exit(2);}
        static void Require(bool ok,string message){if(!ok)throw new Exception(message);}
        void Simulate(int steps,float forward,bool run=false)
        {
            for(int i=0;i<steps;i++)pawn.Step(0,forward,run,false,StepTime);
        }
        void Inspect()
        {
            foreach(var poi in district.spawns)
            {
                pawn.Teleport(poi);Simulate(40,0);
                Require(pawn.GetComponent<CharacterController>().isGrounded,"No ground at "+poi.name);
                Require(Mathf.Abs(pawn.transform.position.y-district.Height(poi.x,poi.z)-poi.lift)<.25f,
                    "Incorrect road level at "+poi.name);
                Debug.Log("CHECK Ground "+poi.name+" y="+pawn.transform.position.y);
            }
            // Run along the six-lane crossing, then across the central tram reservation.
            pawn.Teleport(new PointOfInterest{x=-2012.38f,z=-2258.64f,lift=6.4f,yaw=26.51f});
            Simulate(30,0);
            Simulate(5800,1,true);
            Require(pawn.transform.position.z>-1695 && pawn.transform.position.y>6.4f &&
                pawn.GetComponent<CharacterController>().isGrounded,"Kuznetsky longitudinal run");
            pawn.Teleport(new PointOfInterest{x=-1890,z=-1959,lift=6.4f,yaw=116.51f});
            Simulate(30,0);
            Simulate(251,1,true);
            Require(pawn.transform.position.x>-1869 && pawn.transform.position.y>6.4f &&
                pawn.GetComponent<CharacterController>().isGrounded,"Kuznetsky transverse run");
            Debug.Log("CHECK Kuznetsky shared deck, length and width");
            foreach(var crossing in new[]{new Vector2(1338.27f,-1014.95f),new Vector2(1349.15f,-1013.68f),
                new Vector2(1416.21f,-1822.58f),new Vector2(1425.13f,-1822.64f),new Vector2(5765.66f,954.14f)})
            {
                float y=district.Height(crossing.x,crossing.y);
                var p=new Vector3(crossing.x,y,crossing.y);
                Require(Physics.Raycast(p+Vector3.up*8,Vector3.down,out var deck,2,1) &&
                    Mathf.Abs(deck.point.y-y-6.5f)<.03f,"Missing upper road "+crossing);
                Require(Physics.Raycast(p+Vector3.up*5,Vector3.down,out var lowerRoad,5.2f,1) &&
                    Mathf.Abs(lowerRoad.point.y-y)<.03f,"Blocked lower road "+crossing);
                Debug.Log("CHECK Crossing "+crossing);
            }
            foreach(var edge in new[]{new Vector2(-5400,0),new Vector2(5400,0),new Vector2(0,6600),new Vector2(0,-3900)})
            {
                pawn.Teleport(new PointOfInterest{x=edge.x,z=edge.y});
                Simulate(40,0);
                Require(pawn.GetComponent<CharacterController>().isGrounded &&
                    Mathf.Abs(pawn.transform.position.y-district.Height(edge.x,edge.y))<.2f,"Expansion "+edge);
                Debug.Log("CHECK Expansion "+edge+" y="+pawn.transform.position.y);
            }
            int probes=0;
            for(int k=0;k<district.patches.Length;k++)
            {
                if(district.patches[k]<0)continue;
                int width=(int)((district.extent[2]-district.extent[0])/district.step);
                float x=district.extent[0]+(k%width+.42f)*district.step;
                float z=district.extent[1]+(k/width+.61f)*district.step;
                float y=district.Height(x,z);
                Require(Physics.Raycast(new Vector3(x,y+.4f,z),Vector3.down,out var hit,.8f,1)
                    && Mathf.Abs(hit.point.y-y)<.01f,"Local relief "+x+" "+z);
                probes++;
            }
            Require(probes>0,"No detail patches");
            Debug.Log("CHECK Local relief "+probes);
            pawn.Teleport(new PointOfInterest{x=-500,z=-2526,yaw=180});
            Simulate(40,0);
            Simulate(405,1,true);
            float shore=pawn.transform.position.y;
            Require(shore < -6.45f && shore > -7.45f, "Beach descent "+shore);
            Simulate(450,-1,true);
            Require(Mathf.Abs(pawn.transform.position.y)<.2f && pawn.transform.position.z>-2529,
                "Beach return "+pawn.transform.position);
            Debug.Log("CHECK Beach descent "+shore+" m and return");
            pawn.Teleport(new PointOfInterest{x=5400,z=-660});
            Simulate(40,0);
            float foot=pawn.transform.position.y;
            Simulate(150,1,true);
            float rise=pawn.transform.position.y-foot;
            Simulate(180,-1,true);
            Require(rise>1 && pawn.transform.position.y<foot+1 && pawn.GetComponent<CharacterController>().isGrounded,
                "Slope traversal "+rise+" return "+(pawn.transform.position.y-foot));
            Debug.Log("CHECK Slope rise "+rise+" m, returned downhill");
            pawn.Teleport(district.spawns[0]);Simulate(40,0);
            start=pawn.transform.position;
            Simulate(90,1,true);
            float run=Vector3.Distance(start,pawn.transform.position);
            Require(run>7 && run<10,"Bad running distance "+run);
            Vector3 brake=pawn.transform.position;
            Simulate(36,0);
            float braking=Vector3.Distance(brake,pawn.transform.position);
            Require(braking>0 && braking<1.6f,"Bad braking "+braking);
            float ground=pawn.transform.position.y;
            for(int i=0;i<65;i++)
            {
                pawn.Step(0,0,false,i==0,StepTime);
                peak=Mathf.Max(peak,pawn.transform.position.y-ground);
            }
            Require(peak>.67f && peak<1.15f && pawn.GetComponent<CharacterController>().isGrounded,"Jump or landing "+peak);
            Debug.Log($"CHECK Run {run:F2} m / 1.5 s, stop {braking:F2} m, jump {peak:F2} m");
            // Find an actual vertical building face using a ray from the avenue.
            bool hitWall=false;
            for(int i=0;i<72 && !hitWall;i++)
            {
                float heading=i*5;
                Vector3 dir=Quaternion.Euler(0,heading,0)*Vector3.forward;
                if(!Physics.Raycast(start+Vector3.up*1.35f,dir,out var h,130,1) || Mathf.Abs(h.normal.y)>.2f)continue;
                if(!Physics.Raycast(h.point+Vector3.up*3-dir,dir, out var upper,1.3f,1))continue;
                Vector3 off=h.point+h.normal*3;
                pawn.Teleport(new PointOfInterest{x=off.x,z=off.z,yaw=Quaternion.LookRotation(-h.normal).eulerAngles.y});
                Simulate(35,0);Simulate(90,1,true);
                float left=Vector3.Dot(pawn.transform.position-h.point,h.normal);
                Require(left>.12f && left<.8f,"Failed wall test "+left);
                Debug.Log("CHECK Wall contact "+left.ToString("F2")+" m");hitWall=true;
            }
            Require(hitWall,"No building wall to check.");
        }
        void Aim(int i)
        {
            weather.Preset(i==3?1:i==4?2:0,(i==2 || i==27)?22.5f:i==3?19.9f:16.5f);
            pawn.Teleport(district.spawns[0]);
            Simulate(26,0);
            if(i==0){Simulate(36,1);return;}
            if(i==1)view.transform.SetPositionAndRotation(new Vector3(1517,4.35f,1828),Quaternion.Euler(3,30,0));
            if(i==2)view.transform.SetPositionAndRotation(new Vector3(579,9,1222),Quaternion.Euler(6,28,0));
            if(i==3)view.transform.SetPositionAndRotation(new Vector3(1494,2.1f,1790),Quaternion.Euler(1,213,0));
            if(i==4)view.transform.SetPositionAndRotation(new Vector3(-1828,21,-1891),Quaternion.Euler(9,208,0));
            if(i==5)view.transform.SetPositionAndRotation(new Vector3(1748,66,-2600),Quaternion.Euler(21,314,0));
            if(i==6)view.transform.SetPositionAndRotation(new Vector3(1481,1.7f,1757),Quaternion.Euler(0,318,0));
            if(i==7)view.transform.SetPositionAndRotation(new Vector3(621,17,1292),Quaternion.Euler(7,28,0));
            if(i==8)view.transform.SetPositionAndRotation(new Vector3(1350,16,3851),Quaternion.Euler(11,28,0));
            if(i==9)view.transform.SetPositionAndRotation(new Vector3(-1205,17,3752),Quaternion.Euler(12,40,0));
            if(i==10)view.transform.SetPositionAndRotation(new Vector3(0,95,6600),Quaternion.Euler(18,158,0));
            if(i==11)view.transform.SetPositionAndRotation(new Vector3(60,85,-3880),Quaternion.Euler(21,8,0));
            if(i==12)view.transform.SetPositionAndRotation(new Vector3(5230,68,-1030),Quaternion.Euler(6,23,0));
            if(i==13)view.transform.SetPositionAndRotation(new Vector3(5400,21,-480),Quaternion.Euler(12,251,0));
            if(i==14)view.transform.SetPositionAndRotation(new Vector3(5100,3,-953),Quaternion.Euler(19,111,0));
            if(i==15)view.transform.SetPositionAndRotation(new Vector3(5287,3,-562),Quaternion.Euler(18,156,0));
            if(i==16)view.transform.SetPositionAndRotation(new Vector3(3393,2,-1129),Quaternion.Euler(21,66,0));
            if(i==17)view.transform.SetPositionAndRotation(new Vector3(37,2,6337),Quaternion.Euler(16,246,0));
            if(i==18)view.transform.SetPositionAndRotation(new Vector3(1342,24,-1072),Quaternion.Euler(18,9,0));
            if(i==19)view.transform.SetPositionAndRotation(new Vector3(1460,12,-1840),Quaternion.Euler(12,292,0));
            if(i==20)view.transform.SetPositionAndRotation(new Vector3(5800,16,910),Quaternion.Euler(13,318,0));
            if(i==21)view.transform.SetPositionAndRotation(new Vector3(-2036,114,-2328),Quaternion.Euler(22,33,0));
            if(i==22)view.transform.SetPositionAndRotation(new Vector3(-1674,48,-2040),Quaternion.Euler(17,283,0));
            if(i==23)view.transform.SetPositionAndRotation(new Vector3(-1804,21,-1818),Quaternion.Euler(11,207,0));
            if(i==24)view.transform.SetPositionAndRotation(new Vector3(-500,3,-2532),Quaternion.Euler(14,123,0));
            if(i==25)view.transform.SetPositionAndRotation(new Vector3(5150,3,-999),Quaternion.Euler(11,285,0));
            if(i==26 || i==27)view.transform.SetPositionAndRotation(new Vector3(1522.5f,1.8f,1821),Quaternion.Euler(6,23,0));
            if(i==28)view.transform.SetPositionAndRotation(new Vector3(1582.8f,1.66f,1933.3f),Quaternion.Euler(13,17,0));
            var pos=view.transform.position;
            view.transform.position=pos+Vector3.up*district.Height(pos.x,pos.z);
            weather.Preset(i==3?1:i==4?2:0,(i==2 || i==27)?22.5f:i==3?19.9f:16.5f);
        }
        void Capture(int i)
        {
            if (i==1)Debug.Log("CHECK trees "+GameObject.Find("Crown")+" / "+FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Length);
            RenderTexture prev=RenderTexture.active;
            RenderTexture.active=target;
            var shot=new Texture2D(target.width,target.height,TextureFormat.RGB24,false);
            shot.ReadPixels(new Rect(0,0,target.width,target.height),0,0);
            shot.Apply();RenderTexture.active=prev;
            File.WriteAllBytes(Path.Combine(folder,$"View-{i}.png"),shot.EncodeToPNG());
            Destroy(shot);
            Debug.Log("CHECK Saved camera "+i);
        }
        void Film()
        {
            if(renders==lastFrame)return;
            lastFrame=renders;
            var flow=FindFirstObjectByType<StreetLife>();
            const float dt=1f/30;
            if(clip>0)
            {
                var old=RenderTexture.active;
                RenderTexture.active=target;
                var frameData=new Texture2D(target.width,target.height,TextureFormat.RGB24,false);
                frameData.ReadPixels(new Rect(0,0,target.width,target.height),0,0);
                frameData.Apply();RenderTexture.active=old;
                File.WriteAllBytes(Path.Combine(folder,$"run-{clip-1:D4}.jpg"),frameData.EncodeToJPG(94));
                Destroy(frameData);
            }
            if(clip==210)
            {
                Debug.Log("CHECK PASSED WITH 210 FRAMES");enabled=false;EditorApplication.Exit(0);return;
            }
            if(clip==0)
            {
                pawn.Teleport(district.spawns[0]);Simulate(22,0);weather.Preset(0,16.75f);
            }
            if(clip==136) weather.Preset(0,22.3f);
            weather.Tick(dt);
            flow.Simulate(dt);
            if(clip<136) pawn.Step(0,clip<119?1:0,clip>21 && clip<115,clip==68,dt);
            else view.transform.SetPositionAndRotation(new Vector3(579,district.Height(579,1222)+8,1222)+new Vector3(.47f,0,.88f)*((clip-136)*.15f),Quaternion.Euler(5,28,0));
            ++clip;
        }

        void Update()
        {
            try
            {
                if(clip>=0){Film();return;}
                frame++;
                FindFirstObjectByType<StreetLife>().Simulate(StepTime);
                if(frame==2){Inspect();Aim(0);lastFrame=renders;}
                if(frame>2 && renders-lastFrame>=10)
                {
                    Capture(shots++);
                    if(shots==29 && record){clip=0;lastFrame=renders;return;}
                    if(shots==29){ Debug.Log("CHECK PASSED");enabled=false;EditorApplication.Exit(0);return; }
                    Aim(shots);lastFrame=renders;
                }
                if(frame>600)throw new Exception("Camera stalled");
            }
            catch(Exception e){Fail(e);}
        }
        void OnDestroy(){RenderPipelineManager.endCameraRendering-=OnEndCamera;}
    }
}
#endif
