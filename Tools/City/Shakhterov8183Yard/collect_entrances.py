"""Collect exact porch polygons/toe heights from both facade workers' read-only metadata."""
from pathlib import Path
import numpy as np,json
W=Path(__file__).resolve().parent;ROOT=W.parent;E=[]
for p in sorted((ROOT/'houses83').glob('*placement.json')):
 d=json.load(open(p))
 for e in d['entryThresholds']:
  a=np.array(e['centreWorld']);b=np.array(e['doorWorld']);v=a-b;v/=np.linalg.norm(v)
  E.append({'address':d['address'],'kind':e['kind'],'frame':'world','toe':a.tolist(),'outward':v.tolist(),'width':float(e['width']),'height':.075,'footprint':e['polygon']})
  if 'ramp' in e:
   r=e['ramp'];p0=np.array(r['toeWorld']);pp=np.array(r['polygon']);v0=p0-pp.mean(axis=0);v0/=np.linalg.norm(v0);E.append({'address':d['address'],'kind':e['kind']+'_ramp','frame':'world','toe':p0.tolist(),'outward':v0.tolist(),'width':1.04,'height':float(r['bottom']),'footprint':r['polygon']})
for p in sorted((ROOT/'houses81/models').glob('*.json')):
 d=json.load(open(p))
 if 'entrances' not in d:continue
 for e in d['entrances']:
  a=np.array(e['toeWorld']);b=np.array(e['thresholdWorld']);v=(a-b)[[0,2]];v/=np.linalg.norm(v);u=np.array([-v[1],v[0]]);a2=a[[0,2]];b2=b[[0,2]];w=float(e['width'])/2
  E.append({'address':d['address'],'kind':e['kind'],'frame':'world','toe':a2.tolist(),'outward':v.tolist(),'width':float(e['width']),'height':float(a[1]),'footprint':[(a2-u*w).tolist(),(a2+u*w).tolist(),(b2+u*w).tolist(),(b2-u*w).tolist()]})
(W/'entrances.json').write_text(json.dumps(E,indent=2,ensure_ascii=False));print('ENTRANCES',len(E),{a:sum(e['address']==a for e in E)for a in {e['address']for e in E}})
