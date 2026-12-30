using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using Layer= Panos.City.CityGroundClearance.Layer;
using Stamp= Panos.City.CityGroundClearance.Stamp;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        List<Stamp> groundClearStamps;
        HashSet<Mesh> groundClearProtectedMeshes;
        int groundClearMark;
        List<MeshFilter> groundClearFilters;
        // Created only when an authored, simple collision box differs from
        // the decorative slab that is being cut. Its child is not rendered.
        HashSet<MeshFilter> groundBoxProxyParents;
        int groundClearChildCount=-1;
        Rect groundClearCoverage;
        bool groundClearCoverageValid,groundClearHasCoverage,groundClearHasOriginalBounds;
        Rect groundClearOriginalBounds;
        HashSet<Mesh> groundClearOwnedClips=new();
#if UNITY_EDITOR
        readonly Dictionary<Collider,(List<int> source,List<int> indices,Vector3[] vertices)> groundClearSourceMaps=new();
#endif
        List<MeshFilter> GroundClearFilters()
        {
            if(groundClearFilters==null||groundClearChildCount!=transform.childCount)
            {
                groundClearChildCount=transform.childCount;
                groundClearFilters=GetComponentsInChildren<MeshFilter>(true).ToList();
                foreach(var surface in GetComponentsInChildren<CityGroundSurface>(true))
                    RegisterGround(surface.GetComponent<MeshFilter>(),surface.layer&Layer.All);
                groundClearCoverageValid=false;
            }
            return groundClearFilters;
        }
        private void BeginGroundClearance()
        {
            var asset=Resources.Load<CityGroundClearance>(CityGroundClearance.Resource);
            // Editor prepares the same protected groups even before the first mask,
            // so preview and first-stroke incremental cut never guess ownership.
            if(GroundClearanceProtectedTerrain)return;
            groundClearStamps=new List<Stamp>();
            if(asset&&asset.stamps!=null)foreach(var s in asset.stamps)if(s!=null&&s.Valid)groundClearStamps.Add(s);
            if(groundClearStamps.Count>0||!Application.isPlaying)groundClearProtectedMeshes=new HashSet<Mesh>();
        }
        public bool GroundClearanceProtectedTerrain=>LoadTomTerrain().ContainsKey(Cell);
        private void MarkGroundClearProtectedFromHere(){if(groundClearProtectedMeshes!=null)groundClearMark=ownedMeshes.Count;}
        private void SealGroundClearProtected(){if(groundClearProtectedMeshes!=null)for(int i=groundClearMark;i<ownedMeshes.Count;i++)groundClearProtectedMeshes.Add(ownedMeshes[i]);}
        // Stage data carries a stable material key, independent of translated names
        // and of the renderer's palette. Register the filter so it survives mesh splits.
        Dictionary<MeshFilter,Layer> groundLayers;
        void RegisterGround(MeshFilter filter,Layer layer)
        {
            if(groundClearProtectedMeshes==null||layer==0)return;
            groundLayers??=new();
            groundLayers[filter]=layer;
        }
        void AttachStageMesh(GameObject obj,Mesh mesh,StagePart part)
        {
            var filter=obj.AddComponent<MeshFilter>();
            filter.sharedMesh=mesh;
            if(groundClearProtectedMeshes==null||!string.IsNullOrEmpty(part.house))return;
            Layer layer=part.material switch
            {
                "Road" or "RoadDark" or "RoadPatch" or "RetailAsphalt"=>Layer.Roads,
                "Pavers" or "PaversRed" or "RetailPavers" or "ComfortPavers" or "TanPavers" or "RosePavers"
                    or "Walk" or "LegacyWalk" or "CourtWalk" or "A91Connector" or "Trail" or "PavedEntry"
                    or "RetailTile" or "Plaza" or "PlazaJoint"=>Layer.Walks,
                "Curb" or "CurbJoint" or "CurbRose" or "PhotoCurb"=>Layer.Curbs,
                "Paint" or "PaintFaded"=>Layer.Markings,
                "Grass" or "GrassWorn" or "Turf" or "Soil" or "Dirt" or "LotDirt" or "FineGravel"
                    or "Gravel" or "GravelWear" or "Sand" or "Rubber" or "RubberDark" or "RubberGreen"
                    or "RubberRed" or "RubberPatternGreen" or "RubberPatternRed"=>Layer.Paint,
                _=>0
            };
            RegisterGround(filter,layer);
        }
        Dictionary<MeshFilter,Layer[]> groundFaceLayers;
        // Register before the site replaces its authored materials with the city palette.
        void RegisterSiteGround(MeshRenderer renderer,Material[] materials)
        {
            if(groundClearProtectedMeshes==null||!renderer.TryGetComponent<MeshFilter>(out var f))return;
            var mesh=f.sharedMesh;
            if(!mesh||!mesh.isReadable||mesh.subMeshCount!=materials.Length)return;
            var faces=new List<Layer>();
            for(int sm=0;sm<materials.Length;sm++)
            {
                var layer=materials[sm]?.name switch
                {
                    "Yard_asphalt" or "Yard_patch" or "Mall_asphalt"=>Layer.Roads,
                    "Yard_walk" or "Mall_walk" or "Mall_brick"=>Layer.Walks,
                    "Yard_curb" or "Yard_stone" or "Mall_curb" or "Mall_gutter"=>Layer.Curbs,
                    "Mall_grass"=>Layer.Paint,
                    "Mall_white"=>Layer.Markings,
                    _=>(Layer)0
                };
                int count=(int)mesh.GetIndexCount(sm)/3;
                for(int i=0;i<count;i++)faces.Add(layer);
            }
            groundFaceLayers??=new();
            groundFaceLayers[f]=faces.ToArray();
        }
        // The park exporter duplicates the same faces into a single collision mesh.
        // Match all three vertices independently of FBX triangle order and winding.
        void RegisterParkGround(GameObject site)
        {
            if(groundClearProtectedMeshes==null)return;
            var filters=site.GetComponentsInChildren<MeshFilter>(true);
            var physical=filters.FirstOrDefault(f=>f.name=="FriendshipPark_Surface_Collision");
            if(!physical||!physical.sharedMesh||!physical.sharedMesh.isReadable)return;
            var byFace=new Dictionary<(Vector3,Vector3,Vector3),Layer>();
            static (Vector3,Vector3,Vector3) Key(Vector3 a,Vector3 b,Vector3 c)
            {
                static bool After(Vector3 x,Vector3 y)=>x.x!=y.x?x.x>y.x:x.z!=y.z?x.z>y.z:x.y>y.y;
                if(After(a,b))(a,b)=(b,a);
                if(After(b,c))(b,c)=(c,b);
                if(After(a,b))(a,b)=(b,a);
                return (a,b,c);
            }
            groundFaceLayers??=new();
            void Register(MeshFilter f)
            {
                var mesh=f.sharedMesh;
                if(!mesh||!mesh.isReadable||!f.TryGetComponent<MeshRenderer>(out var renderer))return;
                var mats=renderer.sharedMaterials;
                var vertices=mesh.vertices;
                var matrix=f.transform.localToWorldMatrix;
                for(int i=0;i<vertices.Length;i++)vertices[i]=matrix.MultiplyPoint3x4(vertices[i]);
                var layers=new List<Layer>();
                for(int sm=0;sm<mesh.subMeshCount;sm++)
                {
                    var mat=sm<mats.Length&&mats[sm]?mats[sm].name:"";
                    Layer layer=mat switch
                    {
                        "FP_Turf"=>Layer.Paint,
                        "FP_Gravel"=>Layer.Walks,
                        "FP_snow" or "FP_curb"=>Layer.Curbs,
                        "FP_slate"=>Layer.Roads,
                        _ when f.name=="FriendshipPark_Paths"=>Layer.Walks,
                        _=>0
                    };
                    var t=mesh.GetTriangles(sm);
                    for(int i=0;i<t.Length;i+=3)
                    {
                        var key=Key(vertices[t[i]],vertices[t[i+1]],vertices[t[i+2]]);
                        if(f==physical)layer=byFace.GetValueOrDefault(key);
                        else if(layer!=0)byFace[key]=layer;
                        layers.Add(layer);
                    }
                }
                groundFaceLayers[f]=layers.ToArray();
            }
            foreach(var f in filters)
                if(f.name is "FriendshipPark_Lawn" or "FriendshipPark_Paths" or "FriendshipPark_Churchyard")Register(f);
            if(physical.GetComponent<MeshCollider>())Register(physical);
        }
        static Layer GroundClearLayer(string label)
        {
            bool Starts(string s)=>label.StartsWith(s,StringComparison.OrdinalIgnoreCase);
            if(label is "Газон" or "Газоны" or "Газон проспекта")return Layer.Paint;
            if(label=="Гравийная обочина")return Layer.Roads;
            if(label is "Водоотвод" or "Водоотводная кромка")return Layer.Curbs;
            if(Starts("Краевая разметка")||Starts("Прерывистая разметка")||label is "Переход и стоп-линии" or "Границы трёх полос" or "Логовое · двойная осевая")return Layer.Markings;
            if(Starts("Дорожное полотно")||Starts("Асфальт")||Starts("Въезды")||Starts("Расширения въездов"))return Layer.Roads;
            if(Starts("Тротуар")||Starts("Подходы к переход")||Starts("Пониженные подходы")||Starts("Трамвай №10 · примыкания тротуаров"))return Layer.Walks;
            if(Starts("Бордюр")||Starts("Лотки водоотвода")||Starts("Скошенный бордюр"))return Layer.Curbs;
            if(Starts("Разметка")||Starts("Краевая линия")||Starts("Зебр")||Starts("Стоп-лини")||Starts("Стрелки по полосам")||label=="Переходы")return Layer.Markings;
            if(Starts("Ручное покрытие")||label=="Декаль")return Layer.Paint;
            return 0;
        }
        static bool GroundClearProtectedAncestor(Transform f)
        {
            for(var p=f;p;p=p.parent)
            {
                string name=p.name.ToLowerInvariant();
                if(name.Contains("мост")||name.Contains("путепровод")||name.Contains("эстакад")
                    ||name.Contains("подземн")||name.Contains("трамвайная зона")||name.Contains("трамвайное полотно"))return true;
            }
            return false;
        }
        static bool XYIntersects(Rect a,Rect b)=>a.xMin<=b.xMax&&a.xMax>=b.xMin&&a.yMin<=b.yMax&&a.yMax>=b.yMin;
        static Bounds WorldBounds(Transform t,Bounds b)
        {
            var outBounds=new Bounds(t.TransformPoint(b.center),Vector3.zero);
            for(int x=-1;x<=1;x+=2)for(int y=-1;y<=1;y+=2)for(int z=-1;z<=1;z+=2)
                outBounds.Encapsulate(t.TransformPoint(b.center+Vector3.Scale(b.extents,new Vector3(x,y,z))));
            return outBounds;
        }
        static Rect XZBounds(Bounds b)=>Rect.MinMaxRect(b.min.x,b.min.z,b.max.x,b.max.z);
        static Rect FBounds(List<GroundV> p)
        {
            float x0=999999,x1=-999999,z0=999999,z1=-999999;
            foreach(var v in p){x0=Mathf.Min(x0,v.world.x);x1=Mathf.Max(x1,v.world.x);z0=Mathf.Min(z0,v.world.z);z1=Mathf.Max(z1,v.world.z);}
            return Rect.MinMaxRect(x0,z0,x1,z1);
        }
        struct GroundV
        {
            public Vector3 local,world,normal;
            public Vector4 tangent;
            public Vector2 uv,uv2;
            public Color color;
            public static GroundV Mix(GroundV a,GroundV b,float t)=>new GroundV{
                local=Vector3.LerpUnclamped(a.local,b.local,t),world=Vector3.LerpUnclamped(a.world,b.world,t),
                normal=Vector3.LerpUnclamped(a.normal,b.normal,t).normalized,tangent=Vector4.LerpUnclamped(a.tangent,b.tangent,t),
                uv=Vector2.LerpUnclamped(a.uv,b.uv,t),uv2=Vector2.LerpUnclamped(a.uv2,b.uv2,t),
                color=Color.LerpUnclamped(a.color,b.color,t)
            };
        }
        static float Plane(Vector2 a,Vector2 b,Vector3 p)=>(b.x-a.x)*(p.z-a.y)-(b.y-a.y)*(p.x-a.x);
        static List<GroundV> GroundHalf(List<GroundV> input,Vector2 a,Vector2 b,bool inside)
        {
            var result=new List<GroundV>(input.Count+1);
            if(input.Count<3)return result;
            var prev=input[^1];float prevD=Plane(a,b,prev.world);bool prevKeep=inside?prevD>=0:prevD<=0;
            foreach(var v in input)
            {
                float d=Plane(a,b,v.world);bool keep=inside?d>=0:d<=0;
                if(prevKeep!=keep&&Mathf.Abs(prevD-d)>1e-12f)result.Add(GroundV.Mix(prev,v,Mathf.Clamp01(prevD/(prevD-d))));
                if(keep)result.Add(v);
                prev=v;prevD=d;prevKeep=keep;
            }
            return result;
        }
        static bool GroundHasArea(List<GroundV> p)
        {
            if(p.Count<3)return false;
            for(int i=1;i+1<p.Count;i++)
                if(Vector3.Cross(p[i].local-p[0].local,p[i+1].local-p[0].local).sqrMagnitude>1e-12f)return true;
            return false;
        }
        // Difference of a convex stamp from a convex polygon. Each outside slice
        // is final; only the inside remainder proceeds to the next half-plane.
        static void GroundSubtract(List<GroundV> piece,Vector2[] polygon,List<List<GroundV>> keep,ref bool changed)
        {
            var current=piece;var outside=new List<List<GroundV>>();
            for(int e=0;e<polygon.Length;e++)
            {
                var a=polygon[e];var b=polygon[(e+1)%polygon.Length];
                var outer=GroundHalf(current,a,b,false);
                if(GroundHasArea(outer))outside.Add(outer);
                current=GroundHalf(current,a,b,true);
                if(!GroundHasArea(current)){keep.Add(piece);return;}
            }
            changed=true;keep.AddRange(outside);
        }
        private bool GroundClearCandidate(MeshFilter f,out Mesh old,out Layer layer,out MeshRenderer renderer,out MeshCollider col,out Bounds bounds)
        {
            old=f?f.sharedMesh:null;layer=f?GroundClearLayer(f.name):0;renderer=null;col=null;bounds=default;
            if(f&&groundFaceLayers!=null&&groundFaceLayers.ContainsKey(f))layer=Layer.All;
            if(!old||!old.isReadable)return false;
            if(groundLayers!=null&&groundLayers.TryGetValue(f,out var registered))layer=registered;
            else if(groundClearProtectedMeshes!=null&&groundClearProtectedMeshes.Contains(old))return false;
            if(layer==0||GroundClearProtectedAncestor(f.transform))return false;
            renderer=f.GetComponent<MeshRenderer>();if(!renderer)return false;
            if(layer==Layer.Paint&&f.name=="Декаль"&&Mathf.Abs(Vector3.Dot(f.transform.forward,Vector3.up))<.98f)return false;
            col=f.GetComponent<MeshCollider>();
            if(col&&col.sharedMesh!=old)return false;
            bounds=WorldBounds(f.transform,old.bounds);
            return bounds.max.y>=-.3f&&bounds.min.y<=.5f&&old.vertexCount>2;
        }
        bool GroundClearCoverage(out Rect bounds)
        {
            var filters=GroundClearFilters();
            if(!groundClearCoverageValid)
            {
                groundClearCoverageValid=true;groundClearHasCoverage=false;
                foreach(var f in filters)
                if(GroundClearCandidate(f,out _,out _,out _,out _,out var b))
                {
                    var r=XZBounds(b);
                    if(!groundClearHasCoverage){groundClearHasCoverage=true;groundClearCoverage=r;}
                    else groundClearCoverage=Rect.MinMaxRect(Mathf.Min(groundClearCoverage.xMin,r.xMin),Mathf.Min(groundClearCoverage.yMin,r.yMin),Mathf.Max(groundClearCoverage.xMax,r.xMax),Mathf.Max(groundClearCoverage.yMax,r.yMax));
                }
                if(groundClearHasCoverage)
                {
                    var r=groundClearCoverage;
                    if(!groundClearHasOriginalBounds){groundClearHasOriginalBounds=true;groundClearOriginalBounds=r;}
                    else groundClearOriginalBounds=Rect.MinMaxRect(Mathf.Min(groundClearOriginalBounds.xMin,r.xMin),Mathf.Min(groundClearOriginalBounds.yMin,r.yMin),Mathf.Max(groundClearOriginalBounds.xMax,r.xMax),Mathf.Max(groundClearOriginalBounds.yMax,r.yMax));
                }
            }
            bounds=groundClearCoverage;return groundClearHasCoverage;
        }
        public bool GroundClearanceOriginalIntersects(Rect[] footprints)
        {
            GroundClearCoverage(out _);
            return groundClearHasOriginalBounds&&footprints.Any(r=>XYIntersects(r,groundClearOriginalBounds));
        }
        public bool GroundClearancePotential(IReadOnlyList<Stamp> stamps)
        {
            if(GroundClearanceProtectedTerrain||!GroundClearCoverage(out var coverage)||!stamps.Any(s=>XYIntersects(coverage,s.Footprint)))return false;
            foreach(var f in GroundClearFilters())
                if(GroundClearCandidate(f,out _,out var layer,out _,out _,out var bounds))
                    foreach(var s in stamps)if((s.layers&layer)!=0&&XYIntersects(XZBounds(bounds),s.Footprint))return true;
            return false;
        }
#if UNITY_EDITOR
        public readonly struct GroundPreviewSource
        {
            public readonly MeshFilter filter;public readonly Mesh mesh;public readonly Layer layer;
            public readonly Layer[] faces;
            public GroundPreviewSource(MeshFilter f,Mesh m,Layer l,Layer[] perFace){filter=f;mesh=m;layer=l;faces=perFace;}
        }
        // Preview must use the exact same candidate/height/ownership decisions as clipping.
        public void GroundClearPreviewSources(Rect region,Layer layers,List<GroundPreviewSource> output)
        {
            if(groundClearProtectedMeshes==null||GroundClearanceProtectedTerrain||!GroundClearCoverage(out var coverage)||!XYIntersects(region,coverage))return;
            foreach(var f in GroundClearFilters())
                if(GroundClearCandidate(f,out var old,out var layer,out var renderer,out _,out var bounds)&&
                    renderer.enabled&&(layer&layers)!=0&&XYIntersects(region,XZBounds(bounds)))
                    output.Add(new GroundPreviewSource(f,old,layer,groundFaceLayers?.GetValueOrDefault(f)));
        }
#endif
        public bool ApplyGroundClearanceDelta(IReadOnlyList<Stamp> added)
        {
            if(groundClearProtectedMeshes==null)return false;
            var delta=added.Where(s=>!groundClearStamps.Any(old=>ReferenceEquals(old,s)||old.Same(s))).ToArray();
            if(delta.Length>0){ApplyGroundClearance(delta);groundClearStamps.AddRange(delta);}
            return true;
        }
        private void ApplyGroundClearance(){if(groundClearProtectedMeshes!=null&&groundClearStamps!=null&&groundClearStamps.Count>0)GroundClearCoverage(out _);ApplyGroundClearance(groundClearStamps);}
        static void CopyGroundContact(Collider src,Collider dst)
        {
            dst.sharedMaterial=src.sharedMaterial;
            dst.contactOffset=src.contactOffset;
            dst.includeLayers=src.includeLayers;
            dst.excludeLayers=src.excludeLayers;
            dst.layerOverridePriority=src.layerOverridePriority;
            dst.enabled=src.enabled;
        }
        void AddGroundBoxProxy(MeshFilter visual,BoxCollider original,Layer layer,List<MeshFilter> work)
        {
            // Approved pavers deliberately use one solid level box, not one
            // collider per decorative joint. Clip its hull with the SAME mask
            // in this pass and all future passes. Never cook the paving stones.
            var proxy=GameObject.CreatePrimitive(PrimitiveType.Cube);
            proxy.name="Коллизия покрытия";
            proxy.hideFlags=HideFlags.DontSave|HideFlags.NotEditable;
            proxy.transform.SetParent(visual.transform,false);
            proxy.transform.localPosition=original.center;
            proxy.transform.localScale=original.size;
            proxy.GetComponent<MeshRenderer>().enabled=false;
            CopyGroundContact(original,proxy.GetComponent<BoxCollider>());
            original.enabled=false;
            var filter=proxy.GetComponent<MeshFilter>();
            RegisterGround(filter,layer);
            (groundBoxProxyParents??=new()).Add(visual);
            work.Add(filter);
        }
        private void ApplyGroundClearance(IReadOnlyList<Stamp> masks)
        {
            if(groundClearProtectedMeshes==null||masks==null||masks.Count==0)return;
            // Build emits owned meshes at full fidelity first; mask only designated at-grade
            // surfaces. Protected groups opt in only through explicitly registered ground filters.
            var indices=new Dictionary<Layer,CityGroundClearance.StampIndex>();
            var candidates=new List<CityGroundClearance.Prepared>();
            var safe=new Dictionary<Stamp,bool>();
            var network=Resources.Load<TramNetwork>(TramNetwork.Resource);
            bool Safe(Stamp stamp){if(!safe.TryGetValue(stamp,out bool value)){value=!CityGroundClearance.RailsProtected(stamp,network);safe[stamp]=value;}return value;}
            var filters=GroundClearFilters();
            // The first cut of a detailed ground module may append its
            // collision-only filter. Process it before the stroke returns.
            for(int fi=0;fi<filters.Count;fi++)
            {
                var f=filters[fi];
                if(!GroundClearCandidate(f,out var old,out var layer,out var renderer,out var col,out var bounds))continue;
                if(!indices.TryGetValue(layer,out var index))indices[layer]=index=new CityGroundClearance.StampIndex(masks,layer);
                index.Query(XZBounds(bounds),candidates);
                if(!candidates.Any(p=>Safe(p.stamp)))continue;
                var perFace=groundFaceLayers?.GetValueOrDefault(f);
                var positions=old.vertices;var normal=old.normals;var uv=old.uv;var uv2=old.uv2;var tangents=old.tangents;var colors=old.colors;
                int nv=positions.Length;
                if(nv<3)continue;
                bool hn=normal.Length==nv,hu=uv.Length==nv,hu2=uv2.Length==nv,ht=tangents.Length==nv,hc=colors.Length==nv;
                var transform=f.transform;var vtx=new GroundV[nv];
                for(int i=0;i<nv;i++)vtx[i]=new GroundV{local=positions[i],world=transform.TransformPoint(positions[i]),normal=hn?normal[i]:Vector3.up,
                    uv=hu?uv[i]:Vector2.zero,uv2=hu2?uv2[i]:Vector2.zero,tangent=ht?tangents[i]:default,color=hc?colors[i]:Color.white};
                // Keep source vertices, share retained triangle indices; append only split faces.
                var output=new List<GroundV>(vtx);var sub=new List<int>[old.subMeshCount];var sourceTri=new List<int>();
                bool changed=false;int source=0;
                for(int sm=0;sm<old.subMeshCount;sm++)
                {
                    if(old.GetTopology(sm)!=MeshTopology.Triangles){sub=null;break;}
                    var tris=old.GetTriangles(sm);sub[sm]=new List<int>(tris.Length);
                    for(int i=0;i<tris.Length;i+=3,source++)
                    {
                        var va=vtx[tris[i]];var vb=vtx[tris[i+1]];var vc=vtx[tris[i+2]];
                        float lo=Mathf.Min(va.world.y,Mathf.Min(vb.world.y,vc.world.y)),hi=Mathf.Max(va.world.y,Mathf.Max(vb.world.y,vc.world.y));
                        bool split=false;List<List<GroundV>> pieces=null;
                        if(lo>=-.30f&&hi<=.50f)
                        {
                            Rect bb=Rect.MinMaxRect(Mathf.Min(va.world.x,Mathf.Min(vb.world.x,vc.world.x)),Mathf.Min(va.world.z,Mathf.Min(vb.world.z,vc.world.z)),Mathf.Max(va.world.x,Mathf.Max(vb.world.x,vc.world.x)),Mathf.Max(va.world.z,Mathf.Max(vb.world.z,vc.world.z)));
                            index.Query(bb,candidates);
                            foreach(var s in candidates)
                            {
                                if((perFace!=null&&(s.stamp.layers&perFace[source])==0)||!Safe(s.stamp))continue;
                                pieces??=new List<List<GroundV>>{new(){va,vb,vc}};
                                var keep=new List<List<GroundV>>();
                                foreach(var part in pieces)if(XYIntersects(FBounds(part),s.box))GroundSubtract(part,s.polygon,keep,ref split);else keep.Add(part);
                                pieces=keep;if(pieces.Count==0)break;
                            }
                        }
                        if(!split){sub[sm].Add(tris[i]);sub[sm].Add(tris[i+1]);sub[sm].Add(tris[i+2]);sourceTri.Add(source);continue;}
                        changed=true;
                        foreach(var part in pieces)
                        for(int j=1;j+1<part.Count;j++)
                        {
                            if(Vector3.Cross(part[j].local-part[0].local,part[j+1].local-part[0].local).sqrMagnitude<=1e-12f)continue;
                            int start=output.Count;output.Add(part[0]);output.Add(part[j]);output.Add(part[j+1]);
                            sub[sm].Add(start);sub[sm].Add(start+1);sub[sm].Add(start+2);sourceTri.Add(source);
                        }
                    }
                }
                if(!changed||sub==null)continue;
                // Discard unreferenced vertices and previous incremental fragments;
                // repeated clicks cannot indefinitely grow unused arrays.
                var compact=new List<GroundV>();var remap=new int[output.Count];Array.Fill(remap,-1);
                foreach(var sm in sub)for(int j=0;j<sm.Count;j++)
                {
                    int oldIndex=sm[j],next=remap[oldIndex];
                    if(next<0){next=compact.Count;remap[oldIndex]=next;compact.Add(output[oldIndex]);}
                    sm[j]=next;
                }
                output=compact;
                var mesh=new Mesh{name=old.name,indexFormat=output.Count>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                mesh.SetVertices(output.Select(v=>v.local).ToList());
                if(hn)mesh.SetNormals(output.Select(v=>v.normal).ToList());
                if(ht)mesh.SetTangents(output.Select(v=>v.tangent).ToList());
                if(hu)mesh.SetUVs(0,output.Select(v=>v.uv).ToList());
                if(hu2)mesh.SetUVs(1,output.Select(v=>v.uv2).ToList());
                if(hc)mesh.SetColors(output.Select(v=>v.color).ToList());
                mesh.subMeshCount=sub.Length;
                for(int j=0;j<sub.Length;j++)mesh.SetTriangles(sub[j],j);
                if(!hn)mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                ownedMeshes.Add(mesh);groundClearOwnedClips.Add(mesh);f.sharedMesh=mesh;
                if(perFace!=null)groundFaceLayers[f]=sourceTri.Select(i=>perFace[i]).ToArray();
                bool any=sourceTri.Count>0;renderer.enabled=renderer.enabled&&any;
                bool replacePrevious=groundClearOwnedClips.Remove(old);
                // Untouched ground modules keep their cheap box. A cut module
                // needs collision that follows the opening, including on reload.
                if(!col&&groundLayers!=null&&groundLayers.ContainsKey(f)&&
                    (groundBoxProxyParents==null||!groundBoxProxyParents.Contains(f))&&
                    f.TryGetComponent<BoxCollider>(out var box))
                {
                    if(old.vertexCount>24||old.bounds.center!=box.center||old.bounds.size!=box.size)
                        AddGroundBoxProxy(f,box,layer,filters);
                    else
                    {
                        col=f.gameObject.AddComponent<MeshCollider>();
                        CopyGroundContact(box,col);
                        box.enabled=false;
                    }
                }
                if(!col){if(replacePrevious)DestroyPreviousGroundClip(old);continue;}
                // Quad decal and native surface colliders both use the same clipped triangles.
                col.sharedMesh=any?mesh:null;col.enabled=col.enabled&&any;
#if UNITY_EDITOR
                if(sub.Length==1&&(stageFaces.ContainsKey(col)||roadFaces.ContainsKey(col)||quarterStageClips.ContainsKey(col)))
                {
                    // Compose repeated cuts back to the original picker, including pre-clipped stages.
                    if(groundClearSourceMaps.TryGetValue(col,out var previous))
                        for(int j=0;j<sourceTri.Count;j++)sourceTri[j]=previous.source[sourceTri[j]];
                    var toChunk=this.transform.worldToLocalMatrix*transform.localToWorldMatrix;
                    groundClearSourceMaps[col]=(sourceTri,sub[0],output.Select(v=>toChunk.MultiplyPoint3x4(v.local)).ToArray());
                }
#endif
                if(replacePrevious)DestroyPreviousGroundClip(old);
            }
        }
        void DestroyPreviousGroundClip(Mesh old)
        {
            ownedMeshes.Remove(old);
            if(Application.isPlaying)Destroy(old);else DestroyImmediate(old);
        }
    }
}
