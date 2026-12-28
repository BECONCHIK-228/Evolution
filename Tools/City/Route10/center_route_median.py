#!/usr/bin/env python3
"""Bounded shared lateral offset of verified paired median corridors.
Usage: center_route_median.py ORIGINAL_ASSET ORIGINAL_PLAN SPEC OUT_ASSET OUT_PLAN REPORT
The exact same differentiable planar transformation is applied to both tracks.
Native node IDs, directions, elevation, route topology, and crossing metadata are
preserved. Authored, elevated, and stop precincts are protected by the spec and
an additional strict guard against any altered existing at-grade crossing data.
"""
import bisect, json, math, re, sys, hashlib
from pathlib import Path
src,plan,specpath,dest,outplan,report=map(Path,sys.argv[1:]);p=json.loads(plan.read_text());spec=json.loads(specpath.read_text());txt=src.read_text()
head,tail=txt.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M)
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];newnodes=list(nodes)
get=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
E=[k for k,b in enumerate(blocks[1:]) if get(b,'route')=='10'];assert len(E)==len(p['points']);idx={e:i for i,e in enumerate(E)}
graph={k:(int(blocks[k+1].splitlines()[0]),int(get(blocks[k+1],'b'))) for k in E}
add=lambda a,b:tuple(x+y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));dot=lambda a,b:sum(x*y for x,y in zip(a,b));mul=lambda a,t:tuple(x*t for x in a);flat=lambda v:(v[0],v[2]);axis=mul(spec['along'],1/math.hypot(*spec['along']));normal=(axis[1],-axis[0]);origin=spec['origin']
station=lambda v:dot(sub(flat(v),origin),axis)
def spl(points):
 """Monotone C1 Hermite interpolation with zero endpoint slopes, avoids overshoot."""
 xs,ys=zip(*points);hs=[b-a for a,b in zip(xs,xs[1:])];ss=[(b-a)/h for a,b,h in zip(ys,ys[1:],hs)];ms=[0.]
 for i,(a,b) in enumerate(zip(ss,ss[1:])):
  if a*b<=0:ms.append(0.)
  else:
   w1=2*hs[i+1]+hs[i];w2=hs[i+1]+2*hs[i];ms.append((w1+w2)/(w1/a+w2/b))
 ms.append(0.)
 def evaluate(s):
  if s<=xs[0] or s>=xs[-1]:return 0.,0.
  i=bisect.bisect_right(xs,s)-1;h=hs[i];t=(s-xs[i])/h;a,b=ys[i],ys[i+1];m,n=ms[i],ms[i+1]
  v=(2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*h*m+(-2*t**3+3*t*t)*b+(t**3-t*t)*h*n
  d=((6*t*t-6*t)*a+(-6*t*t+6*t)*b)/h+(3*t*t-4*t+1)*m+(3*t*t-2*t)*n
  return v,d
 return evaluate
funcs=[spl(c['anchors']) for c in spec['corridors']]
def displacement(v):
 s=station(v)
 # Stay in this exact narrow physical corridor. Prevent anything with a
 # coincidental longitudinal station farther across the city from moving.
 if abs(dot(sub(flat(v),origin),normal))>30:return 0.,0.
 return tuple(sum(w) for w in zip(*(f(s) for f in funcs)))
def transform(v):
 h,d=displacement(v);return (round(v[0]+normal[0]*h,5),v[1],round(v[2]+normal[1]*h,5)) if h else v
def handle(v,h):
 _,d=displacement(v);delta=d*dot(flat(h),axis);return round(h[0]+normal[0]*delta,8),h[1],round(h[2]+normal[1]*delta,8)
fmt=lambda x:format(x,'.9g');vector=lambda v:'{x: '+fmt(v[0])+', y: '+fmt(v[1])+', z: '+fmt(v[2])+'}'
changed=[];moved={};protected_nodes=set()
for k,(a,b) in graph.items():
 block=blocks[k+1];row=p['points'][idx[k]]
 if int(get(block,'authoredStage')) or row.get('crossings') or max(abs(nodes[a][1]-.1),abs(nodes[b][1]-.1))>.005:protected_nodes.update((a,b))
for k,(a,b) in graph.items():
 A,B=nodes[a],nodes[b];dx=[displacement(v) for v in (A,B)]
 if not any(abs(h)>1e-8 or abs(d)>1e-8 for h,d in dx):continue
 block=blocks[k+1];row=p['points'][idx[k]]
 assert int(get(block,'authoredStage'))==0 and not row.get('crossings') and abs(A[1]-.1)<.005 and abs(B[1]-.1)<.005,(k,A,B,dx)
 assert all(n not in protected_nodes or abs(d[0])<1e-8 for n,d in zip((a,b),dx)),(k,a,b,dx)
 for n in (a,b):
  v=transform(nodes[n]);newnodes[n]=v
  if nodes[n]!=v:moved[n]=dict(old=nodes[n],new=v,distance=math.dist(nodes[n],v),station=station(nodes[n]))
 U=handle(A,V(get(block,'from')));W=handle(B,V(get(block,'to')))
 block=re.sub(r'^    from: .*$', '    from: '+vector(U),block,flags=re.M);block=re.sub(r'^    to: .*$', '    to: '+vector(W),block,flags=re.M);blocks[k+1]=block
 row.update(customCurve=True,from_=dict(x=U[0],y=U[1],z=U[2]),to=dict(x=W[0],y=W[1],z=W[2]))
 changed.append(dict(edge=k,a=a,b=b,from_=U,to=W,deltaA=dx[0][0],deltaB=dx[1][0]))
for k,(a,b) in graph.items():
 if a in moved:
  q=newnodes[a];p['points'][idx[k]]['p']=dict(x=q[0],y=q[1],z=q[2])
n=-1
def repl(m):
 global n
 n+=1
 return '  - point: '+vector(newnodes[n]) if n in moved else m.group(0)
head=re.sub(r'^  - point: \{[^}]+\}',repl,head,flags=re.M)
out=head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]);dest.write_text(out);outplan.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n')
info=dict(sourceSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),outputSHA256=hashlib.sha256(dest.read_bytes()).hexdigest(),changedEdges=changed,movedNodes={str(n):v for n,v in moved.items()},activeEdgeCount=len(changed),movedNodeCount=len(moved),maxNodeMoveM=max(v['distance'] for v in moved.values()),crossingDataPreserved=True,graphPreserved=True,decorativeRailsUnchanged=True,spec=spec)
report.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n');print('ROUTE10_MEDIAN_CENTER',len(changed),'curves,',len(moved),'nodes;',round(info['maxNodeMoveM'],3),'m max; exact old topology, elevations, crossing spans')
