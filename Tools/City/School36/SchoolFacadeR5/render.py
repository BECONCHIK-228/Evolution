from pathlib import Path
import bpy,json,math
from mathutils import Vector
D=Path(__file__).resolve().parents[1]
for row in json.loads((D/'qa/art-cameras.json').read_text()):
 bpy.ops.wm.open_mainfile(filepath=str(D/'models/SBor11B.blend'));s=bpy.context.scene
 s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.max_bounces=2;s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.view_settings.view_transform='Standard';s.render.resolution_x=1200;s.render.resolution_y=740;s.render.resolution_percentage=100
 s.world=bpy.data.worlds.new('Outdoor');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.62,.73,.85,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.8
 bpy.ops.object.light_add(type='SUN');bpy.context.object.data.energy=2.2;bpy.context.object.rotation_euler=Vector((.4,.65,-1.2)).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=330,location=(0,0,-.045));mat=bpy.data.materials.new('Generic preview ground');mat.diffuse_color=(.25,.25,.25,1);bpy.context.object.data.materials.append(mat)
 bpy.ops.object.camera_add(location=row['eye']);cam=bpy.context.object;s.camera=cam;cam.data.lens=36;cam.data.clip_end=350;cam.rotation_euler=(Vector(row['target'])-Vector(row['eye'])).to_track_quat('-Z','Y').to_euler()
 s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=93;s.render.filepath=str(D/'qa'/f"{row['tag']}.jpg");bpy.ops.render.render(write_still=True)
