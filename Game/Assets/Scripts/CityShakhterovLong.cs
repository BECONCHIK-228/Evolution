using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Panos.City
{
    // Continuation of the same two OSM ways across the tile boundary. All stations
    // are in the original Raduga frame; each generated section has one owner tile.
    public sealed partial class CityChunk
    {
        private static readonly Vector2Int[] LongRoadCells = {new(0,1),new(1,1),new(0,2),new(1,2),new(1,3)};
        private static bool LongRoadCell(Vector2Int cell) => LongRoadCells.Contains(cell);
        private static bool LongRoadEnabled(CityOverrides e) => e && e.raduga != null &&
            e.raduga.enabled && e.raduga.extensionEnabled && e.raduga.longEnabled;
        private static readonly Vector2Int ReferenceCell = new(0,1);
        private const float LongSplit = 735f;
        private const float SchoolCross = 1174f;
        private const float JunctionStation = 1158f;

        // A detailed mesh may be owned by a different tile than its source axis.
        public static IEnumerable<Vector2Int> RoadDetailOwners(Vector2Int cell, Road road, Vector3[] updated,
            float width, CityOverrides edits)
        {
            if (!LongRoadEnabled(edits) || !LongRoadCell(cell)) yield break;
            bool avenue = road.Id == RadugaNorth || road.Id == RadugaSouthNext;
            if (RakitEnabled(edits) && (road.Id == ForkEast || road.Id == ForkLink))
            {
                yield return new Vector2Int(1,2);
                yield break;
            }
            if (!avenue && road.Id != RakitNorth && road.Id != RakitSouth) yield break;

            // Include the adjacent segments for tangents at each end of the edit.
            var old = road.Points;
            int first = 0, last = old.Length-1, end = updated.Length-1;
            while (first <= last && first <= end && old[first].Equals(updated[first])) first++;
            while (last >= first && end >= first && old[last].Equals(updated[end])) { last--; end--; }
            float lo = float.PositiveInfinity, hi = float.NegativeInfinity;
            var shift = CityData.Origin(cell) - CityData.Origin(ReferenceCell);
            void Include(Vector3[] path, int until)
            {
                for (int i = Math.Max(0, first-2); i <= Math.Min(path.Length-1, until+2); i++)
                {
                    float station = Station(path[i] + shift);
                    lo = Mathf.Min(lo, station);
                    hi = Mathf.Max(hi, station);
                }
            }
            if (width != road.Width) { lo = float.NegativeInfinity; hi = float.PositiveInfinity; }
            else
            {
                if (first > last && first > end) yield break;
                Include(old, last);
                Include(updated, end);
            }
            if (avenue && lo <= LongSplit + 2) yield return ReferenceCell;
            if (avenue && hi >= LongSplit - 2 && lo <= edits.raduga.longEnd + 2 ||
                RakitEnabled(edits) && hi >= edits.raduga.longEnd - 2 && lo <= RakitSplit + 2)
                yield return new Vector2Int(1,2);
            if (RakitEnabled(edits) && hi >= RakitSplit - 2) yield return new Vector2Int(1,3);
        }

        private static Road CorridorAxis(CityData data, CityOverrides edits, string id)
        {
            var points = new List<Vector3>();
            float width=9;
            foreach(var cell in LongRoadCells)
            {
                using var reader=data.Open(cell);
                if(reader==null) continue;
                reader.BaseStream.Position += (CityData.TerrainSteps+1)*(CityData.TerrainSteps+1)*4;
                int water=reader.ReadInt32();
                reader.BaseStream.Position+=water*36;
                int count=reader.ReadInt32();
                for(int i=0;i<count;i++)
                {
                    string key=reader.ReadInt64().ToString();
                    float w=reader.ReadSingle(); byte kind=reader.ReadByte(); int n=reader.ReadUInt16();
                    if(key!=id){reader.BaseStream.Position+=n*12;continue;}
                    var source=new Vector3[n];
                    for(int j=0;j<n;j++)source[j]=OnPlane(ReadPoint(reader));
                    var edit=edits.roads.FindLast(e=>e.cell==cell&&e.id==id);
                    if(edit!=null)
                    {
                        if(edit.points is {Length:>=2})source=RoadPoints(edit);
                        if(edit.width>0)w=edit.width;
                    }
                    // Use the original first-piece width at the seam.
                    if(points.Count==0)width=w;
                    var shift=CityData.Origin(cell)-CityData.Origin(ReferenceCell);
                    points.AddRange(source.Select(v=>v+shift));
                }
            }
            var ordered=points.OrderBy(Station).ToList();
            var unique=new List<Vector3>();
            foreach(var point in ordered)
                if(unique.Count==0 || Station(point)-Station(unique[^1])>.015f)unique.Add(point);
            return new Road{Id=id,Width=width,Kind=2,Points=unique.ToArray()};
        }

        private void BuildLongShakhterov(CityData data, CityOverrides edits, Material[] m, PhysicsMaterial[] physics,bool collision)
        {
            if(!LongRoadEnabled(edits) || Cell!=ReferenceCell && Cell!=new Vector2Int(1,2))return;
            var p=edits.raduga;
            float a=Cell==ReferenceCell?p.extensionEnd:LongSplit;
            float b=Cell==ReferenceCell?LongSplit:p.longEnd;
            if(b<=a)return;
            var north=CorridorAxis(data,edits,RadugaNorth);
            var south=CorridorAxis(data,edits,RadugaSouthNext);
            if(north.Points.Length<2||south.Points.Length<2||Station(north.Points[^1])<b||Station(south.Points[^1])<b)
                throw new InvalidOperationException("Не хватает исходных осей продолжения Шахтёров.");
            var root=RadugaGroup(transform,$"Шахтёров · продолжение {a:0}–{b:0} м");
            root.localPosition=CityData.Origin(ReferenceCell)-CityData.Origin(Cell);
            Color asphalt = CityRoadKit.Tint(CityRoadKit.Style.Asphalt), concrete=new(.55f,.53f,.48f),white=new(.84f,.83f,.75f),dark=new(.29f,.29f,.28f),steel=new(.52f,.55f,.56f);
            float Width(Road r)=>Mathf.Max(r.Width,3*p.threeLaneWidth);
            float Side(Road r)=>r==north?1:-1;
            float Bay(Road r,float s)
            {
                if(!p.stopDetails)return 0;
                float lo=r==north?1194:720, hi=r==north?1240:756;
                return 1.65f*Mathf.Clamp01(Mathf.Min((s-lo)/9,(hi-s)/9));
            }
            float Outer(Road r,float s)=>Width(r)+Bay(r,s);
            float MedianInset(Road r,float s)
            {
                // Midblock median alignment centred on both straight native rail axes.
                // Leave the school boarding sites, access, and their fixed crossing intact.
                float w=Width(r);
                if(!p.tramTracks||Mathf.Abs(r.Width-9f)>.05f||w<10.8f)return 0;
                var edge=At(r,s,-Side(r)*r.Width*.5f,0)+CityData.Origin(ReferenceCell);
                var outwards=Side(r)*Across(r,s);
                float delta=CenteredMedianDelta(edge,outwards,new Vector2(1189.2992785f,2361.3003883f),
                    new Vector2(.473867178f,.880596331f),-50f,50f,18f,5.08f,.006f)*
                    Mathf.SmoothStep(0,1,(1133f-s)/18f);
                delta+=CenteredMedianDelta(edge,outwards,new Vector2(1033.2974339f,2075.3567628f),
                    new Vector2(-.484218929f,-.874946872f),-45f,50f,14f,4.48f,-.0068f);
                float existing=Mathf.Clamp(delta,-1.35f,w-9.75f);
                // The long concrete tram reservation already accommodates two 2.85m
                // rail beds. Give back up to 70cm on each side only in the measured
                // uninterrupted midblocks with at least 1.15m existing bed clearance.
                // Leave the bus/boarding pockets, 859 crossing, school junction/zebra,
                // and the northern fork/seam entirely outside the narrowed windows.
                float Window(float lo,float hi,float fade)=>Mathf.SmoothStep(0,1,(s-lo)/fade)*Mathf.SmoothStep(0,1,(hi-s)/fade);
                // Exact new straight rails consume more of the east shoulder near s772.
                // Keep 25cm more median there; every other accepted midblock retains its profile.
                float trim=Mathf.Max(.45f*Window(756,847,18),.70f*Mathf.Max(Window(873,1118,18),
                    Mathf.Max(Window(1228,1378,18),Window(1406,1446,14))));
                return existing-trim;
            }
            Vector3 P(Road r,float s,float d,float h)
            {
                // Preserve both outer curb lines and blend evenly across all three traffic
                // lanes, including every marking and lane-path coordinate.
                if(d<Width(r))d+=MedianInset(r,s)*Mathf.Clamp01(1-d/Width(r));
                return At(r,s,Side(r)*(d-r.Width*.5f),h);
            }
            bool Own(float s)=>s>=a&&s<b;
            bool Crossing(float s)=>Mathf.Abs(s-SchoolCross)<4;
            Quaternion Heading(Road road,float s)=>Quaternion.LookRotation(Sample(road,s+.4f)-Sample(road,s-.4f));
            void Ribbon(MeshBuffer mesh,Road r,float lo,float hi,Func<float,float> left,Func<float,float> right,float y0,float y1)
            {
                lo=Mathf.Max(a,lo);hi=Mathf.Min(b,hi);if(hi-lo<.001f)return;
                int steps=Mathf.CeilToInt((hi-lo)/1.5f);
                for(int i=0;i<steps;i++)
                {
                    float s=Mathf.Lerp(lo,hi,(float)i/steps),t=Mathf.Lerp(lo,hi,(float)(i+1)/steps);
                    mesh.Quad(P(r,s,left(s),y0),P(r,s,right(s),y1),P(r,t,right(t),y1),P(r,t,left(t),y0),true);
                }
            }
            Transform Item(Transform parent,CityRoadKit.Kind kind,string name,Vector3 position,Quaternion rotation)
            {
                var obj=CityRoadKit.Spawn(kind,m,physics,collision);
                obj.name=name;obj.hideFlags=HideFlags.DontSave;obj.transform.SetParent(parent,false);
                obj.transform.SetLocalPositionAndRotation(position,rotation);return obj.transform;
            }
            var streetFurniture=RadugaGroup(root,"Уличные элементы · отдельные префабы");
            foreach(var road in new[]{north,south})
            {
                bool outbound=road==north;
                var group=RadugaGroup(root,outbound?"К северу · три полосы":"К центру · три полосы");
                float w=Width(road);
#if UNITY_EDITOR
                AvenueEnd(road, a, w, outbound, true, 3, p, MedianInset(road,a));
                AvenueEnd(road, b, w, outbound, false, 3, p, MedianInset(road,b));
#endif
                var surface=new MeshBuffer();Ribbon(surface,road,a,b,s=>0,s=>Outer(road,s),.075f,.075f);
                AddMesh("Асфальт · продолжение три полосы",surface,m[3],collision,physics[2],asphalt,group);
                var dividers=new MeshBuffer();var edge=new MeshBuffer();var zebra=new MeshBuffer();var stop=new MeshBuffer();
                var busLines=new MeshBuffer();
                if(p.markings)
                {
                    void Line(MeshBuffer mesh,float lo,float hi,Func<float,float> d,float width=.14f)=>
                        Ribbon(mesh,road,lo,hi,s=>d(s)-width*.5f,s=>d(s)+width*.5f,.089f,.089f);
                    for(float s=560;s<b;s+=9)
                    {
                        if(s+3<a || p.junctionDetails && (Mathf.Abs(s+1.5f-JunctionStation)<10 || Mathf.Abs(s+1.5f-SchoolCross)<16 || Mathf.Abs(s+1.5f-859)<5))continue;
                        Line(dividers,s,s+3,_=>w/3);Line(dividers,s,s+3,_=>2*w/3);
                    }
                    if(p.junctionDetails)
                    {
                        Line(edge,a,859-4,_=>.16f);
                        Line(edge,859+4,JunctionStation-9,_=>.16f);
                        Line(edge,JunctionStation+9,SchoolCross-4,_=>.16f);
                        Line(edge,SchoolCross+4,b,_=>.16f);
                    }
                    else Line(edge,a,b,_=>.16f);
                    float approach=SchoolCross+(outbound?-1:1)*12;
                    Line(dividers,Mathf.Min(approach,SchoolCross- (outbound?4:-4)),Mathf.Max(approach,SchoolCross-(outbound?4:-4)),_=>w/3);
                    Line(dividers,Mathf.Min(approach,SchoolCross- (outbound?4:-4)),Mathf.Max(approach,SchoolCross-(outbound?4:-4)),_=>2*w/3);
                    if(p.junctionDetails)
                    {
                        for(float d=.24f;d<w-.15f;d+=.82f)
                        {float u=d,v=Mathf.Min(d+.42f,w-.1f);Ribbon(zebra,road,SchoolCross-2,SchoolCross+2,_=>u,_=>v,.092f,.092f);}
                        float line=SchoolCross+(outbound?-4.5f:4.5f);
                        Ribbon(stop,road,line-.19f,line+.19f,_=>.15f,_=>w-.15f,.09f,.09f);
                    }
                    if(p.stopDetails)
                    {
                        float lo=outbound?1200:726,hi=outbound?1234:750;
                        for(float s=lo;s<hi;s+=6)Line(busLines,s,s+3,_=>w+.35f,.13f);
                    }
                }
                AddMesh("Границы трёх полос",dividers,m[4],false,null,white,group);
                AddMesh("Краевая разметка",edge,m[4],false,null,white,group);
                AddMesh("Зебра у школы",zebra,m[4],false,null,white,group);
                AddMesh("Стоп-линия",stop,m[4],false,null,white,group);
                AddMesh("Разметка остановочного кармана",busLines,m[4],false,null,new Color(.85f,.69f,.22f),group);

                // Actual OSM side streets 154201056 (north at s1350.1) and 185967387
                // (south at s858.9); retain all previously authored access openings.
                float[] access=outbound?new[]{640f,859f,1158f,1350f,1393f}:new[]{690f,819f,859f,1158f,1393f};
                bool Access(float s)=>access.Any(v=>Mathf.Abs(v-s)<(v==JunctionStation?9:4));
                if(p.sidewalks)
                {
                    var curb=new MeshBuffer();var grass=new MeshBuffer();var walk=new MeshBuffer();var apron=new MeshBuffer();var gutter=new MeshBuffer();
                    // Split precisely on entrances, crossing and tile boundaries.
                    var edges=new List<float>{a,b};
                    foreach(float s in access.Concat(new[]{SchoolCross}))
                    {float size=s==JunctionStation?9:4;edges.Add(Mathf.Clamp(s-size,a,b));edges.Add(Mathf.Clamp(s+size,a,b));}
                    edges.Sort();
                    for(int i=1;i<edges.Count;i++)
                    {
                        float lo=edges[i-1],hi=edges[i],mid=(lo+hi)*.5f;if(hi-lo<.001f)continue;
                        float Far(float s)=>Outer(road,s)+.18f+p.grassWidth+p.sidewalkWidth;
                        if(Access(mid)||Crossing(mid))
                        {
                            Ribbon(apron,road,lo,hi,s=>Outer(road,s),Far,.075f,.17f);
                            continue;
                        }
                        Ribbon(curb,road,lo,hi,s=>Outer(road,s),s=>Outer(road,s),.23f,.075f);
                        Ribbon(curb,road,lo,hi,s=>Outer(road,s),s=>Outer(road,s)+.18f,.23f,.23f);
                        Ribbon(grass,road,lo,hi,s=>Outer(road,s)+.18f,s=>Outer(road,s)+.18f+p.grassWidth,.19f,.19f);
                        Ribbon(walk,road,lo,hi,s=>Outer(road,s)+.18f+p.grassWidth,Far,.2f,.2f);
                        Ribbon(gutter,road,lo,hi,s=>Outer(road,s)-.28f,s=>Outer(road,s),.081f,.081f);
                    }
                    AddMesh("Бордюры",curb,m[2],collision,physics[2],concrete,group);
                    AddMesh("Водоотвод",gutter,m[3],false,null,dark,group);
                    AddMesh("Газоны",grass,m[0],collision,physics[0],null,group);
                    AddMesh("Тротуары",walk,m[2],collision,physics[2],null,group);
                    AddMesh("Въезды и пониженные проходы",apron,m[2],collision,physics[2],concrete,group);
                }
                if(p.trafficPaths)
                {
                    var paths=RadugaGroup(group,"Траектории движения");
                    for(int lane=0;lane<3;lane++)
                    {
                        var obj=RadugaGroup(paths,$"Полоса {lane+1}");
                        int count=Mathf.CeilToInt((b-a)/4);var pts=new Vector3[count+1];
                        for(int i=0;i<=count;i++)
                        {float t=(float)i/count,s=Mathf.Lerp(a,b,outbound?t:1-t);pts[i]=P(road,s,w*(lane+.5f)/3,.14f);}
                        obj.gameObject.AddComponent<CityLanePath>().SetPoints(pts);
                    }
                }

                for(float s=575;s<b;s+=40)
                {
                    if(!Own(s)||Access(s)||Crossing(s))continue;
                    var rot=Heading(road,s);
                    if(p.streetLights)Item(streetFurniture,CityRoadKit.Kind.Lamp,$"Фонарь · {s:0}",P(road,s,Outer(road,s)+.7f,.19f),rot);
                    if(Own(s+4))Item(streetFurniture,CityRoadKit.Kind.DrainGrate,$"Ливнёвка · {s:0}",P(road,s+4,Outer(road,s+4)-.34f,.078f),rot);
                }
                if(p.roadsideFences&&p.sidewalks)
                {
                    var fences=new MeshBuffer();
                    for(float s=562;s+2<=b;s+=2)
                    {
                        if(!Own(s)||Access(s)||Access(s+2)||Crossing(s)||Crossing(s+2)||
                            (outbound?s>1192&&s<1244:s>715&&s<759))continue;
                        // Sections along the sidewalk, not across entrances or station access.
                        Vector3 F(float z,float y)=>P(road,s+z,Outer(road,s+z)+.45f,.19f+y);
                        Tube(fences,F(0,0),F(0,1.05f),.027f,5);
                        Tube(fences,F(0,.14f),F(2,.14f),.019f,5);
                        Tube(fences,F(0,.93f),F(2,.93f),.019f,5);
                        Vector3[] diamond={F(.26f,.54f),F(1,.92f),F(1.74f,.54f),F(1,.15f)};
                        for(int i=0;i<4;i++)Tube(fences,diamond[i],diamond[(i+1)%4],.014f,5);
                    }
                    AddMesh("Пешеходные ограждения · ромбы",fences,m[4],false,null,steel,group);
                }
                if(p.roadsideGreenery&&p.sidewalks)
                    for(float s=590;s<b;s+=13)
                    {
                        if(!Own(s)||Access(s)||Crossing(s)||Mathf.Abs(s-1205)<23||Mathf.Abs(s-735)<25)continue;
                        bool pine=outbound&&s>=755&&s<=1290;
                        if(!pine && ((int)s%3==0))continue;
                        float d=Outer(road,s)+.18f+p.grassWidth+p.sidewalkWidth+1.35f;
                        var tree=Item(streetFurniture,pine?CityRoadKit.Kind.Pine:CityRoadKit.Kind.StreetTree,
                            $"Дерево · {s:0}",P(road,s,d,.02f),Quaternion.Euler(0,s*19%360,0));
                        float size=.78f+((int)s%7)*.055f;tree.localScale=Vector3.one*size;
                    }
                if(p.stopDetails)
                {
                    float s=outbound?1218:738;
                    if(Own(s))
                    {
                        var rot=Quaternion.LookRotation(-Side(road)*Across(road,s));
                        Item(streetFurniture,CityRoadKit.Kind.Shelter,"Остановочный павильон",P(road,s,Outer(road,s)+2.6f,.2f),rot);
                        Item(streetFurniture,CityRoadKit.Kind.BusSign,"Знак остановки",P(road,s-5,Outer(road,s-5)+.55f,.19f),outbound?Heading(road,s-5)*Quaternion.Euler(0,180,0):Heading(road,s-5));
                        Item(streetFurniture,CityRoadKit.Kind.Bench,"Скамейка",P(road,s+6,Outer(road,s+6)+2.8f,.2f),rot);
                    }
                }
                if(p.markings&&p.junctionDetails)
                {
                    float signStation=outbound?1375:1225;
                    if(Own(signStation))
                    {
                        var l=P(south,signStation,Outer(south,signStation)+.65f,.19f);
                        var r=P(north,signStation,Outer(north,signStation)+.65f,.19f);
                        var span=Item(streetFurniture,CityRoadKit.Kind.SignSpan,"Растяжка указателей полос",(l+r)*.5f,
                            Quaternion.LookRotation(Vector3.Cross((r-l).normalized,Vector3.up)));
                        span.localScale=new(Vector3.Distance(l,r)/20,1,1);
                        var rot=outbound?Heading(road,signStation)*Quaternion.Euler(0,180,0):Heading(road,signStation);
                        for(int lane=0;lane<3;lane++)
                            Item(streetFurniture,lane==0?CityRoadKit.Kind.LaneLeft:lane==1?CityRoadKit.Kind.LaneStraight:CityRoadKit.Kind.LaneRight,
                                $"Указатель полосы {lane+1}",P(road,signStation,w*(lane+.5f)/3,5.95f),rot);
                    }
                }
                if(p.junctionDetails&&p.markings&&Own(SchoolCross))
                {
                    float signal=SchoolCross+(outbound?-3:3);
                    var rot=outbound?Heading(road,signal)*Quaternion.Euler(0,180,0):Heading(road,signal);
                    Item(streetFurniture,CityRoadKit.Kind.CrossingSign,"Знак перехода",P(road,SchoolCross,Outer(road,SchoolCross)+.6f,.19f),rot);
                    Item(streetFurniture,CityRoadKit.Kind.TrafficLight,"Светофор",P(road,signal,Outer(road,signal)+.6f,.19f),rot);
                    Item(streetFurniture,CityRoadKit.Kind.TrafficLightHead,"Подвесной светофор",P(road,signal,w*.5f,5.75f),rot);
                    var l=P(south,signal,Outer(south,signal)+.65f,.19f);var r=P(north,signal,Outer(north,signal)+.65f,.19f);
                    var span=Item(streetFurniture,CityRoadKit.Kind.SignSpan,"Растяжка светофора",(l+r)*.5f,Quaternion.LookRotation(Vector3.Cross((r-l).normalized,Vector3.up)));
                    span.localScale=new(Vector3.Distance(l,r)/20,1,1);
                }
            }
            var median=RadugaGroup(root,"Трамвайное полотно и контактная сеть");
            Vector3 T(float s,float u,float y)=>Vector3.Lerp(P(south,s,0,y),P(north,s,0,y),u);
#if UNITY_EDITOR
            TramEnd(T(a,0,0), T(a,1,0), true, Width(north)-(MedianInset(north,a)+MedianInset(south,a))*.5f, 6, p);
            TramEnd(T(b,0,0), T(b,1,0), false, Width(north)-(MedianInset(north,b)+MedianInset(south,b))*.5f, 6, p);
#endif
            var bed=new MeshBuffer();var rails=new MeshBuffer();var grooves=new MeshBuffer();var wires=new MeshBuffer();var junction=new MeshBuffer();
            for(float s=a;s<b;s+=1.5f)
            {
                float t=Mathf.Min(b,s+1.5f);
                bed.Quad(T(s,0,.068f),T(s,1,.068f),T(t,1,.068f),T(t,0,.068f),true);
                if(p.junctionDetails && (Mathf.Abs((s+t)*.5f-JunctionStation)<7||Mathf.Abs((s+t)*.5f-859)<3))
                    junction.Quad(T(s,0,.079f),T(s,1,.079f),T(t,1,.079f),T(t,0,.079f),true);
                if(!p.tramTracks)continue;
                float sw=Vector3.Distance(T(s,0,0),T(s,1,0)),tw=Vector3.Distance(T(t,0,0),T(t,1,0));
                if(Mathf.Min(sw,tw)<4.2f)continue;
                if (!TramNetwork.Covers(root.TransformPoint(T((s+t)*.5f,.5f,0)),root.TransformDirection(T(t,.5f,0)-T(s,.5f,0)),4.5f))
                foreach(float d in new[]{-2f,-.48f,.48f,2f})
                {
                    Box(grooves,T(s,.5f+d/sw,.076f),T(t,.5f+d/tw,.076f),.18f,.008f);
                    Box(rails,T(s,.5f+d/sw,.085f),T(t,.5f+d/tw,.085f),.065f,.018f);
                }
                if(p.contactWires)foreach(float d in new[]{-1.24f,1.24f})
                {
                    var wa=T(s,Mathf.Lerp(d<0?.27f:.73f,.5f+d/sw,Mathf.Clamp01((s-p.extensionEnd)/20)),5.8f);
                    var wb=T(t,Mathf.Lerp(d<0?.27f:.73f,.5f+d/tw,Mathf.Clamp01((t-p.extensionEnd)/20)),5.8f);
                    if(!Route10NativeConductorReplaces(7,root,wa,wb))Tube(wires,wa,wb,.017f,5);
                }
            }
            if(p.markings&&p.junctionDetails&&Own(SchoolCross))
            {
                var crossing=new MeshBuffer();
                float width=Vector3.Distance(T(SchoolCross,0,0),T(SchoolCross,1,0));
                for(float d=.25f;d<width-.18f;d+=.82f)
                {
                    float u=d/width,v=Mathf.Min(d+.42f,width-.1f)/width;
                    crossing.Quad(T(SchoolCross-2,u,.091f),T(SchoolCross-2,v,.091f),
                        T(SchoolCross+2,v,.091f),T(SchoolCross+2,u,.091f),true);
                }
                AddMesh("Зебра через трамвайное полотно",crossing,m[4],false,null,white,median);
            }
            AddMesh("Трамвайное основание",bed,m[2],collision,physics[2],concrete,median);
            AddMesh("Асфальт на пересечениях",junction,m[3],collision,physics[2],asphalt,median);
            AddMesh("Рельсовые канавки",grooves,m[3],false,null,dark,median);
            AddMesh("Рельсы",rails,m[4],false,null,steel,median);
            AddMesh("Контактные провода",wires,m[4],false,null,dark,median);
            if(p.tramTracks&&p.contactWires)
            {
                var spans=new MeshBuffer();
                for(float s=575;s<b;s+=40)if(Own(s))
                    Tube(spans,P(south,s,Outer(south,s)+.7f,6.2f),P(north,s,Outer(north,s)+.7f,6.2f),.014f,5);
                AddMesh("Поперечные растяжки контактной сети",spans,m[4],false,null,dark,median);
            }
            if(p.stopDetails)
            {
                foreach(var info in new[]{(road:north,lo:1137f,hi:1166f),(road:south,lo:1180f,hi:1210f)})
                {
                    var platform=new MeshBuffer();
                    Ribbon(platform,info.road,info.lo,info.hi,s=>-.95f,s=>-.1f,.24f,.24f);
                    Ribbon(platform,info.road,info.lo,info.hi,s=>-.1f,s=>-.1f,.24f,.075f);
                    AddMesh("Трамвайная платформа",platform,m[2],collision,physics[2],concrete,median);
                    for(float s=info.lo;s+2<=info.hi;s+=2)if(Own(s))
                        Item(median,CityRoadKit.Kind.Guardrail,"Ограждение платформы",P(info.road,s,-.15f,.24f),Heading(info.road,s));
                    if(Own(info.lo+2))Item(median,CityRoadKit.Kind.TramSign,"Трамвайная остановка",P(info.road,info.lo+2,-.55f,.24f),Heading(info.road,info.lo+2));
                }
            }
        }
    }
}
