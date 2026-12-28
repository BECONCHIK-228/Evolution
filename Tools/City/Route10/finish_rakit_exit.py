#!/usr/bin/env python3
"""One measured Rakit exit cross-section repair on final metadata-bearing graph.
A compact shared lateral offset removes the left ballast/road conflict at actual
Unity test G1147@0.9. Only one ~56m region is touched; the corrected Rakit median
core, fixed stations, guardrails, bridge and bed metadata remain unchanged.
Usage: finish_rakit_exit.py IN_ASSET IN_PLAN OUT_ASSET OUT_PLAN REPORT
"""
import json,math,re,sys,hashlib
from pathlib import Path
src,plan,dest,outplan,report=map(Path,sys.argv[1:]);p=json.loads(plan.read_text());txt=src.read_text();head,tail=txt.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M);V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];new=list(nodes);f=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1];E=[k for k,b in enumerate(blocks[1:]) if f(b,'route')=='10'];assert len(E)==len(p['points']);idx={k:i for i,k in enumerate(E)};graph={k:(int(blocks[k+1].splitlines()[0]),int(f(blocks[k+1],'b'))) for k in E};U=(-.3837,.9235);U=tuple(v/math.hypot(*U) for v in U);N=(U[1],-U[0]);ORIG=(1153.1055908203125,3509.051513671875);dot=lambda a,b:sum(x*y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));flat=lambda p:(p[0],p[2]);station=lambda p:dot(sub(flat(p),ORIG),U)
def quintic(s,a,b):
 t=max(0.,min(1.,(s-a)/(b-a)));return t**3*(10+t*(-15+6*t)),30*t*t*(1-t)*(1-t)/(b-a)
def shift(v):
 s=station(v);a,da=quintic(s,-22,-3);b,db=quintic(s,3,33);return 1.10*a*(1-b),1.10*(da*(1-b)-a*db)
# Preserve both rails' common fixed normal displacement and their separate Y.
owned=set();moved={};changed=[];fmt=lambda x:format(x,'.9g');vec=lambda p:'{x: '+fmt(p[0])+', y: '+fmt(p[1])+', z: '+fmt(p[2])+'}'
for k,(a,b) in graph.items():
 if not (1143<=k<=1155 or 1348<=k<=1358):continue
 for n in (a,b):
  P=nodes[n];h,d=shift(P)
  if abs(h)<1e-8 and abs(d)<1e-8:continue
  q=(round(P[0]+h*N[0],5),P[1],round(P[2]+h*N[1],5));new[n]=q;owned.add(n)
  if q!=P:moved[n]=dict(old=P,new=q,distance=math.dist(P,q),station=station(P))
def handle(P,H):
 _,d=shift(P);w=d*dot(flat(H),U);return round(H[0]+N[0]*w,8),H[1],round(H[2]+N[1]*w,8)
for k,(a,b) in graph.items():
 if a not in owned and b not in owned:continue
 old=blocks[k+1];assert int(f(old,'authoredStage'))==0;u=handle(nodes[a],V(f(old,'from'))) if a in owned else V(f(old,'from'));v=handle(nodes[b],V(f(old,'to'))) if b in owned else V(f(old,'to'));row=p['points'][idx[k]];row.update(customCurve=True,from_=dict(x=u[0],y=u[1],z=u[2]),to=dict(x=v[0],y=v[1],z=v[2]));old=re.sub(r'^    from: .*$', '    from: '+vec(u),old,flags=re.M);old=re.sub(r'^    to: .*$', '    to: '+vec(v),old,flags=re.M);blocks[k+1]=old;changed.append(dict(edge=k,a=a,b=b,from_=u,to=v))
for k,(a,b) in graph.items():
 if a in moved:q=new[a];p['points'][idx[k]]['p']=dict(x=q[0],y=q[1],z=q[2])
n=-1
def repl(m):
 global n
 n+=1
 return '  - point: '+vec(new[n]) if n in moved else m.group(0)
head=re.sub(r'^  - point: \{[^}]+\}',repl,head,flags=re.M);dest.write_text(head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]));outplan.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n');info=dict(sourceSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),outputSHA256=hashlib.sha256(dest.read_bytes()).hexdigest(),case='G1147@0.9 actual native cross-section',center=ORIG,dir=U,normal=N,maxOffsetM=1.1,taper=[-22,-3,3,33],changedEdges=changed,movedNodes={str(n):v for n,v in moved.items()},activeEdgeCount=len(changed),movedNodeCount=len(moved),graphPreserved=True,allElevationExact=True,bedMetadataUnchanged=True,decorativeRailsUnchanged=True);report.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n');print('RAKIT_EXIT_FINISH',len(changed),'curves',len(moved),'nodes;',round(max(v['distance'] for v in moved.values()),3),'m max')
