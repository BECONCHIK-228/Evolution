#!/usr/bin/env python3
'''Exact native source-axis/lane/platform probes following bounded stop recesses.
No code/project changes; provides positive/negative ray targets for Unity QA.'''
from pathlib import Path
import argparse,json,math,sys
p=argparse.ArgumentParser();p.add_argument('--kmc',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--previous',type=Path,required=True);p.add_argument('--road-out',type=Path,required=True);p.add_argument('--platform-out',type=Path,required=True);a=p.parse_args();d=json.loads(a.kmc.read_text());ids=[34903646208,365260446720];F=(.452590,.891719);O=(675.1151,1394.116)
station=lambda p:(p[0]-O[0])*F[0]+(p[1]-O[1])*F[1]
axes=[sorted(set((x,z)for r in d if r['kmc_id']==i for x,y,z in r['points']),key=station)for i in ids]
limits=[[1725,1756],[1768,1800]]
def sample(ps,s):
 for x,y in zip(ps,ps[1:]):
  u=station(x);v=station(y)
  if u<=s<=v:return tuple(x[k]+(y[k]-x[k])*(s-u)/(v-u) for k in (0,1))
 return min(ps,key=lambda p:abs(station(p)-s))
def across(ps,s):
 x,y=sample(ps,s-.2),sample(ps,s+.2);l=math.dist(x,y);return ((y[1]-x[1])/l,-(y[0]-x[0])/l)
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def common(s):return 1.5*smooth((s-1570)/30)*(1-smooth((s-2068)/20))
def extra(k,s):
 lo,hi=limits[k];return [.35,1][k]*smooth((s-lo+16)/16)*(1-smooth((s-hi)/16))
def inset(k,s):return common(s)+extra(k,s)
def P(k,s,d0):
 C=sample(axes[k],s);N=across(axes[k],s);sign=[1,-1][k];return tuple(C[j]+sign*N[j]*(d0+inset(k,s)-4.5)for j in(0,1))
def old(k,s,d0):
 C=sample(axes[k],s);N=across(axes[k],s);sign=[1,-1][k];return tuple(C[j]+sign*N[j]*(d0-4.5)for j in(0,1))
def q(p):return [round(float(z),4)for z in p]
def median(s):
 e=[P(k,s,0)for k in(0,1)];ns=[across(ps,s)for ps in axes];n=tuple((ns[0][j]+ns[1][j])*.5for j in(0,1));g=abs(sum((e[0][j]-e[1][j])*n[j]for j in(0,1)));return e,g
previous=json.loads(a.previous.read_text());stations=sorted(set(x['station'] for x in previous['probeRows'])|{1710,1718,1725,1732,1742,1753,1756,1766,1768,1774,1780,1788,1796,1800,1808,1815})
roads=[];vmin=999;laneMin=999
for s in range(1600,2069):
 _,g=median(s);vmin=min(vmin,g)
 for k in(0,1):
  w=9-inset(k,s);laneMin=min(laneMin,w*.5);assert w>=6.5-1e-8;assert math.dist(P(k,s,w),old(k,s,9))<1e-7
for s in stations:
 e,g=median(s);rows=[]
 for k in(0,1):
  sh=inset(k,s);w=9-sh
  rows.append({'id':ids[k],'insetPerRoad':sh,'additionalBoardingInset':round(extra(k,s),4),'twoLaneWidthM':w,'individualLaneWidthM':w/2,'laneCenters':[q(P(k,s,w*.25)),q(P(k,s,w*.75))],'newInnerEdge':q(P(k,s,0)),'sameOuterEdge':q(P(k,s,w)),'insideMotorRoadProbes':[q(P(k,s,.28)),q(P(k,s,w-.28))],'reclaimedNotMotorRoadProbe':q(old(k,s,.5)),'outsideMotorRoadProbe':q(old(k,s,9+.3))})
 roads.append({'station':s,'insetPerRoad':common(s),'twoLaneWidthM':min(r['twoLaneWidthM']for r in rows),'trackMedianWidthM':round(g,3),'center':q(tuple((e[0][j]+e[1][j])*.5for j in(0,1))),'roads':rows})
# Actual route centre-lines (0.20m max sample step) near both stops; use Bézier hull lengths.
plan=json.loads(a.plan.read_text())['points'];segs=[]
for i,r in enumerate(plan):
 t=plan[(i+1)%len(plan)];A=(r['p']['x'],r['p']['z']);B=(t['p']['x'],t['p']['z'])
 if min(abs(station(A)-1760),abs(station(B)-1760))>100 or min(math.dist(A,(1305,3040)),math.dist(B,(1305,3040)))>160:continue
 U=(A[0]+r.get('from_',{}).get('x',(B[0]-A[0])/3),A[1]+r.get('from_',{}).get('z',(B[1]-A[1])/3));V=(B[0]+r.get('to',{}).get('x',(A[0]-B[0])/3),B[1]+r.get('to',{}).get('z',(A[1]-B[1])/3));n=max(4,math.ceil((math.dist(A,U)+math.dist(U,V)+math.dist(V,B))/.20));curve=[tuple((1-t)**3*A[k]+3*(1-t)**2*t*U[k]+3*(1-t)*t*t*V[k]+t**3*B[k]for k in(0,1))for t in(j/n for j in range(n+1))];segs.extend((x,y,i+3)for x,y in zip(curve,curve[1:]))
def dist(p,x,y):
 v=tuple(y[j]-x[j]for j in(0,1));t=max(0,min(1,sum((p[j]-x[j])*v[j]for j in(0,1))/max(1e-12,sum(q*q for q in v))));return math.dist(p,tuple(x[j]+t*v[j]for j in(0,1)))
def nearest(p):return min((dist(p,x,y),i)for x,y,i in segs)
allplatform=[];mClear=999;mWidth=999
for k,(lo,hi) in enumerate(limits):
 out=[]
 for i in range(math.ceil((hi-lo)/.32)+1):
  s=min(hi,lo+(hi-lo)*i/math.ceil((hi-lo)/.32));D,e=nearest(P(k,s,0));depth=max(0,min(1.45+inset(k,s),D-1.56));width=depth-.08;edge=P(k,s,-depth);clear,j=nearest(edge);height=.075+.155*smooth(min(s-lo,hi-s)/1.8);mClear=min(mClear,clear);mWidth=min(mWidth,width)
  assert width>.3 and clear>=1.55,(k,s,width,clear)
  out.append({'station':round(s,5),'roadId':ids[k],'nearestEdge':j,'roadInnerEdge':q(P(k,s,0)),'roadFacingPlatformEdge':q(P(k,s,-.08)),'railFacingPlatformEdge':q(edge),'platformMid':q(P(k,s,-(depth+.08)*.5)),'platformHeight':round(height,5),'widthM':round(width,4),'railClearanceM':round(clear,4),'roadLaneWidthsM':(9-inset(k,s))/2})
 allplatform.append({'roadId':ids[k],'range':[lo,hi],'minWidthM':min(x['widthM']for x in out),'minRailClearanceM':min(x['railClearanceM']for x in out),'samples':out})
a.road_out.write_text(json.dumps({'minProjectedMedianWidthM':round(vmin,3),'coreStations':[1600,2068],'tapers':[[1570,1600],[2068,2088]],'probeRows':roads,'minimumLaneWidthM':round(laneMin,4),'platformAdditionalInsetM':{'north':.35,'south':1},'stopTaperM':16},indent=2)+'\n')
a.platform_out.write_text(json.dumps({'platforms':allplatform,'minimumWidthM':round(mWidth,4),'minimumRailClearanceM':round(mClear,4),'minimumLaneWidthM':round(laneMin,4)},indent=2)+'\n')
print('road rows',len(roads),'min lane',laneMin,'platform width',mWidth,'minimum rail clearance',mClear)
