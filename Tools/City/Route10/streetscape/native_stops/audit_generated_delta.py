#!/usr/bin/env python3
"""Conservative proof unchanged generated 528 fixtures after local stop/rakit changes."""
import argparse,json,re,math,hashlib
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--before',type=Path,required=True);ap.add_argument('--after',type=Path,required=True);ap.add_argument('--fixture-audit',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
parse=lambda l:tuple(float(q)for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
def load(asset):
 txt=asset.read_text();ns=[parse(l)for l in txt.split('  edges:')[0].splitlines()if l.startswith('  - point: ')];rows={}
 for i,b in enumerate(re.split(r'^  - a: ',txt.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]):
  def fld(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
  if fld('route')!='10':continue
  p=ns[int(b.splitlines()[0])];q=ns[int(fld('b'))];u=tuple(x+y for x,y in zip(p,parse(fld('from'))));v=tuple(x+y for x,y in zip(q,parse(fld('to'))));rows[i]=[(x,z)for x,y,z in (p,u,v,q)]
 return rows
old,new=load(a.before),load(a.after);assert old.keys()==new.keys();changed={i:v for i,v in new.items()if v!=old[i]}
# Each cubic is exactly confined to the convex hull of its control points,
# therefore AABB bound is conservative and no sampling error can hide a hit.
def box(v):return min(x for x,z in v),min(z for x,z in v),max(x for x,z in v),max(z for x,z in v)
boxes={i:box(v)for i,v in changed.items()};items=json.load(open(a.fixture_audit))['rows'];D=[]
# Deliberately generous radius envelopes for all native model types. Largest
# 14m pad from its pivot and standard curb; 22m conservative for any curb.
radii={'TramPlatform':15,'Curb':22,'AccessWalk':5,'Zebra':10,'Shelter':3,'TrafficLight':.25,'CrossingSign':.4,'TramSign':.4,'BusSign':.4,'RoadKit/Lamp':.15}
for q in items:
 if q['kind']=='Zebra':continue
 x,y,z=q['p'];r=radii[q['kind']]
 d,i=min((math.hypot(max(lo-x,x-hi,0),max(lz-z,z-hz,0))-r,i)for i,(lo,lz,hi,hz)in boxes.items())
 D.append(dict(id=q['id'],kind=q['kind'],minDistanceBound=d,edge=i,p=q['p']))
report=dict(beforeSHA256=hashlib.sha256(a.before.read_bytes()).hexdigest(),afterSHA256=hashlib.sha256(a.after.read_bytes()).hexdigest(),changedXZEdges=len(changed),generatedFixtures=len(items),checkedNonpaint=len(D),closestConservative=sorted(D,key=lambda q:q['minDistanceBound'])[:10],unsafe=[r for r in D if r['minDistanceBound']<1.7])
a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));assert not report['unsafe']
