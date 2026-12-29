using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Satellite-referenced shared yards between Мамонтова / Шахтёров / Авроры.
    // Original KMC centre-lines remain editable and keep their identities. This
    // optional surface stage replaces only verified strips; source road edits,
    // new intersecting custom roads or moved site footprints disable the stage.
    public sealed partial class CityChunk
    {
        public const string AuroraCourtsPreference="Panos.AuroraCourts.Enabled";
        private const string AuroraCourtsRoot="Авроры · дворы и проезды";
        private static readonly string[] AuroraHouseIds={"194199482368","89918309376","89918219264","89918242816","89918227456","89918233600","89918318592","194199488512","369652520960","89918220288"};
        private sealed class AuroraRoad
        {
            public readonly string id;public readonly Vector2Int cell;public readonly float width;public readonly byte kind;
            public readonly Vector2[] exact;public readonly Vector3[][] outside;
            public AuroraRoad(string id,int x,int z,float width,byte kind,Vector2[] points,Vector3[][] parts)
            { this.id=id;cell=new Vector2Int(x,z);this.width=width;this.kind=kind;exact=points;outside=parts; }
        }
        private readonly struct AuroraTree
        {
            public readonly Vector2Int cell;public readonly Vector3 position;public readonly float yaw,height;public readonly int kind;
            public AuroraTree(int cx,int cz,float x,float z,float yaw,float height,int kind)
            {cell=new Vector2Int(cx,cz);position=new Vector3(x,.025f,z);this.yaw=yaw;this.height=height;this.kind=kind;}
        }
        private static readonly AuroraRoad[] AuroraRoads={
            new("194385459200",0,1,3.50000f,1,new Vector2[]{new Vector2(711.08844f,848.86993f),new Vector2(707.33447f,841.28534f),new Vector2(703.58057f,833.70074f),new Vector2(699.82660f,826.11615f),new Vector2(701.29150f,816.47211f),new Vector2(702.75641f,806.82806f),new Vector2(704.22131f,797.18408f)},new Vector3[][]{}),
            new("194385473536",0,1,3.50000f,1,new Vector2[]{new Vector2(975.99011f,1024.00000f),new Vector2(971.43976f,1015.53552f),new Vector2(966.88940f,1007.07098f),new Vector2(962.33905f,998.60651f),new Vector2(957.89270f,990.33630f),new Vector2(953.44635f,982.06616f),new Vector2(949.00000f,973.79602f),new Vector2(944.55365f,965.52588f),new Vector2(940.10736f,957.25574f),new Vector2(935.66101f,948.98560f),new Vector2(931.21466f,940.71545f),new Vector2(926.76831f,932.44531f),new Vector2(922.32196f,924.17517f),new Vector2(917.87561f,915.90497f),new Vector2(913.42926f,907.63483f),new Vector2(908.98291f,899.36469f)},new Vector3[][]{new Vector3[]{new Vector3(975.99018f,0,1024.00015f),new Vector3(971.43983f,0,1015.53567f),new Vector3(966.88947f,0,1007.07112f),new Vector3(962.33912f,0,998.60665f),new Vector3(957.89276f,0,990.33644f),new Vector3(953.44641f,0,982.06629f),new Vector3(949.00006f,0,973.79615f),new Vector3(944.55371f,0,965.52600f),new Vector3(940.10742f,0,957.25586f),new Vector3(935.66106f,0,948.98572f),new Vector3(931.21471f,0,940.71556f),new Vector3(926.76836f,0,932.44542f),new Vector3(922.32201f,0,924.17527f),new Vector3(920.67194f,0,921.10614f)}}),
            new("194385475584",0,1,3.50000f,1,new Vector2[]{new Vector2(838.88263f,771.19086f),new Vector2(843.10980f,778.76801f),new Vector2(847.33691f,786.34521f),new Vector2(851.56403f,793.92236f),new Vector2(855.79120f,801.49957f),new Vector2(860.01831f,809.07678f),new Vector2(864.24548f,816.65393f),new Vector2(868.71924f,824.92499f),new Vector2(873.19293f,833.19611f),new Vector2(877.66669f,841.46716f),new Vector2(882.14044f,849.73822f),new Vector2(886.61420f,858.00934f),new Vector2(891.08795f,866.28040f),new Vector2(895.56171f,874.55145f),new Vector2(900.03540f,882.82257f),new Vector2(904.50916f,891.09363f),new Vector2(908.98291f,899.36469f)},new Vector3[][]{}),
            new("194385477632",0,1,3.50000f,1,new Vector2[]{new Vector2(888.49536f,964.83197f),new Vector2(884.87634f,958.39026f),new Vector2(881.25726f,951.94855f),new Vector2(877.63824f,945.50684f),new Vector2(880.42841f,936.74597f),new Vector2(883.21857f,927.98505f),new Vector2(886.00873f,919.22418f),new Vector2(888.79889f,910.46332f),new Vector2(895.52692f,906.76379f),new Vector2(902.25488f,903.06421f),new Vector2(908.98291f,899.36469f)},new Vector3[][]{new Vector3[]{new Vector3(888.49539f,0,964.83209f),new Vector3(886.43638f,0,961.16713f)},new Vector3[]{new Vector3(877.96592f,0,944.47815f),new Vector3(878.61046f,0,942.45435f)}}),
            new("194385479680",0,1,3.50000f,1,new Vector2[]{new Vector2(843.64471f,1024.00000f),new Vector2(851.32898f,1019.93927f),new Vector2(859.01324f,1015.87848f),new Vector2(866.69751f,1011.81775f),new Vector2(874.38171f,1007.75696f),new Vector2(881.43854f,1011.55298f),new Vector2(888.49536f,1015.34900f),new Vector2(893.21136f,1024.00000f)},new Vector3[][]{new Vector3[]{new Vector3(881.44218f,0,1011.55507f),new Vector3(888.49539f,0,1015.34915f),new Vector3(893.21139f,0,1024.00015f)}}),
            new("194385480704",0,1,3.50000f,1,new Vector2[]{new Vector2(874.38171f,1007.75696f),new Vector2(869.51068f,999.08636f),new Vector2(864.63959f,990.41577f),new Vector2(859.76855f,981.74518f),new Vector2(854.89752f,973.07465f),new Vector2(850.02643f,964.40405f),new Vector2(845.15540f,955.73346f),new Vector2(840.28430f,947.06287f),new Vector2(835.41327f,938.39227f),new Vector2(830.54218f,929.72168f),new Vector2(826.20227f,921.60522f),new Vector2(821.86237f,913.48871f),new Vector2(817.52246f,905.37225f),new Vector2(813.18256f,897.25580f),new Vector2(808.84265f,889.13934f),new Vector2(804.50281f,881.02289f),new Vector2(800.16290f,872.90643f),new Vector2(795.82300f,864.78992f),new Vector2(791.48309f,856.67346f),new Vector2(793.98712f,848.65399f),new Vector2(796.49115f,840.63446f),new Vector2(798.99518f,832.61499f),new Vector2(801.49921f,824.59552f),new Vector2(804.00323f,816.57599f),new Vector2(811.59119f,819.19482f),new Vector2(819.17920f,821.81360f),new Vector2(826.76715f,824.43243f),new Vector2(834.35516f,827.05121f),new Vector2(840.79858f,827.21820f),new Vector2(848.61426f,823.69678f),new Vector2(856.42987f,820.17535f),new Vector2(864.24548f,816.65393f),new Vector2(872.12640f,812.06757f),new Vector2(880.00739f,807.48114f),new Vector2(887.88837f,802.89478f)},new Vector3[][]{new Vector3[]{new Vector3(871.67585f,0,812.32984f),new Vector3(872.12642f,0,812.06762f),new Vector3(880.00742f,0,807.48119f),new Vector3(887.88840f,0,802.89482f)}}),
            new("194385483776",0,1,3.50000f,1,new Vector2[]{new Vector2(770.80072f,1024.00000f),new Vector2(766.55865f,1016.00330f),new Vector2(762.31653f,1008.00653f),new Vector2(758.07446f,1000.00983f),new Vector2(753.83234f,992.01312f),new Vector2(749.59027f,984.01636f),new Vector2(745.34814f,976.01965f),new Vector2(753.86755f,971.38983f),new Vector2(762.38696f,966.76007f),new Vector2(770.90637f,962.13025f),new Vector2(779.42578f,957.50043f),new Vector2(787.94519f,952.87067f),new Vector2(796.46460f,948.24084f),new Vector2(804.98401f,943.61108f),new Vector2(813.50336f,938.98126f),new Vector2(822.02277f,934.35144f),new Vector2(830.54218f,929.72168f)},new Vector3[][]{}),
            new("428985722880",0,1,3.50000f,1,new Vector2[]{new Vector2(800.46851f,718.91498f),new Vector2(801.41492f,726.80756f),new Vector2(802.36127f,734.70013f),new Vector2(803.30768f,742.59271f)},new Vector3[][]{new Vector3[]{new Vector3(800.46850f,0,718.91498f),new Vector3(801.41491f,0,726.80757f),new Vector3(801.55866f,0,728.00649f)}}),
            new("428985723904",0,1,3.50000f,1,new Vector2[]{new Vector2(804.00323f,816.57599f),new Vector2(806.45038f,811.17145f),new Vector2(808.89746f,805.76685f),new Vector2(813.06665f,797.11725f),new Vector2(817.23584f,788.46771f),new Vector2(821.40503f,779.81818f),new Vector2(830.14380f,775.50452f),new Vector2(838.88263f,771.19086f)},new Vector3[][]{}),
            new("428985850880",0,1,3.50000f,1,new Vector2[]{new Vector2(803.30768f,742.59271f),new Vector2(794.84235f,746.85352f),new Vector2(786.37701f,751.11426f),new Vector2(777.91168f,755.37506f),new Vector2(769.44629f,759.63580f)},new Vector3[][]{}),
            new("470558678016",0,1,3.50000f,1,new Vector2[]{new Vector2(808.89746f,805.76685f),new Vector2(800.37207f,803.46252f),new Vector2(791.84668f,801.15820f),new Vector2(783.32123f,798.85388f),new Vector2(774.79584f,796.54956f)},new Vector3[][]{}),
            new("1240276422656",0,1,3.50000f,1,new Vector2[]{new Vector2(628.60712f,855.96100f),new Vector2(633.97559f,853.26154f),new Vector2(639.34412f,850.56201f)},new Vector3[][]{new Vector3[]{new Vector3(628.60703f,0,855.96107f),new Vector3(633.97550f,0,853.26161f),new Vector3(634.15155f,0,853.17308f)}}),
            new("1240276500480",0,1,3.50000f,1,new Vector2[]{new Vector2(745.34814f,976.01965f),new Vector2(737.55402f,980.11847f),new Vector2(729.75995f,984.21722f),new Vector2(721.96582f,988.31604f),new Vector2(714.17169f,992.41486f),new Vector2(706.37756f,996.51367f)},new Vector3[][]{new Vector3[]{new Vector3(709.20971f,0,995.02440f),new Vector3(706.37750f,0,996.51381f)}}),
            new("1363121981440",0,1,3.50000f,1,new Vector2[]{new Vector2(803.30768f,742.59271f),new Vector2(806.92712f,750.03784f),new Vector2(810.54663f,757.48291f),new Vector2(814.16608f,764.92798f),new Vector2(817.78552f,772.37305f),new Vector2(821.40503f,779.81818f)},new Vector3[][]{}),
            new("1363121983488",0,1,3.50000f,1,new Vector2[]{new Vector2(656.42969f,797.25085f),new Vector2(660.06348f,803.72229f),new Vector2(663.69733f,810.19366f),new Vector2(667.33112f,816.66504f),new Vector2(674.70917f,812.76886f),new Vector2(682.08716f,808.87268f),new Vector2(689.46521f,804.97644f),new Vector2(696.84326f,801.08026f),new Vector2(704.22131f,797.18408f),new Vector2(712.51495f,792.80695f),new Vector2(720.80865f,788.42987f),new Vector2(729.10229f,784.05273f),new Vector2(737.39594f,779.67566f),new Vector2(745.68964f,775.29858f),new Vector2(742.10010f,768.34106f),new Vector2(738.51056f,761.38354f),new Vector2(734.92102f,754.42609f)},new Vector3[][]{new Vector3[]{new Vector3(656.42961f,0,797.25089f),new Vector3(658.35909f,0,800.68711f)},new Vector3[]{new Vector3(737.94746f,0,760.29221f),new Vector3(734.92098f,0,754.42611f)}}),
            new("194385479680",0,2,3.50000f,1,new Vector2[]{new Vector2(748.09247f,50.56011f),new Vector2(755.66467f,46.54703f),new Vector2(763.23682f,42.53394f),new Vector2(770.80902f,38.52085f),new Vector2(778.38116f,34.50777f),new Vector2(785.95331f,30.49468f),new Vector2(793.52551f,26.48160f),new Vector2(799.86987f,23.13086f),new Vector2(806.21429f,19.78013f),new Vector2(812.55865f,16.42940f),new Vector2(818.84198f,13.10835f),new Vector2(825.12524f,9.78731f),new Vector2(831.40851f,6.46626f),new Vector2(837.52661f,3.23313f),new Vector2(843.64471f,0.00000f)},new Vector3[][]{new Vector3[]{new Vector3(748.09243f,0,50.56029f),new Vector3(751.79031f,0,48.60050f)}}),
            new("194385483776",0,2,3.50000f,1,new Vector2[]{new Vector2(772.14636f,2.53666f),new Vector2(770.80072f,0.00000f)},new Vector3[][]{}),
        };
        private static readonly AuroraTree[] AuroraTrees={
            new(0,1,698.34840f,787.23140f,51.90000f,6.79000f,0),
            new(0,1,688.97860f,790.86550f,285.10000f,5.59000f,1),
            new(0,1,648.89160f,817.94020f,77.60000f,8.20000f,0),
            new(0,1,640.42700f,823.35780f,5.20000f,8.53000f,1),
            new(0,1,628.80780f,824.76940f,122.50000f,6.92000f,1),
            new(0,1,662.73860f,889.41230f,199.20000f,8.44000f,1),
            new(0,1,665.04190f,900.57900f,284.00000f,7.93000f,1),
            new(0,1,670.02040f,910.38790f,81.10000f,8.16000f,1),
            new(0,1,678.15350f,924.20280f,96.70000f,7.52000f,2),
            new(0,1,683.13200f,934.01170f,218.80000f,6.90000f,0),
            new(0,1,688.09710f,941.58460f,221.10000f,8.68000f,0),
            new(0,1,697.62840f,964.78270f,32.50000f,8.94000f,2),
            new(0,1,701.24910f,971.91650f,55.20000f,8.46000f,1),
            new(0,1,769.67750f,823.92140f,340.90000f,6.80000f,0),
            new(0,1,763.80730f,814.56500f,12.10000f,5.97000f,0),
            new(0,1,750.37770f,812.40980f,326.10000f,6.68000f,2),
            new(0,1,739.67710f,817.84090f,328.70000f,7.74000f,2),
            new(0,1,729.41560f,821.92760f,279.90000f,5.76000f,0),
            new(0,1,728.57770f,831.32430f,353.90000f,8.30000f,2),
            new(0,1,729.97580f,840.70760f,242.40000f,6.92000f,1),
            new(0,1,725.54420f,847.44260f,223.10000f,6.03000f,0),
            new(0,1,717.95780f,850.17160f,139.00000f,8.74000f,0),
            new(0,1,711.72930f,855.57570f,247.40000f,7.14000f,0),
            new(0,1,698.73880f,852.07620f,105.40000f,5.87000f,0),
            new(0,1,693.00320f,865.08010f,134.70000f,6.03000f,0),
            new(0,1,685.48410f,878.98930f,134.50000f,6.97000f,1),
            new(0,1,806.44500f,914.03880f,178.90000f,7.44000f,1),
            new(0,1,799.29780f,915.42350f,88.00000f,8.74000f,1),
            new(0,1,779.25430f,928.96080f,52.30000f,6.41000f,0),
            new(0,1,765.86510f,933.51370f,127.70000f,5.61000f,0),
            new(0,1,755.19140f,943.41680f,273.30000f,8.67000f,0),
            new(0,1,741.34950f,947.07790f,297.40000f,5.60000f,1),
            new(0,1,728.43980f,956.99450f,290.00000f,8.12000f,1),
            new(0,1,718.61740f,959.73700f,218.20000f,7.32000f,1),
            new(0,1,698.01370f,954.49430f,91.00000f,6.96000f,1),
            new(0,1,757.73520f,771.66830f,75.60000f,8.71000f,0),
            new(0,1,761.83540f,784.16580f,353.20000f,7.11000f,1),
            new(0,1,774.98750f,814.49770f,80.30000f,6.38000f,2),
            new(0,1,775.95990f,827.46130f,142.30000f,7.68000f,1),
            new(0,1,840.42790f,764.46220f,38.30000f,8.33000f,0),
            new(0,1,827.96230f,848.16770f,300.20000f,8.82000f,2),
            new(0,1,826.67190f,856.67270f,186.60000f,8.22000f,0),
            new(0,1,831.21120f,867.82590f,59.30000f,7.52000f,0),
            new(0,1,835.27110f,873.61530f,134.40000f,7.63000f,1),
            new(0,1,841.99260f,875.81100f,291.50000f,6.98000f,1),
            new(0,1,847.27560f,861.91530f,245.60000f,6.86000f,2),
            new(0,1,856.82040f,887.34950f,157.00000f,8.59000f,1),
            new(0,1,852.40220f,896.32050f,72.30000f,8.91000f,1),
            new(0,1,850.69950f,910.64190f,210.50000f,6.91000f,0),
            new(0,1,848.06470f,918.70770f,146.70000f,7.73000f,1),
            new(0,1,848.11860f,927.65180f,349.30000f,6.96000f,1),
            new(0,1,850.42190f,938.81850f,119.80000f,5.91000f,0),
            new(0,1,813.82110f,950.66660f,347.70000f,8.02000f,2),
            new(0,1,793.32500f,963.31220f,80.40000f,7.03000f,0),
            new(0,1,778.20610f,977.71430f,67.80000f,5.88000f,1),
            new(0,1,769.76850f,987.60400f,309.80000f,6.49000f,2),
            new(0,1,776.06430f,993.38000f,85.20000f,6.86000f,0),
            new(0,1,777.91510f,1003.65490f,241.30000f,6.87000f,2),
            new(0,1,795.85720f,1012.49140f,49.50000f,7.69000f,0),
            new(0,1,804.76090f,1005.72940f,31.70000f,8.79000f,0),
            new(0,1,815.88720f,996.71800f,206.10000f,6.11000f,1),
            new(0,1,826.98660f,983.23450f,228.90000f,6.08000f,1),
            new(0,1,838.57890f,977.35090f,171.60000f,6.58000f,0),
            new(0,1,830.89830f,964.42770f,149.40000f,6.27000f,1),
            new(0,1,821.06250f,964.93410f,97.50000f,8.56000f,0),
            new(0,1,804.20060f,986.94950f,16.10000f,8.36000f,1),
            new(0,1,841.80090f,992.53700f,326.50000f,5.74000f,1),
        };
        private bool auroraCourtsActive;
        public bool AuroraCourtsActive=>auroraCourtsActive;
        private static readonly HashSet<string> AuroraSourceIds=new(AuroraRoads.Select(x=>x.id));
        private static bool AuroraInside(Vector3 p)
        {
            float x=p.x-824,z=p.z-1734;
            float s=x*.452590f+z*.891719f,d=-x*.891719f+z*.452590f;
            return (s>5.5f&&s<232.4f&&d>3&&d<234.9f)||(s>232&&s<258.9f&&d>57.5f&&d<234.9f)||
                (s>258.5f&&s<295.7f&&d>82.5f&&d<230.6f)||(s>29.9f&&s<37.4f&&d>-1.2f&&d<1.1f);
        }
        private bool AuroraEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(AuroraCourtsPreference,true))return false;
#endif
            if(!edits||(Cell!=new Vector2Int(0,1)&&Cell!=new Vector2Int(0,2)))return false;
            foreach(var id in AuroraHouseIds)
            {
                var b=edits.buildings.Find(e=>e.id==id);
                Vector3 expected=id=="194199482368"?new Vector3(39.762085f,0,-37.30481f):Vector3.zero;
                if(b==null){if(expected!=Vector3.zero)return false;continue;}
                if(b.deleted||Vector3.Distance(b.offset,expected)>.04f||Mathf.Abs(b.rotationY)>.04f||
                    b.copy!=null||b.outline is {Length:>0}||Vector2.Distance(b.modelScale,Vector2.one)>.04f)return false;
            }
            // Fail closed on any touched source strip in either chunk, including
            // changes that only alter profile or finish rather than point geometry.
            if(edits.roads.Any(r=>AuroraSourceIds.Contains(r.id)))return false;
            foreach(var r in edits.roads.Where(r=>r.id.StartsWith("manual-")&&r.points is {Length:>=2}))
            {
                var shift=CityData.Origin(r.cell);
                for(int i=1;i<r.points.Length;i++)
                {
                    var a=r.points[i-1]+shift;var b=r.points[i]+shift;
                    int steps=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/2));
                    for(int j=0;j<=steps;j++)if(AuroraInside(Vector3.Lerp(a,b,j/(float)steps)))return false;
                }
            }
            foreach(var expected in AuroraRoads.Where(r=>r.cell==Cell))
            {
                var actual=Roads.Find(r=>r.Id==expected.id);
                if(actual==null||actual.Profile!=null||actual.Kind!=expected.kind||Mathf.Abs(actual.Width-expected.width)>.03f||actual.Points.Length!=expected.exact.Length)return false;
                for(int i=0;i<actual.Points.Length;i++)
                    if(Vector2.Distance(new Vector2(actual.Points[i].x,actual.Points[i].z),expected.exact[i])>.035f||Mathf.Abs(actual.Points[i].y)>.045f)return false;
            }
            return true;
        }
        private static (int material,Color color) AuroraMaterial(string mat)=>mat switch
        {
            "Road"=>(3,CityRoadKit.Tint(CityRoadKit.Style.Asphalt)),
            "Pavers"=>(2,new Color(.90f,.89f,.86f)),
            "A91Connector"=>(2,Color.white),
            "Trail"=>(8,new Color(.54f,.49f,.41f)),
            "Turf"=>(0,Color.white),
            "Curb"=>(2,CityRoadKit.Tint(CityRoadKit.Style.Concrete)),
            "Paint"=>(4,new Color(.90f,.89f,.81f)),
            "ShedWall"=>(2,new Color(.52f,.45f,.40f)),
            "ShedRoof"=>(3,new Color(.40f,.37f,.34f)),
            _=>StageMaterial(mat)
        };
        private void PrepareAuroraCourts(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!AuroraEligible(edits))return;
            var asset=Resources.Load<TextAsset>($"Kemerovo/AuroraCourt_{Cell.x}_{Cell.y}");
            var turf=Resources.Load<Texture2D>("Kemerovo/CourtTurf4K");
            var pavers=Resources.Load<Texture2D>("Kemerovo/QuarterExpansionPavers");
            var leaves=Resources.Load<Texture2D>(CityCourtCanopy.AtlasResource);
            if(!asset||!turf||!pavers||!leaves)return;
            StagePart[] parts;
            try{parts=ReadStage(asset);}catch(Exception e){Debug.LogError($"Авроры: {e.Message}. Исходная карта сохранена.");return;}
            var root=new GameObject(AuroraCourtsRoot){hideFlags=HideFlags.DontSave};root.transform.SetParent(transform,false);
            var created=new List<Mesh>();var registered=new List<Collider>();
#if UNITY_EDITOR
            var segments=new List<(Vector3 a,Vector3 b,Road owner)>();
            foreach(var r in Roads.Where(r=>AuroraSourceIds.Contains(r.Id)))for(int i=1;i<r.Points.Length;i++)segments.Add((r.Points[i-1],r.Points[i],r));
            Road Owner(Vector3 local)
            {
                local.y=0;Road best=null;float d=float.PositiveInfinity;
                foreach(var (a,b,owner) in segments){var delta=b-a;float k=Mathf.Clamp01(Vector3.Dot(local-a,delta)/Mathf.Max(.000001f,delta.sqrMagnitude));float dd=(local-(a+delta*k)).sqrMagnitude;if(dd<d){best=owner;d=dd;}}
                return best;
            }
#endif
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Площадка не содержит нового ID дома.");
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};created.Add(mesh);
                    mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();
                    bool soil=p.material=="Turf",road=p.road&&p.material=="Road";
                    string label=soil?"Ручное покрытие":road?"Дорожное полотно":p.material=="Curb"?"Бордюры":p.material=="Pavers"?"Тротуары и дорожки":p.material=="A91Connector"?"Тротуары · локальные подходы 91":p.material=="Paint"?"Разметка":p.name;
                    var go=new GameObject(label){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};go.transform.SetParent(root.transform,false);
                    go.AddComponent<MeshFilter>().sharedMesh=mesh;var renderer=go.AddComponent<MeshRenderer>();var(index,color)=AuroraMaterial(p.material);renderer.sharedMaterial=palette[index];
                    var block=MaterialProperties(renderer.sharedMaterial);if(p.material!="A91Connector")block.SetColor("_BaseColor",color);
                    if(p.material=="Turf"){block.SetTexture("_BaseMap",turf);block.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));block.SetFloat("_Smoothness",.05f);}
                    if(p.material=="Pavers"){block.SetTexture("_BaseMap",pavers);block.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));}
                    CityStageMaterialCache.Apply(root,renderer,block,palette);
                    if(soil||p.material=="Paint"||p.material=="Trail")renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var c=go.AddComponent<MeshCollider>();c.sharedMesh=mesh;c.sharedMaterial=physics[soil?0:p.material=="Trail"?1:2];registered.Add(c);if(soil)Soil.Add(c);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)RegisterStageFaces(c,p,Vector3.zero,Quaternion.identity,Owner);
#endif
                    }
                }
                var cellOrigin=CityData.Origin(Cell);
                foreach(var t in AuroraTrees.Where(t=>t.cell==Cell))
                {
                    var position=t.position+cellOrigin;
                    // Existing manual vegetation/fixture always wins over a nearby generated tree.
                    if(overrides&&overrides.props.Any(p=>Vegetation(p.kind)&&Vector2.Distance(new Vector2(p.position.x,p.position.z),new Vector2(position.x,position.z))<2.8f))continue;
                    var plant=CityCourtCanopy.Spawn(root.transform,t.position,t.yaw,t.height,t.kind);
                    if(!collision){var trunk=plant.GetComponent<CapsuleCollider>();if(trunk)trunk.enabled=false;}
                }
                ownedMeshes.AddRange(created);auroraCourtsActive=true;
            }
            catch(Exception e)
            {
                foreach(var c in registered){Soil.Remove(c);
#if UNITY_EDITOR
                    stageFaces.Remove(c);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var mesh in created)if(Application.isPlaying)Destroy(mesh);else DestroyImmediate(mesh);
                Debug.LogError($"Авроры: {e.Message}. Исходная карта сохранена.");
            }
        }
        private bool TryRenderAuroraCourtRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!auroraCourtsActive)return false;
            var data=Array.Find(AuroraRoads,r=>r.cell==Cell&&r.id==road.Id);
            if(data==null)return false;
            // Only source pieces outside the courtyard boundary are rendered here.
            // Native widths and endpoint placement are preserved, source Road remains unchanged.
            foreach(var points in data.outside)
            {
                if(points.Length<2)continue;
                Strip(streets,points,road.Width*.5f,.075f);
#if UNITY_EDITOR
                if(!Application.isPlaying)
                {
                    var piece=new Road{Id=road.Id,Kind=road.Kind,Width=road.Width,Points=points};
                    SurfaceEnds.Add((piece,true));SurfaceEnds.Add((piece,false));
                }
#endif
            }
            return true;
        }
    }
}
