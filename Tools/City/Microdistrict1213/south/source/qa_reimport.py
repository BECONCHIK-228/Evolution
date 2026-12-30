import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[3]; src=json.loads((R/'manifest.json').read_text()); res=[]
for h in src:
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 p=R/'Game/Assets/City/Buildings/South12'/('House_'+str(h['id'])+'.fbx');bpy.ops.import_scene.fbx(filepath=str(p));objs=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert len(objs)==3,(h['name'],[o.name for o in objs]);row={'id':h['id'],'style':h['name'],'object_count':len(objs),'meshes':{}}
 for obj in objs:
  m=obj.data;m.calc_loop_triangles();co=[obj.matrix_world@v.co for v in m.vertices];bounds=[[float(min(p[i] for p in co)),float(max(p[i] for p in co))] for i in range(3)];uvs=[l.uv for l in m.uv_layers.active.data];assert all(-1e-5<=v<=1.00001 for uv in uvs for v in uv); key='Collision' if obj.name.startswith('COL_') else obj.name.split('_')[-1];row['meshes'][key]={'tris':len(m.loop_triangles),'verts':len(m.vertices),'bounds':bounds,'uv_valid':True,'materials':len(m.materials)}
  if key=='Collision':
   assert len(m.loop_triangles)<500;tree=BVHTree.FromPolygons(co,[tuple(p.vertices) for p in m.polygons]);ring=h['sourceRingXZ'];
   def inside(x,z):
    n=0
    for a,b in zip(ring,ring[1:]+ring[:1]):
     if (a[1]<=z<b[1]) or (b[1]<=z<a[1]):n^=int(x<a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]))
    return n
   errors=[]; total=0; normals=[]
   for x in range(math.floor(min(v[0] for v in ring)),math.ceil(max(v[0] for v in ring))):
    for z in range(math.floor(min(v[1] for v in ring)),math.ceil(max(v[1] for v in ring))):
     xx=x+.37;zz=z+.63
     if not inside(xx,zz):continue
     # exact KMC local mapping X,-Z,height. Collision roof must cover every original footprint sample.
     total+=1;pos,n,fi,d=tree.ray_cast(Vector((xx,-zz,80)),Vector((0,0,-1)),100)
     if pos is None or pos.z<1 or n.z<.9:errors.append((xx,zz,None if pos is None else list(pos)))
   row['footprint_roof_rays']={'count':total,'fails':len(errors),'examples':errors[:5]}; assert not errors,(h['name'],errors[:5])
 # preserve silhouette and anchors at both LODs and no near-only change in main roof extent
 near=row['meshes']['LOD0'];far=row['meshes']['LOD1'];assert far['tris']<near['tris']*.5; assert near['bounds'][2][0]>=-.001 and far['bounds'][2][0]>=-.001
 row['far_reduction_pct']=round(100*(1-far['tris']/near['tris']),2);res.append(row)
(R/'qa_reimport.json').write_text(json.dumps(res,indent=2));print('SOUTH12_FBX_QA_PASS',[(x['style'],x['far_reduction_pct'],x['footprint_roof_rays']) for x in res])
