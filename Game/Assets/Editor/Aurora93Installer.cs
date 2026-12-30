// Build the three explicit LOD prefabs from source FBX, without mutating ManualEdits or scene.
using System;
using System.Linq;
using UnityEngine;
using UnityEditor;
namespace Panos.CityEditor
{
    public static class Aurora93Installer
    {
        const string Dir="Assets/City/Buildings/Aurora93/";
        static readonly string[] Ids={"89918219264","89918227456","89918242816"};
        [MenuItem("pAnos/Кемерово/Детализация/Собрать дома 93, 93А и 93Д")]
        public static void BuildPrefabs()
        {
            var mat=AssetDatabase.LoadAssetAtPath<Material>(Dir+"Aurora93_Atlas.mat");
            if(!mat||!mat.GetTexture("_BaseMap"))throw new InvalidOperationException("Aurora93 atlas/material missing.");
            foreach(var id in Ids)
            {
                var name="House_"+id;
                string src=Dir+name+".fbx", path=Dir+name+".prefab";
                var input=AssetDatabase.LoadAssetAtPath<GameObject>(src);
                if(!input)throw new InvalidOperationException("Missing "+src);
                var obj=(GameObject)PrefabUtility.InstantiatePrefab(input);
                try
                {
                    PrefabUtility.UnpackPrefabInstance(obj,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
                    obj.name=name;
                    foreach(var existing in obj.GetComponentsInChildren<LODGroup>(true))UnityEngine.Object.DestroyImmediate(existing);
                    var fs=obj.GetComponentsInChildren<MeshFilter>(true);
                    GameObject Find(string suffix)=>fs.Single(x=>x.sharedMesh&&x.name.EndsWith(suffix,StringComparison.Ordinal)).gameObject;
                    var l0=Find("_LOD0");var l1=Find("_LOD1");var c=Find("_Collision");
                    foreach(var o in new[]{l0,l1,c})o.SetActive(true);
                    var r0=l0.GetComponent<MeshRenderer>();var r1=l1.GetComponent<MeshRenderer>();
                    foreach(var rr in new[]{r0,r1})
                    { if(!rr)throw new InvalidOperationException("Missing LOD renderer "+id);rr.enabled=true;rr.sharedMaterials=Enumerable.Repeat(mat,rr.sharedMaterials.Length).ToArray(); }
                    foreach(var r in c.GetComponents<MeshRenderer>())UnityEngine.Object.DestroyImmediate(r);
                    foreach(var priorCollider in obj.GetComponentsInChildren<Collider>(true))UnityEngine.Object.DestroyImmediate(priorCollider);
                    var meshCollider=c.AddComponent<MeshCollider>();meshCollider.sharedMesh=c.GetComponent<MeshFilter>().sharedMesh;meshCollider.convex=false;
                    if(meshCollider.sharedMesh.triangles.Length/3>500)throw new InvalidOperationException("Detailed mesh collider not allowed "+id);
                    var group=obj.AddComponent<LODGroup>();group.fadeMode=LODFadeMode.None;group.SetLODs(new[]{new LOD(.18f,new Renderer[]{r0}),new LOD(.002f,new Renderer[]{r1})});group.RecalculateBounds();
                    var prefab=PrefabUtility.SaveAsPrefabAsset(obj,path);if(!prefab)throw new InvalidOperationException("Save prefab failed "+path);
                    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(prefab,out string guid,out long localId);
                    Debug.Log($"AURORA93_PREFAB {id} {guid} {localId} LOD0={l0.GetComponent<MeshFilter>().sharedMesh.triangles.Length/3} LOD1={l1.GetComponent<MeshFilter>().sharedMesh.triangles.Length/3} collider={meshCollider.sharedMesh.triangles.Length/3} bounds={group.size:F3}");
                }
                finally{UnityEngine.Object.DestroyImmediate(obj);}
            }
            AssetDatabase.SaveAssets();AssetDatabase.Refresh();
        }
    }
}
