#!/usr/bin/env python3
"""Move only obstructed route props away from the newly modeled non-operating southern return rail."""
import argparse,sys,math,json,re,uuid,collections,copy
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('repo','out'):p.add_argument('--'+k,type=Path,required=True)
for k in ('work','replay'):p.add_argument('--'+k,type=Path)
n=p.parse_args()
def guid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/environment:'+str(key)).hex
def load(p):return json.loads(p.read_text())
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
if n.replay:
 result=load(n.replay)
else:
 if n.work is None:p.error('Supply --replay or full staging --work.')
 d=n.work;sys.path.insert(0,str(d/'streetscape'))
 from build_streetscape import *
 source=load(d/'decorative_rail/reference/southern_counter_loop.json');newrail=Index()
 for w in source['ways']:
  for a,b in zip(w['points'],w['points'][1:]):newrail.put(a,b,{'id':w['osmId']},35)
 # Native active tram spline, not an approximated OSM chord.
 asset=d/'road_refinement/rail/Game/Assets/Resources/Kemerovo/TramNetwork.asset'
 text=asset.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
 nodes=[parse(l) for l in text.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
 def add3(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
 rail=Index()
 for b in re.split(r'^  - a: ',text.split('  edges:')[1],flags=re.M)[1:]:
  def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
  if field('route')!='10':continue
  i=int(b.splitlines()[0]);j=int(field('b'));a=nodes[i];c=nodes[j];u=add3(a,parse(field('from')));v=add3(c,parse(field('to')));last=a
  N=max(2,math.ceil(math.dist(a,c)/.5))
  for j in range(1,N+1):
   t=j/N;s=1-t;q=tuple(s*s*s*x+3*s*s*t*y+3*s*t*t*z+t*t*t*w for x,y,z,w in zip(a,u,v,c))
   rail.put((last[0],last[2]),(q[0],q[2]),{},30);last=q
 # Final per-cell native road profiles, including all 18 refinement corrections.
 roads=load(d/'road/road_manifest.json');ref=load(d/'road_refinement/manifest.json');base=load(d/'geometry/kmc_roads_near.json');mapped=load(d/'geometry/roads_near.json')
 secs={(s['id'],tuple(s['cell'])):s for s in roads['sections']};upd={(s['id'],tuple(s['cell'])):s for s in ref['sections']};raw={s['id']:s for s in mapped};rd=Index();feet=Index()
 for row in base:
  key=(str(row['kmc_id']),tuple(row['cell']));o=secs.get(key,{});u=upd.get(key,{});osm=row['osm_id'];p0=raw.get(osm,{})
  meta={'width':u.get('width',o.get('width',row['width'])),'id':osm,'category':p0.get('highway',''),'name':p0.get('name',''),'profile':u.get('profile',o.get('profile',{}))}
  ps=u.get('points',[(x,z) for x,_,z in row['points']])
  for a,b in zip(ps,ps[1:]):(feet if row['kind']==0 else rd).put(a,b,meta)
 m=load(d/'streetscape/manifest.json');vis={o['id']:o for o in m['objects']};head={o['id']:m['revision'] for o in m['objects']}
 for name in ['road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json','platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json']:
  doc=load(d/name)
  for c in doc['changes']:vis[c['object']['id']]=c['object'];head[c['object']['id']]=doc['revision']
 def xz(o):return o['position'][0],o['position'][2]
 def vdir(o):return math.sin(math.radians(o['yaw'])),math.cos(math.radians(o['yaw']))
 def dot(a,b):return a[0]*b[0]+a[1]*b[1]
 def sub(a,b):return a[0]-b[0],a[1]-b[1]
 def dims(o):
  k=o['kind'];sx,_,sz=o['stretch']
  if k=='TramPlatform':return -.425*sx,.425*sx,0,5*sz
  if k=='AccessWalk':return -1.6*sx,1.6*sx,0,5*sz
  if k=='Curb':return -.09*sx,.09*sx,0,2*sz
  if k=='Shelter':return -2.25,2.25,-.85,.85
  if k=='TrafficLight':return -.15,.15,-.13,.13
  if k=='Zebra':return -4.31*sx,4.31*sx,0,4*sz
  return -.35,.35,-.1,.1
 def samples(o,point=None):
  p=xz(o) if point is None else point;v=vdir(o);r=right(v);l,h,a,b=dims(o)
  for i in range(math.ceil((h-l)/.25)+1):
   for j in range(math.ceil((b-a)/.25)+1):
    yield add(add(p,r,l+(h-l)*i/max(1,math.ceil((h-l)/.25))),v,a+(b-a)*j/max(1,math.ceil((b-a)/.25)))
 def boxdist(p,o):
  v=vdir(o);r=right(v);rel=sub(p,xz(o));x=dot(rel,r);z=dot(rel,v);l,h,a,b=dims(o)
  return math.hypot(max(l-x,x-h,0),max(a-z,z-b,0))
 # Fix only actual conflicts identified from full model footprints, not stripe paint over rail crossings.
 affected=[o for o in vis.values() if o['kind']!='Zebra' and min(newrail.hit(p)[0] for p in samples(o))<1.8]
 print('affected',[(o['id'],o['kind']) for o in affected])
 report=[];changes=[];fail=[]
 allpts=[xz(o) for o in affected]
 tiles={(math.floor((x+xx)/1024),math.floor((z+zz)/1024)) for x,z in allpts for xx in (-35,0,35) for zz in (-35,0,35)};bg=building_grid(n.repo,tiles)
 fp=load(d/'route.json')['projection'];fixtures={x['id']:x for x in load(d/'streetscape/source/fixtures.json')['elements'] if 'lat' in x}
 def world(el):return ((el['lon']-fp['lon0'])*fp['lonFactor'],(el['lat']-fp['lat0'])*fp['latFactor'])
 f=lambda k:k['category'] not in ('service','track','steps','footway','path')
 poles=load(d/'road_refinement/reference/wire_manifest_refined.json')['supports']
 fixed=[(q[0],q[2]) for s in poles for q in s['poles'] if newrail.hit((q[0],q[2]))[0]>=2.0]+[xz(o) for o in load(d/'lighting/manifest.json')['objects']]
 for o in affected:
  if o['kind'] not in ('TrafficLight','BusSign','CrossingSign','TramSign'):fail.append([o['id'],'unexpected non-post fixture']);continue
  pos=xz(o);src=fixtures.get(o['sourceId']);p0=world(src) if src else pos;owner=rd.hit(p0,False,f)[3];ownerId=owner.get('id');origOwner=rd.hit(pos,False,lambda k:k['id']==ownerId)
  def sideSign(pos,q,v):return dot(sub(pos,q),right(v))
  oldSide=sideSign(pos,origOwner[1],origOwner[2]);other=[q for q in vis.values() if q['id']!=o['id'] and math.dist(pos,xz(q))<30];near=[q for q in fixed if math.dist(pos,q)<30]
  cand=[]
  for ir in range(1,89):
   rad=ir*.25
   for j in range(72):
    th=j*math.pi/36;c=(pos[0]+rad*math.sin(th),pos[1]+rad*math.cos(th))
    t=rail.hit(c)[0];u=newrail.hit(c)[0];dr=rd.hit(c,True)[0]
    if t<2.2 or u<2.2 or dr<.55 or inside(c,bg):continue
    if any(boxdist(c,q)<.75 for q in other) or any(math.dist(c,q)<1.50 for q in near):continue
    q0=rd.hit(c,False,lambda k:k['id']==ownerId)
    side=sideSign(c,q0[1],q0[2]);ifSame=oldSide*side>=0
    if not ifSame and o['kind']=='BusSign':continue
    ed=q0[0]-q0[3].get('width',0)/2;fd=feet.hit(c,True)[0]
    # Prefer the nearest valid associated curb or existing sidewalk without blocking a lane.
    if ed>(13 if o['kind']=='BusSign' else 11):continue
    if o['kind']!='BusSign' and fd<-.12:continue
    if o['kind']=='BusSign' and not .10<=fd<=.75:continue
    mm=[(min(rail.hit(z)[0],newrail.hit(z)[0]),rd.hit(z,True)[0]) for z in samples(o,c)]
    mr=min(x[0] for x in mm);ma=min(x[1] for x in mm)
    if mr<1.95 or ma<.32:continue
    score=.72*rad+(0.35 if o['kind']=='BusSign' else 1.6)*abs(ed-.9)+.25*math.dist(c,p0)+.16*max(0.,fd-.5)+.08*abs(dr-.8)+(0 if ifSame else 1.75)
    cand.append((score,rad,c,t,u,dr,mr,ma,ed,ifSame,fd))
   if cand and rad>min(cand)[0]+.6:break
  if not cand:fail.append([o['id'],'no clear curb on corresponding road side']);continue
  score,rad,c,t,u,dr,mr,ma,ed,ifSame,fd=min(cand)
  q=copy.deepcopy(o);q['position']=[round(c[0],3),o['position'][1],round(c[1],3)];q['source']=o['source']+'; shifted clear of added actual southern railway tracks';vis[o['id']]=q
  changes.append(dict(object=q,parents=[head[o['id']]]))
  report.append(dict(id=o['id'],kind=o['kind'],sourceId=o['sourceId'],group=o['group'],before=o['position'],after=q['position'],movedM=round(rad,3),activeRailClearance=round(t,3),decorativeRailClearance=round(u,3),minFootprintRailClearance=round(mr,3),minFootprintRoadClearance=round(ma,3),roadClearance=round(dr,3),ownerWay=ownerId,ownerEdgeClearance=round(ed,3),sameRoadSide=ifSame,footwayEdgeClearance=round(fd,3)))
 # Full final inventory validation. Unaffected zebra paint is intentionally left as crossing marking.
 remains=[dict(id=o['id'],kind=o['kind'],distance=round(min(newrail.hit(p)[0] for p in samples(o)),3)) for o in vis.values() if o['kind']!='Zebra' and min(newrail.hit(p)[0] for p in samples(o))<1.8]
 result=dict(revision=guid('secondary-rail-clearance-v1'),source='OSM local actual southern counter-loop, physical decorative only. Existing route infrastructure relocated conservatively outside both tracks; no road or rail geometry changes.',relocations=report,changes=changes,unresolved=fail,remainingSecondaryFootprintBelow180cm=remains)
 if fail or remains:print('WARNING',fail,remains)
rev=result['revision'];q=lambda s:json.dumps(s,ensure_ascii=True);V=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · освобождение второй колеи'),'  created: 639341010000000003','  changes:']
for row in result['changes']:
 o=row['object'];ls+=['  - id: '+o['id'],'    parents:\n    - '+row['parents'][0],'    deleted: 0','    value:','      id: '+o['id'],'      finishes: []','      kind: R10_'+o['kind'],'      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · окружение'),'      position: '+V(o['position']),'      stretch: '+V(o['stretch']),'      tint: {r: 1, g: 1, b: 1, a: 1}','      tilt: '+str(o.get('tilt',0)),'      roll: '+str(o.get('roll',0)),'      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
ls+=['  models: []']
asset=n.out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True);asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+guid('secondary-rail-clearance-v1-meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
dump(n.out/'Tools/City/Route10/streetscape/fixture_relocations.json',result)
print(json.dumps(result['relocations'],ensure_ascii=False,indent=2));print('unresolved',result['unresolved'],'remaining',result['remainingSecondaryFootprintBelow180cm'])
