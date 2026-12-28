#!/usr/bin/env python3
"""One Rakit exit crossing direction correction, without any rail/road geometry changes.
The short adjoining OSM connector 1580238911 ends at (1157.957,3499.845); the
actual crossing is on the continuation 34085791, 9.0m wide. Reproject only this
already deduplicated crossing onto the actual road segment. Both OSM aliases
refer to the same physical crossing. Entire rail graph, bed, Y and handles exact.
Usage: fix_rakit_exit_crossing.py ASSET PLAN CHECKS OUT_ASSET OUT_PLAN OUT_CHECKS REPORT
"""
import json,math,re,sys,hashlib
from pathlib import Path
src,plan,checks,dest,outplan,outchecks,report=map(Path,sys.argv[1:]);p=json.loads(plan.read_text());C=json.loads(checks.read_text());txt=src.read_text();head,tail=txt.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M);V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];f=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1];E=[k for k,b in enumerate(blocks[1:]) if f(b,'route')=='10'];assert len(E)==len(p['points']);idx={k:i for i,k in enumerate(E)};graph={k:(int(blocks[k+1].splitlines()[0]),int(f(blocks[k+1],'b'))) for k in E};add=lambda a,b:tuple(x+y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));dot=lambda a,b:sum(x*y for x,y in zip(a,b));mul=lambda a,t:tuple(x*t for x in a);flat=lambda a:(a[0],a[2]);norm=lambda a:mul(a,1/math.hypot(*a));
edge=1147;A,B=map(lambda i:flat(nodes[i]),graph[edge]);b=blocks[edge+1];U=add(A,flat(V(f(b,'from'))));W=add(B,flat(V(f(b,'to'))));roadA=(1157.957,3499.845);roadB=(1162.621,3508.146);d=norm(sub(roadB,roadA));n=(-d[1],d[0]);
def pt(t):
 u=1-t;return tuple(u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(A,U,W,B))
def tangent(t):
 u=1-t;return tuple(3*(u*u*(b-a)+2*u*t*(c-b)+t*t*(d-c)) for a,b,c,d in zip(A,U,W,B))
def sd(t):return dot(sub(pt(t),roadA),n)
lo,hi=0.,1.;assert sd(lo)*sd(hi)<0
for _ in range(60):
 mid=(lo+hi)/2
 if sd(lo)*sd(mid)<=0:hi=mid
 else:lo=mid
t=(lo+hi)/2;Q=pt(t);sine=abs(dot(norm(tangent(t)),n));long=dot(sub(Q,roadA),d);assert 0<=long<=math.dist(roadA,roadB),(Q,long)
def matches(c):return abs(c['point']['x']-1158.5933)<.001 and abs(c['point']['y']-3501.3656)<.001 and abs(c['normal']['x']+.9224739)<.001 and abs(c['normal']['y']-.3860595)<.001
fmt=lambda x:format(x,'.9g');vec=lambda q:'{x: '+fmt(q['x'])+', y: '+fmt(q['y'])+'}'
change=[];oldref=None;newref=None
for i,row in enumerate(p['points']):
 cs=row.get('crossings',[])
 for c in cs:
  if not matches(c):continue
  oldref=dict(c);c.update(point=dict(x=round(Q[0],4),y=round(Q[1],4)),normal=dict(x=round(n[0],7),y=round(n[1],7)),sine=round(sine,7));newref=dict(c);change.append(E[i]);break
assert change and edge in change
for k in change:
 i=idx[k];block=blocks[k+1];block=re.sub(r'^    crossings:.*\n(?:^    - point:.*\n^      normal:.*\n^      halfWidth:.*\n^      sine:.*\n^      top:.*\n)*','',block,flags=re.M);cs=p['points'][i]['crossings'];text='    crossings:\n'
 for c in cs:text+='    - point: '+vec(c['point'])+'\n      normal: '+vec(c['normal'])+'\n      halfWidth: '+fmt(c['halfWidth'])+'\n      sine: '+fmt(c['sine'])+'\n      top: '+fmt(c['top'])+'\n'
 blocks[k+1]=block.replace('    from: ',text+'    from: ',1)
def weight(c,p):
 delta=sub(p,(c['point']['x'],c['point']['y']));norm=(c['normal']['x'],c['normal']['y']);hw=c['halfWidth'];sn=max(.35,c['sine']);v=max((abs(dot(delta,norm))-hw)/sn,math.hypot(*delta)-hw/sn-.75)/6;v=max(0,min(1,v));return 1-v*v*(3-2*v)
maxgap=0
for i,k in enumerate(E):
 Q1=flat(nodes[graph[k][1]]);a=max((weight(c,Q1) for c in p['points'][i].get('crossings',[])),default=0);b=max((weight(c,Q1) for c in p['points'][(i+1)%len(E)].get('crossings',[])),default=0);maxgap=max(maxgap,abs(a-b));assert abs(a-b)<.0001,(k,a,b)
nchecks=0
for r in C['crossings']:
 if r['roadWay'] in (1580238911,34085791) and math.hypot(r['x']-1158.5933,r['z']-3501.3656)<.02:r.update(x=newref['point']['x'],z=newref['point']['y'],id=str(edge));nchecks+=1
assert nchecks==2
C['correctedRakitExitCrossing']=dict(edge=edge,sourceRoadWay=34085791,connectedAlias=1580238911,old=oldref,new=newref,changedEdges=change,actualRoadWidthM=9.)
out=head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]);dest.write_text(out);outplan.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n');outchecks.write_text(json.dumps(C,ensure_ascii=False,indent=2)+'\n')
q=(1157.25,3508.16);info=dict(sourceSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),outputSHA256=hashlib.sha256(dest.read_bytes()).hexdigest(),sourceRoadWay=34085791,connectedAlias=1580238911,edge=edge,changedEdges=change,checkAliases=nchecks,old=oldref,new=newref,actualRoadAxis=[roadA,roadB],observedGaugePoint=q,actualGaugeDistanceM=abs(dot(sub(q,roadA),n)),oldMetadataGaugeDistanceM=abs(dot(sub(q,(oldref['point']['x'],oldref['point']['y'])),(oldref['normal']['x'],oldref['normal']['y']))),actualRoadWidthM=9.,maxCrossingWeightSeam=maxgap,allGeometryExact=True,bedMetadataExact=True)
report.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n');print('RAKIT_EXIT_REAL_CROSSING',info)
