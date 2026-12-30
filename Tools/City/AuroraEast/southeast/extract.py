import math,struct,json,pathlib
r=pathlib.Path.home()/'Evolution-Git'; B=(r/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes(); a={'107':(1102.4,2301.8),'107A':(1054.2,2326.7),'109':(1104.5,2354.7),'111':(1128.9,2411.4),'105':(881.9,2173.8)};out={};all=[]
for i in range(struct.unpack_from('<I',B,4)[0]):
 tx,tz,off,sz=struct.unpack_from('<4i',B,8+16*i)
 if (tx,tz) not in [(0,2),(1,2)]:continue
 p=off+4356;n=struct.unpack_from('<i',B,p)[0];p+=4+n*36;n=struct.unpack_from('<i',B,p)[0];p+=4
 for j in range(n):v=struct.unpack_from('<qfBH',B,p);p+=15+v[-1]*12
 n=struct.unpack_from('<i',B,p)[0];p+=4
 for j in range(n):
  id,x,y,z,h,k=struct.unpack_from('<qffffH',B,p);p+=26;rr=[]
  for l in range(k):
   nn=struct.unpack_from('<H',B,p)[0];p+=2;rr.append([struct.unpack_from('<ff',B,p+8*m) for m in range(nn)]);p+=nn*8
  nn=struct.unpack_from('<H',B,p)[0];p+=2+nn*24;x+=tx*1024;z+=tz*1024;all.append(dict(id=str(id),x=x,z=z,h=h,cell=[tx,tz],rings=rr,lat=55.387+z/111320,lon=86.106+x/(111320*math.cos(math.radians(55.387)))))
for k,(x,z) in a.items():
 b=min(all,key=lambda d:(x-d['x'])**2+(z-d['z'])**2);print(k,b['id'],b['h'],b['x'],b['z'],len(b['rings'][0]),'distance',math.hypot(x-b['x'],z-b['z']));out[k]=b
pathlib.Path(__file__).with_name('footprints.json').write_text(json.dumps({k:v for k,v in out.items() if k!='105'},indent=2))
