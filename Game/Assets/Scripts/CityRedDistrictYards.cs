using System.Linq;
// Address-scoped overlay. No replacement or suppression of KMC1 meshes, roadways,
// terrain or route #10. Only baked, audited district cells ever resolve assets.
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.Rendering;
namespace Panos.City {
 public sealed partial class CityChunk {
  [Serializable] public sealed class RedPlant { public string kind; public float x,y,z,yaw,scale; }
  [Serializable] public sealed class RedLayer { public string resource,label,guard;public float minX,minZ,maxX,maxZ; public RedPlant[] plants;public string[] buildings; }
  [Serializable] public sealed class RedPlan {public RedLayer[] layers;}
  public const string RedDistrictPref="Panos.City.RedDistrictYards";
  public int RedDistrictActiveLayers {get;private set;}
  static readonly Dictionary<string,StageReadCacheEntry> RedParts=new();
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
  static void ClearRedParts()=>RedParts.Clear();
  static bool RedNear(RedLayer l,Vector3 a,Vector3 b,float w){
   return Mathf.Max(a.x,b.x)+w>=l.minX&&Mathf.Min(a.x,b.x)-w<=l.maxX&&Mathf.Max(a.z,b.z)+w>=l.minZ&&Mathf.Min(a.z,b.z)-w<=l.maxZ;
  }
  // Non-security fingerprint of only road/surface inputs that can affect this layer.
  // Source edits win: moving/inserting/removing a street disables this overlay until rebuilt.
  string RedGuard(RedLayer l,CityOverrides edits){
   uint h=2166136261;void Int(int x){unchecked{h=(h^(uint)x)*16777619;}}void Str(string x){if(x==null){Int(-1);return;}Int(x.Length);foreach(char v in x)Int(v);}
   void Num(float v)=>Int(Mathf.RoundToInt(v*100));void Pt(Vector3 v){Num(v.x);Num(v.y);Num(v.z);}
   foreach(var r in Roads){var pts=r.Points;if(pts==null||pts.Length<2)continue;bool inside=false;
    for(int i=1;i<pts.Length&&!inside;i++)inside=RedNear(l,pts[i-1],pts[i],Mathf.Max(4,r.Width*.6f));if(!inside)continue;
    Str(r.Id);Int(r.Kind);Num(r.Width);Int(pts.Length);foreach(var v in pts)Pt(v);if(r.Profile!=null)Str(JsonUtility.ToJson(r.Profile));}
   if(edits){foreach(var s in edits.surfaces){if(s.cell!=Cell)continue;var ctr=new Vector3(s.center.x,0,s.center.y);if(RedNear(l,ctr,ctr,(Mathf.Abs(s.size.x)+Mathf.Abs(s.size.y))*.65f))Str(JsonUtility.ToJson(s));}
    if(l.buildings!=null)foreach(var b in edits.buildings){if(Array.IndexOf(l.buildings,b.id)<0)continue;Str(b.id);Int(b.deleted?1:0);Pt(b.offset);Num(b.rotationY);Num(b.modelScale.x);Num(b.modelScale.y);
     if(b.outline!=null)foreach(var ring in b.outline)if(ring?.vertices!=null)foreach(var v in ring.vertices){Num(v.x);Num(v.y);}
     if(b.copy!=null)Str(JsonUtility.ToJson(b.copy));}}
   return h.ToString("x8",CultureInfo.InvariantCulture);
  }
#if UNITY_EDITOR
  public string RedEditorGuard(RedLayer layer,CityOverrides edits)=>RedGuard(layer,edits);
#endif
  void AttachRedEntry(House h,GameObject model){
   if(Cell.x!=1||Cell.y!=1)return;
   switch(h.Id){case "250541773824":case "234748896256":case "191090310144":case "101244542976":break;default:return;}
   var prefab=Resources.Load<GameObject>("Kemerovo/RedDistrict/Entry_"+h.Id);
   if(!prefab||!prefab.TryGetComponent<RedDistrictEntrance>(out var binding)||binding.hostModel!=model)return;
   var addon=Instantiate(prefab,h.Model,false);addon.name="Вход "+h.Id;
  }
  void PrepareRedDistrictYards(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision){
   RedDistrictActiveLayers=0;
   if(!((Cell.x==0&&Cell.y==1)||(Cell.x==1&&(Cell.y==1||Cell.y==2)))||PlayerPrefs.GetInt(RedDistrictPref,1)==0)return;
   var plan=Resources.Load<TextAsset>("Kemerovo/RedDistrict/Plan_"+Cell.x+"_"+Cell.y);if(!plan)return;
   var cfg=JsonUtility.FromJson<RedPlan>(plan.text);if(cfg?.layers==null)return;
   foreach(var l in cfg.layers){if(l==null||string.IsNullOrEmpty(l.guard)||RedGuard(l,edits)!=l.guard)continue;
    var a=Resources.Load<TextAsset>("Kemerovo/"+l.resource);if(!a)continue;
    RedParts.TryGetValue(l.resource,out var cache);
    StagePart[] parts;try{parts=ReadHeavyStage(a,ref cache);RedParts[l.resource]=cache;}catch(Exception e){Debug.LogError("Red district payload: "+e.Message);continue;}
    var root=new GameObject("Красный квартал · "+l.label){hideFlags=HideFlags.DontSave};root.transform.SetParent(transform,false);
    var meshes=new List<Mesh>();var soils=new List<Collider>();try{
     var walk=Resources.Load<Material>("Kemerovo/ApprovedWalks/Walk");var court=Resources.Load<Material>("Kemerovo/ApprovedWalks/CourtWalk");var entry=Resources.Load<Material>("Kemerovo/ApprovedWalks/Entry");
     if(!walk||!court||!entry)throw new InvalidOperationException("approved paving absent");
     var grain=Resources.Load<Texture2D>("Kemerovo/Q7684GroundGrain");
     bool r7FenceArt=l.resource=="School36ArtFenceR7_1_1"||l.resource=="School36ArtFenceR7_1_2";
     bool sportsNetArt=l.resource=="School36SportsNet_1_1";
     bool publicWalkArt=l.resource=="School36PublicWalk_1_1";
     bool greenArt=l.resource=="School36GreenArt_1_1"||l.resource=="School36GreenArt_1_2";
     bool newArt=publicWalkArt||greenArt||l.resource=="Kindergarten19Art_1_1"||l.resource=="Kindergarten91Art_1_1"||l.resource=="Kindergarten238Art_1_2"||l.resource=="School36Landscape_1_1"||l.resource=="School36Landscape_1_2"||l.resource=="School36AtriumArt_1_1";
     bool fenceArt=r7FenceArt||l.resource=="School36ArtFence_1_1"||l.resource=="School36ArtFence_1_2";
     bool schoolArt=greenArt||l.resource=="School36Landscape_1_1"||l.resource=="School36Landscape_1_2"||l.resource=="School36AtriumArt_1_1";
     foreach(var p in parts){if((greenArt||sportsNetArt||publicWalkArt||r7FenceArt)&&(p.solid||p.road))throw new InvalidOperationException("visual-only art greenery must not alter physics");bool ph=p.material=="PhysicsOnly";if(ph&&!collision)continue;
      if(ph!=p.solid)throw new InvalidOperationException("render shell must be separate "+p.name);
      var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};meshes.Add(mesh);mesh.vertices=p.vertices;
      if(!ph)mesh.uv=p.uv;mesh.triangles=p.triangles;mesh.RecalculateBounds();if(!ph)mesh.RecalculateNormals();
      var go=new GameObject(p.name){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};go.transform.SetParent(root.transform,false);
      if(ph){var col=go.AddComponent<MeshCollider>();col.sharedMesh=mesh;bool loose=p.name.IndexOf("soil",StringComparison.OrdinalIgnoreCase)>=0||p.name.IndexOf("sand",StringComparison.OrdinalIgnoreCase)>=0;
       col.sharedMaterial=physics[loose?1:2];if(loose){Soil.Add(col);soils.Add(col);}continue;}
      var r=go.AddComponent<MeshRenderer>();go.AddComponent<MeshFilter>().sharedMesh=mesh;var mat=p.material;
      if(mat=="Walk"||mat=="CourtWalk"||mat=="Entry")r.sharedMaterial=mat=="Walk"?walk:mat=="CourtWalk"?court:entry;
      else if((greenArt||(l.resource=="School36Landscape_1_1"&&p.name=="SGArtR6_SoftIsland"))&&mat=="FriendshipTurf"){var turf=Resources.Load<Material>("Kemerovo/FriendshipTurf");if(!turf)throw new InvalidOperationException("approved park turf absent");r.sharedMaterial=turf;r.shadowCastingMode=ShadowCastingMode.Off;}
      else if(newArt&&mat=="KG238Paving"){
       var paving=Resources.Load<Material>("Kemerovo/ApprovedWalks/KG238Paving");
       if(!paving)throw new InvalidOperationException("approved art paving absent");r.sharedMaterial=paving;r.shadowCastingMode=ShadowCastingMode.Off;
      }
      else if(sportsNetArt&&(mat=="SchoolBallNet"||mat=="SchoolBallNetGrid")){
       var net=Resources.Load<Material>("Kemerovo/SchoolSports/"+mat);
       if(!net)throw new InvalidOperationException("approved sport art net material absent");r.sharedMaterial=net;if(mat=="SchoolBallNetGrid")r.shadowCastingMode=ShadowCastingMode.Off;
      }
      else if(fenceArt&&mat=="SchoolFence"){
       var fence=Resources.Load<Material>("Kemerovo/SchoolSports/SchoolFence");
       if(!fence)throw new InvalidOperationException("school art fence material absent");r.sharedMaterial=fence;
      }
      else if(newArt&&(mat=="SchoolCourtRed"||mat=="SchoolCourtDark"||mat=="SchoolCourtGreen"||mat=="SchoolFence")){
       var art=Resources.Load<Material>("Kemerovo/SchoolSports/"+mat);
       if(!art)throw new InvalidOperationException("shared art material absent "+mat);r.sharedMaterial=art;if(mat!="SchoolFence")r.shadowCastingMode=ShadowCastingMode.Off;
      }
      else if((newArt&&mat=="SchoolMarigold")||(schoolArt&&mat=="SchoolGardenCurb")){
       var flower=Resources.Load<Material>("Kemerovo/SchoolSports/"+mat);
       if(!flower)throw new InvalidOperationException("school art material absent "+mat);r.sharedMaterial=flower;if(mat=="SchoolMarigold")r.shadowCastingMode=ShadowCastingMode.Off;
      }
      else if(l.resource=="School36Sports_1_1"&&(mat=="SchoolTrack"||mat=="SchoolCourtRed"||mat=="SchoolCourtDark"||mat=="SchoolCourtGreen"||mat=="SchoolTurf"||mat=="SchoolNaturalTurf"||mat=="SchoolFence")){
       var sports=Resources.Load<Material>("Kemerovo/SchoolSports/"+mat);
       if(!sports)throw new InvalidOperationException("school sports material absent "+mat);
       r.sharedMaterial=sports;
       if(mat!="SchoolFence")r.shadowCastingMode=ShadowCastingMode.Off;
      }
      else{
       var (i,col)=mat switch{
        "Asphalt"=>StageMaterial("Road"),"Soil"=>(2,new Color(.42f,.34f,.25f)),"Sand"=>(2,new Color(.67f,.59f,.45f)),
        "Grass"=>StageMaterial("Grass"),"Curb"=>StageMaterial("Curb"),"RubberDark"=>(3,new Color(.245f,.224f,.205f)),
        "PaintedLine"=>StageMaterial("Paint"),"Steel"=>StageMaterial("Steel"),"Timber"=>StageMaterial("Wood"),"PaintRed"=>(4,new Color(.68f,.18f,.15f)),
        "PaintTurquoise" when newArt=>(4,new Color(.10f,.58f,.55f)),"PaintYellow" when newArt=>(4,new Color(.91f,.65f,.14f)),
        "PaintBlue"=>(4,new Color(.14f,.32f,.55f)),"PaintGreen"=>(4,new Color(.18f,.43f,.23f)),"RoofBlue"=>(6,new Color(.15f,.34f,.6f)),
        _=>throw new InvalidOperationException("Unreviewed material: "+mat) };
       r.sharedMaterial=palette[i];var props=MaterialProperties(r.sharedMaterial);props.SetColor("_BaseColor",col);
       if((mat=="Soil"||mat=="Sand")&&grain){props.SetTexture("_BaseMap",grain);props.SetVector("_BaseMap_ST",new Vector4(1.35f,1.35f,0,0));}
       CityStageMaterialCache.Apply(root,r,props,palette);
      }
      if(p.road||mat=="PaintedLine"||mat=="Walk"||mat=="CourtWalk"||mat=="Entry"||mat=="Grass"||mat=="Asphalt")r.shadowCastingMode=ShadowCastingMode.Off;
     }
     // Scoped authored far LOD for the game sports surface only. Near sports geometry and colliders stay intact.
     if(l.resource=="School36Sports_1_1"){
      var near=root.GetComponentsInChildren<MeshRenderer>().Where(rr=>rr.gameObject.name.StartsWith("SportFlush_",StringComparison.Ordinal)).ToArray();
      const string surfaceLowKey="SchoolSports/SportSurfaceLow";
      var lowAsset=Resources.Load<TextAsset>("Kemerovo/"+surfaceLowKey);var mat=Resources.Load<Material>("Kemerovo/SchoolSports/SchoolSportSurfaceLow");
      if(near.Length!=31||!lowAsset||!mat)throw new InvalidOperationException("school sports surface LOD data absent");
      RedParts.TryGetValue(surfaceLowKey,out var lowCache);var lowParts=ReadHeavyStage(lowAsset,ref lowCache);RedParts[surfaceLowKey]=lowCache;
      var surfRoot=new GameObject("Художественное спортпокрытие · LOD"){hideFlags=HideFlags.DontSave};surfRoot.transform.SetParent(root.transform,false);
      foreach(var rr in near)rr.transform.SetParent(surfRoot.transform,false);
      var lower=new List<Renderer>();foreach(var part in lowParts){
       if(part.material!="SchoolSportSurfaceLow"||part.solid||part.road)throw new InvalidOperationException("unexpected sport surface LOD");
       var m=new Mesh{name=part.name,indexFormat=part.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};meshes.Add(m);m.vertices=part.vertices;m.uv=part.uv;m.triangles=part.triangles;m.RecalculateBounds();m.RecalculateNormals();
       var go=new GameObject(part.name){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};go.transform.SetParent(surfRoot.transform,false);
       var r=go.AddComponent<MeshRenderer>();go.AddComponent<MeshFilter>().sharedMesh=m;r.sharedMaterial=mat;r.shadowCastingMode=ShadowCastingMode.Off;lower.Add(r);
      }
      if(lower.Count==0)throw new InvalidOperationException("empty school sports surface LOD");
      var sportLOD=surfRoot.AddComponent<LODGroup>();sportLOD.SetLODs(new[]{new LOD(.78f,near),new LOD(.00065f,lower.ToArray())});sportLOD.RecalculateBounds();
      // Large combined field bounds otherwise postpone its texture LOD even in an elevated medium overview. Use authored effective detail size only; no spatial culling changes.
      sportLOD.size=Mathf.Min(sportLOD.size,32f);
     }
     if(l.resource=="School36Sports_1_1"&&root.GetComponentsInChildren<MeshRenderer>().Any(rr=>rr.sharedMaterial&&rr.sharedMaterial.name=="SchoolFence"))
      throw new InvalidOperationException("superseded school art fence data present");
     if(fenceArt){
      var near=root.GetComponentsInChildren<MeshRenderer>().ToDictionary(rr=>rr.gameObject.name);
      var lowKey=l.resource=="School36ArtFence_1_1"?"SchoolSports/FenceLow":l.resource+"_Low";
      var lowAsset=Resources.Load<TextAsset>("Kemerovo/"+lowKey);
      if(near.Count==0||!lowAsset||near.Values.Any(rr=>!rr.sharedMaterial||rr.sharedMaterial.name!="SchoolFence")||root.GetComponentsInChildren<MeshCollider>().Length!=0)
       throw new InvalidOperationException("school art fence LOD data absent");
      RedParts.TryGetValue(lowKey,out var lowCache);
      var lowParts=ReadHeavyStage(lowAsset,ref lowCache);RedParts[lowKey]=lowCache;
      if(lowParts.Length!=near.Count||lowParts.Select(part=>part.name).Distinct().Count()!=near.Count)throw new InvalidOperationException("school art fence LOD part count");
      foreach(var part in lowParts){
       if(!near.TryGetValue(part.name,out var hi)||part.material!="SchoolFence"||part.solid||part.road)throw new InvalidOperationException("unexpected art fence LOD");
       var fenceRoot=new GameObject("Художественная ограда · LOD · "+part.name){hideFlags=HideFlags.DontSave};fenceRoot.transform.SetParent(root.transform,false);
       hi.transform.SetParent(fenceRoot.transform,false);
       var m=new Mesh{name=part.name+"_Low",indexFormat=part.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};meshes.Add(m);m.vertices=part.vertices;m.uv=part.uv;m.triangles=part.triangles;m.RecalculateBounds();m.RecalculateNormals();
       var go=new GameObject(part.name+"_Low"){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};go.transform.SetParent(fenceRoot.transform,false);
       var rr=go.AddComponent<MeshRenderer>();go.AddComponent<MeshFilter>().sharedMesh=m;rr.sharedMaterial=hi.sharedMaterial;
       var lod=fenceRoot.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.65f,new Renderer[]{hi}),new LOD(.00065f,new Renderer[]{rr})});lod.RecalculateBounds();
       // Authored decorative silhouette LOD before thin ornament becomes subpixel; keeps the same visual bounds and no active collider.
       lod.size=Mathf.Clamp(lod.size,10f,16f);
      }
     }
     if(sportsNetArt){
      var near=root.GetComponentsInChildren<MeshRenderer>().ToDictionary(rr=>rr.gameObject.name);
      var lowKey=l.resource+"_Low";var lowAsset=Resources.Load<TextAsset>("Kemerovo/"+lowKey);
      if(near.Count==0||!lowAsset||near.Values.Any(rr=>!rr.sharedMaterial||(rr.sharedMaterial.name!="SchoolBallNet"&&rr.sharedMaterial.name!="SchoolBallNetGrid"))||root.GetComponentsInChildren<MeshCollider>().Length!=0)
       throw new InvalidOperationException("sport art net LOD data absent");
      RedParts.TryGetValue(lowKey,out var lowCache);
      var lowParts=ReadHeavyStage(lowAsset,ref lowCache);RedParts[lowKey]=lowCache;
      if(lowParts.Length!=near.Count||lowParts.Select(part=>part.name).Distinct().Count()!=near.Count)throw new InvalidOperationException("sport art net LOD part count");
      foreach(var part in lowParts){
       if(!near.TryGetValue(part.name,out var hi)||part.material!=hi.sharedMaterial.name||part.solid||part.road)throw new InvalidOperationException("unexpected sport art net LOD");
       var netRoot=new GameObject("Художественная спортсетка · LOD · "+part.name){hideFlags=HideFlags.DontSave};netRoot.transform.SetParent(root.transform,false);hi.transform.SetParent(netRoot.transform,false);
       var m=new Mesh{name=part.name+"_Low",indexFormat=part.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};meshes.Add(m);m.vertices=part.vertices;m.uv=part.uv;m.triangles=part.triangles;m.RecalculateBounds();m.RecalculateNormals();
       var go=new GameObject(part.name+"_Low"){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};go.transform.SetParent(netRoot.transform,false);
       var rr=go.AddComponent<MeshRenderer>();go.AddComponent<MeshFilter>().sharedMesh=m;rr.sharedMaterial=hi.sharedMaterial;if(part.material=="SchoolBallNetGrid")rr.shadowCastingMode=ShadowCastingMode.Off;
       var lod=netRoot.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.07f,new Renderer[]{hi}),new LOD(.00065f,new Renderer[]{rr})});lod.RecalculateBounds();
      }
     }
     var pool=new Dictionary<string,GameObject>();
     if(l.plants!=null)foreach(var t in l.plants){if(t==null||!CityApprovedPool.Plant(t.kind)||t.scale<=0)throw new InvalidOperationException("unapproved plant");
      var pos=new Vector3(t.x,t.y,t.z);var world=transform.position+pos;bool duplicate=false;
      if(overrides)foreach(var q in overrides.props)if(Vegetation(q.kind)&&(new Vector2(q.position.x-world.x,q.position.z-world.z)).sqrMagnitude<9){duplicate=true;break;}
      if(duplicate)continue;if(!pool.TryGetValue(t.kind,out var prefab))pool[t.kind]=prefab=Resources.Load<GameObject>("Street/"+t.kind);
      if(!prefab)throw new InvalidOperationException("approved vegetation asset absent: "+t.kind);
      var go=Instantiate(prefab,root.transform,false);go.name=t.kind;go.transform.SetLocalPositionAndRotation(pos,Quaternion.Euler(0,t.yaw,0));go.transform.localScale=Vector3.one*t.scale;
      if(!collision||greenArt)foreach(var c in go.GetComponentsInChildren<Collider>(true))c.enabled=false;
     }
     ownedMeshes.AddRange(meshes);RedDistrictActiveLayers++;
    }catch(Exception e){foreach(var c in soils)Soil.Remove(c);root.SetActive(false);if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
     foreach(var m in meshes)if(Application.isPlaying)Destroy(m);else DestroyImmediate(m);Debug.LogError("Red district overlay declined: "+e.Message);}
   }
  }
 }
}
