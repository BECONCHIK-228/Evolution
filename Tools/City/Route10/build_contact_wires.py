#!/usr/bin/env python3
"""Build a streamed contact-line survey from the existing Route 10 rail graph.
The input route and road centerlines are ODbL OpenStreetMap data. Infrastructure
dimensions/positions are visual game approximations, not an electrical model.
Writes only to given staging directory.
Invocation: python build_contact_wires.py REPO WORK_DIR OUTPUT_DIR
"""
import sys,json,math,collections,itertools,bisect,struct,re,pathlib,uuid,hashlib
from pathlib import Path
repo,R,out=map(Path,sys.argv[1:])
script=out/'Game/Assets/Scripts';asset=out/'Game/Assets/Resources/Kemerovo';asset.mkdir(parents=True,exist_ok=True)
read=lambda p: json.loads(p.read_text())
source=repo/'Tools/City/Route10/source'
def choose(*options):
 for p in options:
  if p.exists():return p
 raise FileNotFoundError(str(options))
plan=read(choose(R/'rail/Game/Assets/Editor/Route10Data/Route10RailPlan.json',repo/'Game/Assets/Editor/Route10Data/Route10RailPlan.json'))
legacy=read(choose(R/'coverage/rail_axes.json',source/'rail_axes.json'))
rdplan=read(choose(R/'road/road_manifest.json',source/'road_manifest.json',repo/'Tools/City/Route10/road_manifest.json',repo/'Tools/City/Route10/roads/road_manifest.json'))
raw=read(choose(R/'geometry/roads_near.json',source/'roads_near.json'))
raw={r['id']:r for r in raw}
sections={(s['id'],tuple(s['cell'])):s for s in rdplan['sections']}
route=read(choose(R/'route.json',source/'route.json'))
cellsize=32
def add(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(a,b):
 v=sub(b,a);L=math.dist(a,b);return tuple(x/max(L,1e-8) for x in v)
def cross(v,w):return v[0]*w[1]-v[1]*w[0]
def perp(v):return (v[1],-v[0])
def dot(a,b):return sum(u*v for u,v in zip(a,b))
def basecell(p):return (math.floor(p[0]/1024),math.floor(p[1]/1024))
def key(p):return (math.floor(p[0]/cellsize),math.floor(p[1]/cellsize))
def boxes(a,b,pad):
 for x in range(math.floor((min(a[0],b[0])-pad)/cellsize),math.floor((max(a[0],b[0])+pad)/cellsize)+1):
  for z in range(math.floor((min(a[1],b[1])-pad)/cellsize),math.floor((max(a[1],b[1])+pad)/cellsize)+1):yield x,z
def project(q,a,b):
 v=sub(b,a);d=dot(v,v);t=min(1,max(0,dot(sub(q,a),v)/max(d,1e-8)));p=add(a,v,t);return math.dist(p,q),p,t
class Grid:
 def __init__(self):self.g=collections.defaultdict(list)
 def put(self,a,b,o,pad=30):
  for k in boxes(a,b,pad):self.g[k].append((a,b,o))
 def hit(self,p,filter=lambda o:True,weighted=False):
  ans=(1e6,p,0,None)
  for a,b,o in self.g.get(key(p),[]):
   if not filter(o):continue
   d,q,t=project(p,a,b)
   if weighted:d-=o.get('width',0)*.5
   if d<ans[0]:ans=(d,q,t,o)
  return ans
roads=Grid()
for r in read(choose(R/'geometry/kmc_roads_near.json',source/'kmc_roads_near.json')):
 dec=sections.get((str(r['kmc_id']),tuple(r['cell'])),{});width=dec.get('width',r['width']);ps=[(x,z) for x,_,z in r['points']]
 tags=raw.get(r['osm_id'],{});kind=tags.get('highway','')
 if kind in ('footway','path','pedestrian','steps','cycleway') or r['kind']==0:continue
 for a,b in zip(ps,ps[1:]):roads.put(a,b,dict(width=width,road=r['kmc_id']),45)
# KMC houses around route; extract geometric footprint, not just bounding boxes.
pts=[tuple(float(e['p'][k]) for k in ('x','y','z')) for e in plan['points']]
tiles={basecell((p[0]+x,p[2]+z)) for p in pts for x in (-50,0,50) for z in (-50,0,50)}
buildings=collections.defaultdict(list)
buf=(repo/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes()
count,=struct.unpack_from('<I',buf,4)
for i in range(count):
 tx,tz,pos,size=struct.unpack_from('<iiii',buf,8+i*16)
 if (tx,tz) not in tiles:continue
 pos+=1089*4;n,=struct.unpack_from('<I',buf,pos);pos+=4+36*n
 n,=struct.unpack_from('<I',buf,pos);pos+=4
 for j in range(n):
  l,=struct.unpack_from('<H',buf,pos+13);pos+=15+12*l
 n,=struct.unpack_from('<I',buf,pos);pos+=4
 for j in range(n):
  id,x,_,z,h,nr=struct.unpack_from('<qffffH',buf,pos);pos+=26
  for k in range(nr):
   cnt,=struct.unpack_from('<H',buf,pos);pos+=2
   poly=[(a+x+tx*1024,b+z+tz*1024) for a,b in struct.iter_unpack('<ff',buf[pos:pos+8*cnt])];pos+=8*cnt
   if k==0 and len(poly)>2:
    box=(min(x for x,z in poly),min(z for x,z in poly),max(x for x,z in poly),max(z for x,z in poly))
    for k in boxes(box[:2],box[2:],1.1):buildings[k].append((box,poly))
  cnt,=struct.unpack_from('<H',buf,pos);pos+=2+24*cnt
def clear_building(p):
 for box,poly in buildings.get(key(p),[]):
  x,z=p
  if not (box[0]-.9<=x<=box[2]+.9 and box[1]-.9<=z<=box[3]+.9):continue
  inside=False
  for a,b in zip(poly,poly[1:]+poly[:1]):
   if project(p,a,b)[0]<.9:return False
   if (a[1]>z)!=(b[1]>z):
    if x < a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]):inside=not inside
  if inside:return False
 return True
# Exact actual authored network, use its bounded Bezier controls, not OSM chords.
assetpath=choose(R/'rail/Game/Assets/Resources/Kemerovo/TramNetwork.asset',repo/'Game/Assets/Resources/Kemerovo/TramNetwork.asset')
yaml=assetpath.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
nodes=[parse(l) for l in yaml.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
edges=[]
for b in re.split(r'^  - a: ',yaml.split('  edges:')[1],flags=re.M)[1:]:
 def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
 if field('route')!='10':continue
 i=int(b.splitlines()[0]);j=int(field('b'));a=nodes[i];c=nodes[j];u=add(a,parse(field('from')));v=add(c,parse(field('to')));edges.append((a,u,v,c,int(field('authoredStage'))))
assert len(edges)==len(pts),(len(edges),len(pts))
def curve(e,t):
 a,b,c,d,st=e;u=1-t
 return tuple(u*u*u*x+3*u*u*t*y+3*u*t*t*z+t*t*t*w for x,y,z,w in zip(a,b,c,d))
stagecut=plan['direction2']
# Dense actual 3D centreline, exact endpoints, paths up to 2m. World y is rail base.
paths=[]
for lo,hi in ((0,stagecut),(stagecut,len(edges))):
 ss=[];c=0
 for ei in range(lo,hi):
  e=edges[ei];n=max(1,math.ceil(math.dist(e[0],e[3])/2.0))
  for j in range(n):
   q=curve(e,j/n)
   if ss:c+=math.dist(q,ss[-1]['p'])
   ss.append(dict(p=q,s=c,stage=e[4]))
 e=edges[hi-1];q=e[3];c+=math.dist(q,ss[-1]['p']);ss.append(dict(p=q,s=c,stage=e[4]))
 paths.append(ss)
def xz(p):return (p[0],p[2])
def V(p):return dict(x=round(p[0],4),y=round(p[1],4),z=round(p[2],4))
rails=Grid()
for i,ps in enumerate(paths):
 for a,b in zip(ps,ps[1:]):rails.put(xz(a['p']),xz(b['p']),dict(direction=i,a=a['p'],b=b['p'],s=a['s'],t=b['s']),28)
oldrails=Grid()
for line in legacy['logovoeRails']:
 d=line['direction'];ps=line['rows']
 for a,b in zip(ps,ps[1:]):oldrails.put(a['xz'],b['xz'],dict(direction=d),4)
# 0 new; 1 Raduga north (base detail span); 2 Logovoe real lines only;
# 3/4/5 friend RDS4 stage. Longitudinal existing routes remain unchanged.
def northst(p):return (p[0]-675.1151)*.452590+(p[2]-1394.116)*.891719
# Station projection turns back after Nartova: it may again become <2088 west of it.
# Resolve the connected north corridor in route ORDER, not a broad bounding rectangle.
limits=[]
for i,ps in enumerate(paths):
 crossings=[]
 for a,b in zip(ps,ps[1:]):
  na,nb=northst(a['p']),northst(b['p'])
  if (na<2088)!=(nb<2088):
   t=(2088-na)/(nb-na); crossings.append(a['s']+(b['s']-a['s'])*t)
 limits.append(min(crossings) if i==0 else max(crossings))
def old(p,i,stage,s):
 if stage:return stage+2
 st=northst(p)
 if 0<=st<=2088.5 and (s<=limits[i]+.5 if i==0 else s>=limits[i]-.5):
  return 1 if st<=230 else 6 if st<=560 else 7 if st<=1450 else 8
 if oldrails.hit(xz(p),lambda o:o['direction']==i)[0]<1.4 and p[1]<.5:return 2
 return 0
# Old wire height 5.8 m from city ground plane. Import's bridges raise it along the deck.
def contact(p):return (p[0],p[1]+5.70,p[2])
def ikey(t):return t[0]*100+t[1] # grouping only
data=collections.defaultdict(lambda:dict(lines=[],supports=[]))
def chunk(p):return data[basecell(xz(p))]
# Keep exact tile cuts to avoid popping from adjacent unloaded tile.
def piece(a,b,k):
 cuts={0.,1.}
 for ax in (0,2):
  if abs(b[ax]-a[ax])<1e-6:continue
  for j in range(math.floor(min(a[ax],b[ax])/1024)+1,math.ceil(max(a[ax],b[ax])/1024)):
   t=(j*1024-a[ax])/(b[ax]-a[ax])
   if 0<t<1:cuts.add(t)
 for t,u in zip(sorted(cuts),sorted(cuts)[1:]):
  p=add(a,sub(b,a),t);q=add(a,sub(b,a),u);m=add(p,sub(q,p),.5)
  chunk(m)['lines'].append(dict(a=V(p),b=V(q),legacy=k))
for i,ps in enumerate(paths):
 for a,b in zip(ps,ps[1:]):
  m=add(a['p'],sub(b['p'],a['p']),.5);mode=old(m,i,a['stage'],(a['s']+b['s'])*.5)
  piece(contact(a['p']),contact(b['p']),mode)
# Coordinated poles, no roadway intrusion. Use BOTH tracks from one paired cross-span.
stoppts=[(s['x'],s['z']) for s in route['stops']]
from collections import Counter
polegrid=Grid();supports=[];skips=Counter()
def roadclear(q):return roads.hit(q,weighted=True)[0]>=1.0 and clear_building(q) and rails.hit(q)[0]>=2.0 and polegrid.hit(q)[0]>=3.0
def nearest_on_track(p,d):
 h=rails.hit(p,lambda o:o['direction']==d);_,_,t,o=h;return h if o is None else (h[0],add(o['a'],sub(o['b'],o['a']),t),o['s']+(o['t']-o['s'])*t,o)
covered=collections.defaultdict(list)
def sample(ps,s):
 i=min(len(ps)-2,max(0,bisect.bisect_right([v['s'] for v in ps],s)-1));a,b=ps[i:i+2];t=(s-a['s'])/max(.001,b['s']-a['s'])
 return add(a['p'],sub(b['p'],a['p']),t),unit(xz(a['p']),xz(b['p'])),a['stage']
def record_support(s,di,p,partner,P1,P2,style,legacy):
 # Each socket y is based on actual rail rise. On a bank the post starts at ground, on a bridge it begins at deck height.
 y=p[1]-.05 if style==1 else 0
 H=max(contact(p)[1],contact(partner)[1] if partner else 0)+.48
 cols=[(t[0],y,t[1]) for t in (P1,P2) if t]
 ob=dict(left=V(cols[0]),right=V(cols[-1]),pair=len(cols)==2,arm=V(contact(p)),arm2=V(contact(partner)) if partner else V(contact(p)),twotrack=bool(partner),top=round(H,4),legacy=legacy,bridge=style==1)
 m=tuple(sum(v[j] for v in cols)/len(cols) for j in range(3));chunk(m)['supports'].append(ob)
 supports.append(dict(direction=di,s=round(s,3),poles=[list(v) for v in cols],track=[list(p),list(partner)] if partner else [list(p)],bridge=style==1,legacy=legacy))
 covered[di].append(s)
 if partner:
  h=nearest_on_track(xz(partner),1-di);covered[1-di].append(h[2])
 for q in cols:polegrid.put(xz(q),add(xz(q),(.0001,.0001)),{},4)
def try_support(di,s,p,v,stage):
 if any(abs(s-q)<20 for q in covered[di]):return True
 mode=old(p,di,stage,s) # fallback support is masked by existing details at runtime
 if any(math.dist(xz(p),q)<10 for q in stoppts):return False
 dist,other,_,o=nearest_on_track(xz(p),1-di);partner=None
 if o and 1.5<dist<9 and abs(dot(v,unit(xz(o['a']),xz(o['b']))))>.88:partner=other
 # Bridge geometry supports rails only in a narrow deck. A small outside bracketed upright
 # lies inside the slab and beyond the side of the tram body, rather than in river or lower road.
 if p[1]>.6 and (-2252<=p[2]<=-1679 or -1642<=p[2]<=-1415):
  if not partner:return False
  side=unit(xz(p),xz(partner));q=add(xz(p),side,-1.50);r=add(xz(partner),side,1.50)
  # Bridge posts share support with outer margins, clear centreline and lower roadway by height.
  if min(rails.hit(q)[0],rails.hit(r)[0])<1.38:return False
  record_support(s,di,p,partner,q,r,1,mode);return True
 if partner:lo=xz(p);hi=xz(partner);side=unit(lo,hi)
 else:lo=hi=xz(p);side=perp(v)
 def candidates(anchor,sgn):
  for m in (2.1,2.4,2.8,3.2,3.7,4.2,5.0,6.0,7.0,8.0,9.,10.5,12,14,16,19,22,25):
   q=add(anchor,side,m*sgn)
   if roadclear(q) and all(math.dist(q,z)>2 for z in stoppts):yield q
 a=next(candidates(lo,-1),None);b=next(candidates(hi,1),None)
 if a and b and math.dist(a,b)<46:
  record_support(s,di,p,partner,a,b,0,mode);return True
 # One-side assembly with brackets as long as the cantilever is plausible.
 pool=[q for q in (a,b) if q and max(math.dist(q,lo),math.dist(q,hi))<=11]
 if pool:
  q=min(pool,key=lambda q:max(math.dist(q,lo),math.dist(q,hi)));record_support(s,di,p,partner,q,None,0,mode);return True
 return False
for di,ps in enumerate(paths):
 end=ps[-1]['s'];n=math.ceil(end/37)
 for j in range(n):
  target=(j+.5)*end/n
  p,v,st=sample(ps,target)
  if any(abs(q-target)<20 for q in covered[di]):continue
  for shift in (0,3,-3,6,-6,9,-9,12,-12,15,-15):
   s=target+shift
   if not 2<s<end-2:continue
   q,w,k=sample(ps,s)
   if try_support(di,s,q,w,k):break
  else:skips[di]+=1
# Existing visual contact coverage and generated support checks.
blocks=[]
for (x,z),items in sorted(data.items()):blocks.append(dict(x=x,z=z,**items))
dest=asset/'Route10ContactWires.json';dest.write_text(json.dumps(dict(version=1,tiles=blocks),separators=(',',':'))+'\n')
def guid(path):return uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/contact/'+str(path)).hex
(dest.with_suffix('.json.meta')).write_text('fileFormatVersion: 2\nguid: '+guid('Route10ContactWires.json')+'\nTextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
stats=Counter();lengths=Counter()
for b in blocks:
 for l in b['lines']:
  stats[l['legacy']]+=1;lengths[l['legacy']]+=math.dist(tuple(l['a'].values()),tuple(l['b'].values()))
report=dict(tiles=len(blocks),segments=dict(stats),wireLengthsM={str(k):round(x,3) for k,x in lengths.items()},supports=supports,unresolvedSupportStations=dict(skips),poles=sum(len(s['poles']) for s in supports if s['legacy'] in (0,2)),fallbackPoles=sum(len(s['poles']) for s in supports if s['legacy'] not in (0,2)),bridgeSupports=sum(s['bridge'] for s in supports),sourceRailSHA256=hashlib.sha256(assetpath.read_bytes()).hexdigest())
(out/'wire_manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('CONTACTS',len(blocks),dict(stats),'length',dict(lengths),'supports',len(supports),'poles',report['poles'],'bridge',report['bridgeSupports'],'skipped',dict(skips))
