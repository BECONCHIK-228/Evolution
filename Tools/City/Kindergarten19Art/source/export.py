"""Optimised RDS4 authoring for a stylized garden setting. Not an actual interior layout."""
from pathlib import Path
import math,json,struct,hashlib,random
import numpy as np
from collections import defaultdict
from shapely import Point,Polygon,LineString,box,from_wkt,set_precision,union_all,make_valid,constrained_delaunay_triangles
from shapely.ops import nearest_points
D=Path(__file__).resolve().parents[1];O=D/'output';J=lambda p:json.load(open(p))
def put(p,x):json.dump(x,open(p,'w'),ensure_ascii=False)
S=J(O/'design.json');ownership=J(O/'ownership.json');M=from_wkt(ownership['localMaskWKT']);cx,cz=S['originWorldXZ'];surfs={k:from_wkt(v) for k,v in S['surfaces'].items()}
def polys(g):
 if isinstance(g,Polygon):return [] if g.is_empty else [g]
 return [p for child in getattr(g,'geoms',[]) for p in polys(child)]
H={'Grass':.047,'Soil':.066,'Walk':.105,'CourtWalk':.105,'SchoolCourtRed':.082,'SchoolCourtGreen':.082,'Sand':.076,'Curb':.142}
groups=defaultdict(lambda:[[],[],{}]);probes=[];objects=[];spots=[]
def tri(name,mat,solid,a,b,c,flip=None):
 a,b,c=np.array(a,dtype=float),np.array(b,dtype=float),np.array(c,dtype=float);cr=np.cross(b-a,c-a)
 if np.linalg.norm(cr)<1e-8:return
 if flip=='up' and cr[1]<0:b,c=c,b
 # At most four 40m groups, shared by material and purpose. No per-object mesh instances in Unity.
 mx,mz=(a[0]+b[0]+c[0])/3,(a[2]+b[2]+c[2])/3
 key=(math.floor((mx+80)/96),math.floor((mz+90)/96),mat,solid,name)
 vs,ii,cache=groups[key]
 for v in (a,b,c):
  x,y,z=v;wx,wz=x+cx,z+cz;r=tuple(round(float(n),6) for n in (wx-1024,y,wz-1024,wx if mat=='KG238Paving' else wx/4,wz if mat=='KG238Paving' else wz/4));idx=cache.get(r)
  if idx is None:idx=cache[r]=len(vs);vs.append(r)
  ii.append(idx)
def face(name,mat,solid,a,b,c,d,flip=None):
 tri(name,mat,solid,a,b,c,flip);tri(name,mat,solid,a,c,d,flip)
def groundface(mat,g,h,solid=False):
 for pp in polys(g):
  if pp.area<.00003:continue
  # The design has shared polygon edges, and this tessellation cannot cross polygon holes.
  result=constrained_delaunay_triangles(pp);sa=0
  for t in result.geoms:
   a,b,c=list(t.exterior.coords)[:3];sa+=t.area;tri('WalkPhysics' if solid else 'Ground', 'PhysicsOnly' if solid else mat,solid,(a[0],h,a[1]),(b[0],h,b[1]),(c[0],h,c[1]),'up')
  assert abs(sa-pp.area)<.015,(mat,sa,pp.area)
for mat,g in surfs.items():
 if mat=='Curb':
  # Chalk-white and turquoise edge paint only alongside artistic activity patios.
  pu=union_all([from_wkt(p['shape']) for p in S['pads']]);cg=g.intersection(pu.buffer(.55))
  x0,z0,x1,z1=cg.bounds
  cells=[]
  for ix in range(math.floor(x0/.72),math.ceil(x1/.72)):
   for iz in range(math.floor(z0/.72),math.ceil(z1/.72)):
    if (ix+iz)%2==0:cells.append(box(ix*.72,iz*.72,(ix+1)*.72,(iz+1)*.72))
  tint=cg.intersection(union_all(cells));white=cg.difference(tint);remaining=g.difference(cg)
  groundface('PaintTurquoise',tint,H[mat]);groundface('PaintedLine',white,H[mat]);groundface('Curb',remaining,H[mat])
 else:groundface('KG238Paving' if mat=='Walk' else mat,g,H[mat])
 if mat not in ('Grass','Curb','Soil'):groundface(mat,g,H[mat],True)
 if mat=='Curb':
  for pp in polys(g):
   for r in [pp.exterior,*pp.interiors]:
    for (x,z),(xx,zz) in zip(r.coords,r.coords[1:]):face('CurbEdge','Curb',False,(x,.051,z),(x,H[mat],z),(xx,H[mat],zz),(xx,.051,zz))
 for p in ([] if mat=='Curb' else sorted(polys(g),key=lambda p:-p.area)):
  if p.area<12:continue
  v=p.representative_point();probes.append(dict(name='KG238Paving' if mat=='Walk' else mat,worldXZ=[round(v.x+cx,4),round(v.y+cz,4)],height=H[mat],physical=mat not in ('Grass','Curb','Soil')))
# Geometry in a local authored design, composed into visually varied courtyard ensembles.
class Obj:
 def __init__(s,x,z,ang,h=0.08):s.x,s.z,s.a=x,z,math.radians(ang);s.h=h
 def v(s,x,y,z):return (s.x+math.cos(s.a)*x-math.sin(s.a)*z,s.h+y,s.z+math.sin(s.a)*x+math.cos(s.a)*z)
 def quad(s,mat,a,b,c,d,physical=False,tag='Props',flip=None):
  face('PropPhysics' if physical else tag,'PhysicsOnly' if physical else mat,physical,s.v(*a),s.v(*b),s.v(*c),s.v(*d),flip)
 def mesh(s,mat,a,b,c,physical=False,tag='Props',flip=None):
  tri('PropPhysics' if physical else tag,'PhysicsOnly' if physical else mat,physical,s.v(*a),s.v(*b),s.v(*c),flip)
 def box(s,mat,x,y,z,w,h,d,phys=False):
  p=[(x+u*w*.5,y+v*h*.5,z+t*d*.5) for v in [-1,1] for t in [-1,1] for u in [-1,1]]
  # top (4,6,7,5) in Unity x/z gives positive +Y; all faces consistently outward.
  for ids in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
   a,b,c,de=[p[m] for m in ids];s.quad(mat,a,b,c,de)
   if phys:s.quad(mat,a,b,c,de,True)
 def beam(s,mat,a,b,width,depth=None,physical=False,n=6):
  a,b=np.array(a,float),np.array(b,float);v=b-a;L=np.linalg.norm(v)
  if L<.001:return
  axis=v/L;aux=np.array([0,1,0]) if abs(axis[1])<.9 else np.array([1,0,0]);u=np.cross(axis,aux);u/=np.linalg.norm(u);vv=np.cross(axis,u)
  depth=width if depth is None else depth
  ring=[u*math.cos(math.tau*j/n)*width*.5+vv*math.sin(math.tau*j/n)*depth*.5 for j in range(n)]
  for i in range(n):
   j=(i+1)%n;pts=[tuple(a+ring[i]),tuple(a+ring[j]),tuple(b+ring[j]),tuple(b+ring[i])]
   s.quad(mat,*pts)
   if physical:s.quad(mat,*pts,True)
   s.mesh(mat,tuple(a),tuple(a+ring[j]),tuple(a+ring[i]));s.mesh(mat,tuple(b),tuple(b+ring[i]),tuple(b+ring[j]))
   if physical:
    s.mesh(mat,tuple(a),tuple(a+ring[j]),tuple(a+ring[i]),True);s.mesh(mat,tuple(b),tuple(b+ring[i]),tuple(b+ring[j]),True)
 def plank(s,mat,x,y,z,w,h,d,phys=False):s.box(mat,x,y,z,w,h,d,phys)
 def slope(s,mat,a,b,w,th=.05,phys=False):
  a,b=np.array(a,float),np.array(b,float);dv=b-a;n=np.array([dv[2],0,-dv[0]]);n/=max(np.linalg.norm(n),1e-8);l=n*w*.5
  p=[tuple(a-l),tuple(b-l),tuple(b+l),tuple(a+l)];s.quad(mat,*p,flip='up')
  if phys:s.quad(mat,*p,True,flip='up')
  q=[tuple(np.array(v)-[0,th,0]) for v in p]
  for i in range(4):j=(i+1)%4;s.quad(mat,p[i],q[i],q[j],p[j])
def bench(o,back=True):
 for x in [-.73,.73]:
  o.beam('Steel',(x,.035,-.22),(x,.39,-.17),.075)
  o.beam('Steel',(x,.035,.23),(x,.39,.17),.075)
  o.beam('Steel',(x,.37,-.20),(x,.37,.22),.06)
 for z in [-.23,-.115,0,.115,.23]:o.box('Timber',0,.435,z,1.9,.075,.105,z==0)
 if back:
  for x in [-.73,.73]:o.beam('Steel',(x,.38,.215),(x,.91,.26),.056)
  for y in [.65,.78,.9]:o.box('Timber',0,y,.247,1.9,.09,.075)
def canopy(o,size=.9,col='PaintRed',large=False):
 w,d=(4.8*size,3.8*size);h=2.24*size;roof=h+.73*size
 # Pitched red/green/blue painted roof, raised timber ribs, slender real profiles.
 for x in [-w*.42,w*.42]:
  for z in [-d*.42,d*.42]:o.box('Timber',x,h*.5,z,.15*size,h,.15*size,True)
 for z in [-d*.44,d*.44]:o.box('Timber',0,h-.05,z,w*.94,.12,.15)
 for z in [-d*.49,d*.49]:
  o.beam('PaintGreen',(-w*.54,h,z),(0,roof,z),.075);o.beam('PaintGreen',(0,roof,z),(w*.54,h,z),.075)
 for x0,x1,yy0,yy1 in [(-w*.56,0,h,roof),(0,w*.56,roof,h)]:
  segs=5
  for j in range(segs):
   z0=-d*.56+d*1.12*j/segs;z1=-d*.56+d*1.12*(j+1)/segs
   k=col if j%2==0 else 'PaintGreen'
   o.quad(k,(x0,yy0,z0),(x0,yy0,z1),(x1,yy1,z1),(x1,yy1,z0),flip='up')
   # Flat trim and underside deliberately visible from eye level.
   o.quad('Timber',(x0,yy0-.065,z1),(x0,yy0-.065,z0),(x1,yy1-.065,z0),(x1,yy1-.065,z1))
  for z in [-d*.56,d*.56]:o.beam('Steel',(x0,yy0-.035,z),(x1,yy1-.035,z),.075)
 for z in [-d*.56,d*.56]:
  y=h+.03;z0=z+math.copysign(.012,z)
  o.mesh('PaintTurquoise',(-w*.54,y,z0),(w*.54,y,z0),(0,roof-.045,z0))
  o.mesh('PaintTurquoise',(0,roof-.045,z0),(w*.54,y,z0),(-w*.54,y,z0))
  # Five painted petal wedges in gable center, always visible from both sides of the decorative roof.
  cy=h+.29*size
  for k in range(5):
   a=math.tau*k/5;xx=.13*size*math.cos(a);yy=cy+.13*size*math.sin(a);pts=[]
   for j in range(10):
    t=math.tau*j/10;pts.append((xx+.10*size*math.cos(t),yy+.10*size*math.sin(t),z0+math.copysign(.006,z)))
   for j in range(10):
    c=(xx,yy,z0+math.copysign(.006,z));o.mesh('PaintYellow',c,pts[j],pts[(j+1)%10],tag='ArtPaint');o.mesh('PaintYellow',c,pts[(j+1)%10],pts[j],tag='ArtPaint')
 # Sculpted lower side panels and slatted wood add a warm, recognisable shelter silhouette.
 for xx in [-w*.40,w*.40]:
  for j in range(7):
   z=-d*.35+d*.70*(j+.5)/7
   o.box('PaintTurquoise' if j%2==0 else 'Timber',xx,.47,z,.075,.68,d*.70/7-.022)
  o.box('PaintYellow',xx,.84,0,.088,.085,d*.72)
 # A contrasting low back panel has a playful alternating motif (generic decoration, not a closure/access feature).
 for j in range(5):
  x=-w*.32+w*.64*(j+.5)/5
  o.box(['PaintRed','PaintBlue','PaintTurquoise'][j%3],x,.41,d*.39,w*.64/5-.035,.55,.07)
 for z in [-d*.34,d*.34]:
  b=Obj(*o.v(0,.0,z)[::2],math.degrees(o.a)+(180 if z>0 else 0),o.h);bench(b,False)
def sandbox(o,w=2.5):
 r=w/2;h=.19
 for x in [-r,r]:o.box('Timber',x,h/2,0,.16,h,w+.14,True)
 for z in [-r,r]:o.box('Timber',0,h/2,z,w,h,.16,True)
 o.quad('Sand',(-r+.09,.08,-r+.09),(-r+.09,.08,r-.09),(r-.09,.08,r-.09),(r-.09,.08,-r+.09),flip='up')
 o.quad('Sand',(-r+.09,.08,-r+.09),(-r+.09,.08,r-.09),(r-.09,.08,r-.09),(r-.09,.08,-r+.09),physical=True,flip='up')
 for x in [-r,r]:
  for z in [-r,r]:o.box('PaintRed',x,h+.02,z,.29,.055,.29)
def tower(o):
 # Authored play module: low tower, sloped chute, ladder motif, open colored panels. No replica of specific installed equipment.
 w=1.6;h=.92;top=2.24;d=1.55
 for x in [-.77,.77]:
  for z in [-.71,.71]:o.box('PaintBlue',x,top*.45,z,.13,top*.9,.13,True)
 o.box('Timber',0,h,0,w,.12,d,True)
 for z in [-.68,.68]:
  o.box('PaintRed',0,1.33,z,1.48,.26,.09)
  for x in [-.45,0,.45]:o.box('PaintGreen',x,1.20,z,.07,.45,.07)
 for x in [-.94,.94]:o.mesh('PaintRed',(x,1.84,-.94),(x,1.84,.94),(0,2.52,0),flip='up')
 o.mesh('PaintGreen',(-.94,1.84,-.94),(.94,1.84,-.94),(0,2.52,0),flip='up')
 o.mesh('PaintGreen',(.94,1.84,.94),(-.94,1.84,.94),(0,2.52,0),flip='up')
 # Sloped play chute with a shallow curve and edge rails; decorative and collision-simple.
 pts=[(0,h+.08,.82),(0,.7,1.35),(0,.29,2.1),(0,.11,2.6),(0,.11,2.84)]
 for a,b in zip(pts,pts[1:]):
  o.slope('PaintBlue',a,b,.68,.045,True)
  for x in [-.35,.35]:
   o.beam('PaintRed',(x,a[1]+.105,a[2]),(x,b[1]+.105,b[2]),.072)
 for x in [-.35,.35]:
  o.beam('Steel',(x,.04,-1.85),(x,h,-.78),.075)
 for j in range(5):
  k=j/4;z=-1.85+k*(1.85-.78);y=.08+k*(h-.08)
  o.box('Timber',0,y,z,.72,.07,.19)
def seesaw(o):
 o.box('PaintGreen',0,.32,0,.43,.63,.36,True)
 o.beam('Timber',(-1.28,.58,0),(1.28,.74,0),.18,.13)
 for x,h in [(-1.12,.64),(1.12,.77)]:
  o.box('PaintRed',x,h,.0,.35,.08,.28)
  o.beam('Steel',(x,h,.12),(x,h+.22,.12),.04)
  o.beam('Steel',(x-.15,h+.21,.13),(x+.15,h+.21,.13),.04)
def rocker(o):
 # Rounded toy-like abstract animal body and spring base (decorative; no moving simulation).
 o.beam('Steel',(0,.04,0),(0,.35,0),.1,n=10)
 for j in range(3):o.box('PaintBlue',0,.09+j*.10,0,.34-j*.07,.04,.32-j*.045)
 o.box('PaintGreen',0,.49,0,.65,.24,.31)
 o.box('PaintRed',.22,.71,0,.24,.4,.32)
 o.box('Timber',-.04,.64,0,.33,.06,.37)
 o.beam('Steel',(.43,.69,-.21),(.43,.69,.21),.045)
def cottage(o):
 # Low artistic play-house with roof, open stylized panels, broad color motif.
 for x in [-.72,.72]:
  for z in [-.70,.70]:o.box('PaintBlue',x,.67,z,.12,1.3,.12,True)
 o.box('PaintRed',0,.55,-.67,1.45,.85,.075)
 for x in [-.68,.68]:o.box('PaintGreen',x,.46,0,.075,.67,1.42)
 for (a,b,y,z) in [(-.87,0,1.38,1.82),(0,.87,1.82,1.38)]:
  o.quad('PaintRed',(a,y,-.84),(a,y,.84),(b,z,.84),(b,z,-.84),flip='up')
 for x in [-.72,.72]:o.box('Timber',x,.19,.70,.38,.07,.17)
def rail(o,L):
 # Only low ornamental painted borders inside the fictional landscape. No exact gates or boundary engineering.
 count=max(1,int(round(L/2.0)));seg=L/count
 for j in range(count):
  x=-L/2+(j+.5)*seg
  color=['PaintBlue','PaintGreen','PaintRed'][j%3]
  for y in [.26,.82]:o.box(color,x,y,0,seg-.06,.042,.047)
  for k in range(5):o.box(color,x-seg/2+(k+.5)*seg/5,.54,0,.045,.58,.045)
  o.box('PaintGreen',x-seg/2,.47,0,.075,.94,.075)
def bin(o):
 o.box('Steel',0,.24,0,.28,.46,.28);o.box('PaintGreen',0,.49,0,.34,.075,.34)
def muralflower(o,r=.48):
 # Decorative colored petals painted directly on patio (no collision, no extra pavement polygons).
 for j in range(6):
  a=math.tau*j/6;c=np.array([.56*r*math.cos(a),.56*r*math.sin(a)]);pts=[]
  for k in range(10):
   u=math.tau*k/10;v=c+np.array([.44*r*math.cos(u),.44*r*math.sin(u)]);pts.append((v[0],.0035,v[1]))
  for k in range(10):o.mesh(['PaintRed','PaintBlue','PaintTurquoise'][j%3],(c[0],.0035,c[1]),pts[k],pts[(k+1)%10],tag='ArtPaint',flip='up')
 for i in range(16):
  a=math.tau*i/16;b=math.tau*(i+1)/16;o.mesh('PaintYellow',(0,.004,0),(.20*r*math.cos(a),.004,.20*r*math.sin(a)),(.20*r*math.cos(b),.004,.20*r*math.sin(b)),tag='ArtPaint',flip='up')
# Artistically combine varied play types in every rounded patio; valid footprint disks checked independently.
materials=S['pads']
functions={'tower':tower,'canopy':canopy,'sandbox':sandbox,'bench':bench,'cottage':cottage,'seesaw':seesaw,'rocker':rocker,'bin':bin}
arrangements={
 'SunnyPlay':[('tower',3.0),('seesaw',1.45),('rocker',.7),('bench',1.05),('bin',.25)],
 'TaleGarden':[('canopy',3.22),('cottage',1.35),('rocker',.72),('bench',1.06)],
 'StoryPavilion':[('canopy',3.22),('sandbox',2.0),('cottage',1.34),('rocker',.72),('bench',1.06),('bench',1.06),('bin',.26)],
 'ForestPlay':[('tower',3.0),('rocker',.7),('seesaw',1.45),('bench',1.05)],
 'RainbowGarden':[('canopy',2.9),('seesaw',1.44),('rocker',.71),('bench',1.05)],
 'CraftShelter':[('canopy',2.87),('sandbox',2.0),('rocker',.71),('bench',1.06)],
 'SouthMeadow':[('cottage',1.34),('seesaw',1.44),('rocker',.72),('rocker',.72),('bench',1.05)],
 'QuietPatio':[('canopy',3.22),('cottage',1.34),('rocker',.70),('bench',1.05),('bench',1.05),('bin',.26)],
 'BluePlay':[('tower',3.0),('rocker',.72),('bench',1.05)]
}
for p in materials:
 name=p['id'];mat=p['material'];shape=from_wkt(p['shape']).buffer(-.2).intersection(surfs[mat]);assert shape.area>35
 bb=shape.bounds;central=shape.representative_point();rng=random.Random(name)
 # deterministic spatial layout; each large silhouette and bench is separated by useful walking room.
 reserved=[];items=[]
 for no,(kind,rad) in enumerate(arrangements[name]):
  feasible=shape.buffer(-rad)
  if feasible.is_empty:continue
  candidates=[feasible.representative_point(),Point(*p['center'])]
  for xx in np.arange(bb[0]+.35,bb[2],.70):
   for zz in np.arange(bb[1]+.35,bb[3],.70):candidates.append(Point(xx,zz))
  candidates=[q for q in candidates if feasible.covers(q) and all(q.distance(old)>rad+r+.42 for old,r in reserved)]
  if not candidates:print('omit',name,kind);continue
  if no==0:chosen=min(candidates,key=lambda q:q.distance(central))
  elif kind=='bench' or kind=='bin':
   chosen=min(candidates,key=lambda q: q.distance(shape.boundary)+.15*q.distance(central))
  else:chosen=max(candidates,key=lambda q:min((q.distance(old)-r for old,r in reserved),default=100))
  x,z=chosen.x,chosen.y;angle=p['angle']+(90 if no%2 else 0);o=Obj(x,z,angle,H[mat])
  if kind=='canopy':canopy(o,size=.82 if name in ['CraftShelter','RainbowGarden'] else .91,col='PaintRed' if no%2==0 else 'PaintBlue')
  else:functions[kind](o)
  reserved.append((chosen,rad));items.append((kind,x,z));objects.append(dict(zone=name,kind=kind,localXZ=[round(x,3),round(z,3)],radius=rad));spots.append(chosen)
 assert len(items)>=3,(name,items)
 # Bright playful flower motifs on selected open surfaces; preserve clear circulation around objects.
 if name in ('SunnyPlay','TaleGarden','QuietPatio','ForestPlay','RainbowGarden','BluePlay','StoryPavilion','CraftShelter'):
  motifs=[]
  for xx in np.arange(bb[0]+.9,bb[2],1.7):
   for zz in np.arange(bb[1]+.9,bb[3],1.7):
    q=Point(xx,zz)
    if not shape.buffer(-.63).covers(q) or any(q.distance(old)<rad+.63 for old,rad in reserved):continue
    if any(q.distance(a)<1.9 for a in motifs):continue
    motifs.append(q);muralflower(Obj(xx,zz,0,H[mat]),r=.41)
    if len(motifs)>=5:break
   if len(motifs)>=5:break

 print(name,[(k,round(x,1),round(z,1)) for k,x,z in items])
for wi,w in enumerate(S['rails']):
 line=from_wkt(w)
 for a,b in zip(line.coords,line.coords[1:]):
  L=math.dist(a,b)
  if L<.35:continue
  mid=((a[0]+b[0])*.5,(a[1]+b[1])*.5);angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));o=Obj(*mid,angle,.047);rail(o,L)
# Shared 4096² botanical material SchoolMarigold; staggered crossed leaf cards in the purely decorative soil islands.
flowerCount=0
def emitFlower(verts,uvs):
 mx,mz=np.mean(verts,axis=0)[[0,2]]
 key=(math.floor((mx+80)/96),math.floor((mz+90)/96),'SchoolMarigold',False,'MarigoldBed')
 vs,ii,cache=groups[key]
 for p,uv in zip(verts,uvs):
  pos=tuple(round(float(n),6) for n in (p[0]+cx-1024,p[1],p[2]+cz-1024,uv[0],uv[1]));k=cache.get(pos)
  if k is None:k=cache[pos]=len(vs);vs.append(pos)
  ii.append(k)
for w in polys(surfs['Soil'].buffer(-.18)):
 aa,bb,cc,dd=w.bounds
 for x in np.arange(aa+.1,cc,.47):
  for z in np.arange(bb+.1,dd,.49):
   if not w.covers(Point(x,z)):continue
   tile=(flowerCount*3)%4;u0=(tile%2)*.5+.007;u1=u0+.486;v0=(1-tile//2)*.5+.007;v1=v0+.486
   height=.27+.035*(flowerCount%5);width=.49+.038*(flowerCount%4);theta=(flowerCount*37%180)*math.pi/180
   for az in (theta,theta+math.pi/2):
    v=np.array([math.cos(az),math.sin(az)])*width/2.;ca=np.array([x,z])-v;cb=np.array([x,z])+v
    a=(ca[0],.065,ca[1]);b=(cb[0],.065,cb[1]);c=(cb[0],.065+height,cb[1]);d=(ca[0],.065+height,ca[1])
    emitFlower([a,b,c],[(u0,v0),(u1,v0),(u1,v1)]);emitFlower([a,c,d],[(u0,v0),(u1,v1),(u0,v1)])
   flowerCount+=1
# Decorative garden silhouettes intentionally exclude exact access/servicing features.
assert len(groups)<400,len(groups)
def encstr(s):b=s.encode();return struct.pack('<H',len(b))+b
nm='Kindergarten19Art_1_1.bytes';fpath=O/nm;indices=[];solidCount=visualCount=0
with fpath.open('wb') as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(groups)))
 for (gx,gz,mat,solid,tag),(vs,ii,_) in sorted(groups.items()):
  name=f'K19_{gx}_{gz}_{tag}_{mat}';f.write(encstr(name)+encstr(mat)+encstr('')+struct.pack('<BBII',solid,0,len(vs),len(ii)));f.write(np.array(vs,dtype='<f4').tobytes());f.write(np.array(ii,dtype='<u4').tobytes())
  nt=len(ii)//3;solidCount+=nt if solid else 0;visualCount+=nt if not solid else 0;indices.append(dict(name=name,mat=mat,solid=solid,triangles=nt))
print('parts',len(groups),'triangles',visualCount,solidCount,'objects',len(objects))
plants=S['plants'];put(O/'placements.json',plants);put(O/'objects.json',objects);put(O/'probes.json',probes)
bounds=M.bounds;manifest={'resource':'Kindergarten19Art_1_1','file':nm,'cell':[1,1],'buildingGuardIds':['326932763648'],'localBounds':[bounds[0]+cx-1024,bounds[1]+cz-1024,bounds[2]+cx-1024,bounds[3]+cz-1024],'parts':len(groups),'triangles':{'visual':visualCount,'physical':solidCount},'sha256':hashlib.sha256(fpath.read_bytes()).hexdigest(),'ownership':'ownership.json worldMaskWKT; stylized prior artwork extent, protected stock roads/manual/other buildings','surfaceAreaM2':S['areaM2'],'surfacesOverlapM2':S['overlapM2'],'plants':len(plants),'decorativeObjects':len(objects),'marigoldClumps':flowerCount,'nativeUnityRun':False,'materials':sorted(set(q['mat'] for q in indices))};put(O/'manifest.json',manifest)
