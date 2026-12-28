// Local correction to the explicitly authored joined four-lane Logovoye highway.
// Source centerlines: OpenStreetMap contributors (ODbL). No road axis/width or true landscaped island is changed.
using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        private readonly struct R10JoinedSection
        {
            public readonly Vector2 a,b;
            public R10JoinedSection(Vector2 a,Vector2 b){this.a=a;this.b=b;}
        }
        // BEGIN GENERATED JOINED HIGHWAY SECTIONS
        static readonly R10JoinedSection[] R10JoinedSections={
            new(new Vector2(-1410.74772f,-1150.32831f),new Vector2(-1407.64533f,-1158.36047f)),
            new(new Vector2(-1409.87184f,-1149.85923f),new Vector2(-1406.72549f,-1158.00518f)),
            new(new Vector2(-1408.99595f,-1149.39015f),new Vector2(-1405.80565f,-1157.64990f)),
            new(new Vector2(-1408.12006f,-1148.92107f),new Vector2(-1404.88581f,-1157.29461f)),
            new(new Vector2(-1407.24418f,-1148.45199f),new Vector2(-1403.96597f,-1156.93933f)),
            new(new Vector2(-1406.36829f,-1147.98291f),new Vector2(-1403.04614f,-1156.58404f)),
            new(new Vector2(-1405.49241f,-1147.51383f),new Vector2(-1402.12630f,-1156.22876f)),
            new(new Vector2(-1404.61652f,-1147.04475f),new Vector2(-1401.20646f,-1155.87347f)),
            new(new Vector2(-1403.74063f,-1146.57567f),new Vector2(-1400.28662f,-1155.51819f)),
            new(new Vector2(-1402.86475f,-1146.10659f),new Vector2(-1399.36678f,-1155.16291f)),
            new(new Vector2(-1401.98886f,-1145.63752f),new Vector2(-1398.44694f,-1154.80762f)),
            new(new Vector2(-1401.11297f,-1145.16844f),new Vector2(-1397.52710f,-1154.45234f)),
            new(new Vector2(-1400.23709f,-1144.69936f),new Vector2(-1396.60726f,-1154.09705f)),
            new(new Vector2(-1399.36120f,-1144.23028f),new Vector2(-1395.68742f,-1153.74177f)),
            new(new Vector2(-1398.48532f,-1143.76120f),new Vector2(-1394.76758f,-1153.38648f)),
            new(new Vector2(-1397.60943f,-1143.29212f),new Vector2(-1393.86080f,-1153.03658f)),
            new(new Vector2(-1396.73354f,-1142.82304f),new Vector2(-1392.94064f,-1152.68260f)),
            new(new Vector2(-1395.86245f,-1142.35658f),new Vector2(-1392.02553f,-1152.33056f)),
            new(new Vector2(-1394.99615f,-1141.89275f),new Vector2(-1391.11548f,-1151.98047f)),
            new(new Vector2(-1394.12985f,-1141.42892f),new Vector2(-1390.20542f,-1151.63038f)),
            new(new Vector2(-1393.26355f,-1140.96508f),new Vector2(-1389.29536f,-1151.28028f)),
            new(new Vector2(-1392.39725f,-1140.50125f),new Vector2(-1388.38531f,-1150.93019f)),
            new(new Vector2(-1391.53095f,-1140.03742f),new Vector2(-1387.47525f,-1150.58010f)),
            new(new Vector2(-1390.67140f,-1139.55577f),new Vector2(-1386.56511f,-1150.22997f)),
            new(new Vector2(-1389.81859f,-1139.05631f),new Vector2(-1385.65487f,-1149.87981f)),
            new(new Vector2(-1388.96578f,-1138.55685f),new Vector2(-1384.74462f,-1149.52965f)),
            new(new Vector2(-1388.11298f,-1138.05739f),new Vector2(-1381.19600f,-1147.51084f)),
            new(new Vector2(-1387.26017f,-1137.55793f),new Vector2(-1380.40253f,-1146.93028f)),
            new(new Vector2(-1386.40736f,-1137.05847f),new Vector2(-1379.60907f,-1146.34971f)),
            new(new Vector2(-1385.55456f,-1136.55901f),new Vector2(-1378.81561f,-1145.76914f)),
            new(new Vector2(-1384.70175f,-1136.05955f),new Vector2(-1378.02215f,-1145.18858f)),
            new(new Vector2(-1383.84894f,-1135.56009f),new Vector2(-1375.49475f,-1142.92559f)),
            new(new Vector2(-1382.99614f,-1135.06063f),new Vector2(-1374.87401f,-1142.22153f)),
            new(new Vector2(-1382.14333f,-1134.56117f),new Vector2(-1374.25327f,-1141.51747f)),
            new(new Vector2(-1381.29052f,-1134.06171f),new Vector2(-1373.63253f,-1140.81340f)),
            new(new Vector2(-1380.43772f,-1133.56225f),new Vector2(-1373.01179f,-1140.10934f)),
            new(new Vector2(-1379.58491f,-1133.06279f),new Vector2(-1372.39105f,-1139.40528f)),
            new(new Vector2(-1378.73210f,-1132.56333f),new Vector2(-1371.77031f,-1138.70121f)),
            new(new Vector2(-1377.95135f,-1131.97365f),new Vector2(-1371.13633f,-1137.98213f)),
            new(new Vector2(-1377.24265f,-1131.29374f),new Vector2(-1370.22696f,-1136.92035f)),
            new(new Vector2(-1376.53395f,-1130.61383f),new Vector2(-1369.61771f,-1136.16068f)),
            new(new Vector2(-1375.82525f,-1129.93392f),new Vector2(-1369.00846f,-1135.40102f)),
            new(new Vector2(-1375.11655f,-1129.25402f),new Vector2(-1368.39920f,-1134.64135f)),
        };
        static readonly R10FilletGuard[] R10JoinedGuards={
            new R10FilletGuard("1345969666048",9.00f,false,-1391.09780f,-1139.80550f),
            new R10FilletGuard("107685215232",9.00f,false,-1391.09780f,-1139.80550f),
            new R10FilletGuard("1345969668096",9.00f,false,-1383.07980f,-1148.88920f),
            new R10FilletGuard("87082829824",9.00f,false,-1383.07980f,-1148.88920f),
            new R10FilletGuard("192223431680",8.00f,false,-1394.07610f,-1153.11940f),
        };
        // END GENERATED JOINED HIGHWAY SECTIONS
        public int Route10JoinedHighwayFillPatches{get;private set;}
        public float Route10JoinedHighwayFillArea{get;private set;}
        readonly List<R10FTri> route10JoinedCentreCorridor=new();

        bool Route10JoinedCenterAllowed(Vector3 point)
        {
            if(Route10JoinedHighwayFillPatches==0)return false;
            foreach(var t in route10JoinedCentreCorridor)if(R10FDistance(point,t,.12f))return true;
            return false;
        }
        void BuildRoute10JoinedHighway(MeshBuffer streets,MeshBuffer sidewalks)
        {
            Route10JoinedHighwayFillPatches=0;
            Route10JoinedHighwayFillArea=0;
            route10JoinedCentreCorridor.Clear();
            if(Cell!=new Vector2Int(-2,-2)||!R10Active())return;
            foreach(var g in R10JoinedGuards)
            {
                if(!R10FGuard(g)||LogovoeEdited(g.id))return;
                var r=Roads.Find(x=>x.Id==g.id);
                if(r==null||r.Kind<2)return;
            }
            // Only the four exact ways that CityLogovoeRoad already declares a joined roadway.
            for(int i=0;i<4;i++)if(!LogovoeSelected(Roads.Find(x=>x.Id==R10JoinedGuards[i].id)))return;
            var origin=CityData.Origin(Cell);
            Vector3 P(Vector2 p)=>new Vector3(p.x-origin.x,.075f,p.y-origin.z);
            var proposed=new List<R10FTri>();
            for(int i=1;i<R10JoinedSections.Length;i++)
            {
                var old=R10JoinedSections[i-1];var now=R10JoinedSections[i];
                var a=P(old.a);var b=P(old.b);var c=P(now.b);var d=P(now.a);
                // Both carriageways have native 9 m widths. Limit this operation to the
                // enclosed 41.5 m taper and never extend across a separate median.
                if((a-b).sqrMagnitude>13*13||(c-d).sqrMagnitude>13*13||(d-a).sqrMagnitude>4*4||(c-b).sqrMagnitude>5*5)return;
                proposed.Add(new R10FTri(a,b,c));proposed.Add(new R10FTri(a,c,d));
            }
            var ash=new R10FGrid();ash.Add(streets);
            var fixedProps=new List<Vector3>();
            if(overrides)
                foreach(var p in overrides.props)
                    if(R10FObstacleKind(p.kind)&&CityData.CellAt(p.position)==Cell&&Mathf.Abs(p.position.y)<.45f)fixedProps.Add(p.position-origin);
            foreach(var p in Fixtures)
                if(p.Key&&R10FObstacleKind(p.Value)&&Mathf.Abs(p.Key.position.y)<.45f)fixedProps.Add(p.Key.position-origin);
            var pieces=new List<R10FTri>();float area=0;
            foreach(var t in proposed)
            {
                foreach(var poly in R10FMissing(new List<Vector3>{t.a,t.b,t.c},ash.Query(t)))
                for(int j=1;j+1<poly.Count;j++)
                {
                    var q=new R10FTri(poly[0],poly[j],poly[j+1]);
                    float sq=Mathf.Abs(R10FCross(q.a,q.b,q.c))*.5f;
                    if(sq<.00001f)continue;
                    foreach(var p in fixedProps)if(R10FDistance(p,q,.32f))return;
                    pieces.Add(q);area+=sq;
                    ash.Add(q);
                }
            }
            // A broad fill would indicate altered geometry, not the source-derived narrow slit.
            if(area<.025f||area>120f)return;
            var filled=new R10FGrid();
#if UNITY_EDITOR
            var owner=Roads.Find(r=>r.Id==R10JoinedGuards[0].id);
#endif
            foreach(var q in pieces)
            {
#if UNITY_EDITOR
                int first=streets.Triangles.Count/3;
#endif
                streets.Triangle(q.a,q.b,q.c,true);
#if UNITY_EDITOR
                if(!Application.isPlaying&&owner!=null&&streets.Triangles.Count/3>first)
                    streets.faces.Add((first,streets.Triangles.Count/3,owner,new[]{q.a,q.b,q.c}));
#endif
                filled.Add(q);
            }
            // Precisely remove the orphan stock sidewalk exposed by the bogus grass slit, not the
            // outside footways or the real Suvorova U-shaped driveway island.
            R10FTrimWalks(sidewalks,filled);
            route10JoinedCentreCorridor.AddRange(proposed);
            Route10JoinedHighwayFillPatches=1;
            Route10JoinedHighwayFillArea=area;
        }
    }
}
