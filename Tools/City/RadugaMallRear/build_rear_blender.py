"""Generate editable Blender file, mesh-only FBX and RDS4 binary. Optional existing mall model for visual QA, never exported."""
from pathlib import Path
import math,sys,struct,json
import bpy
from mathutils import Vector
W=Path(__file__).parent
D=json.loads((W/'rear_geometry.json').read_text());j=D['meta'];yaw=math.radians(j['yaw']);c=math.cos(yaw);s=math.sin(yaw)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def srgb(a):return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
pal={'Road':(.325,.326,.319),'RoadPatch':(.353,.352,.343),'RoadDark':(.298,.30,.294),'Walk':(.486,.483,.462),'Plaza':(.55,.53,.49),'PlazaJoint':(.49,.476,.445),'PaversRed':(.49,.38,.33),'Curb':(.628,.61,.568),'CurbRose':(.58,.42,.37),'Grass':(.46,.58,.33),'Soil':(.37,.29,.20),'Gravel':(.446,.425,.388),'Paint':(.88,.87,.82),'Yellow':(.99,.74,.07),'Dark':(.19,.20,.205),'Steel':(.54,.56,.58),'White':(.83,.82,.77),'SignRed':(.78,.045,.045),'SignBlue':(.105,.32,.78)}
materials={}
for n,v in pal.items():
 v=tuple(srgb(x)for x in v);m=bpy.data.materials.new(n);m.diffuse_color=(*v,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*v,1);p.inputs['Roughness'].default_value=.84
 if n in ['Steel']:p.inputs['Metallic'].default_value=.58;p.inputs['Roughness'].default_value=.35
 if n in ['Road','RoadPatch','RoadDark','Walk','Plaza','PaversRed','Curb','CurbRose','Grass','Soil','Gravel']:
  nodes=m.node_tree.nodes;links=m.node_tree.links;tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=64 if n in ['Road','RoadPatch','RoadDark'] else 23;tex.inputs['Detail'].default_value=2.2
  texcoord=nodes.new('ShaderNodeTexCoord');links.new(texcoord.outputs['Object'],tex.inputs['Vector']);ramp=nodes.new('ShaderNodeValToRGB')
  f=.23 if n in ['Grass','Gravel','Soil'] else .13
  ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*[x*(1-f)for x in v],1)
  ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*[x*(1+f)for x in v],1)
  links.new(tex.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs['Color'],p.inputs['Base Color'])
  bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.01;links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
 materials[n]=m
sc=bpy.context.scene
objs=[]
colls={}
for g in D['groups']:
 vs,fs=g['vertices'],g['faces']
 if not vs or not fs:continue
 n=g['name'];m=g['material'];mesh=bpy.data.meshes.new(n+'_'+m);mesh.from_pydata(vs,[],fs);mesh.update()
 ob=bpy.data.objects.new(n+'_'+m,mesh);mesh.materials.append(materials[m]);ob['collision']=g['solid'];ob['road_binding']=g['road'];ob['stage_material']=m
 section='Паркинг – внутренние уровни' if n.startswith('garage')else ('Знаки и ограждения' if n.startswith(('temple','fork_restriction'))else 'Двор – покрытия и благоустройство')
 if section not in colls:
  cc=bpy.data.collections.new(section);sc.collection.children.link(cc);colls[section]=cc
 colls[section].objects.link(ob);uv=mesh.uv_layers.new(name='WorldUV')
 for f in mesh.polygons:
  for i in f.loop_indices:
   x,z,h=mesh.vertices[mesh.loops[i].vertex_index].co;wx=j['origin'][0]+c*x+s*z;wz=j['origin'][1]-s*x+c*z
   uv.data[i].uv=((x*.2,z*.2)if m=='PaversRed' else (wx*.2,wz*.2))if abs(f.normal.z)>.65 else ((wx if abs(f.normal.y)>.65 else wz)*.2,h*.2)
 objs.append(ob)
sc['notes']='Радуга: земля и парковочные покрытия по фото/OSM. Внутренние 3 уровня разметки оценочные. Существующий ТЦ не включен в экспорт.'
# Export ONLY authored exterior and markings. Existing model remains separate.
bpy.ops.wm.save_as_mainfile(filepath=str(W/'RadugaMallRear.blend'),compress=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in objs:ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(W/'RadugaMallRear.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
with (W/'RadugaMallRear.bytes').open('wb')as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(objs)))
 def string(s):
  b=s.encode();f.write(struct.pack('<H',len(b)));f.write(b)
 for ob in objs:
  mesh=ob.data;mesh.calc_loop_triangles();string(ob.name);string(ob['stage_material']);string('');f.write(struct.pack('<BB',ob['collision'],ob['road_binding']))
  vs=[];inds=[];keys={};uv=mesh.uv_layers.active.data
  for tr in mesh.loop_triangles:
   if tr.area<1e-9:continue
   for loop in reversed(tr.loops):
    v=mesh.vertices[mesh.loops[loop].vertex_index].co;u=uv[loop].uv;k=tuple(round(float(a),6)for a in (*v,*u))
    i=keys.get(k)
    if i is None:i=len(vs);keys[k]=i;vs.append((v.x,v.z,v.y,u.x,u.y))
    inds.append(i)
  f.write(struct.pack('<II',len(vs),len(inds)))
  for v in vs:f.write(struct.pack('<5f',*v))
  f.write(struct.pack('<'+'I'*len(inds),*inds))
print('RDS4 PASS',len(objs),sum(len(o.data.polygons)for o in objs))
if '--mesh-only'in sys.argv:sys.exit(0)
# Existing mall model used ONLY to inspect relation in Blender. Legacy site
# batches and old internal markings hidden in preview by their actual names.
args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
fbx=args[0] if args else ''
if fbx:
 prev=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=fbx)
 for ob in set(bpy.data.objects)-prev:
  if ob.type!='MESH':continue
  if ob.name.startswith('Двор · проезды') or ob.name.startswith('Летнее озеленение торца')or ob.name.startswith('Крытая парковка · рампы и разм') and any('белая разметка'in m.name for m in ob.data.materials):ob.hide_render=True
# Preview base & exact current neighbor outlines, never exported.
bpy.ops.mesh.primitive_plane_add(size=900,location=(24,70,-.032));bpy.context.object.name='PREVIEW_base';bpy.context.object.data.materials.append(materials['Grass'])
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=18;scene.cycles.use_denoising=False
scene.render.resolution_x=1280;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.40,.58,.82,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.52
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(math.radians(29),math.radians(-38),math.radians(-46));sun.data.energy=3.;sun.data.angle=math.radians(18)
# Preview-only low uniform fill lights representing existing linear garage fixtures.
# Lights never included in the exported .blend or Unity payload.
for level in [.04,3.55,7.10]:
 for x in [-35,-15]:
  for z in [64,83,104,121]:
   bpy.ops.object.light_add(type='AREA',location=(x,z,level+3.03))
   lamp=bpy.context.object;lamp.data.energy=125.;lamp.data.shape='DISK';lamp.data.size=4.0
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
for name,pos,target,lens,ortho in [
 ('rear-plan',(30,76,250),(30,76,.15),32,221),
 ('rear-overview',(42,195,95),(20,69,2),39,0),
 ('north-service',(-70,44,2.4),(-58.8,93,.7),31,0),
 ('inner-court',(38,147,4.2),(23,76,.6),30,0),
 ('south-service',(137,31,2.4),(108,54,.6),30,0),
 ('covered-ground',(-35,60,1.6),(-25,118,.9),24,0),
 ('covered-level2',(-34,61,5.1),(-23,116,4.2),24,0)]:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO'if ortho else 'PERSP'
 if ortho:cam.data.ortho_scale=ortho
 else:cam.data.lens=lens
 scene.render.filepath=str(W/(name+'.png'));bpy.ops.render.render(write_still=True)
