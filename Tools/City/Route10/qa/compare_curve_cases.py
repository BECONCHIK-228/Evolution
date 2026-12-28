import sys,json,math,statistics
before,after,cases=[json.load(open(p)) for p in sys.argv[1:]]
xz=lambda p:(p['x'],p['z'])
xyz=lambda p:(p['x'],p['y'],p['z'])
def path(d,a,b):
 q=[xz(p) for e in d['edges'][min(a,b):max(a,b)] for p in e['points'][:-1]]+[xz(d['edges'][max(a,b)-1]['points'][-1])]
 return q if a<b else q[::-1]
def rs(q,step=.55):
 result=[q[0]];remain=step
 for a,b in zip(q,q[1:]):
  L=math.dist(a,b)
  if L<=1e-8:continue
  t=remain
  while t<=L:
   result.append(tuple(x+(y-x)*t/L for x,y in zip(a,b)));t+=step
  remain=t-L
 return result
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def angle(a,b):return abs((math.atan2(a[1],a[0])-math.atan2(b[1],b[0])+math.pi)%(2*math.pi)-math.pi)
def proj(p,a,b):
 v=sub(b,a);den=sum(q*q for q in v);t=max(0,min(1,sum((x-y)*d for x,y,d in zip(p,a,v))/den)) if den else 0
 return math.dist(p,tuple(x+t*d for x,d in zip(a,v)))
def curv(a):
 p=rs(a);k=[angle(sub(b,a),sub(c,b))/.55 for a,b,c in zip(p,p[1:],p[2:])];assert len(k)>10
 return dict(radius=1/max(k),tight=sum(x>.1 for x in k),rough=sum(abs(x-y) for x,y in zip(k,k[1:])))
def space(a,b):
 d=[min(proj(p,x,y) for x,y in zip(b,b[1:])) for p in rs(a,1.)]
 return dict(min=min(d),max=max(d),std=statistics.pstdev(d),spread=max(d)-min(d))
def counterpart(d,k):
 if k['kind']=='active':return path(d,k['b0'],k['b1'])
 dec=[xz(p) for p in d['decorative'][0]['points']]
 ends=k['F']['ends'][2:];idx=[min(range(len(dec)),key=lambda i:math.dist(dec[i],v)) for v in ends]
 assert all(math.dist(dec[i],v)<.3 for i,v in zip(idx,ends)),f'Boundary endpoint not preserved at {k["name"]}'
 i,j=idx;q=dec[min(i,j):max(i,j)+1];return q if i<j else q[::-1]
allow=set()
for k in cases:
 allow.update(range(k['i']-1,k['j']+1))
 if k['kind']=='active':allow.update(range(min(k['b0'],k['b1'])-1,max(k['b0'],k['b1'])+1))
allow.update([2276,2279,2280,1820])
assert len(before['edges'])==len(after['edges'])
changed=[]
for u,v in zip(before['edges'],after['edges']):
 for k in ('index','a','b','route','authoredStage','bed'):assert u[k]==v[k],f'Original graph/profile assignment changed {u["index"]}:{k}'
 if any(math.dist(xyz(u[x]),xyz(v[x]))>1e-5 for x in ('start','end','from','to')):
  changed.append(u['index']);assert u['index']>=3 and u['route']==10 and u['authoredStage']==0 and u['index'] in allow,f'Unrelated path changed {u["index"]}'
assert changed
report=dict(changedEdges=changed,unchangedEdges=len(before['edges'])-len(changed),cases=[])
for k in cases:
 ob=path(before,k['i'],k['j']);na=path(after,k['i'],k['j']);oc=counterpart(before,k);nc=counterpart(after,k)
 def M(x,y):return dict(A=curv(x),B=curv(y),AtoB=space(x,y),BtoA=space(y,x))
 old,new=M(ob,oc),M(na,nc);dev=max(space(na,ob)['max'],space(nc,oc)['max'])
 report['cases'].append(dict(name=k['name'],before=old,after=new,maxLocalDeviationM=dev))
print(json.dumps(report,indent=2))
for r in report['cases']:
 x,y=r['before'],r['after'];name=r['name']
 assert min(y['A']['radius'],y['B']['radius'])>=1.10*min(x['A']['radius'],x['B']['radius']),f'Pair still too sharp: {name}'
 assert min(y['A']['radius'],y['B']['radius'])>9.5,f'Unsafe local curve remains: {name}'
 assert y['A']['tight']+y['B']['tight']<=x['A']['tight']+x['B']['tight'],f'Sharp intervals increased in {name}'
 assert y['AtoB']['spread']<x['AtoB']['spread'] and y['BtoA']['spread']<x['BtoA']['spread'],f'Pair spacing not more consistent: {name}'
 assert r['maxLocalDeviationM']<2.1,f'Alignment departed unusually far from reference: {name}'
print('ROUTE10_SMOOTH_CASES_PASS')
