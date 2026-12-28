#!/usr/bin/env python3
import argparse,collections,math,json,re,os
from pathlib import Path
from analyze_pairs import norm,dot,project,vec,load,geometry_file
D=Path(os.environ.get('ROUTE10_INPUT_ROOT','/tmp/evolution-route10'));r=Path(os.environ.get('ROUTE10_REPO',str(Path.home()/'Evolution-Git')));rows=load(geometry_file(D,'kmc_roads_near.json'))
selected={75552104,34085594,93488559,1314423501,1287255803,1587072405,1314423500,459480474,105161343,34085863,216909311,1287255802,1076464653,1374243040}
main={75552104,1314423501,1287255803,1587072405,1314423500,105161343,216909311,1287255802}
q0=[(-15.089,132.93),(-2.11,147.53),(-1050.97,-172.29),(-1059.28,-176.4),(-1044.12,-143.05),(-1044.64,-145.27),(-1011.73,-144.46)]
rows=[x for x in rows if x['osm_id'] in selected and any(min(math.dist((p[0],p[2]),q) for q in q0)<65 for p in x['points'])]
# verify actual native widths and profiles from editable baseline. Guard detects future edits.
for row in rows:
 row['ps']=[(p[0],p[2]) for p in row['points']];row['profile']=False
text=(r/'Game/Assets/City/ManualEdits.asset').read_text();edits=text.split('  roads:',1)[1].split('  surfaces:',1)[0]
for c in re.split(r'^  - ',edits,flags=re.M)[1:]:
 id=re.search(r'^(?:    )?id: (\S+)\s*$',c,re.M);xy=re.search(r'^    cell: \{x: (-?\d+), y: (-?\d+)\}',c,re.M)
 if not id or not xy:continue
 row=next((x for x in rows if str(x['kmc_id'])==id[1] and x['cell']==[int(xy[1]),int(xy[2])]),None)
 if row is None:continue
 w=re.search(r'^    width: ([\d.]+)',c,re.M);row['width']=float(w[1]) if w and float(w[1])>0 else row['width'];pv=re.search(r'^    profile:\n      rid: (-?\d+)',c,re.M);row['profile']=bool(pv and int(pv[1])>=0)
 pp=re.search(r'(?ms)^    points:(.*?)^    (?:width|footpath|profile|flatCoordinates|pavement):',c)
 if pp:
  ps=[(float(a)+1024*row['cell'][0],float(z)+1024*row['cell'][1])for a,y,z in re.findall(r'\{x: (-?[\d.]+), y: (-?[\d.]+), z: (-?[\d.]+)\}',pp[1])]
  if len(ps)>=2 and min(math.dist(ps[0],p) for p in row['ps'])<8:row['ps']=ps
 if row['profile']:
  tag=re.search(r'(?ms)^    - rid: '+pv[1]+r'\n.*?^      data:\n(.*?)(?=^    - rid:|\Z)',text)
  if tag:
   assert not re.search(r'^        smooth: 1$',tag[1],re.M)
   row['walkWidths']=[float((re.search(r'^        '+n+r': ([\d.]+)',tag[1],re.M) or [None,1.4])[1]) for n in ('left','right')]

def poly(row):
 ps=row['ps'];edges=[]
 for i,p in enumerate(ps):
  a=norm(ps[max(i-1,0)],p);b=norm(p,ps[min(i+1,len(ps)-1)]);a=(-a[1],a[0]);b=(-b[1],b[0]);u=norm((0,0),vec(a,b));edges.append(vec((0,0),u,row['width']/2/max(.45,dot(u,a),dot(u,b))))
 return [[vec(p,e,-1),vec(p,e),vec(q,f),vec(q,f,-1)] for p,q,e,f in zip(ps,ps[1:],edges,edges[1:])]
for row in rows:row['polys']=poly(row)
def inside(p,ps):
 b=False
 for q,r in zip(ps,ps[1:]+ps[:1]):
  if (q[1]>p[1])!=(r[1]>p[1]) and (p[0]<(r[0]-q[0])*(p[1]-q[1])/(r[1]-q[1])+q[0]):b=not b
 return b

def inner(p,ps):return inside(p,ps) and min(project(p,q,r)[0] for q,r in zip(ps,ps[1:]+ps[:1]))>.12

def at(ps,s,u):
 for a,b,j,k in zip(ps,ps[1:],s,s[1:]):
  if k+1e-8>=u:return vec(a,norm(a,b),u-j),norm(a,b)
 return ps[-1],norm(ps[-2],ps[-1])
for row in rows:
 ps=row['ps'];s=[0]
 for a,b in zip(ps,ps[1:]):s.append(s[-1]+math.dist(a,b))
 if row['osm_id'] in main: sides=[-1] if row['osm_id'] in {75552104,1314423500,1287255803,216909311,1287255802,105161343} else []
 else:sides=[-1,1]
 for side in sides:
  hits=[];n=math.ceil(s[-1]/.32);h=row['width']/2
  for i in range(n):
   t=(i+.5)*s[-1]/n;p,v=at(ps,s,t)
   if min(math.dist(p,q) for q in q0)>36:continue
   vv=(-v[1],v[0]);samples=[vec(p,vv,side*(h+off))for off in (.08,.45,.9,1.33)]
   other=[]
   for q in rows:
    if q is row or q['osm_id']==row['osm_id']:continue
    if any(inner(x,pp) for pp in q['polys'] for x in samples):other.append(q['osm_id'])
   if other:hits.append((i,t,other))
  groups=[]
  for idx,t,other in hits:
   if not groups or idx>groups[-1][-1][0]+1:groups.append([])
   groups[-1].append((idx,t,other))
  for g in groups:
   t0=max(0,g[0][1]-.35);t1=min(s[-1],g[-1][1]+.35)
   if t1-t0<1.0:continue
   p0,_=at(ps,s,t0);p1,_=at(ps,s,t1);center,_=at(ps,s,(t0+t1)/2)
   print(row['osm_id'], row['kmc_id'],row['cell'],row['width'],row['profile'],'side',side,'length',round(t1-t0,2),'from/to',tuple(round(x,2)for x in p0),tuple(round(x,2)for x in p1),'center',tuple(round(x,3)for x in center),'radius',round((t1-t0)/2,3),'other', sorted({x for _,_,lst in g for x in lst}))
