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
        private void BeginGroundClearance()
        {
            var asset=Resources.Load<CityGroundClearance>(CityGroundClearance.Resource);
            if(!asset||asset.stamps==null||asset.stamps.Count==0)return;
            // Do not change authored river banks, channels, bridge decks or their physics.
            if(GroundClearanceProtectedTerrain)return;
            groundClearStamps=new List<Stamp>();
            foreach(var s in asset.stamps)if(s!=null&&s.Valid)groundClearStamps.Add(s);
            if(groundClearStamps.Count>0)groundClearProtectedMeshes=new HashSet<Mesh>();
        }
        public bool GroundClearanceProtectedTerrain=>LoadTomTerrain().ContainsKey(Cell);
        private void MarkGroundClearProtectedFromHere(){if(groundClearProtectedMeshes!=null)groundClearMark=ownedMeshes.Count;}
        private void SealGroundClearProtected(){if(groundClearProtectedMeshes!=null)for(int i=groundClearMark;i<ownedMeshes.Count;i++)groundClearProtectedMeshes.Add(ownedMeshes[i]);}
        static Layer GroundClearLayer(string label)
        {
            bool Starts(string s)=>label.StartsWith(s,StringComparison.OrdinalIgnoreCase);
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
        private void ApplyGroundClearance()
        {
            if(groundClearProtectedMeshes==null||groundClearStamps.Count==0)return;
            // Build emits owned meshes at full fidelity first; mask only designated at-grade
            // surfaces. Explicitly registered stage/bridge/yard meshes are never touched.
            var stamps=groundClearStamps.Select(s=>(s,polygon:s.Polygon(),box:s.Footprint)).ToArray();
            var network=Resources.Load<TramNetwork>(TramNetwork.Resource);
            var safe=new Dictionary<Stamp,bool>();
            bool Safe(Stamp stamp){if(!safe.TryGetValue(stamp,out bool value)){value=!CityGroundClearance.RailsProtected(stamp,network);safe[stamp]=value;}return value;}
            foreach(var f in GetComponentsInChildren<MeshFilter>(true))
            {
                var old=f.sharedMesh;Layer layer=GroundClearLayer(f.name);
                if(!old||!old.isReadable||layer==0||groundClearProtectedMeshes.Contains(old)||GroundClearProtectedAncestor(f.transform))continue;
                var renderer=f.GetComponent<MeshRenderer>();if(!renderer)continue;
                if(layer==Layer.Paint&&f.name=="Декаль"&&Mathf.Abs(Vector3.Dot(f.transform.forward,Vector3.up))<.98f)continue;
                var col=f.GetComponent<MeshCollider>();
                // Do not change any special simplified collider into a visual mesh.
                if(col&&col.sharedMesh!=old)continue;
                Bounds bounds=WorldBounds(f.transform,old.bounds);
                if(bounds.max.y<-.3f||bounds.min.y> .5f)continue;
                Rect box=XZBounds(bounds);
                var relevant=stamps.Where(m=>(m.s.layers&layer)!=0&&XYIntersects(box,m.box)&&Safe(m.s)).ToArray();
                if(relevant.Length==0)continue;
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
                            foreach(var s in relevant)
                            {
                                if(!XYIntersects(bb,s.box))continue;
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
                ownedMeshes.Add(mesh);f.sharedMesh=mesh;
                bool any=sourceTri.Count>0;renderer.enabled=renderer.enabled&&any;
                if(!col)continue;
                // Quad decal and native surface colliders both use the same clipped triangles.
                col.sharedMesh=any?mesh:null;col.enabled=col.enabled&&any;
#if UNITY_EDITOR
                if(roadFaces.TryGetValue(col,out var faces)&&sub.Length==1)
                {
                    var indices=sub[0];var map=sourceTri;
                    bool Pick(int tri,out Road road,out Vector3[] corners)
                    {
                        road=null;corners=null;if(tri<0||tri>=map.Count)return false;int orig=map[tri];
                        int lo=0,hi=faces.Count;while(lo<hi){int m=(lo+hi)/2;if(faces[m].end<=orig)lo=m+1;else hi=m;}
                        if(lo>=faces.Count||orig<faces[lo].first)return false;
                        road=faces[lo].road;int k=tri*3;
                        corners=new[]{output[indices[k]].local,output[indices[k+1]].local,output[indices[k+2]].local};return true;
                    }
                    quarterStageClips[col]=Pick;
                }
#endif
            }
        }
    }
}
