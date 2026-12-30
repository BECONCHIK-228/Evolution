"""Independent FBX round-trip, metre axes, original rim, LOD and real off-screen Blender renders."""
import bpy,sys,math,json,collections
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];Q=R/'qa';models=R/'models';result={}
for file in sorted(models.glob('*.fbx')):
 bpy.ops.wm.read_factory_settings(use_empty=True);meta=json.loads((Q/(file.stem+'.json')).read_text());bpy.ops.import_scene.fbx(filepath=str(file)); scene=bpy.context.scene
 objects={o.name:o for o in scene.objects if o.type=='MESH'};assert set(objects)=={'LOD0','LOD1','COL_Shell'},objects.keys()
 info={};zmax=None
 for n,o in objects.items():
  m=o.data;v=[o.matrix_world@x.co for x in m.vertices];assert all(math.isfinite(f) for vv in v for f in vv)
  m.calc_loop_triangles();area=[((v[t.vertices[1]]-v[t.vertices[0]]).cross(v[t.vertices[2]]-v[t.vertices[0]])).length*.5 for t in m.loop_triangles];assert min(area)>1e-8,(n,file,min(area))
  uv=[co for l in m.uv_layers[0].uv for co in l.vector];assert 0<=min(uv)<max(uv)<=1;assert len(set(tuple(round(x,4)for x in q) for q in v))>8
  mi=[min(q[k] for q in v)for k in range(3)];ma=[max(q[k]for q in v)for k in range(3)]
  info[n]={'vertices':len(v),'triangles':len(area),'smallestArea':round(min(area),8),'boundsBlenderXYZ':[[round(t,4)for t in mi],[round(t,4)for t in ma]]}
  assert len(o.material_slots)==1 and o.material_slots[0].material.name=='M12_Middle_Facades'
  if n=='COL_Shell':
   roof=[q for q in v if abs(q.z-(meta['heightParapetM']-.28))<.003]
   err=max(min(math.hypot(q.x-x,q.y+z) for q in roof)for x,z in meta['footprintRingUnityXZ'])
   assert err<.003,(err,file);info['originalRoofRimMaxErrorM']=round(err,8)
 assert info['LOD0']['triangles']>info['LOD1']['triangles']>info['COL_Shell']['triangles'];result[file.stem]=info
 # Reference contact renders are actual FBX roundtrip imagery; no manually drawn buildings.
 for n,o in objects.items():o.hide_render=n!='LOD0'
 o=objects['LOD0'];a,b=[Vector(q) for q in info['LOD0']['boundsBlenderXYZ']];center=(a+b)*.5
 key=meta['key']
 direction=Vector({'72':(-1,.03,.30),'72A':(-.85,-.65,.43),'70A':(-.55,-1,.49),'70':(-.35,-1,.39),'72BFitness':(-1,-.28,.42),'72V':(.82,.5,.38),'70B':(-1,.18,.38),'72B':(.30,1,.46)}[key]).normalized()
 camdat=bpy.data.cameras.new('QA');cam=bpy.data.objects.new('QA',camdat);scene.collection.objects.link(cam);cam.location=center+direction*240;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();camdat.type='ORTHO'
 scene.camera=cam;scene.render.resolution_x=720;scene.render.resolution_y=480;scene.render.resolution_percentage=100;camdat.clip_end=1000
 def cloth():
  rot=cam.rotation_euler.to_matrix().inverted(); pts=[rot@(o.matrix_world@v.co-center) for v in o.data.vertices]
  return max((max(p.x for p in pts)-min(p.x for p in pts)),1.5*(max(p.y for p in pts)-min(p.y for p in pts)))*1.13
 camdat.ortho_scale=cloth()
 # Images must resolve to original shared atlas file.
 mat=o.material_slots[0].material; nodes=mat.node_tree.nodes
 for node in nodes:
  if node.type=='TEX_IMAGE':node.image.filepath=str(R/'sources/blender-atlas/M12_Middle_Facades.png');node.image.reload()
 w=bpy.data.worlds.new('Overcast');w.use_nodes=True;scene.world=w;w.node_tree.nodes['Background'].inputs[0].default_value=(.24,.31,.40,1);w.node_tree.nodes['Background'].inputs[1].default_value=.85
 sun=bpy.data.lights.new('Sun','SUN');sun.energy=3.0;sun.angle=.12;sob=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(sob);sv=Vector((direction.x-.19,direction.y+.13,.93));sob.rotation_euler=(-sv).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.076));ground=bpy.context.object;mg=bpy.data.materials.new('Neutral ground');mg.diffuse_color=(.21,.26,.23,1);ground.data.materials.append(mg)
 scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.cycles.max_bounces=2;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(Q/(file.stem+'-preview.png'));bpy.ops.render.render(write_still=True)
 if key=='72':
  # Record a focused square-on street view of the actual dentist and residential bays.
  rr=meta['footprintRingUnityXZ'];aa,bb=Vector((rr[8][0],-rr[8][1],0)),Vector((rr[9][0],-rr[9][1],0))
  dp=Vector(((86.12439551-86.106)*111320*math.cos(math.radians(55.387))-meta['footprintPivotXZ'][0],-((55.4066034-55.387)*111320-meta['footprintPivotXZ'][1]),0));tt=(bb-aa).normalized();ss=max(6,min((bb-aa).length-7,(dp-aa).dot(tt)));center=aa+tt*ss+Vector((0,0,9));direction=Vector((-tt.y,tt.x,.14)).normalized()
  cam.location=center+direction*150;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();camdat.ortho_scale=39
  scene.cycles.samples=22;scene.render.resolution_x=980;scene.render.resolution_y=720;scene.render.filepath=str(Q/'Shakhterov72-street-close.png');bpy.ops.render.render(write_still=True)
 print('ROUNDTRIP',file.stem,info['originalRoofRimMaxErrorM'],flush=True)
(Q/'roundtrip.json').write_text(json.dumps(result,indent=2))
