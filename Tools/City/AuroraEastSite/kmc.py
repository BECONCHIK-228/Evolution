"""Decode exact shipped KMC1 footprints/roads, not map pin centres."""
import struct,math
from pathlib import Path
from shapely.geometry import Polygon,LineString
O=(1003.5,2239.8);a=math.atan2(.8642864,.503);F=(math.cos(a),math.sin(a));D=(-F[1],F[0])
def uv(x,z):return ((x-O[0])*F[0]+(z-O[1])*F[1],(x-O[0])*D[0]+(z-O[1])*D[1])
def world(u,v):return (O[0]+u*F[0]+v*D[0],O[1]+u*F[1]+v*D[1])
def read_city(root):
 b=(Path(root)/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes();roads=[];houses={}
 for i in range(struct.unpack_from('<I',b,4)[0]):
  tx,tz,o,sz=struct.unpack_from('<4i',b,8+i*16)
  if (tx,tz) not in ((0,2),(1,2),(0,1),(1,1)):continue
  p=o+4356
  def read(f):
   nonlocal p
   r=struct.unpack_from('<'+f,b,p);p+=struct.calcsize('<'+f);return r
  n=read('I')[0];p+=n*36
  n=read('I')[0]
  for j in range(n):
   key,w,k,npts=read('qfBH'); pts=[read('fff') for h in range(npts)];points=[uv(x+tx*1024,z+tz*1024) for x,y,z in pts]; roads.append((str(key),k,w,LineString(points),(tx,tz)))
  n=read('I')[0]
  for j in range(n):
   key,cx,y,cz,h,nr=read('qffffH');rings=[];cx+=tx*1024;cz+=tz*1024
   for k in range(nr):
    ring=[]
    for _ in range(read('H')[0]):
     x,z=read('ff');ring.append(uv(cx+x,cz+z))
    rings.append(ring)
   ntri=read('H')[0];p+=ntri*24
   if len(rings[0])>=3:houses[str(key)]=Polygon(rings[0],rings[1:]).buffer(0)
  assert p==o+sz
 return roads,houses
