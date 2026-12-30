using System;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Stamp=Panos.City.CityGroundClearance.Stamp;
using Layer=Panos.City.CityGroundClearance.Layer;

namespace Panos.CityEditor
{
    // Test only in a disposable copy. The fixture and mask asset are restored even on failure.
    public static class CityGroundClearanceQA
    {
        static void Need(bool b,string m){if(!b)throw new InvalidOperationException(m);}
        static RaycastHit[] Hits(Vector3 p)=>Physics.RaycastAll(p+Vector3.up*1.6f,Vector3.down,2.4f);
        static bool Road(RaycastHit h)=>h.collider.name=="Дорожное полотно";
        static bool Walk(RaycastHit h)=>h.collider.name=="Тротуары и дорожки";
        static bool Curb(RaycastHit h)=>h.collider.name.StartsWith("Бордюр",StringComparison.Ordinal);
        static bool Paint(RaycastHit h)=>h.collider.name=="Ручное покрытие";
        static bool Ground(RaycastHit h)=>h.collider.name=="Рельеф";
        static bool Decal(RaycastHit h)=>h.collider.name=="Декаль";
        public static void CheckPark()
        {
            Need(Application.isBatchMode,"Batch only");
            var asset=Resources.Load<CityGroundClearance>(CityGroundClearance.Resource);
            Need(!asset||asset.stamps.Count==0,"Use empty disposable test copy");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            var p=new Vector3(906.77f,0,1656.40f);
            w.ShowArea(p,1);Physics.SyncTransforms();
            bool Park(Vector3 v)=>Hits(v).Any(h=>h.collider.name=="FriendshipPark_Surface_Collision");
            var preview=new CityGroundClearPreview();
            Stamp At(Vector3 v,Layer layer)=>new Stamp{center=new Vector2(v.x,v.z),layers=layer,radius=.25f};
            Need(Park(p)&&preview.Measure(w,At(p,Layer.Paint))>0,"Missing park lawn");
            w.ApplyGroundClearanceAppend(new[]{At(p,Layer.Curbs)});
            Need(Park(p)&&preview.Measure(w,At(p,Layer.Paint))>0,"Curb mask touched turf");
            var cut=At(p,Layer.Paint);
            cut.square=true;cut.width=1;cut.length=2;cut.rotation=62;
            w.ApplyGroundClearanceAppend(new[]{cut});
            Need(!Park(p)&&Hits(p).Any(Ground)&&preview.Measure(w,At(p,Layer.Paint))==0,"Lawn or collider remained");
            var next=new[]{Vector3.left,Vector3.right,Vector3.forward,Vector3.back}.Select(d=>p+d*2).First(v=>Park(v)&&preview.Measure(w,At(v,Layer.Paint))>0);
            w.ApplyGroundClearanceAppend(new[]{At(next,Layer.Paint)});
            Need(!Park(next)&&!Park(p),"Repeated park cut");
            w.Rebuild(w.CellAt(p));Physics.SyncTransforms();
            Need(Park(p)&&Park(next),"Restoring park collision failed");
            var edge=new Vector3(913.82f,0,1712.31f);
            bool Paved()=>Hits(edge).Any(h=>h.collider.name=="Yard5864_Paving");
            Need(Paved(),"Missing yard paving");
            w.ApplyGroundClearanceAppend(new[]{At(edge,Layer.All)});
            Need(!Paved()&&Hits(edge).Any(Ground),"Yard fragment remained");
            w.Rebuild(w.CellAt(edge));Physics.SyncTransforms();
            Need(Paved(),"Restoring yard paving failed");
            var walk=new Vector3(838.17f,0,1880.26f);
            var lawn=new Vector3(839.3467f,0,1883.5997f);
            var trail=new Vector3(840.15f,0,1888.12f);
            bool Trail(RaycastHit h)=>h.collider.name=="Грунтовые тропинки";
            Need(Hits(walk).Any(Walk)&&Hits(trail).Any(Trail),"Missing Aurora paths");
            var courtyard=new Stamp{center=new Vector2(839.3467f,1883.5997f),square=true,width=10,length=10,rotation=-28,layers=Layer.Walks};
            Need(preview.Measure(w,courtyard)>0,"Missing yard preview");
            w.ApplyGroundClearanceAppend(new[]{courtyard});
            Need(!Hits(walk).Any(Walk)&&!Hits(trail).Any(Trail)&&Hits(lawn).Any(Paint),"Walk layer isolation");
            w.ApplyGroundClearanceAppend(new[]{At(lawn,Layer.All)});
            Need(Hits(lawn).Any(Ground)&&!Hits(lawn).Any(Paint),"Remaining lawn");
            w.Rebuild(w.CellAt(walk));Physics.SyncTransforms();
            Need(Hits(walk).Any(Walk)&&Hits(trail).Any(Trail),"Restoring Aurora paths");
            var chunk=w.LoadedChunk(w.CellAt(lawn));
            var obj=new GameObject("Unknown future paving");
            obj.transform.SetParent(chunk.transform,false);
            obj.transform.position=lawn+Vector3.up*.29f;
            var mesh=new Mesh{vertices=new[]{Vector3.left,Vector3.forward,Vector3.right,Vector3.back},
                triangles=new[]{0,1,2,0,2,3}};
            try
            {
                obj.AddComponent<MeshFilter>().sharedMesh=mesh;
                obj.AddComponent<MeshRenderer>();
                var col=obj.AddComponent<MeshCollider>();
                col.sharedMesh=mesh;
                obj.AddComponent<CityGroundSurface>().layer=Layer.Walks;
                Physics.SyncTransforms();
                Need(Hits(lawn).Any(h=>h.collider==col),"Fixture missing");
                w.ApplyGroundClearanceAppend(new[]{At(lawn,Layer.Walks)});
                Need(!Hits(lawn).Any(h=>h.collider==col)&&Hits(lawn).Any(Paint),"Custom ground layer");
                Need(Hits(lawn+Vector3.left*.6f).Any(h=>h.collider==col),"Lost exterior of custom surface");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(obj);
                UnityEngine.Object.DestroyImmediate(mesh);
            }
            Debug.Log("CITY_GROUND_PARK_PASS separate layers, rectangle, repeat, restore");
        }
        public static void Check()
        {
            Need(Application.isBatchMode,"Batch only");EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();Need(w,"City missing");
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);int edges=net.edges.Count,nodes=net.nodes.Count;
            var protection=new Stamp{center=new Vector2(net.nodes[net.edges[net.start].a].point.x,net.nodes[net.edges[net.start].a].point.z),radius=10};
            Need(CityGroundClearance.RailsProtected(protection,net),"Native rail protection not active");
            CityGroundClearance existing=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
            Need(!existing||existing.stamps.Count==0,"Use empty disposable test copy");
            Vector3 p=Vector3.zero;CityChunk chunk=null;
            foreach(var at in new[]{new Vector3(3000,0,3500),new Vector3(3500,0,3000),new Vector3(4200,0,4200),new Vector3(2200,0,4200),new Vector3(-3500,0,3500)})
            {
                w.ShowArea(at,1);Physics.SyncTransforms();var z=w.LoadedChunk(w.CellAt(at));
                if(!z||z.GroundClearanceProtectedTerrain)continue;
                bool clean=true;
                for(int dx=-20;dx<=20;dx+=5)for(int dz=-20;dz<=20;dz+=5)
                {
                    var q=at+new Vector3(dx,0,dz);var hits=Hits(q);
                    if(!hits.Any(Ground)||hits.Any(h=>!Ground(h)))clean=false;
                }
                if(clean&&!CityGroundClearance.RailsProtected(new Stamp{center=new Vector2(at.x,at.z),radius=25},net))
                {p=at;chunk=z;break;}
            }
            Need(chunk,"No controlled flat fixture site found");
            var cell=chunk.Cell;var local=p-chunk.transform.position;
            var road=new CityOverrides.Road{id="manual-ground-clear-qa",cell=cell,flatCoordinates=true,width=8,
                points=new[]{local-Vector3.forward*20,local+Vector3.forward*20},
                profile=new CityOverrides.RoadProfile{lanes=2,left=2,right=2,curbs=true,markings=true,dashed=false,
                    leftCurb=CityOverrides.CurbSpec.Preset(CityOverrides.CurbStyle.Beveled),rightCurb=CityOverrides.CurbSpec.Preset(CityOverrides.CurbStyle.Granite)}};
            var surface=new CityOverrides.Surface{cell=cell,center=new Vector2(local.x,local.z),size=new Vector2(32,32),material=2};
            var decal=new CityOverrides.Prop{id="ground-clear-qa-decal",kind="@paint",position=p+Vector3.up*.16f,
                stretch=new Vector3(24,24,1),tilt=90,scale=1,tint=Color.red,floorTileMetres=.8f,floorOrigin=p,paintStyle=6};
            var edits=w.Edits;edits.roads.Add(road);edits.surfaces.Add(surface);edits.props.Add(decal);
            try
            {
                w.ReloadStreet();w.ShowArea(p,1);Physics.SyncTransforms();
                Need(Hits(p).Any(Road)&&Hits(p).Any(Paint)&&Hits(p).Any(Decal),"Fixture before brush missing road/paint/decal: "+p+" "+string.Join(",",Hits(p).Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));
                Vector3 curbPt=default,walkPt=default;
                for(float dx=3.6f;dx<6.2f;dx+=.025f)
                {
                    var q=p+Vector3.right*dx;
                    if(curbPt==default&&Hits(q).Any(Curb))curbPt=q;
                    if(walkPt==default&&Hits(q).Any(Walk))walkPt=q;
                }
                Need(curbPt!=default&&walkPt!=default,"Fixture missing physical curb/walk");
                var outer=p+Vector3.forward*14;
                Need(Hits(outer).Any(Road)&&Hits(outer).Any(Paint),"Fixture missing outside road");
                var curbOutside=curbPt+Vector3.forward*14;Need(Hits(curbOutside).Any(Curb),"Custom curb missing outside");
                Need(w.LoadedChunk(cell).TryRoadFace(Hits(curbOutside).First(Curb),out var beforeCurbRoad,out _)&&beforeCurbRoad.Id==road.id,"Initial custom curb not pickable");
                float pre=Time.realtimeSinceStartup;
                CityGroundClearanceEditor.Append(new[]{new Stamp{center=new Vector2(p.x,p.z),radius=9,layers=Layer.All}});
                float seconds=Time.realtimeSinceStartup-pre;Physics.SyncTransforms();
                void Cleared()
                {
                    var hits=Hits(p);Need(hits.Any(Ground)&&!hits.Any(Road)&&!hits.Any(Paint)&&!hits.Any(Decal),"Ghost road/paint/decal collision in mask or missing ground");
                    Need(!Hits(curbPt).Any(Curb)&&!Hits(walkPt).Any(Walk),"Ghost curb/walk collision");
                    Need(Hits(outer).Any(Road)&&Hits(outer).Any(Paint),"Outside geometry was deleted");
                    Need(Hits(p+new Vector3(7,0,7)).Any(Paint),"Circle cut outside its footprint");
                    Need(w.Edits.roads.Contains(road)&&net.edges.Count==edges&&net.nodes.Count==nodes,"Source route or graph changed");
                    var ch=w.LoadedChunk(cell);
                    var hit=Hits(outer).First(Road);
                    Need(ch.TryRoadFace(hit,out var picked,out var corners)&&picked.Id==road.id&&corners.Length>=3,"Road picking remap lost outside mask");
                    Need(ch.TryRoadFace(Hits(curbOutside).First(Curb),out var curbPick,out _)&&curbPick.Id==road.id,"Custom curb picking remap lost after mask");
                    var d=ch.Props[decal.id];var props=new MaterialPropertyBlock();d.GetComponent<MeshRenderer>().GetPropertyBlock(props);
                    Need(Mathf.Abs(props.GetFloat("_FloorTileMetres")-.8f)<.01f,"Floor texture repeat setting changed");
                }
                Cleared();
                Undo.PerformUndo();Physics.SyncTransforms();
                Need(AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath).stamps.Count==0&&Hits(p).Any(Road)&&Hits(curbPt).Any(Curb)&&Hits(p).Any(Decal),"Undo failed to restore real geometry");
                Undo.PerformRedo();Physics.SyncTransforms();Cleared();
                AssetDatabase.ImportAsset(CityGroundClearWindow.AssetPath,ImportAssetOptions.ForceUpdate);
                w.Rebuild(cell);Physics.SyncTransforms();Cleared();
                var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
                Need(asset.stamps.Count==1,"Saved mask did not reload");
                var squareCenter=p+new Vector3(7,0,7);
                CityGroundClearanceEditor.Append(new[]{new Stamp{center=new Vector2(squareCenter.x,squareCenter.z),radius=2,square=true,layers=Layer.Paint}});
                Need(!Hits(squareCenter+new Vector3(1.7f,0,1.7f)).Any(Paint),"Square paint mask did not cut its corner");
                Need(Hits(squareCenter+new Vector3(2.2f,0,2.2f)).Any(Paint),"Square erased outside");
                Undo.PerformUndo();Cleared();

                // Legacy and new shape semantics, including minimum 0.5m actual size.
                Need(new Stamp{radius=.5f,square=true}.Width==1&&new Stamp{radius=.25f}.Valid,"Legacy square or 0.5m circle changed");
                var center=p+new Vector3(10,0,-10);
                var rect=new Stamp{center=new Vector2(center.x,center.z),radius=.5f,square=true,width=2.4f,length=4.8f,rotation=37,layers=Layer.Paint};
                var poly=rect.Polygon();
                Need(rect.Valid&&Mathf.Abs(Vector2.Distance(poly[0],poly[1])-2.4f)<.001f&&Mathf.Abs(Vector2.Distance(poly[1],poly[2])-4.8f)<.001f,"Wrong preview rectangle dimensions");
                var direction=(poly[1]-poly[0]).normalized;
                Need(Mathf.Abs(Mathf.Atan2(direction.y,direction.x)*Mathf.Rad2Deg-37)<.02f,"Wrong preview orientation");
                var preview=new CityGroundClearPreview();
                int ghost=preview.Measure(w,rect);Need(ghost>0,"No actual selected-surface ghost");
                var chBefore=w.LoadedChunk(cell);
                var u=new Vector3(direction.x,0,direction.y);var v=new Vector3(-direction.y,0,direction.x);
                var inside=new List<Vector3>();var outside=new List<Vector3>();
                foreach(float x in new[]{-1.10f,0f,1.10f})foreach(float z in new[]{-2.25f,0f,2.25f})inside.Add(center+u*x+v*z);
                foreach(float q in new[]{-1f,1f}){outside.Add(center+u*(q*1.35f));outside.Add(center+v*(q*2.6f));}
                Need(inside.Concat(outside).All(q=>Hits(q).Any(Paint)),"Rotated rectangle fixture incomplete");
                CityGroundClearanceEditor.AppendDeferred(new[]{rect});
                Need(Hits(center).Any(Paint)&&CityGroundClearanceEditor.Awaiting.Count==1,"MouseUp did not defer heavy apply");
                CityGroundClearanceEditor.FlushAwaiting();
                Need(w.LoadedChunk(cell)==chBefore,"Incremental cut rebuilt unrelated tile");
                void RotatedCheck()
                {
                    Need(inside.All(q=>!Hits(q).Any(Paint))&&outside.All(q=>Hits(q).Any(Paint)),"Rotated preview/physical mask mismatch");
                    Cleared();
                }
                RotatedCheck();
                AssetDatabase.ImportAsset(CityGroundClearWindow.AssetPath,ImportAssetOptions.ForceUpdate);
                var saved=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
                Need(saved.stamps.Any(s=>s.square&&Mathf.Abs(s.rotation-37)<.01f&&Mathf.Abs(s.width-2.4f)<.01f&&Mathf.Abs(s.length-4.8f)<.01f),"Rotated dimensions not persisted");
                w.Rebuild(cell);Physics.SyncTransforms();RotatedCheck();
                Undo.PerformUndo();Physics.SyncTransforms();Need(Hits(center).Any(Paint),"Rotated undo did not restore");Cleared();

                var tiny=p+new Vector3(14,0,-12);
                Need(Hits(tiny).Any(Paint),"Missing tiny test fixture");
                CityGroundClearanceEditor.Append(new[]{new Stamp{center=new Vector2(tiny.x,tiny.z),radius=.25f,layers=Layer.Paint}});
                Need(!Hits(tiny+Vector3.right*.22f).Any(Paint)&&Hits(tiny+Vector3.right*.31f).Any(Paint),"Minimum circle diameter mismatch");
                Undo.PerformUndo();Physics.SyncTransforms();
                var tinyRect=p+new Vector3(14,0,12);
                var minRect=new Stamp{center=new Vector2(tinyRect.x,tinyRect.z),radius=.5f,square=true,width=.5f,length=.65f,rotation=-25,layers=Layer.Paint};
                Need(minRect.Valid,"Minimum rectangle invalid");
                CityGroundClearanceEditor.Append(new[]{minRect});
                Need(!Hits(tinyRect).Any(Paint)&&Hits(tinyRect+Vector3.right*.6f).Any(Paint),"Minimum rectangle size mismatch");
                Undo.PerformUndo();Cleared();
                Debug.Log($"CITY_GROUND_CLEAR_PREVIEW_PASS ghostFaces={ghost}, width=2.4 length=4.8 rotation37, 9 interior/4 exterior rays, 0.5m min circle and rectangle, deferred append and unchanged chunk, saved dimensions, Undo");
                Debug.Log($"CITY_GROUND_CLEAR_PASS {cell} {p} real road/walk/curb/decal cuts, outside geometry, source picking, circle+square, save+reimport, undo+redo, protected rail; paint rebuild {seconds:F3}s");
            }
            finally
            {
                var a=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
                if(a){a.stamps.Clear();if(!existing)AssetDatabase.DeleteAsset(CityGroundClearWindow.AssetPath);else{EditorUtility.SetDirty(a);AssetDatabase.SaveAssetIfDirty(a);}}
                edits.roads.Remove(road);edits.surfaces.Remove(surface);edits.props.Remove(decal);w.ReloadStreet();w.ShowArea(p,1);
            }
        }
    }
}
