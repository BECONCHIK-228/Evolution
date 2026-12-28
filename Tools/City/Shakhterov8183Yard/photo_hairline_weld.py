"""Close the precisely identified <4 cm road sliver in the north #83 apron.
Do not alter any surface outside the 0.1627m² surveyed plan correction.
The adjacent older apron step is kept physically, with only watertight visual walls.
"""
from pathlib import Path
import json,numpy as np
from shapely import wkt,constrained_delaunay_triangles
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
W=Path(__file__).parent
A=(-22.3313,-11.1719);B=(-14.2493,-7.3995);C=(-14.25015,-7.4383);D0=(-14.0564,-7.3488);D1=(-14.05585,-7.3092)
T=Polygon([A,B,C]);Q=Polygon([C,B,D1,D0]);MASK=T.union(Q)
def polygons(g):
 if g.geom_type=='Polygon':
  if g.area>1e-10:yield g
 elif hasattr(g,'geoms'):
  for p in g.geoms:yield from polygons(p)
def add(g,points):
 i=len(g['vertices']);g['vertices']+=list(map(list,points));g['faces'].append(list(range(i,i+len(points))))
def top(g,poly,height):
 for p in polygons(poly):
  for tr in constrained_delaunay_triangles(p).geoms:
   a=[(x,-t,height)for x,t in list(tr.exterior.coords)[:-1]]
   if np.cross(np.subtract(a[1],a[0]),np.subtract(a[2],a[0]))[2]<0:a.reverse()
   add(g,a)
def surface_heights(g,clip):
 V=np.array(g['vertices']);ts=[]
 for f in g['faces']:
  p=V[f];q=p[:,:2].copy();q[:,1]*=-1
  if q[:,0].max()<clip.bounds[0] or q[:,0].min()>clip.bounds[2]or q[:,1].max()<clip.bounds[1]or q[:,1].min()>clip.bounds[3]:continue
  for i in range(1,len(f)-1):
   a=p[[0,i,i+1]];n=np.cross(a[1]-a[0],a[2]-a[0]); 
   if n[2]>1e-10:ts.append(a)
 T=np.array(ts);lo=T[:,:,:2].min(axis=1);hi=T[:,:,:2].max(axis=1)
 def height(x,t):
  p=np.array([x,-t]);out=[]
  for q in T[(p>=lo-.00008).all(axis=1)&(p<=hi+.00008).all(axis=1)]:
   a,b,c=q;A=np.column_stack(((b-a)[:2],(c-a)[:2]));det=np.linalg.det(A)
   if abs(det)<1e-13:continue
   u,v=np.linalg.solve(A,p-a[:2])
   if min(u,v,1-u-v)>-.001:out.append(float(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])))
  if not out:
   # Exact source rounded-coordinate boundary: probe a close neighbor only.
   out=[float(q[:,2].mean())for q in T if Polygon(q[:,:2]).distance(Point(*p))<.00014]
  return max(out) if out else None
 return height
def fix_hairline(d):
 assert 'photoHairlineWeld'not in d['meta']
 g={k:wkt.loads(p) for k,p in d['polys'].items()}
 assert g['road'].intersection(MASK).area>MASK.area-1e-8
 assert g['walk'].intersection(MASK).area<1e-8 and g['curb'].intersection(MASK).area<1e-8
 rr=next(x for x in d['groups']if x['name']=='west_parking_apron_reconstruction'and x['material']=='Road')
 walk=next(x for x in d['groups']if x['name']=='asphalt_footways'and x['material']=='Walk')
 curb=next(x for x in d['groups']if x['name']=='photo_stone_curb'and x['solid'])
 faces=[x for x in d['groups']if x['name']=='photo_stone_curb_faces']
 # Preserve exact vertex sequence and every unaffected face. Append only new
 # triangulation of road faces whose interior actually intersects the sliver.
 V=np.array(rr['vertices']);old=rr['faces'];rr['faces']=[];removed=0.;n=0
 for f in old:
  v=V[f];p=Polygon([(x,-y) for x,y,z in v])
  if not p.intersects(MASK)or p.intersection(MASK).area<1e-11:rr['faces'].append(f);continue
  assert abs(v[:,2]-.075).max()<2e-6
  removed+=p.intersection(MASK).area;n+=1
  top(rr,p.difference(MASK),.075)
 assert abs(removed-MASK.area)<.00015,(removed,MASK.area,n)
 # Exact .19 both adjacent walk boundary heights, with a matching curb cap.
 ht=surface_heights(walk,box(-24,-12.1,-14.1,-6.8))
 for v in np.linspace(np.array(A),np.array(B),21):
  if v[0]==B[0]:continue
  x,t=v;h=ht(x,t);assert h is not None and abs(h-.19)<.002,(v,h)
 top(walk,T,.19);top(curb,Q,.19)
 # Watertight outer curb face, same local stone material and y. No other
 # surface is covered or raised. Existing internal faces are below top.
 p=[(D0[0],-D0[1],.075),(D1[0],-D1[1],.075),(D1[0],-D1[1],.19),(D0[0],-D0[1],.19)]
 for f in faces:add(f,p if f['solid'] else p[::-1])
 # The neighboring actual height-step at building corner is unchanged; close
 # its exposed road/walk side with non-colliding asphalt curtains. Derive
 # segments from exact shared boundary, not a guessed broad substrate.
 s=g['road'].boundary.intersection(g['walk'].boundary).intersection(box(-26.5,-12.1,-22.95,-9.0))
 hc=surface_heights(walk,box(-27,-13,-22.8,-8.7))
 wall={'name':'photo_83_apron_step_faces','material':'Walk','solid':False,'road':False,'vertices':[],'faces':[]}
 lines=list(s.geoms)if hasattr(s,'geoms')else[s];wl=0.
 for l in lines:
  if l.geom_type!='LineString':continue
  pts=[l.interpolate(v,normalized=True)for v in np.linspace(0,1,max(2,int(np.ceil(l.length/.08))+1))]
  for a,b in zip(pts,pts[1:]):
   h0=hc(a.x,a.y);h1=hc(b.x,b.y)
   if h0 is None or h1 is None:continue
   if max(h0,h1)<.077:continue
   p=[(a.x,-a.y,.075),(b.x,-b.y,.075),(b.x,-b.y,max(.075,h1)),(a.x,-a.y,max(.075,h0))]
   add(wall,p);add(wall,p[::-1]);wl+=a.distance(b)
 assert wl>5.0,wl
 d['groups'].append(wall)
 g['road']=g['road'].difference(MASK);g['walk']=g['walk'].union(T);g['curb']=g['curb'].union(Q)
 d['polys']={k:p.wkt for k,p in g.items()}
 d['meta']['area']={k:round(p.area,3)for k,p in g.items()}
 d['meta']['photoHairlineWeld']={'roadRemovedM2':removed,'newWalkM2':T.area,'newCurbM2':Q.area,'roadFacesAffected':n,'closedVerticalM':wl,'sourceCoordinates':[A,B,C,D0,D1],'heightM':.19}
 print('HAIRLINE WELD',d['meta']['photoHairlineWeld'],flush=True)
 return d
if __name__=='__main__':
 p=W/'yard_geometry.json';d=json.load(open(p));fix_hairline(d);p.write_text(json.dumps(d,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(d['meta'],indent=2,ensure_ascii=False))
