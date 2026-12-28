#!/usr/bin/env python3
"""Bind verified at-grade crossings to native Route10 edges, without moving any node.
Usage: prepare_crossings.py RAIL_ASSET RAIL_PLAN KMC_ROADS BASE_ROADS_MANIFEST
       REFINED_ROADS_MANIFEST CROSSING_SURVEY OUT_ASSET OUT_PLAN OUT_QA
Regenerate on the unmodified surveyed route using the original editor generator first.
The survey captures confirmed same-level road intersections; true overpasses are excluded.
Rail and road survey coordinates and identifiers derive from OSM (ODbL).
"""
import collections,json,math,re,sys
from pathlib import Path
src,plan,kmc,base,new,survey,dest,outplan,qa=map(Path,sys.argv[1:])
read=lambda p: json.loads(p.read_text())
manifest={(str(s['id']),tuple(s['cell'])):s for s in read(base)['sections']}
manifest.update({(str(s['id']),tuple(s['cell'])):s for s in read(new)['sections']})
roads=collections.defaultdict(list)
for r in read(kmc):roads[str(r['kmc_id'])].append(r)
source=read(survey)
survey=[r for r in source['atGrade'] if r['stage']==0];plan_data=read(plan)
asset=src.read_text()
# Read the exact native Bezier controls, preserving their text when writing out.
head,tail=asset.split('  edges:',1)
tparts=re.split(r'^  - a: ',tail,flags=re.M)
V=lambda s:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',s).groups())
nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')]
edges=[]
def field(b,k): return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
for k,b in enumerate(tparts[1:]):
 if field(b,'route')!='10':continue
 i=int(b.splitlines()[0]);j=int(field(b,'b'));a=nodes[i];d=nodes[j];u=V(field(b,'from'));v=V(field(b,'to'))
 edges.append(dict(id=k,a=a,b=tuple(x+y for x,y in zip(a,u)),c=tuple(x+y for x,y in zip(d,v)),d=d,stage=int(field(b,'authoredStage'))))
assert len(edges)==len(plan_data['points'])
ix={e['id']:i for i,e in enumerate(edges)}
def curve(e,t):
 a,b,c,d=(e[k] for k in ('a','b','c','d'));u=1-t
 return tuple(u*u*u*x+3*u*u*t*y+3*u*t*t*z+t*t*t*w for x,y,z,w in zip(a,b,c,d))
def xz(p):return (p[0],p[2])
def project(q,a,b):
 v=tuple(y-x for x,y in zip(a,b));t=max(0,min(1,sum((x-y)*d for x,y,d in zip(q,a,v))/max(1e-8,sum(d*d for d in v))))
 return math.dist(q,tuple(x+t*d for x,d in zip(a,v))),t
def weight(span,p):
 d=p[0]-span['point']['x'],p[1]-span['point']['y'];sn=span['sine'];hw=span['halfWidth'];norm=span['normal']
 x=max((abs(d[0]*norm['x']+d[1]*norm['y'])-hw)/sn,math.hypot(*d)-hw/sn-.75)/6
 t=max(0,min(1,x));return 1-t*t*(3-2*t)
N=len(edges)
for e in edges:e['length']=sum(math.dist(curve(e,t/16),curve(e,(t+1)/16)) for t in range(16))
prefix=[0.]
for e in edges:prefix.append(prefix[-1]+e['length'])
L=prefix[-1]
span_by_edge=collections.defaultdict(list);confirmed=[]
for r in survey:
 id=str(r['roadKmc']);p=r['x'],r['z']
 options=[]
 for rr in roads[id]:
  profile=manifest.get((id,tuple(rr['cell'])),{})
  ps=profile.get('points',[(x,z) for x,_,z in rr['points']])
  a,b=min(zip(ps,ps[1:]),key=lambda row:project(p,*row)[0])
  options.append((project(p,a,b)[0],rr,profile,a,b))
 distance,rr,profile,a,b=min(options,key=lambda o:o[0])
 assert distance<1.,(p,id,'road centre moved',distance)
 r['verifiedWidth']=profile.get('width',r['roadWidth'])
 dx,dz=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dz)
 i=ix[r['edge']];e=edges[i];width=profile.get('width',r['roadWidth']);sine=math.sin(math.radians(r['angle']))
 normal=(-dz/m,dx/m)
 c=dict(point=dict(x=p[0],y=p[1]),normal=dict(x=round(normal[0],7),y=round(normal[1],7)),
        halfWidth=round(width/2+.20,4),sine=round(max(.35,sine),7),top=round(r['roadY']+.025,5))
 # Confirmed local corridor; duplicate crossing records from overlapping ways may coincide.
 if any(math.dist(p,(o['point']['x'],o['point']['y']))<.10 and abs(o['halfWidth']-c['halfWidth'])<.01 and k==i
        for k,o in confirmed):
  continue
 confirmed.append((i,c))
 # Use a small along-route window plus exact curve proximity so the opposite or
 # another elevated line is never affected. Include edges touching the zero-weight boundary.
 t0=min(range(65),key=lambda j:math.dist(p,xz(curve(e,j/64))))/64
 chain=prefix[i]+t0*e['length']
 cap=c['halfWidth']/c['sine']+.75+6
 for j,other in enumerate(edges):
  if other['stage']:continue
  mid=(prefix[j]+prefix[j+1])*.5
  dd=min(abs(mid-chain),L-abs(mid-chain))
  if dd>cap+other['length']*.5+3.:continue
  if project(p,xz(other['a']),xz(other['d']))[0]>cap+1.:continue
  span_by_edge[j].append(c)
for i,e in enumerate(edges):
 # Metadata membership cannot create an edge-end jump.
 end=xz(e['d']);next=(i+1)%N
 w=max((weight(c,end) for c in span_by_edge[i]),default=0)
 z=max((weight(c,end) for c in span_by_edge[next]),default=0)
 assert abs(w-z)<.00001,(i,w,z)
for i,p in enumerate(plan_data['points']):
 if span_by_edge[i]:p['crossings']=span_by_edge[i]
 else:p.pop('crossings',None)
# Use the Unity YAML list syntax, retaining all original node/edge positions and profiles.
def fmt(x):return format(x,'.9g')
def vector(v):return '{x: '+fmt(v['x'])+', y: '+fmt(v['y'])+'}'
blocks=list(tparts)
for i,e in enumerate(edges):
 j=e['id']+1;b=blocks[j]
 # Permit rerunning on a tagged network; remove previous metadata only.
 b=re.sub(r'^    crossings:.*\n(?:^    - point:.*\n^      normal:.*\n^      halfWidth:.*\n^      sine:.*\n^      top:.*\n)*','',b,flags=re.M)
 spans=span_by_edge[i]
 if not spans:continue
 text='    crossings:\n'
 for c in spans:
  text+='    - point: '+vector(c['point'])+'\n      normal: '+vector(c['normal'])+'\n      halfWidth: '+fmt(c['halfWidth'])+'\n      sine: '+fmt(c['sine'])+'\n      top: '+fmt(c['top'])+'\n'
 b=b.replace('    from: ',text+'    from: ',1);blocks[j]=b
asset_out=head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:])
dest.write_text(asset_out)
outplan.write_text(json.dumps(plan_data,ensure_ascii=False,separators=(',',':'))+'\n')
# Every confirmed intersection is independently probed by the actual Unity curve.
qa_rows=[dict(kind='crossing',name='Переезд '+str(r['roadWay']),id=str(r['edge']),x=r['x'],y=r['roadY']+.025,z=r['z'],
              radius=.03,roadWay=r['roadWay'],roadKmc=r['roadKmc'],roadWidth=r.get('verifiedWidth',r['roadWidth']))
         for r in survey]
qa.write_text(json.dumps(dict(crossings=qa_rows,affectedEdges=sum(bool(s) for s in span_by_edge.values()),sourceCount=len(survey),unique=len(confirmed)),ensure_ascii=False,indent=2)+'\n')
print('ROUTE10_CROSSINGS_TAGGED',len(survey),'confirmed records',len(confirmed),'unique',sum(bool(s) for s in span_by_edge.values()),'native edges; no seam discontinuity')
