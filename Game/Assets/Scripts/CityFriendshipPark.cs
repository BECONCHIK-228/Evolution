using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Panos.City
{
    // Independent photo-matched park, reversible and guarded by source axes.
    // No serialized ManualEdits, raw City.bytes, scene or adjacent Raduga mesh modifications.
    public sealed partial class CityChunk
    {
        public const string FriendshipParkPreference = "Panos.FriendshipPark.Enabled";
        public const string FriendshipParkRootName = "Парк Дружбы народов · 2025";
        private const string FriendshipChurchId = "185284924416", FriendshipShopId = "199687997440";
        private static readonly Vector3 FriendshipOrigin = new(765.5341f, 0, 444.4088f);
        private const float FriendshipCos=0.8832025363f, FriendshipSin=0.4689917696f;
        private bool friendshipParkActive, friendshipBypass;
        private GameObject friendshipChurch, friendshipShop;
        public bool FriendshipParkActive => friendshipParkActive;
        // Exact axes are appended by source generator below; not reconstructed from screenshots.
        private static readonly Dictionary<string,(byte kind,float width,Vector3[] points)> FriendshipAxes = new() {
            {"194385453056",((byte)1,3.500000000f,new Vector3[]{new Vector3(835.120300293f,0f,542.550720215f),new Vector3(831.159362793f,0f,534.778320312f),new Vector3(827.198425293f,0f,527.005981445f),new Vector3(823.237487793f,0f,519.233642578f),new Vector3(819.276550293f,0f,511.461242676f),new Vector3(815.315673828f,0f,503.688873291f),new Vector3(807.070068359f,0f,507.885650635f),new Vector3(798.824462891f,0f,512.082397461f),new Vector3(790.790649414f,0f,516.173400879f),new Vector3(782.756896973f,0f,520.264465332f),new Vector3(777.562316895f,0f,519.290405273f),new Vector3(772.367675781f,0f,518.316345215f)})},
            {"558412734464",((byte)0,1.799999952f,new Vector3[]{new Vector3(813.475585938f,0f,604.867614746f),new Vector3(821.993041992f,0f,599.958435059f),new Vector3(830.510559082f,0f,595.049194336f),new Vector3(839.028076172f,0f,590.140014648f)})},
            {"558412735488",((byte)0,1.799999952f,new Vector3[]{new Vector3(769.952209473f,0f,523.125366211f),new Vector3(774.304504395f,0f,531.299560547f),new Vector3(778.656860352f,0f,539.473815918f),new Vector3(783.009216309f,0f,547.648071289f),new Vector3(787.361511230f,0f,555.822265625f),new Vector3(791.713867188f,0f,563.996520996f),new Vector3(796.066223145f,0f,572.170715332f),new Vector3(800.418579102f,0f,580.344970703f),new Vector3(804.770874023f,0f,588.519165039f),new Vector3(809.123229980f,0f,596.693420410f),new Vector3(813.475585938f,0f,604.867614746f),new Vector3(818.115844727f,0f,613.583984375f),new Vector3(822.756103516f,0f,622.300354004f),new Vector3(827.396362305f,0f,631.016723633f),new Vector3(832.036621094f,0f,639.733032227f),new Vector3(836.676879883f,0f,648.449401855f),new Vector3(841.317138672f,0f,657.165771484f),new Vector3(847.942382812f,0f,653.639709473f),new Vector3(854.567626953f,0f,650.113647461f),new Vector3(861.192871094f,0f,646.587585449f),new Vector3(867.818115234f,0f,643.061523438f),new Vector3(876.391784668f,0f,638.500183105f),new Vector3(884.965393066f,0f,633.938842773f),new Vector3(893.539001465f,0f,629.377502441f),new Vector3(902.112609863f,0f,624.816162109f),new Vector3(910.686279297f,0f,620.254821777f),new Vector3(919.259887695f,0f,615.693481445f),new Vector3(927.833496094f,0f,611.132141113f),new Vector3(936.407165527f,0f,606.570861816f),new Vector3(944.980773926f,0f,602.009521484f),new Vector3(953.554382324f,0f,597.448181152f),new Vector3(962.127990723f,0f,592.886840820f),new Vector3(970.701660156f,0f,588.325500488f),new Vector3(979.275268555f,0f,583.764160156f),new Vector3(987.848876953f,0f,579.202819824f),new Vector3(996.422546387f,0f,574.641479492f),new Vector3(1004.996154785f,0f,570.080139160f)})},
            {"558412736512",((byte)0,1.799999952f,new Vector3[]{new Vector3(793.601379395f,0f,501.941162109f),new Vector3(796.560668945f,0f,507.685272217f),new Vector3(798.824462891f,0f,512.082397461f),new Vector3(803.291503906f,0f,520.755493164f),new Vector3(807.758605957f,0f,529.428527832f),new Vector3(812.225646973f,0f,538.101623535f),new Vector3(816.692749023f,0f,546.774658203f),new Vector3(821.159790039f,0f,555.447753906f),new Vector3(825.626892090f,0f,564.120788574f),new Vector3(830.093933105f,0f,572.793884277f),new Vector3(834.561035156f,0f,581.466918945f),new Vector3(839.028076172f,0f,590.140014648f),new Vector3(843.140930176f,0f,597.700195312f),new Vector3(847.253784180f,0f,605.260437012f),new Vector3(851.366699219f,0f,612.820678711f),new Vector3(855.479553223f,0f,620.380859375f),new Vector3(859.592407227f,0f,627.941101074f),new Vector3(863.705261230f,0f,635.501281738f),new Vector3(867.818115234f,0f,643.061523438f)})},
            {"1494009834496",((byte)0,1.799999952f,new Vector3[]{new Vector3(852.294372559f,0f,670.023254395f),new Vector3(860.270446777f,0f,665.556518555f),new Vector3(868.246520996f,0f,661.089782715f),new Vector3(876.222595215f,0f,656.623107910f),new Vector3(884.198669434f,0f,652.156372070f),new Vector3(892.174743652f,0f,647.689636230f),new Vector3(900.150817871f,0f,643.222961426f),new Vector3(908.126892090f,0f,638.756225586f),new Vector3(916.102966309f,0f,634.289489746f),new Vector3(924.329589844f,0f,633.187438965f),new Vector3(932.556213379f,0f,632.085388184f),new Vector3(940.869323730f,0f,627.566894531f),new Vector3(949.182373047f,0f,623.048461914f),new Vector3(957.495422363f,0f,618.529968262f),new Vector3(965.808532715f,0f,614.011535645f),new Vector3(974.121582031f,0f,609.493041992f),new Vector3(982.434631348f,0f,604.974548340f),new Vector3(990.747741699f,0f,600.456115723f),new Vector3(999.060791016f,0f,595.937622070f),new Vector3(1007.373840332f,0f,591.419189453f),new Vector3(1015.686950684f,0f,586.900695801f),new Vector3(1024.000000000f,0f,582.382263184f)})},
        };
        // u towards Institutskaya, v towards Kuzbassky. Unity coordinates are CELL local.
        private static Vector2 FriendshipLocal(Vector3 cell)
        {
            var p=cell-FriendshipOrigin;
            return new Vector2(p.x*FriendshipCos-p.z*FriendshipSin,
                               p.x*FriendshipSin+p.z*FriendshipCos);
        }
        private bool FriendshipEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if (!UnityEditor.EditorPrefs.GetBool(FriendshipParkPreference,true)) return false;
#endif
            if (Cell != new Vector2Int(0,1) || !edits || !radugaFrontActive || !rearMallActive) return false;
            bool Changed(CityOverrides source) => source &&
                (source.roads.Exists(r => r.cell==Cell && FriendshipAxes.ContainsKey(r.id)) ||
                 source.buildings.Exists(b => b.id==FriendshipChurchId || b.id==FriendshipShopId));
            if (Changed(edits) || Changed(overrides)) return false;
            foreach (var pair in FriendshipAxes)
            {
                var road=Roads.Find(r => r.Id==pair.Key); var baseline=pair.Value;
                if (road==null || road.Profile!=null || road.Kind!=baseline.kind ||
                    Mathf.Abs(road.Width-baseline.width)>.001f || road.Points.Length!=baseline.points.Length)
                    return false;
                for(int i=0;i<road.Points.Length;i++)
                {
                    var q=road.Points[i]-baseline.points[i]; q.y=0;
                    if(q.sqrMagnitude>.0016f) return false;
                }
            }
            // Never replace a deliberate new user-created road crossing the park.
            foreach (var r in Roads)
                if (r.Id.StartsWith("manual-",StringComparison.Ordinal) && r.Points.Length>=2)
                    for (int j=1;j<r.Points.Length;j++)
                        if (FriendshipClip(r.Points[j-1],r.Points[j],-34,116,69.4f,240,out _,out _))
                            return false;
            return true;
        }
        public static Material ResolveFriendshipMaterial(Material input)
        {
            if (!input) return null;
            var n=input.name;
            if(n.EndsWith(" (Instance)",StringComparison.Ordinal))n=n[..^11];
            if (!n.StartsWith("FP_",StringComparison.Ordinal)) return input;
            string key=n[3..];
            var r=Resources.Load<Material>(key is "Branches" or "Turf" or "Gravel" or "Brick"
                ? $"Kemerovo/Friendship{key}" : $"Kemerovo/FriendshipParkMaterials/{n}");
            return r ? r : input;
        }
        // Existing prefab materials stay exact outside scoped FP_* inputs; no global material modifications.
        private void PrepareFriendshipPark(CityOverrides edits, Material[] palette, PhysicsMaterial[] physics, bool collision)
        {
            if (!FriendshipEligible(edits)) return;
            // Do not display opaque white foliage cards if a later user edit removes
            // the four required texture resources or the cutout binding.
            foreach(var key in new[]{"Branches","Turf","Gravel","Brick"})
            {
                var material=Resources.Load<Material>("Kemerovo/Friendship"+key);
                if(!material||!material.GetTexture("_BaseMap")||(key=="Branches"&&!material.IsKeywordEnabled("_ALPHATEST_ON")))return;
            }
            var template=Resources.Load<GameObject>("Kemerovo/FriendshipPark");
            friendshipChurch=Resources.Load<GameObject>("Kemerovo/FriendshipChurch");
            friendshipShop=Resources.Load<GameObject>("Kemerovo/FriendshipChurchShop");
            if (!template || !friendshipChurch || !friendshipShop) return;
            var anchor=new GameObject(FriendshipParkRootName){hideFlags=HideFlags.DontSave};
            anchor.transform.SetParent(transform,false);
            anchor.transform.localPosition=FriendshipOrigin;
            anchor.transform.localScale=new Vector3(-1,1,1);
            try
            {
                var site=Instantiate(template,anchor.transform,false);
                var lod=new Dictionary<string,(MeshRenderer hi,MeshRenderer lo)>();
                int surfaceCount=0,collisionCount=0;
                foreach(var f in site.GetComponentsInChildren<MeshFilter>(true))
                {
                    if(!f.sharedMesh)continue;
                    var name=f.sharedMesh.name;
                    bool marker=name.IndexOf("_Collision",StringComparison.Ordinal)>=0;
                    var renderer=f.GetComponent<MeshRenderer>();
                    if(marker)
                    {
                        if(renderer)renderer.enabled=false;
                        if(name.EndsWith("Surface_Collision",StringComparison.Ordinal))surfaceCount++;
                        collisionCount++;
                        if(collision)
                        {
                            var hit=f.GetComponent<MeshCollider>(); if(!hit)hit=f.gameObject.AddComponent<MeshCollider>();
                            hit.sharedMesh=f.sharedMesh; hit.sharedMaterial=physics[2];hit.enabled=true;
                        }
                        continue;
                    }
                    if(!renderer) continue;
                    var slots=renderer.sharedMaterials;
                    for(int i=0;i<slots.Length;i++)
                        slots[i]=ResolveFriendshipMaterial(slots[i]);
                    renderer.sharedMaterials=slots;
                    const string hi="_VegHi_",lo="_VegLow_";
                    int ix=name.IndexOf(hi,StringComparison.Ordinal),iy=name.IndexOf(lo,StringComparison.Ordinal);
                    if(ix>=0)
                    {
                        string key=name[(ix+hi.Length)..];var old=lod.GetValueOrDefault(key);
                        lod[key]=(renderer,old.lo);
                    }
                    else if(iy>=0)
                    {
                        string key=name[(iy+lo.Length)..];var old=lod.GetValueOrDefault(key);
                        lod[key]=(old.hi,renderer);
                    }
                }
                RegisterParkGround(site);
                if(surfaceCount!=1 || collisionCount<5 || lod.Count<10 || lod.Values.Any(x=>!x.hi || !x.lo))
                    throw new InvalidOperationException("Не хватает проверенных физических или растительных секций.");
                foreach(var pair in lod)
                {
                    var g=new GameObject("Растительность "+pair.Key);
                    g.transform.SetParent(site.transform,false);
                    var high=pair.Value.hi;var low=pair.Value.lo;
                    high.transform.SetParent(g.transform,true);low.transform.SetParent(g.transform,true);
                    var group=g.AddComponent<LODGroup>();
                    group.fadeMode=LODFadeMode.None;
                    group.SetLODs(new[]{new LOD(.18f,new Renderer[]{high}),new LOD(.012f,new Renderer[]{low})});
                    group.RecalculateBounds();
                }
                friendshipParkActive=true;
            }
            catch(Exception e)
            {
                if(Application.isPlaying)Destroy(anchor);else DestroyImmediate(anchor);
                friendshipChurch=friendshipShop=null;
                friendshipParkActive=false;
                Debug.LogError($"Парк Дружбы народов: {e.Message}. Сохранена прежняя карта.");
            }
        }
        // RenderHouse invokes this only for an unmodified exact raw ID; preserve any real user edit.
        private CityOverrides.Building FriendshipBuilding(House house, CityOverrides.Building changed)
        {
            if(changed!=null || !friendshipParkActive) return changed;
            GameObject model=house.Id==FriendshipChurchId ? friendshipChurch :
                house.Id==FriendshipShopId ? friendshipShop : null;
            if(!model)return changed;
            return new CityOverrides.Building{id=house.Id,model=model,blenderModel=true,modelScale=Vector2.one};
        }
        private static bool FriendshipClip(Vector3 a,Vector3 b,float minU,float maxU,float minV,float maxV,out float low,out float high)
        {
            var x=FriendshipLocal(a);var y=FriendshipLocal(b);float l=0,h=1;
            bool Slab(float a,float b,float min,float max)
            {
                float t=b-a;if(Mathf.Abs(t)<.00001f)return a>=min-1e-5f&&a<=max+1e-5f;
                float p=(min-a)/t,q=(max-a)/t;if(p>q)(p,q)=(q,p);
                l=Mathf.Max(l,p);h=Mathf.Min(h,q);return h-l>.000001f;
            }
            bool valid=Slab(x.x,y.x,minU,maxU)&&Slab(x.y,y.y,minV,maxV);
            low=l;high=h;return valid;
        }
        // Compose with the prior Raduga clipping: only remove old OSM spans inside our new
        // geometry. Remaining segments run through all pre-existing RenderRoad logic.
        private bool TryRenderFriendshipParkRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!friendshipParkActive||friendshipBypass||road.Profile!=null||!FriendshipAxes.ContainsKey(road.Id))return false;
            var cut=road.Id switch
            {
                "194385453056" => (-22f,23f,65f,121f),
                "558412734464" => (-35f,14f,160f,167f),
                "558412735488" => (-35f,98f,82f,226f),
                "558412736512" => (-9f,5f,69.4f,225f),
                _ => (-10000f,-9999f,0f,1f)
            };
            var pieces=new List<Vector3[]>();var run=new List<Vector3>();bool clipped=false;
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
                if(!FriendshipClip(a,b,cut.Item1,cut.Item2,cut.Item3,cut.Item4,out float lo,out float hi))
                {Segment(a,b);continue;}
                clipped=true;if(lo>.000001f)Segment(a,Vector3.Lerp(a,b,lo));
                Emit();if(hi<.999999f)Segment(Vector3.Lerp(a,b,hi),b);
            }
            Emit();if(!clipped)return false;
            friendshipBypass=true;
            try{foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);}
            finally{friendshipBypass=false;}
            return true;
        }
    }
}
