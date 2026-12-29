using System;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        // Use -executeMethod Panos.CityEditor.CityEditorWindow.VerifyFreeRailEdit in an isolated copy.
        public static void VerifyFreeRailEdit()
        {
            void Check(bool ok,string tag){if(!ok)throw new InvalidOperationException("Free rail edit: "+tag);}
            var m=CreateInstance<TramNetwork>();
            try
            {
                m.AddPoint(new Vector3(1080,.20f,87));m.AddPoint(new Vector3(1099,.90f,80));
                var source=new TramNetwork.Edge{route=TramNetwork.SouthernCounterLoop,authoredStage=2,
                    counterStart=150,counterEnd=172,counterBed=2,surfaceTransition=4.2f,
                    crossings=new[]{new TramNetwork.RoadCrossing{point=new Vector2(1088,82),normal=Vector2.right,halfWidth=3}}};
                int rail=m.Connect(0,1,source);var e=m.edges[rail];
                e.from=new Vector3(7,.5f,-1);e.to=new Vector3(-2,.15f,7);
                const float f=.319f;
                var old=new Vector3[101];
                for(int i=0;i<old.Length;i++)old[i]=m.Point(e,i/100f);
                Check(AnchorAt(m,rail,.001f,out bool endpoint)==0 && !endpoint && m.edges.Count==1,"reuse existing node");
                int group=-1;
                if(Application.isBatchMode)
                {
                    Undo.IncrementCurrentGroup();group=Undo.GetCurrentGroup();
                    Undo.RegisterCompleteObjectUndo(m,"Test route point insertion");
                }
                int mid=AnchorAt(m,rail,f,out bool inserted);var tail=m.edges[1];
                Check(inserted && mid==2 && e.b==tail.a && m.start==0 && m.Next(mid)==1,"one connected editable split");
                for(int i=0;i<old.Length;i++)
                {
                    float t=i/100f;
                    Vector3 p=t<=f?m.Point(e,t/f):m.Point(tail,(t-f)/(1-f));
                    Check(Vector3.Distance(old[i],p)<.001f,"exact source shape #"+i);
                }
                Check(e.route==source.route && tail.route==e.route && tail.authoredStage==e.authoredStage &&
                    tail.crossings.Length==1 && tail.crossings[0].halfWidth==3 && Mathf.Abs(tail.counterStart-e.counterEnd)<.0001f &&
                    Mathf.Abs(tail.counterEnd-172)<.0001f && Mathf.Abs(tail.surfaceTransition-4.2f)<.0001f,"route and survey metadata");
                var originalNode=m.nodes[mid].point;var p0=m.nodes[0].point;var p1=m.nodes[1].point;
                var u=tail.from;var v=e.to;var farU=e.from;var farV=tail.to;
                var q=Quaternion.Euler(13,32,5);TurnRailArms(tail,e,mid,q);
                Check(Vector3.Distance(tail.from,q*u)<.00001f && Vector3.Distance(e.to,q*v)<.00001f &&
                    m.nodes[mid].point==originalNode && m.nodes[0].point==p0 && m.nodes[1].point==p1 &&
                    e.from==farU && tail.to==farV,"rotate at knot, fixed endpoints");
                var off=new Vector3(3,.25f,4);float counterLength=e.to.magnitude;
                Check(WriteRailArm(tail,e,mid,off,true) && Vector3.Dot(e.to.normalized,off.normalized)<-.99999f &&
                    Mathf.Abs(e.to.magnitude-counterLength)<.00001f,"linked tangent preserves other length");
                var other=e.to;
                Check(WriteRailArm(tail,e,mid,off+Vector3.right,false)&&e.to==other,"independent arm");
                Check(!WriteRailArm(tail,e,mid,Vector3.zero,true),"reject zero vector");
                float sq=196,depth=float.PositiveInfinity,t0=0;int selected=-1;
                TryRailSegment(new Vector3(1,2,10),new Vector3(11,2,30),new Vector2(6,2),false,2,8,7,
                    ref sq,ref depth,ref selected,ref t0);
                Check(selected==7&&Mathf.Abs(t0-(2+.25f)/8)<.00001f,"perspective pick");
                TryRailSegment(new Vector3(1,2,-1),new Vector3(11,2,-2),new Vector2(6,2),false,0,8,8,
                    ref sq,ref depth,ref selected,ref t0);
                Check(selected==7,"behind camera");
                if(group>=0)
                {
                    Undo.FlushUndoRecordObjects();Undo.CollapseUndoOperations(group);
                    Undo.PerformUndo();Check(m.nodes.Count==2&&m.edges.Count==1,"undo");
                    Undo.PerformRedo();Check(m.nodes.Count==3&&m.edges.Count==2&&m.edges[1].from==off+Vector3.right,"redo");
                    Undo.ClearUndo(m);
                }
                Debug.Log("TRAM_FREE_EDIT_PASS: pick, exact split, endpoint reuse, connectivity, profile, rotate, linked/free handles; batch undo/redo.");
            }
            finally{DestroyImmediate(m);}
        }
    }
}
