"""Verify actual native snapshots against the bounded median centreline edit declaration."""
import math,json,sys
from pathlib import Path
before,after,manifest=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
def xyz(v):return (v['x'],v['y'],v['z'])
def xz(v):return (v['x'],v['z'])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mult(a,s):return tuple(x*s for x in a)
def min_radius(e):
 p=xz(e['start']);q=xz(e['end']);c=add(p,xz(e['from']));d=add(q,xz(e['to']))
 a=sub(c,p);b=sub(d,c);c1=sub(q,d);r=1e9
 for i in range(1001):
  t=i/1000;u=1-t;v=mult(add(add(mult(a,u*u),mult(b,2*u*t)),mult(c1,t*t)),3);w=mult(add(mult(sub(b,a),u),mult(sub(c1,b),t)),6)
  speed=math.hypot(*v);assert speed>1e-6,f"degenerate edge {e['index']}"
  k=abs(v[0]*w[1]-v[1]*w[0]);r=min(r,speed**3/k) if k>1e-12 else r
 return r
assert before['activeHash']==manifest['sourceSHA256'] and after['activeHash']==manifest['outputSHA256']
assert before['visualAssetHash']==after['visualAssetHash'] and before['decorative']==after['decorative']
assert len(before['edges'])==len(after['edges'])
changed=[];maxmove=0;worst=1e9;beforemin=1e9;small=0;rows=[]
for a,b in zip(before['edges'],after['edges']):
 for k in ('index','a','b','route','authoredStage','bed','railHeight'):assert a[k]==b[k],(a['index'],k)
 for k in ('start','end','from','to'):assert abs(a[k]['y']-b[k]['y'])<1e-6,(a['index'],k)
 delta=max(math.dist(xyz(a[k]),xyz(b[k])) for k in ('start','end','from','to'))
 if delta>1e-5:
  i=a['index'];assert a['route']==10 and a['authoredStage']==0 and (255<=i<=330 or 2177<=i<=2250),i
  changed.append(i);maxmove=max(maxmove,math.dist(xz(a['start']),xz(b['start'])),math.dist(xz(a['end']),xz(b['end'])))
  rr=min_radius(a);nn=min_radius(b);worst=min(worst,nn);beforemin=min(beforemin,rr);small+=nn<12;rows.append((i,rr,nn))
 else:
  assert a==b,('unrelated native bake changed',a['index'])
assert set(changed)=={r['edge'] for r in manifest['changedEdges']}
assert maxmove<4.1 and worst>=min(12,beforemin*.85), (maxmove,worst,beforemin)
print(json.dumps(dict(actualChangedEdges=len(changed),exactUnaffectedEdges=len(before['edges'])-len(changed),maxNativeNodeDeltaM=maxmove,minNativeRadiusBefore=beforemin,minNativeRadiusAfter=worst,sub12mChangedEdges=small,rows=rows),indent=2))
print('ROUTE10_MEDIAN_GEOMETRY_PASS')
