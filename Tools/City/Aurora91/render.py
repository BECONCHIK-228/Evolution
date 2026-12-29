import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
for name in ['Shakhterov91','Shakhterov91A']:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/(name+'.blend')));S=bpy.context.scene
 obj=[o for o in S.objects if o.type=='MESH' and '_LOD0' in o.name];v=[p.co for o in obj for p in o.data.vertices];low=Vector((min(p.x for p in v),min(p.y for p in v),0));hi=Vector((max(p.x for p in v),max(p.y for p in v),max(p.z for p in v)));C=(low+hi)*.5
 bpy.ops.mesh.primitive_plane_add(size=220,location=(C.x,C.y,-.055));ground=bpy.context.object;ground.name='preview-only neutral pavement';mat=bpy.data.materials.new('preview paving');mat.use_nodes=True;nt=mat.node_tree; p=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None) or nt.nodes.new('ShaderNodeBsdfPrincipled'); out=next((x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'),None) or nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs['BSDF'],out.inputs['Surface']);p.inputs['Base Color'].default_value=(.19,.18,.16,1);p.inputs['Roughness'].default_value=.94;ground.data.materials.append(mat)
 w=bpy.data.worlds.new('Soft summer sky');S.world=w;w.use_nodes=True;nt=w.node_tree; bg=next((x for x in nt.nodes if x.type=='BACKGROUND'),None) or nt.nodes.new('ShaderNodeBackground');out=next((x for x in nt.nodes if x.type=='OUTPUT_WORLD'),None) or nt.nodes.new('ShaderNodeOutputWorld');nt.links.new(bg.outputs['Background'],out.inputs['Surface']);bg.inputs[0].default_value=(.62,.73,.92,1);bg.inputs[1].default_value=.7
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(math.radians(35),math.radians(-26),math.radians(140));sun.data.energy=2.3;sun.data.angle=math.radians(5)
 bpy.ops.object.camera_add();cam=bpy.context.object;S.camera=cam;cam.data.lens=48;cam.data.clip_end=350
 S.render.engine='CYCLES';S.cycles.samples=10;S.cycles.use_denoising=True;S.render.resolution_x=1000;S.render.resolution_y=720;S.render.resolution_percentage=100;S.render.threads_mode='FIXED';S.render.threads=3;S.render.image_settings.file_format='PNG';S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
 H=hi.z;L=max(hi.x-low.x,hi.y-low.y);z=H*.55;dist=max(109,L*1.60,H*2.15)
 if name=='Shakhterov91':views=[('street',( .44,.89),dist,z,0),('yard',(-.77,-.65),dist,H*.50,0),('shops',(.48,.88),34,4.2,1)]
 else:views=[('street',(-.45,.89),dist,H*.50,0),('yard',(.62,-.80),dist,H*.48,0)]
 for view,xy,d,cz,detail in views:
  if detail:target=Vector((14,12,5.4));cam.data.lens=32
  else:target=Vector((C.x,C.y,H*.48));cam.data.lens=36
  direct=Vector((xy[0],xy[1],0)).normalized();cam.location=target+direct*d;cam.location.z=cz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();S.render.filepath=str(ROOT/'preview'/(name+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
