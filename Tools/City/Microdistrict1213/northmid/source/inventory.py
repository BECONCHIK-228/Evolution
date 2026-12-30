import os,json,struct,math
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
R=Path(os.environ.get("EVOLUTION_REPO",Path.home()/"Evolution-Git"))
b=(R/"Game/Assets/Resources/Kemerovo/City.bytes").read_bytes()
ids=dict(zip([326933774336,326933772288,505042339840,505042347008,505042350080,155832279040],["74","74А","74Б","74В","76","78"]))
out=[]
def rd(s,o):return struct.unpack_from("<"+s,b,o)
for i in range(rd("I",4)[0]):
 tx,tz,off,sz=rd("iiii",8+16*i)
 if not (tx in (0,1,2) and tz in (1,2)):continue
 o=off+1089*4;n=rd("I",o)[0];o+=4+36*n;n=rd("I",o)[0];o+=4
 for j in range(n): o+=15+12*rd("H",o+13)[0]
 n=rd("I",o)[0];o+=4
 for j in range(n):
  id,x,y,z,h,k=rd("qffffH",o);o+=26;rr=[]
  for l in range(k):
   nn=rd("H",o)[0];o+=2;rr.append([rd("ff",o+8*m) for m in range(nn)]);o+=8*nn
  nn=rd("H",o)[0];o+=2+24*nn
  if id not in ids:continue
  x+=tx*1024;z+=tz*1024
  a=dict(id=id,name=ids[id],cell=[tx,tz],pivot=[x,y,z],height=h,rings=rr,lat=55.387+z/111320,lon=86.106+x/(111320*math.cos(math.radians(55.387))))
  out.append(a);print(a['name'],id,a['pivot'],a['lat'],a['lon'],h,[(round(p,1),round(q,1)) for p,q in rr[0]])
assert len(out)==6
(BASE/"sources/houses.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
