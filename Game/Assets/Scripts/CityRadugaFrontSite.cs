using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Detailed, reversible Raduga forecourt. Underlying OSM/manual roads and the
    // original mall FBX remain untouched. Existing road, rail and building permit fallback.
    public sealed partial class CityChunk
    {
        public const string RadugaFrontPreference="Panos.RadugaFrontSite.Enabled";
        private const string FrontAsset="Kemerovo/RadugaFrontSite";
        private const string FrontRootName="Радуга · передняя парковка (FrontSite)";
        private static readonly Vector3 FrontOrigin=new(765.5341f,0,444.4088f);
        private static readonly Quaternion FrontRotation=Quaternion.Euler(0,117.96887f,0);
        private bool radugaFrontActive,radugaFrontBypass;
        public bool RadugaFrontSiteActive=>radugaFrontActive;
        private static readonly HashSet<string> FrontRoadIds=new(){
            "350955216896","351261414400","191038895104","194385453056",
            "1411319311360","558412735488","558412736512","1602923639808"};
        private static Vector3 FrontLocal(Vector3 point)=>Quaternion.Inverse(FrontRotation)*(point-FrontOrigin);

        private bool FrontEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(RadugaFrontPreference,true))return false;
#endif
            if(Cell!=new Vector2Int(0,1)||!edits||!stageActive||!RadugaEnabled(edits))return false;
            var p=edits.raduga;
            if(!p.sidewalks||!p.markings||!Nearly(p.start,0)||!Nearly(p.crossing,56)||
                !Nearly(p.grassWidth,2.2f)||!Nearly(p.sidewalkWidth,3.2f)||
                !p.extensionEnabled||!Nearly(p.wideningStart,230))return false;
            var house=edits.buildings.Find(h=>h.id=="350955214848");
            if(house==null||house.deleted||!house.model||house.model.name!="TRC_Raduga"||house.blenderModel||
                house.copy!=null||house.modelHeight>.001f||!Nearly(house.rotationY,117.96887f,.035f)||
                Vector3.Distance(house.offset,new Vector3(-34.74788f,0,30.40486f))>.035f||
                !Nearly(house.modelScale.x,1)||!Nearly(house.modelScale.y,1))return false;
            // Edits to any of these source service roads intentionally disable the skin.
            if(edits.roads.Exists(r=>r.cell==Cell&&FrontRoadIds.Contains(r.id)))return false;
            foreach(var r in Roads.Where(r=>FrontRoadIds.Contains(r.Id)))
                if(r.Profile!=null||r.Points.Length<2||!Nearly(r.Width,r.Kind==0?1.8f:3.5f,.04f))return false;
            if(FrontRoadIds.Any(id=>!Roads.Exists(r=>r.Id==id)))return false;
            // The authored north driveway uses original avenue edge at these fixed stations.
            var north=Roads.Find(r=>r.Id==RadugaNorth);
            if(north==null||!Nearly(north.Width,9))return false;
            bool Socket(float station,Vector2 expected)
            {
                var v=FrontLocal(At(north,station,4.5f,0));
                return Vector2.Distance(new Vector2(v.x,v.z),expected)<.055f;
            }
            return Socket(165,new(-56.958f,-41.217f))&&Socket(179,new(-70.965f,-41.106f))&&
                Socket(193,new(-84.972f,-41.012f));
        }
        private static (int material,Color color) FrontMaterial(string name)=>name switch
        {
            "PaintFaded"=>(4,new Color(.67f,.66f,.59f)),
            "Roof"=>(4,new Color(.40f,.43f,.43f)),
            "Glass"=>(4,new Color(.26f,.39f,.45f,.34f)),
            "Pavers"=>(2,Color.white),
            "LegacyWalk"=>(2,Color.white),
            "Road"=>(3,CityRoadKit.Tint(CityRoadKit.Style.Asphalt)),
            _=>JunctionMaterial(name)
        };
        private void PrepareRadugaFrontSite(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!FrontEligible(edits))return;
            var asset=Resources.Load<TextAsset>(FrontAsset);
            var pavers=Resources.Load<Texture2D>("Kemerovo/RadugaFrontPavers");
            if(!asset||!pavers)return; // no partial replacement of site
            StagePart[] parts;
            try{parts=ReadStage(asset);}catch(Exception e){Debug.LogError($"Радуга, передняя площадка: {e.Message}. Исходная карта сохранена.");return;}
            var root=new GameObject(FrontRootName){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);root.transform.SetLocalPositionAndRotation(FrontOrigin,FrontRotation);
            var created=new List<Mesh>();var registered=new List<Collider>();
#if UNITY_EDITOR
            var segments=new List<(Vector3 a,Vector3 b,Road owner)>();
            foreach(var rr in Roads.Where(r=>FrontRoadIds.Contains(r.Id)&&r.Kind!=0))
                for(int i=1;i<rr.Points.Length;i++)segments.Add((rr.Points[i-1],rr.Points[i],rr));
            Road Owner(Vector3 local)
            {
                Road best=null;float d=float.PositiveInfinity;
                foreach(var (a,b,owner) in segments)
                {
                    var delta=b-a;float k=Mathf.Clamp01(Vector3.Dot(local-a,delta)/Mathf.Max(.000001f,delta.sqrMagnitude));
                    float dd=(local-(a+delta*k)).sqrMagnitude;if(dd<d){best=owner;d=dd;}
                }
                return best;
            }
#endif
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Площадка не содержит новых зданий.");
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                    created.Add(mesh);mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();
                    bool soil=p.material=="Grass";bool road=p.material=="Road"&&p.road;
                    string label=soil?"Ручное покрытие":road?"Дорожное полотно":p.name;
                    var obj=new GameObject(label){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};obj.transform.SetParent(root.transform,false);
                    obj.AddComponent<MeshFilter>().sharedMesh=mesh;var renderer=obj.AddComponent<MeshRenderer>();
                    var(index,color)=FrontMaterial(p.material);renderer.sharedMaterial=palette[index];
                    if(p.material=="Glass")renderer.sharedMaterial=MinersTransparentGlass(palette[index]);
                    var block=MaterialProperties(renderer.sharedMaterial);if(p.material!="LegacyWalk")block.SetColor("_BaseColor",color);
                    if(p.material=="Pavers") {block.SetTexture("_BaseMap",pavers);block.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));}
                    renderer.SetPropertyBlock(block);
                    if(p.material=="Paint"||p.material=="PaintFaded"||p.material=="Yellow"||p.name.Contains("stormwater")||p.material=="Glass")renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var collider=obj.AddComponent<MeshCollider>();collider.sharedMesh=mesh;collider.sharedMaterial=physics[soil?0:2];registered.Add(collider);if(soil)Soil.Add(collider);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)
                        {
                            var faces=new List<(int first,int end,Road road,Vector3[] corners)>(p.triangles.Length/3);
                            for(int i=0;i<p.triangles.Length;i+=3)
                            {
                                var a=FrontOrigin+FrontRotation*p.vertices[p.triangles[i]];var b=FrontOrigin+FrontRotation*p.vertices[p.triangles[i+1]];var c=FrontOrigin+FrontRotation*p.vertices[p.triangles[i+2]];
                                var owner=Owner((a+b+c)/3);if(owner!=null)faces.Add((i/3,i/3+1,owner,new[]{a,b,c}));
                            }
                            if(faces.Count>0)roadFaces[collider]=faces;
                        }
#endif
                    }
                }
                ownedMeshes.AddRange(created);radugaFrontActive=true;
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
                Debug.LogError($"Радуга, передняя площадка: {e.Message}. Исходная карта сохранена.");
            }
        }
        // Clip narrowly selected OSM pieces using mall-local coordinates. Both front and
        // rear site have their own bypass and can be toggled or loaded independently.
        private bool TryRenderRadugaFrontSiteRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!radugaFrontActive||radugaFrontBypass||road.Profile!=null||!FrontRoadIds.Contains(road.Id))return false;
            float minX=-10000,maxX=10000,minZ=-10000,maxZ=10000;
            switch(road.Id)
            {
                case "350955216896":case "1602923639808":return true;
                case "351261414400":case "191038895104":maxZ=28;break;
                case "194385453056":maxZ=-22;break;
                case "1411319311360":maxX=108.4f;break;
                case "558412735488":minX=-82;break;
                case "558412736512":minX=-69.4f;break;
            }
            bool Clip(Vector3 aa,Vector3 bb,out float low,out float high)
            {
                var a=FrontLocal(aa);var b=FrontLocal(bb);float lo=0,hi=1;
                bool Slab(float a,float b,float min,float max)
                {
                    float t=b-a;if(Mathf.Abs(t)<.00001f)return a>=min&&a<=max;
                    float p=(min-a)/t,q=(max-a)/t;if(p>q)(p,q)=(q,p);lo=Mathf.Max(lo,p);hi=Mathf.Min(hi,q);return hi-lo>.000001f;
                }
                bool ok=Slab(a.x,b.x,minX,maxX)&&Slab(a.z,b.z,minZ,maxZ);low=lo;high=hi;return ok;
            }
            var pieces=new List<Vector3[]>();var run=new List<Vector3>();bool clipped=false;
            void Emit(){if(run.Count>=2)pieces.Add(run.ToArray());run.Clear();}
            void Segment(Vector3 a,Vector3 b){if((a-b).sqrMagnitude<.0000001f)return;if(run.Count>0&&(run[^1]-a).sqrMagnitude>.000001f)Emit();if(run.Count==0)run.Add(a);run.Add(b);}
            for(int i=1;i<road.Points.Length;i++)
            {
                var a=road.Points[i-1];var b=road.Points[i];
                if(!Clip(a,b,out float lo,out float hi)){Segment(a,b);continue;}
                clipped=true;if(lo>.000001f)Segment(a,Vector3.Lerp(a,b,lo));Emit();if(hi<.999999f)Segment(Vector3.Lerp(a,b,hi),b);
            }
            Emit();if(!clipped)return false;
            radugaFrontBypass=true;
            try{foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);}
            finally{radugaFrontBypass=false;}
            return true;
        }
    }
}
