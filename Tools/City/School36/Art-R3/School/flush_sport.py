"""Fix distant sport-line z-fighting without changing sport plan, equipment, decorative LOD or physical shell."""
from pathlib import Path
import math,sys,struct,json,hashlib
import numpy as np
from io import BytesIO
from collections import defaultdict
import ctypes as C
B=Path(__file__).parent;R=Path.home()/'Documents/GitHub/Evolution';NY=Path('/private/tmp/CityBuildRedDistrict/NorthYards');sys.path.insert(0,str(NY));from survey import *
from shapely import set_precision,to_wkb,from_wkb
from shapely.geometry import Polygon
from shapely.ops import unary_union as union
D=B/'sport-flush';D.mkdir(exist_ok=True)
original=R/'Game/Assets/Resources/Kemerovo/School36Sports_1_1.bytes';raw=original.read_bytes()
approvedSHA='61318373016b173d15ea7cf849cf72dc9d2e986afa7d45723d98ea903b6fd0e6'
sha=lambda p:hashlib.sha256(p).hexdigest();assert sha(raw)==approvedSHA
def read(data):
 magic,v,n=struct.unpack_from('<4sII',data);assert magic==b'RDS4'and v==1
 i=12;a=[]
 for _ in range(n):
  st=i;labels=[]
  for j in range(3):ss=struct.unpack_from('<H',data,i)[0];i+=2;labels.append(data[i:i+ss].decode());i+=ss
  solid,road,nv,ni=struct.unpack_from('<BBII',data,i);i+=10;f=np.frombuffer(data,'<f4',5*nv,i).reshape(-1,5);i+=20*nv;idx=np.frombuffer(data,'<u4',ni,i).reshape(-1,3);i+=4*ni
  a.append((labels,solid,road,f,idx,data[st:i]))
 assert i==len(data);return a
old=read(raw);sportM=('SchoolTrack','SchoolTurf','SchoolCourtRed','SchoolCourtDark','SchoolCourtGreen')
matGroups=defaultdict(list);marks=[];keep=[];move=[]
for p in old:
 name,mat,_=p[0];so,ro,f,ii,b=p[1:]
 if not so and mat in sportM:matGroups[mat].append(p);move.append(p)
 elif not so and mat=='PaintedLine' and name.startswith('SportsPaint_'):marks.append(p);move.append(p)
 else:keep.append(p)
assert all(matGroups[k]for k in sportM) and marks and all(not p[1]for p in move)
# All markings are cut into the same flat surface, not overlapping decals. Existing footprint contours are kept.
# Working precision below 1mm, epsilon 0.0004m along line boundary prevents float rounding overlaps.
def ground(p):
 f=p[3];return [Polygon(f[idx][:,[0,2]])for idx in p[4] if Polygon(f[idx][:,[0,2]]).area>1e-8]
def clean(q):return set_precision(q.buffer(0),.0004)
def polys(g):return [g]if g.geom_type=='Polygon'and not g.is_empty else [p for h in getattr(g,'geoms',[])for p in polys(h)]
paint=clean(union([g for p in marks for g in ground(p)]));base={m:clean(union([g for p in ps for g in ground(p)]))for m,ps in matGroups.items()}
ys={m:float(ps[0][3][0,1])for m,ps in matGroups.items()}
parts=[];tests=[];emitCount=0
api=(NY/'build_north.py').read_text();i=api.index('lib=C.CDLL');j=api.index('def intersections(',i);exec(api[i:j])
# Partition both disjoint surfaces into 64m spatial bins: keeps face budgets narrow.
from shapely.geometry import box
def emit(mat,geom,y,name):
 accum=[]
 for ix in range(16):
  for iz in range(16):
   g=clean(geom.intersection(box(64*ix,64*iz,64*(ix+1),64*(iz+1))))
   if g.area<.00005:continue
   v=[];idx=[];seen={};aa=0
   for p in polys(g):
    if p.area<=.0000008:continue
    for tri in tris(p):
     if tri.area<.000000035:continue
     a=list(tri.exterior.coords)[:3];u,b,w=a
     if (b[0]-u[0])*(w[1]-u[1])-(b[1]-u[1])*(w[0]-u[0])>0:a.reverse()
     # Retain exact unchanged sport UV frame, but create flush white/object material boundary.
     for x,z in a:
      vv=(round(x,4),y,round(z,4),round((1024+x)/4,5),round((1024+z)/4,5))
      if vv not in seen:seen[vv]=len(v);v.append(vv)
      idx.append(seen[vv])
     aa+=tri.area
   if not idx:continue
   assert abs(aa-g.area)<.008,(mat,aa,g.area)
   buf=BytesIO()
   for s in [f'SportFlush_{name}_{ix}_{iz}',mat,'']:q=s.encode();buf.write(struct.pack('<H',len(q))+q)
   buf.write(struct.pack('<BBII',0,0,len(v),len(idx)));buf.write(np.array(v,dtype='<f4').tobytes());buf.write(np.array(idx,dtype='<u4').tobytes())
   accum.append(buf.getvalue())
 return accum
for mat,field in base.items():
 mark=clean(paint.intersection(field));bd=clean(field.difference(mark))
 # Flush matching y (no depth offset, no overlapping material). Same union/bounds as previous authored surface.
 err=field.symmetric_difference(union([mark,bd])).area;over=mark.intersection(bd).area
 assert err<=.025 and over<.015,(mat,err,over)
 parts+=emit(mat,bd,ys[mat],mat);parts+=emit('PaintedLine',mark,ys[mat],mat+'_Line')
 tests.append({'mat':mat,'oldFootprintM2':field.area,'paintM2':mark.area,'unionErrorM2':err,'paintVsBaseOverlapM2':over})
baseBytes=[p[-1]for p in keep];new=struct.pack('<4sII',b'RDS4',1,len(baseBytes)+len(parts))+b''.join(baseBytes+parts)
res=read(new);assert [p[-1]for p in res[:len(keep)]]==baseBytes
assert all(not p[1]for p in res[len(keep):]);names=[p[0][0]for p in res];assert len(set(names))==len(names)
for p in res[len(keep):]:
 v=p[3];ii=p[4];t=v[ii][:,:,:3].astype(float);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);assert np.min(norm[:,1])>1e-9,(p[0],float(np.min(norm[:,1])))
(D/'School36Sports_1_1.bytes').write_bytes(new)
(D/'manifest.json').write_text(json.dumps({'originalSHA256':approvedSHA,'replacementSHA256':sha(new),'unchangedBlocks':len(keep),'unchangedDigest':sha(b''.join(baseBytes)),'preservedPhysicsParts':sum(p[1]for p in keep),'preservedNearFenceParts':sum(p[0][1]=='SchoolFence'for p in keep),'replacedVisualParts':len(move),'newVisualParts':len(parts),'oldTriangleCount':sum(len(p[4])for p in old),'newTriangleCount':sum(len(p[4])for p in res),'surfaces':tests,'note':'No new polygons outside accepted sports footprint. White line regions separated from corresponding coloured surfaces, true coplanar nonoverlap. Do not change far-fence resource, physics, frame or placement.'},indent=2));print((D/'manifest.json').read_text())
