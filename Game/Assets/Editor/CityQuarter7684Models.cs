using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;
namespace Panos.CityEditor
{
    // One scoped importer for the sector's art; no global AssetPostprocessor.
    public static class CityQuarter7684Models
    {
        const string Base="Assets/City/Buildings/Quarter7684";
        [Serializable] public sealed class Mater { public string name, albedoPath,normalPath; public float[] baseColor; public float smoothness=.20f,metallic; public bool clamp,cutout,transparent,doubleSided; }
        [Serializable] public sealed class Item { public string id,fbx; public Mater[] materials; public float lod=.035f; public bool bakeAxis; public bool modelReadable; }
        [Serializable] public sealed class Manifest { public Item[] models; }
        static readonly string[] ids={"505042350080","155832279040","157899694080","157900721152","157423711232","247203751936","157900722176","247203753984"};
        static void Check(bool yes,string s){if(!yes) throw new InvalidDataException(s);}
        static bool Tagged(Transform tf,Transform root,string tag){for(;tf&&tf!=root;tf=tf.parent)if(tf.name.IndexOf(tag,StringComparison.OrdinalIgnoreCase)>=0)return true;return false;}
        static string PathInside(string path){
            Check(path!=null&&path.StartsWith(Base+"/",StringComparison.Ordinal)&&!path.Contains("..")&&!path.Contains("\\"),"Invalid sector path: "+path);return path;}
        static void Folder(string path){path=path.Replace('\\','/');if(AssetDatabase.IsValidFolder(path))return; string parent=Path.GetDirectoryName(path).Replace('\\','/');Folder(parent);AssetDatabase.CreateFolder(parent,Path.GetFileName(path));}
        static Texture2D Texture(string path,bool n,bool clamp)
        {
            if(string.IsNullOrEmpty(path))return null;path=PathInside(path);
            var ti=AssetImporter.GetAtPath(path) as TextureImporter;Check(ti,"Missing texture "+path);
            var type=n?TextureImporterType.NormalMap:TextureImporterType.Default;var wrap=clamp?TextureWrapMode.Clamp:TextureWrapMode.Repeat;
            if(ti.textureType!=type||ti.sRGBTexture==n||!ti.mipmapEnabled||ti.isReadable||ti.wrapMode!=wrap||ti.anisoLevel<2){
                ti.textureType=type;ti.sRGBTexture=!n;ti.mipmapEnabled=true;ti.isReadable=false;ti.wrapMode=wrap;ti.filterMode=FilterMode.Trilinear;ti.anisoLevel=4;ti.SaveAndReimport();}
            var t=AssetDatabase.LoadAssetAtPath<Texture2D>(path);Check(t,"Import texture "+path);return t;
        }
        static Material BuildMat(Mater m)
        {
            Check(!string.IsNullOrWhiteSpace(m.name)&&m.name.IndexOfAny(Path.GetInvalidFileNameChars())<0&&!m.name.Contains(".."),"Material name");
            string folder=Base+"/Materials"; Folder(folder);string path=folder+"/"+m.name+".mat";
            var a=AssetDatabase.LoadAssetAtPath<Material>(path);var shader=Shader.Find("Universal Render Pipeline/Lit");Check(shader,"URP Lit");
            if(!a){a=new Material(shader){name=m.name};AssetDatabase.CreateAsset(a,path);}
            a.shader=shader;var rgb=m.baseColor;
            Check(rgb!=null&&rgb.Length>=3&&rgb.Take(3).All(v=>float.IsFinite(v)&&v>=0&&v<=1.001f),"Material RGB "+m.name);
            var color=new Color(rgb[0],rgb[1],rgb[2],rgb.Length>3?rgb[3]:1);
            a.SetColor("_BaseColor",color);a.SetColor("_Color",color);
            a.SetFloat("_Metallic",m.metallic);a.SetFloat("_Smoothness",m.smoothness);
            var albedo=Texture(m.albedoPath,false,m.clamp);var normal=Texture(m.normalPath,true,m.clamp);
            a.SetTexture("_BaseMap",albedo);a.SetTexture("_BumpMap",normal);if(normal)a.EnableKeyword("_NORMALMAP");else a.DisableKeyword("_NORMALMAP");
            if(m.doubleSided)a.SetFloat("_Cull",0);
            if(m.cutout){a.SetFloat("_AlphaClip",1);a.SetFloat("_Cutoff",.42f);a.EnableKeyword("_ALPHATEST_ON");a.renderQueue=2450;}
            if(m.transparent){a.SetFloat("_Surface",1);a.SetFloat("_SrcBlend",(float)UnityEngine.Rendering.BlendMode.SrcAlpha);a.SetFloat("_DstBlend",(float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);a.SetFloat("_ZWrite",0);a.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");a.renderQueue=3000;}
            EditorUtility.SetDirty(a);return a;
        }
        static void BuildOne(Item b,Dictionary<string,Material> materials)
        {
            Check(ids.Contains(b.id),"Foreign building");Check(b.lod>.004f&&b.lod<.50f,"LOD threshold out of range");
            var fbx=PathInside(b.fbx);Check(fbx.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase),"Not an FBX");
            var importer=AssetImporter.GetAtPath(fbx) as ModelImporter;Check(importer,"No FBX "+fbx);
            importer.globalScale=1;importer.useFileScale=true;importer.bakeAxisConversion=b.bakeAxis;importer.addCollider=false;
            importer.importCameras=false;importer.importLights=false;importer.importAnimation=false;
            // Host uses a mirrored transform for Blender-shaped local X/Z. Unity requires CPU mesh
            // data for triangle cooking in non-default/mirrored configurations. The large visual
            // FBXs remain non-readable unless specifically needed by the asset.
            importer.isReadable=b.modelReadable;importer.SaveAndReimport();
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(fbx);Check(asset,"Failed to import: "+fbx);
            var root=new GameObject("House_"+b.id);var near=new List<Renderer>();var far=new List<Renderer>();
            try {
                var obj=Object.Instantiate(asset,root.transform,false);obj.name="Model";
                // Some FBXs with _LOD0/_LOD1 names import an automatic LODGroup. Fold its
                // renderer membership into a single building LOD owner; no nested controls.
                var authored=new HashSet<Renderer>();
                foreach(var g in obj.GetComponentsInChildren<LODGroup>(true)){var lv=g.GetLODs();if(lv.Length>=2)foreach(var rr in lv.Skip(1).SelectMany(l=>l.renderers))if(rr)authored.Add(rr);Object.DestroyImmediate(g);}
                int physics=0;
                foreach(var f in obj.GetComponentsInChildren<MeshFilter>(true)){
                    var renderer=f.GetComponent<MeshRenderer>();if(!renderer||!f.sharedMesh)continue;
                    bool col=Tagged(f.transform,root.transform,"_Collision")||f.sharedMesh.name.IndexOf("_Collision",StringComparison.OrdinalIgnoreCase)>=0;
                    if(col){Object.DestroyImmediate(renderer);var mc=f.GetComponent<MeshCollider>();if(!mc)mc=f.gameObject.AddComponent<MeshCollider>();mc.sharedMesh=f.sharedMesh;physics++;continue;}
                    var matched=renderer.sharedMaterials.Select(m=>{
                        Check(m!=null,"Missing FBX material "+f.name);
                        if(!materials.TryGetValue(m.name,out var a))throw new InvalidDataException("Undeclared material "+m.name+" ("+b.id+"/"+f.name+")");return a;
                    }).ToArray();renderer.sharedMaterials=matched;
                    bool distant=Tagged(f.transform,root.transform,"_LOD1")||f.sharedMesh.name.IndexOf("_LOD1",StringComparison.OrdinalIgnoreCase)>=0||authored.Contains(renderer);
                    (distant?far:near).Add(renderer);
                }
                Check(physics>0&&near.Count>0&&far.Count>0,"No authored collisions or LOD0/LOD1 groups "+b.id+" (near="+near.Count+", far="+far.Count+", col="+physics+")");
                var group=root.AddComponent<LODGroup>();group.SetLODs(new[]{new LOD(b.lod,near.ToArray()),new LOD(.0005f,far.ToArray())});group.RecalculateBounds();
                Folder(Base+"/Prefabs");var prefab=PrefabUtility.SaveAsPrefabAsset(root,Base+"/Prefabs/House_"+b.id+".prefab");Check(prefab,"Failed to save "+b.id);
                Debug.Log($"QUARTER7684_ART id={b.id} near={near.Count} far={far.Count} phys={physics}");
            } finally {Object.DestroyImmediate(root);}
        }
        public static void Build()
        {
            Check(Application.isBatchMode,"Use an isolated QA project.");var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-quarterModels");Check(arg>=0&&arg+1<args.Length,"-quarterModels <path>");
            var manifest=JsonUtility.FromJson<Manifest>(File.ReadAllText(args[arg+1]));Check(manifest?.models?.Length>0,"Missing manifest");
            var materials=new Dictionary<string,Material>();var definitions=new Dictionary<string,string>();
            foreach(var m in manifest.models.SelectMany(b=>b.materials??Array.Empty<Mater>())){var desc=JsonUtility.ToJson(m);
                if(definitions.TryGetValue(m.name,out var prior))Check(prior==desc,"Conflicting material dictionary "+m.name);
                else {definitions[m.name]=desc;materials[m.name]=BuildMat(m);}}
            AssetDatabase.SaveAssets();foreach(var b in manifest.models)BuildOne(b,materials);AssetDatabase.SaveAssets();
        }
    }
}
