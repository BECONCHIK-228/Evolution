"""Independent RDS4 photo-frontage collision and unchanged-region regression."""
from pathlib import Path
import struct,json,zipfile,io,hashlib,numpy as np
from collections import Counter
from shapely import wkt,contains_xy
from shapely.geometry import Polygon,box,Point,LineString
from shapely.ops import unary_union
from photo_frontage import stage,geo
W=Path(__file__).parent
ZIP=Path.cwd()/'Evolution-8183-Frontage-delta.zip'
with zipfile.ZipFile(ZIP) as z:
 old=z.read('files/Game/Assets/Resources/Kemerovo/Shakhterov8183Yard.bytes')
 prior=json.loads(z.read('files/Tools/City/Shakhterov8183Yard/yard_validation.json'))['tests']
north=json.load(open(W/'north_grade_validation.json'))['gradeProbes']
new=(W/'Shakhterov8183Yard.bytes').read_bytes()
D=json.load(open(W/'yard_geometry.json'));G={k:wkt.loads(p) for k,p in D['polys'].items()}
Z=unary_union([Polygon(p) for p in D['meta']['photoFrontage']['zones']])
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
allowed=('west_parking_apron_reconstruction_','interior_road_','rounded_curb_','curb_faces_','asphalt_footways_','commercial_paver_walk_','planted_verges_','observed_gravel_paths_','north_83_gray_diamond_fence_','north_83_green_bowls_','81b_radial_metal_sculpture_')
assert all(n.startswith(allowed) for n in changed)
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

# Exact original 466 probe locations: old landmark and unchanged-scope tests
# remain strict; only explicitly superseded former facade/toe & shape probes
# may be replaced by independently measured profile/material geometry.
classes={'road':('west_parking_apron_reconstruction_Road','interior_road_Road'),
'walk':('asphalt_footways_Walk','kindergarten_walk_and_training_Walk'),
'curb':('photo_stone_curb_PhotoCurb','rounded_curb_CurbRose'),
'grass':('planted_verges_Grass',),
'comfort_pavers':('photo_comfort_paving_ComfortPavers',),
'83_tan_pavers':('photo_83_tan_paving_TanPavers',),
'83_rose_pavers':('photo_83_rose_paving_RosePavers',),
'pavers':('commercial_paver_walk_Pavers',),
'dirt':('observed_gravel_paths_Gravel',)}
surfaceNames=sum(classes.values(),())
rampNames=tuple(n for n in newg if n.startswith('kindergarten_walk'))
entranceNames=classes['road']+classes['walk']+classes['comfort_pavers']+classes['83_tan_pavers']+classes['83_rose_pavers']+classes['pavers']+rampNames
tests=[];fail=[];retired=[];counts=Counter()
def append(kind,x,t,expected,tol,names,desc):
 h=[q for q in hits(x,t) if q[0] in names and abs(q[1]-expected)<=tol]
 d={'kind':kind,'x':float(x),'t':float(t),'expected':float(expected),'tolerance':float(tol),'names':names,'desc':desc,'hit':h[:1],'pass':bool(h)}
 if h:tests.append(d)
 else:fail.append([d,hits(x,t)])
 return bool(h)
for p in prior:
 x,t=p['x'],p['t'];affected=Z.buffer(.015).covers(Point(x,t))
 if p['kind']=='entrance' and p['desc'].startswith('81Б commercial'):
  retired.append([p['desc'],x,t,'original toe under corrected annex; replaced by new manifest']);continue
 if affected and p['kind'] in ('road','frontage_additional'):
  # New measured outer curb and drive extent supersede the generic former
  # offsets. Independent dense surface probes below check every new partition.
  retired.append([p['desc'],x,t,'former generic frontage station; replaced with dense photo geometry tests']);continue
 names=[p['hit'][0][0]]
 if affected and p['kind']=='entrance':names=entranceNames
 append(p['kind'],x,t,p['expected'],p['tolerance'],names,p['desc'])
 counts['previous preserved']+=1
# Six relocated storefront entrances + exact model toe grade.
E=json.load(open(W/'photo_entrances.json'))
for e in E:
 if e['address']!='81Б' or not e['kind'].startswith('commercial'):continue
 a=np.array(e['toe']);u=np.array(e['outward']);v=np.array([-u[1],u[0]]);w=e['width'];base=e['height']
 for k in (-.34,0,.34):
  x,t=stage(a+u*.19+v*w*k); append('photo_entry',x,t,base,.022,entranceNames,'81Б revised '+e['kind'])
  counts['new Comfort landing']+=1
# Exact north driveway grade after repartition/refined sampling.
ng=[]
for p in north:
 h=[q[1] for q in hits(p['x'],p['t']) if q[0]=='interior_road_Road']
 if not h or abs(h[0]-p['expected'])>.0012:ng.append([p,h,hits(p['x'],p['t'])])
print('preserved tests',dict(counts),'retired',len(retired),'failed',len(fail),'north failures',len(ng),flush=True);print('failures',fail[:30],flush=True);print('north failures',ng[:12],flush=True)
# Dense samples of each disjoint actual plan, superseding arbitrary old curb/parking.
region={k:G[k].intersection(Z).buffer(-.014) for k in classes}
region['pavers']=region['pavers'].difference(unary_union([G[k]for k in ('comfort_pavers','83_tan_pavers','83_rose_pavers')]).buffer(.015))
dense=Counter();bad=[];overlap=[]
for t in np.arange(-36.457,263,.49):
 xs=np.arange(-90.137,-10.65,.29)
 selection={k:contains_xy(g,xs,t)for k,g in region.items()}
 for i,x in enumerate(xs):
  k=next((k for k,a in selection.items()if a[i]),None)
  if not k:continue
  dense[k]+=1;h=hits(x,t);p=[(n,y)for n,y in h if n in classes[k]]
  if not p:bad.append([k,x,t,h]);continue
  seen=set(n for n,y in h if n in surfaceNames)
  if len(seen)>1 or len([a for a in h if a[0]==p[0][0] and abs(a[1]-p[0][1])>.001])>0:overlap.append([k,x,t,h])
  if k=='road' and not .072<=p[0][1]<=.103:bad.append([k,x,t,p])
  if k!='road' and not .070<=p[0][1]<=.235:bad.append([k,x,t,p])
print('dense',dict(dense),'bad',len(bad),'overlaps',len(overlap),flush=True);print('bad sample',bad[:20],overlap[:20],flush=True)
# Native Unity test samples independently span both curved drive approaches,
# all distinct materials, northern garden/apron and southern shoulder join.
for t in [-36.3,-34.8,-32.8,-30.4,-28.3,-26.3,-23.5,-21.5,-18.5,-13.5,-9,-5,1.3,4.7,14.1,23.5,26.5,32.1,40.5,48.5,57.4,61.2,69.5,74.9,77.0,79.8,82.7,86.4,90.2,99.4,109.0,121.23,129.1,142.9,155.8,158.1,160.3,162.6,164.5,169,170.6,172.5,174.8,177.4,182.5,189.5,201.1,214.2,225.7,236.3,243.0,243.5,247.2,250.6,256.2,258.4,260.5,262.8]:
 for k,g in region.items():
  q=g.intersection(LineString([(-90,t),(-10.65,t)]))
  for v in (list(q.geoms)if hasattr(q,'geoms')else[q]):
   if v.geom_type!='LineString'or v.length<.23:continue
   x=v.interpolate(.5,normalized=True).x;h=[(n,y)for n,y in hits(x,t) if n in classes[k]]
   if not h:fail.append(['photo section',k,x,t]);continue
   append('photo_section',x,t,h[0][1],.005,classes[k],'photo '+k)
coords=[(86.116430,55.399818),(86.116358,55.399860),(86.116287,55.399880)]
for i,p in enumerate(coords):
 x,t=geo(*p);append('kiosk_pad',x,t,.19,.012,classes['walk'],'verified kiosk apron '+str(i+1))
for k in ('starStage','boardStage'):
 x,t=D['meta']['photoFrontage'][k];append('street_prop',x,t,.19,.012,classes['comfort_pavers'],k)
# Quantified photographic measurement. Actual paver width at measured station.
q=G['comfort_pavers'].intersection(LineString([(-50,121.23),(-10,121.23)]))
stairClear=q.length
q=G['comfort_pavers'].intersection(LineString([(-50,120.0),(-10,120.0)]))
c=G['curb'].intersection(LineString([(-30,120.0),(-10,120.0)]))
comfortWidth=q.length+c.length
print('Comfort width with outer stone at t120 (unobstructed)',comfortWidth,'clear before stair t121.23',stairClear,flush=True)
# The widened north service road must remain clear of kiosk pad, minimum 5.5m.
drive=[]
for x in [-42,-40,-38,-36,-34,-32,-30,-28,-26,-24,-22,-20]:
 q=G['road'].intersection(LineString([(x,-37.4),(x,-27.5)]))
 vals=[a.length for a in (list(q.geoms) if hasattr(q,'geoms') else [q]) if a.geom_type=='LineString']
 drive.append([x,max(vals,default=0)])
print('north driveway widths',drive,flush=True)
# Two independently ruler-measured passages from the photo reference.
throats=[]
for a,b in [((86.115668,55.399037),(86.115609,55.398989)),((86.115000,55.398360),(86.114949,55.398315))]:
 span=LineString([geo(*a),geo(*b)]);throats.append([span.length,G['road'].intersection(span).length])
print('real side access widths',throats,flush=True)
print('extra/probes',len(tests),'failed',len(fail),'final failures',fail[-12:],flush=True)
report={'previousPayloadSHA256':hashlib.sha256(old).hexdigest(),'newPayloadSHA256':hashlib.sha256(new).hexdigest(),'changedSerializedGroups':changed,'addedGroups':added,'preservedProbeCount':counts['previous preserved'],'replacedProbes':retired,'newLandingCount':counts['new Comfort landing'],'previousNorthGradePassed':len(north)-len(ng),'denseSamples':dict(dense),'uncoveredCount':len(bad),'overlapCount':len(overlap),'comfortPaverAndCurbWidth':comfortWidth,'clearWidthAtStairs':stairClear,'northDrivewayWidths':drive,'measuredAccessWidths':throats,'newNativeProbeCount':len(tests),'failures':fail+ng+bad+overlap}
(W/'photo_validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
if fail or ng or bad or overlap:raise ValueError('Photo QA must be corrected')
assert 8.0<comfortWidth<8.36 and 6.8<stairClear<7.4
assert min(v for _,v in drive)>5.8
assert throats[0][1]>6.30 and throats[1][1]>5.85
(W/'yard_validation.json').write_text(json.dumps({'parts':len(newg),'tests':tests,'failures':[]},indent=2,ensure_ascii=False))
print('PHOTO QA PASS',len(tests),sum(dense.values()),flush=True)
