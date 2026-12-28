#!/usr/bin/env python3
"""Replace only verified paired bend geometry, keeping every native edge ID and connection.
Usage: smooth_route_geometry.py RAIL_ASSET RAIL_PLAN FITS_JSON OUT_ASSET OUT_PLAN REPORT
The original OSM coordinates remain available as source; these are visually coherent
matched game curves, not a purported rail-engineering survey.
"""
import json,re,math,sys
from pathlib import Path
from smooth_curve_fit import *
src,plan,defs,dest,outplan,report=map(Path,sys.argv[1:])
read=lambda p:json.loads(p.read_text())
p=read(plan);points=p['points'];specs=read(defs);asset=src.read_text()
head,tail=asset.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M)
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')]
get=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
edges=[k for k,b in enumerate(blocks[1:]) if get(b,'route')=='10'];assert len(edges)==len(points)
idx={e:i for i,e in enumerate(edges)}
graph={k:(int(blocks[k+1].splitlines()[0]),int(get(blocks[k+1],'b'))) for k in edges}
old={k:dict(a=nodes[a],b=nodes[b],from_=V(get(blocks[k+1],'from')),to=V(get(blocks[k+1],'to'))) for k,(a,b) in graph.items()}
fmt=lambda x:format(x,'.9g')
vector=lambda v:'{x: '+fmt(v[0])+', y: '+fmt(v[1])+', z: '+fmt(v[2])+'}'
changed={};moved={}
def pos(n):return (nodes[n][0],nodes[n][2])
def exact_hermite(f,sign,ta,tb):
 a=f(ta,sign);b=f(tb,sign)
 u=mul(fit_deriv(f,ta,sign),(tb-ta)/3);v=mul(fit_deriv(f,tb,sign),-(tb-ta)/3)
 return a,b,u,v
def fit_track(spec,sign,i0,i1):
 # i0->i1 may be the reverse of the graph direction.
 direction=1 if i1>i0 else -1
 order=list(range(i0,i1+direction,direction));ns=[graph[k][0] for k in order]
 f=fit(spec);samples=[f(j/1800,sign) for j in range(1801)]
 old_pts=[pos(n) for n in ns]
 assert math.dist(old_pts[0],samples[0])<.003 and math.dist(old_pts[-1],samples[-1])<.003
 ts=[0.]+[closest_parameter(f,sign,old_pts[j],samples) for j in range(1,len(ns)-1)]+[1.]
 # A cluster of extremely close OSM vertices cannot become a degenerate native
 # edge after smoothing: retain their relative chainage if nearest projections cross.
 if any(b<=a or math.dist(f(a,sign),f(b,sign))<.13 for a,b in zip(ts,ts[1:])):
  ds=[0.]
  for a,b in zip(old_pts,old_pts[1:]):ds.append(ds[-1]+math.dist(a,b))
  ts=[v/ds[-1] for v in ds]
 assert all(math.dist(f(a,sign),f(b,sign))>.11 for a,b in zip(ts,ts[1:]))
 for j,n in enumerate(ns[1:-1],1):
  xy=f(ts[j],sign);oldpos=pos(n);new=(round(xy[0],5),nodes[n][1],round(xy[1],5))
  moved[n]=dict(old=nodes[n],new=new,distance=math.dist(oldpos,xy),fit=spec['name'])
  nodes[n]=new
 for j,(ta,tb) in enumerate(zip(ts,ts[1:])):
  if direction>0:k=order[j];u0,u1=ta,tb
  else:k=order[j+1];u0,u1=tb,ta
  a,b,u,v=exact_hermite(f,sign,u0,u1)
  A,B=graph[k];assert math.dist(a,pos(A))<.003 and math.dist(b,pos(B))<.003
  prev=old[k]
  u=(round(u[0],7),prev['from_'][1],round(u[1],7));v=(round(v[0],7),prev['to'][1],round(v[1],7))
  b=blocks[k+1];b=re.sub(r'^    from: .*$', '    from: '+vector(u),b,flags=re.M);b=re.sub(r'^    to: .*$', '    to: '+vector(v),b,flags=re.M);blocks[k+1]=b
  row=points[idx[k]];row.update(p=dict(x=nodes[A][0],y=nodes[A][1],z=nodes[A][2]),customCurve=True,
   from_=dict(x=u[0],y=u[1],z=u[2]),to=dict(x=v[0],y=v[1],z=v[2]))
  changed[k]=dict(edge=k,from_=u,to=v,fit=spec['name'])
 for n in ns:
  # There is one predecessor/successor for each route node. Update plan points
  # at the starts of modified nodes without ever changing graph topology.
  pass
for spec in specs:
 fit_track(spec,1,spec['i'],spec['j'])
 if spec['kind']=='active':fit_track(spec,-1,spec['b0'],spec['b1'])
# A few short residual junction edges need equal-direction cubic arms of
# compatible length. The approved ratios come from a bounded numerical search
# of these exact native chords (max .022m curve deviation; no node moves).
# e2276 in particular is a high-degree fit approximation with unequal derivatives.
for k,fa,fb in ((2276,.44,.28),(2279,.42,.32),(2280,.32,.42),(1820,.42,.32)):
 a,b=graph[k];A=pos(a);B=pos(b);length=math.dist(A,B)
 block=blocks[k+1];oldU=V(get(block,'from'));oldV=V(get(block,'to'))
 U=mul(norm((oldU[0],oldU[2])),length*fa);V2=mul(norm((oldV[0],oldV[2])),length*fb)
 u=(round(U[0],7),oldU[1],round(U[1],7));v=(round(V2[0],7),oldV[1],round(V2[1],7))
 block=re.sub(r'^    from: .*$', '    from: '+vector(u),block,flags=re.M)
 block=re.sub(r'^    to: .*$', '    to: '+vector(v),block,flags=re.M);blocks[k+1]=block
 row=points[idx[k]];row.update(customCurve=True,from_=dict(x=u[0],y=u[1],z=u[2]),to=dict(x=v[0],y=v[1],z=v[2]))
 previous=changed.get(k,{})
 changed[k]=dict(edge=k,from_=u,to=v,fit=previous.get('fit','local_tangent_cleanup'),handleCleanup=True)
# Update plan nodes precisely, including the first untouched edge following a fit.
for k,(a,b) in graph.items():
 if a in moved:
  q=points[idx[k]];q['p']=dict(x=nodes[a][0],y=nodes[a][1],z=nodes[a][2])
# All original SerializedObject IDs/edges unaffected; replace moved node coordinates only.
n=-1
def replace_node(m):
 global n
 n+=1
 if n not in moved:return m.group(0)
 return '  - point: '+vector(nodes[n])
head=re.sub(r'^  - point: \{[^}]+\}',replace_node,head,flags=re.M)
out=head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:])
dest.write_text(out);outplan.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n')
info=dict(geometryFits=[dict(name=s['name'],activeRange=[s['i'],s['j']],oppositeRange=[s['b0'],s['b1']],oppositeKind=s['kind'],estimatedMetrics=s['metrics']) for s in specs],
 activeEdgeCount=len(changed),movedNodeCount=len(moved),maxNodeMoveM=max((v['distance'] for v in moved.values()),default=0),
 changedEdges=list(changed.values()),movedNodes={str(n):m for n,m in moved.items()},graphPreserved=True)
report.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
print('ROUTE10_SMOOTH_NATIVE',len(specs),'paired bends,',len(changed),'curves,',len(moved),'nodes, max movement',round(info['maxNodeMoveM'],3),'m; topology identical')
