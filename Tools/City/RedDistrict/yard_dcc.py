"""Lossless editable export for approved district RDS4. No Unity/library dependencies.
 Example: python3 yard_dcc.py unpack RedSouthYards_1_1.bytes working.json
          python3 yard_dcc.py pack working.json rebuilt.bytes
 Verify with check_rds.py and preserve triangles' native Unity direction.
"""
from pathlib import Path
import argparse,io,json,struct
def decode(data):
 f=io.BytesIO(data)
 def read(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
 def word():return f.read(read('H')[0]).decode('utf-8')
 if f.read(4)!=b'RDS4' or read('i')[0]!=1:raise ValueError('not RDS4/v1')
 g=[]
 for _ in range(read('i')[0]):
  name,mat,house=word(),word(),word();solid,road=read('BB');nv,ni=read('ii')
  if not 0<nv<=1000000 or not 0<ni<=3000000 or ni%3:raise ValueError('bad mesh')
  vertices=list(struct.iter_unpack('<5f',f.read(20*nv)));ix=[t[0] for t in struct.iter_unpack('<i',f.read(4*ni))]
  if len(vertices)!=nv or len(ix)!=ni or min(ix)<0 or max(ix)>=nv:raise ValueError(name)
  g.append(dict(name=name,material=mat,house=house,physical=bool(solid),road=bool(road),verticesXYZUV=vertices,indices=ix))
 if f.read():raise ValueError('trailing data')
 return {'format':'RDS4 v1','axes':'Unity metres, XYZ UV, chunk-local X/Z; do not mirror','groups':g}
def encode(data):
 if data['format']!='RDS4 v1':raise ValueError('format')
 w=io.BytesIO();w.write(b'RDS4');put=lambda fmt,*v:w.write(struct.pack('<'+fmt,*v))
 groups=data['groups'];put('ii',1,len(groups));names=set()
 for p in groups:
  if p['name'] in names:raise ValueError('duplicate group '+p['name'])
  names.add(p['name'])
  for s in [p['name'],p['material'],p['house']]:
   b=s.encode('utf-8');put('H',len(b));w.write(b)
  v=p['verticesXYZUV'];ix=p['indices']
  if not v or not ix or len(ix)%3 or min(ix)<0 or max(ix)>=len(v):raise ValueError(p['name'])
  put('BBii',p['physical'],p['road'],len(v),len(ix))
  for vertex in v:put('5f',*vertex)
  for i in ix:put('i',i)
 return w.getvalue()
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('pack','unpack'));p.add_argument('src',type=Path);p.add_argument('dst',type=Path);a=p.parse_args()
 result=encode(json.loads(a.src.read_bytes())) if a.mode=='pack' else json.dumps(decode(a.src.read_bytes()),ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
 with a.dst.open('xb') as f:f.write(result)
