#!/usr/bin/env python3
"""Child StreetRevision re-seats exactly the lamps affected by a mapped decorative opposing tram line."""
import argparse,collections,hashlib,importlib.util,json,math,uuid
from pathlib import Path

def load(p):return json.loads(p.read_text())
def uid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/route10/decorative-lamp-relocation:'+str(key)).hex

def build(root,repo):
 spec=importlib.util.spec_from_file_location('light',root/'lighting/build_lighting.py');l=importlib.util.module_from_spec(spec);spec.loader.exec_module(l)
 lamps=load(root/'lighting/manifest.json');r=load(root/'road/road_manifest.json')['sections']+load(root/'road_refinement/manifest.json')['sections'];pby={(str(s['id']),tuple(s['cell'])):s for s in r if s['status']=='profile'};ar=l.Spatial();decor=l.Spatial();rd=l.Spatial();fixtures=l.Spatial();wire=l.Spatial();otherlamp=l.Spatial()
 for tr in load(root/'route.json')['tracks']:
  for a,b in zip(tr['points'],tr['points'][1:]):ar.add(a,b,{},28)
 for t in load(root/'decorative_rail/reference/southern_counter_loop.json')['ways']:
  for a,b in zip(t['points'],t['points'][1:]):decor.add(a,b,{},28)
 for row in load(root/'geometry/kmc_roads_near.json'):
  k=(str(row['kmc_id']),tuple(row['cell']));o={'width':pby.get(k,{}).get('width',row['width']),'kind':row['kind'],'id':k};ps=[l.point3(v) for v in row['points']]
  for a,b in zip(ps,ps[1:]):rd.add(a,b,o,30)
 for s in load(root/'wires/wire_manifest.json')['supports']:
  for p in s['poles']:q=l.point3(p);wire.add(q,q,{},25)
 # Respect revised traffic signs, new decorative relocation records, and original station furniture.
 fixes={o['id']:o['after'] for o in load(root/'road_refinement/streetscape/access_refitted.json').get('roadFixtureUpdates',[])}
 sp=root/'decorative_rail/streetscape/fixture_relocations.json'
 if sp.exists():fixes.update({o['id']:o['after'] for o in load(sp).get('relocations',[])})
 for o in load(root/'streetscape/manifest.json')['objects']:
  q=l.point3(fixes.get(o['id'],o['position']));fixtures.add(q,q,{'radius':6 if o['kind']=='Shelter' else 3.2 if o['kind'] in ('TramPlatform','Curb') else 2.0,'kind':o['kind']},25)
 old=[]
 for o in lamps['objects']:
  q=l.point3(o['position'])
  if decor.nearest(q)<2.4:old.append(o)
  else:otherlamp.add(q,q,o,25)
 tiles={(math.floor((o['position'][0]+dx)/1024),math.floor((o['position'][2]+dz)/1024)) for o in old for dx in [-80,0,80] for dz in [-80,0,80]};bg=l.building_grid(repo,tiles);relocated=[];failed=[]
 for o in old:
  q=l.point3(o['position']);k=(o['sourceRoad'],tuple(o['cell']));s=pby[k];ps=[tuple(p) for p in s['points']];length=l.chain(ps);off=s['width']/2;best=[]
  for shift in [0,-3,3,-6,6,-9,9,-12,12,-16,16,-22,22,-28,28,-35,35,-45,45]:
   t=o['station']+shift
   if not 3<t<length[-1]-3:continue
   p,v=l.at(ps,length,t);n=l.right(v)
   for sign in [-1,1]:
    for setback in [.80,1.30,1.8,2.4,3.2,4.0,5.0,6.0,7.5,9.0,10.5,12,14,16,18,20,22,25]:
     target=l.add(p,n,sign*(off+setback));dr=rd.nearest(target,filterfn=lambda s:s['kind']>0,edge=True);da=ar.nearest(target);dd=decor.nearest(target);dw=wire.nearest(target);fo=rd.nearest(target,filterfn=lambda s:s['kind']==0,edge=True);di=otherlamp.nearest(target)
     if min(da,dd)<3.15 or dr<.55 or dr>5.0 or dw<3.5 or fo<.22 or di<9.0 or not l.clear_buildings(target,bg):continue
     if any(l.proj(target,a,b)<m['radius'] for a,b,m in fixtures.grid.get(l.key(target),[])):continue
     score=math.dist(q,target)+abs(shift)*.18+setback*.12+(1 if min(da,dd)<4.1 else 0)
     best.append((score,target,v,sign,t,dr,da,dd,dw))
  if not best:failed.append({'id':o['id'],'decorativeDistance':decor.nearest(q)});continue
  score,target,v,sign,t,dr,da,dd,dw=min(best,key=lambda b:b[0]);item=dict(o);item.update(position=[round(target[0],3),0.0,round(target[1],3)],yaw=round(math.degrees(math.atan2(v[0],v[1]))%360,4),side='right' if sign==1 else 'left',station=round(t,2),clearanceRoad=round(dr,3),clearanceRail=round(da,3),clearanceDecorativeRail=round(dd,3),clearanceWirePole=round(dw,3),heightSource='ground contact, no new raised footing');relocated.append({'id':o['id'],'before':o['position'],'after':item['position'],'value':item,'distance':round(math.dist(q,target),3)});otherlamp.add(target,target,item,25)
 return {'schema':1,'revision':uid('revision'),'parent':lamps['revision'],'source':'Decorative opposing tracks exact native OSM geometry; existing eight lamp positions refitted without changing their IDs. Native parent StreetRevision unchanged.','relocations':relocated,'failed':failed,'count':len(relocated)}

def write(m,out):
 p=out/'Game/Assets/Resources/StreetHistory'/f'{m["revision"]}.asset';p.parent.mkdir(parents=True,exist_ok=True);q=lambda s:json.dumps(s,ensure_ascii=True);v=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
 a=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+m['revision'],'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · перенос фонарей от второго пути'),'  created: 639341010000000001','  changes:']
 for row in m['relocations']:
  x=row['value'];id=x['id'];a+=['  - id: '+id,'    parents:','    - '+m['parent'],'    deleted: 0','    value:','      id: '+id,'      finishes: []','      kind: RoadKit/Lamp','      group: '+q(x['group']),'      layer: '+q('Трамвай №10 · освещение'),'      position: '+v(x['position']),'      stretch: {x: 1, y: 1, z: 1}','      tint: {r: 1, g: 1, b: 1, a: 1}','      yaw: '+str(x['yaw']),'      scale: 1','      locked: 0']
 a+=['  models: []'];p.write_text('\n'.join(a)+'\n');Path(str(p)+'.meta').write_text('fileFormatVersion: 2\nguid: '+uid('meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n');return p
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path);a.add_argument('--repo',type=Path);a.add_argument('--replay',type=Path);a.add_argument('--out',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);n=a.parse_args();m=load(n.replay) if n.replay else build(n.root,n.repo);n.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');p=write(m,n.out);print(p,hashlib.sha256(p.read_bytes()).hexdigest());print('relocated',[(x['id'],x['distance'],x['value']['clearanceRail'],x['value']['clearanceDecorativeRail'],x['value']['clearanceRoad']) for x in m['relocations']]);print('failed',m['failed'])
