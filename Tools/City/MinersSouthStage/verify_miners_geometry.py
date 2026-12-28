"""Independent audit of actual tile-split Unity mesh binaries."""
import json,struct,math
from pathlib import Path
import numpy as np
from shapely import from_wkt
W=Path(__file__).resolve().parent
M=json.loads((W/'miners_meta.json').read_text())
S=json.loads((W/'stage3-reference/raw_cardio_roads.json').read_text())
assert max(M['overlap'].values())<1e-6
assert len(M['cuts'])==6 and M['E']-M['A']==275
assert len(M['rail_routes'])==2
G={k:from_wkt(v)for k,v in M['geometry_outline'].items()}
assert all(g.is_valid for g in G.values())
groups={};summ={}
for cell in ('01','00'):
 r=(W/f'MinersSouthStage_{cell}.bytes').read_bytes();at=0
 def read(fmt):
  global at
  v=struct.unpack_from('<'+fmt,r,at); at+=struct.calcsize('<'+fmt);return v
 def string():
  global at
  n,=read('H');v=r[at:at+n].decode();at+=n;return v
 assert read('4sI')==(b'RDS4',1)
 N,=read('I');out={};nv=nt=0
 for _ in range(N):
  name,mat,house=string(),string(),string();solid,road=read('BB');nn,ni=read('II')
  assert not house and nn>=3 and ni>0 and ni%3==0
  assert not any(b in name.lower() for b in ('car_','trees','house_','facade'))
  v=np.frombuffer(r,dtype='<f4',count=nn*5,offset=at).reshape(-1,5);at+=nn*20
  inds=np.frombuffer(r,dtype='<i4',count=ni,offset=at).reshape(-1,3);at+=ni*4
  assert np.isfinite(v).all() and inds.min()>=0 and inds.max()<nn
  z=M['origin'][1]+M['right'][1]*v[:,0].astype(float)+M['forward'][1]*v[:,2].astype(float)-1024.
  assert (z.min()>-0.00010 if cell=='01'else z.max()<.00010),(cell,name,float(z.min()),float(z.max()))
  t=v[inds,:3]
  cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
  if name.startswith(('road_surface','walkway','outer_verge','median_foundation','median_tiles','storefront_pavers','tram_crossing','crossing_paver_tiles','south_crosswalk','tram_rails')):
   assert (cross[:,1]>-1e-7).all(),(cell,name,cross[:,1].min())
  out[name]=(v,inds,solid)
  nv+=nn;nt+=ni//3
 assert at==len(r)
 groups[cell]=out;summ[cell]=(N,nv,nt)
# Independent triangle ray test; check every lane in both tiles, at tile cut
# and end seams, plus approach sockets inside selected region.
tt=np.concatenate([g['road_surface_Road'][0][g['road_surface_Road'][1],:3]for g in groups.values()])
def count(x,t):
 p=np.array([x,-t]); a=tt[:,:,[0,2]]
 A=a[:,0];u=a[:,1]-A;v=a[:,2]-A;d=p-A
 den=u[:,0]*v[:,1]-u[:,1]*v[:,0]
 mask=np.abs(den)>1e-10;B=np.zeros(len(den));C=np.zeros(len(den))
 B[mask]=(d[mask,0]*v[mask,1]-d[mask,1]*v[mask,0])/den[mask]
 C[mask]=(u[mask,0]*d[mask,1]-u[mask,1]*d[mask,0])/den[mask]
 hits=tt[mask&(B>1e-6)&(C>1e-6)&(B+C<1-1e-6)]
 return len(hits),float(hits[0,0,1])if len(hits)else -1
roads={}
for side,ident in [(-1,'258312744960'),(1,'222115135488')]:
 p=np.concatenate([np.array(r['stage'])for r in S['roads']if r['id']==ident]);roads[side]=p[p[:,1].argsort()]
def center(side,t):
 p=roads[side];return np.interp(t,p[:,1],p[:,0])
samples=[]
for t in (400.43,412.13,423.27,431.71,448.21,461.3,477.51,495.31,515.53,539.47,558.29,574.31,589.13,608.37,631.23,652.39,674.69):
 for s in (-1,1):
  for o in (-2.15,2.14):samples.append((center(s,t)+o,t))
# Oblique tile-boundary position for each of the 4 lanes (not same t).
for s in (-1,1):
 for o in (-2.15,2.14):
  t=426.2393602609421
  for _ in range(10):t=426.2393602609421-.5465998320756997*(center(s,t)+o)
  for delta in (-.20,.20):samples.append((center(s,t+delta)+o,t+delta))
for c in M['cuts']:
 for dy in (-.51,.49):samples.append((c['cutX']-c['side']*.35,c['cutT']+dy))
for x,t in samples:
 n,y=count(x,t)
 assert n==1 and abs(y-.075)<1e-5,(x,t,n,y)
# Actual shared border vertices of top surfaces must match between tile files.
def border(g,name):
 if name not in g:return set()
 v=g[name][0]
 z=M['origin'][1]+M['right'][1]*v[:,0].astype(float)+M['forward'][1]*v[:,2].astype(float)-1024.
 return {tuple(round(float(a),4)for a in x[:3])for x in v[np.abs(z)<.00012]}
for n in ('road_surface_Road','walkway_Walk','outer_verge_Grass','median_foundation_Grass','tram_rails_Rail'):
 a=border(groups['01'],n);b=border(groups['00'],n)
 assert a and b,(n,len(a),len(b))
 # A quantization-near vertex can snap to neighboring 0.1mm grid; each hit
 # must have a positional counterpart within 0.15mm.
 A=np.array(list(a));B=np.array(list(b))
 def maxgap(a,b):return float(np.max(np.min(np.linalg.norm(a[:,None,:]-b[None,:,:],axis=2),axis=1)))
 gap=max(maxgap(A,B),maxgap(B,A))
 assert gap<.00017,(n,gap)
 print('tile seam',n,len(a),len(b),round(gap,6))
print('MINERS_STATIC_PASS',summ,len(samples),'actual asphalt rays; tile clipping and shared vertices verified; disjoint surfaces, two rail routes.')
