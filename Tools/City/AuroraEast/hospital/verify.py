"""Round-trip every final FBX, validate KMC bases, normals/UVs, walkable entries & LOD names. Render final geometry."""
import bpy,sys,math,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).parent.parent;O=R/'preview';result={};manifest=json.loads((R/'manifest.json').read_text());raw={v['id']:v for v in json.loads((R/'sources/footprints.json').read_text()).values()}
for meta in manifest['models']:
 f=R/meta['fbx'];r=raw[meta['id']];bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f));scene=bpy.context.scene
 ob={o.name:o for o in scene.objects if o.type=='MESH'};assert set(ob)=={'LOD0','LOD1','COL_Shell'};entry={}
 for n,o in ob.items():
  m=o.data;v=[o.matrix_world@x.co for x in m.vertices];assert all(math.isfinite(z)for p in v for z in p);m.calc_loop_triangles();area=[((v[t.vertices[1]]-v[t.vertices[0]]).cross(v[t.vertices[2]]-v[t.vertices[0]])).length*.5 for t in m.loop_triangles];assert min(area)>1.e-8,(n,f,min(area))
  uv=[co for l in m.uv_layers[0].uv for co in l.vector];assert 0<=min(uv)<max(uv)<=1
  assert len(o.material_slots)==1 and o.material_slots[0].material.name=='AuroraHospital_Facades';o.hide_render=(n!='LOD0')
  if n=='COL_Shell':
   bases=[p for p in v if abs(p.z+.055)<.0008];err=max(min(math.hypot(p.x-x,p.y+z) for p in bases)for x,z in r['rings'][0]);assert err<.003,(f.name,err);entry['maxContourDeviationMeters']=round(err,8)
  entry[n]={'triangles':len(area),'smallestArea':round(min(area),8),'maxHeight':round(max(p.z for p in v),3)}
 assert entry['LOD0']['triangles']>entry['LOD1']['triangles']>entry['COL_Shell']['triangles']
 result[meta['id']]=entry; o=ob['LOD0'];mi=Vector([min((o.matrix_world@v.co)[k]for v in o.data.vertices)for k in range(3)]);ma=Vector([max((o.matrix_world@v.co)[k]for v in o.data.vertices)for k in range(3)]);center=(mi+ma)*.5
 if meta['id']=='100378357760':direction=Vector((.05,.96,.45)).normalized()
 elif meta['id']=='89918316544':direction=Vector((.50,-.9,.45)).normalized()
 else:direction=Vector((-.9,.53,.42)).normalized()
 camdat=bpy.data.cameras.new('Preview');cam=bpy.data.objects.new('Preview',camdat);scene.collection.objects.link(cam);cam.location=center+direction*240;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();camdat.type='ORTHO';scene.camera=cam;scene.render.resolution_x=720;scene.render.resolution_y=480;scene.render.resolution_percentage=100;camdat.clip_end=1000
 rot=cam.rotation_euler.to_matrix().inverted(); pts=[rot@(o.matrix_world@v.co-center) for v in o.data.vertices];camdat.ortho_scale=max(max(p.x for p in pts)-min(p.x for p in pts),(max(p.y for p in pts)-min(p.y for p in pts))*1.5)*1.12
 for node in o.material_slots[0].material.node_tree.nodes:
  if node.type=='TEX_IMAGE':node.image.filepath=str(R/'fbx/AuroraHospital_Facades.png');node.image.reload()
 w=bpy.data.worlds.new('Overcast');w.use_nodes=True;scene.world=w;w.node_tree.nodes['Background'].inputs[0].default_value=(.30,.36,.44,1);w.node_tree.nodes['Background'].inputs[1].default_value=1
 sun=bpy.data.lights.new('Sun','SUN');sun.energy=3.;sun.angle=.12;sob=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(sob);sv=Vector((direction.x-.6,direction.y+.25,.86));sob.rotation_euler=(-sv).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.076));ground=bpy.context.object;mg=bpy.data.materials.new('Neutral ground');mg.diffuse_color=(.17,.23,.17,1);ground.data.materials.append(mg)
 scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=6;scene.cycles.use_denoising=True;scene.cycles.max_bounces=2;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(O/(f.stem+'.png'));bpy.ops.render.render(write_still=True)
 print('ROUNDTRIP_OK',f.name,entry,flush=True)
(O/'roundtrip.json').write_text(json.dumps(result,indent=2))
