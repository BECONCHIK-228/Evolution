from pathlib import Path
import math, struct,json
from collections import defaultdict
import sys;root=Path(sys.argv[1])
out=Path(__file__).parent
byaddr={}
for line in (root/'Game/Assets/Editor/Atlas/Addresses.txt').read_text().splitlines():
 a,x,z=line.split('\t')
 if 1350<float(x)<1740 and 2570<float(z)<2750:
  byaddr[a]=(float(x),float(z))
b=(root/'Game/Assets/Resources/Kemerovo/City.bytes').open('rb'); import mmap; b=mmap.mmap(b.fileno(),0,access=mmap.ACCESS_READ);n=struct.unpack_from('<I',b,4)[0]
for tx,tz,pos,length in struct.iter_unpack('<4i',b[8:8+16*n]):
 if (tx,tz)!=(1,2):continue
 pos+=4356
 def r(fmt):
  global pos
  t=struct.unpack_from('<'+fmt,b,pos);pos+=struct.calcsize('<'+fmt);return t
 nw=r('i')[0];pos+=36*nw
 for i in range(r('i')[0]):
  id,w,k,m=r('qfBH');pos+=m*12
 for i in range(r('i')[0]):
  id,cx,cy,cz,h,nr=r('qffffH');rings=[]
  for j in range(nr):
   rings.append([r('ff') for k in range(r('H')[0])])
  nt=r('H')[0];roof=[r('ff') for j in range(3*nt)]
  x=1024+cx;z=2048+cz;match=min(byaddr,key=lambda n:math.dist(byaddr[n],(x,z)))
  if math.dist(byaddr[match],(x,z))<3 or id==1494122104832:
   d={'address':match,'id':str(id),'osmWay':id//1024,'pivot':[x,cy,z],'height':h,'rings':rings,'lonlat':[86.106+x/(111320*math.cos(math.radians(55.387))),55.387+z/111320],'roof':roof};print(match,id,id//1024,x,z,h,len(rings[0]),d['lonlat'])
   (out/(str(id)+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2))

