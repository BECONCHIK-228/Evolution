import math,sys,re,collections,json
from pathlib import Path
sys.path.insert(0,"/tmp/evolution-route10/streetscape")
from build_streetscape import *
d=Path('/tmp/evolution-route10');r=d/'smooth_rail/geometry/Game/Assets/Resources/Kemerovo'
asset=r/'TramNetwork.asset';text=asset.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
nodes=[parse(l) for l in text.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
def add3(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
route=Index();deco=Index()
for b in re.split(r'^  - a: ',text.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]:
 def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
 if field('route')!='10':continue
 i=int(b.splitlines()[0]);j=int(field('b'));a=nodes[i];c=nodes[j];u=add3(a,parse(field('from')));v=add3(c,parse(field('to')));last=a
 N=max(2,math.ceil(math.dist(a,c)/.5))
 for j in range(1,N+1):
  t=j/N;s=1-t;q=tuple(s*s*s*x+3*s*s*t*y+3*s*t*t*z+t*t*t*w for x,y,z,w in zip(a,u,v,c))
  route.put((last[0],last[2]),(q[0],q[2]),{},12);last=q
for section in load(r/'Route10DecorativeRails.json')['sections']:
 ps=[(p['p']['x'],p['p']['z']) for p in section['points']]
 for a,b in zip(ps,ps[1:]):deco.put(a,b,{},12)
m=load(d/'streetscape/manifest.json');vis={o['id']:o for o in m['objects']};head={o['id']:m['revision'] for o in m['objects']}
for n in ['road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json','platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json','decorative_rail/streetscape/delivery/Tools/City/Route10/streetscape/fixture_relocations.json','smooth_rail/walkways/delivery/Tools/City/Route10/streetscape/rounded_junction_signals.json']:
 doc=load(d/n)
 for c in doc['changes']:vis[c['object']['id']]=c['object'];head[c['object']['id']]=doc['revision']
areas=load(d/'smooth_rail/junctions/fillets.json')['fillets'];pg=collections.defaultdict(list)
for f in areas:
 poly=f['polygon'];xs=[q[0] for q in poly];zs=[q[1] for q in poly]
 for k in cells((min(xs),min(zs)),(max(xs),max(zs)),1):pg[k].append(f)
def polygon(p,poly):
 h=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]):h=not h
 return h
def dims(o):
 k=o['kind'];sx,_,sz=o['stretch']
 if k=='TramPlatform': return -.425*sx,.425*sx,0,5*sz
 if k=='AccessWalk':return -1.6*sx,1.6*sx,0,5*sz
 if k=='Curb':return -.09*sx,.09*sx,0,2*sz
 if k=='Shelter':return -2.25,2.25,-.85,.85
 if k=='Zebra':return -4.31*sx,4.31*sx,0,4*sz
 if k=='TrafficLight':return -.15,.15,-.13,.13
 return -.35,.35,-.1,.1
bad=[];over=[];mins={};decoMin={};zebra=[]
for o in vis.values():
 x,y,z=o['position'];h=math.radians(o['yaw']);F=(math.sin(h),math.cos(h));S=right(F);l,h,a,b=dims(o);k=o['kind'];mr=1e6;md=1e6;overlap=set()
 for i in range(math.ceil((h-l)/.30)+1):
  for j in range(math.ceil((b-a)/.30)+1):
   p=add(add((x,z),S,l+(h-l)*i/max(1,math.ceil((h-l)/.30))),F,a+(b-a)*j/max(1,math.ceil((b-a)/.30)))
   mr=min(mr,route.hit(p)[0]);md=min(md,deco.hit(p)[0])
   if y<.35:
    for f in pg.get(key(p),[]):
     if polygon(p,f['polygon']):overlap.add(f['id'])
 mins[k]=min(mins.get(k,1e6),round(mr,3));decoMin[k]=min(decoMin.get(k,1e6),round(md,3))
 if k!='Zebra' and min(mr,md)<1.70:bad.append(dict(id=o['id'],kind=k,source=o['sourceId'],group=o['group'],p=o['position'],active=round(mr,3),deco=round(md,3)))
 if k!='Zebra' and overlap:over.append(dict(id=o['id'],kind=k,source=o['sourceId'],group=o['group'],p=o['position'],fillets=list(overlap)))
 if k=='Zebra' and min(mr,md)<1.5:zebra.append(dict(id=o['id'],p=o['position'],source=o['sourceId'],active=round(mr,3),decorative=round(md,3)))
result=dict(props=len(vis),minActive=mins,minDecorative=decoMin,conflictsRail=bad,conflictsFillet=over,zebrasCrossingRail=zebra)
print(json.dumps(result,ensure_ascii=False,indent=2))
