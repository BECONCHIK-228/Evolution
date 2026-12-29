"""Actual editable source asset; render visual checks without Unity or other scene changes."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
P=Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(P/'Art/Blender/FriendshipPark.blend'))
S=bpy.context.scene
for o in bpy.data.objects:
 if '_Collision' in o.name or '_VegLow_' in o.name:o.hide_render=True
bpy.ops.mesh.primitive_plane_add(size=280,location=(34,153,0))
ground=bpy.context.object;m=bpy.data.materials.new('preview exterior context neutral');m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.24,.26,.18,1);m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.92;ground.data.materials.append(m)
S.world=bpy.data.worlds.new('daylight');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.70,.77,.88,1);S.world.node_tree.nodes.get('Background').inputs[1].default_value=.75
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2.15;sun.data.angle=math.radians(20);sun.rotation_euler=(math.radians(30),math.radians(-38),math.radians(-25))
bpy.ops.object.camera_add();cam=bpy.context.object;S.camera=cam
S.render.engine='CYCLES';S.cycles.samples=26;S.cycles.use_denoising=False;S.render.resolution_x=1280;S.render.resolution_y=720;S.render.resolution_percentage=100;S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=93;S.view_settings.view_transform='AgX';S.render.threads_mode='FIXED';S.render.threads=4
for name,a,b,lens in [
 ('overview',(-102,105,144),(29,154,3),34),
 ('avenue',(-41,142,2.2),(-21,151,1.55),31),
 ('church',(16,73,4.0),(45,90,7.8),33),
 ('memorial',(-6.7,117.7,2.0),(-.8,119.25,1.02),42),
 ('playground',(15,188,4.7),(38,205,1.3),31),
 ('construction',(2.4,204,11.8),(54,162,7.4),42)]:
 if len(sys.argv)>sys.argv.index('--')+1 if '--' in sys.argv else False:
  if name not in sys.argv[sys.argv.index('--')+1:]:continue
 cam.location=a;cam.rotation_euler=(Vector(b)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 S.render.filepath=str(P/'work/outputs'/('Park-'+name+'.jpg'));bpy.ops.render.render(write_still=True)
