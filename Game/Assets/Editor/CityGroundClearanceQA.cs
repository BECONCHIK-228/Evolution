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
