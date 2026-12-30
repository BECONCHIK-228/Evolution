#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Panos.City;
using U=UnityEngine.Object;
using Finish=Panos.City.CityYardPlan.Finish;

namespace Panos.CityEditor
{
    // Intended for -executeMethod. The test only creates an additive unsaved scene
    // and an in-memory plan; it never creates/deletes or replaces the user's plan.
    public static class CityYardMaterialChecks
    {
        static void Need(bool condition,string message)
        {
            if(!condition)throw new InvalidOperationException("Yard material: "+message);
        }
        public static void Check()
        {
            var finishes=(Finish[])Enum.GetValues(typeof(Finish));
            var albedos=new HashSet<Texture>();var normals=new HashSet<Texture>();
            var preview=CityYardFinishes.PreviewAtlas;
            Need(preview&&preview.width==512&&preview.height==512,"swatches");
            foreach(var finish in finishes)
            {
                var mat=CityYardFinishes.Load(finish);Need(mat&&mat.shader.name=="Universal Render Pipeline/Lit","shared Lit "+finish);
                Need(mat.GetTextureScale("_BaseMap")==Vector2.one&&mat.GetFloat("_Metallic")==0,"projection "+finish);
                var tx=mat.GetTexture("_BaseMap") as Texture2D;Need(tx&&albedos.Add(tx),"distinct colour "+finish);
                var normal=mat.GetTexture("_BumpMap") as Texture2D;
                if(finish==Finish.Grass){Need(!normal&&tx==Resources.Load<Texture2D>("Kemerovo/FriendshipTurf"),"reuse planted turf");continue;}
                Need(tx.width==1024&&tx.height==1024,"texel density "+finish);
                Need(normal&&normals.Add(normal)&&mat.IsKeywordEnabled("_NORMALMAP"),"tangent normal "+finish);
                Need((normal.width==512||normal.width==1024)&&normal.height==normal.width,"normal footprint "+finish);
                foreach(var t in new[]{tx,normal})
                {
                    var im=(TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t));
                    Need(im.mipmapEnabled&&!im.isReadable&&im.wrapModeU==TextureWrapMode.Repeat&&im.wrapModeV==TextureWrapMode.Repeat&&im.anisoLevel>=8&&im.filterMode==FilterMode.Trilinear,"sampler "+t.name);
                    Need(t==normal?im.textureType==TextureImporterType.NormalMap&&!im.sRGBTexture:im.sRGBTexture,"colour space "+t.name);
                }
            }
            Need(albedos.Count==13&&normals.Count==12,"13 colours/12 normals");
            var previous=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            // Bare -executeMethod starts with Unity's unnamed empty boot scene.
            // Never replace an interactive user's unsaved scene.
            if(string.IsNullOrEmpty(previous.path))
            {
                Need(Application.isBatchMode&&!previous.isDirty,"run in batch mode or save the active scene first");
                previous=EditorSceneManager.OpenScene(CityProject.ScenePath);
            }
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
            UnityEngine.SceneManagement.SceneManager.SetActiveScene(scene);
            var plan=ScriptableObject.CreateInstance<CityYardPlan>();
            try
            {
                // Three representative tool types, all material IDs and a custom tint.
                var chunk=new GameObject("Yard finish proof (temporary)").AddComponent<CityChunk>();
                Vector3 Center(int i)=>new Vector3(100+(i%4)*4.3f,0,124-(i/4)*4.3f);
                for(int i=0;i<finishes.Length;i++)
                {
                    var p=Center(i);var item=new CityYardPlan.Item{tool=CityYardPlan.Tool.Tile,id="qa"+i,finish=finishes[i],width=4,length=4,repeat=4};
                    if(i==6||i==7)item.tool=i==6?CityYardPlan.Tool.Road:CityYardPlan.Tool.Walk;
                    if(item.Tile)item.points.Add(p);else{item.points.Add(p-2*Vector3.right);item.points.Add(p+2*Vector3.right);}
                    if(i==10)item.color=new Color(.91f,.86f,.83f);
                    Need(item.Valid(),"synthetic fixture "+i);plan.items.Add(item);
                }
                var palette=Enumerable.Repeat(CityYardFinishes.Load(Finish.Mineral),11).ToArray();
                var build=typeof(CityChunk).GetMethod("BuildYardSurfaces",BindingFlags.Instance|BindingFlags.NonPublic);
                Need(build!=null,"generator entry");build.Invoke(chunk,new object[]{plan,palette,new PhysicsMaterial[4],true});
                var faces=chunk.GetComponentsInChildren<MeshCollider>();Need(faces.Length==13,"one top collider per finish, no seam colliders");
                foreach(var col in faces)
                {
                    var renderer=col.GetComponent<MeshRenderer>();var mat=renderer.sharedMaterial;var mesh=col.sharedMesh;
                    int i=Array.FindIndex(finishes,f=>CityYardFinishes.Load(f)==mat);Need(i>=0,"actual renderer finish");
                    Need(renderer.HasPropertyBlock()==(i==10),"shared SRP material unless tinted: "+mat.name);
                    Need(mesh.vertexCount==4&&mesh.uv.Length==4,"projection on top");
                    for(int j=0;j<mesh.vertexCount;j++)
                    {
                        var v=mesh.vertices[j];var uv=mesh.uv[j];Need((uv-new Vector2(v.x,v.z)/4).sqrMagnitude<1e-8,"world-space phase");
                        if(i!=12){var t=mesh.tangents[j];Need(Mathf.Abs(t.w)>.99f&&Mathf.Abs(t.x)>.99f,"top tangent "+mat.name);}
                    }
                    var r=CityYardFinishes.PreviewUV(finishes[i]);Need(r.xMin>=0&&r.yMin>=0&&r.xMax<=1&&r.yMax<=1&&r.width>.24f,"palette cell");
                }
                var dir=Environment.GetEnvironmentVariable("EVOLUTION_YARD_MATERIAL_PROOFS");
                if(!string.IsNullOrEmpty(dir))
                {
                    Directory.CreateDirectory(dir);
                    foreach(var mr in chunk.GetComponentsInChildren<MeshRenderer>())mr.gameObject.layer=31;
                    var light=new GameObject("Raking sunlight").AddComponent<Light>();light.type=LightType.Directional;light.intensity=2.1f;light.transform.rotation=Quaternion.Euler(38,-35,0);light.cullingMask=1<<31;RenderSettings.sun=light;
                    RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.58f,.6f,.63f);RenderSettings.fog=false;
                    var cam=new GameObject("Proof camera").AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.19f,.20f,.22f);cam.cullingMask=1<<31;cam.allowHDR=false;cam.allowMSAA=false;
                    void Shot(string name,Vector3 eye,Vector3 aim,float ortho)
                    {
                        cam.transform.position=eye;cam.transform.LookAt(aim,ortho>0?Vector3.forward:Vector3.up);cam.orthographic=ortho>0;cam.fieldOfView=48;cam.orthographicSize=Mathf.Max(.1f,ortho);cam.aspect=1;
                        var rt=RenderTexture.GetTemporary(1200,1200,24,RenderTextureFormat.ARGB32);var tex=new Texture2D(1200,1200,TextureFormat.RGB24,false);var old=RenderTexture.active;
                        try{
                            var request=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};RenderPipeline.SubmitRenderRequest(cam,request);RenderPipeline.SubmitRenderRequest(cam,request);RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1200,1200),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(dir,name+".png"),tex.EncodeToPNG());
                        }finally{RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);U.DestroyImmediate(tex);}
                    }
                    Vector3 middle=(Center(0)+Center(15))*.5f;
                    Shot("yard-finishes",middle+Vector3.up*25,middle,8.85f);
                    var p=Center(1);Shot("yard-paving-close",p+new Vector3(-.6f,1.18f,-1.7f),p+new Vector3(.35f,0,.50f),0);
                    var q=Center(7);Shot("yard-worn-close",q+new Vector3(-.3f,.93f,-1.2f),q+new Vector3(.4f,0,.45f),0);
                }
                Debug.Log("YARD_PBR_PASS 13 shared materials, 12 tangent normals, 13 top colliders, physical UVs, user tint, shared grass, accurate swatches.");
            }
            finally
            {
                UnityEngine.SceneManagement.SceneManager.SetActiveScene(previous);EditorSceneManager.CloseScene(scene,true);U.DestroyImmediate(plan);
            }
        }
    }
}
#endif
