#!/usr/bin/env python3
"""Generate route №10 editable roadside lamp StreetRevision, with no scene or prefab modifications.
All coordinates are Evolution world X/Z metres. Python standard library only.
"""
import argparse, bisect, collections, json, math, re, struct, uuid
from pathlib import Path

def load(p): return json.loads(p.read_text())
def uid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/lighting/v1:'+str(key)).hex
# Confirmed by Unity physical raycasts: these sidewalk slots are interrupted by junction gaps.
GROUND_CORRECTIONS={'1965aa83ac7b50798f080ef46b94bd93':0.0,'38837d8645dc507092ed708436ddb5c8':0.0,'d089ad6c955452a1a95146c934b5f254':0.0,'bcbd6174eec35d7da6d5010de23bff32':0.0}
def point3(o):return (o[0],o[2])
def add(a,b,n=1):return (a[0]+b[0]*n,a[1]+b[1]*n)
def unit(a,b):
 d=math.dist(a,b)
 return ((b[0]-a[0])/d,(b[1]-a[1])/d) if d else (0.,1.)
def right(v):return (v[1],-v[0])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def proj(p,a,b):
 v=unit(a,b); d=max(0,min(math.dist(a,b),dot((p[0]-a[0],p[1]-a[1]),v)));return math.dist(p,add(a,v,d))
def gridcells(a,b,pad):
 for x in range(math.floor((min(a[0],b[0])-pad)/64),math.floor((max(a[0],b[0])+pad)/64)+1):
  for z in range(math.floor((min(a[1],b[1])-pad)/64),math.floor((max(a[1],b[1])+pad)/64)+1):yield x,z
def key(p):return math.floor(p[0]/64),math.floor(p[1]/64)
class Spatial:
 def __init__(self):self.grid=collections.defaultdict(list)
 def add(self,a,b,data,pad=30):
  for k in gridcells(a,b,pad):self.grid[k].append((a,b,data))
 def nearest(self,p,filterfn=None,edge=False):
  return min((proj(p,a,b)-(r.get('width',0)*.5 if edge else 0) for a,b,r in self.grid.get(key(p),[]) if filterfn is None or filterfn(r)),default=1e6)

def polygon(q,poly):
 if len(poly)<3:return False
 inside=False
 for u,v in zip(poly,poly[1:]+poly[:1]):
  if ((u[1]>q[1])!=(v[1]>q[1])) and q[0]<(v[0]-u[0])*(q[1]-u[1])/(v[1]-u[1])+u[0]:inside=not inside
 return inside

def building_grid(repo,tiles):
 # Mirrors CityChunk.ReadPoint/ReadRing. Ring coordinates are relative to house pivot.
 buf=(repo/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes();assert buf[:4]==b'KMC1'
 count,=struct.unpack_from('<I',buf,4); buildings=collections.defaultdict(list)
 # Respect authored outline offset/rotation; imported replacement uses conservative expanded old ring.
 text=(repo/'Game/Assets/City/ManualEdits.asset').read_text().split('  buildings:',1)[1].split('  roads:',1)[0]
 edits={}
 for block in re.split(r'^  - ',text,flags=re.M)[1:]:
  m=re.search(r'^    id: (\d+)',block,re.M)
  if not m:continue
  off=re.search(r'^    offset: \{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',block,re.M);rot=re.search(r'^    rotationY: ([^\n]+)',block,re.M)
  deleted=re.search(r'^    deleted: 1$',block,re.M);model=re.search(r'^    model: \{fileID: (?!0\})',block,re.M)
  edits[int(m[1])]=((float(off[1]),float(off[3])) if off else (0,0),math.radians(float(rot[1])) if rot else 0,bool(deleted),bool(model))
 for i in range(count):
  tx,tz,pos,size=struct.unpack_from('<iiii',buf,8+i*16)
  if (tx,tz) not in tiles:continue
  pos+=1089*4;n,=struct.unpack_from('<I',buf,pos);pos+=4+36*n
  n,=struct.unpack_from('<I',buf,pos);pos+=4
  for _ in range(n):cnt,=struct.unpack_from('<H',buf,pos+13);pos+=15+12*cnt
  n,=struct.unpack_from('<I',buf,pos);pos+=4
  for _ in range(n):
   ident,xx,_,zz,h,rc=struct.unpack_from('<qffffH',buf,pos);pos+=26;rings=[]
   off,angle,deleted,model=edits.get(ident,((0,0),0,False,False));ct,st=math.cos(angle),math.sin(angle)
   center=(xx+tx*1024+off[0],zz+tz*1024+off[1]);original=(xx+tx*1024,zz+tz*1024)
   for ri in range(rc):
    nc,=struct.unpack_from('<H',buf,pos);pos+=2;coords=list(struct.iter_unpack('<ff',buf[pos:pos+8*nc]));pos+=8*nc
    if ri==0 and len(coords)>2:
     rings.append([add(center,(x*ct+z*st,-x*st+z*ct)) for x,z in coords])
     if model:rings.append([add(original,v) for v in coords])
   nc,=struct.unpack_from('<H',buf,pos);pos+=2+24*nc
   if deleted:continue
   for ring in rings:
    box=(min(x for x,z in ring),min(z for x,z in ring),max(x for x,z in ring),max(z for x,z in ring));margin=4 if model else 2.5
    for k in gridcells(box[:2],box[2:],margin+1):buildings[k].append((box,ring,margin))
 return buildings

def clear_buildings(p,bg):
 for (x,z,xx,zz),ring,m in bg.get(key(p),[]):
  if not (x-m<=p[0]<=xx+m and z-m<=p[1]<=zz+m):continue
  if polygon(p,ring) or min(proj(p,a,b) for a,b in zip(ring,ring[1:]+ring[:1]))<m:return False
 return True

def chain(points):
 ls=[0.]
 for a,b in zip(points,points[1:]):ls.append(ls[-1]+math.dist(a,b))
 return ls

def at(points,ls,pos):
 i=min(len(ls)-1,max(1,bisect.bisect_right(ls,pos))); a,b=points[i-1:i+1];v=unit(a,b);return add(a,v,pos-ls[i-1]),v

def place(args):
 manifest=load(args.road);cover=load(args.coverage);route=load(args.route);krows=load(args.geometry/'kmc_roads_near.json');r=Spatial();rail=Spatial();fixed=Spatial();props=Spatial();protected=Spatial();roadsby={};profiles=manifest['sections'];pby={(str(s['id']),tuple(s['cell'])):s for s in profiles}
 for row in krows:
  tags={};k=(str(row['kmc_id']),tuple(row['cell']));s=pby.get(k);o={'width':s['width'] if s else row['width'],'id':k,'kind':row['kind'],'osm':row['osm_id']}; ps=[point3(v) for v in row['points']]
  for a,b in zip(ps,ps[1:]):r.add(a,b,o)
  if s and s['status']=='reused':
   for a,b in zip(ps,ps[1:]):protected.add(a,b,o,pad=20)
 for t in route['tracks']:
  for a,b in zip(t['points'],t['points'][1:]):rail.add(a,b,{})
 for rec in cover.get('nearbyStreetObjects',[]):
  p=rec['prop'];ps=[point3(x) for x in p.get('path',[])]
  if not ps and p.get('position'):ps=[point3(p['position'])]
  for a,b in zip(ps,ps[1:] or ps):
   fixed.add(a,b,{'kind':p['kind']},24)
 # New signage and stop platform: keep away from marker, shelter, crossing and pads.
 if args.scenery:
  for o in load(args.scenery)['objects']:
   p=point3(o['position']);m={'Shelter':6.0,'TramPlatform':4.5,'Curb':2.8,'Zebra':4.0}.get(o['kind'],2.3);props.add(p,p,{'m':m,'kind':o['kind']},20)
 if args.poles:
  poles=load(args.poles)
  if isinstance(poles,dict):
   poles=[p for s in poles['supports'] for p in s['poles']] if 'supports' in poles else poles.get('objects',[])
  for o in poles:
   if isinstance(o,list):p=point3(o) if len(o)==3 else tuple(o)
   elif 'position' in o:p=point3(o['position'])
   elif 'point' in o:p=point3(o['point']) if len(o['point'])==3 else tuple(o['point'])
   elif 'x' in o and 'z' in o:p=(o['x'],o['z'])
   else:continue
   props.add(p,p,{'m':3.5,'kind':'wire-pole'},25)
 bridge=load(args.geometry/'approach_heights.json');excluded_osm=set(bridge['core'])|{int(i) for i in bridge['rows']};bridge_spans=Spatial()
 for a in load(args.geometry/'bridge_validation.json'):
  for p,q in zip(a['probes'],a['probes'][1:]):
   if max(p[2],q[2])>0.5:bridge_spans.add(tuple(p[:2]),tuple(q[:2]),{},30)
 coords=[p for s in profiles if s['status']=='profile' for p in s['points']];tiles={(math.floor((p[0]+dx)/1024),math.floor((p[1]+dz)/1024)) for p in coords for dx in [-80,0,80] for dz in [-80,0,80]};bg=building_grid(args.repo,tiles)
 existing=Spatial();objects=[];metrics=collections.Counter();coverage=[]
 def reject(p,own):
  de=r.nearest(p,edge=True,filterfn=lambda o:o['kind']>0)
  if de<.45:return 'carriageway'
  if r.nearest(p,edge=True,filterfn=lambda o:o['kind']==0)<.24:return 'separate-footway'
  if r.nearest(p,edge=True,filterfn=lambda o:o['kind']>0 and o['id']!=own and o['osm']!=own_osm)<1.02:return 'intersection'
  if rail.nearest(p)<4.1:return 'tram-envelope'
  if bridge_spans.nearest(p)<11:return 'raised-rail-span'
  if protected.nearest(p,edge=True)<2.1:return 'authored-road'
  if fixed.nearest(p)<5:return 'existing-revision'
  if not clear_buildings(p,bg):return 'building-approach'
  for zone in cover['zones']:
   poly=zone['polygon']
   if polygon(p,poly) or min(proj(p,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))<2:return 'authored-zone'
  for a,bData,o in props.grid.get(key(p),[]):
   if proj(p,a,bData)<o['m']:return 'street-or-wire-prop'
  if existing.nearest(p)<13:return 'lamp-spacing'
  return None
 for s in sorted(profiles,key=lambda s:(s['name'],s['osmId'],s['id'],s['cell'])):
  if s['status']!='profile':continue
  own=(str(s['id']),tuple(s['cell']));own_osm=s['osmId'];ps=[tuple(p) for p in s['points']];dist=chain(ps);length=dist[-1];prof=s['profile'];half=s['width']*.5;ct=0
  if s['tags'].get('bridge') or own_osm in excluded_osm:
   metrics['existing-bridge-or-elevated-approach']+=1;coverage.append({'id':own[0],'cell':s['cell'],'count':0,'reason':'protected or non-walkable bridge approach'});continue
  if length<14:metrics['short-road-fragment']+=1;continue
  # Only exterior sidewalk, never lamp on the tram reservation side of a one-way carriageway.
  sides=[(1,prof['right'])] if prof['oneWay'] else [(1,prof['right']),(-1,prof['left'])]
  n=max(1,round(length/(40 if prof['oneWay'] or s['width']>=9 else 50)))
  step=length/n
  for sign,walk in sides:
   if walk<=0:continue
   phase=.5 if len(sides)==1 else .27 if sign==1 else .73
   for i in range(n):
    pos=step*(i+phase)
    for delta in [0,-5,5,-10,10,-15,15]:
     target=pos+delta
     if not 3.5<target<length-3.5:continue
     q,v=at(ps,dist,target);side=right(v);lip=.18 if prof['carriageway'] and prof['curbs'] else 0
     # Sit on the outside 0.26 m strip of sidewalk, preserving its full walkable line.
     for setback in [max(.65,walk+lip-.13),walk+lip+.32,walk+lip+.7,walk+lip+1.12]:
      p=add(q,side,sign*(half+setback));reason=reject(p,own)
      if reason:metrics[reason]+=1;continue
      # Native walkway strip lifts to .2 on boulevard and .055 otherwise; grass is ground plane.
      y=(.2 if prof['carriageway'] else .055) if setback<=walk+lip-.08 else 0
      obj={'id':uid(f'{own[0]}:{own[1]}:{sign}:{i}'),'kind':'RoadKit/Lamp','position':[round(p[0],3),round(y,3),round(p[1],3)],'yaw':round(math.degrees(math.atan2(v[0],v[1]))%360,4),'scale':1,'group':'Трамвай №10 · '+s['name'],'sourceRoad':own[0],'cell':list(own[1]),'osmId':own_osm,'side':'right' if sign==1 else 'left','station':round(target,2),'roadWidth':s['width'],'clearanceRoad':round(r.nearest(p,edge=True,filterfn=lambda o:o['kind']>0),3),'clearanceRail':round(rail.nearest(p),3)}
      if obj['id'] in GROUND_CORRECTIONS:
       obj['position'][1]=GROUND_CORRECTIONS[obj['id']];obj['heightSource']='Unity raycast: native sidewalk absent in junction gap'
      objects.append(obj);existing.add(p,p,obj,25);ct+=1;break
     else:continue
     break
    else:metrics['unresolved-slot']+=1
  coverage.append({'id':own[0],'cell':s['cell'],'name':s['name'],'count':ct,'lengthM':round(length,2)})
 assert len({o['id'] for o in objects})==len(objects)
 assert all(o['clearanceRoad']>=.449 and o['clearanceRail']>=4.099 for o in objects)
 return {'revision':uid('revision'),'source':'Existing native editable road profiles, local OSM geometry and protected author revisions. Statics only; shapes and spacing are inferred, not surveyed lamp positions.','objects':objects,'coverage':coverage,'rejects':dict(metrics),'count':len(objects),'minRoadClearance':min(o['clearanceRoad'] for o in objects),'minRailClearance':min(o['clearanceRail'] for o in objects),'minWirePoleClearance':round(min((proj(point3(o['position']),a,b) for o in objects for a,b,info in props.grid.get(key(point3(o['position'])),[]) if info['kind']=='wire-pole'),default=1e6),3)}

def write(m,out):
 rev=m['revision'];asset=out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True)
 q=lambda s:json.dumps(s,ensure_ascii=True);v=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
 ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · уличное освещение'),'  created: 639341010000000000','  changes:']
 for o in m['objects']:
  ident=o['id'];ls+=['  - id: '+ident,'    parents: []','    deleted: 0','    value:','      id: '+ident,'      finishes: []','      kind: RoadKit/Lamp','      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · освещение'),'      position: '+v(o['position']),'      stretch: {x: 1, y: 1, z: 1}','      tint: {r: 1, g: 1, b: 1, a: 1}','      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
 ls+=['  models: []'];asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+uid('meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
 return asset
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for k in ('repo','out'):a.add_argument('--'+k,type=Path,required=True)
 for k in ('road','coverage','route','geometry','scenery','poles','manifest','replay'):a.add_argument('--'+k,type=Path)
 n=a.parse_args()
 if n.replay:m=load(n.replay)
 else:
  if not all([n.road,n.coverage,n.route,n.geometry,n.manifest]):a.error('Supply --replay or full geometry, profile and coverage inputs')
  m=place(n);n.manifest.parent.mkdir(parents=True,exist_ok=True);n.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
 print(write(m,n.out));print(m['count'], m['minRoadClearance'],m['minRailClearance'],m['rejects'])
