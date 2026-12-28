"""Detailed third southbound stage from exact Evolution source axes.
No copied panorama pixels or building/vehicle/vegetation assets.
Geometry in original stage coordinates x right, t south."""
import json,re,math,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.validation import make_valid
W=Path(__file__).resolve().parent
S=json.loads((W/'stage3-reference/raw_cardio_roads.json').read_text())
A=400.;E=675.
F=np.array(S['forward']);R=np.array(S['right']);O=np.array(S['origin'])
OLD=json.loads((W/'stage3-reference/stage2-meta.json').read_text())
def sample(lo,hi,step=.4):
 return np.linspace(lo,hi,max(2,int(math.ceil((hi-lo)/step))+1))
def mix(a,b,u):return a+(b-a)*u
def ss(a,b,v):
 u=max(0,min(1,(v-a)/(b-a)));return u*u*(3-2*u)
# Join the source arrays through the true cell plane; identical boundary
# centreline points are deduplicated, no synthetic road axis.
rr={}
# Actual post-override, aligned runtime points are authoritative.
Rt=json.loads((W/'stage3-both-runtime-roads.json').read_text())['roads']
for raw in S['roads']:
 r=next((v for v in Rt if v['id']==raw['id'] and v['cell']=={'x':raw['cell'][0],'y':raw['cell'][1]}),None)
 pp=[[v['x'],v['y']]for v in r['stage']] if r else raw['stage']
 rr.setdefault(raw['id'],[]).append(np.array(pp,dtype=float))
def ordered(ident,axis=1):
 a=np.concatenate(rr[ident]);a=a[a[:,axis].argsort()];b=[]
 for p in a:
  if b and abs(p[axis]-b[-1][axis])<.0002:continue
  b.append(p)
 return np.array(b)
def interpolator(ident,axis=1):
 p=ordered(ident,axis);return PchipInterpolator(p[:,axis],p[:,1-axis],extrapolate=True)
EW={-1:'258312744960',1:'222115135488'}
axis={s:interpolator(ident)for s,ident in EW.items()}
# preserve exact r5.1 and raw southern perpendicular sockets; PCHIP interpolates
# existing road points without abrupt angles.
def center(s,t):return float(axis[s](t))
def slope(s,t):return float(axis[s].derivative()(t))
def point(s,t,off):
 d=slope(s,t);k=math.sqrt(1+d*d)
 return (center(s,t)+off/k,t-off*d/k)
def inner(s,t):return point(s,t,-s*4.5)[0]
def outer(s,t):return point(s,t,s*4.5)[0]
def rib(s,ta,tb,off0,off1):
 ts=sample(ta,tb)
 l=[point(s,t,off0(t))for t in ts];r=[point(s,t,off1(t))for t in ts]
 return Polygon(l+r[::-1]).buffer(0)
main={s:rib(s,A,E,lambda t,s=s:-s*4.5,lambda t,s=s:s*4.5)for s in (-1,1)}
mid=Polygon([point(-1,t,4.5)for t in sample(A,E)]+[point(1,t,-4.5)for t in sample(A,E)[::-1]]).buffer(0)
bridge=Polygon([(center(-1,A)+4.5,A),(center(1,A)-4.5,A),point(1,A,-4.5),point(-1,A,4.5)]).buffer(0)
mid=unary_union([mid,bridge]).buffer(0)
# Existing footprints inform available clearance. No building creation,
# suppression, editing or replacement. Never pave over a known wall.
def houses():
 p=[]
 for h in S['houses']:
  x,t=h['stage'];rings=[]
  for r in h['ring']:
   q=np.array(r);rings.append([(x+a,t-b)for a,b in zip(q@R,q@F)])
  if rings:p.append(Polygon(rings[0],rings[1:]).buffer(0))
 return unary_union(p)
houseMask=houses()
# Real 6 OSM driveway throats. Clipping is local and exact; post-cut services
# still use their original editable paths in Unity.
drive_specs=[
 ('194209122304',1,427.27,29.5,3.8),
 ('194209118208',-1,451.02,-27.,4.0),
 ('194209140736',1,475.40,30.5,4.3),
 ('194209134592',1,581.42,30.,4.2),
 ('191038893056',-1,609.51,-23.,3.7),
 ('194209124352',1,632.01,30.5,4.2),
]
def xcross(ident,s,tc,cut):
 # Extract near-constant-t access throat only; don't interpolate the remote
 # service loop which later folds back into the same x range.
 P=np.concatenate(rr[ident]);p=P[(abs(P[:,1]-tc)<6)&(s*P[:,0]>=s*center(s,tc)-.5)&(s*P[:,0]<=s*cut+11.5)]
 p=p[p[:,0].argsort()];out=[]
 for q in p:
  if out and abs(q[0]-out[-1][0])<.001:continue
  out.append(q)
 out=np.array(out)
 if len(out)<2:raise ValueError((ident,out))
 smoothf=PchipInterpolator(out[:,0],out[:,1],extrapolate=True)
 jj=max(0,min(len(out)-2,np.searchsorted(out[:,0],cut)-1));a,b=out[jj],out[jj+1]
 def f(x):
  exact=a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
  return mix(float(exact),float(smoothf(x)),ss(1.0,3.8,abs(x-cut)))
 return f,out
def path_poly(points,widths):
 points=np.asarray(points,float);d=np.gradient(points,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]
 n=np.column_stack([-d[:,1],d[:,0]])
 w=np.asarray(widths,float);w=np.full(len(points),w)if w.ndim==0 else w
 a=points+n*w[:,None];b=points-n*w[:,None];return Polygon(np.vstack([a,b[::-1]])).buffer(0)
driveways=[];windows=[];cuts=[]
for id,s,tc,cut,radius in drive_specs:
 fn,p=xcross(id,s,tc,cut)
 xs=sample(min(center(s,tc),cut),max(center(s,tc),cut),.25)
 pts=np.array([(x,float(fn(x)))for x in xs])
 # preserve the 3.5m source socket; widen only the actual turning throat.
 wid=[]
 for x,t in pts:
  d=abs(x-outer(s,t));w=1.75+1.25*(1-ss(0,4.5,d));wid.append(w)
 g=path_poly(pts,wid)
 driveways.append(g)
 windows.append(box(min(outer(s,tc)-s*1.6,outer(s,tc)+s*(radius+1.8)),tc-10,max(outer(s,tc)-s*1.6,outer(s,tc)+s*(radius+1.8)),tc+10))
 cuts.append({'id':id,'side':s,'station':tc,'cutX':cut,'cutT':float(fn(cut)),'radius':radius})
# Outer parking frontage and stop bay: field-observed local variations;
# no invented parking markings, cars or structures.
def bay(t):return 1.8*ss(532,539,t)*(1-ss(558,566,t))
def apron_width(t):
 return 7.35*ss(465,475,t)*(1-ss(500,513,t)) + 2.45*ss(504,510,t)*(1-ss(516,521,t))
parking=rib(1,464,521,lambda t:4.5,lambda t:4.5+apron_width(t)).difference(houseMask.buffer(.30)).buffer(0)
# Confirmed open frontage at no.42A, south of the crossing; no white stalls.
def market_width(t):return 9.5*ss(579,586,t)*(1-ss(623,632,t))
market=rib(1,578,632,lambda t:4.5,lambda t:4.5+market_width(t)).difference(houseMask.buffer(.30)).buffer(0)
# Low shoulder parking indentation before next block, smooth 45°-like returns.
def shoulder_width(t):return 2.25*ss(632,640,t)*(1-ss(E-8,E,t))
shoulder=rib(1,631,E,lambda t:4.5,lambda t:4.5+shoulder_width(t)).buffer(0)
busBay=rib(1,531,566,lambda t:4.5,lambda t:4.5+bay(t)).buffer(0)
# Use exactly one welded asphalt union. Concave corner rounding confined to
# each observed driveway; original normal-cut sockets remain bit-stable.
def microsmooth(g,fill_holes_under=.24):
 # Align separately sampled coincident ribbon edges. This prevents hairline
 # internal curb artifacts while preserving all dimensioned end cuts.
 g=g.buffer(.008,quad_segs=5).buffer(-.008,quad_segs=5)
 polys=[]
 for q in (list(g.geoms) if hasattr(g,'geoms')else [g]):
  if q.geom_type=='Polygon':
   if q.area<.0005:continue
   polys.append(Polygon(q.exterior,[h for h in q.interiors if Polygon(h).area>fill_holes_under]))
 return unary_union(polys).buffer(0)
raw=microsmooth(unary_union([main[-1],main[1],parking,market,shoulder,busBay,*driveways]))
road=raw
for w,sp in zip(windows,drive_specs):
 rounded=raw.buffer(sp[-1],quad_segs=14).buffer(-sp[-1],quad_segs=14)
 road=unary_union([road.difference(w),rounded.intersection(w)]).buffer(0)
# Scope and median envelope. No curb between tram tracks and carriageways.
road=microsmooth(road)
ends=box(-55,A-.4,55,A+.4).union(box(-55,E-.4,55,E+.4))
road=unary_union([road.difference(ends),unary_union(list(main.values())).intersection(ends)]).buffer(0)
envelope=microsmooth(unary_union([road,mid]),fill_holes_under=4.)
scope=box(-55,A,55,E)
# keep actual squared/perpendicular road sockets: remove only endcap curbs.
curb=envelope.buffer(.18,quad_segs=14).difference(envelope).difference(road).intersection(scope)
curb=curb.difference(box(outer(-1,A)+.05,A-.35,outer(1,A)-.05,A+.35)).difference(box(outer(-1,E)+.05,E-.35,outer(1,E)-.05,E+.35))
for c in cuts:
 x,t=c['cutX'],c['cutT'];curb=curb.difference(box(x-.28,t-3.5,x+.28,t+3.5))
# Exact crossing OSM footway gives true diagonal alignment, t574.47 west to
# t575.27 east. Crosswalk ramp & stop lines in observed location.
crossfn=interpolator('1456583257088',axis=0)
def crossT(x):return float(crossfn(np.clip(x,-18.35,20.05)))
crossing_center=574.88
def crossing_dist(x,t):return abs(t-crossT(x))
def pathX(s,t):
 if s==1:return float(interpolator('1411319312384')(t))
 f=interpolator('1456583255040')
 if t<=609.95:return float(f(t))
 # OSM walkway ends at real driveway; continuation visually observed.
 # Smooth maintain setback to the next existing housing frontage.
 return mix(float(f(609.95)),outer(-1,t)-3.4,ss(610,620,t))
def pathWidth(s,t):
 base=mix(1.8,2.38,ss(A,A+10,t))
 if s==-1:
  # broad real storefront pavement next to no.57, no invented parking.
  base=mix(base,5.25,ss(610,620,t))
  return base
 return mix(base,1.8,ss(E-10,E,t))
def path_shape(s):
 ts=sample(A,E,.40);pts=np.array([(pathX(s,t),t)for t in ts]);widths=[pathWidth(s,t)*.5 for t in ts]
 return path_poly(pts,widths)
walks=[path_shape(-1),path_shape(1)]
# North and south legacy curbside walk connection, exact existing r5.1 1.7m
# and old r3 1.7m outside road. Only the footway network in this stage is changed.
for s in (-1,1):
 for lo,hi in ((A,A+13),(E-12,E)):
  ts=sample(lo,hi)
  w=lambda t:1.52*(1-ss(A+2,A+13,t))if lo==A else 1.52*ss(E-12,E-4,t)
  walks.append(Polygon([(outer(s,t)+s*.18,t)for t in ts]+[(outer(s,t)+s*(.18+w(t)),t)for t in ts[::-1]]).buffer(0))
# Boarding plaza connections and open parking storefront path. Keep existing
# building bounds and low-grade pavement, not invented steps into walls.
buswalk=Polygon([(outer(1,t)+bay(t)+.18,t)for t in sample(532,566)]+[(pathX(1,t)+1.2,t)for t in sample(532,566)[::-1]]).buffer(0)
walks.append(buswalk)
westbus=Polygon([(outer(-1,t)-.18,t)for t in sample(640,665)]+[(pathX(-1,t)-2.5,t)for t in sample(640,665)[::-1]]).buffer(0)
walks.append(westbus)
# Red-brown tiled approach to MTS storefront, existing building begins x≈24.
# It meets the real parking apron without grass slits.
paver_front=unary_union([Polygon([(21.8,t)for t in sample(475,512)]+[(24.4,t)for t in sample(475,512)[::-1]]),Polygon([(24.2,t)for t in sample(585,625)]+[(27.1,t)for t in sample(585,625)[::-1]])]).buffer(0).difference(houseMask.buffer(.04))
# short perpendicular paths/building approaches observed near storefronts;
# terminate at exact existing house apron edge without new structures.
for t in (515,526):
 x=pathX(1,t)
 walks.append(path_poly(np.asarray([(x,t),(23.9,t)]),.72).difference(houseMask.buffer(.04)))
# Crosswalk approaches extend from far sidewalk to both real road edges.
for s in (-1,1):
 x0=outer(s,crossing_center);x1=pathX(s,crossing_center)
 pts=np.array([(x,crossT(x))for x in sample(min(x0,x1)-.2,max(x0,x1)+.2,.35)])
 walks.append(path_poly(pts,1.8))
# Existing west short pedestrian link toward courtyard (same OSM ID), not a
# made-up extra path.
p=ordered('1456583259136',axis=0)
path0=LineString(p).intersection(box(-26,520,-14,539))
walks.append(path0.buffer(.9,cap_style='flat',join_style='round'))
walk=unary_union(walks).difference(envelope).difference(curb).difference(houseMask.buffer(.03)).intersection(scope).buffer(0)
paver=paver_front.difference(road).difference(curb).difference(walk).intersection(scope).buffer(0)
# Respect rounded parking island: isolated turf patch surrounded by real
# paved parking. Bounded parking apron shape, exact tangential curbs.
island=Point(20.3,493.0).buffer(1.25,quad_segs=20).intersection(parking)
# Only if entirely surrounded by parking surface, not in the through lane.
if not island.is_empty and island.area>2.0 and island.distance(main[1])>.7:
 islandC=island.buffer(.16,quad_segs=14).difference(island)
 road=road.difference(island.buffer(.16,quad_segs=14))
 curb=unary_union([curb,islandC]).buffer(0)
else:island=Polygon()
# Plantable verges are only the real ground strip between the street and
# sidewalks, never tram foundation. Avoid overlapping surfaces.
verges=[]
for s in (-1,1):
 ts=sample(A,E,.45)
 verges.append(Polygon([(outer(s,t)+s*.18,t)for t in ts]+[(pathX(s,t)-s*pathWidth(s,t)/2,t)for t in ts[::-1]]).buffer(0))
grass=unary_union([*verges,island]).difference(road).difference(mid).difference(curb).difference(walk).difference(paver).difference(houseMask).intersection(scope).buffer(0)
# End elevations match r5.1: .075 asphalt, .18 curb, .14 adjacent and .04 raw
# walks; grass was tapered down to .006. Crossing and driveway approaches ramp.
def drive_dist(x,t):
 ds=[]
 for c in cuts:
  if c['side']*x>0 and abs(x)>abs(outer(c['side'],c['station']))-.5:
   ds.append(abs(t-c['station']))
 return min(ds or [1000])
def wh(x,t):
 s=1 if x>0 else -1
 base=mix(.095,.19,ss(1.8,4.1,crossing_dist(x,t)))
 base=mix(.075,base,ss(1.5,4.0,drive_dist(x,t)))
 near=.14 if abs(x-outer(s,t))<2.1 else .04
 return mix(mix(near,base,ss(A,A+7,t)),near,ss(E-7,E,t))
def ch(x,t):
 base=mix(.088,.21,ss(1.7,4.0,crossing_dist(x,t)))
 return mix(mix(.18,base,ss(A,A+7,t)),.18,ss(E-7,E,t))
def gh(x,t):return mix(mix(.006,.185 if x>0 else .17,ss(A,A+7,t)),.006,ss(E-7,E,t))
# Geometry helpers from verified previous generator.
B={}
def group(n,m,solid=False,roadbind=False):
 return B.setdefault((n,m,solid,roadbind), [[],[]])
def face(n,m,pts,solid=False,roadbind=False):
 v,f=group(n,m,solid,roadbind);f.append(tuple(range(len(v),len(v)+len(pts))));v.extend([list(q)for q in pts])
def geom(n,m,g,height,solid=False,roadbind=False,step=0):
 if g.is_empty:return
 g=make_valid(g)
 if step:
  # Small tiles/t-slabs give adequate editor road selection granularity,
  # avoid giant triangles and preserve constrained outlines.
  minx,mint,maxx,maxt=g.bounds
  for t in sample(mint,maxt,step)[:-1]: pass
  ts=sample(mint,maxt,step)
  for a,b in zip(ts,ts[1:]):geom(n,m,g.intersection(box(minx-.1,a,maxx+.1,b)),height,solid,roadbind)
  return
 for p in (list(g.geoms) if hasattr(g,'geoms')else [g]):
  if p.geom_type!='Polygon' or p.area<1e-8:continue
  for tri in constrained_delaunay_triangles(p).geoms:
   if tri.area<1e-8:continue
   coords=list(tri.exterior.coords)[:-1]
   pts=[tuple(float(u) for u in np.float32((x,-t,height(x,t) if callable(height)else height)))for x,t in coords]
   a,b,c=np.array(pts);cross=np.cross(b-a,c-a)
   if abs(cross[2])<1e-8:continue
   if cross[2]<0:pts.reverse()
   face(n,m,pts,solid,roadbind)
def vertical(n,m,g,h0,h1,solid=False):
 for p in (list(g.geoms) if hasattr(g,'geoms')else [g]):
  if p.geom_type!='Polygon':continue
  for ring in [p.exterior,*p.interiors]:
   pts=list(ring.coords)
   for (x,t),(a,b) in zip(pts,pts[1:]):
    lo=lambda x,t:h0(x,t)if callable(h0)else h0
    hi=lambda x,t:h1(x,t)if callable(h1)else h1
    # preserve open seams at sockets
    if abs(t-A)<.02 and abs(b-A)<.02 or abs(t-E)<.04 and abs(b-E)<.04:continue
    q=[(x,-t,lo(x,t)),(a,-b,lo(a,b)),(a,-b,hi(a,b)),(x,-t,hi(x,t))]
    face(n,m,q,solid,False);face(n,m,q[::-1],False,False)
# Keep road surfaces disjoint and exact. Curb returns and walks mesh together.
geom('road_surface','Road',road,.075,True,True,3.)
geom('curb_returns','CurbRose',curb,ch,True,True,2.)
vertical('curb_faces','CurbRose',curb,.075,ch,True)
geom('walkway','Walk',walk,wh,True,True,2.)
geom('storefront_pavers','Pavers',paver,.19,True,True,2.)
geom('outer_verge','Grass',grass,gh,True,True,2.)
# Median continuous physical foundation, small authored concrete tiles and
# subtle warm seams in matching existing road kit materials.
median=mid.difference(road).buffer(0)
medianCross=Polygon([(x,crossT(x)-1.82)for x in sample(-2.2,7.8,.4)]+[(x,crossT(x)+1.82)for x in sample(-2.2,7.8,.4)[::-1]]).intersection(median)
medianTile=median.difference(medianCross)
geom('median_foundation','Grass',medianTile,.052,True,True,3.)
for t in sample(A,E,.92)[:-1]:
 for x in np.arange(-3,9,.64):
  tile=medianTile.intersection(box(x+.012,t+.013,x+.628,t+.900))
  geom('median_tiles','Pavers' if int(x+t)%5 else 'Bed',tile,.068)
# Light-beige paver pedestrian passage across median, no white paint on rails.
medianCross=Polygon([(x,crossT(x)-1.82)for x in sample(-2.2,7.8,.4)]+[(x,crossT(x)+1.82)for x in sample(-2.2,7.8,.4)[::-1]]).intersection(median)
geom('tram_crossing','Pavers',medianCross,.071,True,True,1.)
for t in np.arange(572.0,578.1,.49):
 for x in np.arange(-2.2,7.8,.51):
  tile=medianCross.intersection(box(x+.007,t+.007,x+.503,t+.483))
  geom('crossing_paver_tiles','Bed' if int(x+t)%4 else 'Pavers',tile,.075)
# Paint only above actual asphalt, never the sidewalks or tram reservation.
def paint(n,g,m='Paint',height=.0795):geom(n,m,g.intersection(road),height)
for s in (-1,1):
 for lo,hi in ((A,569.),(581.,E)):
  for a in range(int(lo)+2,int(hi)-1,9):
   t0=max(lo,a);t1=min(hi,a+3)
   line=LineString([point(s,t,0)for t in sample(t0,t1,.45)])
   paint('lane_dash',line.buffer(.0675,cap_style='flat'))
  for side in (-1,1):
   rows=[]
   for t in sample(lo,hi,.45):
    # external continuous line is absent at open parking, driveways, bus bay.
    if side==s and (A+4<t<E-4 or any(c['side']==s and abs(t-c['station'])<7 for c in cuts)
        or (s==1 and 465<t<521)or(s==1 and 531<t<566)or(s==1 and 579<t<632)or(s==1 and 632<t<E-2)):
     if len(rows)>1:paint('edge_paint',LineString(rows).buffer(.055,cap_style='flat'))
     rows=[];continue
    rows.append(point(s,t,side*(4.5-.22)))
   if len(rows)>1:paint('edge_paint',LineString(rows).buffer(.055,cap_style='flat'))
# two zebra crossings angled along actual source footway, stop lines before
# them in the expected travel direction, lower curb ramp at landings.
for s in (-1,1):
 t=574.7 if s==-1 else 575.0;lo=min(inner(s,t),outer(s,t));hi=max(inner(s,t),outer(s,t))
 for x in np.arange(lo+.18,hi-.18,.95):
  x1=min(x+.46,hi-.1);paint('south_crosswalk',Polygon([(x,crossT(x)-1.75),(x1,crossT(x1)-1.75),(x1,crossT(x1)+1.75),(x,crossT(x)+1.75)]))
 t=569.4 if s==-1 else 580.4
 span=(565.0,t) if s==-1 else (t,585.8)
 paint('crosswalk_solid_lane',LineString([point(s,u,0)for u in sample(*span,.4)]).buffer(.0675,cap_style='flat'))
 paint('stop_line',rib(s,t-.2,t+.2,lambda u:-s*4.5,lambda u:s*4.5))
# Rail geometry: actual source pair OSM centres smoothly constrained to the
# paved median because legacy eastern rail encroaches through source 9m road.
# Keep gauge 1.524 and original pair separation within available clearance.
track_data=[
 ([312.13436976,574.87953577,719.38503336],[.471245,1.26618182,1.71937094]),
 ([314.24356396,574.95572686,718.85607753],[3.80767375,5.00480869,5.68108796])]
def original_track(k,t):return float(np.interp(t,*track_data[k]))
def track_pair(t):
 l,r=[original_track(k,t)for k in (0,1)]
 # allow min 0.26 m from railhead outer edge to either asphalt edge.
 left=inner(-1,t)+.762+.033+.26;right=inner(1,t)-.762-.033-.26
 gap=min(r-l,max(2.6,right-left))
 midp=(l+r)/2
 midp=min(right-gap/2,max(left+gap/2,midp))
 return (midp-gap/2,midp+gap/2)
def track(k,t):return track_pair(t)[k]
def offsetpts(path,offset):
 p=np.asarray(path,float);d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
 return p+np.column_stack([-d[:,1],d[:,0]])*offset
rails=[];grooves=[];routes=[]
for k in (0,1):
 path=np.array([(track(k,t),t)for t in sample(A,E,.3)]);routes.append(path)
 for s in (-1,1):
  rr=offsetpts(path,s*.762);rails.append(path_poly(rr,.033));grooves.append(path_poly(rr,.095))
rail=unary_union(rails).buffer(0);groove=unary_union(grooves).buffer(0)
def railh(x,t):
 return mix(.080,.105,ss(1.8,3.2,crossing_dist(x,t)))
def grooveh(x,t):return mix(.077,.074,ss(1.8,3.2,crossing_dist(x,t)))
geom('tram_grooves','Groove',groove,grooveh,False,False,1.4)
geom('tram_rails','Rail',rail,railh,False,False,1.)
# East confirmed bus-stop zigzag along the tapered outer bay.
zz=[(outer(1,t)+bay(t)-(.55 if i%2==0 else 1.55),t)for i,t in enumerate(sample(540,557,1.42))]
paint('bus_stop_zigzag',LineString(zz).buffer(.07,cap_style='flat',join_style='mitre'),'Yellow')
zz=[(outer(-1,t)+(.65 if i%2==0 else 1.65),t)for i,t in enumerate(sample(643,662,1.42))]
paint('west_stop_zigzag',LineString(zz).buffer(.07,cap_style='flat',join_style='mitre'),'Yellow')

def dist_to_crossing(x,t):return crossing_dist(x,t)
def bx(n,m,x,t,z,w,l,h,angle=0,solid=False):
 c,s=math.cos(angle),math.sin(angle);y=-t
 vv=[(x+u*c-v*s,y+u*s+v*c,z+zz)for zz in (-h/2,h/2) for u,v in [(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,m,[vv[i]for i in f],solid)
def rod(n,m,a,b,r1,r2=None,facets=10,solid=False):
 a,b=np.array(a,float),np.array(b,float);r2=r1 if r2 is None else r2
 d=b-a;ll=np.linalg.norm(d)
 if ll<.0001:return
 d/=ll; u=np.cross(d,(0,0,1) if abs(d[2])<.9 else (0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u)
 pa=[a+r1*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)]
 pb=[b+r2*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)]
 face(n,m,pa[::-1],solid);face(n,m,pb,solid)
 for j in range(facets):k=(j+1)%facets;face(n,m,[pa[j],pa[k],pb[k],pb[j]],solid)
def line3(n,m,path,r,solid=False):
 for a,b in zip(path,path[1:]):rod(n,m,a,b,r,facets=8,solid=solid)
def xypt(x,t,h):return (x,-t,h)
# Sculpted orange traffic-light poles. Rings, white-edged black heads, circular
# lenses + pedestrian signs on a separate short plate on the same mast.
def disk(n,m,x,t,z,r,axis=0):
 # face normal into +/- travel direction (z vertical), double-sided as model.
 y=-t; co=math.cos(axis);si=math.sin(axis)
 pts=[(x+r*math.cos(a)*co,y+r*math.cos(a)*si,z+r*math.sin(a))for a in np.linspace(0,2*math.pi,28,endpoint=False)]
 face(n,m,pts);face(n,m,pts[::-1])
def rotate_offset(x,t,dx,dy,a):
 return (x+dx*math.cos(a)-dy*math.sin(a), t-(dx*math.sin(a)+dy*math.cos(a)))
def crossing_sign(x,t,a=0,h=2.55):
 n='crosswalk_sign'
 bx(n,'Steel',x,t,h,.068,.068,h*2)
 bx(n,'Yellow',x,t,h,.76,.072,.76,a)
 bx(n,'SignBlue',x,t,h,.64,.088,.64,a)
 # white triangle and generic walking figure, both faces.
 for d in (-1,1):
  xx,tt=rotate_offset(x,t,0,d*.055,a)
  pp=[]
  for u,v in [(-.27,-.23),(.27,-.23),(0,.255)]:
   px,pt=rotate_offset(xx,tt,u,0,a);pp.append((px,-pt,h+v))
  face(n,'White',pp);face(n,'White',pp[::-1])
  xx,tt=rotate_offset(x,t,0,d*.065,a)
  def P(u,v):
   px,pt=rotate_offset(xx,tt,u,0,a);return px,-pt,h+v
  disk(n,'Dark',xx,tt,h+.14,.042,a)
  for p,q in [((0,.085),(-.035,-.035)),((-.035,-.035),(-.11,-.16)),((-.035,-.035),(.105,-.145)),((-.015,.055),(-.12,-.005)),((-.015,.055),(.12,.022))]:
   rod(n,'Dark',P(*p),P(*q),.018,facets=6)
def signal(x,t,a=0):
 n='junction_signals'
 bx(n,'Curb',x,t,.145,.42,.42,.23)
 rod(n,'Amber',xypt(x,t,.25),xypt(x,t,4.35),.072,.062,facets=12,solid=True)
 # Orange decorative open hoops on the characteristic post.
 for zz in (2.65,3.04):
  pts=[(x+.23*math.cos(q),-t,zz+.19*math.sin(q))for q in np.linspace(0,2*math.pi,24)]
  line3(n,'Amber',pts,.035)
 bx(n,'White',x,t,3.53,.39,.19,1.04,a)
 bx(n,'Dark',x,t,3.53,.33,.23,.96,a)
 for dy in (-1,1):
  xx,tt=rotate_offset(x,t,0,dy*.13,a)
  for z,ma in [(3.83,'SignalRed'),(3.53,'SignalAmber'),(3.23,'SignalGreen')]:
   disk(n,ma,xx,tt,z,.11,a)
   up=rotate_offset(xx,tt,0,dy*.035,a)
   # shallow hood over signal lens
   bx(n,'Dark',up[0],up[1],z+.12,.25,.19,.035,a)
def fencepath(name,points,material='Steel'):
 for a,b in zip(points,points[1:]):
  a,b=np.array(a),np.array(b);d=b-a;lng=np.linalg.norm(d)
  if lng<.4:continue
  # Only place sections on safe real pavement/verge by the curb; exclude roads.
  mp=(a+b)/2
  if road.buffer(.13).contains(Point(*mp)) or dist_to_crossing(*mp)<2.9:continue
  zp=.18
  rod(name,material,xypt(*a,zp),xypt(*a,zp+1.02),.035,facets=8)
  rod(name,material,xypt(*b,zp),xypt(*b,zp+1.02),.035,facets=8)
  for z in (.37,1.10):rod(name,material,xypt(*a,z),xypt(*b,z),.024,facets=8)
  rod(name,material,xypt(*a,.39),xypt(*b,1.075),.021,facets=7)
  rod(name,material,xypt(*a,1.075),xypt(*b,.39),.021,facets=7)
def fence_segment(n,a,b):
 a=np.array(a,float);b=np.array(b,float);N=max(2,int(np.linalg.norm(b-a)/1.8)+1)
 fencepath(n,[mix(a,b,u)for u in np.linspace(0,1,N)])
def bus_sign(x,t):
 n='bus_stop_sign'
 rod(n,'Steel',xypt(x,t,.17),xypt(x,t,3.03),.035,facets=9)
 bx(n,'SignBlue',x,t,2.7,.64,.065,.66)
 for d in (-1,1):
  tt=t+d*.048
  bx(n,'White',x,tt,2.7,.45,.02,.47)
  # recognisable side-view bus silhouette and separated windows/wheels
  bx(n,'Dark',x,tt+d*.015,2.735,.35,.021,.185)
  bx(n,'Dark',x+.145,tt+d*.016,2.69,.06,.021,.08)
  for dx in (-.105,-.027,.049,.12):bx(n,'White',x+dx,tt+d*.029,2.76,.054,.012,.074)
  for dx in (-.115,.11):disk(n,'Dark',x+dx,tt+d*.037,2.617,.041)
def lamp(x,t):
 n='junction_lamps'
 bx(n,'Curb',x,t,.15,.46,.46,.22)
 rod(n,'Steel',xypt(x,t,.21),xypt(x,t,8.05),.13,.074,facets=12,solid=True)
 toward=-1 if x>0 else 1
 for z0,length,rise in ((7.85,2.4,1.22),(6.75,1.48,.78)):
  pts=[(x+toward*length*u*u,-t,z0+rise*math.sin(u*math.pi/2))for u in sample(0,1,.08)]
  line3(n,'Steel',pts,.048)
  q=pts[-1];bx(n,'Dark',q[0],-q[1],q[2]-.06,.72,.28,.14)
  bx(n,'White',q[0],-q[1],q[2]-.14,.54,.22,.02)
# ------ Confirmed street furniture, no placed trees/cars/buildings ------
def shelter(side,t,x):
 n='east_shelter' if side>0 else 'west_shelter'
 for u in (t-2.15,t+2.15):
  for xx in (x-.72,x+.72):rod(n,'Steel',xypt(xx,u,.19),xypt(xx,u,2.48),.048,facets=10,solid=True)
 bx(n,'Dark',x,t,2.52,1.82,4.75,.15)
 # dark glass sections in black/grey metal frame with open street face.
 for i in range(7):
  bx(n,'Glass',x+side*.73,t-1.89+i*.63,1.39,.038,.60,2.04)
  if i%2==0:bx(n,'Steel',x+side*.74,t-1.89+i*.63,1.39,.064,.035,2.04)
 for u in (t-2.1,t+2.1):bx(n,'Glass',x,u,1.43,1.31,.045,1.98)
 for i in range(4):bx(n,'Wood',x+side*(.54-i*.12),t,.64,.105,4.0,.07)
 for u in (t-1.5,t+1.5):bx(n,'Steel',x+side*.35,u,.40,.48,.06,.47)
shelter(1,552.,outer(1,552)+bay(552)+1.33)
bus_sign(outer(1,561)+bay(561)+.72,561.)
shelter(-1,650.,outer(-1,650)-1.36)
bus_sign(outer(-1,658)-.74,658.)
# Crosswalk signal stands with orange rings; signs remain on sidewalk side,
# not in through lane/median and not obstructing the crossing.
for side,t in ((-1,571.0),(-1,578.8),(1,571.1),(1,579.0)):
 x=outer(side,t)+side*.85
 if not road.buffer(.23).covers(Point(x,t)):
  signal(x,t);crossing_sign(x+side*.75,t,0,2.55)
# Confirmed western short X railing south of zebra, ending before driveway.
pts=[(outer(-1,t)-.65,t)for t in sample(580,605,1.85)]
fencepath('pedestrian_X_fence',pts)
# Storefront tile pattern: small warm paving blocks sit .004m above existing
# paver surface, no duplicate physics collider, not at doorway wall.
for t in sample(475,625,.65)[:-1]:
 for x in np.arange(21.65,27.2,.56):
  tile=paver.intersection(box(x+.01,t+.01,x+.55,t+.64))
  if not tile.is_empty:geom('storefront_tiles','CurbRose' if int(x+t)%4==0 else 'Pavers',tile,.194)
# Asymmetric inward-facing two-level avenue lamps from preceding confirmed
# design, and correctly grounded traction supports. Keep bus sign clear.
for t in (418,459,504,538,589,627,668):
 for side in (-1,1):
  x=outer(side,t)+side*(.82+(shoulder_width(t) if side==1 else 0))
  while road.buffer(.35).covers(Point(x,t)):x+=side*.25
  if not houseMask.buffer(.25).covers(Point(x,t)):lamp(x,t)
for t in (421,457,496,531,566,600,635,668):
 left=outer(-1,t)-.86;right=outer(1,t)+.86
 while road.buffer(.30).covers(Point(left,t)):left-=.25
 while road.buffer(.30).covers(Point(right,t)):right+=.25
 # avoid placing a support inside an existing building. Move toward nearest
 # available grass strip if the front is narrow.
 for x in (left,right):
  rod('contact_supports','Steel',xypt(x,t,.19),xypt(x,t,6.45),.072,.043,facets=10)
 rod('traction_spans','Dark',xypt(left,t,6.4),xypt(right,t,6.4),.017,facets=6)
 for k in (0,1):
  x=track(k,t);rod('traction_spans','Dark',xypt(x,t,6.4),xypt(x,t,5.8),.013,facets=6)
for path in routes:
 pp=path[::7].tolist()+[path[-1].tolist()]
 line3('contact_wire','Dark',[xypt(x,t,5.8)for x,t in pp],.016)
# Exact r5.1 median socket: clip only existing north-end foundation faces,
# not the roads/rails/sidewalks or all downstream tessellation.
key=('median_foundation','Grass',True,True)
oldv,oldf=B[key];newv=[];newf=[]
for f in oldf:
 pp=[np.asarray(oldv[i],float)for i in f]
 if all(-q[1]>=A for q in pp):
  a=len(newv);newv.extend([list(q)for q in pp]);newf.append(tuple(range(a,len(newv))));continue
 out=[]
 for p0,p1 in zip(pp,pp[1:]+pp[:1]):
  a0=-p0[1]-A;a1=-p1[1]-A
  if a0>=0:out.append(p0)
  if (a0>=0)!=(a1>=0):
   q=p0+(p1-p0)*a0/(a0-a1);q[1]=-A;out.append(q)
 if len(out)>=3:
  for j in range(1,len(out)-1):
   q0,q1,q2=out[0],out[j],out[j+1]
   if np.linalg.norm(np.cross(q1-q0,q2-q0))<1e-10:continue
   at=len(newv);newv.extend([list(q0),list(q1),list(q2)]);newf.append((at,at+1,at+2))
B[key]=[newv,newf]
medianTile=medianTile.intersection(box(-30,A,30,E+.4)).buffer(0)
# Numeric auditing of all horizontal disjoint surfaces, track confinement and
# exact physical end sockets, footprints not touched. Export metadata for tests.
surfaces={'road':road,'walk':walk,'paver':paver,'curb':curb,'grass':grass,'median':medianTile,'median_cross':medianCross}
overlap={f'{a}_{b}':float(g.intersection(h).area)for i,(a,g)in enumerate(surfaces.items())for b,h in list(surfaces.items())[i+1:]}
maxOverlap=max(overlap.values())
print('areas',{k:round(g.area,2)for k,g in surfaces.items()},'max overlap',maxOverlap)
# source polygons touched the road edges conceptually but never overlap.
assert maxOverlap<1e-6,overlap
assert road.bounds[1]>A-.3 and road.bounds[3]<E+.3
for t in sample(A+.5,E-.5,1.0):
 l,r=track_pair(t);assert l-.795>inner(-1,t)+.10 and r+.795<inner(1,t)-.10,(t,l,r,inner(-1,t),inner(1,t))
# actual rail centres and trim connector offsets for C#.
offsets=[track(k,E)-original_track(k,E)for k in (0,1)]
M={'A':A,'E':E,'origin':S['origin'],'forward':S['forward'],'right':S['right'],'cuts':cuts,'rail_end_shift':offsets,
   'rail_end_centers':[track(k,E)for k in (0,1)],'rail_start_centers':[track(k,A)for k in (0,1)],
   'rail_routes':[p.tolist()for p in routes],'areas':{k:g.area for k,g in surfaces.items()},'overlap':overlap,
   'geometry_outline':{k:g.wkt for k,g in {**surfaces,'rail':rail,'groove':groove}.items()},
   'socket_centers':{str(s):[[A,center(s,A),slope(s,A)],[E,center(s,E),slope(s,E)]]for s in (-1,1)}}
(W/'miners_geometry.json').write_text(json.dumps({'meta':M,'groups':[{'name':k[0],'material':k[1],'solid':k[2],'road':k[3],'vertices':v,'faces':f}for k,(v,f)in B.items()]},separators=(',',':')))
(W/'miners_meta.json').write_text(json.dumps(M,indent=2))
print('MINERS_GEOMETRY_PASS',len(B),'groups',len(cuts),'driveways','rail end legacy shifts',offsets)
