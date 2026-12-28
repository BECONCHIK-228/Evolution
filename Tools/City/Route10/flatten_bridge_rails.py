#!/usr/bin/env python3
"""Flat common Kuznetsky motor/rail bridge; independently rising tram flyover.
Usage: flatten_bridge_rails.py ASSET PLAN REPORT SAMPLE_JSON
Updates the two already-staged native files in place. The approved independent
flyover profile depends on z, not the old combined river rise. Horizontal cubic
controls, node identities, graph topology, bedding and unrelated track heights
are untouched. Analytic endpoint derivatives keep vertical joins C1.
"""
import json,math,re,sys,hashlib
from pathlib import Path
assetpath,planpath,reportpath,samplepath=map(Path,sys.argv[1:]);source=assetpath.read_bytes();asset=source.decode();plan=json.loads(planpath.read_text());head,tail=asset.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M)
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];new=list(nodes);f=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1];E={};ids=[];start=3+plan['direction2']
for i,b in enumerate(blocks[1:]):
 if f(b,'route')!='10':continue
 a,d=int(b.splitlines()[0]),int(f(b,'b'));E[i]=(a,d,V(f(b,'from')),V(f(b,'to')),int(f(b,'authoredStage')));ids.append(i)
idx={e:i for i,e in enumerate(ids)};assert len(ids)==len(plan['points'])
def domain(p):return -2160<p[0]<-1510 and -2410<p[2]<-1390
def y(p):
 if not domain(p):return p[1]
 t=max(0.,min(1.,(p[2]+1642.)/227.));return .1+5.70*max(0.,math.sin(math.pi*t))**1.5

def slope(p):
 if not domain(p) or not -1642.<p[2]<-1415.:return 0.
 t=(p[2]+1642.)/227.;return 5.70*1.5*math.pi/227.*math.sqrt(max(0.,math.sin(math.pi*t)))*math.cos(math.pi*t)
for i,p in enumerate(nodes):
 if domain(p):new[i]=(p[0],round(y(p),5),p[2])
# Complete exactly the physical elevated/flat bridge corridor, including the
# first flat edge approaching and exiting the raised flyover; no stop moves.
fmt=lambda v:format(v,'.9g');vec=lambda p:'{x: '+fmt(p[0])+', y: '+fmt(p[1])+', z: '+fmt(p[2])+'}'
changed=[];samples={str(i):[] for i in (0,1)}
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def curve(C,t):
 u=1-t;return tuple(u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(*C))
for i,(a,b,U,W,stage) in E.items():
 A,B=new[a],new[b]
 if not domain(A) and not domain(B):continue
 assert stage==0,(i,A,B,stage)
 # Both adjacent sides at the corridor boundary already lie on flat ground.
 if not domain(A):assert abs(A[1]-.1)<.01,(i,A)
 if not domain(B):assert abs(B[1]-.1)<.01,(i,B)
 u=(U[0],round(slope(A)*U[2],8),U[2]);w=(W[0],round(slope(B)*W[2],8),W[2]);C=(A,add(A,u),add(B,w),B)
 block=blocks[i+1];row=plan['points'][idx[i]]
 if A!=nodes[a] or B!=nodes[b] or abs(U[1]-u[1])>1e-8 or abs(W[1]-w[1])>1e-8:
  # The entire corridor is grade-separated/no existing at-grade crossing profile.
  assert not row.get('crossings'),(i,row)
  block=re.sub(r'^    from: .*$', '    from: '+vec(u),block,flags=re.M);block=re.sub(r'^    to: .*$', '    to: '+vec(w),block,flags=re.M);blocks[i+1]=block
  row.update(customCurve=True,from_=dict(x=u[0],y=u[1],z=u[2]),to=dict(x=w[0],y=w[1],z=w[2]));changed.append(dict(edge=i,a=a,b=b,oldA=nodes[a],newA=A,oldB=nodes[b],newB=B,from_=u,to=w))
 n=max(1,math.ceil(sum(math.dist(p,q) for p,q in zip(C,C[1:]))/.45));samples[str(0 if i<start else 1)].extend(dict(edge=i,t=j/n,p=curve(C,j/n)) for j in range(n))
for k,(a,b,U,W,stage) in E.items():
 if nodes[a]!=new[a]:v=new[a];plan['points'][idx[k]]['p']=dict(x=v[0],y=v[1],z=v[2])
i=-1
def repl(m):
 global i
 i+=1
 return '  - point: '+vec(new[i]) if new[i]!=nodes[i] else m.group(0)
head=re.sub(r'^  - point: \{[^}]+\}',repl,head,flags=re.M);assetpath.write_text(head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]));planpath.write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':'))+'\n')
info=dict(sourceSHA256=hashlib.sha256(source).hexdigest(),outputSHA256=hashlib.sha256(assetpath.read_bytes()).hexdigest(),profile='rail base y=.1+5.7*sin(pi*clamp((z+1642)/227))^1.5; ordinary river rail deck flat .1',changedEdges=changed,changedEdgeCount=len(changed),nodeCount=sum(a!=b for a,b in zip(nodes,new)),allXZExact=True,graphPreserved=True,flyoverRiseM=5.7)
reportpath.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n');samplepath.write_text(json.dumps(samples,separators=(',',':'))+'\n');print('ROUTE10_FLAT_RIVER_RAIL',len(changed),'curves;',info['nodeCount'],'nodes; independent flyover rise 5.70m; no XZ/graph changes')
