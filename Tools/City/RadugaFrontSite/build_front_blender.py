"""Raduga genuine model, source meshes and RDS4 Unity pack, preview existing FBX only."""
from pathlib import Path
import bpy, math, sys, json, struct
from mathutils import Vector
HERE=Path(__file__).resolve().parent
D=json.loads((HERE/'front_geometry.json').read_text()); M=D['meta']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
PAL={'Road':(.145,.147,.14),'Walk':(.33,.315,.295),'LegacyWalk':(.37,.37,.35),'Curb':(.49,.46,.42),'CurbRose':(.43,.29,.26),'Grass':(.25,.36,.15),'Pavers':(.50,.40,.35),'Paint':(.88,.87,.80),'PaintFaded':(.65,.64,.59),'Yellow':(.99,.74,.07),'Dark':(.045,.048,.045),'Groove':(.13,.115,.10),'Steel':(.47,.49,.5),'White':(.83,.82,.77),'SignBlue':(.035,.18,.55),'SignRed':(.78,.045,.045),'Roof':(.40,.43,.43),'Glass':(.26,.39,.45)}
MAT={}
for name,c in PAL.items():
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.82
 if name=='Pavers':
  tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(HERE/'RadugaFrontPavers.png'));tx.image.pack();tx.extension='REPEAT';nt.links.new(tx.outputs['Color'],p.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.16;b.inputs['Distance'].default_value=.005;nt.links.new(tx.outputs['Color'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],p.inputs['Normal'])
 elif name in ['Road','Walk','LegacyWalk','CurbRose','Curb','Grass']:
  tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=36 if name=='Road' else 24;tex.inputs['Detail'].default_value=3.0;tex.inputs['Roughness'].default_value=.75
  co=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(co.outputs['Object'],tex.inputs['Vector']);r=nt.nodes.new('ShaderNodeValToRGB');factor=.17 if name=='Road' else .12;r.color_ramp.elements[0].position=.16;r.color_ramp.elements[0].color=(*[cc*(1-factor)for cc in c],1);r.color_ramp.elements[1].position=.84;r.color_ramp.elements[1].color=(*[cc*(1+factor)for cc in c],1);nt.links.new(tex.outputs['Fac'],r.inputs[0]);nt.links.new(r.outputs['Color'],p.inputs['Base Color']);bb=nt.nodes.new('ShaderNodeBump');bb.inputs['Strength'].default_value=.20;bb.inputs['Distance'].default_value=.006;nt.links.new(tex.outputs['Fac'],bb.inputs['Height']);nt.links.new(bb.outputs['Normal'],p.inputs['Normal'])
 if name=='Steel':p.inputs['Metallic'].default_value=.55;p.inputs['Roughness'].default_value=.35
 if name=='Glass':p.inputs['Alpha'].default_value=.30;p.inputs['Roughness'].default_value=.20; m.surface_render_method='DITHERED';m.diffuse_color=(*c,.3)
 MAT[name]=m
col=bpy.data.collections.new('01 · Радуга — передняя площадка (editable)');bpy.context.scene.collection.children.link(col)
objs=[]
for g in D['groups']:
 n,m=g['name'],g['material'];mesh=bpy.data.meshes.new(n+'_'+m);mesh.from_pydata(g['vertices'],[],g['faces']);mesh.update();ob=bpy.data.objects.new(n+'_'+m,mesh);col.objects.link(ob);mesh.materials.append(MAT[m]);uv=mesh.uv_layers.new(name='WorldUV')
 for poly in mesh.polygons:
  if n=='yellow_half_sphere_bollards':poly.use_smooth=True
  for l in poly.loop_indices:
   x,y,z=mesh.vertices[mesh.loops[l].vertex_index].co;wx=M['origin'][0]+M['right'][0]*x+M['forward'][0]*y;wz=M['origin'][1]+M['right'][1]*x+M['forward'][1]*y
   uv.data[l].uv=(x*.2,y*.2) if m=='Pavers' else ((wx*.2,wz*.2)if abs(poly.normal.z)>.6 else ((wx if abs(poly.normal.y)>.6 else wz)*.2,z*.2))
 ob['material_key']=m;ob['collider']=g['solid'];ob['road_binding']=g['road'];objs.append(ob)
# Export only new road kit parts, completely independent from existing mall/context.
bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(HERE/'RadugaFrontSite.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
with (HERE/'RadugaFrontSite.bytes').open('wb') as f:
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
# Actual editable new model without the unrelated older building included.
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'RadugaFrontSite.blend'))
if '--mesh-only' in sys.argv:sys.exit(0)
# Render with a read-only import of currently placed mall and actual world triangle data
# to inspect joins visually. Never export these preview-only objects.
context=bpy.data.collections.new('PREVIEW · existing Unity geometry');bpy.context.scene.collection.children.link(context)
fbx=HERE/'source/Game/Assets/City/Buildings/TRC_Raduga.fbx'
if not fbx.exists():fbx=HERE.parents[2]/'Game/Assets/City/Buildings/TRC_Raduga.fbx'
before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(fbx));imported=set(bpy.data.objects)-before
for o in imported:
 for col0 in list(o.users_collection):col0.objects.unlink(o)
 context.objects.link(o)
 if o.type=='MESH' and ('Студия' in o.name or 'Площадка рендера' in o.name):o.hide_render=True
 print('FBX',o.name,tuple(round(q,2)for q in o.dimensions),flush=True)
# Existing road/stops from exact snapshot: only near front, and old portion not replaced.
W=json.loads((HERE/'runtime/unity-before/mall-world-triangles.json').read_text())['meshes'];CO=math.cos(math.radians(117.96887));SI=math.sin(math.radians(117.96887))
def local(v):
 x,z=v['x']-M['origin'][0],v['z']-M['origin'][1];return (CO*x-SI*z,SI*x+CO*z,v['y'])
def skipname(b):
 n=b['mesh'];p=b['path']
 if p in ['Дорожное полотно','Тротуары и дорожки','Разметка','Рельеф']:return True
 if 'Радуга — южная детализация' in p:return True if 'road_west' not in n and 'road_east' not in n and 'driveway_east' not in n and 'curb' not in n and 'walk' not in n and 'verge' not in n else False
 return 'Шахтёров · Радуга — 230 м' not in p
for m in W:
 if skipname(m):continue
 v=[local(q)for q in m['triangles']];tris=[];verts=[]
 for i in range(0,len(v),3):
  p=v[i:i+3];x=sum(q[0]for q in p)/3;y=sum(q[1]for q in p)/3
  if x < -100 or x>158 or y>35 or y<-90:continue
  # Omit only old replaced shoulder in preview; exact old road itself remains.
  if '01 · В сторону школы/' in m['path'] and m['mesh'] in ['Бордюр','Газон','Тротуар','Расширения въездов'] and -85.0<x<-56.9:continue
  tris.append((len(verts),len(verts)+2,len(verts)+1));verts+=p
 if not tris:continue
 mesh=bpy.data.meshes.new('PREVIEW_'+m['mesh']);mesh.from_pydata(verts,[],tris);mesh.update();ob=bpy.data.objects.new('PREVIEW_'+m['mesh'],mesh);context.objects.link(ob)
 key='Grass' if m['material']=='Grass'else 'Paint' if m['material']=='Marking'else 'Road' if m['material']=='Road'else 'Walk';mesh.materials.append(MAT[key])
bpy.ops.mesh.primitive_plane_add(size=420,location=(15,-10,-.035));ground=bpy.context.object;ground.name='PREVIEW_base_ground';ground.data.materials.append(MAT['Grass'])
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE_NEXT';scene.render.resolution_x=1500;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.57,.72,.90,1);bg.inputs['Strength'].default_value=.56
scene.view_settings.exposure=.10;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(math.radians(30),math.radians(-18),math.radians(-30));sun.data.energy=3.1;sun.data.angle=math.radians(15)
bpy.ops.object.light_add(type='AREA',location=(25,-100,72));fill=bpy.context.object;fill.data.energy=1800;fill.data.shape='DISK';fill.data.size=120
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
shots=[('front_overview',(24,-145,94),(24,-11,0),26),('north_entrance',(-39,-30.4,2.1),(-27,-20.3,1.3),30),('south_entrance',(59,-28.4,2.4),(76,-20.7,1.0),30),('front_aisle',(95,-29.3,2.8),(2,-28.9,1.1),28),('north_junction',(-86,-62,21),(-66,-29,0),35),('south_corner',(142,-47,22),(121,-13,0),35),('front_stop',(8,-42.7,2.7),(M['stopX'],M['stopZ'],1.3),30)]
if '--quick' in sys.argv:shots=shots[:1]+[shots[1],shots[5]];scene.render.resolution_percentage=75
if '--final' in sys.argv:shots=[shots[0],shots[1],shots[2],shots[4],shots[5],shots[6]]
for name,pos,tar,lens in shots:
 cam.location=pos;cam.rotation_euler=(Vector(tar)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;scene.render.filepath=str(HERE/(name+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)
