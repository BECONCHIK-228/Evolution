import bpy,math
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1];O=D/'output'
bpy.ops.wm.open_mainfile(filepath=str(O/'House_326932763648.blend'))
scene=bpy.context.scene
# Render building exterior only, avoid displaying surrounding private context.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.055));ground=bpy.context.object;mat=bpy.data.materials.new('preview ground');mat.diffuse_color=(.22,.31,.16,1);ground.data.materials.append(mat)
mat2=bpy.data.materials.new('preview ground PBR');mat2.use_nodes=True;mat2.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.24,.32,.16,1);ground.data.materials.clear();ground.data.materials.append(mat2)
bpy.ops.object.light_add(type='SUN',location=(10,-20,45));l=bpy.context.object;l.rotation_euler=(math.radians(26),math.radians(-24),math.radians(-25));l.data.energy=3
world=bpy.data.worlds.new('SummerOvercast');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.49,.65,.82,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.65;scene.world=world
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.render.resolution_x=1000;scene.render.resolution_y=680;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='JPEG'
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.lens=34;scene.camera=cam
for name,loc,p in [('orange',(6,62,7),(0,26,3.8)),('blue',(-9,-62,7),(0,-26,3.6)),('threequarter',(45,46,19),(0,0,3.5))]:
 cam.location=loc;cam.rotation_euler=(Vector(p)-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(O/(name+'.jpg'));bpy.ops.render.render(write_still=True)
