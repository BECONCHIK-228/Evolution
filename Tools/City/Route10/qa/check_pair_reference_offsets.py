import json,math,collections,sys
from pathlib import Path
s=json.loads(Path(sys.argv[1]).read_text());p=json.loads(Path(sys.argv[2]).read_text())
def grid(paths):
 d=collections.defaultdict(list)
 for path in paths:
  a=[(q['x'],q['z'])for q in path]
  for x,y in zip(a,a[1:]):
   for i in range(math.floor((min(x[0],y[0])-12)/24),math.floor((max(x[0],y[0])+12)/24)+1):
    for j in range(math.floor((min(x[1],y[1])-12)/24),math.floor((max(x[1],y[1])+12)/24)+1):d[i,j].append((x,y))
 return d
def dist(g,q):
 best=999
 for a,b in g[math.floor(q[0]/24),math.floor(q[1]/24)]:
  vx=b[0]-a[0];vz=b[1]-a[1];t=max(0,min(1,((q[0]-a[0])*vx+(q[1]-a[1])*vz)/max(1e-12,vx*vx+vz*vz)));best=min(best,math.hypot(a[0]+t*vx-q[0],a[1]+t*vz-q[1]))
 return best
for name,rows,paths in [('active',[v for v in p['probes'] if v['kind']=='rail'],[e['points']for e in s['edges']if e['route']==10]),('decorative',p['decorativeReferences'],[v['points']for v in s['decorative']])]:
 g=grid(paths);rows=[(dist(g,(v['x'],v['z'])),v)for v in rows];bad=[(d,v['x'],v['z'],v['radius'])for d,v in rows if d>v['radius']]
 print(name,'max',max(d for d,v in rows),'bad',len(bad),'examples',bad[:20])
