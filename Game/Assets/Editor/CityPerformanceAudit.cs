using System;
using System.Collections.Generic;
using System.IO;
using System.Collections;
using System.Reflection;
using Object=UnityEngine.Object;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Profiling;
using Panos.City;

namespace Panos.CityEditor
{
    // One deliberately explicit inventory of loaded scene objects. Near/far are
    // authored LOD endpoints across a fixed loaded area, not GPU triangles/frame.
    public static class CityPerformanceAudit
    {
        [Serializable] public sealed class Category
        {
            public string name;
            public long residentTriangles, nearTriangles, farTriangles, nearVertices, farVertices, collisionTriangles;
            public int renderers, nearRenderers, farRenderers, shadowRenderers, lodGroups, propertyBlockRenderers,
                rigidbodyCount, meshColliders, convexMeshColliders, boxColliders, capsuleColliders,
                sphereColliders, terrainColliders, otherColliders, triggers;
        }
        [Serializable] public sealed class MeshItem
        {
            public string name,category,path;public long triangles;public int vertices;
        }
        [Serializable] public sealed class MaterialItem
        {
            public string name,path,shader; public int uses, propertyBlockUses; public bool instancing;
        }
        [Serializable] public sealed class TextureItem
        {
            public string path,name,format,importType,compression;
            public int width,height,sourceWidth,sourceHeight,maxSize,aniso,mipCount,quality;
            public bool readable,srgb,mipmaps,alphaTransparency;
            public long observedMemoryBytes;
        }
        [Serializable] public sealed class Snapshot
        {
            public string name,unity,platform,gpu,quality;
            public string method="Loaded hierarchy inventory; LOD0/last authored; no occlusion or observed draws. Separate manual-rendered tram: global coarse residency and exact paired <=320m meshes, no frustum.";
            public int range,loadedCount,loadedLodGroups,nestedLodRendererCount,meshes,uniqueMaterials,materialSlots,
                instancingEnabledSlots,duplicateInstanceKeySlots,repeatedMaterialNameInstances,textures,textureImporterCount,
                nonReadableTextures,meshColliders,convexMeshColliders,bodyCount;
            public long residentTriangles,nearTriangles,farTriangles,textureMemoryEstimate;
            public float x,z,renderScale,lodBias,shadowDistance;
            public string[] cells;
            public Category[] categories;
            public TramBatches tram;
            public MeshItem[] largestMeshes;
            public MaterialItem[] largestMaterials;
            public TextureItem[] referencedTextures;
            public string[] textureWarnings;
        }
        // TramVisual deliberately renders no scene GameObjects; count its exact
        // surveyed meshes too. All coarse meshes are resident, the paired counts
        // are for the same <=320m window and honor authored-stage fallback.
        [Serializable] public sealed class TramBatches
        {
            public long allCoarseTriangles,nearWindowFineTriangles,nearWindowCoarseTriangles;
            public int allCoarseMeshes,nearWindowTiles,nearWindowFineMeshes,nearWindowCoarseMeshes,skippedStageTiles,
                materials,materialSlots,instancedSlots;
        }
        static readonly BindingFlags Members=BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public;
        static T Get<T>(object instance,string field)=>
            (T)(instance.GetType().GetField(field,Members)??throw new InvalidOperationException("Tram audit layout changed: "+field)).GetValue(instance);
        static void Set(object instance,string name,object value)=>
            (instance.GetType().GetField(name,Members)??throw new InvalidOperationException("Tram audit layout changed: "+name)).SetValue(instance,value);
        static TramBatches AuditTram(TramVisual visual,CityWorld city,Vector3 at)
        {
            var result=new TramBatches();var materials=new HashSet<Material>();
            foreach(string field in new[]{"tiles","decorativeTiles"})
            {
                bool decorative=field=="decorativeTiles";
                foreach(DictionaryEntry row in Get<IDictionary>(visual,field))
                {
                    var tile=row.Value;var bounds=Get<Bounds>(tile,"bounds");
                    var coarse=Get<List<(Mesh mesh,Material material)>>(tile,"coarse");
                    foreach(var b in coarse)
                    {result.allCoarseTriangles+=Triangles(b.mesh);result.allCoarseMeshes++;materials.Add(b.material);
                     result.materialSlots++;if(b.material.enableInstancing)result.instancedSlots++;}
                    if(bounds.SqrDistance(at)>320f*320f)continue;
                    if(!decorative)
                    {
                        int stage=Get<int>(tile,"stage");var c=city.LoadedChunk(Get<Vector2Int>(tile,"cell"));
                        if(stage!=0&&c&&(stage==1&&c.RadugaSouthStageActive||stage==2&&c.TsimlyanskayaStageActive||
                            stage==3&&c.MinersSouthStageActive)){result.skippedStageTiles++;continue;}
                    }
                    var fine=Get<List<(Mesh mesh,Material material)>>(tile,"fine");
                    if(fine==null)
                    {
                        var method=visual.GetType().GetMethod(decorative?"BuildDecorativeTile":"Build",Members,null,
                            new[]{tile.GetType(),typeof(bool)},null);
                        if(method==null)throw new InvalidOperationException("Tram fine-batch audit method changed.");
                        fine=(List<(Mesh mesh,Material material)>)method.Invoke(visual,new[]{tile,(object)true});
                        Set(tile,"fine",fine); // disposed together with the local audit-only TramVisual
                    }
                    result.nearWindowTiles++;
                    foreach(var b in coarse){result.nearWindowCoarseTriangles+=Triangles(b.mesh);result.nearWindowCoarseMeshes++;}
                    foreach(var b in fine){result.nearWindowFineTriangles+=Triangles(b.mesh);result.nearWindowFineMeshes++;}
                }
            }
            foreach(var m in Get<List<Mesh>>(visual,"crossingInfills"))
            {
                long n=Triangles(m);result.allCoarseMeshes++;result.allCoarseTriangles+=n;
                if(m.bounds.SqrDistance(at)<=320f*320f)
                {result.nearWindowCoarseMeshes++;result.nearWindowFineMeshes++;result.nearWindowCoarseTriangles+=n;result.nearWindowFineTriangles+=n;}
            }
            result.materials=materials.Count;return result;
        }
        static readonly string[] Names={"terrain","roads","walkways","buildings","vegetation","rail-in-hierarchy","props","water","other"};
        static bool Has(string x,params string[] words)=>words.Any(w=>x.IndexOf(w,StringComparison.OrdinalIgnoreCase)>=0);
        static string CategoryOf(Transform t, Dictionary<Transform,string> semantic)
        {
            for(var p=t;p&&p.GetComponent<CityChunk>()==null;p=p.parent)
            {
                if(semantic.TryGetValue(p,out string kind))return kind;
                string n=p.name;
                if(CityChunk.Vegetation(n)||Has(n,"_VegHi_","_VegLow_","Растительность","Trunk_Collision"))return "vegetation";
                if(Has(n,"Рельеф","GroundHeight"))return "terrain";
                if(Has(n,"Вода","Река","TomRiver","Water"))return "water";
                if(Has(n,"Фасады","Крыши","Здание","Дом ","Church","Skorbyashchenskaya"))return "buildings";
                if(Has(n,"Трамвай","Rail","Tram"))return "rail-in-hierarchy";
                if(Has(n,"Тротуар","Дорожк","пешеход","бордюр","Walkway","Paving","Curb"))return "walkways";
                if(Has(n,"Дорожное полотно","Разметка","Asphalt","Highway","RoadSurface","Roadway","RoadDeck"))return "roads";
            }
            return "other";
        }
        static Mesh RenderMesh(Renderer r)=>r switch
        {SkinnedMeshRenderer s=>s.sharedMesh,MeshRenderer=>r.GetComponent<MeshFilter>()?.sharedMesh,_=>null};
        static long Triangles(Mesh m)
        {
            if(!m)return 0;long sum=0;
            for(int i=0;i<m.subMeshCount;i++)if(m.GetTopology(i)==MeshTopology.Triangles)sum+=(long)m.GetIndexCount(i)/3;
            return sum;
        }
        static string PathOf(Object obj)=>AssetDatabase.GetAssetPath(obj)??"";
        static TextureItem TextureInfo(Texture t)
        {
            string path=PathOf(t);
            var row=new TextureItem{path=path,name=t.name,width=t.width,height=t.height,
                observedMemoryBytes=Profiler.GetRuntimeMemorySizeLong(t),aniso=t.anisoLevel};
            if(t is Texture2D tex){row.format=tex.format.ToString();row.mipCount=tex.mipmapCount;row.readable=tex.isReadable;}
            if(AssetImporter.GetAtPath(path) is TextureImporter importer)
            {
                importer.GetSourceTextureWidthAndHeight(out row.sourceWidth,out row.sourceHeight);
                row.importType=importer.textureType.ToString();row.compression=importer.textureCompression.ToString();
                row.maxSize=importer.maxTextureSize;row.quality=importer.compressionQuality;
                row.srgb=importer.sRGBTexture;row.mipmaps=importer.mipmapEnabled;row.alphaTransparency=importer.alphaIsTransparency;
            }
            return row;
        }
        static Snapshot Inspect(string name,CityWorld city,TramVisual tram,Vector3 at,int range)
        {
            var snap=new Snapshot{name=name,unity=Application.unityVersion,platform=Application.platform.ToString(),
                gpu=SystemInfo.graphicsDeviceType.ToString(),quality=QualitySettings.names[QualitySettings.GetQualityLevel()],
                lodBias=QualitySettings.lodBias,shadowDistance=QualitySettings.shadowDistance,range=range,x=at.x,z=at.z};
            var current=UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
            if(current is UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset urp)snap.renderScale=urp.renderScale;
            city.ShowArea(at,range);Physics.SyncTransforms();
            var cells=city.LoadedChunks.OrderBy(c=>c.Cell.x).ThenBy(c=>c.Cell.y).ToArray();
            snap.loadedCount=cells.Length;snap.cells=cells.Select(c=>c.Cell.x+","+c.Cell.y).ToArray();
            var buckets=Names.ToDictionary(x=>x,x=>new Category{name=x});
            var meshes=new HashSet<Mesh>();var materials=new Dictionary<Material,MaterialItem>();
            var textures=new HashSet<Texture>();var biggest=new List<MeshItem>();
            var instances=new Dictionary<(Mesh,int,Material),int>();
            var kinds=new Dictionary<string,string>();
            foreach(var p in city.Street.props) kinds[p.id]=CityChunk.Vegetation(p.kind)?"vegetation":"props";
            foreach(var chunk in cells)
            {
                var semantic=new Dictionary<Transform,string>();
                foreach(var house in chunk.Houses)if(house.Model)semantic[house.Model]="buildings";
                foreach(var prop in chunk.Props)if(prop.Value)semantic[prop.Value]=kinds.TryGetValue(prop.Key,out string kind)?kind:"props";
                var groups=chunk.GetComponentsInChildren<LODGroup>(false);
                var controlled=new HashSet<Renderer>();var near=new HashSet<Renderer>();var far=new HashSet<Renderer>();
                foreach(var group in groups)
                {
                    if(!group.enabled)continue;var lods=group.GetLODs();if(lods.Length==0)continue;
                    snap.loadedLodGroups++;buckets[CategoryOf(group.transform,semantic)].lodGroups++;
                    var own=new HashSet<Renderer>();
                    foreach(var lod in lods)foreach(var rr in lod.renderers)if(rr)own.Add(rr);
                    foreach(var rr in own)if(!controlled.Add(rr))snap.nestedLodRendererCount++;
                    foreach(var rr in lods[0].renderers)if(rr)near.Add(rr);
                    foreach(var rr in lods[lods.Length-1].renderers)if(rr)far.Add(rr);
                }
                foreach(var rr in chunk.GetComponentsInChildren<Renderer>(false))
                {
                    if(!rr.enabled||rr.forceRenderingOff)continue;
                    var m=RenderMesh(rr); if(!m)continue;
                    var category=CategoryOf(rr.transform,semantic);var c=buckets[category];long tri=Triangles(m);
                    if(meshes.Add(m))biggest.Add(new MeshItem{name=m.name,category=category,path=PathOf(m),triangles=tri,vertices=m.vertexCount});
                    bool nearHit=!controlled.Contains(rr)||near.Contains(rr),farHit=!controlled.Contains(rr)||far.Contains(rr);
                    c.residentTriangles+=tri;c.renderers++;
                    if(nearHit){c.nearTriangles+=tri;c.nearVertices+=m.vertexCount;c.nearRenderers++;}
                    if(farHit){c.farTriangles+=tri;c.farVertices+=m.vertexCount;c.farRenderers++;}
                    if(rr.shadowCastingMode!=UnityEngine.Rendering.ShadowCastingMode.Off)c.shadowRenderers++;
                    bool block=rr.HasPropertyBlock();if(block)c.propertyBlockRenderers++;
                    var slots=rr.sharedMaterials;
                    for(int i=0;i<slots.Length;i++)
                    {
                        var mat=slots[i];if(!mat)continue;snap.materialSlots++;
                        if(mat.enableInstancing)
                        {
                            snap.instancingEnabledSlots++;
                            var key=(m,i,mat);instances.TryGetValue(key,out int uses);instances[key]=uses+1;
                        }
                        if(!materials.TryGetValue(mat,out var item))
                        {
                            item=new MaterialItem{name=mat.name,path=PathOf(mat),shader=mat.shader?mat.shader.name:"",
                                instancing=mat.enableInstancing};
                            materials.Add(mat,item);
                            foreach(var property in mat.GetTexturePropertyNames())
                            {var tex=mat.GetTexture(property);if(tex)textures.Add(tex);}
                        }
                        item.uses++;if(block)item.propertyBlockUses++;
                    }
                }
                foreach(var body in chunk.GetComponentsInChildren<Rigidbody>(false))
                {buckets[CategoryOf(body.transform,semantic)].rigidbodyCount++;snap.bodyCount++;}
                foreach(var col in chunk.GetComponentsInChildren<Collider>(false))
                {
                    if(!col.enabled)continue;
                    var c=buckets[CategoryOf(col.transform,semantic)];if(col.isTrigger)c.triggers++;
                    switch(col)
                    {
                        case MeshCollider mesh:c.meshColliders++;snap.meshColliders++;c.collisionTriangles+=Triangles(mesh.sharedMesh);
                            if(mesh.convex){c.convexMeshColliders++;snap.convexMeshColliders++;}break;
                        case BoxCollider:c.boxColliders++;break;case CapsuleCollider:c.capsuleColliders++;break;
                        case SphereCollider:c.sphereColliders++;break;case TerrainCollider:c.terrainColliders++;break;
                        default:c.otherColliders++;break;
                    }
                }
            }
            snap.categories=buckets.Values.OrderBy(x=>x.name).ToArray();
            snap.residentTriangles=snap.categories.Sum(x=>x.residentTriangles);snap.nearTriangles=snap.categories.Sum(x=>x.nearTriangles);
            snap.farTriangles=snap.categories.Sum(x=>x.farTriangles);snap.meshes=meshes.Count;
            snap.uniqueMaterials=materials.Count;
            snap.duplicateInstanceKeySlots=instances.Values.Where(n=>n>1).Sum(n=>n);
            snap.repeatedMaterialNameInstances=materials.Values.GroupBy(x=>(x.name,x.shader,x.path)).Where(g=>g.Count()>1).Sum(g=>g.Count());
            snap.largestMaterials=materials.Values.OrderByDescending(x=>x.uses).ThenBy(x=>x.path).ThenBy(x=>x.name).Take(30).ToArray();
            snap.largestMeshes=biggest.OrderByDescending(x=>x.triangles).ThenBy(x=>x.path).ThenBy(x=>x.name).Take(30).ToArray();
            snap.referencedTextures=textures.Select(TextureInfo).OrderByDescending(x=>x.observedMemoryBytes).ThenBy(x=>x.path).ThenBy(x=>x.name).ToArray();
            snap.textures=snap.referencedTextures.Length;snap.textureImporterCount=snap.referencedTextures.Count(x=>x.importType!=null);
            snap.nonReadableTextures=snap.referencedTextures.Count(x=>!x.readable);snap.textureMemoryEstimate=snap.referencedTextures.Sum(x=>x.observedMemoryBytes);
            snap.tram=AuditTram(tram,city,at);
            snap.textureWarnings=snap.referencedTextures.Where(x=>x.importType!=null&&(x.readable||(!x.mipmaps&&(x.width>=512||x.height>=512))||
                x.compression=="Uncompressed")).Select(x=>$"{x.path}: readable={x.readable}; mip={x.mipmaps}; size={x.width}x{x.height}; compression={x.compression}").ToArray();
            Debug.Log($"CITY_PERF_AUDIT {name} tiles={snap.loadedCount} near={snap.nearTriangles} far={snap.farTriangles} renderers={snap.categories.Sum(x=>x.renderers)} mats={snap.uniqueMaterials} textures={snap.textures} meshcol={snap.meshColliders}");
            return snap;
        }
        [Serializable] sealed class Report{public int schema=1;public Snapshot[] scopes;}
        [MenuItem("pAnos/Кемерово/Проверки/Инвентаризация производительности")]
        private static void RunMenu()
        {
            // Audit only in a clean batch clone: never unexpectedly unload the
            // owner's current Scene view and working selection.
            EditorUtility.DisplayDialog("Инвентаризация",
                "Запускайте CityPerformanceAudit.Run в отдельной копии проекта, используя -panosAuditOutput <json>. Контроль сохраняет исходные данные.","OK");
        }
        public static void Run()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Run the inventory in a disposable batch copy.");
            var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-panosAuditOutput");
            if(arg<0)throw new ArgumentException("-panosAuditOutput <json>");
            EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city)throw new Exception("CityWorld not found.");
            var network=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!network)throw new Exception("Missing network for draw-mesh audit.");
            using var tram=new TramVisual(network);
            var scopes=new[]{Inspect("raduga-r2",city,tram,new Vector3(700,0,1450),2),
                Inspect("park-r1",city,tram,new Vector3(850,0,1560),1),
                Inspect("bridge-r1",city,tram,new Vector3(-1800,0,-1800),1)};
            File.WriteAllText(args[arg+1],JsonUtility.ToJson(new Report{scopes=scopes},true));
            Debug.Log("CITY_PERF_AUDIT_PASS "+scopes.Length+" scopes");
        }
    }
}
