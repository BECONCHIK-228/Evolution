import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).parent;M=R/'models';result=[]
for jpath in sorted(M.glob('*.json')):
 info=json.load(open(jpath));name=info['name'];bpy.ops.wm.open_mainfile(filepath=str(M/(name+'.blend')));obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];check=[];errs=[]
 def verify(ok,label):
  check.append((bool(ok),label))
  if not ok:errs.append(label)
 coll=[o for o in obs if o.name.endswith('_Collision')];verify(len(coll)==1,'one collision batch');o=coll[0]
 verify(len(obs)==len(info['meshStats']),'mesh batch count')
 tri_count=0;bounds=[[] for _ in range(3)]
 for m in obs:
  mesh=m.data;mesh.calc_loop_triangles();N=len(mesh.loop_triangles);tri_count+=N
  verify(N==info['meshStats'][m.name]['triangles'],m.name+' triangle count')
  verify(all(p.area>1e-10 for p in mesh.polygons),m.name+' no zero-area polygon')
  verify(mesh.uv_layers.get('UVMap') is not None,m.name+' UV layer')
  verify(all(math.isfinite(x) for v in mesh.vertices for x in v.co),m.name+' finite')
  for v in mesh.vertices:
   for axis in range(3):bounds[axis].append(v.co[axis])
 # Ray every source roof triangle centroid from sky down to exactly expected structural roof collision plane.
 mesh=o.data;mesh.calc_loop_triangles();B=BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
 src=json.load(open(R/'source'/'raw'/f'House_{info["id"]}-source.json'));ts=src['roof'];H=info['height'];roof_hits=[]
 for k in range(0,len(ts),3):
  p=Vector((sum(t['x'] for t in ts[k:k+3])/3,-sum(t['y'] for t in ts[k:k+3])/3,H+10));hit=B.ray_cast(p,Vector((0,0,-1)),30);ok=hit[0] is not None and abs(hit[0].z-H)<.005;verify(ok,'roof ray '+str(k//3));roof_hits.append(None if hit[0] is None else hit[0].z)
 # Each entrance threshold at small positive outward depth should have one physical landing (body roof rays cannot be used INSIDE closed collision envelope).
 # Use threshold +0.2 outward from door exact edge tangent at d=0.25 (or platform d=.8).
 ring=src['rings'][0]['vertices'];p0=src['pivot'];ent_res=[]
 for e in info['entrances']:
  i=e['edge'];a=Vector((ring[i]['x'],-ring[i]['y'],0));b=Vector((ring[(i+1)%len(ring)]['x'],-ring[(i+1)%len(ring)]['y'],0));t=(b-a).normalized();normal=Vector((-t.y,t.x,0));d=1.0 if 'commercial' in e['kind'] and name=='Shakhterov81B' else .23
  p=a+t*e['s']+normal*d+Vector((0,0,2.2));h=B.ray_cast(p,Vector((0,0,-1)),3);expected=e['thresholdWorld'][1];ok=h[0] is not None and abs(h[0].z-expected)<.025;verify(ok,'landing collision edge %d s%.2f'%(i,e['s']));ent_res.append({'edge':i,'s':e['s'],'expected':expected,'hit':None if h[0] is None else h[0].z})
 verify(all(((R/'textures' if (R/'textures').is_dir() else R.parents[2]/'Game/Assets/City/Buildings/Textures/Shakhterov81')/Path(m['albedoPath']).name).is_file() if m.get('albedoPath') else True for m in info['materials'].values()),'all texture files present')
 verify(all(((R/'textures' if (R/'textures').is_dir() else R.parents[2]/'Game/Assets/City/Buildings/Textures/Shakhterov81')/Path(m['normalPath']).name).is_file() if m.get('normalPath') else True for m in info['materials'].values()),'all normal files present')
 # FBX roundtrip: geometry count, world bounding boxes and material names stay exact after actual Blender FBX importer.
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(M/(name+'.fbx')),use_custom_normals=True)
 fb=[o for o in bpy.context.scene.objects if o.type=='MESH'];verify(set(o.name for o in fb)==set(info['meshStats']),'FBX separate named mesh groups')
 for o in fb:
  o.data.calc_loop_triangles();old=info['meshStats'].get(o.name)
  if old is not None:
   verify(len(o.data.loop_triangles)==old['triangles'],o.name+' FBX triangle roundtrip');verify(set(m.name for m in o.data.materials if m is not None)==set(old['materials']),o.name+' FBX mat slots')
  if o.name.endswith('_Collision'):verify(len(o.data.polygons)>0,'FBX physically exported collision marker')
 coords=[o.matrix_world@v.co for o in fb for v in o.data.vertices];impbounds=[[min(v[i] for v in coords),max(v[i] for v in coords)] for i in range(3)]
 # Blender round-trip Fbx transforms preserve original local authored frame in Blender.
 verify(max(abs(a-b) for X,Y in zip(impbounds,info['boundsLocalBlender']) for a,b in zip(X,Y))<.003,'FBX authored extents compare')
 result.append({'name':name,'passes':sum(x[0] for x in check),'total':len(check),'failures':errs,'triangleCount':tri_count,'roofRays':roof_hits,'entranceRays':ent_res,'fbxBounds':impbounds})
 print('S81_QA',name,sum(x[0] for x in check),'/',len(check),'fails',errs,flush=True)
(R/'qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
if any(x['failures'] for x in result):raise RuntimeError('One or more QA checks failed')
