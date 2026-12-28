#!/usr/bin/env python3
'''Targeted paired route merge trim; preserve road polygons and every genuine island.
The side strips overlap neighbouring native asphalt in the two measured junctions.
Source axes/widths from original KMC tile fragments and active ManualEdits, not screenshots guessed at runtime.'''
import argparse,collections,subprocess,re,json,os
from pathlib import Path
HERE=Path(__file__).parent

def records():
 ret=[]
 for script in ('approach_audit.py','approach_paint_audit.py'):
  x=subprocess.check_output(['/usr/bin/python3',str(HERE/script)],text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  for line in x.splitlines():
   m=re.match(r'(\d+) (\d+) \[(-?\d+), (-?\d+)\] ([\d.]+) (True|False) side (-?\d+) length ([\d.]+) from/to \(([^)]+)\) \(([^)]+)\) center \(([^)]+)\) radius ([\d.]+) other \[(.*)\]$',line)
   assert m,line
   osm,id,cx,cz,width,profile,side,length,start,end,center,radius,others=m.groups()
   # Use direct side conflicts only; all asphalt stays intact. The centreline is
   # suppressed only on its overlapping common portion, as measured separately.
   ret.append(dict(osm=int(osm),id=id,cell=[int(cx),int(cz)],width=float(width),profile=profile=='True',side=int(side),start=list(map(float,start.split(', '))),end=list(map(float,end.split(', '))),center=list(map(float,center.split(', '))),length=float(length),radius=float(radius),other=list(map(int,others.split(', ')))))
 return ret

def patch_crossings(s,rows):
 marker='        private List<(float start,float end)> Route10Masks(Road road,Vector3[] path,int selection)\n';assert s.count(marker)==1
 lines=['        // Paired route junctions: measured carriageway overlap across the exact tile seam,','        // never an extra road, and never removing the undisturbed opposite sidewalk.','        private static readonly Route10Mask[] route10PairApproaches={']
 for q in rows:
  x,z=q['cell'];px,pz=q['center'];mode={-1:4,1:3,0:5}[q['side']];lines.append(f'            new("{q["id"]}",{x},{z},{q["width"]:.4f}f,{px:.4f}f,{pz:.4f}f,{q["radius"]:.4f}f,{mode},{str(q["profile"]).lower()}),')
 lines+=['        };','        private List<(float start,float end)> Route10PairApproach(Road road,Vector3[] path,int side)=>Route10Masks(road,path,side==0?5:side>0?3:4,route10PairApproaches,true);','        private static List<(float start,float end)> Route10WithApproach(List<(float start,float end)> original,List<(float start,float end)> extra)','        {','            if(extra.Count==0)return original;','            extra.AddRange(original);extra.Sort((a,b)=>a.start.CompareTo(b.start));return extra;','        }','        private List<(float start,float end)> Route10Masks(Road road,Vector3[] path,int selection,Route10Mask[] masks=null,bool exact=false)']
 s=s.replace(marker,'\n'.join(lines)+'\n')
 n='            foreach(var m in route10Masks)';assert s.count(n)==1;s=s.replace(n,'            foreach(var m in masks??route10Masks)')
 n='!(selection==0 ? (m.mode==0||m.mode==1||(road.Profile!=null&&(m.mode==3||m.mode==4))) : selection==1 ? (m.mode==2||m.mode==5) : m.mode==selection)';assert s.count(n)==1;s=s.replace(n,'!(exact ? m.mode==selection : selection==0 ? (m.mode==0||m.mode==1||(road.Profile!=null&&(m.mode==3||m.mode==4))) : selection==1 ? (m.mode==2||m.mode==5) : m.mode==selection)')
 n='                if(best<1.05f)res.Add((center-m.radius,center+m.radius));';assert s.count(n)==1;s=s.replace(n,'                if(best<(exact ? .21f : 1.05f))res.Add((center-m.radius,center+m.radius));')
 n='            var positive=Route10Masks(road,path,3);var negative=Route10Masks(road,path,4);';assert s.count(n)==1;s=s.replace(n,n+'\n            positive=Route10WithApproach(positive,Route10PairApproach(road,path,1));negative=Route10WithApproach(negative,Route10PairApproach(road,path,-1));\n            painted=Route10WithApproach(painted,Route10PairApproach(road,path,0));')
 return s

def patch_details(s):
 n='bool geometry=true, bool paint=true)';assert s.count(n)==1;s=s.replace(n,'bool geometry=true, bool paint=true, int geometrySide=0)')
 start=s.index('        private void RoadEdges(');end=s.index('        private void ProfileRoad(',start);part=s[start:end]
 n='            if (geometry)\n';assert part.count(n)==1;part=part.replace(n,'            bool Allowed(int sign)=>geometrySide==0||geometrySide==sign;\n'+n)
 for a,b in [('if (style.carriageway && sign > 0) continue;','if (!Allowed(sign) || (style.carriageway && sign > 0)) continue;'),('if (left > 0)','if (left > 0 && Allowed(1))'),('if (right > 0)','if (right > 0 && Allowed(-1))'),('if (style.carriageway && side > 0) continue;','if (!Allowed(side) || (style.carriageway && side > 0)) continue;')]:
  assert part.count(a)==1;part=part.replace(a,b)
 # Independently restrict guardrail side if the profile ever changes; guards only target ordinary current profiles.
 n='                if (style.carriageway) AvenueGuard(path, half + .2f);\n                else\n                {\n                    AvenueGuard(path, style.BedWidth / 2 - .2f);\n                    AvenueGuard(path, -style.BedWidth / 2 + .2f);\n                }';assert part.count(n)==1;part=part.replace(n,'''                if (style.carriageway) { if(Allowed(1))AvenueGuard(path, half + .2f); }
                else
                {
                    if(Allowed(1))AvenueGuard(path, style.BedWidth / 2 - .2f);
                    if(Allowed(-1))AvenueGuard(path, -style.BedWidth / 2 + .2f);
                }''')
 s=s[:start]+part+s[end:]
 n='''            var paintGaps=Route10PaintGaps(road,path,gaps);
            foreach (var span in OpenSpans(path, gaps))
                RoadEdges(road, span, walks, lines,true,paintGaps==gaps);
            if(paintGaps!=gaps)foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);''';assert s.count(n)==1
 s=s.replace(n,'''            var paintGaps=Route10WithApproach(Route10PaintGaps(road,path,gaps),Route10PairApproach(road,path,0));
            var sidePlus=Route10PairApproach(road,path,1);var sideMinus=Route10PairApproach(road,path,-1);
            if(sidePlus.Count==0&&sideMinus.Count==0)
            {
                foreach(var span in OpenSpans(path,gaps))RoadEdges(road,span,walks,lines,true,paintGaps==gaps);
                if(paintGaps!=gaps)foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);
            }
            else
            {
                foreach(var span in OpenSpans(path,Route10WithApproach(gaps,sidePlus)))RoadEdges(road,span,walks,lines,true,false,1);
                foreach(var span in OpenSpans(path,Route10WithApproach(gaps,sideMinus)))RoadEdges(road,span,walks,lines,true,false,-1);
                foreach(var span in OpenSpans(path,paintGaps))RoadEdges(road,span,walks,lines,false,true);
            }''')
 return s

def patch_logovoe(s):
 n='''            foreach(var span in LogovoeOpen(length,gaps))
            {
                var piece=LogovoeSlice(path,distances,span.start,span.end);
                if(piece.Length<2)continue;
                if(outerWalk)''';assert s.count(n)==1
 s=s.replace(n,'''            var walkGaps=Route10WithApproach(gaps,Route10PairApproach(road,path,-1));
            foreach(var span in LogovoeOpen(length,walkGaps))
            {
                var piece=LogovoeSlice(path,distances,span.start,span.end);
                if(piece.Length<2)continue;
                if(outerWalk)''')
 n='''                // Visible edge paint; on the joined highway the inner edges are
                // represented by the single double centre line below instead.''';assert s.count(n)==1
 s=s.replace(n,'''            }
            var paintGaps=Route10WithApproach(gaps,Route10PairApproach(road,path,0));
            foreach(var span in LogovoeOpen(length,paintGaps))
            {
                var piece=LogovoeSlice(path,distances,span.start,span.end);
                if(piece.Length<2)continue;
'''+n)
 return s

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--source-logovoe',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);a=p.parse_args();rows=records();out=a.out/'Game/Assets/Scripts';out.mkdir(parents=True,exist_ok=True);src=a.repo/'Game/Assets/Scripts'
 (out/'CityRoute10RoadCrossings.cs').write_text(patch_crossings((src/'CityRoute10RoadCrossings.cs').read_text(),rows));(out/'CityDetails.cs').write_text(patch_details((src/'CityDetails.cs').read_text()));(out/'CityLogovoeRoad.cs').write_text(patch_logovoe(a.source_logovoe.read_text()));a.manifest.write_text(json.dumps({'source':'actual KMC+ManualEdits overlap only','masks':rows},ensure_ascii=False,indent=2)+'\n');print('exact side/paint masks',len(rows))
if __name__=='__main__':main()
