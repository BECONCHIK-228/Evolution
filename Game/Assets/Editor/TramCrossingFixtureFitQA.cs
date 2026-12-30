// Targeted Unity physical regression for the relocated Bor crossing sign and Railway Station ramp.
using System;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using UnityEngine;
using UnityEditor.SceneManagement;
namespace Panos.CityEditor
{
    public static class TramCrossingFixtureFitQA
    {
        public static void Check()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Batch only");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            var p=new Vector3(-1304.9157f,.043f,-1056.6249f);
            w.ShowArea(p,1);Physics.SyncTransforms();var ch=w.LoadedChunk(w.CellAt(p));
            const string id="cfe98149e1e15f9b80169a5ca2f4bc43";
            if(!ch.Props.TryGetValue(id,out var sign)||!sign||w.History.Conflicts.Contains(id)||Vector3.Distance(sign.position,p)>.025f)
                throw new InvalidOperationException("Missing or stale Bor crossing sign");
            if(!sign.GetComponentInChildren<CapsuleCollider>())throw new InvalidOperationException("Crossing sign has no real pole collider");
            bool Road(RaycastHit h)=>h.collider.name=="Дорожное полотно"||h.collider.name=="Road"||h.collider.name.StartsWith("Асфальт",StringComparison.Ordinal);
            var failures=new List<string>();int shoulder=0,ramp=0;
            foreach(var off in new[]{Vector3.zero,Vector3.forward*.18f,Vector3.back*.18f,Vector3.right*.18f,Vector3.left*.18f})
            {
                var hits=Physics.RaycastAll(p+off+Vector3.up*.085f,Vector3.down,.5f).Where(h=>!h.transform.IsChildOf(sign)).ToArray();
                if(hits.Any(Road)||!hits.Any(h=>h.collider.name=="Тротуары и дорожки"&&Mathf.Abs(h.point.y-p.y)<.025f)) failures.Add("Bor sign shoulder "+(p+off)+" "+string.Join(",",hits.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));else shoulder++;
            }
            var n=Resources.Load<TramNetwork>(TramNetwork.Resource);var curves=n.Bake();
            float min=999;
            foreach(var mesh in sign.GetComponentsInChildren<MeshFilter>(true))
            {
                if(!mesh.sharedMesh)continue;var b=mesh.sharedMesh.bounds;
                for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++)
                {
                    var q=mesh.transform.TransformPoint(b.center+new Vector3(b.extents.x*x,0,b.extents.z*z));q.y=0;
                    for(int i=0;i<curves.Length;i++)
                    {
                        if(n.edges[i].route!=10&&n.edges[i].route!=1010)continue;var ps=curves[i].points;
                        for(int j=1;j<ps.Length;j++)
                        {var a=ps[j-1];a.y=0;var v=ps[j]-a;v.y=0;float t=Mathf.Clamp01(Vector3.Dot(q-a,v)/Mathf.Max(.000001f,v.sqrMagnitude));min=Mathf.Min(min,Vector3.Distance(q,a+t*v));}
                    }
                }
            }
            if(min<1.6f)failures.Add("Bor sign on swept rail footprint "+min.ToString("F3"));
            // Actual top-face height probes on new Railway Station access ramp.
            var start=new Vector3(-2808.3885f,.1824f,-4682.5160f);var end=new Vector3(-2810.4695f,.043f,-4682.2343f);
            w.ShowArea(start,1);Physics.SyncTransforms();var side=Vector3.Cross(Vector3.up,end-start).normalized;
            foreach(float t in new[]{.10f,.45f,.82f,.98f})foreach(float u in new[]{-.35f,.35f})
            {
                var q=Vector3.Lerp(start,end,t)+side*u;
                var hits=Physics.RaycastAll(q+Vector3.up,Vector3.down,2f);
                if(!hits.Any(h=>h.collider.name=="Поверхность"&&Mathf.Abs(h.point.y-q.y)<.020f))failures.Add("Railway station ramp "+q.ToString("F3")+" "+string.Join(",",hits.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));else ramp++;
            }
            Debug.Log($"TRAM_CROSSING_FIXTURE_FIT shoulder={shoulder}/5 railMin={min:F3} ramp={ramp}/8 violations={failures.Count}");
            if(failures.Count!=0)throw new InvalidOperationException(string.Join("; ",failures));
        }
    }
}
