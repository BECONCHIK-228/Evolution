using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Panoramic stage 1: a reversible detailed skin on the two authored
    // avenue sections. Underlying Road objects, ManualEdits and CityData remain.
    public sealed partial class CityChunk
    {
        private const string StageNorthId="manual-4067670d53f44dcda484b83d687f7184";
        private const string StageSouthId="manual-d85f80352cfe49448618ece47bcdb5a2";
        private const string StageAsset="Kemerovo/RadugaSouthStage";
        public const string SouthStagePreference="Panos.RadugaSouthStage.Enabled";
        private const float StageWidth=23.234806f, StageBed=5.2348056f;
        private const float StageLength=243.2196058f, StageFirst=150.314415f;
        private static readonly Vector3 StageStart=new(667.3954f,0,374.01343f);
        private static readonly Vector3 StageForward=new(.479626466f,0,.877472765f);
        private static readonly Vector3 StageRight=new(.877472765f,0,-.479626466f);
        private static readonly Vector3[] StageExpectedA={
            new(595.3539f,0,242.08752f),new(619.36774f,0,286.06287f),
            new(643.38153f,0,330.0381f),new(667.3954f,0,374.01343f)};
        private static readonly Vector3[] StageExpectedB={
            new(550.74084f,0,160.59485f),new(553.15344f,0,165.00786f),
            new(556.0329f,0,170.26624f),new(559.3089f,0,176.24248f),
            new(562.8718f,0,182.73819f),new(566.5836f,0,189.50362f),
            new(570.29175f,0,196.26239f),new(573.8439f,0,202.73874f),
            new(577.1033f,0,208.68484f),new(579.89905f,0,213.79068f),
            new(582.2487f,0,218.08862f),new(595.3539f,0,242.08752f)};
        private static readonly HashSet<string> StageSideRoads=new(){
            "1602923639808","191038892032","194199497728","1411319311360"};
        private bool stageActive,stageBypass;
        private Road stageA,stageB;
        public bool RadugaSouthStageActive=>stageActive;

        private static float StageT(Vector3 p)=>-Vector3.Dot(p-StageStart,StageForward);
        private static float StageX(Vector3 p)=>Vector3.Dot(p-StageStart,StageRight);
        private static bool Nearly(float a,float b,float epsilon=.025f)=>Mathf.Abs(a-b)<epsilon;
        private static bool StageMatches(Road r,Vector3[] expected)
        {
            if(r==null || r.Points.Length!=expected.Length || !Nearly(r.Width,StageWidth))return false;
            var p=r.Profile;
            if(p==null || !p.avenue || p.lanes!=4 || p.smooth || !p.guardrail || !p.curbs ||
                !p.markings || !p.dashed || !p.lamps || p.fences || p.crossing || p.parking || p.stop || p.signal || p.sign || p.oneWay || p.carriageway || !Nearly(p.measuredBed,StageBed) ||
                !Nearly(p.left,3.2f)||!Nearly(p.right,3.2f)||!Nearly(p.verge,2.2f))return false;
            for(int i=0;i<expected.Length;i++)if(Vector3.Distance(r.Points[i],expected[i])>.035f)return false;
            return true;
        }
        private bool StageEligible(CityOverrides edits)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(SouthStagePreference,true))return false;
#endif
            if(Cell!=new Vector2Int(0,1)||!edits||edits.raduga==null||!edits.raduga.enabled||
                !Nearly(edits.raduga.start,0)||!edits.raduga.tramTracks||!edits.raduga.sidewalks||!edits.raduga.markings||!edits.raduga.contactWires||!edits.raduga.streetLights)return false;
            stageA=Roads.Find(r=>r.Id==StageNorthId);stageB=Roads.Find(r=>r.Id==StageSouthId);
            if(!StageMatches(stageA,StageExpectedA)||!StageMatches(stageB,StageExpectedB))return false;
            bool MatchSeam(string id,float atStart,float atEnd)
            {
                var road=Roads.Find(r=>r.Id==id);
                if(road==null)return false;
                bool Check(float t,float expected)
                {
                    for(int i=1;i<road.Points.Length;i++)
                    {
                        var a=road.Points[i-1];var b=road.Points[i];float ta=StageT(a),tb=StageT(b);
                        if(t<Mathf.Min(ta,tb)||t>Mathf.Max(ta,tb)||Mathf.Abs(ta-tb)<.00001f)continue;
                        return Nearly(StageX(Vector3.Lerp(a,b,(t-ta)/(tb-ta))),expected,.085f);
                    }
                    return false;
                }
                return Check(0,atStart)&&Check(StageLength,atEnd);
            }
            if(!MatchSeam(RadugaNorth,7.11954f,7.59395f)||!MatchSeam(RadugaSouth,-7.11773f,-7.49778f))return false;
            // Do not suppress a manually edited side street or a changed surface.
            if(edits.roads.Exists(r=>r.cell==Cell&&
                (StageSideRoads.Contains(r.id)||((r.id==StageNorthId||r.id==StageSouthId)&&(r.pavement.Active||r.walk.Active)))))return false;
            if(Roads.Any(r=>r.Id.StartsWith("manual-")&&r.Id!=StageNorthId&&r.Id!=StageSouthId&&
                r.Points.Any(p=>StageT(p)>0&&StageT(p)<StageLength&&Mathf.Abs(StageX(p))<StageWidth*.5f+6)))return false;
            return true;
        }

        private sealed class StagePart
        {
            internal string name,material,house;
            internal bool solid,road;
            internal Vector3[] vertices;
            internal Vector2[] uv;
            internal int[] triangles;
        }
        private static string StageString(BinaryReader r)
        {
            int n=r.ReadUInt16();if(n>512)throw new InvalidDataException("Слишком длинное имя детали.");
            var bytes=r.ReadBytes(n);if(bytes.Length!=n)throw new EndOfStreamException();
            return System.Text.Encoding.UTF8.GetString(bytes);
        }
        private static StagePart[] ReadStage(TextAsset asset)
        {
            var bytes = asset.bytes;
            using var r=new BinaryReader(new MemoryStream(bytes,false));
            if(System.Text.Encoding.ASCII.GetString(r.ReadBytes(4))!="RDS4"||r.ReadInt32()!=1)
                throw new InvalidDataException("Неверная версия детализации Радуги.");
            int count=r.ReadInt32();if(count<=0||count>400)throw new InvalidDataException("Число деталей.");
            var parts=new StagePart[count];long total=0;
            for(int g=0;g<count;g++)
            {
                var p=new StagePart {name=StageString(r),material=StageString(r),house=StageString(r),
                    solid=r.ReadByte()!=0,road=r.ReadByte()!=0};
                int nv=r.ReadInt32(),ni=r.ReadInt32();total+=nv;
                if(nv<3||nv>1000000||ni<3||ni%3!=0||ni>3000000||total>2500000)throw new InvalidDataException("Размер меша.");
                // RDS4 uses little-endian XYZ/UV records and 32-bit triangle indices.
                int start = (int)r.BaseStream.Position;
                int indexStart = start + nv * 20;
                if (indexStart + ni * 4 > bytes.Length) throw new EndOfStreamException();
                var values = System.Runtime.InteropServices.MemoryMarshal.Cast<byte, float>(
                    new ReadOnlySpan<byte>(bytes, start, nv * 20));
                p.vertices=new Vector3[nv];p.uv=new Vector2[nv];p.triangles=new int[ni];
                for(int i=0;i<nv;i++)
                {
                    int j = i * 5;
                    var point = new Vector3(values[j], values[j+1], values[j+2]);
                    if (!float.IsFinite(point.x) || !float.IsFinite(point.y) || !float.IsFinite(point.z))
                        throw new InvalidDataException("Некорректная вершина.");
                    p.vertices[i] = point;
                    p.uv[i] = new Vector2(values[j+3], values[j+4]);
                }
                Buffer.BlockCopy(bytes,indexStart,p.triangles,0,ni*4);
                for(int i=0;i<ni;i++)
                    if((uint)p.triangles[i]>=(uint)nv)throw new InvalidDataException("Индекс за границей меша.");
                r.BaseStream.Position = indexStart + ni * 4;
                parts[g]=p;
            }
            if(r.BaseStream.Position!=r.BaseStream.Length)throw new InvalidDataException("Лишние байты в меше.");
            return parts;
        }
        private static (int material,Color color) StageMaterial(string name)
        {
            return name switch {
                "Road"=>(3,CityRoadKit.Tint(CityRoadKit.Style.Asphalt)),
                "Walk"=>(3,new Color(.47f,.46f,.43f)),
                "Curb"=>(2,CityRoadKit.Tint(CityRoadKit.Style.Concrete)),
                "CurbRose"=>(2,new Color(.53f,.36f,.33f)),
                "Grass"=>(0,CityRoadKit.Tint(CityRoadKit.Style.Grass)),
                "Pavers"=>(2,new Color(.52f,.48f,.42f)),
                "Bed"=>(2,new Color(.52f,.52f,.49f)),
                "Groove"=>(3,new Color(.16f,.16f,.15f)),
                "Rail"=>(4,new Color(.54f,.56f,.58f)),
                "Paint"=>(4,CityRoadKit.Tint(CityRoadKit.Style.Paint)),
                "Yellow"=>(4,new Color(.99f,.74f,.07f)),
                "Dark"=>(4,new Color(.12f,.13f,.13f)),
                "Steel"=>(4,new Color(.42f,.45f,.46f)),
                "White"=>(4,new Color(.83f,.82f,.77f)),
                "LeafA"=>(4,new Color(.27f,.40f,.12f)),
                "LeafB"=>(4,new Color(.17f,.30f,.095f)),
                "LeafC"=>(4,new Color(.38f,.47f,.16f)),
                "Bark"=>(4,new Color(.26f,.18f,.11f)),
                "Facade"=>(5,new Color(.66f,.62f,.52f)),
                "FacadeLight"=>(5,new Color(.80f,.77f,.68f)),
                "Panel"=>(5,new Color(.49f,.46f,.39f)),
                "Brick"=>(5,new Color(.43f,.25f,.18f)),
                "GlassBlue"=>(4,new Color(.18f,.27f,.31f)),
                "GlassDark"=>(4,new Color(.075f,.12f,.15f)),
                "Glass"=>(4,new Color(.36f,.48f,.51f)),
                "Roof"=>(6,new Color(.24f,.25f,.24f)),
                "SignBlue"=>(4,new Color(.035f,.18f,.55f)),
                "SignRed"=>(4,new Color(.78f,.045f,.045f)),
                "Amber"=>(4,new Color(.96f,.41f,.035f)),
                "CarSilver"=>(4,new Color(.52f,.59f,.63f)),
                "CarBlue"=>(4,new Color(.06f,.18f,.30f)),
                "CarRed"=>(4,new Color(.52f,.06f,.035f)),
                "CarWhite"=>(4,new Color(.83f,.84f,.83f)),
                "CarBlack"=>(4,new Color(.09f,.10f,.11f)),
                "Rubber"=>(4,new Color(.035f,.035f,.035f)),
                "Wood"=>(4,new Color(.38f,.24f,.13f)),
                _=>(2,Color.white)
            };
        }
        // Read/validate and build before suppressing any old geometry. Any error
        // leaves both original manual roads and buildings intact.
        private void PrepareRadugaSouthStage(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!StageEligible(edits))return;
            var asset=Resources.Load<TextAsset>(StageAsset);
            if(!asset)return;
            StagePart[] parts;
            try {parts=ReadStage(asset);}
            catch(Exception e){Debug.LogError($"Радуга юг: {e.Message}. Сохранён исходный профиль.");return;}
            var root=new GameObject("Радуга — южная детализация · 243 м"){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);
            var rotation=Quaternion.LookRotation(StageForward);
            root.transform.SetLocalPositionAndRotation(StageStart,rotation);
            var created=new List<Mesh>();
            var registered=new List<Collider>();
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Слой не должен содержать новые здания.");
                    Transform parent=root.transform;
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                    created.Add(mesh);mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();
                    string label=p.name.StartsWith("road_")||p.name.Contains("parking_bay")||p.name.StartsWith("driveway_")?
                        "Дорожное полотно":p.name;
                    bool isVerge=p.material=="Grass" && p.name.Contains("_verge");
                    if(isVerge)label="Ручное покрытие";
                    var obj=new GameObject(label){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
                    obj.transform.SetParent(parent,false);
                    obj.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var renderer=obj.AddComponent<MeshRenderer>();
                    var (index,color)=StageMaterial(p.material);
                    renderer.sharedMaterial=palette[index];
                    if(p.material=="Glass")
                    {
                        var glass=Resources.Load<Material>("RoadKit/Materials/Glass");
                        if(glass)renderer.sharedMaterial=glass;
                    }
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);CityStageMaterialCache.Apply(root, renderer, block, palette);
                    if(p.material=="Paint"||p.material=="Yellow"||p.material=="Groove")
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
                                var a=p.vertices[p.triangles[i]];var b=p.vertices[p.triangles[i+1]];var c=p.vertices[p.triangles[i+2]];
                                var owner=-(a.z+b.z+c.z)/3<=StageFirst?stageA:stageB;
                                faces.Add((i/3,i/3+1,owner,new[]{
                                    StageStart+rotation*a,StageStart+rotation*b,StageStart+rotation*c}));
                            }
                            roadFaces[collider]=faces;
                        }
#endif
                    }
                }
                ownedMeshes.AddRange(created);
                stageActive=true;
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
                Debug.LogError($"Радуга юг: {e.Message}. Сохранён исходный профиль.");
            }
        }

        private static bool StageClip(Vector3 a,Vector3 b,float minT,float maxT,float minX,float maxX,out float low,out float high)
        {
            float ta=StageT(a),tb=StageT(b),xa=StageX(a),xb=StageX(b);
            float l=0,h=1;
            bool Edge(float p,float q)
            {
                if(Mathf.Abs(p)<.00001f)return q>=0;
                float r=q/p;
                if(p<0)l=Mathf.Max(l,r);else h=Mathf.Min(h,r);
                return l<=h;
            }
            bool valid=Edge(ta-tb,ta-minT)&&Edge(tb-ta,maxT-ta)&&Edge(xa-xb,xa-minX)&&Edge(xb-xa,maxX-xa)&&h-l>.000001f;
            low=l;high=h;return valid;
        }
        // Only explicit OSM footpath/short service-road pieces overlapping the
        // newly modeled apron are clipped. Other roads never touched.
        private bool TryRenderRadugaSouthStageRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!stageActive||stageBypass)return false;
            if(road.Id==StageNorthId||road.Id==StageSouthId)return true;
            if(!StageSideRoads.Contains(road.Id)||road.Profile!=null)return false;
            float minT=0,maxT=StageLength,minX=-1000,maxX=1000;
            if(road.Id=="1602923639808")return true; // rebuilt confirmed east driveway
            if(road.Id=="191038892032"||road.Id=="194199497728")
            {minT=48;maxT=211;minX=-45;maxX=0;}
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
            stageBypass=true;
            try
            {
                foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);
            }
            finally{stageBypass=false;}
            return true;
        }
        // Source OSM tram rails after stage boundary are still the r3 layer.
        // The two locally aligned Raduga axes are already checked at the seam.
        private bool RadugaSouthMayContinueLegacyTrack(Road r)=>stageActive&&(r.Id==RadugaNorth||r.Id==RadugaSouth);
        private Vector3[] TrimLegacySouthStageTrack(Vector3[] points)
        {
            if(!stageActive&&!minersStageActive)return points;
            float limit=minersStageActive?MinersEnd:(junctionActive?JunctionEnd:StageLength);
            var result=new List<Vector3>();
            for(int i=1;i<points.Length;i++)
            {
                var a=points[i-1];var b=points[i];float ta=StageT(a),tb=StageT(b);
                if(ta<limit&&tb<limit)continue;
                if((ta<limit)!=(tb<limit))
                {
                    var q=Vector3.Lerp(a,b,(limit-ta)/(tb-ta));
                    if(ta<limit)a=q;else b=q;
                }
                if(result.Count==0||(result[^1]-a).sqrMagnitude>.000001f)result.Add(a);
                result.Add(b);
            }
            return result.ToArray();
        }
    }
}
