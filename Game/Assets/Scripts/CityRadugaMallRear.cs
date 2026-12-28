using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Independent rear surroundings & parking dressing. No edits to City.bytes,
    // FBX, house records, scene, native road axes, or the prior 858m road layer.
    public sealed partial class CityChunk
    {
        public const string RadugaMallRearRoot="Радуга · задняя парковка (RearSite)";
        public const string RadugaMallRearPreference="Panos.RadugaMall.RearSite.Enabled";
        private const string RadugaMallRearAsset="Kemerovo/RadugaMallRear";
        private const string RearMallId="350955214848";
        private const string RearFacadeMarker="Паркинг 2026 · наружная оболочка";
        private const string RearFrontRootName="Радуга · передняя парковка (FrontSite)";
        private static readonly Vector3 RearMallOrigin=new Vector3(765.5341187f,0f,444.4088135f);
        private static readonly Quaternion RearMallRotation=Quaternion.Euler(0,117.96887f,0);
        private static readonly Quaternion RearMallInverse=Quaternion.Inverse(RearMallRotation);
        private bool rearMallActive,rearMallBypass;
        public bool RadugaMallRearActive=>rearMallActive;
        private static Vector3 RearMallLocal(Vector3 cell)=>RearMallInverse*(cell-RearMallOrigin);
        private static readonly Dictionary<string,(byte kind,float width,Vector3[] points)> RearMallAxes=new(){
            {"191038895104",((byte)1,3.5000000f,new Vector3[]{new Vector3(728.8632812f,0.0000000f,38.6829834f),new Vector3(731.5380249f,0.0000000f,43.4474792f),new Vector3(734.2128296f,0.0000000f,48.2119751f),new Vector3(738.7617188f,0.0000000f,56.3152161f),new Vector3(743.3106079f,0.0000000f,64.4184570f),new Vector3(747.8594971f,0.0000000f,72.5216980f),new Vector3(752.4083862f,0.0000000f,80.6249313f),new Vector3(756.9572754f,0.0000000f,88.7281723f),new Vector3(761.5061646f,0.0000000f,96.8314133f),new Vector3(766.0550537f,0.0000000f,104.9346542f),new Vector3(770.6039429f,0.0000000f,113.0378952f),new Vector3(775.1528931f,0.0000000f,121.1411362f),new Vector3(779.7017822f,0.0000000f,129.2443695f),new Vector3(784.2506714f,0.0000000f,137.3476105f),new Vector3(788.7995605f,0.0000000f,145.4508514f),new Vector3(793.3484497f,0.0000000f,153.5540924f),new Vector3(797.8494873f,0.0000000f,161.7310486f),new Vector3(802.3505249f,0.0000000f,169.9080048f),new Vector3(806.8516235f,0.0000000f,178.0849762f),new Vector3(811.3526611f,0.0000000f,186.2619324f),new Vector3(815.8536987f,0.0000000f,194.4388885f),new Vector3(820.3547363f,0.0000000f,202.6158447f),new Vector3(824.8558350f,0.0000000f,210.7928162f),new Vector3(829.3568726f,0.0000000f,218.9697723f),new Vector3(833.8579102f,0.0000000f,227.1467285f),new Vector3(838.3589478f,0.0000000f,235.3236847f),new Vector3(842.8599854f,0.0000000f,243.5006561f),new Vector3(834.7889404f,0.0000000f,247.7998352f),new Vector3(826.7178345f,0.0000000f,252.0990143f),new Vector3(818.6467896f,0.0000000f,256.3981934f),new Vector3(810.5756836f,0.0000000f,260.6973572f),new Vector3(802.5046387f,0.0000000f,264.9965515f),new Vector3(793.8732910f,0.0000000f,269.6964722f),new Vector3(785.2419434f,0.0000000f,274.3963928f),new Vector3(776.6106567f,0.0000000f,279.0963440f),new Vector3(767.9793091f,0.0000000f,283.7962646f),new Vector3(759.3479614f,0.0000000f,288.4961853f),new Vector3(752.3565063f,0.0000000f,295.4091797f),new Vector3(745.3650513f,0.0000000f,302.3221436f),new Vector3(738.3735352f,0.0000000f,309.2351074f),new Vector3(730.3375244f,0.0000000f,313.4795837f),new Vector3(722.3015137f,0.0000000f,317.7240601f),new Vector3(714.2654419f,0.0000000f,321.9685364f),new Vector3(706.2294312f,0.0000000f,326.2130127f),new Vector3(698.1934204f,0.0000000f,330.4574890f),new Vector3(690.1573486f,0.0000000f,334.7019348f),new Vector3(682.1213379f,0.0000000f,338.9464111f)})},
            {"351261414400",((byte)1,3.5000000f,new Vector3[]{new Vector3(899.2070923f,0.0000000f,446.0473938f),new Vector3(890.4066162f,0.0000000f,450.7052002f),new Vector3(881.6061401f,0.0000000f,455.3630066f),new Vector3(872.8056641f,0.0000000f,460.0208435f),new Vector3(864.0051880f,0.0000000f,464.6786499f),new Vector3(855.2047119f,0.0000000f,469.3364563f),new Vector3(846.4042358f,0.0000000f,473.9942932f),new Vector3(837.6037598f,0.0000000f,478.6520996f),new Vector3(828.8032837f,0.0000000f,483.3099060f),new Vector3(820.0028076f,0.0000000f,487.9677124f),new Vector3(811.2023315f,0.0000000f,492.6255493f),new Vector3(802.4018555f,0.0000000f,497.2833557f),new Vector3(793.6013794f,0.0000000f,501.9411621f),new Vector3(787.2232666f,0.0000000f,505.3141479f),new Vector3(780.8451538f,0.0000000f,508.6871643f),new Vector3(774.4670410f,0.0000000f,512.0601807f),new Vector3(772.3676758f,0.0000000f,518.3163452f),new Vector3(769.9522095f,0.0000000f,523.1253662f),new Vector3(764.2548828f,0.0000000f,525.8192749f),new Vector3(758.5575562f,0.0000000f,528.5132446f)})},
            {"1203728225280",((byte)1,3.5000000f,new Vector3[]{new Vector3(972.8357544f,0.0000000f,363.3811646f),new Vector3(967.1131592f,0.0000000f,366.3923645f),new Vector3(961.3905640f,0.0000000f,369.4035645f),new Vector3(955.1146851f,0.0000000f,372.6485596f),new Vector3(948.8388062f,0.0000000f,375.8935242f),new Vector3(952.7402344f,0.0000000f,385.0495911f),new Vector3(956.6417236f,0.0000000f,394.2056580f),new Vector3(949.1865845f,0.0000000f,398.5216980f),new Vector3(941.7313843f,0.0000000f,402.8377380f),new Vector3(934.2761841f,0.0000000f,407.1537781f),new Vector3(926.8209839f,0.0000000f,411.4698181f),new Vector3(919.3657837f,0.0000000f,415.7858582f),new Vector3(911.9106445f,0.0000000f,420.1018677f),new Vector3(904.4554443f,0.0000000f,424.4179077f),new Vector3(906.2955322f,0.0000000f,431.6926880f),new Vector3(908.1356201f,0.0000000f,438.9674377f),new Vector3(903.6713257f,0.0000000f,442.5074158f),new Vector3(899.2070923f,0.0000000f,446.0473938f)})},
            {"1262436093952",((byte)1,3.5000000f,new Vector3[]{new Vector3(991.1923218f,0.0000000f,396.5767822f),new Vector3(982.4724731f,0.0000000f,401.1742859f),new Vector3(974.2128296f,0.0000000f,405.3735352f),new Vector3(965.9531860f,0.0000000f,409.5727844f),new Vector3(957.6935425f,0.0000000f,413.7720032f),new Vector3(949.4338989f,0.0000000f,417.9712524f),new Vector3(941.1741943f,0.0000000f,422.1705017f),new Vector3(932.9145508f,0.0000000f,426.3697205f),new Vector3(924.6549072f,0.0000000f,430.5689697f),new Vector3(916.3952637f,0.0000000f,434.7681885f),new Vector3(908.1356201f,0.0000000f,438.9674377f)})},
            {"1262436094976",((byte)1,3.5000000f,new Vector3[]{new Vector3(904.4554443f,0.0000000f,424.4179077f),new Vector3(900.2413940f,0.0000000f,416.9276733f),new Vector3(896.0273438f,0.0000000f,409.4374390f),new Vector3(891.8132935f,0.0000000f,401.9471741f),new Vector3(887.5993042f,0.0000000f,394.4569397f),new Vector3(883.3852539f,0.0000000f,386.9666748f),new Vector3(879.1712036f,0.0000000f,379.4764404f),new Vector3(874.9571533f,0.0000000f,371.9862061f),new Vector3(866.7549438f,0.0000000f,376.4056091f),new Vector3(858.5526733f,0.0000000f,380.8250122f),new Vector3(850.3504028f,0.0000000f,385.2444153f),new Vector3(842.1481934f,0.0000000f,389.6638184f),new Vector3(833.9459229f,0.0000000f,394.0832214f),new Vector3(825.7437134f,0.0000000f,398.5026245f),new Vector3(817.5414429f,0.0000000f,402.9220276f),new Vector3(813.0424194f,0.0000000f,394.6203308f),new Vector3(808.5433960f,0.0000000f,386.3186340f),new Vector3(804.0443115f,0.0000000f,378.0169678f),new Vector3(799.5452881f,0.0000000f,369.7152710f),new Vector3(807.1807251f,0.0000000f,365.3765564f),new Vector3(814.8161011f,0.0000000f,361.0378723f),new Vector3(822.4515381f,0.0000000f,356.6991882f),new Vector3(830.0869141f,0.0000000f,352.3604736f)})},
            {"1494009838592",((byte)0,1.8000000f,new Vector3[]{new Vector3(988.6630249f,0.0000000f,413.9538269f),new Vector3(985.5677490f,0.0000000f,407.5640564f),new Vector3(982.4724731f,0.0000000f,401.1742859f),new Vector3(979.2254639f,0.0000000f,394.4728394f),new Vector3(975.9784546f,0.0000000f,387.7713623f),new Vector3(971.1158447f,0.0000000f,381.6487732f),new Vector3(966.2531738f,0.0000000f,375.5261841f),new Vector3(961.3905640f,0.0000000f,369.4035645f),new Vector3(955.7212524f,0.0000000f,362.2647705f),new Vector3(950.0519409f,0.0000000f,355.1259766f),new Vector3(944.3826294f,0.0000000f,347.9871826f),new Vector3(938.7133179f,0.0000000f,340.8483887f),new Vector3(933.0440674f,0.0000000f,333.7095947f),new Vector3(927.3747559f,0.0000000f,326.5708313f),new Vector3(921.7054443f,0.0000000f,319.4320374f),new Vector3(911.8663330f,0.0000000f,318.5859985f),new Vector3(903.0950317f,0.0000000f,323.3584290f),new Vector3(894.3236694f,0.0000000f,328.1308899f),new Vector3(885.5523071f,0.0000000f,332.9033203f),new Vector3(876.7810059f,0.0000000f,337.6757812f),new Vector3(868.0096436f,0.0000000f,342.4482422f),new Vector3(859.2382812f,0.0000000f,347.2206726f),new Vector3(850.4669800f,0.0000000f,351.9931335f),new Vector3(843.6735840f,0.0000000f,352.1155701f),new Vector3(836.8802490f,0.0000000f,352.2380371f),new Vector3(830.0869141f,0.0000000f,352.3604736f)})},
            {"1602923641856",((byte)1,3.5000000f,new Vector3[]{new Vector3(738.3735352f,0.0000000f,309.2351074f),new Vector3(742.8251343f,0.0000000f,316.3262024f),new Vector3(747.2767944f,0.0000000f,323.4172668f),new Vector3(751.7283936f,0.0000000f,330.5083618f),new Vector3(756.1799927f,0.0000000f,337.5994568f),new Vector3(763.1693726f,0.0000000f,334.2524414f),new Vector3(770.1587524f,0.0000000f,330.9053955f),new Vector3(777.1481323f,0.0000000f,327.5583801f),new Vector3(781.6275635f,0.0000000f,335.9897461f),new Vector3(786.1069946f,0.0000000f,344.4211426f),new Vector3(790.5864258f,0.0000000f,352.8525085f),new Vector3(795.0658569f,0.0000000f,361.2839050f),new Vector3(799.5452881f,0.0000000f,369.7152710f)})},
        };
        private static readonly Dictionary<string,(float minX,float maxX,float minZ,float maxZ)> RearMallCuts=new(){
            {"351261414400",(-999.0000000f,999.0000000f,28.0000000f,999.0000000f)},
            {"1203728225280",(-100.0000000f,-25.0000000f,116.0000000f,144.0000000f)},
            {"1262436093952",(-100.0000000f,-40.0000000f,127.0000000f,144.0000000f)},
            {"1262436094976",(-999.0000000f,999.0000000f,-999.0000000f,999.0000000f)},
            {"1494009838592",(35.0000000f,55.0000000f,98.0000000f,145.0000000f)},
            {"191038895104",(125.0000000f,148.0000000f,28.0000000f,70.0000000f)},
            {"1602923641856",(-999.0000000f,999.0000000f,-999.0000000f,999.0000000f)},
        };

        // Local Liang–Barsky clip. Never call the previous stage's rotated
        // station clipper here: this independent frame follows the mall.
        private static bool RearMallClip(Vector3 a,Vector3 b,float minX,float maxX,float minZ,float maxZ,out float low,out float high)
        {
            a=RearMallLocal(a);b=RearMallLocal(b);float l=0,h=1;
            bool E(float p,float q)
            {
                if(Mathf.Abs(p)<.00001f)return q>=-.00001f;
                float r=q/p;
                if(p<0)l=Mathf.Max(l,r);else h=Mathf.Min(h,r);
                return l<=h;
            }
            bool valid=E(a.x-b.x,a.x-minX)&&E(b.x-a.x,maxX-a.x)&&
                E(a.z-b.z,a.z-minZ)&&E(b.z-a.z,maxZ-a.z)&&h-l>.000001f;
            low=l;high=h;return valid;
        }

        private bool RearMallEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(RadugaMallRearPreference,true))return false;
#endif
            if(!edits||Cell!=new Vector2Int(0,1))return false;
            var model=edits.buildings.Find(b=>b.id==RearMallId);
            if(model==null||model.deleted||!model.model||model.blenderModel||
                Mathf.Abs(Mathf.DeltaAngle(model.rotationY,117.96887f))>.08f||
                (model.offset-new Vector3(-34.74788f,0,30.40486f)).sqrMagnitude>.0025f||
                (model.modelScale-Vector2.one).sqrMagnitude>.0002f||model.modelHeight>.01f)return false;
            if(!model.model.GetComponentsInChildren<Transform>(true).Any(t=>t.name.StartsWith(RearFacadeMarker,StringComparison.Ordinal)))return false;
            foreach(var pair in RearMallAxes)
            {
                var source=Roads.Find(r=>r.Id==pair.Key);var baseline=pair.Value;
                if(source==null||source.Profile!=null||source.Kind!=baseline.kind||
                    Mathf.Abs(source.Width-baseline.width)>.001f||source.Points.Length!=baseline.points.Length)return false;
                for(int i=0;i<source.Points.Length;i++)
                    if((source.Points[i]-baseline.points[i]).sqrMagnitude>.0016f)return false;
            }
            bool Changed(CityOverrides e)=>e&&e.roads.Exists(r=>r.cell==Cell&&RearMallAxes.ContainsKey(r.id));
            if(Changed(edits)||Changed(overrides))return false;
            foreach(var road in Roads)
                if(road.Id.StartsWith("manual-")&&road.Points.Length>=2)
                    for(int i=1;i<road.Points.Length;i++)
                        if(RearMallClip(road.Points[i-1],road.Points[i],-80,146,28,145,out _,out _))return false;
            return true;
        }

        private static (int material,Color color) RearMallMaterial(string m)
        {
            return m switch
            {
                "PaversRed"=>(2,new Color(.49f,.38f,.33f)),
                "Plaza"=>(2,new Color(.55f,.53f,.49f)),
                "PlazaJoint"=>(2,new Color(.49f,.476f,.445f)),
                "RoadPatch"=>(3,new Color(.353f,.352f,.343f)),
                "RoadDark"=>(3,new Color(.298f,.30f,.294f)),
                "Soil"=>(8,new Color(.37f,.29f,.20f)),
                _=>JunctionMaterial(m)
            };
        }

        private void PrepareRadugaMallRear(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!RearMallEligible(edits))return;
            var asset=Resources.Load<TextAsset>(RadugaMallRearAsset);
            if(!asset)return;
            StagePart[] parts;
            try{parts=ReadStage(asset);}
            catch(Exception e){Debug.LogError($"Радуга, двор: {e.Message}. Сохранена исходная карта.");return;}
            var root=new GameObject(RadugaMallRearRoot){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);
            root.transform.SetLocalPositionAndRotation(RearMallOrigin,RearMallRotation);
            var created=new List<Mesh>();var registered=new List<Collider>();
#if UNITY_EDITOR
            var segments=new List<(Vector3 a,Vector3 b,Road source)>();
            foreach(var r in Roads.Where(r=>RearMallAxes.ContainsKey(r.Id)))
            {
                var cut=RearMallCuts[r.Id];
                for(int k=1;k<r.Points.Length;k++)
                {
                    var a=r.Points[k-1];var b=r.Points[k];
                    if(RearMallClip(a,b,cut.minX,cut.maxX,cut.minZ,cut.maxZ,out float l,out float h))
                        segments.Add((Vector3.Lerp(a,b,l),Vector3.Lerp(a,b,h),r));
                }
            }
            Road Owner(Vector3 local,bool asphalt)
            {
                local.y=0f;Road best=null;float nearest=float.MaxValue;
                foreach(var e in segments)
                {
                    if(asphalt&&e.source.Kind==0)continue;
                    var d=e.b-e.a;
                    if(d.sqrMagnitude<.00001f)continue;
                    var q=e.a+d*Mathf.Clamp01(Vector3.Dot(local-e.a,d)/d.sqrMagnitude);
                    float v=(local-q).sqrMagnitude;
                    if(v<nearest){nearest=v;best=e.source;}
                }
                return best;
            }
#endif
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Слой не должен содержать здания.");
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                    created.Add(mesh);mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;
                    mesh.RecalculateNormals();mesh.RecalculateBounds();
                    bool isRoad=p.name.StartsWith("rear_asphalt",StringComparison.Ordinal);
                    bool isSoil=p.material=="Grass"||p.material=="Soil";
                    string label=isRoad?"Дорожное полотно":isSoil?"Ручное покрытие":p.name;
                    var ob=new GameObject(label){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
                    ob.transform.SetParent(root.transform,false);
                    ob.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var renderer=ob.AddComponent<MeshRenderer>();var (index,color)=RearMallMaterial(p.material);
                    renderer.sharedMaterial=palette[index];
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);
                    if(p.material=="PaversRed")
                    {
                        var sharedPavers=Resources.Load<Texture2D>("Kemerovo/RadugaFrontPavers");
                        if(sharedPavers){block.SetTexture("_BaseMap",sharedPavers);block.SetColor("_BaseColor",Color.white);}
                    }
                    renderer.SetPropertyBlock(block);
                    if(!p.solid&&p.material!="Steel"&&!p.name.StartsWith("temple_fence"))renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var collider=ob.AddComponent<MeshCollider>();collider.sharedMesh=mesh;
                        collider.sharedMaterial=physics[p.material=="Grass"?0:p.material=="Soil"?1:2];registered.Add(collider);
                        if(isSoil)Soil.Add(collider);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)
                        {
                            var faces=new List<(int first,int end,Road road,Vector3[] corners)>(p.triangles.Length/3);
                            for(int i=0;i<p.triangles.Length;i+=3)
                            {
                                var a=RearMallOrigin+RearMallRotation*p.vertices[p.triangles[i]];
                                var b=RearMallOrigin+RearMallRotation*p.vertices[p.triangles[i+1]];
                                var c=RearMallOrigin+RearMallRotation*p.vertices[p.triangles[i+2]];
                                var owner=Owner((a+b+c)/3,isRoad);
                                if(owner!=null)faces.Add((i/3,i/3+1,owner,new[]{a,b,c}));
                            }
                            if(faces.Count>0)roadFaces[collider]=faces;
                        }
#endif
                    }
                }
                // Low-poly collision for the observed public fence only:
                // one box per continuous visual segment, no thousands of rod colliders.
                if(collision)
                {
                    float FenceX(float z){float f=(z-28f)/43.6f;float r=Mathf.SmoothStep(0f,1f,Mathf.Clamp01((z-28f)/16f));return Mathf.Max(Mathf.Lerp(-73.36f,-71.22f,f),Mathf.Lerp(-67f,-68.9f,r)-2.4f);}
                    foreach(var zRange in new[]{new Vector2(28.6f,46.6f),new Vector2(49.9f,69.8f)})
                    {
                        int n=Mathf.CeilToInt((zRange.y-zRange.x)/2.1f);
                        for(int i=0;i<n;i++)
                        {
                            float za=Mathf.Lerp(zRange.x,zRange.y,i/(float)n),zb=Mathf.Lerp(zRange.x,zRange.y,(i+1)/(float)n);
                            var a=new Vector3(FenceX(za),0,za);var b=new Vector3(FenceX(zb),0,zb);
                            var ob=new GameObject("Ограждение — коллизия"){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
                            ob.transform.SetParent(root.transform,false);
                            ob.transform.SetLocalPositionAndRotation((a+b)*.5f+Vector3.up*.83f,Quaternion.LookRotation(b-a));
                            var box=ob.AddComponent<BoxCollider>();box.size=new Vector3(.10f,1.52f,(b-a).magnitude);box.sharedMaterial=physics[2];registered.Add(box);
                        }
                    }
                }
                ownedMeshes.AddRange(created);
                rearMallActive=true;
            }
            catch(Exception e)
            {
                foreach(var c in registered){Soil.Remove(c);
#if UNITY_EDITOR
                    roadFaces.Remove(c);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var m in created)if(Application.isPlaying)Destroy(m);else DestroyImmediate(m);
                Debug.LogError($"Радуга, двор: {e.Message}. Сохранена исходная карта.");
            }
        }

        private bool TryRenderRadugaMallRearRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!rearMallActive||rearMallBypass||road.Profile!=null||!RearMallCuts.TryGetValue(road.Id,out var cut))return false;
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
                if(!RearMallClip(a,b,cut.minX,cut.maxX,cut.minZ,cut.maxZ,out float lo,out float hi)){Segment(a,b);continue;}
                clipped=true;
                if(lo>.000001f)Segment(a,Vector3.Lerp(a,b,lo));
                Emit();if(hi<.999999f)Segment(Vector3.Lerp(a,b,hi),b);
            }
            Emit();if(!clipped)return false;
            rearMallBypass=true;
            try{foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);}
            finally{rearMallBypass=false;}
            return true;
        }

        // Old outdoor modules in the FBX are preserved in source and restored
        // automatically when this layer is disabled/rebuilt. The building,
        // three deck slabs, columns, ramps, fixtures and tenant meshes are untouched.
        private void FinishRadugaMallRear(Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!rearMallActive)return;
            var mall=Houses.Find(h=>h.Id==RearMallId);
            if(mall==null||!mall.Model)return;
            foreach(var r in mall.Model.GetComponentsInChildren<MeshRenderer>(true))
            {
                string n=r.gameObject.name;
                bool oldOutdoor=n.StartsWith("Двор · проезды и открытые места",StringComparison.Ordinal);
                bool oldPaint=n.StartsWith("Крытая парковка · рампы и разметка",StringComparison.Ordinal)&&
                    (n.Contains("белая разметка")||r.sharedMaterials.Any(m=>m&&m.name.Contains("белая разметка")));
                if(!oldOutdoor&&!oldPaint)continue;
                r.enabled=false;
                foreach(var c in r.GetComponents<Collider>())c.enabled=false;
            }
            // One of the legacy asphalt rectangles extended across the front
            // stage's boundary. Maintain its exact up-to-plane fallback if
            // the front visual layer is not enabled/available.
            if(transform.Find(RearFrontRootName))return;
            var root=transform.Find(RadugaMallRearRoot);if(!root)return;
            var ob=new GameObject("Резервная полоска прежнего покрытия"){hideFlags=HideFlags.DontSave};
            ob.transform.SetParent(root,false);
            var mesh=new Mesh{name="legacy_front_side_asphalt_fallback"};
            mesh.vertices=new[]{new Vector3(-62,.016f,-16),new Vector3(-56,.016f,-16),new Vector3(-56,.016f,28),new Vector3(-62,.016f,28)};
            mesh.triangles=new[]{0,2,1,0,3,2};
            mesh.uv=mesh.vertices.Select(v=>new Vector2(v.x,v.z)*.2f).ToArray();
            mesh.RecalculateNormals();mesh.RecalculateBounds();ownedMeshes.Add(mesh);
            ob.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=ob.AddComponent<MeshRenderer>();renderer.sharedMaterial=palette[3];
            var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",CityRoadKit.Tint(CityRoadKit.Style.Asphalt));renderer.SetPropertyBlock(block);
            if(collision){var c=ob.AddComponent<MeshCollider>();c.sharedMesh=mesh;c.sharedMaterial=physics[2];}
        }
    }
}
