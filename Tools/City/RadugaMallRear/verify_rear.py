"""Offline RDS4 geometry and precise cross-section assertions; native Unity is final gate."""
from pathlib import Path
import math,struct,json,sys
import numpy as np
from shapely import STRtree,wkt
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union as union
T=Path(__file__).parent
A=json.loads((T/'rear_audit.json').read_text());J=json.loads((T/'rear_reference.json').read_text())
def data(path):
 with open(path,'rb')as f:
  def take(fmt):return struct.unpack(fmt,f.read(struct.calcsize(fmt)))
  def txt():return f.read(take('<H')[0]).decode()
  assert f.read(4)==b'RDS4';version,k=take('<2I');assert version==1
  for i in range(k):
   n,m,b=txt(),txt(),txt();solid,owner=take('<BB');nv,ni=take('<II')
   assert not b and nv and ni%3==0
   v=np.frombuffer(f.read(nv*20),'<f4').reshape(nv,5).copy();t=np.frombuffer(f.read(ni*4),'<u4').reshape(-1,3)
   assert np.isfinite(v).all() and t.max()<nv;yield n,m,solid,owner,v[:,:3],t
  assert not f.read(1)
def lineheight(q,pt):
 a,b,c=q
 M=np.array([[a[0],b[0],c[0]],[a[2],b[2],c[2]],[1,1,1]])
 lam=np.linalg.solve(M,[pt[0],pt[1],1])
 return float(lam@q[:,1])
def check(p):
 D=list(data(p));tri=[];polys=[]
 for n,m,solid,owner,v,f in D:
  if not solid:continue
  for t in f:
   q=v[t]
   g=Polygon([(p[0],p[2])for p in q])
   if g.area>1e-8:
    if np.max(q[:,1])-np.min(q[:,1])>1.:continue
    polys.append(g);tri.append((n,q))
 tree=STRtree(polys)
 def sample(pt,prefix,h,eps=.0035):
  hits=[]
  P=Point(*pt)
  for i in tree.query(P,predicate='covered_by'):
   n,q=tri[i]
   if n.startswith(prefix):hits.append(lineheight(q,pt))
  assert hits and all(abs(v-h)<=eps for v in hits),(pt,prefix,h,hits)
  # If sampled exactly on a triangulation edge the duplicate face is permitted,
  # otherwise two full covering triangles are a genuine overlap.
  covers=[i for i in tree.query(P,predicate='within')if tri[i][0].startswith(prefix)]
  assert len(covers)<=1,(pt,prefix,len(covers))
  return pt
 for z in [28.03,28.31,29.24]:
  for x in [-66.7,-64.1,-61.32,115.07,125.09,132.14]:sample((x,z),'rear_asphalt',.075)
  sample((-57.25,z),'sidewalk_facade_pavers',.185)
  sample((112.76,z),'sidewalk_continuous',.185)
  sample((-60.22,z),'lawn_islands',.177,eps=.004)
 for x,z in [(-66,54.32),(-66.2,89.32),(-65.1,117.12),(-61,129.22),(-35.5,132.41),(-10.2,131.2),(11.3,112.3),(10.5,82.7),(27.1,63.9),(84.4,67.1),(99.5,42.4),(132.1,45.3),(137.9,62.4)]:
  sample((x,z),'rear_asphalt',.075)
 for x,z in [(-54.94,96.65),(-54.94,98.83),(-54.94,101.45),(.65,104.25),(.65,109.32),(.65,114.02),(.65,118.82)]:
  sample((x,z),'rear_asphalt',.04)
 # Test exact source plane continuity/width on both sides.
 for z in [28.00001,28.2,28.6]:
  line=LineString([(-100,z),(150,z)])
  intersections=wkt.loads(A['polys']['road']).intersection(line)
  assert abs(intersections.length-(6+20.8))<.035,(z,intersections.length)
  for a,b in [(-67,-61),(114.4,135.2)]:
   assert wkt.loads(A['polys']['road']).buffer(.01).covers(LineString([(a+.01,z),(b-.01,z)]))
 assert max(A['overlap'].values())<1.e-5,A['overlap']
 # Every new stall respects the existing column grid & parking ramp voids.
 from shapely.geometry import box
 for q in A['parkingSlots']:
  a,z,b,Z=q['corners'];S=box(a,z,b,Z)
  assert b-a>=4.9 and Z-z>=2.6
  assert max(S.intersection(box(-52,58,-45,86)).area,S.intersection(box(-52,94,-45,122)).area)<1e-8
 for n,m,solid,owner,v,tri in D:
  if n.startswith('garage_'):
   assert not solid and not owner
   assert np.all(v[:,1]>.04) and np.max(v[:,1])<7.12
 assert list(A['stallsEstimated'])==[65,66,72]
 print('REAR_OFFLINE_PASS',len(D),'mesh batches','triangles',sum(len(r[-1])for r in D),'exact front seams, garage portal gradients, protected footprint, parking/columns',A['stallsEstimated'])
if __name__=='__main__':check(Path(sys.argv[1])if len(sys.argv)>1 else T/'RadugaMallRear.bytes')
