#!/usr/bin/env python3
"""Validate authored north boarding bay against exact final active rail cubics.
Native old road cross-sections computed by sample_native_north_median.py.
"""
import argparse,bisect,json,math,re,sys,hashlib
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--asset',type=Path,required=True);ap.add_argument('--samples',type=Path,required=True);ap.add_argument('--old-platforms',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--inset',type=float,default=.90);a=ap.parse_args()
# Local small index, exact horizontal distance to sampled cubic (0.12m chords).
text=a.asset.read_text();parse=lambda l:tuple(float(q)for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());nodes=[parse(l)for l in text.split('  edges:')[0].splitlines()if l.startswith('  - point: ')];segs=[]
for i,b in enumerate(re.split(r'^  - a: ',text.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]):
 def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
 if field('route')!='10':continue
 p=nodes[int(b.splitlines()[0])];q=nodes[int(field('b'))]
 if min(math.dist((p[0],p[2]),(849,1730)),math.dist((q[0],q[2]),(849,1730)))>185:continue
 u=tuple(x+y for x,y in zip(p,parse(field('from'))));v=tuple(x+y for x,y in zip(q,parse(field('to'))));last=(p[0],p[2]);N=max(2,math.ceil(math.dist(p,q)/.12))
 for j in range(1,N+1):
  t=j/N;s=1-t;w=tuple(s*s*s*x+3*s*s*t*y+3*s*t*t*z+t*t*t*w for x,y,z,w in zip(p,u,v,q));cur=(w[0],w[2]);dx=cur[0]-last[0];dz=cur[1]-last[1];L=dx*dx+dz*dz
  if L>1e-10:segs.append((last[0],last[1],dx,dz,L,i));last=cur
# Tiny 15m cell spatial bin, avoiding O(N) searches across all local rail segments.
from collections import defaultdict
grid=defaultdict(list)
for r in segs:
 x,z,dx,dz,L,i=r
 for xx in range(math.floor((min(x,x+dx)-15)/15),math.floor((max(x,x+dx)+15)/15)+1):
  for zz in range(math.floor((min(z,z+dz)-15)/15),math.floor((max(z,z+dz)+15)/15)+1):grid[(xx,zz)].append(r)
def dist(p):
 x,z=p;best=(1e6,-1,None)
 for X,Z,dx,dz,L,i in grid[(math.floor(x/15),math.floor(z/15))]:
  u=max(0,min(1,((x-X)*dx+(z-Z)*dz)/L));q=(X+dx*u,Z+dz*u);d=math.dist(p,q)
  if d<best[0]:best=d,i,q
 return best
D=json.load(open(a.samples))['rows'];ss=[r['station']for r in D]
def row(s):
 i=max(0,min(len(D)-2,bisect.bisect_right(ss,s)-1));t=(s-ss[i])/(ss[i+1]-ss[i]);lo,hi=D[i:i+2]
 lerp=lambda k:tuple(x+(y-x)*t for x,y in zip(lo[k],hi[k]));w=lerp('west');v=lerp('westOutward');l=math.hypot(*v);return w,(v[0]/l,v[1]/l)
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def inset(s):return a.inset*smooth((s-386)/12)*smooth((444-s)/16)
def at(s,d):p,v=row(s);return (p[0]+v[0]*d,p[1]+v[1]*d)
mins={'platform':(1e6,None),'guardrail':(1e6,None),'marker':(1e6,None),'firstPlatform':(1e6,None)}
def test(kind,p):
 d,i,q=dist(p)
 if d<mins[kind][0]:mins[kind]=(d,dict(point=p,nearest=q,edge=i))
for i in range(301):
 s=398+i*.1
 for t in range(10):test('platform',at(s,inset(s)-.95+.85*t/9))
for s in range(399,427,2):
 for t in range(21):
  for d in (-.06,.06):test('guardrail',at(s+2*t/20,inset(s+2*t/20)-.15+d))
for t in range(9):
 for d in (-.38,.38):test('marker',at(400-.12+.24*t/8,inset(400)-.55+d))
for p in json.load(open(a.old_platforms))['platforms'][0]['vertices']:test('firstPlatform',(p['x'],p['z']))
report=dict(graphSHA256=hashlib.sha256(a.asset.read_bytes()).hexdigest(),inset=a.inset,minMotorLaneWidth=(3*3.65-a.inset)/3,mins={k:dict(clearance=v[0],**v[1])for k,v in mins.items()},platformProbes=[dict(station=s,center=at(s,inset(s)-.525),inner=at(s,inset(s)-.95),outer=at(s,inset(s)-.10),topY=.24)for s in (398.25,403,413,423,427.75)])
a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));assert mins['platform'][0]>=1.60 and mins['guardrail'][0]>=1.60 and mins['marker'][0]>=1.60 and mins['firstPlatform'][0]>=1.40 and report['minMotorLaneWidth']>=3.1
