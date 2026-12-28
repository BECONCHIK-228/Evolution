from pathlib import Path
import math,struct,json,sys
import numpy as np
from shapely import from_wkt
from shapely.geometry import Point
W=Path(__file__).resolve().parent
M=json.loads((W/'junction_meta.json').read_text())
assert len(M['rail_routes'])==5,'2 through, 2 curved, 1 single eastern branch'
assert max(M['overlap'].values())<1e-8
G={k:from_wkt(v)for k,v in M['geometry_outline'].items()}
assert 3300<G['road'].area<4350 and G['road'].is_valid
r=(W/'TsimlyanskayaStage.bytes').read_bytes();at=0
def read(fmt):
 global at
 v=struct.unpack_from('<'+fmt,r,at); at+=struct.calcsize('<'+fmt);return v
def string():
 global at
 (n,)=read('H');v=r[at:at+n].decode();at+=n;return v
assert read('4sI')==(b'RDS4',1)
n,=read('I'); groups={}; nv=nt=0
for _ in range(n):
 name,mat,house=string(),string(),string();solid,road=read('BB');nn,ni=read('II')
 assert not house and nn>=3 and ni%3==0 and ni>0
 assert not any(b in name.lower() for b in ('car_','trees','house_','facade'))
 v=np.frombuffer(r,dtype='<f4',count=nn*5,offset=at).reshape(-1,5);at+=nn*20
 inds=np.frombuffer(r,dtype='<i4',count=ni,offset=at).reshape(-1,3);at+=ni*4
 assert np.isfinite(v).all() and inds.min()>=0 and inds.max()<nn
 tri=v[inds,:3];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 if name.startswith(('road_surface','walkway','outer_verge','median_foundation','median_tiles','east_tram_ballast','south_zebra','tram_rails')):
  assert (cross[:,1]>-1e-7).all(),name
 groups[name]=(v,inds,solid)
 nv+=nn;nt+=ni//3
assert at==len(r)
# Independently audit raycasts against actual road triangles in .bytes.
v,inds,solid=groups['road_surface_Road'];T=v[inds,:3]
def count(x,t):
 p=np.array([x,-t]); a=T[:,:,[0,2]]
 A=a[:,0];u=a[:,1]-A;v=a[:,2]-A;d=p-A
 den=u[:,0]*v[:,1]-u[:,1]*v[:,0]
 mask=np.abs(den)>1e-9;B=np.zeros(len(den));C=np.zeros(len(den));B[mask]=(d[mask,0]*v[mask,1]-d[mask,1]*v[mask,0])/den[mask];C[mask]=(u[mask,0]*d[mask,1]-u[mask,1]*d[mask,0])/den[mask]
 hits=T[mask&(B>1e-5)&(C>1e-5)&(B+C<1-1e-5)]
 return len(hits),float(hits[0,0,1]) if len(hits) else -1
samples=[]
for t in [244.63,251.37,262.23,275.11,286.38,301.42,320.13,340.61,360.32,380.19,398.29]:
 west=-7.5 if t<277.6 else -7.59+1.58*min(1,(t-277.6)/122.4)
 east=7.62 if t<268.1 else 7.62+3.43*min(1,(t-268.1)/131.9)
 for x in [west-2.01,west+2.02,east-1.61,east+2.03]:samples.append((x,t))
samples += [(-40.2,278.33),(-32.2,278.31),(-24.2,278.34),(20.2,266.77),(32.2,266.81),(45.2,266.83),(53.2,266.81),(52.2,280.79)]
for x,t in samples:
 c,y=count(x,t)
 assert c==1 and abs(y-.075)<1e-5,(x,t,c,y)
print(f'JUNCTION_STATIC_PASS {n} mesh groups, {nv} vertices, {nt} triangles; {len(samples)}/{len(samples)} actual asphalt mesh rays; disjoint surfaces, one eastern track.')
