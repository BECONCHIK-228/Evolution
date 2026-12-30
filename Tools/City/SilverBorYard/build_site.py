#!/usr/bin/env python3
"""Build a guarded RDS4 courtyard stage, never touching live assets.
Run with standard Python + numpy, shapely, pillow (project work/yardlibs works)."""
import math,sys,os,json,struct,itertools,hashlib
from pathlib import Path
from collections import defaultdict
R=Path(os.environ.get("EVOLUTION_ROOT",str(Path.home()/"Documents/GitHub/Evolution")))
sys.path.insert(0,str(R/"work/yardlibs"))
import numpy as np
from shapely import set_precision
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union as union,nearest_points,triangulate
from PIL import Image,ImageDraw
from site_plan import *
from narrow_fixes import *
D=Path(__file__).parent
OUT=Path(os.environ.get('CITYBUILD_OUT',str(D))).expanduser().resolve()
if OUT==R or R in OUT.parents or OUT in R.parents:raise RuntimeError('CITYBUILD_OUT must be an isolated directory outside the Evolution checkout')
inp=D/'inputs'; qa=OUT/'qa'; dist=OUT/'package';qa.mkdir(exist_ok=True,parents=True);dist.mkdir(exist_ok=True,parents=True)
rt=json.loads((inp/'runtime-tile.json').read_text())
models=json.loads((inp/'west.json').read_text())['models']+json.loads((inp/'east.json').read_text())['models']
ids={str(m['id']) for m in models}
def xy(v):return (v['x'],v['z']) if isinstance(v,dict) else ((v[0],v[2]) if len(v)==3 else tuple(v))
def polygons(g):
 if g.geom_type=='Polygon':return [g]
 return [p for sub in getattr(g,'geoms',[]) for p in polygons(sub)]
def lines(g):
 if g.geom_type in ('LineString','LinearRing'):return [g]
 return [p for sub in getattr(g,'geoms',[]) for p in lines(sub)]
def clean(g):return set_precision(g.buffer(0),.0001)
def strip(path,half):
 p=np.array(path,dtype=float);ns=[]
 for i in range(len(p)):
  v0=p[i]-p[max(0,i-1)];v1=p[min(len(p)-1,i+1)]-p[i]
  def normal(v):
   n=np.linalg.norm(v)
   return np.array([-v[1],v[0]])/n if n>1e-8 else np.array([0.,0.])
  a,b=normal(v0),normal(v1);s=a+b;n=np.linalg.norm(s)
  if n>1e-8:s/=n
  ns.append(s/max(.45,s@a,s@b))
 n=np.array(ns)*half
 return union([Polygon([p[i]-n[i],p[i]+n[i],p[i+1]+n[i+1],p[i+1]-n[i+1]]).buffer(0) for i in range(len(p)-1)])
# Geometry source sampled by actual Unity. Preserve primary avenue, its tram and adjacent walkway.
# The stock kind>=2 shoulder is included as a hard mask, so no collision overlays there.
rawroads={}; stock=[]; roadareas=[]
for r in rt['roads']:
 ps=[xy(v) for v in r['world']]; axis=LineString(ps)
 if not axis.intersects(domain.buffer(20)):continue
 half=float(r['width'])/2
 g=strip(ps,half+(1.4 if r['kind']>=2 else 0))
 rawroads[r['id']]=(axis,g,r)
 stock.append(g); 
 if r['kind']!=0:roadareas.append(strip(ps,half))
roadcut=clean(union(stock)); stockAsphalt=clean(union(roadareas))
# Legacy 76–84 terrain touch-up mask; read exact original RDS4 so nothing gets duplicated.
def old_stage_mask(path):
 b=path.read_bytes();pos=12;cnt=struct.unpack_from('<I',b,8)[0];out=[]
 for n in range(cnt):
  strings=[]
  for j in range(3):
   k=struct.unpack_from('<H',b,pos)[0];pos+=2;strings.append(b[pos:pos+k].decode());pos+=k
  solid,road,nv,ni=struct.unpack_from('<BBII',b,pos);pos+=10
  vv=np.frombuffer(b,dtype='<f4',count=nv*5,offset=pos).reshape(nv,5);pos+=20*nv
  ii=np.frombuffer(b,dtype='<u4',count=ni,offset=pos).reshape(-1,3);pos+=4*ni
  if solid:
   for t in vv[ii]:
    if np.max(t[:,1])>.25 or np.min(t[:,1])<-.05:continue
    q=Polygon(t[:,[0,2]]+[1024,2048])
    if q.is_valid and q.area>1e-6 and q.intersects(domain):out.append(q)
 return union(out)
legacyPath=R/'Game/Assets/Resources/Kemerovo/Shakhterov7684Yard.bytes'
if hashlib.sha256(legacyPath.read_bytes()).hexdigest()!='f76661849a6c640b5a09e6fbbbf66ca891c61a60943a4e291a961abe8160842c':raise ValueError('Existing 76–84A stage changed: inspect new protection geometry before rebuilding')
legacy=clean(old_stage_mask(legacyPath))
# Hard building footprints from live plus exact new model manifests. Never edit building assets.
houses={}
for h in rt['houses']:
 center=xy(h['pivot']);ring=[(center[0]+v['x'],center[1]+v['y']) for v in h['outer']]
 if len(ring)>2:houses[str(h['id'])]=Polygon(ring).buffer(0)
for m in models:
 if m.get('kmcPolygonXZ'):houses[str(m['id'])]=Polygon(m['kmcPolygonXZ']).buffer(0)
bldgs=clean(union([g for g in houses.values() if g.intersects(domain.buffer(10))]))
stairs=[]; entries=[]; toeBuffers=[]; entrywalk=[]
add("RetailTile",union([magTiles,store88Tile]))
add("RetailAsphalt",union([magAsphalt,store88Asphalt,schoolGate]))
add("Walk",southernWalk)
for mat in list(plan):plan[mat]=[g.difference(reserves) for g in plan[mat]]
basepaths=clean(union([*stock,*[g for k,gg in plan.items() if k in ['Walk','CourtWalk','Road','FineGravel','RetailTile','RetailAsphalt'] for g in gg]]))
# A measured link at each actual model toe. No surface beneath its independent stairs.
for m in models:
 for n,e in enumerate(m.get('entrances',[])):
  if not e.get('toeWorld'):continue
  t=np.array(xy(e['toeWorld']));v=np.array(e.get('outwardXZ') or (0,0),dtype=float)
  if np.linalg.norm(v)<.5:
   v=t-np.array(houses[str(m['id'])].centroid.coords[0])
  v/=np.linalg.norm(v); u=np.array([-v[1],v[0]])
  apron=Polygon([xy(q) for q in e.get('apronWorld',[])]).buffer(0) if len(e.get('apronWorld',[]))>=3 else Polygon()
  if not apron.is_empty:stairs.append(apron)
  # Walk size is constrained to the actual porch width.
  width=min(3.0,max(1.7,float(e.get('width') or 2.45)))
  start=t+v*.025
  # The manifest toe can lie slightly inside its apron; begin exactly at its outward-most corner.
  if not apron.is_empty:
   proj=max((np.array(p)-t)@v for p in apron.exterior.coords)
   if proj>.03:start=t+v*(proj+.03)
  exit=start+v*1.35
  ray=LineString([exit,exit+v*20])
  hit=ray.intersection(basepaths)
  if not hit.is_empty:
   dest=np.array(nearest_points(Point(exit),hit)[1].coords[0]);dist0=float(np.linalg.norm(dest-exit))
   if dist0<.08:dest=exit+v*.48
  else:
   dest=np.array(nearest_points(Point(exit),basepaths)[1].coords[0])
   if np.linalg.norm(dest-exit)>19:dest=exit+v*5
  g=LineString([start,exit,dest]).buffer(width/2,quad_segs=5,cap_style=2,join_style=1)
  # Inclusion of actual entrances just outside satellite crop boundary, but never cross old stage.
  entryMat='RetailTile' if str(m['id']) in ('1494122104832','326935139328') and e.get('kind')!='residential' else 'PavedEntry' if str(m['id']) in ('505042349056','1494122104832') or e.get('kind') not in ('residential','детсад') else 'Entry'
  add(entryMat,g);entrywalk.append(g);toeBuffers.append(g.buffer(.30))
  entries.append({'id':str(m['id']),'address':m['address'],'number':e.get('number',n+1),'kind':e.get('kind',''),'toe':t.tolist(),'start':start.tolist(),'outward':v.tolist(),'dest':dest.tolist(),'width':width,'material':entryMat})
domain=clean(union([domain,*entrywalk]).intersection(box(1024,2048,2048,3072)))
staircut=clean(union(stairs)); physicalMask=clean(union([roadcut,legacy,bldgs,staircut]))
# Actual gravel at the southern end of #25, on the former stock local service lane.
# Leave stock road colliders; only the confirmed local segment receives a render-only wear material.
gp=Point(geo(86.133633,55.410808)); candidates=[(a.distance(gp),k,a,g,r) for k,(a,g,r) in rawroads.items() if r['kind']==1 and r['profile']=='' and a.distance(gp)<10]
gravelVisual=Polygon(); gravelId=None
if candidates:
 _,gravelId,ax,_,r=min(candidates)
 dd=ax.project(gp); pa=ax.interpolate(max(0,dd-15));pb=ax.interpolate(min(ax.length,dd+24))
 pts=[pa.coords[0]]+[p for p in ax.coords if max(0,dd-15)<ax.project(Point(p))<min(ax.length,dd+24)]+[pb.coords[0]]
 gv=LineString(pts).buffer(float(r['width'])/2+2,cap_style=2,join_style=1).intersection(domain)
 add('FineGravel',gv)
 gravelVisual=clean(gv.intersection(strip([xy(x) for x in r['world']],float(r['width'])/2)).difference(bldgs).difference(legacy))
# Roads take priority over pedestrian material at crossing, but school/exterior walkways
# retain independent material outside. Rubber play plots intentionally win over parking shapes.
drive=clean(union(plan['Road']))
for mat in ['Walk','CourtWalk']:
 plan[mat]=[g.difference(drive) for g in plan[mat]]
if 'FineGravel' in plan:
 gravelGround=union(plan['FineGravel'])
 plan['Road']=[g.difference(gravelGround) for g in plan['Road']]
# Prioritize actual model-entry patch, narrow walks then parking. All planar surfaces exclusive.
surf={};used=physicalMask
order=['RetailTile','RetailAsphalt','PavedEntry','Entry','RubberDark','RubberRed','RubberGreen','CourtWalk','Walk','FineGravel','Sand','Road']
for mat in order:
 g=clean(union(plan.get(mat,[])).intersection(domain).difference(used))
 # remove tiny projection fragments and inaccessible slivers below 0.045m²
 g=clean(union([p for p in polygons(g) if p.area>.045 and p.buffer(-.018).area>.002]))
 surf[mat]=g;used=clean(union([used,g]))
# Curbs only where road apron meets actual unpaved verge, not model thresholds/stock road seams.
curbExcl=union([roadcut.buffer(.30),legacy.buffer(.35),bldgs.buffer(.55),staircut.buffer(.40),
               union(toeBuffers),union([surf[k] for k in ['Walk','Entry','PavedEntry','RetailAsphalt','RetailTile','CourtWalk','FineGravel','Sand','RubberDark','RubberRed','RubberGreen']]).buffer(.14),domain.boundary.buffer(.35)])
edges=surf['Road'].boundary.difference(curbExcl)
# Put curb outside asphalt to avoid duplicate level surfaces/colliders.
curbg=clean(union([q.buffer(.075,quad_segs=3,cap_style=2,join_style=1) for q in lines(edges) if q.length>.85]).difference(surf['Road']).difference(physicalMask))
# Half width .075 outside; add another .075 to retain realistic visible 15cm block wherever possible.
curbg=clean(curbg.buffer(.055,quad_segs=3).difference(used))
westcurb=curbg.intersection(union([p('W',[(0,0),(1100,0),(1100,850),(0,850)]),p('C',[(0,0),(940,0),(940,950),(0,950)])]))
eastcurb=clean(curbg.difference(westcurb));westcurb=clean(westcurb)
mesh={};stats={};rays=[];shapeAreas={}
def bucket(mat,solid=True,road=False,group=''):
 key=(group or mat,mat,solid,road)
 if key not in mesh:mesh[key]=[[],[],{}]
 return mesh[key]
def put(t,mat,solid=True,road=False,group=''):
 a,b,c=np.array(t,dtype=float);cross=np.cross(b-a,c-a)
 if np.linalg.norm(cross)<.000003:return
 tf=(np.array(t)-[1024,0,2048]).astype(np.float32).astype(float);qc=np.cross(tf[1]-tf[0],tf[2]-tf[0])
 if np.linalg.norm(qc)<.000003 or qc@cross<=0:return
 vs,idx,cache=bucket(mat,solid,road,group)
 for x,y,z in (a,b,c):
  r=tuple(round(float(n),5) for n in (x-1024,y,z-2048,x/4,z/4))
  k=cache.get(r)
  if k is None:k=cache[r]=len(vs);vs.append(r)
  idx.append(k)
def xyz(pt,y):return (pt[0],y,pt[1])
def tri2(pts,y,mat,solid,road,group):
 t=[xyz(p,y(p) if callable(y) else y) for p in list(pts)[:3]]
 if np.cross(np.subtract(t[1],t[0]),np.subtract(t[2],t[0]))[1]<0:t[1],t[2]=t[2],t[1]
 put(t,mat,solid,road,group)
def planar(g,y,mat,solid=True,road=False,group=''):
 done=0
 def tess(p,k):
  nonlocal done
  if p.area<.000008:return
  if len(p.exterior.coords)==4 and not p.interiors:
   tri2(p.exterior.coords,y,mat,solid,road,group);done+=p.area;return
  for t in triangulate(p):
   if p.covers(t):tri2(t.exterior.coords,y,mat,solid,road,group);done+=t.area;continue
   if k<6:
    for frag in polygons(t.intersection(p)):tess(frag,k+1)
 for p in polygons(g):tess(p,0)
 if abs(done-g.area)>max(.025,g.area*.00018):raise ValueError(('triangulation',mat,done,g.area))
 return done
def extruded(g,bottom,top,mat,solid=True,group=''):
 planar(g,top,mat,solid,False,group)
 for p in polygons(g):
  for r in [p.exterior,*p.interiors]:
   co=list(r.coords)
   if (r==p.exterior)!=r.is_ccw:co.reverse()
   for a,b in zip(co,co[1:]):
    p0,p1,p2,p3=xyz(a,bottom),xyz(b,bottom),xyz(b,top),xyz(a,top)
    put((p0,p2,p1),mat,solid,False,group);put((p0,p3,p2),mat,solid,False,group)
Y={'RetailTile':.075,'RetailAsphalt':.075,'PavedEntry':.075,'Entry':.075,'RubberDark':.075,'RubberRed':.075,'RubberGreen':.075,'CourtWalk':.075,'Walk':.075,'FineGravel':.041,'Sand':.039,'Road':.075}
def probe(p,y,mat,label=None,tol=.045,allowGround=False):
 rays.append({'x':round(p[0],4),'z':round(p[1],4),'minY':round(y-tol,4),'maxY':round(y+tol,4),'colliderContains':('SBY_'+mat if not allowGround else None),'allowedGround':allowGround,'label':label or mat})
ramps={}
for mat,g in surf.items():
 if mat in ("Entry","PavedEntry","RetailTile"):
  rampPieces=[];taken=Polygon();total=0
  for e in [e for e in entries if e["material"]==mat]:
   t=np.array(e["start"]);v=np.array(e["outward"]);u=np.array([-v[1],v[0]])
   h=e["width"]/2;reach=.85
   ramp=Polygon([t-u*h,t+u*h,t+v*reach+u*h,t+v*reach-u*h]).intersection(g).difference(taken)
   if ramp.area>.003:
    def height(p,t=t,v=v):return .012+.063*min(1,max(0,(np.array(p)-t)@v/.85))
    total+=planar(ramp,height,mat,True,True)
    rampPieces.append((ramp,height));taken=union([taken,ramp])
  ramps[mat]=rampPieces;total+=planar(g.difference(taken),Y[mat],mat,True,True)
  stats[mat]=round(total,2)
 else:stats[mat]=round(planar(g,Y[mat],mat,True,mat in ["Road","Walk","CourtWalk"]),2)
 for p in sorted(polygons(g),key=lambda q:-q.area)[:20]:
  if p.area<1:continue
  pos=p.representative_point().coords[0]
  y=next((height(pos) for r,height in ramps.get(mat,[]) if r.covers(Point(pos))),Y[mat])
  probe(pos,y,mat,tol=.025)
# Dark square tile joints are authored in a seamless mipmapped texture, not coplanar geometry.
for mat,g in [('CurbRose',westcurb),('Curb',eastcurb)]:
 extruded(g,.006,.153,mat);stats[mat]=round(g.area,2)
 for p in sorted(polygons(g),key=lambda q:-q.area)[:10]:
  if p.area<.2:continue
  probe(p.representative_point().coords[0],.153,mat,tol=.02)
if gravelVisual.area>.5:planar(gravelVisual,.082,'GravelWear',False,False)
# North of No.27, public 2025 panorama and satellite show compacted dirt/gray crushed stone
# rather than asphalt (separate parking row south of narrow grass median).
# This is a *render-only* skin on the existing local, unprofiled Osinovskaya strip.
# Keep the original road and walkway, exact collision height, route, width and road points.
# +19 mm offset hides the legacy .090 center-paint layer without physical changes.
northKey="191095838720"
north=rawroads.get(northKey)
if north is not None and north[2]["kind"]==2 and not north[2]["profile"]:
 axis,_,nr=north
 exact=strip([xy(x) for x in nr["world"]],nr["width"]/2)
 # Manually observed unpaved region immediately behind No.27, terminating before the eastern junction.
 # The bounded longitudinal section stops at existing junctions and cannot enter the private sector.
 q0=axis.interpolate(axis.project(Point(1548,2783)));q1=axis.interpolate(axis.project(Point(1682,2827)))
 ss0=axis.project(q0);ss1=axis.project(q1)
 seq=[q0.coords[0]]+[q for q in axis.coords if ss0<axis.project(Point(q))<ss1]+[q1.coords[0]]
 northWear=clean(LineString(seq).buffer(nr["width"]/2+.04,cap_style=2,join_style=2).intersection(exact))
 if northWear.area>10:
  planar(northWear,.094,"GravelWear",False,False,"OsinovskayaSurface")
  stats["OsinovskayaVisualOnly_m2"]=round(northWear.area,2)
  stats["OsinovskayaPhysicalHeight"]=.075
# Additional parking markings: real white thin lines perpendicular to the row.
paint=[]
for f,a,b,n,depth in stall_rows:
 a=np.array(w(f,a));b=np.array(w(f,b));v=b-a;ln=np.linalg.norm(v);v/=ln
 d=np.array([-v[1],v[0]])
 pn=np.array(n,dtype=float)*[1,-1]
 if d@pn<0:d=-d
 nslots=int(ln/2.65)
 for i in range(nslots+1):
  start=a+v*min(ln,i*2.65);end=start+d*depth
  paint.append(LineString([start,end]).buffer(.066,cap_style=2))
# Clip actual markings to authored or existing asphalt, don't paint gravel / lanes beyond yard.
marking=clean(union(paint).intersection(union([surf['Road'],stockAsphalt])).difference(gravelVisual.buffer(.4)).difference(bldgs).difference(legacy))
planar(marking,.096,'Paint',False,False,'ParkingPaint');stats['parkingLines_m2']=round(marking.area,2)
# Sport field outline / basketball markings, scaled inside the confirmed field.
court=surf['RubberGreen']
if not court.is_empty:
 target=max(polygons(court),key=lambda g:g.area); q=np.array(target.minimum_rotated_rectangle.exterior.coords[:-1]); i=max(range(4),key=lambda j:np.linalg.norm(q[(j+1)%4]-q[j]))
 ex=q[(i+1)%4]-q[i];ex/=np.linalg.norm(ex);ez=np.array([-ex[1],ex[0]]);c=np.array(target.centroid.coords[0])
 hx=max(abs((p-c)@ex) for p in q)-.85;hz=max(abs((p-c)@ez) for p in q)-.85
 def cp(a,b):return c+ex*a+ez*b
 ls=[LineString([cp(-hx,-hz),cp(hx,-hz),cp(hx,hz),cp(-hx,hz),cp(-hx,-hz)]),LineString([cp(0,-hz),cp(0,hz)]),Point(c).buffer(1.3,quad_segs=18).boundary]
 for sign in (-1,1):
  ls.append(LineString([cp(sign*hx,-2.2),cp(sign*(hx-4.1),-2.2),cp(sign*(hx-4.1),2.2),cp(sign*hx,2.2)]))
 courtmarks=union([x.buffer(.04,cap_style=2) for x in ls]).intersection(target.buffer(-.08))
 planar(courtmarks,.084,'Paint',False,False,'CourtPaint')
# Batched geometric props, separate from ground. No cars or trees embedded in these meshes.
def cube(c,dim,mat,solid=False,group='',ang=0):
 c=np.array(c);x,y,z=np.array(dim)/2;ca=math.cos(ang);sa=math.sin(ang)
 vs=[c+np.array((a*ca-b*sa,d,a*sa+b*ca)) for a,d,b in [(-x,-y,-z),(x,-y,-z),(-x,-y,z),(x,-y,z),(-x,y,-z),(x,y,-z),(-x,y,z),(x,y,z)]]
 for f in [(1,3,2,0),(6,7,5,4),(4,5,1,0),(3,7,6,2),(2,6,4,0),(5,7,3,1)]:
  put([vs[f[0]],vs[f[1]],vs[f[2]]],mat,solid,False,group);put([vs[f[0]],vs[f[2]],vs[f[3]]],mat,solid,False,group)
def tube(a,b,r,mat,sides=7,solid=False,group=''):
 a=np.array(a);b=np.array(b);d=b-a;ln=np.linalg.norm(d)
 if ln<1e-5:return
 d/=ln;u=np.cross(d,[0,1,0] if abs(d[1])<.95 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u)
 vv=[u*math.cos(j*2*math.pi/sides)*r+v*math.sin(j*2*math.pi/sides)*r for j in range(sides)]
 for j in range(sides):
  k=(j+1)%sides
  put((a+vv[j],a+vv[k],b+vv[k]),mat,solid,False,group);put((a+vv[j],b+vv[k],b+vv[j]),mat,solid,False,group)
  put((a,a+vv[k],a+vv[j]),mat,solid,False,group);put((b,b+vv[j],b+vv[k]),mat,solid,False,group)
def framepoint(center,x,z,ang=0,h=0):return (center[0]+math.cos(ang)*x-math.sin(ang)*z,h,center[1]+math.sin(ang)*x+math.cos(ang)*z)
def shed(center,ang):
 # A-shaped panel-roof play canopy: red and green alternating strips, blue edge,
 # floor left open. Actual proportions approximate from public panorama.
 L=2.75;W=2.0;low=.76;peak=2.45
 for x in [-L,L]:
  for s in [-1,1]:
   tube(framepoint(center,x,s*W,ang,.075),framepoint(center,x,0,ang,peak),.055,'FenceGreen',6,False,'SchoolShelterFrame')
 for x in [-L,L]:tube(framepoint(center,x,-W,ang,low),framepoint(center,x,W,ang,low),.06,'FenceGreen',6,False,'SchoolShelterFrame')
 for j in range(12):
  x0=-L+2*L*j/12;x1=-L+2*L*(j+1)/12
  for sign in [-1,1]:
   a=framepoint(center,x0,0,ang,peak);b=framepoint(center,x1,0,ang,peak);c=framepoint(center,x1,sign*W,ang,low);d=framepoint(center,x0,sign*W,ang,low)
   # Two faces at roof thickness, outward normals.
   mat='PlayRed' if (j//3)%2 else 'PlayGreen'
   for off in [0,-.045]:
    t=[(h[0],h[1]+off,h[2]) for h in (a,b,c,d)]
    put((t[0],t[1],t[2]),mat,False,False,'SchoolShelterRoof_'+mat);put((t[0],t[2],t[3]),mat,False,False,'SchoolShelterRoof_'+mat)
    put((t[2],t[1],t[0]),mat,False,False,'SchoolShelterRoof_'+mat);put((t[3],t[2],t[0]),mat,False,False,'SchoolShelterRoof_'+mat)
  # corrugated small raised ribs represented by geometry at strip seam
 for s in [-1,1]:
  tube(framepoint(center,-L,s*W,ang,low),framepoint(center,L,s*W,ang,low),.045,'PlayBlue',6,False,'SchoolShelterEdge')
 for x in [-L,L]:
  for s in [-1,1]:tube(framepoint(center,x,0,ang,peak),framepoint(center,x,s*W,ang,low),.045,'PlayBlue',6,False,'SchoolShelterEdge')
# Enclosure shown in 2025. Approximate outline from aerial; omit actual entrance routes,
# do not reproduce lock/access details. Metal sections maintain ordinary walkable exterior.
schoolf=school.boundary.difference(union([roadcut.buffer(1),surf['Road'].buffer(.7),surf['Walk'].buffer(.40),surf['CourtWalk'].buffer(.45),surf['Entry'].buffer(.65),surf['PavedEntry'].buffer(.65),surf['RetailTile'].buffer(.65),surf['RetailAsphalt'].buffer(.65),bldgs.buffer(1)]))
fenceLength=0.
for line in lines(schoolf):
 if line.length<2:continue
 fenceLength+=line.length
 for j in range(math.ceil(line.length/2.65)):
  a=np.array(line.interpolate(j*line.length/math.ceil(line.length/2.65)).coords[0]);b=np.array(line.interpolate((j+1)*line.length/math.ceil(line.length/2.65)).coords[0])
  d=b-a;ang=math.atan2(d[1],d[0]);ln=np.linalg.norm(d)
  if ln<.18:continue
  mat=['FenceGreen','FenceBlue','FenceGold'][j%3]
  cube((a[0],.72,a[1]),(.07,1.44,.07),mat,False,'SchoolFence_'+mat,ang)
  for level in (.15,1.30):tube(xyz(a,level),xyz(b,level),.018,mat,5,False,'SchoolFence_'+mat)
  for k in range(1,max(2,int(ln/.18))):
   c=a+d*(k/max(2,int(ln/.18)))
   tube(xyz(c,.14),xyz(c,1.32),.013,mat,5,False,'SchoolFence_'+mat)
  # one slim simplified physical panel per section; display is individual metal rods.
  cube(((a[0]+b[0])/2,.70,(a[1]+b[1])/2),(ln,1.36,.055),'PhysicsOnly',True,'SchoolFenceCollision',ang)
stats['schoolFence_m']=round(fenceLength,2)
shelterCount=0;schoolUsed=union([bldgs.buffer(.65),roadcut.buffer(.3),surf['Road'].buffer(.4),surf['Walk'].buffer(.35),surf['CourtWalk'].buffer(.25),staircut.buffer(.3)])
for c in shelter_centers:
 center=w('W',c)
 if Point(center).buffer(2.9).intersects(schoolUsed):continue
 # orient roof longitudinally along actual school plot diagonal.
 shed(center,.29);shelterCount+=1
stats['shelters']=shelterCount
# Toy structures from visible playgrounds. Mesh grouping by material, physical post/steps only.
def slide(center,angle=0):
 def fp(x,y,z):return framepoint(center,x,z,angle,y)
 for a in [-.62,.62]:
  for b in [-.62,.62]:tube(fp(a,.075,b),fp(a,2.28,b),.046,'PlayGreen',8,True,'PlayPosts')
 cube(fp(0,1.0,0),(1.35,.105,1.35),'Deck',True,'PlayDeck',angle)
 # two-color gable and painted panel railings
 for s,m in [(-1,'PlayRed'),(1,'PlayGold')]:
  a=fp(-.84,2.65,0);b=fp(.84,2.65,0);c=fp(.84,2.23,s*.83);d=fp(-.84,2.23,s*.83)
  for tri in [(a,b,c),(a,c,d),(c,b,a),(d,c,a)]:put(tri,m,False,False,'PlayRoof_'+m)
 for q in [-1,1]:
  for y in [1.32,1.78]:tube(fp(-.61,y,q*.62),fp(.61,y,q*.62),.025,'PlayRed',6,False,'PlayBarrier')
 # slide profile, rounded foot and raised rim
 coords=[(.60,1.05),(.95,.98),(1.3,.75),(1.65,.43),(2.02,.16),(2.42,.09)]
 for (a,y),(b,h) in zip(coords,coords[1:]):
  p1,p2,p3,p4=fp(a,y,-.31),fp(a,y,.31),fp(b,h,.31),fp(b,h,-.31)
  for tri in [(p1,p2,p3),(p1,p3,p4),(p3,p2,p1),(p4,p3,p1)]:put(tri,'PlayRed',False,False,'PlaySlide')
  for s in [-1,1]:tube(fp(a,y+.08,s*.32),fp(b,h+.08,s*.32),.045,'PlayGold',7,False,'PlayRims')
 for j in range(5):cube(fp(-.7-.16*j,1.0-.18*j,0),(.20,.095,.64),'Deck',True,'PlaySteps',angle)
 for s in [-1,1]:tube(fp(-.65,1.48,s*.33),fp(-1.5,.45,s*.33),.025,'PlayBlue',6,False,'PlayBarrier')
def swing(center,angle=0):
 def fp(x,y,z):return framepoint(center,x,z,angle,y)
 for x in [-1.25,1.25]:
  for s in [-1,1]:tube(fp(x,.075,s*.75),fp(x,2.25,0),.043,'PlayBlue',8,True,'SwingFrame')
 tube(fp(-1.3,2.25,0),fp(1.3,2.25,0),.055,'PlayGold',8,False,'SwingBeam')
 for x in [-.66,.66]:
  for q in [-.19,.19]:tube(fp(x+q,2.19,0),fp(x+q,.72,0),.009,'Steel',5,False,'SwingHangers')
  cube(fp(x,.69,0),(.46,.052,.25),'Deck',False,'SwingSeats',angle)
def hoop(center,angle=0):
 p=lambda a,b,c:framepoint(center,a,c,angle,b)
 tube(p(-.60,.075,0),p(-.60,3.06,0),.07,'FenceGreen',8,True,'HoopPosts')
 tube(p(-.60,2.97,0),p(0,2.97,0),.045,'FenceGreen',7,False,'HoopFrame')
 cube(p(0,3.03,0),(.055,.85,1.32),'Board',False,'HoopBoard',angle)
 ring=[p(.30+.23*math.cos(j*math.pi/12),2.78,.23*math.sin(j*math.pi/12)) for j in range(25)]
 for a,b in zip(ring,ring[1:]):tube(a,b,.014,'PlayRed',6,False,'HoopRing')
playcount=0;playarea=union([surf['RubberDark'],surf['RubberRed'],surf['RubberGreen'],surf['Sand']])
for f,c,kind in playpoints:
 pt=Point(w(f,c)); area=playarea.buffer(-1.25)
 if area.is_empty:continue
 if not area.covers(pt):
  pp=nearest_points(pt,area)[1]
  if pt.distance(pp)>4:continue
  pt=pp
 center=pt.coords[0]
 if Point(center).buffer(1.25).intersects(union([bldgs,roadcut,staircut])):continue
 {'Slide':slide,'Swing':swing,'Hoop':hoop}[kind](center,.30);playcount+=1
stats['playModules']=playcount
# Specific 24к4 court colored square rubber and visible carousel/rocker.
pattern=surf["RubberDark"].intersection(__import__("site_plan").p("E",[(729,324),(774,311),(790,355),(754,372)]))
if pattern.area>2:
 cx,cz=pattern.centroid.coords[0];bb=pattern.bounds
 blocks=defaultdict(list);theta=.30;co=math.cos(theta);si=math.sin(theta)
 def pb(u,v):return (cx+co*u-si*v,cz+si*u+co*v)
 n=int(math.ceil(max(bb[2]-bb[0],bb[3]-bb[1]))/1.35)
 for i in range(-n,n+1):
  for j in range(-n,n+1):
   u=i*1.35;v=j*1.35
   q=Polygon([pb(u,v),pb(u+1.35,v),pb(u+1.35,v+1.35),pb(u,v+1.35)])
   q=q.intersection(pattern)
   if q.area>.02:blocks["RubberPatternRed" if (i+j)%3==0 else "RubberPatternGreen"].append(q)
 for mat,bl in blocks.items():planar(union(bl),.079,mat,False,False)
 safe=pattern.buffer(-1.3)
 if not safe.is_empty:
  c0=Point(w("E",(759,355))); pt=nearest_points(c0,safe)[1];c=pt.coords[0]
  r=.85;disk=Point(c).buffer(r,quad_segs=12)
  extruded(disk,.20,.30,"PlayBlue",False,"CarouselDisk")
  tube(xyz(c,.075),xyz(c,.93),.060,"PlayGold",8,True,"CarouselPost")
  for i in range(3):
   a=i*math.pi*2/3;p2=(c[0]+.61*math.cos(a),c[1]+.61*math.sin(a))
   tube(xyz(c,.83),xyz(p2,.83),.022,"PlayGold",7,False,"CarouselGuard")
   tube(xyz(p2,.31),xyz(p2,.83),.025,"PlayGold",7,False,"CarouselGuard")
  stats["carousel"]=1
  c1=Point(w("E",(770,350)));pt=nearest_points(c1,safe)[1];c=pt.coords[0]
  hel=[(c[0]+.10*math.cos(j*math.pi/6),.10+j*.013,c[1]+.10*math.sin(j*math.pi/6)) for j in range(26)]
  for a,b in zip(hel,hel[1:]):tube(a,b,.018,"Steel",6,False,"RockerSpring")
  cube((c[0],.57,c[1]),(.61,.19,.28),"PlayRed",False,"RockerBody",.28)
  cube((c[0]-.20,.75,c[1]),(.12,.23,.26),"PlayGold",False,"RockerBack",.28)
  stats["rocker"]=1
# Two small benches at visible E courtyard edge. Include only if on actual public paths.
for f,q in [('E',(617,497)),('E',(757,365)),('E',(796,480)),('C',(705,547))]:
 pt=Point(w(f,q));available=union([surf['Walk'],surf['CourtWalk'],playarea]).buffer(-.2)
 if available.is_empty:continue
 if not available.covers(pt):
  np0=nearest_points(pt,available)[1]
  if pt.distance(np0)>3:continue
  pt=np0
 c=pt.coords[0];angle=.28
 for a in [-.65,.65]:
  cube(framepoint(c,a,0,angle,.26),(.065,.48,.43),'PlayBlue',False,'BenchMetal',angle)
 for j in range(4):cube(framepoint(c,0,-.19+.12*j,angle,.49),(1.65,.055,.091),'Deck',False,'BenchSlats',angle)
 for j in range(3):cube(framepoint(c,0,.24,angle,.70+.115*j),(1.65,.084,.055),'Deck',False,'BenchSlats',angle)
# Placement manifest: shared reusable 4K no extra atlas and no warehouse trees across the road.
treeRecords=[]
treeForbidden=union([used,curbg,school,legacy,bldgs.buffer(1),roadcut.buffer(1)])
for f,p0,kind,scale in trees:
 center=Point(w(f,p0)); radius=(1.53 if kind=='Park4K_PineYoung' else 2.0 if kind=='Park4K_LeafyWide' else 1.72)*scale
 if not domain.buffer(-.4).covers(center) or center.buffer(radius).intersects(treeForbidden) or any(center.distance(Point(x['world']))<3.1 for x in treeRecords):continue
 if any(center.distance(Point(xy(o.get('position',o.get('world',[0,0,0])))))<4.2 for o in rt.get('props',[])):continue
 treeRecords.append({'kind':kind,'world':list(center.coords[0]),'yaw':(len(treeRecords)*71)%360,'scale':scale})
stats['confirmed4K']=len(treeRecords)
# Exact entrance and road socket QA, looking first across remaining original and new surfaces.
allwalk=union([*surf.values(),roadcut,legacy])
entryResult=[]
for e in entries:
 t=np.array(e['start']);v=np.array(e['outward']);found=False
 for d in (.14,.33,.60,1.02,1.55,2.1,3.0):
  a=t+v*d;pt=Point(a)
  matches=[k for k,g in surf.items() if g.covers(pt)]
  if matches:
   mat=matches[0];yy=next((height(a) for r,height in ramps.get(mat,[]) if r.covers(pt)),Y[mat]);probe(a,yy,mat,f"{e['id']} toe {e['number']} +{d:.2f}",.025);found=True;break
  if roadcut.covers(pt):found=True;entryResult.append({'id':e['id'],'number':e['number'],'stockSocket':a.tolist()});break
 if not found:entryResult.append({'id':e['id'],'number':e['number'],'weak':True,'start':e['start']})
for label,qq in retailSurface:
 for i,q in enumerate(qq):
  pt=Point(q)
  matches=[k for k in ("RetailTile","RetailAsphalt") if surf[k].covers(pt)]
  if matches:
   mat=matches[0];yy=next((height(q) for rr,height in ramps.get(mat,[]) if rr.covers(pt)),Y[mat])
   probe(q,yy,mat,label+" plaza "+str(i),.025)
for label,q in [("School gate approach",(1499.0,2542.2)),("School gate apron",(1501.3,2548.65)),("School courtyard link",(1505.5,2554.10))]:
 pt=Point(q);matches=[k for k,g in surf.items() if g.covers(pt)]
 if matches:probe(q,Y[matches[0]],matches[0],label,.022)
# Seam tests across coincident stock/supplemented road edges, not just points in middle.
for k,(a,g,r) in rawroads.items():
 if r['kind']==0:continue
 seam=surf['Road'].boundary.intersection(g.boundary.buffer(.025))
 if seam.length<.6:continue
 for line in sorted(lines(seam),key=lambda q:-q.length)[:2]:
  if line.length<1:continue
  p0=line.interpolate(line.length/2);pa=nearest_points(p0,surf['Road'].buffer(-.16))[1]
  if pa.distance(p0)<.6:probe(pa.coords[0],.075,'Road',f'socket {k}',.025)
# Negative preserve bounds: random safe grass away from designed surfaces and stock, reference-only locations.
for f,p0 in [('W',(691,427)),('W',(562,590)),('C',(630,690)),('E',(450,641)),('E',(907,425))]:
 p0=Point(w(f,p0))
 if p0.distance(used)>1.1 and p0.distance(curbg)>1.1:probe(p0.coords[0],0,'Ground','grass unchanged',.025,True)
# Geometry QA: exclusive surface areas and no encroachment on stock/legacy/building masks.
for (a,g),(b,h) in itertools.combinations(surf.items(),2):
 if g.intersection(h).area>.025:raise ValueError(('surface overlap',a,b,g.intersection(h).area))
for a,g in surf.items():
 if g.intersection(physicalMask).area>.025:raise ValueError(('protected overlap',a,g.intersection(physicalMask).area))
# Shared resource files; never modify a source copy, importer or old layout.
dst=dist/'Game/Assets/Resources/Kemerovo';dst.mkdir(exist_ok=True,parents=True)
def s16(f,s):
 bb=s.encode('utf-8');f.write(struct.pack('<H',len(bb))+bb)
with (dst/'SilverBorYard.bytes').open('wb') as f:
 parts=[(key,val) for key,val in mesh.items() if len(val[1])>2]
 f.write(struct.pack('<4sII',b'RDS4',1,len(parts)))
 for (group,mat,solid,road),(vs,idx,_) in parts:
  s16(f,'SBY_'+group);s16(f,mat);s16(f,'');f.write(struct.pack('<BBII',solid,road,len(vs),len(idx)))
  f.write(np.array(vs,dtype='<f4').tobytes());f.write(np.array(idx,dtype='<u4').tobytes())
# One original stage-local texture (dark square concrete, authentic size 0.30m / 3.6m repeat).
# Mips/anisotropic filtering replace planar joints. No cloned/shared source textures.
import subprocess
tileOut=dst/"SilverBorRetailSquarePavers.png"
subprocess.run([sys.executable,str(D/"retail_tiles.py"),str(tileOut)],check=True)
meta=(R/"Game/Assets/Resources/Kemerovo/Quarter8183ComfortPavers.png.meta").read_text()
import re
meta=re.sub(r"guid: [0-9a-f]{32}","guid: aeb3bf6634155840bffbe9f68f121a85",meta,count=1)
meta=meta.replace("maxTextureSize: 2048","maxTextureSize: 1024").replace("filterMode: 1","filterMode: 2").replace("aniso: 1","aniso: 8")
tileOut.with_suffix(".png.meta").write_text(meta)
stats.update(parts=len(parts),vertices=sum(len(v[0]) for _,v in parts),triangles=sum(len(v[1])//3 for _,v in parts),colliderGroups=sum(1 for g,v in parts if g[2]),entryCount=len(entries),entryProblems=entryResult,gravelStockId=gravelId,legacyProtected_m2=round(legacy.area,2),guardRoadIds=[k for k,(a,g,r) in rawroads.items() if g.intersects(domain)])
(qa/'stats.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False));(qa/'yard-probes.json').write_text(json.dumps(rays,ensure_ascii=False,indent=2));(qa/'entrances-resolved.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2));(qa/'plantings.json').write_text(json.dumps(treeRecords,indent=2))
(qa/'surfaces.json').write_text(json.dumps({a:g.wkt for a,g in surf.items()}))
# Visual plan from actual generated geometry. Includes original exact routes and building polygons.
bounds=domain.bounds;loX,loZ,hiX,hiZ=bounds;scale=2.4
im=Image.new('RGB',(int((hiX-loX)*scale+36),int((hiZ-loZ)*scale+36)),(106,122,82));dr=ImageDraw.Draw(im)
def px(p):return (18+(p[0]-loX)*scale,18+(hiZ-p[1])*scale)
def draw(g,color):
 for p in polygons(g):
  dr.polygon([px(q) for q in p.exterior.coords],fill=color)
  for r in p.interiors:dr.polygon([px(q) for q in r.coords],fill=(106,122,82))
draw(roadcut,(56,58,60));draw(legacy,(90,94,98))
palette={'Road':(78,79,79),'Walk':(146,143,134),'CourtWalk':(171,166,153),'Entry':(156,154,144),'PavedEntry':(196,177,154),'RetailTile':(104,103,101),'RetailAsphalt':(79,79,79),'Sand':(165,146,101),'FineGravel':(130,113,91),'RubberDark':(85,77,74),'RubberRed':(129,69,64),'RubberGreen':(54,116,91)}
for a,g in surf.items():draw(g,palette[a])
draw(marking,(231,230,218));draw(westcurb,(161,113,101));draw(eastcurb,(181,176,166))
draw(bldgs,(211,204,186));draw(staircut,(168,164,154))
for e in entries:
 point=px(e['toe']);dr.ellipse((point[0]-3,point[1]-3,point[0]+3,point[1]+3),fill=(255,175,40))
for tr in treeRecords:
 point=px(tr['world']);dr.ellipse((point[0]-5,point[1]-5,point[0]+5,point[1]+5),fill=(32,83,43))
im.save(qa/'plan.png')
print(json.dumps(stats,indent=2,ensure_ascii=False))
