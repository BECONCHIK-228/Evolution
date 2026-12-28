"""Raduga front. Editable authored site, metres in Blender X,Y and height.
Geometry tied to exact Unity mall placement, original road vertices and measured model thresholds.
No panorama pixels or new vegetation/vehicles/buildings. All visual dimensions approximate.
"""
from pathlib import Path
import json, math, sys
import numpy as np
from shapely import constrained_delaunay_triangles, set_precision
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.validation import make_valid
from shapely.geometry.polygon import orient
W=Path(__file__).resolve().parent
R=json.loads((W/'runtime/unity-before/mall-unity-runtime.json').read_text())
M=json.loads((W/'runtime/unity-before/mall-world-triangles.json').read_text())['meshes']
YAW=117.96887;C,S=math.cos(math.radians(YAW)),math.sin(math.radians(YAW)); O=np.array([765.5341,1468.4088]); ROT=np.array([[C,-S],[S,C]])
def tolocal(p): return ROT@(np.array(p)-O)
def sample(a,b,d=.35):return np.linspace(a,b,max(2,int(math.ceil(abs(b-a)/d))+1))
def ss(a,b,v):u=np.clip((v-a)/(b-a),0,1);return float(u*u*(3-2*u))
def clean(g):
 if g.is_empty:return g
 try:g=set_precision(make_valid(g),.0001)
 except:g=make_valid(g.buffer(0))
 p=[v for v in (g.geoms if hasattr(g,'geoms')else [g])if v.geom_type=='Polygon' and v.area>1e-6]
 return unary_union(p).buffer(0)
def join(*gg):return clean(unary_union([g for g in gg if not g.is_empty]))
def rounded(g,r):return clean(g.buffer(r,quad_segs=20).buffer(-r,quad_segs=20))
def soft(g,r):return clean(g.buffer(-r,quad_segs=20).buffer(r,quad_segs=20))
def line(points,w):return LineString(points).buffer(w,cap_style='flat',join_style='round',quad_segs=20)
def polys(g):return [p for p in (g.geoms if hasattr(g,'geoms')else [g]) if p.geom_type=='Polygon']
def old_poly(mesh):
 vv=np.array([[p['x'],p['y'],p['z']]for p in mesh['triangles']]);loc=(vv[:,[0,2]]-O)@ROT.T
 p=[]
 for i in range(0,len(vv),3):
  a,b,c=vv[i:i+3];n=np.cross(b-a,c-a)
  if n[1]<1e-8:continue
  q=Polygon(loc[i:i+3]);
  if q.area>.000001:p.append(q)
 return clean(unary_union(p))
# Exact existing outlet/shoulder geometry from generated mesh and profile.
N=next(r for r in R['roads'] if r['id']=='258312743936'); pp=np.array([[v['x'],v['z']]for v in N['points']]); F=np.array([.452590,.891719]); OR=np.array([675.1151,370.116]); st=(pp-OR)@F;pp=pp[st.argsort()];st=np.sort(st)
def at(t,u):
 def sm(v):return np.array([np.interp(v,st,pp[:,i])for i in [0,1]])
 d=sm(t+.2)-sm(t-.2);d/=np.linalg.norm(d);return tolocal(sm(t)+np.array([d[1],-d[0]])*u+[0,1024])
def band(t0,t1,a,b):return clean(Polygon([at(t,a)for t in sample(t0,t1)]+[at(t,b)for t in sample(t1,t0)]))
# Sample actual detailed road edges. For the approved 165–193 cut, reconstruct
# original shoulder width exactly at two ends, with rounded access surfacing inside.
SB=band(165,193,4.5,10.08); BASE=band(165,193,4.5,4.68); SOFT=band(165,193,4.68,6.88); OLDW=band(165,193,6.88,10.08)
oldwalk=[];oldshoulder=[];oldroads=[];oldSouthDrive=None;preview=[]
for m in M:
 path=m['path']; name=m['mesh'];
 if 'Шахтёров · Радуга — 230 м' in path and '01 · В сторону школы/' in path:
  if name in ['Бордюр','Газон','Тротуар','Расширения въездов','Пониженные подходы к переходу']:
   mgeom=old_poly(m).difference(SB); oldshoulder.append(mgeom)
   if name in ['Тротуар','Пониженные подходы к переходу']:oldwalk.append(mgeom)
  if name in ['Асфальт · две полосы','Водоотводная кромка']:oldroads.append(old_poly(m))
 if 'Радуга — южная детализация' in path and name in ['road_east_Road','east_curb_CurbRose','east_verge_Grass','east_walk_Walk','driveway_east_Road','rounded_driveway_curbs_CurbRose']:
  g=old_poly(m);oldshoulder.append(g)
  if name=='east_walk_Walk':oldwalk.append(g)
  if name=='driveway_east_Road':oldSouthDrive=g
oldroad=join(*oldroads);oldmask=join(*oldshoulder,oldroad); oldwalk=join(*oldwalk)
# Preserve exact older sidewalks, no layer concealed beneath a new plane.
# Interpolate existing outer edge from known At profile, then use measured mesh edge for south.
Q_OUT=np.array([at(t,10.08) for t in sample(0,230,.65)]);Q_OUT=Q_OUT[Q_OUT[:,0].argsort()]
def outside(x):
 if x<=107.8:return float(np.interp(x,Q_OUT[:,0],Q_OUT[:,1]))
 hit=oldwalk.intersection(LineString([(x,-45),(x,-30)]))
 if not hit.is_empty:return float(hit.bounds[3])
 # South driveway opening itself has no continuous sidewalk; use neighboring edge only.
 return -36.46-(x-108)*.005
# Longitudinal parking rows. North triangular island curls to rounded tip.
def island(x):return .85*ss(-59,-51,x)*(1-ss(-44,-33,x))
def outer(x):return outside(x)+.18+island(x)
def outer_div(x):return outer(x)+4.65
FRONTLEFT,FRONTRIGHT=-62.0,126.0
xx=sample(FRONTLEFT,FRONTRIGHT,.45)
front=Polygon([(x,outer(x))for x in xx]+[(126,-20.65),(-62,-20.65)]).buffer(0)
# Shared exact north and south cross sections at local z=28.
seam=28.; NINNER=-61.; SINNER=129.2; SOUTER=135.2
north_base=box(-67,-25.5,-61,seam)
# smooth curved approach from original aven. edge to north-front T intersection.
def bez(P,n=45):
 a,b,c,d=map(np.array,P);return np.array([(1-u)**3*a+3*u*(1-u)**2*b+3*u*u*(1-u)*c+u**3*d for u in np.linspace(0,1,n)])
start=at(179,4.5); curve=bez([start,(-71.35,-35.0),(-70.9,-31.0),(-66.2,-28.3)])
# round the T from shared OSM branch/front aisle; narrower service unchanged beyond connector.
curve=np.vstack((curve,bez([(-66.2,-28.3),(-64.5,-27.25),(-64,-25.0),(-64,-22.0)])[1:]))
appr=line(curve,3.0).union(line([(start[0],start[1]-1.0),tuple(start)],3.0))
# Turn returns flare from original arterial edge with curved, tangent ends.
left0=at(186.1,4.5);right0=at(171.9,4.5)
lreturn=bez([left0,left0+[3.7,0],(-74.7,-38.1),(-74.5,-35.1)])
rreturn=bez([right0,right0+[-3.7,0],(-68.1,-38.0),(-68.2,-35.0)])
flare=Polygon(np.vstack([lreturn,rreturn[::-1]])).buffer(0)
appr=join(appr,flare)
# short westward legacy lane, exact 3.5m socket x≈−73.77,z−22.0.
westRd=next(r for r in R['roads']if r['id']=='194385453056');wp=np.array([[p['x'],p['z']]for p in westRd['mallLocal']]);wi=wp[wp[:,1].argsort()];WX=float(np.interp(-22,wi[:,1],wi[:,0])); WX1=float(np.interp(-21,wi[:,1],wi[:,0]));
# native width at -22; approximate exact perpendicular strip from actual OSM.
spur=line([(-68.48,-28.63),(WX,-22)],1.75)
# Smooth outer access mouth flare and all concave T corners inside the site.
north_union=rounded(join(north_base,appr,spur,front),3.0)
# Keep rounded mouth connected to road edge yet no overlapping main asphalt.
# Use full 28 m south side connection, flaring smoothly from exact existing driveway.
# The service road continues to back parking across the jointly agreed plane.
sy=sample(-27,seam,.35)
def sw(z):return 1.75+1.25*ss(-24,-14,z)
south_side=Polygon([(132.2-sw(z),z)for z in sy]+[(132.2+sw(z),z)for z in sy[::-1]]).buffer(0)
# Southern wall side parking, two unmarked visible rows. Inner row extends to
# z33.7 in the independently reconstructed rear stage, external row ends near z16.
# Low-width through axis preserved x129.2..135.2 at shared plane.
inner_side=Polygon([(118.0,-20.3),(114.0,-17.1),(114.0,-9),(114.4,28),(132.2,28),(132.2,-22.0)]).buffer(0)
side_outer=soft(Polygon([(134.0,-21.0),(137.2,-15.0),(138.1,-10.0),(137.4,11.0),(135.5,17.0),(134.0,18.0)]).buffer(0),.95)
south_side=rounded(join(south_side,inner_side,side_outer),1.7)
# Front aisle turns gently into southern driveway with continuous surface.
# The old r4.2 side drive is preserved and union-ed only as a boolean neighbor.
endjoin=Polygon([(116,outer(116)),(125,outer(125)),(131.6,-32.5),(134.0,-29),(134.0,-22.5),(129.2,-18.7),(120.0,-20.65),(115,-20.65)])
road=rounded(join(north_union,south_side,endjoin),2.3)
# Extend southern seam to the actual connector plane, trim exactly, no curb cap.
road=join(road,box(-67,27,-61,28),box(114.4,27,135.2,28))
# carve old road/sidewalk only, preserve their exact triangles at common edge.
road=clean(road.intersection(box(-88,-43,139,seam)).difference(oldmask))
# Recreated rounded access apron inside old verge cut. Road/curb/walk edges derive same polygon.
# Cut a rounded extension of road into existing shoulder, join with new side lane.
# Build parking curb on outer edge, beside both rows and north/south side roads.
limits=box(-88,-43,139,seam)
curb_full=clean(road.buffer(.18,quad_segs=16).difference(road).difference(oldmask).intersection(limits))
# exclude edge against old roadway / south driveway and at shared seam; legacy roadway not capped.
seamRemove=box(-69,27.75,-60.8,28.25).union(box(113.8,27.75,135.4,28.25))
curb_full=clean(curb_full.difference(oldroad.buffer(.055)).difference(oldSouthDrive.buffer(.055)))
# No curb blocking verified parking crossings. North full zebra, south separate rows.
# South model threshold at x75.29; outer crossing a small measured longitudinal offset.
X_N=-28.52;X_S=75.27;X_SO=72.1
cross_clear=join(box(X_N-2.0,-40,X_N+2.0,-17.9),box(X_S-2,-26,X_S+2,-17.9),box(X_SO-2.0,-40,X_SO+2.0,-30.0))
curb_full=clean(curb_full.difference(cross_clear))
# Restore original curb/walk profiles inside replaced shoulder, minus rounded driveway.
# Original verge and sidewalk remain same heights at 165/193 seam.
Cur=join(curb_full,clean(BASE.difference(road.buffer(.18)).difference(oldroad).difference(oldmask)))
# Only lower curb profile along parking facade; raised curb elsewhere.
# No extra 'small walls' between curb and the surface. Continuous pavers all along front, precise thresholds.
frontwalk=Polygon([(-56.05,-20.47),(107.35,-20.47),(107.35,-17.99),(-56.05,-17.99)])
# North entry stone threshold x[-32.76,-24.28] already in model; ground paving stops at wall
# and runs underneath threshold but never coplanar with exposed top.
# Side pavement returns match east agent socket. North parallel strip for actual accessible access.
northwalk=join(box(-58.5,-17.99,-56.15,28),box(-58.5,-20.47,-55.95,-17.98))
north_band=join(soft(box(-60.82,-9.8,-58.5,27.98),1.0),box(-60.82,26.8,-58.5,28))
# Access for the small service door at the north corner and an observed break in verge.
northwalk=join(northwalk,soft(box(-60.82,-16.2,-56.15,-10.6),.5),box(-60.82,-10.7,-58.5,-9.4))
# Southern corner pavement/approach to the existing low building edge, no buildings added.
# Continuous side service walkway: flush with three known DNS doors, then bends
# smoothly out to the exact coordinated rear socket rather than ending abruptly.
zs=sample(-20.47,28,.32)
def sl(z):return 107.06+4.74*ss(18,28,z)
def sr(z):return 110.25+3.97*ss(18,28,z)
southwalk=Polygon([(sl(z),z)for z in zs]+[(sr(z),z)for z in zs[::-1]])
southwalk=join(southwalk,box(110.2,-13,114.0,-10.3))
# North pedestrian route comes from existing paved north sidewalk; join a curving path to front sidewalk and north side walk.
# West OSM footways meet native-width sockets x=-82 and x=-69.3; ramp down to .04.
WN=-82.;WT=-33.0; WP=-69.4; WPT=-2.25
westpath1=line([(WN,WT),(-78.5,-33.0),(-73.0,-33.0)],.90)
westpath2=line([(WP,WPT),(-66.7,-2.23)],.90)
Cur=clean(Cur.difference(westpath1.buffer(.015)).difference(westpath2.buffer(.015)))
# User's additional 2025 images: northern frontage has continuous pink curb,
# change at the green column by GJ x≈31.6 to individual muted-red low wheel stops.
# Retain a flush continuous paved lip beneath/around those discrete segments.
SOUTH_RED_START=31.6
seg_lip=clean(Cur.intersection(box(SOUTH_RED_START,-20.72,107.4,-20.42)))
Cur=clean(Cur.difference(seg_lip))
rawPathClear=line([(-90,-33.0),(-81.99,-33.0)],.92)
# Outer public path extension in replaced driveway window plus small clipped corner connections
# A curved path follows road return and rejoins old sidewalk, existing public path not duplicated.
oldwalk_restore=clean(OLDW.difference(road.buffer(.18)))
# low paved connections at parking crossings to exact public sidewalk border.
Nlink=Polygon([(X_N-1.95,outside(X_N-1.95)),(X_N+1.95,outside(X_N+1.95)),(X_N+1.95,outer(X_N+1.95)+.025),(X_N-1.95,outer(X_N-1.95)+.025)])
Slink=Polygon([(X_SO-1.95,outside(X_SO-1.95)),(X_SO+1.95,outside(X_SO+1.95)),(X_SO+1.95,outer(X_SO+1.95)+.025),(X_SO-1.95,outer(X_SO-1.95)+.025)])
# paving at mall entrance thresholds and bus stop is real stone/grey asphalt.
# Public stop in frontage lacks existing shelter. Connect small boarding apron from old walk, but do not modify old main road.
# actual old road stop at local x roughly 14? panoref computed below; add exact shoulders if needed.
innerlinks=join(box(X_N-1.95,-20.6501,X_N+1.95,-20.44),box(X_S-1.95,-20.6501,X_S+1.95,-20.44))
# Exact existing FBX plinth footprints, measured through real Unity runtime.
# Retain their physical material and collider; generated paving butts against
# their edge, never duplicates the same .120 or .115 horizontal surface.
PLINTHS=join(box(-32.761,-19.28,-24.285,-18.10),box(-32.714,-18.10,-24.331,-16.72),box(71.093,-20.20,79.504,-17.98),box(-47.684,-18.48,-42.694,-15.75),box(96.94,-18.33,99.16,-17.97))
walk=clean(join(frontwalk,northwalk,southwalk,oldwalk_restore,westpath1,westpath2,Nlink,Slink,innerlinks,seg_lip).difference(road).difference(Cur).difference(oldmask).difference(PLINTHS))
# Accessible pedestrian ramp starts level with the old .20 sidewalk then smoothly
# falls across first 1.25m of parking crossing to .075 asphalt. This avoids a
# steep .125m drop in only .18m of connecting curb.
def outerramp(xc):
 return Polygon([(x,outer(x)-.0001)for x in sample(xc-2.42,xc+2.42,.22)]+[(x,outer(x)+1.30)for x in sample(xc+2.42,xc-2.42,.22)]).intersection(road)
RAMPS=join(outerramp(X_N),outerramp(X_SO))
def rh(x,z):return .075+.125*(1-ss(outer(x),outer(x)+1.30,z))*(1-ss(1.95,2.42,min(abs(x-X_N),abs(x-X_SO))))
road_deck=clean(road.difference(RAMPS))
# Actual narrow green island north of front row. Grass ONLY ground, no new plants.
isle=Polygon([(x,outside(x)+.015)for x in sample(-60,-32)]+[(x,outer(x)-.025)for x in sample(-32,-60)]).buffer(0)
# join grass near old road cut to curb/footway with matching top level.
# Fill the visible landscaped noses between genuine approach roads and walkways.
inner_nose=Polygon([(-62,-20.7),(-58.5,-20.7),(-58.5,-17.0),(-60.82,-17.0)]).buffer(0)
outer_nose=Polygon([(-84.95,-35.44),(-75.0,-35.44),(-75.0,-32.1),(-82.0,-32.1)])
side_grass=Polygon([(110.25,-9),(114,-9),(114.4,24.8),(110.25,24.8)])
grass=clean(join(isle,SOFT,north_band,inner_nose,outer_nose,side_grass,SB.difference(road).difference(Cur).difference(walk)).difference(road).difference(Cur).difference(walk).difference(oldmask).difference(rawPathClear))
# Limit filled tiny leakage from general buffer; not pave across building.
# Existing front wall panel and door threshold elevations, lower access around crossings.
def curbheight(x,z):
 if z>=-21.1 and -56.2<=x<=107.5:return .116
 if SB.buffer(.002).covers(Point(x,z)):return .23
 if z<-34.7:return .195
 return .20
def walkheight(x,z):
 # Native Unity diagnostic confirmed the W footpath has a .040m socket. The
 # ramp must cover the full width (both sides of z=-33), not just half of it.
 if abs(z-WT)<1.05 and WN-.02<=x<=-77.0:return .04+.16*ss(WN,-77.0,x)
 if z<-33.0 and -85<=x<-56.8:
  # Exact old avenue sidewalk height at the two station ends.
  return .20
 if abs(z-WPT)<1.02 and x< -66.5:return .04+.035*ss(-69.4,-66.7,x)
 if z<-34.0:
  # pedestrian crossing openings descend from public sidewalk .2 to parking .075
  d=min(abs(x-X_N),abs(x-X_SO));u=max(0,min(1,(z-outside(x))/max(.05,outer(x)-outside(x))))
  return .20 if d<2.1 else .185
 if 107.06<=x<=110.26 and min(abs(z+7.68),abs(z-1.76),abs(z-10.06))<1.6:
  return .11+.075*ss(107.25,109.4,x)
 if -48.1<x<-42.3 and -19.3<=z<=-18.47:
  # Existing BK flush entry floor is .065m, gently approach it from the pavement.
  d=min(x+48.1,-42.3-x);return .109-.044*ss(-19.3,-18.48,z)*ss(0,.40,d)
 if 96.60<x<99.50 and -19.2<=z<=-18.32:
  # Latest ROSTIC'S façade door flush sill .0955 at z=-18.33.
  d=min(x-96.60,99.50-x);return .109-.0135*ss(-19.2,-18.33,z)*ss(0,.32,d)
 if z>=-21.0 and -56.1<=x<=107.4:
  # Join the facade agent's measured existing thresholds, preserving sill/nosing.
  for xc,facez,landing,limit in ((X_N,-19.35,.120,4.2),(X_S,-20.30,.115,4.1)):
   d=abs(x-xc)
   if d<limit:
    # Interior zebra has no lip. At south z=-20.05 nose this is already .115.
    if d<2.02:return .075+(landing-.075)*float(np.clip((z+20.65)/(facez+20.65),0,1))
    return .109+(landing-.109)*ss(-20.47,facez,z)*(1-ss(limit-.25,limit,d))
  if SOUTH_RED_START<=x<=107.4 and z<=-20.47:
   return .075+.034*float(np.clip((z+20.65)/.18,0,1))
  return .109
 return .185
# Grass seam and slopes from matching previous verge .19 and new inner grass .18
GH=lambda x,z:.19 if SB.buffer(.001).covers(Point(x,z)) else .177
# Mesh helpers. Strict coordinate order Blender X,Y,Z (not stage t inversion).
B={}
def face(n,m,pts,solid=False,roadbind=False):
 v,f=B.setdefault((n,m,solid,roadbind),[[],[]]);f.append(tuple(range(len(v),len(v)+len(pts))));v.extend([list(q)for q in pts])
def geom(n,m,g,h,solid=False,roadbind=False,step=0):
 g=clean(g)
 if g.is_empty:return
 if step:
  a,b,c,d=g.bounds
  for x0,x1 in zip(sample(a,c,step)[:-1],sample(a,c,step)[1:]):geom(n,m,g.intersection(box(x0,b-.1,x1,d+.1)),h,solid,roadbind)
  return
 for p in polys(g):
  for tr in constrained_delaunay_triangles(p).geoms:
   pts=[tuple(float(u) for u in np.float32((x,z,h(x,z)if callable(h)else h))) for x,z in list(tr.exterior.coords)[:-1]]
   a,b,c=np.array(pts);cross=np.cross(b-a,c-a)[2]
   if abs(cross)<1e-9:continue
   if cross<0:pts.reverse()
   face(n,m,pts,solid,roadbind)
def geom_grid(n,m,g,h,solid=False,roadbind=False,dx=.65,dz=.24,extraZ=()):
 # A height field cannot be faithfully reproduced from only an outline.
 # Bound every interpolation triangle by small longitudinal AND transverse cells,
 # and explicitly insert the measured landing / threshold breakpoints.
 if g.is_empty:return
 for p in polys(clean(g)):
  x0,z0,x1,z1=p.bounds
  zs=sorted(set(list(sample(z0,z1,dz))+[z for z in extraZ if z0<z<z1]))
  for lo,hi in zip(zs,zs[1:]):geom(n,m,p.intersection(box(x0-.01,lo,x1+.01,hi)),h,solid,roadbind,dx)
def vertical(n,m,g,h0,h1,solid=False,omit_zone=None):
 for p in polys(g):
  p=orient(p,sign=1.)
  for ring in [p.exterior,*p.interiors]:
   pts=list(ring.coords)
   for (x,z),(a,b) in zip(pts,pts[1:]):
    if abs(z-28)<.001 and abs(b-28)<.001:continue
    if omit_zone is not None and omit_zone.covers(Point((x+a)/2,(z+b)/2)):continue
    lo=lambda x,z:h0(x,z)if callable(h0)else h0; hi=lambda x,z:h1(x,z)if callable(h1)else h1
    p4=[(x,z,lo(x,z)),(a,b,lo(a,b)),(a,b,hi(a,b)),(x,z,hi(x,z))]
    face(n,m,p4,solid);face(n,m,p4[::-1],False)
# Resolve material groups by actual use. Near facade stone is visually warm red/brown.
geom('lot_and_access','Road',road_deck,.075,True,True,2.4)
geom_grid('outer_crossing_access_ramps','Walk',RAMPS,rh,True,False,.33,.13)
# The unchanged avenue uses neutral concrete, while mall driveways use the
# photographed rose curb. Retain the old material on the exact longitudinal curb.
legacy_curb=clean(Cur.intersection(BASE));mall_curb=clean(Cur.difference(legacy_curb))
geom('rounded_curb','CurbRose',mall_curb,curbheight,True,False,1.7)
vertical('curb_returns','CurbRose',mall_curb,.075,curbheight,True)
geom('old_avenue_curb','Curb',legacy_curb,curbheight,True,False,.85)
vertical('old_avenue_curb_faces','Curb',legacy_curb,.075,curbheight,True)
PAV=walk.intersection(join(box(-56.1,-21.0,107.4,-17.95),box(-58.52,-20.5,-56.12,28.0),box(107.06,-20.5,110.25,28.0)))
SWALK=clean(walk.difference(PAV))
# For correct sloped triangular geometry, cut walk into small ~1m cells and separate entry boundaries.
front_pavers=PAV.intersection(box(-56.1,-21.0,107.4,-17.95));side_pavers=clean(PAV.difference(front_pavers))
geom_grid('facade_pavers','Pavers',front_pavers,walkheight,True,False,.40,.20,[-20.65,-20.47,-20.30,-20.20,-20.05,-19.35,-19.28,-19.10,-18.90,-18.48,-18.33,-18.10,-17.99])
geom_grid('facade_pavers','Pavers',side_pavers,walkheight,True,False,.32,.28,[-7.68,1.76,10.06,28])
legacy_walk=clean(SWALK.intersection(OLDW));new_walk=clean(SWALK.difference(legacy_walk))
geom('old_avenue_walk','LegacyWalk',legacy_walk,walkheight,True,False,.80)
geom('public_paths','Walk',new_walk,walkheight,True,False,.80)
vertical('paver_fascia','CurbRose',PAV,.075,walkheight,False,PLINTHS.buffer(.0015))
geom('north_verge','Grass',grass,GH,True,False,1.4)
# Paint groups with realistic short T/L separation. No white line around entire parking edge,
# and no artificial parking islands or optional new vehicles.
def paint(n,g,m='Paint',height=.079):
 q=clean(g.intersection(road));geom(n,m,clean(q.difference(RAMPS)),height,False,False,1.7)
 if n.startswith('parking_zebra') or n.startswith('zebra_north'):
  geom_grid(n,m,clean(q.intersection(RAMPS)),lambda x,z:rh(x,z)+.004,False,False,.33,.13)
def spaces(a,b,z0,z1,exclude,inner):
 # Uniform 2.55m stalls with short T / L line ends, variant full separators confirmed near middle.
 count=int((b-a)/2.55);start=a+((b-a)-count*2.55)/2
 P=[]
 for i in range(count+1):
  x=start+i*2.55
  if any(lo-.16<x<hi+.16 for lo,hi in exclude):continue
  zz0=z0(x) if callable(z0)else z0;zz1=z1(x) if callable(z1)else z1
  # In the middle section many full separators; at ends, real short end markings.
  if -6<=x<=45 or i%5==1 or (inner and -27<=x<=105 and i%7!=0):
   P.append(box(x-.055,zz0+.18,x+.055,zz1-.20))
  else:
   u=zz0 if inner else zz1
   v=1 if inner else -1
   P.append(box(x-.055,min(u+.12*v,u+.95*v),x+.055,max(u+.12*v,u+.95*v)))
   P.append(box(x-.41,min(u+.11*v,u+.22*v),x+.41,max(u+.11*v,u+.22*v)))
 # use explicit endpoints around crossings for unobstructed width
 return join(*P),count
# two rows, no three. Accessible bays north of each entrance integrated into row pitch.
EXN=[(X_N-8.6,X_N+2.2),(X_S-8.6,X_S+2.2)]
EXO=[(X_N-2.2,X_N+2.2),(X_SO-2.2,X_SO+2.2)]
P1,n1=spaces(-55,110,-25.48,-20.82,EXN,True)
P2,n2=spaces(-56,121,lambda x:outer(x)+.1,lambda x:outer_div(x)-.06,EXO,False)
P1=join(P1,*[box(x-.055,-25.34,x+.055,-20.88)for y in (X_N,X_S)for x in (y-8.6,y-5.4,y-2.2)])
paint('inner_parking_stall_marks',P1);paint('outer_parking_stall_marks',P2)
# Zebras are rectangular white stripes oriented along pedestrian direction. At east/south entrance
# only separate row crossings; north crossing through aisle is worn but present in panorama.
def zebra(x,za,zb,weak=False):
 stripes=[]
 # Both verified 2025 panoramas: each long stripe is parallel to vehicle travel X;
 # repeat in pedestrian direction Z. Aisle section is visibly worn at north entrance.
 spacing=.68 if weak else .77
 for z in np.arange(za+.11,zb-.05,spacing):stripes.append(box(x-1.83,z,x+1.83,min(z+.40,zb)))
 paint('zebra_north_worn_aisle' if weak else 'parking_zebras',join(*stripes),'PaintFaded' if weak else 'Paint')
# Rows not overlap bollards; white marks continue on road, not elevated pavers.
zebra(X_N,outer(X_N)+.04,outer_div(X_N)-.03);zebra(X_N,outer_div(X_N)-.03,-25.45,True);zebra(X_N,-25.45,-20.70)
zebra(X_SO,outer(X_SO)+.04,outer_div(X_SO)-.03);zebra(X_S,-25.45,-20.70)
# Wheelchair symbols in two designated northern stalls each entrance. Orthographic hand-built icons.
def wheelchair(x,z):
 circle=Point(x,z+.20).buffer(.13,quad_segs=14)
 w=Point(x-.05,z-.19).buffer(.35,quad_segs=24).difference(Point(x-.05,z-.19).buffer(.26,quad_segs=24))
 w=w.difference(box(x+.035,z-.50,x+.42,z+.35))
 b=line([(x+.02,z+.07),(x+.04,z-.12),(x+.32,z-.12),(x+.46,z-.40)],.058)
 # Newly supplied close photos show a white rectangular outline around the icon.
 frame=box(x-.51,z-.57,x+.51,z+.57).difference(box(x-.445,z-.505,x+.445,z+.505))
 paint('accessible_space_symbols',join(circle,w,b,frame))
for x in (X_N-3.8,X_N-7.,X_S-3.8,X_S-7.):wheelchair(x,-23.30)
# Black stormwater drain along edge of inner parking, recessed dark channel with flush ribs.
# Photographed segments, not continuous oversized raised bar. Grating slices at every ~4.0 cm.
# Additional ROSTIC'S photos: the grille is a broad, dark iron channel
# about 0.22–0.27m in visual scale, with a metal frame and closely spaced ribs.
segments=[(-54,X_N-2),(X_N+2,17),(17.12,47),(47.12,X_S-2),(X_S+2,107)]
grate=[];bars=[]
for lo,hi in segments:
 grate.append(box(lo,-25.64,hi,-25.40))
 bars.extend([box(lo,-25.64,hi,-25.618),box(lo,-25.422,hi,-25.40),box(lo,-25.525,hi,-25.507)])
 for x in np.arange(lo+.035,hi-.025,.062):bars.append(box(x-.009,-25.618,x+.009,-25.422))
paint('stormwater_linear_channel',join(*grate),'Dark',.0785);paint('stormwater_grate_ribs',join(*bars),'Groove',.080)
# Actual street parking poles, compact fixtures and pedestrian/accessible signs.
def bx(n,m,x,z,y,w,l,h,a=0,solid=False):
 co,si=math.cos(a),math.sin(a); vv=[(x+u*co-v*si,z+u*si+v*co,y+yy)for yy in(-h/2,h/2) for u,v in [(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,m,[vv[i]for i in f],solid)
def wheelstop(x):
 n='south_red_wheel_stops';z=-20.763;bot=.075;top=.181
 # 1.28m long, .19m deep, shallow bevel/chamfer on ends and top.
 corners=lambda w,l,y:[(x-w/2+.033,z-l/2,y),(x+w/2-.033,z-l/2,y),(x+w/2,z-l/2+.032,y),(x+w/2,z+l/2-.032,y),(x+w/2-.033,z+l/2,y),(x-w/2+.033,z+l/2,y),(x-w/2,z+l/2-.032,y),(x-w/2,z-l/2+.032,y)]
 low=corners(1.28,.19,bot);shoulder=corners(1.28,.19,top-.026);hi=corners(1.22,.136,top)
 for a,b in [(low,shoulder),(shoulder,hi)]:
  for j in range(8):k=(j+1)%8;face(n,'CurbRose',[a[j],a[k],b[k],b[j]],True)
 face(n,'CurbRose',hi,True);face(n,'CurbRose',low[::-1],True)
# exact same pitch as inner parking strokes; wide designated MGN intervals
# replace the ordinary spacing near entry. No stopper at a pedestrian crossing.
count=int((110+55)/2.55);start=-55+((110+55)-count*2.55)/2
for x in [start+(i+.5)*2.55 for i in range(count)]:
 if SOUTH_RED_START+.65<x<106.8 and not X_S-8.6-.25<x<X_S+2.2+.25:wheelstop(x)
for x in (X_S-7.,X_S-3.8):wheelstop(x)
def rod(n,m,a,b,r1,r2=None,facets=10,solid=False):
 a,b=np.array(a,float),np.array(b,float);r2=r1 if r2 is None else r2;d=b-a;ll=np.linalg.norm(d)
 if ll<.0001:return
 d/=ll;u=np.cross(d,(0,0,1) if abs(d[2])<.9 else (0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u)
 pa=[a+r1*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)]
 pb=[b+r2*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)]
 face(n,m,pa[::-1],solid);face(n,m,pb,solid)
 for j in range(facets):k=(j+1)%facets;face(n,m,[pa[j],pa[k],pb[k],pb[j]],solid)
def line3(n,m,p,r,solid=False):
 for a,b in zip(p,p[1:]):rod(n,m,a,b,r,facets=8,solid=solid)
# Yellow hemispheres in actual crossing approach, mounted on asphalt not on wheelchair path.
def hemi(x,z):
 n='yellow_half_sphere_bollards';rp=.175;h=.17;yy=.075;N=24;K=9
 rings=[[(x+rp*math.cos(a)*math.sin(th),z+rp*math.sin(a)*math.sin(th),yy+h*math.cos(th))for a in np.linspace(0,2*math.pi,N,endpoint=False)]for th in np.linspace(.075,math.pi/2,K)]
 face(n,'Yellow',rings[0]);
 for p,q in zip(rings,rings[1:]):
  for j in range(N):k=(j+1)%N;face(n,'Yellow',[p[j],q[j],q[k],p[k]],True)
 face(n,'Yellow',rings[-1][::-1],True)
for xx in (X_S,):
 for dx in (-2.02,2.02):
  for z in (-24.70,-23.36,-22.02):hemi(xx+dx,z)
# Sign posts face down the parking aisle (travel along X); use local Y across plate.
def board(n,m,x,z,y,w,h,thick=.04,side=1):bx(n,m,x,z,y,thick,w,h,solid=False)
def crosssign(x,z):
 n='parking_pedestrian_sign';rod(n,'Steel',(x,z,.09),(x,z,2.8),.032,facets=12,solid=True);board(n,'SignBlue',x,z,2.5,.58,.58)
 for d in (-1,1):
  xx=x+d*.027;pts=[(xx,z-.245,2.29),(xx,z+.245,2.29),(xx,z,2.74)];face(n,'White',pts);face(n,'White',pts[::-1]);xx+=d*.006
  p=lambda a,b:(xx,z+a,2.5+b)
  disc=[p(.034*math.cos(a),.13+.034*math.sin(a))for a in np.linspace(0,2*math.pi,16,endpoint=False)];face(n,'Dark',disc);face(n,'Dark',disc[::-1])
  for a,b in [((0,.085),(-.035,-.035)),((-.035,-.035),(-.11,-.16)),((-.035,-.035),(.105,-.145)),((-.015,.055),(-.12,-.005)),((-.015,.055),(.12,.022))]:rod(n,'Dark',p(*a),p(*b),.016,facets=6)
  for iz in range(4):bx(n,'Dark',xx,z-.12+iz*.08,2.268,.012,.05,.024)
for x in (X_N-2.55,X_S-2.55,-49.0):crosssign(x,-20.33)
# Recognizable P & accessible icons in white geometry, no invented text. Distances observed 20/30m
# are documented; actual plate icon 20/30 drawn in vector glyphs, not arbitrary logos.
def graphic(n,x,z,y,d,paths,r=.012):
 for p in paths:line3(n,'White',[(x+d*.034,z+d*a,y+b)for a,b in p],r)
def access_sign(x,z,distance):
 n='accessible_parking_sign';rod(n,'Steel',(x,z,.105),(x,z,3.0),.035,facets=10,solid=True)
 board(n,'SignBlue',x,z,2.72,.60,.59);board(n,'White',x,z,2.23,.56,.27);board(n,'White',x,z,1.99,.56,.15)
 for d in (-1,1):
  graphic(n,x,z,2.72,d,[[(-.11,-.18),(-.11,.19),(.06,.19),(.15,.13),(.15,.04),(.06,-.018),(-.11,-.018)]],.027)
  xx=x+d*.034
  p=lambda a,b:(xx,z+d*a,2.23+b)
  for a,b in [((-.02,.055),(.02,-.025)),((.02,-.025),(.13,-.025)),((.13,-.025),(.17,-.10))]:rod(n,'Dark',p(*a),p(*b),.012,facets=6)
  rr=[p(-.025+.075*math.cos(a),-.04+.075*math.sin(a))for a in np.linspace(.85,5.5,22)];line3(n,'Dark',rr,.010)
  head=[p(.017+.025*math.cos(a),.090+.025*math.sin(a))for a in np.linspace(0,2*math.pi,14,endpoint=False)];face(n,'Dark',head);face(n,'Dark',head[::-1])
  # 20 or 30 m plus direction arrow: stroke glyphs reproducible in real geometry.
  glyphs={'2':[(0,.04),(.06,.04),(.07,0),(.0,-.04),(.07,-.04)],'3':[(0,.04),(.07,.04),(.04,0),(.07,-.04),(0,-.04)],'0':[(0,-.04),(0,.04),(.06,.04),(.06,-.04),(0,-.04)]}
  for i,s in enumerate(str(distance)):
   line3(n,'Dark',[(xx,z+d*(-.19+i*.09+a),1.99+b)for a,b in glyphs[s]],.008)
  line3(n,'Dark',[(xx,z+d*.035,1.95),(xx,z+d*.035,2.018),(xx,z+d*.072,1.98),(xx,z+d*.105,2.018),(xx,z+d*.105,1.95)],.008)
  line3(n,'Dark',[(xx,z+d*.13,1.99),(xx,z+d*.22,1.99),(xx,z+d*.18,2.02)],.008)
for loc in [(X_N-7.9,-20.32,20),(X_S-8.0,-20.32,30)]:access_sign(*loc)
# Narrow pole assemblies at exterior stall boundary, not on aisle. Base plates, dual fixture.
def lot_lamp(x):
 z=outer(x)+.55; n='parking_lights';bx(n,'Curb',x,z,.13,.43,.43,.11,solid=True)
 rod(n,'Steel',(x,z,.18),(x,z,6.35),.086,.053,facets=14,solid=True)
 for d in (-1,1):
  pts=[(x,z,6.14),(x+d*.30,z,6.37),(x+d*.68,z,6.51)]
  line3(n,'Steel',pts,.036)
  bx(n,'Dark',x+d*.75,z,6.51,.45,.22,.11);bx(n,'White',x+d*.75,z,6.447,.34,.15,.014)
for x in (-48.2,-7.4,30.5,60.9,104.0):lot_lamp(x)
# Stop frontage is alongside avenue not a second parking stop. Existing detailed layer contains
# no actual shelter there (checked runtime), so construct small verified pavilion with transparent glazing.
# Location from panorama memory projected, use current sidewalk verge station.
def ll(lon,lat):return tolocal([(lon-86.106)*111320*math.cos(math.radians(55.387)),(lat-55.387)*111320])
# approximate bus stop centre longitudinal X from an actual view, only placement estimates.
STOP=float(ll(86.117380,55.400246)[0]);print('STOP_CAMERA_LOCAL',ll(86.117380,55.400246))
# old sidewalk width is 3.2m; place pavilion outer/back edge without narrowing pedestrian route.
STOPX=STOP+2.6;stopz=outside(STOPX)-.65;n='MZhK_shelter'
# Existing old r4 stop is SOUTH of TC; current front scene has no shelter.
for x in (STOPX-2.0,STOPX,STOPX+2.0):
 for z in (stopz-.55,stopz+.55):rod(n,'Steel',(x,z,.20),(x,z,2.65),.039,facets=10,solid=True)
# Arched light roof: metal support bars and translucent light polycarbonate roof.
for x in (STOPX-2.10,STOPX,STOPX+2.10):line3(n,'Steel',[(x,z,2.66+.23*(1-((z-stopz)/.78)**2))for z in sample(stopz-.78,stopz+.78,.085)],.028)
for za,zb in zip(sample(stopz-.80,stopz+.80,.10)[:-1],sample(stopz-.80,stopz+.80,.10)[1:]):
 h=lambda z:2.66+.23*(1-((z-stopz)/.80)**2)
 face(n,'Roof',[(STOPX-2.17,za,h(za)),(STOPX+2.17,za,h(za)),(STOPX+2.17,zb,h(zb)),(STOPX-2.17,zb,h(zb))])
# clear glass back and half-length side; no fake ads, no people.
for x in (STOPX-2,STOPX):bx(n,'Glass',x+1,stopz+.55,1.53,1.92,.025,2.03)
bx(n,'Glass',STOPX+2,stopz+.07,1.52,.025,.89,2.0)
for x in (STOPX-1.35,STOPX+1.35):bx(n,'Steel',x,stopz+.31,.49,.055,.35,.58,solid=True)
bx(n,'Steel',STOPX,stopz+.30,.79,3.6,.38,.07,solid=True)
# Narrow transit sign at end plus yellow zigzag on actual road edge, separate from lot.
# Actual old Raduga surface/crossfall height known; set marking above original asphalt.
stopSignX=STOPX+2.9;stopSignZ=outside(stopSignX)-.53
rod(n,'Steel',(stopSignX,stopSignZ,.20),(stopSignX,stopSignZ,3.0),.032,facets=10,solid=True)
board(n,'SignBlue',stopSignX,stopSignZ,2.76,.56,.64);board(n,'White',stopSignX+.03,stopSignZ,2.77,.38,.43)
for d in (-1,1):
 x=stopSignX+d*.05;bx(n,'Dark',x,stopSignZ,2.79,.02,.30,.15)
 for dz in (-.105,-.035,.035,.105):bx(n,'White',x+d*.014,stopSignZ+dz,2.81,.018,.052,.065)
 for dz in (-.101,.101):rod(n,'Dark',(x-d*.008,stopSignZ+dz,2.682),(x+d*.026,stopSignZ+dz,2.682),.035,facets=12)
# Actual main road station projected from local stop placement. Use same road edge offset.
# Zigzag only on original roadway, not duplicated if native 230m paints stop here.
stopStation=108.1-STOPX; zz=[]
for j,t in enumerate(sample(stopStation-7.5,stopStation+7.5,1.35)):
 q=at(t,4.5-(.55 if j%2==0 else 1.37));zz.append(q)
geom('MZhK_yellow_stop_zigzag','Yellow',clean(line(zz,.065).intersection(oldroad)),lambda x,z: .083+.010*(abs(z-(outside(x)-5.58))-.5)/.9,False,False,.55)
# Actual turn-only signs: northern yield + right-turn, southern blue mandatory-right.
# The sign plane faces vehicles exiting toward avenue (local −z), variable road yaw ignored for this short site.
def sign_disk(n,m,x,z,y,r):
 p=[(x+r*math.cos(a),z,y+r*math.sin(a))for a in np.linspace(0,2*math.pi,28,endpoint=False)];face(n,m,p);face(n,m,p[::-1])
def right_turn(x,z,yieldAbove=False):
 n='entry_mandatory_right';rod(n,'Steel',(x,z,.178),(x,z,3.15 if yieldAbove else 2.45),.035,facets=12,solid=True)
 sign_disk(n,'SignBlue',x,z-.023,2.13,.31)
 # white bent mandatory-right arrow, facing the driver (northward local +z viewer)
 g=[(-.182,-.14),(-.182,.035),(.021,.035),(.021,.155),(.218,0),(.021,-.155),(.021,-.035),(-.116,-.035),(-.116,-.14)]
 p=[(x-a,z+.003,2.13+b)for a,b in g];face(n,'White',p);face(n,'White',p[::-1])
 if yieldAbove:
  pp=[(x-.34,z,3.08),(x+.34,z,3.08),(x,z,2.46)];face(n,'SignRed',pp);face(n,'SignRed',pp[::-1]);qq=[(x-.245,z+.005,3.025),(x+.245,z+.005,3.025),(x,z+.005,2.56)];face(n,'White',qq);face(n,'White',qq[::-1])
right_turn(-77.35,-37.72,True)
right_turn(124.05,-39.10,False)
# Zone P/20 at southern corner. Rectangular white signs with blue P and red-ring 20,
# stylized lettering drawn into mesh, no copied logos or maps.
def zone_sign(x,z):
 n='south_zone_sign';rod(n,'Steel',(x,z,.184),(x,z,3.16),.035,facets=10,solid=True)
 for y in (2.76,2.09):bx(n,'White',x,z,y,.54,.055,.61)
 bx(n,'SignBlue',x,z-.036,2.67,.31,.015,.33)
 p=lambda a,b:(x+a,z-.049,2.67+b)
 line3(n,'White',[p(-.066,-.098),p(-.066,.12),p(.035,.12),p(.085,.074),p(.085,.03),p(.035,-.02),p(-.066,-.02)],.018)
 sign_disk(n,'SignRed',x,z-.04,2.00,.171);sign_disk(n,'White',x,z-.046,2.00,.128)
 for i,path in enumerate([[(0,.043),(.073,.043),(.073,0),(0,-.043),(.073,-.043)],[(0,-.043),(0,.043),(.064,.043),(.064,-.043),(0,-.043)]]):line3(n,'Dark',[(x-.08+i*.086+a,z-.055,2.00+b)for a,b in path],.010)
 # ЗОНА simplified readable Russian stroked vectors.
 glyph=[[(0,.034),(.04,.034),(.024,0),(.04,-.034),(0,-.034)],[(0,-.034),(0,.034),(.04,.034),(.04,-.034),(0,-.034)],[(0,-.034),(0,.034),(0,0),(.04,0),(.04,.034),(.04,-.034)],[(0,-.034),(.022,.034),(.044,-.034),(.01,-.012),(.034,-.012)]]
 for yy in (2.97,2.30):
  for i,q in enumerate(glyph):line3(n,'Dark',[(x-.12+i*.063+a,z-.037,yy+b)for a,b in q],.006)
zone_sign(110.0,-19.45)
# North lawn's observed low utility cover and one litter bin near service door.
rod('north_utility_cover','CurbRose',(-59.65,-9.13,.175),(-59.65,-9.13,.22),.29,facets=30,solid=True)
rod('north_litter_bin','Dark',(-57.7,-11.2,.186),(-57.7,-11.2,.89),.16,.19,facets=16,solid=True)
# Exterior fence along the photographed neighboring property on south side, not across entrances.
# Narrow vertical metal pickets; placement approximate, no arbitrary front fencing.
for z0,z1 in [(-8.0,15.0)]:
 n='south_boundary_fence';x=138.5
 for a,b in zip(sample(z0,z1,2.3)[:-1],sample(z0,z1,2.3)[1:]):
  for z in (a,b):rod(n,'Dark',(x,z,.06),(x,z,1.51),.045,facets=8,solid=True)
  for h in (.28,1.43):rod(n,'Dark',(x,a,h),(x,b,h),.025,facets=8,solid=True)
  for z in sample(a+.12,b-.12,.13):rod(n,'Dark',(x,z,.30),(x,z,1.40),.014,facets=6,solid=True)
# Two photographed iron inspection covers near the northern T-junction, flush
# with asphalt and unobtrusive. Existing utility system is not altered.
for cx,cz in [(-70.,-34.),(-63.7,-28.6)]:
 n='north_iron_manhole';outerd=Point(cx,cz).buffer(.335,quad_segs=24);ring=outerd.difference(Point(cx,cz).buffer(.283,quad_segs=24));paint(n,outerd,'Dark',.078);paint(n,ring,'Steel',.080)
 gr=[]
 for u in (-.20,-.12,-.04,.04,.12,.20):gr.append(box(cx+u-.009,cz-.25,cx+u+.009,cz+.25))
 paint(n,join(*gr).intersection(Point(cx,cz).buffer(.275,quad_segs=24)),'Steel',.0803)
# QA export with polygons, exact seams, and metadata for installer tests.
G={'groups':[dict(name=k[0],material=k[1],solid=k[2],road=k[3],vertices=v[0],faces=v[1]) for k,v in B.items()], 'meta':{'origin':list(O),'right':[C,-S],'forward':[S,C],'A':-85,'E':135,'northPlane':28,'southPlane':28,'stationCut':[165,193],'stopX':STOPX,'stopZ':stopz,'oldSDriveBounds':oldSouthDrive.bounds,'accessThresholds':[[X_N,-20.47],[X_S,-20.47]],'westSpur':[WX,-22], 'sourceRoads':['350955216896','351261414400','191038895104','194385453056','1411319311360','558412735488','558412736512'],'stallSlotsNominal':[n1,n2],'southWheelStopsFromX':SOUTH_RED_START,'userAdditionalRef':'North continuous rose curb; south discrete red wheel stops and white wheelchair border, verified from owner 2025 screenshots'},'polys':{k:g.wkt for k,g in [('road',road),('walk',walk),('curb',Cur),('grass',grass),('oldmask',oldmask),('oldSouthDrive',oldSouthDrive),('existingPlinths',PLINTHS)]}}
assert road.intersection(oldmask).area < .005,(road.intersection(oldmask).area)
assert road.intersection(walk).area<.002 and road.intersection(Cur).area<.002
assert road.intersection(grass).area<.002
assert walk.intersection(PLINTHS).area<.001
print('areas',[(k,round(v.area,3))for k,v in [('road',road),('walk',walk),('curb',Cur),('grass',grass)]]);print('B groups',len(B),'faces',sum(len(q[1])for q in B.values()))
(W/'front_geometry.json').write_text(json.dumps(G,separators=(',',':')))
(W/'front_meta.json').write_text(json.dumps(G['meta'],indent=2))
