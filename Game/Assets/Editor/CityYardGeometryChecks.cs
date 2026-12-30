using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Plan=Panos.City.CityYardPlan;
using Item=Panos.City.CityYardPlan.Item;
using Tool=Panos.City.CityYardPlan.Tool;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        public static void CheckYardGeometry()
        {
            void Check(bool success,string what)
            {if(!success)throw new InvalidOperationException("Yard geometry: "+what);}
            Check(Application.isBatchMode&&!File.Exists(YardPath),"require disposable batch project without authored yard plan");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=FindFirstObjectByType<CityWorld>();
            var plan=CreateInstance<Plan>();
            AssetDatabase.CreateAsset(plan,YardPath);
            var site=new Vector3(3000,0,3500);
            Vector3 P(float x,float z)=>site+new Vector3(x,0,z);
            Item Stroke(Tool kind,params Vector3[] pts)=>new Item{tool=kind,id=Guid.NewGuid().ToString("N"),points=new List<Vector3>(pts)};
            try
            {
                var rect=Stroke(Tool.Tile,P(0,0));rect.width=2;rect.length=20;rect.angle=28;
                plan.items.Add(rect);
                var tile=Stroke(Tool.Tile,P(0,0));tile.length=2;tile.width=2;
                var edge=site+rect.Along*6+rect.Across;
                var want=edge+rect.Across;
                Check(plan.Snap(tile,ref edge,.15f)&&Vector3.Distance(edge,want)<.003f&&tile.angle==28,"snap away from midpoint of long rotated edge");
                Check(!plan.OverlapsTile(tile,edge)&&plan.OverlapsTile(tile,edge-rect.Across*.2f),"seam vs interior overlap");
                tile.points[0]=edge;plan.items.Add(tile);
                var originalSeam=want-rect.Across;
                var third=Stroke(Tool.Tile,site);third.width=third.length=2;
                if(plan.Snap(third,ref originalSeam,.15f))
                    Check(!plan.OverlapsTile(third,originalSeam),"magnet must not propose occupied neighbour");
                Check(!plan.OverlapsTile(rect,rect.points[0]),"editing original does not collide with itself");
                plan.items.Clear();

                var step=Stroke(Tool.Walk,P(0,0),P(4,0),P(4,.3f),P(9,.3f));
                Check(step.CanPlace(out _),"offset step with parallel joins should remain valid");
                var folded=Stroke(Tool.Walk,P(0,0),P(4,0),P(4,.3f),P(0,.3f));
                Check(!folded.CanPlace(out _),"folded wide strip");
                var crossed=Stroke(Tool.Walk,P(0,0),P(8,8),P(0,8),P(8,0));crossed.width=.3f;
                Check(!crossed.CanPlace(out _),"proper self-intersection");
                var ring=Stroke(Tool.Walk,P(0,0),P(12,0),P(12,9),P(0,9),P(0,0));
                for(int pass=0;pass<=3;pass++)
                {
                    ring.smoothing=pass;
                    Check(ring.CanPlace(out var why),"closed contour "+pass+" "+why);
                    var path=ring.Route();
                    Check(Plan.Item.Closed(path)&&(Plan.Item.OffsetAt(path,0)-Plan.Item.OffsetAt(path,path.Length-1)).sqrMagnitude<1e-8f,"cyclic seam miter");
                }
                var deg=Stroke(Tool.Walk,P(0,0),P(0,0)+Vector3.up);
                Check(!deg.Valid(),"zero planar distance");
                var paint=Stroke(Tool.Mark,P(0,0),P(9,0));paint.line=Plan.Line.Parking;
                var bands=new List<Vector4>();
                CityYardLayout.EmitMarkBands(paint,0,9,(a,b,c,d)=>bands.Add(new Vector4(a,b,c,d)));
                Check(bands.Count>2,"parking stripes");
                for(int i=0;i<bands.Count;i++)for(int j=0;j<i;j++)
                {
                    var a=bands[i];var b=bands[j];
                    Check(Mathf.Min(a.y,b.y)<=Mathf.Max(a.x,b.x)+.0001f||Mathf.Min(a.w,b.w)<=Mathf.Max(a.z,b.z)+.0001f,"overlapping parking paint");
                }

                var walk=Stroke(Tool.Walk,P(0,12),P(6,12));
                walk.left=walk.right=CityOverrides.CurbSpec.Preset(CityOverrides.CurbStyle.Beveled);plan.items.Add(walk);
                var fence=Stroke(Tool.Fence,P(0,24),P(3,24),P(7,26),P(10,26));
                fence.smoothing=3;fence.spacing=2.4f;plan.items.Add(fence);
                var border=Stroke(Tool.Tile,P(71,36));border.length=2;plan.items.Add(border);
                EditorUtility.SetDirty(plan);AssetDatabase.SaveAssetIfDirty(plan);
                city.Clear();city.ShowArea(site,1);Physics.SyncTransforms();
                float Curb(float offset)
                {
                    var hits=Physics.RaycastAll(P(3,12+offset)+Vector3.up*2,Vector3.down,3);
                    Check(hits.Any(h=>h.collider.name=="Двор · Curbs"),"left/right bevel hit");
                    return hits.Where(h=>h.collider.name=="Двор · Curbs").Max(h=>h.point.y);
                }
                float ai=Curb(-1.01f),bi=Curb(1.01f),ao=Curb(-1.2f),bo=Curb(1.2f);
                Check(Mathf.Abs(ai-bi)<.002f&&Mathf.Abs(ao-bo)<.002f&&ao-ai>.02f,"mirrored bevel height");
                foreach(float sign in new[]{-1f,1f})
                {
                    // In the old cap the diagonal from low to outer high left
                    // the high part above it open to rays at the start of the curb.
                    var from=P(-.5f,12+sign*1.065f)+Vector3.up*(walk.level+.155f);
                    Check(Physics.RaycastAll(from,Vector3.right,.65f).Any(h=>h.collider.name=="Двор · Curbs"),"beveled head cap");
                }
                int Count(string name,Func<Vector3,Vector3,Vector3,bool> predicate,CityChunk ch)
                {
                    int count=0;
                    foreach(var f in ch.GetComponentsInChildren<MeshFilter>(true))
                    {
                        if(f.name!=name||!f.sharedMesh)continue;
                        var m=f.sharedMesh;var v=m.vertices;var t=m.triangles;
                        for(int i=0;i<t.Length;i+=3)
                            if(predicate(f.transform.TransformPoint(v[t[i]]),f.transform.TransformPoint(v[t[i+1]]),f.transform.TransformPoint(v[t[i+2]])))count++;
                    }
                    return count;
                }
                var home=city.LoadedChunk(city.CellAt(site));
                var adjacent=city.LoadedChunk(city.CellAt(P(74,36)));
                bool Boundary(Vector3 a,Vector3 b,Vector3 c)=>a.x==3072&&b.x==3072&&c.x==3072&&a.z>3534&&a.z<3538;
                Check(Count("Двор · Paint",Boundary,home)==2&&Count("Двор · Paint",Boundary,adjacent)==0,"single owner of vertical tile wall at x=3072");
                var fp=fence.Route();float fl=0;for(int i=1;i<fp.Length;i++)fl+=Vector3.Distance(fp[i-1],fp[i]);
                int totalPosts=Mathf.CeilToInt(fl/fence.spacing)+1;
                Check(Count("Двор · Ограда",(a,b,c)=>Mathf.Abs(a.y)<.001f&&Mathf.Abs(b.y)<.001f&&Mathf.Abs(c.y)<.001f,home)==2*totalPosts,"fence post count on smoothed curve");
                Debug.Log($"YARD_GEOMETRY_PASS long rotated seam, no overlaps, planar and closed paths, mirrored solid curb, no duplicate chunk face, parking paint, {totalPosts} posts");
            }
            finally
            {
                city.Clear();
                if(File.Exists(YardPath))AssetDatabase.DeleteAsset(YardPath);
            }
        }
    }
}
