using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using Panos.City;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
namespace Panos.CityEditor
{
    public static class CityRadugaKioskEditor
    {
        const string Base="Assets/City/Buildings/RadugaKiosks", Res="Assets/Resources/Kemerovo/RadugaKiosks";
        const string FocusPath="pAnos/Кемерово/Переходы по карте/Радуга — киоски и остановка МЖК",TogglePath="pAnos/Кемерово/Детализация/Радуга — киоски и остановка МЖК";
        [Serializable] public sealed class BuildSpec { public Item[] items; }
        [Serializable] public sealed class Item { public string name;public string[] markers;public int renderMeshes;public MaterialSpec[] materials; }
        [Serializable] public sealed class MaterialSpec { public string name;public float[] baseColor;public float smoothness,metallic; }
        [Serializable] public sealed class CheckSpec { public CheckRow[] rows; }
        [Serializable] public sealed class CheckRow { public string name,label,kind;public Vector3 origin,direction;public float maxDistance,expected,tolerance;public bool open; }
        static string MeshName(MeshFilter m)=>m.sharedMesh?m.sharedMesh.name:"";
        static void BuildOne(Item s)
        {
            if(string.IsNullOrEmpty(s.name)||!s.name.StartsWith("Raduga",StringComparison.Ordinal)||s.name.Any(c=>!char.IsLetterOrDigit(c)))throw new Exception("Unexpected kiosk name");
            var path=Base+"/Models/"+s.name+".fbx";var mi=AssetImporter.GetAtPath(path)as ModelImporter;if(!mi)throw new Exception("Missing kiosk FBX "+path);
            mi.globalScale=1;mi.useFileScale=true;mi.bakeAxisConversion=false;mi.addCollider=false;mi.isReadable=true;mi.importCameras=false;mi.importLights=false;mi.importAnimation=false;mi.SaveAndReimport();
            var imported=AssetDatabase.LoadAssetAtPath<GameObject>(path);if(!imported)throw new Exception("FBX did not load "+path);
            var declared=s.materials.ToDictionary(x=>x.name,StringComparer.Ordinal);var sourceMaterials=imported.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct().ToArray();
            if(declared.Keys.Any(k=>!sourceMaterials.Any(a=>a.name==k)))throw new Exception("Material declaration mismatch "+s.name+" "+string.Join(",",declared.Keys.Where(k=>!sourceMaterials.Any(a=>a.name==k))));
            var folder=Base+"/Materials/"+s.name;Directory.CreateDirectory(folder);AssetDatabase.Refresh();var shader=Shader.Find("Universal Render Pipeline/Lit");if(!shader)throw new Exception("URP Lit missing");var maps=new Dictionary<string,Material>();
            foreach(var src in sourceMaterials){if(maps.ContainsKey(src.name))continue;if(string.IsNullOrEmpty(src.name)||src.name.Any(c=>char.IsControl(c)||"<>:\"/\\|?*".Contains(c)))throw new Exception("Invalid material name");
                var dst=folder+"/"+src.name+".mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(dst);if(!mat){mat=new Material(shader){name=src.name};AssetDatabase.CreateAsset(mat,dst);}else mat.shader=shader;
                var spec=declared.TryGetValue(src.name,out var known)?known:null;var col=spec!=null&&spec.baseColor?.Length>=3?new Color(spec.baseColor[0],spec.baseColor[1],spec.baseColor[2],1):src.color;mat.color=col;mat.SetColor("_BaseColor",col);mat.SetFloat("_Metallic",spec?.metallic??0);mat.SetFloat("_Smoothness",spec?.smoothness??.25f);EditorUtility.SetDirty(mat);maps.Add(src.name,mat);
            }
            AssetDatabase.SaveAssets();mi=AssetImporter.GetAtPath(path)as ModelImporter;foreach(var e in maps)mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material),e.Key),e.Value);mi.SaveAndReimport();imported=AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var parent=new GameObject(s.name);try{var child=(GameObject)PrefabUtility.InstantiatePrefab(imported);child.transform.SetParent(parent.transform,false);child.name="Модель";int render=0;var colliders=new HashSet<string>();foreach(var mf in child.GetComponentsInChildren<MeshFilter>(true)){var mesh=mf.sharedMesh;if(!mesh)throw new Exception("Missing mesh "+mf.name);var rr=mf.GetComponent<MeshRenderer>();var marker=s.markers.FirstOrDefault(n=>mf.name==n||MeshName(mf)==n);foreach(var c in mf.GetComponents<Collider>())UnityEngine.Object.DestroyImmediate(c);if(marker!=null){if(!colliders.Add(marker))throw new Exception("Duplicate collider "+marker);if(rr)rr.enabled=false;var mc=mf.gameObject.AddComponent<MeshCollider>();mc.sharedMesh=mesh;mc.convex=false;}
                    else {if(!rr)throw new Exception("Missing renderer "+mf.name);rr.enabled=true;rr.sharedMaterials=rr.sharedMaterials.Select(m=>m&&maps.TryGetValue(m.name,out var a)?a:m).ToArray();if(rr.sharedMaterials.Any(m=>!m||m.shader.name!="Universal Render Pipeline/Lit"||!AssetDatabase.GetAssetPath(m).StartsWith(folder+"/",StringComparison.Ordinal)))throw new Exception("Missing scoped remap "+mf.name);render++;}}
                if(render!=s.renderMeshes||colliders.Count!=s.markers.Length||!s.markers.All(colliders.Contains))throw new Exception($"Kiosk mesh count {s.name} render {render}/{s.renderMeshes} collision {colliders.Count}/{s.markers.Length}");
                Directory.CreateDirectory(Res+"/Prefabs");AssetDatabase.Refresh();var prefab=PrefabUtility.SaveAsPrefabAsset(parent,Res+"/Prefabs/"+s.name+".prefab");if(!prefab)throw new Exception("Prefab save failed "+s.name);Debug.Log($"RADUGA_KIOSK_PREFAB_PASS {s.name} {render} visible {colliders.Count} collision {maps.Count} materials");}
            finally{UnityEngine.Object.DestroyImmediate(parent);}
        }
        public static void Assemble(){var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-kioskBuildSpec");if(arg<0||arg+1>=args.Length)throw new Exception("Missing -kioskBuildSpec");var s=JsonUtility.FromJson<BuildSpec>(File.ReadAllText(args[arg+1]));if(s?.items==null||s.items.Length!=11||s.items.Select(e=>e.name).Distinct().Count()!=11)throw new Exception("Expected exact 11 kiosk/landing/marking assets");AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);foreach(var e in s.items)BuildOne(e);AssetDatabase.SaveAssets();AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);Debug.Log("RADUGA_KIOSK_IMPORT_PASS 11");}
        public static void AssembleMzhkYellowMarking(){var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-kioskBuildSpec");if(arg<0||arg+1>=args.Length)throw new Exception("Missing -kioskBuildSpec");var spec=JsonUtility.FromJson<BuildSpec>(File.ReadAllText(args[arg+1]));var item=spec.items.Single(e=>e.name=="Raduga85MzhkYellowZigzag");if(item.markers.Length!=0||item.renderMeshes!=1)throw new Exception("Marking may not have a collider");AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);BuildOne(item);AssetDatabase.SaveAssets();AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);Debug.Log("MZHK_YELLOW_MARKING_IMPORT_PASS");}
        static CityWorld Load(){var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(!w){if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return null;EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();}if(!w)throw new Exception("Map not found");w.ShowArea(new Vector3(682,0,1469),1);w.Rebuild(new Vector2Int(0,1));Physics.SyncTransforms();return w;}
        [MenuItem(FocusPath)]public static void Focus(){if(!Load())return;var scene=SceneView.lastActiveSceneView;if(scene){scene.LookAtDirect(new Vector3(683,2,1468),Quaternion.Euler(53,-74,0),135);scene.Focus();scene.Repaint();}}
        [MenuItem(TogglePath)]public static void Toggle(){EditorPrefs.SetBool(CityChunk.RadugaKioskPreference,!EditorPrefs.GetBool(CityChunk.RadugaKioskPreference,true));var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(w&&w.LoadedChunk(new Vector2Int(0,1)))w.Rebuild(new Vector2Int(0,1));}
        [MenuItem(TogglePath,true)]static bool ToggleCheck(){Menu.SetChecked(TogglePath,EditorPrefs.GetBool(CityChunk.RadugaKioskPreference,true));return true;}
        [MenuItem("pAnos/Кемерово/Проверки/Радуга — киоски и остановка МЖК")]
        public static void Verify(){var w=Load();if(!w)return;var ch=w.LoadedChunk(new Vector2Int(0,1));var layer=ch.transform.Find(CityChunk.RadugaKioskRoot);if(!layer||!ch.RadugaKiosksActive||layer.childCount!=11)throw new Exception("Kiosk layer inactive or incomplete");var data=CityChunk.LoadRadugaKioskPlacements();var lookup=new Dictionary<string,Transform>();int totalModels=0,totalColliders=0;
            foreach(var e in data.items){var obj=layer.Find(e.name);if(!obj||Vector3.Distance(obj.position,e.world)>.003f||Vector3.Distance(obj.lossyScale,new Vector3(-1,1,1))>.003f)throw new Exception("Kiosk placement mismatch "+e.name);lookup[e.name]=obj;var rr=obj.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled).ToArray();var cc=obj.GetComponentsInChildren<MeshCollider>(true).Where(c=>c.enabled).ToArray();if(rr.Length!=e.renderMeshes||cc.Length!=e.markers.Length||cc.Any(c=>c.convex||!c.sharedMesh||c.GetComponent<MeshRenderer>()?.enabled==true)||rr.Any(r=>r.sharedMaterials.Any(m=>!m||m.shader.name!="Universal Render Pipeline/Lit"||!AssetDatabase.GetAssetPath(m).StartsWith(Base+"/Materials/"+e.name+"/",StringComparison.Ordinal))))throw new Exception("Kiosk materials/mesh/colliders mismatch "+e.name);totalModels+=rr.Length;totalColliders+=cc.Length;}
            var asset=AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Editor/RadugaKioskChecks.json");if(!asset)throw new Exception("Native kiosk checks unavailable");var checks=JsonUtility.FromJson<CheckSpec>(asset.text);int total=0,good=0;foreach(var q in checks.rows){total++;var obj=lookup[q.name];var hh=Physics.RaycastAll(q.origin,q.direction,q.maxDistance).OrderBy(h=>h.distance).ToArray();var hits=hh.Where(h=>h.collider.transform.IsChildOf(obj)).ToArray();bool ok=false;
                if(q.kind=="body")ok=q.open?hits.Length==0:hits.Length>0;
                else if(q.kind=="roof"){
                    // MZhK includes a real elevated shelter roof above its independently closed retail box.
                    bool stacked=q.name=="Raduga85MzhkStop"&&hits.Length==2&&hits[0].collider.name=="Roof_Collision"&&hits[1].collider.name=="Retail_Collision"&&hits[0].point.y-hits[1].point.y>.20f;
                    ok=(hits.Length==1||stacked)&&Mathf.Abs(hits[0].point.y-q.expected)<q.tolerance&&hits[0].normal.y>.95f;
                }
                else if(q.kind=="pad")ok=hits.Length==1&&Mathf.Abs(hits[0].point.y-q.expected)<q.tolerance&&hits[0].normal.y>.95f&&!hh.Any(h=>h.collider!=hits[0].collider&&!h.collider.transform.IsChildOf(layer)&&Mathf.Abs(h.point.y-hits[0].point.y)<.004f);
                else if(q.kind=="ground"){
                    var supports=hh.Where(h=>h.point.y>=.04f&&h.point.y<.3f&&!lookup.Where(e=>!data.items.First(i=>i.name==e.Key).pad).Any(e=>h.collider.transform.IsChildOf(e.Value))).ToArray();ok=supports.Length>0&&Mathf.Abs(supports[0].point.y-q.expected)<q.tolerance&&!supports[0].collider.name.Contains("Ручное покрытие")&&!(supports[0].collider is MeshCollider soil&&soil.sharedMesh&&soil.sharedMesh.name.Contains("Grass"));
                }
                if(ok)good++;else Debug.LogError($"KIOSK_NATIVE_FAIL {q.label} expected={q.expected:F4} hits={string.Join("|",hh.Select(v=>v.collider.name+"@"+v.point.y.ToString("F4")))}");}
            Debug.Log($"RADUGA_KIOSK_PHYSICAL {good}/{total} meshRenderers={totalModels} colliders={totalColliders}");if(total==0||good!=total)throw new Exception("Kiosk physical QA failure");int marking=ch.VerifyRadugaMzhkMarking();if(marking!=316)throw new Exception("MZhK yellow marking has drifted or gained a collider");Debug.Log("MZHK_MARKING_NATIVE_316_PASS");Debug.Log("RADUGA_KIOSK_NATIVE_PASS");}
        public static void VerifyFallback(){var w=Load();if(!w)return;var cell=new Vector2Int(0,1);bool before=EditorPrefs.GetBool(CityChunk.RadugaKioskPreference,true);try{EditorPrefs.SetBool(CityChunk.RadugaKioskPreference,false);w.Rebuild(cell);var ch=w.LoadedChunk(cell);if(ch.RadugaKiosksActive||ch.transform.Find(CityChunk.RadugaKioskRoot)||!ch.Shakhterov8183YardActive||!ch.ShakhterovExpansionYardActive)throw new Exception("Kiosk fallback changed previous site");
                    Physics.SyncTransforms();var sample=new Vector3(715.08155f,1.5f,1516.1122f);
                    if(!Physics.RaycastAll(sample,Vector3.down,2).Any(h=>h.collider.name=="Газон"&&Mathf.Abs(h.point.y-.19f)<.005f))throw new Exception("MZhK fallback failed to restore original verge");}finally{EditorPrefs.SetBool(CityChunk.RadugaKioskPreference,before);w.Rebuild(cell);}Debug.Log("RADUGA_KIOSK_FALLBACK_PASS");}
    }
}
