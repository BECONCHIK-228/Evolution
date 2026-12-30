using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Site skin over exact source drives. No mutation of City.bytes, Road records,
    // manual geometry, or the independently modelled six houses. Rebuild toggles fallback.
    public sealed partial class CityChunk
    {
        public const string Quarter8183Preference="Panos.Shakhterov8183Yard.Enabled";
        private const string Quarter8183Root="Шахтёров 81–83 · квартал";
        private static readonly HashSet<string> Quarter8183RoadIds=new(){"191038891008","191038892032","194199480320","194199484416","194199489536","194199490560","194199497728","194199479296"};
        private static readonly string[] Quarter8183HouseIds={"89918276608","89918270464","89918280704","89918261248","89918237696","99072876544"};
        private static readonly HashSet<string> Quarter8183OldApron=new(){"west_parking_apron_Road","west_shop_walk_Pavers","west_walk_Walk","west_verge_Grass","west_curb_CurbRose"};
        private static readonly HashSet<string> Quarter8183OldPodium=new(){"shop_pavement_tiles_Bed","shop_pavement_tiles_Pavers","shop_podium_CurbRose","shop_podium_Pavers","shop_railings_Steel","shop_ramp_Pavers","shop_steps_Pavers"};
        private bool quarter8183Active,quarter8183Bypass;
        public bool Shakhterov8183YardActive=>quarter8183Active;
        private static Quaternion Quarter8183Rotation=>Quaternion.LookRotation(StageForward,Vector3.up);
        private static bool Quarter8183HouseMatches(CityOverrides.Building h,string id)
        {
            if(h==null||h.deleted||!h.model||h.model.name!="House_"+id||!h.blenderModel||h.copy!=null||h.modelHeight>.001f||
                !Nearly(h.rotationY,0,.035f)||h.offset.sqrMagnitude>.0003f||!Nearly(h.modelScale.x,1)||!Nearly(h.modelScale.y,1)||
                (h.outline!=null&&h.outline.Length>0))return false;
            return h.model.GetComponentsInChildren<MeshCollider>(true).Any(c=>c.sharedMesh&&c.name.Contains("_Collision"));
        }
        private bool Quarter8183Eligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(Quarter8183Preference,true))return false;
#endif
            if(Cell!=new Vector2Int(0,1)||!edits||!stageActive||!junctionActive)return false;
            if(Quarter8183HouseIds.Any(id=>!Quarter8183HouseMatches(edits.buildings.Find(h=>h.id==id),id)))return false;
            var comfort=edits.buildings.Find(h=>h.id=="89918237696");
            // New real retail projection must be installed before switching the
            // photo-verified pavement/steps into this site.
            if(!comfort.model.GetComponentsInChildren<MeshFilter>(true).Any(m=>m.name.Contains("Shakhterov81B_RetailRoof")||(m.sharedMesh&&m.sharedMesh.name.Contains("Shakhterov81B_RetailRoof"))))return false;
            if(edits.roads.Any(r=>r.cell==Cell&&Quarter8183RoadIds.Contains(r.id)))return false;
            if(Quarter8183RoadIds.Any(id=>!Roads.Exists(r=>r.Id==id&&r.Points.Length>=2&&r.Profile==null&&Nearly(r.Width,3.5f,.04f))))return false;
            // Guard against additional edited motor/footway geometry. Other existing
            // user objects/planting/surface paint remain in place, never removed.
            if(Roads.Any(r=>r.Id.StartsWith("manual-")&&r.Id!=StageNorthId&&r.Id!=StageSouthId&&r.Points.Any(p=>StageX(p)>-145&&StageX(p)<-10.65f&&StageT(p)>-37.4f&&StageT(p)<277.8f)))return false;
            return true;
        }
        private static (int material,Color color) Quarter8183Material(string name)=>name switch
        {
            "Road"=>(3,CityRoadKit.Tint(CityRoadKit.Style.Asphalt)),
            "Walk"=>(3,new Color(.47f,.46f,.43f)),
            "Pavers"=>(2,Color.white),
            "ComfortPavers"=>(2,Color.white),
            "TanPavers"=>(2,Color.white),
            "RosePavers"=>(2,Color.white),
            "PhotoCurb"=>(2,new Color(.50f,.42f,.36f)),
            "CurbJoint"=>(4,new Color(.25f,.19f,.15f)),
            "StarMetal"=>(4,new Color(.53f,.47f,.36f)),
            "SignOrange"=>(4,new Color(.78f,.29f,.07f)),
            "SignPale"=>(4,new Color(.76f,.74f,.64f)),
            "Gravel"=>(2,new Color(.48f,.42f,.34f)),
            "Dirt"=>(2,new Color(.37f,.29f,.19f)),
            "Sand"=>(2,new Color(.67f,.59f,.43f)),
            "Rubber"=>(3,new Color(.45f,.13f,.106f)),
            "FenceGreen"=>(4,new Color(.28f,.33f,.25f)),
            "Green"=>(4,new Color(.18f,.39f,.17f)),
            "Roof"=>(4,new Color(.44f,.46f,.46f)),
            "MutedRed"=>(4,new Color(.58f,.10f,.075f)),
            "Wood"=>(4,new Color(.38f,.225f,.11f)),
            "Black"=>(4,new Color(.08f,.09f,.09f)),
            _=>StageMaterial(name)
        };
        private void PrepareQuarter8183Stage(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!Quarter8183Eligible(edits))return;
            var asset=Resources.Load<TextAsset>("Kemerovo/Shakhterov8183Yard");var pavers=Resources.Load<Texture2D>("Kemerovo/Quarter8183Pavers");
            var comfortPavers=Resources.Load<Texture2D>("Kemerovo/Quarter8183ComfortPavers");
            var tanPavers=Resources.Load<Texture2D>("Kemerovo/Quarter8183TanPavers");
            var rosePavers=Resources.Load<Texture2D>("Kemerovo/Quarter8183RosePavers");
            if(!asset||!pavers||!comfortPavers||!tanPavers||!rosePavers)return;
            StagePart[] parts;
            try{parts=ReadHeavyStage(asset,ref quarter8183ReadCache);}catch(Exception e){Debug.LogError($"Шахтёров 81–83: {e.Message}. Исходная карта сохранена.");return;}
            var root=new GameObject(Quarter8183Root){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);root.transform.SetLocalPositionAndRotation(StageStart,Quarter8183Rotation);
            var created=new List<Mesh>();var registered=new List<Collider>();
#if UNITY_EDITOR
            var segments=new List<(Vector3 a,Vector3 b,Road owner)>();
            foreach(var r in Roads.Where(r=>Quarter8183RoadIds.Contains(r.Id)))for(int i=1;i<r.Points.Length;i++)segments.Add((r.Points[i-1],r.Points[i],r));
            Road Owner(Vector3 local,bool frontage)
            {
                // Preserve previous R4 manual-road ownership on the regenerated frontage.
                if(frontage&&StageT(local)>=0&&StageT(local)<=StageLength)return StageT(local)<StageFirst?stageA:stageB;
                if(frontage&&((StageT(local)<0&&StageT(local)>=-28f&&StageX(local)>-16.5f)||(StageT(local)>StageLength&&StageT(local)<=QuarterPhotoR5End)))return Roads.Find(r=>r.Id==RadugaSouth);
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
                    bool soil=p.material=="Grass",road=p.road&&p.material=="Road";
                    var obj=new GameObject(soil?"Ручное покрытие":road?"Дорожное полотно":p.name){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};obj.transform.SetParent(root.transform,false);
                    AttachStageMesh(obj,mesh,p);var renderer=obj.AddComponent<MeshRenderer>();var(index,color)=Quarter8183Material(p.material);renderer.sharedMaterial=palette[index];
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);
                    Texture2D tile=p.material switch {"Pavers"=>pavers,"ComfortPavers"=>comfortPavers,"TanPavers"=>tanPavers,"RosePavers"=>rosePavers,_=>null};
                    if(tile){block.SetTexture("_BaseMap",tile);block.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));}
                    CityStageMaterialCache.Apply(root, renderer, block, palette);if(p.material=="Paint"||p.material=="CurbJoint")renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var c=obj.AddComponent<MeshCollider>();c.sharedMesh=mesh;c.sharedMaterial=physics[soil?0:2];registered.Add(c);if(soil)Soil.Add(c);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)
                        {
                            bool frontage=p.name.StartsWith("west_parking_apron_reconstruction",StringComparison.Ordinal);
                            RegisterStageFaces(c,p,StageStart,Quarter8183Rotation,point=>Owner(point,frontage));
                        }
#endif
                    }
                }
                ownedMeshes.AddRange(created);quarter8183Active=true;
            }
            catch(Exception e)
            {
                foreach(var c in registered){Soil.Remove(c);
#if UNITY_EDITOR
                    roadFaces.Remove(c);stageFaces.Remove(c);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var mesh in created)if(Application.isPlaying)Destroy(mesh);else DestroyImmediate(mesh);
                Debug.LogError($"Шахтёров 81–83: {e.Message}. Исходная карта сохранена.");
            }
        }
        // Prior road detail remains active. Only two specifically identified approximate
        // apron meshes are hidden after our successful creation. A duplicated retail
        // podium is hidden only when the exact new 81Б prefab is assigned and instantiated.
        private void FinishQuarter8183Stage(CityOverrides edits)
        {
            if(Cell!=new Vector2Int(0,1)||!edits)return;
            var legacy=transform.Find("Радуга — южная детализация · 243 м");if(!legacy)return;
            var new81B=Houses.Find(h=>h.Id=="89918237696");bool podium=Quarter8183HouseMatches(edits.buildings.Find(h=>h.id=="89918237696"),"89918237696")&&new81B!=null&&new81B.Model;
            foreach(var mf in legacy.GetComponentsInChildren<MeshFilter>(true))
            {
                if(!mf.sharedMesh)continue;string name=mf.sharedMesh.name;
                if(!(quarter8183Active&&Quarter8183OldApron.Contains(name))&&!(podium&&Quarter8183OldPodium.Contains(name)))continue;
                if(mf.TryGetComponent<MeshRenderer>(out var r))r.enabled=false;
                foreach(var c in mf.GetComponents<Collider>())c.enabled=false;
            }
            TrimQuarterPhotoR5Shoulder();
        }
        // Exactly the west shoulder of the older intersection before its actual
        // crossing. Preserve original vertices, UV, normals and road-face owner
        // mapping for retained triangles, including tangent frames for textured pavement. Only clipped triangles allocate vertices.
        private const float QuarterPhotoR5End=263f;
        private struct QuarterPhotoVertex
        {
            public Vector3 v,n;public Vector2 uv,stage;public Vector4 tangent;public int index;
            public static QuarterPhotoVertex Between(QuarterPhotoVertex a,QuarterPhotoVertex b,float k)=>new(){v=Vector3.LerpUnclamped(a.v,b.v,k),n=Vector3.LerpUnclamped(a.n,b.n,k).normalized,uv=Vector2.LerpUnclamped(a.uv,b.uv,k),tangent=Vector4.LerpUnclamped(a.tangent,b.tangent,k),stage=Vector2.LerpUnclamped(a.stage,b.stage,k),index=-1};
        }
        private static List<QuarterPhotoVertex> QuarterPhotoClip(List<QuarterPhotoVertex> src,int axis,float cut,bool positive)
        {
            var result=new List<QuarterPhotoVertex>();if(src.Count<3)return result;
            float Dist(QuarterPhotoVertex v)=>(positive?1f:-1f)*(v.stage[axis]-cut);
            for(int i=0;i<src.Count;i++)
            {
                var a=src[i];var b=src[(i+1)%src.Count];float da=Dist(a),db=Dist(b);
                if(da>=-0.000001f)result.Add(a);
                if((da>0.000001f&&db<-.000001f)||(da<-.000001f&&db>0.000001f))
                    result.Add(QuarterPhotoVertex.Between(a,b,da/(da-db)));
            }
            return result;
        }
        private void TrimQuarterPhotoR5Shoulder()
        {
            if(!quarter8183Active||!junctionActive)return;
            var old=transform.Find("Цимлянская — детальный перекрёсток · 157 м");if(!old)return;
            const float minX=-29f,maxX=-10.64f,minT=StageLength,maxT=QuarterPhotoR5End;
            foreach(var mf in old.GetComponentsInChildren<MeshFilter>(true))
            {
                var mesh0=mf.sharedMesh;if(!mesh0)continue;string nm=mesh0.name;
                if(nm!="walkway_Walk"&&nm!="outer_verge_Grass"&&nm!="corner_curb_CurbRose"&&!nm.StartsWith("curb_faces_CurbRose",StringComparison.Ordinal))continue;
                var v0=mesh0.vertices;var uv0=mesh0.uv;var n0=mesh0.normals;var idx0=mesh0.triangles;
                if(v0.Length==0||idx0.Length<3)continue;
                var positions=new List<Vector3>(v0);var uvs=new List<Vector2>(uv0.Length==v0.Length?uv0:new Vector2[v0.Length]);var normals=new List<Vector3>(n0.Length==v0.Length?n0:new Vector3[v0.Length]);var indices=new List<int>(idx0.Length);
                // Stage pavement now uses PBR normal maps. Keep the existing
                // tangent stream through this historical clipping step.
                List<Vector4> tangents=null;
                if(mesh0.HasVertexAttribute(VertexAttribute.Tangent))
                {
                    var t=mesh0.tangents;
                    if(t.Length==v0.Length)tangents=new List<Vector4>(t);
                }
                var localToChunk=transform.worldToLocalMatrix*mf.transform.localToWorldMatrix;
                var projected=new QuarterPhotoVertex[v0.Length];
                for(int i=0;i<v0.Length;i++)
                {
                    var a=localToChunk.MultiplyPoint3x4(v0[i]);projected[i]=new QuarterPhotoVertex{v=v0[i],uv=uvs[i],n=normals[i],tangent=tangents!=null?tangents[i]:default,stage=new Vector2(StageX(a),StageT(a)),index=i};
                }
                var collider=mf.GetComponent<MeshCollider>();
#if UNITY_EDITOR
                // Record original triangle ordinal as clipping changes the index
                // list. Retain the old explicit face path for non-deferred sources.
                (Vector3[] vertices,int[] indices,Vector3 origin,Quaternion rotation,Func<Vector3,Road> owner) originalStage=default;
                bool deferred=collider&&stageFaces.TryGetValue(collider,out originalStage);
                var originalOrdinals=deferred?new List<int>(idx0.Length/3):null;
                Road[] sourceOwners=null;var newFaces=new List<(int first,int end,Road road,Vector3[] corners)>();
                if(!deferred&&collider&&roadFaces.TryGetValue(collider,out var oldFaces))
                {
                    sourceOwners=new Road[idx0.Length/3];
                    foreach(var f in oldFaces)for(int j=Math.Max(0,f.first);j<Math.Min(sourceOwners.Length,f.end);j++)sourceOwners[j]=f.road;
                }
#endif
                int Vertex(QuarterPhotoVertex v)
                {
                    if(v.index>=0)return v.index;int i=positions.Count;positions.Add(v.v);uvs.Add(v.uv);normals.Add(v.n);tangents?.Add(v.tangent);return i;
                }
                void Emit(QuarterPhotoVertex a,QuarterPhotoVertex b,QuarterPhotoVertex c,int oldTri)
                {
                    if(Vector3.Cross(b.v-a.v,c.v-a.v).sqrMagnitude<1e-14f)return;
                    int start=indices.Count/3;indices.Add(Vertex(a));indices.Add(Vertex(b));indices.Add(Vertex(c));
#if UNITY_EDITOR
                    if(deferred)originalOrdinals.Add(oldTri);
                    if(sourceOwners!=null&&sourceOwners[oldTri]!=null)newFaces.Add((start,start+1,sourceOwners[oldTri],new[]{localToChunk.MultiplyPoint3x4(a.v),localToChunk.MultiplyPoint3x4(b.v),localToChunk.MultiplyPoint3x4(c.v)}));
#endif
                }
                bool modified=false;
                for(int i=0;i<idx0.Length;i+=3)
                {
                    var a=projected[idx0[i]];var b=projected[idx0[i+1]];var c=projected[idx0[i+2]];
                    float x0=Mathf.Min(a.stage.x,b.stage.x,c.stage.x),x1=Mathf.Max(a.stage.x,b.stage.x,c.stage.x),t0=Mathf.Min(a.stage.y,b.stage.y,c.stage.y),t1=Mathf.Max(a.stage.y,b.stage.y,c.stage.y);
                    if(x1<=minX||x0>=maxX||t1<=minT||t0>=maxT){Emit(a,b,c,i/3);continue;}
                    modified=true;var tri=new List<QuarterPhotoVertex>{a,b,c};
                    var left=QuarterPhotoClip(tri,0,minX,false);var right=QuarterPhotoClip(tri,0,maxX,true);
                    var middle=QuarterPhotoClip(QuarterPhotoClip(tri,0,minX,true),0,maxX,false);
                    var below=QuarterPhotoClip(middle,1,minT,false);var above=QuarterPhotoClip(middle,1,maxT,true);
                    foreach(var poly in new[]{left,right,below,above})for(int j=1;j+1<poly.Count;j++)Emit(poly[0],poly[j],poly[j+1],i/3);
                }
                if(!modified)continue;
                var mesh=new Mesh{name=nm,indexFormat=positions.Count>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                mesh.SetVertices(positions);mesh.SetUVs(0,uvs);mesh.SetTriangles(indices,0);if(n0.Length==v0.Length)mesh.SetNormals(normals);else mesh.RecalculateNormals();if(tangents!=null)mesh.SetTangents(tangents);mesh.RecalculateBounds();
                ownedMeshes.Add(mesh);mf.sharedMesh=mesh;
                if(collider){collider.sharedMesh=null;if(indices.Count>0)collider.sharedMesh=mesh;}
#if UNITY_EDITOR
                if(collider&&sourceOwners!=null)roadFaces[collider]=newFaces;
                if(deferred)
                {
                    var src=originalStage;var remap=originalOrdinals.ToArray();
                    var clippedVertices=positions.ToArray();var clippedIndices=indices.ToArray();
                    stageFaces.Remove(collider);
                    // The original implementation chose an owner by the uncut
                    // parent triangle centroid, not the centroid of the clipping
                    // fragments. Preserve that even when the visible corners change.
                    bool Pick(int triangle,out Road owner,out Vector3[] corners)
                    {
                        owner=null;corners=null;
                        if((uint)triangle>=(uint)remap.Length)return false;
                        int oldIndex=remap[triangle]*3;
                        var a=src.origin+src.rotation*src.vertices[src.indices[oldIndex]];
                        var b=src.origin+src.rotation*src.vertices[src.indices[oldIndex+1]];
                        var d=src.origin+src.rotation*src.vertices[src.indices[oldIndex+2]];
                        owner=src.owner((a+b+d)/3);
                        if(owner==null)return false;
                        int k=triangle*3;
                        corners=new[]{localToChunk.MultiplyPoint3x4(clippedVertices[clippedIndices[k]]),
                            localToChunk.MultiplyPoint3x4(clippedVertices[clippedIndices[k+1]]),
                            localToChunk.MultiplyPoint3x4(clippedVertices[clippedIndices[k+2]])};
                        return true;
                    }
                    quarterStageClips.Add(collider,Pick);
                }
#endif
            }
        }

        // Preserve the north service road outside t=-36; exact source axis retained.
        private bool TryRenderQuarter8183StageRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!quarter8183Active||quarter8183Bypass||road.Profile!=null||!Quarter8183RoadIds.Contains(road.Id))return false;
            if(road.Id!="194199479296")return true;
            var pieces=new List<Vector3[]>();var run=new List<Vector3>();bool clipped=false;
            void Emit(){if(run.Count>=2)pieces.Add(run.ToArray());run.Clear();}
            void Segment(Vector3 a,Vector3 b){if((a-b).sqrMagnitude<.0000001f)return;if(run.Count>0&&(run[^1]-a).sqrMagnitude>.000001f)Emit();if(run.Count==0)run.Add(a);run.Add(b);}
            for(int i=1;i<road.Points.Length;i++)
            {
                var a=road.Points[i-1];var b=road.Points[i];
                if(!StageClip(a,b,-36f,4000f,-3000f,3000f,out float lo,out float hi)){Segment(a,b);continue;}
                clipped=true;if(lo>.000001f)Segment(a,Vector3.Lerp(a,b,lo));Emit();if(hi<.999999f)Segment(Vector3.Lerp(a,b,hi),b);
            }
            Emit();if(!clipped)return false;
            quarter8183Bypass=true;try{foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);}finally{quarter8183Bypass=false;}
            return true;
        }
    }
}
