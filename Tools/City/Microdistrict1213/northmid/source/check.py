import bpy,json,math,sys,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path(__file__).resolve().parents[1];rec=json.loads((P/'manifest.json').read_text());result=[];testdoor=json.loads((P/'sources/doorpoints.json').read_text())
for h in rec:
 bpy.ops.wm.read_factory_settings(use_empty=True);asset=P/h['fbx'];bpy.ops.import_scene.fbx(filepath=str(asset),use_anim=False);ob={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'};assert set(ob)=={'LOD0','LOD1','COL_Shell'},(h,ob)
 checks={};allpos={}
 for k,o in ob.items():
  v=[o.matrix_world@x.co for x in o.data.vertices];allpos[k]=v;o.data.calc_loop_triangles()
  assert len(o.data.loop_triangles)==h['triangles'][k]
  assert all(t.area>1e-10 for t in o.data.loop_triangles),(h['address'],k,'degenerate')
  assert all(math.isfinite(x) for q in v for x in q)
  checks[k]=dict(tris=len(o.data.loop_triangles),bounds=[[round(min(q[j] for q in v),3) for j in range(3)],[round(max(q[j] for q in v),3) for j in range(3)]])
  assert o.data.uv_layers.active and o.data.materials[0].name=='NorthMid_Atlas'
 assert h['triangles']['LOD1']<h['triangles']['LOD0']*.6
 assert abs(max(q.z for q in allpos['LOD0'])-h['height'])<.002
 assert min(q.z for q in allpos['COL_Shell'])>-.01
 oo=ob['COL_Shell'];tree=BVHTree.FromPolygons(allpos['COL_Shell'],[list(p.vertices) for p in oo.data.polygons]);ring=h['ring'];name=h['address'].split()[-1]; probes=[]
 for d in testdoor.get(name,[]):
  a=ring[d['edge']];bb=ring[(d['edge']+1)%len(ring)];vx,vy=bb[0]-a[0],bb[1]-a[1];l=math.hypot(vx,vy);n=(vy/l,-vx/l);pos=(a[0]+d['t']*vx,a[1]+d['t']*vy)
  dz=1.1 if name=='76' else .5;x=pos[0]+n[0]*dz;y=-(pos[1]+n[1]*dz)
  pt,_,_,_=tree.ray_cast(Vector((x,y,1.4)),Vector((0,0,-1)));assert pt is not None and .09<=pt.z<=.41,(name,d,pt)
  pt2,_,_,_=tree.ray_cast(Vector((pos[0]+n[0]*1.8,-(pos[1]+n[1]*1.8),1.6)),Vector((-n[0],n[1],0)),5);assert pt2 is not None,(name,'closed door')
  back=(pos[0]-n[0]*1.4,-(pos[1]-n[1]*1.4));roof,_,_,_=tree.ray_cast(Vector((*back,100)),Vector((0,0,-1)));assert roof is not None and roof.z>3
  probes.append({'point':d['source'].get('name','main'),'actual_landing_y':round(pt.z,4),'cover_height':round(roof.z,3),'offset_card_to_native':d['projection']})
 lim=checks['COL_Shell']['bounds']
 # Whole outer model follows the metric footprint; maximum extensions are designed porch/ramp structures.
 for axis in (0,1):
  vals=[p[axis]*(1 if axis==0 else -1) for p in ring];assert ((min(vals)-.35 <= lim[0][axis] <= min(vals)+4.25 and max(vals)-4.25 <= lim[1][axis] <= max(vals)+.35) if name=="78" else (abs(lim[0][axis]-min(vals))<2.8 and abs(lim[1][axis]-max(vals))<2.8)),(h['address'],axis,lim, min(vals),max(vals))
 result.append({'id':h['id'],'address':h['address'],'meshes':checks,'entrance_rays':probes,'md5_fbx':hashlib.md5(asset.read_bytes()).hexdigest()});print('REIMPORT_PASS',h['address'],len(probes),flush=True)
(P/'qa/reimport.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
