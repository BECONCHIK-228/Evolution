#!/usr/bin/env python3
"""Independent game-track envelope check, using the same capped 3D cubic controls as Route10Rails."""
import json, math, sys, pathlib, collections
from build_streetscape import Index
P=pathlib.Path
read=lambda p:json.loads(P(p).read_text())
d=read(sys.argv[1]);plan=read(sys.argv[2]);pts=[tuple(q['p'][i] for i in 'xyz') for q in plan['points']]
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def by(a,k):return tuple(x*k for x in a)
def length(a):return math.sqrt(sum(x*x for x in a))
def norm(a):return by(a,1/max(length(a),.0000001))
def tangent(a,b):return norm(plus(norm(a),norm(b)))
def arm(d,f,l):return min(l/3,.60/max(.001,math.sqrt(max(0,1-sum(x*y for x,y in zip(d,f))**2))))
track=Index()
for i,p in enumerate(pts):
 q=pts[(i+1)%len(pts)];chord=sub(q,p);f=norm(chord);l=length(chord)
 a=tangent(sub(p,pts[i-1]),chord);b=tangent(chord,sub(pts[(i+2)%len(pts)],q))
 c=plus(p,by(a,arm(a,f,l)));e=sub(q,by(b,arm(b,f,l)));last=p
 for k in range(1,math.ceil(l/.55)+1):
  t=k/math.ceil(l/.55);u=1-t;v=tuple(u**3*p[n]+3*u*u*t*c[n]+3*u*t*t*e[n]+t**3*q[n] for n in range(3))
  track.put((last[0],last[2]),(v[0],v[2]),{},12);last=v
def dims(row):
 x,y,z=row['position'];sx,_,sz=row['stretch'];k=row['kind']
 if k=='TramPlatform': return -.425*sx,.425*sx,0,5*sz
 if k=='Curb':return -.09*sx,.09*sx,0,2*sz
 if k=='Shelter':return -2.25,2.25,-.85,.85
 if k=='Zebra':return -4.31*sx,4.31*sx,0,4*sz
 if k=='TrafficLight':return -.15,.15,-.13,.13
 return -.35,.35,-.1,.1
bad=[];mins={};n=0;cells=set()
for o in d['objects']:
 x,y,z=o['position'];l,r,a,b=dims(o);h=math.radians(o['yaw']);F=(math.sin(h),math.cos(h));R=(F[1],-F[0]);md=1e6;k=o['kind']
 for i in range(math.ceil((r-l)/.5)+1):
  for j in range(math.ceil((b-a)/.5)+1):
   w=l+(r-l)*i/max(1,math.ceil((r-l)/.5));s=a+(b-a)*j/max(1,math.ceil((b-a)/.5));p=(x+F[0]*s+R[0]*w,z+F[1]*s+R[1]*w);ds=track.hit(p)[0];n+=1;md=min(md,ds)
 if k!='Zebra' and md<1.6:bad.append([k,o['id'],o['group'],round(md,2)])
 mins[k]=min(mins.get(k,1e6),round(md,3));cells.add((math.floor(x/1024),math.floor(z/1024)))
out={'actualCubicSamplesSpacingM':.55,'checks':n,'props':len(d['objects']),'cells':len(cells),'minRailToPropGeometryM':mins,'below160cm':bad};print(json.dumps(out,ensure_ascii=False));P(sys.argv[3]).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
