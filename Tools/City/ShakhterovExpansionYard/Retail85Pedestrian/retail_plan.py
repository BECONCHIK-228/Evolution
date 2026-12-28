import sys,json,math,os
from pathlib import Path
W=Path(__file__).parent
BASE=Path(os.environ.get('RETAIL85_BASE_DIR',W/'base' if (W/'base/work').is_dir() else W.parent)); BASE_BYTES=Path(os.environ.get('RETAIL85_BASE_BYTES',W/'base.bytes')); KIOSK_META=Path(os.environ.get('RETAIL85_KIOSK_META',BASE.parent/'RadugaKiosks/north_landings_metadata.json'))
sys.path[:0]=[str(W/'deps'),str(BASE/'work')]
from helpers import *
from shapely import wkt
from shapely.ops import unary_union
D=json.load(open(BASE/'work/yard_geometry.json'));G={k:wkt.loads(v) for k,v in D['polys'].items()}
E=json.load(open(W/'placement.json'))['retailEntries'];VM=json.load(open(BASE/'runtime/expansion14-world-triangles.json'))['meshes'];kiosks=json.load(open(KIOSK_META))
ROI=box(-83,-176,-10,-29)
NATIVE={}
for m in VM:
 if not m['collision'] or not m['material'] in ('Road','Sidewalk','Grass'):continue
 a=np.array([[p['x'],p['y'],p['z']] for p in m['triangles']]);s=stage(a[:,[0,2]])
 if not len(a) or not box(*s.min(axis=0),*s.max(axis=0)).intersects(ROI):continue
 tri=[]
 for i in range(0,len(a),3):
  q=a[i:i+3];n=np.cross(q[1]-q[0],q[2]-q[0]);
  if n[1] <1e-8:continue
  p=Polygon(s[i:i+3]);
  if p.area>1e-6 and p.intersects(ROI):tri.append(p)
 if tri:
  # only up-facing real collider triangles
  pg=clean(unary_union(tri).intersection(ROI));NATIVE.setdefault(m['material'],[]).append((m['mesh'],pg))
KIOSK=join(*[Polygon(q) for v in kiosks.values() for q in v['exactCutFragmentsStage']])
PM=[];PD=[];TOES=[]
for e in E:
 name=e['kind'];polys=[Polygon(stage(e[k])) for k in ('polygon','landingPolygon') if k in e];
 p=stage(e['toeWorld']);door=e.get('stairAlignmentWorld',e['doorWorld']);u=p-stage(door);u/=np.linalg.norm(u);wid=float(e['width']);v=np.array([-u[1],u[0]]);TOES.append((name+' stairs',p,u,wid));
 if 'ramp' in e:
  ramp=e['ramp'];r=Polygon(stage(ramp['polygon']));polys.append(r);rp=np.array(stage(ramp['toeWorld']));rw=np.linalg.norm(np.array(list(r.exterior.coords)[0])-np.array(list(r.exterior.coords)[1]));TOES.append((name+' ramp',rp,u,rw))
 for q in polys:PM.append(q);PD.append((name,q))
PMS=join(*PM)
RAYS=json.load(open(W/'native-support.json'))['rows'];RP=[(r['label'],stage([r['point']['x'],r['point']['z']])) for r in RAYS]
def out_polys(g):
 return [{'outer':list(q.exterior.coords),'holes':[list(r.coords)for r in q.interiors]}for q in polygons(g.intersection(ROI)) if q.area>.00001]
LAYERS={k:out_polys(v) for k,v in G.items() if not k in ('scope','preserved','generic_walk','generic_road')}
for key,vals in NATIVE.items():
 LAYERS['native_'+key]=out_polys(join(*[v for _,v in vals]))
LAYERS['kiosks']=out_polys(KIOSK);LAYERS['retail_porches']=out_polys(PMS)
json.dump({'layers':LAYERS,'toes':[(n,p.tolist(),u.tolist(),wid) for n,p,u,wid in TOES],'rays':[(n,p.tolist()) for n,p in RP]},open(W/'plan.json','w'))
print('native groups',[(k,[(n,round(q.area,2))for n,q in v]) for k,v in NATIVE.items()]);print('toes',[(n,p.tolist(),u.tolist(),wid)for n,p,u,wid in TOES])
