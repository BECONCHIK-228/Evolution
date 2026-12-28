#!/usr/bin/env python3
import argparse,json,math
from pathlib import Path
from analyze_pairs import geometry_file,load
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();d=load(geometry_file(a.root,'kmc_roads_near.json'));ids=[34903646208,365260446720];F=(.452590,.891719);O=(675.1151,1394.116)
station=lambda p:(p[0]-O[0])*F[0]+(p[1]-O[1])*F[1]
axes=[sorted(set((x,z)for r in d if r['kmc_id']==i for x,y,z in r['points']),key=station)for i in ids]
def sample(ps,s):
 for x,y in zip(ps,ps[1:]):
  u=station(x);v=station(y)
  if u<=s<=v:return tuple(x[k]+(y[k]-x[k])*(s-u)/(v-u) for k in (0,1))
 return min(ps,key=lambda p:abs(station(p)-s))
def across(ps,s):
 x,y=sample(ps,s-.2),sample(ps,s+.2);l=math.dist(x,y);return ((y[1]-x[1])/l,-(y[0]-x[0])/l)
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def inset(s):return 1.5*smooth((s-1570)/30)*(1-smooth((s-2068)/20))
def q(p):return [round(float(z),4)for z in p]
rows=[];minimum=999
for s in range(1600,2069):
 cs=[sample(ps,s)for ps in axes];ns=[across(ps,s)for ps in axes];side=[1,-1];shift=inset(s);w=9-shift
 def P(k,t):return tuple(cs[k][j]+side[k]*ns[k][j]*(t+shift-4.5)for j in (0,1))
 def Old(k,t):return tuple(cs[k][j]+side[k]*ns[k][j]*(t-4.5)for j in (0,1))
 assert max(math.dist(P(k,w),Old(k,9)) for k in (0,1))<.0000001
 e=[P(k,0)for k in (0,1)];n=tuple((ns[0][j]+ns[1][j])*.5for j in (0,1));g=abs(sum((e[0][j]-e[1][j])*n[j]for j in (0,1)));minimum=min(minimum,g)
 if s%20!=0 and s not in (1668,1680,1780,1990,2000,2068):continue
 if abs(s-1761)<8 or 1724<=s<=1757 or 1767<=s<=1801:continue
 rows.append({'station':s,'insetPerRoad':shift,'twoLaneWidthM':w,'trackMedianWidthM':round(g,3),'center':q(tuple((e[0][j]+e[1][j])*.5for j in (0,1))),
  'roads':[{'id':ids[k],'laneCenters':[q(P(k,w*.25)),q(P(k,w*.75))],'newInnerEdge':q(P(k,0)),'sameOuterEdge':q(P(k,w)),'insideMotorRoadProbes':[q(P(k,.28)),q(P(k,w-.28))],'reclaimedNotMotorRoadProbe':q(Old(k,.5)),'outsideMotorRoadProbe':q(Old(k,9+.3))}for k in (0,1)]})
a.out.write_text(json.dumps({'minProjectedMedianWidthM':round(minimum,3),'coreStations':[1600,2068],'tapers':[[1570,1600],[2068,2088]],'probeRows':rows},indent=2)+'\n');print('core min projected median width',minimum,'probe rows',len(rows))
