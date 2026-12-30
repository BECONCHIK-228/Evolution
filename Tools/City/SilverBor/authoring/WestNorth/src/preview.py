from pathlib import Path
import math,sys,bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import *
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.use_denoising=True;scene.cycles.max_bounces=2
scene.render.resolution_x=1024;scene.render.resolution_y=664;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=93
scene.world=bpy.data.worlds.new('sky');scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.85,.92,1,1)
scene.view_settings.view_transform='Standard'
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2.05;sun.data.angle=.13
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.clip_end=1200
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.013));floor=bpy.context.object
mat=bpy.data.materials.new('ground');mat.diffuse_color=(.17,.18,.18,1);floor.data.materials.append(mat)
mat=bpy.data.materials.new('paint');mat.use_nodes=True;nt=mat.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(root/'Textures/SilverWest.png'));nt.links.new(tex.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])
def xyz(x,z,y):return Vector((x-1550,2700-z,y))
for d in json.load(open(root/'qa/candidate.json'))['models']:
 bpy.ops.import_scene.fbx(filepath=str(root/d['fbx']))
 x,_,z=d['pivotWorld']
 for ob in bpy.context.selected_objects:
  ob.location=xyz(x,z,0)
  ob.hide_render=not ob.name.endswith('LOD0')
  ob.data.materials[0]=mat
def render(label,position,aim,f=32):
 target=xyz(*aim);cam.location=xyz(*position);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=f;cam.scale.x=-1;scene.render.use_compositing=False
 sun.rotation_euler=Vector((target.x-cam.location.x+6,target.y-cam.location.y-5,-(target-cam.location).length)).to_track_quat('-Z','Y').to_euler()
 for ob in scene.objects:
  if ob.type=='MESH' and ob.name.startswith('SB'):ob.hide_render=not ob.name.endswith('LOD1' if label.endswith('Far') else 'LOD0')
 scene.render.filepath=str(root/'qa'/('raw'+label+'.jpg'));bpy.ops.render.render(write_still=True)
shots={'shops':((1421,2728,2),(1436,2709,4),29),'88':((1425,2649,2.1),(1443,2643,4),20),'nursery':((1578,2598,4),(1535,2588,5.1),29),'27':((1633,2701,3.8),(1622,2752,15),19),'25':((1775,2643,8),(1711,2649,13),24),'86':((1337,2644,7),(1395,2614,13),25),'towers':((1378,2767,53),(1478,2678,20),26),'92':((1549,2698,4),(1516,2708,22),17),'top':((1532,2402,375),(1552,2673,9),28)}
shots['towersFar']=shots['towers'];shots['nurseryFar']=shots['nursery'];shots['courtFar']=shots['27']
for key in shots:
 if '--' not in sys.argv or key in sys.argv:render(key,*shots[key])
