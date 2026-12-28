using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Independent site extension. Build before suppression; old Quarter8183
    // owns the t>=-36 tail of 194199479296 and all of its prior geometry.
    public sealed partial class CityChunk
    {
        public const string ExpansionYardPreference="Panos.ShakhterovExpansionYard.Enabled";
        private const string ExpansionYardRoot="Шахтёров 85–81 · дополнение квартала";
        private static readonly HashSet<string> ExpansionYardRoadIds=new(){"194199479296","194385466368","194385481728","826662403072","826662404096"};
        private static readonly string[] ExpansionYardHouseIds={"89918273536","89918268416","107817450496","89918289920","100378384384","89918222336","89918212096","606531414016","89918246912","100378354688","100378312704","100378323968","100378306560"};
        private const string ExpansionDeletedPlaceholder="606531412992";
        private bool expansionYardActive;
        public bool ShakhterovExpansionYardActive=>expansionYardActive;
        private static Quaternion ExpansionYardRotation=>Quaternion.LookRotation(StageForward,Vector3.up);
        private static readonly Dictionary<string,(float x0,float t0,float x1,float t1)> ExpansionYardAxes=new()
        {
            {"194199479296",(-259.10f,-71.01f,-78.35f,-31.45f)},
            {"194385466368",(-193.20f,25.06f,-259.46f,25.81f)},
            {"194385481728",(-218.19f,-71.50f,-218.86f,25.18f)},
            {"826662403072",(-263.32f,-266.21f,-193.32f,-262.20f)},
            {"826662404096",(-248.94f,-197.02f,-261.26f,-196.18f)},
        };
        private static bool ExpansionMatchesRoad(Road r)
        {
            if(r==null||r.Points==null||r.Points.Length<2||r.Profile!=null||r.Kind!=1||!Nearly(r.Width,3.5f,.04f))return false;
            if(!ExpansionYardAxes.TryGetValue(r.Id,out var e))return false;
            bool M(Vector3 p,float x,float t)=>Mathf.Abs(StageX(p)-x)<.17f&&Mathf.Abs(StageT(p)-t)<.17f;
            return (M(r.Points[0],e.x0,e.t0)&&M(r.Points[^1],e.x1,e.t1))||(M(r.Points[^1],e.x0,e.t0)&&M(r.Points[0],e.x1,e.t1));
        }
        private bool ExpansionYardEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(ExpansionYardPreference,true))return false;
#endif
            if(Cell!=new Vector2Int(0,1)||!edits||!Shakhterov8183YardActive)return false;
            if(ExpansionYardHouseIds.Any(id=>!Quarter8183HouseMatches(edits.buildings.Find(h=>h.id==id),id)))return false;
            var placeholder=edits.buildings.Find(h=>h.id==ExpansionDeletedPlaceholder);
            if(placeholder==null||!placeholder.deleted||placeholder.model)return false;
            if(edits.roads.Any(r=>r.cell==Cell&&ExpansionYardRoadIds.Contains(r.id)))return false;
            if(ExpansionYardRoadIds.Any(id=>!Roads.Exists(r=>r.Id==id&&ExpansionMatchesRoad(r))))return false;
            // New user-authored custom roads in the exact site must be preserved;
            // disable just this extension, never silently remove the user's work.
            if(Roads.Any(r=>r.Id.StartsWith("manual-")&&r.Points.Any(p=>{
                var x=StageX(p);var t=StageT(p);
                return (x>-264.5f&&x<-24.0f&&t>-267.5f&&t<-34f)||(x>-264.5f&&x<-138f&&t>=-34f&&t<272f);
            })))return false;
            return true;
        }
        private static (int material,Color color) ExpansionYardMaterial(string name)=>name switch
        {
            "Road"=>(3,CityRoadKit.Tint(CityRoadKit.Style.Asphalt)),
            "Walk"=>(3,new Color(.47f,.46f,.43f)),
            "Pavers"=>(2,Color.white),
            "RetailPavers"=>(2,new Color(.85f,.68f,.62f)),
            "Gravel"=>(2,new Color(.48f,.42f,.34f)),
            "Trail"=>(8,new Color(.49f,.46f,.40f)),
            "LotDirt"=>(8,new Color(.44f,.43f,.40f)),
            "Dirt"=>(2,new Color(.37f,.29f,.19f)),
            "Sand"=>(2,new Color(.67f,.59f,.43f)),
            "GrassWorn"=>(0,CityRoadKit.Tint(CityRoadKit.Style.Grass)*new Color(1.015f,1.005f,.995f,1)),
            "Rubber"=>(3,new Color(.45f,.13f,.106f)),
            "FenceGreen"=>(4,new Color(.14f,.38f,.28f)),
            "Green"=>(4,new Color(.19f,.39f,.17f)),
            "MutedRed"=>(4,new Color(.58f,.10f,.075f)),
            "BlueSteel"=>(4,new Color(.065f,.43f,.64f)),
            "PaleOchre"=>(4,new Color(.68f,.57f,.36f)),
            "Pink"=>(4,new Color(.67f,.28f,.32f)),
            "HeatInsulation"=>(2,new Color(.43f,.44f,.42f)),
            "Wood"=>(4,new Color(.38f,.225f,.11f)),
            "Black"=>(4,new Color(.08f,.09f,.09f)),
            _=>StageMaterial(name)
        };
        private void PrepareExpansionYardStage(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!ExpansionYardEligible(edits))return;
            var asset=Resources.Load<TextAsset>("Kemerovo/ShakhterovExpansionYard");var pavers=Resources.Load<Texture2D>("Kemerovo/QuarterExpansionPavers");
            if(!asset||!pavers)return;
            StagePart[] parts;
            try{parts=ReadStage(asset);}catch(Exception e){Debug.LogError($"Шахтёров: {e.Message}. Исходная карта сохранена.");return;}
            var root=new GameObject(ExpansionYardRoot){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);root.transform.SetLocalPositionAndRotation(StageStart,ExpansionYardRotation);
            var created=new List<Mesh>();var registered=new List<Collider>();
#if UNITY_EDITOR
            var segments=new List<(Vector3 a,Vector3 b,Road owner)>();
            foreach(var r in Roads.Where(r=>ExpansionYardRoadIds.Contains(r.Id)))for(int i=1;i<r.Points.Length;i++)segments.Add((r.Points[i-1],r.Points[i],r));
            Road Owner(Vector3 local)
            {
                Road best=null;float d=float.PositiveInfinity;
                foreach(var (a,b,owner) in segments){var delta=b-a;float k=Mathf.Clamp01(Vector3.Dot(local-a,delta)/Mathf.Max(.000001f,delta.sqrMagnitude));float dd=(local-(a+delta*k)).sqrMagnitude;if(dd<d){best=owner;d=dd;}}
                return best;
            }
#endif
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Площадка не содержит новых зданий.");
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};created.Add(mesh);
                    mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();
                    bool soil=p.material=="Grass"||p.material=="GrassWorn",road=p.road&&p.material=="Road";
                    var obj=new GameObject(soil?"Ручное покрытие":road?"Дорожное полотно":p.name){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};obj.transform.SetParent(root.transform,false);
                    obj.AddComponent<MeshFilter>().sharedMesh=mesh;var renderer=obj.AddComponent<MeshRenderer>();var(index,color)=ExpansionYardMaterial(p.material);renderer.sharedMaterial=palette[index];
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);
                    if(p.material=="Pavers"||p.material=="RetailPavers"){block.SetTexture("_BaseMap",pavers);block.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));}
                    renderer.SetPropertyBlock(block);if(p.material=="Paint")renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var c=obj.AddComponent<MeshCollider>();c.sharedMesh=mesh;c.sharedMaterial=physics[soil?0:p.material=="Trail"?1:(p.material=="Gravel"||p.material=="LotDirt")?3:2];registered.Add(c);if(soil)Soil.Add(c);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)
                        {
                            var faces=new List<(int first,int end,Road road,Vector3[] corners)>(p.triangles.Length/3);
                            for(int i=0;i<p.triangles.Length;i+=3){var a=StageStart+ExpansionYardRotation*p.vertices[p.triangles[i]];var b=StageStart+ExpansionYardRotation*p.vertices[p.triangles[i+1]];var k=StageStart+ExpansionYardRotation*p.vertices[p.triangles[i+2]];var owner=Owner((a+b+k)/3);if(owner!=null)faces.Add((i/3,i/3+1,owner,new[]{a,b,k}));}
                            if(faces.Count>0)roadFaces[c]=faces;
                        }
#endif
                    }
                }
                ownedMeshes.AddRange(created);expansionYardActive=true;
            }
            catch(Exception e)
            {
                foreach(var c in registered){Soil.Remove(c);
#if UNITY_EDITOR
                    roadFaces.Remove(c);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var mesh in created)if(Application.isPlaying)Destroy(mesh);else DestroyImmediate(mesh);
                Debug.LogError($"Шахтёров: {e.Message}. Исходная карта сохранена.");
            }
        }
        // Both stages active: this prefix plus existing Quarter8183 tail replace
        // the full shared source axis as a union. Toggle off => old renderer draws
        // generic prefix exactly as before. No recursion, no data-file mutation.
        private bool TryRenderExpansionYardStageRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
            =>expansionYardActive&&ExpansionYardRoadIds.Contains(road.Id)&&road.Profile==null;
    }
}
