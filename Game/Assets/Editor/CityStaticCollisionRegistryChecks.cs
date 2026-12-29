using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using U=UnityEngine.Object;
using SW=System.Diagnostics.Stopwatch;

namespace Panos.CityEditor
{
    // Native Play-mode independent A/B over three real authored tiles. The
    // exact world builder is called directly against frozen source assets.
    [InitializeOnLoad] public static class CityStaticCollisionRegistryChecks
    {
        const string Key="Panos.StaticColliderRegistry.Output",ModeKey="Panos.StaticColliderRegistry.Mode";
        static readonly BindingFlags Members=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
        static readonly Vector2Int[] Cells={new(0,1),new(1,1),new(0,2)};
        static readonly int[] Expected={4,23,3};
        static readonly string[] Ids={"89918258176","191090321408","89918213120","89918229504"};
        static readonly Type ChunkType=typeof(CityChunk),WorldType=typeof(CityWorld),RegionType=ChunkType.Assembly.GetType("Panos.City.CityPhysicsRegion"),InterestType=ChunkType.Assembly.GetType("Panos.City.CityStaticCollisionInterest");
        static bool failed,running;
        [Serializable] public sealed class Tile
        {public string cell,visualSignature,fullCollisionSignature,nearRaySignature,nearImageSha,farImageSha;public int allColliders,enabledFull,registered,disabledInitial,hardRestored,softCalls,raysHit,rays,maxImageDelta,changedImagePixels;public double buildMs,softTotalMs,softMaxMs;}
        [Serializable] public sealed class Result {public string mode;public Tile[] tiles;public int mutationGuards;}
        static void Need(bool b,string text){if(!b)throw new InvalidOperationException(text);}
        static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0,name);return a[i+1];}
        static CityStaticCollisionRegistryChecks(){EditorApplication.playModeStateChanged+=State;}
        public static void RunPlay()
        {
            EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");
            // Avoid warming the sampled tiles in City's normal Start.
            var world=U.FindFirstObjectByType<CityWorld>();Need(world,"missing world");world.enabled=false;
            SessionState.SetString(Key,Arg("-panosRegistryOut"));SessionState.SetString(ModeKey,Arg("-panosRegistryMode"));
            EditorApplication.isPlaying=true;
        }
        static void State(PlayModeStateChange state)
        {
            if(string.IsNullOrEmpty(SessionState.GetString(Key,"")))return;
            if(state==PlayModeStateChange.EnteredPlayMode){EditorApplication.update-=Tick;EditorApplication.update+=Tick;}
            if(state==PlayModeStateChange.EnteredEditMode){SessionState.EraseString(Key);SessionState.EraseString(ModeKey);EditorApplication.Exit(failed?1:0);}
        }
        static object Interest(params (Vector2 center,float hard,float enter,float exit)[] regions)
        {
            if(regions.Length==0)return Activator.CreateInstance(InterestType);
            Array a=Array.CreateInstance(RegionType,regions.Length);
            for(int i=0;i<regions.Length;i++)a.SetValue(Activator.CreateInstance(RegionType,Members,null,new object[]{regions[i].center,regions[i].hard,regions[i].enter,regions[i].exit},null),i);
            return Activator.CreateInstance(InterestType,Members,null,new object[]{a},null);
        }
        static object Far()=>Interest((new Vector2(-10000,-10000),0,0,0));
        static void Set(CityChunk c,object interest)=>ChunkType.GetMethod("SetStaticCollisionInterest",Members).Invoke(c,new[]{interest});
        static int Count(CityChunk c,string key)=>(int)ChunkType.GetProperty(key,Members).GetValue(c);
        static bool Pending(CityChunk c)=>(bool)ChunkType.GetProperty("HasPendingStaticCollisionInterest",Members).GetValue(c);
        static bool Step(CityChunk c)=>(bool)ChunkType.GetMethod("ProcessNextStaticCollisionInterest",Members).Invoke(c,null);
        static string Sha(byte[] b){using var h=SHA256.Create();return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
        static string PathTo(Transform t,Transform root)=>t==root?"root":PathTo(t.parent,root)+"/"+t.GetSiblingIndex()+":"+t.name;
        static string Asset(U obj)
        {
            if(!obj)return "null";
            return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long id)?g+":"+id+":"+obj.name:obj.name;
        }
        static string Bits(float x)=>BitConverter.SingleToInt32Bits(x).ToString("x8");
        static string Bits(Vector3 x)=>Bits(x.x)+","+Bits(x.y)+","+Bits(x.z);
        static string Bits(Quaternion x)=>Bits(x.x)+","+Bits(x.y)+","+Bits(x.z)+","+Bits(x.w);
        static string Visual(CityChunk c)
        {
            var s=new StringBuilder();
            foreach(var t in c.GetComponentsInChildren<Transform>(true))
            {
                s.Append(PathTo(t,c.transform)).Append('|').Append(t.gameObject.activeSelf).Append('|').Append(Bits(t.localPosition)).Append('|').Append(Bits(t.localRotation)).Append('|').Append(Bits(t.localScale)).AppendLine();
                foreach(var f in t.GetComponents<MeshFilter>())if(f.sharedMesh)s.Append("F|").Append(Asset(f.sharedMesh)).Append('|').Append(f.sharedMesh.vertexCount).Append('|').Append(f.sharedMesh.subMeshCount).AppendLine();
                foreach(var r in t.GetComponents<Renderer>())s.Append("R|").Append(r.enabled).Append('|').Append(r.forceRenderingOff).Append('|').Append(Bits(r.bounds.center)).Append('|').Append(Bits(r.bounds.extents)).Append('|').Append(string.Join(",",r.sharedMaterials.Select(Asset))).AppendLine();
            }
            return Sha(Encoding.UTF8.GetBytes(s.ToString()));
        }
        static string Collision(CityChunk c)
        {
            var s=new StringBuilder();
            foreach(var k in c.GetComponentsInChildren<Collider>(true))
            {
                s.Append(PathTo(k.transform,c.transform)).Append('|').Append(k.GetType()).Append('|').Append(k.enabled).Append('|').Append(k.isTrigger).Append('|').Append(Bits(k.bounds.center)).Append('|').Append(Bits(k.bounds.extents)).Append('|').Append(Asset(k.sharedMaterial));
                if(k is MeshCollider m)s.Append('|').Append(Asset(m.sharedMesh)).Append('|').Append(m.convex).Append('|').Append((int)m.cookingOptions);
                s.AppendLine();
            }
            return Sha(Encoding.UTF8.GetBytes(s.ToString()));
        }
        static Collider[] Owned(CityChunk c)
        {
            var value=ChunkType.GetField("staticCollisionOwners",Members).GetValue(c) as IEnumerable<Collider>;
            return value.OrderBy(k=>PathTo(k.transform,c.transform),StringComparer.Ordinal).ToArray();
        }
        static string RaySignature(CityChunk c,Tile tile)
        {
            var s=new StringBuilder();
            foreach(var col in Owned(c))
            {
                Need(col.enabled,"Near source disabled "+col.name);
                Bounds b=col.bounds;Vector3 e=b.extents;float span=Mathf.Max(1,e.magnitude*3);
                s.AppendLine(PathTo(col.transform,c.transform));
                for(int axis=0;axis<3;axis++)for(int sign=-1;sign<=1;sign+=2)for(int u=-2;u<=2;u++)for(int v=-2;v<=2;v++)
                {
                    Vector3 direction=Vector3.zero;direction[axis]=sign;Vector3 p=b.center;p[(axis+1)%3]+=e[(axis+1)%3]*u*.4f;p[(axis+2)%3]+=e[(axis+2)%3]*v*.4f;
                    bool hit=col.Raycast(new Ray(p+direction*span,-direction),out var h,span*2);tile.rays++;s.Append(hit?'Y':'N');
                    if(hit){tile.raysHit++;s.Append('|').Append(h.triangleIndex).Append('|').Append(Bits(h.point)).Append('|').Append(Bits(h.normal));}s.AppendLine();
                }
            }
            return Sha(Encoding.UTF8.GetBytes(s.ToString()));
        }
        static string Image(CityChunk chunk,string path,out byte[] raw)
        {
            var house=chunk.Houses.First(h=>Ids.Contains(h.Id));var center=house.Model.GetComponentsInChildren<Renderer>().First(r=>r.enabled).bounds.center;
            var obj=new GameObject("Static Collider QA camera");var cam=obj.AddComponent<Camera>();cam.enabled=false;
            cam.transform.position=center+new Vector3(80,48,-90);cam.transform.LookAt(center);cam.nearClipPlane=.1f;cam.farClipPlane=800;cam.fieldOfView=50;
            var rt=new RenderTexture(960,540,24,RenderTextureFormat.ARGB32);rt.antiAliasing=1;rt.Create();cam.targetTexture=rt;cam.aspect=16/9f;cam.Render();
            var previous=RenderTexture.active;RenderTexture.active=rt;var tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();
            raw=tex.GetRawTextureData();File.WriteAllBytes(path,tex.EncodeToPNG());RenderTexture.active=previous;cam.targetTexture=null;rt.Release();U.DestroyImmediate(tex);U.DestroyImmediate(rt);U.DestroyImmediate(obj);return Sha(raw);
        }
        static CityChunk Create(CityWorld world,Vector2Int cell,object interest,out double elapsed)
        {
            var obj=new GameObject($"Участок {cell.x}, {cell.y}");obj.transform.SetParent(world.transform,false);obj.transform.localPosition=new Vector3(cell.x*1024,0,cell.y*1024);
            CityChunk c=obj.AddComponent<CityChunk>();Set(c,interest);
            object data=WorldType.GetProperty("Data",Members).GetValue(world);
            var reader=(BinaryReader)data.GetType().GetMethod("Open",Members).Invoke(data,new object[]{cell});
            var mats=WorldType.GetField("materials",Members).GetValue(world);var phys=WorldType.GetField("surfacePhysics",Members).GetValue(world);var edits=WorldType.GetField("edits",Members).GetValue(world);var street=WorldType.GetProperty("Street",Members).GetValue(world);
            var sw=SW.StartNew();using(reader)ChunkType.GetMethod("Build",Members).Invoke(c,new object[]{cell,reader,mats,phys,edits,true,data,street});elapsed=sw.Elapsed.TotalMilliseconds;
            Physics.SyncTransforms();return c;
        }
        static void Dispose(CityChunk c)
        {c.gameObject.SetActive(false);ChunkType.GetMethod("ReleaseBuildAssets",Members).Invoke(c,null);Need(Count(c,"RegisteredStaticColliderCount")==0,"registry leaked");U.DestroyImmediate(c.gameObject);}
        static object HardFor(CityChunk c)
        {
            var regions=c.Houses.Where(h=>Ids.Contains(h.Id)).Select(h=>{Vector3 p=h.Model.position;return (new Vector2(p.x,p.z),256f,256f,320f);}).ToArray();return Interest(regions);
        }
        static int MutationChecks(CityChunk c)
        {
            int pass=0;Set(c,Far());var register=ChunkType.GetMethod("RegisterStaticCollider",Members);var guard=ChunkType.GetMethod("GuardStaticCollisionOwners",Members);
            foreach(string kind in new[]{"trigger","body","move"})
            {
                var obj=new GameObject("synthetic immutable owner "+kind);obj.transform.SetParent(c.transform,false);var box=obj.AddComponent<BoxCollider>();register.Invoke(c,new object[]{box});Need(!box.enabled,"test owner not suppressed");
                if(kind=="trigger")box.isTrigger=true;
                else if(kind=="body")obj.AddComponent<Rigidbody>().isKinematic=true;
                else obj.transform.position+=Vector3.right;
                guard.Invoke(c,null);Need(box.enabled,"changed owner not fail-open: "+kind);Set(c,Far());Need(box.enabled,"changed owner re-suppressed: "+kind);pass++;U.DestroyImmediate(obj);
            }
            Set(c,Interest());return pass;
        }
        static void Tick()
        {
            if(running)return;running=true;EditorApplication.update-=Tick;
            try
            {
                var world=U.FindFirstObjectByType<CityWorld>(FindObjectsInactive.Include);Need(world,"world absent");world.enabled=false;world.Clear();
                string output=SessionState.GetString(Key,"");Directory.CreateDirectory(output);string mode=SessionState.GetString(ModeKey,"");bool adaptive=mode=="B";var result=new Result{mode=mode,tiles=new Tile[Cells.Length]};
                for(int index=0;index<Cells.Length;index++)
                {
                    var cell=Cells[index];var c=Create(world,cell,adaptive?Far():Interest(),out double elapsed);var tile=new Tile{cell=cell.ToString(),buildMs=elapsed,registered=Count(c,"RegisteredStaticColliderCount"),disabledInitial=Count(c,"PolicyDisabledStaticColliderCount")};result.tiles[index]=tile;
                    Need(tile.registered==Expected[index],"wrong eligible count "+tile.cell+" expected="+Expected[index]+" got="+tile.registered+" names="+string.Join(",",c.Houses.Where(h=>Ids.Contains(h.Id)).Select(h=>h.Id+":"+h.Model.GetChild(0).name)));
                    Need(tile.disabledInitial==(adaptive?tile.registered:0),"initial gating wrong");tile.allColliders=c.GetComponentsInChildren<Collider>(true).Length;
                    var before=Visual(c);tile.farImageSha=Image(c,Path.Combine(output,"far-"+index+".png"),out var farPixels);
                    if(adaptive)
                    {
                        Vector2 center=new(cell.x*1024+512,cell.y*1024+512);Set(c,Interest((center,0,1500,1700)));Need(Pending(c),"soft queue missing");
                        while(Pending(c))
                        {
                            int previous=Count(c,"PolicyDisabledStaticColliderCount");var clock=SW.StartNew();Need(Step(c),"queue progress");double ms=clock.Elapsed.TotalMilliseconds;tile.softTotalMs+=ms;tile.softMaxMs=Math.Max(tile.softMaxMs,ms);tile.softCalls++;
                            int after=Count(c,"PolicyDisabledStaticColliderCount");Need(previous-after<=1,"non-atomic soft enable");Need(tile.softCalls<=tile.registered,"queue runaway");
                        }
                        Need(Count(c,"PolicyDisabledStaticColliderCount")==0,"soft restore incomplete");
                        Set(c,Far());Need(Count(c,"PolicyDisabledStaticColliderCount")==tile.registered,"far re-suppress incomplete");Set(c,HardFor(c));tile.hardRestored=tile.registered-Count(c,"PolicyDisabledStaticColliderCount");Need(tile.hardRestored==tile.registered,"hard source union incomplete");
                    }
                    Set(c,Interest());Physics.SyncTransforms();tile.enabledFull=c.GetComponentsInChildren<Collider>(true).Count(k=>k.enabled&&k.gameObject.activeInHierarchy);tile.visualSignature=Visual(c);Need(tile.visualSignature==before,"visual signature changed during gating");tile.fullCollisionSignature=Collision(c);tile.nearRaySignature=RaySignature(c,tile);Need(tile.raysHit>0,"no near hits");tile.nearImageSha=Image(c,Path.Combine(output,"near-"+index+".png"),out var nearPixels);
                    Need(farPixels.Length==nearPixels.Length,"wrong image dimensions");
                    for(int i=0;i<farPixels.Length;i+=3){int delta=Math.Max(Math.Abs(farPixels[i]-nearPixels[i]),Math.Max(Math.Abs(farPixels[i+1]-nearPixels[i+1]),Math.Abs(farPixels[i+2]-nearPixels[i+2])));tile.maxImageDelta=Math.Max(tile.maxImageDelta,delta);if(delta>0)tile.changedImagePixels++;}
                    Need(tile.maxImageDelta<=1,"render changed beyond unchanged A/A 1-code baseline");
                    if(adaptive&&index==0)result.mutationGuards=MutationChecks(c);
                    Dispose(c);Debug.Log($"CITY_STATIC_REGISTRY_TILE {mode} {tile.cell} registered={tile.registered} initialOff={tile.disabledInitial} hard={tile.hardRestored} soft={tile.softCalls} maxSoftMs={tile.softMaxMs:F3} build={tile.buildMs:F3} rays={tile.raysHit}/{tile.rays}");
                }
                File.WriteAllText(Path.Combine(output,"result.json"),JsonUtility.ToJson(result,true));Debug.Log("CITY_STATIC_REGISTRY_PASS "+mode);EditorApplication.isPlaying=false;
            }
            catch(Exception e){failed=true;Debug.LogError("CITY_STATIC_REGISTRY_FAIL "+e);EditorApplication.isPlaying=false;}
        }
    }
}
