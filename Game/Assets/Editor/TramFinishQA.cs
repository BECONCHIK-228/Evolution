using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using Panos.City;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.CityEditor
{
    // Tests the real TramVisual batch builder used by Scene & Game, not sample material spheres.
    public static class TramFinishQA
    {
        const BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic;
        static void Need(bool condition,string detail) { if(!condition) throw new InvalidOperationException("TRAM_FINISH_FAIL: "+detail); }

        public static void Run()
        {
            var map=ScriptableObject.CreateInstance<TramNetwork>();
            var fine=new List<(Mesh mesh,Material mat)>();
            try
            {
                var concrete=new TramNetwork.Edge{bed=TramNetwork.Bed.Concrete};
                var gravel=new TramNetwork.Edge{bed=TramNetwork.Bed.Ballast};
                var points=new[]{new Vector3(32,.1f,32),new Vector3(32,.1f,60)};
                map.Lay(points,0,concrete);map.Lay(points,4,gravel);
                map.Lay(new[]{points[1],points[1]+Vector3.forward*18},0,gravel,map.edges[0].b);
                map.Lay(points,8,new TramNetwork.Edge{bed=TramNetwork.Bed.Grass});
                map.Lay(points,12,new TramNetwork.Edge{bed=TramNetwork.Bed.Asphalt});
                map.Lay(points,16,new TramNetwork.Edge{bed=TramNetwork.Bed.Depot});
                map.Lay(points,20,new TramNetwork.Edge{bed=TramNetwork.Bed.Separate});
                using var visual=new TramVisual(map);
                var center=visual.PreviewSurface(0,14);var stone=visual.PreviewSurface(1,14);
                Need(center.aggregate<.001f&&stone.aggregate>.999f && center.width>2.8f &&
                     Mathf.Abs(visual.PreviewSurface(0,28).aggregate-.5f)<.005f, "bed kind / joint blend");
                var grass=visual.PreviewSurface(3,14);var asphalt=visual.PreviewSurface(4,14);
                var depot=visual.PreviewSurface(5,14);var separate=visual.PreviewSurface(6,14);
                Need(grass.cover==Vector2.right && asphalt.cover==Vector2.up &&
                     depot.cover==Vector2.zero && depot.aggregate<.001f &&
                     separate.cover==Vector2.zero && separate.aggregate>.999f && separate.width>3.39f,
                     "all six independently selectable physical bed styles");
                var tiles=(IDictionary)typeof(TramVisual).GetField("tiles",Private).GetValue(visual);
                var builder=typeof(TramVisual).GetMethod("Build",Private);
                Need(tiles.Count==1,"fixture tile count");
                var timber=visual.Paint(0x685346);var steel=visual.TrackPaint(TramVisual.Steel);
                var clamp=visual.TrackPaint(TramVisual.Iron);
                int rust=(int)Mathf.Round(70+gravel.rust*72)*65536+0x402D;var side=visual.TrackPaint(rust);
                Need(steel!=visual.Paint(TramVisual.Steel)&&clamp!=visual.Paint(TramVisual.Iron),"vehicle body materials remain untouched");
                CheckTexture((Texture2D)steel.mainTexture,512,2048,true);
                CheckTexture((Texture2D)side.mainTexture,512,2048,true);
                Need(steel.mainTexture!=side.mainTexture&&side.mainTexture==clamp.mainTexture&&
                    steel.GetFloat("_Metallic")>clamp.GetFloat("_Metallic")&&clamp.GetFloat("_Metallic")>side.GetFloat("_Metallic")&&
                    steel.GetFloat("_Smoothness")>side.GetFloat("_Smoothness")&&
                    steel.IsKeywordEnabled("_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A")&&side.IsKeywordEnabled("_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A"),
                    "polished rail top, oxidized web and fastener metal have real texture/roughness");
                var grain=(Texture2D)timber.GetTexture("_BaseMap");
                CheckTexture(grain,1024,256,true);
                Need(!steel.GetTexture("_BaseMap") || steel.GetTexture("_BaseMap")!=grain,"steel untouched");
                Material finish=null;
                foreach(object tile in tiles.Values)
                {
                    var coarse=(List<(Mesh mesh,Material mat)>)tile.GetType().GetField("coarse").GetValue(tile);
                    var built=(List<(Mesh mesh,Material mat)>)builder.Invoke(visual,new object[]{tile,true,false});
                    fine.AddRange(built);
                    foreach(var b in coarse)
                        if(b.mat.shader.name=="Panos/TramSurface") {Need(finish==null,"one bed batch");finish=b.mat;}
                    Need(finish!=null && built.Exists(b=>b.mat==finish),"LOD material sharing");
                    var mineral=(Texture2D)finish.GetTexture("_BedDetail");
                    CheckTexture(mineral,2048,2048,false);
                    CheckTexture((Texture2D)finish.GetTexture("_GrassDetail"),2048,2048,true);
                    CheckTexture((Texture2D)finish.GetTexture("_AsphaltDetail"),2048,2048,true);
                    Need(visual.Paint(0x505054).GetTexture("_BaseMap")==finish.GetTexture("_AsphaltDetail"),"shared crossing/road texture");
                    Need(coarse.Exists(b=>b.mat==finish&&b.mesh.HasVertexAttribute(VertexAttribute.TexCoord0)) &&
                         built.Exists(b=>b.mat==finish&&b.mesh.HasVertexAttribute(VertexAttribute.TexCoord0)),
                        "native coverage in coarse and fine meshes");
                    Need(!ShaderUtil.ShaderHasError(finish.shader),"URP compilation");
                    Need(coarse.Exists(b=>b.mat==steel) && !coarse.Exists(b=>b.mat==timber),"existing LOD policy");
                    var top=built.Find(b=>b.mat==timber).mesh;
                    Need(top&&top.HasVertexAttribute(VertexAttribute.TexCoord0),"wood UV");
                    using(var data=MeshUtility.AcquireReadOnlyMeshData(top))
                    using(var uvs=new NativeArray<Vector2>(top.vertexCount,Allocator.Temp))
                    {
                        data[0].GetUVs(0,uvs);
                        Need(Mathf.Abs(uvs[1].y-uvs[0].y-.24f/.64f)<.002f,"physical timber width UV scale");
                        Need(uvs[3].x-uvs[0].x>.63f,"constant timber grain length in metres");
                    }
                    var rail=built.Find(b=>b.mat==steel).mesh;
                    Need(rail&&rail.HasVertexAttribute(VertexAttribute.TexCoord0)&&
                         built.Exists(b=>b.mat==clamp&&b.mesh.HasVertexAttribute(VertexAttribute.TexCoord0)) &&
                         built.Exists(b=>b.mat==side&&b.mesh.HasVertexAttribute(VertexAttribute.TexCoord0)), "steel running top, rust and clamps have UV");
                    using(var dataR=MeshUtility.AcquireReadOnlyMeshData(rail))
                    using(var railUV=new NativeArray<Vector2>(rail.vertexCount,Allocator.Temp))
                    {
                        dataR[0].GetUVs(0,railUV);
                        Need(Mathf.Abs(railUV[3].x-railUV[0].x-concrete.width/.16f)<.001f&&railUV[1].y>railUV[0].y,
                            "rail head metric across/longitudinal polishing UV");
                    }
                    using(var data=MeshUtility.AcquireReadOnlyMeshData(rail))
                    using(var v=new NativeArray<Vector3>(rail.vertexCount,Allocator.Temp))
                    {
                        data[0].GetVertices(v);float left=100,right=100;
                        foreach(var p in v)
                        {
                            if(Mathf.Abs(p.y-(.1f+concrete.RailHeight))>.001f)continue;
                            left=Mathf.Min(left,Mathf.Abs(p.x-(32-TramNetwork.Gauge/2)));
                            right=Mathf.Min(right,Mathf.Abs(p.x-(32+TramNetwork.Gauge/2)));
                        }
                        Need(left<.001f && right<.001f,"real steel inner faces at 1.524 m");
                    }
                }
                VerifyAuthored(finish,steel);
                var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-tramFinishCapture");
                if(arg>=0 && arg+1<args.Length && SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Null)
                {
                    var folder=args[arg+1];Directory.CreateDirectory(folder);
                    var util=new PreviewRenderUtility();
                    try
                    {
                        foreach(var entry in new[]{("concrete",32f,false),("ballast",36f,false),("grass",40f,false),("asphalt",44f,false),("depot",48f,false),("separate",52f,false),("near-metal-sleepers",36.60f,true)})
                        {
                            util.BeginStaticPreview(new Rect(0,0,768,512));var cam=util.camera;
                            var aim=new Vector3(entry.Item2,entry.Item3 ? .18f : .1f,44);var viewPos=aim+(entry.Item3?new Vector3(.72f,.87f,-.95f):new Vector3(.9f,2.4f,-2.5f));
                            cam.transform.SetPositionAndRotation(viewPos,Quaternion.LookRotation(aim-viewPos));cam.fieldOfView=47;
                            cam.nearClipPlane=.03f;cam.farClipPlane=50;cam.clearFlags=CameraClearFlags.SolidColor;
                            cam.backgroundColor=new Color(.14f,.15f,.14f);util.lights[0].transform.rotation=Quaternion.Euler(43,27,0);
                            util.lights[0].intensity=1.35f;util.lights[1].intensity=.5f;
                            foreach(var b in fine)util.DrawMesh(b.mesh,Matrix4x4.identity,b.mat,0);
                            util.Render(true);var texture=util.EndStaticPreview();
                            try { File.WriteAllBytes(Path.Combine(folder,"tram-"+entry.Item1+".png"),texture.EncodeToPNG()); }
                            finally { UnityEngine.Object.DestroyImmediate(texture); }
                        }
                    }
                    finally{util.Cleanup();}
                    Need(!ShaderUtil.ShaderHasError(finish.shader),"compiled render variant");
                }
                Debug.Log("TRAM_FINISH_PASS: 6 native beds, 2048x2048 mineral/turf/asphalt, 2K rail metal/roughness, 1024x256 timber, authored RDS median slabs and turf joints, mips/aniso, fine/coarse native batches, smooth physical transition, independent steel gauge 1.524 m.");
            }
            finally
            {
                foreach(var batch in fine)TramVisual.Release(batch.mesh);
                UnityEngine.Object.DestroyImmediate(map);
            }
        }

        static void VerifyAuthored(Material native,Material runningSteel)
        {
            var cache=typeof(TramVisual).Assembly.GetType("Panos.City.CityStageMaterialCache");
            var resolve=cache.GetMethod("AuthoredTramFinish",BindingFlags.Static|BindingFlags.NonPublic);
            Material Finish(string name)=>(Material)resolve.Invoke(null,new object[]{name});
            var slab=Finish("median_tiles_Pavers");
            Need(slab&&slab==Finish("median_tiles_Bed")&&slab==Finish("median_slabs_Bed")&&slab==Finish("median_slabs_Pavers")&&
                 slab==Finish("tram_crossing_Pavers"),"authored single slabs use a shared no-grid concrete material");
            var tuft=Finish("median_foundation_Grass");
            Need(tuft&&tuft.mainTexture==native.GetTexture("_GrassDetail"),"authored foundation grass joints share actual native turf");
            var road=Finish("road_surface_Road");
            Need(road&&road.mainTexture==native.GetTexture("_AsphaltDetail"),"authored and native asphalt share real 2K map");
            Need(Finish("east_tram_ballast_Gravel")&&Finish("walkway_Walk"),"legacy ballast and pavement resolved");
            var authoredSteel=Finish("tram_rails_Rail");
            Need(authoredSteel&&authoredSteel==Finish("four_continuous_rails_Rail")&&authoredSteel==Finish("single_tram_railheads_Rail")&&
                 authoredSteel.mainTexture==runningSteel.mainTexture,
                 "authored solid railheads share native steel texture");
            Need(!Finish("contact_wires_Dark")&&!Finish("paint_edges_Paint")&&!Finish("rail_grooves_Groove"),
                 "wires, grooves, and markings never retinted");
            // The common curb/poured-stone PBR asset is deliberately 1K and shared across
            // existing narrow curb caps and authored individual slabs. It contains no artificial seams.
            CheckTexture((Texture2D)slab.mainTexture,1024,1024,true);
            foreach(var m in new[]{tuft,road,Finish("east_tram_ballast_Gravel"),Finish("walkway_Walk")})
                CheckTexture((Texture2D)m.mainTexture,2048,2048,true);

            // Exercise the real authored property block route, not only the name resolver.
            var stage=new GameObject("QA RDS stage");
            var child=new GameObject("median QA shape");child.transform.SetParent(stage.transform,false);
            var mesh=new Mesh{name="median_tiles_Pavers"};
            mesh.vertices=new[]{Vector3.zero,Vector3.forward,Vector3.one-Vector3.up,Vector3.right};
            mesh.uv=new[]{Vector2.zero,Vector2.up,Vector2.one,Vector2.right};
            var faces=new[]{0,1,2,0,2,3};mesh.triangles=faces;mesh.RecalculateNormals();
            var legacy=new Material(Shader.Find("Universal Render Pipeline/Lit")); legacy.name="legacy fixture";
            try
            {
                child.AddComponent<MeshFilter>().sharedMesh=mesh;
                var ren=child.AddComponent<MeshRenderer>();ren.sharedMaterial=legacy;
                var collider=child.AddComponent<MeshCollider>();collider.sharedMesh=mesh;
                var shade=new Color(.52f,.48f,.42f,1);
                var block=new MaterialPropertyBlock();block.SetColor("_BaseColor",shade);
                cache.GetMethod("Apply",BindingFlags.Static|BindingFlags.NonPublic)
                    .Invoke(null,new object[]{stage,ren,block,new[]{legacy}});
                ren.GetPropertyBlock(block);
                Need(ren.sharedMaterial==slab&&collider.sharedMesh==mesh&&
                    mesh.HasVertexAttribute(VertexAttribute.Tangent)&&mesh.triangles.Length==faces.Length&&
                    block.GetColor("_BaseColor")==shade,"authored material only, original tint/mesh/collision kept");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(stage);
                UnityEngine.Object.DestroyImmediate(mesh);
                UnityEngine.Object.DestroyImmediate(legacy);
            }
        }

        static void CheckTexture(Texture2D tex,int w,int h,bool srgb)
        {
            Need(tex && tex.width==w && tex.height==h && tex.mipmapCount>1 && !tex.isReadable,
                $"size, no CPU copy, mip chain: {tex?.name}, expected {w}x{h}; actual {tex?.width}x{tex?.height}, mip={tex?.mipmapCount}, readable={tex?.isReadable}");
            var imp=(TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(tex));
            Need(imp && imp.sRGBTexture==srgb && imp.textureCompression!=TextureImporterCompression.Uncompressed &&
                 imp.filterMode==FilterMode.Trilinear && imp.wrapMode==TextureWrapMode.Repeat && imp.anisoLevel>=4,"import/physical sampling");
        }
    }
}
