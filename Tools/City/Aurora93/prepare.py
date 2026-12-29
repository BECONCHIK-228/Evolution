import json,shapely.geometry as G
from pathlib import Path
r=Path(__file__).resolve().parents[3]; src=json.loads((Path(__file__).parent/'source.json').read_text()); out=[]
levels={'93':[(-100,-22,6),(-22,8,8),(8,100,6)],'93D':[(-100,-15,3),(-15,10,5),(10,100,7)],'93A':[(-100,100,12)]}
for h in src:
 pyr=G.Polygon(h['rings'][0]);h['sections']=[];h['edges']=[]
 for lo,hi,num in levels[h['name']]:
  part=pyr.intersection(G.box(-1000,lo,1000,hi)); pieces=list(part.geoms) if part.geom_type=='MultiPolygon' else [part]
  for p in pieces:
   if p.area<=0:continue
   h['sections'].append({'ring':list(p.exterior.coords)[:-1],'floors':num})
  for n,a in enumerate(h['rings'][0]):
   b=h['rings'][0][(n+1)%len(h['rings'][0])]; edge=G.LineString([a,b]); seg=edge.intersection(G.box(-1000,lo,1000,hi))
   if seg.geom_type!='LineString' or seg.length<.05:continue
   c,d=list(seg.coords)[0],list(seg.coords)[-1]
   if edge.project(G.Point(c))>edge.project(G.Point(d)):c,d=d,c
   h['edges'].append({'id':n,'a':c,'b':d,'floors':num})
 out.append(h)
(r/'Tools/City/Aurora93/layout.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
