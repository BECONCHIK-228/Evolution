#!/usr/bin/env python3
"""Align existing native Route 10 pads and fittings to actual imported cubic track tangents."""
import argparse,sys,math,json,re,collections,copy,uuid
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('repo','out'):p.add_argument('--'+k,type=Path,required=True)
for k in ('work','replay'):p.add_argument('--'+k,type=Path)
n=p.parse_args()
def guid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/environment:'+str(key)).hex
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def load(p):return json.loads(p.read_text())
if n.replay:
 result=load(n.replay)
else:
 if n.work is None:p.error('Supply --replay or full staging --work.')
 d=n.work;sys.path.insert(0,str(d/'streetscape'))
 from build_streetscape import *
 R=d/'road_refinement/rail'
 asset=R/'Game/Assets/Resources/Kemerovo/TramNetwork.asset';plan=load(R/'Game/Assets/Editor/Route10Data/Route10RailPlan.json')
 src=asset.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
 nodes=[parse(l) for l in src.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
 def add3(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
 edges=[]
 for b in re.split(r'^  - a: ',src.split('  edges:')[1],flags=re.M)[1:]:
  def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
  if field('route')!='10':continue
  i=int(b.splitlines()[0]);j=int(field('b'));a=nodes[i];c=nodes[j];u=add3(a,parse(field('from')));v=add3(c,parse(field('to')));edges.append((a,u,v,c))
 def curve(e,t):
  a,b,c,d=e;u=1-t;return tuple(u*u*u*x+3*u*u*t*y+3*u*t*t*z+t*t*t*w for x,y,z,w in zip(a,b,c,d))
 rail=Index()
 for e in edges:
  last=e[0];N=max(2,math.ceil(math.dist(e[0],e[3])/.42))
  for j in range(1,N+1):
   pt=curve(e,j/N);rail.put((last[0],last[2]),(pt[0],pt[2]),dict(y=(last[1]+pt[1])/2),25);last=pt
 rd=Index();base=load(d/'geometry/kmc_roads_near.json');road=load(d/'road/road_manifest.json');ref=load(d/'road_refinement/manifest.json')
 secs={(s['id'],tuple(s['cell'])):s for s in road['sections']};upd={(s['id'],tuple(s['cell'])):s for s in ref['sections']}
 for row in base:
  if row['kind']==0:continue
  k=(str(row['kmc_id']),tuple(row['cell']));o=secs.get(k,{});u=upd.get(k,{})
  ps=u.get('points',[(x,z) for x,_,z in row['points']]);meta=dict(width=u.get('width',o.get('width',row['width'])))
  for a,b in zip(ps,ps[1:]):rd.put(a,b,meta)
 m=load(d/'streetscape/manifest.json');cw=load(d/'road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json')
 visible={o['id']:o for o in m['objects']};head={o['id']:m['revision'] for o in m['objects']}
 for c in cw['changes']:visible[c['object']['id']]=c['object'];head[c['object']['id']]=cw['revision']
 def xz(o):return o['position'][0],o['position'][2]
 def vdir(o):return math.sin(math.radians(o['yaw'])),math.cos(math.radians(o['yaw']))
 def dot(a,b):return a[0]*b[0]+a[1]*b[1]
 def sub(a,b):return a[0]-b[0],a[1]-b[1]
 def ang(a,b):return math.degrees(math.acos(max(-1,min(1,dot(a,b)))))
 def L(o):return (5 if o['kind'] in ('TramPlatform','AccessWalk') else 2)*o['stretch'][2]
 def W(o):return (.425 if o['kind']=='TramPlatform' else .09 if o['kind']=='Curb' else 1.6)*o['stretch'][0]
 def pts(o,step=.50):
  P=xz(o);F=vdir(o);S=right(F);l=L(o);w=W(o)
  for a in range(math.ceil(l/step)+1):
   for t in (-w,0,w):yield add(add(P,F,l*a/max(1,math.ceil(l/step))),S,t)
 def fitmetrics(o):
  P=xz(o);F=vdir(o);S=right(F);l=L(o);w=W(o)
  dd=[];aa=[]
  for t in [0,.125,.25,.375,.5,.625,.75,.875,1]:
   p=add(add(P,F,l*t),S,-w);ds,q,v,inf=rail.hit(p);dd.append(ds);aa.append(ang(F,v))
  return {'edgeMin':round(min(dd),3),'edgeMax':round(max(dd),3),'edgeSpan':round(max(dd)-min(dd),3),'maxTangentErrorDeg':round(max(aa),3),'edgeMean':round(sum(dd)/len(dd),3)}
 def score(o,target):
  m=fitmetrics(o)
  return 4*m['edgeSpan']+1.4*abs(m['edgeMean']-target)+.045*m['maxTangentErrorDeg']
 def boxdist(p,o):
  P=xz(o);F=vdir(o);S=right(F);v=sub(p,P);l=dot(v,F);w=dot(v,S);k=o['kind']
  if k in ('TramPlatform','AccessWalk','Curb'):a,b=0,L(o);c,e=-W(o),W(o)
  elif k=='Shelter':a,b=-.85,.85;c,e=-2.25,2.25
  elif k=='Zebra':a,b=0,4*o['stretch'][2];c,e=-4.31*o['stretch'][0],4.31*o['stretch'][0]
  else:a,b=-.2,.2;c,e=-.35,.35
  return math.hypot(max(a-l,l-b,0),max(c-w,w-e,0))
 pads=[o for o in visible.values() if o['kind']=='TramPlatform'];sites=collections.defaultdict(list)
 for o in pads:sites[o['sourceId']].append(o)
 tiles={(math.floor(xz(o)[0]/1024),math.floor(xz(o)[1]/1024)) for o in pads}
 bg=building_grid(n.repo,tiles)
 posts=[p for s in load(d/'wires/wire_manifest.json')['supports'] for p in s['poles']]+[o['position'] for o in load(d/'lighting/manifest.json')['objects']]
 curblinks={s['sourceId']:s for s in cw['links'] if s['status']=='connected'}
 changes=[];report=[]
 def update(before,after):
  if before==after:return
  changes.append(dict(object=after,parents=[head[before['id']]]));visible[after['id']]=after
 def otherFixtures(o):
  p=xz(o);return [q for q in visible.values() if q['sourceId']!=o['sourceId'] and math.dist(p,xz(q))<25 and abs(q['position'][1]-o['position'][1])<2.5]
 def nearbyPosts(o):
  p=xz(o);return [(q[0],q[2]) for q in posts if math.dist(p,(q[0],q[2]))<25 and abs(q[1]-o['position'][1])<1.8]
 def clearance(o,other,fixed,bridge=False):
  P=xz(o);k=o['kind'];samples=list(pts(o,.55)) if k in ('TramPlatform','Curb') else [P]
  mr=100;mt=100
  for p in samples:
   t=rail.hit(p)[0];r=rd.hit(p,True)[0];mt=min(mt,t);mr=min(mr,r)
   if t<1.95 or (not bridge and r<.13) or inside(p,bg):return None
   if any(boxdist(p,v)<.10 for v in other) or any(math.dist(p,v)<.35 for v in fixed):return None
  return (round(mr,3),round(mt,3))
 def rotate2(v,h):
  c,s=math.cos(h),math.sin(h);return (v[0]*c+v[1]*s,-v[0]*s+v[1]*c)
 def transform(o,pivot,deg,shift):
  o1=copy.deepcopy(o);p=add(add(pivot,rotate2(sub(xz(o),pivot),math.radians(deg)),1),shift,1)
  o1['position']=[round(p[0],3),o['position'][1],round(p[1],3)];o1['yaw']=round((o['yaw']+deg)%360,4)
  return o1
 for sid,ps in sites.items():
  if len(ps)!=1:continue # grade-following multi-piece bridges below
  pad=ps[0];before=fitmetrics(pad);name=pad['stop']
  if before['edgeSpan']<=.31 and before['maxTangentErrorDeg']<=5:
   report.append(dict(stop=name,sourceId=sid,status='retained-good',before=before,after=before));continue
  # The connected walkway's inner endpoint is a physical pivot: rotate around it
  # so its proven collision-tested connection still meets the new pad.
  P=xz(pad);F=vdir(pad);S=right(F);link=curblinks.get(sid);pivot=(link['start'][0],link['start'][2]) if link else add(P,F,L(pad)/2)
  related=[o for o in visible.values() if o['sourceId']==sid and o['kind'] in ('TramPlatform','Curb','TramSign')]
  other=otherFixtures(pad);fixed=nearbyPosts(pad);target=2.15 if not link else (2.18 if sid==3336729976 else 2.22)
  baseScore=score(pad,target);candidates=[]
  for j in range(-16,17):
   deg=j*.5
   for sh in ([0] if link else [-.55,-.4,-.25,-.1,0,.1,.2,.3,.4]):
    shift=(S[0]*sh,S[1]*sh)
    for extra in ([0,.2,.35,.5,.65,.8] if sid==3336729976 else [0,.10,.20]):
     pn=transform(pad,pivot,deg,shift);Sn=right(vdir(pn))
     # Widen only inward: outer border and existing access pivot stay fixed.
     qp=add(xz(pn),Sn,-extra/2);pn['position']=[round(qp[0],3),pn['position'][1],round(qp[1],3)];pn['stretch'][0]=round((2*W(pad)+extra)/.85,5)
     fm=fitmetrics(pn)
     if fm['edgeMin']<1.98:continue
     value=score(pn,target)+.009*abs(deg)+.08*abs(sh)+.045*extra
     if value<baseScore*.92:candidates.append((value,deg,sh,extra,pn,fm))
  found=False
  for _,deg,sh,extra,pn,fm in sorted(candidates,key=lambda x:x[0]):
   shift=(S[0]*sh,S[1]*sh)
   revised=[pn if q['id']==pad['id'] else transform(q,pivot,deg,shift) for q in related]
   results=[clearance(o,other,fixed) for o in revised]
   if any(q is None for q in results):continue
   if link and boxdist(pivot,pn)>.07:continue
   for o,o1 in zip(related,revised):update(o,o1)
   report.append(dict(stop=name,sourceId=sid,status='realigned',yawDelta=deg,lateralShiftM=sh,addedWidthM=extra,before=before,after=fm,minRoadClearance=min(q[0] for q in results),minRailClearance=min(q[1] for q in results),preservedAccess=bool(link)));found=True;break
  if not found:report.append(dict(stop=name,sourceId=sid,status='retained-clearance',before=before,after=before))
 # Two native bridge platforms: fit all four actual tangent chords, including
 # the cumulative bend at the outer/inner viaduct. Keep the two platform signs
 # and their top/base heights tied to the same deck surface as the module.
 s=lambda t:max(0,min(1,t))**2*(3-2*max(0,min(1,t)))
 def deck(p):
  x,z=p;return .092+5.7*max(0,math.sin(math.pi*max(0,min(1,(z+1642)/227))))**1.5+(6.4*s((z+2385)/127)*s((-1540-z)/133) if -2150<x<-1540 else 0)
 for sid,ps in sites.items():
  if len(ps)==1:continue
  ps=sorted(ps,key=lambda o:o['detail']);name=ps[0]['stop'];other=otherFixtures(ps[0]);fixed=nearbyPosts(ps[0]);before=[fitmetrics(o) for o in ps];w=W(ps[0])
  oldends=[xz(o) for o in ps]+[add(xz(ps[-1]),vdir(ps[-1]),L(ps[-1]))]
  centers=[];ok=True
  for p in oldends:
   dist,q,v,meta=rail.hit(p);S=right(v)
   if dot(S,sub(p,q))<0:S=(-S[0],-S[1])
   if not (1.7<dist<4.8):ok=False;break
   centers.append(add(q,S,3.05))
  if not ok:report.append(dict(stop=name,sourceId=sid,status='retained-bridge-geometry',before=before,after=before));continue
  revised=[]
  for j,pad in enumerate(ps):
   a,b=centers[j:j+2];F=unit(a,b);S=right(F);ln=math.dist(a,b);dy=deck(b)-deck(a)
   if dot(S,sub(a,rail.hit(a)[1]))<0:ok=False;break
   def align(o,a,b,yoff,denom,rollside):
    f=unit(a,b);r=right(f);dist=math.dist(a,b);dyy=deck(b)-deck(a)
    out=copy.deepcopy(o);out['position']=[round(a[0],3),round(deck(a)+yoff,3),round(a[1],3)];out['yaw']=round(yaw(f),4);out['tilt']=round(-math.degrees(math.atan2(dyy,dist)),4);out['roll']=round(math.degrees(math.atan2(deck(add(a,r,.5))-deck(add(a,r,-.5)),1)),4);out['stretch'][2]=round(math.hypot(dist,dyy)/denom,5);return out
   po=align(pad,a,b,.008,5,S)
   # Outside edge curb shares the offset tangent of the boarding slab.
   curb=next(o for o in visible.values() if o['sourceId']==sid and o['detail']=='bridge-curb-'+str(j))
   ca=add(a,S,.66);cb=add(b,S,.66);co=align(curb,ca,cb,.008,2,S)
   revised.extend([(pad,po),(curb,co)])
  if not ok:report.append(dict(stop=name,sourceId=sid,status='retained-bridge-geometry',before=before,after=before));continue
  sg=next(o for o in visible.values() if o['sourceId']==sid and o['kind']=='TramSign')
  a,b=centers[-2:];f=unit(a,b);u=add(add(b,f,-1.1),right(f),.16);ss=copy.deepcopy(sg);ss['position']=[round(u[0],3),round(deck(u)+.18,3),round(u[1],3)];ss['yaw']=round((yaw(f)+180)%360,4);revised.append((sg,ss))
  after=[fitmetrics(q) for o,q in revised if q['kind']=='TramPlatform']
  res=[clearance(q,other,fixed,True) for _,q in revised]
  # Bridge support widens to 4.8m outside the rail; leave ≥1m from its handrail.
  if any(q is None for q in res) or max(q['edgeMax'] for q in after)>3.45 or min(q['edgeMin'] for q in after)<2.05:
   report.append(dict(stop=name,sourceId=sid,status='retained-bridge-clearance',before=before,after=before));continue
  if max(q['maxTangentErrorDeg'] for q in after)>max(q['maxTangentErrorDeg'] for q in before)+1:
   report.append(dict(stop=name,sourceId=sid,status='retained-bridge-tangent',before=before,after=before));continue
  for o,q in revised:update(o,q)
  report.append(dict(stop=name,sourceId=sid,status='bridge-tangent-aligned',before=before,after=after,minRailClearance=min(q[1] for q in res),grade='native bridge deck + river approach'))
 result=dict(revision=guid('platform-alignment-v1'),source='Native route 10 cubic graph 248fd11d; OSM stop anchors unchanged.',audit=report,changes=changes,counts=collections.Counter(row['object']['kind'] for row in changes))
# Independent history record. No new prefab registration: inherit existing R10 kinds.
rev=result['revision'];q=lambda s:json.dumps(s,ensure_ascii=True);V=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · выравнивание платформ'),'  created: 639341010000000002','  changes:']
for row in result['changes']:
 o=row['object'];ident=o['id'];ls+=['  - id: '+ident,'    parents:\n    - '+row['parents'][0],'    deleted: 0','    value:','      id: '+ident,'      finishes: []','      kind: R10_'+o['kind'],'      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · окружение'),'      position: '+V(o['position']),'      stretch: '+V(o['stretch']),'      tint: {r: 1, g: 1, b: 1, a: 1}','      tilt: '+str(o.get('tilt',0)),'      roll: '+str(o.get('roll',0)),'      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
ls+=['  models: []']
asset=n.out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True);asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+guid('platform-alignment-v1-meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
dump(n.out/'Tools/City/Route10/streetscape/platform_alignment.json',result)
print(json.dumps(result['audit'],ensure_ascii=False,indent=2));print(result['counts'])
