"""Non-geographic visual design context from already installed GAME art; no school security/perimeter tracing."""
from pathlib import Path
import math,sys,struct,json,hashlib
import numpy as np
B=Path(__file__).parent;NY=Path('/private/tmp/CityBuildRedDistrict/NorthYards');sys.path.insert(0,str(NY));from survey import *
from shapely import set_precision
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union as union
from shapely.affinity import affine_transform
from PIL import Image,ImageDraw
R=Path.home()/'Documents/GitHub/Evolution';Root=R/'Game/Assets/Resources/Kemerovo'
def clean(p):return set_precision(p.buffer(0),.002)
def polys(g):return [g]if g.geom_type=='Polygon'and not g.is_empty else [p for h in getattr(g,'geoms',[])for p in polys(h)]
def lineparts(g):return [g]if g.geom_type=='LineString'and not g.is_empty else [p for h in getattr(g,'geoms',[])for p in lineparts(h)]
P0=np.array(worldpix(0,0));dx=np.array(worldpix(1,0))-P0;dy=np.array(worldpix(0,1))-P0
project=lambda g:affine_transform(g,[dx[0],dy[0],dx[1],dy[1],P0[0],P0[1]])
def native_house(h):return Polygon(h['rings'][0],h['rings'][1:]).buffer(0) if h['rings']else Polygon()
school=native_house(d[-4540438528]);district=Polygon(json.loads((NY.parent/'scope/scope.json').read_text())['polygonXZ'])
# Broad game design region (art decision, not a real parcel boundary).
region=project(box(305,380,595,655))
neighbors=clean(union([native_house(h)for i,h in d.items()if i!=-4540438528 and h['rings']and native_house(h).intersects(region)]))
stock=[];nativeBuilding=clean(school.union(neighbors))
for rr in roads:
 ln=LineString(rr['points'])
 if ln.intersects(region.buffer(10)):stock.append(ln.buffer(rr['width']*.50+(1.05 if rr['kind']>0 else .30),cap_style=2,join_style=1))
from re import search,findall
ed=(R/'Game/Assets/City/ManualEdits.asset').read_text()
for block in ed.split('\n  - pavement:')[1:]:
 block=block.split('\n  - ')[0];m=search(r'cell: \{x: (-?\d+), y: (-?\d+)\}\s+points:([\s\S]*?)    flatCoordinates:',block)
 if not m:continue
 ix,iy=map(int,m.group(1,2));seq=[(1024*ix+float(x),1024*iy+float(y))for x,y in findall(r'\{x: ([^,]+), y: [^,]+, z: ([^}]+)\}',m[3])]
 w=search(r'\n    width: ([-.\d]+)',block)
 if w and len(seq)>=2 and LineString(seq).intersects(region.buffer(8)):stock.append(LineString(seq).buffer(float(w[1])/2+.3,cap_style=2))
def read_rds(file,cell):
 data=file.read_bytes();p=12;foot={};n=struct.unpack_from('<I',data,8)[0];assert data[:4]==b'RDS4'
 for j in range(n):
  labels=[]
  for k in range(3):ss=struct.unpack_from('<H',data,p)[0];p+=2;labels.append(data[p:p+ss].decode());p+=ss
  so,ro,nv,ni=struct.unpack_from('<BBII',data,p);p+=10;v=np.frombuffer(data,'<f4',5*nv,p).reshape(-1,5);p+=20*nv;ii=np.frombuffer(data,'<u4',ni,p).reshape(-1,3);p+=4*ni
  pp=v[:,[0,2]].astype(float)+np.multiply(cell,1024).astype(float);bb=box(*pp.min(0),*pp.max(0))
  if not region.intersects(bb)or labels[1] in ('SchoolFence','PaintedLine','SchoolMarigold','Steel','Timber','PaintBlue','PaintRed'):continue
  # Read game surface positions; no access plan inferred. Only used to avoid overlaps.
  for ind in ii:
   if v[ind,1].max()>.24:continue
   tr=Polygon(pp[ind])
   if tr.area>.001 and region.intersects(tr):foot.setdefault(labels[1],[]).append(tr)
 return {k:union(v)for k,v in foot.items()}
artGround=[];artHard=[];artGreen=[];otherGround=[];priorPlants=[];guards={}
for p in (Root/'RedDistrict').glob('Plan_*.json'):
 c=tuple(map(int,p.stem.split('_')[1:]));q=json.loads(p.read_text());guards[str(p.relative_to(R))]=hashlib.sha256(p.read_bytes()).hexdigest()
 for layer in q['layers']:
  rr=Root/(layer['resource']+'.bytes')
  if rr.exists():
   g=read_rds(rr,c)
   if g:
    allv=union(list(g.values()));guards[str(rr.relative_to(R))]=hashlib.sha256(rr.read_bytes()).hexdigest()
    if rr.name.startswith('School36'):
     artGround.append(allv)
     for k,v in g.items():
      if k in ('Grass','Soil','SchoolNaturalTurf'):artGreen.append(v)
      else:artHard.append(v)
    else:otherGround.append(allv)
  for a in layer.get('plants',[]):
   pos=(a['x']+c[0]*1024,a['z']+c[1]*1024)
   if region.covers(Point(*pos)):priorPlants.append((pos,a['kind'],a.get('scale',1.)))
# General game art envelope, intentionally not actual property outline. Separate school/sport artwork from neighboring scenery.
AG=clean(union(artGround));AH=clean(union(artHard));AL=clean(union(artGreen));OG=clean(union(otherGround));ST=clean(union(stock))
# Aesthetic rail should not cross any present pavement, native roads, or other 3D geometry.
hard=clean(union([nativeBuilding.buffer(1.0),ST.buffer(.6),AH.buffer(.38),OG.buffer(.5)]))
# Plant crown contacts not strictly blocking (plants can grow behind metal); avoid trunks and larger hedge centers.
plantMask=clean(union([Point(*p).buffer(.4 if ('Leafy'in k or 'Pine'in k) else .19)for p,k,s in priorPlants]))
blocked=clean(hard.union(plantMask))
if __name__=='__main__':
 x0,y0,x1,y1=305,380,595,655;K=3;im=Image.new('RGB',((x1-x0)*K,(y1-y0)*K),'#c4c6c9');dd=ImageDraw.Draw(im)
 def scr(pt):x,y=pix(*pt);return ((x-x0)*K,(y-y0)*K)
 def fill(poly,color):
  for p in polys(poly):
   m=Image.new('1',im.size);d2=ImageDraw.Draw(m);d2.polygon([scr(q)for q in p.exterior.coords],fill=1)
   for ring in p.interiors:d2.polygon([scr(q)for q in ring.coords],fill=0)
   im.paste(color,mask=m)
 fill(region.intersection(district),'#9eb58d');fill(nativeBuilding,'#777981');fill(ST,'#60646a');fill(OG,'#b29b8d');fill(AL,'#83a574');fill(AH,'#ceb09b')
 for p,k,s in priorPlants:
  x,z=scr(p);r=3 if 'Leafy'in k or 'Pine'in k else 1.5;dd.ellipse((x-r,z-r,x+r,z+r),fill='#355946')
 for x in range(x0,x1,5):
  if x%20==0:dd.text(((x-x0)*K+2,1),str(x),fill='white',stroke_width=1,stroke_fill='#333')
 for y in range(y0,y1,5):
  if y%20==0:dd.text((1,(y-y0)*K+1),str(y),fill='white',stroke_width=1,stroke_fill='#333')
 for y in range(y0,y1,10):
  for x in range(x0,x1,10):dd.point(((x-x0)*K,(y-y0)*K),fill='white')
 im.save(B/'game-art-context.jpg',quality=92)
 print('art-ground footprint',round(AG.area),'art hard',round(AH.area),'art green',round(AL.area),'other ground',round(OG.area),'plant count',len(priorPlants))
