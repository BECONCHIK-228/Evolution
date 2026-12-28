#!/usr/bin/env python3
"""Build short candidate sidewalk links at mapped crosswalk ends and real corner junctions.
Runtime confirms native pavement samples before emitting any collidable walk strip."""
import json,sys,math,collections,argparse
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('repo','work','out'):p.add_argument('--'+k,type=Path,required=True)
n=p.parse_args();d=n.work;sys.path.insert(0,str(d/'streetscape'))
from build_streetscape import *
def sub(a,b):return a[0]-b[0],a[1]-b[1]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def sign(t):return 1 if t>=0 else -1
# Native road profiles + post-refinement widths. Separate roads and already mapped sidewalks.
base=load(d/'geometry/kmc_roads_near.json');road=load(d/'road/road_manifest.json');ref=load(d/'road_refinement/manifest.json');raw={s['id']:s for s in load(d/'geometry/roads_near.json')}
secs={(s['id'],tuple(s['cell'])):s for s in road['sections']};upd={(s['id'],tuple(s['cell'])):s for s in ref['sections']}
rd=Index();feet=Index();rail=Index();roadways=collections.defaultdict(list);records={}
for row in base:
 osm=row['osm_id'];rk=(str(row['kmc_id']),tuple(row['cell']));o=secs.get(rk,{});u=upd.get(rk,{})
 ps=u.get('points',[(x,z) for x,_,z in row['points']]);meta={'width':u.get('width',o.get('width',row['width'])),'id':osm,'key':rk,'status':o.get('status','base'),'kind':row['kind'],'profile':u.get('profile',o.get('profile',{})),'tags':raw.get(osm,{}).get('tags',{})}
 records[rk]=(ps,meta)
 for a,b in zip(ps,ps[1:]):
  (feet if row['kind']==0 else rd).put(a,b,meta)
  if row['kind']>0:roadways[osm].append((a,b,meta))
 if row['kind']<=0:continue
 if meta['status']=='reused':continue # protected native detailed stages
 if meta['profile']:
  prof=meta['profile'];blvd=prof.get('carriageway',False) or prof.get('avenue',False);lip=.18 if blvd and prof.get('curbs',False) else 0;verge=prof.get('verge',0) if blvd else 0
  walks=[(1,prof.get('right',0),lip+verge),(-1,prof.get('left',0),0 if prof.get('carriageway',False) else lip+verge)]
 else:
  if row['kind']<2:continue
  walks=[(1,1.4,0),(-1,1.4,0)]
 for a,b in zip(ps,ps[1:]):
  F=unit(a,b);S=right(F)
  for sg,w,gap in walks:
   if w<=.05:continue
   off=sg*(meta['width']/2+gap+w/2)
   feet.put(add(a,S,off),add(b,S,off),dict(width=w,id=osm,kind='roadside',key=rk,side=sg),12)
# Active imported route and genuine decorative return line guard bands.
for tr in load(d/'route.json')['tracks']:
 for a,b in zip(tr['points'],tr['points'][1:]):rail.put(a,b,{},20)
for w in load(d/'decorative_rail/reference/southern_counter_loop.json')['ways']:
 for a,b in zip(w['points'],w['points'][1:]):rail.put(a,b,{},20)
m=load(d/'streetscape/manifest.json');vis={o['id']:o for o in m['objects']};heads={o['id']:m['revision'] for o in m['objects']}
for path in ['road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json','platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json','decorative_rail/streetscape/delivery/Tools/City/Route10/streetscape/fixture_relocations.json']:
 doc=load(d/path)
 for c in doc['changes']:vis[c['object']['id']]=c['object'];heads[c['object']['id']]=doc['revision']
sig=d/'smooth_rail/walkways/delivery/Tools/City/Route10/streetscape/rounded_junction_signals.json'
if sig.exists():
 doc=load(sig)
 for c in doc['changes']:vis[c['object']['id']]=c['object'];heads[c['object']['id']]=doc['revision']
# Existing fixture feet; exclude paint and long, flat platforms only if no intersection with their edge.
fixed=[(o['position'][0],o['position'][2],.80 if o['kind']=='Shelter' else .30) for o in vis.values() if o['kind'] not in ('Zebra','AccessWalk','TramPlatform','Curb')]+[(o['position'][0],o['position'][2],.26) for o in load(d/'lighting/manifest.json')['objects']]
# Use latest native support positions; the active smoothing changed only hangers.
wirefile=d/'decorative_rail/wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json'
if wirefile.exists():
 for tile in load(wirefile)['tiles']:
  for w in tile['supports']:
   for side0 in ('left','right'):
    q=w.get(side0)
    if q and abs(q['y'])<.35:fixed.append((q['x'],q['z'],.26))
lampfile=d/'decorative_rail/road/lamp_relocations.json'
if lampfile.exists():
 lj=load(lampfile)
 rows=lj.get('relocations',[]) if isinstance(lj,dict) else lj
 for o in rows:
  p0=o.get('after',o.get('position'))
  if isinstance(p0,list) and len(p0)==3:fixed.append((p0[0],p0[2],.26))
tiles={(math.floor((x+xx)/1024),math.floor((z+zz)/1024)) for tr in load(d/'route.json')['tracks'] for x,z in tr['points'] for xx in (-35,0,35) for zz in (-35,0,35)}
bg=building_grid(n.repo,tiles)
cov=load(d/'coverage/coverage.json');zones=[z['polygon'] for z in cov['zones']]
def polygon(p,poly):
 h=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]):h=not h
 return h
def protected(p):return any(polygon(p,z) for z in zones)
def length(ps):return sum(math.dist(a,b) for a,b in zip(ps,ps[1:]))
def samples(ps,w=.55,delta=.30):
 for a,b in zip(ps,ps[1:]):
  F=unit(a,b);S=right(F);L=math.dist(a,b);N=max(1,math.ceil(L/delta))
  for j in range(N+1):
   for s in (-w,0,w):yield add(add(a,F,L*j/N),S,s)
def safe_path(ps,w=.50,asphalt=.025):
 for p in samples(ps,w):
  if protected(p) or inside(p,bg) or rail.hit(p)[0]<2.2 or rd.hit(p,True)[0]<asphalt:return False
  if any(math.hypot(p[0]-x,p[1]-z)<c for x,z,c in fixed if abs(p[0]-x)<3 and abs(p[1]-z)<3):return False
 return True
# Add actual smooth native cubic samples, keeping both previous and new axes
# conservatively guarded while the final decorative visual is being assembled.
import re
asset=d/'smooth_rail/geometry/Game/Assets/Resources/Kemerovo/TramNetwork.asset'
if asset.exists():
 txt=asset.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
 nodes=[parse(l) for l in txt.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
 for row in re.split(r'^  - a: ',txt.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]:
  def fld(k):return re.search(r'^    '+k+r': (.*)$',row,re.M)[1]
  if fld('route')!='10':continue
  i=int(row.splitlines()[0]);j=int(fld('b'));a=nodes[i];z=nodes[j];u=tuple(x+y for x,y in zip(a,parse(fld('from'))));v=tuple(x+y for x,y in zip(z,parse(fld('to'))));last=a;N=max(2,math.ceil(math.dist(a,z)/.5))
  for j in range(1,N+1):
   t=j/N;s0=1-t;q=tuple(s0*s0*s0*x+3*s0*s0*t*y+3*s0*t*t*w+t*t*t*k for x,y,w,k in zip(a,u,v,z))
   rail.put((last[0],last[2]),(q[0],q[2]),{},20);last=q
decor=d/'smooth_rail/geometry/Game/Assets/Resources/Kemerovo/Route10DecorativeRails.json'
if decor.exists():
 for sec in load(decor)['sections']:
  ps=[(p['p']['x'],p['p']['z']) for p in sec['points']]
  for a,b in zip(ps,ps[1:]):rail.put(a,b,{},20)
# Exact OSM crossing ends. A candidate is intentionally only a short approach to
# existing confirmed sidewalk surface; native mesh check decides if already joined.
cross=[];rejected=collections.Counter();seen=set()
for o in vis.values():
 if o['kind']!='Zebra':continue
 x,y,z=o['position'];h=math.radians(o['yaw']);F=(math.sin(h),math.cos(h));S=right(F);P=add((x,z),F,2*o['stretch'][2]);half=4.31*o['stretch'][0]
 if protected(P):continue
 for sg in (-1,1):
  outward=(S[0]*sg,S[1]*sg);edge=add(P,outward,half+.15)
  # Rail itself and a neighbouring moving lane are NEVER a pedestrian corner.
  if rail.hit(edge)[0]<2.2:continue
  options=[]
  for a,b,wmeta in feet.grid.get(key(edge),[]):
   dist,q,v=project(edge,a,b)
   if dist-wmeta['width']/2>3.0 or dist>5:continue
   for shift in (0,-.7,.7,-1.4,1.4,-2.1,2.1,-2.8,2.8):
    goal=add(q,v,shift);fd,gp,_,fm=feet.hit(goal,True,lambda t:t['id']==wmeta['id'])
    if fd>-.30:continue
    D=sub(gp,edge);l=math.hypot(*D)
    if not .65<=l<=4.2 or dot(D,outward)<.45:continue
    # Continue perpendicular from the paint, not along asphalt. A tiny first
    # shoulder lead straight out of the paint prevents translating into lanes.
    start=add(edge,outward,.10);mid=add(start,outward,min(.30,l*.25))
    points=[start,mid,gp] if math.dist(mid,gp)>.35 else [start,gp]
    if length(points)>4.4 or not safe_path(points,.50,-.04):continue
    options.append((length(points),points,wmeta))
  if not options:rejected['no confirmed safe short access']+=1;continue
  _,points,wmeta=min(options,key=lambda t:t[0])
  if any(math.dist(points[0],q)<.8 for q in seen):continue
  seen.add(tuple(points[0]))
  cross.append(dict(node=o['sourceId'],id=o['id'],side=sg,kind='crosswalk',points=[[round(x,3),round(z,3)] for x,z in points],width=1.0,cell=[math.floor(P[0]/1024),math.floor(P[1]/1024)],footway=wmeta['id']))
# General confirmed adjacent corner arms. Candidate route from an existing strip
# to another via the external corner intersection, never across the road.
corners=[]
js=load(d/'road_refinement/reference/major_junctions_with_profiles.json')
def arm_data(arm,P):
 U=unit(P,arm['q']);best=None
 for a,b,o in roadways.get(arm['osmId'],[]):
  dist,q,F=project(P,a,b);align=dot(U,F)
  if dist>1.5 or abs(align)<.88:continue
  value=dist+(1-abs(align))
  if best is None or value<best[0]:best=(value,o,F)
 return (U,best[1],best[2]) if best else None
def sidewalk(data,physical):
 U,o,F=data;S=right(F);sg=sign(dot(S,physical));prof=o['profile'];status=o['status']
 if status=='reused' or o['tags'].get('bridge') or o['tags'].get('tunnel') or o['tags'].get('layer') not in (None,'0'):return None
 if prof:
  w=prof.get('right' if sg>0 else 'left',0);blvd=prof.get('carriageway',False) or prof.get('avenue',False);lip=.18 if blvd and prof.get('curbs',False) else 0;verge=prof.get('verge',0) if blvd else 0
  gap=lip+verge if sg>0 or not prof.get('carriageway',False) else 0
 else:
  w=1.4 if o['kind']>=2 else 0;gap=0
 if w<.85 or gap>.30:return None
 return o['width']/2+gap+w/2,w,o['width']/2
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
for j in js:
 P=(j['x'],j['z'])
 if j.get('distanceToTrack',1e3)>42 or protected(P):continue
 arms=sorted(j['arms'],key=lambda t:t['heading'])
 for i,A in enumerate(arms):
  B=arms[(i+1)%len(arms)];angle=(B['heading']-A['heading'])%360
  if not 50<=angle<=140:continue
  da=arm_data(A,P);db=arm_data(B,P)
  if not da or not db or not (da[1]['status']=='profile' or db[1]['status']=='profile'):continue
  U,V=da[0],db[0];Sa=right(U);Sb=tuple(-x for x in right(V))
  pa=sidewalk(da,Sa);pb=sidewalk(db,Sb)
  if pa is None or pb is None:continue
  A0=add(P,Sa,pa[0]);B0=add(P,Sb,pb[0]);den=cross2(U,V)
  if abs(den)<.20:continue
  ta=cross2(sub(B0,A0),V)/den;tb=cross2(sub(B0,A0),U)/den
  if not 0<ta<12 or not 0<tb<12:continue
  C=add(A0,U,ta)
  # Existing strip ends should be found at the start/end of this small curve,
  # including native junction trimming and earlier missing asphalt triangle fills.
  for extra in (.9,1.6,2.3):
   a=add(A0,U,ta+extra);b=add(B0,V,tb+extra);points=[a,C,b]
   width=min(pa[1],pb[1],1.4)
   if length(points)>7 or math.dist(a,b)<1.0 or not safe_path(points,width/2-.07,.035):continue
   if not all(feet.hit(q,True)[0]<-.15 for q in (a,b)):continue
   if any(math.dist(C,q[0])<1.6 for q in corners):break
   cell=[math.floor(P[0]/1024),math.floor(P[1]/1024)]
   corners.append((C,dict(node=j['nodeId'],kind='corner',ids=[str(da[1]['key'][0]),str(db[1]['key'][0])],points=[[round(x,3),round(z,3)] for x,z in points],width=round(width,3),cell=cell)))
   break
corners=[v for p,v in corners]
# New road fillets: sidewalk follows the actual outer curb arc, inset toward
# the circular centre. Extend tangent ends only to already existing sidewalk.
fillets=[];fr=d/'smooth_rail/junctions/fillets.json'
if fr.exists():
 for f in load(fr)['fillets']:
  if min(f['walkWidths'])<.85:continue
  w=min(1.3,*f['walkWidths'],f['radius']-.4)
  if w<.85:continue
  C=f['center'];ar=f['arc'];P=tuple(f['node'])
  if protected(P):continue
  # The fillet builder's arc is the exterior road edge. Its centre sits on the
  # pedestrian side. Radius decreases by the sidewalk half-width plus a seam.
  inner=.12
  mid=[add(tuple(x),unit(x,C),w/2+inner) for x in ar]
  A,B=f['directions'];a0,b0=mid[0],mid[-1]
  choices=[]
  for extA in (.55,1.1,1.8,2.7):
   for extB in (.55,1.1,1.8,2.7):
    a=add(a0,A,extA);b=add(b0,B,extB);points=[a,*mid,b]
    if length(points)>22 or feet.hit(a,True)[0]>-.05 or feet.hit(b,True)[0]>-.05:continue
    if not safe_path(points,w/2-.055,.035):continue
    choices.append((length(points),points))
  if not choices:continue
  _,points=min(choices,key=lambda p:p[0])
  fillets.append(dict(node=f['nodeId'],kind='fillet',filletId=f['id'],positive=f['positive'],ids=f['roads'],points=[[round(x,3),round(z,3)] for x,z in points],width=round(w,3),cell=f['cell']))
# Prefer fillet continuation wherever the asphalt agent rounded the same corner.
corners=[c for c in corners if not any(f['node']==c['node'] and math.dist(f['points'][0],c['points'][0])<8 for f in fillets)]
d0=dict(source='Existing KMC1 footways and native RoadProfile sidewalk strips at mapped OSM crossing/junction nodes. Runtime validates actual asphalt and pavement mesh before filling only a real remaining gap.',crosswalkCandidates=cross,cornerCandidates=corners,filletCandidates=fillets,rejects=dict(rejected))
dump(n.out/'walk_candidates.json',d0)
print('crosswalk candidates',len(cross),'corner candidates',len(corners),'fillet candidates',len(fillets),'rejected',dict(rejected))
print('Lenina',[(x['node'],x['points']) for x in cross+corners if abs(x['points'][0][0]+1966)<35 and abs(x['points'][0][1]+4741)<35])
