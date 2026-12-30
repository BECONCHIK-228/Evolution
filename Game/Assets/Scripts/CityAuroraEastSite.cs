// Aurora east: a local addition to two existing streamed cells; no changes to routes, road graphs, buildings or school.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
namespace Panos.City {
  public sealed partial class CityChunk {
    public bool AuroraEastSiteActive {get; private set;}
    private static readonly StageReadCacheEntry[] auroraEastCaches=new StageReadCacheEntry[2];
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    private static void ClearAuroraEastCaches(){auroraEastCaches[0]=auroraEastCaches[1]=null;}
    private static readonly HashSet<string> auroraEastFootprints=new(){"89918234624","89918252032","89918255104","89918263296","89918215168","89918236672","89918277632","89918283776","89918284800","89918300160","89918305280","89918306304","89918315520","89918316544","100378357760","101244358656","259362342912"};
    private static readonly (int cell,string kind,float x,float z,float yaw,float scale)[] auroraEastPlants={
            (0,"Park4K_Leafy",1007.1197f,157.0653f,0f,0.850f),
            (0,"Park4K_LeafyWide",1007.4598f,162.4211f,53f,1.070f),
            (0,"Park4K_Leafy",1014.3573f,175.0680f,159f,1.510f),
            (0,"Park4K_LeafyWide",1022.6065f,189.2423f,265f,1.070f),
            (1,"Park4K_Leafy",0.8452f,196.2700f,318f,1.290f),
            (1,"Park4K_Leafy",9.0626f,156.3141f,117f,1.070f),
            (1,"Park4K_LeafyWide",17.6432f,155.9484f,170f,1.290f),
            (1,"Park4K_LeafyWide",22.2764f,158.3429f,223f,1.510f),
            (1,"Park4K_Leafy",28.6070f,162.0635f,276f,0.850f),
            (1,"Park4K_LeafyWide",29.2617f,169.5503f,329f,1.070f),
            (1,"Park4K_LeafyWide",25.3966f,176.4278f,22f,1.290f),
            (0,"Park4K_LeafyWide",968.9504f,261.6593f,287f,1.510f),
            (0,"Park4K_LeafyWide",970.1121f,251.7270f,340f,0.850f),
            (0,"Park4K_Leafy",978.3102f,259.4517f,33f,1.070f),
            (0,"Park4K_LeafyWide",976.4571f,269.7864f,86f,1.290f),
            (0,"Park4K_Leafy",986.0492f,265.5924f,192f,0.850f),
            (0,"Park4K_LeafyWide",996.7863f,268.1369f,245f,1.070f),
            (0,"Park4K_LeafyWide",1001.6886f,260.6558f,298f,1.290f),
            (0,"Park4K_LeafyWide",939.4009f,326.9888f,44f,0.850f),
            (0,"Park4K_LeafyWide",949.6845f,322.3924f,97f,1.070f),
            (0,"Park4K_LeafyWide",977.0526f,307.3902f,203f,1.510f),
            (0,"Park4K_LeafyWide",931.0103f,338.8141f,256f,0.850f),
            (0,"Park4K_Leafy",941.3817f,332.7781f,309f,1.070f),
            (0,"Park4K_LeafyWide",948.2960f,328.7541f,2f,1.290f),
            (0,"Park4K_LeafyWide",930.1120f,344.4278f,55f,1.510f),
            (0,"Park4K_Leafy",930.5032f,356.2332f,108f,0.850f),
            (0,"Park4K_LeafyWide",936.5959f,367.4973f,161f,1.070f),
            (0,"Park4K_LeafyWide",944.6240f,372.5441f,214f,1.290f),
            (0,"Park4K_Leafy",948.9570f,387.1463f,267f,1.510f),
            (0,"Park4K_LeafyWide",955.6022f,392.9979f,320f,0.850f),
            (0,"Park4K_LeafyWide",959.5383f,401.3517f,13f,1.070f),
            (0,"Park4K_Leafy",967.9744f,401.5330f,66f,1.290f),
            (0,"Park4K_LeafyWide",979.2073f,397.7725f,119f,1.510f),
            (0,"Park4K_Leafy",1006.9212f,382.5691f,225f,1.070f),
            (0,"Park4K_LeafyWide",1016.7768f,374.0564f,278f,1.290f),
            (0,"Park4K_LeafyWide",986.0979f,303.0516f,331f,1.510f),
            (0,"Park4K_Leafy",1000.7001f,298.7187f,24f,0.850f),
            (0,"Park4K_LeafyWide",1007.8411f,298.2652f,77f,1.070f),
            (0,"Park4K_LeafyWide",1012.9590f,305.4685f,130f,1.290f),
            (0,"Park4K_Leafy",1016.3227f,310.4530f,183f,1.510f),
            (0,"Park4K_LeafyWide",1022.1631f,314.9218f,236f,0.850f),
            (1,"Park4K_Leafy",12.8363f,325.8202f,342f,1.290f),
            (1,"Park4K_LeafyWide",15.0128f,337.5122f,35f,1.510f),
            (1,"Park4K_LeafyWide",17.0447f,349.7511f,88f,0.850f),
            (0,"Park4K_LeafyWide",1007.8026f,393.6264f,194f,1.290f),
            (0,"Park4K_LeafyWide",1014.2410f,404.6892f,247f,1.510f),
            (0,"Park4K_Leafy",1023.8643f,398.1630f,300f,0.850f),
            (1,"Park4K_LeafyWide",7.1499f,397.1626f,353f,1.070f),
            (1,"Park4K_LeafyWide",14.2143f,387.0347f,46f,1.290f),
            (1,"Park4K_Leafy",14.4522f,379.4913f,99f,1.510f),
            (1,"Park4K_LeafyWide",12.0690f,373.0105f,152f,0.850f),
            (1,"Park4K_Leafy",20.1669f,537.2232f,258f,1.290f),
            (1,"Park4K_LeafyWide",23.7430f,531.4394f,311f,1.510f),
            (1,"Park4K_LeafyWide",33.4486f,529.0307f,4f,0.850f),
            (1,"Park4K_Leafy",39.4902f,533.8451f,57f,1.070f),
            (1,"Park4K_LeafyWide",52.6329f,520.6425f,163f,1.510f),
            (1,"Park4K_Leafy",56.1268f,510.7414f,216f,0.850f),
            (1,"Park4K_LeafyWide",53.9759f,502.2742f,269f,1.070f),
            (1,"Park4K_LeafyWide",51.3036f,496.8873f,322f,1.290f),
            (1,"Park4K_Leafy",60.7457f,498.7971f,15f,1.510f),
            (1,"Park4K_LeafyWide",64.9964f,509.2819f,68f,0.850f),
            (1,"Park4K_LeafyWide",35.7745f,478.1564f,121f,1.070f),
            (1,"Park4K_Leafy",39.6396f,471.2788f,174f,1.290f),
            (1,"Park4K_LeafyWide",46.8118f,468.4932f,227f,1.510f),
            (1,"Park4K_Leafy",82.5082f,446.3300f,333f,1.070f),
            (1,"Park4K_Leafy",113.9371f,430.3530f,132f,0.850f),
            (1,"Park4K_LeafyWide",125.7226f,421.1800f,238f,1.290f),
            (1,"Park4K_LeafyWide",144.2722f,414.0870f,37f,1.070f),
            (1,"Park4K_Leafy",153.1985f,413.5201f,90f,1.290f),
            (1,"Park4K_LeafyWide",156.4289f,407.9376f,143f,1.510f),
            (1,"Park4K_LeafyWide",166.3612f,409.0993f,196f,0.850f),
            (1,"Park4K_LeafyWide",180.6208f,430.4202f,302f,1.290f),
            (1,"Park4K_LeafyWide",185.7642f,440.8484f,355f,1.510f),
            (1,"Park4K_LeafyWide",209.8770f,484.6663f,154f,1.290f),
            (1,"Park4K_LeafyWide",128.5488f,502.3782f,59f,1.510f),
            (1,"Park4K_Leafy",143.3833f,496.0587f,165f,1.070f),
            (1,"Park4K_LeafyWide",149.2860f,495.8631f,218f,1.290f),
            (1,"Park4K_LeafyWide",142.1338f,507.4306f,271f,1.510f),
            (1,"Park4K_Leafy",140.3996f,513.9935f,324f,0.850f),
            (1,"Park4K_LeafyWide",155.1887f,495.6675f,17f,1.070f),
            (1,"Park4K_LeafyWide",166.1669f,516.1214f,70f,1.290f),
            (1,"Park4K_Leafy",162.0383f,527.3176f,123f,1.510f),
            (1,"Park4K_LeafyWide",96.2958f,564.6529f,229f,1.070f),
            (1,"Park4K_Leafy",99.7841f,560.3087f,282f,1.290f),
            (1,"Park4K_LeafyWide",88.7268f,561.1902f,335f,1.510f),
            (1,"Park4K_LeafyWide",194.0147f,567.9474f,28f,0.850f),
            (1,"Park4K_Leafy",207.2652f,562.0871f,81f,1.070f),
            (1,"Park4K_LeafyWide",214.5508f,561.0867f,134f,1.290f),
            (1,"Park4K_LeafyWide",221.0004f,561.0356f,187f,1.510f),
            (1,"Park4K_Leafy",232.5479f,559.4061f,240f,0.850f),
            (1,"Park4K_LeafyWide",231.7942f,564.4728f,293f,1.070f),
            (1,"Park4K_LeafyWide",161.9000f,578.7699f,346f,1.290f),
            (1,"Park4K_Leafy",171.3053f,588.5688f,39f,1.510f),
            (0,"Park4K_Shrub",958.4662f,322.3724f,92f,0.830f),
            (0,"Park4K_Shrub",963.5641f,320.7940f,145f,0.920f),
            (0,"Park4K_Shrub",968.8632f,319.5612f,198f,1.010f),
            (0,"Park4K_Shrub",973.0685f,318.0395f,251f,1.100f),
            (0,"Park4K_Shrub",977.6195f,316.3165f,304f,0.830f),
            (0,"Park4K_Shrub",1005.7725f,293.9154f,50f,1.010f),
            (0,"Park4K_Shrub",1013.3981f,298.2708f,103f,1.100f),
            (0,"Park4K_Shrub",1016.3906f,300.2317f,156f,0.830f),
            (1,"Park4K_Shrub",8.5289f,314.4427f,315f,1.100f),
            (1,"Park4K_Shrub",13.1765f,331.1760f,8f,0.830f),
            (1,"Park4K_Shrub",15.9254f,346.2373f,114f,1.010f),
            (1,"Park4K_Shrub",3.4920f,198.4321f,167f,1.100f),
            (0,"Park4K_Shrub",1020.0420f,191.1976f,220f,0.830f),
            (0,"Park4K_Shrub",1017.3130f,184.9181f,273f,0.920f),
            (0,"Park4K_Shrub",1012.9178f,174.9802f,326f,1.010f),
            (0,"Park4K_Shrub",1008.0011f,168.1226f,19f,1.100f),
            (0,"Park4K_Shrub",1006.4538f,160.6925f,72f,0.830f),
            (1,"Park4K_Shrub",54.5907f,492.1974f,284f,0.830f),
            (1,"Park4K_Shrub",57.2063f,496.6917f,337f,0.920f),
            (1,"Park4K_Shrub",57.5720f,505.2722f,30f,1.010f),
            (1,"Park4K_Shrub",59.9241f,514.0852f,83f,1.100f),
            (1,"Park4K_Shrub",124.0657f,493.8798f,136f,0.830f),
            (1,"Park4K_Shrub",125.1682f,514.0646f,242f,1.010f),
            (1,"Park4K_Shrub",125.8229f,521.5513f,295f,1.100f),
            (1,"Park4K_Shrub",130.3315f,533.2745f,348f,0.830f),
            (1,"Park4K_Shrub",132.7659f,546.2048f,94f,1.010f),
            (1,"Park4K_Shrub",163.2455f,529.3918f,147f,1.100f),
            (1,"Park4K_Shrub",167.2551f,521.9674f,200f,0.830f),
            (1,"Park4K_Shrub",163.9593f,506.7615f,253f,0.920f),
            (1,"Park4K_Shrub",157.0873f,497.3394f,306f,1.010f),
    };
    public const string AuroraEastSitePreference="Panos.AuroraEastSite.Show";
    private void BuildAuroraEastSite(Material[] palette,PhysicsMaterial[] physics,bool collision) {
      AuroraEastSiteActive=false;if(Cell.y!=2||Cell.x<0||Cell.x>1)return;
#if UNITY_EDITOR
      if(!UnityEditor.EditorPrefs.GetBool(AuroraEastSitePreference,true))return;
#endif
      // An intentional future replacement of a building footprint takes precedence over this site plan.
      if(overrides)foreach(var h in overrides.buildings)if(auroraEastFootprints.Contains(h.id)&&
       (h.deleted||h.copy!=null||h.offset.sqrMagnitude>.001f||Mathf.Abs(h.rotationY)>.05f||
        (h.outline!=null&&h.outline.Length>0)||(h.modelScale.x>0&&Mathf.Abs(h.modelScale.x-1)>.003f)||
        (h.modelScale.y>0&&Mathf.Abs(h.modelScale.y-1)>.003f)))return;
      var asset=Resources.Load<TextAsset>("Kemerovo/AuroraEastSite_"+Cell.x+"_2");
      var walk=Resources.Load<Material>("Kemerovo/ApprovedWalks/Walk");
      var court=Resources.Load<Material>("Kemerovo/ApprovedWalks/CourtWalk");
      var entry=Resources.Load<Material>("Kemerovo/ApprovedWalks/Entry");
      var grain=Resources.Load<Texture2D>("Kemerovo/Q7684GroundGrain");
      if(!asset||!walk||!court||!entry||!grain)return;
      GameObject root=null;var created=new List<Mesh>();
      try {
        StagePart[] parts=ReadHeavyStage(asset,ref auroraEastCaches[Cell.x]);
        root=new GameObject("Аврора Восток · дворы и больничный сад"){hideFlags=HideFlags.DontSave};
        root.transform.SetParent(transform,false);
        foreach(var p in parts){
          bool phy=p.material=="PhysicsOnly";if(phy&&!collision)continue;
          var o=new GameObject(p.name){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};o.transform.SetParent(root.transform,false);
          var m=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};created.Add(m);
          m.vertices=p.vertices;if(!phy)m.uv=p.uv;m.triangles=p.triangles;m.RecalculateBounds();
          if(!phy){
            m.RecalculateNormals();
            AttachStageMesh(o,m,p); // Registered with the ground-reset brush.
            var ren=o.AddComponent<MeshRenderer>();
            if(p.material is "Walk" or "CourtWalk" or "PavedEntry")ren.sharedMaterial=p.material=="Walk"?walk:p.material=="CourtWalk"?court:entry;
            else{
              var (idx,tint)=p.material switch{
                "Sand"=>(2,new Color(.76f,.68f,.47f)),
                "FineGravel"=>(2,new Color(.59f,.55f,.46f)),
                "RubberDark"=>(3,new Color(.42f,.29f,.26f)),
                "Deck"=>(2,new Color(.55f,.50f,.42f)),
                "GardenTimber"=>(4,new Color(.80f,.66f,.45f)),
                "BenchMetal"=>(4,new Color(.23f,.27f,.26f)),
                "BenchWood"=>(4,new Color(.71f,.49f,.23f)),
                "MetalGarden"=>(4,new Color(.22f,.28f,.26f)),
                "MetalOlive"=>(4,new Color(.21f,.31f,.24f)),
                "CherryRoof"=>(4,new Color(.51f,.20f,.17f)),
                _=>StageMaterial(p.material)};
              ren.sharedMaterial=palette[idx];var props=MaterialProperties(ren.sharedMaterial);props.SetColor("_BaseColor",tint);
              if(p.material is "Sand" or "RubberDark" or "FineGravel"){props.SetTexture("_BaseMap",grain);props.SetVector("_BaseMap_ST",new Vector4(2.4f,2.4f,0,0));}
              CityStageMaterialCache.Apply(root,ren,props,palette);
            }
            if(p.material is "Road" or "Walk" or "CourtWalk" or "PavedEntry" or "Paint" or "Sand" or "FineGravel" or "RubberDark")ren.shadowCastingMode=ShadowCastingMode.Off;
          }
          if(collision&&p.solid){var c=o.AddComponent<MeshCollider>();c.sharedMesh=m;c.sharedMaterial=physics[p.material=="Sand"||p.material=="FineGravel"?1:2];}
        }
        var prefabs=new Dictionary<string,GameObject>();var manual=new List<Vector2>();if(overrides)foreach(var p in overrides.props)if(Vegetation(p.kind))manual.Add(new Vector2(p.position.x,p.position.z));
        foreach(var p in auroraEastPlants)if(p.cell==Cell.x){
          var lp=new Vector3(p.x,0,p.z);var world=transform.TransformPoint(lp);bool duplicate=false;
          foreach(var mp in manual)if((mp-new Vector2(world.x,world.z)).sqrMagnitude<5.76f){duplicate=true;break;}
          if(duplicate)continue;
          if(!prefabs.TryGetValue(p.kind,out var prefab)){
            if(!CityApprovedPool.Plant(p.kind))throw new InvalidOperationException(p.kind);
            prefab=Resources.Load<GameObject>("Street/"+p.kind); if(!prefab)throw new InvalidOperationException(p.kind);prefabs.Add(p.kind,prefab);
          }
          var obj=Instantiate(prefab,root.transform,false);obj.name=p.kind;
          obj.transform.SetLocalPositionAndRotation(lp,Quaternion.Euler(0,p.yaw,0));obj.transform.localScale=Vector3.one*p.scale;
          if(!collision)foreach(var col in obj.GetComponentsInChildren<Collider>(true))col.enabled=false;
        }
        ownedMeshes.AddRange(created);AuroraEastSiteActive=true;
      }catch(Exception e){
        if(root){if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);}
        foreach(var m in created){if(Application.isPlaying)Destroy(m);else DestroyImmediate(m);}
        Debug.LogError("Аврора Восток · не удалось загрузить дворы; исходная карта сохранена: "+e.Message);
      }
    }
  }
}
