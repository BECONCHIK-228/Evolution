"""Render genuine model previews on CPU, from externally saved editable sources."""
import bpy,json,sys,math
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parents[1]
MAN=json.load(open(D/'manifest.json'))
for m in MAN:
 n=m['name'];bpy.ops.wm.open_mainfile(filepath=str(D/m['blend']));s=bpy.context.scene
 s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=3
 s.render.resolution_x=720;s.render.resolution_y=480;s.render.resolution_percentage=100
 s.world=bpy.data.worlds.new('Studio sky');s.world.use_nodes=True;nt=s.world.node_tree;bg=next((k for k in nt.nodes if k.type=='BACKGROUND'),None) or nt.nodes.new('ShaderNodeBackground');op=next((k for k in nt.nodes if k.type=='OUTPUT_WORLD'),None) or nt.nodes.new('ShaderNodeOutputWorld');nt.links.new(bg.outputs[0],op.inputs[0]);bg.inputs[0].default_value=(.82,.88,1,1);bg.inputs[1].default_value=.65
 s.view_settings.view_transform='AgX';worldxy=[Vector((a,-b,0))for a,b in m['footprintXZ']];edges=list(zip(worldxy,worldxy[1:]+worldxy[:1]))
 ed=m['entranceFacades'][0]['edge'] if m['entranceFacades'] else max(range(len(edges)),key=lambda i:(edges[i][0]-edges[i][1]).length)
 if n.endswith('80') or n.endswith('86'):ed=min((i for i in range(len(edges)) if i!=ed),key=lambda i:- (edges[i][0]-edges[i][1]).length)
 a,b=edges[ed];t=(b-a).normalized();normal=Vector((-t.y,t.x,0));aim=Vector((0,0,m['expectedHeight']*.47));view=(normal*.88-t*.46+Vector((0,0,.37))).normalized()
 camdat=bpy.data.cameras.new('Studio camera');cam=bpy.data.objects.new('Studio camera',camdat);s.collection.objects.link(cam);s.camera=cam;cam.location=aim+view*200;cam.rotation_euler=(-view).to_track_quat('-Z','Y').to_euler();camdat.type='ORTHO'
 q=cam.rotation_euler.to_quaternion().inverted();projs=[q@(v+Vector((0,0,z))-aim)for v in worldxy for z in(0,m['expectedHeight'])]
 x=[v.x for v in projs];y=[v.y for v in projs];camdat.ortho_scale=max(max(x)-min(x),(max(y)-min(y))*1.5)*1.12;cam.location+=cam.rotation_euler.to_quaternion()@Vector(((max(x)+min(x))/2,(max(y)+min(y))/2,0));camdat.clip_end=500
 li=bpy.data.lights.new('Sun','SUN');li.energy=2.7;li.angle=.12;sun=bpy.data.objects.new('Studio sun',li);s.collection.objects.link(sun);sun.rotation_euler=(-(normal*.8+t*.4+Vector((0,0,1.08)))).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.071));ground=bpy.context.object;g=bpy.data.materials.new('Neutral studio');g.diffuse_color=(.21,.25,.24,1);ground.data.materials.append(g)
 s.render.filepath=str(D/'preview'/(n+'.png'));bpy.ops.render.render(write_still=True);print('RENDER_OK',n,flush=True)
