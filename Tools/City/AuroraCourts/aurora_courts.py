#!/usr/bin/env python3
"""Aurora quarter terrain stage. Input: frozen KMC1 source reference + surveyed layout.
All coordinates are metres in a local avenue-aligned basis, converted to XZ.
Original street axes are kept and stock pieces outside the scope retained at native width.
"""
from pathlib import Path
import hashlib,json,math,random,struct,uuid,os,sys,subprocess,tempfile
from shapely import constrained_delaunay_triangles,make_valid
from shapely.geometry import Polygon,LineString,Point,box,GeometryCollection,MultiPolygon
from shapely.ops import unary_union,transform,substring,nearest_points
from shapely.geometry.polygon import orient
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
# Explicit destination keeps regeneration reversible: no automatic modification of a checkout.
if len(sys.argv)==2:
 dest=Path(sys.argv[1]).resolve();dest.mkdir(parents=True,exist_ok=True)
 def raw_groups(b):
  records={};at=12
  for _ in range(struct.unpack_from('<I',b,8)[0]):
   start=at;n=struct.unpack_from('<H',b,at)[0];name=b[at+2:at+2+n].decode()
   for _ in range(3):n=struct.unpack_from('<H',b,at)[0];at+=2+n
   _,__,nv,ni=struct.unpack_from('<BBII',b,at);at+=10+nv*20+ni*4;records[name]=b[start:at]
  return records
 with tempfile.TemporaryDirectory(prefix='evo-aurora-repro-') as tmp:
  a=Path(tmp)/'base';b=Path(tmp)/'trim';a.mkdir();b.mkdir()
  subprocess.check_call([sys.executable,__file__,str(a),'base'])
  subprocess.check_call([sys.executable,__file__,str(b),'trim'])
  for z in [1,2]:
   name=f'AuroraCourt_0_{z}.bytes';old=raw_groups((a/name).read_bytes());new=raw_groups((b/name).read_bytes())
   assert old['Проезды и парковки Авроры']==new['Проезды и парковки Авроры']
   if z==1:old['Тротуары Авроры']=new['Тротуары Авроры']
   data=struct.pack('<4sII',b'RDS4',1,len(old))+b''.join(old.values())
   if z==1:
    from append_91_connectors import append
    data=append(data)
   (dest/name).write_bytes(data)
   (dest/(name+'.meta')).write_bytes((b/(name+'.meta')).read_bytes())
  for name in ['court_manifest.json','court-plan.png']:(dest/name).write_bytes((b/name).read_bytes())
 print('Reconstructed both stages in',dest)
 sys.exit(0)
if len(sys.argv)!=3 or sys.argv[2] not in ('base','trim'):raise SystemExit('Usage: python3 aurora_courts.py OUTPUT_DIRECTORY')
W=Path(sys.argv[1]).resolve();OUT=W;OUT.mkdir(parents=True,exist_ok=True)
BASE_APRON=sys.argv[2]=='base'
SRC=json.loads((HERE/'reference.json').read_text())
O=SRC['origin'];F=SRC['forward'];D=SRC['inward']
def uv(p):return ((p[0]-O[0])*F[0]+(p[1]-O[1])*F[1],(p[0]-O[0])*D[0]+(p[1]-O[1])*D[1])
def world(p):return (O[0]+p[0]*F[0]+p[1]*D[0],O[1]+p[0]*F[1]+p[1]*D[1])
def parts(g,kind):
 if g.is_empty:return []
 if g.geom_type==kind:return [g]
 if hasattr(g,'geoms'):return [k for o in g.geoms for k in parts(o,kind)]
 return []
def polys(g):return parts(make_valid(g),'Polygon')
def lines(g):return [l for l in parts(g,'LineString') if l.length>.025]
def U(a):return unary_union(a) if a else GeometryCollection()
def roundpoly(p,R=1.5):return p.buffer(-R,join_style=1,quad_segs=5).buffer(R,join_style=1,quad_segs=5) if p.area>R*R*8 else p
def plate(x0,y0,x1,y1,r=1.4):return roundpoly(box(x0,y0,x1,y1),r)
def curve(pts,r=3):
 final=[pts[0]]
 for i in range(1,len(pts)-1):
  a,b,c=pts[i-1:i+2];u=math.dist(a,b);v=math.dist(c,b)
  if u<.01 or v<.01:continue
  q=min(u*.4,v*.4,r)
  e=(b[0]+(a[0]-b[0])*q/u,b[1]+(a[1]-b[1])*q/u);f=(b[0]+(c[0]-b[0])*q/v,b[1]+(c[1]-b[1])*q/v)
  final.append(e)
  for j in range(1,9):
   t=j/8;final.append(((1-t)**2*e[0]+2*t*(1-t)*b[0]+t*t*f[0],(1-t)**2*e[1]+2*t*(1-t)*b[1]+t*t*f[1]))
 final.append(pts[-1]);return LineString(final)
def strip(pts,w,r=3,cap=1):return curve(pts,r).buffer(w/2,quad_segs=5,cap_style=cap,join_style=1)
def cord(line,w0,w1,w2=None):
 # Native width taper at both ends, full width throughout the remainder.
 if line.length<.05:return GeometryCollection()
 if w2 is None:w2=w0
 n=max(2,math.ceil(line.length/1.5));q=min(6,line.length*.30);left=[];right=[]
 for i in range(n+1):
  t=line.length*i/n;p=line.interpolate(t); a=line.interpolate(max(0,t-.11));b=line.interpolate(min(line.length,t+.11));dx=b.x-a.x;dz=b.y-a.y;L=math.hypot(dx,dz)
  weight=1 if t>=q else t/q; weight2=1 if line.length-t>=q else (line.length-t)/q
  width=w1
  if weight<1:width=w0+(w1-w0)*(weight*weight*(3-2*weight))
  if weight2<1:width=w2+(w1-w2)*(weight2*weight2*(3-2*weight2))
  if L<1e-8:continue
  x,z=p.x,p.y;nx=-dz/L*width/2;nz=dx/L*width/2
  left.append((x+nx,z+nz));right.append((x-nx,z-nz))
 return make_valid(Polygon(left+right[::-1]))
# Avoid all existing detailed 95/97 courtyard geometry, retail to the west, school east, garden itself.
scope=Polygon([(5.9,3.8),(232.0,3.8),(232.0,58),(258.6,58),(258.6,83),(294.9,83),(294.9,228.5),(288,228.5),(288,229.9),(5.9,234.7)])
fence=Polygon([uv(p) for p in [(674.929,1924.257),(702.605,1980.056),(803.802,1931.908),(767.409,1869.527),(762.903,1869.376),(710.251,1895.15),(692.238,1891.815),(688.073,1912.966),(676.585,1918.664)]])
# Service yard access reaches the outside of fence but no surface or vegetation crosses it.
scope=scope.difference(fence.buffer(.25))
houses={h['id']:Polygon([uv(p) for p in h['rings'][0]]).buffer(0) for h in SRC['houses']}
selected=('194199482368','89918309376','89918219264','89918242816','89918227456','89918233600','89918318592','194199488512','369652520960','89918220288')
allhouse=U([p for p in houses.values() if p.intersects(scope)])
arch=strip([(201.6,190.5),(202.3,234.6)],4.45,0,2)
# keep the model arch open under the building; exact source road still width 3.5
car_buildings=U([p.buffer(.10) if k!='89918233600' else p.buffer(.10).difference(arch) for k,p in houses.items() if p.intersects(scope)])
# Small detached service shed in actual satellite (brown flat roof west inside U-court). It is only an exterior shell.
shed=Polygon([(210.8,107.3),(224.0,107.2),(224.3,114.3),(211.0,114.7)])
car_buildings=U([car_buildings,shed.buffer(.75)])
mask=scope.difference(allhouse.buffer(.03)).difference(shed.buffer(.08))
# source control exact cell variants; school church side road IDs never suppressed
ids={'194385459200','194385473536','194385475584','194385477632','194385479680','194385480704','194385483776','428985722880','428985723904','428985850880','470558678016','1240276422656','1240276500480','1363121981440','1363121983488'}
removed={'428985722880','428985850880','1363121981440'}
control=[];asphalt=[]
for road in SRC['roads']:
 if road['id'] not in ids:continue
 L=LineString([uv(p) for p in road['points']]);inside=lines(L.intersection(scope));outside=lines(L.difference(scope))
 if not inside:continue
 control.append(dict(**road,outside=[[[*world(p)] for p in l.coords] for l in outside]))
 if road['id'] in removed:continue
 for l in inside:
  # Whole access width on the residential drive. Narrow existing 93/93A throat stays clear.
  w=3.5 if road['id'] in {'1240276500480','1240276422656'} else 4.9 if road['id'] in {'194385479680','194385477632','1363121983488'} else 5.3
  if road['id']=='194385480704':
   # Keep unchanged narrow part between 93A and 93, smooth actual throat.
   coords=list(l.coords); split=lines(l.intersection(box(103,-20,120,41)))
   if split:
    for a in lines(l.difference(box(103,-20,120,41))):asphalt.append(cord(a,3.5,w,3.5))
    asphalt.extend(cord(a,3.5,3.40,3.5) for a in split);continue
  asphalt.append(cord(l,3.5,w))
# Reroute 91 former centerline through the house, keep every outer access connection.
# Southern driveway originates at same stock road seam; no interruption of neighboring retail street.
source91=next(x for x in control if x['id']=='428985722880')
entry=uv(source91['outside'][0][-1]);
if entry[0]<5:entry=uv(source91['outside'][0][0])
assert abs(entry[0]-5.9)<.02, entry
asphalt += [cord(curve([entry,(10.6,31.0),(10.9,46.4),(14.0,55.0),(22.5,56.2),(39,55.5),(48.5,51.3),(54.6,43),(60.7,34)],3.5),3.5,5.2,3.5)]
# Twin connection to frontage and 91/91a inner lane.
asphalt += [strip([(13.6,55),(15.5,72),(20.5,93.1),(22.9,108.8)],4.7,4.0), strip([(52,48),(57.0,57),(61,75),(54.9,83)],4.9,4), strip([(54.9,83),(52,93),(49,99)],4.2,4)]
# Satellite-confirmed parking developments, with clear lanes beside each row.
parking=[]
def park(x0,y0,x1,y1,axis='s',stripe=True,r=1.3):
 p=plate(x0,y0,x1,y1,r);parking.append((p,(x0,y0,x1,y1,axis,stripe)))
 return p
# Front alignment shifted for 91 to accommodate user's manually placed L-shaped building.
park(36.5,19,53.0,35.6,'d',True);park(6.7,56.5,14.7,81.0,'d',True); park(41.8,42,52,55.1,'d',True)
asphalt += [strip([(50.3,34.9),(53.6,39),(54.6,43)],4.4,2.0)]
# 93A frontage, and front parking behind existing main avenue sidewalk.
park(57.7,16.3,82.4,32.8,'s',True);park(63.3,35.2,75.2,47.5,'d',True);park(57.6,77.5,76.4,84.6,'s',False)
park(119,6.8,158.7,13.2,'s',True);park(180.5,8.0,213,13.9,'s',True)
# Green-friendly 91A and 4: keep pedestrian strip on residential facade, pockets only where visible.
park(6.1,102,17.1,139,'d',True);park(8,160.8,21,181,'d',True);park(27,219.8,48,228.7,'s',True)
park(44,221.5,66.6,229.1,'s',True)
asphalt += [strip([(15.3,105.4),(19.2,106.4),(22.9,108.8)],4.1,2.0),strip([(15.8,135.2),(19.9,135.6),(23.3,135.8)],4.1,2.0),strip([(19.3,164.1),(22.2,164),(23.8,163)],4.0,1.8),strip([(20.0,179.1),(24.1,179.6)],4.0,1.5)]
# 93D parking north of building and away from garden line.
park(110,97,145.5,104.7,'s',True);park(152,97,172.5,104.0,'s',True);park(174.5,89.3,187.7,100,'d',True)
# Avrory 6 genuine northern large internal parking, drive near west wing, outer east pockets.
park(207.2,178.7,257.2,187.3,'s',True);park(208,194.0,258.2,199.9,'s',True)
# northern road inside U already source axis; connect parking strips to drive and east turnaround.
asphalt += [strip([(201.6,190.5),(220,190.25),(242,189.9),(258.8,189.5)],7.0,2.0),plate(198.3,184,207.8,199.1,2.1),plate(254.5,183.9,261.3,196.0,2.1)]
park(199.2,106.8,207.0,121.4,'d',True);park(199.4,139,207.6,158,'d',True);park(284,146,290.5,178.8,'d',True);park(283.5,184.8,291.5,212.4,'d',True)
# Gate at garden southern side; only external delivery driveway approach.
gate_main=uv((796.209782,1918.894230));gate_service=uv((694.873360,1964.467846))
asphalt += [strip([(150.7,94.6),(151.5,101),gate_main],3.8,3,2)]
# Ground roads: round actual sharp junctions, preserve exposed seam footprints, no vehicles through buildings or shed.
carraw=U(asphalt); lots=U([p for p,_ in parking]); roads_all=U([carraw,lots])
# Pavement geometry may extend slightly beyond centreline domain at seams; fence and existing buildings remain protected.
road=roads_all.intersection(scope.buffer(.85)).difference(car_buildings).difference(fence.buffer(.25));road=U([p for p in polys(road) if p.area>.06])
# Continuous pedestrian routes: facade access band only within actual parcel, plus distinct interior shortcuts.
walks=[]
for k in ['194199482368','89918309376','89918219264','89918242816','89918227456','89918233600','89918318592','369652520960','89918220288']:
 h=houses[k]
 band=3.5 if k=='89918233600' else 2.45 if k in ('194199482368','89918242816','89918219264') else 2.0
 walks.append(h.buffer(band,join_style=1,quad_segs=4).difference(h))
# Main exterior pedestrian axis, local pedestrian-only paths and garden connections.
for p,w in [([(6.5,5.6),(52,5.9),(81,6.0),(105,5.4)],2.3), ([(114,5.6),(159,4.9),(188,5.4),(220,5.6),(231.1,6.4)],2.3),
 ([(5.8,22),(6.1,79),(6.5,104),(6.7,143),(7.7,183),(7.9,228)],2.0),
 ([(15,96),(26,96),(44,98),(69,94)],1.9), ([(22,145),(32,145),(32,164),(48,166),(67,166),(78,171),(89,180)],1.8),
 ([(31,173),(23,166),(13,166)],1.8), ([(19,208),(30,214),(43,217),(52,219),(69,220),(84,218),(95,216)],1.8),
 ([(91.5,109),(96,106),(131,107),gate_main],1.9), ([gate_service,(162,220),(177,221),(193,224),(201,225)],1.8),
 # Between 93/93D: usable landscaped central courtyard, avoid center paving oversized
 ([(116,29.3),(122,38),(137,39),(158,39),(171,43),(184,51),(201,59),(212,68)],1.75),
 ([(135,39),(137,49),(137,71.5)],1.6), ([(161,39),(161,51),(162.5,70)],1.6),
 ([(110,83),(119,89),(138,91),(158,91),(180,93)],1.8),
 # Avrory6 distinct crossed interior green pedestrian court, grass centre mostly retained
 ([(196,112),(207,124),(224,137),(237,154),(250,169),(265,178)],1.65),
 ([(213,120),(221,127),(247,131),(263,130)],1.55),
 ([(242,156),(246,174),(253,185),(259,199)],1.6),
 ([(206.8,160),(212,173),(214,199)],1.5),
 ([(284,110),(283,141),(285,173),(285,217),(290,226)],1.7),
 ([(192,229),(228,228),(262,227),(289,226)],1.8)]:walks.append(strip(p,w,3,1))
# Exact building agent toe coordinates. Bridges from each entrance toe to nearest existing path or parking
# along a straight short approach; width lower bound 1.65m. No arbitrary speculative long paved route.
# Frozen entrance feet from the building agents' final physically verified placement.
entrylist=SRC['entrylist']
if BASE_APRON:
 # Retain exact prior unrelated binary groups; the published stage substitutes only the trimmed walkway group.
 front_apron=Polygon([(15.2,-6.0),(46.4,-6.3),(48.5,-4.5),(48.5,3.8),(15.3,3.8)])
 walkmask=U([mask,front_apron.difference(allhouse)])
 walks.append(front_apron)
else:walkmask=mask
for n,p,w in entrylist:
 if p[1]<3.8 and not BASE_APRON:continue # 91 retail connects to existing detailed avenue sidewalk
 point=Point(p)
 if fence.buffer(.1).contains(point):continue
 target=U(walks+[road]);q=nearest_points(point,target)[1];
 if point.distance(q)>.05 and point.distance(q)<12:walks.append(LineString([p,(q.x,q.y)]).buffer(max(.9,min(w/2,1.35)),cap_style=1,quad_segs=4))
 walks.append(point.buffer(max(.8,min(w/2,1.95 if n=='Мария-Ра' else 1.12)),quad_segs=4))
# Exclude old housing interior road through arch from walking/grass; reserve full drive lane.
walkraw=U(walks)
walk=walkraw.intersection(walkmask).difference(road.buffer(.035));walk=U([p for p in polys(walk) if p.area>.07])
# A pair of unsealed lightweight garden trails visible in imagery. Sand patch is discreet, not speculative playground.
trailraw=U([strip([(221,125),(218,143),(226,158),(232,169)],1.15,5),strip([(126,52),(145,56),(156,53)],1.05,3),plate(218.5,143.0,230.5,151.0,3.2)])
trail=trailraw.intersection(mask).difference(U([road,walk]).buffer(.035));trail=U([p for p in polys(trail) if p.area>.08])
# Low concrete curb top and vertical faces: separate road+walk/green boundaries. No curb across entrance, driveway or arch.
# Avoid raised lip in front of exact step foot and existing source road seams.
entrancekeep=U([Point(p).buffer(max(1.25,w/2+.5)) for _,p,w in entrylist])
seamkeep=U([Point(uv(p)).buffer(3) for r in control for l in r['outside'] for p in (l[0],l[-1]) if Point(uv(p)).distance(scope.boundary)<.12]);
unowned=U([LineString([uv(p) for p in r['points']]).buffer(r['width']/2+.25,cap_style=2) for r in SRC['roads'] if r['id'] not in ids and r['kind']>0])
curbmask=scope.difference(unowned).difference(fence.buffer(.55)).difference(allhouse.buffer(.13)).difference(shed.buffer(.51)).difference(arch.buffer(.6)).difference(entrancekeep).difference(seamkeep)
curb=road.buffer(.16,join_style=1,quad_segs=3).difference(road).intersection(curbmask).difference(walk.buffer(.045))
curb=U([p for p in polys(curb) if p.area>.03])
# Turf only surfaces in owned yard, do not blanket grass over existing detailed road geometry/seams.
grass=mask.difference(U([road,walk,curb,trail]).buffer(.015));grass=U([p for p in polys(grass) if p.area>.1])
# Stall geometry: 2.6×5.0m clear parking pads, clipped when lot or footpaths are narrower. White, not barriers.
paint=[];stallcount=0
for p,(x0,y0,x1,y1,axis,stripe) in parking:
 if not stripe:continue
 L=(x1-x0 if axis=='s' else y1-y0); depth=(y1-y0 if axis=='s' else x1-x0)
 if L<5.2 or depth<5.3:continue
 n=int((L-1.6)//2.65)
 for i in range(n+1):
  t=(L-n*2.65)/2+i*2.65
  if axis=='s':
   x=x0+t;y=y0+.45 if y1<=192 and y0>=175 else y1-.45;vy=4.8 if y1<=192 and y0>=175 else -4.8;q=LineString([(x,y),(x,y+vy)])
  else:
   y=y0+t;x=x1-.45; q=LineString([(x,y),(x-4.8,y)])
  if p.buffer(.02).covers(q) and road.buffer(-.13).covers(q) and not entrancekeep.intersects(q) and not arch.intersects(q):paint.append(q.buffer(.055,cap_style=2));stallcount+=1
paint=U(paint).intersection(road.buffer(-.09))
# Tree positions digitized from canopy silhouettes on satellite. Keep all roots visibly clear of drive, paths and buildings.
seedpts=[(10,95),(9,109),(12,147),(11,157),(14,167),(9,195),(17,205),(18,215),(14,226),(32,224),(87,225),(98,228),(109,228),(125,227),(136,227),(145,226),(170,228),(178,228),
 (77,100),(66,101),(58,112),(58,124),(57,135),(65,140),(74,143),(78,150),(77,158),(79,166),(70,176),(79,187),(88,200),
 (121,101),(140,101),(152,101),(168,103),(174,108),(172,115),(168,125),(175,139),(173,153),(177,167),(174,181),(177,197),(175,207),(161,223),
 (14,85),(25,87),(38,89),(54,89),(65,87),(71,91),(83,96),(55,68),(57,45),(56,10),(164,8),(169,8),(177,7),
 (120,36),(125,59),(132,64),(144,65),(151,64),(156,59),(146,48),(173,51),(179,59),(191,67),(197,73),(205,77),(216,80),
 (210,118),(214,128),(220,131),(212,142),(210,155),(218,162),(223,174),(231,171),(241,174),(251,172),(257,162),(255,151),(252,137),(245,121),(245,108),(230,109),(226,118),(238,143),(260,112),(259,193),(213,201),(229,201),(246,200),(264,198),
 (281,217),(285,221),(285,132),(286,118),(288,100),(277,94)]
rr=random.Random(274);trees=[]
validtree=grass.buffer(-1.6).difference(allhouse.buffer(4.0)).difference(fence.buffer(.65)).difference(road.buffer(2.5)).difference(walk.buffer(1.4)).difference(shed.buffer(2))
for p in seedpts:
 pt=Point(p)
 if not validtree.covers(pt):continue
 if any(pt.distance(Point(t['local']))<4.2 for t in trees):continue
 Wp=world(p);trees.append(dict(local=p,world=[round(Wp[0],4),round(Wp[1],4)],yaw=round(rr.uniform(0,359),1),height=round(rr.uniform(5.5,9.0),2),type=rr.choice([0,0,1,1,2])))
# Curbs are top+side vertical walls, static grouped by texture and not hundreds of individual renderers.
SCHEMA=[('Проезды и парковки Авроры','Road',road,.075,True,True),('Тротуары Авроры','Pavers',walk,.13,True,True),('Грунтовые тропинки','Trail',trail,.046,True,False),('Газоны Авроры','Turf',grass,.025,True,False),('Бордюры Авроры','Curb',curb,.146,True,True),('Разметка парковок','Paint',paint,.085,False,False),('Хозблок: отмостка','Pavers',shed.buffer(.35).difference(shed).intersection(scope),.12,True,False),('Хозблок: стены','ShedWall',shed,3.05,True,False),('Хозблок: кровля','ShedRoof',shed.buffer(.13,join_style=2),3.18,True,False)]
# Geometry exporter shared by both chunks. Exact world boundaries are clipped once on a common plane.
def local_cell_poly(cx,cz):return Polygon([uv((cx*1024,cz*1024)),uv(((cx+1)*1024,cz*1024)),uv(((cx+1)*1024,(cz+1)*1024)),uv((cx*1024,(cz+1)*1024))])
def fstr(s):b=s.encode('utf8');return struct.pack('<H',len(b))+b
def packgroup(name,mat,v,ind,solid,rd):return fstr(name)+fstr(mat)+fstr('')+struct.pack('<BBII',solid,rd,len(v),len(ind))+b''.join(struct.pack('<5f',*p) for p in v)+struct.pack('<'+'I'*len(ind),*ind)
def mesh(g,y,cx,cz,mat,wall=False,base=.055):
 vs=[];inds=[];cache={};worlduv=.2 if mat=='Turf' else (.5 if mat=='Pavers' else .2)
 def index(p,h):
  x,z=world(p);key=(round(x,6),round(h,6),round(z,6))
  if key not in cache:cache[key]=len(vs);vs.append((x-cx*1024,h,z-cz*1024,x*worlduv,z*worlduv))
  return cache[key]
 for p in polys(g):
  if p.area<.00002:continue
  for tri in parts(constrained_delaunay_triangles(p),'Polygon'):
   if tri.area<1e-7:continue
   a=list(orient(tri,sign=-1).exterior.coords)[:3]
   inds.extend(index(t,y) for t in a) # XZ basis has positive determinant, CW is up in Unity
  if wall:
   for ring in [orient(p,sign=1).exterior]+list(orient(p,sign=1).interiors):
    pts=list(ring.coords)
    for a,b in zip(pts,pts[1:]):
     if math.dist(a,b)<.006:continue
     # Side face only; top was triangulated above.
     i,j,k,l=index(a,base),index(b,base),index(b,y),index(a,y)
     inds.extend((i,k,j,i,l,k))
 return vs,inds
report={};cellparts={}
for cx,cz in [(0,1),(0,2)]:
 clipped=local_cell_poly(cx,cz);records=[];rrp=[]
 for name,mat,g,y,solid,rd in SCHEMA:
  gg=g.intersection(clipped);a,b=mesh(gg,y,cx,cz,mat,wall=mat in ('Curb','ShedWall','Pavers'),base=.025 if mat in ('Curb','Pavers') else .075)
  if a and b:records.append(packgroup(name,mat,a,b,solid,rd));rrp.append(dict(name=name,mat=mat,vertices=len(a),tris=len(b)//3,area=round(gg.area,3)))
 p=OUT/f'AuroraCourt_{cx}_{cz}.bytes';p.write_bytes(struct.pack('<4sII',b'RDS4',1,len(records))+b''.join(records));cellparts[str((cx,cz))]=rrp
 p.with_suffix('.bytes.meta').write_text('fileFormatVersion: 2\nguid: '+uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/Kemerovo/'+p.name).hex+'\nTextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
# Verify shape topology before export: no crossing buildings/fence and no overlaps except intentionally layered paint.
for a,b in [(road,allhouse.difference(arch)),(road,fence),(walk,allhouse),(walk,fence),(road,walk),(grass,road),(grass,walk),(grass,trail),(curb,walk),(curb,road)]:assert a.intersection(b).area<.001,(a.intersection(b).area)
assert len(trees)>=18,len(trees)
assert len(control)>=12,len(control)
# Access foot position must land within 1.25m from road or walk, allowing genuine model landing.
entry_errors=[(n,[round(x,2) for x in p],round(Point(p).distance(U([walk,road])),3)) for n,p,w in entrylist if p[1]>=3.8 and Point(p).distance(U([walk,road]))>1.25]
# Surface road under exact arch (both clearances approximately 1.75m from centre).
assert road.covers(Point((201.95,213)))
assert not entry_errors,entry_errors
# Parking may attach to public curb drives at the precise domain seam (the outside strip is kept).
# Each substantial road island must meet another stock/public drive or the main connected road surface.
stock=U([LineString([uv(p) for p in l]).buffer(r['width']*.50,cap_style=2) for r in control for l in r['outside']]+[unowned])
components=sorted(polys(road),key=lambda p:-p.area)
for p in components[1:]:assert p.distance(stock)<.30,('isolated driveway',p.area,p.bounds,p.distance(stock))
report=dict(roads=len(control),groups=cellparts,trees=trees,stall_lines=stallcount,entry_errors=entry_errors,area={k:round(v.area,2) for k,v in [('road',road),('walk',walk),('grass',grass),('trail',trail),('curb',curb)]},scope=list(scope.exterior.coords) if scope.geom_type=='Polygon' else 'multipolygon',controls=control,entrancepoints=entrylist)
(W/'court_manifest.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
# QA plan overlays existing survey geometry and marks every entrance and tree.
bounds=(-10,-6,314,247);K=4.7;im=Image.new('RGB',(int((bounds[2]-bounds[0])*K),int((bounds[3]-bounds[1])*K)),(113,131,84));draw=ImageDraw.Draw(im);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
def xy(p):return (round((p[0]-bounds[0])*K),round((bounds[3]-p[1])*K))
def poly(g,col):
 layer=Image.new('L',im.size,0);d=ImageDraw.Draw(layer)
 for p in polys(g):
  d.polygon([xy(t) for t in p.exterior.coords],fill=255)
  for r in p.interiors:d.polygon([xy(t) for t in r.coords],fill=0)
 im.paste(col,(0,0,im.width,im.height),layer)
for h,p in houses.items():poly(p,(182,173,149))
for r in SRC['roads']:
 p=LineString([uv(p) for p in r['points']]);draw.line([xy(x) for x in p.coords],fill=(86,90,90),width=int(r['width']*K))
poly(scope,(112,136,82));poly(grass,(119,140,87));poly(road,(72,74,75));poly(walk,(197,192,178));poly(trail,(159,140,111));poly(curb,(143,143,133));poly(paint,(236,235,219));poly(shed,(111,87,68));poly(fence,(111,122,105))
for k,p in houses.items():poly(p,(182,173,149));p0=p.centroid;draw.text(xy((p0.x,p0.y)),SRC['named'].get(k,k[-6:]),fill=(0,0,0),font=font)
for n,p,w in entrylist:
 a,b=xy(p);draw.ellipse((a-3,b-3,a+3,b+3),fill=(240,161,53),outline=(40,36,26))
for t in trees:
 a,b=xy(t['local']);r=int(t['height']*.28*K);draw.ellipse((a-r,b-r,a+r,b+r),fill=(55,94,49),outline=(45,78,43));draw.ellipse((a-2,b-2,a+2,b+2),fill=(15,35,13))
im.save(W/'court-plan.png')
print('RESULT:',{k:report[k] for k in ('roads','stall_lines','entry_errors','area','groups')},'trees',len(trees))
