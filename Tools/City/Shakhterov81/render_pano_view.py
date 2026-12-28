import bpy,math,sys,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent
n='Shakhterov81B';j=json.load(open(R/'models'/(n+'.json')));bpy.ops.wm.open_mainfile(filepath=str(R/'models'/(n+'.blend')));S=bpy.context.scene
# Exact 2025 panorama heading and camera source position, estimated camera height calibrated against base of building.
lon,lat,ang,pitch=86.115712,55.398883,284.330109,5.837627
worldX=(lon-86.106)*111320*math.cos(math.radians(55.387));worldZ=(lat-55.387)*111320
X=worldX-j['pivot']['x'];Y=-(worldZ-j['pivot']['z']);A,E=map(math.radians,(ang,pitch));d=Vector((math.cos(E)*math.sin(A),-math.cos(E)*math.cos(A),math.sin(E)))
bpy.ops.mesh.primitive_plane_add(size=350,location=(0,0,-.045));g=bpy.context.object;g.name='Preview only';m=bpy.data.materials.new('preview paving');m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.22,.21,.19,1);m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.95;g.data.materials.append(m)
w=bpy.data.worlds.new('Overcast');S.world=w;w.use_nodes=True;w.node_tree.nodes.get('Background').inputs[0].default_value=(.72,.79,.86,1);w.node_tree.nodes.get('Background').inputs[1].default_value=.9
bpy.ops.object.camera_add(location=(X,Y,2.3));cam=bpy.context.object;S.camera=cam;cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler();cam.data.sensor_fit='HORIZONTAL';cam.data.lens=36/(2*math.tan(math.radians(97.017601/2)))
S.render.engine='CYCLES';S.cycles.samples=28;S.cycles.use_denoising=False;S.render.resolution_x=1363;S.render.resolution_y=695;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.render.filepath=str(R/'preview'/'Shakhterov81B-reference-camera.png');bpy.ops.render.render(write_still=True)
