import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).parent
rep=[]
def area(P):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,P[1:]+P[:1])))*.5
for name in ('Shakhterov91','Shakhterov91A','AuroraCourtService360988790'):
 q=json.load(open(ROOT/'models'/(name+'.json')));bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/(name+'.blend')))
 near=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith('_LOD0')];far=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith('_LOD1')];cc=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith('_Collision')];assert len(cc)==1 and near and far
 assert all(math.isfinite(c)for ob in near+far+cc for v in ob.data.vertices for c in v.co);assert all(ob.data.uv_layers for ob in near+far)
 def tri(os):
  for o in os:o.data.calc_loop_triangles()
  return sum(len(o.data.loop_triangles)for o in os)
 nt,ft,ct=tri(near),tri(far),tri(cc);assert 0<ft<nt and 0<ct<1500
 P=[(v['x'],-v['y'])for v in q['footprint']];expectedArea=area(P);partsArea=sum(area(v)for v,h in q['roofParts']);assert abs(partsArea-expectedArea)<.01,(name,expectedArea,partsArea)
 co=cc[0].data;coords=[v.co.copy()for v in co.vertices];faces=[tuple(p.vertices)for p in co.polygons];tree=BVHTree.FromPolygons(coords,faces,all_triangles=False);roofchecks=0
 for polygon,h in q['roofParts']:
  pp=[Vector((x,y,0))for x,y in polygon]
  for ts in tessellate_polygon([pp]):
   vs=[pp[i] if isinstance(i,int) else i for i in ts]
   p=sum(vs,Vector())/3
   # Roof interior ray may hit a real vent cap; should never miss or be lower than the designated roof plane.
   hit,normal,i,dist=tree.ray_cast(Vector((p.x,p.y,h+5)),Vector((0,0,-1)),5.05)
   assert hit and h-.035<=hit.z<=h+1.1,(name,'roof',p,h,hit);roofchecks+=1
 # Probe the body's four/eight true exterior wall midpoints at pedestrian level.
 wallchecks=0
 for a,b in zip(P,P[1:]+P[:1]):
  A=Vector(a);B=Vector(b);t=(B-A).normalized();normal=Vector((-t.y,t.x));p=(A+B)*.5+normal*3
  hit,_,_,_=tree.ray_cast(Vector((p.x,p.y,1.35)),Vector((-normal.x,-normal.y,0)),3.3)
  assert hit is not None,(name,'wall',a,b);wallchecks+=1
 # Positive physical exterior step beneath each real doorway.
 stepchecks=0
 for e in q['entrances']:
  if 'thresholdWorld' not in e:continue
  off=q['offset'];pivot=q['pivot'];toe=e['toeWorld'];th=e['thresholdWorld']
  a=Vector((toe[0]-pivot['x']-off['x'],-(toe[2]-pivot['z']-off['z']),0));b=Vector((th[0]-pivot['x']-off['x'],-(th[2]-pivot['z']-off['z']),th[1]));p=a*.35+b*.65
  hit,_,_,_=tree.ray_cast(Vector((p.x,p.y,3)),Vector((0,0,-1)),3.1)
  assert hit and .02<=hit.z<=b.z+.1,(name,'step',e,hit);stepchecks+=1
 # Actual exported FBX roundtrip: geometry counts and role names exactly retained.
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(ROOT/'models'/(name+'.fbx')));ns=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith('_LOD0')];fs=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith('_LOD1')];cs=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith('_Collision')];assert len(cs)==1 and (tri(ns),tri(fs),tri(cs))==(nt,ft,ct),(name,(tri(ns),tri(fs),tri(cs)),(nt,ft,ct))
 rep.append({'name':name,'footprintArea':expectedArea,'roofPartitionArea':partsArea,'roofRayChecks':roofchecks,'wallRayChecks':wallchecks,'stepRayChecks':stepchecks,'nearTriangles':nt,'farTriangles':ft,'collisionTriangles':ct,'roundTripExact':True});print('A91_QA_PASS',rep[-1],flush=True)
(ROOT/'qa.json').write_text(json.dumps(rep,indent=2));print('A91_ALL_PASS')
