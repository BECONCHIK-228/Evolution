"""Exact 83 apron seam regression after replacing only the confirmed sliver."""
from pathlib import Path
import struct,json,zipfile,io,hashlib,numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon,Point
from photo_hairline_weld import T,Q,MASK,A,B,C,D0,D1
W=Path(__file__).parent
ZIP=Path.cwd()/'Evolution-8183-PhotoFrontage.zip'
with zipfile.ZipFile(ZIP) as z:
 old=z.read('files/Game/Assets/Resources/Kemerovo/Shakhterov8183Yard.bytes')
 prior=json.loads(z.read('files/Tools/City/Shakhterov8183Yard/yard_validation.json'))
new=(W/'Shakhterov8183Yard.bytes').read_bytes()
def read(data):
 f=io.BytesIO(data);magic,ver,N=struct.unpack('<4sII',f.read(12));assert magic==b'RDS4'and ver==1
 groups={};s=lambda:f.read(struct.unpack('<H',f.read(2))[0]).decode()
 for i in range(N):
  begin=f.tell();n,m,h=s(),s(),s();solid,road=struct.unpack('<BB',f.read(2));nv,ni=struct.unpack('<II',f.read(8));v=np.frombuffer(f.read(nv*20),dtype='<f4').reshape(nv,5);ind=np.frombuffer(f.read(ni*4),dtype='<i4').reshape(-1,3)
  assert np.isfinite(v).all()and ind.min()>=0 and ind.max()<nv and not h
  groups[n]={'name':n,'solid':solid,'v':v,'ind':ind,'raw':data[begin:f.tell()]}
 assert f.read()==b'';return groups
oldg,newg=read(old),read(new)
changed=[n for n in oldg if n not in newg or oldg[n]['raw']!=newg[n]['raw']]
added=sorted(newg.keys()-oldg.keys())
print('changed existing groups',changed,'added',added,flush=True)
assert set(changed)=={'west_parking_apron_reconstruction_Road','asphalt_footways_Walk','photo_stone_curb_PhotoCurb','photo_stone_curb_faces_PhotoCurb','photo_stone_curb_faces_PhotoCurb.001'}
assert added==['photo_83_apron_step_faces_Walk']
parts=[]
for name,g in newg.items():
 if not g['solid']:continue
 tr=g['v'][g['ind']][:,:,:3].astype(float);norm=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]);ts=tr[norm[:,1]>1e-10];
 if len(ts):parts.append((name,ts,ts[:,:,0].min(axis=1),ts[:,:,0].max(axis=1),(-ts[:,:,2]).min(axis=1),(-ts[:,:,2]).max(axis=1)))
def hits(x,t):
 out=[];p=np.array([x,-t])
 for name,ts,x0,x1,t0,t1 in parts:
  for tr in ts[(x>=x0-1e-6)&(x<=x1+1e-6)&(t>=t0-1e-6)&(t<=t1+1e-6)]:
   a,b,c=tr[:,[0,2]];u=b-a;v=c-a;det=u[0]*v[1]-u[1]*v[0];q=p-a
   if abs(det)<1e-10:continue
   uu=(q[0]*v[1]-q[1]*v[0])/det;vv=(u[0]*q[1]-u[1]*q[0])/det
   if min(uu,vv,1-uu-vv)>=-1e-5:out.append((name,float(tr[0,1]+uu*(tr[1,1]-tr[0,1])+vv*(tr[2,1]-tr[0,1]))))
 return sorted(out,key=lambda a:a[1],reverse=True)


# Preserve every previously approved 472 exact probe positions, identifiers
# and y tolerances; append center/side/curb checks within this tiny patch.
tests=prior['tests'];assert len(tests)==472
for q in tests:
 assert any(n==q['hit'][0][0] and abs(y-q['expected'])<=q['tolerance'] for n,y in hits(q['x'],q['t'])),q
extra=[]
def check(x,t,name,y=.19):
 h=[v for v in hits(x,t) if v[0] in ('west_parking_apron_reconstruction_Road','asphalt_footways_Walk','photo_stone_curb_PhotoCurb')]
 assert h and h[0][0]==name and abs(h[0][1]-y)<.00001,(x,t,name,h)
 assert not any(n!=name for n,_ in h),(x,t,h)
 extra.append({'kind':'photo_hairline','x':float(x),'t':float(t),'expected':y,'tolerance':.004,'names':[name],'desc':'exact #83 seam weld','hit':[h[0]],'pass':True})
# 37 interior sequences at least 1 mm away from shared edges.
A0=np.array(A);B0=np.array(B);C0=np.array(C)
for u in np.linspace(.16,.97,37):
 p=A0+(B0-A0)*u;q=A0+(C0-A0)*u
 for v in [.22,.50,.78]:
  xy=p+(q-p)*v;check(*xy,'asphalt_footways_Walk')
 # outside both sides no material discontinuity / elevation.
 normal=np.array([-(B0-A0)[1],(B0-A0)[0]]);normal/=np.linalg.norm(normal)
 for r in [-.025,.025]:
  z=p+normal*r
  if T.covers(Point(*z)):continue
  if Q.covers(Point(*z)):continue
  check(*z,'asphalt_footways_Walk')
# Exact curb continuity. Width 3.9 cm, sample center along curb length.
for t in np.linspace(.15,.85,8):
 p=np.array(B)+(np.array(D1)-B)*t;q=np.array(C)+(np.array(D0)-C)*t
 check(*((p+q)*.5),'photo_stone_curb_PhotoCurb')
# Preserve base 472 and provide 184 additional native rays (avoid edge tolerance).
report={'previousPayloadSHA256':hashlib.sha256(old).hexdigest(),'newPayloadSHA256':hashlib.sha256(new).hexdigest(),'allPriorProbesPassed':len(tests),'newSeamProbes':len(extra),'changedGroups':changed,'addedGroups':added,'unchangedGroups':len(oldg)-len(changed),'seam':json.load(open(W/'yard_meta.json'))['photoHairlineWeld']}
print('HAIRLINE QA PASS',report,flush=True)
(W/'photo_hairline_validation.json').write_text(json.dumps(report,indent=2))
(W/'yard_validation.json').write_text(json.dumps({'parts':len(newg),'tests':tests+extra,'failures':[]},indent=2,ensure_ascii=False))
