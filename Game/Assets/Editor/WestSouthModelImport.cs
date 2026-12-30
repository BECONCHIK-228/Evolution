// QA integrator only. Place under Assets/Editor, import the material first,
// then reimport these three model paths. Does not touch ManualEdits or scenes.
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
namespace Panos.CityEditor
{
    internal sealed class WestSouthModelImport : AssetPostprocessor
    {
        const string BasePath = "Assets/City/Buildings/";
        const string MaterialPath = BasePath + "WestSouth/WestRetail.mat";

        void OnPostprocessModel(GameObject root)
        {
            string id;
            switch (assetPath)
            {
                case BasePath + "Shakhterov58.fbx": id = "250540818432"; break;
                case BasePath + "Shakhterov58B.fbx": id = "250541772800"; break;
                case BasePath + "Shakhterov60.fbx": id = "191090311168"; break;
                default: return;
            }
            var parts = root.GetComponentsInChildren<MeshFilter>(true);
            var col = parts.SingleOrDefault(p => p.name == "COL_" + id);
            if (!col) return; // Intact original FBX
            var close = parts.Single(p => p.name == "West_" + id + "_LOD0");
            var far = parts.Single(p => p.name == "West_" + id + "_LOD1");
            var atlas = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (parts.Length != 3 || !atlas || !col.sharedMesh)
                throw new InvalidOperationException("WestSouth incomplete import " + assetPath);
            foreach (var visual in new[] {close, far})
            {
                foreach (var collider in visual.GetComponents<Collider>())
                    UnityEngine.Object.DestroyImmediate(collider);
                visual.GetComponent<MeshRenderer>().sharedMaterial = atlas;
            }
            var solid = col.GetComponent<MeshCollider>();
            if (!solid) solid = col.gameObject.AddComponent<MeshCollider>();
            solid.sharedMesh = col.sharedMesh;
            var hidden = col.GetComponent<MeshRenderer>();
            hidden.sharedMaterial = atlas;
            hidden.enabled = false;
            var lod = root.GetComponent<LODGroup>();
            if (!lod) lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[] {
                new LOD(.11f, new Renderer[] {close.GetComponent<MeshRenderer>()}),
                new LOD(.0005f, new Renderer[] {far.GetComponent<MeshRenderer>()})
            });
            lod.RecalculateBounds();
        }
    }
}
