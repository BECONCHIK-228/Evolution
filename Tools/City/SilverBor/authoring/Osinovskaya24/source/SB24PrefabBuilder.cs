// Optional standalone QA import. This does not register overrides or edit a scene.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;
namespace Panos.CityEditor
{
    public static class SB24PrefabBuilder
    {
        const string Dir="Assets/City/Buildings/SB24/";
        [Serializable] public sealed class Manifest { public Spec[] models; }
        [Serializable] public sealed class Spec { public string id,fbx; public float lod; public Surface[] materialSpecs; }
        [Serializable] public sealed class Surface { public string name,albedoPath; public float smoothness,metallic; }
        static void Require(bool ok,string detail) {if(!ok) throw new InvalidDataException(detail);}
        static void Folder(string leaf)
        {
            if(!AssetDatabase.IsValidFolder(Dir+leaf))
                AssetDatabase.CreateFolder(Dir.TrimEnd('/'),leaf);
        }
        public static void Build()
        {
            Require(Application.isBatchMode,"Run in isolated batch QA only");
            var list=JsonUtility.FromJson<Manifest>(File.ReadAllText(Dir+"integration_manifest.json")).models;
            string[] ids={"846162293760","1240244360192","846162292736","1240244361216","1371541043200"};
            Require(ids.SequenceEqual(list.Select(x=>x.id)),"Unexpected KMC identities");
            Folder("Materials");
            Folder("Prefabs");
            var texPath=Dir+"models/textures/SB24.png";
            var tex=AssetImporter.GetAtPath(texPath) as TextureImporter;
            Require(tex,texPath);
            tex.sRGBTexture=true;
            tex.mipmapEnabled=true;
            tex.isReadable=false;
            tex.wrapMode=TextureWrapMode.Clamp;
            tex.filterMode=FilterMode.Trilinear;
            tex.maxTextureSize=2048;
            tex.anisoLevel=4;
            tex.textureCompression=TextureImporterCompression.CompressedHQ;
            tex.SaveAndReimport();
            var atlas=AssetDatabase.LoadAssetAtPath<Texture2D>(texPath);
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            Require(atlas && shader,"SB24 atlas or Lit shader unavailable");
            var shared=new Dictionary<string,Material>();
            foreach(var s in list[0].materialSpecs)
            {
                Require(s.name=="SB24_Mineral"||s.name=="SB24_Glass","Unknown surface");
                string path=Dir+"Materials/"+s.name+".mat";
                var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(!mat){mat=new Material(shader){name=s.name};AssetDatabase.CreateAsset(mat,path);}
                mat.shader=shader;
                mat.SetTexture("_BaseMap",atlas);
                mat.SetColor("_BaseColor",Color.white);
                mat.SetFloat("_Metallic",s.metallic);
                mat.SetFloat("_Smoothness",s.smoothness);
                EditorUtility.SetDirty(mat);
                shared.Add(s.name,mat);
            }
            for(int index=0;index<list.Length;index++)
            {
                var spec=list[index];
                Require(spec.fbx=="models/SB24K"+(index+1)+".fbx",spec.fbx);
                var path=Dir+spec.fbx;
                var importer=AssetImporter.GetAtPath(path) as ModelImporter;
                Require(importer,path);
                importer.globalScale=1;
                importer.useFileScale=true;
                importer.bakeAxisConversion=false;
                importer.importAnimation=false;
                importer.importLights=false;
                importer.importCameras=false;
                importer.addCollider=false;
                importer.isReadable=false;
                importer.importNormals=ModelImporterNormals.Import;
                importer.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
                importer.SaveAndReimport();
                var root=new GameObject("House_"+spec.id);
                try
                {
                    var model=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path),root.transform,false);
                    foreach(var nested in model.GetComponentsInChildren<LODGroup>(true))Object.DestroyImmediate(nested);
                    var meshes=model.GetComponentsInChildren<MeshFilter>(true);
                    Require(meshes.Length==3,spec.id);
                    MeshFilter Part(string suffix)=>meshes.Single(f=>f.sharedMesh.name.EndsWith(suffix)||f.name.EndsWith(suffix));
                    var body=Part("_Collision");
                    Object.DestroyImmediate(body.GetComponent<MeshRenderer>());
                    var collider=body.gameObject.AddComponent<MeshCollider>();
                    collider.sharedMesh=body.sharedMesh;
                    Renderer[] Level(string suffix)
                    {
                        var r=Part(suffix).GetComponent<MeshRenderer>();
                        r.sharedMaterials=r.sharedMaterials.Select(a=>shared[a.name]).ToArray();
                        return new Renderer[]{r};
                    }
                    var group=root.AddComponent<LODGroup>();
                    group.SetLODs(new[]{new LOD(spec.lod,Level("_LOD0")),new LOD(.0005f,Level("_LOD1"))});
                    group.RecalculateBounds();
                    Require(PrefabUtility.SaveAsPrefabAsset(root,Dir+"Prefabs/"+root.name+".prefab"),root.name);
                }
                finally{Object.DestroyImmediate(root);}
            }
            AssetDatabase.SaveAssets();
        }
    }
}
