#!/usr/bin/env python3
import argparse,json,re,math
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
r=(a.repo/'Game/Assets/City/ManualEdits.asset').read_text().split('  roads:\n')[1].split('  surfaces:\n')[0];F=(.452590,.891719);O=(675.1151,1394.116)
station=lambda p:(p[0]-O[0])*F[0]+(p[1]-O[1])*F[1]
add=lambda a,b,t=1:(a[0]+b[0]*t,a[1]+b[1]*t)
sub=lambda a,b:(a[0]-b[0],a[1]-b[1])
unit=lambda a,b:tuple(x/(math.dist(a,b)or 1)for x in sub(b,a))
right=lambda v:(v[1],-v[0]);roads={}
for b in re.split(r'^  - ',r,flags=re.M)[1:]:
 m=re.search(r'^    id: (.*)$',b,re.M);c=re.search(r'^    cell: \{x: (-?\d+), y: (-?\d+)\}',b,re.M)
 if not m or not c or m[1]not in ['258312743936','1363121982464','101240769536']or c.groups()!=('0','1'):continue
 pp=b.split('    points:\n',1)[1].split('    width:',1)[0];ps=[(float(x),float(z)+1024)for x,y,z in re.findall(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',pp)];w=float(re.search(r'^    width: (.*)$',b,re.M)[1]);roads[m[1]]=(ps,w)
north,nw=roads['258312743936'];south,sw=roads['1363121982464'];south=sorted(south+roads['101240769536'][0],key=station)
def sample(ps,s):
 for a,b in zip(ps,ps[1:]):
  p,q=station(a),station(b)
  if min(p,q)<=s<=max(p,q) and abs(p-q)>1e-8:return add(a,sub(b,a),(s-p)/(q-p))
 return min(ps,key=lambda p:abs(station(p)-s))
def at(ps,s,offset):return add(sample(ps,s),right(unit(sample(ps,s-.2),sample(ps,s+.2))),offset)
rows=[]
for i in range(650,951):
 s=i*.5;w=at(south,s,sw/2);e=at(north,s,-nw/2);v=unit(w,e);M=add(w,v,math.dist(w,e)/2);rows.append(dict(station=s,west=list(w),east=list(e),width=math.dist(w,e),center=list(M),westTarget=list(add(M,v,-1.725)),eastTarget=list(add(M,v,1.725)),westOutward=list(right(unit(sample(south,s+.2),sample(south,s-.2))))))
# Compare directly with known author geometry at the problematic platform start.
print('actual sample d=-.95, -.10 at398',at(south,398,sw/2+.95),at(south,398,sw/2+.1))
a.out.write_text(json.dumps(dict(origin=O,forward=F,source='CityShakhterovNorth.BuildShakhterovExtension + CityRaduga.Sample/Across/At, actual ManualEdits native road points',rows=rows),indent=2)+'\n')
