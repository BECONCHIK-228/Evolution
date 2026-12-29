"""Independent context-sensitive yard extension. Stage x/t in metres; raw KMC1
axes/footprints and visual Yandex 2025 observations are kept separate. No scene,
vehicle, tree or building mutations. The source layer only replaces five exact
roads (one shared tail assembled by previous overlay)."""
from pathlib import Path
import json,sys,math
import numpy as np
import helpers as h
from helpers import *
from shapely import wkt
from shapely.geometry import Polygon,LineString,Point,box
from shapely.affinity import rotate,translate,scale
W=Path(__file__).resolve().parent
E=W.parent/'exact'; V=W.parent/'runtime'
Hsrc=json.loads((E/'raw/nearby-houses.json').read_text()); TARGET=json.loads((E/'raw/house-14-exact.json').read_text()); IDS=[s['id'] for s in TARGET]
H={s['id']:clean(Polygon(s['stageRings'][0],s['stageRings'][1:])) for s in Hsrc if s['stageRings']}; Hmask=join(*H.values()); Hclear=Hmask.buffer(.025,quad_segs=5)
NR={s['id']:s for s in json.loads((E/'raw/nearby-roads.json').read_text())}; VM=json.loads((V/'expansion14-world-triangles.json').read_text())['meshes'];
# 12 plot (north), 85 compound (east), 8–10 apartment court and 6 school (west/south).
# Avoid every neighbouring quarter and mall land. Add path fingers to existing courtyard edges only.
SCOPE=join(line([(-145,26),(-136.5,35),(-132.2,50),(-132.2,69),(-135,83)],1.1,'round'),Polygon([(-264,-267),(-178,-267),(-171,-193),(-136,-181),(-36,-181),(-24,-163),(-24,-34),(-145,-34),(-145,-9),(-264,-9)]),Polygon([(-264,-36),(-145,-36),(-138,83),(-142,171),(-144,271.9),(-247,272),(-264,249)]),box(-145,-36,-78,-17),Polygon([(-146,16),(-110,18),(-111,34),(-143,52),(-153,41)]),Polygon([(-147,247),(-120,259),(-121,272),(-146,272)]))
SCOPE=join(SCOPE,soft(box(-158,-20,-112,-10),1.3),line([(-145.6,-5.7),(-143.0,-9.6),(-139.6,-13.7),(-138.6,-16.8)],1.1,'round'),line([(-145.0,16.3),(-143,15),(-126,4),(-112,-11),(-106,-25)],1.12,'round'))
REPLACED=['194199479296','194385466368','194385481728','826662403072','826662404096']
# Exact polygon mask for existing active detailed surfaces (incl old 8183 soil).
# Preserve all active surfaces from any detailed stage, rather than approximating
# their boundary via nominal source widths.
def poly_of(m):
 if not m.get('collision') or m['material'] not in ['Road','Sidewalk','Grass']:return Polygon()
 if not any(k in m['path'] for k in ['Радуга — южная детализация','Шахтёров · Радуга','Цимлянская — детальный перекрёсток','Шахтёров 81–83 · квартал','Шахтёров · к школе','Радуга ·','ТЦ Радуга']):return Polygon()
 v=np.array([[p['x'],p['y'],p['z']]for p in m['triangles']]);p=stage(v[:,[0,2]]);pol=[]
 for i in range(0,len(v),3):
  a,b,c=v[i:i+3];n=np.cross(b-a,c-a)
  if n[1]<1e-8:continue
  q=Polygon(p[i:i+3]);
  if q.area>.000001 and q.intersects(SCOPE.buffer(3)):pol.append(q)
 return clean(unary_union(pol)).intersection(SCOPE.buffer(3)) if pol else Polygon()
OLD={m['path']+'/'+m['mesh']:poly_of(m) for m in VM}; OLD={k:v for k,v in OLD.items()if not v.is_empty}; PRESERVE=join(*OLD.values())
# Exact analogue of CityChunk.Strip in project coordinate frame. Generic public
# carriageways are excluded at their actual pavement edges, not arbitrary 5m buffers.
def exact_strip(points,half):
 p=np.array(points,float);d=np.diff(p,axis=0);lens=np.linalg.norm(d,axis=1);d/=np.maximum(lens[:,None],1e-9);side=np.column_stack([-d[:,1],d[:,0]]);norm=[]
 for i in range(len(p)):
  a=side[max(i-1,0)];b=side[min(i,len(side)-1)];n=a+b;n/=max(1e-9,np.linalg.norm(n));norm.append(n/max(.45,max(np.dot(n,a),np.dot(n,b))))
 n=np.array(norm)*half
 return clean(Polygon(np.vstack([p+n,(p-n)[::-1]])))
GEN_ROAD=join(*[exact_strip(r['coords'],float(r['width'])/2) for id,r in NR.items() if id not in REPLACED and len(r['coords'])>1 and r['kind']>0 and not id.startswith('manual-')]).intersection(SCOPE.buffer(2))
GEN_WALK=join(*[exact_strip(r['coords'],float(r['width'])/2+(1.4 if r['kind']>=2 else 0))for id,r in NR.items()if id not in REPLACED and len(r['coords'])>1 and r['kind']!=1 and not id.startswith('manual-')]).intersection(SCOPE.buffer(2)).difference(GEN_ROAD)
# Preserve existing generic non-replaced strips at exact edge; previous overlay is
# masked separately, old source IDs from that layer must not block new adjacent paths.
PREV_IDS={'191038891008','191038892032','194199480320','194199484416','194199489536','194199490560','194199497728'}
GEN_ROAD=join(*[exact_strip(r['coords'],float(r['width'])/2) for id,r in NR.items() if id not in REPLACED and id not in PREV_IDS and len(r['coords'])>1 and r['kind']>0 and not id.startswith('manual-')]).intersection(SCOPE.buffer(2));
PROTECTED=join(PRESERVE,GEN_ROAD)
# No fabricated porches. Use model-authored landing metadata where available;
# threshold approach joins are smoothly graded only outside the already modelled stairs.
ENTRY=[]
for fp in sorted((W/'entrances').glob('*.json')):
 v=json.load(open(fp));
 if isinstance(v,dict):v=v.get('entrances',v.get('entries',[]))
 if isinstance(v,list):ENTRY.extend(v)
LANDINGS=[];PMS=[]
for e in ENTRY:
 def xy(p):
  if isinstance(p,dict):return stage([p['x'],p['z']])
  if len(p)==3:return stage([p[0],p[2]])
  return stage(p)if e.get('frame','world')=='world'else np.array(p)
 try:
  p=e.get('toe',e.get('toeWorld',e.get('landingWorld')));p=xy(p)
  u=e.get('outward',e.get('outwardWorld'))
  if isinstance(u,dict):u=[u['x'],u['z']]
  if len(u)==3:u=[u[0],u[2]]
  u=A@np.array(u,float) if e.get('frame','world')=='world'else np.asarray(u,float);u/=np.linalg.norm(u)
  height=e.get('toeHeight',e.get('height',.075));width=float(e.get('width',e.get('toeWidth',2.2)))
  if isinstance(height,list):height=height[1]
  LANDINGS.append((p,u,width,float(height),e))
  fm=e.get('footprint',e.get('footprintWorld'))
  if fm:PMS.append(clean(Polygon([xy(q)for q in fm])))
 except Exception as exc:print('entry ignored',str(e)[:160],exc)
PMS.append(Polygon(stage([[597.552,1494.758],[599.027,1497.507],[601.195,1496.344],[599.720,1493.595]])))
PMS.append(Polygon(stage([[522.14620,1556.49352],[521.04611,1557.08707],[519.65958,1554.51725],[520.75967,1553.92370]]))) # 10B ramp top landing
PORTALS=join(*PMS)
# Raw axes w/ variable taper only where width was verified in panoramas; taper to
# exact 3.5m shared tail at t=-36; earlier layer remains intact.
def axis(id):return np.array(NR[id]['coords'],float)
def clippedprefix():
 p=axis(REPLACED[0]);out=[]
 for a,b in zip(p,p[1:]):
  if a[1]<=-36 and not out:out.append(a)
  if b[1]<=-36:out.append(b)
  elif a[1]<-36<b[1]:out.append(a+(b-a)*((-36-a[1])/(b[1]-a[1])));break
 return np.array(out)
def rib2(pts,w,r=3.0):return line(curve_points(pts,r),w/2)
q=clippedprefix()
# sample the actual final leg explicitly so width changes smoothly to old road width.
q=np.vstack([q[:-1],q[-2]+(q[-1]-q[-2])*.35,q[-2]+(q[-1]-q[-2])*.70,q[-1]])
def mainwidth(x,t):
 if t>-52:return 3.5+2.35*ss(-36,-52,t)
 if x<-239 and t<-65 and t>-79:return 6.1+2.3*ss(-239,-259.1,x)
 return 5.85
DRIVES={REPLACED[0]:variable_rib(q,mainwidth,3.8),REPLACED[1]:variable_rib(axis(REPLACED[1]),lambda x,t:5.7+1.15*ss(-243,-259,x),3.7),REPLACED[2]:rib2(axis(REPLACED[2]),5.5,2.7),REPLACED[3]:rib2(axis(REPLACED[3]),5.45,3.5),REPLACED[4]:rib2(axis(REPLACED[4]),4.5,2.0)}
# The actual kindergarten parcel is closed (Yandex parcel + satellite, winter
# panorama 2025). Coordinates are manually aligned to existing City house.
# Two south access gates at pedestrian paths; no disconnected fence fragments.
KPTS=[(-177.6,-103.5),(-93.7,-103.6),(-93.8,-34.2),(-145.1,-34.2),(-145.0,-67.2),(-177.5,-67.6)]
K85B=Polygon(KPTS)
KGATES=[(-127.4,-34.2),(-104.9,-34.2)]
LOT10A=soft(Polygon([(-159.1,-34.0),(-147.0,-34.2),(-141.0,-30.7),(-124.3,-29.4),(-110.5,-29.4),(-105.4,-26.1),(-106.0,-20.4),(-113.6,-17.9),(-132.5,-13.7),(-148.5,-13.7),(-157.5,-19.7),(-160.1,-24.4)]),2.6)
# Front of N10Б Monетка: the photographed open asphalt footway immediately
# around both entries and the side approach; not square paving stones.
SHOP10B=soft(Polygon([(-218,-77.5),(-211,-78.3),(-198,-77.9),(-190.0,-76.5),(-182.8,-73.2),(-182.4,-68.5),(-188,-67.7),(-214.2,-67.3),(-218,-69.4)]),1.25)

# Visible drive branching east of 10A and along west of 85B; actual staged road
# centerlines do not contain these access aisles. All ancillary paths below are
# visual estimates, not copied imagery. 85B is a kindergarten, public motor
# route cannot cut through its play yard. The observed parking apron ends at south.
extra=[]
extra.append(rib2([(-184.0,-67.7),(-179.0,-63.8),(-168.5,-62.2),(-161.1,-59.2),(-158.4,-50),(-157.2,-34),(-151.4,-24),(-140.8,-19.2),(-118,-20.4),(-104.1,-22.0),(-91.0,-29),(-78.4,-31.45)],5.4,5.0))
extra.append(rib2([(-157.2,-34),(-162.1,-35.2)],3.5,1.3))
# 85A west frontage public access to former corner, no imaginary full road north of house.
# 12 site: visible gravel yard south and east of warehouse; original access roads remain
# but smoother/collidable. The wider loading area retains rough ground tone.
extra.append(rib2([(-226.2,-264.5),(-227.3,-251.0),(-226.4,-222.0),(-224.6,-204.0),(-222.5,-192.0),(-216.8,-185.7),(-194.0,-184.8),(-188.3,-190.4),(-186.8,-210)],5.3,4.0))
extra.append(rib2([(-248.94,-197.02),(-242.2,-198.8),(-232.5,-198.5),(-224.6,-204.0)],4.8,2.7))
# Pockets, explicitly no invented parking paint. Widths photo estimates, gracefully
# tapered joins; parking shape alone (never cars) identifies photographed rows.
def b(x0,t0,x1,t1,r=1.6):return soft(box(min(x0,x1),min(t0,t1),max(x0,x1),max(t0,t1)),r)
PARK=[]
# The 2025 panorama and hybrid view show continuous perpendicular parking
# rows on the inner edges, not comb-shaped individual bays. Taper widening
# smoothly in/out of the existing precise axis over several metres.
def apron(a,b,base,inner,taper=5,transpose=False):
 pts=[]
 for q in sample(a,b,.25):
  k=ss(a,a+taper,q)*ss(b,b-taper,q)
  pts.append((q,base(q)+(inner(q)-base(q))*k))
 p=pts+[(q,base(q)) for q in sample(a,b,.25)[::-1]]
 if transpose:p=[(r,q) for q,r in p]
 return clean(Polygon(p))
PARK += [apron(-197,-153,lambda x:-133.7,lambda x:-123.1,5.8),
         apron(-116,-73,lambda x:-134.3,lambda x:-125.1,6.0)]
# Short western wing continuous inner (east) parking row.
PARK += [apron(-131,-92,lambda t:-211.1,lambda t:-201.9,6.0,True)]
# West edge of 85 road continuous inner row, no slot divisions or fake paint.
PARK += [apron(-129,-61,lambda t:-69.85,lambda t:-77.2,6.5,True)]
# 10 and 10B loading apron and retail forecourt. Use narrower actual strips to
# separate the parallel service aisle from walking area.
PARK += [b(-249,-63,-244,-5,1.4),b(-249,0,-244,15,1.4),b(-235,18,-218,27,1.3),b(-217,-33,-184,-21,2.2),b(-184,-68,-172,-62,1.4)]
# Broad unpainted two-sided court north of Noginskaya 8 and pocket beside 10A south.
PARK += [b(-248,25,-220,40,2.4),b(-220,27,-195,39,2.5),b(-216,17,-198,25,1.4),LOT10A]
# 12 warehouse mostly rough gravel with observed occasional parking along east;
# retain narrower surfaced route instead of inventing extensive painted car parks.
PARK += [b(-192,-248,-181,-210,2.0),b(-190,-206,-177.5,-185,2.0)]
# Actual school entry forecourt is gravel, not motor through-route into the field.
# Approximate 6A gravel apron with perimeter fence left and right of gate; N8 small
# paved walk strip and real broad rough frontage at the field end.
GRAVEL0=join(b(-257.6,108,-244.2,137,2.2),b(-250.4,170.0,-242.2,185,1.8),b(-248.5,-204,-226.8,-185.6,2.6),b(-236,-262,-224,-250,1.7),b(-186,-257,-174,-199,2.5))
PLAY_RED=soft(box(-145,-121,-133,-109),1.0);PLAY8=soft(Polygon([(-166.1,41.9),(-155.5,40.7),(-156.6,50.2),(-166.5,52.5)]),.8)
# 10A/85A grass park: actual scattered play items on grass; keep approximate footprints.
# 2025 panorama shows grass around apparatus and only individual worn dirt patches,
# not a large sand rectangle.
# Three observed forms grouped together on grass, clear of the actual path
# and road. Wear only under the play equipment, not tiled squares.
SWING=(-197.1,-116.1); CLIMB=(-191.8,-114.2); SLIDE=(-186.1,-115.3)
PLAY_SAND=join(*[scale(Point(x,t).buffer(1,quad_segs=24),a,b) for (x,t),a,b in [(SWING,1.58,1.7),(CLIMB,1.45,1.04),(SLIDE,2.1,1.12)]]); PLAY8_SAND=soft(box(-240.7,76.4,-221.8,87.5),1.8)
# 85B fence on actual visually visible play-area edge and pedestrian compartment;
# do not add full perimeter where foliage obscures its boundary.
PLAY=join(PLAY_RED,PLAY8,PLAY_SAND,PLAY8_SAND)
# Build every façade toe from actual wall polygons, but do not blanket grass to
# a thick raised border. Residential building lines remain distinct; no path through footprint.
pads=[]
def edgewalk(id,depth,edges=None):
 poly=H[id];p=np.array(list(poly.exterior.coords)[:-1]);
 if edges is None:return poly.buffer(depth,quad_segs=9,join_style='round').difference(poly)
 return join(*[line([p[i],p[(i+1)%len(p)]],depth,'flat').difference(poly)for i in edges])
for id,d in [('89918268416',1.45),('107817450496',1.6),('89918289920',1.55),('89918222336',1.55),('89918212096',1.5),('89918246912',1.65),('100378354688',1.6),('100378312704',1.65),('100378323968',1.4),('100378306560',1.15)]:pads.append(edgewalk(id,d))
# Exact-ish façade apron north at 10B with three shop approaches separately graded.
pads += [SHOP10B,b(-215.2,-33.5,-182.9,-31.2,.7),b(-245.1,106.0,-242.25,139.5,.9)]
# 85A external / north sidewalk; east 85 arterial frontage is already mostly
# accepted, overlay only the new approach outside any prior detail masks.
PATHS=[];CROSS=[];NETWORK=[]
def path(pts,w=1.55,kind='walk',name=None):
 cc=curve_points(pts,1.8);g=line(cc,w/2,'round');PATHS.append((g,kind));CROSS.append(g)
 if name:NETWORK.append({'name':name,'points':cc.tolist(),'kind':kind})
def connected(name,pts,w=1.65,kind='walk'):path(pts,w,kind,name)

# Continuous north pedestrian route between main avenue and Noginskaya (seen satellite).
path([(-258,-158),(-247,-160),(-233,-168),(-195,-171),(-149,-173),(-105,-174),(-71,-171),(-51,-161),(-42,-153),(-31,-147)],1.8)
# Public diagonal wraps round the NE property corner and continues south;
# its endpoints meet the actual driveway/parking rather than stopping in lawn.
connected('public_east_diagonal',[(-125,-133.7),(-124,-127),(-110,-117),(-91.0,-107.0),(-90.1,-100.0),(-86,-85),(-83.5,-70),(-82.5,-55),(-82,-43),(-79,-36.3)],1.8)
# Campus internal paths join the two south gates and the two real entrance toes.
# Both north/south crosslinks are within the six-sided fence. No public road.
connected('campus_west_gate',[(-128,-96.8),(-126.8,-85),(-126.8,-61),(-126.8,-45),(-127.4,-34.2),(-128.0,-24.5)],1.85)
connected('campus_east_gate',[(-105,-96.8),(-103.8,-86),(-102.0,-71),(-101.4,-60),(-100.4,-52),(-104.9,-40),(-104.9,-34.2),(-104.9,-27.5)],1.8)
connected('campus_north_crosslink',[(-128,-96.8),(-124,-98.1),(-111,-98.1),(-105,-96.8)],1.75)
connected('campus_south_crosslink',[(-126.9,-38.9),(-122,-39.2),(-111,-39.2),(-104.9,-39.5)],1.75)
connected('campus_west_entry',[(-126.8,-60.0),(-123.37,-60.03)],2.65)
connected('campus_east_entry',[(-100.5,-53.0),(-103.8,-52.98)],2.35)
# Internal kindergarten's observed roofed shelters: four approximate silhouettes
# from satellite linked via one coherent walkway; equipment unknown, not invented.
KSHELTERS=[(-169.7,-95.7),(-153.7,-95.5),(-151.3,-78.3),(-142.4,-58.2)]
connected('campus_play_path',[(-126.8,-85),(-139.0,-87.5),(-147.8,-90.5),(-155,-91),(-169.7,-91.0)],1.65)
connected('campus_shelter_west',[(-169.7,-91.0),(-169.7,-93.8)],1.55)
connected('campus_shelter_north',[(-155,-91),(-153.7,-93.5)],1.55)
connected('campus_shelter_inner',[(-147.8,-90.5),(-149.3,-83.3),(-151.3,-80.2)],1.55)
connected('campus_shelter_south',[(-126.8,-60.0),(-133.5,-62.2),(-142.4,-62.0),(-142.4,-60.0)],1.55)
# Public worn footpath with both ends connected; no path under play equipment.
connected('public_west_shortcut',[(-211,-126),(-205,-125),(-202.8,-119),(-202.6,-110),(-200.1,-104),(-193,-99),(-192.5,-87),(-189.6,-78),(-188.3,-72)],1.48,'dirt')
# Compact path spur beside play cluster connects into loop / worn shortcut.
connected('public_play_loop',[(-202.6,-110),(-198.6,-109.6),(-191.3,-109.0),(-184.5,-110.2),(-181.2,-118.5),(-181.2,-126.5)],1.45)
connected('10A_south_lot_walk',[(-145.6,-5.7),(-143,-9.6),(-139.6,-13.7),(-138.6,-16.8)],1.75)
connected('shop10B_approach',[(-216.6,-71.8),(-208,-73.4),(-198,-73.2),(-187,-72.5),(-183.8,-70.8)],2.0)
# Red court approached from the north driveway and the diagonal path, not through fence.
connected('red_court_access',[(-138,-133.7),(-138,-124.5),(-138,-121.15)],1.55)
connected('red_court_east_link',[(-132.9,-115.1),(-127.0,-115.1),(-121.8,-125.4)],1.55)
# Continuous entrance walks in front of long 85 and stepped 85A façades;
# their exact porch toe connections are added afterwards.
connected('85A_short_entry_walk',[(-230.3,-139.5),(-230.1,-124.7),(-229.9,-111.1),(-229.7,-105.9),(-213,-105.9)],1.65)
connected('85_entry_walk',[(-59.6,-133.0),(-59.5,-113.4),(-59.4,-98.1),(-59.2,-82.8),(-59.1,-68),(-67.2,-68)],1.65)
# Refuse to produce separate dead-end paths to the middle of unconfirmed lawns.
# Front Noginskaya: east-side pedestrian path in green band, not new full street
# sidewalk on west side. Existing asphalt public road and paint unaffected.
path([(-256.0,-167),(-254.5,-138),(-253.9,-112),(-252.8,-87),(-252.2,-72),(-251.0,-49),(-250.7,-13),(-250.8,17),(-252.3,27),(-252.4,56),(-254.1,81),(-252.9,104),(-252.2,120)],1.55,'dirt')
path([(-251.2,139),(-251.0,152),(-249.8,183),(-249.4,216),(-247.5,242),(-243,266)],1.55,'dirt')
# Diagonal pedestrian web linking N8, N10A, 83A and school: correct merging nodes
# from satellite at (-158,26), (-143,45), etc. No car road through green triangle.
path([(-252,26),(-238,40),(-238,62),(-218,61),(-194,55),(-186,47),(-158,27),(-126,25),(-111,31)],1.65)
path([(-195,27),(-182,26),(-158,27),(-143,40),(-124,51)],1.65)
path([(-237,67),(-213,70),(-192,61),(-186,47),(-174,42),(-158,27)],1.45)
connected('south_yard_to_10A',[(-158,27),(-156,12),(-149,-2),(-145.6,-5.7)],1.75)
connected('central_south_diagonal',[(-157,26),(-143,15),(-126,4),(-112,-11),(-106,-25)],1.55)
path([(-164,42),(-172,38),(-186,46)],1.38)
path([(-144,26),(-136.5,35),(-132.2,50),(-132.2,69),(-135,83)],1.5)
# School access/yard and education field. Use true open field; no race track/stadium
# fence invented. Satellite shows vague worn grass oval and access trails only.
path([(-256,80),(-251,91),(-242.9,99),(-243.0,113),(-242.7,147),(-242.8,165),(-239,179)],1.6)
path([(-257,119),(-251,119),(-244.5,120.5),(-241,123)],1.7)
path([(-240.0,269.8),(-239.1,244.6),(-231,237.8),(-214,241),(-203,262.8),(-185.5,262),(-149,260),(-136,258.5),(-123.4,262.2),(-118,270.8)],1.75)
path([(-127.2,261),(-130,237),(-131.2,202.2),(-131.0,158),(-134.4,115),(-139,87)],1.45)
path([(-230.3,237.7),(-213,237.8),(-201.3,219.8),(-204,191.1)],1.7)
path([(-242.8,168),(-230.4,169),(-225.2,175),(-220.5,184)],1.35,'dirt')
path([(-241.5,77.0),(-237,70),(-215,69),(-198,66)],1.45)
# South building perimeter path visible as a thin ribbon along t~262; connect
# school courtyard edges. Existing Cims road and neighbouring properties remain.
path([(-244,270),(-223,268),(-195,267),(-173,266.4),(-148,265.8),(-124,271)],1.45)
# 12 warehouse: visible narrow walking edge around south entrance/parking, no
# fabricated public mall continuation.
path([(-247,-198),(-235.2,-187.8),(-218.2,-182.8),(-201,-184.0),(-190.2,-191),(-188,-205)],1.55)
# Observed blue enclosure belongs next to the service aisle, on a connected pad;
# each courtyard sitting point is an attached small widening of the pedestrian path.
pads += [soft(box(x-1.6,t-1.4,x+1.6,t+1.4),.15) for x,t in KSHELTERS]
pads += [b(-205.3,-121.4,-201.9,-118.5,.35),b(-195.0,-110.0,-192.8,-107.7,.35),
         b(-104.5,-125.0,-102.3,-122.7,.30)]
# Entry pads. First protect stairs and toe footprints; actual approach begins at
# external toe, nearest road/continuous path with bounded length, respecting outward normal.
for p,u,ww,height,e in LANDINGS:
 v=np.array([-u[1],u[0]]);pads.append(line([p,p+u*1.65],ww/2,'flat'))
# Raw road widening before reserving exact footpaths.
ROAD0=rounded(join(*DRIVES.values(),*extra,*PARK),1.35).difference(K85B.buffer(.58,quad_segs=10)).difference(LOT10A)
reserved=clean(join(*pads).difference(Hclear).difference(PORTALS).difference(PROTECTED).intersection(SCOPE))
for p,u,ww,height,e in LANDINGS:
 p1=p+u*1.6;p2=nearest_points(Point(*p1),ROAD0)[1];qr=np.array([p2.x,p2.y]);wid=max(1.45,min(3.2,ww))
 # Kindergarten entrance uses its internal verified path, never a fake road
 # across the actual parcel. Northern house short-wing approach is longer.
 if e.get('house')=='89918289920':
  qr=np.array([-126.8,-60.03]) if p[0]<-115 else np.array([-100.5,-52.98])
  path([p,p1,qr],wid)
 elif np.linalg.norm(qr-p1)<(24.0 if p[1]<-60 else 16.0) and np.dot(qr-p,u)>-.2 and not LineString([p,p1,qr]).intersects(Hclear):
  path([p,p1,qr],wid)
 else:path([p,p1],wid)
# Clear foot intersections where approaches physically meet asphalt. Preserve
# high-grade old sidewalks and source artery, and keep actual building footprints clean.
# Parking slots never carve over school/play areas or fence; rough yard is not raised.
ROAD=clean(ROAD0.intersection(SCOPE).difference(Hclear).difference(PORTALS).difference(reserved).difference(PROTECTED).difference(PLAY.buffer(.18)))
AP=join(*[p for p,k in PATHS if k=='walk']);DP=join(*[p for p,k in PATHS if k=='dirt']);
CROSS_MASK=join(*[p.buffer(.08)for p in CROSS],LOT10A.buffer(.075));
# No artificial curb cap across shared source seam or existing road connection.
CURB=clean(ROAD.buffer(.175,quad_segs=14).difference(ROAD).difference(Hclear).difference(PORTALS).difference(PROTECTED.buffer(.02)).difference(CROSS_MASK).difference(GEN_WALK).difference(PLAY).intersection(SCOPE))
CURB=clean(CURB.difference(box(-85,-36.45,-73,-35.60)))
# Low curb only at observed south-side lawn edge. No curb at asphalt/gravel joins.
LOTEDGE=clean(LOT10A.buffer(.175,quad_segs=12).difference(LOT10A).intersection(box(-161,-20,-111,-11)).difference(ROAD).difference(Hclear).difference(PORTALS).difference(PROTECTED).difference(join(*[q.buffer(.08)for q in CROSS])).intersection(SCOPE))
CURB=join(CURB,LOTEDGE)
# In the old 8183 seam mask, polygons thinner than a full curb return used
# to become detached isolated fragments. Keep only the real connected curb
# runs adjacent to the open lot, not tiny spurs facing the pavement.
CURB=clean(join(*[q for q in polygons(CURB) if not(q.intersects(box(-162,-39,-92,-12)) and q.area<1.95)]))


WALK=clean(join(AP,reserved).difference(LOT10A).difference(ROAD).difference(CURB).difference(Hclear).difference(PORTALS).difference(PROTECTED).difference(GEN_WALK).difference(PLAY).intersection(SCOPE))
DIRT=clean(DP.difference(LOT10A).difference(ROAD).difference(WALK).difference(CURB).difference(Hclear).difference(PORTALS).difference(PROTECTED).difference(GEN_WALK).difference(PLAY).intersection(SCOPE))
LOT=clean(LOT10A.difference(ROAD).difference(WALK).difference(DIRT).difference(CURB).difference(Hclear).difference(PORTALS).difference(PROTECTED).difference(GEN_WALK).difference(PLAY).intersection(SCOPE))
LOT=clean(join(*[q for q in polygons(LOT) if q.area>=12.0]))
GRAVEL=clean(GRAVEL0.difference(LOT).difference(ROAD).difference(WALK).difference(DIRT).difference(CURB).difference(Hclear).difference(PORTALS).difference(PROTECTED).difference(GEN_WALK).difference(PLAY).intersection(SCOPE))
# Confirmed grass areas: around interior 85A play area, green verge around 85B,
# Noginskaya triangular pockets, true large open grass school field. Existing
# surrounding native ground remains separately paintable, not overlaid wholesale.
G1=soft(Polygon([(-209,-124),(-183,-124),(-166,-123),(-120,-122),(-91,-120),(-83,-94),(-86,-44),(-110,-32),(-138,-31),(-146,-40),(-155,-68),(-176,-76),(-206,-76)]),3.0)
G2=soft(Polygon([(-251,49),(-222,58),(-194,56),(-168,33),(-138,33),(-138,74),(-165,81),(-193,89),(-238,89),(-254,77)]),2.5)
FIELD=soft(Polygon([(-224,98),(-191.6,94.3),(-169,86),(-153.8,104),(-153.5,144),(-164.5,166),(-164,199),(-181,216),(-215,213),(-224,178),(-227,137)]),4.2)
# Thin green verges on northern external edge, school road-side and small
# areas near entrance (avoid turning whole blocks into flat painted boards).
VERGE=join(b(-250,-159,-244,-94,1.8),b(-257,47,-252,95,1.3),b(-251,89,-243,170,1.7),b(-246,235,-145,266,2.0))
GRASS=clean(join(G1,G2,VERGE,LOT10A.buffer(2.2,quad_segs=10).intersection(box(-159,-18,-112,-10))).difference(LOT).difference(ROAD).difference(CURB).difference(WALK).difference(GRAVEL).difference(DIRT).difference(PLAY).difference(Hclear).difference(PORTALS).difference(PROTECTED).difference(GEN_WALK).intersection(SCOPE))
FIELD=clean(FIELD.difference(LOT).difference(GRASS).difference(ROAD).difference(CURB).difference(WALK).difference(GRAVEL).difference(DIRT).difference(PLAY).difference(Hclear).difference(PORTALS).difference(PROTECTED).intersection(SCOPE))
# Faint oval wear only, not a fictional constructed athletics track.
ELL=scale(Point(-191,136).buffer(1,quad_segs=64),20.9,35.0);WEAR=clean(ELL.buffer(.47).difference(ELL.buffer(-.47)).intersection(FIELD));FIELD=clean(FIELD.difference(WEAR))
# Keep observed playground surfaces and school court distinct, not arbitrary shiny rubber.
PLAY_RED=clean(PLAY_RED.difference(Hclear).difference(PROTECTED).difference(ROAD).difference(WALK).difference(CURB).intersection(SCOPE));PLAY8=clean(PLAY8.difference(Hclear).difference(PROTECTED).difference(ROAD).difference(WALK).difference(CURB).intersection(SCOPE));PLAY_SAND=clean(PLAY_SAND.difference(Hclear).difference(PROTECTED).difference(ROAD).difference(WALK).difference(CURB).intersection(SCOPE));PLAY8_SAND=clean(PLAY8_SAND.difference(Hclear).difference(PROTECTED).difference(ROAD).difference(WALK).difference(CURB).intersection(SCOPE))
# Actual shared road surface height=.075. Exposed walking approach height includes
# smooth cubic interpolation to road and existing generic public footway (.035), and
# model toe height over ~1.5 m. No step into a sidewalk where observed accessible.
PAVERS=Polygon();WALK_ASPH=WALK
PREP_PAV=PAVERS.buffer(.002)
LANDCUT=[]
for p,u,ww,height,e in LANDINGS:
 v=np.array([-u[1],u[0]]);l=LineString([p-v*(ww/2+.065),p+v*(ww/2+.065)]);LANDCUT.append((l,height,l.bounds))
ZONES=join(*[q.buffer(1.65,quad_segs=5)for q,_,_ in LANDCUT])if LANDCUT else Polygon()
def w_h(x,t):
 p=Point(x,t);hh=.17
 dr=min(p.distance(ROAD),p.distance(LOT)); dg=p.distance(GEN_WALK); dp=p.distance(PRESERVE)
 if dr<.95:hh=.075+(.17-.075)*ss(0,.95,dr)
 if dg<1.10:hh=.035+(hh-.035)*ss(0,1.1,dg)
 # old detail is not stepped across. For shared sidewalk edge approximate .17;
 # exact source road edge height preserved by explicit road above.
 if SHOP10B.covers(p):hh=.075
 for l,z,bb in LANDCUT:
  if not(bb[0]-1.7<=x<=bb[2]+1.7 and bb[1]-1.7<=t<=bb[3]+1.7):continue
  d=p.distance(l)
  if d<1.60:hh=hh+(z-hh)*(1-ss(.12,1.6,d))
 return hh
h.PRESERVE=PROTECTED;h.Hmask=Hmask;h.PORTALS=PORTALS
# Mesh groups; 2D disjoint surfaces, normals/windings explicit using prior proven pipeline.
geom('expansion_road','Road',ROAD,.075,True,True,2.2)
geom('expansion_curbs','Curb',CURB,.185,True,False,1.4);vertical('expansion_curb_faces','Curb',CURB,.075,.185,True)
def graded(n,m,g):
 if g.is_empty:return
 local=clean(g.intersection(ZONES));rest=clean(g.difference(ZONES));geom(n,m,rest,w_h,True,False,.85)
 for q in polygons(local):
  if q.is_empty:continue
  x0,t0,x1,t1=q.bounds
  for xa,xb in zip(sample(x0,x1,.30),sample(x0,x1,.30)[1:]):
   slab=q.intersection(box(xa,t0-.001,xb,t1+.001))
   for ta,tb in zip(sample(t0,t1,.30),sample(t0,t1,.30)[1:]):geom(n,m,slab.intersection(box(xa,ta,xb,tb)),w_h,True)
graded('expansion_walk','Walk',WALK_ASPH);graded('expansion_shop_pavers','Pavers',PAVERS)
geom('expansion_worn_paths','Trail',DIRT,.045,True,False,1.2);geom('expansion_gravel_approaches','Gravel',GRAVEL,.056,True,False,1.3);geom('N10A_open_unmarked_grit_lot','LotDirt',LOT,.075,True,False,1.5)
# Northern grass is nearly flush where exposed to native green terrain. Fade to
# the normal 8.5cm kerb contact height within 1.0m of the paved edge. Do not
# change existing southern geometry. This removes the visible raised grass slab.
NORTH_GRASS=clean(GRASS.intersection(box(-265,-170,-23,-10)))
OTHER_GRASS=clean(GRASS.difference(NORTH_GRASS))
NEAR_PAV=join(ROAD,CURB,WALK,DIRT,GRAVEL,LOT,PLAY,Hmask,PORTALS,PROTECTED)
def grade_grass(x,t):
 p=Point(x,t);d=p.distance(NEAR_PAV)
 return .012+.073*(1-ss(.12,1.05,d))
# Explicit cells resolve both grade edges rather than leaving long planar triangles.
for xa,xb in zip(sample(-265,-23,1.15),sample(-265,-23,1.15)[1:]):
 slab=NORTH_GRASS.intersection(box(xa,-170.01,xb,-9.99))
 for q in polygons(slab):
  if q.is_empty:continue
  t0,t1=q.bounds[1],q.bounds[3]
  for ta,tb in zip(sample(t0,t1,1.15),sample(t0,t1,1.15)[1:]):
   geom('expansion_soil_verges','Grass',q.intersection(box(xa,ta,xb,tb)),grade_grass,True)
geom('expansion_soil_verges','Grass',OTHER_GRASS,.085,True,False,2.2);geom('school_open_field','Grass',FIELD,.028,True,False,3.0);geom('school_faded_wear','GrassWorn',WEAR,.031,True,False,2.0)
for n,m,p in [('85A_red_play_surface','Rubber',PLAY_RED),('8_red_play_surface','Rubber',PLAY8),('85A_worn_play_patches','Trail',PLAY_SAND),('school_rough_play_patch','Gravel',PLAY8_SAND)]:
 geom(n,m,p,.058 if n=='85A_worn_play_patches' else .09,True,False,1.5)
 if m in ('Rubber','Sand'):
  edge=clean(p.buffer(.10,quad_segs=8).difference(p).difference(ROAD).difference(WALK).difference(GRASS).difference(Hclear).difference(PROTECTED));geom(n+'_edge','Curb',edge,.126,True,False,1.4);vertical(n+'_edge_side','Curb',edge,.075,.126,False)
# Real furniture. Positions centimetric source footprints are unavailable; 2025
# visually confirmed styles and approximate locations used. All geometry authored.
def safe(x,t,rad=.24):
 q=Point(x,t).buffer(rad,quad_segs=6);return SCOPE.covers(q) and not q.intersects(Hclear) and not q.intersects(ROAD.buffer(.12)) and not q.intersects(PROTECTED.buffer(.035)) and not q.intersects(PORTALS)
def bench(n,x,t,angle=0,col='BlueSteel'):
 if not safe(x,t,.56):return
 c,s=math.cos(angle),math.sin(angle)
 def v(u,w,z):return (x+u*c+w*s,-t+u*s-w*c,z)
 for y in (-.43,.43):
  rod(n,col,v(y,-.16,.08),v(y,-.16,.49),.035,facets=10,solid=True);rod(n,col,v(y,.17,.08),v(y,.17,.94),.034,facets=10,solid=True);rod(n,col,v(y,-.18,.45),v(y,.19,.45),.026,facets=8)
 for u in (-.11,0,.11):bx(n,'Wood',x-u*s,t+u*c,.48,1.55,.085,.045,angle=angle,solid=True)
 for hh in (.72,.86):bx(n,col,x-.19*s,t+.19*c,hh,1.55,.035,.095,angle=angle,solid=True)
def planter(n,x,t,col):
 if not safe(x,t,.4):return
 z=.085;rod(n,col,pt(x,t,z),pt(x,t,z+.29),.23,.39,facets=8,solid=True);rod(n,'Dirt',pt(x,t,z+.29),pt(x,t,z+.315),.33,.33,facets=8)
 # thin pale rim, no invented flowering plants.
 rod(n,'Curb',pt(x,t,z+.315),pt(x,t,z+.337),.39,.38,facets=8)
def bin_small(n,x,t,col='BlueSteel'):
 if not safe(x,t,.25):return
 bx(n,col,x,t,.34,.38,.38,.53,solid=True);bx(n,'Dark',x,t,.623,.35,.33,.045,solid=True)
# Exact camera 85A x=-192.9,t=-134, 2025 concrete low vases, bench at entry.
for x,t,col in [(-204.4,-143.0,'Yellow'),(-207.0,-143.1,'MutedRed'),(-183.8,-141.0,'BlueSteel'),(-60.5,-132.3,'BlueSteel'),(-58.0,-131.0,'BlueSteel'),(-217.4,-78.6,'Yellow'),(-215.8,-78.7,'MutedRed')]:planter('85A_85_observed_planters',x,t,col)
for x,t,a,col in [(-206.2,-143.0,math.pi/2,'Wood'),(-60.0,-130.0,math.pi/2,'BlueSteel'),(-193.9,-108.8,0,'BlueSteel'),(-103.2,-123.9,0,'BlueSteel')]:bench('85A_85_benches',x,t,a,col)
for x,t in [(-68.0,-139.1),(-63.4,-133.8),(-192.0,-141.0)]:bin_small('observed_blue_urns',x,t)
# Pale-yellow diamond garden railing N near 85A end, no fence over public entrance.
def diamond(n,pts,col):
 for a,b in zip(pts,pts[1:]):
  a,b=np.array(a),np.array(b);L=np.linalg.norm(b-a);
  if L<.42 or LineString([a,b]).buffer(.035).intersects(Hclear.union(PORTALS).union(ROAD)):continue
  mid=(a+b)/2
  for q in (a,b):rod(n,col,pt(*q,.07),pt(*q,.79),.027,facets=8,solid=True)
  for z in (.22,.64):rod(n,col,pt(*a,z),pt(*b,z),.018,facets=8,solid=True)
  stroke(n,col,[pt(*a,.43),pt(*mid,.65),pt(*b,.43),pt(*mid,.22),pt(*a,.43)],.015)
diamond('85A_yellow_diamond_fence',[(-250.7,t)for t in sample(-139,-89.6,1.8)],'PaleOchre')
# 2025 photographed silver low railing, left of entrance when facing N10A.
# Placement is approximate along the actual road's south-side green edge. Ends
# terminate at the lot and crosswalk opening instead of floating mid-lawn.
for i,seq in enumerate([ [(-148.0,-12.90),(-142.3,-12.93)],
                          [(-137.2,-12.91),(-132.8,-13.0),(-125.0,-14.7),(-122.0,-15.34)] ]):
 pp=curve_points(seq,2.1)
 pp=np.array([LineString(pp).interpolate(a).coords[0] for a in sample(0,LineString(pp).length,1.7)])
 if LineString(pp).buffer(.07).intersects(join(ROAD,LOT,WALK,PROTECTED)):
  raise RuntimeError(('silver railing intersects traversable ground',seq))
 diamond('N10A_silver_lawn_railing',pp,'Steel')

# 6A/6 campus roadside black spear and crossbar iron fence. Real photo
# confirms rail style, boundary positions from satellite; leave actual gates.
def blackfence(n,pts,gates=()):
 for u,v in zip(pts,pts[1:]):
  a,b=np.asarray(u,float),np.asarray(v,float);d=np.linalg.norm(b-a);ss0=np.linspace(a,b,max(2,int(math.ceil(d/2.2))+1));
  for a,b in zip(ss0,ss0[1:]):
   mm=(a+b)/2;seg=LineString([a,b]);
   if any(seg.distance(Point(*g))<1.55 for g in gates) or seg.intersects(Hclear.union(PORTALS).union(ROAD)):continue
   rod(n,'Black',pt(*a,.045),pt(*a,1.52),.042,facets=8,solid=True)
   for z in (.23,1.20):rod(n,'Black',pt(*a,z),pt(*b,z),.019,facets=8,solid=True)
   for q in np.linspace(a,b,max(2,int(np.linalg.norm(b-a)/.145)+1))[1:-1]:
    rod(n,'Black',pt(*q,.16),pt(*q,1.33),.013,facets=6);rod(n,'Black',pt(*q,1.33),pt(*q,1.43),.022,.001,facets=6)
blackfence('school_noginskaya_iron_fence',[(-251.1,94),(-251.4,143),(-250.5,169),(-249.5,183),(-249.4,218),(-246.7,254),(-243.5,267),(-217.5,267.6),(-191.8,267),(-171.5,266.5),(-148.5,266.3)],gates=[(-251.3,118.4),(-247.9,178.5),(-240.8,267.3)])
# Confirmed visible above-ground thermal pipes along Cims; short 36m section only,
# dark metal supports; no weapon/functional system, purely scenic representation.
for t in (263.6,264.15):
 rod('school_observed_insulated_pipes','HeatInsulation',pt(-188.5,t,.76),pt(-153.5,t,.76),.22,.22,facets=16,solid=True)
 for x in (-184,-175,-166,-157):
  rod('school_observed_pipe_supports','Dark',pt(x,t,.05),pt(x,t,.55),.055,facets=8,solid=True)
  rod('school_observed_insulated_joints','Steel',pt(x-.075,t,.76),pt(x+.075,t,.76),.227,facets=16)
# Blue-painted metal garbage enclosure from 85A photo, approximate size and pose.
def bins_enclosure(n,x,t,angle=0):
 if not safe(x,t,.9):return
 for dx in (-1.35,1.35):
  for dt in (-.7,.7):rod(n,'Dark',pt(x+dx,t+dt,.07),pt(x+dx,t+dt,1.38),.035,facets=8,solid=True)
 for dx in (-1.35,1.35):bx(n,'BlueSteel',x+dx,t,.73,.05,1.4,1.1,solid=True)
 bx(n,'BlueSteel',x,t+.7,.73,2.7,.05,1.10,solid=True)
 for dx in (-.57,.57):
  bx(n,'FenceGreen',x+dx,t,.52,.86,.75,.9,solid=True);bx(n,'Dark',x+dx,t,1.02,.92,.79,.07,solid=True)
bins_enclosure('85A_turquoise_container_enclosure',-204.0,-120.1)
bins_enclosure('6A_green_container_enclosure',-249.0,133.0)
# Confirmed ordinary play forms within 85A grass, NOT modern invented equipment.
def play_plate(n,m,points,thick=.04):
 p=np.array(points,float)
 if np.cross(p[1]-p[0],p[2]-p[0])[2]<0:p=p[::-1]
 b=p-np.array([0,0,thick]);face(n,m,p,True);face(n,m,b[::-1],True)
 for i in range(len(p)):
  j=(i+1)%len(p);face(n,m,[p[i],b[i],b[j],p[j]],True)
def swing(x,t):
 if not safe(x,t,1.45):return
 n='85A_observed_swing'
 for x1 in (x-1.10,x+1.10):
  for dt in (-.9,.9):rod(n,'MutedRed',pt(x1,t+dt,.09),pt(x1,t,2.25),.037,facets=10,solid=True)
 rod(n,'FenceGreen',pt(x-1.10,t,2.25),pt(x+1.10,t,2.25),.046,facets=10,solid=True)
 for xx in (x-.24,x+.24):rod(n,'Steel',pt(xx,t,2.19),pt(xx,t,.56),.009,facets=6)
 bx(n,'Wood',x,t,.56,.52,.29,.035,solid=True)
def climber(x,t):
 if not safe(x,t,1.2):return
 n='85A_observed_a_climber';a=pt(x-1,t,.08);b=pt(x,t,1.76);c=pt(x+1,t,.08)
 for d in (-.46,.46):
  aa=pt(x-1,t+d,.08);bb=pt(x,t+d,1.76);cc=pt(x+1,t+d,.08)
  stroke(n,'Green',[aa,bb,cc],.036,True)
 for k in range(1,6):
  u=k/6.;rod(n,'Yellow',pt(x-1+u,t-.46,.08+1.68*u),pt(x-1+u,t+.46,.08+1.68*u),.031,facets=8,solid=True)
 # inclined panel below rather than false vertical block
 # sloping pink climbing board as actual A-frame plane, generic handholds.
 play_plate(n,'Pink',[pt(x,t-.46,1.76),pt(x+1,t-.46,.08),pt(x+1,t+.46,.08),pt(x,t+.46,1.76)])
 for k in range(4):
  u=(k+.7)/5.;rod(n,'Yellow',pt(x+u,t-.24+.14*(k%2),1.76-1.68*u),pt(x+u+.03,t-.24+.14*(k%2),1.81-1.68*u),.044,.034,facets=8)
def slide(x,t):
 if not safe(x,t,1.6):return
 n='85A_observed_low_slide';
 for d in (-.37,.37):stroke(n,'Yellow',[pt(x-1.0,t+d,.08),pt(x,t+d,1.56),pt(x+1.7,t+d,.10)],.036,True)
 for k in range(1,6):
  u=k/6.;rod(n,'FenceGreen',pt(x-1+u,t-.37,.08+1.48*u),pt(x-1+u,t+.37,.08+1.48*u),.028,facets=8,solid=True)
 play_plate(n,'BlueSteel',[pt(x,t-.31,1.54),pt(x+1.7,t-.31,.10),pt(x+1.7,t+.31,.10),pt(x,t+.31,1.54)])
swing(*SWING);climber(*CLIMB);slide(*SLIDE)
# A coherent enclosed kindergarten perimeter replaces the visually impossible
# short free-standing fragments. 2025 photo shows thin green vertical railing.
# Ends are joined at the six real parcel corners; only gates intentionally break.
def kindergarten_fence():
 name='85B_kindergarten_connected_perimeter'
 ring=KPTS+[KPTS[0]]
 for a,b0 in zip(ring,ring[1:]):
  a,b0=np.array(a,float),np.array(b0,float);dd=b0-a;L=np.linalg.norm(dd);u=dd/L
  cuts=[(0.,L)]
  for gate in KGATES:
   p=np.array(gate,float);k=float(np.dot(p-a,u))
   if -0.02<=k<=L+.02 and np.linalg.norm(p-(a+k*u))<.2:
    cuts=[(lo,min(hi,k-1.28)) for lo,hi in cuts if lo<k-1.28]+[(max(lo,k+1.28),hi) for lo,hi in cuts if hi>k+1.28]
  for lo,hi in cuts:
   if hi-lo<.15:continue
   pp=[a+u*v for v in sample(lo,hi,2.2)]
   for q in pp:rod(name,'FenceGreen',pt(*q,.025),pt(*q,1.46),.046,facets=10,solid=True)
   for p0,p1 in zip(pp,pp[1:]):
    for z in (.23,1.32):rod(name,'FenceGreen',pt(*p0,z),pt(*p1,z),.023,facets=8,solid=True)
    for qq in np.linspace(p0,p1,max(2,int(np.linalg.norm(p1-p0)/.145)+1))[1:-1]:
     rod(name,'FenceGreen',pt(*qq,.13),pt(*qq,1.35),.014,facets=6)
kindergarten_fence()
# Satellite's four small roof footprints are approximate open-sided shade covers.
# Do not invent colorful equipment or additional permanent buildings. Their paths
# reach the same coherent internal walkway.
for i,(x,t) in enumerate(KSHELTERS):
 if not safe(x,t,2.05) or not K85B.buffer(-.25).covers(Point(x,t).buffer(2.1)):continue
 nm='85B_observed_shade_cover_%02d'%(i+1)
 for dx in (-1.55,1.55):
  for dt in (-1.28,1.28):rod(nm,'FenceGreen',pt(x+dx,t+dt,.06),pt(x+dx,t+dt,2.25),.043,facets=8,solid=True)
 bx(nm,'Roof',x,t,2.27,3.7,3.12,.12,solid=True)
 # Seating in the shelter is deliberately left unset (not visible).
# Verify scope and disjointness. A few decorative vertical parts intentionally
# share pavement contact (not coplanar top overlap). Throw before asset export on conflict.
G={'road':ROAD,'walk':WALK_ASPH,'pavers':PAVERS,'curb':CURB,'dirt':DIRT,'gravel':GRAVEL,'lot10A':LOT,'grass':GRASS,'field':FIELD,'fieldwear':WEAR,'play_red':PLAY_RED,'play8':PLAY8,'play_sand':PLAY_SAND,'school_patch':PLAY8_SAND,'preserved':PRESERVE,'house_mask':Hmask,'portal_mask':PORTALS,'generic_road':GEN_ROAD,'generic_walk':GEN_WALK,'scope':SCOPE}
primary=[k for k in G if k not in ('preserved','house_mask','portal_mask','generic_road','generic_walk','scope')]
for i,a in enumerate(primary):
 assert G[a].intersection(Hmask).area < .01,(a,'house',G[a].intersection(Hmask).area)
 assert G[a].intersection(PROTECTED).area<.015,(a,'preserve',G[a].intersection(PROTECTED).area)
 for b0 in primary[i+1:]:
  assert G[a].intersection(G[b0]).area<.015,(a,b0,G[a].intersection(G[b0]).area)
# Retain exact source/input SHA separately; materialized map imagery is never stored.
M={'origin':list(O),'right':list(R),'forward':list(F),'sourceRoads':REPLACED,'northTail':'194199479296','northTailCutT':-36.,'targets':IDS,'bounds':list(SCOPE.bounds),'area':{k:round(p.area,3)for k,p in G.items()},'entryCount':len(LANDINGS),'source':'Mac Native snapshot + hand visual panoramas and satellite; no copied assets'}
assert ROAD.intersection(K85B.buffer(.1)).area<.015, 'motor roadway enters kindergarten'
for r in NETWORK:
 hit=LineString(r['points']).intersection(K85B.boundary)
 assert hit.difference(join(*[Point(*p).buffer(1.0) for p in KGATES])).is_empty,('path crosses fence',r['name'],hit.wkt)

M['referenceRevision']='v3.1: connected 85A public courtyard and exact approximate six-sided kindergarten parcel'
M['kindergartenBoundary']=KPTS;M['kindergartenGates']=KGATES;M['walkNetwork']=NETWORK
M['publicPlayCluster']=[SWING,CLIMB,SLIDE];M['shadeCoverFootprints']=KSHELTERS
E0={'groups':[dict(name=k[0],material=k[1],solid=k[2],road=k[3],vertices=v[0],faces=v[1])for k,v in h.B.items()],'meta':M,'polys':{k:p.wkt for k,p in G.items()}}
print('areas',M['area'],'parts',len(h.B),'faces',sum(len(q[1])for q in h.B.values()),'entry approaches',len(LANDINGS),flush=True)
(W/'yard_geometry.json').write_text(json.dumps(E0,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(M,indent=2,ensure_ascii=False))
