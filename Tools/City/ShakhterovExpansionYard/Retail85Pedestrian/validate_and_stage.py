"""Validate exact serialized native-compatible geometry, create scoped delta.
Existing runtime base binary group bytes and old editor tests must be preserved.
"""
import sys,json,hashlib,struct,shutil,io,zipfile,math,os
from pathlib import Path
W=Path(__file__).parent
BASE=Path(os.environ.get('RETAIL85_BASE_DIR',W/'base' if (W/'base/work').is_dir() else W.parent));BASE_BYTES=Path(os.environ.get('RETAIL85_BASE_BYTES',W/'base.bytes'))
sys.path[:0]=[str(W/'deps'),str(BASE/'work')]
from helpers import *
from shapely import wkt
D=json.load(open(W/'retail85_delta_qa.json'));OLD=BASE_BYTES.read_bytes();NEW=(W/'ShakhterovExpansionYard.bytes').read_bytes();assert OLD[:8]==NEW[:8] and OLD[12:]==NEW[12:len(OLD)]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
f=io.BytesIO(NEW);magic,ver,count=struct.unpack('<4sII',f.read(12));assert magic==b'RDS4' and ver==1 and count==66
oldcount=struct.unpack('<I',OLD[8:12])[0];s=lambda:f.read(struct.unpack('<H',f.read(2))[0]).decode();parts=[];normal=[]
for i in range(count):
 name,m,house=s(),s(),s();solid,road=struct.unpack('<BB',f.read(2));nv,ni=struct.unpack('<II',f.read(8));assert nv>=3 and ni>=3 and ni%3==0
 v=np.frombuffer(f.read(nv*20),dtype='<f4').reshape(nv,5);ind=np.frombuffer(f.read(ni*4),dtype='<u4').reshape(-1,3);assert np.isfinite(v).all() and ind.max()<nv and house==''
 tr=v[ind][:,:,:3].astype(float);norm=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]);mask=norm[:,1]>1.e-10
 if i>=oldcount:
  assert not road
  if solid:
   assert mask.all(),(name,int(np.sum(~mask)))
   normal.append((name,len(tr),float(np.min(norm[:,1]))))
 if solid:
  tr=tr[mask];parts.append((name,tr,tr[:,:,0].min(axis=1),tr[:,:,0].max(axis=1),(-tr[:,:,2]).min(axis=1),(-tr[:,:,2]).max(axis=1)))
assert f.read()==b'';assert len(set(x[0]for x in parts))==len(parts)

def hits(x,t):
 out=[];p=np.array([x,-t])
 for name,ts,x0,x1,t0,t1 in parts:
  for tr in ts[(x>=x0-1e-6)&(x<=x1+1e-6)&(t>=t0-1e-6)&(t<=t1+1e-6)]:
   a,b,c=tr[:,[0,2]];u=b-a;v=c-a;det=u[0]*v[1]-u[1]*v[0];q=p-a
   if abs(det)<1e-10:continue
   uu=(q[0]*v[1]-q[1]*v[0])/det;vv=(u[0]*q[1]-u[1]*q[0])/det
   if min(uu,vv,1-uu-vv)>=-1e-5:out.append((name,float(tr[0,1]+uu*(tr[1,1]-tr[0,1])+vv*(tr[2,1]-tr[0,1]))))
 return sorted(out,key=lambda a:a[1],reverse=True)
PAV=wkt.loads(D['masks']['pavers']);WALK=wkt.loads(D['masks']['walk']);C=wkt.loads(D['masks']['curb']);G=join(PAV,WALK);qa=[];rows=[];newnames=('expansion_retail85_pavers_RetailPavers','expansion_retail85_walk_Walk')
def add_probe(label,x,t,expected_group=None):
 hh=hits(x,t);valid=[(n,y)for n,y in hh if n in newnames or n=='expansion_walk_Walk'];assert valid,(label,x,t,hh)
 n,y=valid[0];assert .075<=(y+.001)<.24,(label,y)
 if expected_group:assert n==expected_group,(label,valid)
 assert len(set(m for m,v in hh))==1,(label,'duplicate old and new',hh)
 qa.append({'label':label,'x':x,'t':t,'height':y,'mesh':n,'hits':hh});rows.append(f'            new({x:.6f}f,{t:.6f}f,{y:.6f}f,0.008000f,"{n}",false),')
for c in D['nativeProbes']:
 x,t=c['stage'];name='expansion_walk_Walk' if c['support']=='old' else 'expansion_retail85_pavers_RetailPavers';add_probe(c['label'],x,t,name)
# independent route samples: top mesh actual collider, not just polygon covers.
for route in D['routes']:
 l=LineString(route['stage']);found=0
 for frac in np.linspace(.10,.9,5):
  p=l.interpolate(l.length*frac)
  if G.buffer(-.065).covers(p):add_probe(route['name'],p.x,p.y);found+=1
 if l.length>8:assert found>=3,(route['name'],found)
# Dense geometry samples per new pavers/walk: never overlap any old groups;
# old native scene mask overlap previously tested via exact projective polys.
DENSE=0
for q in polygons(G):
 x0,t0,x1,t1=q.bounds
 for x in sample(x0,x1,.48):
  for t in sample(t0,t1,.48):
   if not q.buffer(-.045).covers(Point(x,t)):continue
   hs=hits(x,t);ns=set(n for n,v in hs);assert len(ns)==1 and next(iter(ns)) in newnames,(x,t,hs);DENSE+=1
# Material and editor additions have exact preimages, and native probe table
# retains all v3.1 tests. Native integrator will run Unity entry points.
base=Path(os.environ['RETAIL85_PROJECT_BASE']);loader=base/'Game/Assets/Scripts/CityShakhterovExpansionYard.cs';editor=base/'Game/Assets/Editor/CityShakhterovExpansionYardEditor.cs';L=loader.read_text();E=editor.read_text();assert L.count('"Pavers"=>(2,Color.white),')==1 and L.count('if(p.material=="Pavers")')==1
L=L.replace('"Pavers"=>(2,Color.white),','"Pavers"=>(2,Color.white),\n            "RetailPavers"=>(2,new Color(.85f,.68f,.62f)),').replace('if(p.material=="Pavers")','if(p.material=="Pavers"||p.material=="RetailPavers")');
# Include the delta-specific native approach rays in existing menu verification.
anchor='        };\n        private static CityWorld Prepare()';assert E.count(anchor)==1
E=E.replace(anchor,'            // v3.2 retail facade approaches: exact threshold and route colliders.\n'+'\n'.join(rows)+'\n'+anchor)
# Repository-fit outputs staged away from the test and live projects.
P=W/'package';P.mkdir(exist_ok=True);FILES=P/'files';FILES.mkdir(exist_ok=True)
replacements={'Game/Assets/Resources/Kemerovo/ShakhterovExpansionYard.bytes':(W/'ShakhterovExpansionYard.bytes',sha(BASE_BYTES)),'Game/Assets/Scripts/CityShakhterovExpansionYard.cs':(None,sha(loader)),'Game/Assets/Editor/CityShakhterovExpansionYardEditor.cs':(None,sha(editor))}
for rel,(src,pre) in replacements.items():
 dest=FILES/rel;dest.parent.mkdir(parents=True,exist_ok=True)
 if src:shutil.copy2(src,dest)
 else:dest.write_text(L if rel.endswith('CityShakhterovExpansionYard.cs') else E)
# Source assets are a separate additive layer; original V3.1 author's .blend
# and .fbx stay byte-for-byte unchanged. No model or terrain source edited.
for fn in ['Retail85Pedestrian.blend','Retail85Pedestrian.fbx']:
 dest=FILES/'Art/Blender'/fn;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(W/fn,dest)
SRC='Tools/City/ShakhterovExpansionYard/Retail85Pedestrian'
for fn in ['retail85_approaches.py','retail_plan.py','draw.py','export_retail85.py','validate_and_stage.py','retail85_delta_geometry.json','placement.json','native-support.json','retail85_delta_qa.json','README.md']:
 dest=FILES/SRC/fn;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(W/fn,dest)
D['serializedQA']={'baseExact':True,'baseGroupCount':oldcount,'newGroupCount':count-oldcount,'normals':normal,'nativeSupportPassed':42,'routeAndSupportProbes':len(qa),'denseNewSingleCollider':DENSE,'testRows':qa};(FILES/SRC/'retail85_delta_qa.json').write_text(json.dumps(D,ensure_ascii=False,indent=2));(W/'retail85_native_expectations.json').write_text(json.dumps(qa,indent=2))
DOC=FILES/'docs/shakhterov85-retail-pedestrian-2026-12-29.md';DOC.parent.mkdir(parents=True,exist_ok=True);DOC.write_text(f'''# Шахтёров 85: пешеходные подходы к коммерческой части (V3.2)\n\nТолько отдельная передняя пешеходная сеть: 9 входов, 5 пандусов, общая узкая полоса розовато-серой плитки, короткие примыкания к существующим дорогам/тротуарам/площадке киосков. Сохраняет газоны между фасадом и проспектом. Геометрия проходов оценочная по панорамам и карточкам Yandex 2025, не инструментальная съёмка. Точные пороги из финального placement дома 85, старые поверхности из native snapshot, границы новых площадок из `north_landings_metadata.json`. Никаких новых машин, зданий, деревьев, покрытий по всему газону.\n\n{oldcount} старых RDS4 групп сохранены побайтно, {count-oldcount} новых добавлены; площадь плитки {D['areas']['pavers']:.2f} м², асфальтовой дорожки {D['areas']['walk']:.2f} м²; не меняет ни одной дороги исходной карты. Отдельная Blender/FBX модель только подходов, pAnos меню прежнего квартального слоя. Офлайн-сериализация: 42/42 пороговых точек (40 новые и 2 ранее существовавшие), {len(qa)} дополнительных editor probes с проверкой реальных треугольников, {DENSE} dense single-collider samples. Native Unity QA требует пересборки и запуска существующих проверок в изолированной копии.\n''')
manifest={'revision':'v3.2-retail85-pedestrian-delta','sourceGuard':'exact prior v3.1 bytes SHA256, loader and editor; no previous group changed','files':[{ 'path':str(q.relative_to(FILES)),'pre_sha256':replacements[str(q.relative_to(FILES))][1] if str(q.relative_to(FILES)) in replacements else None,'sha256':sha(q)} for q in sorted(FILES.rglob('*'))if q.is_file()],'nativeProbes':len(qa),'baseGroups':oldcount,'newGroups':count-oldcount,'denseNewSingleCollider':DENSE}
(P/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));shutil.copy2(W/'candidate-plan.png',P/'plan.png')
print('SERIALIZED PASS 42 native support,',len(qa),'native editor probes total,',DENSE,'dense single collider; exact base',oldcount,'groups; upward',normal,flush=True)
