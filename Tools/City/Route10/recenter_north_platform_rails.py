#!/usr/bin/env python3
"""Bounded pair recenter for the actual North authored west boarding platform.
The true 7.05m road median had the west native track on a motor carriageway.
Follow actual authored Sample/Across/At inner-edge target sections instead of
raw OSM geometry. Keep previous stop s308..338 and all other graph geometry,
vehicle profiles, authored road layers and Y unchanged. Pair transition is C1.
Usage: recenter_north_platform_rails.py IN_ASSET IN_PLAN MEDIAN_SAMPLES OUT_ASSET OUT_PLAN REPORT
"""
import bisect,json,math,re,sys,hashlib
from pathlib import Path
src,plan,table,dest,outplan,report=map(Path,sys.argv[1:]);p=json.loads(plan.read_text());T=json.loads(table.read_text());txt=src.read_text();head,tail=txt.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M);V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];new=list(nodes);f=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1];E=[k for k,b in enumerate(blocks[1:]) if f(b,'route')=='10'];assert len(E)==len(p['points']);idx={k:i for i,k in enumerate(E)};graph={k:(int(blocks[k+1].splitlines()[0]),int(f(blocks[k+1],'b'))) for k in E};U=T['forward'];U=tuple(v/math.hypot(*U) for v in U);N=(U[1],-U[0]);ORIG=T['origin'];dot=lambda a,b:sum(x*y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));flat=lambda p:(p[0],p[2]);S=lambda p:dot(sub(p,ORIG),U);L=lambda p:dot(sub(p,ORIG),N);station=lambda p:S(flat(p));lat=lambda p:L(flat(p))
class Target:
 def __init__(self,k):
  q=sorted((S(r[k]),L(r[k])) for r in T['rows']);self.x,self.y=zip(*q);self.m=[]
  for i in range(len(q)):
   a,b=max(0,i-3),min(len(q)-1,i+3);self.m.append((self.y[b]-self.y[a])/max(1e-8,self.x[b]-self.x[a]))
 def at(self,s):
  i=max(0,min(len(self.x)-2,bisect.bisect_right(self.x,s)-1));h=self.x[i+1]-self.x[i];t=max(0,min(1,(s-self.x[i])/h));a,b=self.y[i:i+2];m,n=self.m[i:i+2];return (2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*h*m+(-2*t**3+3*t*t)*b+(t**3-t*t)*h*n,((6*t*t-6*t)*a+(-6*t*t+6*t)*b)/h+(3*t*t-4*t+1)*m+(3*t*t-2*t)*n
F={1:Target('eastTarget'),-1:Target('westTarget')}
def quintic(s,a,b):
 t=max(0.,min(1.,(s-a)/(b-a)));return t**3*(10+t*(-15+6*t)),30*t*t*(1-t)*(1-t)/(b-a)
def weight(s):
 a,da=quintic(s,351,397);b,db=quintic(s,429,469);return a*(1-b),da*(1-b)-a*db

def transform(P,side):
 s=station(P);q,dq=F[side].at(s);old=lat(P);w,dw=weight(s);delta=q-old;h=w*delta;return (round(P[0]+h*N[0],5),P[1],round(P[2]+h*N[1],5)),(w,dq,dw,delta)
def handle(P,H,side):
 _,(w,dm,dw,delta)=transform(P,side);ds=dot(flat(H),U);dl=dot(flat(H),N);dh=-w*dl+(w*dm+dw*delta)*ds;return round(H[0]+N[0]*dh,8),H[1],round(H[2]+N[1]*dh,8)
owned={};moved={};changed=[];fmt=lambda x:format(x,'.9g');vec=lambda q:'{x: '+fmt(q[0])+', y: '+fmt(q[1])+', z: '+fmt(q[2])+'}'
for k,(a,b) in graph.items():
 if not (999<=k<=1015 or 1485<=k<=1500):continue
 side=1 if k<1243 else -1
 for n in (a,b):
  P=nodes[n];w,dw=weight(station(P))
  if w<1e-9 and abs(dw)<1e-9:continue
  q,_=transform(P,side);assert abs(P[1]-.1)<.01,(k,P);new[n]=q;owned[n]=side
  if q!=P:moved[n]=dict(old=P,new=q,distance=math.dist(P,q),station=station(P),side=side)
for k,(a,b) in graph.items():
 if a not in owned and b not in owned:continue
 side=owned.get(a,owned.get(b));old=blocks[k+1];assert int(f(old,'authoredStage'))==0;u=handle(nodes[a],V(f(old,'from')),side) if a in owned else V(f(old,'from'));v=handle(nodes[b],V(f(old,'to')),side) if b in owned else V(f(old,'to'));row=p['points'][idx[k]];row.update(customCurve=True,from_=dict(x=u[0],y=u[1],z=u[2]),to=dict(x=v[0],y=v[1],z=v[2]));old=re.sub(r'^    from: .*$', '    from: '+vec(u),old,flags=re.M);old=re.sub(r'^    to: .*$', '    to: '+vec(v),old,flags=re.M);blocks[k+1]=old;changed.append(dict(edge=k,a=a,b=b,from_=u,to=v))
for k,(a,b) in graph.items():
 if a in moved:q=new[a];p['points'][idx[k]]['p']=dict(x=q[0],y=q[1],z=q[2])
n=-1
def repl(m):
 global n
 n+=1
 return '  - point: '+vec(new[n]) if n in moved else m.group(0)
head=re.sub(r'^  - point: \{[^}]+\}',repl,head,flags=re.M);dest.write_text(head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]));outplan.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n');info=dict(sourceSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),outputSHA256=hashlib.sha256(dest.read_bytes()).hexdigest(),name='North authored west platform s398–428',measuredSource=T['source'],taper=[351,397,429,469],protectedFirstStop=[308,338],targetSpacingM=3.45,maxNodeMoveM=max(v['distance'] for v in moved.values()),activeEdgeCount=len(changed),movedNodeCount=len(moved),changedEdges=changed,movedNodes={str(n):v for n,v in moved.items()},graphPreserved=True,allElevationExact=True,bedMetadataExact=True,decorativeRailsUnchanged=True);report.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n');print('NORTH_STOP_PAIR',len(changed),'curves',len(moved),'nodes;',round(info['maxNodeMoveM'],3),'m max')
