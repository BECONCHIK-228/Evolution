"""Small purely fictional decorative garden vignette in the existing game model's visual atrium. No real-world layout or access."""
from context import *
from shapely import to_wkb,from_wkb
from io import BytesIO
from collections import defaultdict,Counter
import ctypes as C,itertools
O=B/'atrium-art';O.mkdir(exist_ok=True)
H=Polygon(d[-4540438528]['rings'][1]);f=clean(H.intersection(available))
# Use one simple art surface, avoid buffering a huge multi-ring external mask which can fill tiny holes.
f=clean(f.buffer(-1.1,quad_segs=5))
assert f.area>200
# Decorative broad paving around one rounded garden composition, not a path to any exit.
inner=clean(f.buffer(-3.45,quad_segs=5).buffer(.48,quad_segs=4))
grass=inner
# Two decorative flowerbeds in the center of the existing GAME space (art choice only).
c=np.array(inner.centroid.coords[0]);ax=dx/np.linalg.norm(dx)
bed0=Point(*(c+ax*2.7)).buffer(2.0,quad_segs=18)
bed1=Point(*(c-ax*2.7)).buffer(2.0,quad_segs=18)
soil=clean(union([bed0,bed1]).intersection(grass.buffer(-.26)))
curb=clean(inner.boundary.buffer(.09,quad_segs=4).intersection(f))
areas={'SchoolGardenCurb':curb,'Soil':clean(soil.difference(curb.buffer(.004))),'Grass':clean(grass.difference(soil.buffer(.004)).difference(curb.buffer(.004))),'KG238Paving':clean(f.difference(inner.buffer(.15)).difference(curb.buffer(.004)))}
assert all(q.intersection(reserve).area<.01 for q in areas.values())
assert max((a.intersection(b).area for a,b in itertools.combinations(areas.values(),2)),default=0)<.01
# Existing final landscape bytes: verify additive layer doesn't duplicate any prior installed art.
prior=[]
for p in (B/'landscape').glob('*.bytes'):
 q,_=read_rds(p,tuple(map(int,p.stem.split('_')[-2:])));prior.append(q)
assert union(prior).intersection(f).area<.005
api=(NY/'build_north.py').read_text();i=api.index('lib=C.CDLL');j=api.index('def intersections(',i);exec(api[i:j])
h={'SchoolGardenCurb':.12,'Soil':.066,'Grass':.052,'KG238Paving':.074}
groups=defaultdict(lambda:[[],[],{}])
def emit(k,vv,name=None):
 avg=np.mean(vv,axis=0);cell=tuple(map(int,avg[[0,2]]//1024));g=groups[(cell,k,name or k)];vs,ii,se=g
 for x,y,z in vv:
  a=(round(x-1024*cell[0],4),float(y),round(z-1024*cell[1],4),round(x if k=='KG238Paving'else x/4,5),round(z if k=='KG238Paving'else z/4,5))
  if a not in se:se[a]=len(vs);vs.append(a)
  ii.append(se[a])
for k,g in areas.items():
 for cell in [(1,1),(1,2)]:
  clip=clean(g.intersection(box(1024*cell[0],1024*cell[1],1024*(cell[0]+1),1024*(cell[1]+1))))
  for p in polys(clip):
   if p.area<.001:continue
   for q in tris(p):
    u=list(q.exterior.coords)[:3];a,b,c0=u
    if (b[0]-a[0])*(c0[1]-a[1])-(b[1]-a[1])*(c0[0]-a[0])>0:u.reverse()
    if q.area>.000001:emit(k,[(x,h[k],z)for x,z in u],'AtriumArt')
for p in polys(curb):
 for ring in [p.exterior,*p.interiors]:
  for a,b in zip(ring.coords,list(ring.coords)[1:]):
   if math.dist(a,b)<.03:continue
   v=[(a[0],.025,a[1]),(a[0],.12,a[1]),(b[0],.12,b[1]),(b[0],.025,b[1])]
   emit('SchoolGardenCurb',[v[0],v[1],v[2]],'AtriumEdge');emit('SchoolGardenCurb',[v[0],v[2],v[3]],'AtriumEdge')
# Four small decorative trees and low ornamental shrubs. Entirely fictional garden placement in existing 3D art.
plants=[];tree=[]
def add(xy,k,sz):
 if wall.distance(Point(*xy))<2.1 or reserve.distance(Point(*xy))<2.0:return False
 plants.append({'id':f'SchoolAtriumArt_{len(plants)+1}','kind':k,'worldXZ':[round(float(x),3) for x in xy],'yaw':float((len(plants)*53)%360),'scale':sz,'witness':'Original fictional decorative composition of the existing game model empty atrium; no real planting/access layout inferred','existingTreeExclusionM':2.8})
 return True
candidates=[];ms=areas['Grass'].buffer(-1.2)
lo=ms.bounds
if not ms.is_empty:
 for x in np.arange(lo[0]+1,lo[2],2.2):
  for z in np.arange(lo[1]+1,lo[3],2.2):
   if ms.covers(Point(x,z)):candidates.append((x,z))
for i in range(4):
 if not candidates:break
 xy=max(candidates,key=lambda p:min(min([math.dist(p,t)for t in tree],default=20),ms.boundary.distance(Point(p))*2))
 if add(xy,'Park4K_LeafyWide' if i%2==0 else 'Park4K_Leafy',.86+.06*(i%3)):tree.append(xy)
 candidates=[p for p in candidates if math.dist(p,xy)>5]
for p in polys(areas['Soil']):
 center=np.array(p.centroid.coords[0])
 for a in range(6):
  xy=center+1.05*np.array([math.cos(a*math.tau/6),math.sin(a*math.tau/6)])
  if p.buffer(-.25).covers(Point(*xy)):add(xy,'Park4K_Shrub' if a%2 else 'Park4K_Hedge',.8)
files=[]
for cell in sorted(set(k[0]for k in groups)):
 parts=[(k,v)for k,v in groups.items()if k[0]==cell and v[1]];f0=BytesIO();f0.write(struct.pack('<4sII',b'RDS4',1,len(parts)))
 for (_,k,name),(v,ii,se)in parts:
  for s in [name+'_'+k,k,'']:b=s.encode();f0.write(struct.pack('<H',len(b))+b)
  f0.write(struct.pack('<BBII',0,0,len(v),len(ii)));f0.write(np.array(v,dtype='<f4').tobytes());f0.write(np.array(ii,dtype='<u4').tobytes())
  vv=np.array(v);ix=np.array(ii).reshape(-1,3);q=vv[ix][:,:,:3];assert np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1).min()>1e-8
 name='School36AtriumArt_%d_%d.bytes'%cell;b=f0.getvalue();(O/name).write_bytes(b);files.append({'file':name,'cell':cell,'originWorldXZ':[1024*q for q in cell],'sha256':hashlib.sha256(b).hexdigest(),'groups':[{'mat':k[1],'triangles':len(v[1])//3,'collisionOnly':False}for k,v in parts]})
(O/'placements.json').write_text(json.dumps({'frame':'game world XZ','placements':plants},ensure_ascii=False,indent=2))
meta={'schema':'GameAtriumArt/1','resources':files,'frame':'RDS4 tile local xz; visual only; old terrain, model and physics remain. No actual institutional interior, entrance, or route information.','surfaceAreaM2':{k:round(p.area,3)for k,p in areas.items()},'numPark4K':len(plants),'placementSHA256':hashlib.sha256((O/'placements.json').read_bytes()).hexdigest(),'sourceGuards':guards,'materialMappings':{'SchoolGardenCurb':'Kemerovo/SchoolSports/SchoolGardenCurb','KG238Paving':'Kemerovo/ApprovedWalks/KG238Paving'},'existingOverlapM2':round(f.intersection(union([reserve,*prior])).area,7),'visualOnly':True}
(O/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(json.dumps(meta,ensure_ascii=False))
