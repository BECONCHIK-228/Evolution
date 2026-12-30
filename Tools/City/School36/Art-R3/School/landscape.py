"""Art-only common outdoor scenery and enclosed decorative garden vignettes. No real access/perimeter reconstruction."""
from context import *
from shapely.ops import nearest_points
from shapely import to_wkb,from_wkb
from io import BytesIO
from collections import defaultdict,Counter
import ctypes as C,itertools,random
G=B/'landscape';G.mkdir(exist_ok=True);Q=B/'qa';Q.mkdir(exist_ok=True)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
api=(NY/'build_north.py').read_text();i=api.index('lib=C.CDLL');j=api.index('def intersections(',i);exec(api[i:j])
# Fictional garden pockets are derived from the game-space geometry solely to avoid collisions.
# Public facade photo gives palette: broad pale/grey-brown pavers, low linear garden beds, dark metal trim.
# No coordinates of actual institutional doors, paths, security lines, etc.
use=clean(available.difference(reserve.buffer(.025)))
raw=defaultdict(list);gardenZones=[];patios=[];bedSites=[];benches=[];lanterns=[]
def add(k,g):
 if not g.is_empty:raw[k].append(g)
def roundpoly(coords,r=.7):return project(Polygon(coords)).buffer(r,quad_segs=5).buffer(-r,quad_segs=5)
def rect(a,b,c,d):return project(box(a,b,c,d))
def p3(x,z,h=0):return np.array([x,h,z])
def vpx(x,y):return np.array(worldpix(x,y),dtype=float)
# Garden islands grouped by the broad empty areas of the *game* architecture. Deliberately artistic courtyard composition.
def patioGarden(p,n):
 p=clean(p.intersection(use).buffer(-.72,quad_segs=4))
 if p.area<34:return
 island=clean(p.buffer(-2.2 if p.area<180 else -3.2,quad_segs=5).buffer(.4,quad_segs=5))
 if island.area<17 or island.area>p.area*.87:
  # Narrow recess receives a small green ornament, not a fictional path to a door.
  add('Grass',p);gardenZones.append((f'Pocket{n}',p,True));return
 walk=clean(p.difference(island));add('KG238Paving' if n in (1,2,4) else 'CourtWalk',walk);patios.append((f'Pocket{n}',walk));add('Grass',island);gardenZones.append((f'Pocket{n}',island,True))
 # Continuous slim green curb with inset brown mulch patches; visual garden edging not security.
 cur=clean(island.boundary.buffer(.09,cap_style=2,join_style=1).intersection(p))
 add('Curb',cur)
 # Distinct clustered low shrubs on four elongated garden segments, not a perimeter.
 big=max(polys(island),key=lambda q:q.area);per=big.exterior
 for f in ([.16,.52,.79] if island.area>180 else [.28,.64]):
  point=per.interpolate(f,normalized=True);inside=np.array(nearest_points(point,big.buffer(-1.3))[1].coords[0]) if not big.buffer(-1.3).is_empty else np.array(big.representative_point().coords[0]);soil=clean(Point(*inside).buffer(min(2.0,max(.8,math.sqrt(island.area)/8)),quad_segs=8).intersection(island.buffer(-.26)))
  if soil.area>2:add('Soil',soil);bedSites.append((f'Pocket{n}',soil))
 # Place a generic garden bench within the authored patio where there is sufficient floor and no native access claims.
 for f in [.12,.60]:
  pt=per.interpolate(f,normalized=True)
  area=walk.buffer(-.72)
  if area.is_empty:continue
  pp=nearest_points(pt,area)[1];center=np.array(pp.coords[0]);t1=np.array(per.interpolate((f-.006)%1,normalized=True).coords[0]);t2=np.array(per.interpolate((f+.006)%1,normalized=True).coords[0]);vec=t2-t1
  if np.linalg.norm(vec)<.1:continue
  vec/=np.linalg.norm(vec);normal=np.array([-vec[1],vec[0]])
  if np.dot(normal,np.array(island.centroid.coords[0])-center)<0:normal=-normal
  bp=Polygon([center+vec*x+normal*y for x,y in [(-1.1,-.38),(-1.1,.38),(1.1,.38),(1.1,-.38)]])
  if walk.buffer(-.08).covers(bp):benches.append((center,vec,normal))
  if len(benches)>=12:break
for n,p in enumerate(sorted(polys(pockets),key=lambda p:-p.area)):
 if p.area>=50:patioGarden(p,n+1)
# Broad, outward-facing game courtyards and sports-side decorative terrace.
# These are designed areas/green islands, not exact local street or school routes.
land=use.difference(school.convex_hull.buffer(.22))
def localDeck(name,poly,margin,inner=False):
 area=clean(poly.intersection(land))
 if area.area<10:return
 # Compose broad shallow pavement with clearly defined edges; leave all source/stock paths untouched.
 if margin:area=clean(area.buffer(-margin,quad_segs=5))
 if area.area<13:return
 add('Asphalt' if name in ('CourtsRest','WestGarden') else ('KG238Paving' if name=='Front' else 'CourtWalk'),area);patios.append((name,area))
 return area
dFront=localDeck('Front',roundpoly([(343,415),(353,407),(407,406),(430,409),(465,406),(506,405),(538,409),(548,420),(539,426),(476,414),(420,415),(356,426)],1.5),.6)
# Use visually readable terraces instead of a generic continuous footway linking actual entrances.
dSport=localDeck('SportGardenTerrace',roundpoly([(375,505),(392,505),(404,507),(447,507),(468,505),(483,505),(485,510),(472,514),(398,514),(375,511)],1.2),.55)
dWest=localDeck('WestGarden',roundpoly([(334,434),(341,427),(352,425),(359,444),(354,463),(365,485),(370,490),(362,494),(352,481),(340,454)],1.1),.6)
dEast=localDeck('EastGarden',roundpoly([(548,421),(557,423),(566,437),(570,451),(562,462),(551,464),(544,458),(554,444)],1.3),.65)
dCourts=localDeck('CourtsRest',roundpoly([(379,575),(405,574),(416,575),(432,576),(437,578),(405,579),(379,578)],.65),.15)
# Broad green strips and cohesive outer gardens in the unchanged game spaces: use architecture-derived masks only,
# not the actual parcel perimeter or any access details. These islands visually break up the bare green plane.
outerDesign=[
 ('NorthGarden',roundpoly([(346,412),(356,406),(409,405),(429,407),(462,405),(505,404),(540,407),(544,412),(532,414),(481,411),(450,411),(382,412),(350,417)],1.2)),
 ('WestLawn',roundpoly([(337,441),(345,436),(352,444),(352,467),(366,487),(369,497),(362,500),(344,485),(330,456)],1.2)),
 ('EastLawn',roundpoly([(540,413),(555,418),(569,431),(574,454),(564,469),(553,472),(556,461),(560,444),(551,431),(539,426)],1.3)),
 ('SportNorthGrove',roundpoly([(375,496),(399,497),(420,500),(446,501),(467,498),(490,494),(494,502),(474,505),(446,506),(396,504),(375,504)],1.2)),
 ('SportWest',roundpoly([(365,518),(372,518),(374,542),(373,560),(374,579),(371,587),(363,578),(363,556),(365,542)],1.5)),
 ('SportEast',roundpoly([(490,533),(503,524),(512,529),(506,545),(500,561),(490,579),(480,590),(472,585),(481,576),(490,558)],1.6)),
 ('CourtGarden',roundpoly([(413,570),(446,570),(464,572),(469,579),(457,591),(447,591),(445,581),(431,575),(410,576)],1.1))]
deckAll=union([p for _,p in patios])
for name,desired in outerDesign:
 q=clean(desired.intersection(land).difference(deckAll.buffer(.72)).buffer(-.4,quad_segs=4))
 if q.area<10:continue
 add('Grass',q);gardenZones.append((name,q,False))
 for p in polys(q):
  if p.area<25:continue
  # The engineered edges are garden art contours only; no copying of existing fences or route geometry.
  c=clean(p.boundary.buffer(.083,quad_segs=2).intersection(land))
  add('Curb',c)
  bd=p.buffer(-.9)
  if bd.area<8:continue
  for t in ([.10,.36,.65,.87] if bd.area>100 else [.24,.68]):
   pt=p.exterior.interpolate(t,normalized=True);loc=nearest_points(pt,bd)[1]
   bed=clean(loc.buffer(1.7 if bd.area>120 else 1.15,quad_segs=7).intersection(p.buffer(-.23)))
   if bed.area>=1.8:bedSites.append((name,bed));add('Soil',bed)
# Public photographs supplied by Artem confirm orange flower rows. These artistic flower ribbons run only through our
# new landscape areas, not along any real access/security line. Shared original 4K atlas, no imported photos.
flowerSites=[]
for points in [[(351,414.5),(363,412.0),(382,413.3),(404,413.2),(412,414.4)],[(389,503.8),(405,505.2),(423,505.15),(444,505.1),(457,504.8)],[(408,574.5),(423,575.0),(434,575.8)]]:
 bg=clean(project(LineString(points).buffer(.79,cap_style=1,join_style=1,quad_segs=5)).intersection(land.buffer(-.3)))
 for f in polys(bg):
  if f.area<4:continue
  add('Soil',f);flowerSites.append(f)
  add('Curb',clean(f.boundary.buffer(.09,cap_style=2,join_style=1).intersection(use)))
# Plan materials disjoint in every tile, all existing surfaces/reserved kept intact.
surf={};rest=use
for k in ['Curb','Soil','KG238Paving','CourtWalk','Asphalt','Grass']:
 if not raw[k]:continue
 p=clean(union(raw[k]).intersection(rest));p=clean(union([q for q in polys(p)if q.area>.025]))
 surf[k]=p;rest=clean(rest.difference(p.buffer(.004)))
# Nature composition: specific art islands, not exact real canopy/closed yard scheme. All sources approved Park4K meshes.
# Use deterministic farthest-space placements (not random scattering) with physically plausible clearance and layered grove heights.
plants=[];treePositions=[]
def addPlant(pos,kind,sz,zone,witness):
 pt=Point(*pos);tree=kind in ('Park4K_Leafy','Park4K_LeafyWide','Park4K_PineYoung','Park4K_PineTall')
 r=(1.72 if kind=='Park4K_Leafy'else 2.0) if tree else .67
 dist=5.0 if tree else 1.45
 if reserve.distance(pt)<(2.6 if tree else .65)or wall.distance(pt)<(max(2.8,r*sz+1) if tree else .9):return False
 if any(math.dist(pos,p)<(3.2 if tree else 1.7)for p in oldplants):return False
 if any(math.dist(pos,p['worldXZ'])<((max(2.8,r*sz+1.25)) if tree and 'Shrub'not in p['kind']and 'Hedge'not in p['kind']else (1.3 if not tree else 2.15))for p in plants):return False
 plants.append({'id':f'SchoolArt_{len(plants)+1:03d}','kind':kind,'worldXZ':[round(float(t),3)for t in pos],'yaw':float((len(plants)*37)%360),'scale':float(sz),'zone':zone,'witness':witness,'existingTreeExclusionM':3 if tree else 1.5})
 if tree:treePositions.append(pos)
 return True
# Deterministic field of possible centre points in each curated island, not a map of existing trees.
for name,g,inside in gardenZones:
 candidate=clean(g.intersection(surf['Grass']).buffer(-1.35,quad_segs=3))
 if candidate.area<8:continue
 for gp in sorted(polys(candidate),key=lambda p:-p.area):
  if gp.area<12:continue
  minx,minz,maxx,maxz=gp.bounds;pts=[]
  for x in np.arange(minx+.6,maxx,2.4):
   for z in np.arange(minz+.8,maxz,2.4):
    p=Point(x,z)
    if gp.buffer(-.15).covers(p) and wall.distance(p)>3 and reserve.distance(p)>3 and all(math.dist((x,z),q)>4.4 for q in treePositions):pts.append((x,z))
  wanted=min(9,max(1,int(gp.area/(94 if inside else 68))))
  for j in range(wanted):
   if not pts or len(treePositions)>=56:break
   now=max(pts,key=lambda p:min(min([math.dist(p,t) for t in treePositions],default=50),gp.boundary.distance(Point(p))*2.0))
   kind='Park4K_LeafyWide' if (len(treePositions)%3)!=1 else 'Park4K_Leafy'
   scale=(.92+(len(treePositions)%4)*.08) if inside else (1.02+(len(treePositions)%4)*.07)
   addPlant(now,kind,scale,name,'Artistic general leafy garden grouping prompted by public visual style; not a record of actual school planting or location')
   pts=[p for p in pts if math.dist(p,now)>5.5]
# Coherent larger grove compositions in the remaining open art landscape. Public-wide views confirm pines
# and leafy crowns; geometry is an original stylized grouping, not a reconstruction of actual positions.
groves=[
 ('PineGroveArt',rect(531,417,569,467),True),
 ('OuterMixedArt',rect(334,420,368,491),False),
 ('SportGroveArt',rect(472,486,509,532),True),
 ('SportWestArt',rect(365,518,378,580),False),
 ('SportEastArt',rect(480,533,510,592),False),
 ('NorthLawnArt',rect(376,398,524,417),True)]
hard=union([surf[k]for k in ('Curb','Soil','KG238Paving','CourtWalk','Asphalt')if k in surf])
for name,g,pine in groves:
 q=clean(g.intersection(land).difference(hard.buffer(1.35)).buffer(-1.0))
 if q.is_empty:continue
 pts=[]
 minx,minz,maxx,maxz=q.bounds
 for x in np.arange(minx+.6,maxx,2.4):
  for z in np.arange(minz+.9,maxz,2.4):
   pt=Point(x,z)
   if q.covers(pt)and wall.distance(pt)>3.5 and reserve.distance(pt)>3.0 and all(math.dist((x,z),p)>5.0 for p in treePositions):pts.append((x,z))
 target=min(12,max(2,int(q.area/35)))
 for j in range(target):
  if not pts or len(treePositions)>=48:break
  xy=max(pts,key=lambda p:min(min([math.dist(p,t)for t in treePositions],default=20),q.boundary.distance(Point(p))*2.0))
  kind=('Park4K_PineTall' if j%3!=2 else 'Park4K_PineYoung')if pine and j%4!=3 else ('Park4K_LeafyWide' if j%2==0 else 'Park4K_Leafy')
  sc=.90+.11*(j%3);addPlant(xy,kind,sc,name,'Public exterior reference confirms mixed pines and broadleaf silhouette; art grove arrangement, no exact site tree map')
  pts=[p for p in pts if math.dist(p,xy)>5.5]
# Low hedges and shrub clusters are deliberately restricted to the authored planter patches.
for zone,b in bedSites:
 q=clean(b.intersection(surf['Soil']).difference(union(flowerSites).buffer(.35)).buffer(-.3,quad_segs=3))
 if q.area<1:continue
 for w in polys(q):
  if len(plants)-len(treePositions)>=88:break
  minx,minz,maxx,maxz=w.bounds;pp=[]
  for x in np.arange(minx+.12,maxx,1.35):
   for z in np.arange(minz+.12,maxz,1.35):
    if w.covers(Point(x,z)):pp.append((x,z))
  if not pp:pp=[w.representative_point().coords[0]]
  cc=np.array(w.centroid.coords[0]);pp.sort(key=lambda t:np.linalg.norm(np.subtract(t,cc)))
  # Clustered, low public-style ornamental beds; exact species/positions not claimed.
  for j,t in enumerate(pp[:max(1,min(6,int(w.area/1.5)+1))]):
   kind='Park4K_Hedge' if j%3==0 else 'Park4K_Shrub';addPlant(t,kind,.72+.12*(j%3),zone,'Public facade photo confirms low linear greenery; artistic low shrub groups, not measured planting plan')
# Add several generic benches and dark landscape lamps only on authored art terrace and not at entrances.
def placeOnDeck(deck,count):
 if deck is None:return
 w=deck.intersection(surf.get('CourtWalk',Polygon()).union(surf.get('KG238Paving',Polygon()))).buffer(-.95)
 if w.is_empty:return
 minx,minz,maxx,maxz=w.bounds
 # Prefer near edges; no connection to real doors or route.
 cand=[np.array(p.coords[0])for q in polys(w)for p in [q.representative_point()]]
 for x in np.arange(minx+2,maxx,7):
  for z in np.arange(minz+2,maxz,7):
   if w.covers(Point(x,z)):cand.append(np.array([x,z]))
 added=0
 for xy in cand:
  if added>=count:break
  if any(np.linalg.norm(xy-p[0])<8.0 for p in benches):continue
  t=dx/np.linalg.norm(dx);n=np.array([-t[1],t[0]])
  fp=Polygon([xy+t*a+n*b for a,b in [(-1.07,-.35),(-1.07,.35),(1.07,.35),(1.07,-.35)]])
  if w.buffer(.45).covers(fp):benches.append((xy,t,n));lanterns.append(xy+n*1.05);added+=1
placeOnDeck(dSport,4);placeOnDeck(dFront,3);placeOnDeck(dWest,1)
h={'Curb':.12,'Soil':.066,'KG238Paving':.074,'CourtWalk':.074,'Asphalt':.071,'Grass':.054}
mesh=defaultdict(lambda:[[],[],{}]);errors=[];probes=[]
# Geometry grouped 64–128m by slot. Native grass and terrain physics continue. Broad pavement only receives light physical shell.
def emit(verts,mat,coll=False,name=None):
 avg=np.mean(verts,axis=0);cell=tuple(map(int,avg[[0,2]]//1024));s=tuple(map(int,(avg[[0,2]]-np.multiply(cell,1024))//64))
 desc=(name or mat)+f'_{s[0]}_{s[1]}';v,ii,d=mesh[(cell,mat,desc,int(coll))]
 for p in verts:
  a=(round(p[0]-1024*cell[0],4),round(p[1],4),round(p[2]-1024*cell[1],4),round(p[0] if mat=="KG238Paving" else p[0]/4,5),round(p[2] if mat=="KG238Paving" else p[2]/4,5))
  if a not in d:d[a]=len(v);v.append(a)
  ii.append(d[a])
def top(mat,geom,y,solid=False,name=None):
 for cx,cz in [(0,1),(1,1),(0,2),(1,2)]:
  q=clean(geom.intersection(box(cx*1024,cz*1024,(cx+1)*1024,(cz+1)*1024)))
  for p in polys(q):
   if p.area<.001:continue
   tr=tris(p);total=0
   for g in tr:
    if g.area<.0000006:continue
    a=list(g.exterior.coords)[:3];u,v,w=a
    if (v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])>0:a.reverse()
    emit([(x,y,z)for x,z in a],mat,solid,name);total+=g.area
   errors.append(abs(total-p.area))
for k,p in surf.items():
 top('SchoolGardenCurb' if k=='Curb'else k,p,h[k])
 if k in ('KG238Paving','CourtWalk','Asphalt','Curb'):
  shell=clean(union([g.simplify(.04,preserve_topology=True).intersection(g)for g in polys(p)if g.area>.05]))
  top('PhysicsOnly',shell,h[k],True,'SGArt_Collider')
  for g in polys(shell):
   if g.area>12:
    pt=max(tris(g),key=lambda t:t.area).centroid;probes.append({'mat':k,'worldXZ':[round(pt.x,3),round(pt.y,3)],'basePlusY':h[k],'cell':[int(pt.x//1024),int(pt.y//1024)]})
for cx,cz in [(0,1),(1,1),(0,2),(1,2)]:
 clip=clean(surf.get('Curb',Polygon()).intersection(box(cx*1024,cz*1024,(cx+1)*1024,(cz+1)*1024)))
 for p in polys(clip):
  for ring in [p.exterior,*p.interiors]:
   for a,b in zip(ring.coords,list(ring.coords)[1:]):
    if math.dist(a,b)<.025:continue
    # Ignore artificial tile-face edge of the trimmed side; true exterior walls meet on the seam.
    if any(abs(a[k]-v)<.001 and abs(b[k]-v)<.001 for k,v in [(0,cx*1024),(0,(cx+1)*1024),(1,cz*1024),(1,(cz+1)*1024)]):continue
    v=[(a[0],.065,a[1]),(a[0],.12,a[1]),(b[0],.12,b[1]),(b[0],.065,b[1])]
    emit([v[0],v[1],v[2]],'SchoolGardenCurb',False,'GardenCurbSide');emit([v[0],v[2],v[3]],'SchoolGardenCurb',False,'GardenCurbSide')
# Low-poly ornamental garden furniture: generic park-style, no operational structures.
def cuboid(c,t,n,x1,x2,z1,z2,y1,y2,k,name):
 v=[]
 for z in [z1,z2]:
  for yy in[y1,y2]:
   for x in[x1,x2]:
    p=c+t*x+n*z;v.append((p[0],yy,p[1]))
 for q in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(2,6,7,3),(0,4,6,2)]:
  for a,b,d in [(q[0],q[1],q[2]),(q[0],q[2],q[3])]:emit([v[a],v[b],v[d]],k,False,name)
actualBenches=[]
for c,t,n in benches[:17]:
 if reserve.distance(Point(*c))<1.1:continue
 if any(math.dist(c,p['worldXZ'])<1.1 for p in plants):continue
 for u in [-.8,.8]:
  cuboid(c,t,n,u-.04,u+.04,-.24,.24,.075,.46,'Steel','GardenBench')
  cuboid(c,t,n,u-.035,u+.035,.18,.24,.46,.91,'Steel','GardenBench')
 for j in range(4):cuboid(c,t,n,-1.02,1.02,-.26+j*.137,-.143+j*.137,.47,.525,'Timber','GardenBench')
 for j in range(3):cuboid(c,t,n,-1.02,1.02,.21,.27,.68+j*.102,.768+j*.102,'Timber','GardenBench')
 actualBenches.append([round(float(x),3)for x in c])
# A broadly continuous low decorative landscape ribbon around the big art terrace.
# This is a stylized garden frame, NOT a reconstruction of actual institutional fence limit/access.
# Panels have no locks, gates, gaps by access, dimensions of real barriers or collision.
# Reuse existing material SchoolFence and a low-cost art module local to these terraces.
fenceSegments=[]
frameDesired=project(LineString([(377,503.7),(394,503.7),(412,505.7),(449,505.7),(468,503.9),(482,503.9)]))
# Preserve the existing ornamental R2 sports screen; only place new art ornament on the opposite landscape ribbon if free.
line=frameDesired.difference(reserve.buffer(.55)).intersection(use)
def lineparts(g):
 return [g]if g.geom_type=='LineString'and g.length>0 else [p for q in getattr(g,'geoms',[])for p in lineparts(q)]
def tube(a,b,r,mat='SchoolFence',name='GardenRail',sides=4):
 a=np.array(a);b=np.array(b);d=b-a;L=np.linalg.norm(d)
 if L<.012:return
 d/=L;ref=np.array([0.,1.,0.])
 if abs(np.dot(ref,d))>.9:ref=np.array([1.,0.,0.])
 u=np.cross(d,ref);u/=np.linalg.norm(u);v=np.cross(d,u);aa=[a+r*(math.cos(k*2*math.pi/sides)*u+math.sin(k*2*math.pi/sides)*v)for k in range(sides)];bb=[p+b-a for p in aa]
 for j in range(sides):l=(j+1)%sides;emit([aa[j],aa[l],bb[l]],mat,False,name);emit([aa[j],bb[l],bb[j]],mat,False,name)
# To keep geometry inexpensive and sculptural, no fine curls here: same photographed motif of vertical rods and upper crossing wave band.
for ll in lineparts(line):
 if ll.length<9.5:continue
 sections=max(1,int(ll.length/2.5))
 for j in range(sections):
  pa=np.array(ll.interpolate(ll.length*j/sections).coords[0]);pb=np.array(ll.interpolate(ll.length*(j+1)/sections).coords[0]);length=np.linalg.norm(pb-pa)
  if length<1.3 or length>3.1:continue
  if not use.buffer(-.25).covers(LineString([pa,pb])):continue
  def Z(t,y):a=pa+(pb-pa)*t;return [a[0],y,a[1]]
  # The row itself visually frames the planter terrace, not the physical boundary.
  tube(Z(0,.055),Z(0,1.18),.027,name='GardenRailPosts',sides=6)
  if j==sections-1:tube(Z(1,.055),Z(1,1.18),.027,name='GardenRailPosts',sides=6)
  for y in [.18,.67,1.14]:tube(Z(0,y),Z(1,y),.014,name='GardenRailBars')
  for t in np.linspace(.08,.92,9):tube(Z(t,.18),Z(t,.67),.010,name='GardenRailBars')
  for sign in (-1,1):
   a=[Z(t,.91+sign*.16*math.sin(4*math.pi*t))for t in np.linspace(0,1,17)]
   for x,z in zip(a,a[1:]):tube(x,z,.009,name='GardenRailOrnament')
  fenceSegments.append([pa.tolist(),pb.tolist()])
# Dark decorative lamp motif from visual reference; artistic placement in garden, no security lighting.
lights=0
for c in lanterns[::2]:
 if reserve.distance(Point(*c))<.8 or not surf['CourtWalk'].union(surf['KG238Paving']).buffer(-.25).covers(Point(*c)):continue
 t=dx/np.linalg.norm(dx);n=np.array([-t[1],t[0]])
 cuboid(c,t,n,-.05,.05,-.05,.05,.074,2.75,'Steel','GardenLantern')
 cuboid(c,t,n,-.10,.10,-.10,.10,.074,.30,'Steel','GardenLantern')
 for u in [0,-.24,.24]:
  c2=c+t*u;h=2.74 if u else 2.96
  if u:cuboid(c,t,n,min(0,u),max(0,u),-.018,.018,2.53,2.58,'Steel','GardenLantern')
  cuboid(c2,t,n,-.075,.075,-.075,.075,h-.12,h+.12,'PaintedLine','GardenLanternGlass')
  cuboid(c2,t,n,-.10,.1,-.10,.1,h+.12,h+.16,'Steel','GardenLantern')
 lights+=1
# Flowers: reusable texture cards with true 4096² atlas. Explicit atlas UVs, no duplicated texture per bed.
# Crossed staggered quads render leafy clumps with orange blossoms from near-ground; no physical meshes.
def emitFlower(verts,uvs):
 avg=np.mean(verts,axis=0);cell=tuple(map(int,avg[[0,2]]//1024));s=tuple(map(int,(avg[[0,2]]-np.multiply(cell,1024))//64))
 v,ii,d=mesh[(cell,'SchoolMarigold',f'MarigoldBed_{s[0]}_{s[1]}',0)]
 for p,uv in zip(verts,uvs):
  a=(round(p[0]-1024*cell[0],4),round(p[1],4),round(p[2]-1024*cell[1],4),float(uv[0]),float(uv[1]))
  if a not in d:d[a]=len(v);v.append(a)
  ii.append(d[a])
flowerCount=0
for site in flowerSites:
 q=clean(site.intersection(surf['Soil']).buffer(-.18))
 for w in polys(q):
  if w.area<1:continue
  minx,minz,maxx,maxz=w.bounds
  for x in np.arange(minx+.18,maxx,.48):
   for z in np.arange(minz+.14,maxz,.51):
    pt=Point(x,z)
    if flowerCount>=320:break
    if not w.covers(pt) or any(math.dist((x,z),p['worldXZ'])<.55 for p in plants):continue
    tile=(flowerCount*3)%4;u0=(tile%2)*.5+.007;u1=u0+.486;v0=(1-tile//2)*.5+.007;v1=v0+.486
    height=.27+.035*(flowerCount%5);width=.49+.038*(flowerCount%4);theta=(flowerCount*37%180)*math.pi/180
    for az in (theta,theta+math.pi/2):
     v=np.array([math.cos(az),math.sin(az)])*width/2.;ca=np.array([x,z])-v;cb=np.array([x,z])+v
     a=(ca[0],.065,ca[1]);b=(cb[0],.065,cb[1]);c=(cb[0],.065+height,cb[1]);d=(ca[0],.065+height,ca[1])
     emitFlower([a,b,c],[(u0,v0),(u1,v0),(u1,v1)]);emitFlower([a,c,d],[(u0,v0),(u1,v1),(u0,v1)])
    flowerCount+=1
def packS(s):q=s.encode();return struct.pack('<H',len(q))+q
files=[]
for cell in sorted(set(k[0]for k in mesh)):
 parts=[(k,v)for k,v in mesh.items()if k[0]==cell and v[1]];f=BytesIO();f.write(struct.pack('<4sII',b'RDS4',1,len(parts)))
 for (_,mat,name,coll),(v,ii,_) in parts:
  for s in [name+'_'+mat,mat,'']:f.write(packS(s))
  f.write(struct.pack('<BBII',coll,0,len(v),len(ii)));f.write(np.array(v,dtype='<f4').tobytes());f.write(np.array(ii,dtype='<u4').tobytes())
 name='School36Landscape_%d_%d.bytes'%cell;b=f.getvalue();(G/name).write_bytes(b);files.append({'file':name,'cell':cell,'originWorldXZ':[1024*q for q in cell],'sha256':hashlib.sha256(b).hexdigest(),'length':len(b),'groups':[{'mat':k[1],'triangles':len(v[1])//3,'collisionOnly':bool(k[3])}for k,v in parts]})
areas={k:round(p.area,3)for k,p in surf.items()};over={k:round(p.intersection(reserve).area,6)for k,p in surf.items()};pair=max((a.intersection(b).area for a,b in itertools.combinations(surf.values(),2)),default=0)
assert max(over.values())<.05 and pair<.1 and all(len(f['groups'])<400 for f in files)
write(G/'placements.json',{'frame':'Unity world XZ. Fictional curated landscaping, not a measured real planting layout.','placements':plants})
guards[str((Root/'City.bytes').relative_to(R))]=hashlib.sha256((Root/'City.bytes').read_bytes()).hexdigest();guards[str((R/'Game/Assets/City/ManualEdits.asset').relative_to(R))]=hashlib.sha256((R/'Game/Assets/City/ManualEdits.asset').read_bytes()).hexdigest()
M={'schema':'School36LandscapeArtR3/1','frame':'RDS4 cell local X/Z, y above current ground; yaw0. All placements world XZ. Scoped SchoolFence built artistic garden rail only, no access or security infrastructure.','resources':files,'sourceGuards':guards,'surfaceAreaM2':areas,'surfaceOverlapM2':over,'maxPairOverlapM2':pair,'numPark4K':len(plants),'plantCounts':dict(Counter(p['kind']for p in plants)),'gardens':len(gardenZones),'patios':len(patios),'benches':len(actualBenches),'lanterns':lights,'gardenRailPanels':len(fenceSegments),'railLengthM':round(sum(math.dist(p,q)for p,q in fenceSegments),1),'marigoldClumps':flowerCount,'placementSHA256':hashlib.sha256((G/'placements.json').read_bytes()).hexdigest(),'materialsMapping':{'SchoolFence':'Kemerovo/SchoolSports/SchoolFence','CourtWalk':'Kemerovo/ApprovedWalks/CourtWalk','KG238Paving':'Kemerovo/ApprovedWalks/KG238Paving','SchoolGardenCurb':'Kemerovo/SchoolSports/SchoolGardenCurb','SchoolMarigold':'Kemerovo/SchoolSports/SchoolMarigold'},'fictionalArtLayout':True,'noExactInstitutionalAccessOrPerimeter':True}
write(G/'manifest.json',M);write(Q/'probes.json',{'surface':probes});write(Q/'geometry.json',{'overlapExistingM2':over,'maxSurfacePairOverlapM2':pair,'maxTessellationAreaErrorM2':max(errors),'geomValid':all(q.is_valid for q in surf.values()),'nativeUnityRuns':0})
print('LANDSCAPE',areas,'plantCounts',M['plantCounts'],'gardenRail',M['gardenRailPanels'],M['railLengthM'],'benches',M['benches'],'lamps',M['lanterns'],'files',[(r['file'],len(r['groups']),sum(p['triangles']for p in r['groups']))for r in files],'ray',len(probes),'overlap',over)
