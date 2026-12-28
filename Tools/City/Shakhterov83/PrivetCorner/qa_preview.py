import bpy,json,hashlib,math
from mathutils import Vector
from pathlib import Path
w=Path(__file__).parent
p=[]
for ob in bpy.context.scene.objects:
 if ob.type!='MESH':continue
 me=ob.data;v=[tuple(q.co)for q in me.vertices];ps=[tuple(q.vertices)for q in me.polygons];uv=[tuple(q.uv)for q in me.uv_layers.active.data]if me.uv_layers.active else[]; b=(tuple(v),tuple(ps),tuple(uv),[m.name for m in me.materials]);sig=hashlib.sha256(repr(b).encode()).hexdigest()
 p.append({'name':ob.name,'mesh':me.name,'mat':[m.name for m in me.materials],'verts':len(v),'faces':len(ps),'bounds':[[min(a[i]for a in v)for i in range(3)],[max(a[i]for a in v)for i in range(3)]],'sig':sig,'location':tuple(ob.location)})
(w/'candidate_objects.json').write_text(json.dumps(p,indent=2));base={x['name']:x for x in json.load(open(w/'base_objects.json'))};new={x['name']:x for x in p};changed=[n for n in base if n in new and base[n]['sig']!=new[n]['sig']];removed=[n for n in base if n not in new];added=[n for n in new if n not in base];print('OBJECT DELTA same',len(set(base)&set(new))-len(changed),'changed',len(changed),'removed',len(removed),'added',len(added));print('CHANGED',changed);print('REMOVED',removed);print('ADDED',added)
(w/'delta_objects.json').write_text(json.dumps({'unchanged':[n for n in base if n in new and base[n]['sig']==new[n]['sig']],'changed':changed,'removed':removed,'added':added},indent=2))
for ob in bpy.context.scene.objects:
 if '_Collision' in ob.name:ob.hide_render=True
S=bpy.context.scene
# Only preview ground light/camera. Never write into authored .blend.
mat=bpy.data.materials.new('preview-pavement');mat.diffuse_color=(.26,.27,.25,1);mat.use_nodes=True;pr=mat.node_tree.nodes.get('Principled BSDF');pr.inputs['Base Color'].default_value=(.26,.27,.25,1);pr.inputs['Roughness'].default_value=.84
bpy.ops.mesh.primitive_plane_add(size=220,location=(30,-15,.19));o=bpy.context.object;o.data.materials.append(mat)
S.render.engine='BLENDER_EEVEE';S.render.resolution_x=1440;S.render.resolution_y=1000;S.render.resolution_percentage=100
S.world=bpy.data.worlds.new('PreviewWorld');S.world.use_nodes=True;bg=S.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.68,.78,.9,1);bg.inputs['Strength'].default_value=.55;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.25
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(math.radians(33),math.radians(-18),math.radians(-55));sun.data.energy=3.;sun.data.angle=math.radians(11)
bpy.ops.object.light_add(type='AREA',location=(57,-30,10));fill=bpy.context.object;fill.data.energy=1500;fill.data.shape='DISK';fill.data.size=15
bpy.ops.object.camera_add();cam=bpy.context.object;S.camera=cam;C=Vector((42.369377,-20.499578,0));out=Vector((.9586,-.2848,0));axis=Vector((.2848,.9586,0))
for n,eye,tar,lens in [ ('corner-close',C+out*8.6+axis*.4+Vector((0,0,1.8)),C+out*.4+Vector((0,0,1.75)),35),('corner-front',C+out*13+axis*1.1+Vector((0,0,2.4)),C+Vector((0,0,2.1)),34),('upper-corner',C+out*18+axis*1.6+Vector((0,0,4.2)),C+Vector((0,0,7.8)),37),('north-side',C+out*11-axis*7+Vector((0,0,2.3)),C+Vector((0,0,2.4)),32)]:
 cam.location=eye;cam.rotation_euler=(tar-eye).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;S.render.filepath=str(w/(n+'.png'));bpy.ops.render.render(write_still=True);print('rendered',n,flush=True)
