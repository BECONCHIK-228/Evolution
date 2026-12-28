"""Independent serialized-mesh QA. Works without Unity; the Editor Verify and
native integration test actual colliders, source ownership and all previous stages."""
from pathlib import Path
import struct,json,math,numpy as np
from shapely import wkt
from shapely.geometry import Point
W=Path(__file__).resolve().parent; D=json.load(open(W/'yard_geometry.json')); M=D['meta'];E=json.load(open(W/'entrances.json')); O=np.array(M['origin']);A=np.array([M['right'],-np.array(M['forward'])]);G={k:wkt.loads(v)for k,v in D['polys'].items()}
parts=[];tests=[]
f=open(W/'Shakhterov8183Yard.bytes','rb');magic,ver,count=struct.unpack('<4sII',f.read(12));assert magic==b'RDS4' and ver==1
s=lambda:f.read(struct.unpack('<H',f.read(2))[0]).decode()
for i in range(count):
 name,mat,house=s(),s(),s();solid,road=struct.unpack('<BB',f.read(2));nv,ni=struct.unpack('<II',f.read(8));v=np.frombuffer(f.read(nv*20),dtype='<f4').reshape(nv,5);ind=np.frombuffer(f.read(ni*4),dtype='<i4').reshape(-1,3);assert np.isfinite(v).all() and ind.min()>=0 and ind.max()<nv and not house
 tris=v[ind][:,:,:3].astype(float);norm=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);mask=norm[:,1]>1e-10
 if name in ['asphalt_footways_Walk','commercial_paver_walk_Pavers','interior_road_Road','west_parking_apron_reconstruction_Road','kindergarten_walk_and_training_Walk','planted_verges_Grass','play_83_pale_sand_Sand','play_81_red_surface_Rubber','kindergarten_sand_Sand','rounded_curb_CurbRose']:assert np.all(norm[:,1]>0),(name,np.sum(norm[:,1]<=0))
 if solid:
  tr=tris[mask]; parts.append((name,mat,bool(road),tr,tr[:,:,0].min(axis=1),tr[:,:,0].max(axis=1),(-tr[:,:,2]).min(axis=1),(-tr[:,:,2]).max(axis=1)))
assert f.read()==b'';assert count==len(D['groups'])
def hits(x,t):
 out=[];p=np.array([x,-t])
 for name,m,r,ts,x0,x1,t0,t1 in parts:
  for tr in ts[(x>=x0-1e-6)&(x<=x1+1e-6)&(t>=t0-1e-6)&(t<=t1+1e-6)]:
   a,b,c=tr[:,[0,2]];u=b-a;v=c-a;det=u[0]*v[1]-u[1]*v[0];q=p-a
   if abs(det)<1e-10:continue
   uu=(q[0]*v[1]-q[1]*v[0])/det;vv=(u[0]*q[1]-u[1]*q[0])/det
   if min(uu,vv,1-uu-vv)>=-1e-5:out.append((name,float(tr[0,1]+uu*(tr[1,1]-tr[0,1])+vv*(tr[2,1]-tr[0,1]))))
 return sorted(out,key=lambda a:a[1],reverse=True)
def test(kind,x,t,expected,tol,patterns,desc):
 h=[(n,y)for n,y in hits(x,t)if any(n.startswith(p)for p in patterns)]; ok=bool(h) and abs(h[0][1]-expected)<=tol
 tests.append({'kind':kind,'x':float(x),'t':float(t),'expected':float(expected),'tolerance':float(tol),'names':patterns,'desc':desc,'hit':h[:1],'pass':ok});return ok
# 3 across each actual stair/ramp toe at 18 cm outside. Exact grade vertices.
for e in E:
 xy=(np.array(e['toe'])-O)@A.T;u=A@np.array(e['outward']);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
 for d in (-.34,0,.34):
  p=xy+u*.19+v*float(e['width'])*d
  ok=test('entrance',*p,e['height'],.034,['asphalt_footways','commercial_paver_walk','kindergarten_walk_and_training','interior_road','west_parking_apron_reconstruction'],e['address']+' '+e['kind'])
# Deterministic interior road rays, covering all raw axes not inside original geometry,
# central kindergarten, and all old frontage joins.
R=json.load(open(W/'runtime/8183-runtime.json'))['roads'];ids=set(M['sourceRoads']);seen=set()
for r in R:
 if r['id'] not in ids:continue
 p=np.array([[a['x'],a['y']]for a in r['stage']]);s=0
 for a,b in zip(p,p[1:]):
  L=np.linalg.norm(b-a)
  for k in (.35,.65):
   q=a+(b-a)*k;v=np.array([-(b-a)[1],(b-a)[0]])/max(1e-6,L)
   if q[1]<-36 or not G['road'].buffer(-.6).covers(Point(*q)):continue
   code=(r['id'],int(q[0]/4),int(q[1]/4))
   if code in seen:continue
   seen.add(code);test('road',*q,.075,.002,['interior_road','west_parking_apron_reconstruction'],r['id'])
for x,t in [(-12,76.9),(-12,167.4),(-18.1,-31.1),(-109.6,273.0),(-78, -35.6),(-70,24),(-90,213),(-104,154.25),(-110,83.5)]:
 p=Point(x,t)
 for k,pat,h in [('road',['interior_road','west_parking_apron_reconstruction'],.075),('play83',['play_83_pale_sand'],.095),('play81',['play_81_red_surface'],.097),('kind_walk',['kindergarten_walk_and_training'],.075)]:
  if G[k].covers(p):test('landmark',x,t,h,.006,pat,k);break
bad=[t for t in tests if not t['pass']];print('TESTS',len(tests),'passed',len(tests)-len(bad),'failure',len(bad));print(*bad,sep='\n');(W/'yard_validation.json').write_text(json.dumps({'parts':count,'tests':tests,'failures':bad},indent=2,ensure_ascii=False))
if bad:raise SystemExit(1)
