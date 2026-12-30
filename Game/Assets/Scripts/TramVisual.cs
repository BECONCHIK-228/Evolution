using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Geometry is shared by the Scene preview and Play. It never writes temporary objects into the scene.
    public sealed class TramVisual : System.IDisposable
    {
        readonly Dictionary<int, Material> materials = new();
        readonly Dictionary<int, Material> trackMetals = new();
        // Build detailed sleepers/fasteners only near the viewer. Keep a light mesh of the full
        // surveyed route visible in the overview; tile meshes also let Unity frustum-cull by block.
        sealed class Tile
        {
            public Bounds bounds;
            public int stage; public Vector2Int cell;
            public readonly List<int> indices = new();
            public List<(Mesh mesh, Material material)> coarse, fine;
        }
        readonly Dictionary<Vector3Int, Tile> tiles = new();
        readonly List<Mesh> crossingInfills=new();
        // Kept for older editor diagnostics. All imported rails now belong to native tiles.
        public Vector3[][] DecorativeCenterlines=>System.Array.Empty<Vector3[]>();
        public int DecorativeTileCount=>0;
        CityWorld world;
        readonly TramNetwork source;
        readonly TramNetwork.Curve[] curves;
        const float TileSize = 256f;
        readonly Plane[] frustum = new Plane[6];
        readonly Dictionary<int, Buffer> buffers = new();
        readonly Dictionary<(int node,int route,int stage),SurfaceLook> nodeSurfaces=new();
        Material surfaceMaterial;
        [System.Serializable] sealed class PairEdge { public int index,bed;public Vector2 a,b; }
        [System.Serializable] sealed class PairLink { public int a,b; }
        [System.Serializable] sealed class PairPlan { public int version;public PairEdge[] edges;public PairLink[] pairs; }
        readonly Dictionary<int,List<int>> surfacePairs=new();
        readonly Dictionary<Vector2Int,List<(int edge,int segment)>> visualRailIndex=new();
        public const int Steel = 0xC9CED1, Iron = 0x39383A, Black = 0x1B2226, Red = 0xB63224, Cream = 0xF5E9CE;
        const int SleeperTimber = 0x685346, CrossingAsphalt=0x505054;
        static bool TrackMetal(int rgb)=>rgb==Steel||rgb==Iron||(rgb&0xFFFF)==0x402D;
        // The vehicle uses Paint(); only real swept track metal receives railway wear textures.
        public Material TrackPaint(int rgb)
        {
            if(!TrackMetal(rgb))return Paint(rgb);
            if(trackMetals.TryGetValue(rgb,out var mat))return mat;
            var polished=rgb==Steel;
            var template=Resources.Load<Material>("Kemerovo/TramFinish/"+(polished?"RailHeadDetailed":"RailWeatheredDetailed"));
            if(!template)return Paint(rgb);
            mat=new Material(template) { hideFlags=HideFlags.HideAndDontSave };
            mat.color=new Color32((byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb,255);
            if(rgb==Iron)mat.SetFloat("_Metallic",.46f);
            return trackMetals[rgb]=mat;
        }
        public Material Paint(int rgb)
        {
            if (materials.TryGetValue(rgb, out var mat)) return mat;
            mat = new Material(Shader.Find("Universal Render Pipeline/Lit")) { hideFlags = HideFlags.HideAndDontSave };
            mat.color = new Color32((byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb, 255);
            mat.SetFloat("_Metallic", rgb == Steel ? .85f : .08f);
            mat.SetFloat("_Smoothness", rgb == Steel ? .77f : .32f);
            if (rgb == SleeperTimber)
            {
                var grain = Resources.Load<Texture2D>("Kemerovo/TramFinish/SleeperGrain");
                if (grain) mat.SetTexture("_BaseMap", grain);
            }
            else if(rgb==CrossingAsphalt)
            {
                var asphalt=Resources.Load<Texture2D>("Kemerovo/RoadSurfaces/Asphalt-Color");
                if(asphalt)mat.SetTexture("_BaseMap",asphalt);
                mat.SetFloat("_Smoothness",.15f);
            }
            return materials[rgb] = mat;
        }

        sealed class Buffer
        {
            readonly List<Vector3> vertices = new();
            readonly List<int> indices = new();
            List<Color> colors;
            // UVs carry physical top-face timber/asphalt projection, or cover weights in the
            // native bed batch. The real rail metal receives metric UVs as well.
            List<Vector2> texCoords;
            public void TimberUV(Vector3 a,Vector3 b,float width)
            {
                texCoords ??= new List<Vector2>();
                // A fixed metre scale across sleepers and turns. Vary phase per physical sleeper.
                float u = Mathf.Repeat(a.x*.1517f+a.z*.0773f,1f);
                float v = Mathf.Repeat(a.x*.3869f-a.z*.1941f,1f);
                float du=width/2.56f,dv=Vector3.Distance(a,b)/.64f;
                texCoords.Add(new Vector2(u,v)); texCoords.Add(new Vector2(u,v+dv));
                texCoords.Add(new Vector2(u+du,v+dv)); texCoords.Add(new Vector2(u+du,v));
            }
            void FourUV(Vector2 a,Vector2 b,Vector2 c,Vector2 d)
            {
                texCoords??=new List<Vector2>();texCoords.Add(a);texCoords.Add(b);texCoords.Add(c);texCoords.Add(d);
            }
            // One cross-section repeat per 0.16 m; longitudinal scratches stay aligned
            // along the native curve even on a bend. Mill details do not stretch with edge length.
            public void RailCapUV(float cross,float width,float start,float length)
            {
                float u=(cross-width*.5f)/.16f,v=start/2.56f;
                float a=width/.16f,b=length/2.56f;
                FourUV(new Vector2(u,v),new Vector2(u,v+b),new Vector2(u+a,v+b),new Vector2(u+a,v));
            }
            public void RailSideUV(float cross,float depth,float start,float length,bool right)
            {
                float u=cross/.16f,v=start/2.56f,a=depth/.16f,b=length/2.56f;
                if(right)FourUV(new Vector2(u,v),new Vector2(u,v+b),new Vector2(u+a,v+b),new Vector2(u+a,v));
                else FourUV(new Vector2(u,v),new Vector2(u+a,v),new Vector2(u+a,v+b),new Vector2(u,v+b));
            }
            public void TimberEndUV(Vector3 p,float depth,float length,bool right)
            {
                // Dark end grain cut at the ends of the same wooden sleeper.
                float u=Mathf.Repeat(p.x*.1517f+p.z*.0773f,1f),v=Mathf.Repeat(p.x*.3869f-p.z*.1941f,1f);
                float a=depth/.64f,b=length/.64f;
                if(right)FourUV(new Vector2(u,v),new Vector2(u,v+b),new Vector2(u+a,v+b),new Vector2(u+a,v));
                else FourUV(new Vector2(u,v),new Vector2(u+a,v),new Vector2(u+a,v+b),new Vector2(u,v+b));
            }
            public int Count=>vertices.Count;
            public void WorldTopQuad(Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                Quad(a,b,c,d);
                texCoords??=new List<Vector2>();
                Vector2 UV(Vector3 p)=>new(p.x*.2f,p.z*.2f);
                texCoords.Add(UV(a));texCoords.Add(UV(b));texCoords.Add(UV(c));texCoords.Add(UV(d));
            }
            public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int n = vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
                indices.Add(n); indices.Add(n + 1); indices.Add(n + 2);
                indices.Add(n); indices.Add(n + 2); indices.Add(n + 3);
            }
            public void ColoredQuad(Vector3 a,Vector3 b,Vector3 c,Vector3 d,Color ca,Color cb,Color cc,Color cd,Vector2 ua,Vector2 ub,Vector2 uc,Vector2 ud)
            {
                if(colors==null)colors=new List<Color>();
                Quad(a,b,c,d);colors.Add(ca);colors.Add(cb);colors.Add(cc);colors.Add(cd);
                texCoords??=new List<Vector2>();
                texCoords.Add(ua);texCoords.Add(ub);texCoords.Add(uc);texCoords.Add(ud);
            }
            public Mesh Build(Mesh reuse = null)
            {
                var m = reuse ? reuse : new Mesh { name = "Трамвайный путь", hideFlags = HideFlags.HideAndDontSave };
                if (reuse) m.Clear();
                var format = vertices.Count <= 65535 ? IndexFormat.UInt16 : IndexFormat.UInt32;
                if (m.indexFormat != format) m.indexFormat = format;
                m.SetVertices(vertices); m.SetTriangles(indices, 0); if(colors!=null&&colors.Count==vertices.Count)m.SetColors(colors); m.RecalculateNormals();
                if (texCoords!=null && texCoords.Count==vertices.Count) m.SetUVs(0,texCoords);
                // Tiles are static until they are discarded; keep only the GPU copy.
                if (!reuse) m.UploadMeshData(true);
                return m;
            }
        }

        Buffer Get(int color)
        {
            if (!buffers.TryGetValue(color, out var b)) buffers[color] = b = new Buffer();
            return b;
        }

        void Strip(Vector3 a, Vector3 b, Vector3 x, Vector3 y, float center, float width, float height, float depth, int top, int side,float along=0)
        {
            var up = Vector3.up * height;
            var l = a + x * (center - width / 2) + up;
            var r = a + x * (center + width / 2) + up;
            var u = b + y * (center - width / 2) + up;
            var v = b + y * (center + width / 2) + up;
            var cap=Get(top);
            cap.Quad(l, u, v, r);
            float length=Vector3.Distance(a,b);
            if(top==SleeperTimber)cap.TimberUV(a,b,width);
            else if(TrackMetal(top))cap.RailCapUV(center,width,along,length);
            if (depth <= 0) return;
            var down = Vector3.down * depth;
            var sides=Get(side);
            sides.Quad(l, l + down, u + down, u);
            if(TrackMetal(side))sides.RailSideUV(center-width*.5f,depth,along,length,false);
            else if(side==SleeperTimber)sides.TimberEndUV(l,depth,length,false);
            sides.Quad(r, v, v + down, r + down);
            if(TrackMetal(side))sides.RailSideUV(center+width*.5f,depth,along,length,true);
            else if(side==SleeperTimber)sides.TimberEndUV(r,depth,length,true);
        }

        // One opaque vertex-coloured ballast/deck mesh per tile, rather than a new material per colour step.
        // Railhead curves and physical crossing weights remain owned by TramNetwork.
        readonly struct SurfaceLook
        {
            public readonly Color color;public readonly float width,open,aggregate;public readonly Vector2 cover;
            public SurfaceLook(Color c,float w,float o,float g,Vector2 cover){color=c;width=w;open=o;aggregate=g;this.cover=cover;}
            public static SurfaceLook Lerp(SurfaceLook a,SurfaceLook b,float t)=>new(Color.Lerp(a.color,b.color,t),Mathf.Lerp(a.width,b.width,t),Mathf.Lerp(a.open,b.open,t),Mathf.Lerp(a.aggregate,b.aggregate,t),Vector2.Lerp(a.cover,b.cover,t));
        }
        public readonly struct SurfacePreview
        {
            public readonly Color color;public readonly float width,height,openness,aggregate;public readonly Vector2 cover;
            public SurfacePreview(Color c,float w,float h,float o,float g=0,Vector2 cover=default){color=c;width=w;height=h;openness=o;aggregate=g;this.cover=cover;}
        }
        static Color BedTint(TramNetwork.Bed bed)=>ColorFrom(bed switch {
            TramNetwork.Bed.Grass=>0x647D40,TramNetwork.Bed.Ballast=>0x736D64,
            TramNetwork.Bed.Separate=>0x81796E,TramNetwork.Bed.Concrete=>0xACAAA3,
            TramNetwork.Bed.Depot=>0x887F75,_=>0x505054});
        static Color ColorFrom(int rgb)=>new Color32((byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb,255);
        static SurfaceLook EdgeLook(TramNetwork.Edge e)=>new(BedTint(e.bed),e.bed==TramNetwork.Bed.Separate?3.4f:2.85f,e.Raised?1:0, e.bed is TramNetwork.Bed.Ballast or TramNetwork.Bed.Separate?1f:0f,
            e.bed==TramNetwork.Bed.Grass?Vector2.right:e.bed==TramNetwork.Bed.Asphalt?Vector2.up:Vector2.zero);
        void BuildNodeSurfaces()
        {
            var totals=new Dictionary<(int,int,int),(Color color,float width,float open,float aggregate,Vector2 cover,int n)>();
            foreach(var e in source.edges)
            {
                var look=EdgeLook(e);
                void Add(int node){var key=(node,e.route,e.authoredStage);totals.TryGetValue(key,out var t);totals[key]=(t.color+look.color,t.width+look.width,t.open+look.open,t.aggregate+look.aggregate,t.cover+look.cover,t.n+1);}
                Add(e.a);Add(e.b);
            }
            foreach(var p in totals)
            {
                var t=p.Value;var c=t.color/t.n;c.a=1;
                nodeSurfaces[p.Key]=new SurfaceLook(c,t.width/t.n,t.open/t.n,t.aggregate/t.n,t.cover/t.n);
            }
        }
        SurfaceLook OwnLook(int index,float s)
        {
            var e=source.edges[index];var c=curves[index];var look=EdgeLook(e);
            // Both sides of a connected node use the same material/width/height anchor.
            // Each edge then eases to its own type over the user-selected distance.
            float transition=Mathf.Max(.001f,Mathf.Min(e.SurfaceTransition,c.Length*.5f));
            if(s<transition&&nodeSurfaces.TryGetValue((e.a,e.route,e.authoredStage),out var a))
                return SurfaceLook.Lerp(a,look,Mathf.SmoothStep(0,1,s/transition));
            if(c.Length-s<transition&&nodeSurfaces.TryGetValue((e.b,e.route,e.authoredStage),out var b))
                return SurfaceLook.Lerp(b,look,Mathf.SmoothStep(0,1,(c.Length-s)/transition));
            return look;
        }
        static Vector2 PairFlat(Vector3 p)=>new(p.x,p.z);
        bool IsFlatNative(int i)
        {
            var e=source.edges[i];if(e.route!=TramNetwork.KemerovoRoute||e.authoredStage!=0)return false;
            var a=source.nodes[e.a].point;var b=source.nodes[e.b].point;
            if(Mathf.Abs(a.y-.1f)>.13f||Mathf.Abs(b.y-.1f)>.13f)return false;
            // Low bridge decks are not ordinary at-grade pairing candidates either.
            var p=(a+b)*.5f;
            return !(p.x>-2160&&p.x<-1530&&p.z>-2500&&p.z<-1390);
        }
        static Vector2Int PairCell(Vector2 v)=>new(Mathf.FloorToInt(v.x/24),Mathf.FloorToInt(v.y/24));
        void BuildSurfacePairs()
        {
            if(!source.HasRoute(TramNetwork.KemerovoRoute))return;
            var input=Resources.Load<TextAsset>("Kemerovo/Route10PairedSurface");
            if(input)
            {
                var plan=JsonUtility.FromJson<PairPlan>(input.text);
                if(plan!=null&&plan.version==1&&plan.edges!=null&&plan.pairs!=null)
                {
                    var valid=new HashSet<int>();
                    foreach(var g in plan.edges)
                    {
                        if(g.index<0||g.index>=source.edges.Count||!IsFlatNative(g.index))continue;
                        var e=source.edges[g.index];
                        // Any subsequent manual move or profile change detaches that edge from surveyed auto-pairing.
                        if((int)e.bed!=g.bed || (PairFlat(source.nodes[e.a].point)-g.a).sqrMagnitude>.0009f || (PairFlat(source.nodes[e.b].point)-g.b).sqrMagnitude>.0009f)continue;
                        valid.Add(g.index);
                    }
                    void Add(int a,int b){if(!surfacePairs.TryGetValue(a,out var o))surfacePairs.Add(a,o=new List<int>());if(!o.Contains(b))o.Add(b);}
                    foreach(var link in plan.pairs)if(link.a!=link.b&&valid.Contains(link.a)&&valid.Contains(link.b)){Add(link.a,link.b);Add(link.b,link.a);}
                }
            }
            // The southern ring samples the adjacent main-line surface, never its own or an elevated rail.
            for(int i=0;i<curves.Length;i++)
            {
                if(!IsFlatNative(i))continue;var pts=curves[i].points;
                for(int j=1;j<pts.Length;j++)
                {
                    var a=PairFlat(pts[j-1]);var b=PairFlat(pts[j]);
                    var lo=PairCell(Vector2.Min(a,b)-Vector2.one*8);var hi=PairCell(Vector2.Max(a,b)+Vector2.one*8);
                    for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++)
                    {var k=new Vector2Int(x,z);if(!visualRailIndex.TryGetValue(k,out var bins))visualRailIndex.Add(k,bins=new List<(int,int)>());bins.Add((i,j));}
                }
            }
        }
        bool ProjectOpposite(Vector3 point,Vector3 heading,int index,int segment,ref float best,ref int partner,ref float metres)
        {
            var c=curves[index];var a=PairFlat(c.points[segment-1]);var b=PairFlat(c.points[segment]);var v=b-a;
            if(v.sqrMagnitude<.00001f||Vector2.Dot(v.normalized,PairFlat(heading).normalized)>-.80f)return false;
            var p=PairFlat(point);float t=Mathf.Clamp01(Vector2.Dot(p-a,v)/v.sqrMagnitude);float d=(a+v*t-p).sqrMagnitude;
            if(d<2.10f*2.10f||d>=best)return false;
            best=d;partner=index;metres=Mathf.Lerp(c.distances[segment-1],c.distances[segment],t);return true;
        }
        public bool TryPairedSurface(int edgeIndex,float metres,out int otherIndex,out float otherMetres)
        {
            otherIndex=-1;otherMetres=0;if(!surfacePairs.TryGetValue(edgeIndex,out var list))return false;
            var c=curves[edgeIndex];var point=c.At(metres);var heading=c.Direction(metres);float best=7.1f*7.1f;
            foreach(int i in list)for(int j=1;j<curves[i].points.Length;j++)ProjectOpposite(point,heading,i,j,ref best,ref otherIndex,ref otherMetres);
            return otherIndex>=0;
        }
        SurfaceLook Look(int index,float metres)
        {
            var own=OwnLook(index,metres);
            var c=curves[index];var q=c.CounterAt(metres);
            if(q.weight>0)
            {
                bool paired=TryMainLineLook(c.At(metres),c.Direction(metres),out var mate);
                return SurfaceLook.Lerp(own,new SurfaceLook(paired?mate.color:own.color,q.width>=1.68f?q.width:0,paired?mate.open:q.open,paired?mate.aggregate:own.aggregate,paired?mate.cover:own.cover),q.weight);
            }
            // Both tracks read one same transverse station. Averaging the two already-eased
            // material anchors eliminates staggered white/ballast seams without moving railheads.
            return TryPairedSurface(index,metres,out int i,out float s)?SurfaceLook.Lerp(own,OwnLook(i,s),.5f):own;
        }
        bool TryMainLineLook(Vector3 point,Vector3 heading,out SurfaceLook look)
        {
            look=default;if(!visualRailIndex.TryGetValue(PairCell(PairFlat(point)),out var bins))return false;
            int i=-1;float s=0,best=6.8f*6.8f;
            foreach(var r in bins)ProjectOpposite(point,heading,r.edge,r.segment,ref best,ref i,ref s);
            if(i<0)return false;look=Look(i,s);return true;
        }
        bool SharesMainHead(Vector3 head,Vector3 heading)
        {
            // A short, surveyed gauntlet has one physical common rail. If the main line is
            // moved away, its absence here restores our full independently usable gauge.
            if(!visualRailIndex.TryGetValue(PairCell(PairFlat(head)),out var bins))return false;
            var p=PairFlat(head);var dir=PairFlat(heading).normalized;
            foreach(var r in bins)
            {
                var curve=curves[r.edge];var a=PairFlat(curve.points[r.segment-1]);var b=PairFlat(curve.points[r.segment]);
                var v=b-a;float l=v.magnitude;if(l<.001f||Vector2.Dot(dir,v/l)>-.8f)continue;
                var side=new Vector2(v.y,-v.x)*((TramNetwork.Gauge+source.edges[r.edge].width)*.5f/l);
                foreach(int sign in RailSides)
                {
                    var q=p-a-side*sign;float f=Mathf.Clamp01(Vector2.Dot(q,v)/(l*l));
                    if((q-v*f).sqrMagnitude<.045f*.045f)return true;
                }
            }
            return false;
        }
        // Physical crossing interpolation may extend six metres beyond the road, but it does not
        // license asphalt to extend beyond the actual road normal or onto a neighbouring track.
        static float RoadShade(Vector3 p,TramNetwork.RoadCrossing[] roads,float feather,out float top)
        {
            top=0;float best=0;if(roads==null)return 0;
            foreach(var r in roads)
            {
                var d=new Vector2(p.x,p.z)-r.point;
                float local=r.halfWidth/Mathf.Max(.35f,r.sine)+1.65f;
                float inside=Mathf.Min(r.halfWidth-Mathf.Abs(Vector2.Dot(d,r.normal.normalized)),local-d.magnitude);
                float w=Mathf.SmoothStep(0,1,Mathf.Clamp01(inside/Mathf.Max(.06f,feather)));
                if(w>best){best=w;top=r.top;}
            }
            return best;
        }
        static bool TouchesRoad(Vector3 p,TramNetwork.RoadCrossing[] roads)
        {
            if(roads==null)return false;
            foreach(var r in roads)
            {
                var d=new Vector2(p.x,p.z)-r.point;
                if(Mathf.Abs(Vector2.Dot(d,r.normal.normalized))<=r.halfWidth+.06f && d.magnitude<=r.halfWidth/Mathf.Max(.35f,r.sine)+1.65f)return true;
            }
            return false;
        }
        static bool TieClear(Vector3 p,Vector3 forward,Vector3 side,float width,TramNetwork.RoadCrossing[] roads)
        {
            if(roads==null)return true;
            foreach(int a in RailSides)foreach(int b in RailSides)
                if(TouchesRoad(p+forward*(a*.13f)+side*(b*(width*.5f+.02f)),roads))return false;
            return !TouchesRoad(p,roads);
        }
        static SurfacePreview SurfacePoint(Vector3 head,Vector3 side,float offset,SurfaceLook look,float crossing,TramNetwork.RoadCrossing[] roads,float feather)
        {
            float open=look.open*(1-crossing);
            float width=Mathf.Lerp(look.width,Mathf.Min(look.width,2.85f),crossing);
            var p=head+side*offset;
            float blend=RoadShade(p,roads,feather,out float roadTop);
            // At full bedding the top sits 1mm UNDER the native asphalt (.075) rather
            // than a second dark rectangular road at .079. Gaps still have continuous bedding.
            float y=head.y-Mathf.Lerp(.022f,.218f,open)-.004f*crossing;
            y=Mathf.Lerp(y,roadTop-.026f,blend);
            var baseColor=Color.Lerp(look.color,ColorFrom(0x505054),crossing*.14f);
            return new SurfacePreview(Color.Lerp(baseColor,ColorFrom(0x505054),blend),width,y,open,look.aggregate*(1f-blend),Vector2.Lerp(look.cover,Vector2.up,blend));
        }
        // Distinguish the shared material from the local, physically different crossing mask.
        public SurfacePreview PreviewPairedBase(int edgeIndex,float metres)
        {
            var c=curves[edgeIndex];var s=Mathf.Clamp(metres,0,c.Length);var look=Look(edgeIndex,s);
            return new SurfacePreview(look.color,look.width,c.At(s).y,look.open,look.aggregate,look.cover);
        }
        public float PreviewRoadShade(int edgeIndex,float metres)
        {
            var e=source.edges[edgeIndex];var c=curves[edgeIndex];
            var p=c.At(Mathf.Clamp(metres,0,c.Length))+Vector3.up*e.RailHeight;
            return RoadShade(p,e.crossings,Mathf.Clamp(e.SurfaceTransition*.18f,.12f,.65f),out _);
        }
        public SurfacePreview PreviewSurface(int edgeIndex,float metres)
        {
            var e=source.edges[edgeIndex];var c=curves[edgeIndex];metres=Mathf.Clamp(metres,0,c.Length);
            var head=c.At(metres)+Vector3.up*e.RailHeight;
            return SurfacePoint(head,Vector3.zero,0,Look(edgeIndex,metres),c.CrossingAt(metres),e.crossings,Mathf.Clamp(e.SurfaceTransition*.18f,.12f,.65f));
        }
        void SurfaceStrip(Buffer buffer,Vector3 a,Vector3 b,Vector3 sa,Vector3 sb,SurfaceLook la,SurfaceLook lb,float ca,float cb,
            TramNetwork.RoadCrossing[] roads,float feather,float depth)
        {
            float wa=Mathf.Lerp(la.width,Mathf.Min(la.width,2.85f),ca),wb=Mathf.Lerp(lb.width,Mathf.Min(lb.width,2.85f),cb);
            if(wa<=.001f&&wb<=.001f)return;
            // Interpolate across the cross section, too: an oblique road boundary is diagonal
            // over the rail bed, not a series of full-width dark rectangles.
            int slices=roads!=null&&(ca>.0001f||cb>.0001f)?8:1;
            void V(Vector3 p,Vector3 side,float off,SurfaceLook look,float cross,out Vector3 q,out Color color,out Vector2 cover)
            {var v=SurfacePoint(p,side,off,look,cross,roads,feather);q=p+side*off;q.y=v.height;color=v.color;color.a=v.aggregate;cover=v.cover;}
            for(int j=0;j<slices;j++)
            {
                float u=(float)j/slices-.5f,v=(float)(j+1)/slices-.5f;
                V(a,sa,wa*u,la,ca,out var l,out var cl,out var ul);V(b,sb,wb*u,lb,cb,out var q,out var cq,out var uq);
                V(b,sb,wb*v,lb,cb,out var r,out var cr,out var ur);V(a,sa,wa*v,la,ca,out var p,out var cp,out var up);
                buffer.ColoredQuad(l,q,r,p,cl,cq,cr,cp,ul,uq,ur,up);
                if(depth<=0)continue;var down=Vector3.down*depth;
                if(j==0)buffer.ColoredQuad(l,l+down,q+down,q,cl,cl,cq,cq,ul,ul,uq,uq);
                if(j==slices-1)buffer.ColoredQuad(p,r,r+down,p+down,cp,cr,cr,cp,up,ur,ur,up);
            }
        }
        Material SurfaceMaterial()
        {
            if(surfaceMaterial)return surfaceMaterial;
            var shader=Resources.Load<Shader>("TramSurface");if(!shader)shader=Shader.Find("Panos/TramSurface");
            surfaceMaterial=new Material(shader?shader:Shader.Find("Universal Render Pipeline/Lit")){hideFlags=HideFlags.HideAndDontSave};
            if(!shader)surfaceMaterial.color=ColorFrom(0x736D64);
            else
            {
                // Both LODs, the road editor and the drivable network share the one resource.
                var finish=Resources.Load<Texture2D>("Kemerovo/TramFinish/BedMineral2k");
                if(finish)surfaceMaterial.SetTexture("_BedDetail",finish);
                var grass=Resources.Load<Texture2D>("Kemerovo/TramFinish/GrassTurf2k");
                if(grass)surfaceMaterial.SetTexture("_GrassDetail",grass);
                var asphalt=Resources.Load<Texture2D>("Kemerovo/RoadSurfaces/Asphalt-Color");
                if(asphalt)surfaceMaterial.SetTexture("_AsphaltDetail",asphalt);
            }
            return surfaceMaterial;
        }
        void FinishSurface(Buffer surface,List<(Mesh mesh,Material material)> batches)
        {
            if(surface.Count==0)return;var m=surface.Build();m.name="Трамвайный путь · плавное основание";batches.Add((m,SurfaceMaterial()));
        }
        static readonly int[] RailSides = { -1, 1 };
        static readonly float[] Fasteners = { -.91f, -.68f, .68f, .91f };
        // The three original trial edges near Shakhterov 68/95 predate
        // surveyed Route 10. Their old asphalt surface shares the concrete
        // bed's height exactly. A later realignment can move the native centre
        // just beyond RouteNearby(1.25) and accidentally expose the coplanar
        // trial strip. The stable native ownership mask, not a wider tolerance
        // on all route-0 tracks, prevents this. A user edit to any trial node,
        // cubic handle, bed or ownership immediately releases this fallback.
        static readonly Vector3[] OriginalTrialNodes={
            new(1000.69226f,.10000004f,2013.4222f),new(992.915f,.10000067f,2000.0138f),
            new(966.85443f,.100001924f,1952.2826f),new(875.55414f,.10000203f,1784.6835f)};
        static readonly Vector3[] OriginalTrialFrom={
            new(-2.5924275f,.00000021109979f,-4.4694824f),
            new(-9.095174f,.0000007406144f,-15.680561f),
            new(-30.44519f,.00000035176853f,-55.85997f)};
        static readonly Vector3[] OriginalTrialTo={
            new(2.5924275f,-.00000021109979f,4.4694824f),
            new(8.675093f,-.00000010023339f,15.916814f),
            new(30.433432f,-.000000034769375f,55.866375f)};
        static bool OriginalTrialOwned(TramNetwork map,int index,TramNetwork.Curve curve)
        {
            if(index<0||index>=OriginalTrialFrom.Length||index>=map.edges.Count||
                map.nodes.Count<OriginalTrialNodes.Length||!map.HasRoute(TramNetwork.KemerovoRoute))return false;
            var edge=map.edges[index];
            if(edge.a!=index||edge.b!=index+1||edge.route!=0||edge.authoredStage!=0||
                edge.bed!=TramNetwork.Bed.Asphalt||edge.crossings is {Length:>0}||
                edge.limit!=40f||edge.width!=.07f||edge.groove!=.035f||edge.spacing!=.65f||
                edge.rust!=.55f||edge.SurfaceTransition!=3f||edge.counterStart!=0f||edge.counterEnd!=0f||edge.counterBed!=0)return false;
            bool Same(Vector3 a,Vector3 b)=>(a-b).sqrMagnitude<.000004f;
            if(!Same(map.nodes[edge.a].point,OriginalTrialNodes[index])||
                !Same(map.nodes[edge.b].point,OriginalTrialNodes[index+1])||
                !Same(edge.from,OriginalTrialFrom[index])||!Same(edge.to,OriginalTrialTo[index]))return false;
            // Do not claim ownership of a manually repurposed trial branch.
            foreach(var e in map.edges)
                if((e.a==edge.a||e.a==edge.b||e.b==edge.a||e.b==edge.b)&&
                    !(e.route==0&&e.a>=0&&e.a<3&&e.b==e.a+1&&map.edges[e.a]==e))return false;
            float length=curve.Length;
            for(int i=0;i<=4;i++)
            {
                float s=length*i*.25f;
                if(!TramNetwork.CoversLegacy(curve.At(s),curve.Direction(s),1.25f))return false;
            }
            return true;
        }

        public TramVisual(TramNetwork map,TramNetwork.Curve[] baked=null)
        {
            source = map;
            if (!map) return;
            curves = baked??map.Bake();
            BuildNodeSurfaces();
            BuildSurfacePairs();
            for (int i = 0; i < curves.Length; ++i)
            {
                var curve = curves[i]; var middle = curve.At(curve.Length / 2);
                var edge=map.edges[i];
                // Preserve original graph. If a standalone pre-route test track lies wholly on the
                // real line, render the real line rather than a spurious third set of rails.
                if (edge.route==0 && curve.Length>3 &&
                    (OriginalTrialOwned(map,i,curve)||
                     (map.RouteNearby(curve.At(0),1.25f,curve.Direction(0)) &&
                      map.RouteNearby(curve.At(curve.Length*.25f),1.25f) && map.RouteNearby(middle,1.25f,curve.Direction(curve.Length/2)) &&
                      map.RouteNearby(curve.At(curve.Length*.75f),1.25f) && map.RouteNearby(curve.At(curve.Length),1.25f,curve.Direction(curve.Length))))) continue;
                var key = new Vector3Int(Mathf.FloorToInt(middle.x / TileSize), Mathf.FloorToInt(middle.z / TileSize),edge.authoredStage);
                if (!tiles.TryGetValue(key, out var tile))
                    tiles.Add(key, tile = new Tile { bounds = new Bounds(middle, Vector3.one), stage=edge.authoredStage, cell=CityData.CellAt(middle) });
                tile.indices.Add(i);
                foreach(var p in curve.points) tile.bounds.Encapsulate(p);
            }
            foreach (var tile in tiles.Values)
            {
                // Expand centerline bounds for the swept sleepers, ballast, rail height and offset.
                tile.bounds.Expand(new Vector3(4.0f,.65f,4.0f));
                tile.coarse = Build(tile, false);
            }
            BuildCrossingInfills();
        }

        sealed class CrossingPath
        {
            public TramNetwork.RoadCrossing spec;
            public readonly List<int> edges=new();
            public Vector2 heading;
        }
        static Vector2 Flat(Vector3 p)=>new Vector2(p.x,p.z);
        static Vector2 Normal(Vector2 d)=>new Vector2(-d.y,d.x);
        void BuildCrossingInfills()
        {
            // The city still owns the car-road mesh and colliders. A single shallow
            // visual deck has the measured crossing width and spans BOTH railbeds,
            // so their paved ends and the median edges share one clean boundary.
            // No extension along the median outside this transverse road envelope.
            var unique=new Dictionary<(Vector2 point,Vector2 normal,float width),CrossingPath>();
            for(int i=0;i<source.edges.Count;i++)
            {
                var e=source.edges[i];
                if((e.route!=TramNetwork.KemerovoRoute&&e.route!=TramNetwork.SouthernCounterLoop)||e.crossings==null)continue;
                foreach(var c in e.crossings)
                {
                    var key=(c.point,c.normal,c.halfWidth);
                    if(!unique.TryGetValue(key,out var path))
                        unique.Add(key,path=new CrossingPath{spec=c});
                    path.edges.Add(i);
                }
            }
            IEnumerable<(Vector2 a,Vector2 b)> Segments(CrossingPath path)
            {
                foreach(int i in path.edges)
                {
                    var pts=curves[i].points;
                    for(int j=1;j<pts.Length;j++)yield return (Flat(pts[j-1]),Flat(pts[j]));
                }
            }
            var paths=new List<CrossingPath>(unique.Values);
            foreach(var path in paths)
            {
                float best=float.PositiveInfinity;
                foreach(var span in Segments(path))
                {
                    var a=span.a;var v=span.b-a;
                    float t=Mathf.Clamp01(Vector2.Dot(path.spec.point-a,v)/Mathf.Max(.000001f,v.sqrMagnitude));
                    float d=(a+v*t-path.spec.point).sqrMagnitude;
                    if(d<best){best=d;path.heading=v.normalized;}
                }
            }
            bool Slice(CrossingPath path,Vector2 org,Vector2 normal,float t,out Vector2 pos,out Vector2 heading)
            {
                pos=heading=Vector2.zero;float best=float.PositiveInfinity;
                foreach(var span in Segments(path))
                {
                    var a=span.a;var v=span.b-a;
                    float len=Vector2.Dot(v,normal);
                    if(Mathf.Abs(len)<.00001f)continue;
                    float u=(t-Vector2.Dot(a-org,normal))/len;
                    if(u<-.00001f||u>1.00001f)continue;
                    var p=a+v*Mathf.Clamp01(u);
                    float d=(p-path.spec.point).sqrMagnitude;
                    if(d<best){best=d;pos=p;heading=v.normalized;}
                }
                return best<625;
            }
            var used=new HashSet<CrossingPath>();
            var byTile=new Dictionary<Vector2Int,Buffer>();
            foreach(var a in paths)
            {
                if(used.Contains(a))continue;
                var pa=a.spec.point;var n=a.spec.normal.normalized;
                CrossingPath b=null;float best=81f;
                foreach(var option in paths)
                {
                    if(option==a||used.Contains(option))continue;
                    var d=option.spec.point-pa;
                    if(d.sqrMagnitude<3.2f||d.sqrMagnitude>=best ||
                        Mathf.Abs(Vector2.Dot(d,n))>1.5f||Mathf.Abs(Vector2.Dot(n,option.spec.normal))<.96f||
                        Vector2.Dot(a.heading,option.heading)>-.84f||
                        Mathf.Abs(a.spec.top-option.spec.top)>.04f)continue;
                    best=d.sqrMagnitude;b=option;
                }
                if(b==null)continue;
                used.Add(a);used.Add(b);
                var org=(pa+b.spec.point)*.5f;
                var lateral=new Vector2(n.y,-n.x);
                if(Vector2.Dot(lateral,b.spec.point-pa)<0)lateral=-lateral;
                float hw=Mathf.Min(a.spec.halfWidth,b.spec.halfWidth);
                // A shallow underlay fills any median gap, but native asphalt (.075)
                // remains visible rather than a second differently-coloured road overlay.
                float y=(a.spec.top+b.spec.top)*.5f-.027f;
                var key=new Vector2Int(Mathf.FloorToInt(org.x/TileSize),Mathf.FloorToInt(org.y/TileSize));
                if(!byTile.TryGetValue(key,out var buffer))byTile.Add(key,buffer=new Buffer());
                bool previous=false;Vector3 pl=default,pr=default;
                int count=Mathf.Max(1,Mathf.CeilToInt(2*hw/.35f));
                for(int k=0;k<=count;k++)
                {
                    float t=Mathf.Lerp(-hw,hw,(float)k/count);
                    if(!Slice(a,org,n,t,out var l,out var lh)||!Slice(b,org,n,t,out var r,out var rh)){previous=false;continue;}
                    // Offset exactly in this section plane so the join follows a curved
                    // track rather than leaving triangular strips at a diagonal crossing.
                    // Reach the outer shoulders of both trackbeds, with only a
                    // small lateral seam margin into the already paved side-road.
                    // All longitudinal ends still lie on the exact same road cut.
                    l-=lateral*(1.425f/Mathf.Max(.35f,Mathf.Abs(Vector2.Dot(lateral,Normal(lh))))+.25f);
                    r+=lateral*(1.425f/Mathf.Max(.35f,Mathf.Abs(Vector2.Dot(lateral,Normal(rh))))+.25f);
                    if(Vector2.Dot(r-l,lateral)<.012f){previous=false;continue;}
                    var vl=new Vector3(l.x,y,l.y);var vr=new Vector3(r.x,y,r.y);
                    if(previous)
                    {
                        if(Vector3.Cross(vl-pl,pr-pl).y>0)buffer.WorldTopQuad(pl,vl,vr,pr);
                        else buffer.WorldTopQuad(pl,pr,vr,vl);
                    }
                    previous=true;pl=vl;pr=vr;
                }
            }
            foreach(var b in byTile.Values)
            {
                if(b.Count==0)continue;
                var m=b.Build();m.name="Трамвай №10 · междупутье переезда";crossingInfills.Add(m);
            }
        }

        List<(Mesh mesh, Material material)> Build(Tile tile, bool fine, bool moving = false)
        {
            var surface=new Buffer();
            foreach (int index in tile.indices)
            {
                var c=curves[index];var edge=source.edges[index];float rail=edge.RailHeight;
                int rust=(int)Mathf.Round(70+edge.rust*72)*65536+0x402D;
                float feather=Mathf.Clamp(edge.SurfaceTransition*.18f,.12f,.65f);
                Vector3 Side(int i)=>Vector3.Cross(Vector3.up,c.points[Mathf.Min(c.points.Length-1,i+1)]-c.points[Mathf.Max(0,i-1)]).normalized;
                bool NearTransition(int i)
                {
                    if(edge.HasCounterProfile)return true;
                    if(c.CrossingAtPoint(i)>.0001f||c.distances[i]<edge.SurfaceTransition||c.Length-c.distances[i]<edge.SurfaceTransition)return true;
                    if(TryPairedSurface(index,c.distances[i],out int other,out float s))
                        return s<source.edges[other].SurfaceTransition||curves[other].Length-s<source.edges[other].SurfaceTransition;
                    return false;
                }
                int previous=0;
                while(previous<c.points.Length-1)
                {
                    int i=previous+1;
                    if(!fine)while(i-previous<8&&i<c.points.Length-1&&!NearTransition(previous)&&!NearTransition(i)&&!NearTransition(i+1))i++;
                    var a=c.points[previous];var b=c.points[i];var x=Side(previous);var y=Side(i);
                    float ca=c.CrossingAtPoint(previous),cb=c.CrossingAtPoint(i);
                    var la=Look(index,c.distances[previous]);var lb=Look(index,c.distances[i]);
                    var pa=a+Vector3.up*rail;var pb=b+Vector3.up*rail;
                    SurfaceStrip(surface,pa,pb,x,y,la,lb,ca,cb,edge.crossings,feather,fine?.04f:0);
                    float op=(la.open*(1-ca)+lb.open*(1-cb))*.5f;
                    var sa=pa;var sb=pb;sa.y=SurfacePoint(pa,x,0,la,ca,edge.crossings,feather).height;sb.y=SurfacePoint(pb,y,0,lb,cb,edge.crossings,feather).height;
                    foreach(int sign in RailSides)
                    {
                        float center=sign*(TramNetwork.Gauge+edge.width)*.5f;
                        var ma=c.CounterAtPoint(previous);var mb=c.CounterAtPoint(i);
                        if(ma.weight>.99f&&mb.weight>.99f&&(ma.mask&mb.mask&(sign<0?1:2))==0&&SharesMainHead((pa+pb+(x+y)*center)*.5f,b-a))continue;
                        if(fine)
                        {
                            if(op>.08f)
                            {
                                Strip(pa,pb,x,y,center,Mathf.Lerp(.035f,.15f,op),-.112f*op-.02f*(1-op),.021f*op,rust,Iron,c.distances[previous]);
                                Strip(pa,pb,x,y,center,.026f,-.024f,.09f*op,rust,rust,c.distances[previous]);
                            }
                            if(op<.92f)
                            {
                                Strip(sa,sb,x,y,center-sign*(edge.width+edge.groove)*.5f,edge.groove*(1-op),.004f,0,Black,Black);
                                Strip(sa,sb,x,y,center-sign*(edge.width*.5f+edge.groove+.012f),.024f*(1-op),.014f,.014f*(1-op),Iron,rust,c.distances[previous]);
                            }
                        }
                        // Both LODs draw the same native railhead and gauge. No geometry edit here.
                        Strip(a,b,x,y,center,edge.width,rail,fine?.028f:0,Steel,rust,c.distances[previous]);
                    }
                    previous=i;
                }
                if(!fine)continue;
                float interval=edge.Raised?Mathf.Max(.35f,edge.spacing):.65f;
                for(float s=interval/2;s<c.Length;s+=interval)
                {
                    float w=c.CrossingAt(s);var look=Look(index,s);float open=look.open*(1-w);if(open<.15f)continue;
                    var p=c.At(s)+Vector3.up*rail;var forward=c.Direction(s);var side=Vector3.Cross(Vector3.up,forward).normalized;
                    var q=c.CounterAt(s);
                    float tieWidth=Mathf.Lerp(1.65f,2.52f,open);
                    tieWidth=Mathf.Lerp(tieWidth,Mathf.Min(tieWidth,q.ties),q.weight);
                    if(tieWidth<1.6f||q.weight>.99f&&q.mask!=3||!TieClear(p,forward,side,tieWidth,edge.crossings))continue;
                    Strip(p-forward*.12f,p+forward*.12f,side,side,0,tieWidth,-Mathf.Lerp(.026f,.132f,open),.086f*open,SleeperTimber,SleeperTimber,s-.12f);
                    if(open>.45f)foreach(float dx in Fasteners)
                        Strip(p-forward*.055f,p+forward*.055f,side,side,dx,.075f*open,-Mathf.Lerp(.026f,.098f,open),.035f*open,Iron,rust,s-.055f);
                }
                if(edge.bed is TramNetwork.Bed.Concrete or TramNetwork.Bed.Depot)
                    for(float s=1.5f;s<c.Length;s+=3)
                    {
                        if(c.CrossingAt(s)>.08f||Look(index,s).open>.15f)continue;
                        var p=c.At(s);var f=c.Direction(s);var side=Vector3.Cross(Vector3.up,f).normalized;var v=PreviewSurface(index,s);p.y=v.height+.002f;
                        Strip(p-f*.012f,p+f*.012f,side,side,0,v.width,0,0,Iron,Iron,s-.012f);
                    }
            }
            var batches = moving && tile.coarse != null ? tile.coarse : new List<(Mesh mesh, Material material)>(buffers.Count + 1);
            int used = 0;
            void Append(Buffer data, Material material, string name)
            {
                Mesh reuse = null;
                if (moving)
                {
                    if (used < batches.Count) reuse = batches[used].mesh;
                    else
                    {
                        reuse = new Mesh { hideFlags = HideFlags.HideAndDontSave };
                        reuse.MarkDynamic();
                    }
                }
                var mesh = data.Build(reuse);
                mesh.name = name;
                if (used < batches.Count) batches[used] = (mesh, material);
                else batches.Add((mesh, material));
                used++;
            }
            if (surface.Count > 0) Append(surface, SurfaceMaterial(), "Трамвайный путь · плавное основание");
            foreach (var pair in buffers) Append(pair.Value, TrackPaint(pair.Key), "Трамвайный путь");
            buffers.Clear();
            while (batches.Count > used)
            {
                Release(batches[^1].mesh);
                batches.RemoveAt(batches.Count - 1);
            }
            return batches;
        }

#if UNITY_EDITOR
        // Split moving edges out of their static batches once per gesture. The editor
        // replaces this preview after commit to refresh surveyed pairs and crossings.
        readonly List<Tile> movingTiles = new();
        readonly List<int> movingEdges = new();
        TramNetwork.RailIndex dragIndex;

        public void BeginDrag(int index, int sharedNode)
        {
            dragIndex = new TramNetwork.RailIndex(source);
            for (int i = 0; i < curves.Length; i++)
            {
                var edge = source.edges[i];
                if (i == index || edge.a == sharedNode || edge.b == sharedNode)
                    movingEdges.Add(i);
            }
            foreach (var tile in tiles.Values)
            {
                if (tile.indices.RemoveAll(movingEdges.Contains) == 0) continue;
                var rest = Build(tile, false);
                var detail = tile.fine == null ? null : Build(tile, true);
                ClearTile(tile.coarse);
                ClearTile(tile.fine);
                tile.coarse = rest;
                tile.fine = detail;
            }
            // Include standalone edges previously hidden under a surveyed line.
            foreach (int i in movingEdges)
            {
                var tile = new Tile { stage = source.edges[i].authoredStage };
                tile.indices.Add(i);
                movingTiles.Add(tile);
            }
        }

        public void UpdateDrag()
        {
            foreach (int i in movingEdges)
                curves[i] = new TramNetwork.Curve(source, source.edges[i], dragIndex);
            foreach (var tile in movingTiles)
            {
                var curve = curves[tile.indices[0]];
                tile.cell = CityData.CellAt(curve.At(curve.Length * .5f));
                tile.bounds = new Bounds(curve.points[0], Vector3.one);
                foreach (var p in curve.points) tile.bounds.Encapsulate(p);
                tile.bounds.Expand(new Vector3(4, .65f, 4));
                // Keep full resolution on the curve even when the camera is far away.
                tile.coarse = Build(tile, true, moving: true);
            }
        }
#endif

        public void Draw(Camera camera)
        {
            if (!camera) return;
            if (!world) world = Object.FindFirstObjectByType<CityWorld>();
            var at = camera.transform.position;
            int builds = 0;
            GeometryUtility.CalculateFrustumPlanes(camera,frustum);
            foreach (var tile in tiles.Values) DrawTrack(tile, false);
#if UNITY_EDITOR
            foreach (var tile in movingTiles) DrawTrack(tile, true);
#endif
            void DrawTrack(Tile tile, bool moving)
            {
                if (tile.indices.Count == 0) return;
                // Keep the hand-built switch throats, their railheads and grooves unmodified.
                // Fallback to the driveable native track when the detail layer is turned off.
                if(tile.stage!=0 && world && world.LoadedChunk(tile.cell) is CityChunk c &&
                    (tile.stage==1 && c.RadugaSouthStageActive || tile.stage==2 && c.TsimlyanskayaStageActive ||
                     tile.stage==3 && c.MinersSouthStageActive)) return;
                float distance = tile.bounds.SqrDistance(at);
                if (distance > 600 * 600 && tile.fine != null)
                {
                    ClearTile(tile.fine); tile.fine = null;
                }
                if (!GeometryUtility.TestPlanesAABB(frustum,tile.bounds)) return;
                if (!moving && distance < 320 * 320 && tile.fine == null && builds < 2)
                {
                    tile.fine = Build(tile, true); builds++;
                }
                foreach (var batch in (distance < 420 * 420 ? tile.fine : null) ?? tile.coarse)
                    Graphics.RenderMesh(new RenderParams(batch.material) { camera = camera,
                        worldBounds=batch.mesh.bounds, receiveShadows = true, shadowCastingMode=ShadowCastingMode.Off },
                        batch.mesh, 0, Matrix4x4.identity);
            }
            foreach(var mesh in crossingInfills)
                if(GeometryUtility.TestPlanesAABB(frustum,mesh.bounds))
                    Graphics.RenderMesh(new RenderParams(Paint(CrossingAsphalt)){camera=camera,worldBounds=mesh.bounds,
                        receiveShadows=true,shadowCastingMode=ShadowCastingMode.Off},mesh,0,Matrix4x4.identity);
        }

        static void ClearTile(List<(Mesh mesh, Material material)> batches)
        {
            if (batches == null) return;
            foreach(var batch in batches) Release(batch.mesh);
            batches.Clear();
        }

        public static void Release(Object item)
        {
            if (!item) return;
            if (Application.isPlaying) Object.Destroy(item);
            else Object.DestroyImmediate(item);
        }

        public void Dispose()
        {
#if UNITY_EDITOR
            foreach (var tile in movingTiles) ClearTile(tile.coarse);
            movingTiles.Clear();
            movingEdges.Clear();
            dragIndex = null;
#endif
            foreach (var tile in tiles.Values) { ClearTile(tile.fine); ClearTile(tile.coarse); }
            foreach(var mesh in crossingInfills)Release(mesh);crossingInfills.Clear();
            foreach (var material in materials.Values) Release(material);
            foreach(var material in trackMetals.Values) Release(material);trackMetals.Clear();
            Release(surfaceMaterial);surfaceMaterial=null;nodeSurfaces.Clear();surfacePairs.Clear();visualRailIndex.Clear();
            tiles.Clear(); materials.Clear();
        }
    }

    public sealed class TramCar
    {
        public readonly Transform body, front, rear;
        readonly TramVisual paint;
        readonly Transform collectorHead;
        readonly Transform[] collectorArms=new Transform[8];
        // Position close to the rear bogie: the wire stays above the collector even
        // on the extremely tight station turnback (body centre follows a chord).
        public const float CollectorDistance=10.4f;
        const float CollectorZ=6.5f-CollectorDistance, CollectorBaseY=3.28f;
        const int Glass = 0x243E49;
        public TramCar(TramVisual visual, Transform parent)
        {
            paint = visual;
            body = Part(parent, "Вагон");
            front = Bogie(parent); rear = Bogie(parent);
            Box(body, 0, .60f, 0, 2.4f, .42f, 12.85f, TramVisual.Iron);
            Box(body, 0, 1.08f, 0, 2.48f, .64f, 13, TramVisual.Red);
            Box(body, 0, 1.46f, 0, 2.5f, .14f, 13, TramVisual.Cream);
            Box(body, 0, 2.98f, 0, 2.49f, .31f, 13, TramVisual.Cream);
            Box(body, 0, 3.2f, 0, 2.25f, .14f, 12.65f, TramVisual.Steel);
            Box(body, 0, 3.36f, -1, 1.7f, .24f, 3.4f, TramVisual.Iron);
            // Lightweight roof-mounted diamond collector. It is just part of the test
            // wagon, not a physical constraint or a requirement to install live wiring.
            collectorHead=Part(body,"Полоз пантографа");
            Box(body,0,CollectorBaseY+.015f,CollectorZ,1.1f,.07f,.76f,TramVisual.Iron);
            Box(collectorHead,0,0,0,1.72f,.045f,.13f,TramVisual.Black);
            for(int side=-1;side<=1;side+=2)
            {
                Box(collectorHead,.92f*side,-.06f,0,.19f,.04f,.13f,TramVisual.Black)
                    .localRotation=Quaternion.Euler(0,0,side*-35);
                Box(body,.34f*side,CollectorBaseY+.05f,CollectorZ,.22f,.13f,.38f,TramVisual.Cream);
            }
            for(int a=0;a<collectorArms.Length;a++)
                collectorArms[a]=Box(body,0,0,0,.055f,1,.055f,TramVisual.Iron);
            for (int i = -1; i <= 1; i += 2)
            {
                Box(body, i * 1.215f, 2.16f, 0, .06f, 1.32f, 12.95f, Glass);
                for (int j = 0; j <= 11; j++)
                    Box(body, i * 1.226f, 2.16f, -6.43f + 1.17f * j, .09f, 1.35f, .094f, TramVisual.Cream);
                Box(body, 0, .67f, 6.52f * i, 2.37f, .17f, .18f, TramVisual.Black);
                Box(body, 0, 2.95f, 6.52f * i, 1.44f, .24f, .055f, TramVisual.Black);
                for (int j = -1; j <= 1; j += 2)
                    Box(body, j * .87f, 1.08f, 6.51f * i, .31f, .16f, .055f, i > 0 ? 0xFFF7B0 : 0xFF4020);
            }
            Box(body, 0, 2.17f, -6.45f, 2.39f, 1.33f, .08f, Glass);
            Box(body, 0, 2.16f, 6.45f, .06f, 1.33f, .06f, TramVisual.Black);
            Box(body, 0, 1.41f, 6.18f, 2.24f, .29f, .51f, TramVisual.Iron);
            foreach (float z in new[] { -5.26f, -.58f, 5.27f })
                foreach (int i in new[] { -1, 1 })
                {
                    Box(body, 1.27f, 1.79f, z + i * .29f, .045f, 2.07f, .54f, TramVisual.Cream);
                    Box(body, 1.30f, 2.12f, z + i * .29f, .025f, 1.17f, .43f, Glass);
                }
        }
        Transform Part(Transform parent, string title)
        {
            var t = new GameObject(title).transform;
            t.SetParent(parent, false);
            return t;
        }
        Transform Box(Transform root, float x, float y, float z, float w, float h, float d, int color, bool wheel = false)
        {
            var go = GameObject.CreatePrimitive(wheel ? PrimitiveType.Cylinder : PrimitiveType.Cube);
            var col = go.GetComponent<Collider>(); col.enabled = false; Object.Destroy(col);
            go.transform.SetParent(root, false);
            go.transform.localPosition = new Vector3(x, y, z);
            go.transform.localScale = new Vector3(w, h, d);
            go.GetComponent<Renderer>().sharedMaterial = paint.Paint(color);
            return go.transform;
        }
        Transform Bogie(Transform parent)
        {
            var t = Part(parent, "Тележка");
            Box(t, 0, .36f, 0, 1.54f, .33f, 2.24f, TramVisual.Black);
            foreach (int i in new[] { -1, 1 })
                foreach (int j in new[] { -1, 1 })
                    Box(t, .795f * i, .34f, .82f * j, .66f, .075f, .66f, TramVisual.Iron, true).localRotation = Quaternion.Euler(0, 0, 90);
            return t;
        }
        void PositionCollector(TramJourney journey)
        {
            // The collector head itself stays level, just under the wire (tube +
            // graphite), even when the body rolls on a curve.
            var contact=journey.ContactBehind(CollectorDistance);
            var target=body.InverseTransformPoint(contact);
            float hx=Mathf.Clamp(target.x,-.42f,.42f),hz=Mathf.Clamp(target.z,CollectorZ-.38f,CollectorZ+.38f);
            float hy=(contact.y-.057f-body.position.y-hx*body.right.y-hz*body.forward.y)/Mathf.Max(.1f,body.up.y);
            var head=new Vector3(hx,Mathf.Clamp(hy,4.48f,6.35f),hz);
            collectorHead.localPosition=head;
            collectorHead.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(body.forward,Vector3.up),Vector3.up);
            int n=0;
            void Arm(Vector3 a,Vector3 b)
            {
                var t=collectorArms[n++];var d=b-a;
                t.localPosition=(a+b)*.5f; t.localRotation=Quaternion.FromToRotation(Vector3.up,d);
                t.localScale=new Vector3(.052f,d.magnitude,.052f);
            }
            for(int side=-1;side<=1;side+=2)
            {
                float x=.31f*side;
                var bottom=new Vector3(x,CollectorBaseY+.13f,CollectorZ);
                var top=body.InverseTransformPoint(collectorHead.TransformPoint(new Vector3(x,-.045f,0)));
                float midY=(bottom.y+top.y)*.5f;
                // Both hinges are the same distance from the collector centre:
                // the visual diamond closes smoothly as the collector lowers.
                float halfSpan=Mathf.Clamp(1.13f-.15f*(top.y-bottom.y),.56f,.94f);
                var forward=(bottom+top)*.5f;forward.y=midY;
                var back=forward;forward.z+=halfSpan;back.z-=halfSpan;
                Arm(bottom,forward);Arm(forward,top);Arm(bottom,back);Arm(back,top);
            }
        }

        public void Pose(TramJourney journey)
        {
            void Place(Transform t, float back)
            {
                var a = journey.Behind(back - .82f); var b = journey.Behind(back + .82f);
                t.SetPositionAndRotation((a + b) * .5f, Quaternion.LookRotation(a - b));
            }
            Place(front, 2.35f); Place(rear, 10.65f);
            var heading = front.position - rear.position;
            float bend = Vector3.SignedAngle(rear.forward, front.forward, Vector3.up);
            float roll = Mathf.Clamp(bend * journey.speed * journey.speed * .001f, -3, 3);
            body.SetPositionAndRotation((front.position + rear.position) * .5f, Quaternion.LookRotation(heading) * Quaternion.Euler(0, 0, roll));
            PositionCollector(journey);
        }
    }
}
