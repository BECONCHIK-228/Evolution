#!/usr/bin/env python3
"""Fit short walkable platform links to actual native KMC footways. No edits to roads."""
import sys,math,uuid,json,argparse,re,collections
from pathlib import Path
a=argparse.ArgumentParser()
for k in ('repo','out'):a.add_argument('--'+k,type=Path,required=True)
for k in ('work','replay'):a.add_argument('--'+k,type=Path)
n=a.parse_args()
def guid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/environment:'+str(key)).hex
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
if n.replay:
 d=json.loads(n.replay.read_text());rev=d['revision'];old=d['parent'];reported=d['links'];changes=d['changes']
else:
 if n.work is None:a.error('Supply --replay or full staging --work.')
 sys.path.insert(0,str(n.work/'streetscape'))
 from build_streetscape import *
 src=n.work
 m=load(src/'streetscape/manifest.json')
 old=m['revision'];rev=guid('access-walk-v1')
 rd=Index();feet=Index();rail=Index()
 road=load(src/'road/road_manifest.json')
 base=load(src/'geometry/kmc_roads_near.json')
 raw={r['id']:r for r in load(src/'geometry/roads_near.json')}
 secs={(s['id'],tuple(s['cell'])):s for s in road['sections']}
 for tr in load(src/'route.json')['tracks']:
  for a,b in zip(tr['points'],tr['points'][1:]):rail.put(a,b,{})
 for row in base:
  osm=row['osm_id'];sc=secs.get((str(row['kmc_id']),tuple(row['cell'])),{})
  o={'width':sc.get('width',row['width']),'id':osm}
  ps=[(x,z) for x,_,z in row['points']]
  for a,b in zip(ps,ps[1:]):(feet if row['kind']==0 else rd).put(a,b,o)
 # Only named independently checked actual ground paths at platform-side gaps.
 known={3336729976:982448133,1142982605:982457797,3338626359:1314429776,3170777598:1374243045}
 xzs=[(s['position'][0],s['position'][2]) for s in m['objects'] if s['sourceId'] in known]
 bg=building_grid(n.repo,{(math.floor(x/1024),math.floor(z/1024)) for x,z in xzs})
 posts=[p for s in load(src/'wires/wire_manifest.json')['supports'] for p in s['poles']]+[o['position'] for o in load(src/'lighting/manifest.json')['objects']]
 def dot(a,b):return a[0]*b[0]+a[1]*b[1]
 def bbox(p,o):
  x,y,z=o['position'];sx,_,sz=o['stretch'];v=(math.sin(math.radians(o['yaw'])),math.cos(math.radians(o['yaw'])));r=right(v)
  k=o['kind']
  if k=='TramPlatform':l,h,u,w=-.425*sx,.425*sx,0,5*sz
  elif k=='Curb':l,h,u,w=-.09*sx,.09*sx,0,2*sz
  elif k=='Shelter':l,h,u,w=-2.25,2.25,-.85,.85
  elif k=='Zebra':l,h,u,w=-4.31*sx,4.31*sx,0,4*sz
  else:l,h,u,w=-.35,.35,-.2,.2
  rel=(p[0]-x,p[1]-z);dx=dot(rel,r);dz=dot(rel,v)
  return math.hypot(max(l-dx,dx-h,0),max(u-dz,dz-w,0))
 grouped={s['sourceId']:s for s in m['objects'] if s['kind']=='TramPlatform' and s['detail']=='island'}
 report=[];changes=[];objects=[]
 def round3(p):return [round(q,3) for q in p]
 for sid,footid in known.items():
  pad=grouped[sid];x,y,z=pad['position'];p=(x,z);h=math.radians(pad['yaw']);F=(math.sin(h),math.cos(h));S=right(F);w=.425*pad['stretch'][0];L=5*pad['stretch'][2]
  curb=next(o for o in m['objects'] if o['sourceId']==sid and o['kind']=='Curb')
  others=[o for o in m['objects'] if o['id'] not in (pad['id'],curb['id']) and math.hypot(o['position'][0]-x,o['position'][2]-z)<24]
  ps=[(q[0],q[2]) for q in posts if abs(q[1]-y)<1 and math.hypot(q[0]-x,q[2]-z)<24]
  y0=y+.24*pad['stretch'][1];y1=.043;width=1.25
  candidates=[]
  for along in [i*.5 for i in range(4,25)]:
   start=add(add(p,F,along),S,w-.06)
   dist,q,ft,info=feet.hit(start,True,lambda o:o['id']==footid)
   if dist>3.5:continue
   # Endpoint can slide slightly along existing path to keep slope gentle and align crossing.
   for shift in (0,-.8,.8,-1.4,1.4,-2,2):
    qc=add(q,ft,shift)
    hit,fc,_,fi=feet.hit(qc,True,lambda o:o['id']==footid)
    if hit>-info['width']*.15:continue
    tangent=unit(start,fc)
    end=add(fc,tangent,-max(0.,info['width']/2-.20))
    alongdir=unit(start,end);ln=math.dist(start,end);outward=dot(alongdir,S)
    if ln<1.38 or ln>4.65 or outward<.62 or (y0-y1)/ln>.105:continue
    C0=along+dot(alongdir,F)*(.66-w+.06)/outward
    G=width/outward/2+.11
    low=C0-G;high=C0+G
    if low<.65 or high>L-.65:continue
    # Tile stretches from full pad outer edge to the actual existing sidewalk.
    # It cannot touch traffic, overhead supports, the rail envelope or other props.
    rightv=right(alongdir);ok=True;minroad=50;minrail=50
    for i in range(0,math.ceil(ln/.25)+1):
     for lateral in (-width/2,-width/4,0,width/4,width/2):
      v=add(add(start,alongdir,ln*i/math.ceil(ln/.25)),rightv,lateral)
      r=rd.hit(v,True)[0];t=rail.hit(v)[0];minroad=min(minroad,r);minrail=min(minrail,t)
      if r<.12 or t<1.95 or inside(v,bg) or any(bbox(v,o)<.08 for o in others) or any(math.dist(v,o)<.35 for o in ps):ok=False;break
     if not ok:break
    if not ok:continue
    # Prefer shortest actual gap, then minimum departure from perpendicular.
    candidates.append((ln+(1-outward)*1.5,along,start,end,alongdir,low,high,minroad,minrail))
  if not candidates:
   report.append(dict(stop=pad['stop'],sourceId=sid,footway=footid,status='not-safe-short-link'));continue
  _,along,start,end,alongdir,low,high,minroad,minrail=min(candidates)
  ln=math.dist(start,end)
  tile={'id':guid(str(sid)+':access-walk'),'kind':'AccessWalk','position':round3([start[0],y0,start[1]]),'yaw':round(yaw(alongdir),4),'tilt':round(-math.degrees(math.atan2(y1-y0,ln)),4),'stretch':[round(width/3.2,5),1,round(math.hypot(ln,y1-y0)/5,5)],'group':pad['group'],'sourceId':sid,'source':'Short inferred pedestrian connection from existing OSM footway '+str(footid),'detail':'station-access','stop':pad['stop'],'direction':pad['direction']}
  objects.append(tile);changes.append(dict(object=tile,parents=[]))
  first=dict(curb);first['stretch']=list(curb['stretch']);first['stretch'][2]=round(low/2,5);first['detail']='access-curb-first';objects.append(first);changes.append(dict(object=first,parents=[old]))
  second=dict(curb);second['id']=guid(str(sid)+':access-curb-second');cp=add((curb['position'][0],curb['position'][2]),F,high);second['position']=round3([cp[0],curb['position'][1],cp[1]]);second['stretch']=list(curb['stretch']);second['stretch'][2]=round((L-high)/2,5);second['detail']='access-curb-second';objects.append(second);changes.append(dict(object=second,parents=[]))
  report.append(dict(stop=pad['stop'],sourceId=sid,footway=footid,status='connected',lengthM=round(ln,3),widthM=width,slope=round((y0-y1)/ln,4),minRoadClearance=round(minroad,3),minRailClearance=round(minrail,3),curbOpenM=round(high-low,3),start=round3([start[0],y0,start[1]]),end=round3([end[0],y1,end[1]]),revisedCurb=first['id'],newCurb=second['id']))
 d=dict(revision=rev,parent=old,source='OSM/KMC axis survey. Short inferred access links; no road edits.',links=report,changes=changes,counts=collections.Counter(o['kind'] for o in objects))
# Immutable new revision references the prior curb head; it does not overwrite that older asset.
q=lambda s:json.dumps(s,ensure_ascii=True);V=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · доступ к трамвайным площадкам'),'  created: 639341010000000001','  changes:']
for row in changes:
 o=row['object'];ident=o['id'];ls+=['  - id: '+ident,'    parents: []' if not row['parents'] else '    parents:\n    - '+old,'    deleted: 0','    value:','      id: '+ident,'      finishes: []','      kind: R10_'+o['kind'],'      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · окружение'),'      position: '+V(o['position']),'      stretch: '+V(o['stretch']),'      tint: {r: 1, g: 1, b: 1, a: 1}','      tilt: '+str(o.get('tilt',0)),'      roll: '+str(o.get('roll',0)),'      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
pfl=n.repo/'Game/Assets/Resources/RoadKit/Sidewalk.prefab';s=pfl.read_text();rootpref=next(re.search('m_GameObject: {fileID: (-?[0-9]+)}',body)[1] for body in re.split(r'^--- ',s,flags=re.M) if body.startswith('!u!4 ') and 'm_Father: {fileID: 0}' in body);gid=re.search(r'^guid: (\w+)',Path(str(pfl)+'.meta').read_text(),re.M)[1]
ls+=['  models:','  - kind: R10_AccessWalk','    title: '+q('Подход к посадочной площадке'),'    category: '+q('Маршрут №10'),'    tags: '+q('остановка тротуар пандус'),'    model: {fileID: '+rootpref+', guid: '+gid+', type: 3}','    texture: {fileID: 0}']
asset=n.out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True);asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+guid('access-walk-v1-meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
dump(n.out/'Tools/City/Route10/streetscape/access_walks.json',d);print(json.dumps(d['links'],ensure_ascii=False,indent=2));print(d['counts'])
