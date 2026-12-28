"""Editable authored yard meshes and RDS4 generation. Real model renders include
read-only references of six independently authored facade FBX files where available.
No surrounding reference geometry is ever exported into the site payload.
"""
from pathlib import Path
import bpy, math, sys, json, struct
from mathutils import Vector, Matrix
W=Path(__file__).resolve().parent; ROOT=W.parent
D=json.load(open(W/'yard_geometry.json')); M=D['meta']; ox,oz=M['origin'];rx,rz=M['right'];fx,fz=M['forward']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
PAL={'Road':(.105,.108,.105),'Walk':(.25,.25,.23),'Curb':(.43,.42,.39),'CurbRose':(.43,.31,.27),'Grass':(.25,.34,.15),'Pavers':(.42,.40,.37),'Paint':(.86,.85,.77),'Dark':(.045,.048,.045),'Steel':(.36,.40,.41),'White':(.83,.82,.77),'SignBlue':(.035,.18,.55),'Green':(.12,.28,.10),'FenceGreen':(.24,.28,.22),'Dirt':(.27,.20,.13),'Gravel':(.39,.34,.27),'Sand':(.58,.50,.36),'Rubber':(.33,.087,.067),'Roof':(.40,.43,.43),'MutedRed':(.52,.08,.06),'Wood':(.28,.155,.076),'Yellow':(.76,.55,.055),'Black':(.05,.06,.06),'Concrete':(.42,.41,.38)}
PAL.update({'ComfortPavers':(.5,.42,.3),'TanPavers':(.43,.36,.28),'RosePavers':(.40,.27,.22),'PhotoCurb':(.43,.36,.31),'CurbJoint':(.19,.16,.13),'StarMetal':(.44,.40,.31),'SignOrange':(.71,.24,.055),'SignPale':(.72,.67,.53)})
PHOTO_TEXTURES={'ComfortPavers':'Quarter8183ComfortPavers.png','TanPavers':'Quarter8183TanPavers.png','RosePavers':'Quarter8183RosePavers.png'}
MAT={}
for name,c in PAL.items():
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.79
 if name=='Pavers' or name in PHOTO_TEXTURES:
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(W/PHOTO_TEXTURES.get(name,'Quarter8183Pavers.png')));tx.image.pack();tx.extension='REPEAT';nt.links.new(tx.outputs['Color'],p.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.17;b.inputs['Distance'].default_value=.025;nt.links.new(tx.outputs['Color'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
 elif name in ['Road','Walk','Grass','Gravel','Sand','Rubber','Dirt','CurbRose','Curb','Concrete']:
  noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5 if name=='Grass' else 30;noise.inputs['Detail'].default_value=3.0;noise.inputs['Roughness'].default_value=.68;coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],noise.inputs['Vector']);ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.16;ramp.color_ramp.elements[0].color=(*[x*.79 for x in c],1);ramp.color_ramp.elements[1].position=.84;ramp.color_ramp.elements[1].color=(*[min(1,x*1.14)for x in c],1);nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],p.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.13;b.inputs['Distance'].default_value=.027 if name=='Grass'else .012;nt.links.new(noise.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
 elif name in ('Steel','StarMetal'):p.inputs['Metallic'].default_value=.32;p.inputs['Roughness'].default_value=.52
 MAT[name]=m
new=bpy.data.collections.new('Shakhterov 81–83 · editable yard');bpy.context.scene.collection.children.link(new);objs=[]
for g in D['groups']:
 name=g['name']+'_'+g['material'];mesh=bpy.data.meshes.new(name);mesh.from_pydata(g['vertices'],[],g['faces']);mesh.update();ob=bpy.data.objects.new(name,mesh);new.objects.link(ob);mesh.materials.append(MAT[g['material']]);uv=mesh.uv_layers.new(name='SurfaceUV')
 sc=4.0 if g['material'] in PHOTO_TEXTURES else 5.0 if g['material']=='Pavers' else 6.0
 for f in mesh.polygons:
  n=f.normal;axis=max(range(3),key=lambda q:abs(n[q]));axes=[i for i in range(3)if i!=axis]
  for l in f.loop_indices:
   v=mesh.vertices[mesh.loops[l].vertex_index].co;uv.data[l].uv=(v[axes[0]]/sc,v[axes[1]]/sc)
 ob['material_key']=g['material'];ob['collider']=g['solid'];ob['road_binding']=g['road'];objs.append(ob)
# Export only authored site, not preview context or house models.
bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(W/'Shakhterov8183Yard.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
with (W/'Shakhterov8183Yard.bytes').open('wb') as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(objs)))
 def string(v):b=v.encode();f.write(struct.pack('<H',len(b)));f.write(b)
 for o in objs:
  mesh=o.data;mesh.calc_loop_triangles();string(o.name);string(o['material_key']);string('');f.write(struct.pack('<BB',o['collider'],o['road_binding']))
  vs=[];inds=[];keys={};uv=mesh.uv_layers.active.data
  for tri in mesh.loop_triangles:
   if tri.area<1e-9:continue
   for l in reversed(tri.loops):
    p=mesh.vertices[mesh.loops[l].vertex_index].co;u=uv[l].uv;k=tuple(round(float(a),6)for a in (*p,*u));i=keys.get(k)
    if i is None:i=len(vs);keys[k]=i;vs.append((p.x,p.z,p.y,u.x,u.y))
    inds.append(i)
  f.write(struct.pack('<II',len(vs),len(inds)))
  for v in vs:f.write(struct.pack('<5f',*v))
  f.write(struct.pack('<'+'I'*len(inds),*inds))
print('RDS4 count',len(objs),'vertices',sum(len(o.data.vertices)for o in objs),'faces',sum(len(o.data.polygons)for o in objs),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Shakhterov8183Yard.blend'))
if '--mesh-only' in sys.argv:sys.exit(0)
# Preview only context. Native FBX local coordinates are dx,-dz,h, placed in stage.
ctx=bpy.data.collections.new('PREVIEW · exact house models and old road');bpy.context.scene.collection.children.link(ctx)
H=json.load(open(W/'exact/raw/house-six-exact.json'))
for address,h in H.items():
 P=h['world_rings'][0];piv=h['pivot'];print(address,piv,flush=True)
 if isinstance(piv,dict):px,pz=piv['x'],piv['z']
 else:px,pz=piv[0],piv[2]
 dx,dz=px-ox,pz-oz;tx=rx*dx+rz*dz;ty=fx*dx+fz*dz
 if address in ['83','83А']:
  fbx=ROOT/'houses83/stage/Game/Assets/City/Buildings'/('House_'+h['id']+'.fbx')
 else:
  fbx=ROOT/'houses81/models'/('Shakhterov'+address.replace('А','A').replace('Б','B').replace('В','V')+'.fbx')
 if not fbx.exists():raise RuntimeError('Missing actual model '+str(fbx))
 before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(fbx));im=set(bpy.data.objects)-before
 trans=Matrix(((rx,-rz,0,tx),(fx,-fz,0,ty),(0,0,1,0),(0,0,0,1)))
 for o in im:
  matrix=o.matrix_world.copy()
  if o.parent:o.parent=None
  o.matrix_world=trans@matrix
  for col in list(o.users_collection):col.objects.unlink(o)
  ctx.objects.link(o)
  if o.type!='MESH' or '_Collision' in o.name or 'collision' in o.name.lower():o.hide_render=True
 print('preview house',address,len(im),flush=True)
# FBX paths can be relative to the modeller's scratch. Locate only the six houses'
# exact existing own material textures by basename for true preview.
tex={p.name:p for d in [ROOT/'houses81/textures',ROOT/'houses83/stage/Game/Assets/City/Buildings/Textures'] for p in d.rglob('*.png')}
for im in bpy.data.images:
 if im.source!='FILE' or im.packed_file:continue
 p=tex.get(Path(im.filepath.replace('\\','/')).name)or tex.get(im.name)
 if p:
  try:im.filepath=str(p);im.reload()
  except Exception as e:print('texture reload',im.name,e,flush=True)
# Use the model authors' exact manifests as material reference (the same assignments
# the Unity importer uses). This also fixes FBX preview-only missing texture paths.
metadata={}
for f in (ROOT/'houses83').glob('*placement.json'):
 for m in json.load(open(f))['materials']:metadata[m['name']]=m
for f in (ROOT/'houses81/models').glob('*.json'):
 raw=json.load(open(f))
 if 'materials' in raw:metadata.update(raw['materials'])
for m in bpy.data.materials:
 key=m.name.rsplit('.',1)[0] if m.name.rsplit('.',1)[-1].isdigit() else m.name
 if key not in metadata or m in MAT.values():continue
 cfg=metadata[key];m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');p=nt.nodes.new('ShaderNodeBsdfPrincipled');nt.links.new(p.outputs['BSDF'],out.inputs['Surface']);col=cfg.get('baseColor',[1,1,1,1]);p.inputs['Base Color'].default_value=col;p.inputs['Metallic'].default_value=cfg.get('metallic',0);p.inputs['Roughness'].default_value=1-cfg.get('smoothness',.1)
 fp=cfg.get('albedoPath');fp=tex.get(Path(fp).name)if fp else None
 if fp:
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(fp),check_existing=True);mult=nt.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1;mult.inputs[2].default_value=col;nt.links.new(tx.outputs['Color'],mult.inputs[1]);nt.links.new(mult.outputs['Color'],p.inputs['Base Color'])
 fp=cfg.get('normalPath');fp=tex.get(Path(fp).name)if fp else None
 if fp:
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(fp),check_existing=True);tx.image.colorspace_settings.name='Non-Color';no=nt.nodes.new('ShaderNodeNormalMap');no.inputs['Strength'].default_value=cfg.get('normalStrength',.4);nt.links.new(tx.outputs['Color'],no.inputs['Color']);nt.links.new(no.outputs['Normal'],p.inputs['Normal'])
# Existing actual road triangle groups. Existing generic roads replaced in authored
# site are not drawn in preview; native previous approved detail stays.
W0=json.load(open(W/'runtime/8183-world-triangles.json'))['meshes']; omit=set(M['replaceLegacy'])|set(M['suppressPodium'])
for m in W0:
 path=m['path'];name=m['mesh'];
 if name in omit:continue
 if not('Радуга — южная детализация' in path or 'Шахтёров · Радуга — 230 м'in path or 'Цимлянская — детальный перекрёсток' in path):continue
 verts=[];fs=[]
 for i in range(0,len(m['triangles']),3):
  q=[]
  for v in m['triangles'][i:i+3]:
   x,z=v['x']-ox,v['z']-oz;q.append((rx*x+rz*z,fx*x+fz*z,v['y']))
  x=sum(v[0]for v in q)/3;y=sum(v[1]for v in q)/3
  if x < -160 or x>26 or y>55 or y<-290:continue
  fs.append((len(verts),len(verts)+2,len(verts)+1));verts+=q
 if not fs:continue
 mesh=bpy.data.meshes.new('PREVIEW_'+name);mesh.from_pydata(verts,[],fs);mesh.update();ob=bpy.data.objects.new('PREVIEW_'+name,mesh);ctx.objects.link(ob)
 key='Grass' if m['material']=='Grass'else 'Paint' if m['material']=='Marking'else 'Road' if m['material']=='Road'else 'Walk';mesh.materials.append(MAT[key])
bpy.ops.mesh.primitive_plane_add(size=620,location=(-75,-130,-.025));ground=bpy.context.object;ground.name='PREVIEW_base_ground';ground.data.materials.append(MAT['Grass'])
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=1500;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
if hasattr(scene,'eevee'):scene.eevee.taa_render_samples=24
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.57,.72,.90,1);bg.inputs['Strength'].default_value=.62
scene.view_settings.exposure=.20;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(math.radians(26),math.radians(-18),math.radians(-30));sun.data.energy=3.0;sun.data.angle=math.radians(12)
bpy.ops.object.light_add(type='AREA',location=(-3,-130,90));fill=bpy.context.object;fill.data.energy=3000;fill.data.shape='DISK';fill.data.size=170
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
shots=[('quarter_overview',(-255,-123,285),(-75,-125,0),34),('court_83',(-118,-29,22),(-59,-30,3),34),('court_81',(-114,-217,20),(-72,-214,3),35),('kindergarten',(-141,-151,29),(-104,-117,2),34),('north_drive',(-15,33,3.8),(-76,24,2.1),28),('81B_front',(-15,-97,2.8),(-46,-130,2.0),29),('81A_south',(-109,-269,2.8),(-109,-216,2),29)]
if '--quick' in sys.argv:shots=shots[:3];scene.render.resolution_percentage=80
for name,pos,tar,lens in shots:
 cam.location=pos;cam.rotation_euler=(Vector(tar)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;scene.render.filepath=str(W/(name+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)
