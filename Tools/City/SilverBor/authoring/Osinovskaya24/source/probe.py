"""Reopen FBXs without source scene. Test from projected world anchors, optionally render the FBXs."""
import sys,json,math,bpy,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'qa';out.mkdir(exist_ok=True)
report=[]
for m in json.loads((ROOT/'integration_manifest.json').read_text())['models']:
 n=m['k'];bpy.ops.wm.read_factory_settings(use_empty=True)
 path=ROOT/m['fbx'];assert hashlib.sha256(path.read_bytes()).hexdigest()==m['fbxSHA256']
 bpy.ops.import_scene.fbx(filepath=str(path))
 scene=bpy.context.scene
 objects=list(scene.objects)
 assert set(m['meshStats'])==set(o.name for o in objects)
 assert set(mat.name for mat in bpy.data.materials)==set(t['name'] for t in m['materialSpecs'])
 trees={}
 for o in objects:
  me=o.data;me.calc_loop_triangles();name=o.name;s=m['meshStats'][name]
  assert len(me.loop_triangles)==s['triangles'] and all(t.area>1e-10 for t in me.loop_triangles)
  assert all(math.isfinite(x) for v in me.vertices for x in v.co)
  assert me.uv_layers.active and all(0<=x<=1 for p in me.uv_layers.active.data for x in p.uv)
  trees[name.split('_')[-1]]=BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True)
  o.hide_render=not name.endswith('_LOD0')
 X,_,Z=m['pivotWorld']
 def p(xyz):return Vector((xyz[0]-X,Z-xyz[2],xyz[1]))
 def height(point,tree='Collision'):
  hit=trees[tree].ray_cast(point+Vector((0,0,1.77)),Vector((0,0,-1)),2.32)
  if hit[0] is not None:
   assert hit[1].z>.88,(n,hit)
   return hit[0].z
 checks=0
 for e in m['entrances']:
  a=p(e['thresholdWorld']);b=p(e['toeWorld']);v=(b-a);v.z=0;v.normalize()
  for typ in ['toeWorld','stepsToeWorld','rampToeWorld']:
   if typ not in e:continue
   b=p(e[typ]);l=(b-a).dot(v);a1=b-l*v;a1.z=a.z
   path=[]
   for j in range(24):
    origin=a1+v*(.205+(l-.25)*j/23)
    h=height(origin);assert h is not None,(n,e,typ,j)
    assert abs(h-height(origin,'LOD0'))<.01 and abs(h-height(origin,'LOD1'))<.01,(n,j,h,height(origin,'LOD0'),height(origin,'LOD1'))
    path.append(h);checks+=1
   assert abs(path[0]-a.z)<.012 and path[-1]<.105 and all(-.0001<u-w<.15 for u,w in zip(path,path[1:])),path
   if typ!='stepsToeWorld' or n==3:assert height(b+v*.14) is None,(n,typ)
  for k in ['Collision','LOD0','LOD1']:
   h=trees[k].ray_cast(a+v*.48+Vector((0,0,1.46)),-v,1.2)
   assert h[0] is not None and .30<h[3]<.55 and h[1].dot(v)>.9,(k,n,h)
 for node in ['Collision','LOD0','LOD1']:
  hit=trees[node].ray_cast(Vector((0,0,70)),Vector((0,0,-1)),65)
  assert hit[0] and abs(hit[0].z-m['height'])<3.0 and hit[1].z>.99
 report.append(dict(k=n,fbx=m['fbx'],samplesPerMesh=checks,entrances=len(m['entrances']),status='PASS'))
 print('SB24 QA',report[-1],flush=True)
 if '--views' not in sys.argv or ('--only3' in sys.argv and n!=3):continue
 scene.render.engine='CYCLES';scene.cycles.samples=5;scene.cycles.use_denoising=True;scene.cycles.max_bounces=1
 scene.render.resolution_percentage=100;scene.render.resolution_x=850;scene.render.resolution_y=728
 scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=93
 scene.view_settings.view_transform='Standard'
 scene.world=bpy.data.worlds.new('Sky');scene.world.use_nodes=True
 bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.85,.9,1,1);bg.inputs[1].default_value=.86
 img=bpy.data.images.load(str(ROOT/'models/textures/SB24.png'))
 for mat in bpy.data.materials:
  mat.use_nodes=True;nt=mat.node_tree;node=nt.nodes.new('ShaderNodeTexImage');node.image=img
  bs=nt.nodes.get('Principled BSDF');nt.links.new(node.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.75
 bpy.ops.mesh.primitive_plane_add(size=330,location=(0,0,-.04));plane=bpy.context.object
 floor=bpy.data.materials.new('Floor');floor.diffuse_color=(.25,.25,.24,1);plane.data.materials.append(floor)
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=1.36;sun.data.angle=.11
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
 e=m['entrances'][0];v=Vector((e['outwardXZ'][0],-e['outwardXZ'][1],0));r=Vector((v.y,-v.x,0));z=Vector((0,0,1))
 def render(label,eye,target,lens):
  cam.location=eye;cam.rotation_euler=(target-eye).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
  sun.rotation_euler=(-eye.normalized()-z).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(out/f'k{n}-{label}.jpg');bpy.ops.render.render(write_still=True)
 # Handedness preview only, mimics the runtime root X reflection after FBX axis conversion.
 for ob in objects:ob.scale.x=-ob.scale.x;ob.location.x=-ob.location.x
 v.x=-v.x;r.x=-r.x
 a=p(e['thresholdWorld']);a.x=-a.x;mid=z*(m['height']*.48)
 render('front',mid+v*59+r*33+z*2,mid,24 if n==1 else 30)
 render('back',mid-v*62-r*36+z*9,mid,27 if n==1 else 31)
 if n==3:
  w=p(m['waterWorld']);w.x=-w.x
  render('water',w-r*4+v*.45+z*1.6,w+z*1.45,39)
 render('door',a+v*7.5+r*.85+z*1.6,a+z*1.69,32)
 if n==3:
  render('north',mid-r*41+v*16+z*4,mid,32)
  for ob in objects:ob.hide_render=not ob.name.endswith('_LOD1')
  render('far',mid-r*91+v*53+z*9,mid,47)
(out/'checks.json').write_text(json.dumps(report,indent=2))
