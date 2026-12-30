from pathlib import Path
import re, json, math
p=Path(__file__).resolve().parents[1]; out={}
for h in json.loads((p/'sources/houses.json').read_text()):
 a=h['name'];s=json.loads(re.search(r'<script type=.application/json. class=.state-view.>(.*?)</script>',(p/'refs'/(a+'-page.html')).read_text())[1]);k=next(o for t in s['stack'] for o in t.get('response',{}).get('items',[]) if o.get('entrances') or o.get('title','').endswith(a));res=[]
 for v in k['entrances']:
  lon,lat=v['coordinates'];x=(lon-h['lon'])*111320*math.cos(math.radians(55.387));y=(lat-h['lat'])*111320; az=math.radians(v['azimuth']);dx=math.sin(az);dy=math.cos(az);ca=[];r=h['rings'][0]
  for i,A in enumerate(r):
   B=r[(i+1)%len(r)];vx,vy=B[0]-A[0],B[1]-A[1];L=math.hypot(vx,vy);s=max(.04,min(.96,((x-A[0])*vx+(y-A[1])*vy)/L**2));dist=math.hypot(A[0]+s*vx-x,A[1]+s*vy-y);opp=(vy*dx-vx*dy)/L
   ca.append((dist+max(0,1-opp)*5,i,round(s,5),round(dist,2),round(opp,3)))
  score,i,f,d,n=min(ca);res.append(dict(edge=i,t=f,projection=d,doorside=n,source=v)); print(a,v.get('name','main'),i,f,d,n)
 out[a]=res
(p/'sources/doorpoints.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
