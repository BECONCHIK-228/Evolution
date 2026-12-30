from pathlib import Path
import math,struct,json
R=Path.home()/'Evolution-Git'; B=(R/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes();o={}
add=[(n,float(x),float(z)) for n,x,z in (line.split('\t')for line in (R/'Game/Assets/Editor/Atlas/Addresses.txt').read_text().splitlines())]
for i in range(struct.unpack_from('<I',B,4)[0]):
 tx,tz,off,sz=struct.unpack_from('<4i',B,8+16*i)
 if (tx,tz) not in [(0,2),(1,2)]:continue
 p=off+4356;n=struct.unpack_from('<i',B,p)[0];p+=4+n*36;n=struct.unpack_from('<i',B,p)[0];p+=4
 for j in range(n):
  v=struct.unpack_from('<qfBH',B,p);p+=15+v[-1]*12
 n=struct.unpack_from('<i',B,p)[0];p+=4
 for j in range(n):
  id,x,y,z,h,k=struct.unpack_from('<qffffH',B,p);p+=26;rr=[]
  for l in range(k):
   nn=struct.unpack_from('<H',B,p)[0];p+=2;rr.append([struct.unpack_from('<ff',B,p+8*m) for m in range(nn)]);p+=nn*8
  nn=struct.unpack_from('<H',B,p)[0];p+=2+nn*24
  x+=tx*1024;z+=tz*1024
  if 965<x<1260 and 2425<z<2760:
   d,label=min((math.hypot(xx-x,zz-z),n) for n,xx,zz in add);o[str(id)]=dict(id=str(id),x=x,z=z,y=y,h=h,cell=[tx,tz],rings=rr,lat=55.387+z/111320,lon=86.106+x/(111320*math.cos(math.radians(55.387))),address=label if d<12 else '',nearest=label,dist=round(d,1));print(str(id),round(x),round(z),round(h,1),len(rr[0]),label if d<12 else '')
Path('sources/all-candidates.json').write_text(json.dumps(o,indent=2,ensure_ascii=False))
