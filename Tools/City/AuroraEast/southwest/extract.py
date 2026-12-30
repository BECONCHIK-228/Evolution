import os,math,struct,json,pathlib
r=pathlib.Path.home()/'Evolution-Git'; B=(r/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes(); ids={89918247936:'70',89918238720:'70A',98839561216:'70B',89918301184:'72',89918265344:'72A',191090315264:'72B',558412131328:'72V',1632977246208:'72BFitness'};o={}
for i in range(struct.unpack_from('<I',B,4)[0]):
 tx,tz,off,sz=struct.unpack_from('<4i',B,8+16*i)
 if (tx,tz) not in [(0,2),(1,2),(0,1),(1,1)]:continue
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
  if 920<x<1120 and 2100<z<2300:
   v=str(id);o[v]=dict(id=str(id),x=x,z=z,h=h,cell=[tx,tz],rings=rr,lat=55.387+z/111320,lon=86.106+x/(111320*math.cos(math.radians(55.387))));print(v,id, h,round(x,1),round(z,1),len(rr),len(rr[0]),str([(round(a,1),round(b,1)) for a,b in rr[0]])[:1300])
(pathlib.Path(__file__).parent/'candidates.json').write_text(json.dumps(o,indent=2))
