#!/usr/bin/env python3
"""Preserve native IDs of the only fixtures needing alignment after paired-track refit."""
import argparse, json, math, sys, re, hashlib, collections, copy, uuid
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path);ap.add_argument('--repo',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--asset',type=Path);ap.add_argument('--deco',type=Path);ap.add_argument('--replay',type=Path);a=ap.parse_args()
if a.replay:result=json.load(open(a.replay))
else:
 d=a.work;sys.path.insert(0,str(d/'streetscape'));from build_streetscape import Index,right,add,load,project,unit,key,inside,building_grid
 before=d/'straight_rail/geometry/Game/Assets/Resources/Kemerovo/TramNetwork.asset'
 parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
 def ad3(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
 def bpoint(ps,t):
  s=1-t;return tuple(s*s*s*x+3*s*s*t*y+3*s*t*t*z+t*t*t*w for x,y,z,w in zip(*ps))
 def rails(asset):
  text=asset.read_text();nodes=[parse(l) for l in text.split('  edges:')[0].splitlines() if l.startswith('  - point: ')];idx=Index();rows={}
  for e,b in enumerate(re.split(r'^  - a: ',text.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]):
   def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
   if field('route')!='10':continue
   i=int(b.splitlines()[0]);j=int(field('b'));p=nodes[i];q=nodes[j];u=ad3(p,parse(field('from')));v=ad3(q,parse(field('to')));last=p;rows[e]=(p,u,v,q)
   N=max(2,math.ceil(math.dist(p,q)/.30))
   for j in range(1,N+1):
    w=bpoint(rows[e],j/N);idx.put((last[0],last[2]),(w[0],w[2]),{'edge':e,'lo':(j-1)/N,'hi':j/N,'a':(last[0],last[2]),'b':(w[0],w[2])},18);last=w
  return idx,rows
 old,oldc=rails(before);new,newc=rails(a.asset);deco=Index()
 dd=load(a.deco)
 for ps in ([[(p['p']['x'],p['p']['z']) for p in section['points']] for section in dd['sections']] if isinstance(dd,dict) else [dd]):
  for u,v in zip(ps,ps[1:]):deco.put(u,v,{},18)
 def railMargin(p):return min(new.hit(p)[0],deco.hit(p)[0])
 # Current authored AND native road widths; never choose a location in the carriageway.
 base=load(d/'geometry/kmc_roads_near.json');road=load(d/'road/road_manifest.json');ref=load(d/'road_refinement/manifest.json');secs={(s['id'],tuple(s['cell'])):s for s in road['sections']};upd={(s['id'],tuple(s['cell'])):s for s in ref['sections']};rd=Index();feet=Index()
 for row in base:
  k=(str(row['kmc_id']),tuple(row['cell']));o=secs.get(k,{});u=upd.get(k,{});ps=u.get('points',[(x,z)for x,_,z in row['points']]);meta={'width':u.get('width',o.get('width',row['width'])),'id':row['osm_id']}
  for x,y in zip(ps,ps[1:]):(feet if row['kind']==0 else rd).put(x,y,meta)
 m=load(d/'streetscape/manifest.json');vis={o['id']:o for o in m['objects']};head={o['id']:m['revision'] for o in m['objects']}
 for n in ['road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json','platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json','decorative_rail/streetscape/delivery/Tools/City/Route10/streetscape/fixture_relocations.json','smooth_rail/walkways/delivery/Tools/City/Route10/streetscape/rounded_junction_signals.json']:
  doc=load(d/n)
  for c in doc['changes']:vis[c['object']['id']]=c['object'];head[c['object']['id']]=doc['revision']
 def xz(o):return o['position'][0],o['position'][2]
 def dot(a,b):return a[0]*b[0]+a[1]*b[1]
 def sub(a,b):return a[0]-b[0],a[1]-b[1]
 def direction(o):h=math.radians(o['yaw']);return math.sin(h),math.cos(h)
 def dims(o):
  k=o['kind'];sx,_,sz=o.get('stretch',(1,1,1))
  if k=='TramPlatform': return -.425*sx,.425*sx,0,5*sz
  if k=='AccessWalk':return -1.6*sx,1.6*sx,0,5*sz
  if k=='Curb':return -.09*sx,.09*sx,0,2*sz
  if k=='Shelter':return -2.25,2.25,-.85,.85
  if k=='Zebra':return -4.31*sx,4.31*sx,0,4*sz
  if k=='TrafficLight':return -.15,.15,-.13,.13
  return -.35,.35,-.1,.1
 def samples(o,point=None):
  p=xz(o) if point is None else point;v=direction(o);s=right(v);l,h,u,w=dims(o)
  for i in range(math.ceil((h-l)/.25)+1):
   for j in range(math.ceil((w-u)/.25)+1):yield add(add(p,s,l+(h-l)*i/max(1,math.ceil((h-l)/.25))),v,u+(w-u)*j/max(1,math.ceil((w-u)/.25)))
 def boxdist(p,o):
  v=direction(o);s=right(v);rel=sub(p,xz(o));x=dot(rel,s);z=dot(rel,v);l,h,u,w=dims(o)
  return math.hypot(max(l-x,x-h,0),max(u-z,z-w,0))
 def paired(p):
  dist,pt,v,m=old.hit(p);t=m['lo']+(m['hi']-m['lo'])*math.dist(m['a'],pt)/math.dist(m['a'],m['b']);q=bpoint(newc[m['edge']],t);return pt,(q[0],q[2])
 def clearance(o):return min(railMargin(p) for p in samples(o)),min(rd.hit(p,True)[0]for p in samples(o))
 changes=[];report=[]
 def update(o,q,why,elevated=False):
  rr,dr=clearance(q);report.append(dict(id=o['id'],kind=o['kind'],sourceId=o['sourceId'],before=o['position'],after=q['position'],oldYaw=o['yaw'],newYaw=q['yaw'],oldTilt=o.get('tilt',0),newTilt=q.get('tilt',0),oldRoll=o.get('roll',0),newRoll=q.get('roll',0),railClearance=round(rr,4),roadClearance=None if elevated else round(dr,4),reason=why));assert rr>=1.8 and (elevated or dr>=.20),(o,rr,dr);q['source']=o['source']+'; aligned after common paired geometry';changes.append(dict(object=q,parents=[head[o['id']]]));vis[o['id']]=q
 boarding=[]
 for sid in (3286618230,3170777598):
  # Кузбасскомплект source 3286618230: one rigid module plus same sign/curb.
  group=[o for o in vis.values()if o.get('sourceId')==sid];platform=next(o for o in group if o['kind']=='TramPlatform');F=direction(platform);start=xz(platform);stop=add(start,F,14);center=add(start,F,7)
  A,B=paired(start);C,D=paired(stop);M,N=paired(center);u=unit(A,C);v=unit(B,D)
  theta=math.atan2(u[0]*v[1]-u[1]*v[0],dot(u,v));ct,st=math.cos(theta),math.sin(theta)
  def rot(p):return p[0]*ct-p[1]*st,p[0]*st+p[1]*ct
  # preserve original lateral and longitudinal offset from nearest centreline;
  # centre midpoint of corresponding exact sample curves, not arbitrary 4m shift.
  translated=add(N,rot(sub(center,M)),1)
  print('platform shift',sub(translated,center),'yaw adjustment',-math.degrees(theta))
  def inner(o,idx):
   p=xz(o);f=direction(o);s=right(f);l,h,u,w=dims(o)
   sides=[[(idx.hit(add(add(p,s,lat),f,u+(w-u)*j/28))[0])for j in range(29)]for lat in (l,h)];return min(sides,key=lambda a:sum(a)/len(a))
  orig=inner(platform,old)
  # If nearest sample correspondence changed tiny local curvature, test lateral
  # offsets around the rigid target; minimize boarding-gap change with safe edges.
  choices=[]
  for shift in range(-10,11):
   t=add(translated,right(v),shift*.025)
   objects=[]
   for o in group:
    q=copy.deepcopy(o);p=add(t,rot(sub(xz(o),center)),1);q['position']=[round(p[0],3),o['position'][1],round(p[1],3)];q['yaw']=round((o['yaw']-math.degrees(theta))%360,4);objects.append((o,q))
   newpad=next(q for _,q in objects if q['kind']=='TramPlatform');vals=inner(newpad,new)
   if any(clearance(q)[0]<1.80 or clearance(q)[1]<.30 for _,q in objects):continue
   score=max(abs(x-y)for x,y in zip(orig,vals))+.1*abs(shift*.025)
   choices.append((score,shift,objects,vals))
  if not choices:raise RuntimeError('No safe common platform fit')
  score,shift,objects,vals=min(choices,key=lambda q:q[0]);print('board edge',min(orig),max(orig),'->',min(vals),max(vals),'max change',max(abs(x-y)for x,y in zip(orig,vals)))
  for o,q in objects:
   if math.dist(xz(o),xz(q))>.015 or abs(o['yaw']-q['yaw'])>.1:update(o,q,'same rigid boarding group')
  boarding.append(dict(sourceId=sid,before=[min(orig),max(orig)],after=[min(vals),max(vals)],maxGapChange=max(abs(x-y)for x,y in zip(orig,vals)),shift=list(sub(translated,center))))
 # One previous roadside sign is now too close to the moving pair on Logovoe.
 o=vis['106655732d26580ea277d5b0822dfe14'];p=xz(o);owner=rd.hit(p)[3]['id'];src=rd.hit(p,False,lambda k:k['id']==owner);oldside=dot(sub(p,src[1]),right(src[2]));bg=building_grid(a.repo,{(-2,-2),(-2,-1)})
 lamps={o['id']:o['position'] for o in load(d/'lighting/manifest.json')['objects']}
 for repl in load(d/'decorative_rail/road/lamp_relocations.json')['relocations']:lamps[repl['id']]=repl['after']
 posts=[(v[0],v[2])for v in lamps.values() if math.dist(p,(v[0],v[2]))<25]
 wires=d/'straight_rail/wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json'
 if not wires.exists():wires=d/'decorative_rail/wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json'
 for tile in load(wires)['tiles']:
  for support in tile['supports']:
   for side in ('left','right'):
    q=support.get(side)
    if q and math.dist(p,(q['x'],q['z']))<25:posts.append((q['x'],q['z']))
 nearby=[w for w in vis.values() if w['id']!=o['id'] and math.dist(p,xz(w))<25]
 choices=[]
 for ir in range(1,101):
  radius=ir*.15
  for j in range(72):
   th=j*math.pi/36;c=(p[0]+radius*math.sin(th),p[1]+radius*math.cos(th));rr=railMargin(c);rm=rd.hit(c,True)[0];src=rd.hit(c,False,lambda k:k['id']==owner);side=dot(sub(c,src[1]),right(src[2]));
   if oldside*side<=0 or rr<2.35 or rm<.5 or inside(c,bg) or src[0]-src[3]['width']/2>4.5:continue
   if any(boxdist(c,w)<.65 for w in nearby) or any(math.dist(c,q)<1.25 for q in posts):continue
   q=copy.deepcopy(o);q['position']=[round(c[0],3),0.0,round(c[1],3)];rmin,dmin=clearance(q)
   if rmin<2.10 or dmin<.35:continue
   choices.append((radius+.10*abs(rm-.9),radius,c,q,rmin,dmin))
  if choices and radius>min(choices,key=lambda v:v[0])[0]+.30:break
 if not choices:raise RuntimeError('No safe sign location')
 _,radius,c,q,rmin,dmin=min(choices,key=lambda v:v[0]);print('Bus sign moved',radius,c,'clearances',rmin,dmin);update(o,q,'keep source carriageway side, grounded outside rail gauge')
 # The final released Кузбасскомплект section also approaches an existing
 # traffic signal. Keep its original source road side and yaw; move only
 # the smallest distance out of the rail sweep and all car asphalt.
 o=vis['7c95a9f937935b9797de841ba7a3bc0e'];p=xz(o);src0=rd.hit(p);owner=src0[3]['id'];oldside=dot(sub(p,src0[1]),right(src0[2]));bg=building_grid(a.repo,{(-3,-3),(-3,-4)})
 localposts=[(v[0],v[2])for v in lamps.values()if math.dist(p,(v[0],v[2]))<25]
 for tile in load(wires)['tiles']:
  for support in tile['supports']:
   for side in ('left','right'):
    w=support.get(side)
    if w and math.dist(p,(w['x'],w['z']))<25:localposts.append((w['x'],w['z']))
 nearby=[w for w in vis.values()if w['id']!=o['id']and math.dist(p,xz(w))<25];opts=[]
 for n in range(1,81):
  radius=n*.15
  for j in range(72):
   th=j*math.pi/36;c=(p[0]+radius*math.sin(th),p[1]+radius*math.cos(th));rr=railMargin(c);rm=rd.hit(c,True)[0];src=rd.hit(c,False,lambda k:k['id']==owner);side=dot(sub(c,src[1]),right(src[2]));
   if oldside*side<=0 or rr<2.30 or rm<.5 or inside(c,bg) or src[0]-src[3]['width']/2>5:continue
   if any(boxdist(c,w)<.65 for w in nearby)or any(math.dist(c,w)<1.25 for w in localposts):continue
   q=copy.deepcopy(o);q['position']=[round(c[0],3),.055,round(c[1],3)];rmin,dmin=clearance(q)
   if rmin<2.05 or dmin<.35:continue
   opts.append((radius+.1*abs(rm-.9),radius,c,q,rmin,dmin))
  if opts and radius>min(opts,key=lambda v:v[0])[0]+.30:break
 if not opts:raise RuntimeError('No safe traffic signal fit')
 _,radius,c,q,rmin,dmin=min(opts,key=lambda v:v[0]);print('TrafficLight move',radius,c,'clearances',rmin,dmin);update(o,q,'same source road side, outside new rail and car asphalt')
 # Two flyover stops: preserve all four joined modules per direction as one
 # continuous outboard line, refit their real tangent chords on the new pair.
 # River approach is now flat; each slab and curb follows the actual deck F(z).
 def deck(z):return .092+5.7*max(0.,math.sin(math.pi*max(0.,min(1.,(z+1642)/227))))**1.5
 bridge=[]
 for sid in (906027271,3338626360):
  group=[o for o in vis.values()if o.get('sourceId')==sid];pads=sorted([o for o in group if o['kind']=='TramPlatform'],key=lambda o:o['detail']);assert len(pads)==4
  end=pads[-1];length=end['stretch'][2]*5*math.cos(math.radians(end.get('tilt',0)));oldends=[xz(o)for o in pads]+[add(xz(end),direction(end),length)]
  centers=[]
  for p in oldends:
   oldpt,newpt=paired(p);dv=new.hit(newpt)[2];S=right(dv)
   if dot(S,sub(p,oldpt))<0:S=(-S[0],-S[1])
   centers.append(add(newpt,S,3.00))
  revised=[]
  for j,pad in enumerate(pads):
   aa,bb=centers[j:j+2];f=unit(aa,bb);r=right(f);assert dot(r,sub(aa,new.hit(aa)[1]))>0,'wrong boarding side'
   def align(o,a,b,yoff,denom):
    f=unit(a,b);r=right(f);dist=math.dist(a,b);dy=deck(b[1])-deck(a[1]);q=copy.deepcopy(o);q['position']=[round(a[0],3),round(deck(a[1])+yoff,3),round(a[1],3)];q['yaw']=round(math.degrees(math.atan2(f[0],f[1]))%360,4);q['tilt']=round(-math.degrees(math.atan2(dy,dist)),4);q['roll']=round(math.degrees(math.atan2(deck(a[1]+r[1]*.5)-deck(a[1]-r[1]*.5),1)),4);q['stretch'][2]=round(math.hypot(dist,dy)/denom,5);return q
   pp=align(pad,aa,bb,.008,5);curb=next(o for o in group if o['detail']=='bridge-curb-'+str(j));cc=align(curb,add(aa,r,.66),add(bb,r,.66),.008,2);revised.extend([(pad,pp),(curb,cc)])
  sg=next(o for o in group if o['kind']=='TramSign');aa,bb=centers[-2:];f=unit(aa,bb);r=right(f);pp=add(add(bb,f,-1.1),r,.16);ss=copy.deepcopy(sg);ss['position']=[round(pp[0],3),round(deck(pp[1])+.18,3),round(pp[1],3)];ss['yaw']=round((math.degrees(math.atan2(f[0],f[1]))+180)%360,4);revised.append((sg,ss))
  # The actual deck is enlarged to 4.8 m outboard of the new route axis.
  # No object may enter the swept vehicle envelope or hang outside this deck.
  mind=min(min(railMargin(p)for p in samples(q))for _,q in revised);maxd=max(max(new.hit(p)[0]for p in samples(q))for _,q in revised)
  assert mind>=1.97 and maxd<3.86,(sid,mind,maxd)
  for o,q in revised:update(o,q,'continuous outboard modules aligned to lowered gallery and exact paired track',elevated=True)
  bridge.append(dict(sourceId=sid,modules=len(pads),nearTrackM=mind,maxOuterM=maxd,deckMarginM=4.8-maxd,centers=centers))
 result=dict(revision=uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/paired-fixture-align-v1').hex,railSHA256=hashlib.sha256(a.asset.read_bytes()).hexdigest(),source='Paired track fit; preserve two linked boarding groups plus one sign; follow new bridge elevation for both platform groups.',relocations=report,changes=changes,boardingGroups=boarding,bridgeGroups=bridge)
rev=result['revision'];q=lambda s:json.dumps(s,ensure_ascii=True);V=lambda p:'{x: %s, y: %s, z: %s}'%tuple(p)
ls=['%YAML 1.1','%TAG !u! tag:unity3d.com,2011:','--- !u!114 &11400000','MonoBehaviour:','  m_ObjectHideFlags: 0','  m_CorrespondingSourceObject: {fileID: 0}','  m_PrefabInstance: {fileID: 0}','  m_PrefabAsset: {fileID: 0}','  m_GameObject: {fileID: 0}','  m_Enabled: 1','  m_EditorHideFlags: 0','  m_Script: {fileID: 11500000, guid: a59e344ebe01a4d97b4f406589a76b25, type: 3}','  m_Name: '+rev,'  m_EditorClassIdentifier: Assembly-CSharp::Panos.City.StreetRevision','  author: '+q('Маршрут №10 · остановка и знак после выравнивания путей'),'  created: 639341010000000005','  changes:']
for row in result['changes']:
 o=row['object'];ls+=['  - id: '+o['id'],'    parents:\n    - '+row['parents'][0],'    deleted: 0','    value:','      id: '+o['id'],'      finishes: []','      kind: R10_'+o['kind'],'      group: '+q(o['group']),'      layer: '+q('Трамвай №10 · окружение'),'      position: '+V(o['position']),'      stretch: '+V(o['stretch']),'      tint: {r: 1, g: 1, b: 1, a: 1}','      tilt: '+str(o.get('tilt',0)),'      roll: '+str(o.get('roll',0)),'      yaw: '+str(o['yaw']),'      scale: 1','      locked: 0']
ls+=['  models: []'];asset=a.out/'Game/Assets/Resources/StreetHistory'/f'{rev}.asset';asset.parent.mkdir(parents=True,exist_ok=True);asset.write_text('\n'.join(ls)+'\n');Path(str(asset)+'.meta').write_text('fileFormatVersion: 2\nguid: '+uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/paired-fixture-align-v1-meta').hex+'\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 11400000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n');dst=a.out/'Tools/City/Route10/streetscape/paired_fixture_relocations.json';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['relocations']);print(asset)
