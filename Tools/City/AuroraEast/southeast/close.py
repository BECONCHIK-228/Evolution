import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent.parent;S=R/'sources';Q=R/'qa';fp=json.loads((S/'footprints.json').read_text());
for k in ['107','109']:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(R/'models'/('Shakhterov'+k+'.fbx')));o=bpy.data.objects['LOD0'];s=bpy.context.scene
 for q in list(s.objects):q.hide_render=q!=o
 for node in o.material_slots[0].material.node_tree.nodes:
  if node.type=='TEX_IMAGE':node.image.filepath=str(S/'blender-atlas/AuroraSE_Facades.png');node.image.reload()
 vs=fp[k]['rings'][0];i=1 if k=='107' else 0;a,b=[Vector((x,-z,0)) for x,z in vs[i:i+2]];t=(b-a).normalized();n=Vector((-t.y,t.x,0));center=(a+b)*.5+Vector((0,0,3.8 if k=='107' else 4.5));direction=(n+(0.21 if k=='107' else .68)*t+Vector((0,0,.11 if k=='107' else .13))).normalized()
 s.world=bpy.data.worlds.new('Overcast');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.47,.56,.63,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.67;sd=bpy.data.lights.new('Sun','SUN');sd.energy=3.0;sd.angle=.17;sun=bpy.data.objects.new('Sun',sd);s.collection.objects.link(sun);sun.rotation_euler=(-(direction+Vector((-.38,.14,.67)))).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,-.074));g=bpy.context.object;mg=bpy.data.materials.new('Neutral ground');mg.diffuse_color=(.17,.215,.21,1);g.data.materials.append(mg)
 cd=bpy.data.cameras.new('Street');cd.type='PERSP';cd.lens=48 if k=='107' else 37;cam=bpy.data.objects.new('Street',cd);s.collection.objects.link(cam);cam.location=center+direction*(70 if k=='107' else 33);cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();s.camera=cam;s.render.resolution_x=1152;s.render.resolution_y=588;s.render.resolution_percentage=100;s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.cycles.max_bounces=2;s.render.filepath=str(Q/f'Shakhterov{k}-street-detail.png');bpy.ops.render.render(write_still=True)
