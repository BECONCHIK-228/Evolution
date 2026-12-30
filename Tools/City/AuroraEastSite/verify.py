"""Independent RDS4 format/geometry audit. No Unity, network or third party packages."""
from pathlib import Path
import hashlib, json, math, re, struct, sys
root=Path(sys.argv[1]); r=root/'Game/Assets/Resources/Kemerovo'; result={'parts':[], 'sums':{},'files':{}}
materials=('Road','Walk','CourtWalk','PavedEntry','Sand','FineGravel','RubberDark','Paint')
for cx in (0,1):
 f=r/f'AuroraEastSite_{cx}_2.bytes';d=f.read_bytes();p=0
 def unpack(fmt):
  global p
  k=struct.Struct('<'+fmt);v=k.unpack_from(d,p);p+=k.size;return v
 def string():
  n,=unpack('H');return unpack(str(n)+'s')[0].decode('utf8')
 head,version,npart=unpack('4sII');assert head==b'RDS4' and version==1
 keys=set()
 for _ in range(npart):
  name,k,owner=string(),string(),string();solid,flag,nv,ni=unpack('BBii');assert k not in keys and owner=='' and flag==0;keys.add(k)
  assert (solid==1)==(k in materials[:-1] or k in ('PhysicsOnly','Curb'))
  vv=[unpack('5f') for i in range(nv)];ii=unpack(str(ni)+'I');assert len(ii)%3==0 and set(ii)==set(range(nv));assert all(math.isfinite(x) for v in vv for x in v)
  area=0;bad=0;small=0
  for a,b,c in zip(ii[::3],ii[1::3],ii[2::3]):
   v,w,t=vv[a],vv[b],vv[c];wx,wy,wz=(w[i]-v[i] for i in range(3));tx,ty,tz=(t[i]-v[i] for i in range(3));nx=wy*tz-wz*ty;ny=wz*tx-wx*tz;nz=wx*ty-wy*tx;ar3=math.sqrt(nx*nx+ny*ny+nz*nz)/2
   if ar3<1e-8:bad+=1
   if ar3<5e-6:small+=1
   if k in materials:
    assert ny>=-1e-7,(cx,k,ny);assert v[1]==w[1]==t[1];area+=ny/2
  assert not bad,(cx,k,bad)
  result['parts'].append(dict(cx=cx,material=k,solid=bool(solid),vertices=nv,triangles=ni//3,areaM2=round(area,3),tiny=small))
  if k in materials:result['sums'][k]=result['sums'].get(k,0)+area
 assert p==len(d);result['files'][f.name]=hashlib.sha256(d).hexdigest()
cs=(root/'Game/Assets/Scripts/CityAuroraEastSite.cs').read_text(); names=re.findall(r'\(\d+,"(Park4K_[A-Za-z]+)"',cs); assert set(names)=={'Park4K_Shrub','Park4K_LeafyWide','Park4K_Leafy'}
result['plants']={k:names.count(k) for k in sorted(set(names))};result['triangles']=sum(p['triangles'] for p in result['parts']);result['sums']={k:round(v,3) for k,v in result['sums'].items()};print(json.dumps(result,indent=2))
