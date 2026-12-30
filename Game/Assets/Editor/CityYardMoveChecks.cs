using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Item=Panos.City.CityYardPlan.Item;
using Kind=Panos.City.CityYardPlan.Tool;
using Stamp=Panos.City.CityGroundClearance.Stamp;
using MoveMaskLayer=Panos.City.CityGroundClearance.Layer;
using Prop=Panos.City.CityOverrides.Prop;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        public static void CheckYardMove()
        {
            void Check(bool ok,string detail){if(!ok)throw new InvalidOperationException("Yard move: "+detail);}
            Check(Application.isBatchMode&&!File.Exists(YardPath),"require disposable batch project without a yard plan");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=FindFirstObjectByType<CityWorld>(); var start=new Vector3(3056,0,3500);
            var delta=new Vector3(31.375f,0,.8125f);
            var fromCell=city.CellAt(start);var toCell=city.CellAt(start+delta);
            Check(fromCell!=toCell&&city.HasCell(fromCell)&&city.HasCell(toCell),"adjacent test chunks");
            city.ShowArea(start,1);
            var e=GetWindow<CityEditorWindow>();e.world=city;e.SwitchCityMode(Mode.Yard);
            var masks=Resources.Load<CityGroundClearance>(CityGroundClearance.Resource);
            Check(masks,"mask asset");string priorMasks=JsonUtility.ToJson(masks);
            string masksPath=AssetDatabase.GetAssetPath(masks);byte[] masksFile=File.ReadAllBytes(masksPath);
            var plan=CreateInstance<CityYardPlan>();AssetDatabase.CreateAsset(plan,YardPath);
            e.yardPlan=plan;
            string[] ids=new string[6];
            bool Hit(Vector3 pos,string label)=>Physics.RaycastAll(pos+Vector3.up*4,Vector3.down,5).Any(h=>h.collider.name=="Двор · "+label);
            void Show(){city.ShowArea(start,1);Physics.SyncTransforms();}
            Vector3 At(int n)=>start+Vector3.forward*(n*12);
            var props=new System.Collections.Generic.List<Prop>();
            try
            {
                for(int n=0;n<6;n++)
                {
                    var item=NewItem((Kind)n);ids[n]=item.id="move-qa-"+n;
                    item.points.Add(At(n));item.color=new Color(.8f,.9f,.7f);item.angle=31;
                    item.repeat=2.75f;item.finish=CityYardPlan.Finish.Tan;
                    if(!item.Tile){item.points.Add(At(n)+new Vector3(4,0,0));item.points.Add(At(n)+new Vector3(8,0,3));item.smoothing=1;}
                    if(item.tool==Kind.Fence)item.fence=CityYardPlan.Barrier.Cross;
                    if(item.tool==Kind.Mark)item.line=CityYardPlan.Line.Double;
                    Check(item.CanPlace(out _),"fixture "+item.tool);plan.items.Add(item);
                }
                var maskTarget=At((int)Kind.Tile)+delta;
                var mask=new Stamp{center=new Vector2(maskTarget.x,maskTarget.z),radius=.47f,layers=MoveMaskLayer.Paint};
                masks.stamps.Add(mask);
                string withMask=JsonUtility.ToJson(masks);
                EditorUtility.SetDirty(plan);AssetDatabase.SaveAssetIfDirty(plan);
                city.Clear();Show();
                e.SetYardMoveMode(true);
                // At a shallow viewing angle a fence post projects well behind its actual footprint.
                var post=At((int)Kind.Fence);var eye=post+new Vector3(0,1.5f,-4);
                var sight=new Ray(city.transform.TransformPoint(eye),city.transform.TransformVector(post+Vector3.up*.62f-eye).normalized);
                var floor=e.GroundUnder(sight);
                Check(floor.HasValue&&e.PickYardMoveTarget(sight,floor.Value)?.id==ids[(int)Kind.Fence],"oblique fence post picking");
                for(int n=0;n<6;n++)
                {
                    var old=CopyItem(plan.items[n]);
                    string before=JsonUtility.ToJson(old);
                    var grab=YardCenter(old)+new Vector3(.31f,0,.17f);
                    Check(e.BeginYardMove(old,grab),"begin "+old.tool);
                    e.PreviewYardMove(grab+delta*.25f);e.PreviewYardMove(grab+delta);e.PreviewYardMove(grab+delta);
                    Check(JsonUtility.ToJson(plan.items[n])==before,"no writes during drag");
                    Check(e.EndYardMove(true),"drop "+old.tool+" "+e.yardNotice);
                    var expected=CopyItem(old);for(int i=0;i<expected.points.Count;i++)expected.points[i]+=delta;
                    Check(plan.items.Count==6&&JsonUtility.ToJson(plan.items[n])==JsonUtility.ToJson(expected),"all source settings and offsets retained");
                    if(old.Tile)
                    {
                        Vector3 edge=expected.points[0]+expected.Along*1.35f;
                        Check(!Hit(old.points[0],"Paint")&&!Hit(maskTarget,"Paint")&&Hit(edge,"Paint"),"old collider removal / destination mask / destination collider");
                        Undo.PerformUndo();Show();
                        Check(JsonUtility.ToJson(plan.items[n])==before&&Hit(old.points[0],"Paint")&&!Hit(edge,"Paint"),"Undo restores exact record and collision");
                        Undo.PerformRedo();Show();
                        Check(JsonUtility.ToJson(plan.items[n])==JsonUtility.ToJson(expected)&&!Hit(old.points[0],"Paint")&&Hit(edge,"Paint"),"Redo across chunks");
                    }
                    if(n==(int)Kind.Road)
                        Check(!Hit(old.points[0]+Vector3.right,"Roads")&&Hit(old.points[0]+delta+Vector3.right,"Roads"),"road collision streamed to new chunk");
                }
                // Failed, cancelled and zero-distance changes must not save anything.
                var tile=plan.items[(int)Kind.Tile];var pos=tile.points[0];
                var other=CopyItem(tile);other.id="overlap-guard";other.points[0]=pos+Vector3.right*12;plan.items.Add(other);
                EditorUtility.SetDirty(plan);AssetDatabase.SaveAssetIfDirty(plan);
                var stable=File.ReadAllBytes(YardPath);
                e.BeginYardMove(tile,pos);Check(!e.EndYardMove(true),"pure selection wrote");
                e.BeginYardMove(tile,pos);e.PreviewYardMove(pos+Vector3.right*5);Check(!e.EndYardMove(false),"cancel wrote");
                e.BeginYardMove(tile,pos);e.PreviewYardMove(other.points[0]);Check(!e.EndYardMove(true)&&!string.IsNullOrEmpty(e.yardNotice),"overlap guard");
                e.BeginYardMove(tile,pos);e.PreviewYardMove(new Vector3(900000,0,900000));Check(!e.EndYardMove(true),"outside guard");
                Check(stable.SequenceEqual(File.ReadAllBytes(YardPath))&&e.yardDraft.points[0]==pos,"invalid gesture changed stored plan or selected draft");
                Check(JsonUtility.ToJson(masks)==withMask,"mask records mutated");
                AssetDatabase.ImportAsset(YardPath,ImportAssetOptions.ForceUpdate);
                var reread=AssetDatabase.LoadAssetAtPath<CityYardPlan>(YardPath);
                Check(reread.items.Count==7&&reread.items.Take(6).Select(i=>i.id).SequenceEqual(ids)&&reread.items[(int)Kind.Tile].points[0]==pos,"save and reimport");
                city.Clear();Show();
                Check(!Hit(At((int)Kind.Tile),"Paint")&&!Hit(maskTarget,"Paint")&&Hit(pos+tile.Along*1.35f,"Paint"),"unload/reload");
                // The yard button opens existing permanent-object manipulation rather than Unity's temporary streamed Transform.
                e.snapNeighbors=e.snapProps=true;e.propTool=2;e.OpenYardPropMove();
                Check(e.mode==Mode.Objects&&e.propKind==null&&e.tool==0&&e.propTool==0&&!e.snapProps&&!e.snapNeighbors,"free prop mode");
                foreach(var kind in new[]{"YardBalance","Park4K_PineSlim"})
                {
                    var p=new Prop{id="move-qa-"+kind,kind=kind,scale=1,position=start};
                    props.Add(p);city.Street.props.Add(p);
                    var obj=city.LoadedChunk(fromCell).SpawnProp(p);
                    var identity=e.PlacedId(obj);Check(identity==p.id,"scene identity "+kind);
                    e.selectedProps.Clear();e.SelectPlaced(identity,false);
                    Check(e.SelectionProps().Contains(p),"select movable prop "+kind);
                }
                Debug.Log("YARD_MOVE_PASS 6/6 rigid translations; free offset; unchanged records until drop; rotated tile and smoothed paths; both chunk colliders; Undo/Redo; persistent mask; reload; cancel/overlap/bounds guards; tree and playground editable");
            }
            finally
            {
                foreach(var p in props)city.Street.props.Remove(p);
                JsonUtility.FromJsonOverwrite(priorMasks,masks);
                // Editor-wide Undo observers may have persisted the temporary test stamp.
                // Restore both the in-memory resource and the exact pre-test file.
                EditorUtility.SetDirty(masks);AssetDatabase.SaveAssetIfDirty(masks);
                e.Close();city.Clear();AssetDatabase.DeleteAsset(YardPath);
                if(!File.ReadAllBytes(masksPath).SequenceEqual(masksFile))
                {File.WriteAllBytes(masksPath,masksFile);AssetDatabase.ImportAsset(masksPath,ImportAssetOptions.ForceUpdate);}
            }
        }
    }
}
