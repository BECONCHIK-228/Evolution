// Verify actual meshes, revision heads and route spawn anchors for the two diagonal stop pairs.
using System;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEngine;
using UnityEditor.SceneManagement;

namespace Panos.CityEditor
{
    public static class TramDiagonalStopsQA
    {
        static readonly Vector3 O=new(675.1151f,0,1394.116f), F=new(.452590f,0,.891719f);
        static readonly Vector3 RDSO=new(667.3954f,0,1398.01343f), RDSR=new(.877472765f,0,-.479626466f);
        static float S(Vector3 p)=>Vector3.Dot(p-O,F);
        static bool East(Vector3 p)=>Vector3.Dot(p-RDSO,RDSR)>0;
        static void Need(bool condition,string message){if(!condition)throw new InvalidOperationException(message);}
        [Serializable] sealed class StopList{public TramDriver.Route10Stop[] stops;}

        public static void Check()
        {
            Need(Application.isBatchMode,"Batch only");EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();Need(w,"Missing Kemerovo world");
            w.ShowArea(O+F*56,1);Physics.SyncTransforms();
            var chunk=w.LoadedChunk(new Vector2Int(0,1));Need(chunk,"Missing MZhK chunk");
            var n=Resources.Load<TramNetwork>(TramNetwork.Resource);var c=n.Bake();
            var lines=new List<(Vector2 a,Vector2 b)>();
            for(int i=0;i<c.Length;i++)
            {
                if(n.edges[i].route!=10)continue;var pts=c[i].points;
                if(pts.All(p=>S(p)<-5||S(p)>100||Mathf.Abs(Vector3.Dot(p-RDSO,RDSR))>18))continue;
                for(int j=1;j<pts.Length;j++)lines.Add((new(pts[j-1].x,pts[j-1].z),new(pts[j].x,pts[j].z)));
            }
            float Dist(Vector3 p)
            {
                var q=new Vector2(p.x,p.z);float best=float.PositiveInfinity;
                foreach(var e in lines)
                {var d=e.b-e.a;float t=Mathf.Clamp01(Vector2.Dot(q-e.a,d)/Mathf.Max(.000001f,d.sqrMagnitude));best=Mathf.Min(best,Vector2.Distance(q,e.a+t*d));}
                return best;
            }
            int west=0,east=0;float clearance=999,minW=999,maxW=-999,minE=999,maxE=-999;
            foreach(var mesh in chunk.GetComponentsInChildren<MeshFilter>(true))
            {
                if(mesh.name!="Секции металлического ограждения"&&mesh.name!="Стойки ограждения")continue;
                if(!mesh.transform.parent.name.Contains("Трамвайная зона"))continue;
                Need(mesh.sharedMesh&&mesh.GetComponent<MeshCollider>(),"MZhK fence lacks physical mesh");
                foreach(var v in mesh.sharedMesh.vertices)
                {
                    var q=mesh.transform.TransformPoint(v);float s=S(q);bool e=East(q);
                    if(e){east++;minE=Mathf.Min(minE,s);maxE=Mathf.Max(maxE,s);}
                    else{west++;minW=Mathf.Min(minW,s);maxW=Mathf.Max(maxW,s);}
                    clearance=Mathf.Min(clearance,Dist(q));
                }
            }
            Need(west>20&&east>20&&minE>13.65f&&maxE<52.35f&&minW>59.65f&&maxW<85.35f,
                $"MZhK unexpected or duplicate fence footprints W {minW:F2}..{maxW:F2}; E {minE:F2}..{maxE:F2}");
            Need(clearance>=1.38f,$"MZhK fence touches swept tracks: {clearance:F3}");
            var signData=new[]{
                (id:"1df5c853889451a585cf7a9c70b2f2fc",position:new Vector3(681.65856f,.068f,1416.66452f),d:0),
                (id:"e32a8798177d56eab4bf22a7c91a26d7",position:new Vector3(701.56024f,.068f,1468.05531f),d:1)
            };
            var allowed=new HashSet<string>(signData.Select(v=>v.id));
            foreach(var pair in chunk.Props)
            {
                var p=pair.Value.position;float s=S(p);
                if(s<8||s>92||Mathf.Abs(Vector3.Dot(p-RDSO,RDSR))>25)continue;
                if(!w.History.heads.TryGetValue(pair.Key,out var heads))continue;
                if(heads.Any(h=>h.FindChange(pair.Key)?.value.kind=="R10_TramSign"))
                    Need(allowed.Contains(pair.Key),"Unexpected additional MZhK tram sign: "+pair.Key);
            }
            foreach(var r in signData)
            {
                Need(chunk.Props.TryGetValue(r.id,out var obj)&&obj&&Vector3.Distance(obj.position,r.position)<.02f&&!w.History.Conflicts.Contains(r.id),"Missing or stale MZhK sign "+r.id);
                Need(obj.GetComponentInChildren<Collider>(),"MZhK sign has no real post");
                var hits=Physics.RaycastAll(r.position+Vector3.up*.085f,Vector3.down,.5f).Where(h=>!h.transform.IsChildOf(obj)).ToArray();
                Need(hits.Any(h=>h.collider.name=="Бетонное основание трамвая"&&Mathf.Abs(h.point.y-r.position.y)<.025f),"MZhK tram sign not grounded on median");
                Need(!hits.Any(h=>h.collider.name.StartsWith("Асфальт",StringComparison.Ordinal)||h.collider.name=="Дорожное полотно"),"MZhK tram sign in traffic lane");
                float post=Dist(obj.position);Need(post>1.75f,"MZhK post touches tram");
                foreach(var mesh in obj.GetComponentsInChildren<MeshFilter>(true))
                    foreach(var vertex in mesh.sharedMesh.vertices)
                        Need(Dist(mesh.transform.TransformPoint(vertex))>=1.42f,"MZhK sign panel in swept footprint");
            }
            var stop=JsonUtility.FromJson<StopList>(Resources.Load<TextAsset>("Kemerovo/Route10Stops").text).stops.Where(s=>s.name=="Молодёжный жилищный комплекс").ToArray();
            Need(stop.Length==2&&stop.Select(s=>s.direction).Distinct().Count()==2,"MZhK metadata lost direction");
            foreach(var st in stop)Need(Dist(st.Position)<.03f&&Mathf.Abs(S(st.Position)-(st.direction==0?33f:72.5f))<.05f&&East(st.Position)==(st.direction==0),"MZhK spawn point not on correct active boarding approach");
            Debug.Log($"TRAM_DIAGONAL_MZHK_PASS W {minW:F2}..{maxW:F2} ({west} vertices) E {minE:F2}..{maxE:F2} ({east} vertices) clearance={clearance:F3} two grounded signs, two direction anchors");
            w.ShowArea(new Vector3(1295,0,3054),2);Physics.SyncTransforms();
            int guardsW=0,guardsE=0;
            foreach(var cell in new[]{new Vector2Int(1,2),new Vector2Int(1,3)})
            {
                var ch=w.LoadedChunk(cell);Need(ch,"Missing Lineynaya tile");
                // P(r,s,d,h) offsets from a curving carriageway normal, so
                // Station(world) on the real island need not equal nominal s.
                // Match the physical top under each guard, then classify by its
                // actual platform mesh. Never accept a guard on plain median.
                var plats=ch.GetComponentsInChildren<MeshCollider>(true)
                    .Where(x=>x.name=="Посадочная площадка · Линейная"&&x.sharedMesh).ToArray();
                foreach(var tr in ch.GetComponentsInChildren<Transform>(true).Where(t=>t.name=="Барьер у остановки"))
                {
                    float s=S(tr.position);var q=tr.position;
                    var host=plats.SingleOrDefault(p=>p.Raycast(new Ray(q+Vector3.up,Vector3.down),out var hit,2));
                    Need(host,"Extra Lineynaya guard not on actual boarding island at "+s.ToString("F3"));
                    float lo=host.sharedMesh.vertices.Min(v=>S(host.transform.TransformPoint(v)));
                    float hi=host.sharedMesh.vertices.Max(v=>S(host.transform.TransformPoint(v)));
                    Need(s>=lo-.03f&&s<=hi+.03f,"Guard outside actual platform bounds");
                    if(hi<1760f&&lo>1719f)guardsE++;
                    else if(lo>1762f&&hi<1805f)guardsW++;
                    else throw new InvalidOperationException($"Unexpected Lineynaya platform extent {lo:F3}..{hi:F3}");
                }
            }
            Need(guardsW>8&&guardsE>8,"Lineynaya lost actual protected boarding platforms");
            Debug.Log($"TRAM_DIAGONAL_LINEYNAYA_PASS east modules={guardsE} west modules={guardsW}");
        }
    }
}
