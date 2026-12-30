"""Generate product previews from the actual delivered, unaltered LOD0 mesh and its packed texture."""
from pathlib import Path
import bpy,json,math
from mathutils import Vector
P=Path(__file__).resolve().parents[3]; C=Path(__file__).parent;src=json.loads((C/'source.json').read_text());recs=json.loads((C/'panos.json').read_text());ref={r['name']:r['panorama'].get('point') for r in recs}; rows=json.loads((P/'manifest.json').read_text());out=P/'previews';out.mkdir(exist_ok=True)
for house,row in zip(src,rows):
 nid=row['id'];name=row['name'];
 if __import__('os').environ.get('SCHOOLVIEW') and name!='66А':continue
 bpy.ops.wm.open_mainfile(filepath=str(P/'editable'/('House_'+nid+'.blend'))); sc=bpy.context.scene
 for o in sc.objects:
  o.hide_render=not o.name.endswith('LOD0')
 sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.resolution_x=720;sc.render.resolution_y=480;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.73,.8,.86,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.68
 bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,-.055));ground=bpy.context.object;m=bpy.data.materials.new('PreviewGround');m.diffuse_color=(.22,.25,.19,1);ground.data.materials.append(m)
 d=ref[name];r=Vector((.75,-.53,.1)) if not d else Vector(((d['coordinates'][0]-house['lon'])*63500,-(d['coordinates'][1]-house['lat'])*111320,0));r=Vector((-1,.33,.06)) if name=='66А' else r;r.normalize();t=Vector((0,0,row['height']*.43));bpy.ops.object.camera_add(location=t+Vector((r.x*99,r.y*99,40)));cam=bpy.context.object;sc.camera=cam;cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=112;cam.data.clip_end=1600
 # Fit all LOD0 corners in camera coordinates while preserving aspect ratio and a generous margin.
 bb=[v.co.copy() for v in sc.objects[row['LOD0']].data.vertices]; inv=cam.rotation_euler.to_matrix().inverted(); pts=[inv@(v-t) for v in bb];ex=(max(v.x for v in pts)-min(v.x for v in pts));ey=(max(v.y for v in pts)-min(v.y for v in pts));cx=(max(v.x for v in pts)+min(v.x for v in pts))/2;cy=(max(v.y for v in pts)+min(v.y for v in pts))/2
 cam.data.ortho_scale=max(ex,ey*1.5)*1.12;cam.location+=cam.rotation_euler.to_matrix()@Vector((cx,cy,0))
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=Vector((-r.x+.70,-r.y-.24,-1.15)).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.6;sun.data.angle=.13
 sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
