using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Object=UnityEngine.Object;
using SW=System.Diagnostics.Stopwatch;

namespace Panos.CityEditor
{
    // Exact references of generated/leased assets, not an ambiguous global
    // process counter. Separate transient inventory is recorded for diagnosis.
    [InitializeOnLoad]
    public static class CityOwnedAssetChecks
    {
        const string Key="Panos.OwnedAssetChecks.Output";
        static readonly BindingFlags Members=BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public;
        static readonly Vector2Int Cell=new Vector2Int(0,1);
        static readonly Vector3 Target=new Vector3(700,20,1450);
        [Serializable] public sealed class Report
        {
            public string mode;public int rounds,ownedMeshesChecked,ownedMaterialsChecked,aliveOwnedMeshes,aliveOwnedMaterials,
                importedMeshesPreserved,transientMeshesBefore,transientMeshesAfter,transientMaterialsBefore,transientMaterialsAfter,pendingCases;
        }
        static void Need(bool b,string text){if(!b)throw new InvalidOperationException(text);}
        static Mesh[] OwnedMeshes(CityChunk chunk)=>
            ((List<Mesh>)typeof(CityChunk).GetField("ownedMeshes",Members).GetValue(chunk)).Where(m=>m).Distinct().ToArray();
        static Material[] OwnedMaterials(CityChunk chunk)
        {
            var set=new HashSet<Material>();
            var glass=typeof(CityChunk).GetField("minersOwnedGlass",Members)?.GetValue(chunk) as Material;
            if(glass)set.Add(glass);
            // Stage color caches are scoped to their generated owner. Do not
            // confuse other renderer shared materials with owned variants.
            var type=typeof(CityChunk).Assembly.GetType("Panos.City.CityStageMaterialCache");
            if(type!=null)
                foreach(var cache in chunk.GetComponentsInChildren(type,true))
                    if(cache)
                    {
                        var values=type.GetField("variants",Members).GetValue(cache) as System.Collections.IDictionary;
                        foreach(var value in values.Values)if(value is Material m&&m)set.Add(m);
                    }
            return set.ToArray();
        }
        static Mesh[] Imported(CityChunk c)=>c.GetComponentsInChildren<MeshFilter>(true).Select(f=>f.sharedMesh)
            .Where(m=>m&&EditorUtility.IsPersistent(m)).Distinct().Take(32).ToArray();
        static int Transient<T>() where T:Object=>Resources.FindObjectsOfTypeAll<T>().Count(x=>x&&!EditorUtility.IsPersistent(x));
        static void Check(Report r,Mesh[] meshes,Material[] mats,Mesh[] imported)
        {
            r.ownedMeshesChecked+=meshes.Length;r.ownedMaterialsChecked+=mats.Length;
            r.aliveOwnedMeshes+=meshes.Count(m=>m);r.aliveOwnedMaterials+=mats.Count(m=>m);
            r.importedMeshesPreserved+=imported.Count(m=>m);r.rounds++;
            Need(meshes.All(m=>!m),"Owned meshes survived destruction: "+string.Join(",",meshes.Where(m=>m).Take(8).Select(m=>m.name)));
            Need(mats.All(m=>!m),"Owned materials survived destruction: "+string.Join(",",mats.Where(m=>m).Select(m=>m.name)));
            Need(imported.All(m=>m),"Imported FBX shared mesh destroyed");
        }
        static string Arg()
        {var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-panosCleanupOutput");Need(arg>=0,"-panosCleanupOutput");return args[arg+1];}
        static void Record(Report r,string output)
        {
            r.transientMeshesAfter=Transient<Mesh>();r.transientMaterialsAfter=Transient<Material>();
            File.WriteAllText(output,JsonUtility.ToJson(r,true));
            Debug.Log($"CITY_OWNED_ASSETS_PASS {r.mode} rounds={r.rounds} meshes={r.ownedMeshesChecked} mats={r.ownedMaterialsChecked} alive={r.aliveOwnedMeshes}/{r.aliveOwnedMaterials} importedPreserved={r.importedMeshesPreserved} inventory={r.transientMeshesBefore}/{r.transientMeshesAfter}+{r.transientMaterialsBefore}/{r.transientMaterialsAfter} pending={r.pendingCases}");
        }
        public static void RunEditor()
        {
            var output=Arg();EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");
            var world=Object.FindFirstObjectByType<CityWorld>();Need(world,"No CityWorld");
            var r=new Report{mode="EditMode"};
            try
            {
                world.ShowArea(Target,0);
                var first=world.LoadedChunk(Cell);
                var mm=OwnedMeshes(first);var ma=OwnedMaterials(first);var imported=Imported(first);
                Need(mm.Length>400,"Wrong authored chunk");
                world.Clear();Check(r,mm,ma,imported);
                r.transientMeshesBefore=Transient<Mesh>();r.transientMaterialsBefore=Transient<Material>();
                world.ShowArea(Target,0);
                for(int i=0;i<5;i++)
                {
                    var c=world.LoadedChunk(Cell);mm=OwnedMeshes(c);ma=OwnedMaterials(c);imported=Imported(c);
                    world.Rebuild(Cell);Check(r,mm,ma,imported);
                    Need(world.LoadedChunk(Cell)&&world.LoadedChunk(Cell).Shakhterov8183YardActive,"Rebuild lost authored stage");
                }
                var last=world.LoadedChunk(Cell);mm=OwnedMeshes(last);ma=OwnedMaterials(last);imported=Imported(last);
                world.Clear();Check(r,mm,ma,imported);Need(world.LoadedCount==0,"Clear failed");
                Record(r,output);
            }
            finally{world.Clear();}
        }
        // Play Mode is state-driven, with destruction verified only after two
        // actual frames. Use -executeMethod ...RunPlay without -quit; exits itself.
        static CityWorld playWorld;static Report playReport;static Mesh[] oldMeshes,oldImported;static Material[] oldMaterials;
        static int targetFrame,step;static bool failed;
        static CityOwnedAssetChecks()
        {
            if(!string.IsNullOrEmpty(SessionState.GetString(Key,"")))
                EditorApplication.playModeStateChanged+=PlayChanged;
        }
        public static void RunPlay()
        {
            EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");
            SessionState.SetString(Key,Arg());EditorApplication.playModeStateChanged-=PlayChanged;
            EditorApplication.playModeStateChanged+=PlayChanged;EditorApplication.isPlaying=true;
        }
        static void PlayChanged(PlayModeStateChange change)
        {
            if(string.IsNullOrEmpty(SessionState.GetString(Key,"")))return;
            if(change==PlayModeStateChange.EnteredPlayMode)
            {
                playReport=new Report{mode="PlayMode"};step=0;targetFrame=Time.frameCount+2;
                EditorApplication.update-=PlayTick;EditorApplication.update+=PlayTick;
            }
            else if(change==PlayModeStateChange.EnteredEditMode)
            {
                SessionState.EraseString(Key);EditorApplication.playModeStateChanged-=PlayChanged;
                EditorApplication.Exit(failed?1:0);
            }
        }
        static void PlayTick()
        {
            if(Time.frameCount<targetFrame)return;
            try
            {
                if(step==0)
                {
                    playWorld=Object.FindFirstObjectByType<CityWorld>();Need(playWorld,"No Play world");
                    playWorld.enabled=false;playWorld.Clear();playWorld.ShowArea(Target,0);
                    var chunk=playWorld.LoadedChunk(Cell);oldMeshes=OwnedMeshes(chunk);oldMaterials=OwnedMaterials(chunk);oldImported=Imported(chunk);
                    Need(oldMeshes.Length>400,"Wrong authored Play chunk");
                    playWorld.Clear();step=1;targetFrame=Time.frameCount+2;return;
                }
                Check(playReport,oldMeshes,oldMaterials,oldImported);
                if(step==1)
                {playReport.transientMeshesBefore=Transient<Mesh>();playReport.transientMaterialsBefore=Transient<Material>();}
                if(step<=4)
                {
                    playWorld.ShowArea(Target,0);var c=playWorld.LoadedChunk(Cell);
                    oldMeshes=OwnedMeshes(c);oldMaterials=OwnedMaterials(c);oldImported=Imported(c);
                    // Rebuild and Clear alternate; warm-retention is not evicted here.
                    if(step%2==0)playWorld.Clear();else playWorld.Rebuild(Cell);
                    step++;targetFrame=Time.frameCount+2;return;
                }
                // On scheduler variant only: cancel an actual in-flight builder;
                // old world has no BeginBuild/CancelBuild.
                var begin=typeof(CityWorld).GetMethod("BeginBuild",Members);
                var advance=typeof(CityWorld).GetMethod("AdvanceBuild",Members);
                var cancel=typeof(CityWorld).GetMethod("CancelBuild",Members);
                if(begin!=null&&advance!=null&&cancel!=null&&playReport.pendingCases==0)
                {
                    playWorld.Clear();Need((bool)begin.Invoke(playWorld,new object[]{Cell}),"Pending begin failed");
                    // Advance until the first substantial owned data exists without publishing.
                    for(int i=0;i<18;i++)
                    {
                        advance.Invoke(playWorld,new object[]{SW.GetTimestamp(),.05,false});
                        Need(playWorld.LoadedChunk(Cell)==null,"Pending test finished before cancel");
                    }
                    var c=(CityChunk)typeof(CityWorld).GetField("building",Members).GetValue(playWorld);
                    Need(c,"Pending chunk absent");
                    oldMeshes=OwnedMeshes(c);oldMaterials=OwnedMaterials(c);oldImported=Imported(c);
                    cancel.Invoke(playWorld,null);playReport.pendingCases++;
                    step++;targetFrame=Time.frameCount+2;return;
                }
                playWorld.Clear();Record(playReport,SessionState.GetString(Key,""));
                EditorApplication.update-=PlayTick;EditorApplication.isPlaying=false;
            }
            catch(Exception e)
            {
                failed=true;Debug.LogError("CITY_OWNED_ASSETS_FAIL "+e);
                EditorApplication.update-=PlayTick;EditorApplication.isPlaying=false;
            }
        }
    }
}
