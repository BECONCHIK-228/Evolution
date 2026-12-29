using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using SW=System.Diagnostics.Stopwatch;

namespace Panos.CityEditor
{
    // Geometry and face selection fingerprints on the exact native collider
    // triangles; no substitutions of assets or settings in the owner's project.
    public static class CityHeavyStageCacheChecks
    {
        [Serializable] public sealed class Result
        {
            public double[] warmMs;public double coldMs;
            public string geometrySha,selectSha;
            public int meshes,triangles,colliders,rays,raysHit,selected,roots,cacheInvalidationChecks,fallbackChecks;
            public long decodedBytes;
        }
        static readonly string[] Roots={"Шахтёров 81–83 · квартал","Цимлянская — детальный перекрёсток · 157 м"};
        static readonly HashSet<string> PickMeshes=new(){
            "west_parking_apron_reconstruction_Road","interior_road_Road","road_surface_Road",
            "corner_curb_CurbRose","walkway_Walk","outer_verge_Grass","median_foundation_Grass",
            "east_tram_ballast_Gravel","east_branch_curb_Curb"};
        static Vector2Int Cell=>new Vector2Int(0,1);
        static void Need(bool condition,string message){if(!condition)throw new InvalidOperationException(message);}
        static void Put(BinaryWriter w,Vector3 p){w.Write(p.x);w.Write(p.y);w.Write(p.z);}
        static void Put(BinaryWriter w,Vector2 p){w.Write(p.x);w.Write(p.y);}
        static string Hash(MemoryStream s)
        {using var sha=SHA256.Create();return BitConverter.ToString(sha.ComputeHash(s.ToArray())).Replace("-","").ToLowerInvariant();}
        static string PathTo(Transform t,Transform root)
        {return t==root?root.name:PathTo(t.parent,root)+"/"+t.GetSiblingIndex()+":"+t.name;}
        static string Bits(Vector3 p)=>BitConverter.SingleToInt32Bits(p.x).ToString("x8")+","+BitConverter.SingleToInt32Bits(p.y).ToString("x8")+","+BitConverter.SingleToInt32Bits(p.z).ToString("x8");
        static void Fingerprint(CityChunk chunk,Result r,string trace=null)
        {
            using var geom=new MemoryStream();using var rays=new MemoryStream();
            using var g=new BinaryWriter(geom);using var q=new BinaryWriter(rays);
            using var records=trace==null?null:new StreamWriter(trace);
            foreach(string stage in Roots)
            {
                var root=chunk.transform.Find(stage);Need(root,"Missing stage "+stage);r.roots++;
                foreach(var f in root.GetComponentsInChildren<MeshFilter>(true).OrderBy(f=>PathTo(f.transform,root),StringComparer.Ordinal))
                {
                    var m=f.sharedMesh;if(!m)continue;
                    r.meshes++;var v=m.vertices;var t=m.triangles;r.triangles+=t.Length/3;
                    var path=PathTo(f.transform,root);g.Write(path);g.Write(m.name);g.Write(m.vertexCount);g.Write((int)m.indexFormat);
                    Put(g,f.transform.position);Put(g,f.transform.eulerAngles);Put(g,f.transform.lossyScale);
                    Put(g,m.bounds.center);Put(g,m.bounds.size);
                    g.Write(v.Length);foreach(var p in v)Put(g,p);
                    var normals=m.normals;g.Write(normals.Length);foreach(var p in normals)Put(g,p);
                    var uv=m.uv;g.Write(uv.Length);foreach(var p in uv)Put(g,p);
                    g.Write(t.Length);foreach(var index in t)g.Write(index);
                    var col=f.GetComponent<MeshCollider>();
                    if(col){r.colliders++;g.Write(true);g.Write(col.enabled);g.Write(col.convex);g.Write(col.sharedMaterial?col.sharedMaterial.name:"");g.Write(col.sharedMesh?col.sharedMesh.name:"");}
                    else g.Write(false);
                    var rr=f.GetComponent<MeshRenderer>();g.Write(rr?rr.enabled:false);
                    if(rr){g.Write((int)rr.shadowCastingMode);foreach(var mat in rr.sharedMaterials)g.Write(mat?mat.name:"");}
                    if(!col||!col.enabled||!col.sharedMesh||!PickMeshes.Contains(m.name))continue;
                    q.Write(path);q.Write(t.Length);
                    for(int i=0;i<t.Length;i+=3)
                    {
                        var a=f.transform.TransformPoint(v[t[i]]);var b=f.transform.TransformPoint(v[t[i+1]]);
                        var c=f.transform.TransformPoint(v[t[i+2]]);
                        var normal=Vector3.Cross(b-a,c-a);
                        if(normal.sqrMagnitude<=1e-14f)continue;
                        var center=(a+b+c)/3;normal.Normalize();
                        r.rays++;
                        bool hit=col.Raycast(new Ray(center+normal*.02f,-normal),out RaycastHit h,.04f);
                        q.Write(i/3);q.Write(hit);if(!hit){if(records!=null)records.WriteLine(path+"|"+(i/3)+"|MISS");continue;}r.raysHit++;
                        q.Write(h.triangleIndex);Put(q,h.point);Put(q,h.normal);
                        bool selected=chunk.TryRoadFace(h,out var owner,out var corners);q.Write(selected);
                        if(records!=null)records.WriteLine(path+"|"+(i/3)+"|"+h.triangleIndex+"|"+Bits(h.point)+"|"+Bits(h.normal)+"|"+(selected?owner.Id:"none")+"|"+(selected?string.Join(";",corners.Select(Bits)):""));
                        if(selected)
                        {
                            Need(owner!=null&&chunk.Roads.Contains(owner),"Stale Road owner from prior chunk "+path);
                            r.selected++;q.Write(owner.Id);q.Write(corners.Length);foreach(var point in corners)Put(q,point);
                        }
                    }
                }
            }
            g.Flush();q.Flush();r.geometrySha=Hash(geom);r.selectSha=Hash(rays);
            Need(r.selected>12000&&r.raysHit>12000,"Too few native selection probes");
        }
        static int TestCacheInvalidation(Result result)
        {
            var method=typeof(CityChunk).GetMethod("ReadHeavyStage",BindingFlags.Static|BindingFlags.NonPublic);
            if(method==null)return 0; // same harness also builds the untouched A input
            var source=Resources.Load<TextAsset>("Kemerovo/TsimlyanskayaStage");
            var bytes=source.bytes;
            const string assetPath="Assets/__PanosStageCacheAuditTemp.bytes";
            Need(!File.Exists(assetPath),"Scratch cache-test path already exists");
            object[] arg=new object[2];
            try
            {
                TextAsset Import(byte[] data)
                {
                    File.WriteAllBytes(assetPath,data);
                    AssetDatabase.ImportAsset(assetPath,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    return AssetDatabase.LoadAssetAtPath<TextAsset>(assetPath);
                }
                arg[0]=Import(bytes);var first=method.Invoke(null,arg);var second=method.Invoke(null,arg);
                Need(ReferenceEquals(first,second),"Stable imported asset not cached");
                result.cacheInvalidationChecks++;
                var changed=(byte[])bytes.Clone();changed[14]=(byte)(changed[14]=='z'?'y':'z');
                arg[0]=Import(changed);var replacement=method.Invoke(null,arg);
                Need(!ReferenceEquals(first,replacement),"Asset reimport returned stale arrays");
                var newName=(string)((Array)replacement).GetValue(0).GetType().GetField("name",
                    BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).GetValue(((Array)replacement).GetValue(0));
                Need(newName[0]==changed[14],"Cached array does not contain reimported byte");
                result.cacheInvalidationChecks++;
                changed[0]=(byte)'X';arg[0]=Import(changed);
                try{method.Invoke(null,arg);throw new InvalidOperationException("Malformed replacement accepted");}
                catch(TargetInvocationException ex){Need(ex.InnerException is InvalidDataException,"Wrong malformed-asset error");}
                result.cacheInvalidationChecks++;
                arg[0]=Import(bytes);var restored=method.Invoke(null,arg);
                Need(!ReferenceEquals(replacement,restored),"Invalid asset retained as cache");
                result.cacheInvalidationChecks++;
                // Local cache entry uses one resource and one version. Global entries
                // clear across an actual explicit lifecycle call (domain reload off).
                typeof(CityChunk).GetMethod("ClearHeavyStageReadCache",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null);
                foreach(var field in new[]{"quarter8183ReadCache","tsimlyanskayaReadCache"})
                    Need(typeof(CityChunk).GetField(field,BindingFlags.Static|BindingFlags.NonPublic).GetValue(null)==null,"Static cache not cleared");
                result.cacheInvalidationChecks++;
            }
            finally{AssetDatabase.DeleteAsset(assetPath);}
            return result.cacheInvalidationChecks;
        }
        public static void Run()
        {
            var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-panosHeavyCacheOutput");
            Need(arg>=0,"-panosHeavyCacheOutput <json>");
            EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();Need(w,"Missing CityWorld");
            var p=new Vector3(700,20,1450);
            bool q=EditorPrefs.GetBool(CityChunk.Quarter8183Preference,true),j=EditorPrefs.GetBool(CityChunk.JunctionStagePreference,true);
            var result=new Result{warmMs=new double[7]};
            try
            {
                EditorPrefs.SetBool(CityChunk.Quarter8183Preference,true);EditorPrefs.SetBool(CityChunk.JunctionStagePreference,true);
                w.ShowArea(new Vector3(-1290,15,-1064),2);
                for(int i=0;i<8;i++)
                {
                    w.Clear();var timer=SW.StartNew();w.ShowArea(p,0);timer.Stop();Physics.SyncTransforms();
                    var chunk=w.LoadedChunk(Cell);
                    Need(chunk&&chunk.Shakhterov8183YardActive&&chunk.TsimlyanskayaStageActive,"Stage missing");
                    if(i==0)result.coldMs=timer.Elapsed.TotalMilliseconds;else result.warmMs[i-1]=timer.Elapsed.TotalMilliseconds;
                    Debug.Log($"HEAVY_STAGE_CACHE_SAMPLE {i} {timer.Elapsed.TotalMilliseconds:F3}ms");
                }
                var last=w.LoadedChunk(Cell);Fingerprint(last,result,args[arg+1]+".faces.txt");
                result.decodedBytes=Resources.Load<TextAsset>("Kemerovo/Shakhterov8183Yard").bytes.LongLength+
                    Resources.Load<TextAsset>("Kemerovo/TsimlyanskayaStage").bytes.LongLength;
                Debug.Log($"HEAVY_STAGE_CACHE_FINGERPRINT geometry={result.geometrySha} faces={result.selectSha} rays={result.rays} hits={result.raysHit} picks={result.selected}");
                EditorPrefs.SetBool(CityChunk.Quarter8183Preference,false);w.Rebuild(Cell);
                Need(!w.LoadedChunk(Cell).Shakhterov8183YardActive&&w.LoadedChunk(Cell).TsimlyanskayaStageActive,
                    "Quarter fallback changed junction");
                result.fallbackChecks++;
                EditorPrefs.SetBool(CityChunk.JunctionStagePreference,false);w.Rebuild(Cell);
                Need(!w.LoadedChunk(Cell).TsimlyanskayaStageActive,"Junction fallback inactive");
                result.fallbackChecks++;
                EditorPrefs.SetBool(CityChunk.Quarter8183Preference,true);EditorPrefs.SetBool(CityChunk.JunctionStagePreference,true);
                w.Rebuild(Cell);Need(w.LoadedChunk(Cell).Shakhterov8183YardActive&&w.LoadedChunk(Cell).TsimlyanskayaStageActive,
                    "Restored stages lost");result.fallbackChecks++;
                var restore=new Result();Fingerprint(w.LoadedChunk(Cell),restore);
                Need(restore.selectSha==result.selectSha&&restore.geometrySha==result.geometrySha,"Restored stage fingerprint differs");
                result.fallbackChecks++;
                TestCacheInvalidation(result);
                File.WriteAllText(args[arg+1],JsonUtility.ToJson(result,true));
                Debug.Log($"HEAVY_STAGE_CACHE_PASS fallback={result.fallbackChecks} invalidation={result.cacheInvalidationChecks}");
            }
            finally
            {EditorPrefs.SetBool(CityChunk.Quarter8183Preference,q);EditorPrefs.SetBool(CityChunk.JunctionStagePreference,j);w.Clear();}
        }
    }
}
