using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Continuation of the exact 243m Raduga detail layer. Reversible
    // visual and collision replacement, never mutates Roads, CityData or ManualEdits.
    public sealed partial class CityChunk
    {
        public const string BarbarashaEastPreference="Panos.BarbarashaEast183.Enabled";
        public const string BarbarashaEastRoot="Барбараша — в сторону кардиоцентра · 183 м";
        private const string EastAsset="Kemerovo/BarbarashaEastStage";
        private bool eastActive,eastBypass;
        public bool BarbarashaEastActive=>eastActive;
        private static readonly Dictionary<string,(float minX,float maxX,float minT,float maxT)> EastCuts=new(){
            {"188392946688",(55.0f,249.0f,236f,295f)},
            {"1012343452672",(55.0f,100f,276f,285f)},
            {"1361397368832",(81f,94f,250f,275f)},
            {"1361397367808",(108f,121f,251f,274f)},
            {"1627971174400",(125f,137f,251f,272f)},
            {"194209147904",(135f,212f,260f,288f)},
            {"194209126400",(199f,215f,260f,289f)},
            {"191038895104",(210f,221f,247f,270f)},
            {"1494009831424",(210f,239f,249f,262f)},
        };
        // Full geometry snapshots, not only end-point checks: a user-edited middle vertex must win.
        private static readonly Dictionary<string,(int kind,float width,Vector3[] points)> EastAxes=new(){
            {"188392946688",(2,7.00000f,new Vector3[]{new Vector3(760.309143f,0,12.199956f),new Vector3(754.064880f,0,18.289160f),new Vector3(747.820557f,0,24.378365f),new Vector3(743.754700f,0,28.341356f),new Vector3(736.308960f,0,33.512169f),new Vector3(728.863281f,0,38.682983f),new Vector3(724.165039f,0,41.510513f),new Vector3(715.471375f,0,46.103256f),new Vector3(706.777771f,0,50.696003f),new Vector3(698.084106f,0,55.288746f),new Vector3(689.390442f,0,59.881493f),new Vector3(680.696777f,0,64.474236f),new Vector3(672.003113f,0,69.066986f),new Vector3(663.309448f,0,73.659729f),new Vector3(655.563416f,0,77.800835f),new Vector3(647.909058f,0,81.891846f),new Vector3(640.254639f,0,85.982849f),new Vector3(632.148193f,0,90.276093f),new Vector3(624.041687f,0,94.569336f),new Vector3(615.935181f,0,98.862579f),new Vector3(607.098328f,0,103.538017f),new Vector3(598.261536f,0,108.213455f),new Vector3(589.424683f,0,112.888893f),new Vector3(580.587830f,0,117.564339f),new Vector3(571.751038f,0,122.239777f),new Vector3(562.914185f,0,126.915215f),new Vector3(554.200684f,0,131.006226f),new Vector3(545.487122f,0,135.097229f)})},
            {"191038895104",(1,3.50000f,new Vector3[]{new Vector3(728.863281f,0,38.682983f),new Vector3(731.538025f,0,43.447479f),new Vector3(734.212830f,0,48.211975f),new Vector3(738.761719f,0,56.315216f),new Vector3(743.310608f,0,64.418457f),new Vector3(747.859497f,0,72.521698f),new Vector3(752.408386f,0,80.624931f),new Vector3(756.957275f,0,88.728172f),new Vector3(761.506165f,0,96.831413f),new Vector3(766.055054f,0,104.934654f),new Vector3(770.603943f,0,113.037895f),new Vector3(775.152893f,0,121.141136f),new Vector3(779.701782f,0,129.244370f),new Vector3(784.250671f,0,137.347610f),new Vector3(788.799561f,0,145.450851f),new Vector3(793.348450f,0,153.554092f),new Vector3(797.849487f,0,161.731049f),new Vector3(802.350525f,0,169.908005f),new Vector3(806.851624f,0,178.084976f),new Vector3(811.352661f,0,186.261932f),new Vector3(815.853699f,0,194.438889f),new Vector3(820.354736f,0,202.615845f),new Vector3(824.855835f,0,210.792816f),new Vector3(829.356873f,0,218.969772f),new Vector3(833.857910f,0,227.146729f),new Vector3(838.358948f,0,235.323685f),new Vector3(842.859985f,0,243.500656f),new Vector3(834.788940f,0,247.799835f),new Vector3(826.717834f,0,252.099014f),new Vector3(818.646790f,0,256.398193f),new Vector3(810.575684f,0,260.697357f),new Vector3(802.504639f,0,264.996552f),new Vector3(793.873291f,0,269.696472f),new Vector3(785.241943f,0,274.396393f),new Vector3(776.610657f,0,279.096344f),new Vector3(767.979309f,0,283.796265f),new Vector3(759.347961f,0,288.496185f),new Vector3(752.356506f,0,295.409180f),new Vector3(745.365051f,0,302.322144f),new Vector3(738.373535f,0,309.235107f),new Vector3(730.337524f,0,313.479584f),new Vector3(722.301514f,0,317.724060f),new Vector3(714.265442f,0,321.968536f),new Vector3(706.229431f,0,326.213013f),new Vector3(698.193420f,0,330.457489f),new Vector3(690.157349f,0,334.701935f),new Vector3(682.121338f,0,338.946411f)})},
            {"194209126400",(1,3.50000f,new Vector3[]{new Vector3(724.165039f,0,41.510513f),new Vector3(720.105469f,0,33.996410f),new Vector3(712.315186f,0,30.812660f),new Vector3(708.033508f,0,23.109495f),new Vector3(703.751892f,0,15.406330f),new Vector3(699.470215f,0,7.703165f),new Vector3(695.188599f,0,0.000000f)})},
            {"194209147904",(1,3.50000f,new Vector3[]{new Vector3(712.315186f,0,30.812660f),new Vector3(704.245728f,0,35.014194f),new Vector3(696.176270f,0,39.215729f),new Vector3(688.106812f,0,43.417263f),new Vector3(680.037354f,0,47.618801f),new Vector3(671.967896f,0,51.820335f),new Vector3(663.898438f,0,56.021870f),new Vector3(655.828979f,0,60.223404f),new Vector3(659.287842f,0,66.346001f),new Vector3(663.309448f,0,73.659729f)})},
            {"1012343452672",(1,3.50000f,new Vector3[]{new Vector3(608.600159f,0,87.129448f),new Vector3(600.062073f,0,91.484840f),new Vector3(591.524048f,0,95.840240f),new Vector3(582.985962f,0,100.195633f),new Vector3(574.447937f,0,104.551025f),new Vector3(569.789734f,0,95.838440f),new Vector3(565.131592f,0,87.125854f),new Vector3(560.473389f,0,78.413269f),new Vector3(555.815186f,0,69.700684f),new Vector3(551.157043f,0,60.988098f),new Vector3(546.498840f,0,52.275513f),new Vector3(541.840698f,0,43.562927f),new Vector3(537.182495f,0,34.850342f),new Vector3(532.524353f,0,26.137756f),new Vector3(527.866150f,0,17.425171f),new Vector3(523.207947f,0,8.712585f),new Vector3(518.549805f,0,0.000000f)})},
            {"1361397367808",(1,3.50000f,new Vector3[]{new Vector3(640.254639f,0,85.982849f),new Vector3(644.885132f,0,94.605385f),new Vector3(649.515625f,0,103.227913f),new Vector3(654.146057f,0,111.850441f),new Vector3(658.776550f,0,120.472969f),new Vector3(663.407043f,0,129.095505f),new Vector3(668.037476f,0,137.718033f),new Vector3(672.667969f,0,146.340561f)})},
            {"1361397368832",(1,3.50000f,new Vector3[]{new Vector3(615.935181f,0,98.862579f),new Vector3(619.794006f,0,106.295967f),new Vector3(623.652771f,0,113.729362f),new Vector3(627.511597f,0,121.162758f),new Vector3(631.370422f,0,128.596146f),new Vector3(626.393982f,0,131.178772f),new Vector3(626.140991f,0,138.882111f),new Vector3(619.714417f,0,142.396118f),new Vector3(613.287842f,0,145.910126f),new Vector3(606.861206f,0,149.424118f)})},
            {"1494009831424",(0,1.80000f,new Vector3[]{new Vector3(734.212830f,0,48.211975f),new Vector3(741.312317f,0,44.040260f),new Vector3(748.411804f,0,39.868542f),new Vector3(755.511292f,0,35.696823f),new Vector3(762.610840f,0,31.525108f),new Vector3(767.530334f,0,27.795889f),new Vector3(772.449890f,0,24.066668f),new Vector3(773.847351f,0,22.051777f),new Vector3(778.216736f,0,15.762196f)})},
            {"1627971174400",(1,3.50000f,new Vector3[]{new Vector3(655.563416f,0,77.800835f),new Vector3(660.221863f,0,86.502876f),new Vector3(664.880371f,0,95.204918f),new Vector3(669.538818f,0,103.906960f),new Vector3(674.197327f,0,112.609009f),new Vector3(678.855774f,0,121.311050f),new Vector3(683.514282f,0,130.013092f),new Vector3(688.172729f,0,138.715134f)})},
        };
        private bool EastEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(BarbarashaEastPreference,true))return false;
#endif
            if(!junctionActive||Cell!=new Vector2Int(0,1))return false;
            foreach(var pair in EastAxes)
            {
                var road=Roads.Find(r=>r.Id==pair.Key);var baseAxis=pair.Value;
                if(road==null||road.Profile!=null||road.Kind!=baseAxis.kind||Mathf.Abs(road.Width-baseAxis.width)>.001f||road.Points.Length!=baseAxis.points.Length)return false;
                for(int i=0;i<road.Points.Length;i++)if((road.Points[i]-baseAxis.points[i]).sqrMagnitude>.0009f)return false;
            }
            bool Edited(CityOverrides source)=>source&&source.roads.Exists(r=>r.cell==Cell&&EastCuts.ContainsKey(r.id));
            if(Edited(edits)||Edited(overrides))return false;
            foreach(var road in Roads)
                if(road.Id.StartsWith("manual-")&&road.Id!=StageNorthId&&road.Id!=StageSouthId)
                    for(int i=1;i<road.Points.Length;i++)
                        if(StageClip(road.Points[i-1],road.Points[i],247,290,48,250,out _,out _))return false;
            return true;
        }

        // Old .bytes are never edited. Ease only the northern half of the visual eastern throat,
        // starting after its zebra. Source widths and every unrelated mesh remain untouched.
        private static Vector3 EastThroatVertex(Vector3 v)
        {
            float x=v.x,t=-v.z;
            if(x<27||x>56.1f||t<249||t>271)return v;
            float S(float a,float b,float z){var f=Mathf.Clamp01((z-a)/(b-a));return f*f*(3-2*f);}
            float c=266.551258f-(x-55)*.01359f,old=3.5f+3.1f*(1-S(39,55,x));
            v.z+=S(27,39,x)*(9-old)*Mathf.Clamp01((c+3.5f-t)/(3.5f+old))*S(249,254,t);
            return v;
        }
        private void EastJoinThroat()
        {
            var old=transform.Find("Цимлянская — детальный перекрёсток · 157 м");
            if(!old)throw new InvalidOperationException("Не найден точно проверенный предыдущий перекрёсток.");
            var rot=Quaternion.LookRotation(StageForward);var inv=Quaternion.Inverse(rot);
            foreach(var filter in old.GetComponentsInChildren<MeshFilter>())
            {
                var mesh=filter.sharedMesh;if(!mesh)continue;
                if(mesh.name.StartsWith("east_approach_lines")){filter.GetComponent<MeshRenderer>().enabled=false;continue;}
                var bb=mesh.bounds;if(bb.max.x<27||bb.min.x>56.1f||bb.max.z< -271||bb.min.z> -249)continue;
                var vv=mesh.vertices;var uv=mesh.uv;bool moved=false;
                for(int i=0;i<vv.Length;i++)
                {
                    var q=EastThroatVertex(vv[i]);var d=q-vv[i];if(d.sqrMagnitude<1e-12f)continue;
                    vv[i]=q;moved=true;
                    if(uv.Length==vv.Length){var wd=rot*d;uv[i]+=new Vector2(wd.x,wd.z)*.2f;}
                }
                if(!moved)continue;
                mesh.vertices=vv;if(uv.Length==vv.Length)mesh.uv=uv;mesh.RecalculateNormals();mesh.RecalculateBounds();
                var col=filter.GetComponent<MeshCollider>();
                if(!col)continue;col.sharedMesh=null;col.sharedMesh=mesh;
#if UNITY_EDITOR
                if(roadFaces.TryGetValue(col,out var faces))foreach(var f in faces)
                    for(int i=0;i<f.corners.Length;i++){var pt=inv*(f.corners[i]-StageStart);f.corners[i]=StageStart+rot*EastThroatVertex(pt);}
#endif
            }
        }

        private void PrepareBarbarashaEastStage(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!EastEligible(edits))return;
            var asset=Resources.Load<TextAsset>(EastAsset);
            if(!asset)return;
            StagePart[] parts;
            try {parts=ReadStage(asset);}
            catch(Exception e){Debug.LogError($"Барбараша: {e.Message}. Сохранена исходная карта.");return;}
            var root=new GameObject(BarbarashaEastRoot){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);
            var rotation=Quaternion.LookRotation(StageForward);
            root.transform.SetLocalPositionAndRotation(StageStart,rotation);
            var created=new List<Mesh>();
            var registered=new List<Collider>();
#if UNITY_EDITOR
            // Map every generated face to an original source road: editing is
            // possible, and changing the underlying axis invokes safe fallback.
            var sourceSegments=new List<(Vector3 a,Vector3 b,Road road)>();
            foreach(var road in Roads.Where(r=>EastCuts.ContainsKey(r.Id)))
                for(int i=1;i<road.Points.Length;i++)
                {
                    var a=road.Points[i-1];var b=road.Points[i];
                    if(StageClip(a,b,244,292,47,251,out _,out _))
                        sourceSegments.Add((a,b,road));
                }
            Road Owner(Vector3 local,bool asphalt)
            {
                local.y=0;float best=float.MaxValue;Road owner=null;
                foreach(var segment in sourceSegments)
                {
                    if(asphalt&&segment.road.Kind==0)continue;
                    var d=segment.b-segment.a;
                    if(d.sqrMagnitude<.00001f)continue;
                    var q=segment.a+d*Mathf.Clamp01(Vector3.Dot(local-segment.a,d)/d.sqrMagnitude);
                    float dist=(local-q).sqrMagnitude;
                    if(dist<best){best=dist;owner=segment.road;}
                }
                return owner;
            }
#endif
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Слой не должен содержать новые здания.");
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                    created.Add(mesh);mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;
                    mesh.RecalculateNormals();mesh.RecalculateBounds();
                    bool isRoad=p.name.StartsWith("road_surface");
                    bool isVerge=p.material=="Grass"&&p.name.StartsWith("outer_verge");
                    string label=isRoad?"Дорожное полотно":isVerge?"Ручное покрытие":p.name;
                    var obj=new GameObject(label){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
                    obj.transform.SetParent(root.transform,false);
                    obj.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var renderer=obj.AddComponent<MeshRenderer>();
                    var (index,color)=JunctionMaterial(p.material);
                    if(p.material=="SignalOrange"){index=4;color=new Color(.97f,.46f,.055f);}
                    renderer.sharedMaterial=palette[index];
                    if(p.material=="Glass")
                    {
                        var glass=Resources.Load<Material>("RoadKit/Materials/Glass");
                        if(glass)renderer.sharedMaterial=glass;
                    }
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);renderer.SetPropertyBlock(block);
                    if(p.material=="Paint"||p.material=="Yellow"||p.material=="Groove"||p.material.StartsWith("Signal"))
                        renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var collider=obj.AddComponent<MeshCollider>();collider.sharedMesh=mesh;
                        collider.sharedMaterial=physics[p.material=="Grass"?0:2];registered.Add(collider);
                        if(isVerge)Soil.Add(collider);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)
                        {
                            var faces=new List<(int first,int end,Road road,Vector3[] corners)>(p.triangles.Length/3);
                            for(int i=0;i<p.triangles.Length;i+=3)
                            {
                                var a=StageStart+rotation*p.vertices[p.triangles[i]];
                                var b=StageStart+rotation*p.vertices[p.triangles[i+1]];
                                var c=StageStart+rotation*p.vertices[p.triangles[i+2]];
                                var owner=Owner((a+b+c)/3,isRoad);
                                if(owner!=null)faces.Add((i/3,i/3+1,owner,new[]{a,b,c}));
                            }
                            if(faces.Count>0)roadFaces[collider]=faces;
                        }
#endif
                    }
                }
                EastJoinThroat();
                ownedMeshes.AddRange(created);
                eastActive=true;
            }
            catch(Exception e)
            {
                foreach(var collider in registered){
                    Soil.Remove(collider);
#if UNITY_EDITOR
                    roadFaces.Remove(collider);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var mesh in created)if(Application.isPlaying)Destroy(mesh);else DestroyImmediate(mesh);
                Debug.LogError($"Барбараша: {e.Message}. Сохранена исходная карта.");
            }
        }

        private bool TryRenderBarbarashaEastStageRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!eastActive||eastBypass||road.Profile!=null||!EastCuts.TryGetValue(road.Id,out var cut))return false;
            float minT=cut.minT,maxT=cut.maxT,minX=cut.minX,maxX=cut.maxX;
            bool clipped=false;
            var pieces=new List<Vector3[]>();var run=new List<Vector3>();
            void Emit(){if(run.Count>=2)pieces.Add(run.ToArray());run.Clear();}
            void Segment(Vector3 a,Vector3 b)
            {
                if((a-b).sqrMagnitude<.0000001f)return;
                if(run.Count>0&&(run[^1]-a).sqrMagnitude>.000001f)Emit();
                if(run.Count==0)run.Add(a);run.Add(b);
            }
            for(int i=1;i<road.Points.Length;i++)
            {
                var a=road.Points[i-1];var b=road.Points[i];
                if(!StageClip(a,b,minT,maxT,minX,maxX,out float lo,out float hi)){Segment(a,b);continue;}
                clipped=true;
                if(lo>.000001f)Segment(a,Vector3.Lerp(a,b,lo));
                Emit();
                if(hi<.999999f)Segment(Vector3.Lerp(a,b,hi),b);
            }
            Emit();
            if(!clipped)return false;
            eastBypass=true;
            try
            {
                foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);
            }
            finally{eastBypass=false;}
            return true;
        }
    }
}
