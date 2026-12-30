using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
namespace Panos.City {
  public sealed partial class CityChunk {
    public const string Quarter7684Preference = "Panos.Quarter7684.YardEnabled";
    public bool Quarter7684YardActive {get; private set;}
    private static StageReadCacheEntry q7684Cache;
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    private static void ResetQ7684Cache() => q7684Cache=null;
    private static readonly HashSet<string> Q7684Guard = new() {"157901881344","157901882368","157901883392","157901884416","247203783680","247203784704","326907282432","326907284480","326907289600","326935321600","401970771968","470549499904","510041526272","558412135424","1034771645440","1240244364288"};
    private static readonly HashSet<string> Q7684Bldg = new() {"505042350080","155832279040","157899694080","157900721152","157423711232","247203751936","157900722176","247203753984"};
    private static Vector2 Q7684Plan(Vector3 p)=>new(1.39476683f*p.x+2.55220939f*p.z-1223.92290f,2.540525f*p.x-1.35158391f*p.z-66.768495f);
    private static bool Q7684Cross(Vector3 a,Vector3 b) {
      Vector2 p=Q7684Plan(a),q=Q7684Plan(b); float lo=0,hi=1;
      bool Slab(float x,float d,float min,float max){if(Mathf.Abs(d)<.00001f)return x>=min&&x<=max;float t0=(min-x)/d,t1=(max-x)/d;if(t0>t1)(t0,t1)=(t1,t0);lo=Mathf.Max(lo,t0);hi=Mathf.Min(hi,t1);return lo<=hi;}
      return Slab(p.x,q.x-p.x,1,681)&&Slab(p.y,q.y-p.y,39,836);
    }
    private bool Q7684Eligible(CityOverrides edits) {
      if(Cell!=new Vector2Int(1,2)||!edits)return false;
#if UNITY_EDITOR
      if(!UnityEditor.EditorPrefs.GetBool(Quarter7684Preference,true))return false;
#endif
      foreach(var h in edits.buildings)if(Q7684Bldg.Contains(h.id)&&(h.deleted||h.copy!=null||h.offset.sqrMagnitude>.0003f||Mathf.Abs(h.rotationY)>.035f||(h.outline!=null&&h.outline.Length>0)||(h.modelScale.x>0&&Mathf.Abs(h.modelScale.x-1)>.001f)||(h.modelScale.y>0&&Mathf.Abs(h.modelScale.y-1)>.001f)))return false;
      foreach(var r in edits.roads)if(r.cell==Cell){
        if(Q7684Guard.Contains(r.id))return false;
        if(r.points!=null){for(int j=1;j<r.points.Length;j++)if(Q7684Cross(r.points[j-1],r.points[j]))return false;}
      }
      foreach(var s in edits.surfaces)if(s.cell==Cell){
        var k=Q7684Plan(new Vector3(s.center.x,0,s.center.y));var ex=1.5f*(Mathf.Abs(s.size.x)+Mathf.Abs(s.size.y));
        if(k.x+ex>1&&k.x-ex<681&&k.y+ex>39&&k.y-ex<836)return false;
      }
      return true;
    }
    private void PrepareQuarter7684Yard(CityOverrides edits, Material[] palette, PhysicsMaterial[] physics, bool collision) {
      Quarter7684YardActive=false;if(!Q7684Eligible(edits))return;
      var asset=Resources.Load<TextAsset>("Kemerovo/Shakhterov7684Yard");
      var wire=Resources.Load<Material>("Kemerovo/Q7684Wire");var rose=Resources.Load<Texture2D>("Kemerovo/Quarter8183RosePavers");
      var grain=Resources.Load<Texture2D>("Kemerovo/Q7684GroundGrain");
      if(!asset||!wire||!rose||!grain)return;
      // Local yard paths only. Other quarters, vehicle asphalt and the hardscape
      // geometry keep their original definitions. Shared variants keep the park's
      // existing mineral texture and its four metre UV repeat.
      var approvedWalk=Resources.Load<Material>("Kemerovo/ApprovedWalks/Walk");
      var approvedCourt=Resources.Load<Material>("Kemerovo/ApprovedWalks/CourtWalk");
      var approvedEntry=Resources.Load<Material>("Kemerovo/ApprovedWalks/Entry");
      StagePart[] parts;try{parts=ReadHeavyStage(asset,ref q7684Cache);}catch(Exception e){Debug.LogError($"Шахтёров 76–84А: {e.Message}. Исходный двор сохранён.");return;}
      var root=new GameObject("Шахтёров 76–84А · дворы"){hideFlags=HideFlags.DontSave};root.transform.SetParent(transform,false);
      var made=new List<Mesh>();var regs=new List<Collider>();
#if UNITY_EDITOR
      var segments=new List<(Vector3 a, Vector3 b,Road r)>();
      foreach(var r in Roads)if(Q7684Guard.Contains(r.Id))for(int j=1;j<r.Points.Length;j++)segments.Add((r.Points[j-1],r.Points[j],r));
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
            if(p.material=="MeshWire"){ren.sharedMaterial=wire;ren.shadowCastingMode=ShadowCastingMode.Off;}
            else if((p.material=="Walk" && approvedWalk)||(p.material=="CourtWalk" && approvedCourt)||(p.material=="Entry" && approvedEntry))
            {
              ren.sharedMaterial=p.material=="Walk"?approvedWalk:p.material=="CourtWalk"?approvedCourt:approvedEntry;
              if(p.road)ren.shadowCastingMode=ShadowCastingMode.Off;
            }
            else {
              var (idx,tint)=p.material switch{
                "Rubber"=>(3,new Color(.42f,.17f,.19f)),"CourtEdge"=>(3,new Color(.35f,.48f,.51f)),
                "CourtWalk"=>(3,new Color(.63f,.59f,.54f)),"RosePavers"=>(2,Color.white),"Entry"=>(3,new Color(.59f,.56f,.53f)),
                "Sand"=>(2,new Color(.73f,.62f,.44f)),"FineGravel"=>(2,new Color(.58f,.54f,.46f)),
                "Curb"=>(2,new Color(.59f,.55f,.49f)),"CourtPost"=>(4,new Color(.27f,.32f,.31f)),
                "Board"=>(4,new Color(.83f,.82f,.75f)),"Ring"=>(4,new Color(.69f,.25f,.13f)),
                "PlayBlue"=>(4,new Color(.14f,.38f,.62f)),"PlayGreen"=>(4,new Color(.12f,.33f,.21f)),
                "PlayRed"=>(4,new Color(.60f,.18f,.15f)),"PlayGold"=>(4,new Color(.82f,.62f,.17f)),
                "PlayDeck"=>(4,new Color(.47f,.37f,.25f)),"Frame"=>(4,new Color(.28f,.29f,.26f)),
                "Paint"=>(4,new Color(.83f,.78f,.69f)),_=>StageMaterial(p.material)};
              ren.sharedMaterial=palette[idx];var props=MaterialProperties(ren.sharedMaterial);props.SetColor("_BaseColor",tint);
              if(p.material=="RosePavers"){props.SetTexture("_BaseMap",rose);props.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));}
              if(p.material=="Sand"||p.material=="FineGravel"){
                props.SetTexture("_BaseMap",grain);float tile=p.material=="Sand"?1.7f:1.04f;props.SetVector("_BaseMap_ST",new Vector4(tile,tile,0,0));
              }
              CityStageMaterialCache.Apply(root,ren,props,palette);if(p.material=="Paint"||p.road)ren.shadowCastingMode=ShadowCastingMode.Off;
            }
          }
          if(collision&&p.solid){
            var c=o.AddComponent<MeshCollider>();c.sharedMesh=mesh;c.sharedMaterial=physics[p.material=="Sand"||p.material=="FineGravel"?1:2];regs.Add(c);if(p.material=="Sand"||p.material=="FineGravel")Soil.Add(c);
#if UNITY_EDITOR
            if(!Application.isPlaying&&p.road)RegisterStageFaces(c,p,Vector3.zero,Quaternion.identity,Owner);
#endif
          }
        }
        ownedMeshes.AddRange(made);Quarter7684YardActive=true;
      }catch(Exception e) {
#if UNITY_EDITOR
        foreach(var c in regs){roadFaces.Remove(c);stageFaces.Remove(c);}
#endif
        foreach(var c in regs)Soil.Remove(c);if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
        foreach(var m in made)if(Application.isPlaying)Destroy(m);else DestroyImmediate(m);
        Debug.LogError($"Шахтёров 76–84А: {e.Message}. Исходный двор сохранён.");
      }
    }
  }
}
