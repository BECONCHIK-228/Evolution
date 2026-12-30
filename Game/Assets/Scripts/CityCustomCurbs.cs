using System.Collections.Generic;
using UnityEngine;
using Style= Panos.City.CityOverrides.CurbStyle;
using Spec= Panos.City.CityOverrides.CurbSpec;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Batches per visual style, not per curb or metre. All use the existing concrete
        // material and the regular static collision meshes; no extra per-segment objects.
        readonly Dictionary<Style,MeshBuffer> customCurbs=new();
        static string CurbLabel(Style s)=>s switch
        {
            Style.Beveled=>"С фаской",Style.Low=>"Пониженные",Style.Granite=>"Каменные серые",
            Style.RedStone=>"Каменные красные",_=>"Бетонные"
        };
        static Color CurbColor(Style s)=>s switch
        {
            Style.Granite=>new Color(.44f,.45f,.46f),Style.RedStone=>new Color(.61f,.30f,.24f),
            Style.Low=>new Color(.60f,.59f,.55f),Style.Beveled=>new Color(.57f,.56f,.52f),
            _=>CityRoadKit.Tint(CityRoadKit.Style.Concrete)
        };
        void FinishCustomCurbs(Material[] palette,bool collision,PhysicsMaterial asphalt)
        {
            foreach(var pair in customCurbs)
                AddMesh("Бордюры · "+CurbLabel(pair.Key),pair.Value,palette[2],collision,asphalt,CurbColor(pair.Key),transform);
        }
        readonly struct CurbSection
        {
            internal readonly Style kind;
            internal readonly float inner,outer,lip,top,bevel;
            internal CurbSection(Style k,float a,float b,float l,float h,float v)
            {kind=k;inner=a;outer=b;lip=l;top=h;bevel=v;}
            internal bool Visible => outer-inner>.0005f;
            internal static CurbSection Mix(CurbSection a,CurbSection b,float t)
            {
                var kind=t<.5f?a.kind:b.kind;
                if(kind==Style.None)kind=a.Visible?a.kind:b.kind;
                return new(kind,Mathf.Lerp(a.inner,b.inner,t),Mathf.Lerp(a.outer,b.outer,t),
                    Mathf.Lerp(a.lip,b.lip,t),Mathf.Lerp(a.top,b.top,t),Mathf.Lerp(a.bevel,b.bevel,t));
            }
        }
        static CurbSection ResolveCurb(CityOverrides.RoadProfile profile,int side,float t)
        {
            var spec=profile.CurbAt(side,t);
            if(spec.style==Style.Default)
            {
                if(!profile.curbs||profile.carriageway&&side>0)return new(Style.None,0,0,0,.075f,0);
                // The old straight curb was centred on the normal-road edge, or just
                // beyond the boulevard. Preserve these dimensions outside edited ranges.
                float lip=profile.Boulevard? .18f:0;
                return new(Style.Concrete,lip*.5f-.09f,lip*.5f+.09f,
                    profile.carriageway&&side>0?0:lip,profile.Boulevard? .23f:.19f,0);
            }
            if(spec.style==Style.None)return new(Style.None,0,0,0,.075f,0);
            float w=spec.width,h=.075f+spec.height;
            return new(spec.style,0,w,w,h,spec.style==Style.Beveled? .32f:spec.style==Style.Low? .60f:0);
        }

        // Each closed arc-length interval is split into smoothly blended cross sections.
        // A later range wins where ranges overlap. The original points, roadway width,
        // junction cutouts, road IDs and lane graph are never touched.
        void CustomCurbEdge(Road road,Vector3[] path,MeshBuffer walks,int side,float spanStart,float total)
        {
            if(path.Length<2||total<=.001f)return;
            var profile=road.Profile;var distances=LogovoeDistances(path);float end=distances[^1];
            if(end<=.001f)return;
            var boundaries=new SortedSet<float>();
            if(profile.curbRanges!=null)foreach(var x in profile.curbRanges)
            {
                if((side>0?x.left:x.right).style==Style.Default||x.to<=x.from)continue;
                if(x.from>0&&x.from<1)boundaries.Add(x.from*total);
                if(x.to>0&&x.to<1)boundaries.Add(x.to*total);
            }
            var bounds=new List<float>(boundaries);var fades=new float[bounds.Count];
            var cuts=new SortedSet<float>(distances);
            for(int i=0;i<bounds.Count;i++)
            {
                float b=bounds[i],fade=.65f;
                if(i>0)fade=Mathf.Min(fade,(b-bounds[i-1])*.45f);
                if(i+1<bounds.Count)fade=Mathf.Min(fade,(bounds[i+1]-b)*.45f);
                fades[i]=fade;
                if(fade<.001f)continue;
                for(int j=-2;j<=2;j++)
                {
                    float s=b-spanStart+j*fade*.5f;
                    if(s>0&&s<end)cuts.Add(s);
                }
            }
            CurbSection Cross(float s)
            {
                float absolute=spanStart+s;
                for(int i=0;i<bounds.Count;i++)
                {
                    float b=bounds[i],fade=fades[i];
                    if(fade<.001f||Mathf.Abs(absolute-b)>fade)continue;
                    var a=ResolveCurb(profile,side,Mathf.Clamp01((b-fade*.7f)/total));
                    var z=ResolveCurb(profile,side,Mathf.Clamp01((b+fade*.7f)/total));
                    return CurbSection.Mix(a,z,Mathf.SmoothStep(0,1,(absolute-b+fade)/(2*fade)));
                }
                return ResolveCurb(profile,side,Mathf.Clamp01(absolute/total));
            }
            var rows=new List<float>();
            foreach(float s in cuts)if(rows.Count==0||s-rows[^1]>.0001f)rows.Add(s);
            var pts=new Vector3[rows.Count];var normals=new Vector3[rows.Count];var cross=new CurbSection[rows.Count];
            for(int i=0;i<rows.Count;i++) {pts[i]=LogovoeAt(path,distances,rows[i]);cross[i]=Cross(rows[i]);}
            Vector3 Normal(Vector3 d)=>new Vector3(-d.z,0,d.x).normalized;
            for(int i=0;i<rows.Count;i++)
            {
                var a=Normal(pts[i]-pts[Mathf.Max(0,i-1)]);var b=Normal(pts[Mathf.Min(rows.Count-1,i+1)]-pts[i]);
                var n=(a+b).normalized;
                normals[i]=side*n/Mathf.Max(.45f,Mathf.Max(Vector3.Dot(n,a),Vector3.Dot(n,b)));
            }
            float half=road.Width*.5f,verge=profile.Boulevard&&!(profile.carriageway&&side>0)?Mathf.Max(0,profile.verge):0;
            float walk=side>0?Mathf.Max(0,profile.left):Mathf.Max(0,profile.right);
            float walkTop=profile.Boulevard? .20f:.055f;
            Vector3 Q(int i,float d,float h)=>pts[i]+normals[i]*(half+d)+Vector3.up*h;
            void StripBand(MeshBuffer mesh,int i,float a,float b,float c,float d,float ha,float hb,float hc,float hd)
                =>mesh.Quad(Q(i,a,ha),Q(i,b,hb),Q(i+1,d,hd),Q(i+1,c,hc),true);
            Vector3[] Shape(int i)
            {
                var c=cross[i];float w=Mathf.Max(0,c.outer-c.inner),rise=c.top-.075f;
                return new[]{Q(i,c.inner,.075f),Q(i,c.inner,c.top-rise*c.bevel),
                    Q(i,c.inner+w*c.bevel,c.top),Q(i,c.outer,c.top),Q(i,c.outer,.075f)};
            }
            for(int i=0;i+1<rows.Count;i++)
            {
                var a=cross[i];var b=cross[i+1];var middle=Cross((rows[i]+rows[i+1])*.5f);
                if(a.Visible||b.Visible)
                {
                    var kind=middle.kind!=Style.None?middle.kind:a.Visible?a.kind:b.kind;
                    if(!customCurbs.TryGetValue(kind,out var mesh))customCurbs[kind]=mesh=new MeshBuffer();
#if UNITY_EDITOR
                    mesh.source=road;
#endif
                    var u=Shape(i);var v=Shape(i+1);
                    // Road-facing wall, bevel, top, and sidewalk-facing wall. The two
                    // walls are rendered on their outward sides; the collider shares it.
                    for(int j=0;j<4;j++)
                    {
                        if(j==0||j==3)
                        {
                            bool reverse=side>0;
                            if(reverse)mesh.Quad(u[j+1],v[j+1],v[j],u[j]);
                            else mesh.Quad(u[j],v[j],v[j+1],u[j+1]);
                        }
                        else mesh.Quad(u[j],u[j+1],v[j+1],v[j],true);
                    }
                    if(i==0)for(int j=1;j<4;j++)mesh.Triangle(u[0],u[j],u[j+1]);
                    if(i==rows.Count-2)for(int j=1;j<4;j++)mesh.Triangle(v[0],v[j+1],v[j]);
                }
                // Shift the path/verge out by the chosen width (or remove that offset
                // entirely for a lowered/no curb). At a low curb the first 0.4m rises
                // gently to the ordinary sidewalk height instead of leaving a gap.
                if(verge>.001f)
                {
                    float ramp=Mathf.Min(.4f,verge);
                    StripBand(avenueGrass,i,a.lip,a.lip+ramp,b.lip,b.lip+ramp,
                        Mathf.Min(.19f,a.top),.19f,Mathf.Min(.19f,b.top),.19f);
                    StripBand(avenueGrass,i,a.lip+ramp,a.lip+verge,b.lip+ramp,b.lip+verge,.19f,.19f,.19f,.19f);
                    StripBand(avenueGutter,i,-.28f,0,-.28f,0,.081f,.081f,.081f,.081f);
                }
                if(walk>.001f)
                {
                    float startA=a.lip+verge,startB=b.lip+verge,ramp=verge>.001f?0:Mathf.Min(.4f,walk);
                    if(ramp>.001f)StripBand(walks,i,startA,startA+ramp,startB,startB+ramp,
                        Mathf.Min(walkTop,a.top),walkTop,Mathf.Min(walkTop,b.top),walkTop);
                    StripBand(walks,i,startA+ramp,startA+walk,startB+ramp,startB+walk,walkTop,walkTop,walkTop,walkTop);
                }
            }
        }
    }
}
