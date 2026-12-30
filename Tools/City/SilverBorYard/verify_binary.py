import os,sys,json,struct,itertools
from pathlib import Path
R=Path(os.environ.get("EVOLUTION_ROOT",str(Path.home()/"Documents/GitHub/Evolution")))
sys.path.insert(0,str(R/"work/yardlibs"))
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
D=Path(os.environ.get('CITYBUILD_OUT',str(Path(__file__).parent))).expanduser().resolve();b=(D/'package/Game/Assets/Resources/Kemerovo/SilverBorYard.bytes').read_bytes()
pos=12;cnt=struct.unpack_from('<I',b,8)[0];polys=[];data=[];stats=[];deg=0;nans=0
for n in range(cnt):
 ss=[]
 for j in range(3):
  k=struct.unpack_from('<H',b,pos)[0];pos+=2;ss.append(b[pos:pos+k].decode());pos+=k
 solid,road,nv,ni=struct.unpack_from('<BBII',b,pos);pos+=10
 vv=np.frombuffer(b,dtype='<f4',count=nv*5,offset=pos).reshape(nv,5).astype(float);pos+=20*nv
 ii=np.frombuffer(b,dtype='<u4',count=ni,offset=pos).reshape(-1,3);pos+=4*ni
 assert np.max(ii)<nv and np.all(np.isfinite(vv))
 vs=vv[ii][:,:,:3]+[1024,0,2048]
 norm=np.cross(vs[:,1]-vs[:,0],vs[:,2]-vs[:,0])
 deg+=int(np.sum(np.linalg.norm(norm,axis=1)<.000003))
 stats.append((ss[0],ss[1],int(solid),nv,len(ii),int(np.sum(norm[:,1]>0))))
 if solid:
  for t,ny in zip(vs,norm[:,1]):
   if ny<=1e-8:continue
   p=Polygon(t[:,[0,2]])
   if p.is_valid and p.area>1e-8:polys.append(p);data.append((ss[0],t))
assert pos==len(b);tree=STRtree(polys)
def hits(x,z):
 q=Point(x,z);out=[]
 for i in tree.query(q,predicate='intersects'):
  tag,v=data[i];A=v[0];B=v[1];C=v[2];u=B-A;t=C-A
  den=u[0]*t[2]-u[2]*t[0]
  if abs(den)<1e-12:continue
  a=((x-A[0])*t[2]-(z-A[2])*t[0])/den; bb=(u[0]*(z-A[2])-u[2]*(x-A[0]))/den
  if -1e-5<=a<=1.00001 and -1e-5<=bb<=1.00001 and a+bb<=1.00001:out.append((float(A[1]+a*u[1]+bb*t[1]),tag))
 return sorted(out,reverse=True)
probes=json.loads((D/'qa/yard-probes.json').read_text());miss=[];obstruct=[]
for q in probes:
 hs=hits(q['x'],q['z'])
 tag=q['colliderContains']
 if q['allowedGround']:
  if hs:miss.append((q,hs[:3]))
  continue
 expected=[h for h in hs if tag in h[1] and q['minY']-1e-3<=h[0]<=q['maxY']+1e-3]
 if not expected:miss.append((q,hs[:3]))
 elif hs[0][0]>q['maxY']+.055:obstruct.append((q,hs[:3]))
witness=Path(os.environ.get('CITYBUILD_NATIVE_WITNESS','/private/tmp/CityBuildSilverBor/Integration/road-witness.json'))
samples=json.loads(witness.read_text())['samples'] if witness.is_file() else [];collide=[]
if not samples:print('Native road witnesses unavailable; local payload-only QA')
for q in samples:
 hs=hits(q['point']['x'],q['point']['z'])
 if hs and hs[0][0]>=q['y']-.005:collide.append((q,hs[:3]))
r={'parts':cnt,'degenerateTriangles':deg,'probes':len(probes),'misses':miss,'topObstacles':obstruct,'nativeRoadWitness':len(samples),'oldRoadCollision':collide,'batches':stats}
(D/'qa/binary-validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
for k in ['parts','degenerateTriangles','probes','nativeRoadWitness']:print(k,r[k])
for k in ['misses','topObstacles','oldRoadCollision']:print(k,len(r[k]),str(r[k][:4]))
if miss or collide:raise SystemExit(1)
