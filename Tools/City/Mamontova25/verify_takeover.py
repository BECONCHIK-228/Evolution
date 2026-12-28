"""Validate candidate object identity, new print faces, exact source geometry, and atlas packing."""
from pathlib import Path
import bpy,json,hashlib,struct,math
root=Path.cwd(); assets=root/'Game/Assets/City/Buildings'; maps=[('TRC_Rio','TRC_Rio'),('TRC_Sever','Sever/TRC_Sever'),('Domingo89A','Domingo89A')];uv=json.loads((root/'work/Mamontova25/uv.json').read_text());atlas=hashlib.sha256((assets/'Mamontova25.png').read_bytes()).hexdigest()
oldroot=Path('/private/tmp/evolution-mamontova25/Art/Blender');results={};checks=0
def check(a,msg):
 global checks
 if not a:raise AssertionError(msg)
 checks+=1

def snap(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));out={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  m=o.data; h=hashlib.sha256();
  for v in m.vertices:h.update(struct.pack('fff',*v.co))
  for p in m.polygons:
   h.update(struct.pack('I',len(p.vertices)));h.update(struct.pack('I'*len(p.vertices),*p.vertices));h.update(struct.pack('I',p.material_index))
  out[o.name]=(h.hexdigest(),len(m.vertices),len(m.polygons),tuple(x.name if x else '' for x in m.materials))
 return out

def print_faces(o,key):
 a,b,w,h=uv[key];m=o.data;layer=m.uv_layers.active;ps=[]
 for p in m.polygons:
  if len(p.loop_indices)<4:continue
  us=[layer.data[k].uv for k in p.loop_indices];spread=max(t.x for t in us)-min(t.x for t in us);height=max(t.y for t in us)-min(t.y for t in us)
  if spread > .95*w and height > .95*h and all(a-2e-6<=q.x<=a+w+2e-6 and b-2e-6<=q.y<=b+h+2e-6 for q in us):ps.append(p)
 return ps

for name,f in maps:
 old=snap(oldroot/(name+'_2025.blend'));new=snap(root/'Art/Blender'/(name+'_2025.blend'))
 changes={'TRC_Rio':{'2025_Rio_Entrance'},'TRC_Sever':{'2025_Sever_02','2025_Sever_Left'},'Domingo89A':{'2025_Domingo_Logo','2025_Domingo_Posters'}}[name]
 added={'TRC_Rio':set(),'TRC_Sever':{'2025_Sever_KariPortraitNiches'},'Domingo89A':{'2025_Domingo_LogoD','2025_Domingo_LoadingIdentification'}}[name]
 print(name,'objects old/new',len(old),len(new),'modified', [k for k in old if old[k]!=new.get(k)],'added',set(new)-set(old))
 check(set(old)<=set(new),'original groups missing '+name);check(set(new)-set(old)==added,'unexpected added group '+name)
 for k in old:
  if k not in changes:check(old[k]==new[k],f'untouched geometry changed {name} {k}')
 pu=[i for i in bpy.data.images if i.name.startswith('Mamontova25.png') and i.packed_file];check(len(pu)==1,name+' packed texture');check(hashlib.sha256(pu[0].packed_file.data).hexdigest()==atlas,name+' packed image exact')
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  m=o.data;check(all(math.isfinite(v) for p in m.vertices for v in p.co),o.name+' finite mesh');check(all(len(p.vertices)>=3 for p in m.polygons),o.name+' polygons')
  if o.name.startswith('2025_') and m.materials and m.materials[0].name=='Mamontova25':
   check(m.uv_layers.active is not None, o.name+' UV');check(all(-1e-5<=z<=1+1e-5 for x in m.uv_layers.active.data for z in x.uv),o.name+' UV range')
 if name=='TRC_Rio':
  o=bpy.data.objects['2025_Rio_Entrance']
  for k in ['rio_hours_0','rio_hours_1']:
   p=print_faces(o,k);check(len(p)==1,k+' once');check(p[0].normal.y>.95,k+' correct front');print(k,p[0].center,p[0].normal)
  check(not print_faces(o,'menu'),'menu removed from entrance')
 elif name=='TRC_Sever':
  o=bpy.data.objects['2025_Sever_KariPortraitNiches'];main=bpy.data.objects['2025_Sever_02'];right=bpy.data.objects['2025_Sever_Right']
  for k in ['kari_portrait_'+str(i) for i in range(3)]:
   p=print_faces(o,k);check(len(p)==1,k+' once');check(p[0].normal.y<-.95,k+' correct front');print(k,p[0].center,p[0].normal)
  check(not print_faces(main,'kari1'),'landscape kari removed lower niche');check(len(print_faces(right,'kari1'))==1,'upper Kari KIDS original preserved')
 elif name=='Domingo89A':
  o=bpy.data.objects['2025_Domingo_Posters'];px=[]
  for k in ['delivery','paint','bonus','garden','knauf','decor']:
   p=print_faces(o,k);check(len(p)==1,k+' once');check(p[0].normal.y>.95,k+' correct North face');px.append(p[0].center.x);print(k,p[0].center,p[0].normal)
  check(all(a>b for a,b in zip(px,px[1:])),'six panels in exact order')
  o=bpy.data.objects['2025_Domingo_LogoD'];check(any(p.normal.x>.95 and len(p.vertices)>8 for p in o.data.polygons),'custom D front solid');print('D front',[(p.center[:],p.normal[:]) for p in o.data.polygons if p.normal.x>.95])
 # FBX roundtrip, material names/mesh group/count. Exact coordinates compare after importer transforms not here.
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(assets/(f+'.fbx')),use_custom_normals=False)
 roundtrip={o.name:len(o.data.vertices) for o in bpy.context.scene.objects if o.type=='MESH'};check(set(roundtrip)==set(new),name+' FBX groups');check(any('Mamontova25' in x.name for x in bpy.data.materials),name+' FBX shared atlas material')
 results[name]={'untouchedGroups':sum(old[k]==new[k] for k in old),'newGroups':len(added),'groups':len(new),'polygons':sum(x[2] for x in new.values()),'modified':list(changes),'added':list(added),'fbx':hashlib.sha256((assets/(f+'.fbx')).read_bytes()).hexdigest()}
print('MAMONTOVA25_TAKEOVER_PASS',checks,results)
(root/'work/Mamontova25/takeover-qa.json').write_text(json.dumps({'checks':checks,'atlas':atlas,'models':results},indent=2))
