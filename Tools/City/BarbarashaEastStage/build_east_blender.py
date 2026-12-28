"""Editable Blender source + packed Unity meshes. Built on Artem's two exact manual avenue axes."""
from pathlib import Path
import bpy, json, math, random, struct, sys
from mathutils import Vector
import bmesh
from math import sin,cos,pi,sqrt,ceil
HERE=Path(__file__).resolve().parent
D=json.loads((HERE/'east_geometry.json').read_text()); A=D['meta']['A']; L=D['meta']['E']; D0=D; D=D['meta']
random.seed(428)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials):
 if m.users==0:bpy.data.materials.remove(m)
# Colors are native authored approximations; no panorama imagery.
PAL={
 'Road':(.27,.27,.25),'Walk':(.37,.37,.35),'Curb':(.55,.53,.48),'CurbRose':(.53,.36,.33),
 'Grass':(.25,.36,.15),'Pavers':(.52,.48,.42),'Bed':(.52,.52,.49),'Groove':(.16,.16,.15),
 'Rail':(.54,.56,.58),'Paint':(.84,.83,.75),'Yellow':(.99,.74,.07),'Dark':(.12,.13,.13),
 'Steel':(.42,.45,.46),'White':(.83,.82,.77),'LeafA':(.27,.40,.12),'LeafB':(.17,.30,.095),
 'LeafC':(.38,.47,.16),'Bark':(.26,.18,.11),'Facade':(.66,.62,.52),'FacadeLight':(.80,.77,.68),
 'Panel':(.49,.46,.39),'Brick':(.43,.25,.18),'GlassBlue':(.18,.27,.31),'GlassDark':(.075,.12,.15),
 'Glass':(.36,.48,.51),'Roof':(.24,.25,.24),'SignBlue':(.035,.18,.55),'SignRed':(.78,.045,.045),
 'Amber':(.96,.41,.035),'CarSilver':(.52,.59,.63),'CarBlue':(.06,.18,.30),'CarRed':(.52,.06,.035),
 'CarWhite':(.83,.84,.83),'CarBlack':(.09,.10,.11),'Rubber':(.035,.035,.035),'Wood':(.38,.24,.13)
}
def mat(name):
 m=bpy.data.materials.new(name);m.diffuse_color=(*PAL[name],1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*PAL[name],1)
 p.inputs['Roughness'].default_value=.84 if name in ['Road','Walk','Grass','Pavers','Bed','Brick'] else .5
 if name in ['Road','Walk','Pavers','Bed','Curb','CurbRose','Facade','Brick','Grass','Bark','Gravel']:
  nodes=m.node_tree.nodes; links=m.node_tree.links; tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=58 if name=='Gravel' else (35 if name=='Road' else 21)
  tex.inputs['Detail'].default_value=3.0; tex.inputs['Roughness'].default_value=.75
  coord=nodes.new('ShaderNodeTexCoord');links.new(coord.outputs['Geometry'] if 'Geometry' in coord.outputs else coord.outputs['Object'],tex.inputs['Vector'])
  ramp=nodes.new('ShaderNodeValToRGB'); c=PAL[name];factor=.48 if name=='Gravel' else (.12 if name=='Road' else .18)
  ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*[max(.0,x*(1-factor)) for x in c],1)
  ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*[min(1,x*(1+factor)) for x in c],1)
  links.new(tex.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs['Color'],p.inputs['Base Color'])
  bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.012;links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
 if name in ['Steel','Rail','CarSilver']:p.inputs['Metallic'].default_value=.62;p.inputs['Roughness'].default_value=.31
 if name.startswith('Car'):p.inputs['Roughness'].default_value=.25;p.inputs['Metallic'].default_value=.25
 if name in ['GlassDark','GlassBlue','Glass']:p.inputs['Metallic'].default_value=.20;p.inputs['Roughness'].default_value=.20
 return m
PAL.update({'Gravel':(.33,.32,.28),'SignalRed':(.65,.025,.02),'SignalAmber':(.85,.45,.025),'SignalGreen':(.02,.42,.18)})
# Rendering uses linear-light values. Runtime sRGB tints come from the project's road kit.
def from_srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
PAL.update({'Road':(.325,.326,.319),'Walk':(.486,.483,.462),'Gravel':(.446,.425,.388),'Curb':(.628,.61,.568),'CurbRose':(.622,.573,.533),'Rail':(.60,.62,.635),'Steel':(.54,.56,.58),'Dark':(.19,.20,.205),'Groove':(.24,.23,.22),'Grass':(.46,.58,.33),'SignalOrange':(.97,.51,.08),'SignBlue':(.105,.32,.78),'Paint':(.88,.87,.82)})
for k in list(PAL):PAL[k]=tuple(from_srgb(x)for x in PAL[k])
MAT={k:mat(k)for k in PAL}

B={(g['name'],g['material'],g['solid'],g['road'],''):(g['vertices'],g['faces'],[False]*len(g['faces'])) for g in D0['groups']}
# Build Blender mesh batches, exact same geometry will be packed for Unity.
objs=[]
for k,(verts,faces,sm) in B.items():
 if not verts or not faces:continue
 name,m,solid,road,house=k
 mesh=bpy.data.meshes.new(name+'_'+m);mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new(name+'_'+m,mesh);bpy.context.scene.collection.objects.link(obj);mesh.materials.append(MAT[m])
 for poly,shade in zip(mesh.polygons,sm):poly.use_smooth=shade
 if name=='street_trees' and m.startswith('Leaf'):
  bm=bmesh.new();bm.from_mesh(mesh)
  bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001)
  bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
  bm.to_mesh(mesh);bm.free();mesh.update()
  for poly in mesh.polygons:poly.use_smooth=True
 uv=mesh.uv_layers.new(name='WorldUV')
 for poly in mesh.polygons:
  for loop in poly.loop_indices:
   x,y,z=mesh.vertices[mesh.loops[loop].vertex_index].co
   wx=D['origin'][0]+D['right'][0]*x+D['forward'][0]*y
   wz=D['origin'][1]+D['right'][1]*x+D['forward'][1]*y
   uv.data[loop].uv=(wx*.2,wz*.2)if abs(poly.normal.z)>.6 else ((wx if abs(poly.normal.y)>.6 else wz)*.2,z*.2)
 obj['stage_material']=m;obj['collider']=solid;obj['road_binding']=road;obj['house_id']=house
 obj['preview_only']=name.startswith('PREVIEW')
 objs.append(obj)
# A true 3D preview, not exported ground/background proxies.
bpy.ops.mesh.primitive_plane_add(size=850,location=(150,-270,-.027));ground=bpy.context.object;ground.name='PREVIEW_base_ground';ground.data.materials.append(MAT['Grass'])
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=1500;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.40,.58,.82,1)
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.48
scene.view_settings.exposure=.15;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN',location=(10,-280,100));sun=bpy.context.object;sun.rotation_euler=(math.radians(26),math.radians(-26),math.radians(-32));sun.data.energy=2.85;sun.data.angle=math.radians(18)
bpy.ops.object.light_add(type='AREA',location=(-24,-280,85));fill=bpy.context.object;fill.data.energy=2600;fill.data.shape='DISK';fill.data.size=110
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
def camera(pos,target,lens=35):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='PERSP';cam.data.lens=lens
# Save actual model including editable groups.
camera((48,-340,74),(148,-270,.4),36)
scene['attribution']='Existing Evolution OSM axes: © OpenStreetMap contributors (ODbL). Geometry, materials and signage authored; photographs not embedded.'
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'BarbarashaEastStage.blend'),compress=True)
# Export the modeled mesh only, no preview-only geometry, lights or camera.
bpy.ops.object.select_all(action='DESELECT')
for ob in objs:
 if not ob['preview_only']:ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(HERE/'BarbarashaEastStage.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
# Compact explicit Unity mesh asset in stage-local X / height / forward coordinates.
# Reverse winding when swapping Blender Y and Z. Preserve UVs, actual material names.
actual=[o for o in objs if not o['preview_only']]
with (HERE/'BarbarashaEastStage.bytes').open('wb') as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(actual)))
 def string(s):
  b=s.encode();f.write(struct.pack('<H',len(b)));f.write(b)
 for ob in actual:
  mesh=ob.data;mesh.calc_loop_triangles()
  string(ob.name);string(ob['stage_material']);string(ob['house_id']);f.write(struct.pack('<BB',ob['collider'],ob['road_binding']))
  # Reuse vertices by exact pos+uv; careful not to discard UV splits.
  vs=[];inds=[];keys={};uv=mesh.uv_layers.active.data
  for tri in mesh.loop_triangles:
   if tri.area<1e-9:continue
   for loop in reversed(tri.loops):
    v=mesh.vertices[mesh.loops[loop].vertex_index].co
    uvp=uv[loop].uv
    key=tuple(round(float(a),6)for a in (*v,*uvp))
    i=keys.get(key)
    if i is None:
     i=len(vs);keys[key]=i;vs.append((v.x,v.z,v.y,uvp.x,uvp.y))
    inds.append(i)
  f.write(struct.pack('<II',len(vs),len(inds)))
  for v in vs:f.write(struct.pack('<5f',*v))
  f.write(struct.pack('<'+'I'*len(inds),*inds))
print('RDS4 groups',len(actual),'vertices',sum(len(o.data.vertices)for o in actual),'faces',sum(len(o.data.polygons)for o in actual))
if '--mesh-only' in sys.argv:print('STAGE_MESH_PASS');sys.exit(0)
scene.render.engine='CYCLES';bpy.context.view_layer.cycles.use_denoising=False;scene.cycles.samples=12;scene.cycles.use_denoising=False;scene.render.bake.use_pass_direct=True
scene.render.resolution_x=1000;scene.render.resolution_y=640;scene.render.resolution_percentage=100
for name,pos,target,lens in [
 ('east-overview',(87,-365,83),(148,-269,.4),35),
 ('east-at-driver-height',(108,-266.7,1.76),(64,-266.6,2.1),29),
 ('east-pedestrian-crossing',(233.3,-278.9,2.15),(228.8,-260.5,.20),29),
 ('east-sports-sidewalk',(159,-257.4,1.52),(180,-258.8,.64),32)]:
 camera(pos,target,lens);scene.render.filepath=str(HERE/(name+'.png'));bpy.ops.render.render(write_still=True)

