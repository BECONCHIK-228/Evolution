using System;
using System.IO;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using U = UnityEngine.Object;

namespace Panos.CityEditor
{
    public static class FifthQA
    {
        static string Dir => Environment.GetEnvironmentVariable("FIFTH_QA_OUT") ?? Path.Combine(Path.GetTempPath(), "Evolution-FifthQA");

        // Match plan.py in the temporary comparison workspace.
        static Vector3 Point(float u, float v, float h) =>
            new Vector3(683 + .66f*u - .373f*v, h, 1481 - .317f*u - .636f*v);

        public static void VerifyAll()
        {
            CityPerformanceAudit.Run();
            CityEditorWindow.VerifyTram();
            CityProject.Verify();
            var city=U.FindFirstObjectByType<CityWorld>();
            city.ShowArea(Point(212,733,1),1);
            Physics.SyncTransforms();
            int probes=0;
            foreach(var box in Resources.FindObjectsOfTypeAll<BoxCollider>())
            {
                if(!box.gameObject.activeInHierarchy || !box.name.StartsWith("Вход "))continue;
                if(!box.Raycast(new Ray(box.bounds.center+Vector3.up*5,Vector3.down),out var hit,6) ||
                    Mathf.Abs(hit.point.y-box.bounds.max.y)>.002f)throw new InvalidDataException(box.name);
                probes++;
            }
            if(probes<40)throw new InvalidDataException("Stairs "+probes);
            foreach(var p in new[]{Point(269,286,2),Point(292,1020,2),Point(381,849,2),Point(360,851,2),Point(115,612,2)})
                if(!Physics.Raycast(p,Vector3.down,out var hit,2.2f)||hit.point.y>.35f)
                    throw new InvalidDataException("Access "+p);
            Debug.Log("FIFTH_PHYSICS "+probes);
            city.Clear();
        }

        public static void Run()
        {
            if (!Application.isBatchMode || SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
                throw new InvalidOperationException("Run FifthQA in batch mode with graphics.");
            Directory.CreateDirectory(Dir);
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city = U.FindFirstObjectByType<CityWorld>();
            if (!city) throw new InvalidDataException("Missing CityWorld.");
            using var tram = new TramVisual(Resources.Load<TramNetwork>(TramNetwork.Resource));
            var go = new GameObject("Fifth comparison camera");
            var camera = go.AddComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.65f,.77f,.9f);
            camera.allowHDR = camera.allowMSAA = false;
            camera.nearClipPlane = .08f;
            camera.farClipPlane = 1800;
            camera.useOcclusionCulling = false;

            void Shot(string name, Vector3 eye, Vector3 aim, float size = 0, float fov = 58)
            {
                var width = name == "overview" ? 1192 : 1536;
                var height = name == "overview" ? 2980 : 960;
                city.ShowArea(aim, 1);
                Physics.SyncTransforms();
                camera.transform.position = eye;
                camera.transform.LookAt(aim, size > 0 ? new Vector3(.373f,0,.636f) : Vector3.up);
                camera.orthographic = size > 0;
                if (size > 0) camera.orthographicSize = size;
                camera.aspect = (float)width / height;
                camera.fieldOfView = fov;
                var prev = RenderTexture.active;
                var rt = RenderTexture.GetTemporary(width,height,24,RenderTextureFormat.ARGB32);
                var tex = new Texture2D(width,height,TextureFormat.RGB24,false);
                try
                {
                    var request = new UniversalRenderPipeline.SingleCameraRequest { destination = rt };
                    if (!RenderPipeline.SupportsRenderRequest(camera,request))
                        throw new InvalidOperationException("URP camera requests unavailable.");
                    for (int i=0;i<2;i++)
                    {
                        tram.Draw(camera);
                        RenderPipeline.SubmitRenderRequest(camera,request);
                    }
                    RenderTexture.active = rt;
                    tex.ReadPixels(new Rect(0,0,width,height),0,0);
                    tex.Apply();
                    File.WriteAllBytes(Path.Combine(Dir,name+".png"),tex.EncodeToPNG());
                    Debug.Log($"FIFTH_QA_IMAGE {name} eye={eye:F2} aim={aim:F2}");
                }
                finally
                {
                    RenderTexture.active = prev;
                    RenderTexture.ReleaseTemporary(rt);
                    U.DestroyImmediate(tex);
                }
            }

            void Top(string name,float x,float y,float s) =>
                Shot(name,Point(x,y,s+120),Point(x,y,0),s);
            void Walk(string name,float x,float y,float a,float b,float h) =>
                Shot(name,Point(x,y,1.72f),Point(a,b,h));
            try
            {
                Top("overview",298,745,563);
                Top("north_field",255,274,99);
                Top("south_field",285,1005,104);
                Walk("maria",82,1148,110,1146,3);
                Walk("shop",308,502,312,526,4);
                Walk("arts",296,492,299,460,5);
                Walk("hotel",317,490,308,527,5);
                Shot("aerial",Point(46,1115,155),Point(245,825,0));
                Shot("stadium",Point(122,476,89),Point(234,277,0));
                Walk("college",66,263,116,249,5);
                Walk("grill",69,443,94,444,3.2f);
                Walk("grill_corner",60,492,101,451,4);
                Walk("sh48",48,614,87,592,6);
                Walk("sh48_angle",64,522,87,565,4);
                Walk("mts",58,727,92,722,6);
                Walk("magnit",72,946,103,939,2.7f);
                Walk("school_street",405,845,355,851,3.8f);
                Walk("school_entrance",373,851,354,851,3);
                Walk("institute26",412,427,370,381,9);
                Walk("court48",126,587,109,625,4);
                Walk("court44",158,868,189,836,5);
                Shot("court_area",Point(156,921,40),Point(210,792,0));
                Shot("junction",Point(18,564,22),Point(127,473,1));
                Debug.Log("FIFTH_QA_CAPTURE_COMPLETE");
                city.ShowArea(Point(212,733,1),1);
                int count=0;
                foreach(var filter in Resources.FindObjectsOfTypeAll<MeshFilter>())
                {
                    if(!filter.gameObject.activeInHierarchy || !filter.name.StartsWith("5 мкр. ")) continue;
                    count++;
                    if(!filter.sharedMesh || !filter.GetComponent<Renderer>().sharedMaterial || filter.sharedMesh.bounds.size.y<2)
                        throw new InvalidDataException(filter.name);
                }
                Debug.Log("FIFTH_SKINS "+count);
                if(count!=42)throw new InvalidDataException("Profile count "+count);
            }
            finally
            {
                U.DestroyImmediate(go);
                city.Clear();
            }
        }
    }
}
