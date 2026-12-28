"""Independently recover the water footprint from the original Unity KMC1 to check terrain regression.
Usage: python3 bank_probe_source.py Game/Assets/Resources/Kemerovo/City.bytes plan-base.json out.json
All coordinates in metres, not satellite render pixels.
"""
import json,sys,struct,math
from pathlib import Path
src,base,dest=map(Path,sys.argv[1:])
buf=src.read_bytes();nt=struct.unpack_from('<I',buf,4)[0]
tris=[]
for i in range(nt):
 x,z,o,l=struct.unpack_from('<iiii',buf,8+i*16)
 if x not in (-3,-2,-1) or z not in (-3,-2,-1):continue
 pos=o+33**2*4;M,=struct.unpack_from('<i',buf,pos);pos+=4
 for j in range(M):
  ps=tuple((a+x*1024,c+z*1024) for a,b,c in struct.iter_unpack('<fff',buf[pos:pos+36]))
  pos+=36;tris.append(ps)
def inside(p,t):
 def turn(a,b,p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
 v=[turn(t[i-1],t[i],p) for i in range(3)];return min(v)>=0 or max(v)<=0
def wet(p):return any(inside(p,t) for t in tris)
ed={}
for t in tris:
 for i in range(3):
  pair=tuple(sorted((tuple(round(k,4) for k in t[i]),tuple(round(k,4) for k in t[i-1]))))
  ed[pair]=ed.get(pair,0)+1
boundary=[]
for (a,b),c in ed.items():
 if c!=1:continue
 d=math.dist(a,b)
 if d<1e-4:continue
 mid=tuple((x+y)/2 for x,y in zip(a,b)); normal=((b[1]-a[1])/d,-(b[0]-a[0])/d)
 if wet(tuple(x+.2*y for x,y in zip(mid,normal)))==wet(tuple(x-.2*y for x,y in zip(mid,normal))):continue
 boundary.append((a,b))
def proj(p,a,b):
 v=tuple(y-x for x,y in zip(a,b));u=min(1,max(0,sum((x-y)*d for x,y,d in zip(p,a,v))/sum(d*d for d in v)))
 return math.dist(p,tuple(x+u*d for x,d in zip(a,v)))
def signed(p):return (-1 if wet(p) else 1)*min(proj(p,a,b) for a,b in boundary)
# Probes only around known Tom crossing, from original water masks, plus dry/cross-tile regression.
# Independently sample opposite banks along the deck's longitudinal axis with ±48m lateral offsets.
P=json.loads(base.read_text());P['bankSections']=[]
for off in (-48,0,48):
 rows=[]
 for z in range(-2280,-1639,8):
  x=-2023.046+(z+2253.74)*.51+off
  sd=signed((x,z));rows.append(dict(x=round(x,3),z=z,y=round(sd,3),radius=0,name='переправа',kind='riverBank'))
 P['bankSections'].append(dict(rows=rows,offset=off))
# Independent points across chunk seam through water.
P['waterSeams']=[dict(x=-1940,z=z,y=0) for z in (-2049,-2048.1,-2047.9,-2047)]
P['shots'].append(dict(name='08_tom_bank_and_piers',x=-1990,y=-.6,z=-2140,dx=.50,dz=.866,side=112,back=-24,up=14))
P['shots'].append(dict(name='09_tom_under_deck',x=-1873.1,y=-2,z=-1953.8,dx=.89,dz=-.46,side=10,back=53,up=7.6))
dest.write_text(json.dumps(P,ensure_ascii=False,separators=(',',':'))+'\n')
print('QA full independent cross sections:',len(P['bankSections']),'samples',sum(len(q['rows']) for q in P['bankSections']))
for q in P['bankSections']:
 print(q['offset'], [(v['z'],v['y']) for v in q['rows'][::6]])
