import os,struct,json,math
from pathlib import Path
R=Path.home()/'Evolution-Git'; B=(R/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes();out=[]
names=dict(zip([157899694080,157900721152,157423711232,247203751936,157900722176,247203753984,247203755008,505042349056],['80','82','82A','82B','84','84A','86','86A']))
for i in range(struct.unpack_from('<I',B,4)[0]):
 x,z,off,sz=struct.unpack_from('<iiii',B,8+16*i)
 if z!=2 or x not in (0,1):continue
 p=off+4356;n=struct.unpack_from('<I',B,p)[0];p+=4+n*36;n=struct.unpack_from('<I',B,p)[0];p+=4
 for j in range(n):id,w,k,nn=struct.unpack_from('<qfBH',B,p);p+=15+nn*12
 n=struct.unpack_from('<I',B,p)[0];p+=4
 for j in range(n):
  id,px,py,pz,h,k=struct.unpack_from('<qffffH',B,p);p+=26;rr=[]
  for l in range(k):
   nn=struct.unpack_from('<H',B,p)[0];p+=2;rr.append([struct.unpack_from('<ff',B,p+8*m) for m in range(nn)]);p+=nn*8
  nn=struct.unpack_from('<H',B,p)[0];p+=2;roof=[struct.unpack_from('<ff',B,p+8*m) for m in range(3*nn)];p+=nn*24
  name=next((k for k,a,b in [("10",928.9,2306.8),("10A",985,2401.7),("14",1035.1,2452.4)] if abs(px+x*1024-a)<1 and abs(pz+z*1024-b)<1),None)
  if name is None:continue
  wx=x*1024+px;wz=z*1024+pz
  it=dict(id=str(id),name=name,x=wx,z=wz,relief=py,height=h,rings=rr,roof=roof,lat=55.387+wz/111320,lon=86.106+wx/(111320*math.cos(math.radians(55.387))));it['cell']=[x,z];out.append(it);print(it['name'],it['lat'],it['lon'],h,len(rr[0]),[round(math.dist(a,b),1) for a,b in zip(rr[0],rr[0][1:]+rr[0][:1])])
Path('source/footprints.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
