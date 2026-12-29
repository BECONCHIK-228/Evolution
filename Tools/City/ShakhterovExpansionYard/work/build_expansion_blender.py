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
PAL={'Road':(.105,.108,.105),'Walk':(.25,.25,.23),'Curb':(.43,.42,.39),'CurbRose':(.43,.31,.27),'Grass':(.25,.34,.15),'Pavers':(.42,.40,.37),'Paint':(.86,.85,.77),'Dark':(.045,.048,.045),'Steel':(.36,.40,.41),'White':(.83,.82,.77),'SignBlue':(.035,.18,.55),'Green':(.12,.28,.10),'FenceGreen':(.24,.28,.22),'Dirt':(.27,.20,.13),'Trail':(.36,.30,.21),'LotDirt':(.30,.28,.24),'Gravel':(.39,.34,.27),'Sand':(.58,.50,.36),'Rubber':(.33,.087,.067),'Roof':(.40,.43,.43),'MutedRed':(.52,.08,.06),'Wood':(.28,.155,.076),'Yellow':(.76,.55,.055),'Black':(.05,.06,.06),'Concrete':(.42,.41,.38),'GrassWorn':(.252,.337,.157),'PaleOchre':(.72,.60,.30),'BlueSteel':(.055,.34,.50),'Pink':(.59,.23,.27),'HeatInsulation':(.31,.33,.32)}
MAT={}
for name,c in PAL.items():
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.79
 if name=='Pavers':
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(W/'QuarterExpansionPavers.png'));tx.image.pack();tx.extension='REPEAT';nt.links.new(tx.outputs['Color'],p.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.17;b.inputs['Distance'].default_value=.025;nt.links.new(tx.outputs['Color'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
 elif name in ['Road','Walk','Grass','GrassWorn','Gravel','Sand','Rubber','Dirt','Trail','LotDirt','CurbRose','Curb','Concrete','HeatInsulation']:
  noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5 if name in ('Grass','GrassWorn') else 30;noise.inputs['Detail'].default_value=3.0;noise.inputs['Roughness'].default_value=.68;coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],noise.inputs['Vector']);ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.16;ramp.color_ramp.elements[0].color=(*[x*.79 for x in c],1);ramp.color_ramp.elements[1].position=.84;ramp.color_ramp.elements[1].color=(*[min(1,x*1.14)for x in c],1);nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],p.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.13;b.inputs['Distance'].default_value=.027 if name in ('Grass','GrassWorn') else .012;nt.links.new(noise.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
 elif name=='Steel':p.inputs['Metallic'].default_value=.32;p.inputs['Roughness'].default_value=.52
 MAT[name]=m
new=bpy.data.collections.new('Shakhterov 85–81 · authored yard extension');bpy.context.scene.collection.children.link(new);objs=[]
for g in D['groups']:
 name=g['name']+'_'+g['material'];name=name if name not in bpy.data.meshes else name+('_solid' if g['solid'] else '_detail');mesh=bpy.data.meshes.new(name);mesh.from_pydata(g['vertices'],[],g['faces']);mesh.update();ob=bpy.data.objects.new(name,mesh);new.objects.link(ob);mesh.materials.append(MAT[g['material']]);uv=mesh.uv_layers.new(name='SurfaceUV')
 sc=5.0 if g['material']=='Pavers' else 6.0
 for f in mesh.polygons:
  n=f.normal;axis=max(range(3),key=lambda q:abs(n[q]));axes=[i for i in range(3)if i!=axis]
  for l in f.loop_indices:
   v=mesh.vertices[mesh.loops[l].vertex_index].co;uv.data[l].uv=(v[axes[0]]/sc,v[axes[1]]/sc)
 ob['material_key']=g['material'];ob['collider']=g['solid'];ob['road_binding']=g['road'];objs.append(ob)
# Export only authored site, not preview context or house models.
bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(W/'ShakhterovExpansionYard.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
with (W/'ShakhterovExpansionYard.bytes').open('wb') as f:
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
bpy.ops.wm.save_as_mainfile(filepath=str(W/'ShakhterovExpansionYard.blend'))
if '--mesh-only' in sys.argv:sys.exit(0)
# QA render only; actual independent models used when available. They are never
# exported in the yard source .blend/.fbx/RDS4. Existing building placeholders
# deliberately neutral context, labelled in docs, not asset output.
ctx=bpy.data.collections.new('PREVIEW · native existing site and 13 facade contexts');bpy.context.scene.collection.children.link(ctx)
ROOT=W.parent.parent;source=json.load(open(W.parent/'exact/raw/nearby-houses.json'));HH={h['id']:h for h in source};target=set(M['targets']);metadata={}
tex={p.name:p for d in [ROOT/'west85/stage/Game/Assets/City/Buildings/Textures',ROOT/'quarter-east/textures'] for p in d.rglob('*.png')}
models={}
for f in (ROOT/'west85').glob('*placement.json'):
 d=json.load(open(f));fpath=ROOT/'west85/stage/Game/Assets/City/Buildings'/('House_'+d['id']+'.fbx');models[d['id']]=fpath
 for m in d.get('materials',[]):metadata[m['name']]=m
for f in (ROOT/'quarter-east/models').glob('*.json'):
 d=json.load(open(f));models[d['id']]=f.with_suffix('.fbx');mm=d.get('materials',{});
 if isinstance(mm,dict):metadata.update(mm)
 else:
  for v in mm:metadata[v['name']]=v
for id,f in models.items():
 if id not in HH or not f.exists() or id=='606531412992':continue
 h=HH[id];piv=h['pivot'];dx,dz=piv['x']-ox,piv['z']-oz;tx=rx*dx+rz*dz;ty=fx*dx+fz*dz
 before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(f));im=set(bpy.data.objects)-before
 trans=Matrix(((rx,-rz,0,tx),(fx,-fz,0,ty),(0,0,1,0),(0,0,0,1)))
 for obj in im:
  matrix=obj.matrix_world.copy()
  if obj.parent:obj.parent=None
  obj.matrix_world=trans@matrix
  for col in list(obj.users_collection):col.objects.unlink(obj)
  ctx.objects.link(obj)
  if obj.type!='MESH' or '_Collision' in obj.name or 'collision' in obj.name.lower():obj.hide_render=True
 print('actual reference model',id,len(im),flush=True)
for im in bpy.data.images:
 if im.source!='FILE' or im.packed_file:continue
 p=tex.get(Path(im.filepath.replace('\\','/')).name)or tex.get(im.name)
 if p:
  try:im.filepath=str(p);im.reload()
  except Exception as e:print('texture reload skipped',im.name,str(e),flush=True)
for mat in bpy.data.materials:
 key=mat.name.rsplit('.',1)[0] if mat.name.rsplit('.',1)[-1].isdigit() else mat.name
 if key not in metadata or mat in MAT.values():continue
 cfg=metadata[key];mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');p=nt.nodes.new('ShaderNodeBsdfPrincipled');nt.links.new(p.outputs['BSDF'],out.inputs['Surface']);col=cfg.get('baseColor',[1,1,1,1]);col=(*col,1) if len(col)==3 else col;p.inputs['Base Color'].default_value=col;p.inputs['Metallic'].default_value=cfg.get('metallic',0);p.inputs['Roughness'].default_value=1-cfg.get('smoothness',.1)
 fp=cfg.get('albedoPath');fp=tex.get(Path(fp).name)if fp else None
 if fp:
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(fp),check_existing=True);mult=nt.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1;mult.inputs[2].default_value=col;nt.links.new(tx.outputs['Color'],mult.inputs[1]);nt.links.new(mult.outputs['Color'],p.inputs['Base Color'])
 fp=cfg.get('normalPath');fp=tex.get(Path(fp).name)if fp else None
 if fp:
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(fp),check_existing=True);tx.image.colorspace_settings.name='Non-Color';no=nt.nodes.new('ShaderNodeNormalMap');no.inputs['Strength'].default_value=cfg.get('normalStrength',.4);nt.links.new(tx.outputs['Color'],no.inputs['Color']);nt.links.new(no.outputs['Normal'],p.inputs['Normal'])
# Prior site geometry rendered from genuine native triangle snapshot, not approximated.
VM=json.load(open(W.parent/'runtime/expansion14-world-triangles.json'))['meshes']
for m in VM:
 name=m['mesh'];path=m['path'];
 if not any(k in path for k in ['Шахтёров 81–83 · квартал','Радуга — южная детализация','Шахтёров · Радуга','Цимлянская — детальный перекрёсток','Шахтёров · к школе']):continue
 verts=[];fs=[]
 for i in range(0,len(m['triangles']),3):
  q=[]
  for v in m['triangles'][i:i+3]:
   x,z=v['x']-ox,v['z']-oz;q.append((rx*x+rz*z,fx*x+fz*z,v['y']))
  x=sum(v[0]for v in q)/3;y=sum(v[1]for v in q)/3
  if x < -278 or x>13 or y>286 or y<-290:continue
  fs.append((len(verts),len(verts)+2,len(verts)+1));verts+=q
 if not fs:continue
 mesh=bpy.data.meshes.new('PREVIEW_'+name);mesh.from_pydata(verts,[],fs);mesh.update();ob=bpy.data.objects.new('PREVIEW_'+name,mesh);ctx.objects.link(ob)
 mat='Grass' if m['material']=='Grass'else 'Paint' if m['material']=='Marking'else 'Road' if m['material']=='Road'else 'Walk';mesh.materials.append(MAT[mat])
# Read-only actual source terrain shape and old building context. Not baked in package.
contextmat=bpy.data.materials.new('PREVIEW_only_massing');contextmat.diffuse_color=(.42,.39,.33,1)
for id,h in HH.items():
 if id in models or id=='606531412992':continue
 p=h['stageRings'][0];x,t=h['stagePivot'];
 if x<-275 or x>-10 or t<-285 or t>275:continue
 levels={'83':17.2,'83А':17.4,'81Б':16.4,'81':15.5,'81А':14.9,'81В':6.2};label=h['nearAddresses'][0][1].split(' ')[-1];height=levels.get(label,5.0)
 vs=[(q[0],-q[1],z)for z in (0,height) for q in p];n=len(p);fs=[tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)];mesh=bpy.data.meshes.new('PREVIEW_mass_'+id);mesh.from_pydata(vs,[],fs);mesh.update();ob=bpy.data.objects.new('PREVIEW_mass_'+id,mesh);ctx.objects.link(ob);mesh.materials.append(contextmat)
# Actual generic axis strips in separate preview collection (not part of exported site).
for m in D.get('previewGeneric',[]):
 mesh=bpy.data.meshes.new('PREVIEW_'+m['name']);mesh.from_pydata(m['vertices'],[],m['faces']);mesh.update();ob=bpy.data.objects.new('PREVIEW_'+m['name'],mesh);ctx.objects.link(ob);mesh.materials.append(MAT[m['material']])
bpy.ops.mesh.primitive_plane_add(size=900,location=(-135,0,-.025));ground=bpy.context.object;ground.name='PREVIEW_base_ground';ground.data.materials.append(MAT['Grass'])
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=1500;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
if hasattr(scene,'eevee'):scene.eevee.taa_render_samples=24
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.57,.72,.90,1);bg.inputs['Strength'].default_value=.63
scene.view_settings.exposure=.12;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(math.radians(26),math.radians(-18),math.radians(-30));sun.data.energy=3.;sun.data.angle=math.radians(12)
bpy.ops.object.light_add(type='AREA',location=(-140,115,100));fill=bpy.context.object;fill.data.energy=3400;fill.data.shape='DISK';fill.data.size=165
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
shots=[('expansion_overview',(-490,-135,430),(-133,0,0),0,650),('court85A_eye',(-197,132,2.1),(-191,109,1.3),30,0),('court85A_from_above',(-183,97,47),(-140,119,4),33,0),('Noginskaya10_court',(-146,22,18),(-173,47,3),34,0),('school_gate_and_field',(-208,-224,45),(-173,-140,4),34,0),('Tsimlyanskaya_fence',(-187,-272,2.1),(-175,-246,1.0),31,0)]
if '--quick' in sys.argv:scene.render.resolution_percentage=80
for name,pos,tar,lens,ortho in shots:
 cam.location=pos;cam.rotation_euler=(Vector(tar)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO' if ortho else 'PERSP';cam.data.ortho_scale=ortho or 35;cam.data.lens=lens or 32;scene.render.filepath=str(W/(name+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)
