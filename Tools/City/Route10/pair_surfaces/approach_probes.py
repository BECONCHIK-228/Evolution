#!/usr/bin/env python3
import argparse,contextlib,io,json,math,runpy
from pathlib import Path
HERE=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
with contextlib.redirect_stdout(io.StringIO()):ns=runpy.run_path(str(HERE/'approach_audit.py'))
rows=ns['rows'];vec=ns['vec'];norm=ns['norm'];inner=ns['inner'];at=ns['at'];project=ns['project'];m=json.loads(a.manifest.read_text())['masks'];out=[]
for f in m:
 if f['side']==0:continue
 row=next(x for x in rows if str(x['kmc_id'])==f['id'] and x['cell']==f['cell']);ps=row['ps'];s=[0]
 for u,v in zip(ps,ps[1:]):s.append(s[-1]+math.dist(u,v))
 p0=f['center'];c=min(((project(p0,x,y)[0],s[i]+project(p0,x,y)[1]*math.dist(x,y))for i,(x,y) in enumerate(zip(ps,ps[1:]))))[1];lo=max(0,c-f['radius']);hi=min(s[-1],c+f['radius']);pts=[]
 if row['osm_id'] in ns['main'] and (row['osm_id'] not in {75552104,1314423500,1287255803,216909311,1287255802,105161343} or f['side']!=-1):continue
 for i in range(1,10):
  q,v=at(ps,s,lo+(hi-lo)*i/10);vv=(-v[1],v[0]);h=row['width']/2
  for off in (.08,.55,.95):
   x=vec(q,vv,f['side']*(h+off));other=[]
   for k in rows:
    if k['osm_id']==row['osm_id'] or k['osm_id'] not in f['other']:continue
    if any(inner(x,pp) for pp in k['polys']):other.append(k['kmc_id'])
   if other:pts.append(dict(world=[round(x[0],4),round(x[1],4)],ownerId=f['id'],ownerCell=f['cell'],side=f['side'],offsetBeyondRoad=off,underlyingRoadIds=other,expectAsphalt=.075,maxObstructionY=.115 if row['osm_id'] in ns['main'] or row['profile'] else .095))
 # choose best one near curb and sidewalk, avoid overlong QA output
 for off in (.08,.55,.95):
  pool=[p for p in pts if p['offsetBeyondRoad']==off];
  if pool:out.append(pool[len(pool)//2])
a.out.write_text(json.dumps({'positiveAsphaltNoRaisedSidewalk':out},indent=2)+'\n');print('exact positive overlap probes',len(out))
