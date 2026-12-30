import bpy,math,json
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1]
for a in json.loads((P/'manifest.json').read_text()):
 bpy.ops.wm.open_mainfile(filepath=str(P/a['blend']));S=bpy.context.scene
 for name in ('LOD1','COL_Shell'):bpy.data.objects[name].hide_render=True
 S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=2;S.render.threads_mode='FIXED';S.render.threads=2
 S.render.resolution_x=500;S.render.resolution_y=390;S.render.resolution_percentage=100;S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=82
 S.world=bpy.data.worlds.new('Overcast') if S.world is None else S.world;S.world.use_nodes=True;wn=S.world.node_tree;bg=next((x for x in wn.nodes if x.type=='BACKGROUND'),None) or wn.nodes.new('ShaderNodeBackground');out=next((x for x in wn.nodes if x.type=='OUTPUT_WORLD'),None) or wn.nodes.new('ShaderNodeOutputWorld');wn.links.new(bg.outputs['Background'],out.inputs['Surface']);bg.inputs[0].default_value=(.82,.85,.9,1);bg.inputs[1].default_value=.9
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(.63,-.52,-.30);sun.data.energy=2.2;sun.data.angle=math.radians(21)
 obj=bpy.data.objects['LOD0'];p=[obj.matrix_world@Vector(q) for q in obj.bound_box];target=sum(p,Vector())/8;dia=max(math.dist(p[0],x) for x in p)
 bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,-.045));floor=bpy.context.object;floor.data.materials.append(bpy.data.materials.new('QA ground'));floor.data.materials[0].diffuse_color=(.26,.33,.23,1)
 name=a['address'].split()[-1];direction=Vector({'76':(-1,-.38,.42),'78':(-1,-.85,.57),'74Б':(.28,-1,.49),'74В':(.75,-.97,.59),'74А':(1,.70,.42),'74':(1,.66,.42)}[name]).normalized()
 bpy.ops.object.camera_add(location=target+direction*dia*1.35);cam=bpy.context.object;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';S.camera=cam;ivt=cam.rotation_euler.to_matrix().inverted();screen=[ivt@(q-target) for q in p];u=max(x.x for x in screen)-min(x.x for x in screen);v=max(x.y for x in screen)-min(x.y for x in screen);cam.data.ortho_scale=max(u,v*500/390)*1.13
 S.view_settings.view_transform='Standard';S.view_settings.exposure=-.25;S.render.filepath=str(P/'qa'/('preview_'+str(a['id'])+'.jpg'));bpy.ops.render.render(write_still=True)
