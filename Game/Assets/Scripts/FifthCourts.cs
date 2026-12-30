using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Survey coordinates on the 596 × 1490 district plan. Only the owning
        // chunk builds each feature, including features spanning a cell edge.
        private void BuildFifthCourts(Material[] materials, bool collision)
        {
            if (Cell.x != 0 || Cell.y < 0 || Cell.y > 1) return;
            Vector3 origin = CityData.Origin(Cell);
            Vector3 Point(float x, float y, float elevation = 0) =>
                new Vector3(683 + .66f*x - .373f*y, GroundHeight + elevation,
                            1481 - .317f*x - .636f*y) - origin;
            bool Own(float x, float y) => CityData.CellAt(Point(x,y) + origin) == Cell;

            var paved = new MeshBuffer();
            var gravel = new MeshBuffer();
            var bays = new MeshBuffer();
            var sport = new MeshBuffer();
            var lawn = new MeshBuffer();
            var rubber = new MeshBuffer();
            var steel = new MeshBuffer();
            var enamel = new MeshBuffer();
            var pickets = new MeshBuffer();
            var paint = new MeshBuffer();

            void Pad(MeshBuffer batch, float x, float y, float width, float depth, float level)
            {
                if (!Own(x,y)) return;
                float a = x-width/2, b = x+width/2, c = y-depth/2, d = y+depth/2;
                batch.Quad(Point(a,c,level), Point(b,c,level), Point(b,d,level), Point(a,d,level), true);
            }

            // Widths in metres. The new surfaces sit above terrain, below the
            // existing carriageways. Parking edges follow the driveway centreline.
            void Ribbon(MeshBuffer batch, float width, float z, params int[] path)
            {
                if (!Own(path[0], path[1])) return;
                Vector3 p = Point(path[0],path[1],z), side = default;
                for (int i = 2; i < path.Length; i += 2)
                {
                    Vector3 q = Point(path[i],path[i+1],z);
                    Vector3 normal = Vector3.Cross(Vector3.up, (q-p).normalized);
                    if (i == 2) side = normal*(width/2);
                    Vector3 next = normal*(width/2);
                    if (i+3 < path.Length)
                    {
                        Vector3 r = Point(path[i+2],path[i+3],z);
                        var bisector = (normal + Vector3.Cross(Vector3.up,(r-q).normalized)).normalized;
                        next = bisector*(width/2/Mathf.Max(.55f,Vector3.Dot(bisector,normal)));
                    }
                    batch.Quad(p-side,p+side,q+next,q-next,true);
                    p = q;
                    side = next;
                }
            }

            // Projected yards. Parking aisles remain open, without static cars.
            Ribbon(bays,5.3f,.059f, 122,511,128,672);
            Ribbon(bays,5.1f,.059f, 324,575,325,610);
            Ribbon(bays,5.2f,.059f, 327,638,329,691);
            Ribbon(bays,4.8f,.059f, 251,510,318,512);
            Ribbon(bays,5.1f,.059f, 130,772,134,889);
            Ribbon(bays,5.2f,.059f, 171,776,175,901);
            Ribbon(bays,5.1f,.059f, 139,985,142,1104);
            Ribbon(bays,5.2f,.059f, 179,987,182,1123);
            Ribbon(bays,5.3f,.059f, 249,1064,333,1065);
            Ribbon(bays,5.2f,.059f, 341,1004,345,1056);
            Ribbon(bays,5.1f,.059f, 337,1083,341,1169);
            Ribbon(bays,5.3f,.059f, 401,1087,405,1178);
            Ribbon(bays,5.1f,.059f, 156,1215,159,1275);
            Ribbon(bays,5.3f,.059f, 161,1283,222,1285);
            Ribbon(bays,5.2f,.059f, 240,1205,241,1281);
            Ribbon(bays,5.3f,.059f, 311,1288,345,1289);
            Ribbon(bays,5.1f,.059f, 346,1240,349,1277);
            Ribbon(bays,5.2f,.059f, 346,189,348,288);
            Ribbon(bays,5.2f,.059f, 350,334,351,413);

            Ribbon(paved,1.8f,.042f, 120,575,163,576,170,617,225,620);
            Ribbon(gravel,1.3f,.028f, 123,672,170,637,171,617);
            Ribbon(gravel,1.2f,.028f, 165,713,170,637,222,612);
            Ribbon(paved,1.8f,.043f, 163,617,163,555);
            Ribbon(paved,1.7f,.042f, 129,874,180,878);
            Ribbon(gravel,1.4f,.028f, 150,763,153,875,143,922);
            Ribbon(paved,1.9f,.042f, 136,1091,187,1092,190,1103,229,1104,243,1069);
            Ribbon(gravel,1.1f,.028f, 164,976,162,1090,174,1138);
            Ribbon(gravel,1.2f,.028f, 146,1203,177,1229,234,1287);
            Ribbon(paved,1.6f,.042f, 150,1266,176,1231,183,1181);
            Ribbon(gravel,1.4f,.028f, 235,1253,283,1234,350,1202);
            Ribbon(paved,2.4f,.042f, 350,1194,351,1215);
            Ribbon(paved,2.1f,.042f, 218,165,219,376,205,388);
            Ribbon(paved,2.1f,.043f, 217,365,293,366,342,334);
            Ribbon(paved,2.5f,.042f, 222,711,225,894,240,924,250,958);
            Ribbon(paved,2.6f,.043f, 228,901,318,921,386,922);
            Ribbon(paved,3.8f,.042f, 354,848,402,848);
            Pad(paved,369,848,28,34,.047f);
            Pad(gravel,385,848,13,48,.032f);

            // Entrance aprons along the avenue, the school of arts and 48A.
            Ribbon(paved,3.8f,.046f, 88,395,90,453,89,463,69,463);
            Ribbon(paved,4.2f,.047f, 67,450,93,451);
            Ribbon(paved,3,.046f, 82,517,87,677);
            Ribbon(paved,3,.046f, 90,766,94,891);
            Ribbon(paved,2,.046f, 101,984,107,1103);
            Ribbon(paved,2,.046f, 108,1196,112,1288);
            Ribbon(paved,3.6f,.046f, 79,720,90,720);
            Ribbon(paved,3.6f,.046f, 86,936,101,936);
            Ribbon(paved,3.4f,.046f, 92,1144,109,1144);
            Ribbon(paved,3.8f,.046f, 299,464,299,482);
            Ribbon(paved,3.2f,.046f, 312,523,312,502);
            Ribbon(paved,2,.046f, 279,89,333,161);
            Ribbon(paved,2,.047f, 333,89,279,161);
            Ribbon(paved,3.4f,.046f, 110,263,83,263,71,263);
            Ribbon(paved,2.1f,.046f, 110,210,116,324);
            // Through access from Shakhterov to the inner parking court.
            Ribbon(bays,4.8f,.066f, 118,498,178,500,219,501,240,502);
            Ribbon(bays,5.1f,.067f, 141,502,141,552,157,562,184,561);
            Ribbon(bays,4.7f,.066f, 203,386,233,381,267,381,268,399,341,404);
            Ribbon(bays,4.6f,.066f, 330,701,332,717,333,768,388,768,395,765);
            Ribbon(paved,2.3f,.048f, 216,710,216,750,229,751,240,777);

            // Rounded athletics track, expressed as concentric quarter arcs
            // joined by straight tangents. The north track has no flat ends.
            void Track(float x,float y,float w,float h,float radius,float thickness,MeshBuffer batch)
            {
                if (!Own(x,y)) return;
                Vector3 prevA = default, prevB = default;
                for (int corner = 0; corner <= 4; corner++)
                {
                    float cx = x + (corner%4 == 0 || corner%4 == 3 ? 1 : -1)*(w/2-radius);
                    float cy = y + (corner%4 < 2 ? 1 : -1)*(h/2-radius);
                    for (int i = 0; i <= (corner==4 ? 0 : 12); i++)
                    {
                        float angle = (corner%4 + i/12f)*Mathf.PI/2;
                        float dx = Mathf.Cos(angle), dy = Mathf.Sin(angle);
                        Vector3 a = Point(cx+dx*radius,cy+dy*radius,.049f);
                        Vector3 b = Point(cx+dx*(radius-thickness),cy+dy*(radius-thickness),.049f);
                        if ((i>0 || corner>0) && (prevA-a).sqrMagnitude>.0001f)
                        {
                            batch.Quad(prevA,a,b,prevB,true);
                            Vector3 drop = .025f*Vector3.up;
                            lawn.Triangle(Point(x,y,.024f),prevB-drop,b-drop,true);
                        }
                        prevA = a;
                        prevB = b;
                    }
                }
            }
            Track(269,286,86,176,43,4,gravel);
            Pad(rubber,269,226,39,23,.036f);
            Track(292,1020,87,77,22,5,paved);
            Pad(sport,292,1008,68,39,.033f);
            Pad(rubber,292,1038,48,21,.034f);
            Ribbon(paved,2.5f,.044f, 227,1049,250,1050,272,1056);
            Ribbon(paved,2.5f,.045f, 241,923,240,977,257,992);
            Ribbon(paved,1.9f,.045f, 329,922,329,966,318,986);
            Pad(rubber,178,1231,18,18,.035f);
            Pad(rubber,296,685,16,12,.035f);
            Pad(sport,322,1128,20,45,.034f);
            Pad(sport,265,599,16,20,.034f);

            // Faded linework follows the long axis of each hard court.
            void Court(float x,float y,float w,float h)
            {
                if (!Own(x,y)) return;
                Vector3 C(float u,float v) => Point(x+u,y+v,.053f);
                void Mark(float ax,float ay,float bx,float by)
                {
                    Vector3 a = C(ax,ay), b = C(bx,by);
                    Vector3 side = .046f*Vector3.Cross(Vector3.up,(b-a).normalized);
                    paint.Quad(a-side,b-side,b+side,a+side,true);
                }
                float half = w/2, edge = h/2;
                Mark(0,-edge,0,edge);
                for (int i=0; i<32; i++)
                {
                    float a = i*Mathf.PI/16, b = (i+1)*Mathf.PI/16;
                    Mark(2.4f*Mathf.Cos(a),2.4f*Mathf.Sin(a),
                         2.4f*Mathf.Cos(b),2.4f*Mathf.Sin(b));
                }
                for (int sign=-1; sign<=1; sign+=2)
                {
                    float end = sign*half, key = sign*(half-6);
                    Mark(-half,sign*edge,half,sign*edge);
                    Mark(end,-edge,end,edge);
                    Mark(end,-3,key,-3);
                    Mark(end,3,key,3);
                    Mark(key,-3,key,3);
                }
            }
            Court(269,226,35,19);
            Court(292,1038,44,18);

            // Square hollow-section rails with opaque posts. Leave pedestrian
            // openings at the paths and a wide access on Institutskaya.
            void Bar(MeshBuffer batch,Vector3 a,Vector3 b,float width,float height)
            {
                var off = Vector3.Cross(Vector3.up,(b-a).normalized)*(width*.5f);
                var rise = Vector3.up*height;
                Vector3 p = a-off, q = b-off, r = b+off, s = a+off;
                batch.Quad(p+rise,q+rise,r+rise,s+rise,true);
                batch.Quad(p,s,r,q);
                batch.Quad(p,q,q+rise,p+rise);
                batch.Quad(q,r,r+rise,q+rise);
                batch.Quad(r,s,s+rise,r+rise);
                batch.Quad(s,p,p+rise,s+rise);
            }
            void Fence(int x,int y,int u,int v)
            {
                if (!Own(x,y)) return;
                Vector3 a = Point(x,y), b = Point(u,v);
                int count = Mathf.CeilToInt((b-a).magnitude/2.7f);
                var d = (b-a).normalized;
                for (int i = 0; i <= count; i++)
                {
                    var p = Vector3.Lerp(a,b,(float)i/count);
                    Bar(enamel,p-d*.07f,p+d*.07f,.14f,1.65f);
                }
                // Rails provide the continuous collision. Narrow infill bars
                // have no individual colliders.
                for (int i=1; i<count*9; i++)
                {
                    if (i%9==0) continue;
                    var p = Vector3.Lerp(a,b,(float)i/(count*9)) + Vector3.up*.16f;
                    Bar(pickets,p-d*.017f,p+d*.017f,.034f,1.35f);
                }
                for (int i=0;i<3;i++)
                {
                    var lift = Vector3.up*(.15f+.61f*i);
                    Bar(steel,a+lift,b+lift,.055f,.065f);
                }
            }
            Fence(232,777,382,781);
            Fence(382,781,385,836);
            Fence(386,860,386,917);
            Fence(232,777,235,893);

            AddMesh("Дворовые дорожки",paved,materials[2],false,tint:new Color(.74f,.72f,.68f),groundLayer:CityGroundClearance.Layer.Walks);
            AddMesh("Парковочные карманы",bays,materials[3],false,tint:new Color(.52f,.51f,.50f),groundLayer:CityGroundClearance.Layer.Roads);
            AddMesh("Грунтовые дорожки",gravel,materials[2],false,tint:new Color(.66f,.55f,.42f),groundLayer:CityGroundClearance.Layer.Walks);
            AddMesh("Спортивный газон",lawn,materials[2],false,tint:new Color(.32f,.46f,.23f),groundLayer:CityGroundClearance.Layer.Paint);
            AddMesh("Песчаные площадки",sport,materials[2],false,tint:new Color(.73f,.57f,.43f),groundLayer:CityGroundClearance.Layer.Paint);
            AddMesh("Покрытие площадок",rubber,materials[3],false,tint:new Color(.43f,.27f,.26f),groundLayer:CityGroundClearance.Layer.Paint);
            AddMesh("Линии площадок",paint,materials[4],false,tint:new Color(.87f,.84f,.77f),groundLayer:CityGroundClearance.Layer.Markings);
            AddMesh("Ограда школы №24",steel,materials[4],collision,tint:new Color(.21f,.25f,.28f));
            AddMesh("Прутья ограды",pickets,materials[4],false,tint:new Color(.24f,.28f,.30f));
            AddMesh("Стойки ограды",enamel,materials[2],collision,tint:new Color(.87f,.85f,.79f));
        }
    }
}
