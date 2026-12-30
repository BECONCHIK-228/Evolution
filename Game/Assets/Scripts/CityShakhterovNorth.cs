using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        private const string RadugaSouthNext = "101240769536";
        private const string JunctionMiddle = "188397187072";
        private const float Intersection = 367f;
        private const float CrossSouth = 344f;
        private const float CrossNorth = 392f;
        private const float WidenLength = 30f;

        private void BuildShakhterovExtension(Road north, Road south, CityOverrides.RadugaProfile p,
            Material[] m, PhysicsMaterial[] physics, bool collision, float start)
        {
            var next = Roads.Find(r => r.Id == RadugaSouthNext);
            if (next == null || next.Points.Length < 2) return;
            var joined = new Road { Id = south.Id, Width = south.Width, Kind = south.Kind,
                Points = south.Points.Concat(next.Points).OrderBy(Station).ToArray() };
            // Same longitudinal reference as the original detail layer. Preserve the inner road edges.
            float end = Mathf.Min(p.extensionEnd, 640);
            if (end <= start + WidenLength) return;
            var root = RadugaGroup(transform, $"Шахтёров · к школе — {start:0}–{end:0} м");
            Color asphalt = CityRoadKit.Tint(CityRoadKit.Style.Asphalt), concrete = new(.55f, .53f, .48f);
            Color steel = new(.52f, .55f, .56f), rail = new(.29f, .29f, .28f), white = new(.84f, .83f, .75f);
            float Width(Road r, float s)
            {
                float t = Mathf.SmoothStep(0, 1, Mathf.Clamp01((s-start)/WidenLength));
                return Mathf.Lerp(r.Width, Mathf.Max(r.Width, p.threeLaneWidth*3), t);
            }
            float Sign(Road r) => r == north ? 1 : -1;
            float BusBay(Road r, float s)
            {
                if (!p.stopDetails || r != north || s < 396 || s > 452) return 0;
                return 1.6f * Mathf.Min(Mathf.Clamp01((s-396)/10), Mathf.Clamp01((452-s)/10));
            }
            float Outer(Road r, float s) => Width(r,s) + BusBay(r,s);
            // Keep both boarding platforms beside the smoothed native pair, rather
            // than adding an S-bend to make the rails dodge a boarding island.
            // Reclaim the inner shoulder only; all outside curbs and three car lanes
            // remain exactly where they were. Ease into the original crossing sockets.
            var route10=Resources.Load<TramNetwork>(TramNetwork.Resource);
            bool route10BoardingBay=route10&&route10.HasRoute(10)&&p.stopDetails;
            const float boardingInset=.90f;
            float Taper(float s,float a,float b,float fade)=>Mathf.SmoothStep(0,1,Mathf.Clamp01((s-a)/fade))
                *Mathf.SmoothStep(0,1,Mathf.Clamp01((b-s)/fade));
            float SourceInner(Road r,float s)
            {
                // The east-side platform spans s308–338. The rails now have the
                // same spacing past it as through the junction; keep a full safe edge.
                float original;
                if(r==north)original=route10BoardingBay ? .65f*Taper(s,290f,356f,18f):0f;
                else
                {
                    float west=Mathf.Max(SchoolWestShoulder(p,s,r.Width),route10BoardingBay
                        ? boardingInset*Mathf.SmoothStep(0,1,Mathf.Clamp01((s-386f)/12f))
                            *Mathf.SmoothStep(0,1,Mathf.Clamp01((444f-s)/16f)) : 0f);
                    original=west+(route10BoardingBay ? .20f*Taper(s,312f,372f,18f):0f);
                }
                return UpperAvenueInset(r,s,Sign(r),Width(r,s),original,p.tramTracks);
            }
            // №60: the west boarding island ends at s428. Its old 16 m pinch and
            // the following 30 m blend to the upper avenue acted on unrelated axes:
            // a visible two-sided dogleg against one continuous pair of rails.
            // Match both existing sockets and tangents with one broad transition.
            // Nothing at/before the island or at/after the upper straight is moved.
            const float edgeStart=428f, edgeEnd=504f, edgeLength=edgeEnd-edgeStart;
            Vector3 sectionNormal=new(RadugaForward.z,0,-RadugaForward.x);
            bool EaseEdge(Road r)=>route10BoardingBay && Mathf.Abs(r.Width-9f)<.05f
                && Width(r,edgeStart)>=10.8f
                && Mathf.Abs(Station(Sample(r,edgeStart))-edgeStart)<.1f
                && Mathf.Abs(Station(Sample(r,edgeEnd))-edgeEnd)<.1f;
            Vector4 EdgeCoefficients(Road r)
            {
                if(!EaseEdge(r))return default;
                float X(float s)=>Vector3.Dot(At(r,s,Sign(r)*(SourceInner(r,s)-r.Width*.5f),0)-RadugaOrigin,sectionNormal);
                // One-sided tangents: use the protected platform and the finished
                // straight itself, not the kinks which are being replaced.
                float a=X(edgeStart), b=X(edgeEnd);
                float da=(a-X(edgeStart-1f))*edgeLength, db=(X(edgeEnd+1f)-b)*edgeLength;
                float delta=b-a;
                return new Vector4(a,da,3f*delta-2f*da-db,da+db-2f*delta);
            }
            Vector4 eastFit=EdgeCoefficients(north),westFit=EdgeCoefficients(joined);
            float Inner(Road r,float s)
            {
                if(s<=edgeStart||s>=edgeEnd)return SourceInner(r,s);
                var fit=r==north?eastFit:westFit;
                if(fit==default)return SourceInner(r,s);
                float t=(s-edgeStart)/edgeLength;
                float x=fit.x+t*(fit.y+t*(fit.z+t*fit.w));
                float outward=Sign(r)*Vector3.Dot(Across(r,s),sectionNormal);
                if(Mathf.Abs(outward)<.94f)return SourceInner(r,s);
                float axis=Vector3.Dot(Sample(r,s)-RadugaOrigin,sectionNormal);
                // Convert to the road's own normal, so edge paint, mesh, collider,
                // tram bed and lane paths all use precisely the same cross-section.
                return Mathf.Clamp((x-axis)/outward+r.Width*.5f,-2f,Width(r,s)-9.75f);
            }
            Vector3 P(Road r, float s, float d, float h)
            {
                d=UpperAvenueLaneCoordinate(r,s,Sign(r),Width(r,s),Inner(r,s),d,p.tramTracks);
                return At(r,s,Sign(r)*(d-r.Width*.5f),h);
            }
            // d is metres outwards from the inner road edge. Vary width and retain continuous UVs.
            void Ribbon(MeshBuffer mesh, Road r, float a, float b, Func<float,float> left, Func<float,float> right,
                Func<float,float> y0, Func<float,float> y1, bool faceRoad = false)
            {
                a = Mathf.Max(start,a); b = Mathf.Min(end,b);
                if (b-a < .001f) return;
                int steps = Mathf.CeilToInt((b-a)/1.5f);
                for (int i=0;i<steps;i++)
                {
                    float s=Mathf.Lerp(a,b,(float)i/steps), t=Mathf.Lerp(a,b,(float)(i+1)/steps);
                    var v0=P(r,s,left(s),y0(s)); var v1=P(r,s,right(s),y1(s));
                    var v2=P(r,t,right(t),y1(t)); var v3=P(r,t,left(t),y0(t));
                    if(faceRoad && Sign(r)<0) mesh.Quad(v0,v3,v2,v1,true);
                    else mesh.Quad(v0,v1,v2,v3,true);
                }
            }
            float Flat(float s) => .075f;
            float Mark(float s) => .089f;
            float Verge(float s) => .19f;
            bool IsIntersection(float s) => s > Intersection-11 && s < Intersection+11;
            bool CrossGap(float s) => Mathf.Abs(s-CrossSouth)<3.5f || Mathf.Abs(s-CrossNorth)<3.5f;
            // Expand toward the outside of each carriageway; two old lanes become three smoothly.
            foreach (var road in new[] { north, joined })
            {
                bool outbound = road == north;
                var group = RadugaGroup(root,outbound ? "01 · К школе · 2 → 3 полосы" : "02 · К центру · 3 → 2 полосы");
                var surface = new MeshBuffer();
#if UNITY_EDITOR
                AvenueEnd(road, start, Width(road,start), outbound, true, 2, p, Inner(road,start));
                AvenueEnd(road, end, Width(road,end), outbound, false, 3, p, Inner(road,end));
#endif
                Ribbon(surface,road,start,end,s=>Inner(road,s),s=>Outer(road,s),Flat,Flat);
                AddMesh("Асфальт · расширение до трёх полос",surface,m[3],collision,physics[2],asphalt,group);

                float FirstDivider(float s)
                {
                    float blend=Mathf.SmoothStep(0,1,Mathf.Clamp01((s-start)/WidenLength));
                    return Mathf.Lerp((road.Width+Inner(road,s))*.5f,Width(road,s)/3 + Inner(road,s)*2/3,blend);
                }
                float SecondDivider(float s) => Width(road,s)*2/3+Inner(road,s)/3;
                var first = new MeshBuffer(); var second = new MeshBuffer(); var edge = new MeshBuffer();
                var zebra = new MeshBuffer(); var stop = new MeshBuffer(); var arrows = new MeshBuffer();
                if (p.markings)
                {
                    void Line(MeshBuffer mesh,float a,float b,Func<float,float> d,float width=.14f)
                    {
                        Ribbon(mesh,road,a,b,s=>d(s)-width*.5f,s=>d(s)+width*.5f,Mark,Mark);
                    }
                    // Dashed line ends before crossing; short solid approach lines.
                    for(float s=start+2;s<end-1;s+=9)
                    {
                        float t=Mathf.Min(end,s+3);
                        if(IsIntersection((s+t)*.5f) || CrossGap((s+t)*.5f)) continue;
                        if(s<CrossSouth-14 || s>CrossSouth+5 && s<CrossNorth-5 || s>CrossNorth+14)
                        {
                            Line(first,s,t,FirstDivider);
                            if(s>=start+WidenLength*.65f) Line(second,s,t,SecondDivider);
                        }
                    }
                    float approach = outbound ? CrossSouth : CrossNorth;
                    float lineA = outbound ? approach-15 : approach+3.5f;
                    float lineB = outbound ? approach-3.5f : approach+15;
                    Line(first,lineA,lineB,FirstDivider); Line(second,lineA,lineB,SecondDivider);
                    Line(edge,start,CrossSouth-3.5f,s=>Inner(road,s)+.16f);
                    Line(edge,CrossNorth+3.5f,end,s=>Inner(road,s)+.16f);
                    foreach(float cross in new[] {CrossSouth,CrossNorth})
                    {
                        if(cross<start+4 || cross>end-4) continue;
                        for(float d=.25f;d<Width(road,cross)-Inner(road,cross)-.2f;d+=.82f)
                        {
                            float u=d,v=Mathf.Min(d+.42f,Width(road,cross)-Inner(road,cross)-.1f);
                            Ribbon(zebra,road,cross-2,cross+2,s=>Inner(road,s)+u,s=>Mathf.Min(Width(road,s)-.1f,Inner(road,s)+v),Mark,Mark);
                        }
                        float line = cross + (outbound?-4.5f:4.5f);
                        // Only the approach to the junction has a stop line.
                        if (cross==approach)
                            Ribbon(stop,road,line-.19f,line+.19f,s=>Inner(road,s)+.16f,s=>Width(road,s)-.16f,Mark,Mark);
                    }
                    void Arrow(float station,int lane,bool left,bool right)
                    {
                        float center=Inner(road,station)+(Width(road,station)-Inner(road,station))*(lane+.5f)/3;
                        float forward=outbound?1:-1;
                        Vector3 Point(float z,float x)=>P(road,station+z*forward,center+x, .092f);
                        void Shaft(float angle)
                        {
                            float rad=angle*Mathf.Deg2Rad;
                            Vector2 f=new(Mathf.Sin(rad),Mathf.Cos(rad)), q=new(f.y,-f.x);
                            Vector3 A(Vector2 v)=>Point(v.y,v.x);
                            Vector2 from=new(0,-1.7f), to=f*1.65f;
                            arrows.Quad(A(from-q*.10f),A(from+q*.10f),A(to+q*.10f),A(to-q*.10f),true);
                            arrows.Triangle(A(to+f*.42f),A(to-q*.45f-f*.42f),A(to+q*.45f-f*.42f),true);
                        }
                        Shaft(0); if(left)Shaft(-42); if(right)Shaft(42);
                    }
                    float arrowStation=outbound?CrossSouth-24:CrossNorth+24;
                    for(int i=0;i<3;i++) Arrow(arrowStation,i,i==0,i==2);
                }
                AddMesh("Разметка · граница полос 1/2",first,m[4],false,null,white,group);
                AddMesh("Разметка · граница полос 2/3",second,m[4],false,null,white,group);
                AddMesh("Краевая линия",edge,m[4],false,null,white,group);
                AddMesh("Зебры",zebra,m[4],false,null,white,group);
                AddMesh("Стоп-линии",stop,m[4],false,null,white,group);
                AddMesh("Стрелки по полосам",arrows,m[4],false,null,white,group);

                if (p.sidewalks)
                {
                    var curbs=new MeshBuffer(); var grass=new MeshBuffer(); var walks=new MeshBuffer();var ramps=new MeshBuffer(); var access=new MeshBuffer();
                    // South-east kerb returns earlier on the split side street.
                    float junctionStart = Intersection - (outbound ? 18.3f : 12f);
                    float[] gaps={Intersection,CrossNorth,482f};
                    var cuts=new List<float>{start,end};
                    foreach(float g in gaps.Concat(new[]{CrossSouth,CrossNorth}))
                    {
                        float span=Mathf.Abs(g-Intersection)<1?12:4;
                        cuts.Add(Mathf.Clamp(g==Intersection?junctionStart:g-span,start,end));cuts.Add(Mathf.Clamp(g+span,start,end));
                    }
                    cuts.Sort();
                    for(int i=1;i<cuts.Count;i++)
                    {
                        float a=cuts[i-1],b=cuts[i],mid=(a+b)*.5f;
                        if(b-a<.001f || (mid>junctionStart && mid<Intersection+12) ||
                            gaps.Any(g=>Mathf.Abs(mid-g)<3.99f) || CrossGap(mid))continue;
                        Ribbon(curbs,road,a,b,s=>Outer(road,s),s=>Outer(road,s),s=>.23f,Flat,true);
                        Ribbon(curbs,road,a,b,s=>Outer(road,s),s=>Outer(road,s)+.18f,s=>.23f,s=>.23f);
                        Ribbon(grass,road,a,b,s=>Outer(road,s)+.18f,s=>Outer(road,s)+.18f+p.grassWidth,Verge,Verge);
                        Ribbon(walks,road,a,b,s=>Outer(road,s)+.18f+p.grassWidth,s=>Outer(road,s)+.18f+p.grassWidth+p.sidewalkWidth,s=>.2f,s=>.2f);
                    }
                    foreach(float cross in new[]{CrossSouth,CrossNorth})
                    {
                        Ribbon(ramps,road,cross-2.1f,cross+2.1f,s=>Outer(road,s),s=>Outer(road,s)+p.grassWidth+p.sidewalkWidth+.18f,Flat,s=>.2f);
                        Ribbon(walks,road,cross-4,cross+4,s=>Outer(road,s)+p.grassWidth+.18f,s=>Outer(road,s)+p.grassWidth+p.sidewalkWidth+.18f,s=>.202f,s=>.202f);
                    }
                    foreach(float g in gaps.Where(g=>g!=Intersection && !CrossGap(g)))
                        Ribbon(access,road,g-3.5f,g+3.5f,s=>Outer(road,s),s=>Outer(road,s)+p.grassWidth+p.sidewalkWidth+.18f,Flat,s=>.095f);
                    AddMesh("Бордюры",curbs,m[2],collision,physics[2],concrete,group);
                    AddMesh("Газоны",grass,m[0],collision,physics[0],null,group);
                    AddMesh("Тротуары",walks,m[2],collision,physics[2],null,group);
                    AddMesh("Подходы к переходам",ramps,m[2],collision,physics[2],concrete,group);
                    AddMesh("Въезды",access,m[3],collision,physics[2],asphalt,group);
                }
                if(p.trafficPaths)
                {
                    var paths=RadugaGroup(group,"Траектории движения");
                    for(int i=0;i<3;i++)
                    {
                        int lane=i; // Left (tram side), middle, right; ordered in the direction of traffic.
                        float begin=i==2?start+WidenLength:start;
                        var obj=RadugaGroup(paths,$"Полоса {i+1} · {(i==2?"добавляется":"сквозная")}");
                        int count=Mathf.CeilToInt((end-begin)/4);
                        var points=new Vector3[count+1];
                        for(int j=0;j<=count;j++)
                        {
                            float f=(float)j/count,s=Mathf.Lerp(begin,end,outbound?f:1-f);
                            float blend = Mathf.SmoothStep(0,1,Mathf.Clamp01((s-start)/WidenLength));
                            float oldOffset = Mathf.Min(p.laneWidth,road.Width*.5f)*.5f;
                            float center=lane==0?Mathf.Lerp(road.Width*.5f-oldOffset, Width(road,s)/6,blend):
                                lane==1?Mathf.Lerp(road.Width*.5f+oldOffset, Width(road,s)*.5f,blend):Width(road,s)*5/6;
                            center+=Inner(road,s)*(1-(lane+.5f)/3);
                            points[j]=P(road,s,center,.14f);
                        }
                        obj.gameObject.AddComponent<CityLanePath>().SetPoints(points);
                    }
                }
            }

            var median=RadugaGroup(root,"03 · Трамвай · перекрёсток и платформы");
            Vector3 T(float s,float u,float y)=>Vector3.Lerp(P(joined,s,Inner(joined,s),y),P(north,s,Inner(north,s),y),u);
#if UNITY_EDITOR
            TramEnd(T(start,0,0), T(start,1,0), true, Width(north,start), 4, p);
            TramEnd(T(end,0,0), T(end,1,0), false, (Width(north,end)+Width(joined,end)-Inner(north,end)-Inner(joined,end))*.5f, 6, p);
#endif
            var bed=new MeshBuffer();var rails=new MeshBuffer();var grooves=new MeshBuffer(); var junction=new MeshBuffer();
            for(float s=start;s<end;s+=1.5f)
            {
                float t=Mathf.Min(end,s+1.5f);
                bed.Quad(T(s,0,.068f),T(s,1,.068f),T(t,1,.068f),T(t,0,.068f),true);
                if(!p.tramTracks)continue;
                float width=Vector3.Distance(T(s,0,0),T(s,1,0));
                float endWidth=Vector3.Distance(T(t,0,0),T(t,1,0));
                if(Mathf.Min(width,endWidth)<4.2f)continue;
                if (!TramNetwork.Covers(root.TransformPoint(T((s+t)*.5f,.5f,0)),root.TransformDirection(T(t,.5f,0)-T(s,.5f,0)),4.5f))
                foreach(float d in new[]{-2f,-.48f,.48f,2f})
                {
                    float u=.5f+d/width;
                    Box(grooves,T(s,u,.076f),T(t,.5f+d/endWidth,.076f),.18f,.008f);
                    Box(rails,T(s,u,.085f),T(t,.5f+d/endWidth,.085f),.065f,.018f);
                }
            }
            AddMesh("Трамвайное основание",bed,m[2],collision,physics[2],concrete,median);
            AddMesh("Канавки",grooves,m[3],false,null,rail,median);
            AddMesh("Рельсы",rails,m[4],false,null,steel,median);
            if(p.junctionDetails)
            {
                // Junction aperture joins the four road legs: broad paved median, continuous tram rails.
                float a=Intersection-10,b=Intersection+10;
                // Join the same curved inner pavement boundaries at finer stations:
                // one giant chord left a narrow triangular median lip inside the asphalt.
                for(float s=a;s<b;s+=1f)
                {
                    float t=Mathf.Min(b,s+1f);
                    Vector3 Edge(float station,float u)=>Vector3.LerpUnclamped(T(station,0,.079f),T(station,1,.079f),u);
                    junction.Quad(Edge(s,-.004f),Edge(s,1.004f),Edge(t,1.004f),Edge(t,-.004f),true);
                }
                AddMesh("Асфальт между потоками перекрёстка",junction,m[3],collision,physics[2],asphalt,median);
            }

            // Shared modules are also available as saved prefabs in pAnos/Кемерово/Дорожные элементы.
            var furniture=RadugaGroup(root,"04 · Отдельные элементы");
            Transform Item(CityRoadKit.Kind kind, string name, Vector3 pos, Quaternion rot)
            {
                var obj=CityRoadKit.Spawn(kind,m,physics,collision);
                obj.name=name;obj.hideFlags=HideFlags.DontSave;obj.transform.SetParent(furniture,false);
                obj.transform.SetLocalPositionAndRotation(pos,rot);
                return obj.transform;
            }
            Quaternion facingNorth=Quaternion.LookRotation(RadugaForward);
            Quaternion facingSouth=Quaternion.LookRotation(-RadugaForward);
            if(p.streetLights)
                foreach(var road in new[]{north,joined})
                    for(float s=start+25;s<end-4;s+=Mathf.Max(25,p.lampSpacing))
                        if(!IsIntersection(s)&&!CrossGap(s))
                            Item(CityRoadKit.Kind.Lamp,$"Фонарь · {s:0} м · {(road==north?"С":"Ю")}",P(road,s,Outer(road,s)+.7f,.19f),facingNorth);
            void SpanAt(float s)
            {
                var a=P(joined,s,Outer(joined,s)+.65f,.19f);
                var b=P(north,s,Outer(north,s)+.65f,.19f);
                var axis=(b-a).normalized;
                var span=Item(CityRoadKit.Kind.SignSpan,"Растяжка над полосами",(a+b)*.5f,
                    Quaternion.LookRotation(Vector3.Cross(axis,Vector3.up)));
                span.localScale=new(Vector3.Distance(a,b)/20,1,1);
            }
            if(p.markings && p.junctionDetails)
            {
                foreach(var road in new[]{north,joined})
                {
                    bool outwards=road==north;
                    float cross=outwards?CrossSouth:CrossNorth, s=cross+(outwards?-3:3);
                    Item(CityRoadKit.Kind.TrafficLight,"Светофор · перекрёсток",P(road,s,Outer(road,s)+.6f,.19f),outwards?facingSouth:facingNorth);
                    Item(CityRoadKit.Kind.CrossingSign,"Знак пешеходного перехода",P(road,cross,Outer(road,cross)+.65f,.19f),outwards?facingSouth:facingNorth);
                    SpanAt(s);
                    Item(CityRoadKit.Kind.TrafficLightHead,"Подвесной светофор",P(road,s,(Width(road,s)+Inner(road,s))*.5f,5.75f),outwards?facingSouth:facingNorth);
                    float signStation=outwards?CrossSouth-73:CrossNorth+55;
                    SpanAt(signStation);
                    for(int i=0;i<3;i++)
                    {
                        float lane=Inner(road,signStation)+(Width(road,signStation)-Inner(road,signStation))*(i+.5f)/3;
                        Item(i==0?CityRoadKit.Kind.LaneLeft:i==1?CityRoadKit.Kind.LaneStraight:CityRoadKit.Kind.LaneRight,
                            $"Указатель полосы {i+1}",P(road,signStation,lane,5.95f),outwards?facingSouth:facingNorth);
                    }
                }
            }
            if(p.stopDetails)
            {
                // Photos show a narrow raised tram island on each approach and the bus stop beyond the crossing.
                foreach(var info in new[]{(road:north,a:308f,b:338f),(road:joined,a:398f,b:428f)})
                {
                    var platform=new MeshBuffer();
                    Ribbon(platform,info.road,info.a,info.b,s=>Inner(info.road,s)-.95f,s=>Inner(info.road,s)-.10f,s=>.24f,s=>.24f);
                    Ribbon(platform,info.road,info.a,info.b,s=>Inner(info.road,s)-.10f,s=>Inner(info.road,s)-.10f,s=>.24f,s=>.075f);
                    if(route10BoardingBay)
                        Ribbon(platform,info.road,info.a,info.b,s=>Inner(info.road,s)-.95f,s=>Inner(info.road,s)-.95f,s=>.075f,s=>.24f);
                    AddMesh("Трамвайная посадочная платформа",platform,m[2],collision,physics[2],concrete,median);
                    for(float s=info.a+1;s<info.b-1;s+=2)
                        {
                            float d=Inner(info.road,s)-.15f;
                            Vector3 tangent=P(info.road,s+.7f,Inner(info.road,s+.7f)-.15f,.24f)-P(info.road,s-.7f,Inner(info.road,s-.7f)-.15f,.24f);
                            Item(CityRoadKit.Kind.Guardrail,$"Ограждение платформы · {s:0} м",P(info.road,s,d,.24f),route10BoardingBay?Quaternion.LookRotation(tangent):facingNorth);
                        }
                    Item(CityRoadKit.Kind.TramSign,"Знак трамвайной остановки",P(info.road,info.a+2,Inner(info.road,info.a+2)-.55f,.24f),info.road==north?facingSouth:facingNorth);
                }
                Item(CityRoadKit.Kind.Shelter,"Автобусная остановка · павильон",P(north,425,Outer(north,425)+2.5f,.2f),Quaternion.LookRotation(-Across(north,425)));
                Item(CityRoadKit.Kind.BusSign,"Знак автобусной остановки",P(north,415,Outer(north,415)+.55f,.19f),facingSouth);
                foreach(float s in new[]{286f,290f,421f,430f})
                    Item(CityRoadKit.Kind.Manhole,$"Люк · {s:0} м",P(north,s,Width(north,s)*.81f,.077f),Quaternion.identity);
            }
            if(p.contactWires && p.tramTracks)
            {
                var w=new MeshBuffer();var span=new MeshBuffer();
                for(float s=start;s<end;s+=4)
                    foreach(float u in new[]{.27f,.73f})
                    {
                        var wa=T(s,u,5.8f);var wb=T(Mathf.Min(end,s+4),u,5.8f);
                        if(!Route10NativeConductorReplaces(6,root,wa,wb))Tube(w,wa,wb,.017f,5);
                    }
                for(float s=start+25;s<end;s+=Mathf.Max(25,p.lampSpacing))
                    if(!IsIntersection(s))Tube(span,P(joined,s,Outer(joined,s)+.7f,6.2f),P(north,s,Outer(north,s)+.7f,6.2f),.014f,5);
                AddMesh("Контактные провода",w,m[4],false,null,rail,median);
                AddMesh("Поперечные растяжки",span,m[4],false,null,rail,median);
            }
        }
    }
}
