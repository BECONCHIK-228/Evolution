// Generated from reviewed local Silver Bor yard plans; source geometry in Tools/City/SilverBorYard.
// Exact stock roads, legacy quarter, terrain and building placement remain independent.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
namespace Panos.City {
  public sealed partial class CityChunk {
    public const string SilverBorYardPreference="Panos.SilverBor.YardEnabled";
    public bool SilverBorYardActive {get;private set;}
    private static StageReadCacheEntry silverBorYardCache;
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    private static void ResetSilverBorYardCache()=>silverBorYardCache=null;
    private static readonly HashSet<string> SilverBorTargetBuildings=new(){"247203755008","326935138304","326935139328","326935140352","326935141376","380873851904","505042349056","1494122104832","846162293760","1240244360192","846162292736","1240244361216","1371541043200"};
    // Width, source counts and three distributed source points guard against silent stock changes.
    private readonly struct SilverBorRoadSig {
      public readonly string id; public readonly int n,kind; public readonly float width;
      public readonly Vector2 a,m,b;
      public SilverBorRoadSig(string id,int n,int kind,float width,Vector2 a,Vector2 m,Vector2 b)
      {this.id=id;this.n=n;this.kind=kind;this.width=width;this.a=a;this.m=m;this.b=b;}
    }
    private static readonly SilverBorRoadSig[] SilverBorRoadSigs={
      new SilverBorRoadSig("157901881344",12,1,3.500000f,new Vector2(294.784363f,533.510803f),new Vector2(327.965942f,524.493896f),new Vector2(363.879211f,513.996399f)),
      new SilverBorRoadSig("157901883392",13,1,3.500000f,new Vector2(363.879211f,513.996399f),new Vector2(337.223267f,462.817047f),new Vector2(312.578156f,415.478210f)),
      new SilverBorRoadSig("191095838720",33,2,5.500000f,new Vector2(373.585510f,698.075134f),new Vector2(519.432800f,732.907166f),new Vector2(661.701050f,779.728394f)),
      new SilverBorRoadSig("247203783680",10,1,3.500000f,new Vector2(363.879211f,513.996399f),new Vector2(386.442902f,554.342468f),new Vector2(404.253601f,586.187439f)),
      new SilverBorRoadSig("326907289600",53,1,3.500000f,new Vector2(360.255951f,506.816254f),new Vector2(403.124878f,366.391663f),new Vector2(324.206726f,517.569763f)),
      new SilverBorRoadSig("326935321600",42,1,3.500000f,new Vector2(721.614441f,352.649200f),new Vector2(545.507812f,447.693207f),new Vector2(377.537567f,538.419983f)),
      new SilverBorRoadSig("380873928704",69,1,3.500000f,new Vector2(552.377258f,615.720642f),new Vector2(675.203430f,586.622498f),new Vector2(661.701050f,779.728394f)),
      new SilverBorRoadSig("401970771968",22,1,3.500000f,new Vector2(396.659271f,698.130798f),new Vector2(378.298798f,616.731934f),new Vector2(331.725159f,531.417969f)),
      new SilverBorRoadSig("401970772992",24,1,3.500000f,new Vector2(413.036682f,677.492065f),new Vector2(521.196960f,711.322266f),new Vector2(552.377258f,615.720642f)),
      new SilverBorRoadSig("470549500928",20,1,3.500000f,new Vector2(519.432800f,732.907166f),new Vector2(585.771484f,733.116577f),new Vector2(668.795837f,761.137939f)),
      new SilverBorRoadSig("470549501952",19,1,3.500000f,new Vector2(392.270905f,642.326111f),new Vector2(459.528229f,633.623108f),new Vector2(458.077637f,693.177063f)),
      new SilverBorRoadSig("470549502976",5,1,3.500000f,new Vector2(407.630249f,618.269836f),new Vector2(405.941925f,602.228638f),new Vector2(404.253601f,586.187439f)),
      new SilverBorRoadSig("470549504000",18,1,3.500000f,new Vector2(461.656647f,681.711121f),new Vector2(510.858368f,663.933289f),new Vector2(550.043945f,622.867371f)),
      new SilverBorRoadSig("627163864064",9,1,3.500000f,new Vector2(733.002747f,555.997437f),new Vector2(746.031921f,519.996582f),new Vector2(759.061157f,483.995667f)),
      new SilverBorRoadSig("715628866560",88,2,5.500000f,new Vector2(666.392944f,112.520821f),new Vector2(766.004150f,500.025757f),new Vector2(882.909607f,843.459106f)),
      new SilverBorRoadSig("826666718208",9,1,3.500000f,new Vector2(588.224121f,627.776550f),new Vector2(621.747192f,639.047729f),new Vector2(655.270264f,650.318848f)),
      new SilverBorRoadSig("852434311168",24,1,3.500000f,new Vector2(809.906921f,594.714539f),new Vector2(760.977783f,678.464294f),new Vector2(729.347900f,779.884216f)),
      new SilverBorRoadSig("1124304785408",8,1,3.500000f,new Vector2(758.378235f,686.965393f),new Vector2(725.139282f,676.246887f),new Vector2(700.210022f,668.208008f)),
      new SilverBorRoadSig("1240244362240",31,1,3.500000f,new Vector2(668.795837f,761.137939f),new Vector2(771.281982f,743.200562f),new Vector2(846.215393f,662.608582f)),
      new SilverBorRoadSig("1240244363264",8,1,3.500000f,new Vector2(756.095520f,788.155273f),new Vector2(790.960449f,799.268188f),new Vector2(817.109192f,807.602905f)),
      new SilverBorRoadSig("1240244364288",5,1,3.500000f,new Vector2(452.064178f,456.944916f),new Vector2(460.907318f,472.780182f),new Vector2(469.750488f,488.615448f)),
      new SilverBorRoadSig("1240244365312",5,1,3.500000f,new Vector2(436.009277f,626.663391f),new Vector2(440.985718f,610.087830f),new Vector2(445.962189f,593.512268f)),
      new SilverBorRoadSig("1371541041152",25,1,3.500000f,new Vector2(892.571594f,764.677917f),new Vector2(825.104370f,810.230042f),new Vector2(874.044312f,769.197510f)),
      new SilverBorRoadSig("1411319307264",84,0,1.800000f,new Vector2(17.032801f,0.000000f),new Vector2(207.430908f,353.177979f),new Vector2(401.945587f,691.473877f)),
      new SilverBorRoadSig("1468684208128",6,1,3.500000f,new Vector2(700.210022f,668.208008f),new Vector2(672.711182f,659.184387f),new Vector2(654.378662f,653.168640f)),
    };
    private static bool SilverBorPlanBounds(Vector3 v,float extra=0)=>
      v.x+extra>296.000000f&&v.x-extra<926.000000f&&v.z+extra>452.000000f&&v.z-extra<830.000000f;
    private static bool SilverBorSegmentBounds(Vector3 a,Vector3 b) {
      float lo=0,hi=1;
      bool Slab(float x,float d,float min,float max){if(Mathf.Abs(d)<.00001f)return x>=min&&x<=max;float t0=(min-x)/d,t1=(max-x)/d;if(t0>t1)(t0,t1)=(t1,t0);lo=Mathf.Max(lo,t0);hi=Mathf.Min(hi,t1);return lo<=hi;}
      return Slab(a.x,b.x-a.x,296.000000f,926.000000f)&&Slab(a.z,b.z-a.z,452.000000f,830.000000f);
    }
    private bool SilverBorEligible(CityOverrides edits) {
      if(Cell!=new Vector2Int(1,2)||!edits)return false;
#if UNITY_EDITOR
      if(!UnityEditor.EditorPrefs.GetBool(SilverBorYardPreference,true))return false;
#endif
      foreach(var h in edits.buildings)if(SilverBorTargetBuildings.Contains(h.id)&&
       (h.deleted||h.copy!=null||h.offset.sqrMagnitude>.0003f||Mathf.Abs(h.rotationY)>.035f||
       (h.outline!=null&&h.outline.Length>0)||(h.modelScale.x>0&&Mathf.Abs(h.modelScale.x-1)>.001f)||
       (h.modelScale.y>0&&Mathf.Abs(h.modelScale.y-1)>.001f)))return false;
      foreach(var s in SilverBorRoadSigs){
        var r=Roads.Find(x=>x.Id==s.id);
        if(r==null||r.Profile!=null||r.Points.Length!=s.n||r.Kind!=s.kind||Mathf.Abs(r.Width-s.width)>.015f)return false;
        Vector2 XZ(Vector3 v)=>new(v.x,v.z);
        if((XZ(r.Points[0])-s.a).sqrMagnitude>.012f||(XZ(r.Points[r.Points.Length/2])-s.m).sqrMagnitude>.012f||(XZ(r.Points[^1])-s.b).sqrMagnitude>.012f)return false;
      }
      foreach(var r in edits.roads)if(r.cell==Cell){
        foreach(var s in SilverBorRoadSigs)if(r.id==s.id)return false;
        if(r.points!=null){for(int j=1;j<r.points.Length;j++)if(SilverBorSegmentBounds(r.points[j-1],r.points[j]))return false;}
      }
      foreach(var s in edits.surfaces)if(s.cell==Cell){
        var size=.75f*(Mathf.Abs(s.size.x)+Mathf.Abs(s.size.y));
        if(SilverBorPlanBounds(new Vector3(s.center.x,0,s.center.y),size))return false;
      }
      return true;
    }
    private static readonly (string kind,float x,float z,float yaw,float scale)[] SilverBorPlants={
      ("Park4K_LeafyWide",619.488232f,612.701164f,0.000000f,1.520000f),
      ("Park4K_LeafyWide",614.400450f,606.929893f,71.000000f,1.680000f),
      ("Park4K_LeafyWide",605.920813f,605.571947f,142.000000f,1.240000f),
      ("Park4K_LeafyWide",597.441176f,602.516568f,213.000000f,1.560000f),
      ("Park4K_LeafyWide",590.657466f,597.763757f,284.000000f,1.450000f),
      ("Park4K_LeafyWide",581.499458f,589.955567f,355.000000f,1.650000f),
      ("Park4K_LeafyWide",580.821087f,583.505323f,66.000000f,1.180000f),
      ("Park4K_LeafyWide",575.733305f,571.962781f,137.000000f,1.460000f),
      ("Park4K_LeafyWide",579.464345f,565.173050f,208.000000f,1.170000f),
      ("Park4K_LeafyWide",582.177829f,555.327941f,279.000000f,1.380000f),
      ("Park4K_LeafyWide",592.353394f,568.567915f,350.000000f,1.590000f),
      ("Park4K_LeafyWide",586.587240f,575.357646f,61.000000f,1.240000f),
      ("Park4K_LeafyWide",593.370950f,584.184296f,132.000000f,1.650000f),
      ("Park4K_LeafyWide",603.207329f,591.652999f,203.000000f,1.350000f),
      ("Park4K_LeafyWide",608.973482f,588.597620f,274.000000f,1.650000f),
      ("Park4K_LeafyWide",618.131490f,593.689918f,345.000000f,1.250000f),
      ("Park4K_LeafyWide",624.576014f,596.745297f,56.000000f,1.580000f),
      ("Park4K_LeafyWide",635.090764f,597.424270f,127.000000f,1.620000f),
      ("Park4K_LeafyWide",640.517732f,606.250920f,198.000000f,1.270000f),
      ("Park4K_LeafyWide",639.839361f,585.881728f,269.000000f,1.470000f),
      ("Park4K_LeafyWide",628.646240f,581.468403f,340.000000f,1.150000f),
      ("Park4K_LeafyWide",623.219273f,585.202755f,51.000000f,1.470000f),
      ("Park4K_LeafyWide",611.347781f,578.073538f,122.000000f,1.620000f),
      ("Park4K_LeafyWide",603.546515f,576.036619f,193.000000f,1.220000f),
      ("Park4K_LeafyWide",598.458732f,571.962781f,264.000000f,1.480000f),
      ("Park4K_LeafyWide",591.675023f,558.722806f,335.000000f,1.400000f),
      ("Park4K_LeafyWide",584.552127f,547.859237f,46.000000f,1.110000f),
      ("Park4K_LeafyWide",595.745248f,541.748480f,117.000000f,1.540000f),
      ("Park4K_LeafyWide",600.833031f,533.261317f,188.000000f,1.220000f),
      ("Park4K_LeafyWide",604.903256f,530.205938f,259.000000f,1.480000f),
      ("Park4K_LeafyWide",616.435563f,536.995669f,330.000000f,1.460000f),
      ("Park4K_LeafyWide",616.774748f,547.519751f,41.000000f,1.200000f),
      ("Park4K_LeafyWide",611.347781f,546.501291f,112.000000f,1.500000f),
      ("Park4K_LeafyWide",598.458732f,550.235643f,183.000000f,1.240000f),
      ("Park4K_Leafy",549.436335f,571.062747f,254.000000f,1.030000f),
      ("Park4K_Leafy",553.845410f,562.241962f,325.000000f,1.370000f),
      ("Park4K_Leafy",553.506250f,555.117482f,36.000000f,1.100000f),
      ("Park4K_Leafy",557.915326f,548.332263f,107.000000f,1.300000f),
      ("Park4K_Leafy",556.897847f,539.511478f,178.000000f,1.140000f),
      ("Park4K_Leafy",560.967763f,531.708476f,249.000000f,1.210000f),
      ("Park4K_Leafy",564.698519f,524.923257f,320.000000f,1.350000f),
      ("Park4K_Leafy",563.002721f,515.084690f,31.000000f,1.150000f),
      ("Park4K_Leafy",566.394317f,508.638731f,102.000000f,1.140000f),
      ("Park4K_Leafy",571.142552f,500.157208f,173.000000f,1.270000f),
      ("Park4K_Leafy",570.464233f,493.032728f,244.000000f,1.130000f),
      ("Park4K_Leafy",574.194989f,484.211943f,315.000000f,1.190000f),
      ("Park4K_PineYoung",436.835332f,696.589299f,26.000000f,0.700000f),
      ("Park4K_PineYoung",451.080037f,700.321170f,97.000000f,0.700000f),
      ("Park4K_PineYoung",462.611465f,703.374518f,168.000000f,0.700000f),
      ("Park4K_PineYoung",474.142893f,707.106389f,239.000000f,0.700000f),
      ("Park4K_Leafy",825.632409f,656.881837f,310.000000f,0.840000f),
    };
    private void PrepareSilverBorYard(CityOverrides edits, Material[] palette,PhysicsMaterial[] physics,bool collision) {
      SilverBorYardActive=false;if(!SilverBorEligible(edits))return;
      var asset=Resources.Load<TextAsset>("Kemerovo/SilverBorYard");
      var grain=Resources.Load<Texture2D>("Kemerovo/Q7684GroundGrain");
      var pavers=Resources.Load<Texture2D>("Kemerovo/Quarter8183ComfortPavers");
      var retailSquares=Resources.Load<Texture2D>("Kemerovo/SilverBorRetailSquarePavers");
      var approvedWalk=Resources.Load<Material>("Kemerovo/ApprovedWalks/Walk");
      var approvedCourt=Resources.Load<Material>("Kemerovo/ApprovedWalks/CourtWalk");
      var approvedEntry=Resources.Load<Material>("Kemerovo/ApprovedWalks/Entry");
      if(!asset||!grain||!pavers||!retailSquares||!approvedWalk||!approvedCourt||!approvedEntry)return;
      StagePart[] parts;try{parts=ReadHeavyStage(asset,ref silverBorYardCache);}
      catch(Exception e){Debug.LogError($"Серебряный бор · дворы: {e.Message}. Исходный двор сохранён.");return;}
      var root=new GameObject("Серебряный бор · дворы"){hideFlags=HideFlags.DontSave};root.transform.SetParent(transform,false);
      var made=new List<Mesh>();var regs=new List<Collider>();
#if UNITY_EDITOR
      var segments=new List<(Vector3 a,Vector3 b,Road r)>();
      foreach(var s in SilverBorRoadSigs){
        var r=Roads.Find(x=>x.Id==s.id);
        if(r!=null)for(int j=1;j<r.Points.Length;j++)segments.Add((r.Points[j-1],r.Points[j],r));
      }
      Road Owner(Vector3 p){Road best=null;float dd=float.PositiveInfinity;foreach(var(a,b,r) in segments){var delta=b-a;float k=Mathf.Clamp01(Vector3.Dot(p-a,delta)/Mathf.Max(.000001f,delta.sqrMagnitude));float d=(a+k*delta-p).sqrMagnitude;if(d<dd){dd=d;best=r;}}return best;}
#endif
      try {
        foreach(var p in parts) {
          bool phys=p.material=="PhysicsOnly";if(phys&&!collision)continue;
          var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};made.Add(mesh);
          mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;mesh.RecalculateBounds();if(!phys)mesh.RecalculateNormals();
          var o=new GameObject(p.name){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};o.transform.SetParent(root.transform,false);
          if(!phys) {
            o.AddComponent<MeshFilter>().sharedMesh=mesh;var ren=o.AddComponent<MeshRenderer>();
            if(p.material=="Walk"||p.material=="CourtWalk"||p.material=="Entry") {
              ren.sharedMaterial=p.material=="Walk"?approvedWalk:p.material=="CourtWalk"?approvedCourt:approvedEntry;
              if(p.road)ren.shadowCastingMode=ShadowCastingMode.Off;
            }else{
              var (idx,tint)=p.material switch{
               "RubberDark"=>(3,new Color(.245f,.224f,.205f)),"RubberRed"=>(3,new Color(.45f,.23f,.22f)),
               "RubberGreen"=>(3,new Color(.16f,.37f,.29f)),"RubberPatternRed"=>(3,new Color(.36f,.25f,.23f)),
               "RubberPatternGreen"=>(3,new Color(.22f,.30f,.24f)),
               "PavedEntry"=>(2,new Color(.91f,.92f,.90f)),"RetailTile"=>(2,new Color(.85f,.85f,.85f)),"RetailAsphalt"=>(3,CityRoadKit.Tint(CityRoadKit.Style.Asphalt)),"Sand"=>(2,new Color(.72f,.62f,.44f)),
               "FineGravel"=>(2,new Color(.49f,.45f,.39f)),"GravelWear"=>(2,new Color(.49f,.45f,.39f)),
               "Curb"=>(2,new Color(.57f,.55f,.52f)),"CurbRose"=>(2,new Color(.53f,.36f,.33f)),
               "FenceGreen"=>(4,new Color(.16f,.35f,.26f)),"FenceBlue"=>(4,new Color(.13f,.31f,.43f)),
               "FenceGold"=>(4,new Color(.72f,.64f,.38f)),
               "Board"=>(4,new Color(.84f,.83f,.77f)),"PlayBlue"=>(4,new Color(.12f,.41f,.68f)),
               "PlayGreen"=>(4,new Color(.18f,.45f,.20f)),"PlayRed"=>(4,new Color(.67f,.14f,.12f)),
               "PlayGold"=>(4,new Color(.86f,.65f,.14f)),"Deck"=>(4,new Color(.48f,.34f,.23f)),
               "Paint"=>(4,new Color(.88f,.88f,.83f)),_=>StageMaterial(p.material)};
              ren.sharedMaterial=palette[idx];var props=MaterialProperties(ren.sharedMaterial);props.SetColor("_BaseColor",tint);
              if(p.material=="RetailTile"){props.SetTexture("_BaseMap",retailSquares);props.SetVector("_BaseMap_ST",new Vector4(4f/3.6f,4f/3.6f,0,0));}
              if(p.material=="PavedEntry"){props.SetTexture("_BaseMap",pavers);props.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));}
              if(p.material=="Sand"||p.material=="FineGravel"||p.material=="GravelWear"){
                props.SetTexture("_BaseMap",grain);props.SetVector("_BaseMap_ST",new Vector4(1.35f,1.35f,0,0));
              }
              CityStageMaterialCache.Apply(root,ren,props,palette);
              if(p.road||p.material=="Paint"||p.material=="GravelWear"||p.material=="RubberPatternRed"||p.material=="RubberPatternGreen")ren.shadowCastingMode=ShadowCastingMode.Off;
            }
          }
          if(collision&&p.solid){
            var c=o.AddComponent<MeshCollider>();c.sharedMesh=mesh;
            c.sharedMaterial=physics[p.material=="Sand"||p.material=="FineGravel"?1:2];regs.Add(c);
            if(p.material=="Sand"||p.material=="FineGravel")Soil.Add(c);
#if UNITY_EDITOR
            if(!Application.isPlaying&&p.road)RegisterStageFaces(c,p,Vector3.zero,Quaternion.identity,Owner);
#endif
          }
        }
        // Only actual canopy groups observed in the scoped site, exact approved models/LOD/atlas.
        // Never duplicate a subsequent user's recorded planting or manufacture an extra variant.
        var prefabs=new Dictionary<string,GameObject>();
        foreach(var t in SilverBorPlants) {
          if(!CityApprovedPool.Plant(t.kind))continue;
          var local=new Vector3(t.x,0,t.z);var world=transform.position+local;bool duplicate=false;
          if(overrides)foreach(var prop in overrides.props)
            if(Vegetation(prop.kind)&&new Vector2(prop.position.x-world.x,prop.position.z-world.z).sqrMagnitude<9){duplicate=true;break;}
          if(duplicate)continue;
          if(!prefabs.TryGetValue(t.kind,out var prefab)){prefab=Resources.Load<GameObject>("Street/"+t.kind);prefabs[t.kind]=prefab;}
          if(!prefab)throw new InvalidOperationException("Отсутствует утверждённая растительность: "+t.kind);
          var item=Instantiate(prefab,root.transform,false);item.name=t.kind;
          item.transform.SetLocalPositionAndRotation(local,Quaternion.Euler(0,t.yaw,0));item.transform.localScale=Vector3.one*t.scale;
          if(!collision)foreach(var col in item.GetComponentsInChildren<Collider>(true))col.enabled=false;
        }
        ownedMeshes.AddRange(made);SilverBorYardActive=true;
      }catch(Exception e){
#if UNITY_EDITOR
        foreach(var c in regs){roadFaces.Remove(c);stageFaces.Remove(c);}
#endif
        foreach(var c in regs)Soil.Remove(c);if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
        foreach(var m in made)if(Application.isPlaying)Destroy(m);else DestroyImmediate(m);
        Debug.LogError($"Серебряный бор · дворы: {e.Message}. Исходный двор сохранён.");
      }
    }
  }
}
