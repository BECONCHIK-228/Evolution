"""Validate the new serialized site surfaces (without relying on Unity). Native
regression test generated from the same probe positions; geometry is tested first.
"""
from pathlib import Path
import struct,json,zipfile,io,hashlib,numpy as np
from shapely import wkt,contains_xy
from shapely.geometry import Polygon,box,Point,LineString
from shapely.ops import unary_union
W=Path(__file__).parent
ZIP=W.parents[4]/'Evolution-8183-NorthGrade-delta.zip'
if not ZIP.exists():ZIP=Path.cwd()/'Evolution-8183-NorthGrade-delta.zip'
with zipfile.ZipFile(ZIP)as z:old=z.read('files/Game/Assets/Resources/Kemerovo/Shakhterov8183Yard.bytes');prior=json.loads(z.read('files/Tools/City/Shakhterov8183Yard/yard_validation.json'))['tests'];north=json.loads(z.read('files/Tools/City/Shakhterov8183Yard/north_grade_validation.json'))['gradeProbes']
new=(W/'Shakhterov8183Yard.bytes').read_bytes();D=json.load(open(W/'yard_geometry.json'));G={k:wkt.loads(p)for k,p in D['polys'].items()};Z=unary_union([box(*a)for a in D['meta']['frontageRefinement']['zones']])
def read(data):
 f=io.BytesIO(data);magic,ver,N=struct.unpack('<4sII',f.read(12));assert magic==b'RDS4'and ver==1
 groups={};s=lambda:f.read(struct.unpack('<H',f.read(2))[0]).decode()
 for i in range(N):
  begin=f.tell();n,m,h=s(),s(),s();solid,road=struct.unpack('<BB',f.read(2));nv,ni=struct.unpack('<II',f.read(8));v=np.frombuffer(f.read(nv*20),dtype='<f4').reshape(nv,5);ind=np.frombuffer(f.read(ni*4),dtype='<i4').reshape(-1,3)
  assert np.isfinite(v).all()and ind.min()>=0 and ind.max()<nv and not h
  groups[n]={'name':n,'solid':solid,'v':v,'ind':ind,'raw':data[begin:f.tell()]}
 assert f.read()==b'';return groups
oldg,newg=read(old),read(new);assert oldg.keys()==newg.keys();changed=[n for n in oldg if oldg[n]['raw']!=newg[n]['raw']];print('changed groups',changed)
assert set(changed)<={'west_parking_apron_reconstruction_Road','interior_road_Road','asphalt_footways_Walk','commercial_paver_walk_Pavers','rounded_curb_CurbRose','curb_faces_CurbRose','curb_faces_CurbRose.001','planted_verges_Grass','observed_gravel_paths_Gravel'}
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
# All old probes test identical location and height; only two material identifiers
# changed deliberately (old isolated paver triangles removed inside continuous walk).
T=[t for t in json.load(open(W/'yard_validation.json'))['tests']if t['kind']!='frontage_additional'];assert len(T)==347==len(prior)
changed_material=[]
for i,(a,b)in enumerate(zip(prior,T)):
 assert all(a[k]==b[k]for k in ['kind','x','t','expected','tolerance','desc']);assert b['pass']
 if a['hit'][0][0]!=b['hit'][0][0]:changed_material.append(i);assert a['hit'][0][0]=='commercial_paver_walk_Pavers' and b['hit'][0][0]=='asphalt_footways_Walk'
print('original probe sites 347; intentional material updates',changed_material)
# Exact prior north grade must survive unchanged.
for p in north:
 h=[q[1]for q in hits(p['x'],p['t'])if q[0]=='interior_road_Road'];assert h and abs(h[0]-p['value'])<.000003
print('previous north grade',len(north),'unchanged')
# Dense deterministic physically sampled points across both actual zone partitions,
# avoid only exact shared edge (<.01m) where either side is a valid collider.
classes={'road':('west_parking_apron_reconstruction_Road','interior_road_Road'),'walk':('asphalt_footways_Walk',),'curb':('rounded_curb_CurbRose',),'grass':('planted_verges_Grass',)}
region={k:G[k].intersection(Z).buffer(-.014)for k in classes};counts={k:0 for k in classes};bad=[];overlaps=[]
for t in np.r_[np.arange(.137,72,.41),np.arange(174.137,243.2196,.41)]:
 xs=np.arange(-27.46,-10.65,.23);selection={k:contains_xy(g,xs,t)for k,g in region.items()}
 for i,x in enumerate(xs):
  k=next((k for k,a in selection.items()if a[i]),None)
  if not k:continue
  counts[k]+=1;h=hits(x,t);p=[(n,y)for n,y in h if n in classes[k]]
  if not p:bad.append([k,x,t,h]);continue
  seen=set(n for n,y in h if n in sum(classes.values(),()))
  if len(seen)>1:overlaps.append([k,x,t,h])
  if k=='road'and abs(p[0][1]-.075)>.002:bad.append([k,x,t,p])
  if k!='road'and not (.073<=p[0][1]<=.235):bad.append([k,x,t,p])
print('dense',counts,'bad',len(bad),'overlap',len(overlaps));print('bad sample',bad[:5],overlaps[:5]);assert not bad and not overlaps
# Additional editor probes: true middle of each projected cross-section (both curved
# parking entry strips and rounded grass noses); pass geometry before adding test.
extra=[]
for t in [1.0,12.0,38.0,43.0,45.5,47.3,48.6,49.05,49.7,51.2,54.2,57.4,60.1,63.4,67.0,70.5,174.35,176.5,182.0,201.5,204.8,209.0,213.0,216.0,220.8,222.0,223.5,225.0,230.0,239.0,242.0]:
 for k in classes:
  q=G[k].intersection(Z).intersection(LineString([(-27.6,t),(-10.65,t)]));
  for v in (list(q.geoms)if hasattr(q,'geoms')else[q]):
   if v.geom_type!='LineString'or v.length<.15:continue
   x=v.interpolate(.5,normalized=True).x;h=[(n,y)for n,y in hits(x,t)if n in classes[k]];assert h,(k,x,t);expected=h[0][1]
   extra.append({'kind':'frontage_additional','x':float(x),'t':float(t),'expected':float(expected),'tolerance':.004,'names':[h[0][0]],'desc':f'frontage {k}','hit':h[:1],'pass':True})
print('extra native probe samples',len(extra));
report={'previousPayloadSHA256':hashlib.sha256(old).hexdigest(),'newPayloadSHA256':hashlib.sha256(new).hexdigest(),'changedSerializedGroups':changed,'originalProbesPassed':347,'previousNorthGradePassed':len(north),'denseSamples':counts,'overlapCount':0,'uncoveredCount':0,'extraNativeProbes':len(extra),'geometry':D['meta']['frontageRefinement']}
(W/'frontage_validation.json').write_text(json.dumps(report,indent=2));(W/'yard_validation.json').write_text(json.dumps({'parts':len(newg),'tests':T+extra,'failures':[]},indent=2,ensure_ascii=False))
print(report)
