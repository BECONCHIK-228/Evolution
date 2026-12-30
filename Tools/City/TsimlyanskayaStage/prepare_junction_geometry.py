"""Planar, non-overlapping geometry from existing Evolution OSM axes + field observations.
Requires Shapely 2.1 / numpy / scipy. No images or panorama geometry extracted."""
import json,re,math,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.validation import make_valid
W=Path(__file__).resolve().parent
S=json.loads((W/'stage2-reference/raw_junction_roads.json').read_text())
R={r['id']:r for r in S['roads'] if r['cell']==[0,1]}
# Runtime after local overrides is authoritative.
for r in json.loads((W/'stage2-runtime-roads.json').read_text())['roads']:
 if r['cell']=={'x':0,'y':1} and r['id'] in R:R[r['id']]['stage']=[[p['x'],p['y']] for p in r['stage']]
A=243.2196058257023; E=400.0
# Coordinates are actual Stage1 global reference: x right, t south.
# Preserve four roadway source axes, not a fictional single boulevard.
IDs=dict(en='258312743936',wn='1363121982464',es='222115135488',ws='258312744960',east='188392946688',west='88256724992',middle='191038894080',
         eastnwalk='1411319311360',eastcross='1411319308288',easts='1411319312384',wests='1456583255040',westcross='1456583256064',service='1012343452672')
def sample(lo,hi,step=.4):
 return np.linspace(lo,hi,max(2,int(math.ceil((hi-lo)/step))+1))
def mix(a,b,u):return a+(b-a)*u
def ss(a,b,v):
 u=max(0,min(1,(v-a)/(b-a)));return u*u*(3-2*u)
def route(ident):
 a=np.array(R[ident]['stage'],float)
 return a
def fnt(ident):
 p=route(ident);p=p[p[:,1].argsort()];return PchipInterpolator(p[:,1],p[:,0],extrapolate=True)
def fnx(ident):
 p=route(ident);p=p[p[:,0].argsort()];return PchipInterpolator(p[:,0],p[:,1],extrapolate=True)
EF=fnt(IDs['en']); ES=fnt(IDs['es']); WF=fnt(IDs['wn']); WS=fnt(IDs['ws'])
EB=268.112896245;WB=277.617025688
# Cubic Hermite transition at the two original source nodes; hold exact axes
# outside the small join interval. Retain the r4.2 horizontal socket.
def join(f,g,b,t):
 if t<=b-5:return float(f(t))
 if t>=b+5:return float(g(t))
 return mix(float(f(t)),float(g(t)),ss(b-5,b+5,t))
def center(s,t):
 f,g,b=(EF,ES,EB) if s==1 else (WF,WS,WB)
 value=join(f,g,b,t)
 seam=7.59395 if s==1 else -7.49778
 value=mix(seam,value,ss(A,A+5,t))
 if s==1:
  # Keep a safe narrow boarding strip beside the actual outer rail; taper the
  # measured 9m carriageway locally and return to exact OSM line.
  tx=float(np.interp(t,[271.7313,314.2436,574.9557],[1.836083,3.807674,5.004809]))
  value+=max(0,tx+.762+1.18-(value-4.5))*ss(302,314,t)*(1-ss(359,372,t))
 return value
# Width close to original 9m; local approach additional width is visual estimate
# at intersection only, and original inner tram reservation remains intact.
def widening(s,t):
 # Western approach has an observed third short turning row near intersection,
 # not a third lane through the entire boulevard.
 return 1.5*ss(A,A+6,t)*(1-ss(279,292,t)) if s==-1 else 0
def inner(s,t):return center(s,t)-s*4.5
def outer(s,t):return center(s,t)+s*(4.5+widening(s,t))
# Exact perpendicular end cross sections to meet the unchanged Unity strip.
# stage1 has squared end; the new southern ends follow each actual source axis.
def tangent_t(s,t):
 dt=.01;return (center(s,t+dt)-center(s,t-dt))/(2*dt)
def point(s,t,off):
 # Off = horizontal lateral offset from lane centre; transition to normal at southern seam.
 d=tangent_t(s,t); u=ss(E-8,E,t)
 return (center(s,t)+off/math.sqrt(1+d*d*u*u),t-off*d*u/math.sqrt(1+d*d*u*u))
def rib(s,ta,tb,off0,off1):
 ts=sample(ta,tb)
 l=[point(s,t,off0(t))for t in ts];r=[point(s,t,off1(t))for t in ts]
 return Polygon(l+r[::-1]).buffer(0)
main={s:rib(s,A,E,lambda t,s=s:-s*4.5,lambda t,s=s:s*(4.5+widening(s,t))) for s in (-1,1)}
mid=Polygon([(inner(-1,t),t)for t in sample(A,E)]+[(inner(1,t),t)for t in sample(A,E)[::-1]]).buffer(0)
# Georeferenced side-street axes and cut sockets, not square lanes through each other.
XE=55.;XW=-43.
eastFn=fnx(IDs['east']);westFn=fnx(IDs['west']); servicePts=route(IDs['service']); svc=servicePts[servicePts[:,1]<285];svc=svc[svc[:,0].argsort()];serviceFn=PchipInterpolator(svc[:,0],svc[:,1],extrapolate=True)
def curve_x(fn,lo,hi):return np.array([(x,float(fn(x)))for x in sample(lo,hi,.45)])
def path_poly(points,widths):
 points=np.asarray(points,float);d=np.gradient(points,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]
 n=np.column_stack([-d[:,1],d[:,0]])
 w=np.asarray(widths,float);w=np.full(len(points),w)if w.ndim==0 else w
 a=points+n*w[:,None];b=points-n*w[:,None];return Polygon(np.vstack([a,b[::-1]])).buffer(0)
westpts=curve_x(westFn,XW,-7.58668751)
eastpts=curve_x(eastFn,7.61933901,XE)
# OSM north carriageway width 7; panorama shows 3 short lanes near approach.
# Smooth expansion to 10.1m at the junction, original width returned at socket.
ew=[3.5+1.55*(1-ss(40,XE,x))for x,t in eastpts]
eastd=np.gradient(eastpts,axis=0);eastd/=np.linalg.norm(eastd,axis=1)[:,None]
eastN=np.column_stack([-eastd[:,1],eastd[:,0]])
eastpoly=Polygon(np.vstack([eastpts+eastN*3.5,(eastpts-eastN*np.asarray([3.5+3.1*(1-ss(39,XE,x))for x,t in eastpts])[:,None])[::-1]])).buffer(0)
westpoly=path_poly(westpts,3.5)
# South-east carriageway: actual observed opposite lane beside two tram tracks,
# adjacent local service axis starts at x≈47.68,t281.03. Include only approach and
# exact join to that axis; longer boulevard requires separate survey.
serviceCut=XE
spts=np.array([(x,mix(280.9,float(serviceFn(max(47.68244,x))),ss(24,46,x)))for x in sample(7.7,serviceCut,.4)])
sw=[mix(2.7,1.75,ss(39,serviceCut,x)) for x,t in spts]
southeast=unary_union([path_poly(spts,sw),path_poly(np.asarray([(47.68244,281.03),(47.700,283.0),(47.720,285.0)]),1.75)]).buffer(0)
crossmid=LineString(route(IDs['middle'])).buffer(3.5,cap_style='flat',join_style='round')
# Enlarged central crossing footprint where switch rails are flush in asphalt.
# Leaves median islands north of t255 and south of t293.
crosscore=mid.intersection(box(-20,257,25,291.5))
raw=unary_union([main[-1],main[1],westpoly,eastpoly,southeast,crossmid,crosscore])
# Morphological closing rounds only the intersecting inner road corners, with
# taper-free separate cut sides kept bit-identical outside the junction.
junctionWindow=box(-38,251,30,298)
rounded=raw.buffer(5.2,quad_segs=15).buffer(-5.2,quad_segs=15)
road=unary_union([raw.difference(junctionWindow),rounded.intersection(junctionWindow)]).buffer(0)
# Central east branch separate ballast is made from the actual spur axis.
spur_south=lambda x:276.254+(273.858-276.254)/(140.451-32.066)*(x-32.066)
spur_north=lambda x:spur_south(x)-3.30
# Asphalt surfaces between rail branches in junction; outside x33,
# keep the real separate tram bed between paired carriageways.
branch_t=np.array([(x,spur_south(x))for x in sample(21,XE,.4)])
branchBed=path_poly(branch_t,1.50)
branchIsland=branchBed.intersection(box(34,250,XE+1,289)).difference(road)
road=unary_union([road,path_poly(branch_t[branch_t[:,0]<=34.2],1.55)]).buffer(0)
# Outer corridor envelope including median and branch bed, to avoid curbs in
# the paved central switching area. Limit curbs to actual outer boundaries.
envelope=unary_union([road,mid,branchBed]).buffer(0)
# Curb+sidewalk bands, separately tessellated: geometry union/difference means
# overlapping transparent layers/terrain slits never occur.
# Keep seam ends open (no transverse curb at the stage cut).
scope=box(XW-1,A,XE+1,E)
# Outer grade variables; walkway at end joins both exact raw OSM paths.
walkfE=fnt(IDs['easts']);walkfW=fnt(IDs['wests']);walknE=fnt(IDs['eastnwalk'])
def verge(s,t):
 # North starts with exact old 2.2m; blend into rounded sidewalk approach.
 if t<257:return 2.2*(1-ss(A+3,255,t))
 # Corner pavement up to stop platforms, later green verge separates path.
 if t<302:return 0
 rawx=float(walkfE(t) if s==1 else walkfW(t))
 return max(0,abs(rawx-outer(s,t))-1.4)*ss(300,314,t)
def widwalk(s,t):
 old=2.7 if s==1 else 3.2
 return mix(mix(old,2.65,ss(A,A+10,t)),1.8,ss(E-12,E,t))
def outer_edge(s,t):
 return outer(s,t)
# road edge curb outside, then near-corner contiguous sidewalk.  Clip against
# all arms and median rather than making separate crossing ribbons.
curb=envelope.buffer(.18,quad_segs=12).difference(envelope).intersection(scope)
# Remove short end-cap sections; main r4.2 join remains unaltered.
# At branch sockets no transverse curb, and south/north ends square.
curb=curb.difference(box(XW-.45,260,XW+.4,295)).difference(box(XE-.35,254,XE+.8,292))
# Curb ramp openings occur at verified crossing locations; surface lowered
# smoothly, not a curb discontinuity. In exact source coordinates.
cornerWindow=box(-80,255,90,302)
cornerWalk=envelope.buffer(2.85,quad_segs=14).difference(envelope.buffer(.18,quad_segs=12)).intersection(cornerWindow).intersection(scope)
# Outside-corridor ribbons, using original path targets and smooth polynomial blends.
walks=[];verges=[]
for s in (-1,1):
 ts=sample(A,E,.40)
 start=[];end=[];vg0=[];vg1=[]
 for t in ts:
  # Offset from road edge; continuity from r4.2 to real side paths.
  v=verge(s,t);w=widwalk(s,t); c=outer(s,t)+s*.18
  if t>302:
   rawx=float(walkfE(t) if s==1 else walkfW(t))
   via=rawx-s*w/2
   xp=mix(c,via,ss(302,320,t))
  elif s==1 and A<t<261:
   # Observed east sidewalk curves outward to the branch zebra at x≈26.84.
   target=float(walknE(t))-w/2
   xp=mix(c+s*v,target,ss(A+4,259,t))
  else:xp=c+s*v
  if s*(xp-c)<0:xp=c
  vg0.append((c,t));vg1.append((xp,t));start.append((xp,t));end.append((xp+s*w,t))
 walks.append(Polygon(start+end[::-1]).buffer(0))
 verges.append(Polygon(vg0+vg1[::-1]).buffer(0))
# East and west crosswalk landings meet in clear approach areas, without a
# high retaining curb or a lawn gap. Horizontal piece matches sidewalk.
# Explicit raw footpath network is visible as real continuation outside stage.
for ident in (IDs['eastnwalk'],IDs['easts'],IDs['wests'],IDs['westcross'],IDs['eastcross']):
 p=LineString(route(ident)).intersection(box(-44,A+6 if ident==IDs['eastnwalk'] else A,56,E))
 # Outside asphalt only; crossing paint provides the walk across the roads.
 walks.append(p.buffer(.9,cap_style='flat',join_style='round'))
weststop=Polygon([(outer(-1,t)-.18,t) for t in sample(327,380,.45)]+[(mix(float(walkfW(t))+1.0,outer(-1,t)-.18,min(1,max(0,1-ss(327,333,t)+ss(374,380,t)))),t)for t in sample(327,380,.45)[::-1]]).buffer(0)
adjacent=[]
for s in (-1,1):
 ts=sample(E-12,E,.4)
 adjacent.append(Polygon([(outer(s,t)+s*.18,t)for t in ts]+[(outer(s,t)+s*(.18+1.52*ss(E-12,E-4,t)),t)for t in ts[::-1]]).buffer(0))
walk=unary_union([cornerWalk,*walks,weststop,*adjacent]).difference(envelope).difference(curb).intersection(scope).buffer(0)
# Blunt tiny concave seams on sidewalk paths around curb returns; exact stage
# ends untouched. Remove only pinched/sliver corners, not pedestrian links.
ww=box(-40,251,45,296)
wround=walk.buffer(.9,quad_segs=8).buffer(-.9,quad_segs=8)
walk=unary_union([walk.difference(ww),wround.intersection(ww)]).difference(envelope).difference(curb).intersection(scope).buffer(0)
grass=unary_union(verges).difference(envelope).difference(curb).difference(walk).intersection(scope).buffer(0)
# Surface heights: tie to r4.2 (.19 walk,.21 east/.19 west curb, verge .185/.17),
# smoothly depress curb and walkway at verified zebra landings.
def dist_to_crossing(x,t):
 ds=[]
 # south main crossing (t≈300), traverses both carriageways; west and east arms
 if abs(x)<25:ds.append(abs(t-300.0))
 if 267<t<291:ds.append(abs(x+23.0))
 if 251<t<287:ds.append(abs(x-27.0))
 return min(ds or [100.])
def wh(x,t):
 h=mix(.095,.19,ss(1.7,4.0,dist_to_crossing(x,t)))
 s=1 if x>0 else -1
 # Adjacent walk meets the legacy raised strip; separate OSM sidewalk joins
 # its actual level .04. Both fade gently through the final six metres.
 target=.14 if abs(x-outer(s,t))<2.1 else .04
 h=mix(h,target,ss(E-7,E,t))
 return mix(h,.035,max(ss(XE-6,XE,x),ss(-XW-6,-XW,-x)))
def ch(x,t):
 neutral=.21 if x>0 else mix(.19,.21,ss(A,A+8,t))
 return mix(mix(.088,neutral,ss(1.7,4.0,dist_to_crossing(x,t))),.18,ss(E-7,E,t))
def gh(x,t):return mix(.185 if x>0 else .17,.006,ss(E-7,E,t))
# Median pavement only outside the switch asphalt. Preserve stage1 open jointed
# concrete bed; no new planted vegetation. Old rail foundation outside stage end.
median=mid.difference(road).buffer(0)
branch=branchBed.difference(road).buffer(0)
# Batches shared by geometry + author objects. Every horizontal triangle oriented
# up (x,t->Blender x,-t), exported handedness corrected later.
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
# One non-overlapping road union, group as "road_surface" for nearest exact
# source editor mapping. All original IDs stay in Roads.
geom('road_surface','Road',road,.075,True,True,3.0)
geom('corner_curb','CurbRose',curb,ch,True,True,2.0)
vertical('curb_faces','CurbRose',curb,.075,ch,True)
geom('walkway','Walk',walk,wh,True,True,2.0)
geom('outer_verge','Grass',grass,gh,True,True,2.0)
# Foundation collision remains continuous. Individual authored concrete paving
# stones sit just above the grass-colored grout, not disconnected colliders.
geom('median_foundation','Grass',median,.052,True,True,4)
for t in sample(A,E,.92)[:-1]:
 for x in np.arange(-3.5,8,.64):
  tile=median.intersection(box(x+.012,t+.014,x+.628,t+.902))
  geom('median_tiles','Pavers' if int(x+t)%5 else 'Bed',tile,.068)
if not branch.is_empty:
 geom('east_tram_ballast','Gravel',branch,.092,True,True,2)
# Marker patches: flush meshes only (don't cast dark shadow edges).
def paint(n,g,m='Paint',height=.0795):
 geom(n,m,g.intersection(road),height)
# Four lanes through boulevard. Short extra west row only at approach.
# Empty intersection; markings stop before the actual cross-traffic throat.
for s in (-1,1):
 for lo,hi in ((A+3,251),(307,E)):
  for a in range(int(lo)+2,int(hi)-1,9):
   t0=max(lo,a);t1=min(hi,a+3)
   line=LineString([point(s,t,0)for t in sample(t0,t1,.5)])
   paint('lane_dash',line.buffer(.0675,cap_style='flat'))
  for side in (-1,1):
   line=LineString([point(s,t,side*(4.5-.22))for t in sample(lo,hi,.45)])
   paint('edge_paint',line.buffer(.055,cap_style='flat'))
# west local short extra approach row, taper based on verified visual evidence
line=LineString([(outer(-1,t)+3.0,t)for t in sample(A+4,250,.4)])
paint('approach_row',line.buffer(.055,cap_style='flat'))
# stop line before west+east cross junction, no unsupported northern zebra
for s,t in ((-1,248.3),(1,291.0)):
 g=rib(s,t-.21,t+.21,lambda u:-s*4.5,lambda u:s*(4.5+widening(s,u)))
 paint('stop_line',g)
# Southern zebra on both roadways: white markings do not paint over reservation.
for s in (-1,1):
 lo=min(inner(s,300),outer(s,300));hi=max(inner(s,300),outer(s,300))
 for x in np.arange(lo+.2,hi-.18,.95):
  paint('south_zebra',box(x,298.2+(1.6 if s==1 else -1.6),min(x+.46,hi-.1),301.8+(1.6 if s==1 else -1.6)))
# Western and eastern arm zebra exactly at the confirmed source footpaths.
for x0,x1,tf in [(-24.6,-21.4,westFn),(26.0,29.4,eastFn)]:
 cx=(x0+x1)/2;tc=float(tf(cx))
 for t in np.arange(tc-5.0,tc+5.0,.95):paint('side_zebra',box(x0,t,x1,t+.46))
# North side of the eastern branch: three observed rows in the approach,
# comprising two westbound and one eastbound on the single auto carriageway.
for off in (-.6,2.5):
 pts=[(x,float(eastFn(x))-off)for x in sample(32,43,.4)]
 paint('east_approach_lines',LineString(pts).buffer(.055,cap_style='flat'))
# No independent zebra is asserted across the parking service approach.

# Export precise source-based geometry and layout for Blender.
meta={'A':A,'E':E,'XW':XW,'XE':XE,'ids':IDs,'origin':S['origin'],'forward':S['forward'],'right':S['right'],
      'areas':{k:float(v.area)for k,v in [('road',road),('walk',walk),('curb',curb),('grass',grass),('median',median),('branch',branch)]},
      'overlap':{k:float(a.intersection(b).area)for k,a,b in [('road_walk',road,walk),('road_curb',road,curb),('road_grass',road,grass),('walk_grass',walk,grass),('curb_walk',curb,walk)]}}
# additional rail and street detail appended below.
# Rail paths: exact OSM straight axes and verified T junction. Four curved
# track connectors share two physical branch axes, not a fictional west spur.
def trackaxis(k,t):
 src=([-56.601214,273.394934,312.13437,574.879536],[-3.072278,-.836441,.471245,1.266182]) if k==0 else ([-48.547697,271.731278,314.243564,574.955727],[1.156549,1.836083,3.807674,5.004809])
 # individual source segments exact outside switch curves; C1 smoothing around
 # source knots within 4m. Start anchored to r4.2 track centers.
 v=np.interp(t,*src)
 return mix((-1.0408888 if k==0 else 1.7755898),v,ss(A,A+5,t))
def bez(p0,p1,p2,p3,n=78):
 p=np.array([p0,p1,p2,p3]);return [(1-u)**3*p[0]+3*(1-u)**2*u*p[1]+3*(1-u)*u*u*p[2]+u**3*p[3] for u in np.linspace(0,1,n)]
straight=[np.array([(trackaxis(k,t),t)for t in sample(A,E,.32)])for k in (0,1)]
# Four switch paths, tangent to main and branch, smooth radius transitions.
# OSM spur gives south branch point, paired north inferred from panorama.
# x=30.5 is the observed merge area; by x=35 both are parallel.
arcs=[]
xend=31.5; tend=spur_south(xend)
# Two distinct curves join the single branch. Actual switch details in panorama
# establish this topology, but exact curve control points are estimated.
k=1
t0=251.5;x0=trackaxis(k,t0)
arcs.append(np.array(bez((x0,t0),(x0+.2,t0+18.0),(18.0,tend+.30),(xend,tend))))
t0=294.5;x0=trackaxis(k,t0)
arcs.append(np.array(bez((x0,t0),(x0-.12,t0-15.0),(18.0,tend+.30),(xend,tend))))
branches=[np.array([(x,spur_south(x))for x in sample(31.5,XE,.3)])]
def offsetpts(path,offset):
 p=np.asarray(path,float);d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
 return p+np.column_stack([-d[:,1],d[:,0]])*offset
rails=[];grooves=[]
for path in straight+arcs+branches:
 for side in (-1,1):
  rr=offsetpts(path,side*.762)
  rails.append(path_poly(rr,.033))
  grooves.append(path_poly(rr,.10))
# railheads/embedded grooves welded at crossing. Flatter inside roadway, stage1
# matches .104; source r3 at end .105. Continuous groove surface, no overlaid
# asphalt collision strips. In exported triangles height varies only by region.
rail=unary_union(rails).buffer(0);groove=unary_union(grooves).buffer(0)
def rh(x,t):
 if road.covers(Point(x,t)):
  return .0815 if dist_to_crossing(x,t)>0 else .0815
 return .104+(.001*ss(E-4,E,t))
def grh(x,t):return .077 if road.covers(Point(x,t)) else .074
geom('tram_grooves','Groove',groove,grh,False,False,1.4)
geom('tram_rails','Rail',rail,rh,False,False,1.0)
# Detailed raised branch bed and side curbs; near x34 ramp begins after zebra.
branchC=branchBed.buffer(.14,quad_segs=8).difference(branchBed).difference(road).intersection(box(35,251,XE,289))
geom('east_branch_curb','Curb',branchC,lambda x,t:mix(.075,.17,ss(35,38,x)),True,True)
vertical('east_branch_curb_faces','Curb',branchC,.075,lambda x,t:mix(.075,.17,ss(35,38,x)),True)
# Platforms south of zebrа: leave suitable boarding clearances.  Their precise
# ends derived from follow-up panorama; if no exact length, bounded placement.
# Draw a preview plan (actual mesh polygons) for early spatial QA.
assert road.bounds[1]>A-.02 and road.bounds[3]<E+.25
assert road.area<4350, f'Unexpectedly enlarged asphalt {road.area}'
meta['rail_bounds']=list(rail.bounds)
meta['rail_routes']=[p.tolist() for p in straight+arcs+branches]
meta['geometry_outline']={k:g.wkt for k,g in [('road',road),('walk',walk),('curb',curb),('grass',grass),('median',median),('branch',branch),('rail',rail),('groove',groove)]}
# Save both batched geometry and audit metadata.
def save():
 (W/'junction_geometry.json').write_text(json.dumps({'meta':meta,'groups':[{'name':k[0],'material':k[1],'solid':k[2],'road':k[3],'vertices':v,'faces':f} for k,(v,f) in B.items()]},separators=(',',':')))
 (W/'junction_meta.json').write_text(json.dumps(meta,indent=2))
 print('areas',meta['areas'],'overlap',meta['overlap'],'groups',len(B))
# ------ Independently observed street hardware ------
# Mesh primitives are grouped by instanced family and material. Actual model,
# no decal textures from panoramas. Polygon surface colliders and hardware
# colliders separated. No invented cars/trees/houses.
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
# Choose poles only on real outside curb landings, not in road or crossing.
for x,t,a in [(-16.5,267.0,0),(-18.5,288.8,math.pi/2),(17.0,257.0,math.pi/2),(20.3,287.0,math.pi/2),
              (-13.9,303.3,0),(17.2,305.6,0)]:
 if not road.buffer(.24).contains(Point(x,t)):
  signal(x,t,a)
  xx,tt=rotate_offset(x,t,.65,0,a)
  if not road.buffer(.12).contains(Point(xx,tt)):crossing_sign(xx,tt,a)
# Zebra sign positions independent of heads on side arms, yellow framed.
for x,t,a in [(-24.4,273.3,math.pi/2),(-24.4,283.0,math.pi/2),(29.2,260.7,math.pi/2),(29.1,272.6,math.pi/2),
              (-12.7,296.0,0),(17.0,301,0)]:
 if not road.buffer(.18).contains(Point(x,t)):crossing_sign(x,t,a)
# Grey X/diamond pedestrian fence. Short independent runs, with openings at
# each zebra, never a long obstruction or fences across walking ramps.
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
# All follow the actual outer rim, including curved corner returns.
# Sample exterior near corners and skip crossing openings automatically.
for p in (list(envelope.geoms) if hasattr(envelope,'geoms')else [envelope]):
 if p.geom_type!='Polygon':continue
 rr=LineString(p.exterior.coords);dist=np.linspace(0,rr.length,max(2,int(rr.length/1.65)))
 pts=[]
 for d in dist:
  q=np.array(rr.interpolate(d).coords[0]);ne=np.array(rr.interpolate(min(rr.length,d+.12)).coords[0])-np.array(rr.interpolate(max(0,d-.12)).coords[0])
  if np.linalg.norm(ne)<1e-8:pts.append(q);continue
  ne/=np.linalg.norm(ne);norm=np.array([-ne[1],ne[0]])
  cand=q+norm*.65
  if envelope.contains(Point(*cand)):cand=q-norm*.65
  pts.append(cand)
 for a,b in zip(pts,pts[1:]):
  x,t=(a+b)/2
  if 250<t<294 and abs(x)<32 and abs(x)>11 and np.linalg.norm(a-b)<2.2:
   fencepath('pedestrian_X_fence',[a,b])
# X railing beside eastern tram branch, only confirmed separated track bed.
fence_segment('branch_X_fence',(36,spur_south(36)+1.85),(53,spur_south(53)+1.85))
# W-profile protective tram-platform rails with contrasting road face
# and uniform graphite reverse face. Leave actual low stone boarding strip.
def platform_barrier(s,a,b):
 n='tram_platform_barrier'
 ts=sample(a,b,.72)
 def curbX(t):return inner(s,t)-s*.19
 # Two ridges and central groove, all thin sheet-like surfaces, not solid cubes.
 prof=[(.55,0),(.62,.085),(.72,.02),(.80,.085),(.87,0)]
 for i,(u,v) in enumerate(zip(ts,ts[1:])):
  x0=curbX(u);x1=curbX(v)
  for (h0,d0),(h1,d1) in zip(prof,prof[1:]):
   q=[(x0-s*d0,-u,h0),(x1-s*d0,-v,h0),(x1-s*d1,-v,h1),(x0-s*d1,-u,h1)]
   face(n,'White' if int((u-a)/2.0)%2==0 else 'Dark',q)
   q2=[(p[0]-s*.025,p[1],p[2])for p in q[::-1]];face(n,'Dark',q2)
 for t in sample(a,b,1.9):bx(n,'Steel',curbX(t)-s*.10,t,.48,.075,.09,.77,solid=True)
 # low curb sets actual platform boundary, not a 0.5m high platform.
 path=np.array([(curbX(t),t)for t in ts]);g=path_poly(path,.075).difference(road)
 geom('boarding_edge','CurbRose',g,.15,True)
# Stagger the two boarding edges without moving either track, sign or crossing.
platform_barrier(-1,305.8,331.0);platform_barrier(1,334.0,360.5)
# Directional obstacle panel and stop sign near median tip/rear.
def obstacle(s,t,heading):
 x=inner(s,t)-s*.18;n='median_tip_sign'
 rod(n,'Steel',xypt(x,t,.13),xypt(x,t,1.8),.035,facets=8)
 bx(n,'White',x,t,.68,.37,.075,.98)
 for h in (.35,.60,.85,1.10):
  # red diagonal stripes on near face
  q=[(x-.17,-t-.042,h-.08),(x+.17,-t-.042,h+.08),(x+.17,-t-.044,h+.18),(x-.17,-t-.044,h+.02)]
  face(n,'SignRed',q);face(n,'SignRed',q[::-1])
 disk(n,'SignBlue',x,t-.05,1.64,.27)
 for dy in (-1,1):
  Y=-t+dy*.066
  end=(x+s*.115,Y,1.53);start=(x-s*.10,Y,1.80)
  rod(n,'White',start,end,.034,facets=6)
  pp=[(x+s*.16,Y,1.48),(x+s*.11,Y,1.68),(x-s*.03,Y,1.51)]
  face(n,'White',pp);face(n,'White',pp[::-1])
def bus_sign(x,t):
 n='bus_stop_sign'
 rod(n,'Steel',xypt(x,t,.17),xypt(x,t,3.03),.035,facets=9)
 bx(n,'SignBlue',x,t,2.7,.64,.065,.66)
 for d in (-1,1):
  tt=t+d*.048
  bx(n,'White',x,tt,2.7,.45,.02,.47)
  bx(n,'Dark',x,tt+d*.015,2.72,.32,.021,.23)
  for dx in (-.09,.09):bx(n,'Dark',x+dx,tt+d*.015,2.56,.078,.021,.078)
obstacle(-1,305.8,1);obstacle(1,360.5,-1)
bus_sign(inner(1,359)-.38,359);bus_sign(inner(-1,309)+.38,309)
# West ordinary bus stop, observed small rectangular pavilion with flat roof.
tb=354.;xb=outer(-1,tb)-1.35
n='west_bus_shelter'
for t in (tb-2.15,tb+2.15):
 for x in (xb-.72,xb+.72):rod(n,'Steel',xypt(x,t,.19),xypt(x,t,2.48),.048,facets=10,solid=True)
bx(n,'Dark',xb,tb,2.52,1.82,4.75,.15)
for i in range(7):bx(n,'Panel',xb-.73,tb-1.89+i*.63,1.39,.06,.60,2.04)
for t in (tb-2.1,tb+2.1):bx(n,'Glass',xb,t,1.43,1.31,.045,1.98)
for i in range(4):bx(n,'Wood',xb-.54+i*.12,tb,.64,.105,4.0,.07)
for t in (tb-1.5,tb+1.5):bx(n,'Steel',xb-.35,t,.40,.48,.06,.47)
bus_sign(outer(-1,370.5)-.62,370.5)
zz=[(outer(-1,t)+(.65 if i%2==0 else 1.65),t)for i,t in enumerate(sample(331,374,1.42))]
paint('bus_stop_zigzag',LineString(zz).buffer(.07,cap_style='flat',join_style='mitre'),'Yellow')
# Lamps and tram support; wire routing uses exact sampled rails & fork paths.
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
for t in (252,290,324,367,391):
 for s in (-1,1):
  x=outer(s,t)+s*.65
  if not road.buffer(.2).contains(Point(x,t)):lamp(x,t)
for t in (253.5,288,315,346,378,397):
 left=outer(-1,t)-.86;right=outer(1,t)+.86
 while road.buffer(.28).contains(Point(left,t)):left-=.25
 while road.buffer(.28).contains(Point(right,t)):right+=.25
 for x in (left,right):
  rod('contact_supports','Steel',xypt(x,t,.19),xypt(x,t,6.45),.072,.042,facets=10)
 rod('traction_spans','Dark',xypt(left,t,6.4),xypt(right,t,6.4),.017,facets=6)
 for k in (0,1):
  x=trackaxis(k,t);rod('traction_spans','Dark',xypt(x,t,6.4),xypt(x,t,5.8),.012,facets=6)
for path in straight+arcs+branches:
 # x/t from actual rails. Join branch wire at switch, no unsupported pole in road.
 line3('contact_wire','Dark',[xypt(x,t,5.8)for x,t in path[::3].tolist()+[path[-1].tolist()]],.016)
for x in (25,43,54):
 t1=float(eastFn(x))-5.0;t2=spur_south(x)+5.0
 while road.buffer(.28).contains(Point(x,t1)):t1-=.25
 while road.buffer(.28).contains(Point(x,t2)):t2+=.25
 for t in (t1,t2):
  rod('branch_contact_support','Steel',xypt(x,t,.18),xypt(x,t,6.45),.095,.055,facets=10)
 rod('branch_contact_span','Dark',xypt(x,t1,6.4),xypt(x,t2,6.4),.018,facets=7)
 for t in (spur_south(x),):rod('branch_contact_span','Dark',xypt(x,t,6.4),xypt(x,t,5.8),.012,facets=7)
save()
