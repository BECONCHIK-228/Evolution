using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Panos.City;
using U=UnityEngine.Object;

namespace Panos.CityEditor
{
    // Batch only: do not enter Play or close an artist's active editor.
    public static class Route10QA
    {
        const string Active="Evolution.Route10.QA.Play";
        static string Home=>Environment.GetEnvironmentVariable("ROUTE10_QA")??throw new InvalidOperationException("Set ROUTE10_QA");
        [Serializable] public class Probe{public string kind,id,name; public float x,y,z; public float radius=5;}
        [Serializable] public class CameraShot{public string name;public float x,y=1.3f,z,dx,dz,back=24,side=12,up=13;}
        [Serializable] public class ManualPoint { public int index; public float x,z; }
        [Serializable] public class ManualAlignment { public string source; public ManualPoint[] points,crossings; }
        [Serializable] public class Plan{public ManualAlignment manualAlignment;public int oldEdges=3,oldNodes=4;public bool closed=true,flatBridge,pairFinish;public float riverDepth=5.5f,riverWaterY=-2.35f;public int[] flatBridgeEdges;public BedCheck[] pairedBedChecks;public Probe[] probes;public BankSection[] bankSections;public Probe[] otherBridges;public Probe[] underFlyover;public Probe[] waterSeams;public RefinedRoad[] refinedRoads;public AccessPath[] accessPaths;public AlignedProp[] alignedPlatforms,pairedAligned;public Probe[] crossings;public int[] harmonizedBedEdges;public Probe[] allJunctionReferences;public Probe[] filletProbes,walkwayCells,roundedSignals;public MedSection[] medianSections,pairRoadSections;public Probe[] frontageWalkProbes,movedMedianPoles,joinedHighwayProbes,approachMaskProbes,rakitMedianProbes,globalMovedPoleProbes,nativeStopTopProbes;public Probe[] decorativeReferences;public AlignedProp[] relocatedDecorativeProps;public Probe[] decorativeJunctionProbes;public string expectedActiveGraphSHA;public float[] decorativeWireTerminals;public Probe[] fixtureChanges;public Probe[] roadContinuity;public CameraShot[] shots;public string citySha,sceneSha;}
        static Plan Spec()=>JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(Home,"plan.json")));
        static void Assert(bool q,string message){if(!q)throw new InvalidDataException(message);}
        static bool Fin(float f)=>!float.IsNaN(f)&&!float.IsInfinity(f);
        static void Test(string name, Action body)
        {
            try{body(); Debug.Log("ROUTE10_PASS "+name);}
            catch(Exception e){SessionState.SetInt(Active+".fails",SessionState.GetInt(Active+".fails",0)+1);Debug.LogError($"ROUTE10_FAIL {name}: {e}");}
        }
        static string Hash(string path){using var s=File.OpenRead(path);using var h=SHA256.Create();return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
        static void BatchOnly(){if(!Application.isBatchMode)throw new InvalidOperationException("Run the independent QA copy in batch mode only.");}
        static TramNetwork Network()=>Resources.Load<TramNetwork>(TramNetwork.Resource);
        static CityWorld Load()
        {
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=U.FindFirstObjectByType<CityWorld>();Assert(w,"World not found");return w;
        }
        static void Basic()
        {
            var s=Spec();Assert(Hash("Assets/Resources/Kemerovo/City.bytes")==s.citySha,"City.bytes changed");
            Assert(Hash(CityProject.ScenePath)==s.sceneSha,"Kemerovo scene changed");CityProject.Verify();CityEditorWindow.VerifyTram();
        }
        // Infrastructure is audited on the two original directed loops, rather than
        // on whatever user-selected turnouts happen to be active today.
        static int NativeNext(TramNetwork net,int node,int route)
        {
            int a=net.Out(node),b=net.Out(node,true);
            if(a>=0&&net.edges[a].route==route)return a;
            if(b>=0&&net.edges[b].route==route)return b;
            return -1;
        }
        static List<int> Chain(TramNetwork net,int start)
        {
            var order=new List<int>();var seen=new HashSet<int>();int e=start,route=net.edges[start].route;
            while(e>=0&&seen.Add(e)){order.Add(e);e=NativeNext(net,net.edges[e].b,route);}
            if(Spec().closed)Assert(e==start,"Route 10 does not close back at the first edge");return order;
        }
        static void ConfiguredSwitchDefaults()
        {
            var net=Network();
            var switches=new[]{(node:2407,primary:2384,alternative:2385,route:TramNetwork.KemerovoRoute),
                (node:2834,primary:2766,alternative:2813,route:TramNetwork.SouthernCounterLoop)};
            Assert(net.nodes.Select((n,i)=>(n,i)).Where(v=>v.n.configuredSwitchDefault).Select(v=>v.i).SequenceEqual(switches.Select(v=>v.node)),
                "Configured switch defaults must apply only to the two requested junctions");
            foreach(var s in switches)
            {
                Assert(net.Out(s.node)==s.primary&&net.Out(s.node,true)==s.alternative&&net.nodes[s.node].second&&net.Next(s.node)==s.alternative,
                    "Incorrect authored switch default "+s.node);
                var clone=U.Instantiate(net);
                try
                {
                    TramDriver.SelectNativeRoute(clone,s.route);
                    Assert(clone.Next(s.node)==s.primary,"Native approach selection was lost");
                    TramDriver.RestoreConfiguredSwitchDefaults(clone,net);
                    Assert(clone.Next(s.node)==s.alternative,"Boarding erased a configured switch default");
                    // Pick a native incoming edge more than one tram length before this
                    // junction. Exercise exactly the A/D operation used in the live driver.
                    var curves=clone.Bake();
                    int edge=clone.edges.FindIndex(e=>e.b==s.node&&e.route==s.route);
                    Assert(edge>=0,"Missing incoming switch approach");
                    float dist=curves[edge].Length;
                    while(dist<35)
                    {
                        int prev=clone.edges.FindIndex(e=>e.b==clone.edges[edge].a&&e.route==s.route);
                        Assert(prev>=0&&prev!=edge,"Cannot place tram before switch");
                        edge=prev;dist+=curves[edge].Length;
                    }
                    var j=new TramJourney(clone,edge);
                    Assert(j.SwitchAhead(out float ahead)==s.node&&!j.Locked(s.node),"Requested switch not ahead or already locked");
                    var first=j.curves[s.primary];var second=j.curves[s.alternative];
                    bool alternativeRight=Vector3.Dot(Vector3.Cross(Vector3.up,first.Direction(0)),second.At(6)-first.At(6))>=0;
                    Assert(j.Choose(s.node,alternativeRight)&&clone.Next(s.node)==s.alternative,"A/D could not choose the alternative");
                    Assert(j.Choose(s.node,!alternativeRight)&&clone.Next(s.node)==s.primary,"A/D could not return to native route");
                    j.Advance(ahead+.05f);
                    Assert(j.Current==s.primary&&j.Locked(s.node)&&!j.Choose(s.node,alternativeRight),"Native passage or occupied switch lock failed");
                    Assert(net.Next(s.node)==s.alternative,"Driving changed the persistent asset's default");
                }
                finally{U.DestroyImmediate(clone);}
            }
            // With both configured exits active, the train has a different but
            // continuous circuit through both loops and the ten connecting curves.
            var combined=U.Instantiate(net);
            try
            {
                const int start=2385;
                var j=new TramJourney(combined,start);var order=new List<int>();var seen=new HashSet<int>();int e=start;
                while(e>=0&&seen.Add(e)){order.Add(e);e=combined.Next(combined.edges[e].b);}
                Assert(e==start&&order.Contains(2813)&&order.Count(i=>combined.edges[i].route==0)==10,"Configured combined route did not close");
                Assert(order.Any(i=>combined.edges[i].route==TramNetwork.KemerovoRoute)&&order.Any(i=>combined.edges[i].route==TramNetwork.SouthernCounterLoop),"Combined route skipped one loop");
                double length=order.Sum(i=>(double)j.curves[i].Length);var begin=j.Behind(0);int first=j.Current;float nose=j.nose;
                double left=length;while(left>.0001){float step=(float)Math.Min(100,left);j.Advance(step);Assert(Math.Abs(j.LastMove-step)<.02f,"Configured route stalled");left-=step;}
                Assert(j.Current==first&&Math.Abs(j.nose-nose)<.06f&&Vector3.Distance(begin,j.Behind(0))<.08f,"Configured circuit did not return to its starting point");
                Debug.Log($"ROUTE10_SWITCH_DEFAULTS PASS nodes=2407,2834 exits=2385,2813 links=10 edges={order.Count} circuitMetres={length:F2} manualBothDirections=True independentRoutes=True");
            }
            finally{U.DestroyImmediate(combined);}
        }
        public static void CheckConfiguredSwitchDefaults()
        {
            BatchOnly();ConfiguredSwitchDefaults();
        }
        static void Graph()
        {
            var s=Spec();var net=Network();Assert(net&&net.edges.Count>s.oldEdges&&net.nodes.Count>s.oldNodes,"Missing installed route");
            Assert(net.start>=s.oldEdges&&net.start<net.edges.Count,"T key is not set to Route 10");
            var curves=net.Bake();var order=Chain(net,net.start);
            Assert(order.Count==net.edges.Count(e=>e.route==TramNetwork.KemerovoRoute)&&order.All(i=>net.edges[i].route==TramNetwork.KemerovoRoute),"Disconnected, skipped or duplicate directed edge");
            var edgeIds=new HashSet<(int,int)>();int seams=0;float maxJump=0,maxTurn=0;
            for(int i=0;i<order.Count;i++)
            {
                int k=order[i];var e=net.edges[k];Assert(k>=s.oldEdges&&e.a!=e.b&&edgeIds.Add((e.a,e.b)),"Invalid/duplicate edge "+k);
                var c=curves[k];Assert(Fin(c.Length)&&c.Length>.1f&&Fin(c.grade),"Invalid baked curve "+k);
                if(i==order.Count-1&&!s.closed)break;
                int next=order[(i+1)%order.Count];var d=curves[next];Assert(e.b==net.edges[next].a,"Unjoined IDs");
                var py=c.At(c.Length)+Vector3.up*e.RailHeight;var qy=d.At(0)+Vector3.up*net.edges[next].RailHeight;
                maxJump=Math.Max(maxJump,Vector3.Distance(py,qy));maxTurn=Math.Max(maxTurn,Vector3.Angle(c.Direction(c.Length),d.Direction(0)));seams++;
            }
            Assert(maxJump<.02f,"Rail head gap "+maxJump);
            Debug.Log($"ROUTE10_GRAPH edges={order.Count} seams={seams} metres={order.Sum(k=>curves[k].Length):F2} maxSeam={maxJump:F4} maxYaw={maxTurn:F2}° start={net.start} closed={s.closed}");
        }
        readonly struct Sample{public readonly Vector3 p;public readonly int k;public Sample(Vector3 p,int k){this.p=p;this.k=k;}}
        static void Physical()=>Physical(false);
        public static void CheckRoadAndObjects(){BatchOnly();Physical(true);}
        // The historical OSM guide at this one point was already 3.937m from the
        // owner's approved cbb8f12 native alignment. The local paired straightening
        // deliberately preserves that manual alignment rather than bending back to
        // an old map point. Guard the exact original native cubic, not only the
        // larger guide tolerance. Its four control displacements bound the entire
        // curve deviation at equal t by convexity of the Bezier control weights.
        static bool ManualGuideAt4489(Probe p,TramNetwork n,int nearest,float distance){
            if(p.kind!="rail"||p.id!=""||p.name!="local-source part 1"||
                Mathf.Abs(p.x+2799.459f)>.001f||Mathf.Abs(p.z+4488.688f)>.001f||
                Mathf.Abs(p.y)>.001f||Mathf.Abs(p.radius-4f)>.001f||nearest!=2369||distance>4.16f)return false;
            var e=n.edges[nearest];if(e.a!=2392||e.b!=2393||e.route!=TramNetwork.KemerovoRoute)return false;
            var a=n.nodes[e.a].point;var b=n.nodes[e.b].point;
            var current=new[]{a,a+e.from,b+e.to,b};
            var approved=new[]{new Vector3(-2803.4783f,.1f,-4481.1797f),new Vector3(-2803.5075f,.1f,-4485.7337f),
                new Vector3(-2803.3394f,.1f,-4489.3929f),new Vector3(-2803.3296f,.1f,-4493.947f)};
            float maxControlShift=0;for(int j=0;j<4;j++)maxControlShift=Mathf.Max(maxControlShift,Vector3.Distance(current[j],approved[j]));
            if(maxControlShift>.20f||current.Where((v,j)=>Mathf.Abs(v.y-approved[j].y)>.0001f).Any())return false;
            Debug.Log($"ROUTE10_REFERENCE_MANUAL_GUIDE point=({p.x:F3},{p.z:F3}) edge={nearest} sourceGuideRadius={p.radius:F2} previousManualGuideDistance=3.937 currentDistance={distance:F3} maxControlShiftFromCbb8f12={maxControlShift:F4} reason=approved local paired corridor S-smoothing");
            return true;
        }
        static void Physical(bool roadOnly)
        {
            var w=Load();var s=Spec();var n=Network();var c=n.Bake();var order=roadOnly?new List<int>():Chain(n,n.start);
            var samples=new List<Sample>();
            foreach(int k in order){var a=c[k];int count=Mathf.Max(1,Mathf.CeilToInt(a.Length/10f));for(int j=0;j<count;j++)samples.Add(new Sample(a.At(a.Length*j/count),k));}
            var byCell=samples.GroupBy(q=>w.CellAt(q.p)).ToDictionary(g=>g.Key,g=>g.ToList());
            var plan=(s.probes??Array.Empty<Probe>()).Where(p=>!roadOnly||p.kind!="rail").ToArray();var probes=plan.GroupBy(q=>w.CellAt(new Vector3(q.x,0,q.z))).ToDictionary(g=>g.Key,g=>g.ToArray());
            int colliderHits=0, road=0,props=0,clip=0,deck=0,noGround=0,noRoad=0,noProps=0,noReference=0,manualGuideExceptions=0;float maxRef=0;
            int lights=0,unseated=0;float maxLampGap=0; var bad=new List<string>();
            void Bad(string x){if(bad.Count<14)bad.Add(x);}
            var refProbe=plan.Where(q=>q.kind=="rail").ToArray();
            foreach(var k in byCell.Keys.Union(probes.Keys))
            {
                var center=new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024);w.ShowArea(center,1);Physics.SyncTransforms();
                if(byCell.TryGetValue(k,out var part))foreach(var t in part)
                {
                    if(!w.HasCell(w.CellAt(t.p))){noGround++;Bad("off map "+t.p);continue;}
                    var chunk=w.LoadedChunk(w.CellAt(t.p));if(chunk==null){noGround++;continue;}
                    var lp=t.p-chunk.transform.position;
                    foreach(var h in chunk.Houses)
                    {
                        if(h.Model)continue; // Native outline is replaced, not rotated to match the FBX. Query actual instantiated colliders below.
                        var edit=w.Edits.buildings.Find(o=>o.id==h.Id);
                        var v=Quaternion.Euler(0,-(edit?.rotationY??0),0)*(lp-h.Pivot-(edit?.offset??Vector3.zero));
                        if(v.y>h.Height+3||v.y< -4)continue;
                        if(h.Contains(new Vector2(v.x,v.z))){clip++;Bad("building "+h.Id+" edge "+t.k+" "+t.p);break;}
                    }
                    float head=n.edges[t.k].RailHeight;
                    var lo=t.p+Vector3.up*(head+1.32f);var hi=t.p+Vector3.up*(head+2.10f);
                    bool House(Collider col){if(col.name=="Фасады"||col.name=="Крыши")return true;
                        for(var v=col.transform;v;v=v.parent)if(v.name.StartsWith("Дом ",StringComparison.Ordinal))return true;return false;}
                    var colliders=Physics.OverlapCapsule(lo,hi,1.22f,~0,QueryTriggerInteraction.Ignore);
                    foreach(var col in colliders)if(House(col)){colliderHits++;Bad("cart/building collider "+col.name+" edge "+t.k+" "+t.p);break;}
                    if(!Physics.Raycast(t.p+Vector3.up*4,Vector3.down,out _,12)){noGround++;Bad("no ground "+t.p);}
                    deck++;
                }
                if(probes.TryGetValue(k,out var checks))foreach(var p in checks)
                {
                    var q=new Vector3(p.x,0,p.z);
                    if(p.kind=="rail")
                    {
                        // Compare against only nearby baked samples, then refine nearest point using actual baked segments.
                        float best=9999;int nearest=-1;var nearby=new HashSet<int>();
                        foreach(var bk in new[]{k,k+Vector2Int.left,k+Vector2Int.right,k+Vector2Int.up,k+Vector2Int.down,
                            k+new Vector2Int(1,1),k+new Vector2Int(-1,-1),k+new Vector2Int(1,-1),k+new Vector2Int(-1,1)})
                            if(byCell.TryGetValue(bk,out var ls))foreach(var t in ls)if((t.p-q).sqrMagnitude<35*35)nearby.Add(t.k);
                        foreach(var e in nearby){var cp=c[e].points;for(int z=1;z<cp.Length;z++){
                            var a=cp[z-1];var v=cp[z]-a;a.y=0;v.y=0;float f=Mathf.Clamp01(Vector3.Dot(q-a,v)/Mathf.Max(.000001f,v.sqrMagnitude));
                            float delta=Vector3.Distance(q,a+f*v);if(delta<best){best=delta;nearest=e;}}}
                        if(best>p.radius){if(ManualGuideAt4489(p,n,nearest,best))manualGuideExceptions++;else{noReference++;Bad("reference "+p.name+" Δ="+best.ToString("F1")+" "+q);}}maxRef=Mathf.Max(maxRef,best);
                    }
                    else if(p.kind=="road")
                    {
                        // The independent probe is inside an actual automotive lane. Do not count terrain/sidewalks as road.
                        bool P(Vector3 x)=>Physics.RaycastAll(x+Vector3.up*13,Vector3.down,23).Any(h=>Hroad(w,h));
                        bool hit=P(q);if(!hit&&p.radius>0){float r=Mathf.Min(1.7f,p.radius);hit=P(q+new Vector3(r,0,0))||P(q+new Vector3(-r,0,0))||P(q+new Vector3(0,0,r))||P(q+new Vector3(0,0,-r));}
                        if(!hit){noRoad++;Bad("no car surface "+p.name+" "+q);}road++;
                    }
                    else if(p.kind=="prop"||p.kind=="lamp")
                    {
                        var ch=w.LoadedChunk(k);Transform t=null;bool ok=ch&&ch.Props.TryGetValue(p.id,out t)&&t&&Vector3.Distance(t.position,q+Vector3.up*p.y)<.2f&&t.GetComponentsInChildren<Renderer>(true).Length>0;
                        if(!ok){noProps++;Bad("missing "+p.name+" "+q);}props++;
                        if(p.kind=="lamp"&&ok){
                            lights++;float baseY=t.position.y;
                            var hits=Physics.RaycastAll(new Vector3(p.x,baseY+.08f,p.z),Vector3.down,12)
                                .Where(h=>!h.transform.IsChildOf(t)).OrderByDescending(h=>h.point.y).ToArray();
                            float gap=hits.Length==0?999f:baseY-hits[0].point.y;
                            maxLampGap=Mathf.Max(maxLampGap,gap);
                            if(gap>.10f){unseated++;Bad("floating lamp "+p.id+" "+q+" gap="+gap);}
                        }
                    }
                }
            }
            Debug.Log($"ROUTE10_PHYS checkedGround={deck} missingGround={noGround} insideStockBuilding={clip} vehicleBuildingCollision={colliderHits} carRoadProbes={road} missingRoad={noRoad} props={props} missingProps={noProps} lights={lights} unseated={unseated} maxLampGap={maxLampGap:F3} geometryReferences={refProbe.Length} outsideTolerance={noReference} manualGuideExceptions={manualGuideExceptions} maxReferenceM={maxRef:F2}");
            w.Clear();Assert(clip+colliderHits+noGround+noRoad+noProps+noReference+unseated==0,string.Join("; ",bad));
            Assert((roadOnly||refProbe.Length>0)&&road>0&&props>0,"Validation plan is missing coverage for some layers");
        }
        static bool Hroad(CityWorld w,RaycastHit hit)
        {
            var c=hit.collider;
            if(c.name=="Дорожное полотно"||c.name=="Road"||c.name.StartsWith("Асфальт",StringComparison.Ordinal))return true;
            if(c.name=="Поверхность")for(var t=c.transform.parent;t;t=t.parent)if(t.name.Contains("RoadLane")||t.name.Contains("Road2")||t.name.Contains("Road3"))return true;
            if(c.name=="Ручное покрытие"&&!w.IsSoil(c)&&c.sharedMaterial&&c.sharedMaterial.name.Contains("Asphalt"))return true;
            return false;
        }
        static void Bridges()
        {
            var w=Load();bool Deck(float x,float z,float y){var q=new Vector3(x,y+12,z);w.ShowArea(q,1);Physics.SyncTransforms();
                return Physics.RaycastAll(q,Vector3.down,24).Any(h=>h.collider.name.Contains("мостовые настилы")&&Mathf.Abs(h.point.y-y)<.09f);}
            Assert(Deck(-1873.131f,-1953.758f,Spec().flatBridge ? .092f : 6.492f),"Missing deck on Kuznetskiy bridge");
            Assert(Deck(-1605.181f,-1520.381f,5.7382f),"Missing elevated deck at Logovoe");
            var point=new Vector3(-1633.5f,1f,-1534); var supports=Physics.RaycastAll(point+Vector3.up*10,Vector3.down,20);
            var road=supports.Where(h=>Hroad(w,h)).OrderBy(h=>h.point.y).ToArray();
            var ceiling=Physics.RaycastAll(new Vector3(point.x,.8f,point.z),Vector3.up,12).Where(h=>h.collider.name.Contains("мостовые настилы")).ToArray();
            Assert(road.Length>0,"No driveable road under flyover");
            Assert(ceiling.Length>0,"No underside over Logovoe at planned crossing");
            float gap=ceiling.Min(h=>h.point.y)-road[0].point.y;
            Assert(gap>4.5f,"Insufficient underpass clearance: "+gap);
            Debug.Log($"ROUTE10_BRIDGES 2 decks physical; highway vertical clearance={gap:F3}m");
        }
        [Serializable] public class WireLine{public Vector3 a,b;public int legacy;}
        [Serializable] public class WireTile{public int x,z;public WireLine[] lines;public WireSupport[] supports;}
        [Serializable] public class WireSupport{public int legacy;public Vector3 left,right;public bool pair,bridge;}
        [Serializable] public class WireLayout{public int version;public WireTile[] tiles;}
        static void Wire()
        {
            var w=Load();var r=Resources.Load<TextAsset>("Kemerovo/Route10ContactWires");Assert(r,"Missing wire resource");
            var spec=JsonUtility.FromJson<WireLayout>(r.text);var cells=new Dictionary<Vector2Int,List<WireLine>>();
            Vector2Int Key(Vector3 p)=>new(Mathf.FloorToInt(p.x/20),Mathf.FloorToInt(p.z/20));
            int lines=0,poles=0,wireTiles=0,meshVerts=0,checks=0;float maxPlan=0,minH=100,maxH=0;
            foreach(var tile in spec.tiles){var cell=new Vector2Int(tile.x,tile.z);int num=0,arms=0;
                Assert(CityChunk.Route10ContactTileCounts(cell,out num,out arms)&&num==tile.lines.Length,"Invalid chunk counts "+cell);
                lines+=num;poles+=arms;
                w.ShowArea(new Vector3((tile.x+.5f)*1024,0,(tile.z+.5f)*1024),1);var ch=w.LoadedChunk(cell);
                var f=ch.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(n=>n.name=="Трамвай №10 · контактные провода");
                if(f!=null){Assert(f.sharedMesh&&f.sharedMesh.vertexCount>0,"Empty streamed wire mesh "+cell);wireTiles++;meshVerts+=f.sharedMesh.vertexCount;}
                if(tile.lines.Any(x=>x.legacy==0))Assert(f,"Missing native conductors on tile "+cell);
                if(tile.supports!=null&&tile.supports.Any(a=>a.legacy==0||a.legacy==2))Assert(ch.GetComponentsInChildren<MeshFilter>(true).Any(m=>m.name=="Трамвай №10 · опоры контактной сети"&&m.sharedMesh.vertexCount>0),"Missing native support structures "+cell);
                foreach(var line in tile.lines){var k=Key((line.a+line.b)*.5f);if(!cells.TryGetValue(k,out var ls))cells[k]=ls=new();ls.Add(line);}
            }
            var nt=Network();var curves=nt.Bake();foreach(int ei in Chain(nt,nt.start)){var cv=curves[ei];int n=Mathf.Max(1,Mathf.CeilToInt(cv.Length/6));
                for(int s=0;s<n;s++){var p=cv.At(cv.Length*s/n);var k=Key(p);float best=float.MaxValue,y=0;
                   for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){if(!cells.TryGetValue(k+new Vector2Int(i,j),out var ls))continue;
                     foreach(var line in ls){var d=line.b-line.a;var t=Mathf.Clamp01(((p.x-line.a.x)*d.x+(p.z-line.a.z)*d.z)/Mathf.Max(.000001f,d.x*d.x+d.z*d.z));var v=line.a+t*d;var h=(v.x-p.x)*(v.x-p.x)+(v.z-p.z)*(v.z-p.z);
                       if(h<best){best=h;y=v.y-p.y;}}}
                   if(best>.45f*.45f)Debug.Log($"ROUTE10_CONTACT_OUTLIER edge={ei} pos={p:F2} offset={Mathf.Sqrt(best):F3}");maxPlan=Mathf.Max(maxPlan,Mathf.Sqrt(best));minH=Mathf.Min(y,minH);maxH=Mathf.Max(y,maxH);checks++;
                }
            }
            Debug.Log($"ROUTE10_CONTACT wireSegments={lines} sourceCells={spec.tiles.Length} displayedMeshTiles={wireTiles} nativeSupportStations={poles} vertices={meshVerts} samples={checks} maxHorizontalDeviation={maxPlan:F3}m wireAboveRailBase={minH:F3}..{maxH:F3}m");
            Assert(lines>5000&&wireTiles>0&&poles>0&&maxPlan<.45f&&minH>5.28f&&maxH<6.12f,"Contact coverage/height failure");
        }
        static void BridgePaths()
        {
            var w=Load();int road=0,walk=0;
            foreach(var p in Spec().probes.Where(v=>v.kind=="bridgeRoad"||v.kind=="bridgeWalk")){
                var q=new Vector3(p.x,p.y+5,p.z);w.ShowArea(q,1);Physics.SyncTransforms();
                var hits=Physics.RaycastAll(q,Vector3.down,12);
                bool walkable(RaycastHit h)=>h.collider.name.Contains("Тротуар")||h.collider.name.Contains("дорожки");
                bool ok=hits.Any(h=>(p.kind=="bridgeRoad"?Hroad(w,h):walkable(h))&&Mathf.Abs(h.point.y-p.y)<.13f);
                Assert(ok,$"Missing elevated road/walk {p.name} XZ={p.x},{p.z} expectedY={p.y:F2}; hits={string.Join(",",hits.Select(x=>x.collider.name+"@"+x.point.y.ToString("F2")))}");
                if(p.kind=="bridgeRoad")road++;else walk++;
            }
            Debug.Log($"ROUTE10_BRIDGE_PATHS road deck/approach and original foot/stair colliders physically verified: road={road} pedestrian={walk}");Assert(road>=6&&walk>=3,"No bridge probes");
        }
        static void CPU()
        {
            var n=Network();var sw=System.Diagnostics.Stopwatch.StartNew();var c=n.Bake();double bake=sw.Elapsed.TotalMilliseconds;
            sw.Restart();using var v=new TramVisual(n,c);double mesh=sw.Elapsed.TotalMilliseconds;var j=new TramJourney(n,n.start);
            sw.Restart();for(int i=0;i<3000;i++)j.Advance(10);sw.Stop();Debug.Log($"ROUTE10_TIMINGS Unity Editor batch CPU-only, no FPS: Bake={bake:F2}ms; new TramVisual={mesh:F2}ms; 3000 Advance calls={sw.Elapsed.TotalMilliseconds:F2}ms");
        }
        [Serializable] public class BankSection{public float offset;public Probe[] rows;}
        [Serializable] public class RefinedRoad{public string id,name;public int[] cell;public float width;public int lanes;}
        static CityChunk Cell(CityWorld w,Vector3 p){w.ShowArea(p,1);Physics.SyncTransforms();var c=w.LoadedChunk(w.CellAt(p));Assert(c,"missing city chunk at "+p);return c;}
        static float Ground(Vector3 p){
            var hits=Physics.RaycastAll(new Vector3(p.x,12,p.z),Vector3.down,24).Where(h=>h.collider.name=="Рельеф").ToArray();
            Assert(hits.Length>0,"Missing physical terrain "+p);return hits.Max(h=>h.point.y);
        }
        static float WaterAt(CityChunk c,Vector3 p){
            var m=c.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(n=>n.name=="Томь · вода");
            if(!m||!m.sharedMesh)return float.PositiveInfinity;
            var v=m.sharedMesh.vertices;var indices=m.sharedMesh.triangles;
            var q=m.transform.InverseTransformPoint(p);
            for(int i=0;i<indices.Length;i+=3){
                var a=v[indices[i]];var b=v[indices[i+1]];var d=v[indices[i+2]];
                float D=(b.z-d.z)*(a.x-d.x)+(d.x-b.x)*(a.z-d.z);
                if(Mathf.Abs(D)<.001f)continue;
                float u=((b.z-d.z)*(q.x-d.x)+(d.x-b.x)*(q.z-d.z))/D;
                float t=((d.z-a.z)*(q.x-d.x)+(a.x-d.x)*(q.z-d.z))/D;
                if(u>=-.00001f&&t>=-.00001f&&u+t<=1.00001f)
                    return m.transform.TransformPoint(u*a+t*b+(1-u-t)*d).y;
            }
            return float.PositiveInfinity;
        }
        static void TomBanks(){
            var w=Load();var spec=Spec();int dry=0,wet=0,slopes=0,water=0,wetSeams=0;float low=100,high=-100,maxStep=0;var bad=new List<string>();
            foreach(var section in spec.bankSections??Array.Empty<BankSection>()){
                foreach(var p in section.rows){
                    var q=new Vector3(p.x,0,p.z);var c=Cell(w,q);float g=Ground(q),s=p.y;
                    void Require(bool ok,string reason){if(!ok)bad.Add($"{reason} at {q:F2}; input shoreline distance={s:F1}; actual ground={g:F2}");}
                    if(s>3){
                        dry++;
                        if(Route10DryBankPassageExpectation.TryExpectedGround(q,out float localCut))
                        {Require(Mathf.Abs(g-localCut)<.04f,$"mapped underpass excavation wrong (expected {localCut:F3}m)");}
                        else Require(Mathf.Abs(g)<.16f,"dry bank unnecessarily lowered");
                    }
                    else if(s< -12){wet++;Require(Mathf.Abs(g+spec.riverDepth)<.18f,"riverbed wrong level");}
                    else if(s< -2&&s> -8){slopes++;float d=Mathf.Clamp01(-s/9);float y=-spec.riverDepth*d*d*(3-2*d);
                        Require(g<-.15f&&g>-spec.riverDepth+.02f&&Mathf.Abs(g-y)<1.55f*spec.riverDepth/5.5f,"bank slope is not smooth");}
                    if(s< -4){float y=WaterAt(c,q);Require(Fin(y)&&Mathf.Abs(y-spec.riverWaterY)<.02f,"water at wrong height");water++;low=Mathf.Min(low,y);high=Mathf.Max(high,y);}
                }
            }
            float previous=0;foreach(var p in spec.waterSeams??Array.Empty<Probe>()){
                var q=new Vector3(p.x,0,p.z);var c=Cell(w,q);float g=Ground(q),y=WaterAt(c,q);
                if(wetSeams>0)maxStep=Mathf.Max(maxStep,Mathf.Abs(g-previous));previous=g;wetSeams++;
                if(Mathf.Abs(g+spec.riverDepth)>.18f||!Fin(y)||Mathf.Abs(y-spec.riverWaterY)>.02f)bad.Add("wet chunk seam "+q);
            }
            Debug.Log($"ROUTE10_TOM_BED dry={dry} deep={wet} transitional={slopes} waterFootprint={water} waterRange={low:F3}..{high:F3} crossCellSeams={wetSeams} maxGroundStep={maxStep:F4}");
            Assert(dry>=40&&wet>=90&&slopes>=2&&wetSeams==4&&maxStep<.04f,"missing independent riverbed coverage / wet seam");
            Assert(bad.Count==0,string.Join("; ",bad.Take(16)));
        }
        static void RoadRefinement(){
            var w=Load();var spec=Spec();int roads=0,points=0,negative=0,lanes=0;var bad=new List<string>();
            foreach(var e in spec.refinedRoads??Array.Empty<RefinedRoad>()){
                var tile=new Vector2Int(e.cell[0],e.cell[1]);var c=Cell(w,new Vector3((tile.x+.5f)*1024,0,(tile.y+.5f)*1024));var r=c.Roads.FirstOrDefault(x=>x.Id==e.id);
                if(r==null||Mathf.Abs(r.Width-e.width)>.05f||r.LaneCount!=e.lanes){bad.Add("road absent or stale profile: "+e.id+" /"+e.name);continue;}roads++;
                for(int l=0;l<r.LaneCount;l++){
                    var pp=r.LaneRoute(l);if(pp.Length<2){bad.Add("empty lane "+e.id);continue;}lanes++;
                    for(int i=1;i<pp.Length;i++){
                        var a=pp[i-1]+c.transform.position;var b=pp[i]+c.transform.position;
                        int n=Mathf.CeilToInt(Vector3.Distance(a,b)/7f);
                        for(int j=0;j<n;j++){
                            var p=Vector3.Lerp(a,b,(j+.5f)/n);points++;
                            // Probe each actual lane with exact physical road classification. A little allowance at clipping junctions.
                            bool ok=Physics.RaycastAll(p+Vector3.up*5,Vector3.down,12).Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-p.y)<.25f);
                            if(!ok){var right=Vector3.Cross((b-a).normalized,Vector3.up)*.8f;ok=new[]{p+right,p-right}.Any(q=>Physics.RaycastAll(q+Vector3.up*5,Vector3.down,12).Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-p.y)<.25f));}
                            if(!ok)bad.Add($"missing lane asphalt {e.id}/{l} {p:F2}");
                        }
                    }
                }
            }
            foreach(var p in spec.roadContinuity??Array.Empty<Probe>()){
                var q=new Vector3(p.x,p.y,p.z);Cell(w,q);
                bool hit=Physics.RaycastAll(q+Vector3.up*8,Vector3.down,18).Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-p.y)<.3f);
                if(p.kind=="forbidRoad"){negative++;if(hit)bad.Add("asphalt on forbidden new alignment "+p.name+" "+q);}
                else if(!hit)bad.Add("discontinuity "+p.name+" "+q);else points++;
            }
            Debug.Log($"ROUTE10_ROAD_REFINEMENT correctedRecords={roads} lanes={lanes} positiveLaneProbes={points} negativeProbes={negative} invalid={bad.Count}");
            Assert(roads>0&&points>0,"Refined road checks missing source data");
            Assert(bad.Count==0,string.Join("; ",bad.Take(18)));
        }
        [Serializable] public class AccessPath{public string id,name;public Vector3 start,end;}
        static void WalkAccess(){
            var w=Load();int checks=0;var bad=new List<string>();
            foreach(var p in Spec().accessPaths??Array.Empty<AccessPath>()){
                var c=Cell(w,p.start);
                Assert(c.Props.TryGetValue(p.id,out var obj)&&obj,"Missing stop access "+p.name);
                Assert(!w.History.Conflicts.Contains(p.id),"Conflicting revision on "+p.name);
                for(float f=.12f;f<=.93f;f+=.08f){
                    var q=Vector3.Lerp(p.start,p.end,f);var h=Physics.RaycastAll(q+Vector3.up*1,Vector3.down,2).FirstOrDefault(hit=>hit.transform.IsChildOf(obj));
                    if(!h.collider||Mathf.Abs(h.point.y-q.y)>.16f)bad.Add("pedestrian surface missing "+p.name+" "+q);checks++;
                }
            }
            Debug.Log($"ROUTE10_ACCESS paths={Spec().accessPaths.Length} walkableProbeCount={checks} invalid={bad.Count} streetConflicts={w.History.Conflicts.Count()}");
            Assert(checks>=30&&bad.Count==0,string.Join("; ",bad));
        }
        static void AsphaltCrossings(){
            var w=Load();var n=Network();var c=n.Bake();int k=0,roadMissing=0;float err=0,maxDeltaXZ=0;var bad=new List<string>();
            foreach(var p in Spec().crossings??Array.Empty<Probe>()){
                int i=int.Parse(p.id);var cv=c[i];var target=new Vector3(p.x,p.y,p.z);var q=new Vector2(p.x,p.z);
                int nearest=Enumerable.Range(0,cv.points.Length).OrderBy(j=>(new Vector2(cv.points[j].x,cv.points[j].z)-q).sqrMagnitude).First();
                var point=cv.points[nearest];float h=point.y+n.edges[i].RailHeight;err=Mathf.Max(err,Mathf.Abs(h-p.y));
                maxDeltaXZ=Mathf.Max(maxDeltaXZ,Vector2.Distance(new Vector2(point.x,point.z),q));
                if(Mathf.Abs(h-p.y)>.015f||cv.CrossingAtPoint(nearest)<.98f)bad.Add("rail protrudes from asphalt or lacks crossing transition: "+p.id+" "+target);
                Cell(w,target);bool hit=Physics.RaycastAll(target+Vector3.up*4,Vector3.down,8).Any(v=>Hroad(w,v)&&Mathf.Abs(v.point.y-h)<.12f);
                if(!hit){roadMissing++;bad.Add("mapped crossing has no matching pavement "+p.id+" "+target);}k++;
            }
            int interior=0,raisedObstacles=0;float maxGrade=0;
            foreach(int i in Chain(n,n.start)){
                var e=n.edges[i];if(e.crossings==null||e.crossings.Length==0)continue;var cv=c[i];maxGrade=Mathf.Max(maxGrade,cv.grade);
                for(int s=0;s<cv.points.Length;s+=3){
                    if(cv.CrossingAtPoint(s)<.9999f)continue;
                    var point=cv.points[s];var tangent=cv.points[Math.Min(s+1,cv.points.Length-1)]-cv.points[Math.Max(0,s-1)];
                    var side=Vector3.Cross(Vector3.up,tangent.normalized);
                    foreach(float gauge in new[]{-.76f,.76f}){
                        var q=point+side*gauge;
                        // Require physical asphalt on both railheads well inside the source road envelope (not merely the centre).
                        bool deep=e.crossings.Any(r=>Mathf.Abs(Vector2.Dot(new Vector2(q.x,q.z)-r.point,r.normal))<r.halfWidth-.40f&&r.Weight(q)>.999f);
                        if(!deep)continue;
                        Cell(w,q);interior++;var surface=Physics.RaycastAll(q+Vector3.up*4,Vector3.down,8);
                        if(!surface.Any(v=>Hroad(w,v)&&Mathf.Abs(v.point.y-.075f)<.12f))
                            bad.Add("crossing gap at gauge interior "+i+" "+q.ToString("F2"));
                        if(surface.Any(h=>(h.collider.name.Contains("Бордюр")||h.collider.name.Contains("Тротуар")||h.collider.name.Contains("дорожки"))&&h.point.y>.109f)){
                            raisedObstacles++;bad.Add("raised sidewalk/curb across embedded track "+i+" "+q.ToString("F2"));}

                    }
                }
            }
            Debug.Log($"ROUTE10_CROSSINGS atGradeChecks={k} interiorGaugeProbes={interior} missingPavement={roadMissing} raisedObstacles={raisedObstacles} maxCrossingSlope={maxGrade:F3} maxHeadYError={err:F4}m referenceXZMax={maxDeltaXZ:F3}m");
            Assert(k>=80&&interior>=500&&maxGrade<.13f&&bad.Count==0,string.Join("; ",bad.Take(15)));
        }
        // Southern ring: retain all 29 surveyed sockets and check actual asphalt below both
        // rails in the interior of each authored road envelope. Do not equate terrain,
        // render-only median infill or a thin zebra decal with a real driving surface.
        static void NativeCounterCrossingPavement(){
            var w=Load();var n=Network();var c=n.Bake();int interior=0,raised=0,gaps=0;float maxGrade=0;
            var bad=new List<string>();
            foreach(int i in CounterChain(n)){
                var e=n.edges[i];if(e.crossings==null||e.crossings.Length==0)continue;var cv=c[i];maxGrade=Mathf.Max(maxGrade,cv.grade);
                for(int s=0;s<cv.points.Length;s+=3){
                    if(cv.CrossingAtPoint(s)<.9999f)continue;
                    var point=cv.points[s];var tangent=cv.points[Math.Min(s+1,cv.points.Length-1)]-cv.points[Math.Max(0,s-1)];
                    var side=Vector3.Cross(Vector3.up,tangent.normalized);
                    foreach(float gauge in new[]{-.76f,.76f}){
                        var q=point+side*gauge;
                        if(!e.crossings.Any(r=>Mathf.Abs(Vector2.Dot(new Vector2(q.x,q.z)-r.point,r.normal))<r.halfWidth-.40f&&r.Weight(q)>.999f))continue;
                        Cell(w,q);interior++;var surface=Physics.RaycastAll(q+Vector3.up*4,Vector3.down,8);
                        float top=point.y+e.RailHeight;
                        if(!surface.Any(v=>Hroad(w,v)&&Mathf.Abs(v.point.y-top)<.12f)){
                            gaps++;if(bad.Count<40)bad.Add("southern crossing gap at gauge interior "+i+" "+q.ToString("F2")+" "+string.Join(",",surface.Select(v=>v.collider.name+"@"+v.point.y.ToString("F3"))));
                        }
                        if(surface.Any(h=>(h.collider.name.Contains("Бордюр")||h.collider.name.Contains("Тротуар")||h.collider.name.Contains("дорожки"))&&h.point.y>.109f)){
                            raised++;if(bad.Count<40)bad.Add("southern raised sidewalk/curb across embedded track "+i+" "+q.ToString("F2"));}
                    }
                }
            }
            Debug.Log($"ROUTE10_COUNTER_GAUGE interiorGaugeProbes={interior} missingPavement={gaps} raisedObstacles={raised} maxCrossingSlope={maxGrade:F3}");
            Assert(interior>=400&&maxGrade<.13f&&gaps+raised==0,string.Join("; ",bad));
        }
        // Run standalone first on the baseline, before integrating a new local repair.
        public static void CheckCounterCrossingPavement(){BatchOnly();NativeDecorativeIntegrity();NativeCounterCrossingPavement();}
        static void RevisedRoadFixtures(){
            var w=Load();int signals=0,zebras=0,paint=0;var bad=new List<string>();
            foreach(var p in Spec().fixtureChanges??Array.Empty<Probe>()){
                var q=new Vector3(p.x,p.y,p.z);var c=Cell(w,q);Assert(c.Props.TryGetValue(p.id,out var obj)&&obj,"Missing moved "+p.kind+" "+p.id);
                Assert(!w.History.Conflicts.Contains(p.id),"Fixture revision conflict "+p.id);
                bool asphalt(Vector3 v)=>Physics.RaycastAll(v+Vector3.up*1,Vector3.down,2).Any(h=>Hroad(w,h));
                if(p.kind=="TrafficLight"){
                    signals++;foreach(var d in new[]{Vector3.zero,Vector3.forward*.18f,Vector3.back*.18f,Vector3.right*.18f,Vector3.left*.18f})if(asphalt(q+d))bad.Add("signal on carriageway "+p.id+" "+q);
                }else if(p.kind=="Zebra"){
                    zebras++;
                    foreach(var mesh in obj.GetComponentsInChildren<MeshFilter>(true)){
                        if(!mesh.sharedMesh)continue;var bounds=mesh.sharedMesh.bounds;var center=bounds.center;
                        for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){
                            var v=mesh.transform.TransformPoint(center+new Vector3(bounds.extents.x*a*.92f,0,bounds.extents.z*b*.92f));
                            if(!asphalt(v))bad.Add("zebra paint outside carriageway "+p.id+" "+v.ToString("F2"));paint++;
                        }
                    }
                }
            }
            Debug.Log($"ROUTE10_MARKINGS signalsChecked={signals} zebras={zebras} paintProbes={paint} invalid={bad.Count}");
            Assert(signals==5&&zebras==3&&paint>100&&bad.Count==0,string.Join("; ",bad.Take(15)));
        }
        public static void CheckCrossings(){BatchOnly();AsphaltCrossings();RevisedRoadFixtures();}
        static void OtherTomBridges(){
            var w=Load();int road=0,bed=0,deck=0;var bad=new List<string>();
            foreach(var p in Spec().otherBridges??Array.Empty<Probe>()){
                var q=new Vector3(p.x,0,p.z);var c=Cell(w,q);var hits=Physics.RaycastAll(q+Vector3.up*6,Vector3.down,14);
                var names=string.Join(",",hits.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3")));
                bool a=hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-.075f)<.12f);
                bool b=Mathf.Abs(Ground(q)+Spec().riverDepth)<.18f&&Mathf.Abs(WaterAt(c,q)-Spec().riverWaterY)<.02f;
                bool d=hits.Any(h=>h.collider.name=="Томь · конструкции автомобильных мостов"&&Mathf.Abs(h.point.y+.025f)<.06f);
                if(a)road++;if(b)bed++;if(d)deck++;
                if(!a||!b||!d)bad.Add(p.name+" "+p.id+" "+q+" road/water/deck: "+a+"/"+b+"/"+d+" hits "+names);
            }
            Debug.Log($"ROUTE10_SECONDARY_TOM_BRIDGES roads={road} deepWater={bed} nativeDecks={deck} probes={Spec().otherBridges.Length}");
            Assert(road==4&&bed==4&&deck==4,string.Join("; ",bad));
        }
        [Serializable] public class AlignedProp {public string id,kind,name;public Vector3 position,stretch;public float yaw,pitch,roll;}
        static void NativePlatforms()=>NativePlatformsCore(false);
        static void NativePairedPlatforms()=>NativePlatformsCore(true);
        static void NativePlatformsCore(bool paired){
            var w=Load();var n=Network();var curves=n.Bake();var route=Chain(n,n.start);
            var positions=new List<Vector3>();foreach(int i in route){var c=curves[i];for(int j=0;j<c.points.Length;j++)positions.Add(c.points[j]);}
            float minRail=100,maxAngle=0;int count=0,samples=0;var bad=new List<string>();
            foreach(var p in (paired?Spec().pairedAligned:Spec().alignedPlatforms)??Array.Empty<AlignedProp>()){
                var ch=Cell(w,p.position);Assert(ch.Props.TryGetValue(p.id,out var obj)&&obj,"Missing stop object "+p.name+" "+p.kind);
                var angle=Quaternion.Angle(obj.rotation,Quaternion.Euler(p.pitch,p.yaw,p.roll));
                maxAngle=Mathf.Max(maxAngle,angle);
                if(Vector3.Distance(obj.position,p.position)>.02f||angle>.12f||Vector3.Distance(obj.localScale,p.stretch)>.025f||w.History.Conflicts.Contains(p.id))
                    bad.Add("stale/conflicting platform revision "+p.name+"/"+p.kind+" "+p.id);
                count++;
                if(p.kind!="TramPlatform")continue;
                var nearby=positions.Where(v=>Vector2.Distance(new Vector2(v.x,v.z),new Vector2(p.position.x,p.position.z))<36).ToArray();
                var cols=obj.GetComponentsInChildren<BoxCollider>(true);if(cols.Length==0){bad.Add("platform is not a physical surface "+p.name);continue;}
                foreach(var c in cols){
                    for(int i=0;i<4;i++)for(int s=0;s<=20;s++){
                        var a=c.center+c.size*.5f;
                        a.x=c.center.x+(i<2?(i==0?-1:1)*.5f:(s/20f-.5f))*c.size.x;
                        a.z=c.center.z+(i>=2?(i==2?-1:1)*.5f:(s/20f-.5f))*c.size.z;
                        var q=c.transform.TransformPoint(a);
                        float best=nearby.Min(v=>Vector2.Distance(new Vector2(v.x,v.z),new Vector2(q.x,q.z)));
                        minRail=Mathf.Min(minRail,best);if(best<1.6f)bad.Add("actual platform intrudes rail envelope "+p.name+" gap="+best);samples++;
                    }
                }
            }
            Debug.Log($"ROUTE10_REALIGNED_STOPS transforms={count} edgeProbes={samples} minRailClearance={minRail:F3} maxRotationError={maxAngle:F3} conflicts={w.History.Conflicts.Count()}");
            Assert(count==(paired?26:32)&&samples>=800&&bad.Count==0,string.Join("; ",bad.Take(12)));
        }
        public static void ProbeRoadObstacles(){BatchOnly();var w=Load();foreach(var q in new[]{new Vector3(-1024.52f,.07f,-152.00f),new Vector3(-1025.03f,.07f,-152.73f),new Vector3(1155.25f,.07f,3505.47f)}){
            Cell(w,q);foreach(var h in Physics.RaycastAll(q+Vector3.up*3,Vector3.down,8).OrderByDescending(h=>h.point.y)){
                var c=h.collider.GetComponentInParent<CityChunk>();if(!c)continue;
                string road=c.TryRoadFace(h,out var r,out var corners)&&r!=null?r.Id:"(not indexed)";
                Debug.Log($"ROUTE10_OBSTACLE q={q:F2} hit={h.collider.name} Y={h.point.y:F3} road={road} cell={c.Cell}");}}}
        static void NativeBeds(){
            var n=Network();var edges=Spec().harmonizedBedEdges??Array.Empty<int>();var ids=new HashSet<int>(edges);
            var overrides=(Spec().pairedBedChecks??Array.Empty<BedCheck>()).ToDictionary(v=>v.index,v=>v.bed);
            Assert(ids.Count==188&&ids.All(k=>k>=3&&k<n.edges.Count&&n.edges[k].route==10&&n.edges[k].authoredStage==0&&(int)n.edges[k].bed==(overrides.TryGetValue(k,out int b)?b:(int)TramNetwork.Bed.Concrete)),"Pair bedding is not harmonized or overwrote authored stage");
            Debug.Log($"ROUTE10_PARALLEL_BEDS harmonizedNativeRecords={ids.Count} concretePairBeds={ids.Count(k=>(int)n.edges[k].bed==(int)TramNetwork.Bed.Concrete)} authorizedOverrides={overrides.Count} authorPreserved=1");
        }
        public static void CheckPlatforms(){BatchOnly();NativePlatforms();WalkAccess();}
        static void CorrectFlyover(){
            var w=Load();int right=0,left=0,exit=0;float clearance=100,maxRoadY=0;var bad=new List<string>();
            foreach(var p in Spec().underFlyover??Array.Empty<Probe>()){
                var q=new Vector3(p.x,p.y,p.z);Cell(w,q);
                var roads=Physics.RaycastAll(q+Vector3.up*9,Vector3.down,14).Where(v=>Hroad(w,v)).OrderBy(v=>Mathf.Abs(v.point.y-p.y)).ToArray();
                if(roads.Length==0||Mathf.Abs(roads[0].point.y-p.y)>.13f){bad.Add("wrong lower roadway "+p.kind+" "+q+" actual="+string.Join(",",roads.Select(v=>v.point.y.ToString("F3"))));continue;}
                float y=roads[0].point.y;maxRoadY=Mathf.Max(maxRoadY,y);
                if(p.kind=="exit"){exit++;continue;}
                var ceil=Physics.RaycastAll(new Vector3(p.x,y+.30f,p.z),Vector3.up,12).Where(v=>v.collider.name.Contains("мостовые настилы")).ToArray();
                if(ceil.Length==0){bad.Add("missing upper gallery underside over "+p.kind+" "+q);continue;}
                float gap=ceil.Min(v=>v.point.y)-y;clearance=Mathf.Min(clearance,gap);
                if(p.kind=="right"){right++;if(gap<5.0f||y>.2f)bad.Add("right road still too high "+q+" gap="+gap);}
                else {left++;if(gap<4.4f)bad.Add("left road lost clearance "+q+" gap="+gap);}
            }
            var ch=Cell(w,new Vector3(-1650,0,-1550));int laneGrade=0;float grade=0;var nativeCells=w.LoadedChunks.ToArray();
            foreach(var c in nativeCells)foreach(var e in c.Roads){
                if(!long.TryParse(e.Id,out long id)||!(id/1024==1314423505||id/1024==1314423506||id/1024==85041465))continue;
                for(int l=0;l<e.LaneCount;l++){var pp=e.LaneRoute(l);
                    for(int i=1;i<pp.Length;i++){var a=pp[i-1];var b=pp[i];var delta=b-a;
                        float slope=Mathf.Abs(delta.y)/Mathf.Max(.001f,new Vector2(delta.x,delta.z).magnitude);grade=Mathf.Max(grade,slope);laneGrade++;
                    }
                }
            }
            Debug.Log($"ROUTE10_NABEREZHNAYA_UNDERPASS lowerRight={right} lowerLeft={left} exits={exit} minPhysicalClearance={clearance:F3} maxLowerRoadY={maxRoadY:F3} laneGradeSamples={laneGrade} maxRoadSlope={grade:F4}");
            Assert(right==3&&left==3&&exit==2&&laneGrade>10&&grade<.105f&&bad.Count==0,string.Join("; ",bad));
        }
        static void NativeFlatBridgeAndClimb(){
            var w=Load();var spec=Spec();Assert(spec.flatBridge,"missing authorized flat bridge QA profile");
            var central=new Vector3(-1873.131f,0,-1953.758f);var ch=Cell(w,central);
            float water=WaterAt(ch,central),bed=Ground(central);
            var ceiling=Physics.RaycastAll(new Vector3(central.x,spec.riverWaterY-.2f,central.z),Vector3.up,12)
                .Where(h=>h.collider.name.Contains("мостовые настилы")).ToArray();
            Assert(ceiling.Length>0,"No actual flat bridge soffit above river");
            float bottom=ceiling.Min(h=>h.point.y),clearance=bottom-water;
            Assert(Mathf.Abs(bottom+.785f)<.12f&&Mathf.Abs(water-spec.riverWaterY)<.025f&&Mathf.Abs(bed+spec.riverDepth)<.18f&&clearance>5.45f,"Flat bridge lost clearance over deepened river");
            var pierMeshes=w.LoadedChunks.SelectMany(v=>v.GetComponentsInChildren<MeshFilter>(true)).Where(f=>f.name=="Маршрут 10 · промежуточные опоры"&&f.sharedMesh).ToArray();
            var wetVerts=pierMeshes.SelectMany(f=>f.sharedMesh.vertices.Select(v=>f.transform.TransformPoint(v))).Where(v=>v.z>=-2262&&v.z<=-1668&&v.y< -2).ToArray();
            Assert(wetVerts.Length>20&&wetVerts.Min(v=>v.y)<-9.85f,"Main bridge piers no longer reach below riverbed");
            Assert(pierMeshes.Any(f=>f.GetComponent<MeshCollider>()&&f.GetComponent<MeshCollider>().sharedMesh),"No actual native support collision");
            int pierRays=0;var pierSide=new Vector3(.892994f,0,-.450068f);
            foreach(var p in new[]{new Vector3(-1890.1633f,0,-1965.4548f),new Vector3(-1867.8005f,0,-1965.4548f)}){
                var c=Cell(w,p);Assert(Mathf.Abs(Ground(p)+spec.riverDepth)<.18f&&Mathf.Abs(WaterAt(c,p)-spec.riverWaterY)<.025f,"Expected pier location not under river");
                foreach(float y in new[]{-8.6f,-5f})foreach(float sign in new[]{-1f,1f}){
                    var origin=p+Vector3.up*y+pierSide*(sign*3f);
                    if(Physics.RaycastAll(origin,pierSide*(-sign),5).Any(h=>h.collider.name=="Маршрут 10 · промежуточные опоры"))pierRays++;
                }
            }
            Assert(pierRays==8,"Submerged native pier collider not continuous");

            var ids=new HashSet<long>{76922941,85041829,1314423505,1363200840,76922957,34085446,1314423506};
            int laneProbes=0;float maxMotorY=0,maxMotorGrade=0;
            foreach(var k in (Spec().probes??Array.Empty<Probe>()).Where(p=>p.kind=="bridgeRoad").GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z))).Select(g=>g.Key)){
                var c=Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var e in c.Roads){
                    if(!long.TryParse(e.Id,out long id)||!ids.Contains(id/1024))continue;
                    for(int i=0;i<e.LaneCount;i++){var r=e.LaneRoute(i);
                        for(int j=0;j<r.Length;j++){laneProbes++;maxMotorY=Mathf.Max(maxMotorY,Mathf.Abs(r[j].y));
                            if(j>0){var d=r[j]-r[j-1];maxMotorGrade=Mathf.Max(maxMotorGrade,Mathf.Abs(d.y)/Mathf.Max(.001f,new Vector2(d.x,d.z).magnitude));}}
                    }
                }
            }
            Assert(laneProbes>20&&maxMotorY<.13f&&maxMotorGrade<.005f,"Road still climbs onto bridge");
            var n=Network();var curves=n.Bake();int bridgeFlat=0,climb=0,deckHits=0,miss=0;float maxYError=0,maxRawError=0,maxSlope=0,peak=-999;var bad=new List<string>();
            var edges=spec.flatBridgeEdges??Array.Empty<int>();
            Assert(edges.Length>30,"No explicit bounded rail bridge profile");
            var samples=new List<Sample>();
            foreach(int i in edges){
                var cv=curves[i];int count=Mathf.Max(1,Mathf.CeilToInt(cv.Length/2f));
                for(int h=0;h<=count;h++){var raw=n.Point(n.edges[i],(float)h/count);float t0=Mathf.Clamp01((raw.z+1642)/227);float expected=.1f+5.7f*Mathf.Pow(Mathf.Max(0,Mathf.Sin(Mathf.PI*t0)),1.5f);maxRawError=Mathf.Max(maxRawError,Mathf.Abs(raw.y-expected));}
                for(int j=0;j<count;j++){
                    float a=cv.Length*j/count,b=cv.Length*(j+1)/count;var p=cv.At(a);var q=cv.At(b);var d=q-p;
                    maxSlope=Mathf.Max(maxSlope,Mathf.Abs(d.y)/Mathf.Max(.001f,new Vector2(d.x,d.z).magnitude));
                    var t=Mathf.Clamp01((p.z+1642)/227);float rise=5.7f*Mathf.Pow(Mathf.Max(0,Mathf.Sin(Mathf.PI*t)),1.5f);
                    maxYError=Mathf.Max(maxYError,Mathf.Abs(p.y-(.10f+rise)));peak=Mathf.Max(peak,p.y);
                    if(p.z>-1642&&p.z< -1415&&rise>.25f){climb++;samples.Add(new Sample(p,i));}
                    else if(p.z>=-2253&&p.z<=-1670){bridgeFlat++;samples.Add(new Sample(p,i));}
                }
            }
            foreach(var g in samples.GroupBy(v=>w.CellAt(v.p))){
                var k=g.Key;Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var s in g){
                    var p=s.p;
                    float u=Mathf.Clamp01((p.z+1642)/227);float deckY=.092f+5.7f*Mathf.Pow(Mathf.Max(0,Mathf.Sin(Mathf.PI*u)),1.5f);
                    bool deck=Physics.RaycastAll(p+Vector3.up*1.6f,Vector3.down,3.2f).Any(h=>h.collider.name.Contains("мостовые настилы")&&Mathf.Abs(h.point.y-deckY)<.09f);
                    if(deck)deckHits++;else{miss++;if(bad.Count<12)bad.Add($"rail without matching deck edge{s.k} {p:F2}");}
                }
            }
            Debug.Log($"ROUTE10_FLAT_BRIDGE roadLanePoints={laneProbes} maxMotorY={maxMotorY:F3} maxMotorGrade={maxMotorGrade:F4} bed={bed:F3} water={water:F3} soffit={bottom:F3} waterClearance={clearance:F3} pierLowest={wetVerts.Min(v=>v.y):F3} submergedPierRays={pierRays} flatRailSamples={bridgeFlat} independentClimbSamples={climb} climbPeak={peak:F3} maxRailGrade={maxSlope:F4} maxRawProfileError={maxRawError:F3} maxBakedBedTransition={maxYError:F3} matchingDecks={deckHits} missingDeck={miss}");
            Assert(bridgeFlat>300&&climb>70&&peak>5.65f&&peak<5.85f&&maxSlope<.09f&&maxRawError<.055f&&maxYError<.205f&&miss==0,string.Join("; ",bad));
        }
        public static void CheckFlyover(){BatchOnly();BridgePaths();CorrectFlyover();WalkGuards();}
        public static void CheckRiver(){BatchOnly();TomBanks();OtherTomBridges();}
        public static void CheckRefinedRoads(){BatchOnly();RoadRefinement();WalkAccess();}
        static void WalkGuards(){
            var w=Load();var p=new Vector3(-1671.461f,Spec().flatBridge?5.6927f:5.72f,-1520.8928f);w.ShowArea(p,1);Physics.SyncTransforms();
            var center=p+Vector3.up*.83f;
            bool IsRail(Collider c)=>c.name=="Маршрут 10 · перила пешеходных галерей";
            Assert(Physics.OverlapSphere(center,1.58f).Any(IsRail),"No physical handrail on pedestrian gallery");
            Assert(!Physics.OverlapSphere(center,.30f).Any(IsRail),"The guardrail crosses the pedestrian path");
        }
        public static void CheckExtras(){BatchOnly();BridgePaths();Wire();Physical(true);}
        public static void CheckActualGeometry(){BatchOnly();Physical();}
        [Serializable] public class DecorPoint {public Vector3 p;public float top,blend,width,open,s;public int bed;}
        [Serializable] public class DecorSection { public DecorPoint[] points;public CounterCrossing[] crossings; }
        [Serializable] public class CounterCrossing { public Vector2 point;public float top; }
        [Serializable] public class DecorativeSurvey {public int version;public DecorSection[] sections;}
        readonly struct Segment2{
            public readonly Vector3 a,b;
            public Segment2(Vector3 u,Vector3 v){a=u;b=v;}
            public float Dist(Vector3 p){var v=new Vector2(b.x-a.x,b.z-a.z);var q=new Vector2(p.x-a.x,p.z-a.z);float s=Mathf.Clamp01(Vector2.Dot(v,q)/Mathf.Max(.000001f,v.sqrMagnitude));return (q-v*s).magnitude;}
            public float Length=>Vector3.Distance(a,b);
        }
        static List<Segment2> Segments(IEnumerable<Vector3[]> ways){var ls=new List<Segment2>();foreach(var way in ways)for(int i=1;i<way.Length;i++)if(Vector3.Distance(way[i],way[i-1])>.005f)ls.Add(new Segment2(way[i-1],way[i]));return ls;}
        // References come from the historical survey, but every measured path below comes
        // from the editable network that is actually baked for the train and the renderer.
        static List<int> CounterChain(TramNetwork n){
            int first=n.edges.FindIndex(e=>e.route==TramNetwork.SouthernCounterLoop);
            Assert(first>=0,"Native southern counter-loop missing");
            var list=Chain(n,first);
            Assert(list.Count==n.edges.Count(e=>e.route==TramNetwork.SouthernCounterLoop)&&list.All(i=>n.edges[i].route==TramNetwork.SouthernCounterLoop),"Detached or misrouted counter-loop edge");
            return list;
        }
        static DecorativeSurvey DecorAsset(){
            var n=Network();var cs=n.Bake();var list=CounterChain(n);var pts=new List<DecorPoint>();float dist=0;
            using var vis=new TramVisual(n,cs);
            foreach(var i in list){var c=cs[i];int count=Mathf.Max(1,Mathf.CeilToInt(c.Length/.60f));
                for(int j=0;j<count;j++){
                    float at=c.Length*j/count;var p=c.At(at);float top=p.y+n.edges[i].RailHeight;
                    pts.Add(new DecorPoint{p=p,top=top,s=dist+at,width=vis.PreviewSurface(i,at).width,bed=(int)n.edges[i].bed});
                }
                dist+=c.Length;
            }
            var p0=pts[0];pts.Add(new DecorPoint{p=p0.p,top=p0.top,s=dist,width=p0.width,bed=p0.bed});
            return new DecorativeSurvey{version=1,sections=new[]{new DecorSection{points=pts.ToArray()}}};
        }
        static Vector3[][] CounterHeads(DecorativeSurvey d)=>d.sections.Select(s=>s.points.Select(p=>new Vector3(p.p.x,p.top,p.p.z)).ToArray()).ToArray();
        static void NativeCounterDrive(TramDriver tram){
            var n=Network();var c=n.Bake();var chain=CounterChain(n);var start=chain[chain.Count/3];var target=n.Point(n.edges[start],.53f);
            Assert(tram.FindNearestRoute(target,2,out int chosen,out float t)&&chosen==start&&Mathf.Abs(t-.53f)<.03f,"Picker selected the incorrect counter track");
            Assert(tram.BoardNearest(target,2)&&tram.Journey!=null,"Cannot board counter-loop using driving picker");
            try{
                var j=tram.Journey;Assert(j.map.Next(2834)==2813,"Counter boarding erased configured default");TramDriver.SelectNativeRoute(j.map,TramNetwork.SouthernCounterLoop);double length=chain.Sum(i=>(double)j.curves[i].Length);var begin=j.Behind(0);
                Assert(new Vector2(target.x-j.Behind(TramJourney.Length*.5f).x,target.z-j.Behind(TramJourney.Length*.5f).z).magnitude<.18f,"Frame did not spawn centered on the selected native curve");
                if(Environment.GetEnvironmentVariable("ROUTE10_NATIVE_PHOTOS")=="1"){
                    var car=GetCar(tram);car.Pose(j);var at=car.body.position+Vector3.up*1.7f;var f=car.body.forward;
                    CaptureSet(U.FindFirstObjectByType<CityWorld>(),new[]{
                        new CameraShot{name="native_counter_tram",x=at.x,y=at.y,z=at.z,dx=f.x,dz=f.z,back=-14,side=-12,up=5},
                        new CameraShot{name="native_counter_context",x=at.x,y=at.y,z=at.z,dx=f.x,dz=f.z,back=20,side=15,up=17}});
                }
                var visited=new HashSet<int>();double tr=0;float maxJump=0;
                float stepMax=Mathf.Min(.5f,chain.Min(i=>j.curves[i].Length)*.45f);while(tr<length-.001){
                    float advance=(float)Math.Min(stepMax,length-tr);int prev=j.Current;var a=j.Behind(0);j.Advance(advance);
                    Assert(Math.Abs(j.LastMove-advance)<.002f,"Native train stalled before the ring closed");
                    Assert(n.edges[j.Current].route==TramNetwork.SouthernCounterLoop,"Train went onto unrelated route");
                    if(prev!=j.Current)Assert(n.edges[prev].b==n.edges[j.Current].a,"Train crossed non-connected curve");
                    maxJump=Mathf.Max(maxJump,Vector3.Distance(a,j.Behind(0)));visited.Add(j.Current);tr+=advance;
                }
                Assert(visited.Count==chain.Count&&Vector3.Distance(begin,j.Behind(0))<.07f&&maxJump<.53f,"Incomplete or discontinuous native train circuit");
                tram.SetSpeedMode(TramDriver.SpeedMode.Test1000);
                for(int tick=0;tick<36;tick++)tram.StepControls(.5f,true,false,false);
                Assert(j.speed>277.6f&&n.edges[j.Current].route==TramNetwork.SouthernCounterLoop,"Counter-loop test gear or branch lost");
                for(int tick=0;tick<8;tick++)tram.StepControls(.5f,false,false,true);
                j.reverse=true;tram.StepControls(.5f,true,false,false);Assert(j.LastMove<0,"Native reverse did not work on counter-loop");
                Debug.Log($"ROUTE10_NATIVE_COUNTER_DRIVE pickerDirection=2 nativeEdgesVisited={visited.Count} length={length:F3} maxHalfMetreStep={maxJump:F4} highSpeedAndReverse=True");
            }finally{tram.Leave();}
            Assert(tram.Journey==null,"Could not leave counter-loop");
        }
        static void DecorativeVisualLine(){
            var w=Load();var n=Network();var cs=n.Bake();using var v=new TramVisual(n,cs);
            var ds=DecorAsset();var actual=CounterHeads(ds);
            Assert(ds?.version==1&&ds.sections!=null&&actual!=null&&actual.Length>0,"native ring did not bake");
            var lines=Segments(actual);float decorativeLength=lines.Sum(s=>s.Length);Assert(decorativeLength>3750&&decorativeLength<4400,"unexpected decorative loop length "+decorativeLength);
            var refProbe=Spec().decorativeReferences??Array.Empty<Probe>();float maxRef=0,minDistance=999;int missing=0;var bad=new List<string>();
            foreach(var p in refProbe){var target=new Vector3(p.x,0,p.z);float d=lines.Min(s=>s.Dist(target));maxRef=Mathf.Max(maxRef,d);if(d>p.radius){missing++;if(bad.Count<14)bad.Add("missing mapped counter-track "+p.id+" "+target);}}
            var active=Segments(Chain(n,n.start).Select(e=>cs[e].points));
            Vector2Int Key(Vector3 q)=>new(Mathf.FloorToInt(q.x/64),Mathf.FloorToInt(q.z/64));
            var index=new Dictionary<Vector2Int,List<Segment2>>();
            foreach(var s in active){var a=Key(s.a);var b=Key(s.b);for(int x=Math.Min(a.x,b.x);x<=Math.Max(a.x,b.x);x++)for(int z=Math.Min(a.y,b.y);z<=Math.Max(a.y,b.y);z++){
                var k=new Vector2Int(x,z);if(!index.TryGetValue(k,out var ls))index[k]=ls=new();ls.Add(s);}}
            float ActiveDistance(Vector3 p){var k=Key(p);float md=999f;for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++)if(index.TryGetValue(k+new Vector2Int(x,z),out var ls))foreach(var v in ls)md=Mathf.Min(md,v.Dist(p));return md;}
            int tests=0,bodyObstruction=0,ground=0,collisionCount=0,flushPaint=0;float maxPaintRise=-999;var cells=new Dictionary<Vector2Int,List<Vector3>>();
            foreach(var s in lines){
                int N=Mathf.Max(1,Mathf.CeilToInt(s.Length/1.5f));
                for(int i=0;i<N;i++){var p=Vector3.Lerp(s.a,s.b,(i+.5f)/N);var cell=w.CellAt(p);if(!cells.TryGetValue(cell,out var pp))cells[cell]=pp=new();pp.Add(p);}
            }
            foreach(var pair in cells){
                var ch=Cell(w,new Vector3((pair.Key.x+.5f)*1024,0,(pair.Key.y+.5f)*1024));
                // The normal native rail renderer has no colliders. Check the real road/fixture envelope independently.
                var localProps=w.LoadedChunks.SelectMany(c=>c.Props.Values.Where(obj=>obj)).ToHashSet();
                foreach(var p in pair.Value){
                    float md=ActiveDistance(p);minDistance=Mathf.Min(minDistance,md);tests++;
                    if(md<1.53f&&bad.Count<14)bad.Add("overlapping active centreline near "+p);
                    bool houseOrProp(Collider c){if(c.name=="Фасады"||c.name=="Крыши")return true;for(var a=c.transform;a;a=a.parent){
                        if(a.name.StartsWith("Дом ",StringComparison.Ordinal))return true;
                        if(localProps.Contains(a)){
                            // A flat painted crosswalk is allowed to cross a route. Its thin prefab collider does
                            // not form a barrier; require it to remain no more than 12cm above the nearest railhead.
                            if(a.name=="R10_Zebra"&&c.bounds.max.y<=p.y+.12f){flushPaint++;maxPaintRise=Mathf.Max(maxPaintRise,c.bounds.max.y-p.y);return false;}
                            return true;
                        }}return false;}
                    foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.40f,p+Vector3.up*2.35f,1.10f,~0,QueryTriggerInteraction.Ignore)){
                        if(houseOrProp(c)){bodyObstruction++;if(bad.Count<14)bad.Add("decorative rail passes through actual object "+c.name+" at "+p.ToString("F2"));break;}}
                    var hits=Physics.RaycastAll(p+Vector3.up*4,Vector3.down,8);if(hits.Any())ground++;
                    if(hits.Any(h=>h.collider.name.Contains("Декоратив")||h.collider.name.Contains("decorative",StringComparison.OrdinalIgnoreCase)))collisionCount++;
                }
            }
            int renderedAreas=actual.Length;
            Debug.Log($"ROUTE10_DECORATIVE_TRACE nativeCounterLoop=1 decorativeSections={renderedAreas} metres={decorativeLength:F2} referencePoints={refProbe.Length} missingRef={missing} maxSourceDeviation={maxRef:F3}m minActiveAxisDistance={minDistance:F3}m actualBodyProbes={tests} bodyObstructions={bodyObstruction} thinCrosswalkOverlays={flushPaint} maxPaintRise={maxPaintRise:F3} solidDecorationColliders={collisionCount} groundProbes={ground}");
            Assert(refProbe.Length>=500&&missing==0&&minDistance>1.53f&&bodyObstruction==0&&collisionCount==0&&ground==tests,string.Join("; ",bad));
        }
        static void DecorativeContact(){
            var d=DecorAsset();var ss=Segments(d.sections.Select(s=>s.points.Select(p=>p.p).ToArray()));
            var resource=Resources.Load<TextAsset>("Kemerovo/Route10ContactWires");Assert(resource,"wire resource missing");
            var survey=JsonUtility.FromJson<WireLayout>(resource.text);int poles=0,unsafePoles=0,wireFound=0,wireMissing=0;
            float minPole=999,maxHoriz=0,minVertical=100,maxVertical=0;
            float Dist(Vector3 p)=>ss.Min(s=>s.Dist(p));
            foreach(var tile in survey.tiles)foreach(var row in tile.supports??Array.Empty<WireSupport>()){
                if(row.legacy!=0&&row.legacy!=2)continue;
                foreach(var p in row.pair?new[]{row.left,row.right}:new[]{row.left}){
                    float y=Dist(p);minPole=Mathf.Min(minPole,y);poles++;if(y<1.38f)unsafePoles++;
                }
            }
            Vector2Int Key(Vector3 p)=>new(Mathf.FloorToInt(p.x/32),Mathf.FloorToInt(p.z/32));
            var index=new Dictionary<Vector2Int,List<WireLine>>();
            foreach(var tile in survey.tiles)foreach(var row in tile.lines){var k=Key((row.a+row.b)*.5f);if(!index.TryGetValue(k,out var ls))index[k]=ls=new();ls.Add(row);}
            // Converted native route must be wired on the full ring, including its closing connector.
            foreach(var s in d.sections){for(int i=0;i<s.points.Length;i+=3){var pp=s.points[i];var target=pp.p;var k=Key(target);float best=9999,y=0;
                for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++){
                    if(!index.TryGetValue(k+new Vector2Int(x,z),out var ls))continue;
                    foreach(var line in ls){var v=line.b-line.a;var t=Mathf.Clamp01(((target.x-line.a.x)*v.x+(target.z-line.a.z)*v.z)/Mathf.Max(.000001f,v.x*v.x+v.z*v.z));var q=line.a+t*v;float d2=(q.x-target.x)*(q.x-target.x)+(q.z-target.z)*(q.z-target.z);
                        if(d2<best){best=d2;y=q.y-pp.top;}}
                }
                float dd=Mathf.Sqrt(best);maxHoriz=Mathf.Max(maxHoriz,dd);minVertical=Mathf.Min(minVertical,y);maxVertical=Mathf.Max(maxVertical,y);
                if(dd>.55f||y<5.2f||y>6.2f)wireMissing++;else wireFound++;
            }}
            Debug.Log($"ROUTE10_DECORATIVE_WIRE activePoleSamples={poles} minPoleToDecorativeAxis={minPole:F3}m unsafePoles={unsafePoles} wireChecks={wireFound+wireMissing} missing={wireMissing} maxHorizontalDeviation={maxHoriz:F3}m heightAboveHead={minVertical:F3}..{maxVertical:F3}m");
            Assert(poles>500&&unsafePoles==0&&wireFound>2000&&wireMissing==0,"decorative wire overlaps existing fixture or decorative conductor has a gap");
        }
        static void DecorMovedFixtures(){
            var w=Load();var d=DecorAsset();var ss=Segments(d.sections.Select(s=>s.points.Select(p=>p.p).ToArray()));var bad=new List<string>();
            int lamps=0,signals=0;float clearance=999;foreach(var o in Spec().relocatedDecorativeProps??Array.Empty<AlignedProp>()){
                var ch=Cell(w,o.position);Assert(ch.Props.TryGetValue(o.id,out var obj)&&obj,"Moved fixture missing "+o.id);
                if(w.History.Conflicts.Contains(o.id)||Vector3.Distance(o.position,obj.position)>.025f||Quaternion.Angle(obj.rotation,Quaternion.Euler(o.pitch,o.yaw,o.roll))>.12f)bad.Add("stale/conflicting relocated "+o.kind+" "+o.id);
                float dd=ss.Min(s=>s.Dist(obj.position));clearance=Mathf.Min(clearance,dd);if(dd<1.5f)bad.Add("relocated object too near decorative rail "+o.id);
                var hits=Physics.RaycastAll(o.position+Vector3.up*.08f,Vector3.down,8).Where(h=>!h.transform.IsChildOf(obj)).ToArray();
                if(hits.Length==0||o.position.y-hits.Max(h=>h.point.y)>.10f)bad.Add("floating relocated fixture "+o.id);
                if(hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-o.position.y)<.2f))bad.Add("relocation on driving surface "+o.id);
                if(o.kind.Contains("Lamp"))lamps++;else signals++;
            }
            Debug.Log($"ROUTE10_DECORATIVE_FIXTURES movedLamps={lamps} movedSignalsOrSigns={signals} minDecorativeAxisClearance={clearance:F3} invalid={bad.Count} streetHistoryConflicts={w.History.Conflicts.Count()}");
            Assert(lamps==8&&signals==8&&bad.Count==0,string.Join("; ",bad.Take(15)));
        }
        static void NativeDecorativeIntegrity(){
            var s=Spec();Assert(Hash("Assets/Resources/Kemerovo/City.bytes")==s.citySha&&Hash(CityProject.ScenePath)==s.sceneSha,"Tram work changed source city data/scene");
            Graph();
            var n=Network();var c=n.Bake();var list=CounterChain(n);
            Assert(list.Count>1&&list.All(i=>Fin(c[i].Length)&&c[i].Length>.1f),"Degenerate native counter-loop");
            var raw=Resources.Load<TextAsset>("Kemerovo/Route10DecorativeRails");
            Assert(raw,"Historical independent survey missing");
            var survey=JsonUtility.FromJson<DecorativeSurvey>(raw.text);
            // Immutable manual centreline from d8f9965. Keep original elevation,
            // crossing count and all unaffected survey positions.
            var section=survey.sections.Single();
            foreach(var edit in s.manualAlignment.points){
                var p=section.points[edit.index];p.p.x=edit.x;p.p.z=edit.z;
            }
            foreach(var edit in s.manualAlignment.crossings)
                section.crossings[edit.index].point=new Vector2(edit.x,edit.z);
            var crossings=section.crossings;int flush=0;float crossingXZ=0,crossingY=0;
            Assert(crossings is {Length:>0},"Reference crossing placements missing");
            using(var vis=new TramVisual(n,c)){Assert(vis.DecorativeTileCount==0,"Counter tracks are rendered twice as both native and decorative layers");}
            foreach(var x in crossings){
                float best=float.MaxValue,y=0,blend=0;
                foreach(var i in list){var e=n.edges[i];if(e.crossings==null||!e.crossings.Any(rc=>Vector2.Distance(rc.point,x.point)<.04f))continue;
                    var cv=c[i];for(int j=1;j<cv.points.Length;j++){var a=cv.points[j-1];var v=cv.points[j]-a;var q=x.point-new Vector2(a.x,a.z);var v2=new Vector2(v.x,v.z);float f=Mathf.Clamp01(Vector2.Dot(v2,q)/Mathf.Max(.000001f,v2.sqrMagnitude));float dd=(q-f*v2).magnitude;
                        if(dd<best){best=dd;y=a.y+f*v.y+e.RailHeight;blend=cv.CrossingAt(Mathf.Lerp(cv.distances[j-1],cv.distances[j],f));}}
                }
                Assert(best<1f&&Mathf.Abs(y-x.top)<.045f&&blend>.93f,$"Crossing lost or misaligned at {x.point}: deviation={best:F3} railhead={y:F3} required={x.top:F3} blend={blend:F3}");
                crossingXZ=Mathf.Max(crossingXZ,best);crossingY=Mathf.Max(crossingY,Mathf.Abs(y-x.top));flush++;
            }
            Debug.Log($"ROUTE10_NATIVE_COUNTER_CROSSINGS count={flush} maxPlan={crossingXZ:F3} maxFlushHeightError={crossingY:F3}");
            var expected=survey.sections.Single().points;var actual=CounterHeads(DecorAsset()).Single();
            Assert(expected.Length>5000&&actual.Length>5000,"Insufficient native/source coverage");
            var cells=new Dictionary<Vector2Int,List<Segment2>>();
            Vector2Int Key(Vector3 p)=>new(Mathf.FloorToInt(p.x/10),Mathf.FloorToInt(p.z/10));
            foreach(var seg in Segments(new[]{actual})){var a=Key(seg.a);var b=Key(seg.b);for(int x=Math.Min(a.x,b.x)-1;x<=Math.Max(a.x,b.x)+1;x++)for(int z=Math.Min(a.y,b.y)-1;z<=Math.Max(a.y,b.y)+1;z++){var k=new Vector2Int(x,z);if(!cells.TryGetValue(k,out var l))cells[k]=l=new();l.Add(seg);}}
            float mx=0,dy=0;
            foreach(var p in expected){
                Assert(cells.TryGetValue(Key(p.p),out var local),"Native line missed part of the survey");
                float min=999,y=0;
                foreach(var seg in local){var a=new Vector2(seg.a.x,seg.a.z);var v=new Vector2(seg.b.x,seg.b.z)-a;var q=new Vector2(p.p.x,p.p.z)-a;float f=Mathf.Clamp01(Vector2.Dot(q,v)/Mathf.Max(.000001f,v.sqrMagnitude));var dist=(q-v*f).sqrMagnitude;if(dist<min){min=dist;y=Mathf.Lerp(seg.a.y,seg.b.y,f);}}
                mx=Mathf.Max(mx,Mathf.Sqrt(min));dy=Mathf.Max(dy,Mathf.Abs(y-p.top));
            }
            float seam=0;
            foreach(var i in list){var k=NativeNext(n,n.edges[i].b,TramNetwork.SouthernCounterLoop);Assert(k>=0&&n.edges[k].a==n.edges[i].b,"Native ring not joined");
                seam=Mathf.Max(seam,Vector3.Distance(c[i].At(c[i].Length)+Vector3.up*n.edges[i].RailHeight,c[k].At(0)+Vector3.up*n.edges[k].RailHeight));}
            var clone=U.Instantiate(n);
            try{var i=list[list.Count/2];var p=clone.Point(clone.edges[i],.5f);int added=clone.Split(i,.5f);Assert(added>=0&&clone.edges.Count==n.edges.Count+1&&clone.edges.Count(e=>e.route==TramNetwork.SouthernCounterLoop)==list.Count+1,"Cannot split the new rails with the editable graph API");
                Assert(Vector3.Distance(clone.nodes[clone.edges[i].b].point,p)<.01f,"Edited ring segment changed shape while splitting");
            }finally{U.DestroyImmediate(clone);}
            Assert(mx<.35f&&dy<.20f&&seam<.02f,$"New native geometry deviates from reference: XZ={mx:F3}, head Y={dy:F3}, seam={seam:F3}");
            Debug.Log($"ROUTE10_NATIVE_COUNTER_RING editable=1 closed=1 edges={list.Count} sourceSamples={expected.Length} maxPlan={mx:F3} maxHeadY={dy:F3} maxSeam={seam:F3}");
        }
        static void DecorativeJunction(){
            var w=Load();var src=Spec().decorativeJunctionProbes??Array.Empty<Probe>();int positive=0,negative=0;var bad=new List<string>();
            foreach(var p in src){
                var q=new Vector3(p.x,p.y,p.z);Cell(w,q);
                bool hit=Physics.RaycastAll(q+Vector3.up*4,Vector3.down,8).Any(v=>Hroad(w,v)&&Mathf.Abs(v.point.y-p.y)<.13f);
                if(p.kind=="forbidRoad"){negative++;if(hit)bad.Add("lost protected island or sidewalk "+p.name+" "+q);}
                else {positive++;if(!hit)bad.Add("intersection gap "+p.name+" "+q);}
            }
            Debug.Log($"ROUTE10_DECORATIVE_JUNCTION asphaltProbes={positive} protectedRegionProbes={negative} invalid={bad.Count}");
            Assert(positive>0&&negative>0&&bad.Count==0,string.Join("; ",bad.Take(12)));
        }
        public static void CheckDecorativeJunction(){BatchOnly();NativeDecorativeIntegrity();DecorativeJunction();}
        public static void RunNativeCounter(){
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("native counter geometry, origins, editability and crossings",NativeDecorativeIntegrity);
            Test("native counter physical clearance",DecorativeVisualLine);
            Test("native counter contact and mast continuity",DecorativeContact);
            Load();SessionState.SetBool(Active+".counterOnly",true);SessionState.SetBool(Active,true);Listen();EditorApplication.isPlaying=true;
        }
        public static void RunDecorative(){
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("native counter-loop geometry, editability and retained service",NativeDecorativeIntegrity);
            Test("native counter-track physical clearance",DecorativeVisualLine);
            Test("native redesigned road junction",DecorativeJunction);Test("decorative contact line and safe refitted poles",DecorativeContact);Test("relocated street fixtures physically grounded",DecorMovedFixtures);Test("active overhead continuity preserved",Wire);
            Load();SessionState.SetBool(Active,true);Listen();EditorApplication.isPlaying=true;
        }
        public static void Run()
        {
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("base-map and tram tools",Basic);Test("stage south miners",CityMinersSouthStageEditor.Verify);Test("stage Tsimlyanskaya",CityTsimlyanskayaStageEditor.Verify);Test("stage Barbarasha",CityBarbarashaEastStageEditor.Verify);Test("stage Raduga",CityRadugaSouthStageEditor.Verify);Test("actual graph / rail joints",Graph);Test("configured turnout defaults and combined circuit",ConfiguredSwitchDefaults);Test("road below tram / Kuznetskiy bridge",Bridges);Test("native road decks, gallery and steps",BridgePaths);Test("right and left road below Naberezhnaya gallery",CorrectFlyover);Test("Tom riverbed and actual bank profile",TomBanks);Test("unchanged car roads on other river bridges",OtherTomBridges);Test("refined native roads and asphalt continuity",RoadRefinement);Test("short verified pedestrian access and revision heads",WalkAccess);Test("actual at-grade rail crossings",AsphaltCrossings);Test("relocated signals and widened zebra footprint",RevisedRoadFixtures);Test("actual aligned platform geometry and stop revisions",NativePlatforms);Test("matching concrete beds on paired tracks",NativeBeds);Test("gallery guardrails and clear walkway",WalkGuards);Test("contact wires on actual network",Wire);Test("sampled physical and references",Physical);Test("CPU diagnostics",CPU);
            Load();SessionState.SetBool(Active,true);Listen();EditorApplication.isPlaying=true;
        }
        static double started;
        static int frames;
        [InitializeOnLoadMethod]static void Listen(){if(!SessionState.GetBool(Active,false))return;started=EditorApplication.timeSinceStartup;frames=0;EditorApplication.update-=Step;EditorApplication.update+=Step;}
        static void Step()
        {
            if(!SessionState.GetBool(Active,false))return;
            if(EditorApplication.timeSinceStartup-started>150){Debug.LogError("ROUTE10_PLAY_TIMEOUT");EditorApplication.Exit(1);return;}
            if(!EditorApplication.isPlaying||++frames<3)return;var tram=U.FindFirstObjectByType<TramDriver>();if(!tram)return;
            EditorApplication.update-=Step;SessionState.SetBool(Active,false);
            if(SessionState.GetBool(Active+".counterOnly",false)){
                SessionState.SetBool(Active+".counterOnly",false);
                Test("native southern counter-loop play controls",()=>NativeCounterDrive(tram));
                var st=SessionState.GetInt(Active+".fails",0);Debug.Log("ROUTE10_NATIVE_COUNTER_FINAL "+(st==0?"PASS":"FAIL")+" failures="+st);EditorApplication.Exit(st==0?0:1);return;
            }
            if(SessionState.GetBool(Active+".photo",false)){SessionState.SetBool(Active+".photo",false);
                Test("actual vehicle and new overhead visuals",()=>ShootVehicle(tram));var st=SessionState.GetInt(Active+".fails",0);EditorApplication.Exit(st==0?0:1);return;}
            if(SessionState.GetBool(Active+".gameplayOnly",false)){
                SessionState.SetBool(Active+".gameplayOnly",false);
                Test("both T start handlers and all edge IDs",()=>ManualPickerStarts(tram));
                Test("native tram stop selection, speed and camera",()=>NativeGameplay(tram));
                Test("native counter-loop: board, full lap, test speed, reverse and leave",()=>NativeCounterDrive(tram));
                var st=SessionState.GetInt(Active+".fails",0);Debug.Log("ROUTE10_GAMEPLAY_FINAL "+(st==0?"PASS":"FAIL")+" failures="+st);EditorApplication.Exit(st==0?0:1);return;
            }
            if(SessionState.GetBool(Active+".pairFinish",false)){SessionState.SetBool(Active+".pairFinish",false);Test("native tram stop selection, speed and camera",()=>NativeGameplay(tram));}
            Test("native counter-loop: board, full lap, test speed, reverse and leave",()=>NativeCounterDrive(tram));
            Test("real tram full circuit and leave controls",()=>{
                var n=Network();Assert(tram.Enter(n.start)&&tram.Journey!=null,"Cannot enter");
                var run=tram.Journey;AssertConfiguredEntry(n,run,n.start);
                // The old pantograph/lap test intentionally follows the original route 10.
                // Configured defaults are verified separately, including the combined circuit.
                TramDriver.SelectNativeRoute(run.map,TramNetwork.KemerovoRoute);
                var order=Chain(run.map,n.start);double len=order.Sum(i=>(double)run.curves[i].Length);
                double todo=Spec().closed?len:len-13.1;var a=run.Behind(0);int steps=0;
                var car=GetCar(tram);var head=car.body.Find("Полоз пантографа");
                Assert(head,"Collector absent");float maxV=0,maxH=0;
                while(todo>.003){float d=(float)Math.Min(2,todo);run.Advance(d);Assert(Math.Abs(run.LastMove-d)<.004f,"Tram stopped at "+run.Current);todo-=d;steps++;run.speed=steps%2==0?2f:22.22f;car.Pose(run);
                    var con=run.ContactBehind(TramCar.CollectorDistance);var err=con-head.position;
                    maxV=Mathf.Max(maxV,Mathf.Abs(err.y-.057f));maxH=Mathf.Max(maxH,new Vector2(err.x,err.z).magnitude);}
                float residual=Vector3.Distance(a,run.Behind(0));if(Spec().closed)Assert(residual<.2f,"Tram did not return to exact start: "+residual);
                Debug.Log($"ROUTE10_PANTOGRAPH positions={steps}, maxVerticalError={maxV:F3}m, maxHorizontalCenterOffset={maxH:F3}m");Assert(maxV<.003f&&maxH<.85f,"Collector leaves the contact area");tram.Leave();Assert(tram.Journey==null,"Cannot exit tram");Debug.Log($"ROUTE10_DRIVE actualDistance={len:F1} steps={steps} lapClosure={residual:F3}m");
            });
            var fail=SessionState.GetInt(Active+".fails",0);Debug.Log("ROUTE10_FINAL "+(fail==0?"PASS":"FAIL")+" failures="+fail);EditorApplication.Exit(fail==0?0:1);
        }
        static TramCar GetCar(TramDriver d)=>(TramCar)typeof(TramDriver).GetField("car",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(d);
        static void NativeGameplay(TramDriver tram){
            var n=Network();var baked=n.Bake();Assert(tram.StopCount==41,"Missing real route stop catalog");
            var path=Chain(n,n.start);
            int turn=path.FindIndex(i=>n.edges[i].a==1244);
            Assert(turn>0,"Return terminus missing");
            var outbound=path.Take(turn).ToHashSet();
            var inbound=path.Skip(turn).ToHashSet();
            int outStops=0,returnStops=0,realBoards=0;float maxCenterError=0,maxProjectedStopOffset=0;
            var selected=new[]{0,7,8,tram.StopCount/2,tram.StopCount/2+5,tram.StopCount-1}.Distinct().ToHashSet();
            var view=(Camera)typeof(TramDriver).GetField("view",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(tram);
            Assert(view,"Native driving camera unavailable");var spawnCam=view.transform.position;var spawnRot=view.transform.rotation;
            float DistXZ(Vector3 a,Vector3 b)=>new Vector2(a.x-b.x,a.z-b.z).magnitude;
            Vector3 ActualHead(int edge,float t){var c=baked[edge];float f=Mathf.Clamp01(t)*(c.distances.Length-1);int a=Mathf.FloorToInt(f),b=Mathf.Min(a+1,c.distances.Length-1);return c.At(Mathf.Lerp(c.distances[a],c.distances[b],f-a))+Vector3.up*n.edges[edge].RailHeight;}
            for(int j=0;j<tram.StopCount;j++){
                var stop=tram.StopAt(j);Assert(stop!=null,$"Missing stop {j}");Assert(tram.FindNearestRoute(stop.Position,stop.direction,out int edge,out float t),$"Invalid native stop {j}");
                Assert((stop.direction==0?outbound:inbound).Contains(edge),"Picker lost requested direction");
                if(stop.direction==0)outStops++;else returnStops++;
                var target=n.Point(n.edges[edge],t);maxProjectedStopOffset=Mathf.Max(maxProjectedStopOffset,DistXZ(target,stop.Position));
                if(!selected.Contains(j))continue;
                Assert(tram.BoardStop(j)&&tram.Journey!=null,"Board failed "+stop.name);
                var bodyPoint=tram.Journey.Behind(TramJourney.Length*.5f);float diff=Vector3.Distance(bodyPoint,ActualHead(edge,t));Assert(DistXZ(bodyPoint,target)<.16f,"Boarding raw-axis projection error");
                maxCenterError=Mathf.Max(maxCenterError,diff);
                Assert(diff<.16f,$"Stop boarding body center missed selected projection {stop.name}: {diff:F3}");
                Assert(!tram.TestMode&&!tram.IsCabin,"New boarding did not reset test/camera state");
                tram.Leave();Assert(tram.Journey==null&&Vector3.Distance(view.transform.position,spawnCam)<.005f&&Quaternion.Angle(view.transform.rotation,spawnRot)<.02f,"Leave failed to restore playing camera");
                realBoards++;
            }
            Assert(outStops>18&&returnStops>18&&realBoards>=6,"Directions/selected actual board sample missing");
            var point=new Vector3(-2131,0,-2558);
            for(int direction=0;direction<2;direction++){
                Assert(tram.FindNearestRoute(point,direction,out int i,out float t),"Nearest route selection failed");
                Assert((direction==0?outbound:inbound).Contains(i),"Nearest route ignored direction");
                Assert(tram.BoardNearest(point,direction),"BoardNearest failed");
                var target=n.Point(n.edges[i],t);var bodyPoint=tram.Journey.Behind(TramJourney.Length*.5f);float diff=Vector3.Distance(bodyPoint,ActualHead(i,t));Assert(DistXZ(bodyPoint,target)<.16f,"Nearest raw-axis projection error");
                maxCenterError=Mathf.Max(maxCenterError,diff);Assert(diff<.16f,"Nearest boarding projection error "+diff);
                if(direction==1){tram.Leave();continue;}
                Assert(tram.Journey.map.Next(2407)==2385,"Main boarding erased configured default");
                // This speed regression deliberately drives the independent native route.
                TramDriver.SelectNativeRoute(tram.Journey.map,TramNetwork.KemerovoRoute);
                // Third person orbit changes the actual camera; cabin does not respond.
                tram.SetCabin(false);tram.SetThirdPersonOrbit(-20,25,18);var pos=view.transform.position;var rot=view.transform.rotation;
                tram.SetThirdPersonOrbit(95,40,23);float orbitDelta=Vector3.Distance(pos,view.transform.position),orbitAngle=Quaternion.Angle(rot,view.transform.rotation);
                Assert(orbitDelta>4f&&orbitAngle>50f,"Third-person orbit did not rotate actual camera");
                tram.SetCabin(true);pos=view.transform.position;rot=view.transform.rotation;tram.SetThirdPersonOrbit(-40,55,10);
                Assert(tram.IsCabin&&Vector3.Distance(pos,view.transform.position)<.001f&&Quaternion.Angle(rot,view.transform.rotation)<.01f,"Orbit changes cabin camera");
                tram.SetCabin(false);Assert(!tram.IsCabin&&Vector3.Distance(pos,view.transform.position)>2f,"Cannot return to third-person");
                Debug.Log($"ROUTE10_GAMEPLAY_CAMERA thirdPersonMovement={orbitDelta:F3}m orbitAngle={orbitAngle:F3}° cabinUnchanged=True");
                // Actual runtime control path used by W/S/Space, not a manually set speed.
                void CheckSpeedDisplay(int kmh)
                {
                    Assert(tram.SpeedModeLabel.EndsWith($"до {kmh} км/ч") &&
                        Mathf.Abs(tram.CurrentMaxSpeed * 3.6f - kmh) < .001f, "Wrong active mode on HUD");
                }
                tram.SetTestMode(false);CheckSpeedDisplay(80);float normal=0;
                for(int j=0;j<350;j++){tram.StepControls(.2f,true,false,false);normal=Mathf.Max(normal,tram.Journey.speed);}
                Assert(normal>21.5f&&normal<=TramDriver.NormalMaxSpeed+.001f&&Mathf.Abs(tram.Journey.speed-TramDriver.NormalMaxSpeed)<.035f,"Normal 80km/h cap regressed");

                tram.CycleSpeedMode();CheckSpeedDisplay(300);Assert(tram.Mode==TramDriver.SpeedMode.Test300&&Mathf.Abs(tram.SpeedLimitKmh-300)<.01f,"F-cycle first test gear is not 300");
                float fast300=0;int at300=0;
                for(int j=0;j<52;j++){tram.StepControls(.5f,true,false,false);fast300=Mathf.Max(fast300,tram.Journey.speed);if(tram.Journey.speed>83.2f)at300++;}
                Assert(fast300>83.25f&&fast300<=TramDriver.Test300MaxSpeed+.001f&&at300>=20,"300 km/h mode did not sustain speed");
                float brakeBefore=tram.Journey.speed;tram.StepControls(.5f,false,true,false);Assert(tram.Journey.speed<brakeBefore-1,"300 km/h ordinary brake ineffective");
                for(int j=0;j<12;j++)tram.StepControls(.5f,true,false,false);
                for(int j=0;j<6;j++)tram.StepControls(.5f,false,false,true);
                Assert(tram.Journey.speed<.03f,"300 km/h emergency brake not working");
                tram.CycleSpeedMode();CheckSpeedDisplay(1000);Assert(tram.Mode==TramDriver.SpeedMode.Test1000&&Mathf.Abs(tram.SpeedLimitKmh-1000)<.01f,"F-cycle second test gear is not 1000");
                float fast1000=0;int at1000=0,wraps=0;double actualTravel=0;
                var journey=tram.Journey;
                double Movement(int edge,float oldNose){
                    int end=journey.Current;if(edge==end)return journey.nose-oldNose;
                    double d=journey.curves[edge].Length-oldNose;var seen=new HashSet<int>{edge};
                    while(edge!=end){int next=journey.map.Next(journey.map.edges[edge].b);Assert(next>=0&&seen.Add(next),"Express mode skipped a disconnected directed path");if(next==journey.map.start)wraps++;edge=next;if(edge!=end)d+=journey.curves[edge].Length;}
                    return d+journey.nose;
                }
                for(int j=0;j<235;j++){
                    int edge=journey.Current;float nose=journey.nose;tram.StepControls(.5f,true,false,false);
                    fast1000=Mathf.Max(fast1000,journey.speed);double travel=Movement(edge,nose);Assert(travel>=0&&travel<140.1,"Express control teleported outside native directed path");
                    if(journey.speed>277.6f){at1000++;Assert(travel>135,"1000 km/h stalled on native path");actualTravel+=travel;}
                }
                Assert(fast1000>277.70f&&fast1000<=TramDriver.Test1000MaxSpeed+.002f&&at1000>=180&&actualTravel>24000&&wraps>=1,"1000 km/h mode failed full directed route wrap");
                int prevEdge=journey.Current;float prevNose=journey.nose;tram.CycleSpeedMode();
                CheckSpeedDisplay(80);Assert(tram.Mode==TramDriver.SpeedMode.Normal80&&!tram.TestMode&&journey.speed<=TramDriver.NormalMaxSpeed+.001f&&journey.Current==prevEdge&&Mathf.Abs(journey.nose-prevNose)<.0001f,"Downshift failed normal cap or moved train");
                tram.SetSpeedMode(TramDriver.SpeedMode.Test1000);for(int j=0;j<28;j++)tram.StepControls(.5f,true,false,false);
                for(int j=0;j<6;j++)tram.StepControls(.5f,false,false,true);
                Assert(tram.Journey.speed<.03f,"1000 km/h emergency brake not working");
                tram.Journey.reverse=true;tram.StepControls(.5f,true,false,false);Assert(tram.Journey.LastMove<0,"Test mode cannot reverse via native route");
                for(int j=0;j<6;j++)tram.StepControls(.5f,false,false,true);
                Debug.Log($"ROUTE10_GAMEPLAY_SPEED normalKmh={normal*3.6f:F3} test300Kmh={fast300*3.6f:F3} test1000Kmh={fast1000*3.6f:F3} sustained300Steps={at300} sustained1000Steps={at1000} exactNativeProgressAt1000={actualTravel:F1}m wraps={wraps} downshiftNoTeleport=True brakeBoth=True reverse=True");
                tram.Leave();tram.CycleSpeedMode();CheckSpeedDisplay(80);Assert(tram.Mode==TramDriver.SpeedMode.Normal80&&tram.Journey==null,"Speed mode affects walking/flying outside tram");
            }
            Debug.Log($"ROUTE10_GAMEPLAY_BOARD catalogue={tram.StopCount} outbound={outStops} return={returnStops} realStopBoardings={realBoards} nearestDirections=2 maxCenterError={maxCenterError:F3} maxSourceStopProjection={maxProjectedStopOffset:F3}");
            Assert(maxCenterError<.16f&&maxProjectedStopOffset<20f,"Excessive start position error");
        }
        // Read the expected position independently of the driver's temporary route clone.
        // A 13 m vehicle started just before a turnout may already straddle its selected exit.
        static void AssertConfiguredEntry(TramNetwork n,TramJourney j,int entry,float advanced=0){
            Assert(j.map.Next(2407)==2385&&j.map.Next(2834)==2813,"T start erased configured defaults");
            foreach(float back in new[]{TramJourney.Length,TramJourney.Length*.5f,0f}){
                int edge=entry;float distance=TramJourney.Length+advanced-back;int guard=0;
                while(distance>j.curves[edge].Length){
                    distance-=j.curves[edge].Length;edge=n.Next(n.edges[edge].b);
                    Assert(edge>=0&&++guard<n.edges.Count,"Configured start route disconnected");
                }
                var expected=j.curves[edge].At(distance)+Vector3.up*n.edges[edge].RailHeight;
                Assert(Vector3.Distance(expected,j.Behind(back))<.035f,$"T start lost selected rail entry={entry} back={back} expectedEdge={edge}");
                if(back==0)Assert(j.Current==edge||(Mathf.Abs(distance-j.curves[edge].Length)<.001f&&n.Next(n.edges[edge].b)==j.Current&&j.nose<.001f),"T start selected wrong nose edge");
            }
        }
        // Test the actual default choices from both start buttons and both nearby approaches.
        // With the owner's defaults, remaining on either separate native loop requires choosing
        // that loop at its junction; verify those independent circuits explicitly thereafter.
        static void ManualPickerStarts(TramDriver tram){
            var n=Network();
            foreach(int route in new[]{TramNetwork.KemerovoRoute,TramNetwork.SouthernCounterLoop}){
                int entry=route==TramNetwork.KemerovoRoute?n.start:n.edges.FindIndex(e=>e.route==route);
                Assert(entry>=0&&n.edges[entry].route==route&&tram.Enter(entry),"T start handler failed "+route);
                try{
                    var j=tram.Journey;Assert(j!=null,"Missing journey after T start");
                    AssertConfiguredEntry(n,j,entry);
                    // The T buttons choose the starting rail; they no longer override future
                    // switches. Explicitly select each native direction for this old lap check.
                    TramDriver.SelectNativeRoute(j.map,route);
                    var expected=Enumerable.Range(0,n.edges.Count).Where(i=>n.edges[i].route==route).ToHashSet();
                    double length=expected.Sum(i=>(double)j.curves[i].Length);float smallest=expected.Min(i=>j.curves[i].Length);
                    Assert(smallest>.1f&&expected.Count>100,"Degenerate T start circuit");
                    var seen=new HashSet<int>{j.Current};var begin=j.Behind(0);int first=j.Current,steps=0;double done=0;float worstSeam=0;
                    while(done<length-.00001){
                        Assert(++steps<=expected.Count+4,"Extra edges while driving one planned circuit");
                        int prev=j.Current;float d=(float)Math.Min(length-done,Math.Max(.007f,j.Remaining+.007f));
                        j.Advance(d);Assert(Mathf.Abs(j.LastMove-d)<.003f&&expected.Contains(j.Current),"Wrong track or stalled at edge "+prev);
                        if(prev!=j.Current){
                            Assert(n.edges[prev].b==n.edges[j.Current].a,"Disconnected junction "+prev+" -> "+j.Current);
                            var a=j.curves[prev].At(j.curves[prev].Length)+Vector3.up*n.edges[prev].RailHeight;
                            var b=j.curves[j.Current].At(0)+Vector3.up*n.edges[j.Current].RailHeight;
                            worstSeam=Mathf.Max(worstSeam,Vector3.Distance(a,b));
                        }
                        done+=d;seen.Add(j.Current);
                    }
                    var residual=Vector3.Distance(begin,j.Behind(0));
                    Assert(seen.SetEquals(expected)&&first==j.Current&&residual<.08f&&worstSeam<.02f,"T start changed circuit or failed closure: route="+route+" seen="+seen.Count+" expected="+expected.Count+" residual="+residual+" seam="+worstSeam);
                    Debug.Log($"ROUTE10_MANUAL_T_START route={route} start={entry} visitedAll={seen.Count} metres={length:F3} maxSeam={worstSeam:F4} closure={residual:F4}");
                }finally{tram.Leave();}
                Assert(tram.Journey==null,"Could not leave T start journey");
            }
            foreach(var pair in new[]{(node:2407,route:TramNetwork.KemerovoRoute),(node:2834,route:TramNetwork.SouthernCounterLoop)}){
                int entry=n.edges.FindIndex(e=>e.b==pair.node&&e.route==pair.route);
                Assert(entry>=0&&tram.Enter(entry),"Could not start on configured switch approach "+pair.node);
                try{
                    var j=tram.Journey;Assert(j!=null,"Missing switch approach journey");
                    AssertConfiguredEntry(n,j,entry);
                    float delta=Mathf.Max(0,j.curves[entry].Length+.05f-TramJourney.Length);
                    if(delta>0){j.Advance(delta);Assert(Mathf.Abs(j.LastMove-delta)<.003f,"Default turnout passage stalled");AssertConfiguredEntry(n,j,entry,delta);}
                    Debug.Log($"ROUTE10_DEFAULT_ENTRY node={pair.node} entry={entry} noseEdge={j.Current} nose={j.nose:F3} correctRail=True");
                }finally{tram.Leave();}
            }
        }
        // Focused grouped Edit + Play gate. Current route is the owner's manual map, not an
        // earlier generator output. Fixed southern survey and physical clearances remain independent.
        public static void RunManualPolish(){
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("base-map and native tram tools",Basic);Test("full route graph and joints",Graph);Test("configured turnout defaults and combined circuit",ConfiguredSwitchDefaults);
            Test("counter route topology, 7053 frozen owner observations and native crossings",NativeDecorativeIntegrity);
            Test("active route: both rails and all fixed roadway sockets",AsphaltCrossings);
            Test("southern route: physical asphalt and curb clearance under both rails",NativeCounterCrossingPavement);
            Test("actual southern clearance",DecorativeVisualLine);Test("active overhead on the driven route",Wire);
            Test("continuous southern overhead and actual separation",DecorativeContact);
            Test("all generated plus authored boarding sites clear of tracks",NativeAllStopClearance);
            Test("physical boarding ramps including both ends at Kemdor",WalkAccess);
            Test("road lanes at paired loading islands",NativeStopTopSurfaces);Test("separated roads at Rakit",NativeRakitRoadWidth);
            Test("bridge grade independent of flat automobile deck",NativeFlatBridgeAndClimb);
            Test("all rendered contact bases on safe ground, off traffic and track",CheckManualFixtures);
            Load();SessionState.SetBool(Active+".gameplayOnly",true);SessionState.SetBool(Active,true);Listen();EditorApplication.isPlaying=true;
        }
        public static void CheckManualFixtures(){ManualFixtureScan(true);}
        public static void CheckGameplayOnly(){
            BatchOnly();Load();SessionState.SetInt(Active+".fails",0);SessionState.SetBool(Active+".gameplayOnly",true);SessionState.SetBool(Active,true);Listen();EditorApplication.isPlaying=true;
        }
        public static void PhotoPlay(){BatchOnly();Load();SessionState.SetInt(Active+".fails",0);SessionState.SetBool(Active,true);SessionState.SetBool(Active+".photo",true);Listen();EditorApplication.isPlaying=true;}
        static void ShootVehicle(TramDriver driver){
            var n=Network();var curves=n.Bake();var w=U.FindFirstObjectByType<CityWorld>();var target=new Vector3(-1873.131f,6.6f,-1953.758f);
            int k=Chain(n,n.start).OrderBy(i=>(curves[i].At(curves[i].Length*.5f)-target).sqrMagnitude).First();
            Assert(driver.Enter(k),"Cannot spawn vehicle for photograph");var motion=driver.Journey;
            // Enough trail for both bogies and the collector to follow a genuine curve.
            for(int i=0;i<5;i++)motion.Advance(3);var car=GetCar(driver);car.Pose(motion);var at=car.body.position+Vector3.up*2.8f;var forward=car.body.forward;
            var photo=new CameraShot[]{new CameraShot{name="07_tram_and_contact",x=at.x,y=at.y,z=at.z,dx=forward.x,dz=forward.z,back=-12,side=20,up=7}};
            CaptureSet(w,photo);driver.Leave();
        }
        public static void CaptureTargeted(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("11_")||v.name.StartsWith("12_")||v.name.StartsWith("13_")||v.name.StartsWith("14_")||v.name.StartsWith("15_")||v.name.StartsWith("16_")).ToArray());}
        [Serializable] public class GeometryEdgeSnapshot {
            public int index,a,b,route,authoredStage,bed;public float railHeight,radius,grade,length;public Vector3 from,to,start,end;public Vector3[] points;
        }
        [Serializable] public class GeometryWaySnapshot {public Vector3[] points;}
        [Serializable] public class GeometrySnapshot {public GeometryEdgeSnapshot[] edges;public GeometryWaySnapshot[] decorative;public string activeHash,visualAssetHash;}
        static GeometrySnapshot SnapshotNetwork(TramNetwork n){
            var c=n.Bake();return new GeometrySnapshot{edges=Enumerable.Range(0,n.edges.Count).Select(i=>{
                var e=n.edges[i];return new GeometryEdgeSnapshot{index=i,a=e.a,b=e.b,from=e.from,to=e.to,route=e.route,authoredStage=e.authoredStage,bed=(int)e.bed,railHeight=e.RailHeight,
                    start=n.nodes[e.a].point,end=n.nodes[e.b].point,length=c[i].Length,grade=c[i].grade,radius=Fin(c[i].radius)?c[i].radius:100000f,points=c[i].points};}).ToArray()};
        }
        [Serializable] public class RealJunctionProbe {public string id,name;public float x,z,y;public bool asphalt;}
        [Serializable] public class RealJunctionResults {public RealJunctionProbe[] nodes;}
        public static void AuditRoadNodes(){
            BatchOnly();var w=Load();var found=new List<RealJunctionProbe>();int missed=0;
            foreach(var group in (Spec().allJunctionReferences??Array.Empty<Probe>()).GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z))).OrderBy(g=>g.Key.y).ThenBy(g=>g.Key.x)){
                var k=group.Key;Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var p in group){var q=new Vector3(p.x,p.y,p.z);var hits=Physics.RaycastAll(q+Vector3.up*6,Vector3.down,14);
                var roads=hits.Where(v=>Hroad(w,v)).ToArray();bool ok=roads.Length>0;float y=ok?roads.Max(v=>v.point.y):0;
                if(!ok){missed++;Debug.Log($"ROUTE10_BASE_ROAD_GAP OSM={p.id} {p.name} XZ={p.x:F3},{p.z:F3}");}
                found.Add(new RealJunctionProbe{id=p.id,name=p.name,x=p.x,z=p.z,y=y,asphalt=ok});}
            }
            File.WriteAllText(Path.Combine(Home,Environment.GetEnvironmentVariable("ROUTE10_JUNCTION_SNAPSHOT")??"junction-audit.json"),JsonUtility.ToJson(new RealJunctionResults{nodes=found.ToArray()}));
            Debug.Log($"ROUTE10_BASE_ROAD_NODES probes={found.Count} missed={missed}");
        }
        static void SetTransition(TramNetwork.Edge e,float value){
            var field=typeof(TramNetwork.Edge).GetField("surfaceTransition");
            Assert(field!=null,"serialized surface transition control is absent");
            field.SetValue(e,value);
        }
        readonly struct PreviewLook{
            public readonly Color color;public readonly float width,height,openness;
            public PreviewLook(object v){var t=v.GetType();color=(Color)t.GetField("color").GetValue(v);width=(float)t.GetField("width").GetValue(v);height=(float)t.GetField("height").GetValue(v);openness=(float)t.GetField("openness").GetValue(v);}
        }
        static PreviewLook SampleLook(TramVisual visual,int i,float s){
            var m=typeof(TramVisual).GetMethod("PreviewSurface",new[]{typeof(int),typeof(float)});Assert(m!=null,"renderer surface diagnostic is absent");return new PreviewLook(m.Invoke(visual,new object[]{i,s}));
        }
        static float ColorDistance(Color a,Color b)=>Vector4.Distance((Vector4)a,(Vector4)b);
        static void VerifySurfaceTransitions(){
            var n=ScriptableObject.CreateInstance<TramNetwork>();
            try{
                var a=n.AddPoint(new Vector3(0,.1f,0));var b=n.AddPoint(new Vector3(24,.1f,0));var c=n.AddPoint(new Vector3(48,.1f,0));var d=n.AddPoint(new Vector3(72,.1f,0));
                var e0=new TramNetwork.Edge{bed=TramNetwork.Bed.Separate};var e1=new TramNetwork.Edge{bed=TramNetwork.Bed.Concrete};var e2=new TramNetwork.Edge{bed=TramNetwork.Bed.Asphalt};
                n.Connect(a,b,e0);n.Connect(b,c,e1);n.Connect(c,d,e2);
                // These are the exact serialized value and property edited by the new editor slider.
                foreach(var e in n.edges)SetTransition(e,8);
                var curves=n.Bake();using var visual=new TramVisual(n,curves);
                float maxWidthGap=0,maxYGap=0,maxColorGap=0,maxOpenGap=0;int samples=0;float maxStep=0;
                for(int i=1;i<curves.Length;i++){
                    var a0=SampleLook(visual,i-1,curves[i-1].Length);var b0=SampleLook(visual,i,0);
                    maxWidthGap=Mathf.Max(maxWidthGap,Mathf.Abs(a0.width-b0.width));maxYGap=Mathf.Max(maxYGap,Mathf.Abs(a0.height-b0.height));
                    maxColorGap=Mathf.Max(maxColorGap,ColorDistance(a0.color,b0.color));maxOpenGap=Mathf.Max(maxOpenGap,Mathf.Abs(a0.openness-b0.openness));
                }
                for(int k=0;k<curves.Length;k++){
                    var old=SampleLook(visual,k,0);
                    for(float s=.2f;s<=curves[k].Length;s+=.2f){
                        var cur=SampleLook(visual,k,s);maxStep=Mathf.Max(maxStep,ColorDistance(cur.color,old.color));old=cur;samples++;
                    }
                }
                var longPreview=SampleLook(visual,0,curves[0].Length-2);
                foreach(var e in n.edges)SetTransition(e,.5f);
                var shortC=n.Bake();using var shortVisual=new TramVisual(n,shortC);var shortPreview=SampleLook(shortVisual,0,shortC[0].Length-2);
                float userWidthEffect=Mathf.Abs(longPreview.width-shortPreview.width);
                float userColorEffect=ColorDistance(longPreview.color,shortPreview.color);
                Assert(maxWidthGap<.005f&&maxYGap<.015f&&maxColorGap<.005f&&maxOpenGap<.005f&&maxStep<.08f,"The visible joint still jumps");
                Assert(userWidthEffect>.08f&&userColorEffect>.02f,"Changing the user transition slider has no actual effect on surface");
                var shader=Shader.Find("Panos/TramSurface");Assert(shader,"URP track surface shader not found");
                Debug.Log($"ROUTE10_SURFACE_TRANSITIONS vertexProfileSamples={samples} maxWidthSeam={maxWidthGap:F4} maxHeightSeam={maxYGap:F4} maxColorSeam={maxColorGap:F4} maxOpennessSeam={maxOpenGap:F4} maxSampleColorJump={maxStep:F4} longVsShortWidth={userWidthEffect:F3} longVsShortColor={userColorEffect:F3}");
            }finally{U.DestroyImmediate(n);}
            var net=Network();var c10=net.Bake();using var vis10=new TramVisual(net,c10);int count=0;float maxAbove=-999,minHeight=999;
            foreach(var p in Spec().crossings??Array.Empty<Probe>()){
                int i=int.Parse(p.id);var cv=c10[i];var target=new Vector2(p.x,p.z);int j=Enumerable.Range(0,cv.points.Length).OrderBy(k=>(new Vector2(cv.points[k].x,cv.points[k].z)-target).sqrMagnitude).First();
                // Use the cumulative distances sampled by the actual Curve and the same public preview implementation.
                float s=cv.distances[j];var surf=SampleLook(vis10,i,s);count++;minHeight=Mathf.Min(minHeight,surf.height);maxAbove=Mathf.Max(maxAbove,surf.height-.075f);
            }
            Debug.Log($"ROUTE10_SURFACE_CROSSINGS atGradeSamples={count} maxBeddingAboveNativeRoad={maxAbove:F4}m minBeddingHeight={minHeight:F4}m");
            Assert(count>=80&&maxAbove<.006f,"Surface bedding still covers native asphalt from above");
        }
        static void NativeSmoothJoint(){
            var n=ScriptableObject.CreateInstance<TramNetwork>();
            try{
                var a=n.AddPoint(new Vector3(0,.1f,0));var b=n.AddPoint(new Vector3(15,.1f,0));var c=n.AddPoint(new Vector3(24,.1f,12));
                n.Connect(a,b,new TramNetwork.Edge());n.Connect(b,c,new TramNetwork.Edge());
                var center=n.nodes[b].point;var before=Vector3.Angle(-n.edges[0].to,n.edges[1].from);
                var method=typeof(TramNetwork).GetMethod("SmoothJoint",new[]{typeof(int),typeof(float)});Assert(method!=null,"missing joint smoothing API used by new native button");
                bool ok=(bool)method.Invoke(n,new object[]{b,.33f});var after=Vector3.Angle(-n.edges[0].to,n.edges[1].from);
                Assert(ok&&before>30&&after<.015f&&n.nodes[b].point==center,"new native joint action did not match tangents");
                var f=n.AddPoint(new Vector3(31,.1f,0));n.Connect(b,f,new TramNetwork.Edge());var oldIn=n.edges[0].to;var oldOut=n.edges[1].from;
                Assert(!(bool)method.Invoke(n,new object[]{b,.33f})&&n.edges[0].to==oldIn&&n.edges[1].from==oldOut,"joint smoothing modified a turnout");
                Debug.Log($"ROUTE10_EDITOR_SMOOTH_JOINT tangentDeltaBefore={before:F3}° after={after:F4}° inputNodeDisplacement=0 turnoutRejected=True");
            }finally{U.DestroyImmediate(n);}
        }
        public static void CheckSmoothSurfaces(){BatchOnly();VerifySurfaceTransitions();NativeSmoothJoint();}
        public static void SnapshotSketchEntry(){
            BatchOnly();var w=Load();const string path="Assets/Editor/Route10QA_InputFixture.asset";
            Assert(!AssetDatabase.LoadMainAssetAtPath(path),"QA input fixture already exists");var n=ScriptableObject.CreateInstance<TramNetwork>();AssetDatabase.CreateAsset(n,path);
            var editor=ScriptableObject.CreateInstance<CityEditorWindow>();
            var type=typeof(CityEditorWindow);const System.Reflection.BindingFlags f=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic;
            string h=Hash("Assets/Resources/Kemerovo/TramNetwork.asset");
            void Set(string key,object value){var field=type.GetField(key,f);Assert(field!=null,"native editor field missing "+key);field.SetValue(editor,value);}
            try{
                Set("world",w);Set("tracks",n);Set("pairRails",true);Set("intervalRails",3.6f);Set("offsetRails",0f);Set("railTool",1);Set("snapFrom",-1);Set("snapTo",-1);
                var sk=(List<Vector3>)type.GetField("sketchRails",f).GetValue(editor);sk.Clear();
                sk.AddRange(new[]{new Vector3(-1934,.1f,-4825),new Vector3(-1916,.1f,-4825),new Vector3(-1898,.1f,-4825),new Vector3(-1898,.1f,-4807),new Vector3(-1898,.1f,-4789)});
                var native=type.GetMethod("DropTracks",f);Assert(native!=null,"missing native placement entry point");native.Invoke(editor,null);
                var stored=AssetDatabase.LoadAssetAtPath<TramNetwork>(path);Assert(stored&&stored.edges.Count>3&&stored.nodes.Count>4,"native editor did not lay both tracks");
                var snap=SnapshotNetwork(stored);snap.activeHash=h;
                var file=Path.Combine(Home,Environment.GetEnvironmentVariable("ROUTE10_SKETCH_SNAPSHOT")??"sketch-network.json");File.WriteAllText(file,JsonUtility.ToJson(snap));
                Assert(Hash("Assets/Resources/Kemerovo/TramNetwork.asset")==h,"native sketch fixture modified actual city route");
                Debug.Log($"ROUTE10_EDITOR_ENTRY DropTracks paired sketch saved {stored.edges.Count} edges; original route binary unchanged; {file}");
            }finally{U.DestroyImmediate(editor);AssetDatabase.DeleteAsset(path);}
        }
        public static void SnapshotGeometry(){
            BatchOnly();var n=Network();var c=n.Bake();using var vis=new TramVisual(n,c);
            var ds=CounterHeads(DecorAsset());
            var snap=new GeometrySnapshot{activeHash=Hash("Assets/Resources/Kemerovo/TramNetwork.asset"),visualAssetHash=Hash("Assets/Resources/Kemerovo/Route10DecorativeRails.json"),
                edges=Enumerable.Range(0,n.edges.Count).Select(i=>{
                    var e=n.edges[i];return new GeometryEdgeSnapshot{index=i,a=e.a,b=e.b,from=e.from,to=e.to,route=e.route,authoredStage=e.authoredStage,bed=(int)e.bed,railHeight=e.RailHeight,
                        start=n.nodes[e.a].point,end=n.nodes[e.b].point,length=c[i].Length,grade=c[i].grade,radius=Fin(c[i].radius)?c[i].radius:100000f,points=c[i].points};}).ToArray(),
                decorative=ds.Select(p=>new GeometryWaySnapshot{points=p}).ToArray()};
            var path=Path.Combine(Home,Environment.GetEnvironmentVariable("ROUTE10_SNAPSHOT")??"rail-geometry.json");
            File.WriteAllText(path,JsonUtility.ToJson(snap));
            Debug.Log($"ROUTE10_GEOMETRY_SNAPSHOT edges={snap.edges.Length} decorativeSamples={snap.decorative.Sum(v=>v.points.Length)} output={path}");
        }
        [Serializable] public class CornerResult {public string id,kind;public float x,z;public bool asphalt,accepted;}
        [Serializable] public class CornerAudit{public CornerResult[] corners; public int accepted,walkTileCount,walkTriangles,walkRaySamples,walkRoadOverlap;public float area;}
        static CornerAudit AuditCornerMeshes(bool final){
            var w=Load();var results=new List<CornerResult>();var accepted=new HashSet<string>();float area=0;int acceptedSectors=0,tiles=0,triangles=0,walkSamples=0,overlap=0,miss=0;
            var bad=new List<string>();
            var byCell=(Spec().filletProbes??Array.Empty<Probe>()).GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z))).ToDictionary(g=>g.Key,g=>g.ToArray());
            var cells=byCell.Keys.Union((Spec().walkwayCells??Array.Empty<Probe>()).Select(p=>w.CellAt(new Vector3(p.x,0,p.z)))).OrderBy(p=>p.y).ThenBy(p=>p.x).ToArray();
            foreach(var k in cells){
                var c=Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                // No compile-time dependency on the new runtime hook; run same verification on untouched base.
                var fi=typeof(CityChunk).GetField("Route10AcceptedFillets");
                var local=fi?.GetValue(c) as List<string>??new List<string>();
                foreach(var id in local)accepted.Add(id);acceptedSectors+=local.Count;
                area+=(float)(typeof(CityChunk).GetProperty("Route10FilletArea")?.GetValue(c)??0f);
                if(byCell.TryGetValue(k,out var checks))foreach(var v in checks){
                    var q=new Vector3(v.x,v.y,v.z);var ray=Physics.RaycastAll(q+Vector3.up*4,Vector3.down,8);bool hit=ray.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-v.y)<.13f);
                    results.Add(new CornerResult{id=v.id,kind=v.kind,x=v.x,z=v.z,asphalt=hit,accepted=local.Contains(v.id)});
                }
                foreach(var f in c.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="Трамвай №10 · примыкания тротуаров")){
                    var mesh=f.sharedMesh;if(!mesh)continue;tiles++;var v=mesh.vertices;var t=mesh.triangles;
                    for(int i=0;i<t.Length;i+=3){
                        triangles++;var a=f.transform.TransformPoint(v[t[i]]);var b=f.transform.TransformPoint(v[t[i+1]]);var d=f.transform.TransformPoint(v[t[i+2]]);
                        foreach(var p in new[]{(a+b+d)/3f,a*.6f+b*.2f+d*.2f,a*.2f+b*.6f+d*.2f,a*.2f+b*.2f+d*.6f}){
                            walkSamples++;
                            var hits=Physics.RaycastAll(p+Vector3.up*.5f,Vector3.down,1);
                            if(!hits.Any(h=>h.collider.name==f.name&&Mathf.Abs(h.point.y-p.y)<.015f)){miss++;if(bad.Count<10)bad.Add("walk missing collider "+p);}
                            if(hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-p.y)<.3f)){overlap++;if(bad.Count<10)bad.Add("walk overlaps car asphalt "+p);}
                        }
                    }
                }
            }
            var ret=new CornerAudit{corners=results.ToArray(),accepted=acceptedSectors,area=area,walkTileCount=tiles,walkTriangles=triangles,walkRaySamples=walkSamples,walkRoadOverlap=overlap};
            var file=Path.Combine(Home,final?"junction-corners-final.json":"junction-corners-before.json");
            File.WriteAllText(file,JsonUtility.ToJson(ret));
            if(final){
                var prior=JsonUtility.FromJson<CornerAudit>(File.ReadAllText(Path.Combine(Home,"junction-corners-before.json")));int gained=0,lost=0,negativeIntrusions=0,uncoveredAccepted=0,ambiguousAccepted=0,slivers=0;
                foreach(var v in ret.corners){
                    var old=prior.corners.FirstOrDefault(b=>b.kind==v.kind&&Mathf.Abs(b.x-v.x)<.001f&&Mathf.Abs(b.z-v.z)<.001f);
                    if(old==null){bad.Add("no baseline probe "+v.id);continue;}
                    if(v.kind=="negative"){if(!old.asphalt&&v.asphalt){negativeIntrusions++;if(bad.Count<10)bad.Add("negative asphalt intrusion "+v.id);}}
                    else{
                        if(!old.asphalt&&v.asphalt)gained++;
                        if(old.asphalt&&!v.asphalt)lost++;
                        if(v.accepted&&!v.asphalt){if(ret.corners.Count(q=>q.id==v.id&&q.kind==v.kind)>1)ambiguousAccepted++;else uncoveredAccepted++;}
                        if(v.kind=="sliver"&&v.asphalt)slivers++;
                    }
                }
                Debug.Log($"ROUTE10_ROUNDED_JUNCTIONS tested={results.Count} appliedSectors={acceptedSectors} distinctAcceptedIds={accepted.Count} actualNewArea={area:F2}m² newlyCoveredProbes={gained} lostExisting={lost} invalidNegative={negativeIntrusions} uncoveredAccepted={uncoveredAccepted} ambiguousSourceId={ambiguousAccepted} closedSlivers={slivers}/3");
                Debug.Log($"ROUTE10_WALK_CONNECTIONS tiles={tiles} triangles={triangles} physicalSamples={walkSamples} missingCollider={miss} roadOverlap={overlap}");
                Assert(results.Count>=440&&acceptedSectors>10&&gained>10&&lost==0&&negativeIntrusions==0&&uncoveredAccepted==0&&slivers==3, string.Join("; ",bad));
                Assert(tiles>0&&triangles>0&&miss==0&&overlap==0,string.Join("; ",bad));
            }else Debug.Log($"ROUTE10_CORNER_BASELINE {results.Count} asphalt={results.Count(v=>v.asphalt)}");
            return ret;
        }
        public static void CheckCornerBaseline(){BatchOnly();AuditCornerMeshes(false);}
        public static void CheckCornerFinal(){BatchOnly();AuditCornerMeshes(true);RoundedSignals();}
        static void RoundedSignals(){
            var w=Load();int good=0;var bad=new List<string>();var n=Network();var curves=n.Bake();var lines=Segments(Chain(n,n.start).Select(i=>curves[i].points));
            foreach(var p in Spec().roundedSignals??Array.Empty<Probe>()){
                var q=new Vector3(p.x,p.y,p.z);var c=Cell(w,q);
                if(!c.Props.TryGetValue(p.id,out var obj)||!obj){bad.Add("missing rounded signal "+p.id);continue;}
                if(Vector3.Distance(q,obj.position)>.025f||w.History.Conflicts.Contains(p.id))bad.Add("incorrect signal revision "+p.id);
                foreach(var d in new[]{Vector3.zero,Vector3.forward*.18f,Vector3.back*.18f,Vector3.right*.18f,Vector3.left*.18f})
                    if(Physics.RaycastAll(q+d+Vector3.up*.5f,Vector3.down,1).Any(h=>Hroad(w,h)))bad.Add("signal on carriageway "+p.id);
                if(lines.Min(v=>v.Dist(q))<1.6f)bad.Add("signal in tram clearance "+p.id);
                good++;
            }
            Debug.Log($"ROUTE10_ROUNDED_SIGNALS checked={good} violations={bad.Count} conflicts={w.History.Conflicts.Count()}");
            Assert(good==12&&bad.Count==0,string.Join("; ",bad.Take(15)));
        }
        static void VerifyRoadNodesStillPresent(){
            AuditRoadNodes();
            var file=Path.Combine(Home,Environment.GetEnvironmentVariable("ROUTE10_JUNCTION_SNAPSHOT")??"junction-audit.json");
            var r=JsonUtility.FromJson<RealJunctionResults>(File.ReadAllText(file));
            Assert(r.nodes.Length==222&&r.nodes.All(v=>v.asphalt),"Original native road node lost after corner smoothing");
        }
        public static void RunSmooth()=>RunSmoothCore(false,false);
        public static void RunStraight()=>RunSmoothCore(true,false);
        public static void RunPairFinish()=>RunSmoothCore(true,true);
        static void RunSmoothCore(bool straight,bool pairFinish){
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("base-map and tram tools",Basic);Test("stage south miners",CityMinersSouthStageEditor.Verify);Test("stage Tsimlyanskaya",CityTsimlyanskayaStageEditor.Verify);Test("stage Barbarasha",CityBarbarashaEastStageEditor.Verify);Test("stage Raduga",CityRadugaSouthStageEditor.Verify);
            Test("actual graph / rail joints",Graph);Test("native counter-loop reference and editability",NativeDecorativeIntegrity);Test("paired mixed surface transition",VerifySurfaceTransitions);Test("native explicit joint smoothing controls",NativeSmoothJoint);Test("actual placement editor input",SnapshotSketchEntry);
            Test("road below tram / Kuznetskiy bridge",Bridges);Test("native road decks, gallery and steps",BridgePaths);Test("right and left road below Naberezhnaya gallery",CorrectFlyover);Test("Tom riverbed and actual bank profile",TomBanks);Test("unchanged car roads on other river bridges",OtherTomBridges);
            Test("refined native roads and asphalt continuity",RoadRefinement);Test("short verified pedestrian access and revision heads",WalkAccess);Test("actual at-grade rail crossings",AsphaltCrossings);Test("relocated signals and widened zebra footprint",RevisedRoadFixtures);Test("actual aligned platform geometry and stop revisions",NativePlatforms);Test("matching concrete beds on paired tracks",NativeBeds);Test("gallery guardrails and clear walkway",WalkGuards);
            Test("contact wires on actual network",Wire);Test("sampled physical and references",Physical);Test("native counter-track physical clearance",DecorativeVisualLine);Test("native redesigned road junction",DecorativeJunction);Test("decorative contact line and safe refitted poles",DecorativeContact);Test("relocated street fixtures physically grounded",DecorMovedFixtures);
            Test("rounded native junctions and pedestrian connections",()=>AuditCornerMeshes(true));Test("original 222 mapped junction nodes",VerifyRoadNodesStillPresent);Test("rounded corner signals",RoundedSignals);
            if(straight){Test("centred separated tracks against actual road colliders",()=>MeasureMedian(true));Test("rounded frontage pedestrian entry with preserved road",()=>MeasureFootCorner(true));Test("exact moved overhead supports rendered on safe surface",NativeMovedPoles);}
            if(pairFinish){
                Test("native paired-track tool",NativeSharedPairEditor);Test("actual common paired surface and road shading",NativePairedSurfaces);Test("flat river bridge and independent rail climb",NativeFlatBridgeAndClimb);
                Test("actual joined highway and protected island",()=>NativeSharedRoadJoin(true));Test("authored Raduga preserved gutter opening",NativeRadugaGutter);Test("approach physical roadway no raised curb",NativeApproachMasks);Test("actual two-lane Rakit roads and safe median",NativeRakitRoadWidth);
                Test("global paired carriageway clearance regression",()=>MeasureMedian(true,true));Test("additional exact moved platform fixtures",NativePairedPlatforms);Test("actual all authored and generated stop envelopes",NativeAllStopClearance);Test("native authored boarding slab collider tops",NativeStopTopSurfaces);Test("actual displayed global wire support refit",NativeGlobalPoleRefit);
                SessionState.SetBool(Active+".pairFinish",true);
            }
            Test("CPU diagnostics",CPU);
            SnapshotGeometry();
            Load();SessionState.SetBool(Active,true);Listen();EditorApplication.isPlaying=true;
        }
        [Serializable] public class MedSection{ public string id,name; public float x,z,dx,dz; }
        [Serializable] public class MedRail{public float lateral,width,y;public int edge;}
        [Serializable] public class MedStrip{public float lo,hi;}
        [Serializable] public class MedResult{public string id,name;public float x,z,dx,dz,railGap,leftMargin,rightMargin,imbalance,leftRoadWidth,rightRoadWidth;public MedRail[] tracks;public MedStrip[] roads,walks;}
        [Serializable] public class MedReport{public MedResult[] results;}
        static MedReport MeasureMedian(bool final,bool globalPair=false)
        {
            var w=Load();var n=Network();var c=n.Bake();var order=Chain(n,n.start);
            using var vis=new TramVisual(n,c);
            var ds=DecorAsset();
            var results=new List<MedResult>();
            var checks=(globalPair?Spec().pairRoadSections:Spec().medianSections)??Array.Empty<MedSection>();
            Assert(checks.Length>=12,"No meaningful corridor cross-sections");
            int invalid=0;float mn=999,mx=0;var bad=new List<string>();
            foreach(var group in checks.GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var k=group.Key;Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var s in group){
                    var q=new Vector3(s.x,0,s.z);var dir=new Vector3(s.dx,0,s.dz).normalized;
                    var right=Vector3.Cross(Vector3.up,dir).normalized;
                    var rails=new List<MedRail>();
                    bool Intersect(Vector3 a,Vector3 b,out float t,out float lat){
                        t=0;lat=0;if((a-q).sqrMagnitude>80*80&&(b-q).sqrMagnitude>80*80)return false;
                        float u=Vector3.Dot(a-q,dir),v=Vector3.Dot(b-q,dir);
                        if(u*v>0||Mathf.Abs(v-u)<.00001f)return false;
                        t=-u/(v-u);var p=Vector3.Lerp(a,b,t);lat=Vector3.Dot(p-q,right);
                        return Mathf.Abs(lat)<18;
                    }
                    void Insert(float at,float wide,float y,int edge){if(!rails.Any(v=>Mathf.Abs(v.lateral-at)<.08f))rails.Add(new MedRail{lateral=at,width=wide,y=y,edge=edge});}
                    foreach(int edge in order){
                        var pts=c[edge].points;
                        if((pts[0]-q).sqrMagnitude>100*100&&(pts[^1]-q).sqrMagnitude>100*100)continue;
                        for(int i=1;i<pts.Length;i++)if(Intersect(pts[i-1],pts[i],out float t,out float lat)){
                            float dist=Mathf.Lerp(c[edge].distances[i-1],c[edge].distances[i],t);
                            var preview=vis.PreviewSurface(edge,dist);
                            Insert(lat,preview.width,Mathf.Lerp(pts[i-1].y,pts[i].y,t)+n.edges[edge].RailHeight,edge);
                        }
                    }
                    foreach(var way in ds.sections)for(int i=1;i<way.points.Length;i++){
                        var a=way.points[i-1];var b=way.points[i];if(Intersect(a.p,b.p,out float t,out float lat))Insert(lat,Mathf.Lerp(a.width,b.width,t),Mathf.Lerp(a.top,b.top,t),-1);
                    }
                    rails.Sort((a,b)=>a.lateral.CompareTo(b.lateral));
                    // Native physical asphalt & pedestrian collider sections, not inferred QGIS or OSM widths.
                    float step=globalPair ? .20f : .10f;int scan=Mathf.RoundToInt(35/step);var roads=new List<MedStrip>();var walks=new List<MedStrip>();float? r0=null,w0=null;
                    for(int i=-scan;i<=scan;i++){
                        float at=i*step;var p=q+right*at;var hits=Physics.RaycastAll(p+Vector3.up*3,Vector3.down,8);
                        bool ar=hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y)<.40f);
                        bool aw=hits.Any(h=>(h.collider.name=="Тротуары и дорожки"||h.collider.name=="Трамвай №10 · примыкания тротуаров"||h.collider.name.StartsWith("Тротуар",StringComparison.Ordinal))&&Mathf.Abs(h.point.y)<.5f);
                        if(ar&&!r0.HasValue)r0=at-step*.5f;
                        if(!ar&&r0.HasValue){roads.Add(new MedStrip{lo=r0.Value,hi=at-step*.5f});r0=null;}
                        if(aw&&!w0.HasValue)w0=at-step*.5f;
                        if(!aw&&w0.HasValue){walks.Add(new MedStrip{lo=w0.Value,hi=at-step*.5f});w0=null;}
                    }
                    if(r0.HasValue)roads.Add(new MedStrip{lo=r0.Value,hi=35});
                    if(w0.HasValue)walks.Add(new MedStrip{lo=w0.Value,hi=35});
                    var two=rails.OrderBy(p=>Mathf.Abs(p.lateral)).Take(2).OrderBy(p=>p.lateral).ToArray();
                    float corridor=two.Length==2?(two[0].lateral+two[1].lateral)*.5f:0;
                    var left=roads.Where(r=>r.lo<corridor&&r.hi<corridor+.2f).OrderByDescending(r=>r.hi).FirstOrDefault();
                    var rr=roads.Where(r=>r.hi>corridor&&r.lo>corridor-.2f).OrderBy(r=>r.lo).FirstOrDefault();
                    var rec=new MedResult{id=s.id,name=s.name,x=s.x,z=s.z,dx=s.dx,dz=s.dz,tracks=two,roads=roads.ToArray(),walks=walks.ToArray(),leftMargin=-999,rightMargin=-999};
                    if(two.Length==2&&left!=null&&rr!=null){
                        rec.railGap=two[1].lateral-two[0].lateral;
                        rec.leftMargin=two[0].lateral-two[0].width*.5f-left.hi;
                        rec.rightMargin=rr.lo-two[1].lateral-two[1].width*.5f;
                        rec.imbalance=Mathf.Abs(rec.leftMargin-rec.rightMargin);
                        rec.leftRoadWidth=left.hi-left.lo;rec.rightRoadWidth=rr.hi-rr.lo;
                        mn=Mathf.Min(mn,Mathf.Min(rec.leftMargin,rec.rightMargin));mx=Mathf.Max(mx,rec.imbalance);
                    }else{invalid++;if(bad.Count<10)bad.Add($"missing paired rails/physical roads section {s.id} {q} rails{two.Length} roads{roads.Count}");}
                    results.Add(rec);
                }
            }
            var ret=new MedReport{results=results.ToArray()};File.WriteAllText(Path.Combine(Home,globalPair?(final?"pair-road-after.json":"pair-road-before.json"):(final?"median-after.json":"median-before.json")),JsonUtility.ToJson(ret));
            if(globalPair){CompareWholeCorridorRoads(ret,final,w,n,c);return ret;}
            Debug.Log($"ROUTE10_MEDIAN {(final?"after":"before")} sections={results.Count} invalidCrossSections={invalid} minBedRoadMargin={mn:F3} maxLateralImbalance={mx:F3}m");
            Assert(invalid==0,string.Join("; ",bad));
            if(final){
                var old=JsonUtility.FromJson<MedReport>(File.ReadAllText(Path.Combine(Home,"median-before.json")));int improved=0;float newBalance=0,oldBalance=0,roadDelta=0,pairDelta=0;
                foreach(var r in ret.results){
                    var before=old.results.FirstOrDefault(b=>b.id==r.id);Assert(before!=null,"missing baseline "+r.id);
                    oldBalance+=before.imbalance;newBalance+=r.imbalance;
                    if(r.imbalance<before.imbalance-.15f)improved++;
                    roadDelta=Mathf.Max(roadDelta,Mathf.Abs(r.leftRoadWidth-before.leftRoadWidth),Mathf.Abs(r.rightRoadWidth-before.rightRoadWidth));pairDelta=Mathf.Max(pairDelta,Mathf.Abs(r.railGap-before.railGap));
                }
                Debug.Log($"ROUTE10_MEDIAN_COMPARE improved={improved}/{results.Count} meanImbalance {oldBalance/results.Count:F3}→{newBalance/results.Count:F3}m roadWidthDeltaMax={roadDelta:F3} pairGaugeSpacingDeltaMax={pairDelta:F3}");
                Assert(improved>=results.Count*.75f&&newBalance<oldBalance*.45f&&mn>=.20f&&roadDelta<.25f&&pairDelta<(Spec().pairFinish ? .75f : .35f),"Centred track clearance/unchanged roadway/pair spacing regression");
                var shown=results.Where(r=>!r.id.StartsWith("wide-")).ToArray();Assert(shown.Length==32&&shown.Max(r=>r.imbalance)<.40f&&shown.Min(r=>Mathf.Min(r.leftMargin,r.rightMargin))>1.0f,"Screenshot cross sections still visibly off centre");
            }
            return ret;
        }

        // G250 is a real at-grade crossing, not a grade-separated median. Classify
        // this one row only when actual railhead and both rail/asphalt intersections agree.
        static bool ConfirmG250Embedded(CityWorld w,TramNetwork n,TramNetwork.Curve[] c,MedResult q){
            if(q.id!="G250@0.375"||Mathf.Abs(q.x+2345.885f)>.02f||Mathf.Abs(q.z+3072.541f)>.02f||
                q.tracks==null||q.tracks.Length!=2||q.tracks[0].edge!=2234||q.tracks[1].edge!=234)return false;
            var a=q.tracks[0];var e=n.edges[a.edge];
            if(Mathf.Abs(a.y-.10f)>.02f||q.tracks[1].y<.24f||e.route!=TramNetwork.KemerovoRoute)return false;
            var center=new Vector3(q.x,0,q.z);var dir=new Vector3(q.dx,0,q.dz).normalized;
            var p=center+Vector3.Cross(Vector3.up,dir)*a.lateral;
            var r=e.crossings?.FirstOrDefault(v=>Vector2.Distance(v.point,new Vector2(-2352.731f,-3078.1575f))<.04f);
            if(r==null||Mathf.Abs(r.halfWidth-5.075f)>.02f||r.Weight(p)<.9999f)return false;
            var cv=c[a.edge];float best=1000,s=0;
            for(int j=1;j<cv.points.Length;j++){
                var u=cv.points[j-1];var v=cv.points[j]-u;var d=new Vector2(v.x,v.z);var uv=new Vector2(p.x-u.x,p.z-u.z);
                float t=Mathf.Clamp01(Vector2.Dot(uv,d)/Mathf.Max(.000001f,d.sqrMagnitude));float dd=(uv-d*t).sqrMagnitude;
                if(dd<best){best=dd;s=Mathf.Lerp(cv.distances[j-1],cv.distances[j],t);}
            }
            if(best>.0025f||cv.CrossingAt(s)<.999f||Mathf.Abs(cv.At(s).y+e.RailHeight-.10f)>.02f)return false;
            Cell(w,p);int asphalt=0;
            var side=Vector3.Cross(Vector3.up,cv.Direction(s).normalized);
            foreach(float gauge in new[]{-.76f,.76f}){
                var pos=p+side*gauge;var hits=Physics.RaycastAll(pos+Vector3.up*4,Vector3.down,8);
                if(!hits.Any(v=>Hroad(w,v)&&Mathf.Abs(v.point.y-a.y)<.12f))return false;
                if(hits.Any(v=>(v.collider.name.Contains("Бордюр")||v.collider.name.Contains("Тротуар")||v.collider.name.Contains("дорожки"))&&v.point.y>.109f))return false;
                asphalt++;
            }
            Debug.Log($"ROUTE10_GLOBAL_CROSSING_EMBEDDED id={q.id} edge={a.edge} roadAnchor={r.point:F2} headY={a.y:F3} railCrossWeight={cv.CrossingAt(s):F4} gaugeRoadHits={asphalt}/2");
            return asphalt==2;
        }
        // The global perpendicular section G1038 grazes the real, oblique 5.5m
        // access crossing OSM 185967387 / KMC 190430604288 at its southern edge.
        // Both actual crossing anchors and gauges must remain properly embedded;
        // only the boundary section on the mapped left rail may be partial asphalt.
        static bool ConfirmG1038CrossingEdge(CityWorld w,TramNetwork n,TramNetwork.Curve[] c,MedResult q)
        {
            if(q.id!="G1038@0.625"||Mathf.Abs(q.x-1074.4829f)>.02f||Mathf.Abs(q.z-2151.7615f)>.02f||
                q.tracks==null||q.tracks.Length!=2||q.tracks[0].edge!=1445||q.tracks[1].edge!=1022||
                Mathf.Abs(q.tracks[0].y-.10f)>.02f||Mathf.Abs(q.tracks[1].y-.10f)>.02f)return false;
            var center=new Vector3(q.x,0,q.z);var dir=new Vector3(q.dx,0,q.dz).normalized;
            var side=Vector3.Cross(Vector3.up,dir);
            Vector2 XZ(Vector3 v)=>new Vector2(v.x,v.z);
            bool Asphalt(Vector3 pos)
            {
                Cell(w,pos);var hits=Physics.RaycastAll(pos+Vector3.up*4,Vector3.down,8);
                return hits.Any(v=>Hroad(w,v)&&Mathf.Abs(v.point.y-.10f)<.12f)&&
                    !hits.Any(v=>(v.collider.name.Contains("Бордюр")||v.collider.name.Contains("Тротуар")||v.collider.name.Contains("дорожки"))&&v.point.y>.109f);
            }
            var anchors=new[]{new Vector2(1074.7012f,2154.832f),new Vector2(1077.1179f,2153.764f)};
            var plan=Spec().crossings;
            int deepHits=0,boundaryHits=0;
            for(int i=0;i<2;i++)
            {
                var a=q.tracks[i];var e=n.edges[a.edge];var cv=c[a.edge];
                if(e.route!=TramNetwork.KemerovoRoute)return false;
                var r=e.crossings?.FirstOrDefault(v=>Vector2.Distance(v.point,anchors[i])<.04f);
                int expectedCrossEdge=i==0?1444:1023;
                if(r==null||Mathf.Abs(r.halfWidth-2.95f)>.02f||Mathf.Abs(r.top-.10f)>.02f||
                    plan==null||!plan.Any(v=>v.name=="Переезд 185967387"&&v.id==expectedCrossEdge.ToString()&&
                        Vector2.Distance(new Vector2(v.x,v.z),anchors[i])<.04f))return false;
                var p=center+side*a.lateral;
                float offset=Mathf.Abs(Vector2.Dot(XZ(p)-r.point,r.normal));
                // The exact rail section is just inside the source crossing on the left,
                // just outside it on the right, and cannot be an ordinary median shoulder.
                if(i==0 && (offset<r.halfWidth-.40f||offset>r.halfWidth+.02f||r.Weight(p)<.9999f))return false;
                if(i==1 && (offset<r.halfWidth-.02f||offset>r.halfWidth+.40f))return false;
                float best=float.PositiveInfinity,s=0;
                for(int j=1;j<cv.points.Length;j++)
                {
                    var u=cv.points[j-1];var v=cv.points[j]-u;var d=XZ(v);var uv=r.point-XZ(u);
                    float t=Mathf.Clamp01(Vector2.Dot(uv,d)/Mathf.Max(.000001f,d.sqrMagnitude));
                    float dd=(uv-d*t).sqrMagnitude;
                    if(dd<best){best=dd;s=Mathf.Lerp(cv.distances[j-1],cv.distances[j],t);}
                }
                if(best>.65f*.65f||cv.CrossingAt(s)<.9999f||Mathf.Abs(cv.At(s).y+e.RailHeight-.10f)>.02f)return false;
                var inner=cv.At(s);var cross=Vector3.Cross(Vector3.up,cv.Direction(s).normalized);
                foreach(float gauge in new[]{-.76f,.76f})
                {
                    var pos=inner+cross*gauge;
                    if(Mathf.Abs(Vector2.Dot(XZ(pos)-r.point,r.normal))>=r.halfWidth-.40f||!Asphalt(pos))return false;
                    deepHits++;
                }
                if(i==0)foreach(float gauge in new[]{-.76f,.76f})if(Asphalt(p+side*gauge))boundaryHits++;
            }
            if(boundaryHits==0||deepHits!=4)return false;
            Debug.Log($"ROUTE10_GLOBAL_CROSSING_EMBEDDED id={q.id} mappedRoad=185967387 boundaryGaugeHits={boundaryHits}/2 deepGaugeHits={deepHits}/4");
            return true;
        }
        static void CompareWholeCorridorRoads(MedReport ret,bool final,CityWorld w,TramNetwork n,TramNetwork.Curve[] c){
            bool eligible(MedResult q)=>q.tracks?.Length==2&&q.leftRoadWidth>=5.2f&&q.rightRoadWidth>=5.2f&&q.leftMargin> -8&&q.rightMargin> -8;
            var usable=ret.results.Where(eligible).ToArray();
            int intrusions=usable.Count(q=>Mathf.Min(q.leftMargin,q.rightMargin)<-.15f);
            float min=usable.Length==0?999:usable.Min(q=>Mathf.Min(q.leftMargin,q.rightMargin));
            Debug.Log($"ROUTE10_GLOBAL_MEDIAN_ROAD {(final?"after":"before")} sourceSections={ret.results.Length} separatedRoadSections={usable.Length} preOrExistingBedRoadOverlap={intrusions} minBedRoadMargin={min:F3}");
            Assert(ret.results.Length>=400&&usable.Length>=100,"Insufficient whole-route native physical corridor coverage");
            if(!final)return;
            var before=JsonUtility.FromJson<MedReport>(File.ReadAllText(Path.Combine(Home,"pair-road-before.json")));
            int lost=0,unsafeNew=0,improved=0,worse=0,embedded=0;var bad=new List<string>();
            foreach(var o in before.results.Where(eligible)){
                var q=ret.results.FirstOrDefault(r=>r.id==o.id);
                if(q==null||!eligible(q)){lost++;if(bad.Count<16)bad.Add($"lost previously separated physical corridor {o.id} ({o.x:F2},{o.z:F2})");continue;}
                float oldMargin=Mathf.Min(o.leftMargin,o.rightMargin),newMargin=Mathf.Min(q.leftMargin,q.rightMargin);
                if(oldMargin>=-.15f&&newMargin<-.35f){unsafeNew++;if(bad.Count<16)bad.Add($"new bed/road overlap {q.id} ({q.x:F2},{q.z:F2}) {oldMargin:F2}→{newMargin:F2}");}
                if(newMargin>oldMargin+.15f)improved++;if(newMargin<oldMargin-.25f&&newMargin<-.15f){if(ConfirmG250Embedded(w,n,c,q)||ConfirmG1038CrossingEdge(w,n,c,q))embedded++;else{worse++;if(bad.Count<16)bad.Add($"existing overlap worsened {q.id} ({q.x:F2},{q.z:F2}) {oldMargin:F2}→{newMargin:F2}");}}
            }
            Debug.Log($"ROUTE10_GLOBAL_MEDIAN_ROAD_COMPARE preserved={before.results.Count(eligible)-lost} lost={lost} newOverlap={unsafeNew} worseOverlap={worse} intentionallyEmbeddedCrossing={embedded} improvedClearance={improved}");
            Assert(lost==0&&unsafeNew==0&&worse==0,string.Join("; ",bad));
        }
        public static void CheckWholeCorridorBefore(){BatchOnly();MeasureMedian(false,true);}
        public static void CheckWholeCorridorAfter(){BatchOnly();MeasureMedian(true,true);}
        public static void CheckMedianBefore(){BatchOnly();MeasureMedian(false);}
        public static void CheckMedianAfter(){BatchOnly();MeasureMedian(true);}
        [Serializable] public class FootSample{public string id,kind;public float x,z;public bool walk,road;}
        [Serializable] public class FootReport{public FootSample[] samples;}
        static FootReport MeasureFootCorner(bool final){
            var w=Load();var values=new List<FootSample>();int bad=0;var why=new List<string>();
            foreach(var group in (Spec().frontageWalkProbes??Array.Empty<Probe>()).GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var k=group.Key;Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var p in group){
                    var q=new Vector3(p.x,0,p.z);
                    var hits=Physics.RaycastAll(q+Vector3.up*2,Vector3.down,4);
                    bool walk=hits.Any(h=>(h.collider.name=="Тротуары и дорожки"||h.collider.name.StartsWith("Тротуар",StringComparison.Ordinal)||h.collider.name.Contains("примыкания тротуаров"))&&Mathf.Abs(h.point.y-.04f)<.16f);
                    bool road=hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-.075f)<.14f);
                    values.Add(new FootSample{id=p.id,kind=p.kind,x=p.x,z=p.z,walk=walk,road=road});
                }
            }
            var ret=new FootReport{samples=values.ToArray()};
            File.WriteAllText(Path.Combine(Home,final?"frontage-walk-after.json":"frontage-walk-before.json"),JsonUtility.ToJson(ret));
            if(final){
                var prior=JsonUtility.FromJson<FootReport>(File.ReadAllText(Path.Combine(Home,"frontage-walk-before.json")));
                foreach(var p in ret.samples){
                    var old=prior.samples.FirstOrDefault(b=>b.id==p.id);
                    if(old==null){why.Add("baseline missing "+p.id);bad++;continue;}
                    bool good=p.kind=="arc"?p.walk:p.kind=="oldSquare"?!p.walk&&old.walk:p.kind=="road"?p.road&&old.road:true;
                    if(!good||old.road!=p.road){bad++;why.Add($"{p.id} {p.kind} at ({p.x:F3},{p.z:F3}) walk {old.walk}→{p.walk} road {old.road}→{p.road}");}
                }
            }
            Debug.Log($"ROUTE10_FRONTAGE_WALK {(final?"after":"before")} arc={ret.samples.Count(p=>p.kind=="arc")} arcWalk={ret.samples.Count(p=>p.kind=="arc"&&p.walk)} oldSquareWalk={ret.samples.Count(p=>p.kind=="oldSquare"&&p.walk)} carriagewayProbes={ret.samples.Count(p=>p.kind=="road"&&p.road)} violations={bad}");
            Assert(values.Count>=40&&bad==0,string.Join("; ",why.Take(15)));
            return ret;
        }
        static void NativeGlobalPoleRefit(){
            var w=Load();var n=Network();var c=n.Bake();var rails=Segments(Chain(n,n.start).Select(i=>c[i].points));
            var d=DecorAsset();rails.AddRange(Segments(d.sections.Select(s=>s.points.Select(p=>p.p).ToArray())));
            var x=Resources.Load<TextAsset>("Kemerovo/Route10ContactWires");var wires=JsonUtility.FromJson<WireLayout>(x.text);
            var positions=wires.tiles.SelectMany(t=>t.supports??Array.Empty<WireSupport>()).SelectMany(s=>s.pair?new[]{(s.left,s.legacy),(s.right,s.legacy)}:new[]{(s.left,s.legacy)}).ToArray();
            int found=0,masks=0,rendered=0,bad=0;float clearance=999;var why=new List<string>();
            foreach(var group in (Spec().globalMovedPoleProbes??Array.Empty<Probe>()).GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var k=group.Key;var ch=Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                var model=ch.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(f=>f.name=="Трамвай №10 · опоры контактной сети");
                var verts=model&&model.sharedMesh?model.sharedMesh.vertices.Select(v=>model.transform.TransformPoint(v)).ToArray():Array.Empty<Vector3>();
                foreach(var p in group){
                    var q=new Vector3(p.x,0,p.z);float D(Vector3 v)=>Mathf.Sqrt((v.x-q.x)*(v.x-q.x)+(v.z-q.z)*(v.z-q.z));
                    if(p.kind=="removed"){if(positions.Any(v=>D(v.Item1)<.025f)){bad++;why.Add("redundant post still present "+q);}else masks++;continue;}
                    int legacy=int.Parse(p.kind);var pos=positions.Where(v=>v.Item2==legacy).OrderBy(v=>D(v.Item1)).FirstOrDefault();
                    if(D(pos.Item1)>.035f){bad++;why.Add("exact relocated source pole not found "+p.id);continue;}
                    found++;float dist=rails.Min(s=>s.Dist(q));clearance=Mathf.Min(clearance,dist);
                    if(dist<1.53f){bad++;why.Add($"relocated post unsafe centerline {p.id} {dist:F3}");}
                    // Native mode 0/2 posts are displayed. Legacy authored fallback rows are deliberately masked and need only retain valid source geometry.
                    if(legacy!=0&&legacy!=2){masks++;continue;}
                    bool modelBase=verts.Any(v=>D(v)<.25f&&Mathf.Abs(v.y-pos.Item1.y)<.31f);
                    bool modelTop=verts.Any(v=>D(v)<.25f&&v.y>pos.Item1.y+2.5f);
                    var hits=Physics.RaycastAll(pos.Item1+Vector3.up*1.1f,Vector3.down,24);
                    bool grounded=hits.Any(h=>Mathf.Abs(h.point.y-pos.Item1.y)<.25f);
                    bool onRoad=hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-pos.Item1.y)<.2f);
                    if(!modelBase||!modelTop||!grounded||onRoad){bad++;why.Add($"actual pole {p.id} {pos.Item1:F2} base={modelBase} top={modelTop} ground={grounded} road={onRoad}");}
                    else rendered++;
                }
            }
            Debug.Log($"ROUTE10_GLOBAL_WIRE_POSTS movedSource={found} actualRendered={rendered} authoredFallbackOrRemoved={masks} minActualCentrelineClearance={clearance:F3} violations={bad}");
            Assert(found>=65&&rendered>=50&&bad==0,string.Join("; ",why.Take(15)));
        }
        public static void CheckFootCornerBefore(){BatchOnly();MeasureFootCorner(false);}
        public static void CheckFootCornerAfter(){BatchOnly();MeasureFootCorner(true);}
        static void NativeMovedPoles(){
            var w=Load();var n=Network();var c=n.Bake();var rails=Segments(Chain(n,n.start).Select(i=>c[i].points));
            var d=DecorAsset();rails.AddRange(Segments(d.sections.Select(s=>s.points.Select(p=>p.p).ToArray())));
            var x=Resources.Load<TextAsset>("Kemerovo/Route10ContactWires");var wires=JsonUtility.FromJson<WireLayout>(x.text);
            var positions=wires.tiles.SelectMany(t=>t.supports??Array.Empty<WireSupport>()).Where(s=>s.legacy==0).SelectMany(s=>s.pair?new[]{s.left,s.right}:new[]{s.left}).ToArray();
            int found=0,bad=0;float clearance=999;var why=new List<string>();
            foreach(var group in (Spec().movedMedianPoles??Array.Empty<Probe>()).GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var k=group.Key;var ch=Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                var model=ch.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(f=>f.name=="Трамвай №10 · опоры контактной сети");
                Assert(model&&model.sharedMesh,"native pole mesh absent");
                var verts=model.sharedMesh.vertices.Select(v=>model.transform.TransformPoint(v)).ToArray();
                foreach(var p in group){
                    var q=new Vector3(p.x,0,p.z);float D(Vector3 v)=>Mathf.Sqrt((v.x-q.x)*(v.x-q.x)+(v.z-q.z)*(v.z-q.z));
                    var exact=positions.OrderBy(D).First();var dist=rails.Min(s=>s.Dist(q));clearance=Mathf.Min(clearance,dist);
                    var hits=Physics.RaycastAll(q+Vector3.up*2,Vector3.down,8);
                    bool modelBase=verts.Any(v=>D(v)<.24f&&Mathf.Abs(v.y-exact.y)<.30f);
                    bool modelTop=verts.Any(v=>D(v)<.24f&&v.y>exact.y+3f);
                    if(D(exact)>.025f||dist<1.90f||!modelBase||!modelTop||!hits.Any()||hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-exact.y)<.3f)){
                        bad++;why.Add($"{p.id} exact={D(exact):F3} clear={dist:F3} base={modelBase} top={modelTop}");}
                    else found++;
                }
            }
            Debug.Log($"ROUTE10_MEDIAN_POLES movedNative={found} violations={bad} minActualCentrelineClearance={clearance:F3}m");
            Assert(found==11&&bad==0,string.Join("; ",why));
        }
        [Serializable] public class TriangleDump{public string label,parent,material,cell;public Vector3[] vertices;}
        [Serializable] public class MeshDump{public TriangleDump[] meshes;}
        public static void ExportRoadMeshRegions(){
            BatchOnly();var w=Load();
            var zones=new[]{new Vector4(-1425,-1190,-1360,-1109),new Vector4(-1130,-260,-970,-110)};
            int zi=0;
            foreach(var zone in zones){
                var center=new Vector3((zone.x+zone.z)*.5f,0,(zone.y+zone.w)*.5f);Cell(w,center);var output=new List<TriangleDump>();
                foreach(var ch in w.LoadedChunks)foreach(var m in ch.GetComponentsInChildren<MeshFilter>(true)){
                    string parent="";for(var t=m.transform;t&&t!=ch.transform;t=t.parent)parent=t.name+"/"+parent;
                    string material=string.Join(",",m.GetComponents<MeshRenderer>().SelectMany(r=>r.sharedMaterials??Array.Empty<Material>()).Where(mat=>mat).Select(mat=>mat.name));
                    var nm=(parent+" "+material).ToLowerInvariant();
                    if(!(nm.Contains("тротуар")||nm.Contains("газон")||nm.Contains("кромка")||nm.Contains("pavers")||nm.Contains("дорож")||nm.Contains("полотно")||nm.Contains("бордюр")||nm.Contains("curb")||nm.Contains("roadlane")||nm.Contains("asphalt")||nm.Contains("walk")||nm.Contains("sidewalk")||nm.Contains("road2")||nm.Contains("road3")||nm.Contains("drive")))continue;
                    var mesh=m.sharedMesh;if(!mesh||!mesh.isReadable)continue;
                    var v=mesh.vertices.Select(p=>m.transform.TransformPoint(p)).ToArray();var tri=mesh.triangles;var bag=new List<Vector3>();
                    for(int i=0;i<tri.Length;i+=3){Vector3 a=v[tri[i]],b=v[tri[i+1]],c=v[tri[i+2]];
                        if(Mathf.Max(a.x,b.x,c.x)<zone.x||Mathf.Min(a.x,b.x,c.x)>zone.z||Mathf.Max(a.z,b.z,c.z)<zone.y||Mathf.Min(a.z,b.z,c.z)>zone.w)continue;
                        if(Mathf.Max(a.y,b.y,c.y)>1.0f||Mathf.Min(a.y,b.y,c.y)<-.7f)continue;
                        bag.Add(a);bag.Add(b);bag.Add(c);}
                    if(bag.Count>0)output.Add(new TriangleDump{label=m.name,parent=parent,material=material,cell=ch.Cell.ToString(),vertices=bag.ToArray()});
                }
                var file=Path.Combine(Home,"road-mesh-logovoe-"+zi+".json");
                File.WriteAllText(file,JsonUtility.ToJson(new MeshDump{meshes=output.ToArray()}));
                Debug.Log($"ROUTE10_NATIVE_ROAD_MESH_EXPORT region{zi} meshes={output.Count} triangles={output.Sum(m=>m.vertices.Length/3)} file={file}");zi++;
            }
        }
        static void NativeSharedRoadJoin(bool final){
            var w=Load();var values=new List<RealJunctionProbe>();var q=Spec().joinedHighwayProbes??Array.Empty<Probe>();
            foreach(var group in q.GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var c=group.Key;Cell(w,new Vector3((c.x+.5f)*1024,0,(c.y+.5f)*1024));
                foreach(var p in group){
                    var at=new Vector3(p.x,0,p.z);var hit=Physics.RaycastAll(at+Vector3.up*2,Vector3.down,4).Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-.075f)<.15f);
                    values.Add(new RealJunctionProbe{id=p.id,name=p.kind,x=p.x,z=p.z,y=.075f,asphalt=hit});
                }
            }
            File.WriteAllText(Path.Combine(Home,final?"pair-shared-road-after.json":"pair-shared-road-before.json"),JsonUtility.ToJson(new RealJunctionResults{nodes=values.ToArray()}));
            int yes=values.Count(r=>r.name=="positive"&&r.asphalt),negative=values.Count(r=>r.name=="negative"&&r.asphalt);
            int gain=0,damage=0;var bad=new List<string>();
            if(final){
                var old=JsonUtility.FromJson<RealJunctionResults>(File.ReadAllText(Path.Combine(Home,"pair-shared-road-before.json")));
                foreach(var v in values){
                    var o=old.nodes.FirstOrDefault(b=>b.id==v.id);
                    if(o==null){bad.Add("missing baseline "+v.id);continue;}
                    if(v.name=="positive"){if(!v.asphalt)bad.Add($"missing join asphalt {v.id} ({v.x:F3},{v.z:F3})");if(!o.asphalt&&v.asphalt)gain++;}
                    else if(!o.asphalt&&v.asphalt){damage++;bad.Add($"protected island accidentally paved {v.id} ({v.x:F3},{v.z:F3})");}
                }
            }
            Debug.Log($"ROUTE10_SHARED_ROAD_JOIN {(final?"after":"before")} positiveAsphalt={yes}/48 negativeAsphalt={negative}/23 gained={gain} unexpectedNegativeGain={damage}");
            Assert(values.Count==71&&(!final||(yes==48&&gain>0&&damage==0&&bad.Count==0)),string.Join("; ",bad.Take(15)));
        }
        public static void CheckSharedRoadBefore(){BatchOnly();NativeSharedRoadJoin(false);}
        public static void CheckSharedRoadAfter(){BatchOnly();NativeSharedRoadJoin(true);}
        [Serializable] public class BedCheck{public int index,bed;}
        static void NativeSharedPairEditor(){
            var n=ScriptableObject.CreateInstance<TramNetwork>();
            try{
                var a=n.AddPoint(new Vector3(0,.1f,0));var b=n.AddPoint(new Vector3(26,.1f,0));
                var c=n.AddPoint(new Vector3(26,.1f,5.1f));var d=n.AddPoint(new Vector3(0,.1f,4.0f));
                int ea=n.Connect(a,b,new TramNetwork.Edge());int eb=n.Connect(c,d,new TramNetwork.Edge());
                var m0=(n.nodes[a].point+n.nodes[d].point)*.5f;var m1=(n.nodes[b].point+n.nodes[c].point)*.5f;
                Assert(n.CanAlignPair(ea,eb)&&n.AlignPair(ea,eb,3.45f),"Native pair-align authoring tool refused ordinary parallel pair");
                float x=Vector3.Distance(n.nodes[a].point,n.nodes[d].point),y=Vector3.Distance(n.nodes[b].point,n.nodes[c].point);
                Assert(Mathf.Abs(x-3.45f)<.015f&&Mathf.Abs(y-3.45f)<.015f&&Vector3.Distance(m0,(n.nodes[a].point+n.nodes[d].point)*.5f)<.001f&&Vector3.Distance(m1,(n.nodes[b].point+n.nodes[c].point)*.5f)<.001f,"Paired edit didn't preserve center or requested spacing");
                Assert(n.nodes.All(v=>Mathf.Abs(v.point.y-.1f)<.001f)&&n.edges.Count==2,"Pair-editor altered elevations or topology");
                var keep=n.nodes[a].point;
                n.edges[ea].crossings=new TramNetwork.RoadCrossing[1];
                Assert(!n.CanAlignPair(ea,eb)&&!n.AlignPair(ea,eb,5)&&n.nodes[a].point==keep,"Pair tool edits through an existing level crossing");
                n.edges[ea].crossings=null;
                int e=n.AddPoint(new Vector3(15,.1f,-8));n.Connect(a,e,new TramNetwork.Edge());
                Assert(!n.CanAlignPair(ea,eb)&&!n.AlignPair(ea,eb,5)&&n.nodes[a].point==keep,"Pair tool edits through switch geometry");
                Debug.Log($"ROUTE10_EDITOR_PAIR ends={x:F3}/{y:F3} target3.45 centersFixed=True gradeCrossingRejected=True switchRejected=True");
            }finally{U.DestroyImmediate(n);}
        }

        static void NativePairedSurfaces(){
            var n=Network();var c=n.Bake();using var v=new TramVisual(n,c);int count=0,relations=0,ordinary=0,asymRoad=0,bad=0;float dw=0,dc=0,dopen=0,finalError=0;var why=new List<string>();
            foreach(var e in Spec().pairedBedChecks??Array.Empty<BedCheck>()){
                Assert(e.index>=3&&e.index<n.edges.Count&&n.edges[e.index].authoredStage==0&&(int)n.edges[e.index].bed==e.bed,"Wrong authorized native bed scalar "+e.index);
            }
            var tint=(Color)new Color32(80,80,84,255);
            foreach(int i in Chain(n,n.start)){
                bool seen=false;for(float s=.2f;s<c[i].Length;s+=2.0f){
                    count++;if(!v.TryPairedSurface(i,s,out int j,out float t))continue;seen=true;
                    var a=v.PreviewPairedBase(i,s);var b=v.PreviewPairedBase(j,t);
                    ordinary++;float w=Mathf.Abs(a.width-b.width),o=Mathf.Abs(a.openness-b.openness),col=ColorDistance(a.color,b.color);
                    dw=Mathf.Max(dw,w);dc=Mathf.Max(dc,col);dopen=Mathf.Max(dopen,o);
                    if(w>.075f||o>.075f||col>.065f){bad++;if(why.Count<12)why.Add($"asymmetric base pair {i}/{j} distance {s:F1}/{t:F1}: width{w:F3} open{o:F3} color{col:F3}");}
                    float ca=c[i].CrossingAt(s),cb=c[j].CrossingAt(t),shadeA=v.PreviewRoadShade(i,s),shadeB=v.PreviewRoadShade(j,t);
                    if(Mathf.Abs(ca-cb)>.01f||Mathf.Abs(shadeA-shadeB)>.01f)asymRoad++;
                    void Check(int ei,float d,TramVisual.SurfacePreview origin,float cross,float shade){
                        var after=v.PreviewSurface(ei,d);
                        var expectedColor=Color.Lerp(Color.Lerp(origin.color,tint,cross*.14f),tint,shade);
                        float err=Mathf.Max(ColorDistance(after.color,expectedColor),Mathf.Abs(after.openness-origin.openness*(1-cross)),Mathf.Abs(after.width-Mathf.Lerp(origin.width,Mathf.Min(origin.width,2.85f),cross)));
                        finalError=Mathf.Max(finalError,err);if(err>.003f){bad++;if(why.Count<12)why.Add($"native road-shade formula mismatch {ei} {d:F1} error {err:F4}");}
                    }
                    Check(i,s,a,ca,shadeA);Check(j,t,b,cb,shadeB);
                }if(seen)relations++;
            }
            Debug.Log($"ROUTE10_PAIRED_SURFACES checked={count} guardedEdges={relations} matchedAllBaseProbes={ordinary} physicallyDifferentRoadShades={asymRoad} maxBaseWidthDelta={dw:F3} maxBaseColorDelta={dc:F3} maxBaseOpennessDelta={dopen:F3} finalShadeFormulaError={finalError:F5} violations={bad}");
            Assert(relations>1000&&ordinary>4000&&bad==0,string.Join("; ",why));
        }
        static bool MeshAtXZ(MeshFilter f,Vector3 q){
            if(!f||!f.sharedMesh||!f.sharedMesh.isReadable)return false;
            var mesh=f.sharedMesh;var v=mesh.vertices;var t=mesh.triangles;q=f.transform.InverseTransformPoint(q);
            for(int i=0;i<t.Length;i+=3){
                Vector3 a=v[t[i]],b=v[t[i+1]],c=v[t[i+2]];float dx=b.x-a.x,dz=b.z-a.z,ex=c.x-a.x,ez=c.z-a.z;
                float det=dx*ez-dz*ex;if(Mathf.Abs(det)<.000001f)continue;
                float u=((q.x-a.x)*ez-(q.z-a.z)*ex)/det;
                float k=(dx*(q.z-a.z)-dz*(q.x-a.x))/det;
                if(u>=-.005f&&k>=-.005f&&u+k<=1.005f)return true;
            }return false;
        }
        static void NativeRadugaGutter(){
            var w=Load();var q=new Vector3(672.432f,.05f,1431.363f);Cell(w,q);
            var meshes=w.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<MeshFilter>(true)).Where(f=>f.name=="Водоотводная кромка").ToArray();
            Assert(meshes.Length>0,"Authored Raduga gutter meshes disappeared");
            bool at=meshes.Any(f=>MeshAtXZ(f,q));bool left=meshes.Any(f=>MeshAtXZ(f,new Vector3(669.104f,.05f,1425.203f))),right=meshes.Any(f=>MeshAtXZ(f,new Vector3(675.547f,.05f,1437.633f)));
            bool road=Physics.RaycastAll(q+Vector3.up*2,Vector3.down,4).Any(h=>Hroad(w,h));
            Debug.Log($"ROUTE10_RADUGA_GUTTER drivewayPaintRemoved={!at} neighborPreserved={left&&right} roadCollider={road}");
            Assert(!at&&left&&right&&road,"Gutter still crosses driveway or neighboring authored detail was lost");
        }
        static void NativeApproachMasks(){
            var w=Load();var probes=Spec().approachMaskProbes??Array.Empty<Probe>();int asphalt=0,raised=0;var why=new List<string>();
            foreach(var group in probes.GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var c=group.Key;Cell(w,new Vector3((c.x+.5f)*1024,0,(c.y+.5f)*1024));
                foreach(var p in group){
                    var q=new Vector3(p.x,0,p.z);var hit=Physics.RaycastAll(q+Vector3.up*2,Vector3.down,4);
                    bool road=hit.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-.075f)<.12f);
                    bool obstruction=hit.Any(h=>h.point.y>p.y+.008f&&(h.collider.name.Contains("Тротуар")||h.collider.name.Contains("тротуар")||h.collider.name.Contains("Бордюр")||h.collider.name.Contains("бордюр")||h.collider.name.Contains("Кромка")||h.collider.name.Contains("кромка")||h.collider.name.Contains("дорожки"))&&!Hroad(w,h));
                    if(road)asphalt++;if(obstruction){raised++;why.Add($"raised walk still on asphalt {p.id} {q:F3}");}
                    if(!road)why.Add($"required native road collider missing {p.id} {q:F3}");
                }
            }
            Debug.Log($"ROUTE10_APPROACH_MASKS physicalAsphalt={asphalt}/{probes.Length} raisedWalkOrCurb={raised} violations={why.Count}");
            Assert(probes.Length==65&&asphalt==65&&raised==0,string.Join("; ",why.Take(15)));
        }
        static void NativeRakitRoadWidth(){
            var w=Load();var probes=Spec().rakitMedianProbes??Array.Empty<Probe>();int positives=0,negatives=0,bad=0;var why=new List<string>();
            foreach(var group in probes.GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var k=group.Key;Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var p in group){
                    var q=new Vector3(p.x,0,p.z);var hit=Physics.RaycastAll(q+Vector3.up*2,Vector3.down,4);
                    bool road=hit.Any(h=>h.collider.name=="Асфальт · Ракитянского"&&Mathf.Abs(h.point.y-.075f)<.12f);
                    if(p.kind=="positive"){positives++;if(!road){bad++;why.Add($"lost actual Rakit motor lane {p.id} {q:F3}");}}
                    else {negatives++;if(road){bad++;why.Add($"Rakit roadway still extends into reclaimed/outer space {p.id} {q:F3}");}}
                }
            }
            Debug.Log($"ROUTE10_RAKIT_ROAD insideLaneAndEdge={positives} reclaimedOutside={negatives} violations={bad}");
            Assert(positives>=180&&negatives>=90&&bad==0,string.Join("; ",why.Take(15)));
        }
        static void NativeStopTopSurfaces(){
            var w=Load();var probes=Spec().nativeStopTopProbes??Array.Empty<Probe>();int top=0;var why=new List<string>();
            foreach(var group in probes.GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){var k=group.Key;Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));foreach(var p in group){
                var q=new Vector3(p.x,1.3f,p.z);var hit=Physics.RaycastAll(q,Vector3.down,2f).Any(h=>h.collider.name==p.name&&Mathf.Abs(h.point.y-p.y)<.045f);
                if(hit)top++;else why.Add($"missing native boarding top {p.id} {q:F3} targetY{p.y:F3}");}}
            Debug.Log($"ROUTE10_NATIVE_STOP_TOP actualColliders={top}/{probes.Length} violations={why.Count}");Assert(probes.Length>=25&&top==probes.Length,string.Join("; ",why.Take(15)));
        }
        static void NativeAllStopClearance(){
            var w=Load();var n=Network();var c=n.Bake();var lines=Segments(Chain(n,n.start).Select(e=>c[e].points));
            lines.AddRange(Segments(DecorAsset().sections.Select(s=>s.points.Select(p=>p.p).ToArray())));
            Vector2Int Key(Vector3 p)=>new(Mathf.FloorToInt(p.x/24),Mathf.FloorToInt(p.z/24));
            var index=new Dictionary<Vector2Int,List<Segment2>>();
            foreach(var s in lines){
                var lo=Key(Vector3.Min(s.a,s.b)-new Vector3(15,0,15));var hi=Key(Vector3.Max(s.a,s.b)+new Vector3(15,0,15));
                for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++){var k=new Vector2Int(x,z);if(!index.TryGetValue(k,out var v))index[k]=v=new();v.Add(s);}
            }
            float Dist(Vector3 p)=>index.TryGetValue(Key(p),out var v)&&v.Count>0?v.Min(s=>s.Dist(p)):999;
            var props=Spec().probes.Where(p=>p.kind=="prop"&&(p.name=="TramPlatform"||p.name=="TramSign"||p.name=="BusSign"||p.name=="Shelter"||p.name=="Curb")).ToArray();
            int platforms=0,signs=0,buses=0,shelters=0,curbs=0,propSamples=0,nativePlatforms=0,nativeSamples=0,nativeStops=0,bad=0;
            float minPlatform=999,minSigns=999,minAuthored=999;var why=new List<string>();
            void Bad(string t){bad++;if(why.Count<18)why.Add(t);}
            foreach(var group in props.GroupBy(p=>w.CellAt(new Vector3(p.x,0,p.z)))){
                var k=group.Key;var ch=Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var p in group){
                    if(!ch.Props.TryGetValue(p.id,out var obj)||!obj){Bad("Missing stop object "+p.id);continue;}
                    if(w.History.Conflicts.Contains(p.id))Bad("Conflicting stop revision "+p.id);
                    bool platform=p.name=="TramPlatform";if(platform)platforms++;else if(p.name=="TramSign")signs++;else if(p.name=="BusSign")buses++;else if(p.name=="Shelter")shelters++;else curbs++;
                    var cols=obj.GetComponentsInChildren<BoxCollider>(true);if(platform&&cols.Length==0)Bad("No physical platform collider "+p.id);
                    var samples=new List<Vector3>{obj.position};
                    foreach(var box in cols){
                        for(int i=0;i<4;i++)for(int k0=0;k0<=20;k0++){
                            var a=box.center+box.size*.5f;
                            a.x=box.center.x+(i<2?(i==0?-1:1)*.5f:(k0/20f-.5f))*box.size.x;
                            a.z=box.center.z+(i>=2?(i==2?-1:1)*.5f:(k0/20f-.5f))*box.size.z;
                            samples.Add(box.transform.TransformPoint(a));
                        }
                    }
                    float d=samples.Min(Dist);propSamples+=samples.Count;
                    if(platform){minPlatform=Mathf.Min(minPlatform,d);if(d<1.6f)Bad("Actual platform touches tram swept envelope "+p.id+" "+d.ToString("F3"));}
                    else{minSigns=Mathf.Min(minSigns,d);if(d<1.45f)Bad("Stop/curb fixture on track "+p.id+" "+d.ToString("F3"));}
                }
            }
            var cells=lines.Select(s=>w.CellAt(s.a)).Distinct().ToArray();
            foreach(var cell in cells){
                var ch=Cell(w,new Vector3((cell.x+.5f)*1024,0,(cell.y+.5f)*1024));
                foreach(var f in ch.GetComponentsInChildren<MeshFilter>(true)){
                    string label=f.name;
                    bool platform=label=="Трамвайная платформа"||label=="Трамвайная посадочная платформа"||label.StartsWith("Посадочная площадка ·",StringComparison.Ordinal);
                    if(!platform||!f.sharedMesh||!f.sharedMesh.isReadable)continue;
                    nativePlatforms++;if(!f.GetComponent<MeshCollider>()||!f.GetComponent<MeshCollider>().sharedMesh)Bad("Authored boarding platform has no physical mesh "+label);
                    var v=f.sharedMesh.vertices.Select(p=>f.transform.TransformPoint(p)).ToArray();
                    float d=v.Min(Dist);nativeSamples+=v.Length;minAuthored=Mathf.Min(minAuthored,d);
                    if(d<1.40f)Bad("Authored native platform overlaps actual tram envelope "+label+" chunk"+cell+" min"+d.ToString("F3"));
                }
                foreach(var tr in ch.GetComponentsInChildren<Transform>(true)){
                    if(!tr.name.StartsWith("Трамвайная остановка",StringComparison.Ordinal))continue;
                    nativeStops++;float d=Dist(tr.position);if(d<1.4f)Bad("Authored native stop marker on track "+tr.name+" "+d.ToString("F3"));
                }
            }
            Debug.Log($"ROUTE10_ALL_STOPS generatedPlatforms={platforms} tramSigns={signs} busSigns={buses} shelters={shelters} curbs={curbs} actualModelFootprintSamples={propSamples} minGeneratedPlatformRail={minPlatform:F3} minOtherStopRail={minSigns:F3} authoredPlatformMeshes={nativePlatforms} authoredMeshVertices={nativeSamples} authoredStopMarkers={nativeStops} minAuthoredPlatformRail={minAuthored:F3} violations={bad}");
            Assert(platforms==23&&signs==33&&buses==30&&shelters==8&&curbs==26&&nativePlatforms==7&&nativeSamples>20&&bad==0,string.Join("; ",why));
        }
        [Serializable] public class AuthoredPlatformDump{public string label,parent,cell;public Vector3[] vertices;public Vector3 min,max,closestVertex,nearestRail;public int nearestEdge;public float nearestDistance;}
        [Serializable] public class AuthoredPlatformDumps{public AuthoredPlatformDump[] platforms;}
        public static void ExportAuthoredPlatforms(){
            BatchOnly();var w=Load();var n=Network();var c=n.Bake();var active=Chain(n,n.start);
            var all=new List<AuthoredPlatformDump>();
            var cells=active.SelectMany(i=>c[i].points.Select(p=>w.CellAt(p))).Distinct().ToArray();
            foreach(var k in cells){
                var ch=Cell(w,new Vector3((k.x+.5f)*1024,0,(k.y+.5f)*1024));
                foreach(var f in ch.GetComponentsInChildren<MeshFilter>(true)){
                    string label=f.name;bool platform=label=="Трамвайная платформа"||label=="Трамвайная посадочная платформа"||label.StartsWith("Посадочная площадка ·",StringComparison.Ordinal);
                    if(!platform||!f.sharedMesh||!f.sharedMesh.isReadable)continue;
                    var m=f.sharedMesh;var vs=m.vertices.Select(p=>f.transform.TransformPoint(p)).ToArray();var tri=m.triangles;
                    var min=new Vector3(vs.Min(v=>v.x),vs.Min(v=>v.y),vs.Min(v=>v.z));var max=new Vector3(vs.Max(v=>v.x),vs.Max(v=>v.y),vs.Max(v=>v.z));
                    float best=999;int bestEdge=-1;var bestQ=Vector3.zero;var bestP=Vector3.zero;
                    foreach(int edge in active){
                        var pts=c[edge].points;
                        if(pts.All(p=>p.x<min.x-30||p.x>max.x+30||p.z<min.z-30||p.z>max.z+30))continue;
                        for(int i=1;i<pts.Length;i++){
                            var a=pts[i-1];var v=pts[i]-a;var t2=new Vector2(v.x,v.z);float den=Mathf.Max(.000001f,t2.sqrMagnitude);
                            foreach(var q in vs){
                                float t=Mathf.Clamp01(Vector2.Dot(new Vector2(q.x-a.x,q.z-a.z),t2)/den);var p=a+t*v;float d=new Vector2(p.x-q.x,p.z-q.z).magnitude;
                                if(d<best){best=d;bestEdge=edge;bestQ=q;bestP=p;}
                            }
                        }
                    }
                    string parent="";for(var t=f.transform;t&&t!=ch.transform;t=t.parent)parent=t.name+"/"+parent;
                    all.Add(new AuthoredPlatformDump{label=label,parent=parent,cell=k.ToString(),vertices=tri.Select(i=>vs[i]).ToArray(),min=min,max=max,closestVertex=bestQ,nearestRail=bestP,nearestEdge=bestEdge,nearestDistance=best});
                    Debug.Log($"ROUTE10_AUTHORED_PLATFORM {label} {k} bbox={min:F3}..{max:F3} closest={bestQ:F3} rail={bestP:F3} edge{bestEdge} gap{best:F3} {parent}");
                }
            }
            File.WriteAllText(Path.Combine(Home,Environment.GetEnvironmentVariable("ROUTE10_AUTHORED_PLATFORM_DUMP")??"authored-platforms-native-before-fix.json"),JsonUtility.ToJson(new AuthoredPlatformDumps{platforms=all.ToArray()}));
        }
        public static void CheckAllStopsAndDump(){BatchOnly();ExportAuthoredPlatforms();NativeAllStopClearance();}
        public static void CheckAllStopsOnly(){BatchOnly();NativeAllStopClearance();NativeStopTopSurfaces();NativeRakitRoadWidth();}
        public static void ProbeLastRakitGauge(){
            BatchOnly();var w=Load();var p=new Vector3(1157.25f,0,3508.16f);Cell(w,p);
            for(int i=-5;i<=5;i++)for(int j=-5;j<=5;j++){
                var q=p+new Vector3(.20f*i,0,.20f*j);var hits=Physics.RaycastAll(q+Vector3.up*2,Vector3.down,4);
                Debug.Log($"ROUTE10_LAST_GAUGE x{q.x:F3} z{q.z:F3} "+string.Join(",",hits.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));
            }
        }
        public static void CheckAllStopsAndGauge(){BatchOnly();ProbeLastRakitGauge();NativeAllStopClearance();}
        public static void CheckRakitOnly(){BatchOnly();NativeRakitRoadWidth();}
        public static void CheckPairSurfacesOnly(){BatchOnly();NativePairedSurfaces();NativeApproachMasks();}
        public static void CheckFlatBridgeAndFixturesOnly(){
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("flat deck independent climb and submerged supports",NativeFlatBridgeAndClimb);
            Test("prior aligned platform geometry and stop revisions",NativePlatforms);
            Test("new exact relocated platform, curb and stop objects",NativePairedPlatforms);
            var fail=SessionState.GetInt(Active+".fails",0);Debug.Log("ROUTE10_FLAT_AND_FIXTURES "+(fail==0?"PASS":"FAIL")+" failures="+fail);if(fail!=0)EditorApplication.Exit(1);
        }
        public static void CheckPairCore(){
            BatchOnly();SessionState.SetInt(Active+".fails",0);
            Test("base and tram tools",Basic);Test("actual graph",Graph);Test("native pair editor",NativeSharedPairEditor);Test("pair transition surface",VerifySurfaceTransitions);Test("synchronized actual paired material",NativePairedSurfaces);
            Test("flat Kuznetsky deck",Bridges);Test("flat motor roads and pedestrian gallery",BridgePaths);Test("preserved lower gallery roads",CorrectFlyover);Test("deeper river and banks",TomBanks);Test("secondary river bridges",OtherTomBridges);Test("flat bridge and independent rail climb",NativeFlatBridgeAndClimb);Test("pedestrian guards",WalkGuards);
            Test("real asphalt joined-road patch",()=>NativeSharedRoadJoin(true));Test("Raduga authored driveway gutter",NativeRadugaGutter);Test("pair physical corridor clearance",()=>MeasureMedian(true,true));
            var fail=SessionState.GetInt(Active+".fails",0);Debug.Log("ROUTE10_PAIR_CORE "+(fail==0?"PASS":"FAIL")+" failures="+fail);if(fail!=0)EditorApplication.Exit(1);
        }
        public static void CapturePairOther(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("pair_ref1_")||v.name.StartsWith("pair_ref5_")).ToArray());}
        public static void CapturePairRemaining(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("pair_ref6")||v.name.StartsWith("pair_ref7")||v.name.StartsWith("pair_ref10")||v.name.StartsWith("pair_ref2alt")).ToArray());}
        public static void ExportAndCaptureRemaining(){BatchOnly();ExportRoadMeshRegions();CapturePairRemaining();}

        [Serializable] public sealed class ManualPoleProbe {
            public int tileX,tileZ,row,side,legacy; public Vector3 p;
            public bool bridge,nativeMeshBase,grounded,road;
            public float nearestAxisM;
            public string[] nearbySurfaces;
        }
        [Serializable] public sealed class ManualFixtureSurvey {public string networkSHA; public ManualPoleProbe[] poles;}
        // Standalone physical evidence for pole fixes. A fallback row is not a displayed
        // pole merely because it exists in the JSON: also report the rendered base.
        // Survey the irregular frontage by the railway terminus from the physically rendered map.
        // The small lateral service road is absent from the source road-width approximation.
        [Serializable] public sealed class PoleSiteMap {public Vector3[] safe,road;}
        public static void SnapshotPolePlacementSites(){
            BatchOnly();var w=Load();var o=new Vector3(-2380.58f,0,-4753.30f);
            Cell(w,o);var safe=new List<Vector3>();var road=new List<Vector3>();
            for(int x=-28;x<=28;x++)for(int z=-32;z<=32;z++){
                var p=o+new Vector3(x*.75f,0,z*.75f);
                var hits=Physics.RaycastAll(p+Vector3.up*1.1f,Vector3.down,4f).Where(h=>Mathf.Abs(h.point.y-p.y)<.25f).ToArray();
                if(hits.Length==0)continue;
                if(hits.Any(h=>Hroad(w,h)&&Mathf.Abs(h.point.y-p.y)<.20f)){road.Add(p);continue;}
                if(hits.All(h=>h.collider.name=="Рельеф"))safe.Add(p);
            }
            File.WriteAllText(Path.Combine(Home,"pole-placement-candidates.json"),JsonUtility.ToJson(new PoleSiteMap{safe=safe.ToArray(),road=road.ToArray()}));
            Debug.Log($"ROUTE10_POLE_SITE_SURVEY groundOnly={safe.Count} road={road.Count}");
        }
        public static void SnapshotManualFixtures(){ManualFixtureScan(false);}
        static void ManualFixtureScan(bool enforce){
            BatchOnly();var w=Load();var n=Network();var cs=n.Bake();var lines=Segments(Chain(n,n.start).Concat(CounterChain(n)).Select(i=>cs[i].points));
            Vector2Int Key(Vector3 p)=>new(Mathf.FloorToInt(p.x/24),Mathf.FloorToInt(p.z/24));
            var index=new Dictionary<Vector2Int,List<Segment2>>();
            foreach(var s in lines){
                var lo=Key(Vector3.Min(s.a,s.b)-new Vector3(30,0,30));var hi=Key(Vector3.Max(s.a,s.b)+new Vector3(30,0,30));
                for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++){var k=new Vector2Int(x,z);if(!index.TryGetValue(k,out var v))index[k]=v=new();v.Add(s);}
            }
            var json=Resources.Load<TextAsset>("Kemerovo/Route10ContactWires");var wires=JsonUtility.FromJson<WireLayout>(json.text);var result=new List<ManualPoleProbe>();
            foreach(var tile in wires.tiles){
                if(tile.supports==null||tile.supports.Length==0)continue;
                var ch=Cell(w,new Vector3((tile.x+.5f)*1024,0,(tile.z+.5f)*1024));
                var mesh=ch.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(f=>f.name=="Трамвай №10 · опоры контактной сети");
                var bins=new Dictionary<Vector2Int,List<Vector3>>();
                if(mesh&&mesh.sharedMesh&&mesh.sharedMesh.isReadable)foreach(var v in mesh.sharedMesh.vertices){
                    var vv=mesh.transform.TransformPoint(v);var key=Key(vv);if(!bins.TryGetValue(key,out var l))bins[key]=l=new();l.Add(vv);}
                for(int ri=0;ri<tile.supports.Length;ri++){
                    var row=tile.supports[ri];for(int side=0;side<(row.pair?2:1);side++){
                        var p=side==0?row.left:row.right;var k=Key(p);
                        bool rendered=false;
                        for(int i=-1;i<=1&&!rendered;i++)for(int j=-1;j<=1&&!rendered;j++)
                            if(bins.TryGetValue(k+new Vector2Int(i,j),out var local))rendered=local.Any(v=>Mathf.Abs(v.y-p.y)<.31f&&(new Vector2(v.x-p.x,v.z-p.z)).sqrMagnitude<.25f*.25f);
                        var hits=Physics.RaycastAll(p+Vector3.up*1.1f,Vector3.down,24f).Where(h=>Mathf.Abs(h.point.y-p.y)<.25f).ToArray();
                        float rail=index.TryGetValue(k,out var segments)?segments.Where(s=>Mathf.Min(s.a.y,s.b.y)<p.y+3f&&Mathf.Max(s.a.y,s.b.y)>p.y-3f).Select(s=>s.Dist(p)).DefaultIfEmpty(999f).Min():999f;
                        result.Add(new ManualPoleProbe{tileX=tile.x,tileZ=tile.z,row=ri,side=side,legacy=row.legacy,bridge=row.bridge,p=p,nativeMeshBase=rendered,grounded=hits.Length>0,road=hits.Any(h=>Hroad(w,h)&&Mathf.Abs(p.y-h.point.y)<.20f),nearestAxisM=rail,nearbySurfaces=hits.Select(h=>h.collider.name).Distinct().OrderBy(v=>v,StringComparer.Ordinal).ToArray()});
                    }
                }
            }
            var report=new ManualFixtureSurvey{networkSHA=Hash("Assets/Resources/Kemerovo/TramNetwork.asset"),poles=result.ToArray()};
            var path=Path.Combine(Home,"manual-pole-survey.json");File.WriteAllText(path,JsonUtility.ToJson(report));
            Debug.Log($"ROUTE10_MANUAL_POLE_SNAPSHOT poles={result.Count} shown={result.Count(p=>p.nativeMeshBase)} nonBridgeNativeOnRoad={result.Count(p=>p.nativeMeshBase&&!p.bridge&&p.road)} nonBridgeNativeNearRails={result.Count(p=>p.nativeMeshBase&&!p.bridge&&p.nearestAxisM<1.53f)} path={path}");
            Assert(result.Count>500,"Missing support coverage");w.Clear();
            if(enforce){
                // The historic bridge legitimately places posts 1.50m along the outside edge of its own deck.
                // Count all bridge posts, but accept 1.40m there instead of the at-grade 1.53m requirement.
                var shown=result.Where(p=>p.nativeMeshBase).ToList();var bad=shown.Where(p=>!p.grounded||(!p.bridge&&p.road)||p.nearestAxisM<(p.bridge?1.40f:1.53f)).ToList();
                Debug.Log($"ROUTE10_MANUAL_POLE_GATE actualBases={shown.Count} visibleOnBridges={shown.Count(v=>v.bridge)} errors={bad.Count}");
                Assert(shown.Count>=595&&bad.Count==0,string.Join("; ",bad.Take(20).Select(v=>$"tile({v.tileX},{v.tileZ}) support[{v.row}] side{v.side} {v.p:F2} axis={v.nearestAxisM:F2} road={v.road} grounded={v.grounded}")));
            }
        }
        public static void CapturePairFinish(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("pair_")||v.name.StartsWith("bridge_flat_")).ToArray());}
        public static void ExportAndCapturePairBefore(){BatchOnly();ExportRoadMeshRegions();CapturePairFinish();}
        public static void CaptureMedian(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("25_")||v.name.StartsWith("26_")||v.name.StartsWith("27_")||v.name.StartsWith("28_")).ToArray());}
        public static void CaptureSmoothing(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("20_")||v.name.StartsWith("21_")||v.name.StartsWith("22_")||v.name.StartsWith("23_")||v.name.StartsWith("24_")).ToArray());}
        public static void CaptureDecorative(){BatchOnly();CaptureSet(Load(),Spec().shots.Where(v=>v.name.StartsWith("17_")||v.name.StartsWith("18_")||v.name.StartsWith("19_")).ToArray());}
        public static void Capture()
        {
            BatchOnly();CaptureSet(Load(),Spec().shots);
        }
        static void CaptureSet(CityWorld w,CameraShot[] shots)
        {
            var m=Network();using var vis=new TramVisual(m);
            var go=new GameObject("Route 10 reference camera");var cam=go.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new Color(.65f,.77f,.9f);cam.fieldOfView=55;cam.farClipPlane=1300;cam.nearClipPlane=.1f;cam.allowHDR=false;cam.allowMSAA=false;
            const int cw=1440,ch=960;var rt=new RenderTexture(cw,ch,24,RenderTextureFormat.ARGB32);rt.Create();string dest=Path.Combine(Home,"screens");Directory.CreateDirectory(dest);
            try{foreach(var sh in shots??Array.Empty<CameraShot>()){
               var at=new Vector3(sh.x,sh.y,sh.z);var dir=new Vector3(sh.dx,0,sh.dz).normalized;Assert(dir.sqrMagnitude>.8f,"Camera direction");
               w.ShowArea(at,1);var side=Vector3.Cross(Vector3.up,dir);cam.transform.position=at-dir*sh.back+side*sh.side+Vector3.up*sh.up;cam.transform.LookAt(at+dir*6);
               cam.aspect=(float)cw/ch;var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};Assert(RenderPipeline.SupportsRenderRequest(cam,req),"URP unavailable");
               for(int i=0;i<2;i++){vis.Draw(cam);RenderPipeline.SubmitRenderRequest(cam,req);}
               var old=RenderTexture.active;RenderTexture.active=rt;var tex=new Texture2D(cw,ch,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,cw,ch),0,0);tex.Apply();
               File.WriteAllBytes(Path.Combine(dest,sh.name+".png"),tex.EncodeToPNG());RenderTexture.active=old;U.DestroyImmediate(tex);
               Debug.Log($"ROUTE10_IMAGE {sh.name} camera={cam.transform.position:F2} target={at:F2}");}}
            finally{rt.Release();U.DestroyImmediate(rt);U.DestroyImmediate(go);w.Clear();}
        }
    }
}
