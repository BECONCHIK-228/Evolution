using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    /// Inspector/report only. It never rewrites an FBX, prefab, material, texture or original collider.
    public static class CityRenderBudgetEditor
    {
        private static string Csv(string s)
        {
            string q=((char)34).ToString();
            return q+(s??"").Replace(q,q+q).Replace((char)13,(char)32).Replace((char)10,(char)32)+q;
        }
        private static bool IsCollision(MeshFilter f) => f.name.Contains("Collision",StringComparison.OrdinalIgnoreCase)||
            f.sharedMesh.name.Contains("Collision",StringComparison.OrdinalIgnoreCase);
        private static bool CityModelPath(string p) => (p.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase)||p.EndsWith(".prefab",StringComparison.OrdinalIgnoreCase))&&
            (p.StartsWith("Assets/City/Buildings/",StringComparison.Ordinal)||p.StartsWith("Assets/Resources/Kemerovo/",StringComparison.Ordinal)||
             p.StartsWith("Assets/Resources/Street/",StringComparison.Ordinal)||p.StartsWith("Assets/StreetKit/",StringComparison.Ordinal)||p.StartsWith("Assets/Resources/RoadKit/",StringComparison.Ordinal));
        [MenuItem("pAnos/Кемерово/Проверки/Бюджет моделей города (CSV)")]
        public static void All()
        {
            var list=AssetDatabase.GetAllAssetPaths().Where(CityModelPath);
            Run(list);
        }
        [MenuItem("pAnos/Кемерово/Проверки/Бюджет выбранных моделей (CSV)")]
        public static void Selected() => Run(Selection.objects.Select(AssetDatabase.GetAssetPath).Where(p=>!string.IsNullOrEmpty(p)).Distinct());
        private static void Run(IEnumerable<string> paths)
        {
            string outPath=Path.Combine("Library","CityRenderBudget.csv");int inspected=0,review=0;
            using(var output=new StreamWriter(outPath,false,System.Text.Encoding.UTF8))
            {
                output.WriteLine("model,visualRenderers,triangles,vertices,submeshes,uniqueMaterials,existingLODGroups,unreadableMeshes,review");
                foreach(var path in paths.OrderBy(x=>x,StringComparer.Ordinal))
                {
                    var model=AssetDatabase.LoadAssetAtPath<GameObject>(path);if(!model)continue;
                    var rr=model.GetComponentsInChildren<MeshRenderer>(true);var lods=model.GetComponentsInChildren<LODGroup>(true).Length;
                    long triangles=0,vertices=0,slots=0;int renderers=0,unreadable=0;var materials=new HashSet<Material>();
                    foreach(var r in rr)
                    {
                        var f=r.GetComponent<MeshFilter>();if(!r.enabled||!f||!f.sharedMesh||IsCollision(f))continue;
                        var m=f.sharedMesh;renderers++;vertices+=m.vertexCount;slots+=m.subMeshCount;if(!m.isReadable)unreadable++;
                        foreach(var mat in r.sharedMaterials)if(mat)materials.Add(mat);
                        for(int i=0;i<m.subMeshCount;i++)if(m.GetTopology(i)==MeshTopology.Triangles)triangles+=(long)m.GetIndexCount(i)/3;
                    }
                    // These are inspection triggers, NOT geometry caps and NOT reasons to disable readable colliders.
                    bool furniture=path.Contains("/Street/")||path.Contains("/StreetKit/")||path.Contains("/RoadKit/")||path.Contains("/RadugaKiosks/");
                    bool heavy=furniture?triangles>20000||slots>24:triangles>120000||slots>64;
                    string hint=heavy?(lods==0?"review repeated opaque detail LOD; preserve signs/silhouette; native images required":"review authored LOD and measured visibility"):"within initial review budget";
                    if(heavy)review++;inspected++;
                    output.WriteLine(string.Join(",",new[]{Csv(path),renderers.ToString(),triangles.ToString(),vertices.ToString(),slots.ToString(),materials.Count.ToString(),lods.ToString(),unreadable.ToString(),Csv(hint)}));
                }
            }
            Debug.Log($"CITY_RENDER_BUDGET_PASS inspected={inspected} review={review}; {Path.GetFullPath(outPath)}. Read-only report: no assets changed.");
            if(!Application.isBatchMode)EditorUtility.RevealInFinder(outPath);
        }
        [MenuItem("pAnos/Кемерово/Проверки/Бюджет загруженной карты (CSV)")]
        public static void LoadedCity()
        {
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city||city.LoadedCount==0){Debug.Log("Нет загруженных участков. Сначала откройте нужную часть города.");return;}
            var groups=new Dictionary<string,(int renderers,long tris,int slots)>();
            var repeated=new Dictionary<(Mesh mesh,Material mat),(int count,long tris)>();
            foreach(var chunk in city.LoadedChunks)
            {
                var houses=new HashSet<Transform>(chunk.Houses.Where(h=>h.Model).Select(h=>h.Model));
                foreach(var renderer in chunk.GetComponentsInChildren<MeshRenderer>())
                {
                    if(!renderer.enabled||renderer.forceRenderingOff)continue;
                    var f=renderer.GetComponent<MeshFilter>();if(!f||!f.sharedMesh)continue;
                    var mesh=f.sharedMesh;long triangles=0;
                    for(int i=0;i<mesh.subMeshCount;i++)if(mesh.GetTopology(i)==MeshTopology.Triangles)triangles+=(long)mesh.GetIndexCount(i)/3;
                    string group="";
                    for(var a=renderer.transform;a&&a!=chunk.transform;a=a.parent)
                        if(houses.Contains(a)){group=a.name.StartsWith("Дом ",StringComparison.Ordinal)?a.name:"Дом "+a.name;break;}
                    var mat=renderer.sharedMaterial;
                    if(string.IsNullOrEmpty(group) && mat && renderer.sharedMaterials.Length==1 &&
                       (mesh.name=="Cube"||mesh.name=="Cylinder") &&
                       AssetDatabase.GetAssetPath(mat).StartsWith("Assets/Resources/RoadKit/Materials/",StringComparison.Ordinal) &&
                       !renderer.HasPropertyBlock())
                    {
                        group="RoadKit · повторяющиеся примитивы (диагностика, включая защищённые)";
                        var key=(mesh,mat);var old=repeated.GetValueOrDefault(key);repeated[key]=(old.count+1,old.tris+triangles);
                    }
                    if(string.IsNullOrEmpty(group))
                    {
                        var root=renderer.transform;
                        while(root.parent&&root.parent!=chunk.transform)root=root.parent;
                        group=root.name;
                    }
                    var previous=groups.GetValueOrDefault(group);
                    groups[group]=(previous.renderers+1,previous.tris+triangles,previous.slots+mesh.subMeshCount);
                }
            }
            var dst="Library/CityLoadedRenderBudget.csv";
            using(var f=new StreamWriter(dst,false,System.Text.Encoding.UTF8))
            {
                f.WriteLine("category,activeRenderers,loadedTriangles,submeshes");
                foreach(var row in groups.OrderByDescending(x=>x.Value.tris))
                    f.WriteLine($"{Csv(row.Key)},{row.Value.renderers},{row.Value.tris},{row.Value.slots}");
                f.WriteLine("repeatCandidate,instances,loadedTriangles,material");
                foreach(var row in repeated.Where(x=>x.Value.count>=8).OrderByDescending(x=>x.Value.count))
                    f.WriteLine($"{Csv(row.Key.mesh.name)},{row.Value.count},{row.Value.tris},{Csv(AssetDatabase.GetAssetPath(row.Key.mat))}");
            }
            Debug.Log($"CITY_LOADED_BUDGET_PASS tiles={city.LoadedCount} heavy_houses={groups.Count(x=>x.Key.StartsWith("Дом ",StringComparison.Ordinal)&&x.Value.tris>120000)} repeated_roadkit={repeated.Values.Sum(x=>x.count)}. All loaded renderers (not GPU visibility); nothing changed.");
            if(!Application.isBatchMode)EditorUtility.RevealInFinder(dst);
        }
    }
}
