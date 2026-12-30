using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Panos.City
{
    // Google Street View, July 2018: junction at 55.41141,86.12801,
    // Rakitiyanskogo 29, 20, 15, 18, and Nartova junction at 55.41845,86.12434.
    // Station coordinate remains the original Raduga projection, not arc length.
    public sealed partial class CityChunk
    {
        private const string RakitNorth = "34903646208", RakitSouth = "365260446720";
        private const string ForkEast = "191095838720", ForkLink = "191135047680";
        private const float RakitSplit = 1780, RakitEnd = 2088, ForkEnd = 1568;
        private const float RakitCrossSouth = 1504, RakitCrossNorth = 1555, Lineynaya = 1761;
        private static bool RakitEnabled(CityOverrides e) => LongRoadEnabled(e) && e.raduga.rakitEnabled;

        private bool TryRakitRoad(Road road, CityOverrides edits, MeshBuffer sidewalks, MeshBuffer streets, MeshBuffer lines)
        {
            if (!RakitEnabled(edits) || Cell != new Vector2Int(1,2) && Cell != new Vector2Int(1,3)) return false;
            float limit;
            if (road.Id == RadugaNorth || road.Id == RadugaSouthNext)
            {
                // Both original carriageways end at the fork; the new detailed layer takes over at longEnd.
                limit = edits.raduga.extensionEnd;
            }
            else if (road.Id == RakitNorth || road.Id == RakitSouth) limit = RakitEnd;
            else if (road.Id == ForkEast && edits.raduga.junctionDetails) limit = ForkEnd;
            else if (road.Id == ForkLink && edits.raduga.junctionDetails) return true;
            else return false;
            var shift = CityData.Origin(Cell) - CityData.Origin(ReferenceCell);
            var reference = road.Points.Select(v => v + shift).ToArray();
            var piece = road.Id == RadugaNorth || road.Id == RadugaSouthNext
                ? Slice(reference, -10000, limit) : Slice(reference, limit, 10000);
            if (piece.Length >= 2)
                RenderRoad(new Road { Id = road.Id, Kind = road.Kind, Width = road.Width,
                    Points = piece.Select(v => v-shift).ToArray() }, sidewalks, streets, lines);
            return true;
        }

        private Road RakitAxis(CityData data, CityOverrides edits, string former, string next)
        {
            var a = CorridorAxis(data, edits, former);
            var b = CorridorAxis(data, edits, next);
            var pts = a.Points.Concat(b.Points).OrderBy(Station).ToArray();
            var list = new List<Vector3>();
            foreach (var pt in pts)
                if (list.Count == 0 || Station(pt)-Station(list[^1]) > .015f) list.Add(pt);
            return new Road { Id = next, Width = a.Width, Kind = 2, Points = list.ToArray() };
        }

        // A 4m zebra used to inherit a hard OSM tangent change inside a single
        // stripe. Fair only this fork's existing axes in station-space. The
        // symmetric kernel exactly preserves straight lines, and the original
        // source points, endpoints, two junction connections and rails stay
        // editable. The input curve is evaluated once per half metre here,
        // never smoothed independently for individual markings or sidewalks.
        static void FairRakitFork(Road r)
        {
            const int lo=1473,hi=1575,pad=10,n=(hi-lo)*2+1;
            var raw=new Vector3[n+4*pad];
            for(int j=0;j<raw.Length;j++)raw[j]=Sample(r,lo-pad+j*.5f);
            var revised=new List<Vector3>(r.Points.Length+n);
            foreach(var p in r.Points)if(Station(p)<lo)revised.Add(p);
            for(int j=0;j<n;j++)
            {
                float s=lo+j*.5f;
                Vector3 p=raw[j+2*pad],weighted=Vector3.zero;float total=0;
                for(int k=-9;k<=9;k++)
                {
                    float v=1-k*k*.01f;float w=v*v;
                    // Work with local differences to avoid cancellation at kilometre scale.
                    weighted+=w*(raw[j+2*pad+2*k]-p);total+=w;
                }
                float fade=Mathf.SmoothStep(0,1,(s-lo)/15f)*Mathf.SmoothStep(0,1,(hi-s)/13f);
                revised.Add(p+fade*Vector3.ClampMagnitude(weighted/total,.9f));
            }
            foreach(var p in r.Points)if(Station(p)>hi)revised.Add(p);
            r.Points=revised.ToArray();
        }

        private void BuildRakitRoad(CityData data, CityOverrides edits, Material[] m, PhysicsMaterial[] physics, bool collision)
        {
            if (!RakitEnabled(edits) || Cell != new Vector2Int(1,2) && Cell != new Vector2Int(1,3)) return;
            var p = edits.raduga;
            float a = Cell.y == 2 ? p.longEnd : RakitSplit, b = Cell.y == 2 ? RakitSplit : RakitEnd;
            var north = RakitAxis(data, edits, RadugaNorth, RakitNorth);
            var south = RakitAxis(data, edits, RadugaSouthNext, RakitSouth);
            if (north.Points.Length < 2 || south.Points.Length < 2 || Station(north.Points[^1]) < b || Station(south.Points[^1]) < b)
                throw new InvalidOperationException("Не хватает осей Ракитянского.");
            // The join is entirely in owner (1,2). Opt out when the player has
            // drawn either approach, edited its two relevant source IDs here,
            // or disabled the authored road; don't rewrite map/override data.
            if(Cell==new Vector2Int(1,2)&&p.junctionDetails&&p.tramTracks&&
               !edits.roads.Any(e=>e.cell==Cell&&
                (e.id==RakitNorth||e.id==RakitSouth||e.id==RadugaNorth||e.id==RadugaSouthNext)&&
                e.points!=null&&e.points.Length>=2)&&Mathf.Abs(north.Width-9)<.02f&&Mathf.Abs(south.Width-9)<.02f)
            {
                FairRakitFork(north);FairRakitFork(south);
            }
            var root = RadugaGroup(transform, $"Ракитянского · {a:0}–{b:0} м");
            root.localPosition = CityData.Origin(ReferenceCell)-CityData.Origin(Cell);
            var asphalt = CityRoadKit.Tint(CityRoadKit.Style.Asphalt); var white = new Color(.84f,.83f,.75f);
            var concrete = new Color(.55f,.53f,.48f); var steel = new Color(.52f,.55f,.56f);
            var gravel = new Color(.44f,.42f,.37f); var dark = new Color(.26f,.26f,.24f);
            bool Own(float s) => s >= a && s < b;
            float Side(Road r) => r == north ? 1 : -1;
            float Mix(float s) => Mathf.SmoothStep(0,1,Mathf.InverseLerp(1490,1565,s));
            // The mapped Rakitiyanskogo corridor has 9m two-lane carriageways; its tram
            // median is only 3.71m wide at its narrowest. Reallocate up to 1.5m of each
            // inner lane's excessive width, never touching the existing outer edge.
            // Full correction preserves two 3.75m lanes, protected platform faces, and transitions.
            var route=Resources.Load<TramNetwork>(TramNetwork.Resource);
            bool widen=p.tramTracks&&route&&route.HasRoute(TramNetwork.KemerovoRoute)&&
                Mathf.Abs(north.Width-9)<.05f&&Mathf.Abs(south.Width-9)<.05f&&
                !edits.roads.Any(e=>e.id==RakitNorth||e.id==RakitSouth);
            // The straight Rakitiyanskogo rail pair is already centred at +/-1.725 m
            // on this shared, measured world axis. On the non-boarding stretch before
            // Lineynaya, the mapped carriageways used to drift by up to .77m laterally.
            // Reclaim that inner width symmetrically while keeping the outer curb intact.
            var straightOrigin=new Vector3(1308.22099861f,0,3012.29684099f);
            var straightNormal=new Vector3(.95453623f,0,.29809494f);
            float RakitStraightBlend(float s)=>widen?Mathf.SmoothStep(0,1,(s-1618)/17f)*Mathf.SmoothStep(0,1,(1703-s)/15f):0;
            const float StraightHalfMedian=3.50f;
            float StopStart(Road r)=>r==north?1725f:1768f;
            float StopEnd(Road r)=>r==north?1756f:1800f;
            // A short additional inner-side recess only for the two actual platform sites.
            // Source carriageway is still two lanes: 3.575m north and 3.25m south minimum.
            // No outer edge, driveway, crossing or existing external sidewalk moves.
            float BoardingInset(Road r,float s)
            {
                if(!widen||!p.stopDetails)return 0;
                float lo=StopStart(r),hi=StopEnd(r);
                return (r==north ? .35f : 1f)*Mathf.SmoothStep(0,1,Mathf.InverseLerp(lo-16,lo,s))*
                    Mathf.SmoothStep(1,0,Mathf.InverseLerp(hi,hi+16,s));
            }
            float Inset(Road r,float s)
            {
                float inset=(widen?1.5f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(1570,1600,s))*
                    Mathf.SmoothStep(1,0,Mathf.InverseLerp(2068,2088,s)):0)+BoardingInset(r,s);
                // At the two staggered Lineynaya platforms only the opposite side can
                // give back its extra median shoulder. The boarding lip and zebra 1761
                // stay exactly fixed. Physical survey found >1.2m rail-bed clearance
                // throughout each peak zone, so a modest 0.65m reduction is safe.
                if(widen&&p.stopDetails)
                {
                    float lo=r==north?1768f:1703f,up=r==north?1780f:1727f;
                    float down=r==north?1797f:1738f,hi=r==north?1820f:1750f;
                    inset-=.65f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(lo,up,s))*
                        Mathf.SmoothStep(1,0,Mathf.InverseLerp(down,hi,s));
                }
                float balance=RakitStraightBlend(s);
                if(balance>0)
                {
                    float side=Side(r),projection=Vector3.Dot(Across(r,s),straightNormal);
                    if(projection>.98f)
                    {
                        var edge=At(r,s,-side*r.Width*.5f,0)+CityData.Origin(ReferenceCell);
                        float lateral=side*Vector3.Dot(edge-straightOrigin,straightNormal);
                        float target=(StraightHalfMedian-lateral)/projection;
                        // Both actual platforms and the crosswalk at 1761 stay untouched:
                        // the correction has fully ended before either boarding taper.
                        inset=Mathf.Lerp(inset,Mathf.Clamp(target,-.5f,r.Width-6.6f),balance);
                    }
                }
                // Keep the new straight continuation seamlessly through s1450; the
                // original north fork and its approach geometry are retained beyond 1478.
                return UpperAvenueInset(r,s,Side(r),Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth),r.Width,Mix(s)),inset,p.tramTracks);
            }
            float Width(Road r, float s) => Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth),r.Width,Mix(s))-Inset(r,s);
            // Bus bays are only built at measured stop approaches; the paired tram platforms
            // at Lineynaya are in the median, not fictitious curbside bus pockets.
            Vector3 P(Road r,float s,float d,float h)
            {
                float inset=Inset(r,s),width=Width(r,s)+inset;
                d=UpperAvenueLaneCoordinate(r,s,Side(r),width,inset,d+inset,p.tramTracks);
                return At(r,s,Side(r)*(d-r.Width*.5f),h);
            }
            Vector3 T(float s,float u,float y) => Vector3.Lerp(P(south,s,0,y),P(north,s,0,y),u);
            Quaternion Heading(Road r,float s) => Quaternion.LookRotation(Sample(r,s+.5f)-Sample(r,s-.5f));
            bool Junction(float s) => s > RakitCrossSouth-7 && s < RakitCrossNorth+7;
            bool LineCross(float s) => Mathf.Abs(s-Lineynaya)<5;
            // Sample only the native route curves beside these exact stops, in world coordinates.
            // The authored rail-facing platform lip follows the actual nearest centreline even
            // if a user later tweaks the curve; it is not guessed from station projection alone.
            var boardingRails=new List<(Vector2 a,Vector2 b)>();
            if(p.stopDetails&&route&&route.HasRoute(TramNetwork.KemerovoRoute))
            {
                Vector2 Flat(Vector3 q)=>new(q.x,q.z);
                var q0=Flat(root.TransformPoint(P(north,StopStart(north),0,0)));
                var q1=Flat(root.TransformPoint(P(south,StopEnd(south),0,0)));
                var lo=Vector2.Min(q0,q1)-Vector2.one*22;var hi=Vector2.Max(q0,q1)+Vector2.one*22;
                foreach(var e in route.edges)
                {
                    if(e.route!=TramNetwork.KemerovoRoute)continue;
                    var A=route.nodes[e.a].point;var B=route.nodes[e.b].point;var U=A+e.from;var V=B+e.to;
                    var min=Vector2.Min(Vector2.Min(Flat(A),Flat(B)),Vector2.Min(Flat(U),Flat(V)));
                    var max=Vector2.Max(Vector2.Max(Flat(A),Flat(B)),Vector2.Max(Flat(U),Flat(V)));
                    if(max.x<lo.x||max.y<lo.y||min.x>hi.x||min.y>hi.y)continue;
                    float length=e.from.magnitude+Vector3.Distance(U,V)+e.to.magnitude;
                    int n=Mathf.Clamp(Mathf.CeilToInt(length/.20f),4,2048);var prev=A;
                    for(int i=1;i<=n;i++)
                    {
                        var next=route.Point(e,(float)i/n);
                        if(Mathf.Abs(prev.y-.10f)<.5f&&Mathf.Abs(next.y-.10f)<.5f)boardingRails.Add((Flat(prev),Flat(next)));
                        prev=next;
                    }
                }
            }
            const float BoardingRoadLip=.08f,BoardingRailClearance=1.62f;
            float BoardingDepth(Road r,float s)
            {
                // The rail distance minus clearance is a conservative lower bound at every
                // point along the transverse lip (triangle inequality), not a direct offset guess.
                var q=root.TransformPoint(P(r,s,0,0));var flat=new Vector2(q.x,q.z);
                float best=float.PositiveInfinity;
                foreach(var rail in boardingRails)
                {
                    var d=rail.b-rail.a;float t=Mathf.Clamp01(Vector2.Dot(flat-rail.a,d)/Mathf.Max(.000001f,d.sqrMagnitude));
                    best=Mathf.Min(best,(flat-rail.a-d*t).sqrMagnitude);
                }
                float original=1.45f+Inset(r,s);
                return float.IsPositiveInfinity(best)?original:Mathf.Clamp(Mathf.Sqrt(best)-BoardingRailClearance,0,original);
            }
            float BoardingHeight(Road r,float s)=>Mathf.Lerp(.075f,.23f,Mathf.SmoothStep(0,1,
                Mathf.Clamp01(Mathf.Min(s-StopStart(r),StopEnd(r)-s)/1.8f)));
            bool OnBoarding(Road r,float s)=>p.stopDetails&&s>=StopStart(r)&&s<=StopEnd(r)&&BoardingDepth(r,s)>=BoardingRoadLip+.3f;
            void Ribbon(MeshBuffer mesh,Road r,float lo,float hi,Func<float,float> left,Func<float,float> right,float y0,float y1)
            {
                lo=Mathf.Max(lo,a);hi=Mathf.Min(hi,b);
                if (hi-lo<.001f) return;
                int n=Mathf.CeilToInt((hi-lo)/1.2f);
                for(int i=0;i<n;i++)
                {
                    float s=Mathf.Lerp(lo,hi,(float)i/n),t=Mathf.Lerp(lo,hi,(float)(i+1)/n);
                    mesh.Quad(P(r,s,left(s),y0),P(r,s,right(s),y1),P(r,t,right(t),y1),P(r,t,left(t),y0),true);
                }
            }
            Transform Item(Transform parent,CityRoadKit.Kind kind,string name,Vector3 position,Quaternion rotation)
            {
                var obj=CityRoadKit.Spawn(kind,m,physics,collision);
                obj.name=name;obj.hideFlags=HideFlags.DontSave;obj.transform.SetParent(parent,false);
                obj.transform.SetLocalPositionAndRotation(position,rotation);return obj.transform;
            }
            var furniture=RadugaGroup(root,"Дорожные элементы · обе стороны");
            foreach(var r in new[]{north,south})
            {
                bool outbound=r==north;
                var group=RadugaGroup(root,outbound?"К Нартова":"К Шахтёров");
                float W(float s)=>Width(r,s);
                float D1(float s)
                {
                    float original=Mathf.Lerp(Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width/2,Mix(s))-Inset(r,s)*.5f,W(s)/3,UpperAvenueBlend(s));
                    float balance=RakitStraightBlend(s);
                    if(balance<=0)return original;
                    // A truly straight inner divider, with stable, usable lane widths.
                    // The edge of the outer lane may follow the preserved roadside shape.
                    float projection=Mathf.Max(.98f,Vector3.Dot(Across(r,s),straightNormal));
                    float target=(outbound?3.85f:3.60f)/projection;
                    return Mathf.Lerp(original,Mathf.Clamp(target,3.3f,W(s)-3.3f),balance);
                }
                float D2(float s)=>Mathf.Lerp(Mathf.Lerp(2*Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width,Mix(s))-Inset(r,s),W(s)*2/3,UpperAvenueBlend(s));
#if UNITY_EDITOR
                void RakitAvenueEnd(float s,bool low)
                {
                    var profile=new CityOverrides.RoadProfile
                    {
                        carriageway=true,oneWay=true,lanes=Mix(s)<.5f?3:2,left=0,
                        right=p.sidewalks?p.sidewalkWidth:0,verge=p.grassWidth,
                        markings=p.markings,dashed=true,guardrail=p.guardrails,lamps=p.streetLights,curbs=p.sidewalks
                    };
                    // The lane centre follows the actual new asymmetric cross-section, including the tile-2/3 seam.
                    DetailEnd(r,s,W(s),low,low==outbound,Side(r)*(Inset(r,s)+(W(s)-r.Width)*.5f),0,profile);
                }
                RakitAvenueEnd(a,true);RakitAvenueEnd(b,false);
#endif
                var road=new MeshBuffer();Ribbon(road,r,a,b,_=>0,W,.075f,.075f);
                AddMesh("Асфальт · Ракитянского",road,m[3],collision,physics[2],asphalt,group);

                if(p.markings)
                {
                    var dash=new MeshBuffer();var edges=new MeshBuffer();var zebra=new MeshBuffer();var stop=new MeshBuffer();
                    void Line(MeshBuffer mesh,float lo,float hi,Func<float,float> d,float width=.14f)=>
                        Ribbon(mesh,r,lo,hi,s=>d(s)-width*.5f,s=>d(s)+width*.5f,.09f,.09f);
                    for(float s=1450;s<b;s+=9)
                    {
                        if(s+3<a || Junction(s+1.5f)||LineCross(s+1.5f)||s>2080)continue;
                        Line(dash,s,s+3,D1);
                        if(s<1497)Line(dash,s,s+3,D2);
                    }
                    Line(edges,a,RakitCrossSouth-7,_=>.16f);
                    Line(edges,RakitCrossNorth+7,Lineynaya-5,_=>.16f);
                    Line(edges,Lineynaya+5,2080,_=>.16f);
                    if(p.junctionDetails)
                    {
                        foreach(float s in new[]{RakitCrossSouth,RakitCrossNorth})
                        {
                            if(!Own(s))continue;
                            for(float d=.25f;d<W(s)-.2f;d+=.82f)
                            {
                                float x=d,y=Mathf.Min(d+.42f,W(s)-.15f);
                                // Four metre stripe: cut one straight chord, not four
                                // bent slats; all four ends remain on the actual road.
                                zebra.Quad(P(r,s-2,x,.092f),P(r,s-2,y,.092f),
                                    P(r,s+2,y,.092f),P(r,s+2,x,.092f),true);
                            }
                            if(s!=Lineynaya)
                            {
                                float t=s+(outbound?-4.5f:4.5f);
                                Ribbon(stop,r,t-.18f,t+.18f,_=>.17f,u=>W(u)-.17f,.092f,.092f);
                            }
                        }
                    }
                    AddMesh("Прерывистая разметка и сужение",dash,m[4],false,null,white,group);
                    AddMesh("Краевая разметка",edges,m[4],false,null,white,group);
                    AddMesh("Переходы",zebra,m[4],false,null,white,group);
                    AddMesh("Стоп-линии",stop,m[4],false,null,white,group);
                }

                if(p.sidewalks)
                {
                    var curb=new MeshBuffer();var walk=new MeshBuffer();var gutter=new MeshBuffer();var ramp=new MeshBuffer();
                    var shoulder=new MeshBuffer();
                    // Urban sidewalk up to the fork, then local gravel shoulders by private houses.
                    foreach(var interval in new[]{(a,RakitCrossSouth-7),(RakitCrossNorth+7,1620f),(Lineynaya-23,Lineynaya-5),(Lineynaya+5,Lineynaya+23)})
                    {
                        float lo=interval.Item1,hi=interval.Item2;
                        if(hi<=lo)continue;
                        bool urban=hi<1621;
                        float Gap(float s)=>urban?Mathf.Lerp(p.grassWidth,0,Mix(s)):0;
                        float Walk(float s)=>urban?Mathf.Lerp(p.sidewalkWidth,2.1f,Mix(s)):1.8f;
                        Ribbon(curb,r,lo,hi,W,W,.23f,.075f);
                        Ribbon(curb,r,lo,hi,W,s=>W(s)+.18f,.23f,.23f);
                        Ribbon(walk,r,lo,hi,s=>W(s)+.18f+Gap(s),s=>W(s)+.18f+Gap(s)+Walk(s),.20f,.20f);
                        Ribbon(gutter,r,lo,hi,s=>W(s)-.28f,W,.081f,.081f);
                    }
                    foreach(float s in new[]{RakitCrossSouth,RakitCrossNorth,Lineynaya})
                        Ribbon(ramp,r,s-3,s+3,W,t=>W(t)+2.1f,.075f,.17f);
                    foreach(var range in new[]{(1620f,Lineynaya-23),(Lineynaya+23,2082f)})
                        Ribbon(shoulder,r,range.Item1,range.Item2,W,s=>W(s)+1.15f,.065f,.035f);
                    AddMesh("Бордюры",curb,m[2],collision,physics[2],concrete,group);
                    AddMesh("Тротуары и остановочные подходы",walk,m[2],collision,physics[2],concrete,group);
                    AddMesh("Лотки водоотвода",gutter,m[3],false,null,dark,group);
                    AddMesh("Пониженные подходы",ramp,m[2],collision,physics[2],concrete,group);
                    AddMesh("Гравийная обочина",shoulder,m[2],collision,physics[3],gravel,group);
                }

                if(p.trafficPaths)
                {
                    var pathRoot=RadugaGroup(group,"Траектории движения");
                    for(int lane=0;lane<3;lane++)
                    {
                        float end=lane==2?Mathf.Min(b,1510):b;
                        if(end<=a)continue;
                        var path=RadugaGroup(pathRoot,$"Полоса {lane+1}");
                        int count=Mathf.CeilToInt((end-a)/3);var pts=new Vector3[count+1];
                        for(int i=0;i<=count;i++)
                        {
                            float t=(float)i/count,s=Mathf.Lerp(a,end,outbound?t:1-t);
                            float d=lane==0?D1(s)*.5f:lane==1?(D1(s)+D2(s))*.5f:(D2(s)+W(s))*.5f;
                            pts[i]=P(r,s,d,.14f);
                        }
                        path.gameObject.AddComponent<CityLanePath>().SetPoints(pts);
                    }
                }

                if(p.streetLights)
                    for(float s=1475;s<b;s+=40)
                        if(Own(s)&&!Junction(s)&&!LineCross(s))
                            Item(furniture,CityRoadKit.Kind.Lamp,"Фонарь",P(r,s,W(s)+.65f,.19f),Heading(r,s));
                if(p.sidewalks)
                    for(float s=1468;s<1620;s+=30)
                        if(Own(s)&&!Junction(s))
                            Item(furniture,CityRoadKit.Kind.DrainGrate,"Ливневая решётка",P(r,s,W(s)-.34f,.078f),Heading(r,s));
                if(p.junctionDetails)
                    foreach(float s in new[]{RakitCrossSouth,RakitCrossNorth})
                    {
                        if(!Own(s))continue;
                        var rotation=Heading(r,s)*Quaternion.Euler(0,outbound?180:0,0);
                        Item(furniture,CityRoadKit.Kind.CrossingSign,"Знак перехода",P(r,s,W(s)+.55f,.19f),rotation);
                        Item(furniture,CityRoadKit.Kind.TrafficLight,"Светофор",P(r,s+(outbound?-4:4),W(s)+.7f,.19f),rotation);
                        Item(furniture,CityRoadKit.Kind.TrafficLightHead,"Подвесной светофор",P(r,s,W(s)*.5f,5.75f),rotation);
                    }
                if(p.roadsideFences)
                {
                    // Boarding guardrails belong only to the actual diagonal pair of platforms.
                    for(float s=1670;s<1807;s+=2)
                    {
                        if(!Own(s)||LineCross(s)||LineCross(s+2)||s+2>b)continue;
                        if(!OnBoarding(r,s)||!OnBoarding(r,s+2))continue;
                        float offset=-BoardingRoadLip-.03f;
                        var guard=Item(furniture,CityRoadKit.Kind.Guardrail,"Барьер у остановки",P(r,s,offset,BoardingHeight(r,s)),Heading(r,s));
                        guard.localScale=new Vector3(1,1,Vector3.Distance(P(r,s,offset,0),P(r,s+2,offset,0))/2);
                    }
                }
            }

            var median=RadugaGroup(root,"Трамвайная зона · поворот и остановки");
#if UNITY_EDITOR
            TramEnd(T(a,0,0), T(a,1,0), true, (Width(north,a)+Width(south,a))*.5f, Mix(a) < .5f ? 6 : 4, p);
            TramEnd(T(b,0,0), T(b,1,0), false, (Width(north,b)+Width(south,b))*.5f, Mix(b) < .5f ? 6 : 4, p);
#endif
            var junction=new MeshBuffer();var bed=new MeshBuffer();var rail=new MeshBuffer();var grooves=new MeshBuffer();var wire=new MeshBuffer();
            bool Paved(float s)=>Junction(s)||LineCross(s)||s>2078;
            for(float s=a;s<b;s+=1.2f)
            {
                float t=Mathf.Min(b,s+1.2f),mid=(s+t)*.5f;
                if(Junction(mid)||s>2078)
                    junction.Quad(T(s,0,.076f),T(s,1,.076f),T(t,1,.076f),T(t,0,.076f),true);
                // Lineynaya is a real pedestrian connection. Its oblique reservation
                // formerly painted a whole 1.2m interval whenever the midpoint hit
                // the crossing, leaving asphalt spilling sideways into the approach.
                // Clip to the actual ends; the 9.1m passage and the northern lip remain.
                float lineLo=Mathf.Max(s,Lineynaya-4.1f),lineHi=Mathf.Min(t,Lineynaya+5f);
                if(lineHi-lineLo>.001f)
                    junction.Quad(T(lineLo,0,.076f),T(lineLo,1,.076f),
                        T(lineHi,1,.076f),T(lineHi,0,.076f),true);
                float sw=Vector3.Distance(T(s,0,0),T(s,1,0)),tw=Vector3.Distance(T(t,0,0),T(t,1,0));
                if(Mathf.Min(sw,tw)<4.2f)continue;
                if(s<1498 || Paved(mid))
                    bed.Quad(T(s,0,.068f),T(s,1,.068f),T(t,1,.068f),T(t,0,.068f),true);
                if(!p.tramTracks)continue;
                if (!TramNetwork.Covers(root.TransformPoint(T((s+t)*.5f,.5f,0)),root.TransformDirection(T(t,.5f,0)-T(s,.5f,0)),4.5f))
                foreach(float d in new[]{-2f,-.48f,.48f,2f})
                {
                    float y=Paved(mid)?.085f:.04f;
                    if(Paved(mid)||s<1498)Box(grooves,T(s,.5f+d/sw,.076f),T(t,.5f+d/tw,.076f),.18f,.008f);
                    Box(rail,T(s,.5f+d/sw,y),T(t,.5f+d/tw,y),.065f,.018f);
                }
                if(p.contactWires)foreach(float d in new[]{-1.24f,1.24f})
                {
                    var wa=T(s,.5f+d/sw,5.8f);var wb=T(t,.5f+d/tw,5.8f);
                    if(!Route10NativeConductorReplaces(8,root,wa,wb))Tube(wire,wa,wb,.017f,5);
                }
            }
            AddMesh("Асфальт перекрёстка и проездов",junction,m[3],collision,physics[2],asphalt,median);
            // The Google panorama shows the crossing continuing across the paved tram zone.
            if(p.markings&&p.junctionDetails)
            {
                var crossing=new MeshBuffer();
                foreach(float s in new[]{RakitCrossSouth,RakitCrossNorth})
                {
                    if(!Own(s))continue;
                    float width=Vector3.Distance(T(s,0,0),T(s,1,0));
                    if(width<.5f)continue;
                    for(float d=.2f;d<width-.15f;d+=.82f)
                    {
                        float u=d/width,v=Mathf.Min(d+.42f,width-.1f)/width;
                        crossing.Quad(T(s-2,u,.094f),T(s-2,v,.094f),T(s+2,v,.094f),T(s+2,u,.094f),true);
                    }
                    var left=P(south,s,Width(south,s)+.7f,.19f);
                    var right=P(north,s,Width(north,s)+.7f,.19f);
                    var span=Item(furniture,CityRoadKit.Kind.SignSpan,"Растяжка светофоров",(left+right)*.5f,
                        Quaternion.LookRotation(Vector3.Cross((right-left).normalized,Vector3.up)));
                    span.localScale=new Vector3(Vector3.Distance(left,right)/20,1,1);
                }
                AddMesh("Зебра через трамвайную зону",crossing,m[4],false,null,white,median);
            }
            AddMesh("Трамвайное основание",bed,m[2],collision,physics[2],concrete,median);
            AddMesh("Рельсовые канавки",grooves,m[3],false,null,dark,median);
            AddMesh("Трамвайные рельсы",rail,m[4],false,null,steel,median);
            AddMesh("Контактная сеть",wire,m[4],false,null,dark,median);
            if(p.tramTracks&&p.contactWires)
            {
                var spans=new MeshBuffer();
                for(float s=1475;s<b;s+=40)if(Own(s))
                    Tube(spans,P(south,s,Width(south,s)+.65f,6.2f),P(north,s,Width(north,s)+.65f,6.2f),.014f,5);
                AddMesh("Поперечные растяжки",spans,m[4],false,null,dark,median);
            }
            if(p.stopDetails)
                foreach(var stop in new[]{(r:north,lo:1725f,hi:1756f),(r:south,lo:1768f,hi:1800f)})
                {
                    var platform=new MeshBuffer();
                    // Dense, station-consistent ribbon across the tile split. Both ends are gently
                    // ramped down. Keep a real width and a safe rail-facing lip all along the slab.
                    float lo=Mathf.Max(a,stop.lo),hi=Mathf.Min(b,stop.hi);
                    if(hi>lo)
                    {
                        int n=Mathf.Max(1,Mathf.CeilToInt((hi-lo)/.32f));
                        for(int i=0;i<n;i++)
                        {
                            float s=Mathf.Lerp(lo,hi,(float)i/n),t=Mathf.Lerp(lo,hi,(float)(i+1)/n);
                            float x=BoardingDepth(stop.r,s),y=BoardingDepth(stop.r,t);
                            if(Mathf.Min(x,y)<BoardingRoadLip+.3f)continue; // never a paper-thin or overlapping slab
                            float h=BoardingHeight(stop.r,s),k=BoardingHeight(stop.r,t);
                            var left=P(stop.r,s,-x,h);var right=P(stop.r,s,-BoardingRoadLip,h);
                            var right2=P(stop.r,t,-BoardingRoadLip,k);var left2=P(stop.r,t,-y,k);
                            platform.Quad(left,right,right2,left2,true);
                            platform.Quad(left,left2,P(stop.r,t,-y,.075f),P(stop.r,s,-x,.075f),true);
                            platform.Quad(right,P(stop.r,s,-BoardingRoadLip,.075f),P(stop.r,t,-BoardingRoadLip,.075f),right2,true);
                        }
                    }
                    AddMesh("Посадочная площадка · Линейная",platform,m[2],collision,physics[2],concrete,median);
                    float signStation=stop.lo+3;
                    if(Own(signStation)&&OnBoarding(stop.r,signStation))
                    {
                        float signDepth=(BoardingDepth(stop.r,signStation)+BoardingRoadLip)*.5f;
                        Item(median,CityRoadKit.Kind.TramSign,"Трамвайная остановка Линейная",P(stop.r,signStation,-signDepth,BoardingHeight(stop.r,signStation)),Heading(stop.r,signStation));
                    }
                }

            if(Cell.y==2 && p.junctionDetails)
            {
                // The east branch and short OSM connector retain their actual axes.
                var branch=RadugaGroup(root,"Ответвление · на восток");
                foreach(string id in new[]{ForkEast,ForkLink})
                {
                    var r=CorridorAxis(data,edits,id);
                    if(r.Points.Length<2)continue;
                    float lo=Station(r.Points[0]),hi=Mathf.Min(ForkEnd,Station(r.Points[^1]));
                    var surf=new MeshBuffer();var stripe=new MeshBuffer();var curb=new MeshBuffer();var walk=new MeshBuffer();
                    float Half(float s)=>r.Width*.5f+(id==ForkEast?1.5f*Mathf.Clamp01((hi-s)/(hi-lo)):0);
#if UNITY_EDITOR
                    if (hi > lo)
                    {
                        float walkWidth = id == ForkEast && p.sidewalks ? 1.4f : 0;
                        var forkProfile = new CityOverrides.RoadProfile
                        {
                            lanes = 2, left = walkWidth, right = walkWidth, curbs = walkWidth > 0,
                            markings = p.markings && id == ForkEast
                        };
                        DetailEnd(r, lo, Half(lo)*2, true, true, 0, .006f, forkProfile);
                        DetailEnd(r, hi, Half(hi)*2, false, false, 0, .006f, forkProfile);
                    }
#endif
                    for(float s=lo;s<hi;s+=.9f)
                    {
                        float t=Mathf.Min(hi,s+.9f);
                        surf.Quad(At(r,s,-Half(s),.081f),At(r,s,Half(s),.081f),At(r,t,Half(t),.081f),At(r,t,-Half(t),.081f),true);
                        if(p.sidewalks&&id==ForkEast&&s>lo+7)
                            foreach(float side in new[]{-1f,1f})
                            {
                                Vector3 B(float station,float off,float y)=>At(r,station,side*(Half(station)+off),y);
                                curb.Quad(B(s,0,.081f),B(s,0,.22f),B(t,0,.22f),B(t,0,.081f));
                                curb.Quad(B(s,0,.22f),B(s,.18f,.22f),B(t,.18f,.22f),B(t,0,.22f),true);
                                walk.Quad(B(s,.18f,.20f),B(s,1.58f,.20f),B(t,1.58f,.20f),B(t,.18f,.20f),true);
                            }
                        if(p.markings&&id==ForkEast&&s>lo+7&&(s-lo)%6<2.7f)
                            stripe.Quad(At(r,s,-.065f,.095f),At(r,s,.065f,.095f),At(r,t,.065f,.095f),At(r,t,-.065f,.095f),true);
                    }
                    AddMesh("Асфальт ответвления",surf,m[3],collision,physics[2],asphalt,branch);
                    AddMesh("Разметка ответвления",stripe,m[4],false,null,white,branch);
                    AddMesh("Бордюры ответвления",curb,m[2],collision,physics[2],concrete,branch);
                    AddMesh("Тротуары ответвления",walk,m[2],collision,physics[2],concrete,branch);
                    if(p.trafficPaths&&id==ForkEast)
                        for(int i=0;i<2;i++)
                        {
                            var path=RadugaGroup(branch,i==0?"Выезд на восток":"Въезд с востока");
                            var pts=Enumerable.Range(0,21).Select(j=>At(r,Mathf.Lerp(lo+.5f,hi,i==0?j/20f:1-j/20f),(i==0?1:-1)*r.Width*.25f,.14f)).ToArray();
                            path.gameObject.AddComponent<CityLanePath>().SetPoints(pts);
                        }
                }
            }
        }
    }
}
