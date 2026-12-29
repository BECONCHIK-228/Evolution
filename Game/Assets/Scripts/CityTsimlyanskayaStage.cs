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
        public const string JunctionStagePreference="Panos.TsimlyanskayaStage.Enabled";
        private const string JunctionAsset="Kemerovo/TsimlyanskayaStage";
        private const float JunctionEnd=400f, JunctionWest=-43f, JunctionEast=55f;
        private bool junctionActive,junctionBypass;
        public bool TsimlyanskayaStageActive=>junctionActive;
        private static readonly string[] JunctionIDs={
            "258312743936","1363121982464","222115135488","258312744960",
            "88256724992","188392946688","191038894080","1012343452672",
            "1411319311360","1411319308288","1411319312384","1456583255040","1456583256064"};
        private static readonly HashSet<string> JunctionIdSet=new(JunctionIDs);
        // Current source-local points captured from the verified Unity map;
        // every relevant source axis and its existing joins are guarded.
        private static readonly Dictionary<string,(byte kind,float width,int count,(int index,Vector3 point)[] samples)> JunctionExpected=new(){
            {"258312743936",((byte)2,9.0000000f,107,new (int,Vector3)[]{(0,new Vector3(545.4871216f,0,135.0972290f)),(1,new Vector3(550.1542358f,0,143.6564026f)),(2,new Vector3(554.8213501f,0,152.2155762f)),(3,new Vector3(559.4884644f,0,160.7747498f)),(4,new Vector3(564.1555786f,0,169.3339233f)),(106,new Vector3(1024.0000000f,0,1016.2396851f))})},
            {"1363121982464",((byte)2,9.0000000f,82,new (int,Vector3)[]{(0,new Vector3(833.6469116f,0,701.2930298f)),(75,new Vector3(554.1437378f,0,182.3414459f)),(76,new Vector3(549.7174072f,0,174.2930145f)),(77,new Vector3(545.2911377f,0,166.2445679f)),(78,new Vector3(540.8648071f,0,158.1961365f)),(79,new Vector3(536.4384766f,0,150.1477051f)),(80,new Vector3(532.0121460f,0,142.0992584f)),(81,new Vector3(527.5858154f,0,134.0508270f))})},
            {"222115135488",((byte)2,9.0000000f,17,new (int,Vector3)[]{(0,new Vector3(476.1418762f,0,0.0000000f)),(1,new Vector3(480.4759521f,0,8.4435768f)),(2,new Vector3(484.8100281f,0,16.8871536f)),(3,new Vector3(489.1441040f,0,25.3307323f)),(4,new Vector3(493.4781799f,0,33.7743073f)),(5,new Vector3(497.8122559f,0,42.2178879f)),(6,new Vector3(502.1463318f,0,50.6614647f)),(7,new Vector3(506.4804382f,0,59.1050415f)),(8,new Vector3(510.8145142f,0,67.5486145f)),(9,new Vector3(515.1485596f,0,75.9921951f)),(10,new Vector3(519.4826660f,0,84.4357758f)),(11,new Vector3(523.8167114f,0,92.8793488f)),(12,new Vector3(528.1508179f,0,101.3229294f)),(13,new Vector3(532.4849243f,0,109.7665024f)),(14,new Vector3(536.8189697f,0,118.2100830f)),(15,new Vector3(541.1530762f,0,126.6536560f)),(16,new Vector3(545.4871216f,0,135.0972290f))})},
            {"258312744960",((byte)2,9.0000000f,17,new (int,Vector3)[]{(0,new Vector3(527.5858154f,0,134.0508270f)),(1,new Vector3(523.2330322f,0,125.7268753f)),(2,new Vector3(518.8801880f,0,117.4029236f)),(3,new Vector3(514.5274048f,0,109.0789719f)),(4,new Vector3(510.1745911f,0,100.7550125f)),(5,new Vector3(505.8217773f,0,92.4310608f)),(6,new Vector3(501.4689636f,0,84.1071091f)),(7,new Vector3(497.1161499f,0,75.7831573f)),(8,new Vector3(492.7633362f,0,67.4592056f)),(9,new Vector3(488.1980591f,0,59.0268021f)),(10,new Vector3(483.6327820f,0,50.5944023f)),(11,new Vector3(479.0675354f,0,42.1620026f)),(12,new Vector3(474.5022583f,0,33.7296028f)),(13,new Vector3(469.9369812f,0,25.2972012f)),(14,new Vector3(465.3717041f,0,16.8648014f)),(15,new Vector3(460.8064575f,0,8.4324007f)),(16,new Vector3(456.2411804f,0,0.0000000f))})},
            {"88256724992",((byte)2,7.0000000f,28,new (int,Vector3)[]{(0,new Vector3(527.5858154f,0,134.0508270f)),(1,new Vector3(521.0127563f,0,137.3236389f)),(2,new Vector3(514.4396362f,0,140.5964508f)),(3,new Vector3(507.3680725f,0,144.2366028f)),(4,new Vector3(500.2965088f,0,147.8767700f)),(5,new Vector3(493.2249146f,0,151.5169373f)),(6,new Vector3(485.3948669f,0,156.1017303f)),(7,new Vector3(477.5647888f,0,160.6865234f)),(27,new Vector3(317.4936829f,0,248.9776001f))})},
            {"188392946688",((byte)2,7.0000000f,28,new (int,Vector3)[]{(0,new Vector3(760.3091431f,0,12.1999559f)),(20,new Vector3(607.0983276f,0,103.5380173f)),(21,new Vector3(598.2615356f,0,108.2134552f)),(22,new Vector3(589.4246826f,0,112.8888931f)),(23,new Vector3(580.5878296f,0,117.5643387f)),(24,new Vector3(571.7510376f,0,122.2397766f)),(25,new Vector3(562.9141846f,0,126.9152145f)),(26,new Vector3(554.2006836f,0,131.0062256f)),(27,new Vector3(545.4871216f,0,135.0972290f))})},
            {"191038894080",((byte)2,7.0000000f,4,new (int,Vector3)[]{(0,new Vector3(545.4871216f,0,135.0972290f)),(1,new Vector3(538.6769409f,0,134.6964874f)),(2,new Vector3(535.5342407f,0,134.5183716f)),(3,new Vector3(527.5858154f,0,134.0508270f))})},
            {"1012343452672",((byte)1,3.5000000f,17,new (int,Vector3)[]{(0,new Vector3(608.6001587f,0,87.1294479f)),(1,new Vector3(600.0620728f,0,91.4848404f)),(2,new Vector3(591.5240479f,0,95.8402405f)),(3,new Vector3(582.9859619f,0,100.1956329f)),(4,new Vector3(574.4479370f,0,104.5510254f)),(5,new Vector3(569.7897339f,0,95.8384399f)),(6,new Vector3(565.1315918f,0,87.1258545f)),(7,new Vector3(560.4733887f,0,78.4132690f)),(8,new Vector3(555.8151855f,0,69.7006836f)),(9,new Vector3(551.1570435f,0,60.9880981f)),(10,new Vector3(546.4988403f,0,52.2755127f)),(11,new Vector3(541.8406982f,0,43.5629272f)),(12,new Vector3(537.1824951f,0,34.8503418f)),(13,new Vector3(532.5243530f,0,26.1377563f)),(14,new Vector3(527.8661499f,0,17.4251709f)),(15,new Vector3(523.2079468f,0,8.7125854f)),(16,new Vector3(518.5498047f,0,0.0000000f))})},
            {"1411319311360",((byte)0,1.8000000f,50,new (int,Vector3)[]{(0,new Vector3(565.6205444f,0,131.7799072f)),(1,new Vector3(565.7881470f,0,137.1009979f)),(2,new Vector3(565.9556885f,0,142.4220886f)),(3,new Vector3(567.5955200f,0,150.4742432f)),(4,new Vector3(569.2354126f,0,158.5263824f)),(5,new Vector3(570.8752441f,0,166.5785370f)),(49,new Vector3(769.9522095f,0,523.1253662f))})},
            {"1411319308288",((byte)0,1.8000000f,3,new (int,Vector3)[]{(0,new Vector3(559.6829834f,0,121.0931778f)),(1,new Vector3(562.9141846f,0,126.9152145f)),(2,new Vector3(565.6205444f,0,131.7799072f))})},
            {"1411319312384",((byte)0,1.8000000f,16,new (int,Vector3)[]{(0,new Vector3(487.0567932f,0,0.0000000f)),(1,new Vector3(491.7396851f,0,8.6109753f)),(2,new Vector3(496.4225464f,0,17.2219505f)),(3,new Vector3(501.1054382f,0,25.8329258f)),(4,new Vector3(505.7883301f,0,34.4439011f)),(5,new Vector3(510.4711914f,0,43.0548744f)),(6,new Vector3(515.1540527f,0,51.6658516f)),(7,new Vector3(519.8369751f,0,60.2768250f)),(8,new Vector3(524.5198364f,0,68.8878021f)),(9,new Vector3(529.2026978f,0,77.4987793f)),(10,new Vector3(533.8856201f,0,86.1097488f)),(11,new Vector3(538.5684814f,0,94.7207260f)),(12,new Vector3(543.2513428f,0,103.3317032f)),(13,new Vector3(547.9342651f,0,111.9426727f)),(14,new Vector3(553.8085938f,0,116.5179291f)),(15,new Vector3(559.6829834f,0,121.0931778f))})},
            {"1456583255040",((byte)0,1.8000000f,18,new (int,Vector3)[]{(0,new Vector3(441.5213623f,0,0.0000000f)),(2,new Vector3(450.1859741f,0,16.1322079f)),(3,new Vector3(454.5182495f,0,24.1983128f)),(4,new Vector3(458.8505554f,0,32.2644157f)),(5,new Vector3(463.1828613f,0,40.3305206f)),(6,new Vector3(466.5089111f,0,49.6591377f)),(7,new Vector3(469.8349915f,0,58.9877510f)),(8,new Vector3(474.2410583f,0,67.1987152f)),(9,new Vector3(478.6471558f,0,75.4096756f)),(10,new Vector3(483.0532532f,0,83.6206436f)),(11,new Vector3(487.4593201f,0,91.8316040f)),(12,new Vector3(491.8654175f,0,100.0425644f)),(13,new Vector3(495.7163086f,0,107.1364365f)),(14,new Vector3(499.5671997f,0,114.2303009f)),(15,new Vector3(503.4181213f,0,121.3241653f)),(16,new Vector3(507.2690125f,0,128.4180298f)),(17,new Vector3(511.8344421f,0,136.2549591f))})},
            {"1456583256064",((byte)0,1.8000000f,3,new (int,Vector3)[]{(0,new Vector3(511.8344421f,0,136.2549591f)),(1,new Vector3(514.4396362f,0,140.5964508f)),(2,new Vector3(515.6853638f,0,142.6669922f))})},
        };
        private bool JunctionEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(JunctionStagePreference,true))return false;
#endif
            if(!stageActive||Cell!=new Vector2Int(0,1)||!edits||edits.raduga==null||!edits.raduga.markings||
                !edits.raduga.tramTracks||!edits.raduga.sidewalks||!edits.raduga.contactWires||!edits.raduga.streetLights)return false;
            foreach(var pair in JunctionExpected)
            {
                var road=Roads.Find(r=>r.Id==pair.Key);
                if(road==null||road.Profile!=null||road.Kind!=pair.Value.kind||
                    Mathf.Abs(road.Width-pair.Value.width)>.001f||road.Points.Length!=pair.Value.count)return false;
                foreach(var e in pair.Value.samples)
                    if(Vector3.Distance(road.Points[e.index],e.point)>.045f)return false;
            }
            // Existing two Raduga axes are already verified by both stages.
            // Every other independently edited road or finish has priority.
            bool Conflicts(CityOverrides source)
            {
                if(!source)return false;
                return source.roads.Exists(r=>r.cell==Cell&&JunctionIdSet.Contains(r.id)&&
                    (r.id!=RadugaNorth&&r.id!=RadugaSouth||r.pavement.Active||r.walk.Active||r.profile!=null));
            }
            if(Conflicts(edits)||Conflicts(overrides))return false;
            foreach(var road in Roads)
            {
                if(!road.Id.StartsWith("manual-")||road.Id==StageNorthId||road.Id==StageSouthId)continue;
                for(int i=1;i<road.Points.Length;i++)
                {
                    if(StageClip(road.Points[i-1],road.Points[i],StageLength,JunctionEnd,-29,29,out _,out _)
                      ||StageClip(road.Points[i-1],road.Points[i],255,291,JunctionWest-2,JunctionEast+2,out _,out _))return false;
                }
            }
            return true;
        }

        private static (int material,Color color) JunctionMaterial(string material)
        {
            return material switch {
                "Gravel"=>(2,CityRoadKit.Tint(CityRoadKit.Style.Gravel)),
                "SignalRed"=>(4,new Color(.65f,.025f,.02f)),
                "SignalAmber"=>(4,new Color(.85f,.45f,.025f)),
                "SignalGreen"=>(4,new Color(.02f,.42f,.18f)),
                _=>StageMaterial(material)
            };
        }

        private void PrepareTsimlyanskayaStage(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!JunctionEligible(edits))return;
            var asset=Resources.Load<TextAsset>(JunctionAsset);
            if(!asset)return;
            StagePart[] parts;
            try {parts=ReadHeavyStage(asset,ref tsimlyanskayaReadCache);}
            catch(Exception e){Debug.LogError($"Цимлянская: {e.Message}. Сохранена исходная карта.");return;}
            var root=new GameObject("Цимлянская — детальный перекрёсток · 157 м"){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);
            var rotation=Quaternion.LookRotation(StageForward);
            root.transform.SetLocalPositionAndRotation(StageStart,rotation);
            var created=new List<Mesh>();
            var registered=new List<Collider>();
#if UNITY_EDITOR
            // Map every generated face to an original source road: editing is
            // possible, and changing the underlying axis invokes safe fallback.
            var sourceSegments=new List<(Vector3 a,Vector3 b,Road road)>();
            foreach(var road in Roads.Where(r=>JunctionIdSet.Contains(r.Id)))
                for(int i=1;i<road.Points.Length;i++)
                {
                    var a=road.Points[i-1];var b=road.Points[i];
                    if(StageClip(a,b,StageLength-2,JunctionEnd+3,JunctionWest-3,JunctionEast+3,out _,out _))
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
                    renderer.sharedMaterial=palette[index];
                    if(p.material=="Glass")
                    {
                        var glass=Resources.Load<Material>("RoadKit/Materials/Glass");
                        if(glass)renderer.sharedMaterial=glass;
                    }
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);CityStageMaterialCache.Apply(root, renderer, block, palette);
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
                            // EastJoinThroat can mutate this stage's mesh and the
                            // explicit selection corners after ownership is chosen.
                            // Keep the original eager representation for exactly
                            // those parts its own vertex transform can move.
                            if(p.vertices.Any(v=>(EastThroatVertex(v)-v).sqrMagnitude>=1e-12f))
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
                            else RegisterStageFaces(collider,p,StageStart,rotation,point=>Owner(point,isRoad));
                        }
#endif
                    }
                }
                ownedMeshes.AddRange(created);
                junctionActive=true;
            }
            catch(Exception e)
            {
                foreach(var collider in registered){
                    Soil.Remove(collider);
#if UNITY_EDITOR
                    roadFaces.Remove(collider);stageFaces.Remove(collider);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var mesh in created)if(Application.isPlaying)Destroy(mesh);else DestroyImmediate(mesh);
                Debug.LogError($"Цимлянская: {e.Message}. Сохранена исходная карта.");
            }
        }

        // Clip each explicitly selected source axis only to the modeled region.
        // Exact unchanged pieces are rendered by the game's original routines.
        private bool TryRenderTsimlyanskayaRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!junctionActive||junctionBypass||road.Profile!=null||!JunctionIdSet.Contains(road.Id))return false;
            float minT=StageLength,maxT=JunctionEnd,minX=-1000,maxX=1000;
            switch(road.Id)
            {
                case "88256724992":minX=JunctionWest;minT=260;maxT=290;break;
                case "188392946688":maxX=JunctionEast;minT=250;maxT=283;break;
                case "1012343452672":maxX=JunctionEast;minX=0;minT=274;maxT=285;break;
                case "191038894080":return true;
            }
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
            junctionBypass=true;
            try
            {
                foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);
            }
            finally{junctionBypass=false;}
            return true;
        }
    }
}
