"""Independent RDS4 decoder, area/placement and support checks."""
import math,json,hashlib,struct
from pathlib import Path
import numpy as np
from collections import defaultdict
from shapely import Point,Polygon,from_wkt,union_all
from shapely.strtree import STRtree
from shapely.affinity import translate
D=Path(__file__).resolve().parents[1];O=D/'output';J=lambda p:json.load(open(p))
M=J(O/'manifest.json');S=J(O/'design.json');ownership=J(O/'ownership.json');area=from_wkt(ownership['localMaskWKT']);cx,cz=S['originWorldXZ'];surfs={k:from_wkt(v) for k,v in S['surfaces'].items()}
B=(O/M['file']).read_bytes();assert hashlib.sha256(B).hexdigest()==M['sha256']
tag,version,n=struct.unpack_from('<4sII',B);assert (tag,version,n)==(b'RDS4',1,M['parts']);p=12;groups=defaultdict(list);elevs=defaultdict(list);proj=defaultdict(list);totals=[0,0];metric=[]
for _ in range(n):
 vals=[]
 for i in range(3):l=struct.unpack_from('<H',B,p)[0];p+=2;vals.append(B[p:p+l].decode());p+=l
 name,mat,_=vals;solid,road,v,k=struct.unpack_from('<BBII',B,p);p+=10
 a=np.frombuffer(B,dtype='<f4',count=v*5,offset=p).reshape(-1,5).astype(float);p+=v*20
 ii=np.frombuffer(B,dtype='<u4',count=k,offset=p).reshape(-1,3);p+=k*4
 assert np.isfinite(a).all() and (ii<v).all() and not road
 assert bool(solid)==(mat=='PhysicsOnly')
 if mat=='KG238Paving':
  err=max(np.abs(a[:,3]-(a[:,0]+1024)).max(),np.abs(a[:,4]-(a[:,2]+1024)).max());metric.append(err);assert err<.0002,(name,err)
 a[:,0]+=1024-cx;a[:,2]+=1024-cz
 t=a[ii][:,:,:3];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);assert (np.linalg.norm(cross,axis=1)>1.e-8).all(),name
 totals[solid]+=len(t)
 for tri,cr in zip(t,cross):
  g=Polygon(tri[:,[0,2]])
  if g.area<.000001:continue
  pcategory='Ground' if '_Ground_' in name or '_WalkPhysics_' in name else ('ArtPaint' if '_ArtPaint_' in name else 'Props' if '_Props_' in name or '_PropPhysics_' in name else 'Edge')
  proj[pcategory].append(g)
  if pcategory=='Ground':
   assert cr[1]>1e-8,name;groups[mat].append(g);elevs[mat].append(float(tri[0,1]))
assert p==len(B) and totals==[M['triangles']['visual'],M['triangles']['physical']]
# Independent point tests, exact visible/collision ground at expected height.
idx={m:STRtree(ts) for m,ts in groups.items()}
def seek(m,x,z,y):
 q=Point(x-cx,z-cz).buffer(.015)
 return any(abs(elevs[m][i]-y)<.003 for i in idx[m].query(q,predicate='intersects')) if m in idx else False
vv=pp=0
for r in J(O/'probes.json'):
 x,z=r['worldXZ'];y=r['height'];assert seek(r['name'],x,z,y),r;vv+=1
 if r['physical']:assert seek('PhysicsOnly',x,z,y),r;pp+=1
ground=union_all(proj['Ground']);props=union_all(proj['Props']);outside=ground.difference(area.buffer(.015)).area
overlapWalk=props.intersection(surfs['Walk']).area
assert outside<.015,('outside artistic ownership',outside)
assert overlapWalk<.025,('prop overlapping promenade',overlapWalk)
plants=J(O/'placements.json')
for q in plants:
 pt=Point(*q['localXZ']);assert surfs['Grass'].covers(pt);assert q['kind'] in {'Park4K_Leafy','Park4K_LeafyWide','Park4K_PineTall','Park4K_PineYoung','Park4K_Shrub','Park4K_Hedge'}
pair=max(a.intersection(b).area for ka,a in surfs.items() for kb,b in surfs.items() if ka!=kb);assert pair<.01,pair
Q={'visualRays':vv,'physicalRays':pp,'parts':n,'triangles':totals,'geometryOutsideOwnershipM2':outside,'propsOverlapPromenadeM2':overlapWalk,'nativeRoadOverlapM2':ownership['nativeRoadOverlapM2'],'otherBuildingOverlapM2':ownership['otherBuildingOverlapM2'],'surfaceOverlapM2':pair,'plantsApproved':len(plants),'maxMetricUVError':max(metric),'FBXUnityNative':False}
print(Q);json.dump(Q,open(O/'qa.json','w'),indent=2)
