#!/usr/bin/env python3
"""Move only posts that overlap the newly rounded road-corner asphalt polygons."""
import math,sys,re,collections,json,argparse,uuid,copy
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
 r=d/'smooth_rail/geometry/Game/Assets/Resources/Kemerovo'
 asset=r/'TramNetwork.asset';text=asset.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
 nodes=[parse(l) for l in text.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
 def add3(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
 rail=Index()
 for b in re.split(r'^  - a: ',text.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]:
  def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
  if field('route')!='10':continue
  i=int(b.splitlines()[0]);j=int(field('b'));a=nodes[i];c=nodes[j];u=add3(a,parse(field('from')));v=add3(c,parse(field('to')));last=a
  N=max(2,math.ceil(math.dist(a,c)/.5))
  for j in range(1,N+1):
   t=j/N;s=1-t;q=tuple(s*s*s*x+3*s*s*t*y+3*s*t*t*z+t*t*t*w for x,y,z,w in zip(a,u,v,c))
   rail.put((last[0],last[2]),(q[0],q[2]),{},15);last=q
 for section in load(r/'Route10DecorativeRails.json')['sections']:
  ps=[(p['p']['x'],p['p']['z']) for p in section['points']]
  for a,b in zip(ps,ps[1:]):rail.put(a,b,{},15)
 base=load(d/'geometry/kmc_roads_near.json');road=load(d/'road/road_manifest.json');ref=load(d/'road_refinement/manifest.json');raw={s['id']:s for s in load(d/'geometry/roads_near.json')}
 secs={(s['id'],tuple(s['cell'])):s for s in road['sections']};upd={(s['id'],tuple(s['cell'])):s for s in ref['sections']};rd=Index();feet=Index()
 for row in base:
  rk=(str(row['kmc_id']),tuple(row['cell']));o=secs.get(rk,{});u=upd.get(rk,{})
  osm=row['osm_id'];ps=u.get('points',[(x,z) for x,_,z in row['points']]);meta={'width':u.get('width',o.get('width',row['width'])),'id':osm,'category':raw.get(osm,{}).get('highway',''),'name':raw.get(osm,{}).get('name','')}
  for a,b in zip(ps,ps[1:]):(feet if row['kind']==0 else rd).put(a,b,meta)
 def polygon(p,poly):
  h=False
  for a,b in zip(poly,poly[1:]+poly[:1]):
   if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]):h=not h
  return h
 areas=load(d/'smooth_rail/junctions/fillets.json')['fillets'];pg=collections.defaultdict(list)
 for f in areas:
  poly=f['polygon'];xs=[q[0] for q in poly];zs=[q[1] for q in poly]
  for k in cells((min(xs),min(zs)),(max(xs),max(zs)),8):pg[k].append(f)
 def filletMargin(p):
  best=100.
  for f in pg.get(key(p),[]):
   poly=f['polygon'];v=min(project(p,a,b)[0] for a,b in zip(poly,poly[1:]+poly[:1]));best=min(best,-v if polygon(p,poly) else v)
  return best
 def roadMargin(p):return min(rd.hit(p,True)[0],filletMargin(p))
 m=load(d/'streetscape/manifest.json');vis={o['id']:o for o in m['objects']};head={o['id']:m['revision'] for o in m['objects']}
 for name in ['road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json','platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json','decorative_rail/streetscape/delivery/Tools/City/Route10/streetscape/fixture_relocations.json']:
  doc=load(d/name)
  for c in doc['changes']:vis[c['object']['id']]=c['object'];head[c['object']['id']]=doc['revision']
 def xz(o):return o['position'][0],o['position'][2]
 def vdir(o):return math.sin(math.radians(o['yaw'])),math.cos(math.radians(o['yaw']))
 def dot(a,b):return a[0]*b[0]+a[1]*b[1]
 def sub(a,b):return a[0]-b[0],a[1]-b[1]
 def dims(o):
  k=o['kind'];sx,_,sz=o['stretch']
  if k=='TramPlatform': return -.425*sx,.425*sx,0,5*sz
  if k=='AccessWalk':return -1.6*sx,1.6*sx,0,5*sz
  if k=='Curb':return -.09*sx,.09*sx,0,2*sz
  if k=='Shelter':return -2.25,2.25,-.85,.85
  if k=='Zebra':return -4.31*sx,4.31*sx,0,4*sz
  if k=='TrafficLight':return -.15,.15,-.13,.13
  return -.35,.35,-.1,.1
 def samples(o,point=None):
  p=xz(o) if point is None else point;v=vdir(o);s=right(v);l,h,a,b=dims(o)
  for i in range(math.ceil((h-l)/.20)+1):
   for j in range(math.ceil((b-a)/.20)+1):
    yield add(add(p,s,l+(h-l)*i/max(1,math.ceil((h-l)/.20))),v,a+(b-a)*j/max(1,math.ceil((b-a)/.20)))
 def boxdist(p,o):
  v=vdir(o);s=right(v);rel=sub(p,xz(o));x=dot(rel,s);z=dot(rel,v);l,h,a,b=dims(o)
  return math.hypot(max(l-x,x-h,0),max(a-z,z-b,0))
 affected=[o for o in vis.values() if o['kind']=='TrafficLight' and min(filletMargin(p) for p in samples(o))<.035]
 print('affected',len(affected))
 pts=[xz(o) for o in affected];tiles={(math.floor((x+xx)/1024),math.floor((z+zz)/1024)) for x,z in pts for xx in (-20,0,20) for zz in (-20,0,20)};bg=building_grid(n.repo,tiles)
 lamps={o['id']:o['position'] for o in load(d/'lighting/manifest.json')['objects']}
 for o in load(d/'decorative_rail/road/lamp_relocations.json')['relocations']:lamps[o['id']]=o['after']
 fixed=[(p[0],p[2]) for p in lamps.values()]
 wire=load(d/'decorative_rail/wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json')
 for tile in wire['tiles']:
  for w in tile['supports']:
   for sd in ('left','right'):
    q=w.get(sd)
    if q and abs(q['y'])<.35:fixed.append((q['x'],q['z']))
 fx=load(d/'route.json')['projection'];fixtures={x['id']:x for x in load(d/'streetscape/source/fixtures.json')['elements'] if 'lat' in x}
 def world(el):return ((el['lon']-fx['lon0'])*fx['lonFactor'],(el['lat']-fx['lat0'])*fx['latFactor'])
 changes=[];report=[];fail=[]
 f=lambda k:k['category'] not in ('service','track','steps','footway','path')
 for o in affected:
  pos=xz(o);src=fixtures.get(o['sourceId']);p0=world(src) if src else pos;owner=rd.hit(p0,False,f)[3];ownerId=owner.get('id');oldSide=rd.hit(pos,False,lambda k:k['id']==ownerId)
  def sideSign(pos,q,v):return dot(sub(pos,q),right(v))
  s0=sideSign(pos,oldSide[1],oldSide[2]);other=[q for q in vis.values() if q['id']!=o['id'] and math.dist(pos,xz(q))<18];posts=[q for q in fixed if math.dist(pos,q)<18]
  choices=[]
  for ir in range(1,29):
   radius=ir*.20
   for j in range(72):
    th=j*math.pi/36;c=(pos[0]+radius*math.sin(th),pos[1]+radius*math.cos(th))
    asphalt=roadMargin(c);t=rail.hit(c)[0];fd=feet.hit(c,True)[0]
    if asphalt<.58 or t<2.10 or fd<-.14 or inside(c,bg):continue
    if any(boxdist(c,q)<.60 for q in other) or any(math.dist(c,q)<1.33 for q in posts):continue
    a=rd.hit(c,False,lambda k:k['id']==ownerId);same=s0*sideSign(c,a[1],a[2])>=0
    if not same:continue
    ed=a[0]-a[3].get('width',0)/2
    if ed>6:continue
    smp=[(roadMargin(p),rail.hit(p)[0]) for p in samples(o,c)]
    mr=min(p[0] for p in smp);mt=min(p[1] for p in smp)
    if mr<.38 or mt<1.90:continue
    value=radius+.08*abs(asphalt-.7)+.09*abs(ed-1.0)
    choices.append((value,radius,c,asphalt,mr,mt,ed))
   if choices and radius>min(choices)[0]+.40:break
  if not choices:fail.append(dict(id=o['id'],sourceId=o['sourceId'],before=o['position'],reason='No short safe curb shift; rely on native fillet guard'));continue
  val,radius,c,asphalt,mr,mt,ed=min(choices)
  q=copy.deepcopy(o);q['position']=[round(c[0],3),o['position'][1],round(c[1],3)];q['source']=o['source']+'; aligned outside newly rounded asphalt corner'
  changes.append(dict(object=q,parents=[head[o['id']]]));vis[o['id']]=q
  report.append(dict(id=o['id'],sourceId=o['sourceId'],group=o['group'],before=o['position'],after=q['position'],movedM=round(radius,3),newAsphaltClearance=round(asphalt,3),minFootprintAsphaltClearance=round(mr,3),minFootprintRailClearance=round(mt,3),ownerEdgeClearance=round(ed,3),oldFilletClearance=round(filletMargin(pos),3)))
 result=dict(revision=guid('rounded-junction-signals-v1'),source='Native final road-corner fillets; OSM source signal IDs unchanged.',relocations=report,changes=changes,unresolved=fail)
rev=result['revision'];q=lambda s:json.dumps(s,ensure_ascii=True);V=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · светофоры за скруглёнными углами'),'  created: 639341010000000004','  changes:']
for row in result['changes']:
 o=row['object'];ls+=['  - id: '+o['id'],'    parents:\n    - '+row['parents'][0],'    deleted: 0','    value:','      id: '+o['id'],'      finishes: []','      kind: R10_'+o['kind'],'      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · окружение'),'      position: '+V(o['position']),'      stretch: '+V(o['stretch']),'      tint: {r: 1, g: 1, b: 1, a: 1}','      tilt: '+str(o.get('tilt',0)),'      roll: '+str(o.get('roll',0)),'      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
ls+=['  models: []']
asset=n.out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True);asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+guid('rounded-junction-signals-v1-meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
dump(n.out/'Tools/City/Route10/streetscape/rounded_junction_signals.json',result)
print(json.dumps(result['relocations'],ensure_ascii=False,indent=2));print('unresolved',result['unresolved'])
