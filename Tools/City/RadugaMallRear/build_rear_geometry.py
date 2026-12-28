"""Reconstructed exterior terrain & playable parking layout. Metres in exact mall-local XY (Blender Z height; Unity x,z).
Photographic observations inform shapes; geometry is original. Gameplay interior markings are an estimate, not a measured floor plan."""
from pathlib import Path
import json, math, random
import numpy as np
from shapely import constrained_delaunay_triangles, make_valid,wkt
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon, MultiLineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union as union
from scipy.interpolate import PchipInterpolator
W=Path(__file__).parent
J=json.loads((W/'rear_reference.json').read_text());R=J['roads'];cuts=J['cuts']
M=wkt.loads(J['mallWkt']); protected=union([Polygon(h['ring']).buffer(.08)for h in J['houses']]+[wkt.loads(J['protectedWkt'])]);outside=box(-100,28,150,146).difference(M).difference(protected)
def poly(a):return Polygon(a).buffer(0)
def clean(a):return make_valid(a).buffer(0)
def rounded(a,r=1.1):return clean(a.buffer(-r,quad_segs=12).buffer(r,quad_segs=12))
def lines(geo):
 if geo.geom_type=='LineString':yield geo
 elif hasattr(geo,'geoms'):
  for part in geo.geoms:yield from lines(part)
def polys(geo):
 if geo.geom_type=='Polygon':yield geo
 elif hasattr(geo,'geoms'):
  for part in geo.geoms:yield from polys(part)
def ss(a,b,v):q=min(1.,max(0.,(v-a)/(b-a)));return q*q*(3.-2*q)
def lerp(a,b,u):return a+(b-a)*u
def seg(a,b,d=.6):return np.linspace(a,b,max(2,math.ceil(abs(b-a)/d)+1))
def path(pts,width):
 return LineString(pts).buffer(width/2,quad_segs=12,cap_style='flat',join_style='round')
def clip_axis(rid):
 a,b,c,d=cuts[rid]; g=LineString(R[rid]['local']).intersection(box(a,c,b,d))
 return list(lines(g))
def axis_strip(rid,width,fade=None,step=.5):
 parts=[]
 for g in clip_axis(rid):
  L=g.length
  lengths=sorted(set([0.,L,*[float(g.project(Point(p))) for p in g.coords],*seg(0,L,step)]))
  left=[];right=[]
  for d in lengths:
   q=np.array(g.interpolate(d).coords[0])
   dv=np.array(g.interpolate(min(L,d+.10)).coords[0])-np.array(g.interpolate(max(0,d-.10)).coords[0]); n=np.array([-dv[1],dv[0]])/np.linalg.norm(dv)
   w=width(q[0],q[1])if callable(width)else width
   left.append(tuple(q+n*w*.5));right.append(tuple(q-n*w*.5))
  parts.append(poly(left+right[::-1]))
 return clean(union(parts))
# Northern service side. The first island straddles the shared front plane,
# so the asphalt/curb/walk edges at z=28 match the front stage exactly.
zs=seg(28,129,0.5)
def edge_out(z):return lerp(-67.,-68.9,ss(28,44,z))+.3*ss(109,120,z)
def edge_in(z):return lerp(-58.5,-54.90,ss(84,91,z))
# Sidewalk and two real long lawn islands terminate at the actual garage apron.
north_band=poly([(edge_out(z),z)for z in zs]+[(edge_in(z),z)for z in zs[::-1]])
# At the first island preserve the exact socket (x[-61,-58.5]) then round the far end.
firstIsland=rounded(box(-61.0,26.,-58.5,31.2),.95).intersection(box(-999,28,999,999))
# Building-side island two broadens subtly at its middle then rounds at the end.
northIsland2=rounded(poly([(-61.0,46.6),(-58.5,46.6),(-58.5,90.8),(-60.5,92.4),(-62.25,87.6),(-62.2,54.0)]),1.2)
north_islands=clean(union([firstIsland,northIsland2])).intersection(outside)
north_walk=poly([(-58.5,28),(-56.15,28),(-56.15,49.5),(-55.47,52.8),(-55.47,88.5),(-58.5,88.5)])
# Door breaks at z31..46 remain traversable; narrow side pavement meets the facade.
north_walk=clean(north_walk.intersection(outside))
# At garage portal and closed gate the pavement is flush and unmarked.
north_apron=rounded(poly([(-68.7,87),(-54.9,87),(-54.9,129),(-61,134.5),(-68.7,127)]),.8)
# Exact raw fork after the white roof ends. Taper to native 3.5m service road by station z=144.
forkL=axis_strip('1203728225280',lambda x,z:lerp(8.0,3.5,ss(135,144,z)))
forkR=axis_strip('1262436093952',lambda x,z:lerp(6.7,3.5,ss(134,144,z)))
# The garage end turns into the L-shaped back service aisle; a 6–8m curb-free
# path and a slightly broader apron provide turnaround without invented stalls.
wrap=path([(-62.6,126.7),(-59.2,131),(-51.5,132.5),(-37.0,132.45),(-20,132.0),(-6,132.0),(7.7,132.0),(11.2,130.3),(12.3,124),(11.7,111),(11.3,98),(11.4,82),(12.0,70),(14.6,65.2)],7.1)
gatecourt=rounded(poly([(.6,129),(.6,101.8),(1.4,98.8),(6.2,98.0),(14.4,101.0),(15.1,120.0),(13.0,134.6),(-.1,134.5)]),1.0)
# At the inside corner, preserve loading doors and an open apron, not a fictional car park.
inner_drive=rounded(poly([(.6,52.0),(8.2,52.0),(25.,52.0),(42.,52.0),(59.9,52.0),(59.9,61.8),(90.7,63.5),(97.9,64.0),(102.0,68.6),(95.0,70.0),(60.7,70.0),(28.,69.4),(17.2,68.9),(15.1,77.0),(15.0,100.8),(.6,100.8)]),1.1)
# Continuous thin apron along garage wall and rear loading frontage.
loading_walk=poly([(.6,51.0),(60.43,51.0),(60.43,63.5),(90.7,63.5),(90.7,32.5),(107.0,32.5),(108.3,32.5),(108.3,35.6),(94.6,35.6),(94.6,65.7),(61.6,65.7),(61.6,53.35),(1.7,53.35),(1.7,129.0),(.6,129.0)])
# The sunken-looking service/loading strip exists in aerial images; only superficial
# textured strip/seams are authored, not an unverified excavation or new structure.
# Southern side road and existing, visibly unmarked parking pocket; taper to base.
south_line=axis_strip('191038895104',lambda x,z:lerp(6.0,9.0,ss(28,42,z))*(1-ss(60,70,z))+3.5*ss(60,70,z))
# Make the shared z=28 seam exactly [129.2,135.2] even though the road axis is a few cm off.
south_socket=poly([(129.2,28),(135.2,28),(135.2,30),(129.2,30)])
south_parking_socket=poly([(114.4,28),(129.2,28),(129.2,34.4),(113.9,34.4),(114.4,31.0)])
south_line=clean(union([south_line.difference(box(-999,27.5,999,30)),south_socket]))
south_apron=rounded(poly([(128.4,29.3),(135.6,37.5),(137.2,55.0),(134.0,63.8),(130.9,68.5),(122.0,68.0),(112.,63.2),(106.0,53.5),(100.2,44.1),(97.8,40.5),(109.8,35.4),(111.1,29.8)]),1.8)
sDrive=axis_strip('1602923641856',lambda x,z:lerp(7.6,6.6,ss(110,132,x)))
# Protect photographic plaza (separate neighbor space) but connect its walks.
plaza=poly([(27.64,70.65),(27.90,118.81),(64.02,118.38),(64.23,70.10)])
plaza=rounded(plaza,.28).intersection(outside)
# Inner lawn follows observed curved driveway and roughly x14..28; sculpt edging.
inner_green=rounded(poly([(14.9,73.4),(15.5,67.1),(18.4,67.1),(27.65,70.63),(27.9,118.6),(15.0,119.7),(12.8,118.96),(12.8,112.3),(13.3,94.0)]),2.1).intersection(outside)
# Two drive junctions and a safe taper toward existing neighbor street.
base=clean(union([north_band,north_apron,forkL,forkR,wrap,gatecourt,inner_drive,south_line,south_apron,south_parking_socket,sDrive,loading_walk]))
# Preserve the old axis as accessible pedestrian space where it traverses the actual plaza.
# Round concave junctions without changing exact seam edges.
joint=base.buffer(1.05,quad_segs=10).buffer(-1.05,quad_segs=10)
base=clean(union([base,joint.intersection(box(-100,30.2,145,141.8))])).intersection(outside)
# Curb footprints: modular concrete borders around the lawns and raised pavement.
# First island's fixed seam: no transverse end curb at z=28.
def ring_inside(p,w=.18):return p.difference(p.buffer(-w,quad_segs=8))
def ring_out(p,w=.18):return p.buffer(w,quad_segs=8).difference(p)
northCurb=ring_inside(north_islands,.18).difference(north_walk.buffer(.181,quad_segs=8))
northCurb=northCurb.difference(box(-60.82,27.8,-58.5,28.19))
northGrass=north_islands.difference(northCurb)
# Include thin continuous walkway next to facade and rounded verge.
green_border=ring_out(inner_green,.18).intersection(outside).difference(plaza)
# Asphalt is partitioned, not drawn behind other visible surfaces.
fork_green=rounded(poly([(-54.8,136.0),(-50.2,135.2),(-48.7,138.3),(-50.2,143.0),(-54.1,141.8)]),.72).intersection(outside)
# Exact visible triangular separator near entrance-to-rear drive. Do not protrude
# into the unmodified raw branch at either end.
fork_curb=ring_inside(fork_green,.18);fork_grass=fork_green.difference(fork_curb)
south_walk_socket=clean(union([poly([(111.8,28),(114.4,28),(114.4,33.2),(113.4,35.6),(111.6,34.5),(111.8,30)]),path([(113.,34.5),(110.8,35.1),(108.3,34.3)],1.8)])).intersection(outside)
road=clean(base.difference(north_islands).difference(north_walk).difference(inner_green).difference(green_border).difference(plaza).difference(fork_green).difference(south_walk_socket))
# Preserve exact south seam and north asphalt cross-section.
assert road.intersection(LineString([(-100,28.00001),(145,28.00001)])).length>=11.98
# Pedestrian area and connections: rear sidewalk, low-height ramped approaches,
# diagonal path grid and three circular shoulder bays visible in aerial view.
footbase=axis_strip('1494009838592',lambda x,z:lerp(2.2,1.8,ss(137,145,z)))
extension=clean(union([
 path([(41.8,118.8),(41.8,138.5)],2.0),
 path([(29.5,118.65),(29.8,146)],1.9),
 path([(53.6,118.58),(53.6,141.8)],1.7),
 *[path([(29.8,z),(41.8,z+5.0),(53.6,z)],1.25)for z in [121.5,129.5,137.5]],
 *[Point(53.6,z).buffer(2.5,quad_segs=14).intersection(box(53.6,z-3,56.2,z+3))for z in [122.5,131.2,139.5]]
 ])).intersection(outside)
# Two gentle walk connections from original service curb to neighboring public plaza.
approaches=clean(union([path([(21.8,68.8),(28.7,72.0)],2.1),path([(16.2,118.4),(28.3,118.1)],1.9),footbase,extension])).intersection(outside)
approaches=approaches.difference(road).difference(inner_green).difference(green_border)
# Surface material split at facade; no full 3D fake vegetation.
walk=clean(union([north_walk,approaches])).difference(plaza).difference(road).difference(north_islands)
# Narrow pavement remaining outside garage wall, preserving the portal mouths.
walk_south=path([(108.3,29),(108.3,33.8),(98.2,36.1)],1.45).intersection(outside).difference(road)
walk=clean(union([walk,walk_south,south_walk_socket]))
# The two front/rear sockets share exact side curb cross-sections and terminate
# gently as the photographic service apron becomes unkerbed.
northOuter=poly([(edge_out(z),z)for z in seg(28,35,.25)]+[(edge_out(z)-.18*(1-ss(32,35,z)),z)for z in seg(28,35,.25)[::-1]]).intersection(outside)
southWest=poly([(114.22,28),(114.40,28),(114.40,33.2),(114.22,33.2),(114.35,35.6),(114.15,35.6)])
southEast=poly([(135.2,28),(135.38,28),(135.38,30.1),(135.58,32.0),(135.72,34.4),(135.60,34.4),(135.43,32.0),(135.20,30.1)]).difference(road)
southWest=southWest.intersection(walk)
# Trim the walkway and asphalt where the physical stones themselves occupy the strip.
# Original front seam remains exact, with no overlapping faces in this short part.

walk=walk.difference(southWest).difference(northOuter).difference(southEast)
road=road.difference(southWest).difference(northOuter).difference(southEast)

# Ornamental plaza soil beds (eight observed slots + central circular paved detail).
def rect(a,b,c,d):return box(a,b,c,d)
beds=[
 rect(31.3,73.1,39.6,77.0),rect(31.3,80.7,39.6,84.6),
 poly([(31.3,88.2),(39.6,87.8),(39.6,94.4)]),
 poly([(31.3,100.4),(39.6,94.9),(39.6,101.6)]),
 rect(31.3,105.0,39.6,109.0),rect(31.3,112.4,39.6,116.3),
 poly([(47.4,73.5),(51.2,74.9),(51.2,88.4),(47.4,86.9)]),
 poly([(47.4,102.7),(52.2,104.0),(52.2,114),(47.4,112.9)])
]
beds=[rounded(p,.12).intersection(plaza.buffer(-.85))for p in beds]
beds=clean(union(beds));bedCurb=ring_inside(beds,.13);bedSoil=beds.difference(bedCurb)
plaza_walk=plaza.difference(beds)
# Surface height function: slopes at known garage entry portals smoothly continue
# into existing corrected .040 floor. Shared side seam and through-road remain .075.
def ah(x,z):
 north=ss(-57.8,-54.9,x)*ss(91.4,94.0,z)*(1-ss(103.3,106.5,z)) if -58.2<x<-54.87 else 0
 if .599<x<3.8 and 101.0<z<121.2:
  return lerp(.075,.04,(1-ss(.6,3.7,x))*ss(101.,103.0,z)*(1-ss(119.8,121.2,z)))
 return lerp(.075,.04,north)
def wh(x,z):
 if x<-55 and 84<z<=88.51:return lerp(.185,.075,ss(84,88.5,z))
 if 140<z<145:return lerp(.15,.04,ss(140,145,z))
 return .185 if (x<-55 or z<36) else .15
B={}
def face(n,m,ps,solid=False,owner=False):
 k=(n,m,solid,owner);vv,ff=B.setdefault(k,([],[]));i=len(vv)
 vv.extend([tuple(float(v)for v in p)for p in ps]);ff.append(tuple(range(i,i+len(ps))))
def surface(n,m,g,h,solid=False,owner=False,step=0):
 g=clean(g)
 if g.is_empty:return
 if step:
  x0,z0,x1,z1=g.bounds
  for a,b in zip(seg(x0,x1,step),seg(x0,x1,step)[1:]):
   surface(n,m,g.intersection(box(a,z0-.01,b,z1+.01)),h,solid,owner)
  return
 for p in polys(g):
  for tri in constrained_delaunay_triangles(p).geoms:
   if tri.area<1e-8:continue
   ps=list(orient(tri,sign=1).exterior.coords)[:3]
   face(n,m,[(x,z,h(x,z)if callable(h)else h)for x,z in ps],solid,owner)
def sides(n,m,g,h0,h1,solid=False):
 for p in polys(clean(g)):
  p=orient(p,sign=1.)
  for ring in [p.exterior,*p.interiors]:
   for a,b in zip(ring.coords,list(ring.coords)[1:]):
    if np.linalg.norm(np.array(a)-b)<1e-5:continue
    if abs(a[1]-28.)<.00001 and abs(b[1]-28.)<.00001:continue
    def ph(p,h):return (*p,h(*p)if callable(h)else h)
    face(n,m,[ph(a,h0),ph(b,h0),ph(b,h1),ph(a,h1)],solid)
# Grade changes are tessellated in BOTH dimensions at the garage portals,
# while flat carriageway remains lighter. Exact .04 deck thresholds.
grade=clean(union([box(-58.2,91.0,-54.87,107.0),box(.599,100.8,3.8,121.4)])).intersection(road)
surface('rear_asphalt','Road',road.difference(grade),.075,True,True,2.4)
for p in polys(grade):
 x0,z0,x1,z1=p.bounds
 X=seg(x0,x1,.45);Z=seg(z0,z1,.45)
 for a,b in zip(X,X[1:]):
  for c,d in zip(Z,Z[1:]):
   g=p.intersection(box(a,c,b,d))
   if not g.is_empty:surface('rear_asphalt','Road',g,ah,True,True)

surface('sidewalk_facade_pavers','PaversRed',walk.intersection(north_walk),wh,True,True,.85)
surface('sidewalk_continuous','Walk',walk.difference(north_walk),wh,True,True,1.4)
sides('walk_edge','Walk',walk,0.,wh,True)
surface('plaza_concrete_tiles','Plaza',plaza_walk,.15,True,True,1.6)
sides('plaza_outer_edge','Plaza',plaza,0.,.15,True)
# Low edge matches pavement only; accessible openings have no curb crossing.
surface('lawn_islands','Grass',northGrass,lambda x,z:lerp(.177,.18,ss(28,30,z)),True,True,1.2)
surface('courtyard_green','Grass',inner_green,.14,True,True,1.2)
surface('fork_verge','Grass',fork_grass,.14,True,True,1.2)
# Curbstones: 18mm chamfer, 16 mm mortar joints at approximate 1m block spans.
curb=clean(union([northCurb,green_border,bedCurb,fork_curb,northOuter,southWest,southEast]))
def curbH(x,z):return .20 if x < -55 or (x>108 and z<36) else .177
core=curb.buffer(-.016,quad_segs=6)
shoulder=curb.difference(core)
joints=[]
for p in polys(curb):
 for ring in [p.exterior,*p.interiors]:
  ln=LineString(ring.coords);L=ln.length
  if L<.75:continue
  for d in np.arange(.5,L-.15,1.05):
   a=np.array(ln.interpolate(d).coords[0]);t=np.array(ln.interpolate(min(L,d+.04)).coords[0])-np.array(ln.interpolate(max(0,d-.04)).coords[0])
   if np.linalg.norm(t)<1e-6:continue
   n=np.array([-t[1],t[0]])/np.linalg.norm(t)
   joints.append(LineString([a-.22*n,a+.22*n]).buffer(.008,cap_style='flat'))
jointGap=clean(union(joints)).intersection(curb)
def bevel(x,z):return curbH(x,z)-.009*ss(28,29,z)*(1-min(1.,curb.boundary.distance(Point(x,z))/.016))
roseRegion=clean(union([box(-200,-200,-55,200),box(108,20,200,36)]))
for g,H in [(core,curbH),(shoulder,bevel)]:
 for mat,split in [('CurbRose',g.intersection(roseRegion)),('Curb',g.difference(roseRegion))]:
  surface('curbstone_caps',mat,split.difference(jointGap),H,True,True,1.1)
  surface('curbstone_joints','Gravel',split.intersection(jointGap),H,True,True,1.1)
for mat,split in [('CurbRose',curb.intersection(roseRegion)),('Curb',curb.difference(roseRegion))]:
 sides('curbstone_sides',mat,split,0.,bevel,True)
surface('planter_soil','Soil',bedSoil,.129,True,True,1.2)
# Thin surface joints on courtyard tiles follow a large, visually legible module.
# Never cover the soil beds or make a collider on paint.
for z in np.arange(70.9,119,1.45):
 g=box(27.5,z-.013,64.3,z+.013).intersection(plaza_walk)
 surface('plaza_paving_joints','PlazaJoint',g,.151)
for x in np.arange(28.2,64,1.45):
 g=box(x-.013,70, x+.013,119.2).intersection(plaza_walk)
 surface('plaza_paving_joints','PlazaJoint',g,.151)
# Circular center hardscape detail only (no invented statue).
center=Point(44.2,94.85)
surface('central_paving_ring','Curb',center.buffer(1.13,quad_segs=22).difference(center.buffer(.91,quad_segs=22)).intersection(plaza_walk),.159)
surface('central_paving_inset','PlazaJoint',center.buffer(.90,quad_segs=22).intersection(plaza_walk),.152)
# Pavement repair patches and visible darker loading area; original geometry is
# lightly irregular rather than fictional repeated pothole decals.
rng=random.Random(8261)
for x,z,sx,sz in [(-66.2,53.2,1.1,2.4),(-65.9,73.2,1.0,1.8),(-65.1,85.0,1.45,3.2),(-67.2,96.0,1.6,2.5),(-64.7,117.0,1.2,2.0),(10.9,82.8,1.35,2.1),(5.5,104,1.5,4.0),(121.5,41.4,2.1,3.2),(130.1,53.9,1.3,1.9),(38.2,60.9,1.4,3.2)]:
 ps=[]
 for i in range(13):
  a=i*math.tau/13;k=rng.uniform(.65,1.1);ps.append((x+sx*math.cos(a)*k,z+sz*math.sin(a)*k))
 g=poly(ps).intersection(road.buffer(-.03))
 surface('aged_asphalt_repairs','RoadPatch',g,lambda x,z:ah(x,z)+.0018)
loading=rounded(poly([(35,53.1),(58,53.1),(58,58.4),(57,59.2),(35,58.8)]),.45).intersection(road)
surface('loading_track_surface','RoadDark',loading,lambda x,z:ah(x,z)+.0023)
# Drainage covers in paved lane; lawn hatch observed on north outer island.
for x,z,on_lawn in [(-59.7,78.9,True),(-63.7,90.2,False),(8.7,91.0,False),(37.1,61.1,False)]:
 G=northGrass if on_lawn else road
 p=Point(x,z);rad=.32 if on_lawn else .34
 if not G.buffer(-rad).covers(p):continue
 h=.182 if on_lawn else ah(x,z)+.003
 surface('utility_frame','Steel',p.buffer(rad,quad_segs=16),h)
 surface('utility_cover','Dark',p.buffer(rad-.045,quad_segs=16),h+.002)
 for i in np.arange(-.23,.25,.085):
  g=box(x+i-.012,z-.24,x+i+.012,z+.24).intersection(p.buffer(rad-.05))
  surface('utility_cover_relief','Steel',g,h+.003)
# Existing garage exactly 3 usable decks. Parking stalls are gameplay estimates,
# respect actual columns, 6.3+ m aisles, ramps and open portals; do not model slab again.
G=J['garage'];column_guard=union([Point(x,z).buffer(.48,quad_segs=5)for x,z in J['columns']])
stallCount=[];disabled=0;slots=[]
def arrow(g,name,center,heading,length=2.3,width=.8,h=.0,mat='Paint'):
 x,z=center;d=np.array([math.cos(heading),math.sin(heading)]);n=np.array([-d[1],d[0]])
 shape=[(-.5,-.10),(.10,-.10),(.10,-.5),(.5,0),(.10,.5),(.10,.10),(-.5,.10)]
 p=Polygon([np.array([x,z])+d*a*length+n*b*width for a,b in shape])
 surface(name,mat,p.intersection(g),h)
# Parking layout uses bays segmented between structural columns; no lines in ramps.
for lev,H in enumerate(G['levels']):
 deck=box(-54.9,51,.6,129);h=H+.007
 hole1=box(-52,58,-45,86);hole2=box(-52,94,-45,122)
 allowed=deck.difference(union([hole1,hole2]).buffer(.45)).difference(column_guard)
 # Cross aisle near the observed primary portal; end landing zones left completely open.
 parking_bays=[(56.50,65.60),(65.60,74.70),(74.70,83.80),(83.80,92.90),(102.,111.10),(111.10,120.20)]
 # Four rows, two straight bidirectional drive lanes and courtyard edge aisle wide enough to turn.
 row_edges=[(-42.45,-37.4),(-31.0,-25.95),(-23.3,-18.25),(-11.85,-6.8)]
 count=0;paintAreas=[]
 for k,(a,b)in enumerate(row_edges):
  for lo,hi in parking_bays:
   if lev==0 and k==3 and lo>=102:continue # inner exit & arrival aprons
   if lev==1 and k==0 and lo>=102:continue # leave space by start of higher ramp
   u=lo+.46;v=hi-.46;pitch=(v-u)/3
   accessible=lev==0 and k==3 and lo==83.8
   if accessible:n=2;edges=[u,u+(v-u)*.48,v];disabled+=2
   else:n=3;edges=list(np.linspace(u,v,n+1))
   for ia in range(n):
    q=box(a+.02,edges[ia]+.045,b-.02,edges[ia+1]-.045)
    if q.intersection(column_guard).area>.005:continue
    slots.append({'level':lev,'corners':[a,edges[ia],b,edges[ia+1]],'accessible':accessible});count+=1
    # a properly readable 100mm separator, no random detached dashes
    for z in [edges[ia],edges[ia+1]]:
     paintAreas.append(box(a,z-.052,b,z+.052).intersection(allowed))
    back=a if k in (0,2)else b
    paintAreas.append(box(back-.05,edges[ia],back+.05,edges[ia+1]).intersection(allowed))
    if accessible:
     blue=box(a+.09,edges[ia]+.10,b-.09,edges[ia+1]-.10).intersection(allowed)
     surface('garage_L%d_accessible_blue'%lev,'SignBlue',blue,h-.001)
     cx=(a+b)/2;cz=(edges[ia]+edges[ia+1])/2
     # wheelchair pictogram as a clean planar symbol
     wheel=Point(cx+.19,cz-.15).buffer(.42,quad_segs=18).difference(Point(cx+.19,cz-.15).buffer(.31,quad_segs=18))
     head=Point(cx-.31,cz+.35).buffer(.09,quad_segs=12)
     glyph=clean(union([wheel,head,path([(cx-.3,cz+.18),(cx-.15,cz-.02),(cx+.12,cz-.02),(cx+.27,cz-.31),(cx+.53,cz-.31)],.075),path([(cx-.24,cz+.12),(cx+.12,cz+.12)],.065)]))
     surface('garage_accessible_symbol','White',glyph.intersection(allowed),h+.001)
 surface('garage_L%d_stall_lines'%lev,'Paint',clean(union(paintAreas)),h)
 stallCount.append(count)
 # Directional markings stay in unobstructed aisle, not under parked cars/columns.
 for x in [-34.2,-15.0]:
  for z in [61.6,78.3,89.8,106.3,116.0]:
   arrow(allowed,'garage_L%d_aisle_arrows'%lev,(x-.7,z),math.pi/2,2.3,.73,h)
   arrow(allowed,'garage_L%d_aisle_arrows'%lev,(x+.7,z),-math.pi/2,2.3,.73,h)
 # The ground entrance transverse approach and upstairs ramp mouth have low-contrast
 # safety edge lines; no unreal one-way policy is imposed.
 for x0,x1,z0 in [(-54.65,-44.3,96.2),(-54.65,-44.3,101.75)]:
  if lev==0:surface('garage_entry_edge_guides','Yellow',box(x0,z0-.06,x1,z0+.06).intersection(allowed),h)
 # Yellow diagonal warning stripes at the two upper ramp openings, keep treads clear.
 for rr in [( -52.38,-51.98,58,86),(-45.02,-44.58,58,86),(-52.38,-51.98,94,122),(-45.02,-44.58,94,122)]:
  xa,xb,za,zb=rr
  if lev==0:continue
  for zz in np.arange(za+.08,zb-.1,.58):
   g=poly([(xa,zz),(xb,zz+.19),(xb,zz+.29),(xa,zz+.1)]).intersection(deck).difference(column_guard)
   surface('garage_L%d_ramp_hazard_edges'%lev,'Yellow',g,h)
# Atomically visualize and export exact authored surfaces/metadata.
def rod(n,m,a,b,r=.04,sides=8):
 a=np.array(a,float);b=np.array(b,float);d=b-a;d/=np.linalg.norm(d)
 u=np.cross(d,(0,0,1) if abs(d[2])<.9 else (0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u)
 circle=[r*(math.cos(k*math.tau/sides)*u+math.sin(k*math.tau/sides)*v)for k in range(sides)]
 for i,p in enumerate(circle):
  q=circle[(i+1)%sides];face(n,m,[a+p,a+q,b+q,b+p])
 face(n,m,[a+p for p in circle[::-1]]);face(n,m,[b+p for p in circle])
def prism(n,m,p,h0,h1,solid=False):
 surface(n,m,p,h1,solid)
 sides(n,m,p,h0,h1,solid)
for a,b in [((39.5,54.2),(57.6,54.9)),((39.5,58.4),(57.6,58.9))]:
 g=LineString([a,b]).buffer(.14,cap_style='round').intersection(road)
 prism('loading_strip_low_edges','Curb',g,.075,.19,True)
# Public-facing observed dark fence of the temple, modest sections with open
# rings and diamonds above square steel pickets. Keep breaks at public access.
def fenceX(z):return max(lerp(-73.36,-71.22,(z-28)/(71.6-28)),edge_out(z)-2.4)
for lo,hi in [(28.6,46.6),(49.9,69.8)]:
 zs=seg(lo,hi,2.1)
 spine=LineString([(fenceX(z),z)for z in zs]).buffer(.15,cap_style='flat')
 prism('temple_fence_low_concrete_base','Curb',spine,.02,.23,True)
 for i,z in enumerate(zs):
  x=fenceX(z);rod('temple_fence_steel','Dark',(x,z,.21),(x,z,1.53),.043,8)
  rod('temple_fence_post_knob','Steel',(x,z,1.53),(x,z,1.61),.051,8)
 for a,b in zip(zs,zs[1:]):
  xa,xb=fenceX(a),fenceX(b)
  for h in [.39,1.15,1.45]:rod('temple_fence_steel','Dark',(xa,a,h),(xb,b,h),.019,6)
  for z in np.linspace(a+.17,b-.17,9):
   x=fenceX(z)
   rod('temple_fence_pickets','Dark',(x,z,.24),(x,z,1.18),.013,5)
  z=(a+b)/2;x=fenceX(z)
  pts=[(x,z-.32,.77),(x,z,1.12),(x,z+.32,.77),(x,z,.42),(x,z-.32,.77)]
  for q,w in zip(pts,pts[1:]):rod('temple_fence_diamonds','Dark',q,w,.013,6)
  ring=[(x,z+.10*math.cos(i*math.tau/14),1.31+.10*math.sin(i*math.tau/14))for i in range(15)]
  for q,w in zip(ring,ring[1:]):rod('temple_fence_rings','Dark',q,w,.012,6)
# No-entry sign: physically thick rear face, a single observed disc and post.
sgx,sgz=-51.0,137.35
assert fork_grass.buffer(-.05).covers(Point(sgx,sgz))
rod('fork_restriction_post','Steel',(sgx,sgz,.14),(sgx,sgz,2.57),.031,10)
# Disc faces NW toward approaching traffic, approximate plan normal (−.24,−.97).
normal=np.array([-.24,-.9708]);normal/=np.linalg.norm(normal);across=np.array([-normal[1],normal[0]])
def discps(radius,depth):
 return [(sgx+normal[0]*depth+across[0]*radius*math.cos(i*math.tau/32),sgz+normal[1]*depth+across[1]*radius*math.cos(i*math.tau/32),2.33+radius*math.sin(i*math.tau/32))for i in range(32)]
front=discps(.305,.031);back=discps(.305,-.023)
# determine front winding explicitly to avoid repeating the culled-sign defect
v=np.array(front);cross=np.cross(v[1]-v[0],v[2]-v[0])
if np.dot(cross[:2],normal)<0:front=front[::-1];back=back[::-1]
face('fork_restriction_front','SignRed',front)
face('fork_restriction_rear','Steel',back[::-1])
for i in range(32):
 j=(i+1)%32;face('fork_restriction_edge','Steel',[front[i],back[i],back[j],front[j]])
q=[]
for a,b in [(-.238,-.069),(.238,-.069),(.238,.069),(-.238,.069)]:
 q.append((sgx+normal[0]*.036+across[0]*a,sgz+normal[1]*.036+across[1]*a,2.33+b))
v=np.array(q)
if np.dot(np.cross(v[1]-v[0],v[2]-v[0])[:2],normal)<0:q=q[::-1]
face('fork_restriction_white_bar','White',q)
# No external parking paint where 2025 images show unmarked parking.
# New open areas purposefully retain room for the visible perpendicular parking
# positions adjacent to the south wall without spawning vehicles.
# Source info is updated with exact polygons for offline QA and installers.
def audit():
 d={'origin':J['origin'],'yaw':J['yaw'],'area':dict(road=road.area,walk=walk.area,curb=curb.area,plaza=plaza_walk.area,grass=northGrass.area+inner_green.area+fork_grass.area,soil=bedSoil.area),
  'overlap':{'roadWalk':road.intersection(walk).area,'roadCurb':road.intersection(curb).area,'roadPlaza':road.intersection(plaza_walk).area,'roadHouse':road.intersection(protected).area,'roadMall':road.intersection(M).area,'walkMall':walk.intersection(M).area},
 'stallsEstimated':stallCount,'accessibleEstimated':disabled,'parkingSlots':slots,
 'polys':{'road':road.wkt,'walk':walk.wkt,'curb':curb.wkt,'plaza':plaza_walk.wkt,'innerGreen':inner_green.wkt,'northGrass':northGrass.wkt,'soil':bedSoil.wkt},
 'seams':{'north':[[-67,28],[-61,28]],'south':[[114.4,28],[135.2,28]],'entry':G['entry'],'upperDecks':G['levels']}}
 (W/'rear_audit.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
 (W/'rear_geometry.json').write_text(json.dumps({'meta':{'origin':J['origin'],'yaw':J['yaw']},'groups':[{'name':k[0],'material':k[1],'solid':k[2],'road':k[3],'vertices':v,'faces':f}for k,(v,f) in B.items()]},separators=(',',':')))
 print('AUDIT',d['area'],d['overlap'],'slots',stallCount,'batches',len(B))
audit()
