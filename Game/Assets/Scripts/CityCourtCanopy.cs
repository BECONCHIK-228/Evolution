using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    /// <summary>Shared, low-complexity textured crowns for new courtyard trees. Existing native plants remain untouched.
    /// A single four-kilopixel alpha atlas supplies three foliage groups and two bark types; each silhouette
    /// owns just two cached normalized meshes. No per-plant mesh, texture, material or update loop.</summary>
    public static class CityCourtCanopy
    {
        public const string AtlasResource = "Kemerovo/CourtFoliageAtlas4K";
        private static readonly Mesh[,] models = new Mesh[3,2];
        private static Material shared;
        private static readonly string[] Names = { "Берёза", "Лиственное дерево", "Молодая берёза" };

        /// <summary>Local-position placement relative to the owning stage/chunk. Height is in metres;
        /// silhouette 0 = slim birch, 1 = round broadleaf, 2 = compact younger birch.
        /// Cached assets live independently from stage meshes/materials: never add them to stage ownership lists.</summary>
        public static GameObject Spawn(Transform parent, Vector3 localPosition, float yaw, float height, int silhouette)
        {
            if (!parent || height <= 0f || float.IsNaN(height) || float.IsInfinity(height))
                throw new ArgumentException("Invalid courtyard tree placement.");
            int k = Mathf.Clamp(silhouette,0,2);
            var material = FoliageMaterial();
            var go = new GameObject("Дворовое дерево · " + Names[k]);
            go.hideFlags = HideFlags.DontSave | HideFlags.NotEditable;
            go.layer = parent.gameObject.layer;
            var t = go.transform;t.SetParent(parent,false);t.localPosition=localPosition;
            t.localRotation=Quaternion.Euler(0,yaw,0);t.localScale=Vector3.one*height;
            var near = Add(t,Model(k,0),material,"Крона LOD0",true);
            var far = Add(t,Model(k,1),material,"Крона LOD1",false);
            var lod = go.AddComponent<LODGroup>();
            lod.fadeMode = LODFadeMode.None;
            lod.animateCrossFading=false;
            lod.SetLODs(new[]{new LOD(.085f,new Renderer[]{near}),new LOD(.017f,new Renderer[]{far})});
            lod.RecalculateBounds();
            // Slim physical trunk only; leaves do not obstruct pedestrians.
            var trunk=go.AddComponent<CapsuleCollider>();
            trunk.center=new Vector3(0,.19f,0);trunk.direction=1;
            trunk.radius=k==1?.024f:.017f;trunk.height=.38f;
            return go;
        }
        private static MeshRenderer Add(Transform parent,Mesh mesh,Material mat,string label,bool cast)
        {
            var g=new GameObject(label);g.hideFlags=HideFlags.DontSave|HideFlags.NotEditable;
            g.layer=parent.gameObject.layer;g.transform.SetParent(parent,false);
            g.AddComponent<MeshFilter>().sharedMesh=mesh;
            var r=g.AddComponent<MeshRenderer>();r.sharedMaterial=mat;
            r.shadowCastingMode=cast?ShadowCastingMode.On:ShadowCastingMode.Off;r.receiveShadows=true;
            r.lightProbeUsage=LightProbeUsage.Off;r.reflectionProbeUsage=ReflectionProbeUsage.Off;
            return r;
        }
        private static Material FoliageMaterial()
        {
            if(shared)return shared;
            var tex=Resources.Load<Texture2D>(AtlasResource);
            if(!tex)throw new InvalidOperationException("Missing shared CourtFoliageAtlas4K.");
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            if(!shader)throw new InvalidOperationException("URP Lit required for courtyard foliage.");
            shared=new Material(shader){name="Дворовые деревья · общая листва 4K",hideFlags=HideFlags.DontSave,enableInstancing=true};
            shared.SetTexture("_BaseMap",tex);shared.SetTexture("_MainTex",tex);
            shared.SetColor("_BaseColor",Color.white);shared.SetColor("_Color",Color.white);
            shared.SetFloat("_Surface",0);shared.SetFloat("_AlphaClip",1);shared.SetFloat("_Cutoff",.48f);
            shared.SetFloat("_Cull",0);shared.SetFloat("_ZWrite",1);
            shared.SetFloat("_Metallic",0);shared.SetFloat("_Smoothness",.045f);
            shared.SetOverrideTag("RenderType","TransparentCutout");shared.EnableKeyword("_ALPHATEST_ON");
            shared.renderQueue=(int)RenderQueue.AlphaTest;shared.doubleSidedGI=true;
            return shared;
        }
        private static Mesh Model(int k,int level)
        {
            var cached=models[k,level];if(cached)return cached;
            return models[k,level]=CreateModel(k,level==1);
        }
        private static float Rand(System.Random r,float a,float b)=>a+(b-a)*(float)r.NextDouble();
        private static Vector3 Axis(float y,int k)
        {
            float bend=k==1?.018f:k==2?-.020f:.023f;
            return new Vector3(bend*Mathf.Sin(y*2.7f)*y,y,.012f*Mathf.Sin(y*3.1f)*y);
        }
        private static Mesh CreateModel(int k,bool far)
        {
            // All variants follow the same approximate silhouette profile at both LODs.
            var b=new Builder();var rng=new System.Random(73079+k*117+(far?51:0));
            bool birch=k!=1;float radius=k==1?.024f:k==2?.0155f:.019f;
            float trunkHeight=k==1?.91f:.975f;
            int trunkSegments=far?4:6,sides=far?6:9;
            for(int i=0;i<trunkSegments;i++)
            {
                float y0=trunkHeight*i/trunkSegments,y1=trunkHeight*(i+1)/trunkSegments;
                float r0=radius*Mathf.Lerp(1,.08f,i/(float)trunkSegments),r1=radius*Mathf.Lerp(1,.06f,(i+1f)/trunkSegments);
                b.Tube(Axis(y0,k),Axis(y1,k),r0,r1,sides,birch,y0/trunkHeight,y1/trunkHeight);
            }
            // Irregular ellipsoid occupied by overlapping sprigs, not one opaque low-poly ball.
            float minY=k==1?.37f:k==2?.40f:.425f,maxY=.91f;
            float crownRadius=k==1?.280f:k==2?.186f:.210f;
            // Rounded, densely textured interior foliage retains a substantial crown
            // even when distant alpha cards fall below a pixel or are viewed from above.
            // Multiple overlapping leaf lobes stay in this same mesh / alpha-cutoff material.
            int coreTile=birch?1:2;float coreRadius=k==1?.190f:k==2?.124f:.140f;
            float coreHeight=k==1?.246f:k==2?.236f:.248f;
            b.Lobe(Axis(.655f,k),new Vector3(coreRadius,coreHeight,coreRadius*.96f),coreTile,far?8:10,0);
            int lobes=far?5:7;
            for(int i=0;i<lobes;i++)
            {
                float angle=2*Mathf.PI*i/lobes+(i%2==0?.18f:-.16f);
                float y=.57f+(i%3)*.10f+Rand(rng,-.018f,.018f);
                float reach=crownRadius*Rand(rng,.46f,.68f)*(y>.70f?.78f:1f);
                var center=Axis(y,k)+new Vector3(Mathf.Cos(angle)*reach,0,Mathf.Sin(angle)*reach);
                float sideR=(k==1?.145f:k==2?.110f:.119f)*Rand(rng,.91f,1.10f);
                b.Lobe(center,new Vector3(sideR,sideR*Rand(rng,1.02f,1.37f),sideR*Rand(rng,.86f,1.10f)),i%3,far?6:8,angle);
            }
            int levels=far?4:6;
            int[] nearCount=k==1?new[]{7,10,12,11,8,4}:new[]{6,8,10,9,7,4};
            int[] farCount=k==1?new[]{3,4,4,2}:new[]{3,4,3,2};
            int cluster=0;
            for(int level=0;level<levels;level++)
            {
                float t=level/(float)(levels-1),cy=Mathf.Lerp(minY,maxY,t);
                float profile=Mathf.Sqrt(Mathf.Max(.12f,1-Mathf.Pow((t-.43f)/.67f,2)));
                int count=far?farCount[level]:nearCount[level];float a0=Rand(rng,0,Mathf.PI*2);
                for(int c=0;c<count;c++,cluster++)
                {
                    float theta=a0+2*Mathf.PI*c/count+Rand(rng,-.25f,.25f);
                    float r=crownRadius*profile*Rand(rng,.49f,.95f);
                    float y=cy+Rand(rng,-.020f,.020f);var center=Axis(y,k)+new Vector3(Mathf.Cos(theta)*r,0,Mathf.Sin(theta)*r);
                    float card=far?(k==1?.321f:.286f):(k==1?.236f:k==2?.180f:.199f);
                    card*=Rand(rng,.82f,1.12f)*Mathf.Lerp(1.02f,.72f,t);
                    // Near models have many small groups and modest branch geometry. Far meshes
                    // retain the crown volume with just two intersecting alpha cards per group.
                    if((!far&&cluster%3==0)||(far&&cluster%6==0))
                    {
                        float startY=Mathf.Max(.31f,y-Rand(rng,.10f,.22f));var origin=Axis(startY,k);
                        float rr=radius*Rand(rng,.31f,.46f)*(1.08f-t*.47f);
                        if(far)b.Tube(origin,center,rr,.0015f,5,birch,.10f,.50f);
                        else
                        {
                            var mid=Vector3.Lerp(origin,center,.56f);mid.y-=.017f;
                            b.Tube(origin,mid,rr,rr*.61f,6,birch,.08f,.50f);
                            b.Tube(mid,center,rr*.61f,.0015f,5,birch,.50f,.87f);
                        }
                    }
                    // Keep broad silhouettes and branches imperfectly arranged but use the same
                    // summer foliage atlas for all three trees. UV inset avoids atlas bleeding.
                    int planes=far?2:3;float spin=Rand(rng,0,Mathf.PI);
                    for(int p=0;p<planes;p++)
                    {
                        float angle=spin+Mathf.PI*p/planes;
                        // Inclined leaf surfaces provide full silhouettes in aerial views as well as street view.
                        float pitch=p==planes-1?Rand(rng,.92f,1.24f)*(cluster%2==0?1:-1):Rand(rng,-.47f,.47f);
                        int tile=birch?(rng.NextDouble()<.65?1:rng.Next(0,3)):(rng.NextDouble()<.7?2:rng.Next(0,3));
                        float width=card*Rand(rng,.88f,1.14f),height=card*Rand(rng,.93f,1.24f);
                        b.Sprig(center,angle,pitch,width,height,tile,center-Axis(center.y,k),rng.Next(0,2)==0);
                    }
                }
            }
            var mesh=b.Build($"Court canopy {k} LOD{(far?1:0)}");return mesh;
        }
        private sealed class Builder
        {
            private readonly List<Vector3> v=new(),n=new();
            private readonly List<Vector2> uv=new();
            private readonly List<int> tris=new();
            private int Add(Vector3 p,Vector3 normal,Vector2 tex){int i=v.Count;v.Add(p);n.Add(normal);uv.Add(tex);return i;}
            private void Quad(int a,int b,int c,int d){tris.Add(a);tris.Add(b);tris.Add(c);tris.Add(a);tris.Add(c);tris.Add(d);}
            public void Tube(Vector3 a,Vector3 b,float ra,float rb,int sides,bool birch,float v0,float v1)
            {
                var f=(b-a).normalized;if(f.sqrMagnitude<.0001f)return;
                var r=Vector3.Cross(f,Mathf.Abs(f.y)>.9f?Vector3.right:Vector3.up).normalized;
                var z=Vector3.Cross(f,r).normalized;int first=v.Count;
                float u0=birch?.514f:.764f,u1=birch?.736f:.986f;
                for(int ring=0;ring<2;ring++)for(int s=0;s<=sides;s++)
                {
                    float angle=2*Mathf.PI*s/sides;var normal=r*Mathf.Cos(angle)+z*Mathf.Sin(angle);
                    float uu=Mathf.Lerp(u0,u1,s/(float)sides),vv=Mathf.Lerp(.022f,.478f,ring==0?v0:v1);
                    Add((ring==0?a:b)+normal*(ring==0?ra:rb),normal,new Vector2(uu,vv));
                }
                int stride=sides+1;
                for(int s=0;s<sides;s++)Quad(first+s,first+s+1,first+stride+s+1,first+stride+s);
            }
            // The central patch of each dense leaf tile is fully covered. On these
            // soft-normal ellipsoids it forms a foliage mass under the detailed sprig silhouettes,
            // without any additional mesh renderer, pass, material, texture or shadow primitive.
            public void Lobe(Vector3 center,Vector3 radius,int tile,int sides,float phase)
            {
                float x=(tile==1?.75f:.25f),y=tile==2?.25f:.75f;
                const float patch=.099f;int stride=sides+1;
                int bottom=Add(center-Vector3.up*radius.y,Vector3.down,new Vector2(x,y-patch));
                int first=v.Count;
                const int rings=3;
                for(int ring=1;ring<=rings;ring++)
                {
                    float t=ring/(rings+1f),lat=Mathf.PI*(t-.5f),vertical=Mathf.Sin(lat),horizontal=Mathf.Cos(lat);
                    for(int side=0;side<=sides;side++)
                    {
                        float u=side/(float)sides,a=u*2*Mathf.PI+phase;
                        var d=new Vector3(horizontal*Mathf.Cos(a),vertical,horizontal*Mathf.Sin(a));
                        var p=center+Vector3.Scale(d,radius);
                        var normal=new Vector3(d.x/radius.x,d.y/radius.y,d.z/radius.z).normalized;
                        Add(p,normal,new Vector2(x+(u*2-1)*patch,y+(t*2-1)*patch));
                    }
                }
                int top=Add(center+Vector3.up*radius.y,Vector3.up,new Vector2(x,y+patch));
                for(int side=0;side<sides;side++)
                {
                    tris.Add(bottom);tris.Add(first+side);tris.Add(first+side+1);
                    for(int ring=0;ring<rings-1;ring++)
                    {
                        int r=first+ring*stride+side;Quad(r,r+stride,r+stride+1,r+1);
                    }
                    int last=first+(rings-1)*stride+side;tris.Add(top);tris.Add(last+1);tris.Add(last);
                }
            }
            public void Sprig(Vector3 center,float angle,float pitch,float width,float height,int tile,Vector3 outward,bool flip)
            {
                var right=new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle));
                var up=(Vector3.up*Mathf.Cos(pitch)+Vector3.Cross(right,Vector3.up)*Mathf.Sin(pitch)).normalized;
                var rr=right*width*.5f;var uu=up*height*.5f;
                var normal=(outward.normalized*.72f+Vector3.up*.62f).normalized;
                float x=(tile==1?.5f:0),y=tile==2?0:.5f;const float pad=.011f;
                float x0=x+pad,x1=x+.5f-pad,y0=y+pad,y1=y+.5f-pad;
                if(flip)(x0,x1)=(x1,x0);
                int a=Add(center-rr-uu,normal,new Vector2(x0,y0)),b=Add(center+rr-uu,normal,new Vector2(x1,y0));
                int c=Add(center+rr+uu,normal,new Vector2(x1,y1)),d=Add(center-rr+uu,normal,new Vector2(x0,y1));
                Quad(a,b,c,d);
            }
            public Mesh Build(string name)
            {
                var mesh=new Mesh{name=name,hideFlags=HideFlags.DontSave};
                mesh.SetVertices(v);mesh.SetNormals(n);mesh.SetUVs(0,uv);mesh.SetTriangles(tris,0,true);
                mesh.RecalculateBounds();mesh.UploadMeshData(true);return mesh;
            }
        }
    }
}
