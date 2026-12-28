#!/usr/bin/env python3
"""Native pair-aware surface rendering and editor controls; preserve pre-existing visual transitions."""
import argparse
from pathlib import Path

def patch_visual(s):
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a[:100];s=s.replace(a,b)
 rep('            [System.NonSerialized] public Color[] surfaceColors;','            [System.NonSerialized] public Color[] surfaceColors;\n            [System.NonSerialized] public float[] surfaceOpen;')
 rep('        Material surfaceMaterial;','''        Material surfaceMaterial;
        [System.Serializable] sealed class PairEdge { public int index,bed;public Vector2 a,b; }
        [System.Serializable] sealed class PairLink { public int a,b; }
        [System.Serializable] sealed class PairPlan { public int version;public PairEdge[] edges;public PairLink[] pairs; }
        readonly Dictionary<int,List<int>> surfacePairs=new();
        readonly Dictionary<Vector2Int,List<(int edge,int segment)>> visualRailIndex=new();''')
 rep('        SurfaceLook Look(int index,float s)\n        {','        SurfaceLook OwnLook(int index,float s)\n        {')
 needle='        // Physical crossing interpolation may extend six metres beyond the road, but it does not'
 rep(needle,'''        static Vector2 PairFlat(Vector3 p)=>new(p.x,p.z);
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
            // The decorative opposing loop is not a native graph edge; index only flat surveyed tracks
            // to read the same physical station and material transition as its real active mate.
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
            // Both tracks read one same transverse station. Averaging the two already-eased
            // material anchors eliminates staggered white/ballast seams without moving railheads.
            return TryPairedSurface(index,metres,out int i,out float s)?SurfaceLook.Lerp(own,OwnLook(i,s),.5f):own;
        }
        bool TryDecorativeMate(Vector3 point,Vector3 heading,out SurfaceLook look)
        {
            look=default;if(!visualRailIndex.TryGetValue(PairCell(PairFlat(point)),out var bins))return false;
            int i=-1;float s=0,best=6.8f*6.8f;
            foreach(var r in bins)ProjectOpposite(point,heading,r.edge,r.segment,ref best,ref i,ref s);
            if(i<0)return false;look=Look(i,s);return true;
        }
'''+needle)
 rep('        public SurfacePreview PreviewSurface(int edgeIndex,float metres)\n', '''        // Distinguish the shared material from the local, physically different crossing mask.
        public SurfacePreview PreviewPairedBase(int edgeIndex,float metres)
        {
            var c=curves[edgeIndex];var s=Mathf.Clamp(metres,0,c.Length);var look=Look(edgeIndex,s);
            return new SurfacePreview(look.color,look.width,c.At(s).y,look.open);
        }
        public float PreviewRoadShade(int edgeIndex,float metres)
        {
            var e=source.edges[edgeIndex];var c=curves[edgeIndex];
            var p=c.At(Mathf.Clamp(metres,0,c.Length))+Vector3.up*e.RailHeight;
            return RoadShade(p,e.crossings,Mathf.Clamp(e.SurfaceTransition*.18f,.12f,.65f),out _);
        }
        public SurfacePreview PreviewSurface(int edgeIndex,float metres)
''')
 rep('            BuildNodeSurfaces();','            BuildNodeSurfaces();\n            BuildSurfacePairs();')
 rep('            section.surfaceColors=new Color[pts.Length];','            section.surfaceColors=new Color[pts.Length];section.surfaceOpen=new float[pts.Length];')
 rep('                var c=sum/weights;c.a=1;section.surfaceColors[i]=c;','''                var c=sum/weights;c.a=1;section.surfaceColors[i]=c;section.surfaceOpen[i]=Mathf.Clamp01(pts[i].open);
                int prev=i==0&&section.closed?last-1:Mathf.Max(0,i-1),next=i==last&&section.closed?1:Mathf.Min(last,i+1);
                if(TryDecorativeMate(pts[i].p,pts[next].p-pts[prev].p,out var mate))
                {section.surfaceColors[i]=mate.color;section.surfaceOpen[i]=mate.open;}''')
 rep('            if(section.closed)section.surfaceColors[last]=section.surfaceColors[0];','            if(section.closed){section.surfaceColors[last]=section.surfaceColors[0];section.surfaceOpen[last]=section.surfaceOpen[0];}')
 rep('var p=s.points[i];return new(s.surfaceColors[i],p.width>=1.68f?p.width:0,Mathf.Clamp01(p.open));','var p=s.points[i];return new(s.surfaceColors[i],p.width>=1.68f?p.width:0,s.surfaceOpen[i]);')
 # Keep all LOD transition vertices across paired surface anchor even where local original bed remains unchanged.
 rep('                bool NearTransition(int i)=>c.CrossingAtPoint(i)>.0001f||c.distances[i]<edge.SurfaceTransition||c.Length-c.distances[i]<edge.SurfaceTransition;','''                bool NearTransition(int i)
                {
                    if(c.CrossingAtPoint(i)>.0001f||c.distances[i]<edge.SurfaceTransition||c.Length-c.distances[i]<edge.SurfaceTransition)return true;
                    if(TryPairedSurface(index,c.distances[i],out int other,out float s))
                        return s<source.edges[other].SurfaceTransition||curves[other].Length-s<source.edges[other].SurfaceTransition;
                    return false;
                }''')
 rep('            Release(surfaceMaterial);surfaceMaterial=null;nodeSurfaces.Clear();','            Release(surfaceMaterial);surfaceMaterial=null;nodeSurfaces.Clear();surfacePairs.Clear();visualRailIndex.Clear();')
 return s

def patch_editor(s):
 n='        float tangentArm=.33f;';assert s.count(n)==1;s=s.replace(n,n+'\n        int pairedRail=-1;float pairDistance=3.4f;')
 n='            if (pick != rail) { rail = pick; SceneView.RepaintAll(); }';assert s.count(n)==1;s=s.replace(n,'            if (pick != rail) { rail = pick; pairedRail=-1; SceneView.RepaintAll(); }')
 n='            editEnd = GUILayout.Toolbar(editEnd ? 1 : 0, new[] { "Начало", "Конец" }) == 1;';assert s.count(n)==1
 s=s.replace(n,'''            GUILayout.Label("Согласование двух путей",EditorStyles.boldLabel);
            using(new EditorGUILayout.HorizontalScope())
            {
                pairedRail=EditorGUILayout.IntField("Соседний участок №",pairedRail+1)-1;
                if(GUILayout.Button("Найти встречный"))
                {
                    pairedRail=-1;float best=12f;
                    var p=curve.At(curve.Length*.5f);
                    for(int i=0;i<paths.Length;i++)
                    {
                        if(i==rail)continue;var other=paths[i];float d=float.PositiveInfinity;
                        for(int j=1;j<other.points.Length;j++)d=Mathf.Min(d,HandleUtility.DistancePointToLineSegment(p,other.points[j-1],other.points[j]));
                        if(d>=best||!tracks.CanAlignPair(rail,i))continue;best=d;pairedRail=i;
                    }
                    if(pairedRail<0)ShowNotification(new GUIContent("Нет безопасного соседнего участка."));
                }
            }
            pairDistance=EditorGUILayout.Slider("Междупутье, м",pairDistance,2.9f,8);
            bool safePair=pairedRail>=0&&pairedRail<paths.Length&&pairedRail!=rail&&tracks.CanAlignPair(rail,pairedRail);
            using(new EditorGUI.DisabledScope(!safePair))
            {
                if(GUILayout.Button("Выровнять пару"))
                {
                    BeginTrackEdit("Одинаковое междупутье");
                    if(tracks.AlignPair(rail,pairedRail,pairDistance)){ChangedRails();return;}
                    ShowNotification(new GUIContent("Нельзя выровнять этот стык без нарушения соседних путей."));
                }
                bool flat= safePair && edge.authoredStage==0 && tracks.edges[pairedRail].authoredStage==0 &&
                    Mathf.Abs(tracks.nodes[edge.a].point.y-.1f)<.15f&&Mathf.Abs(tracks.nodes[edge.b].point.y-.1f)<.15f&&
                    Mathf.Abs(tracks.nodes[tracks.edges[pairedRail].a].point.y-.1f)<.15f&&Mathf.Abs(tracks.nodes[tracks.edges[pairedRail].b].point.y-.1f)<.15f;
                using(new EditorGUI.DisabledScope(!flat))
                    if(GUILayout.Button("Одинаковое основание пары"))
                    {
                        BeginTrackEdit("Согласовать основание встречных путей");
                        var mate=tracks.edges[pairedRail];mate.bed=edge.bed;mate.surfaceTransition=edge.SurfaceTransition;ChangedRails();return;
                    }
            }
            if(!safePair)GUILayout.Label("Выбери обычный соседний встречный путь. Стрелки, тупики и небезопасные стыки не меняются.",EditorStyles.wordWrappedMiniLabel);
'''+n)
 return s

def patch_legacy(s):
 # Scoped only to legacy base rail details; preserve road surfaces, any unrelated branches and authored stages.
 n='                        if(TramNetwork.Covers((a+b)*.5f+origin,b-a,1.35f)){DrawLegacy();continue;}';assert s.count(n)==1
 s=s.replace(n,'                        if(TramNetwork.CoversLegacy((a+b)*.5f+origin,b-a,1.35f)||TramNetwork.Covers((a+b)*.5f+origin,b-a,1.35f)){DrawLegacy();continue;}')
 n='''                    for(int j=1;j<piece.Length;j++)
                        Tube(wires,piece[j-1]+Vector3.up*5.8f,piece[j]+Vector3.up*5.8f,.012f,5);''';assert s.count(n)==1
 s=s.replace(n,'''                    for(int j=1;j<piece.Length;j++)
                    {
                        var p0=piece[j-1];var p1=piece[j];int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(p0,p1)/4f));
                        for(int k=0;k<n;k++)
                        {
                            var a=Vector3.Lerp(p0,p1,(float)k/n);var b=Vector3.Lerp(p0,p1,(float)(k+1)/n);
                            if(!TramNetwork.CoversLegacy((a+b)*.5f+origin,b-a,1.35f))Tube(wires,a+Vector3.up*5.8f,b+Vector3.up*5.8f,.012f,5);
                        }
                    }''')
 n='''                    float x=LogovoeAt(piece,dist,(a+b)*.5f).x+origin.x;
                    if(track<2 && x>=pavedUntil)Strip(bed,span,1.42f,.069f);''';assert s.count(n)==1
 s=s.replace(n,'''                    var mid=LogovoeAt(piece,dist,(a+b)*.5f);
                    var tangent=(LogovoeAt(piece,dist,b)-LogovoeAt(piece,dist,a)).normalized;
                    // The corrected native stage-0 paired paths own their bedding. Don't leave
                    // old offset white strips under them; never mask true authored/deck stages.
                    if(TramNetwork.CoversLegacy(mid+origin,tangent,1.35f))continue;
                    float x=mid.x+origin.x;
                    if(track<2 && x>=pavedUntil)Strip(bed,span,1.42f,.069f);''')
 n='                    if(TramNetwork.Covers(p+origin,tangent,1.35f))continue;';assert s.count(n)==1;s=s.replace(n,'                    if(TramNetwork.CoversLegacy(p+origin,tangent,1.35f)||TramNetwork.Covers(p+origin,tangent,1.35f))continue;')
 return s

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();src=a.repo/'Game/Assets';d=a.out/'Game/Assets';(d/'Scripts').mkdir(parents=True,exist_ok=True);(d/'Editor').mkdir(parents=True,exist_ok=True)
 (d/'Scripts/TramVisual.cs').write_text(patch_visual((src/'Scripts/TramVisual.cs').read_text()));(d/'Editor/CityTram.cs').write_text(patch_editor((src/'Editor/CityTram.cs').read_text()));(d/'Scripts/CityLogovoeRoad.cs').write_text(patch_legacy((src/'Scripts/CityLogovoeRoad.cs').read_text()))
if __name__=='__main__':main()
