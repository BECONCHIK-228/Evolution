"""One-shot patch of approved editable 81/81B models, only signboards and noncolliding display decals.
Usage Blender -b original.blend -P detail_mesh_81.py -- stage_files_dir 81|81B
No change to wall, roof, physical surfaces, exact placement, original generation or other buildings.
"""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);kind=sys.argv[sys.argv.index('--')+2];name='Shakhterov'+kind
tex=out/'Game/Assets/City/Buildings/Textures/Shakhterov81';A=out/'Art/Blender';F=out/'Game/Assets/City/Buildings'/name;A.mkdir(parents=True,exist_ok=True);F.mkdir(parents=True,exist_ok=True)
def snap(o):
 return [(tuple(round(c,7) for c in v.co)) for v in o.data.vertices],[(tuple(p.vertices),p.material_index) for p in o.data.polygons],[[tuple(round(c,7) for c in x.uv) for x in layer.data] for layer in o.data.uv_layers]
old={o.name:snap(o) for o in bpy.data.objects if o.type=='MESH'}
S=bpy.data.objects[name+'_Signage'];O=bpy.data.objects[name+'_Entrances'];
def faces(tag):return [p for p in S.data.polygons if S.data.materials[p.material_index] and S.data.materials[p.material_index].name.endswith('Sign_'+tag)]
def basis(p):
 v=[S.data.vertices[j].co.copy() for j in p.vertices];C=sum(v,Vector((0,0,0)))/len(v);N=p.normal.copy();U=(v[1]-v[0]).normalized();return v,C,N,U

def decal(objname,items,mat):
 V=[];P=[];UV=[]
 for U,N,C,w,h,uv in items:
  # U is in increasing exact street s, as original sign UV. Top-left first.
  Z=Vector((0,0,1));a=C-U*w*.5+Z*h*.5;b=C+U*w*.5+Z*h*.5;c=C+U*w*.5-Z*h*.5;d=C-U*w*.5-Z*h*.5
  q=[a,b,c,d];u0,v0,u1,v1=uv;qq=[(u0,v1),(u1,v1),(u1,v0),(u0,v0)]
  if ((b-a).cross(c-a)).dot(N)<0:q.reverse();qq.reverse()
  j=len(V);V.extend(q);P.append((j,j+1,j+2,j+3));UV.extend(qq)
 mesh=bpy.data.meshes.new(objname);mesh.from_pydata(V,[],P);mesh.update();mesh.materials.append(mat);layer=mesh.uv_layers.new(name='UVMap')
 for i,v in enumerate(UV):layer.data[i].uv=v
 obj=bpy.data.objects.new(objname,mesh);bpy.context.scene.collection.objects.link(obj)
 return obj

if kind=='81':
 # Exact vertex indices from the native stored model. Verify exact source signatures before touching sign assemblies.
 for tag,index,vrange,targetW,shift in [('gratsiya',14,(2672,2716),3.88,-.66),('moyatsena',21,(2842,2886),3.53,.35)]:
  p=faces(tag)[0];assert p.index==index;vs,C,N,U=basis(p);w=(vs[1]-vs[0]).length;assert 4.7<w<8.4 and abs(C.z-2.96)<.01
  # Only contiguous sign plate (6 box sides and printed front); shrink and raise .23m so no earlier overhang obscures it.
  ids=set(j for k in range(index-6,index+1) for j in S.data.polygons[k].vertices)
  assert len(ids)==12,(tag,len(ids))
  for i in ids:
   v=S.data.vertices[i].co;off=v-C;du=off.dot(U);dz=off.z;v+=U*(du*(targetW/w-1)+shift);v.z=3.12+dz*.49/.48
  # The photo shows a thin shallower canopy below letters. This non-collider fixture alone is compacted; supports follow same affine transform.
  for i in range(*vrange):
   v=O.data.vertices[i].co;off=v-C;n=off.dot(N);assert 2.30<v.z<3.06 and abs(off.dot(U))<1.8 and -.40<n<1.5
   v+=N*(max(0,n+.30)*(.54-1));v.z=2.35+(v.z-2.35)*.70
 # Restore observed horizontal blue ribbed fascia (all 2 original UV faces, no large imaginary CSON lettering).
 cfaces=faces('cson');assert len(cfaces)==2
 for p in cfaces:
  for i in p.loop_indices:
   uv=S.data.uv_layers.active.data[i].uv;uv.y=.690+uv.y*.308
 p=cfaces[0];_,C,N,U=basis(p);C=C-U*1.63+N*.050;C.z=1.89
 plaque=decal('Shakhterov81_SignDetailPlaque',[(U,N,C,.39,.47,((20+3)/2048,1-(496-3)/512,(278-3)/2048,1-(176+3)/512))],S.data.materials[p.material_index])
 # Exact sign vertex changes outside collision. Check each group to avoid unspecified changes.
 allowed={S.name,O.name};detail=plaque.name
else:
 for p in faces('rossko_window'):
  for i in p.loop_indices:
   uv=S.data.uv_layers.active.data[i].uv;uv.y=(.25 if p.index==71 else .5)+.5*uv.y
 UV=json.loads((Path(__file__).with_name('quarter-sign-uv.json')).read_text());items=[]
 def add(tag,frac,z,w,h,art,depth=.073):
  p=faces(tag)[0];vs,C,N,U=basis(p);w0=(vs[1]-vs[0]).length
  C+=U*((frac-.5)*w0)+N*depth;C.z=z;items.append((U,N,C,w,h,UV[art]))
 # From 2025 panorama and actual March 2025/June 2024 facade card photographs.
 add('komfort',.46,2.80,1.90,1.10,'victoria');add('komfort',.88,2.73,1.36,.79,'rent');add('papa',.73,3.18,1.48,.88,'underwear')
 for j,frac in enumerate([.13,.22,.33]):add('begemag',frac,1.86,.42,.60,'promo'+str(j))
 # Exact source door at s55 of Rossko, fraction from original seg bounds in geometry.
 add('rossko',.45,2.05,.31,.43,'rossko_hours',.091)
 p=faces('rossko_window')[0];dd=decal('Shakhterov81B_SignDetailDecals',items,S.data.materials[p.material_index]);allowed={S.name};detail=dd.name
# Repack only edited source images for Blender authoring; FBX contains no embedded textures, Unity remap GUID preserved.
relinked=[]
for img in list(bpy.data.images):
 base=Path(img.filepath).name
 if not base.startswith('S81_') or not (tex/base).is_file() or img.source!='FILE':continue
 # Preserve image.vram color flags; replace exact PNG bytes.
 new=bpy.data.images.load(str(tex/base),check_existing=False);new.colorspace_settings.name=img.colorspace_settings.name;new.alpha_mode=img.alpha_mode;new.pack();assert hashlib.sha256(new.packed_file.data).hexdigest()==hashlib.sha256((tex/base).read_bytes()).hexdigest();img.user_remap(new);bpy.data.images.remove(img);new.name=base;new.filepath='//../../Game/Assets/City/Buildings/Textures/Shakhterov81/'+base;relinked.append(base)
S.data.update();O.data.update();changed=[]
for o in bpy.data.objects:
 if o.type=='MESH' and o.name in old and snap(o)!=old[o.name]:changed.append(o.name)
assert set(changed)==allowed,(changed,allowed)
assert all(snap(bpy.data.objects[k])==v for k,v in old.items() if 'Collision' in k), 'collision changed'
print('SIGN_ONLY',kind,changed,'new',detail,'relinked',relinked,flush=True)
# Preserve source scene orientation and original exporter settings.
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(A/(name+'.blend')),compress=True)

# The native Unity wrapper references an explicit list of named mesh subassets.
# Keep authoring decals editable in .blend; merge only the FBX export into Signage.
bpy.ops.object.select_all(action='DESELECT');S.select_set(True);bpy.data.objects[detail].select_set(True);bpy.context.view_layer.objects.active=S;bpy.ops.object.join()
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if o.type=='MESH':o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(F/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
