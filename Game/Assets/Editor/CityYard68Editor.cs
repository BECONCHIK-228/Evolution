using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    /// <summary>Precise local yard surfaces. All placement uses a dedicated immutable
    /// StreetRevision with chunk-local prefabs; no ManualEdits or scene changes.</summary>
    public static class CityYard68Editor
    {
        const string Root="Assets/City/Yard68";
        const string GeometryPath=Root+"/Yard68Geometry.json";
        const string RevisionId="9b8d5338fb785e7f9152e94f3c3a6910";
        const string RevisionPath="Assets/Resources/StreetHistory/"+RevisionId+".asset";
        const string PlayKey="EvolutionYard68PlayQA";
        [Serializable] public sealed class MeshInput { public string material; public float[] vertices; public int[] triangles; }
        [Serializable] public sealed class GroupInput { public string name; public float x,z; public MeshInput[] meshes; }
        [Serializable] public sealed class Probe { public float x,z,y; public string material,group,source; }
        [Serializable] public sealed class Bundle { public int schema; public GroupInput[] groups; public Probe[] probes; }
        static Bundle Data()
        {
            var a=AssetDatabase.LoadAssetAtPath<TextAsset>(GeometryPath);
            var d=a?JsonUtility.FromJson<Bundle>(a.text):null;
            if(d==null||d.schema!=1||d.groups==null||d.groups.Length<2||d.probes==null)
                throw new InvalidDataException("Геометрия двора отсутствует/повреждена.");
            return d;
        }
        static string Id(string kind)
        {
            using var md=MD5.Create();
            return string.Concat(md.ComputeHash(Encoding.UTF8.GetBytes("Evolution/Yard68/"+kind)).Select(b=>b.ToString("x2")));
        }
        static Material Material(string kind)
        {
            string path=kind switch
            {
                "Road"=>"Assets/City/Road.mat",
                "Paving"=>"Assets/City/Buildings/Shakhterov68/Materials/S68_Paving.mat",
                "Curb"=>"Assets/City/Sidewalk.mat",
                "Sidewalk"=>"Assets/City/Sidewalk.mat",
                "Grass"=>"Assets/City/Grass.mat",
                "Marking"=>"Assets/City/Marking.mat",
                _=>throw new InvalidDataException("Материал двора: "+kind)
            };
            var m=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!m||!m.shader.name.StartsWith("Universal Render Pipeline/"))
                throw new InvalidDataException("Отсутствует штатный URP-материал "+path);
            return m;
        }
        static void BuildMesh(GroupInput g,MeshInput src,Transform parent)
        {
            if(src.vertices.Length%3!=0||src.triangles.Length%3!=0) throw new InvalidDataException("Неверный формат меша.");
            var vertices=new Vector3[src.vertices.Length/3];var uv=new Vector2[vertices.Length];
            for(int i=0;i<vertices.Length;i++)
            {
                int j=i*3;vertices[i]=new Vector3(src.vertices[j],src.vertices[j+1],src.vertices[j+2]);
                uv[i]=src.material=="Paving"?new Vector2((vertices[i].x+g.x)/2.4f,(vertices[i].z+g.z)/1.6f):
                    new Vector2(vertices[i].x+g.x,vertices[i].z+g.z)*.2f;
            }
            var triangles=new List<int>(src.triangles.Length);
            for(int k=0;k<src.triangles.Length;k+=3)
            {
                var a=src.triangles[k];var b=src.triangles[k+1];var c=src.triangles[k+2];
                if(a<0||b<0||c<0||a>=vertices.Length||b>=vertices.Length||c>=vertices.Length)throw new InvalidDataException("Неверный индекс.");
                if(Vector3.Cross(vertices[b]-vertices[a],vertices[c]-vertices[a]).sqrMagnitude<1e-12f)continue;
                triangles.Add(a);triangles.Add(b);triangles.Add(c);
            }
            if(triangles.Count<3)throw new InvalidDataException("Пустой меш.");
            var mesh=new Mesh{name=g.name+"_"+src.material,indexFormat=vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};
            mesh.vertices=vertices;mesh.uv=uv;mesh.SetTriangles(triangles,0);mesh.RecalculateNormals();mesh.RecalculateBounds();
            string path=Root+"/"+mesh.name+".asset";
            var previous=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(previous){EditorUtility.CopySerialized(mesh,previous);Object.DestroyImmediate(mesh);mesh=previous;EditorUtility.SetDirty(mesh);}
            else AssetDatabase.CreateAsset(mesh,path);
            var part=new GameObject(src.material);part.transform.SetParent(parent,false);
            part.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=part.AddComponent<MeshRenderer>();renderer.sharedMaterial=Material(src.material);
            renderer.shadowCastingMode=src.material=="Curb"?ShadowCastingMode.On:ShadowCastingMode.Off;
            // Flat parking paint has no collision; the road beneath is solid.
            if(src.material!="Marking")
            {
                var c=part.AddComponent<MeshCollider>();c.sharedMesh=mesh;
                c.sharedMaterial=AssetDatabase.LoadAssetAtPath<PhysicsMaterial>("Assets/City/Surface-"+(src.material=="Grass"?"Grass":"Asphalt")+".physicMaterial");
            }
        }
        [MenuItem("pAnos/Кемерово/Двор Шахтёров, 68/Установить геометрию")]
        public static void Import()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Выйдите из Play Mode.");
            var data=Data();
            var rev=AssetDatabase.LoadAssetAtPath<StreetRevision>(RevisionPath);
            if(rev)
            {
                // Refuse to overwrite any user-edited histories: new versions of
                // the dedicated source must be consciously integrated separately.
                var ids=data.groups.Select(g=>Id(g.name)).ToHashSet();
                var histories=Resources.LoadAll<StreetRevision>("StreetHistory");
                if(histories.Any(r=>r!=rev&&r.changes.Any(c=>ids.Contains(c.id))))
                    throw new InvalidOperationException("У объектов двора есть более новые правки: сохраните их перед регенерацией.");
            }
            else{rev=ScriptableObject.CreateInstance<StreetRevision>();rev.name=RevisionId;AssetDatabase.CreateAsset(rev,RevisionPath);}
            rev.author="Двор Шахтёров, 68 — дорожное покрытие";rev.created=DateTime.UtcNow.Ticks;
            rev.models.Clear();rev.changes.Clear();
            foreach(var g in data.groups)
            {
                var temp=new GameObject(g.name);
                try
                {
                    foreach(var m in g.meshes)BuildMesh(g,m,temp.transform);
                    var prefab=PrefabUtility.SaveAsPrefabAsset(temp,Root+"/"+g.name+".prefab");
                    if(!prefab)throw new InvalidOperationException("Не сохранён "+g.name);
                    bool road=g.name.Contains("_Roads_");
                    rev.models.Add(new CityOverrides.Entry{kind=g.name,title=road?"Шахтёров, 68 — дороги":"Шахтёров, 68 — тротуары и бордюры",category="Двор",tags="Шахтёров 68 двор дорога тротуар",model=prefab});
                    var id=Id(g.name);
                    rev.changes.Add(new StreetRevision.Change{id=id,parents=Array.Empty<string>(),value=new CityOverrides.Prop{
                        id=id,kind=g.name,group="Двор 68",layer=road?"68 · Дороги":"68 · Тротуары",
                        position=new Vector3(g.x,0,g.z),yaw=0,scale=1,stretch=Vector3.one,locked=true,tint=Color.white
                    }});
                }
                finally{Object.DestroyImmediate(temp);}
            }
            EditorUtility.SetDirty(rev);AssetDatabase.SaveAssets();AssetDatabase.Refresh();
            Debug.Log($"YARD68_IMPORT_PASS {data.groups.Length} prefabs and {rev.changes.Count} independent history objects");
        }
        static CityWorld Load()
        {
            var world=Object.FindFirstObjectByType<CityWorld>();
            if(!world){EditorSceneManager.OpenScene(CityProject.ScenePath);world=Object.FindFirstObjectByType<CityWorld>();}
            if(!world)throw new InvalidOperationException("CityWorld not available");
            world.ReloadStreet();world.ShowArea(new Vector3(1100,0,1950),1);Physics.SyncTransforms();
            return world;
        }
        static Dictionary<string,Transform> GroupRoots(CityWorld world,Bundle data)
        {
            var roots=new Dictionary<string,Transform>();
            foreach(var g in data.groups)
            {
                var id=Id(g.name);
                var p=world.Street.props.SingleOrDefault(p=>p.id==id);
                if(p==null||p.kind!=g.name||!p.locked||world.History.Conflicts.Contains(id))throw new InvalidDataException("Конфликт/незарегистрированный участок "+g.name);
                var chunk=world.LoadedChunk(world.CellAt(p.position));
                if(!chunk||!chunk.Props.TryGetValue(id,out var t)||Vector3.Distance(t.position,p.position)>.02f)
                    throw new InvalidDataException("Стриминг участка "+g.name);
                var renders=t.GetComponentsInChildren<MeshRenderer>();
                if(renders.Length!=g.meshes.Length||renders.Any(r=>!r.sharedMaterial||!r.sharedMaterial.shader.name.StartsWith("Universal Render Pipeline/")))
                    throw new InvalidDataException("Материалы участка "+g.name);
                var cs=t.GetComponentsInChildren<MeshCollider>();
                if(cs.Length!=g.meshes.Count(m=>m.material!="Marking")||cs.Any(m=>!m.enabled||!m.sharedMesh))
                    throw new InvalidDataException("Коллизии участка "+g.name);
                roots.Add(g.name,t);
            }
            return roots;
        }
        static void VerifyPhysical(CityWorld world,Bundle data,bool play)
        {
            Physics.SyncTransforms();
            var roots=GroupRoots(world,data);
            var cols=roots.ToDictionary(p=>p.Key,p=>p.Value.GetComponentsInChildren<MeshCollider>().ToDictionary(c=>c.name));
            var failures=new List<string>();
            int count=0;
            foreach(var q in data.probes)
            {
                var ray=new Ray(new Vector3(q.x,2,q.z),Vector3.down);
                if(!cols[q.group].TryGetValue(q.material,out var c)||!c.Raycast(ray,out var hit,3)||Mathf.Abs(hit.point.y-q.y)>.018f||hit.normal.y<.85f)
                {
                    if(failures.Count<10)failures.Add($"{q.source} ({q.x:F2},{q.z:F2}) expected {q.y:F3}");
                    continue;
                }
                count++;
            }
            if(count!=data.probes.Length)throw new InvalidDataException($"Коллизии {count}/{data.probes.Length}: "+string.Join("; ",failures));
            // An unbroken car-width, continuously graded apron outside the real
            // closed parking entry. Direct support raycasts on the model plus
            // the new road avoid treating underlying flat terrain as success.
            Vector3 lip=new(1118.94325f,0,1896.26518f),n=new(.95695309f,0,.29024262f),t=new(-.29024262f,0,.95695309f);
            var garage=world.LoadedChunk(new Vector2Int(1,1)).Houses.Single(h=>h.Id=="191090318336").Model;
            int samples=0;
            foreach(float width in new[]{-3.2f,-1.6f,0,1.6f,3.2f})
            {
                float last=float.NaN;
                for(int i=-4;i<=13;i++)
                {
                    float d=i*.20f;var pos=lip+n*d+t*width;
                    var actual=Physics.RaycastAll(pos+Vector3.up*1.6f,Vector3.down,2).Where(h=>
                        h.collider.transform.IsChildOf(garage)||roots.Values.Any(r=>h.collider.transform.IsChildOf(r))).OrderByDescending(h=>h.point.y).FirstOrDefault();
                    if(!actual.collider||actual.point.y<.012f||actual.point.y>.24f||(!float.IsNaN(last)&&Mathf.Abs(actual.point.y-last)>.075f))
                        throw new InvalidDataException($"Нет плавного стыка рампы 68Б {pos} h={actual.point.y:F3} last={last:F3}.");
                    last=actual.point.y;samples++;
                }
            }
            var gateRay=new Ray(lip+Vector3.up*1.25f,-n);
            if(!Physics.RaycastAll(gateRay,10).Any(h=>h.collider.transform.IsChildOf(garage)&&h.collider.name.Contains("ClosedGate")))
                throw new InvalidDataException("Закрытые ворота 68Б не блокируют въезд.");
            // The two large vehicle arches already have real paving in the
            // building model. Verify each from new inner pavement THROUGH the
            // building onto the new street-side connector, at three transverse
            // positions. A hit on terrain alone is deliberately not success.
            var house=world.LoadedChunk(new Vector2Int(1,1)).Houses.Single(h=>h.Id=="191090321408").Model;
            int archSamples=0;
            foreach(var pair in new[]{(new Vector3(1098.8666f,0,2028.91f),new Vector3(1081.9486f,0,2035.711f)),
                                       (new Vector3(1063.6691f,0,1947.566f),new Vector3(1048.5689f,0,1953.6363f))})
            {
                var dir=(pair.Item2-pair.Item1).normalized;var across=Vector3.Cross(Vector3.up,dir);
                float len=Vector3.Distance(pair.Item1,pair.Item2);
                foreach(float off in new[]{-2.0f,0,2.0f})
                {
                    for(float d=-1.5f;d<=len+1.5f;d+=.45f)
                    {
                        var pos=pair.Item1+dir*d+across*off;
                        var support=Physics.RaycastAll(pos+Vector3.up*1.3f,Vector3.down,1.4f)
                            .Where(h=>h.collider.transform.IsChildOf(house)||roots.Values.Any(r=>h.collider.transform.IsChildOf(r)))
                            .OrderByDescending(h=>h.point.y).FirstOrDefault();
                        if(!support.collider||support.point.y<.015f||support.point.y>.24f)
                            throw new InvalidDataException($"Разрыв покрытия арки 68 {pos}, h={support.point.y:F3}.");
                        if(Physics.CheckCapsule(pos+Vector3.up*.40f,pos+Vector3.up*1.78f,.24f,~0,QueryTriggerInteraction.Ignore))
                            throw new InvalidDataException($"Закрыт сквозной проход арки 68 {pos}.");
                        archSamples++;
                    }
                }
            }
            Debug.Log($"YARD68_{(play?"PLAY":"EDIT")}_PASS {count} exact surface probes, {samples} garage seam probes, {archSamples} through-arch ground/capsule samples, closed gate, {roots.Count} streamed layer groups.");
        }
        [MenuItem("pAnos/Кемерово/Проверки/Двор Шахтёров, 68")]
        public static void Verify()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)return;
            var world=Load();VerifyPhysical(world,Data(),false);
        }
        public static void ImportVerifyRender()
        {
            Import();CityProject.Verify();Verify();CityCourtyard68Editor.Verify();
            var world=Object.FindFirstObjectByType<CityWorld>();world.ShowArea(new Vector3(1100,0,1950),1);Physics.SyncTransforms();
            Render(world);
        }
        public static void RenderOnly(){var world=Load();Render(world);}
        static void Render(CityWorld world)
        {
            string dir=Environment.GetEnvironmentVariable("YARD68_PREVIEWS");
            if(string.IsNullOrEmpty(dir))return;
            Directory.CreateDirectory(dir);
            var camObj=new GameObject("Yard 68 QA camera");
            var cam=camObj.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new Color(.65f,.75f,.86f);cam.farClipPlane=1000;cam.nearClipPlane=.1f;
            cam.allowHDR=false;cam.allowMSAA=false;
            const int w=1600,h=1100;var rt=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32);rt.Create();
            void Capture(string name,Vector3 eye,Vector3 target,float ortho=0,float fov=55)
            {
                cam.transform.position=eye;cam.transform.LookAt(target);
                cam.orthographic=ortho>0;if(ortho>0)cam.orthographicSize=ortho;
                cam.fieldOfView=fov;cam.aspect=(float)w/h;
                var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};
                if(!RenderPipeline.SupportsRenderRequest(cam,req))throw new InvalidOperationException("URP preview API unavailable.");
                RenderPipeline.SubmitRenderRequest(cam,req);var old=RenderTexture.active;RenderTexture.active=rt;
                var tex=new Texture2D(w,h,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,w,h),0,0);tex.Apply();
                File.WriteAllBytes(Path.Combine(dir,name),tex.EncodeToPNG());RenderTexture.active=old;Object.DestroyImmediate(tex);
                Debug.Log("YARD68_RENDER_PASS "+name);
            }
            try
            {
                // First render may show fallback magenta while asynchronous
                // shader variants compile. Warm the camera; deliver overview last.
                Capture("warmup.png",new(1109,280,1960),new(1109,0,1960.01f),145);
                Capture("unity_yard_oblique.png",new(1120,105,2054),new(1110,0,1971),0,61);
                Capture("unity_parking_access.png",new(1137,9,1907),new(1118,1,1896),0,62);
                Capture("unity_yard_playground.png",new(1120,37,2021),new(1114,0,1973),0,68);
                Capture("unity_yard_overview.png",new(1109,300,1960),new(1109,0,1960.01f),145);
                File.Delete(Path.Combine(dir,"warmup.png"));
            }
            finally{rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(camObj);}
        }
        public static void VerifyPlayMode()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Unexpected existing Play Mode.");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            SessionState.SetBool(PlayKey,true);
            SubscribePlayQA();
            EditorApplication.isPlaying=true;
        }
        [InitializeOnLoadMethod]
        static void SubscribePlayQA()
        {
            if(!SessionState.GetBool(PlayKey,false))return;
            EditorApplication.playModeStateChanged+=OnPlay;
            EditorApplication.update+=AwaitPlay;
        }
        static void OnPlay(PlayModeStateChange state){if(state==PlayModeStateChange.EnteredPlayMode)AwaitPlay();}
        static void AwaitPlay()
        {
            if(!EditorApplication.isPlaying)return;
            EditorApplication.update-=AwaitPlay;EditorApplication.playModeStateChanged-=OnPlay;
            SessionState.SetBool(PlayKey,false);
            try
            {
                var world=Object.FindFirstObjectByType<CityWorld>();
                if(!world)throw new InvalidOperationException("CityWorld absent in Play.");
                world.ShowArea(new Vector3(1100,0,1950),1);VerifyPhysical(world,Data(),true);
                EditorApplication.Exit(0);
            }
            catch(Exception e){Debug.LogException(e);EditorApplication.Exit(1);}
        }
    }
}
