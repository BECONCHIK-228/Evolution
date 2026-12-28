"""Shakhterov 81–83 quarter: source-aligned site geometry, no building/car assets.
Coordinate frame exactly matches installed Raduga stage; all reference dimensions
estimated visually unless source/runtime coordinates indicate otherwise.
"""
from pathlib import Path
import json, math, sys, struct
import numpy as np
from shapely import set_precision, constrained_delaunay_triangles
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from shapely.validation import make_valid
W=Path(__file__).resolve().parent
O=np.array([667.3954,1398.01343]);R=np.array([.877472765,-.479626466]);F=np.array([.479626466,.877472765]);A=np.array([R,-F])
S=json.loads((W/'exact/raw/house-six-exact.json').read_text());N=json.loads((W/'runtime/8183-runtime.json').read_text());VM=json.loads((W/'runtime/8183-world-triangles.json').read_text())['meshes'];NR={v['id']:v for v in N['roads']}
def stage(p):p=np.array(p);return (p-O)@A.T
def world(x,t):return O+x*R-t*F
def geo(lon,lat):return stage([(lon-86.106)*111320*math.cos(math.radians(55.387)),(lat-55.387)*111320])
def sample(a,b,step=.45):return np.linspace(a,b,max(2,int(math.ceil(abs(b-a)/step))+1))
def ss(a,b,v):u=float(np.clip((v-a)/(b-a),0,1));return u*u*(3-2*u)
def polygons(g):return [p for p in (list(g.geoms)if hasattr(g,'geoms')else[g])if p.geom_type=='Polygon']
def clean(g,minarea=.000004):
 if g.is_empty:return g
 try:g=set_precision(make_valid(g),.0001)
 except:g=make_valid(g.buffer(0))
 p=[v for v in polygons(g)if v.area>minarea];return unary_union(p).buffer(0)
def join(*g):return clean(unary_union([p for p in g if not p.is_empty]))
def rounded(g,r):return clean(g.buffer(r,quad_segs=18).buffer(-r,quad_segs=18))
def soft(g,r):return clean(g.buffer(-r,quad_segs=16).buffer(r,quad_segs=16))
def line(p,w,cap='flat'):return LineString(p).buffer(w,cap_style=cap,join_style='round',quad_segs=16)
def curve_points(points,r=3.0,step=.28):
 q=np.array(LineString(points).simplify(.11,preserve_topology=False).coords);out=[q[0]]
 for i in range(1,len(q)-1):
  a,b,c=q[i-1:i+2];u=a-b;v=c-b;d,e=np.linalg.norm(u),np.linalg.norm(v)
  if min(d,e)<.02:continue
  u/=d;v/=e
  if np.dot(u,v)<-.997:out.append(b);continue
  rr=min(r,d*.42,e*.42);p=b+u*rr;z=b+v*rr
  out.append(p)
  for t in sample(0,1,.075)[1:-1]:out.append((1-t)**2*p+2*t*(1-t)*b+t*t*z)
  out.append(z)
 out.append(q[-1]);return np.array(out)
def axis(id):return np.array([[p['x'],p['y']]for p in NR[id]['stage']])
def rib(points,width,r=2.8):
 p=curve_points(points,r);return line(p,width*.5)
def variable_rib(points,fn,r=3.0):
 p=curve_points(points,r);d=np.gradient(p,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-8);norm=np.column_stack([-d[:,1],d[:,0]]);width=np.array([fn(x,t)*.5 for x,t in p]);return clean(Polygon(np.vstack([p+norm*width[:,None],(p-norm*width[:,None])[::-1]])))
# Actual footprint rings, including existing non-target structures (never pave over them).
H={a:clean(Polygon(stage(v['world_rings'][0])))for a,v in S.items()};ALL={}
for h in json.loads((W/'exact/raw/nearby-houses.json').read_text()):
 rings=[stage(r)for r in h['world_rings']]
 if rings:ALL[h['id']]=clean(Polygon(rings[0],rings[1:]))
# Facade agent's photo-confirmed 81B low bakery annex extends only 5.4m
# south of the actual footprint; leave the real 167m driveway unobstructed.
a81=np.array([551.9559,1281.9166]);b81=np.array([585.2355,1340.3262]);u81=(b81-a81)/np.linalg.norm(b81-a81);v81=np.array([u81[1],-u81[0]])
ANNEX=clean(Polygon(stage([a81+u81*s+v81*d for s,d in [(-5.4,-3.0),(0,-3.0),(0,.55),(-5.4,.55)]])))
Hmask=join(*ALL.values(),ANNEX);Hclear=Hmask.buffer(.018,quad_segs=4)
SCOPE=box(-145,-37.4,-10.65,277.8)
# Existing previous stages. Preserve every arterial, existing tram, curb, walk, stop and
# junction except the specifically approximate western retail apron/old podium groups.
WEST_REPLACE={'west_parking_apron_Road','west_shop_walk_Pavers'}
PODIUM={'shop_pavement_tiles_Pavers','shop_pavement_tiles_Bed','shop_podium_Pavers','shop_podium_CurbRose','shop_railings_Steel','shop_steps_Pavers','shop_ramp_Pavers'}
native={};preserve=[];oldapron=None;oldped=None;oldpod=[]
def poly_of(m):
 v=np.array([[p['x'],p['y'],p['z']]for p in m['triangles']]);p=stage(v[:,[0,2]]);pol=[]
 for i in range(0,len(v),3):
  a,b,c=v[i:i+3];n=np.cross(b-a,c-a)
  if n[1]<1e-8:continue
  q=Polygon(p[i:i+3]);
  if q.area>.000001 and q.intersects(SCOPE.buffer(2)):pol.append(q)
 return clean(unary_union(pol)).intersection(SCOPE.buffer(2)) if pol else Polygon()
for m in VM:
 path=m['path'];name=m['mesh']
 if not m.get('collision') or m['material'] not in ['Road','Sidewalk','Grass']:continue
 if not ('Радуга — южная детализация' in path or 'Шахтёров · Радуга — 230 м' in path or 'Цимлянская — детальный перекрёсток' in path):continue
 g=poly_of(m)
 if g.is_empty:continue
 native[name]=g
 if name=='west_parking_apron_Road':oldapron=g;continue
 if name=='west_shop_walk_Pavers':oldped=g;continue
 if name in PODIUM:oldpod.append(g);continue
 preserve.append(g)
assert oldapron is not None and oldped is not None
# Native Cims road not replaced, and generic north-service tail outside site.
CIMS=line(axis('88256724992'),3.5)
PRESERVE=join(*preserve,CIMS)
# Exact 81B new building platform supplied by facade worker (2.2m deep), plus 5 stair toes.
platform_world=np.array([(551.9559,1281.9166),(585.2355,1340.3262),(587.1469,1339.237),(553.8673,1280.8274)])
PLATFORM=clean(Polygon(stage(platform_world)))
a,b=platform_world[:2];U=(b-a)/np.linalg.norm(b-a);V=np.array([U[1],-U[0]])
steps=[]
for s in (6.,19.,32.,45.,59.):
 p=a+U*s;steps.append(Polygon(stage([p-1.6*U+V*2.15,p+1.6*U+V*2.15,p+1.6*U+V*3.13,p-1.6*U+V*3.13])))
annex_platform=Polygon(stage([a81+u81*s+v81*d for s,d in [(-5.4,.55),(0,.55),(0,2.2),(-5.4,2.2)]]))
annex_toe=np.array([552.92,1278.26]);annex_step=Polygon(stage([annex_toe+u81*1.35,annex_toe-u81*1.35,annex_toe-u81*1.35-v81*.55,annex_toe+u81*1.35-v81*.55]))
PLATFORM=join(PLATFORM,*steps,annex_platform,annex_step)
# Exact entrances/porches from six separately modeled houses. Data file can be updated
# before final mesh build; absent entries preserve bare OSM wall strips, not false steps.
ENTRIES=json.loads((W/'entrances.json').read_text()) if (W/'entrances.json').exists()else []
ENTRY_MASKS=[];LANDINGS=[]
for e in ENTRIES:
 if 'footprint' in e:
  pp=np.array(e['footprint']);g=clean(Polygon(stage(pp)if e.get('frame')=='world'else pp));ENTRY_MASKS.append(g)
 if 'toe' in e:
  xy=stage(e['toe'])if e.get('frame')=='world'else np.array(e['toe']);LANDINGS.append((xy,e))
PORTALS=join(PLATFORM,*ENTRY_MASKS)
# OSM axes: actual service carriageways and two U-shaped internal loops. Outer raw
# service width3.5m is a cartographic default; observed populated driveway widths used.
ids=['191038891008','191038892032','194199480320','194199484416','194199489536','194199490560','194199497728','194199479296']
DRIVES={}
DRIVES[ids[0]]=variable_rib(axis(ids[0]),lambda x,t:6.25+3.2*ss(259,276,t),3.7)
DRIVES[ids[1]]=variable_rib(axis(ids[1]),lambda x,t:5.25+3.1*ss(-70,-18,x) if t<82.5 else 5.5,4.7)
DRIVES[ids[2]]=rib(axis(ids[2]),5.25,3.55)
DRIVES[ids[3]]=rib(axis(ids[3]),5.55,3.2)
DRIVES[ids[4]]=rib(axis(ids[4]),5.35,3.6)
DRIVES[ids[5]]=variable_rib(axis(ids[5]),lambda x,t:6.0+1.2*ss(-35,-15,x),3.0)
DRIVES[ids[6]]=variable_rib(axis(ids[6]),lambda x,t:5.65+2.35*ss(-65,-17,x),3.8)
# north existing road10 approaches from outside; trim only last few metres and exact source width.
p=axis(ids[7]);ll=LineString(p);p0=[]
for a,b in zip(p,p[1:]):
 if max(a[1],b[1])<-36:continue
 if min(a[1],b[1])<-36:
  q=a+(b-a)*((-36-a[1])/(b[1]-a[1]));p0.append(q)
 if b[1]>=-36:p0.append(b)
DRIVES[ids[7]]=rib(p0,3.50,1.4) if len(p0)>1 else Polygon()
# Additional visually confirmed short arm inside 83, ending near north playground.
# No fabricated western motor connection across triangular grass at t50.
new_arm=variable_rib([(-80.51,50.37),(-82.6,46.8),(-82.6,27.0),(-82.1,19.5)],lambda x,t:4.7,2.4)
# Green-space and actual playground masks from georeferenced 2025 satellite.
PLAY83=soft(box(-79.0,15.2,-52.3,29.3),1.25)
PLAY81=soft(box(-94.1,205.2,-85.7,220.3),.65)
K_COORD=[(86.1139648,55.3994715),(86.1143099,55.399357),(86.1143479,55.3993939),(86.114509,55.3993404),(86.1144955,55.399212),(86.1147668,55.3991877),(86.1146852,55.3990125),(86.1143231,55.3986606),(86.113542,55.3989198),(86.113959,55.3993251),(86.113851,55.3993609)]
KINDER=clean(Polygon([geo(*p)for p in K_COORD]));K_GROUND=KINDER.difference(Hclear)
# Irregular unmarked parking pockets, curved tapered ends. No copied vehicle models/paint.
def bay_along_x(t0,t1,x0,x1,r=1.6):return soft(box(min(x0,x1),t0,max(x0,x1),t1),r)
def bay_along_t(x0,x1,t0,t1,r=1.6):return soft(box(x0,t0,x1,t1),r)
parking=[]
# North 83 apron: between access road and long garden, 90° parking without bright lines.
parking.append(bay_along_t(-108.5,-21.5,-31.0,-22.9,2.3))
# 83 A side observed long row on inner east edge of driveway.
parking.append(bay_along_x(23.5,68.2,-109.4,-101.4,2.4))
# 83 interior, avoid the verified play rectangle and existing little structures.
parking.extend([bay_along_t(-106,-85.5,10.6,16.3,1.4),bay_along_x(30.0,47.0,-51.8,-44.5,1.4),bay_along_t(-77.5,-45.0,45.4,50.4,1.6),bay_along_t(-88,-78,46.5,54.0,2.0)])
# 81B rear side by kindergarten fence: unmarked bays, no pavement inside kindergarten.
parking.extend([bay_along_x(85.0,154.2,-74.0,-67.8,1.6),bay_along_x(91.0,154.2,-68.05,-61.1,2.0)])
# 81 A road widened along the western side for observed oblique/perpendicular parking.
parking.extend([bay_along_x(185.0,250.8,-117.9,-109.5,2.4),bay_along_x(245.5,263.0,-109.7,-103.7,1.8)])
# 81 inside U; preserve central green island and pedestrian network.
parking.extend([bay_along_t(-106,-57,196.9,203.0,1.6),bay_along_x(202.5,228.5,-60.6,-54.4,1.6),bay_along_t(-104.5,-56.0,227.0,233.5,1.6)])
# For all parking, preserve authentic building footprints, play areas and kindergarten fence.
parking=[clean(g.difference(PLAY83.buffer(.5)).difference(PLAY81.buffer(.55)).difference(KINDER.buffer(.37))) for g in parking]
# Nearby existing footprints constrain whole paved apron, and prevent old r4 approximate
# west parking from painting inside the actual 83/81 building corners.
# Frontage walkway reservations exactly against actual facade edges.
def edgepoly(ad,idx,w):
 p=stage(S[ad]['world_rings'][0]);a,b=p[idx],p[(idx+1)%len(p)];return line([a,b],w,'flat').difference(H[ad])
def outer_east(ad,depth):
 g=H[ad];minx,mint,maxx,maxt=g.bounds;p=[]
 for t in sample(mint+.015,maxt-.015,.45):
  q=g.intersection(LineString([(minx-1,t),(maxx+2,t)]))
  if not q.is_empty:p.append((q.bounds[2]+.02,t))
 return Polygon(p+[(x+(depth(t)if callable(depth)else depth),t)for x,t in p[::-1]]).buffer(0)
# Existing door access walkway network based on inward facades of U-shaped houses.
reserve=[]
for ad,ix in [('83',[1,2,3]),('81',[1,2,3])]:
 for i in ix:reserve.append(edgepoly(ad,i,2.0))
# 83 north exterior path, frontage paths, 83A/81A east residential facades.
reserve.extend([edgepoly('83',11,1.95),edgepoly('83',10,1.95),outer_east('83',lambda t:3.65+1.85*(1-ss(48,54,t))),outer_east('81',lambda t:3.75+5.3*ss(212,218,t)*(1-ss(256,258,t))),outer_east('83А',1.65),outer_east('81А',1.65),edgepoly('81Б',3,1.90)])
# Retail platform exact footprint and front pavers (tile promenade beyond toe).
front81b=clean(outer_east('81Б',4.90).difference(PORTALS))
reserve.append(front81b)
# Preserve every exposed part of the old retail pedestrian apron exactly unless
# a confirmed service-road socket/new building footprint occupies it. This fixes
# >330m² previously lying inside the real six house polygons, not broad removal.
legacy_ped=clean(oldped.difference(Hclear).difference(PORTALS).difference(PRESERVE).difference(join(*DRIVES.values()).buffer(.035)))
reserve.append(legacy_ped)
# 83 frontage gap to old west public footway is an actual paved area; keep existing walk.
# Safe elevated apron for 81's storefronts similarly avoids the giant legacy slice into building.
# Additional porch landing shapes established by separate models.
for xy,e in LANDINGS:
 if 'outward' in e:
  u=np.array(e['outward'],float);u=A@u if e.get('frame')=='world'else u;u/=np.linalg.norm(u);wid=float(e.get('width',1.7));reserve.append(line([xy,xy+u*1.35],wid/2))
reserved=clean(join(*reserve).difference(Hclear).difference(PORTALS).difference(PRESERVE))
# Rebuild only approximate legacy west apron while matching original artery edge. Shape
# is clipped to exact current buildings and the genuine new curb/frontage walks. The rest
# of the previously accepted 858m lane remains unchanged.
front_apron=clean(oldapron.difference(Hclear).difference(PORTALS).difference(reserved).difference(PRESERVE))
# Connect new driveways and actual parking courts, preserving smooth continuity.
ROAD0=rounded(join(*DRIVES.values(),new_arm,*parking,front_apron),1.5)
ROAD0=clean(ROAD0.intersection(SCOPE).difference(Hclear).difference(PORTALS).difference(KINDER.buffer(.19)).difference(PLAY83.buffer(.38)).difference(PLAY81.buffer(.38)).difference(reserved).difference(PRESERVE))
# Internal footpath network: no motor link through 83 southern grass triangle.
paths=[];crossings=[]
def path(pts,w=1.65,kind='asphalt'):
 p=curve_points(pts,1.5);g=line(p,w/2,'round');paths.append((g,kind));crossings.append(g)
# north exterior 83 garden paths (diagonal route between actual road and raised facade).
path([(-65,-23),(-57.8,-18.0),(-51.5,-11)],1.75)
path([(-82.5,-23),(-80.0,-16.5),(-76.5,-10.55)],1.55)
path([(-97.0,-25),(-96.5,-15.0),(-90.5,-9.6)],1.45)
# connect 83 inward residential paths across lawn and to loop approaches.
path([(-107,50.85),(-96.5,52.7),(-86,50.5),(-80.4,50.4)],1.35,'gravel')
path([(-106.2,65.8),(-96.5,60.9),(-87.0,53.0)],1.35,'gravel')
path([(-107.8,72),(-100.3,77.5),(-90.3,80.8),(-69.8,79.7)],1.65)
# Footways from confirmed 83 playground and loop, no false zebrа.
path([(-82.1,19.5),(-82.1,14.4)],1.45)
path([(-82.1,19.5),(-78.4,20.2),(-69.0,20.1)],1.65)
path([(-64.5,29.4),(-63.5,34.4),(-57.5,39.5),(-46.5,40.5)],1.6)
# 81 central satellite paths and observed diagonal connections.
path([(-81.0,197.0),(-80.5,204.5),(-79,210),(-68.8,213.0),(-54.5,213.0)],1.65)
path([(-69,213.2),(-69.6,224.4),(-70.1,237.0),(-70.5,244.5)],1.55)
path([(-86.0,211.5),(-79.0,210)],1.42)
# south access 81A east side and observed diagonals across adjacent lawn.
path([(-121.8,252.5),(-120.0,265.5),(-116.0,273.5)],1.55)
path([(-104.4,260.6),(-91.0,258.0),(-76.0,250.4)],1.50,'gravel')
path([(-100.18,167.45),(-105.1,171.7),(-109.71,178.43)],1.55)
path([(-107.8,72),(-108.5,77.5),(-110.,83.0)],1.8)
path([(-104.0,154.5),(-103.5,160.2),(-100.18,167.45)],1.7)
# Add entrance connectors to nearby courtyard roadway or existing walk if model worker gives toes.
# Use bounded nearest-point connector; no long invented path across an unrelated property.
from shapely.ops import nearest_points
for xy,e in LANDINGS:
 if e['address']=='81В':continue
 pt=Point(*xy);u=np.array(e['outward'],float);u=A@u if e.get('frame')=='world'else u;u/=np.linalg.norm(u)
 # Ensure actual doorway connects to a walk/drive beyond its toe; reserve no
 # route through another known building. This also opens curb only at real access.
 p0=xy+u*.20;p1=xy+u*1.50;g=join(ROAD0,PRESERVE)
 q=nearest_points(Point(*p1),g)[1];qr=np.array([q.x,q.y])
 rr=[p0,p1,qr] if np.linalg.norm(qr-p1)<10.3 and np.dot(qr-xy,u)>-.1 else [p0,p1]
 candidate=LineString(rr)
 if not candidate.intersects(Hclear):path(rr,max(1.5,min(2.5,float(e.get('width',1.7)))))
# Footpaths connected to frontage pads; no parking lines fabricated.
outerpath=join(*[g for g,k in paths if k=='asphalt']);dirtpath=join(*[g for g,k in paths if k=='gravel'])
# Kindergarten: actual private internal walk/circulation (not public road). East fence
# geometry from OSM, positions of opening/steps estimated from satellite.
# The private north and south gates align with confirmed access traces.
K_PATHS=[]
def kp(pts,w):
 K_PATHS.append(line(curve_points(pts,1.5),w/2,'round'))
kp([(-109.0,82.8),(-114.8,88.4),(-130.0,91.0),(-134.8,100.0),(-132.0,117.7),(-126.5,139.5),(-116.0,146.8),(-105.0,149.5),(-104.0,154.6)],2.3)
kp([(-105.0,149.5),(-105.1,139.1),(-104.8,129.0)],2.35)
kp([(-105.1,139.1),(-96.0,136.0),(-88.5,133.0),(-83.4,124.5),(-80.8,114.3)],1.75)
kp([(-113.6,86.2),(-104.3,89.1),(-97.4,97.9)],1.6)
# Align three actual kindergarten entrance toes to internal circulation only.
kb=join(*K_PATHS)
for xy,e in LANDINGS:
 if e['address']!='81В':continue
 u=A@np.array(e['outward'],float);u/=np.linalg.norm(u);q0=xy+u*.15;q1=xy+u*1.25;q2=nearest_points(Point(*q1),kb)[1];g=line([q0,q1,(q2.x,q2.y)],max(.75,float(e['width'])/2),'round')
 if not LineString([q0,q1,(q2.x,q2.y)]).intersects(Hclear):K_PATHS.append(g)
KROAD=clean(join(*K_PATHS).intersection(K_GROUND).difference(PORTALS))
# Confirmed miniature educational traffic playground on south asphalt, separate sand area.
KMINI=soft(box(-116.8,136.0,-102.3,146.6),1.4).intersection(K_GROUND)
KSAND=soft(box(-101.0,140.0,-85.0,151.7),1.15).intersection(K_GROUND).difference(KMINI).difference(KROAD)
KROAD=clean(join(KROAD,KMINI).difference(KSAND))
# Actual fence and entrances clearly not through a vehicular public path; no public pavement intersects K_GROUND.
ROAD=clean(ROAD0.difference(KROAD).difference(KSAND))
# Curbs only along the asphalt edges/raised walk, NOT across confirmed foot crossings or original highway endpoints.
clearpaths=join(*[g.buffer(.08)for g in crossings],KROAD.buffer(.04))
# At old/native roads, shared old aperture edges must not be capped.
Curb=clean(ROAD.buffer(.175,quad_segs=14).difference(ROAD).difference(Hclear).difference(PORTALS).difference(PRESERVE.buffer(.025)).difference(clearpaths).intersection(SCOPE).difference(KINDER))
# exact shared cross section with unmodified north service tail and southern main Cims.
Curb=clean(Curb.difference(box(-85,-37.6,-73,-35.7)).difference(CIMS.buffer(.08)))
# Gate walking opening approaches the fence boundary on both sides; no motor vehicular link.
outerpath=join(outerpath,line([(-110.,82.2),(-110.,83.3)],.85,'flat'),line([(-104.0,153.8),(-104.,155.1)],.85,'flat'))
# Final sidewalk plane union; pavers at actual southern retail entrance only.
WALK=clean(join(reserved,outerpath).difference(ROAD).difference(Curb).difference(Hclear).difference(PORTALS).difference(PRESERVE).difference(PLAY83).difference(PLAY81).difference(KINDER).intersection(SCOPE))
DIRT=clean(dirtpath.difference(ROAD).difference(WALK).difference(Curb).difference(Hclear).difference(PORTALS).difference(PRESERVE).difference(PLAY83).difference(PLAY81).difference(KINDER))
PAVERS=clean(WALK.intersection(join(front81b,legacy_ped).buffer(.001)));WALK_ASPH=clean(WALK.difference(PAVERS))
# Continuous modest lawn/soil islands at observed locations only, without huge raised areas
# in the whole courtyard. Native terrain remains behind paths and in unconfirmed sections.
N_GARDEN=soft(box(-90,-22.8,-21.6,-10.5),1.7)
G83=soft(box(-105.0,13.3,-47.4,51.9),1.85)
G83S=soft(Polygon([(-107.5,50.8),(-80.3,50.8),(-70.3,61.2),(-74,75),(-106.8,73.6)]),1.8)
G81=soft(box(-107.1,200.3,-58.1,231.7),1.4)
G81A=soft(Polygon([(-121.8,254.5),(-118.0,273.2),(-110.5,273.7),(-111.0,253)]),1.25)
G83A=soft(box(-129.9,26.2,-114.4,86.2),1.2)
KGRASS=clean(K_GROUND.difference(KROAD).difference(KSAND))
GRASS=clean(join(N_GARDEN,G83,G83S,G81,G81A,G83A,KGRASS).difference(ROAD).difference(Curb).difference(WALK).difference(DIRT).difference(PLAY83).difference(PLAY81).difference(KROAD).difference(KSAND).difference(Hclear).difference(PORTALS).difference(PRESERVE))
# Playground surfaces only where discernible. Keep original tiny mapped structures.
PLAY83=clean(PLAY83.difference(Hclear).difference(ROAD).difference(WALK).difference(Curb).difference(PORTALS));PLAY81=clean(PLAY81.difference(Hclear).difference(ROAD).difference(WALK).difference(Curb).difference(PORTALS))
# Low ground elevations, walk/curb ramp heights exact to old road/path boundaries.
LANDCUT=[]
for xy,e in LANDINGS:
 u=A@np.array(e['outward'],float);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);p=LineString([xy-v*(float(e['width'])/2+.065),xy+v*(float(e['width'])/2+.065)]);LANDCUT.append((p,float(e['height']),p.bounds))
PREP_PAV=PAVERS.buffer(.002)
ZONES=join(*[p.buffer(1.7,quad_segs=5)for p,_,_ in LANDCUT])
def wh_base(x,t):
 p=Point(x,t);base=.17
 if p.distance(PRESERVE)<.85:base=.17+.05*(1-min(1,p.distance(PRESERVE)/.85))
 if PREP_PAV.covers(p):base=.12
 if clearpaths.covers(p) and p.distance(ROAD)<.9:base=.075+(base-.075)*ss(0,.9,p.distance(ROAD))
 return base
def wh(x,t):
 p=Point(x,t);base=wh_base(x,t)
 nearest=10.;height=.075
 for q,h,(x0,t0,x1,t1) in LANDCUT:
  if x<x0-1.6 or x>x1+1.6 or t<t0-1.6 or t>t1+1.6:continue
  d=p.distance(q)
  if d<nearest:nearest=d;height=h
 if nearest<1.6:base=base+(height-base)*(1-ss(.15,1.6,nearest))
 return base
def ch(x,t):return .185
# Store polygon source for reproducible review and exact disjointness tests.
G={'road':ROAD,'walk':WALK_ASPH,'pavers':PAVERS,'curb':Curb,'dirt':DIRT,'grass':GRASS,'play83':PLAY83,'play81':PLAY81,'kind_walk':KROAD,'kind_sand':KSAND,'kind_fence':KINDER,'old_preserve':PRESERVE,'house_mask':Hmask,'platform':PORTALS,'front_apron':front_apron}
# Physical mesh primitives: exact CCW in Blender x,-t,z; explicit UV/height samples later.
B={}
def face(n,m,pts,solid=False,roadbind=False):
 v,f=B.setdefault((n,m,solid,roadbind),[[],[]]);f.append(tuple(range(len(v),len(v)+len(pts))));v.extend([list(q)for q in pts])
def geom(n,m,g,h,solid=False,roadbind=False,step=0):
 g=clean(g)
 if g.is_empty:return
 if step:
  x0,t0,x1,t1=g.bounds;ts=sample(t0,t1,step)
  for a,b in zip(ts,ts[1:]):geom(n,m,g.intersection(box(x0-.1,a,x1+.1,b)),h,solid,roadbind)
  return
 for p in polygons(g):
  for tr in constrained_delaunay_triangles(p).geoms:
   pts=[tuple(float(u)for u in np.float32((x,-t,h(x,t)if callable(h)else h)))for x,t in list(tr.exterior.coords)[:-1]]
   a,b,c=np.array(pts);cross=np.cross(b-a,c-a)[2]
   if abs(cross)<1e-9:continue
   if cross<0:pts.reverse()
   face(n,m,pts,solid,roadbind)
def vertical(n,m,g,h0,h1,solid=False):
 for p in polygons(g):
  p=orient(p,sign=1.)
  for ring in [p.exterior,*p.interiors]:
   pp=list(ring.coords)
   for (x,t),(a,b) in zip(pp,pp[1:]):
    mid=Point((x+a)/2,(t+b)/2)
    if mid.distance(PRESERVE)<.018 or mid.distance(Hmask)<.025 or mid.distance(PORTALS)<.025:continue
    lo=lambda x,t:h0(x,t)if callable(h0)else h0;hi=lambda x,t:h1(x,t)if callable(h1)else h1
    pts=[(x,-t,lo(x,t)),(a,-b,lo(a,b)),(a,-b,hi(a,b)),(x,-t,hi(x,t))]
    face(n,m,pts,solid);face(n,m,pts[::-1],False)
# Separate exterior frontage asphalt with legacy manual-road selection semantics.
FRONT=clean(ROAD.intersection(oldapron.buffer(.001)).difference(Hclear));INTERIOR=clean(ROAD.difference(FRONT))
geom('west_parking_apron_reconstruction','Road',FRONT,.075,True,True,2.7)
geom('interior_road','Road',INTERIOR,.075,True,True,2.0)
geom('rounded_curb','CurbRose',Curb,ch,True,False,1.5);vertical('curb_faces','CurbRose',Curb,.075,ch,True)
def graded_walk(n,m,g):
 local=clean(g.intersection(ZONES));rest=clean(g.difference(ZONES));geom(n,m,rest,wh,True,False,1.)
 # Constrained Delaunay on small local grid only, maintaining true edge interpolation.
 for q in polygons(local):
  x0,t0,x1,t1=q.bounds
  for xa,xb in zip(sample(x0,x1,.35),sample(x0,x1,.35)[1:]):
   slab=q.intersection(box(xa,t0-.001,xb,t1+.001))
   if slab.is_empty:continue
   for ta,tb in zip(sample(t0,t1,.35),sample(t0,t1,.35)[1:]):geom(n,m,slab.intersection(box(xa,ta,xb,tb)),wh,True)
graded_walk('asphalt_footways','Walk',WALK_ASPH);graded_walk('commercial_paver_walk','Pavers',PAVERS)
geom('observed_gravel_paths','Gravel',DIRT,.045,True,False,1.1)
geom('planted_verges','Grass',GRASS,.085,True,False,2.2)
geom('play_83_pale_sand','Sand',PLAY83,.095,True,False,1.5);geom('play_81_red_surface','Rubber',PLAY81,.097,True,False,1.5)
geom('kindergarten_walk_and_training','Walk',KROAD,.075,True,False,1.25);geom('kindergarten_sand','Sand',KSAND,.084,True,False,1.4)
# Deliberate low playground outline, preserving real shape and nearby existing structures.
for name,p in [('play83_border',PLAY83),('play81_border',PLAY81),('kind_sand_border',KSAND)]:
 b=clean(p.buffer(.10).difference(p).difference(ROAD).difference(WALK).difference(Hclear).difference(KROAD))
 geom(name,'Curb',b,.13,True,False,1.4);vertical(name+'_side','Curb',b,.075,.13,False)
# Object primitives; individual true 3D meshes, no copied imagery.
def bx(n,m,x,t,z,w,l,h,angle=0,solid=False):
 c,s=math.cos(angle),math.sin(angle);y=-t
 vv=[(x+u*c-v*s,y+u*s+v*c,z+zz)for zz in(-h/2,h/2) for u,v in [(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,m,[vv[i]for i in f],solid)
def rod(n,m,a,b,r1,r2=None,facets=10,solid=False):
 a,b=np.array(a,float),np.array(b,float);r2=r1 if r2 is None else r2;d=b-a;ll=np.linalg.norm(d)
 if ll<.0001:return
 d/=ll;u=np.cross(d,(0,0,1)if abs(d[2])<.9 else(0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u)
 pa=[a+r1*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)];pb=[b+r2*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)]
 face(n,m,pa[::-1],solid);face(n,m,pb,solid)
 for j in range(facets):k=(j+1)%facets;face(n,m,[pa[j],pa[k],pb[k],pb[j]],solid)
def pt(x,t,z):return (x,-t,z)
def stroke(n,m,p,r,solid=False):
 for a,b in zip(p,p[1:]):rod(n,m,a,b,r,facets=8,solid=solid)
# Confirmed low gray diamond sections along the north-exterior 83 garden, gaps
# at the diagonal pешеходные approaches. Do not invent a fence inside the U yards.
def diamond_fence(n,pts,clear):
 for a,b in zip(pts,pts[1:]):
  a,b=np.array(a),np.array(b);d=b-a;L=np.linalg.norm(d)
  if L<.45 or clear.intersects(LineString([a,b]).buffer(.035)):continue
  y=.12
  rod(n,'Steel',pt(*a,y),pt(*a,y+.74),.028,facets=8,solid=True);rod(n,'Steel',pt(*b,y),pt(*b,y+.74),.028,facets=8,solid=True)
  for h in (.18,.60):rod(n,'Steel',pt(*a,y+h),pt(*b,y+h),.021,facets=8,solid=True)
  mid=(a+b)/2
  stroke(n,'Steel',[pt(*a,y+.39),pt(*mid,y+.62),pt(*b,y+.39),pt(*mid,y+.18),pt(*a,y+.39)],.015)
diamond_fence('north_83_gray_diamond_fence',[(x,-21.2)for x in sample(-89.5,-23.0,1.8)],outerpath.buffer(.28))
# Three low green flower-bowl planters as seen on north panorama, no new flowers.
for x,t in [(-80,-17.2),(-58.5,-16.6),(-35.5,-17.0)]:
 if not GRASS.buffer(.02).covers(Point(x,t)):continue
 n='north_83_green_bowls';rod(n,'Curb',pt(x,t,.085),pt(x,t,.26),.23,.17,facets=24,solid=True);rod(n,'Green',pt(x,t,.26),pt(x,t,.47),.25,.45,facets=32,solid=True);rod(n,'Green',pt(x,t,.47),pt(x,t,.50),.45,.46,facets=32,solid=True);rod(n,'Dirt',pt(x,t,.50),pt(x,t,.515),.39,facets=28)
# Kindergarten exact OSM perimeter, slim vertical fence. Gate estimates use only
# visible access at north and south, not security details or invented hardware.
GATES=[np.array([-110.0,83.0]),np.array([-104.0,154.5])]
def kfence():
 n='kindergarten_perimeter';coords=list(KINDER.exterior.coords)
 for a,b in zip(coords,coords[1:]):
  a,b=np.array(a),np.array(b);L=np.linalg.norm(b-a);N=max(2,int(math.ceil(L/2.35))+1);pp=np.linspace(a,b,N)
  for a,b in zip(pp,pp[1:]):
   mid=(a+b)/2
   if min(np.linalg.norm(mid-q)for q in GATES)<1.9 or LineString([a,b]).buffer(.035).intersects(Hclear):continue
   rod(n,'FenceGreen',pt(*a,.06),pt(*a,1.61),.043,facets=8,solid=True)
   for h in (.24,1.49):rod(n,'FenceGreen',pt(*a,h),pt(*b,h),.025,facets=8,solid=True)
   for q in np.linspace(a,b,max(2,int(np.linalg.norm(b-a)/.145)+1))[1:-1]:rod(n,'FenceGreen',pt(*q,.26),pt(*q,1.48),.013,facets=6)
kfence()
# Educational miniature road marking photographed on kindergarten asphalt. Small
# paths only; generic training bands, not an actual posted traffic designation.
mini=KMINI;P=[]
for x0,t0,a in [(-113.5,138.5,0),(-106.9,143.0,math.pi/2)]:
 for k in range(5):
  if a==0:P.append(box(x0-1.05,t0+k*.31,x0+1.05,t0+k*.31+.16))
  else:P.append(box(x0+k*.31,t0-1.03,x0+k*.31+.16,t0+1.03))
stripe=line([(-114.9,141.6),(-109.1,141.6),(-109.1,145.9)],.033)
geom('kindergarten_training_marks','Paint',join(*P,stripe).intersection(KMINI),.0785,False,False,.8)
# Four small shelter roof silhouettes seen in kindergarten satellite. Their exact
# construction not visible: use restrained neutral metal posts + light gray roofs,
# preserving the observed footprint/spacing, not invented play equipment.
for x,t in [(-99.7,142.2),(-95.5,142.4),(-91.5,142.5),(-87.7,142.9)]:
 if not KSAND.buffer(.6).covers(Point(x,t)):continue
 n='kindergarten_shade_shelters';
 for dx in (-.87,.87):
  for dt in (-.91,.91):rod(n,'Steel',pt(x+dx,t+dt,.085),pt(x+dx,t+dt,2.1),.044,facets=10,solid=True)
 bx(n,'Roof',x,t,2.16,2.16,2.14,.11,solid=True)
# Actual road sign Жилая зона (5.21) near south entrance and observed info sign.
# Draw pictograms as physical thin meshes rather than invented sign text.
def sign_residential(x,t):
 n='south_residential_zone_sign';rod(n,'Steel',pt(x,t,.075),pt(x,t,3.05),.036,facets=10,solid=True)
 # Board facing north / approach along driveway; white house, car and pedestrians.
 bx(n,'SignBlue',x,t,2.56,.63,.055,.72)
 y=-t-.033
 def P(u,v):return (x+u,y,2.56+v)
 face(n,'White',[P(-.25,.13),P(-.06,.27),P(.105,.13)]);face(n,'White',[P(-.25,.13),P(.105,.13),P(.105,-.015),P(-.25,-.015)])
 for p,q in [((.18,.09),(.18,-.07)),((.18,-.07),(.13,-.19)),((.18,-.07),(.24,-.19)),((.18,.015),(.28,-.015)),((.18,.015),(.095,-.01))]:rod(n,'White',P(*p),P(*q),.012,facets=6)
 disc=[P(.18+.037*math.cos(a),.16+.037*math.sin(a))for a in np.linspace(0,2*math.pi,16,endpoint=False)];face(n,'White',disc)
 bx(n,'White',x-.10,t+.039,2.40,.28,.014,.11)
 for dx in (-.20,-.009):rod(n,'White',(x+dx,y-.005,2.325),(x+dx,y-.018,2.325),.031,facets=12)
sign_residential(-104.7,267.0)
rod('south_yard_info','Green',pt(-103.9,250.8,.085),pt(-103.9,250.8,2.3),.035,facets=10,solid=True);bx('south_yard_info','Green',-103.9,250.8,2.06,.51,.07,.37);bx('south_yard_info','White',-103.9,250.76,2.06,.44,.015,.29)
# Visible public metal radial sculpture in the commercial parking court, not a
# speculative building accessory. Estimated center from 2025 panorama triangulation.
# Small cast plinth leaves surrounding manoeuvring area open.
starx,start=-28.4351,88.49466
n='81b_radial_metal_sculpture';rod(n,'Curb',pt(starx,start,.075),pt(starx,start,.21),.55,.51,facets=28,solid=True)
rod(n,'Steel',pt(starx,start,.21),pt(starx,start,6.82),.074,.042,facets=16,solid=True)
rod(n,'Steel',pt(starx,start,6.77),pt(starx,start,7.05),.13,.056,facets=14)
c=np.array(pt(starx,start,6.85));gold=math.pi*(3-math.sqrt(5))
for k in range(32):
 hz=.86-1.58*k/31;rad=math.sqrt(max(0.,1-hz*hz));theta=k*gold;u=np.array([rad*math.cos(theta),rad*math.sin(theta),hz]);a=c+u*2.35;rod(n,'Steel',c+u*.11,a,.020,.011,facets=8);rod(n,'Steel',a-u*.065,a+u*.065,.028,.018,facets=10)
# Two small observed coloured shapes at the light playground. Neutral generic
# low balancing platforms and a sheltered small seat, not specific apparatus;
# precise equipment could not be discerned in the available satellite imagery.
for x,t in [(-71.5,23.1),(-62.0,22.0)]:
 if not PLAY83.buffer(-.5).covers(Point(x,t)):continue
 n='83_playground_low_round_platform';rod(n,'Steel',pt(x,t,.095),pt(x,t,.38),.10,.08,facets=12,solid=True);rod(n,'MutedRed',pt(x,t,.38),pt(x,t,.53),.52,.46,facets=28,solid=True)
# Existing-lamp/furniture and foliage placements supplied separately; do not model vegetation.
# Only confirmed physical pieces listed in prop_specs.json, derived from reference.
props=json.loads((W/'prop_specs.json').read_text())if (W/'prop_specs.json').exists()else []
# Geo QA tests: no new asphalt on existing building, no public roadway inside the kindergarten,
# and no duplicate prior roadway surface. Exact footprint and previous mesh dependency.
assert ROAD.intersection(Hmask).area < .005,ROAD.intersection(Hmask).area
assert ROAD.intersection(PRESERVE).area<.01
assert ROAD.intersection(KINDER).area<.005
for a,b in [('road','walk'),('road','pavers'),('road','curb'),('walk','grass'),('road','grass')]:assert G[a].intersection(G[b]).area<.015,(a,b,G[a].intersection(G[b]).area)
E={'groups':[dict(name=k[0],material=k[1],solid=k[2],road=k[3],vertices=v[0],faces=v[1])for k,v in B.items()], 'meta':{'origin':list(O),'right':list(R),'forward':list(F),'sourceRoads':ids,'fullRoads':ids[:-1],'northTail':'194199479296','northTailCutT':-36.,'targets':{a:v['id']for a,v in S.items()},'replaceLegacy':sorted(WEST_REPLACE),'suppressPodium':sorted(PODIUM),'props':props,'bounds':[-145,-37.4,-10.65,277.8],'area':{k:round(p.area,3)for k,p in G.items()}},'polys':{k:p.wkt for k,p in G.items()}}
from north_entry_grade import apply_grade
E=apply_grade(E)
from frontage_refinement import replace_frontage
E=replace_frontage(E)
from photo_frontage import apply_photo
E=apply_photo(E)
from photo_hairline_weld import fix_hairline
E=fix_hairline(E)
from photo_north_curb_face import fix_north_curb_face
E=fix_north_curb_face(E)
print('areas',E['meta']['area']);print('parts',len(B),'faces',sum(len(q[1])for q in B.values()))
(W/'yard_geometry.json').write_text(json.dumps(E,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(E['meta'],indent=2,ensure_ascii=False))
