using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Reference boundaries, NOT replacement rail splines. Positive side = left of source road.
        // Lenina: reclaim a few decimetres along each divided carriageway. Logovoe: the rails
        // run OUTSIDE the joined highway; spread the correction over its four lanes, not just two.
        // No changes to the river bridge, turning junctions, decorated Shakhterov or manual rail graph.
        sealed class RoadRailGuard
        {
            public readonly string id; public readonly Vector2Int cell; public readonly int n;
            public readonly Vector2 start,end;
            public RoadRailGuard(string id,int x,int z,int n,float a,float b,float c,float d)
            {this.id=id;cell=new(x,z);this.n=n;start=new(a,b);end=new(c,d);}
        }
        sealed class RoadRailBand
        {
            public readonly int sign;public readonly float width,span;public readonly RoadRailGuard[] guards;public readonly Vector2[] path;
            public RoadRailBand(int s,float w,float t,RoadRailGuard[] g,Vector2[] p){sign=s;width=w;span=t;guards=g;path=p;}
        }
        static readonly RoadRailBand[] roadRailBands={
        new RoadRailBand(1,9.75f,9.75f,
            new RoadRailGuard[]{new("34903931904",-3,-5,32,-2324.855f,-4764.696f,-2048.000f,-4760.118f),new("34903931904",-2,-5,11,-2048.000f,-4760.118f,-1970.724f,-4759.208f)},
            new Vector2[]{
                new(-2324.855f,-4764.696f),new(-2316.166f,-4764.554f),new(-2307.476f,-4764.413f),new(-2298.786f,-4764.271f),new(-2290.096f,-4764.129f),
                new(-2285.765f,-4764.051f),new(-2279.486f,-4763.951f),new(-2273.305f,-4763.850f),new(-2267.124f,-4763.750f),new(-2258.003f,-4763.555f),
                new(-2248.882f,-4763.361f),new(-2239.761f,-4763.166f),new(-2230.641f,-4762.971f),new(-2221.520f,-4762.776f),new(-2212.399f,-4762.581f),
                new(-2203.278f,-4762.386f),new(-2194.158f,-4762.192f),new(-2185.037f,-4761.997f),new(-2175.916f,-4761.802f),new(-2166.076f,-4761.673f),
                new(-2156.237f,-4761.543f),new(-2146.397f,-4761.413f),new(-2136.557f,-4761.284f),new(-2126.718f,-4761.154f),new(-2116.878f,-4761.025f),
                new(-2107.038f,-4760.895f),new(-2097.198f,-4760.766f),new(-2087.359f,-4760.636f),new(-2077.519f,-4760.507f),new(-2067.679f,-4760.377f),
                new(-2057.840f,-4760.248f),new(-2048.000f,-4760.118f),new(-2040.508f,-4760.019f),new(-2033.015f,-4759.921f),new(-2023.632f,-4759.798f),
                new(-2014.248f,-4759.676f),new(-2004.864f,-4759.553f),new(-1997.011f,-4759.449f),new(-1989.157f,-4759.346f),new(-1981.303f,-4759.242f),
                new(-1976.014f,-4759.225f),new(-1970.724f,-4759.208f)}),
        new RoadRailBand(1,9.75f,9.75f,
            new RoadRailGuard[]{new("77477235712",-3,-5,20,-2136.870f,-4744.970f,-2324.723f,-4748.054f),new("1340939713536",-3,-5,24,-2324.723f,-4748.054f,-2498.083f,-4750.614f)},
            new Vector2[]{
                new(-2136.870f,-4744.970f),new(-2146.757f,-4745.133f),new(-2156.644f,-4745.295f),new(-2166.531f,-4745.457f),new(-2176.418f,-4745.620f),
                new(-2186.305f,-4745.782f),new(-2196.192f,-4745.944f),new(-2206.079f,-4746.107f),new(-2215.966f,-4746.269f),new(-2225.853f,-4746.431f),
                new(-2235.740f,-4746.593f),new(-2245.627f,-4746.756f),new(-2255.514f,-4746.918f),new(-2265.401f,-4747.080f),new(-2275.288f,-4747.243f),
                new(-2285.175f,-4747.405f),new(-2295.062f,-4747.567f),new(-2304.949f,-4747.729f),new(-2314.836f,-4747.892f),new(-2324.723f,-4748.054f),
                new(-2331.460f,-4748.143f),new(-2338.198f,-4748.232f),new(-2345.851f,-4748.332f),new(-2353.504f,-4748.433f),new(-2361.158f,-4748.533f),
                new(-2365.976f,-4748.600f),new(-2371.515f,-4748.672f),new(-2377.054f,-4748.744f),new(-2385.698f,-4748.856f),new(-2394.342f,-4748.967f),
                new(-2402.315f,-4749.070f),new(-2410.287f,-4749.173f),new(-2418.259f,-4749.276f),new(-2426.231f,-4749.379f),new(-2434.733f,-4749.490f),
                new(-2443.234f,-4749.601f),new(-2451.794f,-4749.716f),new(-2460.354f,-4749.831f),new(-2468.913f,-4749.946f),new(-2475.844f,-4750.041f),
                new(-2482.774f,-4750.136f),new(-2490.428f,-4750.375f),new(-2498.083f,-4750.614f)}),
        new RoadRailBand(-1,9.0f,17.0f,
            new RoadRailGuard[]{new("1345969668096",-2,-2,43,-1576.921f,-1417.393f,-1383.080f,-1148.889f),new("87082829824",-2,-2,21,-1383.080f,-1148.889f,-1284.549f,-1024.000f),new("87082829824",-2,-1,85,-1284.549f,-1024.000f,-1100.851f,-322.349f)},
            new Vector2[]{
                new(-1576.921f,-1417.393f),new(-1573.260f,-1408.937f),new(-1569.599f,-1400.481f),new(-1565.937f,-1392.025f),new(-1562.276f,-1383.570f),
                new(-1558.615f,-1375.114f),new(-1555.306f,-1368.048f),new(-1551.998f,-1360.982f),new(-1548.689f,-1353.916f),new(-1545.380f,-1346.850f),
                new(-1542.231f,-1339.722f),new(-1539.082f,-1332.595f),new(-1535.933f,-1325.468f),new(-1532.784f,-1318.341f),new(-1529.124f,-1309.831f),
                new(-1525.464f,-1301.322f),new(-1521.805f,-1292.813f),new(-1518.145f,-1284.303f),new(-1514.485f,-1275.794f),new(-1511.165f,-1268.536f),
                new(-1507.845f,-1261.278f),new(-1503.191f,-1253.313f),new(-1498.537f,-1245.348f),new(-1493.538f,-1238.235f),new(-1488.538f,-1231.121f),
                new(-1483.538f,-1224.008f),new(-1479.409f,-1217.885f),new(-1475.280f,-1211.763f),new(-1471.151f,-1205.640f),new(-1467.430f,-1200.397f),
                new(-1463.708f,-1195.154f),new(-1457.998f,-1187.996f),new(-1453.977f,-1184.005f),new(-1449.955f,-1180.014f),new(-1442.215f,-1174.671f),
                new(-1436.310f,-1171.220f),new(-1430.404f,-1167.769f),new(-1421.333f,-1163.956f),new(-1412.262f,-1160.144f),new(-1403.169f,-1156.631f),
                new(-1394.076f,-1153.119f),new(-1388.578f,-1151.004f),new(-1383.080f,-1148.889f),new(-1376.523f,-1144.091f),new(-1370.496f,-1137.256f),
                new(-1366.898f,-1132.770f),new(-1363.300f,-1128.284f),new(-1359.538f,-1122.857f),new(-1355.776f,-1117.430f),new(-1350.332f,-1110.333f),
                new(-1344.888f,-1103.236f),new(-1339.445f,-1096.138f),new(-1334.001f,-1089.041f),new(-1328.557f,-1081.944f),new(-1323.114f,-1074.847f),
                new(-1317.670f,-1067.749f),new(-1312.226f,-1060.652f),new(-1306.783f,-1053.555f),new(-1301.555f,-1046.617f),new(-1296.327f,-1039.679f),
                new(-1291.099f,-1032.741f),new(-1285.872f,-1025.803f),new(-1284.549f,-1024.000f),new(-1278.750f,-1016.098f),new(-1272.952f,-1008.197f),
                new(-1267.154f,-1000.295f),new(-1261.356f,-992.393f),new(-1255.557f,-984.492f),new(-1249.988f,-977.164f),new(-1244.419f,-969.836f),
                new(-1238.850f,-962.508f),new(-1233.281f,-955.180f),new(-1227.712f,-947.852f),new(-1222.143f,-940.524f),new(-1216.574f,-933.196f),
                new(-1211.566f,-926.458f),new(-1206.558f,-919.721f),new(-1201.550f,-912.984f),new(-1196.542f,-906.247f),new(-1191.534f,-899.510f),
                new(-1186.633f,-892.742f),new(-1181.733f,-885.974f),new(-1178.742f,-880.792f),new(-1175.751f,-875.610f),new(-1172.336f,-867.116f),
                new(-1169.706f,-859.379f),new(-1168.700f,-850.707f),new(-1168.210f,-841.067f),new(-1167.720f,-831.427f),new(-1167.309f,-823.664f),
                new(-1166.898f,-815.901f),new(-1166.487f,-808.139f),new(-1166.272f,-800.577f),new(-1166.057f,-793.016f),new(-1165.842f,-785.454f),
                new(-1165.627f,-777.893f),new(-1165.368f,-768.249f),new(-1165.109f,-758.605f),new(-1164.850f,-748.961f),new(-1164.702f,-739.535f),
                new(-1164.554f,-730.109f),new(-1164.407f,-720.682f),new(-1164.259f,-711.256f),new(-1164.111f,-701.830f),new(-1163.964f,-692.404f),
                new(-1163.816f,-682.978f),new(-1163.668f,-673.551f),new(-1163.521f,-664.125f),new(-1163.373f,-654.699f),new(-1163.225f,-645.273f),
                new(-1163.078f,-635.847f),new(-1162.930f,-626.421f),new(-1162.782f,-616.994f),new(-1162.635f,-607.568f),new(-1162.487f,-598.142f),
                new(-1162.339f,-588.716f),new(-1161.897f,-578.728f),new(-1161.454f,-568.739f),new(-1161.011f,-558.751f),new(-1160.569f,-548.763f),
                new(-1159.664f,-541.969f),new(-1158.760f,-535.175f),new(-1157.856f,-528.380f),new(-1156.730f,-519.775f),new(-1155.605f,-511.170f),
                new(-1154.035f,-503.044f),new(-1152.464f,-494.918f),new(-1150.894f,-486.791f),new(-1148.841f,-478.761f),new(-1146.788f,-470.731f),
                new(-1144.735f,-462.702f),new(-1142.291f,-454.564f),new(-1139.847f,-446.427f),new(-1137.403f,-438.289f),new(-1134.959f,-430.152f),
                new(-1132.515f,-422.014f),new(-1130.071f,-413.877f),new(-1127.149f,-404.724f),new(-1124.227f,-395.571f),new(-1121.305f,-386.418f),
                new(-1118.383f,-377.266f),new(-1115.461f,-368.113f),new(-1112.539f,-358.960f),new(-1109.617f,-349.807f),new(-1106.695f,-340.655f),
                new(-1103.773f,-331.502f),new(-1100.851f,-322.349f)}),
        };
        // Runtime offsets are calculated from both CURRENT native Beziers, not old map axes.
        // Densify on the original road and ease into the unchanged section. Only consider
        // low, tangent rails on the designated side; a level crossing must not create a notch.
        sealed class RoadRailRows
        {
            internal struct Row {internal Vector2 p,n;internal float demand,s;}
            internal Row[] rows;internal float span;
        }
        struct RoadRailSpan
        {internal RoadRailRows run;internal int i;}
        Dictionary<Vector2Int,List<RoadRailSpan>> railShoulders;
        static Vector2 RailXZ(Vector3 p)=>new(p.x,p.z);
        static Vector2Int ShoulderBin(Vector2 v)=>new(Mathf.FloorToInt(v.x/24),Mathf.FloorToInt(v.y/24));
        void PrepareRailShoulders()
        {
            railShoulders=new();
            var origin=RailXZ(CityData.Origin(Cell));
            foreach(var band in roadRailBands)
            {
                bool applies=false,valid=true;
                foreach(var g in band.guards)
                {
                    if(g.cell!=Cell)continue;applies=true;
                    var r=Roads.Find(l=>l.Id==g.id);
                    if(r==null||r.Points.Length!=g.n||Mathf.Abs(r.Width-band.width)>.03f||
                        (RailXZ(r.Points[0])+origin-g.start).sqrMagnitude>.01f||
                        (RailXZ(r.Points[^1])+origin-g.end).sqrMagnitude>.01f||
                        (band.sign<0?(r.Profile!=null||LogovoeEdited(r.Id)):(r.Profile==null||r.Profile.smooth||r.Profile.lanes!=3)))
                    {valid=false;break;}
                    // Geometry and surface overrides in the editor win over this generated envelope.
                    if(logovoeSourceEdits&&logovoeSourceEdits.roads.Exists(e=>e.cell==Cell&&e.id==g.id&&e.points!=null&&e.points.Length>1)){valid=false;break;}
                }
                if(!applies||!valid)continue;
                var net=Resources.Load<TramNetwork>(TramNetwork.Resource);if(!net)return;
                List<Vector2> axis=new(){band.path[0]};
                for(int i=1;i<band.path.Length;i++)
                {
                    var a=axis[^1];var b=band.path[i];int n=Mathf.Max(1,Mathf.CeilToInt((b-a).magnitude/3));
                    for(int j=1;j<=n;j++)axis.Add(Vector2.Lerp(a,b,(float)j/n));
                }
                var run=new RoadRailRows{rows=new RoadRailRows.Row[axis.Count],span=band.span};
                var rows=run.rows;var bins=new Dictionary<Vector2Int,List<int>>();float s=0;
                for(int i=0;i<rows.Length;i++)
                {
                    if(i>0)s+=(axis[i]-axis[i-1]).magnitude;
                    var f=(axis[Mathf.Min(rows.Length-1,i+1)]-axis[Mathf.Max(0,i-1)]).normalized;
                    var n=band.sign*new Vector2(-f.y,f.x);
                    var p=axis[i]+n*(band.width*.5f);
                    rows[i]=new(){p=p,n=n,s=s};
                    var k=ShoulderBin(p);if(!bins.TryGetValue(k,out var v))bins[k]=v=new();v.Add(i);
                }
                var bounds=new Bounds(new Vector3(axis[0].x,.1f,axis[0].y),Vector3.zero);
                foreach(var p in axis)bounds.Encapsulate(new Vector3(p.x,.1f,p.y));
                bounds.Expand(new Vector3(30,2,30));
                foreach(var e in net.edges)
                {
                    if((e.route!=TramNetwork.KemerovoRoute&&e.route!=TramNetwork.SouthernCounterLoop)||e.authoredStage!=0||
                        (uint)e.a>=(uint)net.nodes.Count||(uint)e.b>=(uint)net.nodes.Count)continue;
                    var a=net.nodes[e.a].point;var d=net.nodes[e.b].point;var b=a+e.from;var c=d+e.to;
                    var bb=new Bounds(a,Vector3.zero);bb.Encapsulate(b);bb.Encapsulate(c);bb.Encapsulate(d);if(!bounds.Intersects(bb))continue;
                    int steps=Mathf.Clamp(Mathf.CeilToInt(((b-a).magnitude+(c-b).magnitude+(d-c).magnitude)/1.25f),3,768);
                    var prev=a;float bed=e.bed==TramNetwork.Bed.Separate?1.7f:1.425f;
                    for(int j=1;j<=steps;j++)
                    {
                        float t=(float)j/steps,u=1-t;var q=u*u*u*a+3*u*u*t*b+3*u*t*t*c+t*t*t*d;
                        var start=RailXZ(prev);var delta=RailXZ(q)-start;float y=(q.y+prev.y)*.5f;prev=q;
                        float ll=delta.sqrMagnitude;if(ll<1e-8f||Mathf.Abs(y-.1f)>.70f)continue;
                        var dir=delta.normalized;var k=ShoulderBin(start);
                        for(int xx=k.x-1;xx<=k.x+1;xx++)for(int zz=k.y-1;zz<=k.y+1;zz++)
                        {
                            if(!bins.TryGetValue(new(xx,zz),out var indices))continue;
                            foreach(int i in indices)
                            {
                                ref var row=ref rows[i];
                                if(Mathf.Abs(Vector2.Dot(dir,row.n))>.26f)continue;
                                var diff=start+delta*Mathf.Clamp01(Vector2.Dot(row.p-start,delta)/ll)-row.p;
                                float lat=Vector2.Dot(diff,row.n);
                                // Exclude the river/viaduct approach, distant lines and actual
                                // through-crossings. Keep the end of each explicitly scoped band fixed.
                                if((band.sign<0&&row.p.y< -1392)||lat< -2.95f||lat>2.25f||
                                    Mathf.Abs(diff.x*row.n.y-diff.y*row.n.x)>1.65f)continue;
                                row.demand=Mathf.Max(row.demand,bed+.32f-lat);
                            }
                        }
                    }
                }
                // A slope-limited envelope cannot oscillate to follow a single road sample.
                for(int i=1;i<rows.Length;i++)rows[i].demand=Mathf.Max(rows[i].demand,rows[i-1].demand-.085f*(rows[i].s-rows[i-1].s));
                for(int i=rows.Length-2;i>=0;i--)rows[i].demand=Mathf.Max(rows[i].demand,rows[i+1].demand-.085f*(rows[i+1].s-rows[i].s));
                for(int i=0;i<rows.Length;i++)
                {
                    rows[i].demand=Mathf.Min(band.sign<0?4.4f:.64f,rows[i].demand)*Mathf.SmoothStep(0,1,Mathf.Min(rows[i].s,s-rows[i].s)/20f);
                    // The hand-fitted Bor boarding pocket already sets its own curb, landing
                    // and traffic widths. Never move it (including its approach tapers) a second time.
                    if(band.sign<0)
                    {
                        float bor=Vector2.Dot(rows[i].p-new Vector2(-1294.69076f,-1037.50757f),new Vector2(.60180342f,.79864425f));
                        float outside=Mathf.Max(-53f-bor,bor-36f);
                        rows[i].demand*=Mathf.SmoothStep(0,1,outside/18f);
                    }
                }
                for(int i=0;i<rows.Length-1;i++)
                {
                    if(Mathf.Max(rows[i].demand,rows[i+1].demand)<.001f)continue;
                    var a=ShoulderBin(Vector2.Min(rows[i].p,rows[i+1].p)-Vector2.one*(band.span+2));
                    var b=ShoulderBin(Vector2.Max(rows[i].p,rows[i+1].p)+Vector2.one*(band.span+2));
                    for(int x=a.x;x<=b.x;x++)for(int z=a.y;z<=b.y;z++)
                    {var k=new Vector2Int(x,z);if(!railShoulders.TryGetValue(k,out var v))railShoulders[k]=v=new();v.Add(new(){run=run,i=i});}
                }
            }
        }
        Vector3 FitRoadRailPoint(Vector3 p,Vector2 origin)
        {
            if(p.y<-.3f||p.y>.65f)return p;
            var world=RailXZ(p)+origin;if(!railShoulders.TryGetValue(ShoulderBin(world),out var near))return p;
            Vector2 correction=default;float best=float.PositiveInfinity;
            foreach(var seg in near)
            {
                var a=seg.run.rows[seg.i];var b=seg.run.rows[seg.i+1];var v=b.p-a.p;
                float t=Mathf.Clamp01(Vector2.Dot(world-a.p,v)/Mathf.Max(v.sqrMagnitude,1e-8f));
                var diff=world-(a.p+v*t);float d=diff.sqrMagnitude;if(d>=best)continue;
                var n=Vector2.Lerp(a.n,b.n,t).normalized;float lat=Vector2.Dot(diff,n);
                if(lat< -seg.run.span||lat>5||Mathf.Abs(diff.x*n.y-diff.y*n.x)>2)continue;
                float weight=lat<0?1+lat/seg.run.span:1-Mathf.SmoothStep(0,1,(lat-1.6f)/3.4f);
                correction=n*(weight*Mathf.Lerp(a.demand,b.demand,t));best=d;
            }
            return p-new Vector3(correction.x,0,correction.y);
        }
        void FitRoute10RailShoulder(string label,MeshBuffer mesh)
        {
            if(label!="Дорожное полотно"&&label!="Разметка"&&label!="Логовое · двойная осевая"&&label!="Бордюры"&&
                label!="Тротуары и дорожки"&&label!="Трамвай №10 · примыкания тротуаров")return;
            if(railShoulders==null)PrepareRailShoulders();
            if(railShoulders.Count==0)return;
            var origin=RailXZ(CityData.Origin(Cell));var cache=new Dictionary<Vector3,Vector3>();
            Vector3 Fit(Vector3 p){if(!cache.TryGetValue(p,out var q))cache[p]=q=FitRoadRailPoint(p,origin);return q;}
            for(int i=0;i<mesh.Vertices.Count;i++)mesh.Vertices[i]=Fit(mesh.Vertices[i]);
#if UNITY_EDITOR
            foreach(var f in mesh.faces)for(int j=0;j<f.corners.Length;j++)f.corners[j]=Fit(f.corners[j]);
#endif
        }
    }
}
