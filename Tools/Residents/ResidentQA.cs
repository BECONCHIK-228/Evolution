using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

// Run only inside the isolated import project.
public static class ResidentQA
{
    const string Dir = "Assets/Residents/";
    static Material Make(string name)
    {
        string path = Dir + name + ".mat";
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!mat)
        {
            mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            AssetDatabase.CreateAsset(mat, path);
        }
        var color = AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + name + ".png");
        if (!color) throw new Exception(name);
        mat.SetTexture("_BaseMap", color);
        mat.SetTexture("_MainTex", color);
        mat.SetFloat("_Smoothness", name == "Eye" ? .75f : name == "Skin" ? .32f : .19f);
        var normal = AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + name + "N.png");
        if (normal)
        {
            mat.SetTexture("_BumpMap", normal);
            mat.SetFloat("_BumpScale", name == "Skin" ? .21f : .9f);
            mat.EnableKeyword("_NORMALMAP");
        }
        if (name == "Lash" || name == "Brow" || name == "Strands")
        {
            mat.SetFloat("_Cull",0);
            mat.SetFloat("_AlphaClip",0);
            mat.DisableKeyword("_ALPHATEST_ON");
            mat.SetFloat("_Surface",1);
            mat.SetFloat("_ZWrite",0);
            mat.SetFloat("_SrcBlend",(float)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetFloat("_DstBlend",(float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.SetFloat("_SrcBlendAlpha",1);
            mat.SetFloat("_DstBlendAlpha",(float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.SetOverrideTag("RenderType","Transparent");
            mat.SetShaderPassEnabled("ShadowCaster",false);
            mat.renderQueue=3000;
        }
        else if (name == "Hair" || name == "Eye")
        {
            mat.SetFloat("_Cull",0);
            mat.SetFloat("_AlphaClip",1);
            mat.SetFloat("_Cutoff",.32f);
            mat.SetFloat("_AlphaToMask",1);
            mat.EnableKeyword("_ALPHATEST_ON");
            mat.SetOverrideTag("RenderType","TransparentCutout");
            mat.renderQueue = 2450;
        }
        EditorUtility.SetDirty(mat);
        return mat;
    }
    public static void Run()
    {
        foreach (string guid in AssetDatabase.FindAssets("t:Texture2D",new[]{"Assets/Residents"}))
        {
            var path = AssetDatabase.GUIDToAssetPath(guid);
            var tex = (TextureImporter)AssetImporter.GetAtPath(path);
            if (path.EndsWith("N.png")) tex.textureType=TextureImporterType.NormalMap;
            else tex.alphaIsTransparency = true;
            tex.mipmapEnabled = true;
            tex.isReadable = false;
            tex.maxTextureSize = 4096;
            tex.textureCompression = TextureImporterCompression.CompressedHQ;
            tex.SaveAndReimport();
        }
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(Dir+"Ilya.fbx");
        var root = Object.Instantiate(model);
        root.name = "KEM-0001-Ilya";
        var skins = root.GetComponentsInChildren<SkinnedMeshRenderer>(true).OrderByDescending(s=>s.sharedMesh.triangles.Length).ToArray();
        if (skins.Length!=2) throw new Exception("LOD count "+skins.Length);
        foreach (var s in skins)
        {
            s.sharedMaterials = s.sharedMaterials.Select(m=>Make(m.name)).ToArray();
            if(s.bones.Any(t=>!t) || s.bones.Length==0) throw new Exception("Missing bone");
            var mesh = new Mesh();
            s.BakeMesh(mesh,false);
            var vertices = mesh.vertices.Select(v=>s.transform.TransformPoint(v)).ToArray();
            var bounds = new Bounds(vertices[0],Vector3.zero);
            foreach (var vertex in vertices) bounds.Encapsulate(vertex);
            Debug.Log($"RESQA world {bounds} scale {s.transform.lossyScale}");
            Debug.Log($"RESQA {s.name} {s.sharedMesh.triangles.Length/3} triangles {s.bones.Length} bones {s.sharedMaterials.Length} slots {mesh.bounds}");
            if(Math.Abs(bounds.size.y-1.816f)>.04f) throw new Exception("Height");
            Object.DestroyImmediate(mesh);
        }
        var group=root.GetComponent<LODGroup>() ?? root.AddComponent<LODGroup>();
        group.SetLODs(new[]{new LOD(.19f,new Renderer[]{skins[0]}),new LOD(0,new Renderer[]{skins[1]})});
        group.RecalculateBounds();
        AssetDatabase.SaveAssets();
        if (!AssetDatabase.IsValidFolder(Dir+"Resources")) AssetDatabase.CreateFolder("Assets/Residents","Resources");
        var prefab=PrefabUtility.SaveAsPrefabAsset(root,Dir+"Resources/KEM-0001-Ilya.prefab");
        if(!prefab || prefab.GetComponentsInChildren<LODGroup>().Length!=1 || prefab.GetComponentsInChildren<Collider>().Length!=0)
            throw new Exception("Prefab");
        Object.DestroyImmediate(root);
        Debug.Log("RESQA PASS");
    }
}
