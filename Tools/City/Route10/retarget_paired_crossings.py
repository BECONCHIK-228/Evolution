#!/usr/bin/env python3
"""Move only changed crossing reference points along the same surveyed road axis.
Recompute the original finite 6m crossing transition on the newly fitted curve,
retaining road width/level, native topology and all unrelated crossings.
Usage: retarget_smoothed_crossings.py ASSET PLAN SMOOTH_MANIFEST OLD_CROSSING_CHECKS OUT_CROSSING_CHECKS
ASSET/PLAN are the separate staged files, updated in place.
"""
import json,re,math,sys,collections
from pathlib import Path
src,pl,report,oldqa,newqa=map(Path,sys.argv[1:])
read=lambda p:json.loads(p.read_text());p=read(pl);pp=p['points'];asset=src.read_text();head,tail=asset.split('  edges:',1)
blocks=re.split(r'^  - a: ',tail,flags=re.M)
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')]
field=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
edges=[k for k,b in enumerate(blocks[1:]) if field(b,'route')=='10'];assert len(edges)==len(pp)
N=len(edges);idx={k:i for i,k in enumerate(edges)}
add=lambda a,b:tuple(x+y for x,y in zip(a,b))
sub=lambda a,b:tuple(x-y for x,y in zip(a,b))
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
mul=lambda a,t:tuple(x*t for x in a)
flat=lambda p:(p[0],p[2])
def curve(c,t):
 a,b,d,e=c;u=1-t;return tuple(u*u*u*x+3*u*u*t*y+3*u*t*t*z+t*t*t*w for x,y,z,w in zip(a,b,d,e))
def controls(b):
 a=flat(nodes[int(b.splitlines()[0])]);d=flat(nodes[int(field(b,'b'))])
 return a,add(a,flat(V(field(b,'from')))),add(d,flat(V(field(b,'to')))),d
C=[controls(blocks[k+1]) for k in edges]
def sample(i):
 c=C[i];n=max(8,math.ceil((math.dist(c[0],c[1])+math.dist(c[1],c[2])+math.dist(c[2],c[3]))/.2))
 return [curve(c,j/n) for j in range(n+1)]
key=lambda c:(c['point']['x'],c['point']['y'],c['normal']['x'],c['normal']['y'],c['halfWidth'],c['top'])
oldmap=collections.defaultdict(list);specs={}
for i,row in enumerate(pp):
 for c in row.get('crossings',[]):k=key(c);oldmap[k].append(i);specs[k]=c
R=read(report);changed={idx[e['edge']] for e in R['changedEdges']};retargeted=[];newassign={};affected=set()
for k,ids in oldmap.items():
 if not set(ids)&changed:continue
 c=specs[k];p0=c['point']['x'],c['point']['y'];n=c['normal']['x'],c['normal']['y']
 options=[]
 candidates=sorted({(j+d)%N for j in ids for d in (-4,-3,-2,-1,0,1,2,3,4)})
 for i in candidates:
  q=sample(i)
  for a,b in zip(q,q[1:]):
   v=sub(b,a);den=dot(v,n)
   if abs(den)<1e-8:continue
   t=-dot(sub(a,p0),n)/den
   if -1e-7<=t<=1+1e-7:
    pt=add(a,mul(v,max(0,min(1,t))));sine=abs(den)/max(1e-8,math.hypot(*v))
    if sine>.3:options.append((math.dist(pt,p0),i,pt,sine))
 if not options:raise ValueError(('Existing crossing lost by paired alignment',k,ids))
 distance,i,pt,sine=min(options)
 if distance>5.0:raise ValueError(('Crossing shifted too far',k,distance))
 new={**c,'point':dict(x=round(pt[0],4),y=round(pt[1],4)),'sine':round(max(.35,sine),7)}
 # Preserve the old finite profile and include any additional neighbouring
 # edge reached by the crossing taper after smoothing.
 cap=new['halfWidth']/max(.35,new['sine'])+7
 use=set(ids)
 for j in candidates:
  if pp[j]['stage']:continue
  if min(math.dist(pt,q) for q in sample(j))<cap+1:use.add(j)
 newassign[k]=(new,use)
 affected.update(ids);affected.update(use)
 retargeted.append(dict(oldX=p0[0],oldZ=p0[1],x=new['point']['x'],z=new['point']['y'],edge=edges[i],distanceM=round(distance,4),top=c['top'],halfWidth=c['halfWidth']))
for i in affected:
 prev=pp[i].get('crossings',[])
 keep=[c for c in prev if key(c) not in newassign]
 for k,(c,ids) in newassign.items():
  if i in ids:keep.append(c)
 if keep:pp[i]['crossings']=keep
 else:pp[i].pop('crossings',None)
fmt=lambda a:format(a,'.9g')
def vector(v):return '{x: '+fmt(v['x'])+', y: '+fmt(v['y'])+'}'
for i in affected:
 k=edges[i]+1;b=blocks[k]
 b=re.sub(r'^    crossings:.*\n(?:^    - point:.*\n^      normal:.*\n^      halfWidth:.*\n^      sine:.*\n^      top:.*\n)*','',b,flags=re.M)
 cs=pp[i].get('crossings',[])
 if cs:
  text='    crossings:\n'
  for c in cs:
   text+='    - point: '+vector(c['point'])+'\n      normal: '+vector(c['normal'])+'\n      halfWidth: '+fmt(c['halfWidth'])+'\n      sine: '+fmt(c['sine'])+'\n      top: '+fmt(c['top'])+'\n'
  b=b.replace('    from: ',text+'    from: ',1)
 blocks[k]=b
# Verify matching blend on each shared endpoint (the profile code's exact formula).
def w(c,q):
 d=sub(q,(c['point']['x'],c['point']['y']));n=(c['normal']['x'],c['normal']['y']);hw=c['halfWidth'];sn=max(.35,c['sine'])
 f=max(0,min(1,max((abs(dot(d,n))-hw)/sn,math.hypot(*d)-hw/sn-.75)/6));return 1-f*f*(3-2*f)
max_gap=0
for i in range(N):
 j=(i+1)%N;end=C[i][-1]
 a=max((w(c,end) for c in pp[i].get('crossings',[])),default=0);b=max((w(c,end) for c in pp[j].get('crossings',[])),default=0)
 max_gap=max(max_gap,abs(a-b))
 if abs(a-b)>.0001:raise ValueError(('Crossing taper seam mismatch',edges[i],edges[j],a,b))
checks=read(oldqa)
for row in checks['crossings']:
 best=min(retargeted,key=lambda r:math.hypot(r['oldX']-row['x'],r['oldZ']-row['z']),default=None)
 if best and math.hypot(best['oldX']-row['x'],best['oldZ']-row['z'])<.015:
  row.update(x=best['x'],z=best['z'],id=str(best['edge']))
checks['retargeted']=retargeted;checks['affectedEdges']=sum(bool(r.get('crossings')) for r in pp)
newqa.write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
src.write_text(head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]))
pl.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n')
R['retargetedCrossings']=retargeted;R['maxCrossingWeightSeam']=max_gap;report.write_text(json.dumps(R,ensure_ascii=False,indent=2)+'\n')
print('ROUTE10_SMOOTH_CROSSINGS',len(retargeted),'moved reference intersections, max',round(max((r['distanceM'] for r in retargeted),default=0),3),'m; crossing weight seam',max_gap)
