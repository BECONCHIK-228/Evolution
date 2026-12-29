#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using U=UnityEngine.Object;

namespace Panos.CityEditor
{
    // Explicit, batch-safe installation of three newly scoped prefab assets.
    // No existing building override, model, scene or user-authored record is edited.
    public static class CityAurora91Editor
    {
        const string Base="Assets/City/Buildings/Aurora91/";
        static readonly string[] Names={"Shakhterov91","Shakhterov91A","AuroraCourtService360988790"};
        static readonly string[] Ids={"194199482368","89918309376","369652520960"};
        static void Check(bool v,string reason){if(!v)throw new InvalidDataException(reason);}
        static long Tris(IEnumerable<MeshRenderer> r)=>r.Sum(v=>{var f=v.GetComponent<MeshFilter>();return f&&f.sharedMesh?f.sharedMesh.GetIndexCount(0)/3L+Enumerable.Range(1,f.sharedMesh.subMeshCount-1).Sum(s=>f.sharedMesh.GetIndexCount(s)/3L):0L;});
        public static void InstallPrefabs()
        {
            for(int i=0;i<Names.Length;i++)
            {
                var name=Names[i];var asset=AssetDatabase.LoadAssetAtPath<GameObject>(Base+name+".fbx");Check(asset,"Missing scoped FBX "+name);
                var root=(GameObject)PrefabUtility.InstantiatePrefab(asset);
                try
                {
                    // Unpack this new instance only, retaining the exact imported transforms and mesh references.
                    PrefabUtility.UnpackPrefabInstance(root,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
                    root.name=name;
                    foreach(var old in root.GetComponentsInChildren<LODGroup>(true))U.DestroyImmediate(old);
                    foreach(var old in root.GetComponentsInChildren<Collider>(true))U.DestroyImmediate(old);
                    var mr=root.GetComponentsInChildren<MeshRenderer>(true);
                    var near=mr.Where(r=>r.name.EndsWith("_LOD0",StringComparison.Ordinal)).ToArray();
                    var far=mr.Where(r=>r.name.EndsWith("_LOD1",StringComparison.Ordinal)).ToArray();
                    var collision=mr.Where(r=>r.name.EndsWith("_Collision",StringComparison.Ordinal)).ToArray();
                    Check(near.Length>=1&&far.Length>=1&&collision.Length==1,$"Missing LOD or dedicated collision for {name}: {near.Length}/{far.Length}/{collision.Length}");
                    Check(near.Length+far.Length+1==mr.Length,"Unexpected extra visual mesh "+name);
                    foreach(var r in near.Concat(far))
                    {
                        r.enabled=true;
                        Check(r.sharedMaterials.All(m=>m&&AssetDatabase.GetAssetPath(m).StartsWith(Base,StringComparison.Ordinal)),"Unresolved shared material "+r.name);
                    }
                    var shell=collision[0];var mf=shell.GetComponent<MeshFilter>();Check(mf&&mf.sharedMesh,"No physical mesh "+name);shell.enabled=false;
                    var mc=shell.gameObject.AddComponent<MeshCollider>();mc.sharedMesh=mf.sharedMesh;mc.convex=false;
                    var lod=root.AddComponent<LODGroup>();lod.fadeMode=LODFadeMode.None;lod.SetLODs(new[]{new LOD(.11f,near),new LOD(.0005f,far)});lod.RecalculateBounds();
                    var nt=Tris(near);var ft=Tris(far);var ct=Tris(collision);
                    Check(nt>0&&ft>0&&ft<nt&&ct>0&&ct<1500,$"Invalid model complexity {name}: {nt}/{ft}/{ct}");
                    var path=Base+name+".prefab";var saved=PrefabUtility.SaveAsPrefabAsset(root,path);Check(saved,"Save failed "+name);
                    Check(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(saved,out string guid,out long fileId),"Prefab registration failed "+name);
                    Debug.Log($"AURORA91_PREFAB id={Ids[i]} name={name} guid={guid} fileID={fileId} LOD0={nt} LOD1={ft} colliderTriangles={ct} materials={near.Concat(far).SelectMany(r=>r.sharedMaterials).Distinct().Count()}");
                }
                finally{U.DestroyImmediate(root);}
            }
            AssetDatabase.SaveAssets();AssetDatabase.Refresh();Debug.Log("AURORA91_PREFABS_PASS");
        }
        public static void VerifyPrefabs()
        {
            foreach(var name in Names)
            {
                var root=AssetDatabase.LoadAssetAtPath<GameObject>(Base+name+".prefab");Check(root,"No prefab "+name);
                var lod=root.GetComponent<LODGroup>();var col=root.GetComponentsInChildren<MeshCollider>(true);
                Check(lod&&lod.lodCount==2&&col.Length==1&&col[0].sharedMesh&&!col[0].convex,"Invalid prefab "+name);
                Check(col[0].name.EndsWith("_Collision",StringComparison.Ordinal)&&!col[0].GetComponent<MeshRenderer>().enabled,"Invisible collidable envelope expected "+name);
            }
            Debug.Log("AURORA91_VERIFY_PASS");
        }
    }
}
#endif
