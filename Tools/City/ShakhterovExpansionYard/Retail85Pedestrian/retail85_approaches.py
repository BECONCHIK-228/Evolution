"""Retail85 frontage approach-only delta; native old stage masks and faithful
hand-observed shop/grass layout. No new or replaced road, building, or kiosk.
Runtime payload appends independently triangulated top surfaces to exact v3.1.
"""
from retail_plan import *
import struct,hashlib,copy
from collections import defaultdict
from shapely.ops import nearest_points
# Everything already present is immutable: no double geometry/soil/old walk.
PRIMARY=['road','walk','pavers','curb','dirt','gravel','lot10A','grass','field','fieldwear','play_red','play8','play_sand','school_patch']
OLD=join(*[G[k].intersection(ROI) for k in PRIMARY],*[q for arr in NATIVE.values() for _,q in arr],KIOSK)
HOUSE=clean(G['house_mask'].intersection(ROI))
PORTAL=join(PMS,G['portal_mask'].intersection(ROI))
PROTECTED=join(OLD,HOUSE,PORTAL)
# Actual site: narrow paired shop approach pads in reddish pavers parallel to the
# facade, surrounded by lawn, not a fully paved square. Photo-backed geometry
# from entrance cards, 2025 panorama and hybrid view; path dimensions estimated.
# Full main spine from Notary through five neighboring shop doors and ramps.
ROUTES=[]
def path(name,pts,width,kind='Pavers',r=1.1,cap='round'):
 c=curve_points(pts,r);p=line(c,width/2,cap);ROUTES.append((name,c,p,kind));return p
# Rounded common retail walk parallel to the exact long front. Vary position to
# allow both flight and ramp toe to join directly without occupying the lawn.
spine=path('main_retail_frontage', [(-43.8,-55.04),(-40.4,-56.15),(-38.05,-59.2),(-37.45,-62.2),(-37.38,-68.5),(-37.48,-74.8),(-37.6,-82.5),(-37.48,-89.2),(-37.65,-97.0),(-38,-103.7)],2.55,r=1.6)
# Photos show separately raised entrances and exposed green spaces between; a
# local rectangular toe pad widens only to the actual porch width. Beyond the
# short pad each portal shares the common frontage rather than an invented ramp.
for name,p,u,wid in TOES:
 if 'Kruger' in name or 'SideEntry' in name:
  # south-facing shops open to the existing old side drive, not highway.
  q=p+u*5.1
  path(('kruger' if 'Kruger' in name else 'side_entry')+'_to_drive', [p-u*.004,p+u*1.25,q],max(1.75,wid+.34),'Pavers',.85)
 elif 'OrthDoctor' in name:
  path('orth_stairs_to_existing_path',[p-u*.004,p+u*1.1,(-43.0,-145.9),(-41.5,-147.6),(-40.0,-151.88)],max(2.4,wid+.35),'Pavers',1.25,'flat')
 else:
  q=nearest_points(Point(*p),spine)[1];qr=np.array(q.coords[0]);
  # exact individual pad not merely sampled center: both sides of toe connect.
  # Ensure mesh goes beyond native ray samples to shared spine by 0.45m.
  q=qr+u*.48
  path(name,[p-u*.004,p+u*1.03,q],max(1.45,wid+.36),'Pavers',.7)
# The southern visible paved plaza for kiosks intersects the Notary access.
# Connect only to its western boundary, without overlapping the exact FBX pads.
path('notary_to_north_85_kiosk_plaza',[(-43.8,-55.04),(-40.5,-54.4),(-36.0,-53.4),(-31.0,-52.8)],2.25,'Pavers',1.4)
# One public connector across the central lawn at the visible walking alignment
# and another by the northernmost clustered shops. These are narrow grey asphalt
# paths, not a slab erasing the entire lawn. End inside old walk and clip to it.
path('central_frontage_to_avenue',[(-37.5,-80.0),(-31.4,-80.0),(-24.6,-79.9),(-16.2,-79.9)],2.15,'Walk',1.1)
path('north_shop_group_to_avenue',[(-37.8,-103.4),(-32.8,-102.1),(-27.2,-101.0),(-16.4,-101.0)],2.04,'Walk',1.4)
# Existing diagonal walk from north of #85 has a disconnected end at x≈−30.5.
# Extend just that final link to the public sidewalk; the Orth stair path joins
# it near x−40. No path superimposed on the existing diagonal itself.
path('complete_existing_north_walk_to_avenue',[(-31.8,-147.44),(-30.8,-146.99),(-26.1,-145.6),(-16.5,-145.6)],1.86,'Walk',1.2,'flat')
# Additional continuity into the old storefront apron under the existing facade
# walkway. No old paved surface is replaced, and new pavers stop at all steps.
P0=clean(join(*[p for _,_,p,k in ROUTES if k=='Pavers']).intersection(ROI))
W0=clean(join(*[p for _,_,p,k in ROUTES if k=='Walk']).intersection(ROI))
# Avoid isolated micro-slivers left by exact clipping, preserving all meaningful
# edge shapes. Round external connections at the path intersections only.
P0=rounded(P0,.24);W0=rounded(W0,.20)
def actual(g,mask,minarea=.012):
 q=clean(g.difference(mask));return join(*[p for p in polygons(q) if p.area>minarea])
PAV=actual(P0,PROTECTED)
WALK=actual(W0,join(PROTECTED,PAV))
NEW=join(PAV,WALK)
# Subtle low kerbstone only along the main paving/grass boundary (never across
# toe, curb-access crossing, or older pavement). Preserve actual green cores.
access=join(*[line([p-u*.04,p+u*1.42],wid/2+.24,'flat') for n,p,u,wid in TOES]);
borderraw=PAV.buffer(.12,quad_segs=12).difference(PAV).intersection(P0.buffer(.15)).difference(PROTECTED).difference(WALK.buffer(.06)).difference(access.buffer(.08))
CURB=join(*[q for q in polygons(clean(borderraw)) if q.area>.055])
# Compute grade from exact toe lips and surrounding prior paving edges. The
# v3.1 native road is .075m, public sidewalk .20m, kiosk pad .19m. Old V3.1
# walkway is .17m; actual public edge crosswalk is graded .075m but only around
# t=-55, where kiosk pad is the actual seam. At a toe new approach is .080m.
# Use native slopes sampled from real triangles wherever touching public path.
SEAM_DATA=[]
NEAR_NEW=NEW.buffer(.8)
for m in VM:
 if not m['collision'] or not m['material'] in ('Road','Sidewalk'):continue
 a=np.array([[p['x'],p['y'],p['z']] for p in m['triangles']]);s=stage(a[:,[0,2]])
 if not len(a) or not box(*s.min(axis=0),*s.max(axis=0)).intersects(ROI):continue
 for i in range(0,len(a),3):
  q=a[i:i+3];n=np.cross(q[1]-q[0],q[2]-q[0]);
  if n[1]<1e-8:continue
  pp=Polygon(s[i:i+3]);
  if pp.area>1e-6 and pp.intersects(NEAR_NEW): SEAM_DATA.append((pp,s[i:i+3],q[:,1]))
from shapely.strtree import STRtree
SEAMTREE=STRtree([p[0] for p in SEAM_DATA])
OLDS=[(G['walk'].intersection(ROI),.17),(G['road'].intersection(ROI),.075),(G['curb'].intersection(ROI),.185),(KIOSK,.19)]
TSEG=[]
for name,p,u,wid in TOES:
 v=np.array([-u[1],u[0]]);TSEG.append(LineString([p-v*(wid/2+.10),p+v*(wid/2+.10)]))
# Cache exact grade at tessellation vertices.
from functools import lru_cache
@lru_cache(maxsize=60000)
def height(x,t):
 pt0=Point(x,t);hh=.145;wd=1.e10;wh=.145
 for poly,h in OLDS:
  if poly.is_empty:continue
  dist=poly.distance(pt0)
  if dist<wd:wd=dist;wh=h
 i=int(SEAMTREE.nearest(pt0));pp,tri,ys=SEAM_DATA[i];dist=pp.distance(pt0)
 if dist<wd:
  q=nearest_points(pt0,pp)[1];delta=np.asarray(q.coords[0])-tri[0];uv=np.linalg.solve(np.array([tri[1]-tri[0],tri[2]-tri[0]]).T,delta);wh=float(ys[0]+uv[0]*(ys[1]-ys[0])+uv[1]*(ys[2]-ys[0]));wd=dist
 # Shared edge is height-matched, gradual within ~1m. Do not copy high details.
 wh=float(np.clip(wh,.075,.22))
 if wd<1.10:hh=wh+(.145-wh)*ss(0,1.10,wd)
 # Preserve exact toe height at contact; smoothly lift into common walk over 1m.
 dt=min(seg.distance(pt0)for seg in TSEG)
 if dt<1.55:hh=.080+(hh-.080)*ss(0,1.55,dt)
 return hh
# 0.30m cells resolve gradual grade changes; straight planar portions only
# require t slabs. All collision triangles upward in Unity, exact UV projection.
def emit(n,mat,g,fn):
 for poly in polygons(g):
  x0,t0,x1,t1=poly.bounds
  for xa,xb in zip(sample(x0,x1,.38),sample(x0,x1,.38)[1:]):
   slab=poly.intersection(box(xa,t0-.001,xb,t1+.001));
   if slab.is_empty:continue
   for q in polygons(slab):
    a,b=q.bounds[1],q.bounds[3]
    for ta,tb in zip(sample(a,b,.38),sample(a,b,.38)[1:]):
     geom(n,mat,q.intersection(box(xa,ta,xb,tb)),fn,True)
emit('expansion_retail85_pavers','RetailPavers',PAV,height)
emit('expansion_retail85_walk','Walk',WALK,height)
# Border follows adjacent pavement grade, low .018m raised from surface (not a
# barrier); preserve ramps and route entrances. Sidewalls close the tiny slab.
def curbheight(x,t):return height(x,t)+.018
emit('expansion_retail85_low_border','Curb',CURB,curbheight)
def sides(name,mat,g,top,neighbor):
 for poly in polygons(g):
  p=orient(poly,sign=1.)
  for ring in [p.exterior,*p.interiors]:
   for a,b in zip(ring.coords,list(ring.coords)[1:]):
    x,t=a;xx,tt=b;mid=Point((x+xx)/2,(t+tt)/2)
    if mid.distance(PROTECTED)<.0025 or mid.distance(neighbor)<.0025 or mid.distance(access)<.025:continue
    pts=[(x,-t,0),(xx,-tt,0),(xx,-tt,top(xx,tt)),(x,-t,top(x,t))]
    if math.hypot(xx-x,tt-t)>.003:face(name,mat,pts[::-1],False)
SIDE_BORDER=CURB.buffer(.0003)
def side_top(x,t):return curbheight(x,t) if SIDE_BORDER.covers(Point(x,t)) else height(x,t)
sides('expansion_retail85_outer_sides','Curb',join(NEW,CURB),side_top,Polygon())
# Source dataset just the new groups; existing v3.1 binary is never regenerated.
GROUPS=[dict(name=k[0],material=k[1],solid=k[2],road=False,vertices=v[0],faces=v[1]) for k,v in B.items()]
# exact geometry QA: use built polys and triangulation, test all 42 actual native
# approach probes and multiple route cross sections. Roads remain byte-for-byte.
assert PAV.intersection(WALK).area<.001
assert CURB.intersection(NEW).area<.001
assert NEW.intersection(PROTECTED).area<.001
assert CURB.intersection(PROTECTED).area<.001
NATIVE_PAVE=join(*[v for k,arr in NATIVE.items() if k in ('Road','Sidewalk') for _,v in arr],G['walk'].intersection(ROI),G['road'].intersection(ROI),G['curb'].intersection(ROI),KIOSK)
TRAV=join(NEW,NATIVE_PAVE)
checks=[]
for n,p in RP:
 q=Point(*p);ok=TRAV.buffer(.002).covers(q);which='new' if NEW.buffer(.002).covers(q) else 'old';checks.append({'label':n,'stage':p.tolist(),'support':which,'pass':ok,'expected':height(*p) if which=='new' else None});
 if not ok:print('MISSED native support',n,p)
assert all(c['pass']for c in checks),[q for q in checks if not q['pass']]
for n,route,p,k in ROUTES:
 l=LineString(route);uncovered=l.difference(TRAV.buffer(.004)).difference(PORTAL.buffer(.008))
 assert uncovered.length<.05,(n,uncovered.length,uncovered.wkt)
 # Keep physically justified path lengths, no orphan strips.
 for f in np.linspace(.08,.92,7):
  a=l.interpolate(l.length*f);assert TRAV.buffer(.004).covers(a) or PORTAL.buffer(.008).covers(a),(n,f)
# Native geometry count/probe files sent for independent physics verification.
# Retain exact original groups/polygons plus source geometry for delta provenance.
plan=json.load(open(W/'plan.json'));plan['layers']['newPavers']=out_polys(PAV);plan['layers']['newWalk']=out_polys(WALK);plan['layers']['newCurb']=out_polys(CURB);json.dump(plan,open(W/'candidate-plan.json','w'))
meta={'revision':'v3.2 narrow retail85 pedestrian approaches','baseSha':hashlib.sha256(BASE_BYTES.read_bytes()).hexdigest(),'routes':[{'name':n,'stage':c.tolist(),'kind':k}for n,c,p,k in ROUTES],'areas':{'pavers':PAV.area,'walk':WALK.area,'border':CURB.area},'nativeProbes':checks,'polygonOverlap':NEW.intersection(PROTECTED).area,'sourceRoadsChanged':0,'masks':{'pavers':PAV.wkt,'walk':WALK.wkt,'curb':CURB.wkt}}
json.dump({'groups':GROUPS,'meta':meta},open(W/'retail85_delta_geometry.json','w'),separators=(',',':'))
json.dump(meta,open(W/'retail85_delta_qa.json','w'),indent=2)
print('PASS all native approach probes',len(checks),'new',sum(c['support']=='new' for c in checks),'geometry stage areas',meta['areas'],'overlap',meta['polygonOverlap'])
print('mesh groups',[(g['name'],g['material'],len(g['vertices']),len(g['faces']))for g in GROUPS])
