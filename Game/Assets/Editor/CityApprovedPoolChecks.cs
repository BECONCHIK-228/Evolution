using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        static void PoolNeed(bool condition,string detail){if(!condition)throw new InvalidDataException("Approved pool: "+detail);}
        public static void VerifyApprovedPool()
        {
            PoolNeed(Application.isBatchMode,"не запускать рабочий редактор");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=FindFirstObjectByType<CityWorld>();
            var original=city.Edits;var scratch=CreateInstance<CityOverrides>();
            void Bind(CityOverrides value)
            {
                using var so = new SerializedObject(city);
                so.FindProperty("edits").objectReferenceValue=value;
                so.ApplyModifiedPropertiesWithoutUndo();
                PoolNeed(city.Edits==value,"scratch binding");
            }
            CityEditorWindow window=null;var evidence=Path.GetFullPath(Environment.GetCommandLineArgs().SkipWhile(a=>a!="-approvedEvidence").Skip(1).First());
            Directory.CreateDirectory(evidence);
            var rows=new List<string>();
            try
            {
                // Use the SAME public menu action a user clicks, then the actual existing
                // Choose/StampProps and single-click handlers; scratch props never serialize to disk.
                Bind(scratch);city.ReloadStreet();city.ShowArea(new(100,0,2450),0);
                PoolNeed(EditorApplication.ExecuteMenuItem("pAnos/Кемерово/Объекты/Утверждённый пул"),"вход меню");
                window=Resources.FindObjectsOfTypeAll<CityEditorWindow>().First(w=>w.category==ApprovedCategory&&w.mode==Mode.Objects);
                PoolNeed(window.world==city&&window.Categories[ApprovedCategory]==CityApprovedPool.Section,"каталог");
                PoolNeed(window.singleKind=="Park4K_Leafy"&&PlantNames[window.plant].StartsWith("4K"),"новые инструменты по умолчанию используют утверждённые растения");
                var items=window.Catalog.Where(window.Matches).ToArray();
                PoolNeed(items.Length==CityApprovedPool.Entries.Length&&items.Select(x=>x.kind).ToHashSet().SetEquals(CityApprovedPool.Entries.Select(e=>e.Kind)),"неполный/дублированный пул");
                var shared=Resources.Load<Material>("Kemerovo/FriendshipBranches");
                var atlas=(Texture2D)shared.mainTexture;
                var ti=AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(atlas)) as TextureImporter;
                PoolNeed(atlas.width==4096&&atlas.height==2048&&!atlas.isReadable&&ti.mipmapEnabled&&ti.maxTextureSize==4096&&ti.alphaSource!=TextureImporterAlphaSource.None,"нативный 4K атлас");
                var sample=new Vector3(100,0,2450);
                // Search an actual open, flat sampled area in this temporary scene; no real planting decisions.
                bool Empty(Vector3 p)
                {
                    var top=Physics.RaycastAll(p+Vector3.up*40,Vector3.down,45).OrderBy(h=>h.distance).FirstOrDefault();
                    return top.collider&&top.point.y<.3f;
                }
                for(int trial=0;trial<20;trial++)
                {
                    if(Enumerable.Range(0,9).All(i=>Empty(sample+new Vector3(i%3*8,0,i/3*10))))break;
                    sample+=Vector3.right*20;
                }
                var last=default(CityOverrides.Prop);
                int index=0;
                foreach(var e in CityApprovedPool.Entries)
                {
                    var prefab=city.Street.Resolve(e.Kind);PoolNeed(prefab&&prefab.name==e.Kind,"штатный resolve "+e.Kind);
                    var p=sample+new Vector3(index%3*8,0,index/3*10);index++;
                    window.Choose(e.Kind);window.stampScale=1;window.stampYaw=0;window.lineProps=false;window.randomKind=false;
                    var prev=scratch.props.Count;
                    if(index==1)
                    {
                        window.singleKind=e.Kind;window.plantYaw=0;window.plantScale=1;
                        window.PlaceSinglePlant(window.OnPlantRayGroundForTest(p));
                    }
                    else window.StampProps(p);
                    PoolNeed(scratch.props.Count==prev+1,"размещение "+e.Kind);
                    last=scratch.props.Last();
                    PoolNeed(last.kind==e.Kind,"kind");
                    var tile=city.LoadedChunk(city.CellAt(last.position));var root=tile.Props[last.id];
                    PoolNeed(root&&root.name==e.Kind,"создан экземпляр");
                    var col=root.GetComponentsInChildren<Collider>();
                    var lods=root.GetComponentsInChildren<LODGroup>();
                    long n=0,f=0;
                    if(e.Plant)
                    {
                        PoolNeed(CityChunk.Vegetation(e.Kind)&&lods.Length==1&&lods[0].GetLODs().Length==2,"ровно одна LOD-цепь");
                        var L=lods[0].GetLODs();
                        PoolNeed(!L[0].renderers.Intersect(L[1].renderers).Any(),"двойная геометрия на LOD");
                        long tris(Renderer r){var mesh=r.GetComponent<MeshFilter>().sharedMesh;long x=0;for(int j=0;j<mesh.subMeshCount;j++)x+=(long)mesh.GetIndexCount(j)/3;return x;}
                        n=L[0].renderers.Sum(tris);f=L[1].renderers.Sum(tris);
                        PoolNeed(n>f&&f<n*.15f&&n<3000,"геометрия LOD "+e.Kind);
                        foreach(var lod in L)
                        {
                            var materials=lod.renderers.SelectMany(r=>r.sharedMaterials).ToArray();
                            PoolNeed(materials.All(m=>m&&m.enableInstancing),"reuse instancing material");
                            PoolNeed(materials.Any(m=>m.mainTexture==atlas&&m.IsKeywordEnabled("_ALPHATEST_ON")),"тот же 4K atlas");
                        }
                        PoolNeed(e.Tree?col.Length==1&&col[0] is CapsuleCollider c&&c.radius<.2f:col.Length<=1,"простая физика ствола/куста");
                        PoolNeed(CatalogVisibleFilters(prefab).Length==1,"двойное LOD в каталоге");
                    }
                    else
                    {
                        PoolNeed(window.spacing==e.Step&&col.Length==1&&col[0] is BoxCollider,"шаг и единый коллайдер покрытия");
                        PoolNeed(col[0].Raycast(new Ray(last.position+Vector3.up*2,Vector3.down),out var hit,3)&&Mathf.Abs(hit.point.y-last.position.y-e.Height)<.01f,"физическая поверхность "+e.Kind);
                    }
                    rows.Add(e.Kind+" near="+n+" far="+f+" collider="+col.Length);
                }
                // Place two adjoining paving panels through the real line stamp handler.
                window.Choose("ParkWalkGravel");window.lineProps=true;window.stampScale=1;window.stampYaw=0;
                var begin=sample+new Vector3(32,0,12);var before=scratch.props.Count;
                window.StampProps(begin);window.StampProps(begin+Vector3.right*4);
                PoolNeed(scratch.props.Count==before+2,"ряд ставит ровно два модуля");
                var line=scratch.props.Skip(before).ToArray();
                PoolNeed(Mathf.Abs(Vector3.Distance(line[0].position,line[1].position)-4)<.015f,"отсутствие наложения соседних модулей");
                // Draw the actual near geometry used by native Scene thumbnail/preview.
                foreach(var e in CityApprovedPool.Entries)
                {
                    var texture=window.RenderCatalogModel(city.Street.Resolve(e.Kind),Quaternion.Euler(12,156,0),480);
                    PoolNeed(texture&&texture.width==480,"превью "+e.Kind);
                    File.WriteAllBytes(Path.Combine(evidence,e.Kind+".png"),texture.EncodeToPNG());DestroyImmediate(texture);
                }
                File.WriteAllLines(Path.Combine(evidence,"pool.txt"),rows);
                Debug.Log("APPROVED_POOL_NATIVE PASS="+rows.Count+" sharedAtlas="+atlas.width+"x"+atlas.height+" line=2");
            }
            finally
            {
                if(window){window.FinishProps();DestroyImmediate(window);}
                city.Clear();Bind(original);city.ReloadStreet();Undo.ClearUndo(scratch);DestroyImmediate(scratch);
            }
        }
        // The SinglePlant click invokes this same placement routine after finding a surface.
        Vector3 OnPlantRayGroundForTest(Vector3 p)=>OnSurface(p);
    }
}
