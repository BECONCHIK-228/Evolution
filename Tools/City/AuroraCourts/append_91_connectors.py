#!/usr/bin/env python3
"""Append only two physically measured connector pads to the frozen Aurora RDS4."""
import struct,hashlib
from pathlib import Path
import sys

def connector_group():
 # S,D metres from exact KMC reference, D decreases toward the avenue. Native sidewalk
 # boundary measured by Unity physics at D~-0.75/-.88, height .200–.202.
 # y at ramp toe measured nearby .028; stair toe y=.157.
 # Outer 0.13–0.22m of connector gently meets the original mesh just underneath its top.
 F=(.452590,.891719);D=(-.891719,.452590)
 def wp(s,d,y):
  x=824+s*F[0]+d*D[0];z=1734+s*F[1]+d*D[1]-1024
  # exact native CityChunk.AddMesh texture scale and cell-space phase
  return x,y,z,x*.2,z*.2
 verts=[];inds=[]
 for s0,half,rows in [
   (30.9228922,.91,[(1.05,.028),(.84,.031),(.45,.066),(0,.111),(-.42,.153),(-.76,.191),(-.98,.199)]),
   (35.9304201,1.22,[(.16,.154),(.016,.157),(-.37,.175),(-.72,.192),(-1.12,.199)])]:
  # no unnecessary broad apron; two compact tapered pedestrian landings.
  base=len(verts)
  for i,(d,y) in enumerate(rows):
   w=half if i<len(rows)-1 else half+.13
   verts.extend((wp(s0-w,d,y),wp(s0+w,d,y)))
  for i in range(len(rows)-1):
   a=base+2*i;b=a+1;c=a+2;d=a+3
   # clockwise XZ yields upward normal: left/top -> right/top -> right/bottom.
   inds.extend((a,b,d,a,d,c))
  # Closed visible side walls from the top to terrain. No top overlaps apart from the narrow stock-side seam.
  for isright in (False,True):
   side=[];sign=1 if isright else -1
   for i,(d,y) in enumerate(rows):
    sw=half if i<len(rows)-1 else half+.13
    side.append((len(verts),len(verts)+1));verts.extend((wp(s0+sign*sw,d,.002),wp(s0+sign*sw,d,y)))
   for (a,b),(c,d) in zip(side,side[1:]):inds.extend((a,b,d,a,d,c) if isright else (a,d,b,a,c,d))
  # front riser (at building), low height ~2.8cm or aligned with stair bottom.
  d,y=rows[0];a=len(verts);verts.extend((wp(s0-half,d,.002),wp(s0+half,d,.002),wp(s0+half,d,y),wp(s0-half,d,y)));inds.extend((a,a+1,a+2,a,a+2,a+3))
 def st(s):b=s.encode('utf8');return struct.pack('<H',len(b))+b
 return st('Локальные подходы к 91')+st('A91Connector')+st('')+struct.pack('<BBII',1,0,len(verts),len(inds))+b''.join(struct.pack('<5f',*p) for p in verts)+struct.pack('<'+'I'*len(inds),*inds)

def append(b):
 assert b[:4]==b'RDS4';version,count=struct.unpack_from('<II',b,4);assert version==1
 return b[:8]+struct.pack('<I',count+1)+b[12:]+connector_group()
if __name__=='__main__':
 old=Path(sys.argv[1]);out=Path(sys.argv[2]);before=old.read_bytes();data=append(before);out.write_bytes(data); print('Old',hashlib.sha256(before).hexdigest(),'new',hashlib.sha256(data).hexdigest());assert data[12:len(before)]==before[12:]
