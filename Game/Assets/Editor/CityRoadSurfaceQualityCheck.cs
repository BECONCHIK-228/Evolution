#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using U=UnityEngine.Object;
using K= Panos.City.CityRoadKit.Kind;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        public static void CheckRoadSurfaceQuality()
        {
            void Need(bool condition,string message){if(!condition)throw new InvalidOperationException("Road surface: "+message);}
            Material Detail(string name)=>CityRoadSurfaceMaterials.Load(name);
            foreach(var name in new[]{"RoadDetailed","SidewalkDetailed","CurbDetailed","Paint-AsphaltDetailed","Paint-GravelDetailed"})
            {
                var m=Detail(name);Need(m&&m.IsKeywordEnabled("_NORMALMAP")&&m.shader.name=="Universal Render Pipeline/Lit","shared PBR "+name);
                var color=(Texture2D)m.GetTexture("_BaseMap");var normal=(Texture2D)m.GetTexture("_BumpMap");
                Need(color&&normal&&color.width==(name=="CurbDetailed"?1024:2048)&&normal.width==1024,"resolution "+name);
                foreach(var t in new[]{color,normal})
                {
                    var im=(TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(t));
                    Need(im.mipmapEnabled&&!im.isReadable&&im.filterMode==FilterMode.Trilinear&&im.anisoLevel>=8&&im.wrapModeU==TextureWrapMode.Repeat&&im.wrapModeV==TextureWrapMode.Repeat,"sampler "+name);
                    Need(t==color?im.sRGBTexture:!im.sRGBTexture&&im.textureType==TextureImporterType.NormalMap,"colour space "+name);
                }
            }
            foreach(var name in new[]{"Road","Sidewalk","Paint-Asphalt","Paint-Gravel"})
            {
                var m=AssetDatabase.LoadAssetAtPath<Material>("Assets/City/"+name+".mat");
                Need(m&&m.mainTexture.width==2048&&!m.IsKeywordEnabled("_NORMALMAP"),"safe improved palette "+name);
            }
            Need(Detail("RoadDetailed").mainTexture==Detail("Paint-AsphaltDetailed").mainTexture,"one shared asphalt colour");
            Need(Detail("RoadDetailed").GetTexture("_BumpMap")==Detail("Paint-AsphaltDetailed").GetTexture("_BumpMap"),"one shared asphalt normal");

            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=FindFirstObjectByType<CityWorld>();Need(city,"city");
            var editor=GetWindow<CityEditorWindow>();editor.world=city;
            GameObject sample=null;
            string outDir=Environment.GetEnvironmentVariable("EVOLUTION_ROAD_SURFACE_PROOFS");
            try
            {
                var profile=new CityOverrides.RoadProfile{lanes=3,avenue=true,dashed=true,curbs=true,left=2,right=2,guardrail=true,verge=.8f};
                sample=editor.CreateRoadSample(27,profile);
                var r=sample.GetComponentsInChildren<MeshRenderer>();
                Need(r.Any(q=>q.sharedMaterial==Detail("RoadDetailed"))&&r.Any(q=>q.sharedMaterial==Detail("SidewalkDetailed"))&&r.Any(q=>q.sharedMaterial==Detail("CurbDetailed")),"actual editor profile variant materials");
                foreach(var q in r.Where(q=>q.sharedMaterial.IsKeywordEnabled("_NORMALMAP")))
                {
                    var f=q.GetComponent<MeshFilter>();var m=f.sharedMesh;
                    Need(m.tangents.Length==m.vertexCount&&m.uv.Length==m.vertexCount,"native tangent stream "+q.name);
                    Need(m.tangents.Any(t=>Mathf.Abs(t.w)>.99f),"tangent handedness "+q.name);
                    var vv=m.vertices;var uv=m.uv;var normals=m.normals;
                    for(int i=0;i<vv.Length;i++)
                        if(normals[i].y>.99f)
                        {var wp=f.transform.TransformPoint(vv[i]);Need((uv[i]-new Vector2(wp.x,wp.z)*.2f).sqrMagnitude<1e-6f,"physical projection "+q.name);}
                }
                if(!string.IsNullOrEmpty(outDir))
                {
                    Directory.CreateDirectory(outDir);
                    void Shot(string name,Vector2 angles)
                    {
                        editor.roadStudio.BeginStaticPreview(new Rect(0,0,1440,1000));editor.FrameRoad(sample,angles,1.44f);
                        var t=editor.roadStudio.EndStaticPreview();File.WriteAllBytes(Path.Combine(outDir,name+".png"),t.EncodeToPNG());DestroyImmediate(t);
                    }
                    Shot("road-editor-sample",new Vector2(49,-27));Shot("road-editor-low",new Vector2(25,-12));
                }
                var cases=new[]{(K.Road2,9f,10f,"Asphalt"),(K.Road3,10.95f,10f,"Asphalt"),(K.RoadLane,3.65f,10f,"Asphalt"),
                    (K.Driveway,6f,5f,"Asphalt"),(K.Sidewalk,3.2f,5f,"Concrete"),(K.Ramp,3.2f,4.4f,"Concrete"),
                    (K.Curb,.18f,2f,"Concrete"),(K.GravelShoulder,1.15f,5f,"Gravel"),(K.TramBed,5f,5f,"Concrete"),(K.TramPlatform,.85f,5f,"Concrete")};
                int slots=0;
                foreach(var (kind,width,length,oldSlot) in cases)
                {
                    var prefab=Resources.Load<GameObject>("RoadKit/"+kind);Need(prefab,"stock kit "+kind);
                    var source=Detail("Kit"+kind);
                    Need(source&&source.name=="Kit"+kind&&CityFinish.SlotName(source)==oldSlot&&source.IsKeywordEnabled("_NORMALMAP"),"slot compatibility and main object name "+kind);
                    Need(Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(source))==source.name,"asset importer name "+kind);
                    var legacy=AssetDatabase.LoadAssetAtPath<Material>("Assets/Resources/RoadKit/Materials/"+oldSlot+".mat");
                    Need(legacy&&CityFinish.SlotName(legacy)==oldSlot,"unchanged old stock slot "+kind);
                    var arbitrary=new Material(source){name=source.name};
                    try {Need(CityFinish.SlotName(arbitrary)==arbitrary.name,"unrelated user material must not be aliased "+kind);}
                    finally{DestroyImmediate(arbitrary);}
                    Need((source.GetTextureScale("_BaseMap")-new Vector2(width,length)*.2f).sqrMagnitude<1e-7f,"physical prefab repeat "+kind);
                    var rr=prefab.GetComponentsInChildren<MeshRenderer>();Need(rr.Count(x=>x.sharedMaterial==source)==1,"one approved surface material "+kind);
                    Need(prefab.GetComponentsInChildren<Collider>().Any(c=>c.enabled),"unchanged collider "+kind);
                    var obj=U.Instantiate(prefab);try
                    {
                        var prop=new CityOverrides.Prop{kind="RoadKit/"+kind,scale=2,stretch=new(1,1,1.25f)};
                        obj.transform.localScale=prop.Size;CityRoadSurfaceMaterials.ScaleKitSurface(obj.transform,prop);
                        var surface=obj.GetComponentsInChildren<MeshRenderer>().Single(x=>x.sharedMaterial==source);
                        var b=new MaterialPropertyBlock();surface.GetPropertyBlock(b);var st=b.GetVector("_BaseMap_ST");
                        Need(Mathf.Abs(st.x-width*.2f*prop.Size.x)<.001f&&Mathf.Abs(st.y-length*.2f*prop.Size.z)<.001f,"scaled repeat "+kind);
                        // Legacy records contain only these original slot names.
                        var originalEdit=CityFinish.Preset(CityFinish.Pattern.Stone);
                        prop.finishes=new[]{new CityFinish.Slot{name=oldSlot,finish=originalEdit}};
                        var canonical=CityFinish.SlotName(source);
                        Need(CityFinish.ForSlot(prop.finishes,canonical).Equals(originalEdit),"old slot reads in UI "+kind);
                        // Change/reset through the same editor helper: never write a new
                        // Kit* slot key, and a named Original override must beat fallback.
                        var fallback=CityFinish.Preset(CityFinish.Pattern.Paint);
                        var list=ReplaceFinish(prop.finishes,"",fallback);
                        list=ReplaceFinish(list,canonical,originalEdit);
                        var reset=ReplaceFinish(list,canonical,default);
                        Need(list.Count(x=>x.name==oldSlot)==1&&list.All(x=>x.name==""||x.name==oldSlot),"unchanged serialized keys "+kind);
                        Need(!CityFinish.ForSlot(reset,canonical).Active&&CityFinish.ForSlot(reset,"SomeOtherSlot").Active,"restore named original over fallback "+kind);
                        var removed=ReplaceFinish(prop.finishes,canonical,default);
                        Need(removed.Length==0,"restore no-fallback original "+kind);
                        var beforeScale=new MaterialPropertyBlock();surface.GetPropertyBlock(beforeScale);
                        prop.scale=3;CityRoadSurfaceMaterials.ScaleKitSurface(obj.transform,prop);
                        var afterScale=new MaterialPropertyBlock();surface.GetPropertyBlock(afterScale);
                        Need(beforeScale.GetVector("_BaseMap_ST")==afterScale.GetVector("_BaseMap_ST"),"legacy custom finish suppresses stock scaling "+kind);
                        CityFinish.ApplyModel(obj.transform,prop.finishes);
                        Need(surface.sharedMaterial&&surface.sharedMaterial!=source,"explicit saved finish slot still applies "+kind);
                        // Spawn anew (normal edit/undo reload behavior) with the reset record.
                        var restored=U.Instantiate(prefab);try
                        {
                            CityFinish.ApplyModel(restored.transform,reset);
                            Need(restored.GetComponentsInChildren<MeshRenderer>().Any(x=>x.sharedMaterial==source),"restores shared original on reload "+kind);
                        }
                        finally{DestroyImmediate(restored);}
                        slots++;
                    }
                    finally{DestroyImmediate(obj);}
                }
                // Native streaming path exercised against the same palette, not a stand-in quad.
                city.ShowArea(new Vector3(1134,0,1977),1);
                var renderers=city.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<MeshRenderer>()).ToArray();
                var roads=renderers.Where(x=>x.sharedMaterial==Detail("RoadDetailed")).ToArray();
                var walks=renderers.Where(x=>x.sharedMaterial==Detail("SidewalkDetailed")).ToArray();
                Need(roads.Length>0&&walks.Length>0,"streamed map uses detailed road/sidewalk");
                Need(roads.Any(q=>q.GetComponent<MeshCollider>()&&q.GetComponent<MeshCollider>().sharedMesh==q.GetComponent<MeshFilter>().sharedMesh),"same native physical mesh");
                foreach(var rr in roads.Concat(walks))
                {
                    var m=rr.GetComponent<MeshFilter>().sharedMesh;
                    Need(m.tangents.Length==m.vertexCount,
                        $"streamed tangent buffer: {rr.GetComponentInParent<CityChunk>().Cell}, {rr.name}, {m.name}, vertices={m.vertexCount}, tangents={m.tangents.Length}");
                }
                Debug.Log($"ROAD_SURFACE_QUALITY_PASS editor preview, physical UV, 10 scaled kit pieces, {slots} custom slots, {roads.Length} actual road batches, {walks.Length} walkway/median batches, physical meshes retained.");
            }
            finally
            {
                if(sample)DestroyImmediate(sample);
                editor.ClearRoadSamples();editor.Close();city.Clear();
            }
        }
    }
}
#endif
