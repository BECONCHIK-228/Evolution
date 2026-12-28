#!/usr/bin/env python3
"""Harmonize surveyed parallel-track pavement without moving any route control point.
Run after prepare_crossings.py:
  harmonize_beds.py NATIVE_ASSET RAIL_PLAN PAIR_SURVEY OUT_ASSET OUT_PLAN OUT_QA
The pair survey records verified opposing axes and actual same-road envelope contact.
Keep unrelated railways, grade-separated spans and existing authored stages intact.
"""
import json,math,re,sys,collections
from pathlib import Path
src,pl,survey,dest,outplan,qa=map(Path,sys.argv[1:])
read=lambda p:json.loads(p.read_text())
d=read(pl);pp=d['points'];rows=read(survey);N=len(pp);S=d['direction2']
flat=lambda o:(o['p']['x'],o['p']['z'])
dot=lambda a,b:a[0]*b[0]+a[1]*b[1]
sub=lambda a,b:(a[0]-b[0],a[1]-b[1])
norm=lambda a:tuple(x/max(1e-8,math.hypot(*a)) for x in a)
segs=[]
for i in range(N):
 a,b=flat(pp[i]),flat(pp[(i+1)%N]);l=math.dist(a,b);segs.append((a,b,l,norm(sub(b,a))))
asset=src.read_text();head,tail=asset.split('  edges:',1);blocks=re.split(r'^  - a: ',tail,flags=re.M)
field=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
edges=[k for k,b in enumerate(blocks[1:]) if field(b,'route')=='10']
assert len(edges)==N
indices={k:i for i,k in enumerate(edges)}
direct={indices[r[k]] for r in rows for k in ('i','j') if r['asphaltRoad'][0]<=.15}
# Do not harmonize arbitrary distant parallel infrastructure. Merge only short
# gaps within independently verified runs; extend to adjacent crossing boundaries.
def allowed(i):return 0<=i<N and pp[i]['stage']==0 and pp[i]['bed'] in (0,1,2)
assert all(allowed(i) for i in direct)
def fill(mark,limit=45):
 changed=set(mark)
 for low,high in ((0,S),(S,N)):
  ordered=sorted(i for i in mark if low<=i<high)
  for a,b in zip(ordered,ordered[1:]):
   if b==a+1:continue
   cand=list(range(a+1,b))
   if sum(segs[k][2] for k in cand)<=limit and all(allowed(k) for k in cand):changed.update(cand)
 return changed
mark=fill(direct)
def project(q,a,b):
 v=sub(b,a);t=max(0,min(1,dot(sub(q,a),v)/max(1e-8,dot(v,v))))
 return math.dist(q,(a[0]+v[0]*t,a[1]+v[1]*t)),t
def bins(a,b,pad,sz=20):
 for x in range(math.floor((min(a[0],b[0])-pad)/sz),math.floor((max(a[0],b[0])+pad)/sz)+1):
  for z in range(math.floor((min(a[1],b[1])-pad)/sz),math.floor((max(a[1],b[1])+pad)/sz)+1):yield x,z
sp=collections.defaultdict(list)
for i,(a,b,_,_) in enumerate(segs):
 for k in bins(a,b,9):sp[k].append(i)
expand=set(mark)
for i in mark:
 a,b,l,u=segs[i]
 for t in (0.,.20,.50,.80,1.):
  p=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
  candidates=[]
  for j in sp.get((math.floor(p[0]/20),math.floor(p[1]/20)),[]):
   if (i<S)==(j<S) or not allowed(j):continue
   c,e,_,v=segs[j];dist,q=project(p,c,e)
   if 1.8<dist<8 and dot(u,v)<-.9:candidates.append((dist,j))
  if candidates:expand.add(min(candidates)[1])
mark=fill(expand)
# Align material joints with an immediately adjacent at-grade corridor (where
# the road itself is asphalt). Bound this to ~one normal native edge per end.
for i in list(mark):
 for direction in (-1,1):
  j=i+direction
  if (i<S)==(j<S) and j not in mark and allowed(j) and pp[j].get('crossings'):
   if segs[j][2]<=16:mark.add(j)
assert len(mark)<=240 and sum(segs[i][2] for i in mark)<3100
checks=[]
for i in sorted(mark):
 old=pp[i]['bed'];pp[i]['bed']=1 # one common concrete style on BOTH tracks
 k=edges[i]+1
 before=blocks[k];blocks[k]=re.sub(r'^    bed: [0-9]+$', '    bed: 1',before,flags=re.M)
 if old!=1:
  checks.append(dict(edge=edges[i],oldBed=old,bed=1,lengthM=round(segs[i][2],3),x=pp[i]['p']['x'],z=pp[i]['p']['z']))
dest.write_text(head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]))
outplan.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
qa.write_text(json.dumps(dict(confirmedPairs=len(rows),directEdges=len(direct),harmonizedEdges=len(mark),changes=checks,
    bothDirectionsM=round(sum(segs[i][2] for i in mark),3)),ensure_ascii=False,indent=2)+'\n')
print('ROUTE10_MEDIAN_BED',len(rows),'confirmed opposite pair samples;',len(direct),'direct +',len(mark)-len(direct),'short transition edges;',
    len(checks),'native bed changes;',round(sum(segs[i][2] for i in mark),2),'m both ways; original geometry unchanged')
