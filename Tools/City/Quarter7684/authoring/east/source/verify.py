"""Reopen exported FBXs. Validate per-model LOD pairing, geometry, material slots and walk surfaces; render source previews only."""
from pathlib import Path
import math,json,bpy,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent.parent;output=[]
for m in json.loads((root/'integration_manifest.json').read_text())['models']:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(root/m['fbx']));ob=list(bpy.context.scene.objects);rows=[];fails=[]
 def ck(l,ok):
  rows.append([l,bool(ok)]);fails.extend([] if ok else [l])
 ck('FBX named meshes roundtrip',set(o.name for o in ob)==set(m['meshStats']));coll=next(o for o in ob if o.name.endswith('_Collision')); ck('one physical mesh',sum(o.name.endswith('_Collision') for o in ob)==1)
 ms=set()
 for o in ob:
  me=o.data;me.calc_loop_triangles();name=o.name;ms.update(x.name for x in me.materials);ck(name+' triangulation',len(me.loop_triangles)==m['meshStats'][name]['triangles']);ck(name+' valid UV/normals',me.uv_layers.active is not None and all(p.area>1e-10 for p in me.polygons) and all(math.isfinite(v) for vert in me.vertices for v in vert.co))
  o.hide_render=not name.endswith('_LOD0')
 ck('FBX materials exact',ms==set(m['materials']));ck('distant triangle budget < 20',sum(m['meshStats'][q]['triangles'] for q in m['lod1'])<20)
 for mat in bpy.data.materials:
  specs=m['materials'].get(mat.name,{})
  if not specs.get('albedoPath'):continue
  texture=root/'models/textures'/Path(specs['albedoPath']).name;ck('atlas file',texture.exists())
  if not mat.use_nodes:mat.use_nodes=True
  node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(texture),check_existing=False);mat.node_tree.links.new(node.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 geo=coll.data;geo.calc_loop_triangles();B=BVHTree.FromPolygons([coll.matrix_world@v.co for v in geo.vertices],[tuple(t.vertices) for t in geo.loop_triangles],all_triangles=True);down=Vector((0,0,-1))
 ring=m['footprint'];pv=m['pivot']
 def elev(p,zz):
  hit=B.ray_cast(Vector((p.x,p.y,zz)),down,zz+1)
  return None if hit[0] is None or hit[1].z<0 else round(hit[0].z,4)
 for r in m['roofSamples']:
  x,y,z=r['world'];v=Vector((x-pv['x'],-(z-pv['z']),0)); h=elev(v,y+2)
  ck('roof from above '+str(r['sourceTriangle']),h is not None and abs(h-y)<.006)
 for en in m['entrances']:
  i=en['edge'];a=Vector((ring[i]['x'],-ring[i]['y'],0));b=Vector((ring[(i+1)%len(ring)]['x'],-ring[(i+1)%len(ring)]['y'],0));t=(b-a).normalized();no=Vector((-t.y,t.x,0));s=en['s'];d=en['depth'];base=a+t*s
  ys=[elev(base+no*(.15+(d-.19)*i/10),en['height']+1.5) for i in range(11)]
  ck(en['name']+' step landing',ys[0] is not None and abs(ys[0]-en['height'])<.008);ck(en['name']+' contiguous slope',all(z is not None for z in ys) and all(v>=w-.01 for v,w in zip(ys,ys[1:])) and ys[-1]<.10)
  ck(en['name']+' toe clearance',elev(base+no*(d+.1),en['height']+1.5) is None)
 output.append({'name':m['name'],'checks':len(rows),'failures':fails,'details':rows});print('VERIFY',m['name'],len(rows),fails,flush=True)
 if '--render' not in sys.argv:continue
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=6;scene.render.resolution_x=888;scene.render.resolution_y=546;scene.render.resolution_percentage=100;scene.view_settings.view_transform='Standard';world=bpy.data.worlds.new('Day');world.use_nodes=True;scene.world=world;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.82,.88,.95,1);bg.inputs[1].default_value=.79
 bpy.ops.mesh.primitive_plane_add(size=280,location=(0,0,-.045));g=bpy.context.object;ma=bpy.data.materials.new('QA floor');ma.diffuse_color=(.29,.29,.26,1);g.data.materials.append(ma)
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(.35,.2,.3);sun.data.energy=1.65;sun.data.angle=.11
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.lens=37
 es=next((x for x in m['entrances'] if x['kind']=='sushisell'),m['entrances'][1]);i=es['edge'];a=Vector((ring[i]['x'],-ring[i]['y'],0));b=Vector((ring[(i+1)%len(ring)]['x'],-ring[(i+1)%len(ring)]['y'],0));t=(b-a).normalized();no=Vector((-t.y,t.x,0));mid=(a+b)/2;near=a+t*es['s'];C=Vector((0,0,14))
 views=[('exterior',mid+no*max(90,(b-a).length*1.35)+t*21+Vector((0,0,18)),C),('entrance',near+no*(11 if es['kind']=='sushisell' else 12)-t*3+Vector((0,0,2.1)),near+Vector((0,0,2.3)))]
 if m['name']=='Shakhterov84A':
  for en in m['entrances']:
   if en['kind'] not in ('ozon_avito','lash_studio_shared_address'):continue
   i=en['edge'];a=Vector((ring[i]['x'],-ring[i]['y'],0));b=Vector((ring[(i+1)%len(ring)]['x'],-ring[(i+1)%len(ring)]['y'],0));t=(b-a).normalized();no=Vector((-t.y,t.x,0));near=a+t*en['s'];views.append((en['kind'],near+no*11+t*2+Vector((0,0,2.25)),near+Vector((0,0,2.65))))
 for tag,campos,aim in views:
  cam.location=campos;cam.rotation_euler=(aim-campos).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(root/'reference'/(m['name']+'-'+tag+'.png'));bpy.ops.render.render(write_still=True)
(root/'reference'/'roundtrip-qa.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
if any(v['failures'] for v in output):raise RuntimeError('QA not all clear')
