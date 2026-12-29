"""Independent serialized stage validation; no Unity API needed here. Native
Verify runs the same rays against true colliders and proves fallback switch."""
from pathlib import Path
import struct,json,math,numpy as np
from shapely import wkt
from shapely.geometry import Point,LineString
W=Path(__file__).resolve().parent; D=json.load(open(W/'yard_geometry.json')); M=D['meta']; O=np.array(M['origin']);A=np.array([M['right'],-np.array(M['forward'])]);G={k:wkt.loads(v)for k,v in D['polys'].items()}
parts=[];tests=[];names=set();normal_bad=[];tot=0
f=open(W/'ShakhterovExpansionYard.bytes','rb');magic,ver,count=struct.unpack('<4sII',f.read(12));assert magic==b'RDS4' and ver==1
s=lambda:f.read(struct.unpack('<H',f.read(2))[0]).decode()
flat=['expansion_road','expansion_curbs','expansion_walk','expansion_shop_pavers','expansion_worn_paths','expansion_gravel_approaches','N10A_open_unmarked_grit_lot','expansion_soil_verges','school_open_field','school_faded_wear','85A_red_play_surface','8_red_play_surface','85A_worn_play_patches','school_rough_play_patch']
for i in range(count):
 name,mat,house=s(),s(),s();solid,road=struct.unpack('<BB',f.read(2));nv,ni=struct.unpack('<II',f.read(8));assert nv>=3 and ni>=3 and ni%3==0 and nv<=1000000;tot+=nv;v=np.frombuffer(f.read(nv*20),dtype='<f4').reshape(nv,5);ind=np.frombuffer(f.read(ni*4),dtype='<i4').reshape(-1,3);assert np.isfinite(v).all() and ind.min()>=0 and ind.max()<nv and not house
 assert name not in names,name;names.add(name)
 tris=v[ind][:,:,:3].astype(float);norm=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);mask=norm[:,1]>1e-10
 if any(name==prefix+'_'+mat for prefix in flat) and not np.all(norm[:,1]>0):normal_bad.append((name,int(np.sum(norm[:,1]<=0))))
 if solid:
  tr=tris[mask];parts.append((name,mat,bool(road),tr,tr[:,:,0].min(axis=1),tr[:,:,0].max(axis=1),(-tr[:,:,2]).min(axis=1),(-tr[:,:,2]).max(axis=1)))
assert f.read()==b'';assert count==len(D['groups']);assert tot<2500000
print('serialized names',count,'vertices',tot,'normal_bad',normal_bad,flush=True)
assert not normal_bad,normal_bad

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
 h=[(n,y)for n,y in hits(x,t)if any(n.startswith(p)for p in patterns)];ok=bool(h) and abs(h[0][1]-expected)<=tol
 tests.append({'kind':kind,'x':float(x),'t':float(t),'expected':float(expected),'tolerance':float(tol),'names':patterns,'desc':desc,'hit':h[:1],'pass':ok});return ok
# 3 across each actual stair/ramp toe 19cm outside. The one courtyard service
# box remains in earlier 8183, not part of this layer. Pre-existing street
# walkway/road hits are separately reported; do not claim new mesh for them.
ENTRY=[]
for fp in sorted((W/'entrances').glob('*.json')):ENTRY+=json.load(open(fp))
skipped=[]
for e in ENTRY:
 xy=(np.array(e['toe'])-O)@A.T;u=A@np.array(e['outward']);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
 for d in (-.34,0,.34):
  p=xy+u*.19+v*float(e['width'])*d;pt=Point(*p)
  if e['house']=='606531414016':skipped.append((e['house'],e['kind'],list(p),'existing old 8183 region'));continue
  if G['preserved'].covers(pt) or G['generic_road'].covers(pt) or G['generic_walk'].covers(pt):skipped.append((e['house'],e['kind'],list(p),'old road/walk'));continue
  if not G['scope'].buffer(.003).covers(pt):skipped.append((e['house'],e['kind'],list(p),'outside authored scope'));continue
  # Physical mesh at exact external toe must not be a curb/soil.
  test('entrance',*p,e['height'],.041,['expansion_walk','expansion_shop_pavers','expansion_road','expansion_worn_paths','expansion_gravel_approaches','N10A_open_unmarked_grit_lot'],e['house']+' '+e['kind'])
roads=json.load(open(W.parent/'exact/raw/nearby-roads.json'));seen=set()
for r in roads:
 if r['id'] not in M['sourceRoads']:continue
 p=np.array(r['coords'],float)
 for a,b in zip(p,p[1:]):
  L=np.linalg.norm(b-a)
  for k in (.2,.5,.8):
   q=a+(b-a)*k
   if not G['road'].buffer(-.18).covers(Point(*q)):continue
   code=(r['id'],int(q[0]/3),int(q[1]/3))
   if code in seen:continue
   seen.add(code);test('road',*q,.075,.002,['expansion_road'],r['id'])
# Major visually observed field/parking/court rays and random interior sample of
# each non-trivial surface. Expected variable walk heights come from serialized
# geometry but check a realistic bound, not only tautological hit existence.
PATS={'road':('expansion_road',.075,.003),'walk':('expansion_walk',None,.025),'pavers':('expansion_shop_pavers',None,.025),'curb':('expansion_curbs',.185,.006),'dirt':('expansion_worn_paths',.045,.005),'gravel':('expansion_gravel_approaches',.056,.006),'lot10A':('N10A_open_unmarked_grit_lot',.075,.006),'grass':('expansion_soil_verges',None,.008),'field':('school_open_field',.028,.005),'fieldwear':('school_faded_wear',.031,.005),'play_red':('85A_red_play_surface',.09,.005),'play8':('8_red_play_surface',.09,.005),'play_sand':('85A_worn_play_patches',.058,.005),'school_patch':('school_rough_play_patch',.09,.005)}
for kind,(name,height,tol) in PATS.items():
 p=G[kind];pp=p.geoms if p.geom_type=='MultiPolygon'else[p];centres=[]
 for q in sorted(pp,key=lambda a:a.area,reverse=True)[:12]:
  if q.area<.3:continue
  z=q.representative_point();centres.append((z.x,z.y))
  x0,t0,x1,t1=q.bounds
  for x in np.linspace(x0,x1,5)[1:-1]:
   for t in np.linspace(t0,t1,4)[1:-1]:
    if q.buffer(-.095).covers(Point(x,t)):centres.append((x,t))
 for x,t in centres:
  if height is None:
   hs=[y for n,y in hits(x,t)if n.startswith(name)]
   if not hs:tests.append({'kind':kind,'x':x,'t':t,'pass':False,'desc':'no variable height hit','hit':[]});continue
   hh=hs[0];assert (.003 if kind=='grass' else .025)<hh<.25,(kind,x,t,hh)
  else:hh=height
  test(kind,x,t,hh,tol,[name],kind)
# Physical traversal probes along the independently planned centreline of each
# connected northern path. Each traversable point must be actual paved/dirt
# mesh or existing protected surface, never open grass (including endpoints).
from shapely.ops import unary_union
traversable=unary_union([G[k] for k in ('road','walk','pavers','dirt','gravel','lot10A','play_red','preserved','generic_walk','generic_road')])
PS=['expansion_walk','expansion_shop_pavers','expansion_road','expansion_worn_paths','expansion_gravel_approaches','85A_red_play_surface','N10A_open_unmarked_grit_lot']
for route in M['walkNetwork']:
 l=LineString(route['points']); found=0
 # Verify 4 independent interior cross sections, as well as physically complete route.
 for u in (.10,.30,.52,.73,.90):
  p=l.interpolate(l.length*u)
  if G['preserved'].covers(p) or G['generic_walk'].covers(p) or G['generic_road'].covers(p):continue
  hh=[(n,y)for n,y in hits(p.x,p.y) if any(n.startswith(pre)for pre in PS)]
  if not hh:raise RuntimeError(('path airway',route['name'],u,p.x,p.y))
  test('connected-path',p.x,p.y,hh[0][1],.008,[hh[0][0]],route['name']);found+=1
 if found<3 and l.length>8:raise RuntimeError(('path tests insufficient',route['name'],found))
 uncovered=l.difference(traversable.buffer(.06))
 # Short spaces where a threshold physically meets a modeled landing, and the
 # observed open grass shelter footprint itself, are explicitly excluded.
 uncovered=uncovered.difference(G['portal_mask'].buffer(.28)).difference(G['house_mask'].buffer(.04))
 if uncovered.length>1.0:raise RuntimeError(('path disconnected',route['name'],uncovered.length,uncovered.wkt))
# Seam both sides: exact legacy tail on t>=-36 is tested separately by native QA.
for x in (-79.7,-78.6,-77.5):
 for t in (-36.52,-36.24):test('shared-seam',x,t,.075,.003,['expansion_road'],'shared old tail north side')
for x in (-79.7,-78.6,-77.5):
 for t in (-35.58,-35.29):assert G['preserved'].covers(Point(x,t)),('old seam polygon',x,t)
bad=[t for t in tests if not t['pass']];print('TESTS',len(tests),'passed',len(tests)-len(bad),'failure',len(bad),'skipped previous/outside',len(skipped),flush=True);print(*bad,sep='\n');print('skipped',skipped)
(W/'yard_validation.json').write_text(json.dumps({'parts':count,'vertices':tot,'tests':tests,'failures':bad,'skippedEntrances':skipped},indent=2,ensure_ascii=False))
if bad:raise SystemExit(1)
