#!/usr/bin/env python3
"""Surveyed decorative counter-loop. Never changes the native playable track asset.
Usage: prepare_decorative_rails.py LOOP_JSON NATIVE_ASSET NATIVE_PLAN KMC_ROADS
 RAW_OSM_ROADS BASE_ROAD_MANIFEST REFINEMENT_MANIFEST OUT_RESOURCE OUT_REPORT
Only the 9 mapped unused tramways in LOOP_JSON are rendered; they close naturally.
Public OSM source data are © OpenStreetMap contributors, ODbL.
"""
import json,math,re,sys,collections,heapq,hashlib
from pathlib import Path
src,native,plan,kmc,raw,base,refine,out,report=map(Path,sys.argv[1:10])
# Optional paired visual smoothing spec preserves the actual surveyed path as source.
smoothing=Path(sys.argv[10]) if len(sys.argv)>10 else None
paired=Path(sys.argv[11]) if len(sys.argv)>11 else None
read=lambda p:json.loads(p.read_text())
route=read(src);plan=read(plan);asset=native.read_text()
add=lambda a,b:tuple(x+y for x,y in zip(a,b))
sub=lambda a,b:tuple(x-y for x,y in zip(a,b))
mul=lambda a,t:tuple(x*t for x in a)
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
norm=lambda a:mul(a,1/max(1e-8,math.sqrt(dot(a,a))))
cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
flat=lambda p:(p[0],p[2])
def project(q,a,b):
 v=sub(b,a);t=max(0,min(1,dot(sub(q,a),v)/max(1e-8,dot(v,v))))
 return math.dist(q,add(a,mul(v,t))),t
def curve(a,b,c,d,t):
 u=1-t;return tuple(u*u*u*x+3*u*u*t*y+3*u*t*t*z+t*t*t*w for x,y,z,w in zip(a,b,c,d))
class Grid:
 def __init__(self):self.g=collections.defaultdict(list);self.rows=[]
 def keys(self,a,b,pad):
  return [(x,z) for x in range(math.floor((min(a[0],b[0])-pad)/24),math.floor((max(a[0],b[0])+pad)/24)+1)
   for z in range(math.floor((min(a[1],b[1])-pad)/24),math.floor((max(a[1],b[1])+pad)/24)+1)]
 def put(self,a,b,o,pad):
  k=len(self.rows);self.rows.append((a,b,o))
  for key in self.keys(a,b,pad):self.g[key].append(k)
 def get(self,a,b=None):
  idx={i for key in self.keys(a,a if b is None else b,0) for i in self.g.get(key,())}
  return (self.rows[i] for i in idx)
active=Grid()
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
nodes=[V(l) for l in asset.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
route_edges=[]
for k,b in enumerate(re.split(r'^  - a: ',asset.split('  edges:')[1],flags=re.M)[1:]):
 def f(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
 if f('route')!='10':continue
 i=int(b.splitlines()[0]);j=int(f('b'));a=nodes[i];d=nodes[j];u=add(a,V(f('from')));v=add(d,V(f('to')));bed=int(f('bed'))
 route_edges.append((a,u,v,d,k,bed))
 n=max(1,math.ceil(math.dist(a,d)/1.5))
 ps=[curve(a,u,v,d,i/n) for i in range(n+1)]
 for p,q in zip(ps,ps[1:]):active.put(flat(p),flat(q),dict(edge=k,bed=bed,y=(p[1]+q[1])/2),16)
assert len(route_edges)==len(plan['points'])
road=Grid()
raw={r['id']:r for r in read(raw)}
dec={(str(s['id']),tuple(s['cell'])):s for s in read(base)['sections']}
dec.update({(str(s['id']),tuple(s['cell'])):s for s in read(refine)['sections']})
for r in read(kmc):
 meta=raw.get(r['osm_id'],{});kind=meta.get('highway','')
 if r['kind']==0 or kind in ('footway','path','pedestrian','steps','cycleway'):continue
 o=dec.get((str(r['kmc_id']),tuple(r['cell'])),{})
 ps=o.get('points',[(x,z) for x,_,z in r['points']]);width=o.get('width',r['width'])
 for a,b in zip(ps,ps[1:]):
  if math.dist(a,b)<.01:continue
  road.put(tuple(a),tuple(b),dict(id=r['osm_id'],kmc=r['kmc_id'],cell=r['cell'],width=width,name=meta.get('name',''),kind=kind),22)
# Each actual surveyed OSM segment in the continuous physical loop.
raw_pts=[];source_way=[]
for way in route['ways']:
 ps=way['points']
 if raw_pts:assert math.dist(raw_pts[-1],ps[0])<.001
 else:raw_pts.append(tuple(ps[0]))
 for p in ps[1:]:
  if math.dist(raw_pts[-1],p)<.05:continue
  raw_pts.append(tuple(p));source_way.append(way['osmId'])
assert math.dist(raw_pts[-1],raw_pts[0])<.001
raw_pts.pop();N=len(raw_pts);assert N==len(source_way)
# Same bounded tangent smoothing as the native rail generator. Absolute maximum
# perpendicular control displacement .22m guarantees <.17m departure from survey.
pts=[];ids=[]
for i,a in enumerate(raw_pts):
 b=raw_pts[(i+1)%N];d=sub(b,a);L=math.dist(a,b);u=norm(d)
 prev=norm(sub(a,raw_pts[(i-1)%N]));nxt=norm(sub(raw_pts[(i+2)%N],b))
 t1=norm(add(prev,u));t2=norm(add(nxt,u))
 arm=lambda t:min(L/3,.22/max(.001,abs(cross(t,u))))
 c=add(a,mul(t1,arm(t1)));e=sub(b,mul(t2,arm(t2)))
 samples=max(1,math.ceil(L/.60))
 for j in range(samples):pts.append(curve(a,c,e,b,j/samples));ids.append(source_way[i])
if smoothing:
 from smooth_curve_fit import apply_decorative
 pts=apply_decorative(pts,read(smoothing))
if paired:
 preferred=read(paired);assert len(preferred)==len(pts)
 pts=[tuple(p) for p in preferred]
M=len(pts);pts.append(pts[0]);ids.append(ids[0]);s=[0.]
for a,b in zip(pts,pts[1:]):s.append(s[-1]+math.dist(a,b))
total=s[-1]
# Detect only real surveyed carriageway intersections; the downtown loop is flat.
crossings=[];seen=set()
for k,(a,b) in enumerate(zip(pts,pts[1:])):
 v=sub(b,a);vlen=math.hypot(*v)
 if vlen<1e-7:continue
 for c,d,o in road.get(a,b):
  w=sub(d,c);den=cross(v,w);sine=abs(den)/(vlen*math.hypot(*w))
  if sine<.35:continue
  t=cross(sub(c,a),w)/den;u=cross(sub(c,a),v)/den
  if -.000001<=t<=1.000001 and -.000001<=u<=1.000001:
   p=add(a,mul(v,t))
   if any(x['roadWay']==o['id'] and math.dist(q,p)<1.25 for q,x in crossings):continue
   n=norm((-w[1],w[0]));crossings.append((p,dict(point=dict(x=round(p[0],4),y=round(p[1],4)),
       normal=dict(x=round(n[0],7),y=round(n[1],7)),halfWidth=round(o['width']/2+.20,4),
       sine=round(sine,7),top=.1,chainM=round(s[k]+vlen*t,4),roadWay=o['id'],roadKmc=o['kmc'],
       roadWidth=o['width'],roadName=o['name'],roadClass=o['kind'],cell=o['cell'],osmRailWay=ids[k])))
print('decorative actual road crossings',len(crossings))
# Each sample's nearest opposing native rail and actual road envelope.
nearest=[];style=[];force=[];roadclear=[]
force_ways={76823812,1188307350,980068603,326966340}
for k,p in enumerate(pts[:-1]):
 u=norm(sub(pts[k+1],pts[(k-1)%M]))
 candidates=[]
 for a,b,o in active.get(p):
  dist,t=project(p,a,b);heading=dot(u,norm(sub(b,a)))
  nearest_point=add(a,mul(sub(b,a),t));side=(u[1],-u[0])
  sign=1 if dot(sub(nearest_point,p),side)>0 else -1
  candidates.append((dist,heading,o['bed'],o['edge'],sign))
 a=min(candidates,default=(1e6,0,2,-1,0))
 nearest.append(a)
 bed=a[2] if a[0]<8 and a[1]<-.6 else 2
 if bed not in (0,1,2):bed=2
 r=[]
 for x,y,o in road.get(p):
  dist,_=project(p,x,y);heading=abs(dot(u,norm(sub(y,x))));r.append((dist-o['width']/2,heading,o['id']))
 actual=min(r,default=(1000,0,-1))
 roadclear.append(actual[0])
 # A mapped crossing is fully paved, including the central turning junction
 # throat even where it crosses two separated carriageway polygons.
 force.append(ids[k] in force_ways or (actual[0]<.12 and actual[1]<.93))
 if actual[0]<.74 and actual[1]>=.93 and bed==2:bed=1
 style.append(bed)
close=[(round(a[0],4),round(a[1],3),a[3],ids[i],pts[i]) for i,a in enumerate(nearest) if a[0]<1.65]
print('close surveyed turnout samples',len(close),sorted(close)[:12])
# Smooth binary rail profile over six metres each side of a material transition.
def wrapped_dist(a,b):
 d=abs(a-b)%total;return min(d,total-d)
def distance_field(flags):
 dist=[1e9]*M;h=[]
 for i,f in enumerate(flags):
  if f:dist[i]=0;h.append((0,i))
 heapq.heapify(h)
 while h:
  d,i=heapq.heappop(h)
  if d!=dist[i] or d>12:continue
  for j,m in (((i+1)%M, s[i+1]-s[i]),((i-1)%M,s[i]-s[i-1] if i else s[M]-s[M-1])):
   nd=d+m
   if nd<dist[j]:dist[j]=nd;heapq.heappush(h,(nd,j))
 return dist
smooth=lambda t:(lambda a:a*a*(3-2*a))(max(0,min(1,t)))
df=distance_field(force)
open_dist=distance_field([x==2 for x in style]);paved_dist=distance_field([x!=2 for x in style])
cross_by_grid=Grid()
for p,c in crossings:
 radius=c['halfWidth']/max(.35,c['sine'])+6.85
 cross_by_grid.put(p,p,c,radius)
def weight(p,c):
 q=sub(p,(c['point']['x'],c['point']['y']));n=(c['normal']['x'],c['normal']['y']);hw=c['halfWidth'];sn=max(.35,c['sine'])
 return 1-smooth(max((abs(dot(q,n))-hw)/sn,math.hypot(*q)-hw/sn-.75)/6)
rows=[];short=0
for k,p in enumerate(pts[:-1]):
 a=nearest[k];bed=style[k];cross=max((weight(p,c) for _,_,c in cross_by_grid.get(p)),default=0)
 cross=max(cross,1-smooth(df[k]/6))
 # Equal mating head levels in long parallel corridors; smooth transitions
 # between exposed ballast and embedded rails without introducing driveable edges.
 f=.5+.5*smooth(paved_dist[k]/6) if bed==2 else .5-.5*smooth(open_dist[k]/6)
 nominal=.034+.196*f
 head=(.1+nominal)*(1-cross)+.1*cross
 h=.034+(nominal-.034)*(1-cross)
 baseY=head-h
 width=2.85
 if roadclear[k]>.05 and roadclear[k]<1.45 and cross<.995:
  width=min(width,max(1.72 if bed!=2 else 0,2*roadclear[k]))
 if a[0]<2.85 and cross<.995:width=max(0,min(width,2*(a[0]-1.425-.015)))
 # Where two real gauges almost meet at the station turnout, do not draw a
 # second overlapping inner head. The outer line remains visibly continuous.
 # Away from that short merge, retain the exact mapped 1524 mm gauge.
 railmask=3
 if a[0]<1.65 and a[1]<-.90:railmask=1 if a[4]>0 else 2
 if 0<width<1.68:width=0;short+=1
 sleeper=min(2.52,max(1.66,2*(a[0]-.84))) if a[0]<3 else 2.52
 rows.append(dict(p=dict(x=round(p[0],4),y=round(baseY,5),z=round(p[1],4)),top=round(head,5),
      blend=round(cross,5),open=round(f,5),bed=bed,width=round(width,4),tieWidth=round(sleeper,4),mask=railmask,s=round(s[k],4),
      osmWay=ids[k]))
# Indices of each crossing's nearby decorative curve segments (including wrap).
for p,c in crossings:
 radius=c['halfWidth']/max(.35,c['sine'])+7
 cand=[i for i in range(M) if wrapped_dist(s[i],c['chainM'])<=radius+1]
 c['segments']=cand
rows.append({**rows[0],'s':round(total,4)})
data=dict(version=1,sections=[dict(name='Южное встречное кольцо (декоративное)',closed=True,
    osmWays=[r['osmId'] for r in route['ways']],lengthM=round(total,4),points=rows,crossings=[c for p,c in crossings])])
out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
report.write_text(json.dumps(dict(source=str(src.name),sourceAssetSHA256=hashlib.sha256(native.read_bytes()).hexdigest(),
   mappedLengthM=route['totalLengthM'],renderLengthM=round(total,3),samples=M,closed=True,
   minActiveM=round(min(a[0] for a in nearest),4),maxActiveM=round(max(min(a[0],9999) for a in nearest),4),
   closeNarrowBedPoints=short,mergedInnerHeadPoints=sum(r['mask']!=3 for r in rows[:-1]),zeroBedPoints=sum(r['width']==0 for r in rows[:-1]),
   crossings=[{k:v for k,v in c.items() if k!='segments'} for p,c in crossings],
   forceWays=list(force_ways),maxControlNormalOffsetM=.22),ensure_ascii=False,indent=2)+'\n')
print('DECORATIVE_ROUND_LOOP',round(total,2),'m',M,'points',len(crossings),'at-grade centres;',
      'nearest native',round(min(a[0] for a in nearest),3),'m; narrow bed omissions',short)
