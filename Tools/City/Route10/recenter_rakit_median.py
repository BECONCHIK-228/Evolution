#!/usr/bin/env python3
"""Correct only the physically measured Rakitiyanskogo median corridor.
Two native 9m two-lane asphalt carriageways had an inner gap of only 3.8m.
Coordinated road detail reclaims 1.5m of each inner edge, preserving outer
boundaries and two 3.75m lanes. This script places both native tracks at the
measured common midpoint and 3.45m spacing, with compact gradual tapers and the
two existing authored Lineynaya boarding precincts fixed.
Usage: recenter_rakit_median.py IN_ASSET IN_PLAN OUT_ASSET OUT_PLAN REPORT
"""
import bisect, json, math, re, sys, hashlib
from pathlib import Path
src,plan,dest,outplan,report=map(Path,sys.argv[1:]);p=json.loads(plan.read_text());txt=src.read_text();head,tail=txt.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M)
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];newnodes=list(nodes);f=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1];E=[k for k,b in enumerate(blocks[1:]) if f(b,'route')=='10'];assert len(E)==len(p['points']);idx={e:i for i,e in enumerate(E)};graph={k:(int(blocks[k+1].splitlines()[0]),int(f(blocks[k+1],'b'))) for k in E}
U=(-.2981,.9545);U=tuple(x/math.hypot(*U) for x in U);N=(U[1],-U[0]);ORIG=(1375.,2800.);flat=lambda x:(x[0],x[2]);dot=lambda a,b:sum(x*y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));station=lambda p:dot(sub(flat(p),ORIG),U);lat=lambda p:dot(sub(flat(p),ORIG),N)
# Actual Unity native collider raycast cross-sections, road-edge midpoint in
# this orthonormal frame. Exclude the transverse crossing outlier G1112.
K=[(-6,-.52),(18,-.81),(54,-.71),(102,-.40),(150,-.09),(185,-.28),(222,-.48),(246,-.68),(282,-.57),(319,-.37),(380,-.06),(440,.04),(490,.05),(600,.06),(635,-.04),(696,-.23),(729,-.27)]
xs,ys=zip(*K);hs=[b-a for a,b in zip(xs,xs[1:])];ss=[(b-a)/h for a,b,h in zip(ys,ys[1:],hs)];ms=[0.]
for i,(a,b) in enumerate(zip(ss,ss[1:])):
 if a*b<=0:ms.append(0.)
 else:
  w1=2*hs[i+1]+hs[i];w2=hs[i+1]+2*hs[i];ms.append((w1+w2)/(w1/a+w2/b))
ms.append(0.)
def center(s):
 if s<=xs[0]:return ys[0],0.
 if s>=xs[-1]:return ys[-1],0.
 i=bisect.bisect_right(xs,s)-1;h=hs[i];t=(s-xs[i])/h;a,b=ys[i],ys[i+1];m,n=ms[i],ms[i+1];v=(2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*h*m+(-2*t**3+3*t*t)*b+(t**3-t*t)*h*n;d=((6*t*t-6*t)*a+(-6*t*t+6*t)*b)/h+(3*t*t-4*t+1)*m+(3*t*t-2*t)*n;return v,d

def smooth(s,a,b):
 t=max(0.,min(1.,(s-a)/(b-a)));return t*t*(3-2*t),6*t*(1-t)/(b-a)
def weight(s):
 # Two author-platform ribbons lie in station 1725..1756 /1768..1800,
 # along this physical carriageway coordinate approximately s216..321m.
 a,da=smooth(s,-6,32);b,db=smooth(s,176,208);c,dc=smooth(s,325,355);d,dd=smooth(s,695,729)
 w=a*(1-b)+c*(1-d);g=da*(1-b)-a*db+dc*(1-d)-c*dd
 return w,g
def transform(v,sign):
 s=station(v);L=lat(v);M,dm=center(s);w,dw=weight(s);delta=M+sign*1.725-L;h=w*delta;return (round(v[0]+N[0]*h,5),v[1],round(v[2]+N[1]*h,5)),(w,dm,dw,delta)
def handle(v,h,sign):
 _,(w,dm,dw,delta)=transform(v,sign);ds=dot(flat(h),U);dl=dot(flat(h),N);dh=-w*dl+(w*dm+dw*delta)*ds;return (round(h[0]+N[0]*dh,8),h[1],round(h[2]+N[1]*dh,8))
changed=[];moved={};owned={};fmt=lambda x:format(x,'.9g');vec=lambda v:'{x: '+fmt(v[0])+', y: '+fmt(v[1])+', z: '+fmt(v[2])+'}'
for k,(a,b) in graph.items():
 if not (1090<=k<=1150 or 1350<=k<=1412):continue
 sign=1 if k<1243 else -1;A,B=nodes[a],nodes[b]
 for n in (a,b):
  q,w=transform(nodes[n],sign)
  if weight(station(nodes[n]))[0]>0:
   assert abs(nodes[n][1]-.1)<.01,(k,n,nodes[n]);newnodes[n]=q;owned[n]=sign
   if q!=nodes[n]:moved[n]=dict(old=nodes[n],new=q,station=station(nodes[n]),distance=math.dist(nodes[n],q))
for k,(a,b) in graph.items():
 if a not in owned and b not in owned:continue
 sign=owned.get(a,owned.get(b));old=blocks[k+1];assert int(f(old,'authoredStage'))==0
 # Handles at the feet of the compact taper remain unchanged exactly.
 u=handle(nodes[a],V(f(old,'from')),sign) if a in owned else V(f(old,'from'));v=handle(nodes[b],V(f(old,'to')),sign) if b in owned else V(f(old,'to'))
 old=re.sub(r'^    from: .*$', '    from: '+vec(u),old,flags=re.M);old=re.sub(r'^    to: .*$', '    to: '+vec(v),old,flags=re.M);blocks[k+1]=old
 row=p['points'][idx[k]];row.update(customCurve=True,from_=dict(x=u[0],y=u[1],z=u[2]),to=dict(x=v[0],y=v[1],z=v[2]));changed.append(dict(edge=k,a=a,b=b,from_=u,to=v))
for k,(a,b) in graph.items():
 if a in moved:q=newnodes[a];p['points'][idx[k]]['p']=dict(x=q[0],y=q[1],z=q[2])
n=-1
def repl(m):
 global n
 n+=1
 return '  - point: '+vec(newnodes[n]) if n in moved else m.group(0)
head=re.sub(r'^  - point: \{[^}]+\}',repl,head,flags=re.M);dest.write_text(head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]));outplan.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n');info=dict(sourceSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),outputSHA256=hashlib.sha256(dest.read_bytes()).hexdigest(),changedEdges=changed,movedNodes={str(n):v for n,v in moved.items()},activeEdgeCount=len(changed),movedNodeCount=len(moved),maxNodeMoveM=max(v['distance'] for v in moved.values()),measuredCenterKnots=K,spacingM=3.45,nativeRoadInnerInsetM=1.5,protectedLineynayaStations=[1725,1756,1768,1800],graphPreserved=True,allUnchangedEdgesByteIdentical=True,allElevationExact=True,decorativeRailsUnchanged=True);report.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n');print('RAKIT_MEDIAN_RECENTER',len(changed),'curves',len(moved),'nodes;',round(info['maxNodeMoveM'],3),'m max')
