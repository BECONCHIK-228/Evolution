#!/usr/bin/env python3
"""Create Unity's editor input from the surveyed, directed route (incl. both turnbacks).
Invocation: python3 prepare_rails.py route.json road_manifest.json project_root destination.json.
The surveyed route and source roads are in the same local X/Z metres as the game.
"""
import bisect, json, math, runpy, sys
from pathlib import Path
route_file, roads_file, root, destination = map(Path,sys.argv[1:])
read=lambda p: json.loads(p.read_text())
r=read(route_file); roads=read(roads_file)['checks']
stage=root/'Tools/City'
s2=read(stage/'TsimlyanskayaStage/junction_meta.json')
s3=read(stage/'MinersSouthStage/miners_meta.json')
s1=read(stage/'RadugaSouthStage/raduga_stage_source.json')
# Same physical paired axes as the stage1 steel, including both sockets.
raduga_axis=runpy.run_path(str(stage/'RadugaSouthStage/raduga_reservation.py'))['rail_x']
orig=s1['origin'];F=s1['forward'];R=s1['right'];L=s1['length']; gains=[R,F]
def tod(p):
 d=[p[0]-orig[0],p[1]-orig[1]];return sum(a*b for a,b in zip(d,R)),-sum(a*b for a,b in zip(d,F))
def world(x,t):
 return [orig[i]+x*R[i]-t*F[i] for i in range(2)]
def ss(x):
 x=min(1.,max(0.,x));return x*x*(3-2*x)
def interpolate(table,t):
 j=bisect.bisect_right(table,t,key=lambda p:p[1]) if sys.version_info>=(3,10) else bisect.bisect_right([p[1] for p in table],t)
 if j==0:return table[0][0]
 if j==len(table):return table[-1][0]
 x,a=table[j-1];y,b=table[j];return x+(y-x)*(t-a)/(b-a)
def authored(p,di):
 x,t=tod(p)
 if not (-18<t<705 and abs(x)<15):return p,0,.1
 k=1-di
 if 0<=t<L:
  x=raduga_axis((-1,1)[k],t)
  return world(x,t),1,.104-.034
 if L<=t<400:
  return world(interpolate(s2['rail_routes'][k],t),t),2,.102-.034
 if 400<=t<=675:
  return world(interpolate(s3['rail_routes'][k],t),t),3,.105-.034
 if t>675:
  u=(t-675)/30
  h=(2*u**3-3*u*u+1)*s3['rail_end_shift'][k]+(u**3-2*u*u+u)*30*(-.005331652)
  return world(x+h,t),0,.1
 # C1 blend into measured authored station 0 as same downstream OSM line.
 amt=ss((t+18)/18)
 return world(x+(raduga_axis((-1,1)[k],0)-x)*amt,t),0,.1
spatial={}
for j in roads:
 k=math.floor(j['x']/30),math.floor(j['z']/30)
 spatial.setdefault(k,[]).append(j)
def nearby(p):
 k=math.floor(p[0]/30),math.floor(p[1]/30)
 cand=(q for i in (-1,0,1) for j in (-1,0,1) for q in spatial.get((k[0]+i,k[1]+j),()))
 return min(cand,key=lambda q:(q['x']-p[0])**2+(q['z']-p[1])**2,default={})
bridge={s['wayId'] for s in r['segments'] if s['tags'].get('bridge')=='yes'}
def river(p):
 return 6.4*ss((p[1]+2385.)/127.)*ss((-1540.-p[1])/133.) if -2150.<=p[0]<=-1540. else 0.
def lift(w,p):
 if w in (321887565,82507414):
  return river(p)+5.70*max(0.,math.sin(math.pi*max(0.,min(1.,(p[1]+1642.)/227.))))**1.5
 return river(p)
def classification(p,w,di):
 pt,st,y=authored(p,di);near=nearby(p)
 # Surveyed surfaces in the detailed Shakhterov corridor are paved, not exposed sleepers.
 x,t=tod(p)
 m=1 if w in bridge or st or (abs(x)<17 and -1500<t<705) else 0 if near.get('embedded') else 2
 return st,m
out=[]; directions=[]
for tr in r['tracks']:
 di=tr['direction']; directions.append(len(out)); pp=tr['points']
 for i,(a,b,w) in enumerate(zip(pp,pp[1:],tr['wayIds'])):
  x,t=tod(a);xx,tt=tod(b)
  length=math.dist(a,b); isstage=min(t,tt)<705 and max(t,tt)>-18 and min(abs(x),abs(xx))<16
  # The city flattens relief. Redistribute nodes on bridges and both terminal curves.
  n=max(1,math.ceil(length/(4.8 if w in bridge or isstage or (min(a[0],b[0])<=-1540 and max(a[0],b[0])>=-2150 and min(a[1],b[1])<=-1540 and max(a[1],b[1])>=-2385) else 14.8)))
  cuts={j/n for j in range(n+1)}
  if isstage and abs(t-tt)>1e-8:
   for mark in (-18,0,L,400,675,705):
    f=(mark-t)/(tt-t)
    if .00001<f<.99999:cuts.add(f)
  if abs(a[1]-b[1])>1e-8:
   f=(1024-a[1])/(b[1]-a[1])
   if .00001<f<.99999:cuts.add(f)
  cs=sorted(cuts)
  for f,g in zip(cs,cs[1:]):
   p=[u+(v-u)*f for u,v in zip(a,b)];mid=[u+(v-u)*(f+g)/2 for u,v in zip(a,b)]
   q,st,y=authored(p,di);stageId,bed=classification(mid,w,di)
   out.append(dict(p=dict(x=round(q[0],4),y=round(y+lift(w,p),5),z=round(q[1],4)),bed=bed,stage=stageId))
# Never feed an essentially coincident source and boundary sample into Connect.
D=lambda a,b:math.dist(tuple(a['p'].values()),tuple(b['p'].values()))
filtered=[]
for i,e in enumerate(out):
 if not filtered or D(filtered[-1][1],e)>.31:filtered.append((i,e))
 elif e['stage']!=filtered[-1][1]['stage']:filtered[-1]=(i,e)
if D(filtered[0][1],filtered[-1][1])<=.31:filtered.pop()
second=next(j for j,(i,e) in enumerate(filtered) if i>=directions[1])
data=dict(route=10,source=r['source']['url'],direction2=second,points=[e for i,e in filtered])
destination.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
from collections import Counter
print('ROUTE10_RAIL_INPUT',len(filtered),'outbound',second,'stages',dict(Counter(e['stage'] for _,e in filtered)),'beds',dict(Counter(e['bed'] for _,e in filtered)))
