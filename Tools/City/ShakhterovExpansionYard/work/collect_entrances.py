from pathlib import Path
import json,numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import nearest_points
W=Path(__file__).resolve().parent
raw={v['id']:v for v in json.load(open(W.parent/'exact/raw/house-14-exact.json'))}
entries=[]
for p in sorted((W.parent.parent/'west85').glob('*placement.json')):
 v=json.load(open(p))
 for e in v.get('entryThresholds',[]):
  door=np.array(e['doorWorld']);toe=np.array(e['centreWorld']);u=toe-door;u/=np.linalg.norm(u);entries.append({'house':v['id'],'kind':e['kind'],'frame':'world','toe':toe.tolist(),'outward':u.tolist(),'width':e['width'],'height':.075,'footprint':e['polygon']})
  if 'ramp'in e:
   r=e['ramp'];p0=np.array(r['toeWorld']);rp=np.array(r['polygon'],float);mid=[(rp[i]+rp[(i+1)%4])/2 for i in range(4)];j=int(np.argmin([np.linalg.norm(q-p0)for q in mid]));direction=mid[j]-mid[(j+2)%4];direction/=np.linalg.norm(direction);entries.append({'house':v['id'],'kind':e['kind']+'-ramp','frame':'world','toe':p0.tolist(),'outward':direction.tolist(),'width':1.2,'height':.08,'footprint':r['polygon']})
(W/'entrances/west85.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2));east=[]
for p in sorted((W.parent.parent/'quarter-east/models').glob('*.json')):
 d=json.load(open(p));id=d.get('id');
 if id not in raw or id=='606531412992':continue
 rr=raw[id];pv=rr['pivot'];poly=Polygon([(pv['x']+q['x'],pv['z']+q['y']) for q in rr['rings'][0]['vertices']]);
 for e in d.get('entrances',[]):
  p0=np.array(e['toeWorld'])[[0,2]];p1=np.array(e['thresholdWorld'])[[0,2]];u=p0-p1;u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);p2=nearest_points(Point(*p1),poly.boundary)[1];p2=np.array([p2.x,p2.y]);width=float(e['width']);fp=[p0-v*width/2,p0+v*width/2,p2+v*width/2,p2-v*width/2];east.append({'house':id,'kind':e['kind'],'frame':'world','toe':p0.tolist(),'outward':u.tolist(),'width':width,'height':float(e['toeWorld'][1]),'footprint':[q.tolist()for q in fp]})
 for e in d.get('approaches',[]):
  pp=np.array(e['world'])[[0,2]];nearest=min(d['entrances'],key=lambda x:np.linalg.norm(np.array(x['thresholdWorld'])[[0,2]]-pp));p1=np.array(nearest['thresholdWorld'])[[0,2]];u=pp-p1;u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);w=float(e['width']);poly=[pp-v*w/2,pp+v*w/2,p1+v*w/2,p1-v*w/2];east.append({'house':id,'kind':e['kind'],'frame':'world','toe':pp.tolist(),'outward':u.tolist(),'width':w,'height':float(e['world'][1]),'footprint':[v.tolist()for v in poly]})
(W/'entrances/east68.json').write_text(json.dumps(east,ensure_ascii=False,indent=2));print('western',len(entries),'eastern',len(east))
