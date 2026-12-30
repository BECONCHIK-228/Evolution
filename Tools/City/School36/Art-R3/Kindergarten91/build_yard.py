"""Art-only playground design. Built on a fictional clipped rounded rectangle, never a trace of actual access or site plan."""
from survey_game import *
import numpy as np,ctypes as C,struct,hashlib,random,itertools,collections,re
from shapely import set_precision,to_wkb,from_wkb
from shapely.geometry import LinearRing
from shapely.ops import nearest_points
from shapely.affinity import rotate,translate
from yard_dcc import encode
out=D/'output'; out.mkdir(exist_ok=True)
qa=D/'qa';qa.mkdir(exist_ok=True)
# Apron geometry follows game building silhouette only; all garden, decorative edge, lanes and furniture
# are authored motifs. Existing stock roads plus shoulder stay outside all layers.
def clean(g):return set_precision(g.buffer(0),.005)
def rdrect(x0,y0,x1,y1,r):return box(x0+r,y0+r,x1-r,y1-r).buffer(r,quad_segs=5)
def line(pts,w):return LineString(pts).buffer(w/2,cap_style=1,join_style=1,quad_segs=5)
design=rdrect(-43,-40,43,40,5)
occupied=clean(stock.union(neighbour).buffer(.25)); available=clean(design.difference(occupied))
domain=clean(available.difference(house.buffer(.025)))
# Build a flowing garden promenade and four thematic garden rooms. Public game geometry governs clip only.
inner=rdrect(-37.8,-34.8,37.8,34.8,4)
ring=line(list(inner.exterior.coords),2.65)
apron=house.buffer(2.85,join_style=1,quad_segs=4)
# Generic open path strips are not a reproduction of actual routes. Four diagonal garden connections.
spokes=union([line([(sx*33.5,sy*32.5),(sx*30,sy*27),(sx*21.3,sy*18.6),(sx*12.7,sy*11.8)],2.3)for sx,sy in itertools.product((-1,1),repeat=2)])
# Rectangular infill beyond the roofline facilitates scene composition; no loops through real gates.
entryArt=union([rdrect(-40,-8,-30,8,2),rdrect(30,-7,40,7,2)])
# Decorative paving bays beside the four independent game gardens.
pads={
 'NW':rdrect(-32.8,17,-16,31,2.4),
 'NE':rdrect(16,16.9,33,30.5,2.4).union(Point(24,22.0).buffer(6.7,quad_segs=12)),
 'SW':rdrect(-33.7,-31,-15.7,-16,3.8),
 'SE':rdrect(16,-31.25,33.7,-15.6,2.5).union(Point(24.8,-23.9).buffer(8.15,quad_segs=12))
}
surface={};remain=domain
def put(name,g):
 global remain
 g=clean(g.intersection(remain)); surface[name]=clean(surface.get(name,Polygon()).union(g)); remain=clean(remain.difference(g));return g
put('Entry',entryArt.union(apron))
# preserve a distinct dark inset in each play room for the colourful rubber geometry.
# Staggered red/green checker tiles inspire the real public photo but the game rooms are invented.
checkers={}
for key,pg in pads.items():
 minx,minz,maxx,maxz=pg.bounds;step=1.5 if key in ('NW','SE') else 2.25
 cols=[]
 for i in range(math.ceil((maxx-minx)/step)):
  for j in range(math.ceil((maxz-minz)/step)):
   cols.append(((i+j)%2,box(minx+i*step,minz+j*step,minx+(i+1)*step,minz+(j+1)*step)))
 if key in ('NW','SE'):checkers[key]=(clean(union([g for q,g in cols if q==0]).intersection(pg.buffer(-.30))),clean(union([g for q,g in cols if q==1]).intersection(pg.buffer(-.30))))
red=clean(union([checkers['NW'][0],checkers['SE'][0],pads['SW'].intersection(line([(-33,-23),(-23,-24),(-19,-29)],6.3))]))
green=clean(union([checkers['NW'][1],checkers['SE'][1],pads['NE'].intersection(Point(26.5,24.5).buffer(6.0,quad_segs=16))]))
put('SchoolCourtRed',red);put('SchoolCourtGreen',green);put('SchoolCourtDark',union(list(pads.values())))
put('CourtWalk',ring.union(spokes))
put('Walk',union([line([(-39,0),(-32,0)],2.6),line([(39,0),(32,0)],2.6),
 line([(-3,-34.8),(-3,-30)],2.6),line([(3,34.8),(3,31)],2.6),
 line([(-39,13),(-34,13),(-29,11.9)],2.0),line([(39,-13),(34,-13),(29,-11.9)],2.0)]))
# Add thin visible curb separating walks and rubber mats from lawn while preserving a flat, walkable edge.
hard=clean(union(list(surface.values())))
put('Curb',hard.buffer(.12,quad_segs=3))
# Ground art border is a low garden band, no functioning security fence/gate.
border=available.boundary.buffer(.35,quad_segs=3)
put('Curb',border)
# Two small ornamental beds near each arm, avoiding path intersections and sight lines.
beds=union([rdrect(sx*14-1.6,sy*34-2.0,sx*14+1.6,sy*34+2.0,.6)for sx,sy in itertools.product((-1,1),repeat=2)]
 +[rdrect(sx*40-1.2,sy*11-2.8,sx*40+1.2,sy*11+2.8,.55)for sx,sy in itertools.product((-1,1),repeat=2)])
put('Soil',beds)
put('Grass',remain)
# Native geometry clearance including no crossing roads or house.
assert max(g.intersection(occupied).area for g in surface.values())<.015
assert all(g.is_valid for g in surface.values())
overlap=sum(a.intersection(b).area for a,b in itertools.combinations(surface.values(),2)); assert overlap<.2,overlap
assert abs(union(list(surface.values())).area-domain.area)<.25
# Constrained triangulation, shared materials and single aggregate physical mesh; identical height across all flat surfaces.
library=(Path('/private/tmp/CityBuildRedDistrict/NorthYards/build_north.py')).read_text();i=library.index('lib=C.CDLL');j=library.index('def intersections(',i);exec(library[i:j])
G=collections.defaultdict(lambda:dict(verticesXYZUV=[],indices=[],keys={}))
def w3(p):
 x,y,z=p;return (X+c*x-s*z,y,Z+s*x+c*z)
def local3(p):
 a,b,c0=w3(p);return (a-1024,b,c0-1024)
def emit(points,mat,group='Yard',solid=False,road=False,normal=None):
 p=list(points); a,b,c0=map(np.array,p);n=np.cross(b-a,c0-a)
 if np.linalg.norm(n)<1e-8:return
 if normal is not None and np.dot(n,normal)<0:p[1],p[2]=p[2],p[1]
 g=G[(group if (group=='K91_Surface' or solid) else 'K91_Art',mat,solid,road)]; vv,i,seen=[g[k]for k in ('verticesXYZUV','indices','keys')]
 for P in p:
  x,h,z=local3(P);pos=(x,h,z,x*(1 if mat=='KG238Paving' else .25),z*(1 if mat=='KG238Paving' else .25))
  pos=tuple(round(float(v),5)for v in pos)
  if pos not in seen:seen[pos]=len(vv);vv.append(pos)
  i.append(seen[pos])
def q4(a,b,c,d,mat,group='Art',solid=False,normal=None):
 emit([a,b,c],mat,group,solid,False,normal);emit([a,c,d],mat,group,solid,False,normal)
H=.084
probes=[]
for k,g in surface.items():
 ts=[]
 for p in polys(g):
  if p.area<.00005:continue
  ts.extend(tris(p))
 for t in ts:
  p=[(x,H,z) for x,z in list(t.exterior.coords)[:3]]
  emit(p,'KG238Paving' if k=='CourtWalk' else k,'K91_Surface',False,False,(0,1,0));emit(p,'PhysicsOnly','K91_Physical',True,False,(0,1,0))
 if ts:
  p=max(ts,key=lambda t:t.area).representative_point();q=world(p);probes.append(dict(mat=k,worldXZ=(round(q.x,3),round(q.y,3)),basePlusY=H,count=len(ts)))
# use curb slab edges only to give physical visual depth; no separate solid collider needed.
# Continuous 9cm skirt at outer border prevents a hovering surface; ground is flat in stock city.
for p in polys(domain):
 for ring in [p.exterior,*p.interiors]:
  coords=list(ring.coords)
  for a,b in zip(coords,coords[1:]):
   if math.dist(a,b)<.006:continue
   q4((a[0],-.02,a[1]),(b[0],-.02,b[1]),(b[0],H,b[1]),(a[0],H,a[1]),'Curb','K91_Edges')
# Decorative garden furniture. All dimensions intentionally artist-authored generic.
propBounds=[]
def rect3(cx,cz,w,d,lo,hi,mat,ang=0,group='K91_Furniture'):
 rad=math.radians(ang);a,b=math.cos(rad),math.sin(rad)
 def pos(x,y,z):return (cx+x*a-z*b,y,cz+x*b+z*a)
 q=[pos(x,h,z)for h in (lo,hi)for z in(-d/2,d/2) for x in(-w/2,w/2)]
 mid=sum(map(np.array,q))/8
 for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]:
  pp=[q[i]for i in f];q4(*pp,mat,group,False,sum(map(np.array,pp))/4-mid)
def tube(a,b,r,mat,sides=8,group='K91_Furniture'):
 a=np.array(a,float);b=np.array(b,float);d=b-a
 if np.linalg.norm(d)<.002:return
 d/=np.linalg.norm(d);ref=np.array([0,1.,0])
 if abs(np.dot(ref,d))>.92:ref=np.array([1.,0,0])
 u=np.cross(d,ref);u/=np.linalg.norm(u);v=np.cross(d,u)
 vv=[a+r*(math.cos(k*2*math.pi/sides)*u+math.sin(k*2*math.pi/sides)*v)for k in range(sides)];ww=[p+b-a for p in vv]
 for j in range(sides):l=(j+1)%sides;q4(vv[j],vv[l],ww[l],ww[j],mat,group,False,(vv[j]+vv[l])/2-a)
 for j in range(1,sides-1):emit([vv[0],vv[j+1],vv[j]],mat,group);emit([ww[0],ww[j],ww[j+1]],mat,group)
def require(cx,cz,w,d,label):
 p=rdrect(cx-w/2,cz-d/2,cx+w/2,cz+d/2,min(.2,w*.25,d*.25));assert domain.buffer(-.10).covers(p),(label,cx,cz)
 propBounds.append(dict(label=label,area=round(p.area,2)));return p
def gable(cx,cz,w,d,eave,rise,material,trim='Timber'):
 for ax in(-1,1):
  a=(cx+ax*w/2,eave,cz-d/2);b=(cx+ax*w/2,eave,cz+d/2);c0=(cx,eave+rise,cz+d/2);d0=(cx,eave+rise,cz-d/2)
  q4(a,b,c0,d0,material,'K91_Shelters',False,(0,1,0));q4(d0,c0,b,a,trim,'K91_Shelters',False,(0,-1,0))
  tube((a[0],a[1]-.015,a[2]),(b[0],b[1]-.015,b[2]),.035,trim,5,'K91_Shelters')
 for az in(-1,1):
  emit([(cx-w/2,eave,cz+az*d/2),(cx+w/2,eave,cz+az*d/2),(cx,eave+rise,cz+az*d/2)],trim,'K91_Shelters',False,False,(0,0,az))
def bench(cx,cz,ang=0):
 require(cx,cz,1.9,1.1,'bench')
 for x in(-.72,.72):
  ax=math.cos(math.radians(ang))*x;az=math.sin(math.radians(ang))*x
  rect3(cx+ax,cz+az,.11,.45,H,.46,'Steel',ang)
 for z in(-.17,0,.17):
  rect3(cx-z*math.sin(math.radians(ang)),cz+z*math.cos(math.radians(ang)),1.78,.145,.45,.51,'Timber',ang)
 for h in(.67,.83):
  z=.22;rect3(cx-z*math.sin(math.radians(ang)),cz+z*math.cos(math.radians(ang)),1.78,.075,h,h+.11,'Timber',ang)
def shelter(cx,cz,w,d,roof):
 require(cx,cz,w+.35,d+.35,'shade-pavilion');g='K91_Shelters'
 for sx,sz in itertools.product((-1,1),repeat=2):rect3(cx+sx*(w/2-.20),cz+sz*(d/2-.20),.16,.16,H,2.32,'Timber',0,g)
 rect3(cx,cz-d/2+.15,w-.36,.09,.38,1.00,'PaintBlue',0,g)
 for i in range(7):
  x=cx-w*.4+i*w*.8/6;rect3(x,cz-d*.50+.18,.075,.09,.30,1.15,'Timber',0,g)
 for z in(-d/2+.38,d/2-.38):rect3(cx,cz+z,w-.60,.40,.38,.48,'Timber',0,g)
 gable(cx,cz,w+.28,d+.29,2.28,.6,roof)
def tower(cx,cz,rotation=0,roof='PaintRed'):
 require(cx,cz,4.0,3.8,'play-tower');g='K91_Toys'
 for x,z in itertools.product((-0.61,0.61),repeat=2):
  rect3(cx+x,cz+z,.105,.105,H,2.25,'Timber',0,g)
 rect3(cx,cz,1.32,1.32,.82,.96,'Timber',0,g)
 # four bright relief slats/hand rail, roof and gentle slide.
 for z in(-.61,.61):
  for x in(-.49,-.16,.16,.49):rect3(cx+x,cz+z,.19,.075,.96,1.62,'PaintBlue',0,g)
  rect3(cx,cz+z,1.33,.07,1.56,1.64,'Timber',0,g)
 gable(cx,cz,1.70,1.66,2.20,.78,roof,'PaintYellow')
 pts=[(.61,.96),(.79,.94),(1.42,.43),(1.8,.19),(2.05,.17)]
 for (u,y),(u2,y2) in zip(pts,pts[1:]):
  q4((cx+u,y,cz-.245),(cx+u2,y2,cz-.245),(cx+u2,y2,cz+.245),(cx+u,y,cz+.245),'PaintRed',g,False,(0,1,0))
  for sign in(-1,1):
   q4((cx+u,y,cz+sign*.25),(cx+u2,y2,cz+sign*.25),(cx+u2,y2+.14,cz+sign*.25),(cx+u,y+.14,cz+sign*.25),'PaintRed',g,False,(0,0,sign));tube((cx+u,y+.14,cz+sign*.25),(cx+u2,y2+.14,cz+sign*.25),.025,'PaintRed',5,g)
 for i in range(4):rect3(cx-.65-i*.18,cz,.27,.68,.18+(3-i)*.205,.26+(3-i)*.205,'Timber',0,g)
def sandbox(cx,cz,w=2.2,d=2.0):
 require(cx,cz,w+.10,d+.10,'sandbox');g='K91_Toys'
 rect3(cx,cz,w-.12,d-.12,H,.27,'Sand',0,g)
 for sx in(-1,1):rect3(cx+sx*w/2,cz,.14,d,H,.37,'Timber',0,g);rect3(cx+sx*w/2,cz,.16,d,.26,.38,'PaintRed',0,g)
 for sz in(-1,1):rect3(cx,cz+sz*d/2,w+.1,.14,H,.37,'PaintBlue',0,g)
def seesaw(cx,cz):
 require(cx,cz,3.4,1.2,'seesaw');g='K91_Toys'
 rect3(cx,cz,.24,.22,H,.58,'Steel',0,g);tube((cx-1.45,.42,cz),(cx+1.45,.86,cz),.055,'PaintGreen',6,g)
 for sx in(-1,1):
  h=.42 if sx<0 else .86;rect3(cx+sx*1.16,cz,.34,.30,h,h+.065,'PaintRed',0,g);tube((cx+sx*.83,h+.04,cz),(cx+sx*.83,h+.31,cz),.035,'Steel',6,g)
def rocker(cx,cz,mat,ang=0):
 require(cx,cz,1.3,1.3,'spring-toy');g='K91_Toys'
 # spring helix is stylized but has real silhouette in silhouette and only 7 sides.
 pts=[(cx+.12*math.cos(j*math.tau/8),H+.022+j*.014,cz+.12*math.sin(j*math.tau/8)) for j in range(34)]
 for a,b in zip(pts,pts[1:]):tube(a,b,.018,'Steel',4,g)
 rect3(cx,cz,.64,.27,.54,.73,mat,ang,g);rect3(cx+.16,cz,.32,.18,.73,1.08,mat,ang,g)
 tube((cx+.18,.82,cz-.24),(cx+.18,.82,cz+.24),.036,'Steel',6,g)
def climber(cx,cz):
 require(cx,cz,3.8,2.4,'climbing-frame');g='K91_Toys'
 for x in(-1.6,1.6):
  for z in(-.90,.90):
   tube((cx+x,H,cz+z),(cx+x,1.95,cz+z),.058,'PaintBlue',7,g)
  for j in range(6):
   y=.30+.27*j;tube((cx+x,y,cz-.90),(cx+x,y,cz+.90),.036,'PaintYellow',6,g)
 for z in(-.90,.90):tube((cx-1.6,1.95,cz+z),(cx+1.6,1.95,cz+z),.044,'PaintRed',7,g)
 for j in range(9):tube((cx-1.6+j*.4,1.95,cz-.90),(cx-1.6+j*.4,1.95,cz+.90),.027,'PaintGreen',5,g)
def toddler(cx,cz):
 require(cx,cz,2.0,2.0,'fairytale-house');g='K91_Toys'
 for sx,sz in itertools.product((-1,1),repeat=2):rect3(cx+sx*.65,cz+sz*.65,.095,.095,H,1.40,'PaintYellow',0,g)
 rect3(cx,cz-.65,1.35,.055,H,.77,'PaintBlue',0,g)
 rect3(cx-.65,cz,.06,1.30,H,.77,'PaintRed',0,g)
 rect3(cx+.65,cz,.06,1.30,H,.77,'PaintGreen',0,g)
 gable(cx,cz,1.68,1.66,1.39,.74,'PaintRed','PaintYellow')
# Four distinct game motifs, intentional arrangement, no mapping of actual equipment positions.
tower(-24.6,24.5);sandbox(-29.8,20.2);seesaw(-21.0,28.2)
shelter(25.1,26.8,5.5,3.8,'RoofBlue');sandbox(20.8,20.6);seesaw(29.5,20.0)
shelter(-25.8,-26.8,5.3,3.5,'PaintGreen');tower(-29.3,-20.4,roof='PaintGreen')
seesaw(-20.4,-22.2);sandbox(-19,-28.0)
tower(25.2,-25.5,roof='RoofBlue');sandbox(20.0,-20.2);shelter(29.8,-18.5,3.8,2.7,'PaintRed')
# Varied additional art play motifs, spaced across the roomy pads (not copied locations).
toddler(-30.6,27.8);rocker(-18.9,24.5,'PaintBlue');rocker(-23.1,19.5,'PaintYellow');climber(-19.1,19.5)
toddler(30.6,27.8);rocker(25.0,21.0,'PaintRed');climber(18.9,26.5)
rocker(-31.0,-29.3,'PaintBlue');toddler(-19.6,-18.7);climber(-24,-17.8)
rocker(30.9,-28.5,'PaintRed');rocker(24.6,-19.8,'PaintBlue');toddler(18.9,-28.3);climber(30.8,-23.9)
# Benches sit beside play pads, authored symmetric placement; no obstruction of main walk.
for x,z,ang in [(-27,16,0),(27,16,0),(-25,-15,0),(25,-15,0),(-36,14,90),(36,-14,90),(-14,28,90),(14,-28,90)]:bench(x,z,ang)
# garden edge: shorter decorative two-rail low partitions around *garden rooms*, not enclosing compound.
for pts in [[(-33,14.7),(-23,14.7)],[(19.0,14.7),(32,14.7)],[(-32,-13.6),(-22,-13.6)],[(22,-13.6),(32,-13.6)]]:
 a,b=map(np.array,pts);length=np.linalg.norm(b-a);t=(b-a)/length;n=int(length/2.1)+1
 for j in range(n+1):
  p=a+(b-a)*j/n
  if not domain.buffer(-.15).covers(Point(p)):continue
  rect3(p[0],p[1],.075,.075,H,.68,['PaintRed','PaintBlue','PaintGreen','PaintYellow'][j%4])
 for h in(.29,.57):tube((a[0],h,a[1]),(b[0],h,b[1]),.033,['PaintRed','PaintBlue','PaintGreen'][int(abs(a[0])+abs(a[1]))%3],4)
# Low ornamental pots/flower borders. No opaque towers at property boundary.
for cx,cz in [(-36.0,9),(36.0,-9),(-10,33),(10,-33)]:
 if not domain.buffer(-.60).covers(Point(cx,cz)):continue
 tube((cx,H,cz),(cx,.42,cz),.4,'Curb',10)
 # simple flowers with geometric blossom accents; reused no bitmap.
 for i in range(9):
  a=i*math.tau/9;px=cx+.255*math.cos(a);pz=cz+.255*math.sin(a);h=.49+.08*(i%3)
  tube((px,.40,pz),(px,h,pz),.013,'PaintGreen',4)
  tube((px,h,pz),(px,h+.055,pz),.055,['PaintRed','SchoolCourtRed','PaintBlue'][i%3],6)
# Painted low curb accents, analogous to familiar district garden edges. No actual fence profile is recreated.
for g in polys(inner):
 rr=LineString(g.exterior.coords);n=max(2,int(rr.length/1.1))
 for j in range(n):
  a=rr.interpolate(rr.length*j/n);b=rr.interpolate(rr.length*(j+1)/n)
  # outside edge of artist-designed loop. Keep breaks at all junctions.
  mid=rr.interpolate(rr.length*(j+.5)/n)
  nearEdge=nearest_points(Point(mid.x*1.08,mid.y*1.08),hard.boundary)[1]
  if nearEdge.distance(mid)>2.7:continue
  if surface['Curb'].distance(nearEdge)>.30 or not domain.buffer(-.20).covers(nearEdge):continue
  v=np.array([b.x-a.x,b.y-a.y]);angle=math.degrees(math.atan2(v[1],v[0]))
  rect3(nearEdge.x,nearEdge.y,min(1.0,math.dist((a.x,a.y),(b.x,b.y))*.88),.12,H,H+.07,'PaintedLine' if j%2 else 'PaintBlue',angle,'K91_ArtCurbs')
# Bright pots lining the art deck rather than a single flower patch.
for cx,cz in [(-14,14),(14,14),(-14,-14),(14,-14),(-35,32),(35,32),(-35,-32),(35,-32)]:
 if not domain.buffer(-.56).covers(Point(cx,cz)):continue
 for j in range(3):
  x=cx+(j-1)*.34
  tube((x,H,cz),(x,.32,cz),.18,'Timber',8)
  for k in range(5):
   a=k*math.tau/5;px=x+.12*math.cos(a);pz=cz+.12*math.sin(a);h=.43+.045*((j+k)%3)
   tube((px,.28,pz),(px,h,pz),.015,'PaintGreen',5);tube((px,h,pz),(px,h+.045,pz),.055,['PaintRed','SchoolCourtRed','PaintBlue'][k%3],6)
# Approved pool landscaping: deep irregular shrub and tree silhouettes, no global replacements.
oldplan=json.loads((R/'Game/Assets/Resources/Kemerovo/RedDistrict/Plan_1_1.json').read_text())
known=[(t['x']+1024,t['z']+1024)for l in oldplan['layers']for t in l.get('plants',[])]
plants=[];localplants=[]; rng=random.Random(9102)
# Existing plant locations already retained. New plants use broad *artistic* lawn patches instead of matching actual trees.
def addplant(cx,cz,kind,sc):
 rad={'Park4K_Leafy':1.72,'Park4K_LeafyWide':2.,'Park4K_PineYoung':1.53,'Park4K_PineTall':1.92,'Park4K_Shrub':.69,'Park4K_Hedge':.67}[kind]*sc
 tree=kind in ('Park4K_Leafy','Park4K_LeafyWide','Park4K_PineYoung','Park4K_PineTall')
 clear=(max(.62,rad*.58) if tree else rad+.12)
 if tree and house.distance(Point(cx,cz))<rad+.35:return False
 if not surface['Grass'].buffer(-clear).covers(Point(cx,cz)) and not (kind in ('Park4K_Shrub','Park4K_Hedge') and surface['Soil'].buffer(-rad-.10).covers(Point(cx,cz))):return False
 p=world(Point(cx,cz));d0=min([math.dist((p.x,p.y),q)for q in known]+[1.e4]);sep= min([math.hypot(cx-x,cz-z)-rad-r for x,z,r in localplants]+[100])
 if d0<3.10 or sep<.2:return False
 pos={'kind':kind,'x':round(p.x-1024,3),'y':0,'z':round(p.y-1024,3),'yaw':round(rng.uniform(0,359),1),'scale':sc}
 localplants.append((cx,cz,rad));plants.append(pos);return True
# 4K native tree silhouettes: broad boundary gardens, varying leaf types and sizes.
# Taller evergreen silhouettes frame the invented garden beyond the play decks.
for x,z in [(-40.6,-22),(-40.6,22),(40.6,-22),(40.6,22),(-24,-37.4),(0,-37.4),(24,-37.4),(-24,37.4),(24,37.4)]:
 addplant(x,z,'Park4K_PineTall' if (int(abs(x)+abs(z))%3)==0 else 'Park4K_LeafyWide',.90)
for a,b in itertools.product(range(-40,41,7),range(-37,39,7)):
 if abs(a)<36 and abs(b)<29:continue
 x=a+rng.uniform(-1.3,1.3);z=b+rng.uniform(-1.25,1.25)
 if rng.random()<.30:continue
 addplant(x,z,rng.choice(['Park4K_LeafyWide','Park4K_LeafyWide','Park4K_PineTall']),round(rng.uniform(.95,1.20),2))
# Fill additional broad lawn pockets with varied young 4K forms before smaller shrubs.
samples=[(a,b)for a in range(-40,41,3)for b in range(-38,39,3)];rng.shuffle(samples)
for a,b in samples:
 if sum('Leafy' in t['kind'] or 'Pine' in t['kind'] for t in plants)>=20:break
 if any(math.hypot(a-x,b-z)<4.0 for x,z,r in localplants if r>1.):continue
 addplant(a,b,rng.choice(['Park4K_LeafyWide','Park4K_Leafy','Park4K_PineTall']),round(rng.uniform(.78,1.12),2))
for a,b in samples:
 if sum('Leafy' in t['kind'] or 'Pine' in t['kind'] for t in plants)>=20:break
 if any(math.hypot(a-x,b-z)<3.2 for x,z,r in localplants if r>.95):continue
 addplant(a,b,rng.choice(['Park4K_PineYoung','Park4K_Leafy']),round(rng.uniform(.68,.82),2))
for a,b in itertools.product(range(-41,42,3),range(-37,40,3)):
 if abs(a)<13 and abs(b)<13:continue
 if rng.random()<.43:continue
 x=a+rng.uniform(-.45,.45);z=b+rng.uniform(-.45,.45)
 addplant(x,z,rng.choice(['Park4K_Shrub','Park4K_Hedge']),round(rng.uniform(.85,1.35),2))
for x,z in [(-14,34),(14,34),(-14,-34),(14,-34),(-40,11),(-40,-11),(40,11),(40,-11)]:addplant(x,z,'Park4K_Shrub',1.22)
assert len([t for t in plants if 'Leafy' in t['kind'] or 'Pine' in t['kind']])>=12,len(plants)
# native art-resource declaration. Integration handles shared guard/RDS clipping idempotently.
groups=[]
for (name,mat,solid,road),g in G.items():
 groups.append(dict(name=name+'_'+mat,material=mat,house='',physical=solid,road=road,verticesXYZUV=g['verticesXYZUV'],indices=g['indices']))
B=encode({'format':'RDS4 v1','groups':groups}); (out/'Kindergarten91Art_1_1.bytes').write_bytes(B)
# only mask of generated decorative geometry, not a purported site boundary.
worldMask=world(domain); (out/'art-mask.geojson').write_text(json.dumps({'type':'Feature','properties':{'role':'fictional Unity scenery replacement mask'},'geometry':worldMask.__geo_interface__}))
mnx,mnz,mxx,mxz=worldMask.bounds
assert int(mnx//1024)==int(mxx//1024)==int(mnz//1024)==int(mxz//1024)==1
layer=dict(resource='Kindergarten91Art_1_1',label='Антошка · художественный двор',guard='',minX=mnx-1024,minZ=mnz-1024,maxX=mxx-1024,maxZ=mxz-1024,plants=plants,buildings=['505042345984'])
(out/'layer.json').write_text(json.dumps(layer,ensure_ascii=False,indent=2));(qa/'probes.json').write_text(json.dumps(probes,indent=2))
(qа:=qa/'build.json').write_text(json.dumps(dict(cell=[1,1],materials={k:round(p.area,2)for k,p in surface.items()},surfaceOverlapM2=round(overlap,4),areaM2=round(domain.area,1),stockContactAreaM2=round(sum(g.intersection(occupied).area for g in surface.values()),5),plants=dict(collections.Counter(p['kind'] for p in plants)),triangles={g['name']:len(g['indices'])//3 for g in groups},propCount=len(propBounds),resourceSha256=hashlib.sha256(B).hexdigest()),indent=2))
# Simple editable source layers for QA and Blender review, no satellite image in game.
(out/'art-design.json').write_text(json.dumps({'surfaces':{k:g.__geo_interface__ for k,g in surface.items()},'plants':localplants,'frame':'fictional game-local composition only'}))
def make_plan():
 im=Image.new('RGB',(960,960),'#c6d6a5');dr=ImageDraw.Draw(im);colors={'Entry':'#b0a7a5','CourtWalk':'#ac9b8a','SchoolCourtRed':'#af6451','SchoolCourtGreen':'#688a78','SchoolCourtDark':'#34383f','Curb':'#ded5b4','Walk':'#bba79b','Soil':'#9f785c','Grass':'#82a960'}
 def ax(x,y):return ((x+50)*9.6,(50-y)*9.6)
 for k,g in sorted(surface.items(),key=lambda row:0 if row[0]=='Grass' else 1 if row[0]=='SchoolCourtDark' else 2 if row[0] in ('SchoolCourtRed','SchoolCourtGreen') else 3):
  for p in polys(g):
   dr.polygon([ax(*z)for z in p.exterior.coords],fill=colors[k]); 
   for ring in p.interiors:dr.polygon([ax(*z)for z in ring.coords],fill='#d4c8b3')
 for p in polys(house):dr.polygon([ax(*z)for z in p.exterior.coords],fill='#aa8779',outline='#634d41',width=4)
 for x,z,rad in localplants:
  a,b=ax(x,z);r=rad*9.6;dr.ellipse((a-r,b-r,a+r,b+r),fill='#567c43',outline='#456334')
 im.save(qa/'garden-plan.jpg')
make_plan();print((qa/'build.json').read_text())
