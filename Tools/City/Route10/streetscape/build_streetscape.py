#!/usr/bin/env python3
"""Build a native, editable StreetRevision from public OSM stop/crossing anchors.
No networking or writes to project: outputs are restricted to a selected staging dir.
Python 3 standard library, units are Unity world metres X east, Z north.
"""
import argparse, collections, hashlib, json, math, re, struct, uuid
from pathlib import Path
C=60; INF=1e6
def load(p): return json.loads(p.read_text())
def dump(p,d): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def guid(key): return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/environment:'+str(key)).hex
def add(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t)
def unit(a,b):
 x=b[0]-a[0];z=b[1]-a[1];l=math.hypot(x,z) or 1;return (x/l,z/l)
def right(v):return (v[1],-v[0])
def yaw(v):return math.degrees(math.atan2(v[0],v[1]))%360
def key(p):return math.floor(p[0]/C),math.floor(p[1]/C)
def cells(a,b,pad):
 for x in range(math.floor((min(a[0],b[0])-pad)/C),math.floor((max(a[0],b[0])+pad)/C)+1):
  for z in range(math.floor((min(a[1],b[1])-pad)/C),math.floor((max(a[1],b[1])+pad)/C)+1):yield x,z
def project(p,a,b):
 v=unit(a,b);d=max(0,min(math.dist(a,b),(p[0]-a[0])*v[0]+(p[1]-a[1])*v[1]));q=add(a,v,d);return math.dist(p,q),q,v
class Index:
 def __init__(self):self.grid=collections.defaultdict(list)
 def put(self,a,b,data,pad=40):
  if a==b:return
  for k in cells(a,b,pad):self.grid[k].append((a,b,data))
 def hit(self,p,weighted=False,filterfn=None):
  result=(INF,p,(0.,1.),{})
  for a,b,o in self.grid.get(key(p),[]):
   if filterfn and not filterfn(o):continue
   d,q,v=project(p,a,b); d-=o.get('width',0)*.5 if weighted else 0
   if d<result[0]:result=(d,q,v,o)
  return result
def building_grid(repo,collected):
 # Strict local KMC loader; only load tiles touching this route, not neighbouring projects.
 buf=(repo/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes(); assert buf[:4]==b'KMC1'
 count=struct.unpack_from('<I',buf,4)[0];g=collections.defaultdict(list)
 for idx in range(count):
  tx,tz,pos,size=struct.unpack_from('<iiii',buf,8+16*idx)
  if (tx,tz) not in collected:continue
  pos+=1089*4;n,=struct.unpack_from('<I',buf,pos);pos+=4+36*n
  n,=struct.unpack_from('<I',buf,pos);pos+=4
  for j in range(n):
   cnt,=struct.unpack_from('<H',buf,pos+13);pos+=15+12*cnt
  n,=struct.unpack_from('<I',buf,pos);pos+=4
  for j in range(n):
   id,xx,_,zz,h,rc=struct.unpack_from('<qffffH',buf,pos);pos+=26;rings=[]
   for ri in range(rc):
    nc,=struct.unpack_from('<H',buf,pos);pos+=2
    pts=[(x+xx+tx*1024,z+zz+tz*1024) for x,z in struct.iter_unpack('<ff',buf[pos:pos+8*nc])];pos+=8*nc
    if len(pts)>2:rings.append(pts)
   nc,=struct.unpack_from('<H',buf,pos);pos+=2+24*nc
   if not rings:continue
   # Count courtyards as inside: conservative placement.
   ring=rings[0];xx=[q[0] for q in ring];zz=[q[1] for q in ring];box=min(xx),min(zz),max(xx),max(zz)
   for k in cells(box[:2],box[2:],1):g[k].append((box,ring))
 return g
def inside(p,grid):
 for (a,b,c,d),ring in grid.get(key(p),[]):
  if not (a-.2<=p[0]<=c+.2 and b-.2<=p[1]<=d+.2): continue
  hit=False;u=ring[-1]
  for v in ring:
   if ((u[1]>p[1])!=(v[1]>p[1])) and p[0]<(v[0]-u[0])*(p[1]-u[1])/(v[1]-u[1])+u[0]:hit=not hit
   u=v
  if hit:return True
 return False
def build(repo,route,roads,base,mapped,fixtures):
 rail=Index();rd=Index();auth=Index();segments={s['osmId']:s for s in roads['sections']};secs={(s['id'],tuple(s['cell'])):s for s in roads['sections']};raw={s['id']:s for s in mapped};stop_reports=[];objects=[];excluded=collections.Counter()
 for tr in route['tracks']:
  for a,b in zip(tr['points'],tr['points'][1:]):rail.put(a,b,{})
 for row in base:
  if row['kind']==0:continue
  osm=row['osm_id'];sc=secs.get((str(row['kmc_id']),tuple(row['cell'])),{});o={'width':sc.get('width',row['width']),'id':osm,'category':raw.get(osm,{}).get('highway',''),'oneway':raw.get(osm,{}).get('tags',{}).get('oneway')=='yes','name':raw.get(osm,{}).get('name',''),'bridge':raw.get(osm,{}).get('tags',{}).get('bridge')=='yes','profile':sc.get('profile',{}),'status':sc.get('status','base')};ps=[(x,z) for x,_,z in row['points']]
  for a,b in zip(ps,ps[1:]):
   rd.put(a,b,o)
   if row['kmc_id'] in {258312743936,1363121982464,101240769536,34903646208,365260446720,222115135488,258312744960,188397187072}:
    ts=station(((a[0]+b[0])*.5,(a[1]+b[1])*.5))
    if -682<ts<2094:auth.put(a,b,{},42)
 pf=route['projection']
 def world(el):return ((el['lon']-pf['lon0'])*pf['lonFactor'],(el['lat']-pf['lat0'])*pf['latFactor'])
 pts=[p for tr in route['tracks'] for p in tr['points']];tiles={(int(math.floor((p[0]+x)/1024)),int(math.floor((p[1]+z)/1024))) for p in pts for x in [-100,0,100] for z in [-100,0,100]};bg=building_grid(repo,tiles)
 def safe(p,roadmargin=.12,railmargin=1.83):return not inside(p,bg) and rd.hit(p,True)[0]>=roadmargin and rail.hit(p)[0]>=railmargin
 def emit(kind,p,y,ang,group,anchor,source,stretch=(1,1,1),remark='',stop=None):
  o={'id':guid(str(anchor)+':'+kind+':'+remark),'kind':kind,'position':[round(p[0],3),round(y,3),round(p[1],3)],'yaw':round(ang%360,4),'stretch':[round(n,5) for n in stretch],'group':group,'sourceId':anchor,'source':source,'detail':remark}
  if stop:o.update(stop=stop['name'],direction=stop['direction'])
  objects.append(o)
 def duplicate(kind,p,dist):return any(o['kind']==kind and math.hypot(o['position'][0]-p[0],o['position'][2]-p[1])<dist for o in objects)
 # The source contains stop_positions IN the track, not locations for destructive poles.
 # Try exact mapped platforms, then a short, collision-checked, right-hand offset.
 for original in route['stops']:
  s=dict(original)
  # Local sign uses the current name; retain older OSM stop labels for matching/provenance.
  if s['id'] in (3344140686,3344140687):s['name']='Школа №34'
  p=(s['x'],s['z']);pts=route['tracks'][s['direction']]['points'];i=s['trackIndex'];v=unit(pts[max(0,i-1)],pts[min(len(pts)-1,i+1)]);side=right(v);ang=yaw(v);name=s['name'];sid=s['id'];group='Трамвай №10 · '+name
  def record(status,**kwargs):stop_reports.append(dict(stopId=sid,name=name,osmName=s.get('osmName',original['name']),direction=s['direction'],anchor=p,status=status,**kwargs))
  t=station(p);owned=auth.hit(p)[0]<42
  if owned and ((280<=t<=443) or (1110<=t<=1232) or (1695<=t<=1815) or (-395<=t<=-240)):
   record('existing-authored-platform',station=round(t,1));continue
  if sid in (906027271,3338626360):
   # Both mapped stops are on the raised bridge, not the flat highway below. The native
   # support widens to 4.8 m outboard of each rail here. Y evaluated for each slab end.
   def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)
   def deck(pt):
    x,z=pt
    river=6.4*smooth((z+2385)/127)*smooth((-1540-z)/133) if -2150<x<-1540 else 0
    return .092+river+5.7*max(0.,math.sin(math.pi*max(0.,min(1.,(z+1642)/227))))**1.5
   cn=add(p,side,3.05)
   for j in range(4):
    a=add(cn,v,-7+j*3.5);b=add(a,v,3.5)
    dz=deck(b)-deck(a);pitch=-math.degrees(math.atan2(dz,3.5))
    roll=math.degrees(math.atan2(deck(add(a,side,.5))-deck(add(a,side,-.5)),1.0))
    emit('TramPlatform',a,deck(a)+.008,ang,group,sid,'Mapped elevated tram stop; matching native bridge grade',(1.16/.85,.71,math.hypot(3.5,dz)/5),'bridge-pad-'+str(j),s)
    objects[-1].update(tilt=round(pitch,4),roll=round(roll,4))
    a=add(a,side,.66);b=add(a,v,3.5);dz=deck(b)-deck(a)
    emit('Curb',a,deck(a)+.008,ang,group,sid,'Mapped elevated stop; grade-following curb',(1,1,math.hypot(3.5,dz)/2),'bridge-curb-'+str(j),s)
    objects[-1].update(tilt=round(-math.degrees(math.atan2(dz,3.5)),4),roll=round(roll,4))
   sg=add(add(cn,side,.16),v,5.9)
   emit('TramSign',sg,deck(sg)+.18,ang+180,group,sid,'Mapped elevated platform marker',remark='marker',stop=s)
   record('inferred-pad-on-native-flyover',offset=3.05);continue
  dedicated=not owned
  for fp in fixtures:
   if fp['tags'].get('public_transport')=='platform' and fp['tags'].get('tram')=='yes' and math.dist(world(fp),p)<30:
    f=world(fp);d=(f[0]-p[0])*side[0]+(f[1]-p[1])*side[1]
    if d>0 and safe(f):
     emit('TramSign',f,.08,ang+180,group,sid,'Mapped tram platform node '+str(fp['id']),remark='marker',stop=s);record('mapped-platform-marker',platformId=fp['id']);break
  else:
   placed=False
   # Paved platform only in genuinely free trackside strip; never across a motor lane.
   if dedicated:
    for side_d in (2.65,3.05,3.45):
     center=add(p,side,side_d);basep=add(center,v,-7)
     if not all(safe(add(add(center,side,b),v,l),.20,1.92) for b in (-.58,0,.58) for l in (-7,-3.5,0,3.5,7)):continue
     edge=add(basep,side,.66);sg=add(add(center,v,5.9),side,.19)
     if not safe(sg,.28,2.1) or not all(safe(add(edge,v,l),.14,1.90) for l in (0,3.5,7,10.5,14)):continue
     emit('TramPlatform',basep,.012,ang,group,sid,'OSM tram stop; footprint inferred from safe clearances',(1.16/.85,.71,14/5),'island',s)
     emit('Curb',edge,.012,ang,group,sid,'Outer edge of fitted boarding pad',(1,1,14/2),'outer-curb',s)
     emit('TramSign',sg,.183,ang+180,group,sid,'OSM stop position; right boarding side',remark='marker',stop=s)
     record('inferred-pad',offset=side_d);placed=True;break
   if placed:continue
   # Street-running stops and tight reservations: marker only, never block a lane.
   for delta in [0,-2.5,2.5,-5,5,-8,8]:
    for j in range(24,266,3):
     off=j/10.;q=add(add(p,side,off),v,delta)
     if not safe(q,.55,2.1) or (owned and off<6):continue
     emit('TramSign',q,.055,ang+180,group,sid,'OSM stop position; non-obstructing roadside marker',remark='marker',stop=s);record('marker-only',offset=round(off,2),along=delta);placed=True;break
    if placed:break
   if not placed:record('unresolved');continue
 for f in fixtures:
  if 'lat' not in f:continue
  t=f['tags'];p=world(f);sid=f['id'];kind=t.get('highway');d,q,v,o=rd.hit(p,False,lambda k:k['category'] not in ('service','track','steps','footway','path'))
  if not o or rail.hit(p)[0]>36:continue
  if auth.hit(p)[0]<42 or o['bridge']:excluded['authored/bridge feeds']+=1;continue
  ang=yaw(v);side=right(v);w=o['width'];half=w/2;group='Маршрут №10 · '+str(o.get('name') or 'остановки и переходы')
  def signed(flip,advance,depth):return add(add(q,side,flip*(half+depth)),v,advance)
  if kind=='bus_stop':
   if sid==3358473026:
    # Naberezhnaya's exact public platform is at the ground-level footway 1280746682
    # (3.01 m from its axis, 13.55 m from the raised primary road); projecting it
    # to the deck would put both bus fixtures above their actual site.
    foot=raw[1280746682]
    near=min((project(p,a,b) for pp in foot['parts'] for a,b in zip(pp,pp[1:])),key=lambda hit:hit[0])
    _,fq,fv=near;fs=right(fv);fa=yaw(fv);ff=1 if (p[0]-fq[0])*fs[0]+(p[1]-fq[1])*fs[1]>=0 else -1
    if safe(p,.35,1.9) and not duplicate('BusSign',p,12):
     emit('BusSign',p,.055,fa+(180 if ff==1 else 0),group,sid,'Mapped ground-level bus platform beside footway 1280746682',remark=t.get('name','bus'))
     cn=next((k for along in (-3.4,3.4,-5.5,5.5) for k in [add(p,fv,along)] if all(safe(add(add(k,fs,lat),fv,long),.17,1.85) for lat in (-.9,0,.9) for long in (-2.25,0,2.25))),None)
     if cn and not duplicate('Shelter',cn,7):emit('Shelter',cn,.06,fa-90*ff,group,sid,'OSM shelter=yes at ground-level mapped platform; approximate adjacent footprint',remark='shelter')
    continue
   if d>21:continue
   flip=1 if (p[0]-q[0])*side[0]+(p[1]-q[1])*side[1]>=0 else -1
   sg=next((k for depth in (.85,1.1,1.7,2.3,3.2) for k in [signed(flip,0,depth)] if safe(k,.35,1.9)),None)
   if sg and not duplicate('BusSign',sg,12):
    emit('BusSign',sg,.055,ang+(180 if flip==1 else 0),group,sid,'OSM highway=bus_stop + projected roadside offset',remark=t.get('name','bus'))
    if t.get('shelter')=='yes':
     center=next((cn for along in (-3.4,3.4,-5.5,5.5) for dep in (1.7,2,2.75) for cn in [signed(flip,along,dep)] if all(safe(add(add(cn,side,lat),v,long),.17,1.85) for lat in (-.9,0,.9) for long in (-2.25,0,2.25))),None)
     if center and not duplicate('Shelter',center,7):emit('Shelter',center,.06,ang-90*flip,group,sid,'OSM shelter=yes; approximate roadside footprint',remark='shelter')
   continue
  if kind not in ('crossing','traffic_signals') or d>2.65:continue
  if kind=='crossing' and t.get('crossing')!='unmarked' and t.get('crossing:markings') not in ('no','none') and not duplicate('Zebra',q,7):
   # Geometric reject for crossings on tram-only ways; do not draw across a railhead.
   if rail.hit(q)[0]>half+2 and not inside(q,bg):
    emit('Zebra',add(q,v,-1.7),.095,ang,group,sid,'OSM crossing; orientation and painted width fitted to carriageway',((w-.25)/8.62,1,.85),'crossing')
  sig=kind=='traffic_signals' or t.get('crossing')=='traffic_signals';mk='TrafficLight' if sig else 'CrossingSign'
  if t.get('crossing')=='unmarked' and not sig:continue
  for flip in ([1] if o['oneway'] else [1,-1]):
   qq=next((k for adv in (2,4,6.5,9,13,16) for depth in (.8,1.5,2.4) for k in [signed(flip,-flip*adv,depth)] if safe(k,.40,1.95)),None)
   if qq and not duplicate(mk,qq,11):
    emit(mk,qq,.055,ang+(180 if flip==1 else 0),group,sid,'OSM '+kind+'; oriented towards approaching traffic',remark='side-'+str(flip))
 assert len(set(o['id'] for o in objects))==len(objects)
 assert all(o['kind']=='Zebra' or not inside((o['position'][0],o['position'][2]),bg) for o in objects)
 return {'revision':guid('v1'), 'source':'OpenStreetMap contributors (ODbL), route relation 4581087 and corridor feature nodes. Sign models, placement offsets and platform form are inferred, not a street survey. No map tiles copied.', 'stops':stop_reports,'objects':objects,'skippedFeatures':dict(excluded),'counts':dict(collections.Counter(o['kind'] for o in objects))}
def station(p):return (p[0]-675.1151)*.452590+(p[1]-1394.116)*.891719
def yamlout(d,repo,out):
 q=lambda s:json.dumps(s,ensure_ascii=True);rev=d['revision'];asset=out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True);v=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
 ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · остановки и знаки'),'  created: 639341010000000000','  changes:']
 for o in d['objects']:
  id=o['id'];ls+=['  - id: '+id,'    parents: []','    deleted: 0','    value:','      id: '+id,'      finishes: []','      kind: R10_'+o['kind'],'      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · окружение'),'      position: '+v(o['position']),'      stretch: '+v(o['stretch']),'      tint: {r: 1, g: 1, b: 1, a: 1}','      tilt: '+str(o.get('tilt',0)), '      roll: '+str(o.get('roll',0)), '      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
 ls+=['  models:']
 for kind in sorted(d['counts']):
  pfl=repo/'Game/Assets/Resources/RoadKit'/f'{kind}.prefab';s=pfl.read_text();rootpref=next(re.search('m_GameObject: {fileID: (-?[0-9]+)}',body)[1] for body in re.split(r'^--- ',s,flags=re.M) if body.startswith('!u!4 ') and 'm_Father: {fileID: 0}' in body);gid=re.search(r'^guid: (\w+)',Path(str(pfl)+'.meta').read_text(),re.M)[1]
  ls+=['  - kind: R10_'+kind,'    title: '+q({'TramSign':'Знак трамвайной остановки','BusSign':'Знак автобусной остановки','Zebra':'Пешеходный переход','TrafficLight':'Светофор','Curb':'Бордюр платформы','TramPlatform':'Трамвайная платформа','CrossingSign':'Знак перехода','Shelter':'Павильон остановки'}[kind]),'    category: '+q('Маршрут №10'),'    tags: '+q('трамвай дорога остановки окружение'),'    model: {fileID: '+rootpref+', guid: '+gid+', type: 3}','    texture: {fileID: 0}']
 asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+guid('asset-meta')+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for k in ('repo','out'):a.add_argument('--'+k,type=Path,required=True)
 for k in ('route','geometry','roads','fixtures','manifest','replay'):a.add_argument('--'+k,type=Path)
 n=a.parse_args()
 if n.replay:
  yamlout(load(n.replay),n.repo,n.out);raise SystemExit(0)
 if not all([n.route,n.geometry,n.roads,n.fixtures,n.manifest]):a.error('Supply --replay or all original GIS inputs and --manifest.')
 d=build(n.repo,load(n.route),load(n.roads),load(n.geometry/'kmc_roads_near.json'),load(n.geometry/'roads_near.json'),load(n.fixtures)['elements']);dump(n.manifest,d);yamlout(d,n.repo,n.out);print(d['counts']);print(collections.Counter(s['status'] for s in d['stops']))
