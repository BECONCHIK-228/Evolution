"""Independent geometry checks on final packed mesh, using actual triangle heights."""
from pathlib import Path
import struct,json,math
import numpy as np
from shapely import wkt
from shapely.geometry import Point,LineString
W=Path(__file__).resolve().parent
D=json.loads((W/'front_geometry.json').read_text());g={k:wkt.loads(v) for k,v in D['polys'].items()}
assert g['road'].is_valid and g['walk'].is_valid and g['curb'].is_valid and g['grass'].is_valid
for i,a in enumerate(['road','walk','curb','grass']):
 for b in ['road','walk','curb','grass'][i+1:]: assert g[a].intersection(g[b]).area<.003,(a,b,g[a].intersection(g[b]).area)
assert g['road'].intersection(g['oldmask']).area<.003
with (W/'RadugaFrontSite.bytes').open('rb') as f:
 def read(fmt):return struct.unpack(fmt,f.read(struct.calcsize(fmt)))
 assert read('<4sII')[:2]==(b'RDS4',1)
 f.seek(8);n,=read('<I');parts=[]
 def st():n,=read('<H');return f.read(n).decode()
 for _ in range(n):
  name,mat,house=st(),st(),st();solid,road=read('<BB');nv,ni=read('<II');v=np.frombuffer(f.read(nv*20),'<f4').reshape(nv,5).astype(float);ix=np.frombuffer(f.read(ni*4),'<i4').reshape(-1,3)
  assert not house and np.isfinite(v).all() and len(ix)>0 and ix.min()>=0 and ix.max()<nv
  vv=v[ix,:3]; nn=np.cross(vv[:,1]-vv[:,0],vv[:,2]-vv[:,0]);
  if name.startswith(('lot_and','facade_pavers','public_paths','north_verge','outer_crossing_access_ramps')):
   assert np.sum(nn[:,1]<-1e-8)==0,(name,np.min(nn[:,1]))
  parts.append((name,mat,solid,road,vv,nn))
 assert not f.read(1)
print('RDS4_PASS',n,'parts',sum(len(p[4])for p in parts),'triangles')
# Ray intersections, return highest solid top only (Unity-space coordinates X,Y,Z).
def hits(x,z):
 out=[]
 for name,m,s,r,t,nn in parts:
  if not s:continue
  q=t[:,:, [0,2]];p=np.array([x,z]);mn=q.min(axis=1);mx=q.max(axis=1);sel=np.where(np.all(p>=mn-1e-7,1)&np.all(p<=mx+1e-7,1)&(nn[:,1]>1e-8))[0]
  for i in sel:
   a,b,c=q[i];v0=b-a;v1=c-a;vv=p-a;den=v0[0]*v1[1]-v0[1]*v1[0]
   if abs(den)<1e-9:continue
   u=(vv[0]*v1[1]-vv[1]*v1[0])/den;v=(v0[0]*vv[1]-v0[1]*vv[0])/den
   if u>=-1e-6 and v>=-1e-6 and u+v<=1.000001:
    h=t[i,0,1]+u*(t[i,1,1]-t[i,0,1])+v*(t[i,2,1]-t[i,0,1]);out.append((float(h),name))
 return sorted(set(out),reverse=True)
def check(x,z,expected,nameprefix=None,tol=.005):
 h=hits(x,z);assert h,(x,z,'hole')
 assert abs(h[0][0]-expected)<=tol,(x,z,expected,h[:4]);assert not nameprefix or h[0][1].startswith(nameprefix),(x,z,h[:4]);return h[0]
count=0
for x in [-50,-35,-15,8,33,51,69,89,103,117]:
 for z in [-33.7,-28.6,-23.25]:check(x,z,.075,'lot_and');count+=1
for x,z in [(-64,23),(-64,-8),(132,22),(120,12),(132,27.8),(-70,-34),(-63.7,-28.6),(130,27.8),(114.7,27.8)]:check(x,z,.075,'lot_and');count+=1
for x,h,pre in [(-67.08,.20,'rounded_curb'),(-64,.075,'lot_and'),(-60.91,.20,'rounded_curb'),(-59.2,.177,'north_verge'),(-57.2,.185,'facade_pavers'),(114.3,.20,'rounded_curb'),(120,.075,'lot_and'),(132,.075,'lot_and'),(135.29,.20,'rounded_curb'),(112.6,.185,'public_paths')]:
 check(x,27.999,h,pre);count+=1
# Real threshold approach smooth grades, no vertical curb at interior crossing.
for xc,end,exp in [(-28.52,-19.35,.120),(75.27,-20.30,.115)]:
 for z in [-20.64,-20.50,end]:
  v=hits(xc,z);assert v,(xc,z,'hole');print('landing',xc,z,v[0]);assert v[0][1].startswith('facade_pavers')
 check(xc,end,exp,'facade_pavers',.008);count+=3
# Pavers to DNS threshold from facade agent, no curb too high immediately at doorway.
for z in [-7.68,1.76,10.06]:check(107.29,z,.11,'facade_pavers',.012);count+=1
# The proven two seam cross sections, exact extent and no cap at z28.
seams={k:str(g[k].intersection(LineString([(-90,28),(140,28)]))) for k in ['road','walk','curb','grass']}
assert any(p[0].startswith('south_red_wheel_stops') and p[2] for p in parts), 'Missing verified wheel stops'
# South curb replacement must remain walkable between discrete segments.
for x in (35.0,50.0,90.0):
 h=hits(x,-20.54);assert h and .075-1e-4<=h[0][0]<=.116,(x,h[:3]);count+=1
assert not any('wheel_stops' in name for _,name in hits(75.27,-20.763)), 'Wheel stop obstructs crossing'
for x in (-81.98,-81.8):
 for z in (-33.65,-33.0,-32.35):
  vv=hits(x,z);assert vv and abs(vv[0][0]-.04)<.009,(x,z,vv[:3]);count+=1

assert g['walk'].intersection(g['existingPlinths']).area<.001,'Paving overlaps existing original FBX stone floor'
for x,z in [(-28.52,-19),(-28.52,-18.02),(75.31,-19.75),(-45.2,-18.25),(98.0,-18.20)]:
 assert not any(name.startswith('facade_pavers') for _,name in hits(x,z)),(x,z,'Duplicate existing threshold surface');count+=1
check(-45.2,-18.55,.069,'facade_pavers',.009);check(98.,-18.38,.096,'facade_pavers',.009);count+=2
print('SEAMS',json.dumps(seams,ensure_ascii=False));print('RADUGA_FRONT_GEOMETRY_PASS',count,'independent mesh height samples + non-overlap')
(W/'front_validation.json').write_text(json.dumps({'groups':n,'triangles':sum(len(p[4])for p in parts),'heightSamples':count,'seams':seams,'areas':{k:round(g[k].area,3)for k in ['road','walk','curb','grass']}},indent=2))
