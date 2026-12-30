// Route 10 geometry is sourced from OpenStreetMap contributors (ODbL).
// Contact-line appearance and support placement are visual game approximations.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        [Serializable] sealed class R10WireLine
        {
            public Vector3 a,b;
            public int legacy;
        }
        [Serializable] sealed class R10WireSupport
        {
            public Vector3 left,right,arm,arm2,decorativeArm;
            public bool pair,twotrack,bridge,hasDecorativeArm;
            public float top;
            public int legacy;
        }
        [Serializable] sealed class R10WireTile
        {
            public int x,z;
            public R10WireLine[] lines;
            public R10WireSupport[] supports;
        }
        [Serializable] sealed class R10WireData
        {
            public int version;
            public R10WireTile[] tiles;
        }
        static readonly string R10ContactResource="Kemerovo/Route10ContactWires";
        static TextAsset r10ContactSource;
        static Dictionary<Vector2Int,R10WireTile> r10ContactIndex;
        static bool TryRoute10ContactTile(Vector2Int cell, out R10WireTile tile)
        {
            tile=null;
            var source=Resources.Load<TextAsset>(R10ContactResource);
            if(!source)return false;
            if(source!=r10ContactSource || r10ContactIndex==null)
            {
                r10ContactSource=source;
                r10ContactIndex=new Dictionary<Vector2Int,R10WireTile>();
                var d=JsonUtility.FromJson<R10WireData>(source.text);
                if(d?.version!=1 || d.tiles==null)return false;
                foreach(var t in d.tiles)r10ContactIndex[new Vector2Int(t.x,t.z)]=t;
            }
            return r10ContactIndex.TryGetValue(cell,out tile);
        }

        // Original longitudinal wires in the editable stage-zero corridors are
        // replaced by the corresponding native survey (same mode label). The
        // source renderers mask only their covered longitudinal tubes. Retain
        // hand-built cross spans/masts and all unchanged detailed RDS stages.
        bool Route10WireAlreadyDrawn(int kind,CityOverrides edits)
        {
            if(!edits||edits.raduga==null||!edits.raduga.enabled||!edits.raduga.tramTracks||!edits.raduga.contactWires)return false;
            return kind switch
            {
                3=>RadugaSouthStageActive,
                4=>TsimlyanskayaStageActive,
                5=>MinersSouthStageActive,
                _=>false
            };
        }
        bool Route10AuthoredSupportPresent(int kind,CityOverrides edits)
        {
            if(!edits||edits.raduga==null||!edits.raduga.enabled||!edits.raduga.tramTracks||!edits.raduga.contactWires||!edits.raduga.streetLights)return false;
            var p=edits.raduga;
            return kind switch
            {
                1=>true,
                6=>p.extensionEnabled,
                7=>p.extensionEnabled&&p.longEnabled,
                8=>p.extensionEnabled&&p.longEnabled&&p.rakitEnabled,
                _=>false
            };
        }
        void BuildRoute10ContactWires(CityOverrides edits, Material[] materials)
        {
            if(!TryRoute10ContactTile(Cell,out var survey))return;
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!net || !net.HasRoute(10))return;
            var origin=CityData.Origin(Cell);
            var conductors=new MeshBuffer(); var columns=new MeshBuffer();var anchors=new MeshBuffer();
            var legacyMask=new bool[9];
            for(int i=1;i<legacyMask.Length;i++)legacyMask[i]=Route10WireAlreadyDrawn(i,edits);
            if(survey.lines!=null)foreach(var row in survey.lines)
            {
                if(row.legacy>=0 && row.legacy<legacyMask.Length && legacyMask[row.legacy])continue;
                Tube(conductors,row.a-origin,row.b-origin,.016f,5);
            }
            if(survey.supports!=null)foreach(var s in survey.supports)
            {
                // Logovoe only had longitudinal contact wires: its new cross-spans remain.
                // Full authored stages already have both poles and spans.
                bool priorSupport=s.legacy switch
                {
                    3=>RadugaSouthStageActive,
                    4=>TsimlyanskayaStageActive,
                    5=>MinersSouthStageActive,
                    1 or 6 or 7 or 8=>Route10AuthoredSupportPresent(s.legacy,edits),
                    _=>false
                };
                if(priorSupport)continue;
                var a=s.left-origin;var b=s.right-origin;
                var topA=new Vector3(a.x,s.top-origin.y,a.z);
                var topB=new Vector3(b.x,s.top-origin.y,b.z);
                var p=s.arm-origin;var q=s.arm2-origin;
                void Pole(Vector3 basePt,Vector3 tip)
                {
                    if(tip.y-basePt.y<=1)return;
                    Tube(columns,basePt,basePt+Vector3.up*.27f,s.bridge ? .133f : .218f,8);
                    Tube(columns,basePt+Vector3.up*.15f,tip-Vector3.up*.10f,.102f,8);
                    Tube(anchors,tip-Vector3.up*.13f,tip+Vector3.up*.04f,.092f,6);
                }
                // A manual rail can lie slightly outside an existing cross span. Join
                // the vertical dropper back to the span rather than leaving its top
                // suspended over the track or planting another pole in the road.
                void Dropper(Vector3 contact, Vector3 spanEnd)
                {
                    var top = contact + Vector3.up * Mathf.Max(.12f, s.top-origin.y-contact.y);
                    var v = spanEnd-topA;
                    var joint = topA + v * Mathf.Clamp01(Vector3.Dot(top-topA,v)/Mathf.Max(.0001f,v.sqrMagnitude));
                    if ((top-joint).sqrMagnitude > .000144f)
                    {
                        Tube(anchors,joint,top,.028f,5);
                        var nearestPost = s.pair && (topB-joint).sqrMagnitude < (topA-joint).sqrMagnitude ? topB : topA;
                        if ((top-joint).sqrMagnitude > .49f && (nearestPost-joint).sqrMagnitude < 4f)
                            Tube(anchors,nearestPost-Vector3.up*.45f,Vector3.Lerp(joint,top,.72f),.021f,5);
                    }
                    Tube(anchors,contact,top,.016f,5);
                }
                Pole(a,topA);
                if(s.pair)
                {
                    Pole(b,topB);
                    // Span follows the post top, short droppers meet each actual track centre.
                    Tube(anchors,topA,topB,.021f,5);
                    Dropper(p,topB);
                    if(s.twotrack)Dropper(q,topB);
                }
                else
                {
                    var far=Vector3.Distance(topA,p)>=Vector3.Distance(topA,q)?p:q;
                    var tip=far+Vector3.up*Mathf.Max(.12f,s.top-origin.y-far.y);
                    Tube(anchors,topA,tip,.046f,6);
                    Tube(anchors,topA-Vector3.up*.72f,Vector3.Lerp(topA,tip,.72f),.027f,5);
                    Dropper(p,tip);
                    if(s.twotrack)Dropper(q,tip);
                }
                if(s.hasDecorativeArm)
                {
                    // A tiny secondary bracket branches from an existing safe span.
                    // It supports the adjacent decorative wire, never adds another pole
                    // or moves the existing active rail/contact wire.
                    var w=s.decorativeArm-origin;
                    var tip=new Vector3(w.x,s.top-origin.y,w.z);
                    var end=s.pair ? topB : new Vector3(
                        Vector3.Distance(topA,p)>=Vector3.Distance(topA,q)?p.x:q.x,
                        s.top-origin.y,
                        Vector3.Distance(topA,p)>=Vector3.Distance(topA,q)?p.z:q.z);
                    if(!s.pair&&!s.twotrack)end=new Vector3(p.x,s.top-origin.y,p.z);
                    var axis=end-topA;
                    var joint=topA+axis*Mathf.Clamp01(Vector3.Dot(tip-topA,axis)/Mathf.Max(.0001f,axis.sqrMagnitude));
                    if(Vector3.Distance(joint,tip)>.04f)
                    {
                        Tube(anchors,joint,tip,.028f,5);
                        var v=Vector3.Distance(topA,joint)<Vector3.Distance(end,joint)?topA:s.pair?end:topA;
                        Tube(anchors,v-Vector3.up*.45f,Vector3.Lerp(joint,tip,.72f),.018f,5);
                    }
                    Tube(anchors,w,tip,.016f,5);
                }
            }
            // One mesh per material in each streamed map chunk; poles only look solid, to
            // avoid introducing untested roadway physics in the game.
            AddMesh("Трамвай №10 · контактные провода",conductors,materials[4],false,finish:default,tint:new Color(.22f,.23f,.23f));
            AddMesh("Трамвай №10 · опоры контактной сети",columns,materials[4],false,finish:default,tint:new Color(.42f,.44f,.42f));
            AddMesh("Трамвай №10 · растяжки и подвесы",anchors,materials[4],false,finish:default,tint:new Color(.25f,.28f,.27f));
        }

        // Consumed by Unity integration diagnostics without reading private asset state.
        public static bool Route10ContactTileCounts(Vector2Int cell,out int lines,out int supports)
        {
            lines=supports=0;
            if(!TryRoute10ContactTile(cell,out var t))return false;
            lines=t.lines?.Length??0;supports=t.supports?.Length??0;
            return true;
        }
    }
}
