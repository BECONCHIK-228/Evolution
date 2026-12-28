import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;src=json.load(open(R/'source/raw/House_89918237696-source.json'));rr=src['rings'][0]['vertices'];a=Vector((rr[1]['x'],-rr[1]['y'],0));b=Vector((rr[2]['x'],-rr[2]['y'],0));t=(b-a).normalized();out=Vector((-t.y,t.x,0));L=(b-a).length;F=lambda s:11.5+(36.4-s)*.014+1.2*max(0,-s)/5.4;P=lambda s:F(s)+6.69
V=lambda s,d,z:a+t*s+out*d+Vector((0,0,z));bpy.ops.wm.open_mainfile(filepath=str(R/'models/Shakhterov81B.blend'));scene=bpy.context.scene
# Preview ground only. Not exported, not part of user scene.
bpy.ops.mesh.primitive_plane_add(size=350,location=(0,0,.19-.004));g=bpy.context.object;g.data.materials.append(bpy.data.materials['S81_ComfortPavers']);uv=g.data.uv_layers.active
for poly in g.data.polygons:
 for idx in poly.loop_indices:
  v=g.data.vertices[g.data.loops[idx].vertex_index].co;uv.data[idx].uv=(v.dot(out)/4,v.dot(t)/4)
w=bpy.data.worlds.new('preview neutral daylight');scene.world=w;w.use_nodes=True;g=w.node_tree.nodes.get('Background');g.inputs[0].default_value=(.82,.85,.89,1);g.inputs[1].default_value=.9
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(-out-t*.30+Vector((0,0,-.8))).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.3;sun.data.angle=math.radians(7)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_end=350;scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.samples=18;scene.cycles.use_denoising=False;scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';(R/'preview').mkdir(exist_ok=True)
views=[('roof-overview',V(35,58,42),V(33,8,7.5),39),('street',V(33,54,1.9),V(30,8,8.0),26),('south-entrance',V(15,27,1.9),V(15,12,3.8),29),('rossko-close',V(57,27,1.9),V(56,12,3.4),30)]
keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [q[0] for q in views]
for n,eye,aim,lens in views:
 if n not in keys:continue
 cam.location=eye;cam.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;scene.render.filepath=str(R/'preview'/(n+'.png'));bpy.ops.render.render(write_still=True)
