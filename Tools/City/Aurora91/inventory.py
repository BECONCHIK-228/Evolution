import struct,json,math,re,os
from pathlib import Path
R=Path(__file__).resolve().parents[3];D=R/'Game/Assets/Resources/Kemerovo/City.bytes';B=D.read_bytes();c=struct.unpack_from('<I',B,4)[0];out=[];A=[]
for line in (R/'Game/Assets/Editor/Atlas/Addresses.txt').read_text().splitlines():
 try:name,x,z=line.split('\t');x=float(x);z=float(z)
 except:continue
 if 550<x<1000 and 1600<z<2100:A.append((name,x,z))
for i in range(c):
 tx,tz,off,size=struct.unpack_from('<iiii',B,8+16*i)
 if (tx,tz)!=(0,1):continue
 p=off+1089*4;n=struct.unpack_from('<I',B,p)[0];p+=4+n*36;n=struct.unpack_from('<I',B,p)[0];p+=4
 for j in range(n):id,w,k,nn=struct.unpack_from('<qfBH',B,p);p+=15+nn*12
 n=struct.unpack_from('<I',B,p)[0];p+=4
 for j in range(n):
  id,x,y,z,h,k=struct.unpack_from('<qffffH',B,p);p+=26;rr=[]
  for l in range(k):
   nn=struct.unpack_from('<H',B,p)[0];p+=2;vertices=[struct.unpack_from('<ff',B,p+8*m) for m in range(nn)];p+=8*nn;rr.append(vertices)
  nn=struct.unpack_from('<H',B,p)[0];p+=2;roof=[struct.unpack_from('<ff',B,p+8*m) for m in range(3*nn)];p+=24*nn
  x+=tx*1024;z+=tz*1024
  if str(id) in ('194199482368','89918309376','369652520960'):
   nearest=sorted([(math.hypot(ax-x,az-z),name,ax,az)for name,ax,az in A])[:2];item={'id':str(id),'osm_id':id//1024,'cell':{'x':tx,'y':tz},'pivot':{'x':x,'y':0,'z':z},'height':h,'rings':[{'vertices':[{'x':a,'y':-b}for a,b in r]}for r in rr],'roof':roof,'nearest':nearest,'lat':55.387+z/111320,'lon':86.106+x/(111320*math.cos(math.radians(55.387)))};out.append(item)
   print(id,int(id//1024),round(x,2),round(z,2),round(h,2),len(rr[0]),str(nearest[0])[:95],'lonlat',round(item['lon'],6),round(item['lat'],6))
(Path(__file__).parent/'source/nearby.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
