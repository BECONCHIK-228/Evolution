from pathlib import Path
import struct,json,math,sys
D=Path(__file__).parent
repo=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Evolution-Git'
src=(repo/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes()
ids=dict(zip([250541007872,191090316288,326905340928,234748896256,191090310144,191090312192,505042345984],['58А','60А','60Б','62А','62Б','66','66А']))
u=struct.unpack_from; output=[]
for i in range(u('<i',src,4)[0]):
 x,z,pos,sz=u('<iiii',src,8+16*i)
 if not (x in (0,1) and z==1):continue
 pos+=33*33*4;pos+=4+36*u('<i',src,pos)[0];roads,=u('<i',src,pos);pos+=4
 for j in range(roads):pos+=15+12*u('<H',src,pos+13)[0]
 n,=u('<i',src,pos);pos+=4
 for j in range(n):
  id,px,py,pz,H,rr=u('<qffffH',src,pos);pos+=26; rings=[]
  for k in range(rr):
   nr=u('<H',src,pos)[0];pos+=2
   rings.append([u('<ff',src,pos+8*l) for l in range(nr)]);pos+=nr*8
  nr=u('<H',src,pos)[0]*3;pos+=2+8*nr
  if id not in ids:continue
  X=x*1024+px;Z=z*1024+pz
  d=dict(id=id,name=ids[id],cell=[x,z],pivot=[X,0,Z],height=H,rings=rings,lon=86.106+X/(111320*math.cos(math.radians(55.387))),lat=55.387+Z/111320)
  print(id,ids[id],H,len(rings[0]),round(X,2),round(Z,2),'ring',rings[0][:2],d['lon'],d['lat']);output.append(d)
assert len(output)==len(ids)
(D/'source.json').write_text(json.dumps(sorted(output,key=lambda x:x['name']),indent=1,ensure_ascii=False))
