using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Tool=Panos.City.CityYardPlan.Tool;
using Item=Panos.City.CityYardPlan.Item;
using MaskLayer=Panos.City.CityGroundClearance.Layer;
using Stamp=Panos.City.CityGroundClearance.Stamp;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        public static void CheckYard()
        {
            void Check(bool ok,string detail){if(!ok)throw new InvalidOperationException("Yard: "+detail);}
            Check(Application.isBatchMode&&!File.Exists(YardPath),"require disposable batch project without a yard plan");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=FindFirstObjectByType<CityWorld>();
            var centre=new Vector3(3000,0,3500);
            city.ShowArea(centre,1);
            Check(EditorApplication.ExecuteMenuItem("pAnos/Кемерово/Конструктор дворов"),"menu");
            var editor=GetWindow<CityEditorWindow>();
            editor.world=city;
            var evidence=Path.GetFullPath("../work/YardQA");
            Directory.CreateDirectory(evidence);
            try
            {
                Check(editor.mode==Mode.Yard,"mode");
                foreach(var kind in new[]{"YardBalance","YardBars","YardSteps"})
                {
                    var model=city.Street.Resolve(kind);
                    var lod=model.GetComponent<LODGroup>().GetLODs();
                    var high=lod[0].renderers.Single();var low=lod[1].renderers.Single();
                    Check(high!=low&&high.sharedMaterials.All(m=>m)&&model.GetComponent<Collider>(),"playground "+kind);
                    var texture=editor.RenderCatalogModel(model,Quaternion.Euler(23,148,0),512);
                    File.WriteAllBytes(Path.Combine(evidence,kind+".png"),texture.EncodeToPNG());DestroyImmediate(texture);
                    Debug.Log("YARD_PLAY "+kind+" "+high.bounds+" "+model.GetComponents<Collider>().Length);
                }
                editor.singleKind="Park4K_PineSlim";
                var plant=editor.NextPlant(centre);
                Check(plant.Size==editor.NextPlant(centre).Size,"unstable preview");
                editor.plantSequence++;
                Check(plant.Size!=editor.NextPlant(centre).Size,"plant variation");
                editor.plantVariation=0;
                Check(editor.NextPlant(centre).stretch==Vector3.one,"exact placement");
                var tile=NewItem(Tool.Tile);
                tile.angle=28;tile.points.Add(centre);
                editor.yardDraft=tile;
                Undo.IncrementCurrentGroup();
                editor.CommitYard(false);
                var plan=editor.yardPlan;
                Check(plan&&plan.items.Count==1,"first tile");
                Undo.PerformUndo();Check(plan.items.Count==0,"undo");
                Undo.PerformRedo();Check(plan.items.Count==1,"redo");
                city.ShowArea(centre,1);
                var first=plan.items[0];
                var next=NewItem(Tool.Tile);next.length=3;next.width=3;
                var point=centre+first.Along*3.5f+Vector3.right*.1f;
                Check(plan.Snap(next,ref point,.5f)&&next.angle==28,"rotate & snap");
                var seam=first.Route()[1];
                Check(plan.Snap(next,ref seam,.5f)&&Vector3.Distance(point,seam)<.001f,"snap from edge");
                next.points.Add(point);
                Check(Vector3.Distance(next.Route()[0],first.Route()[1])<.001f,"tile seam");
                editor.yardDraft=next;editor.CommitYard(false);
                void Line(Tool tool,int offset,Action<Item> setup)
                {
                    var item=NewItem(tool);item.id=Guid.NewGuid().ToString("N");
                    var start=centre+Vector3.forward*offset;
                    item.points.Add(start-Vector3.right*5);item.points.Add(start+Vector3.right*5);
                    setup(item);Check(item.Valid(),"invalid test strip");plan.items.Add(item);
                }
                Line(Tool.Walk,8,i=>i.left=i.right=CityOverrides.CurbSpec.Preset(CityOverrides.CurbStyle.Beveled));
                Line(Tool.Road,15,i=>{i.points[1]+=Vector3.right*100;});
                Line(Tool.Curb,21,i=>{});
                for(int n=0;n<3;n++)Line(Tool.Fence,25+n*2,i=>i.fence=(CityYardPlan.Barrier)n);
                for(int n=0;n<5;n++)Line(Tool.Mark,33+n*4,i=>i.line=(CityYardPlan.Line)n);
                for(int n=0;n<13;n++)Line(Tool.Walk,-6-n*3,i=>i.finish=(CityYardPlan.Finish)n);
                Line(Tool.Walk,54,i=>{i.points.Add(i.points[1]+Vector3.forward*6);i.smoothing=3;});
                EditorUtility.SetDirty(plan);AssetDatabase.SaveAssetIfDirty(plan);
                AssetDatabase.ImportAsset(YardPath,ImportAssetOptions.ForceUpdate);
                Check(Resources.Load<CityYardPlan>(CityYardPlan.Resource).items.Count==27,"reload");
                city.Clear();city.ShowArea(centre,1);Physics.SyncTransforms();
                bool Hit(Vector3 pos,string label)=>Physics.RaycastAll(pos+Vector3.up*4,Vector3.down,5).Any(h=>h.collider.name=="Двор · "+label);
                Vector3 At(float z)=>centre+Vector3.forward*z;
                Check(Hit(centre,"Paint")&&Hit(point,"Paint"),"tiles");
                Check(Hit(At(8),"Walks")&&Hit(At(9.12f),"Curbs")&&Hit(At(21),"Curbs"),"walk/curb");
                Check(Hit(At(25),"Ограда"),"fence");
                Check(Hit(At(15)+Vector3.right*71.98f,"Roads")&&Hit(At(15)+Vector3.right*72.02f,"Roads"),"chunk seam");
                var preview=new CityGroundClearPreview();
                Stamp Mask(float z,MaskLayer l)=>new Stamp{center=new Vector2(centre.x,centre.z+z),radius=.7f,layers=l};
                var paint=Mask(33,MaskLayer.Markings);
                Check(preview.Measure(city,paint)>0,"marking preview");
                city.ApplyGroundClearanceAppend(new[]{Mask(0,MaskLayer.Paint),Mask(8,MaskLayer.Walks),Mask(15,MaskLayer.Roads),Mask(21,MaskLayer.Curbs),paint,Mask(25,MaskLayer.All)});
                Check(!Hit(centre,"Paint")&&!Hit(At(8),"Walks")&&!Hit(At(15),"Roads")&&!Hit(At(21),"Curbs"),"clear");
                Check(Hit(At(25),"Ограда")&&Hit(At(9.12f),"Curbs")&&Hit(point,"Paint")&&preview.Measure(city,paint)==0,"mask isolation");
                var chunk=city.LoadedChunk(city.CellAt(centre));
                foreach(var kind in new[]{"ParkWalkPaving","RoadKit/Sidewalk"})
                {
                    bool park=kind=="ParkWalkPaving";
                    float offset=park?64:70;
                    var module=chunk.SpawnProp(new CityOverrides.Prop{id=kind,kind=kind,scale=1,position=At(offset)-(park?Vector3.zero:Vector3.forward*2.5f)});
                    Physics.SyncTransforms();
                    bool Solid(float x)=>Physics.RaycastAll(At(offset)+Vector3.up*2+Vector3.right*x,Vector3.down,3).Any(h=>h.collider.transform.IsChildOf(module));
                    Check(Solid(0)&&Solid(1),"module before "+kind);
                    city.ApplyGroundClearanceAppend(new[]{Mask(offset,MaskLayer.Walks)});
                    Check(!Solid(0)&&Solid(1),"partial module "+kind);
                }
                Debug.Log("YARD_PASS 27 records, 13 finishes, 5 markings, 3 fences, 28 degree seam, streaming, undo, redo, picking, masks");
            }
            finally
            {
                editor.Close();city.Clear();
                if(File.Exists(YardPath))AssetDatabase.DeleteAsset(YardPath);
            }
        }
    }
}
