using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Fit the two land-side carriageways to the existing bridge deck. The source
        // IDs, endpoints and deck road/bridge/rail geometry are deliberately unchanged.
        // All generated paint, curbs, road faces and lane centres use the same local
        // strip transform; unrelated roads, custom authored profiles and edits win.
        const float BridgeSouthTaper=28f;
        sealed class BridgeSouthFit
        {
            public Vector3 end,from,normal;
            public float slope;
            public Vector3 Warp(Vector3 p)
            {
                var d=p-end;float s=Vector3.Dot(d,from);
                if(s<=-BridgeSouthTaper||s>.02f)return p;
                s=Mathf.Min(s,0);float x=Vector3.Dot(d,normal);
                if(Mathf.Abs(x)>8f)return p;
                float u=1+s/BridgeSouthTaper,u2=u*u;
                // Cubic Hermite: same world endpoint and bridge tangent at u=1,
                // same incoming straight and tangent at u=0. Width eases independently.
                float shift=(u2*u-u2)*BridgeSouthTaper*slope;
                float derivative=(3*u2-2*u)*slope;
                var newNormal=(normal-from*derivative).normalized;
                float inset=.375f*Mathf.SmoothStep(0,1,u);
                // Width changes only the road (3x3.25 -> 3x3.00); sidewalk and
                // curb remain their actual width, translated to the new shoulder.
                float lateral=x-inset*Mathf.Clamp(x/4.875f,-1,1);
                var q=end+from*s+normal*shift+newNormal*lateral;q.y=p.y;
                return q;
            }
        }
        static string BridgeSouthMate(string id)=>id switch
        {
            "34903496704"=>"87082832896","78769107968"=>"78769091584",
            "87082832896"=>"34903496704","78769091584"=>"78769107968",_=>null
        };
        bool TryBridgeSouthPair(Road a,Road b,out Road approach,out Road bridge)
        {
            approach=bridge=null;
            if(Cell!=new Vector2Int(-2,-3)||a==null||b==null||BridgeSouthMate(a.Id)!=b.Id||a.Kind!=2||b.Kind!=2)return false;
            approach=a.Width>b.Width?a:b;bridge=approach==a?b:a;
            bool west=approach.Id=="34903496704";
            if(!west&&approach.Id!="78769107968")return false;
            if(Mathf.Abs(approach.Width-9.75f)>.005f||Mathf.Abs(bridge.Width-9f)>.005f||bridge.Profile!=null||
                approach.Points.Length!=(west?6:12)||bridge.Points.Length!=(west?24:26))return false;
            var p=approach.Profile;
            if(p==null||p.lanes!=3||!p.oneWay||!p.carriageway||!p.dashed||!p.markings||!p.curbs||p.avenue||p.smooth||p.guardrail||
                p.lamps||p.fences||p.crossing||p.parking||p.stop||p.signal||p.sign||p.HasCustomCurbs||
                Mathf.Abs(p.right-1.4f)>.005f||Mathf.Abs(p.left)>.005f||Mathf.Abs(p.verge)>.005f)return false;
            var ap=approach;var bp=bridge;
            bool Edited(CityOverrides e)=>e&&e.roads.Exists(r=>r.cell==Cell&&
                ((r.id==ap.Id&&r.points!=null&&r.points.Length>=2)||r.id==bp.Id));
            if(Edited(logovoeSourceEdits)||Edited(overrides))return false;
            var org=CityData.Origin(Cell);var join=west?new Vector3(-2029.86014f,0,-2247.651f):new Vector3(-2012.38250f,0,-2258.63824f);
            var land=west?new Vector3(-2048,0,-2290.72705f):new Vector3(-2048,0,-2349.79541f);
            var far=west?new Vector3(-1931.60329f,0,-2048):new Vector3(-1909.57411f,0,-2048);
            bool Near(Vector3 v,Vector3 expected)=>(v+org-expected).sqrMagnitude<.0004f;
            return Near(approach.Points[west?0:approach.Points.Length-1],join)&&Near(bridge.Points[west?bridge.Points.Length-1:0],join)&&
                Near(approach.Points[west?approach.Points.Length-1:0],land)&&Near(bridge.Points[west?0:bridge.Points.Length-1],far)&&R10Active();
        }
        bool BridgeSouthContinuation(Road a,Road b,Vector3 position)
        {
            if(!TryBridgeSouthPair(a,b,out var approach,out _))return false;
            var join=approach.Id=="34903496704"?approach.Points[0]:approach.Points[^1];
            return (position-join).sqrMagnitude<.0001f;
        }
        bool RenderBridgeSouthSeam(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(Cell!=new Vector2Int(-2,-3)||road.Profile==null||BridgeSouthMate(road.Id)==null)return false;
            if(!TryBridgeSouthPair(road,Roads.Find(r=>r.Id==BridgeSouthMate(road.Id)),out var approach,out var bridge)||road!=approach)return false;
            bool west=road.Id=="34903496704";
            var end=road.Points[west?0:road.Points.Length-1];var inland=road.Points[west?1:road.Points.Length-2];
            var onward=bridge.Points[west?bridge.Points.Length-2:1];var from=(end-inland).normalized;
            var to=(onward-end).normalized;var normal=Vector3.Cross(Vector3.up,from).normalized;
            if(Vector3.Dot(from,to)<.995f)return false;
            // Every original survey vertex touched by the fit belongs to its
            // last straight. This keeps the local cross-section transform invertible.
            foreach(var q in road.Points)
            {
                float s=Vector3.Dot(q-end,from);
                if(s>=-BridgeSouthTaper-.5f&&Mathf.Abs(Vector3.Dot(q-end,normal))>.01f)return false;
            }
            var fit=new BridgeSouthFit{end=end,from=from,normal=normal,slope=Vector3.Dot(to,normal)/Vector3.Dot(to,from)};
            var dense=new List<Vector3>{road.Points[0]};
            for(int i=1;i<road.Points.Length;i++)
            {
                var a=road.Points[i-1];var b=road.Points[i];
                float ta=Vector3.Dot(a-end,from),tb=Vector3.Dot(b-end,from);
                if(Mathf.Max(ta,tb)>-BridgeSouthTaper-.5f)
                {
                    int n=Mathf.Max(1,Mathf.CeilToInt((b-a).magnitude/.75f));
                    for(int j=1;j<n;j++)dense.Add(Vector3.Lerp(a,b,(float)j/n));
                }
                dense.Add(b);
            }
            road.alignedRoute=dense.ToArray();
            var buffers=new[]{sidewalks,streets,lines,curbs};
            var vStarts=new int[buffers.Length];
#if UNITY_EDITOR
            var fStarts=new int[buffers.Length];
#endif
            for(int i=0;i<buffers.Length;i++)
            {
                vStarts[i]=buffers[i].Vertices.Count;
#if UNITY_EDITOR
                fStarts[i]=buffers[i].faces.Count;
#endif
            }
            ProfileRoad(road,sidewalks,streets,lines);
            // Perform the same fit for the actual colliders and their editor picking corners.
            for(int i=0;i<buffers.Length;i++)
            {
                var b=buffers[i];for(int j=vStarts[i];j<b.Vertices.Count;j++)b.Vertices[j]=fit.Warp(b.Vertices[j]);
#if UNITY_EDITOR
                for(int j=fStarts[i];j<b.faces.Count;j++)for(int k=0;k<b.faces[j].corners.Length;k++)b.faces[j].corners[k]=fit.Warp(b.faces[j].corners[k]);
#endif
            }
            road.laneAlignment=fit.Warp;
            return true;
        }
    }
}
