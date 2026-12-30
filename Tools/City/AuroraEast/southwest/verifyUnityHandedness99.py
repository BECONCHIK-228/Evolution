"""QA viewport using geographic camera placement. CityChunk applies -X scale to import;
Blender axes X=Xworld,Y=-Zworld,Z=up. Camera handedness changes image right.
Render with export texture and flip output horizontally to match Unity Camera.
This is a Blender-based check, not an actual Unity render.
"""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];m=json.loads((R/'qa/Shakhterov99.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(R/'models/Shakhterov99.fbx'))
scene=bpy.context.scene
for o in scene.objects:
 if o.type=='MESH':o.hide_render=o.name!='LOD0'
for mat in bpy.data.materials:
 if mat.name!='AuroraSW_Facades':continue
 for node in mat.node_tree.nodes:
  if node.type=='TEX_IMAGE':node.image.filepath=str(R/'models/AuroraSW_Facades.png');node.image.reload()
a,b=map(lambda p:Vector((p[0],-p[1],0)),m['footprintRingUnityXZ'][:2]);t=(b-a).normalized();normal=Vector((-t.y,t.x,0));center=a+(b-a)*.505+Vector((0,0,7.5))
c=bpy.data.cameras.new('Unity-Handedness QA');o=bpy.data.objects.new('Unity-Handedness QA',c);scene.collection.objects.link(o);o.location=center+normal*180+Vector((0,0,16));o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler();scene.camera=o;c.type='ORTHO';c.ortho_scale=38
scene.render.resolution_x=1140;scene.render.resolution_y=720;scene.render.resolution_percentage=100
w=bpy.data.worlds.new('Overcast');w.use_nodes=True;scene.world=w;w.node_tree.nodes['Background'].inputs[0].default_value=(.24,.31,.40,1);w.node_tree.nodes['Background'].inputs[1].default_value=.85
sun=bpy.data.lights.new('Sun','SUN');sun.energy=3.;sun.angle=.12;sob=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(sob);sv=normal+Vector((-.19,.13,.93));sob.rotation_euler=(-sv).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.076));ground=bpy.context.object;mg=bpy.data.materials.new('Neutral ground');mg.diffuse_color=(.21,.26,.23,1);ground.data.materials.append(mg)
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=6;scene.cycles.use_denoising=True;scene.cycles.max_bounces=2;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(R/'qa/99-export-atlas-blender-handedness.png');bpy.ops.render.render(write_still=True)
