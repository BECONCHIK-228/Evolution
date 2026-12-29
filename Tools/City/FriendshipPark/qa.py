"""Independent imported FBX tests. No source in-memory geometry used. Native Unity
front-facing Physics.Raycast still required in the user's Unity version."""
import bpy,math,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path.cwd()
assets=P/'Game/Assets';out=P/'work/outputs'
a=math.radians(27.96887);c,s=math.cos(a),math.sin(a)
origin=(765.5341,1468.4088)
models={'park':('Resources/Kemerovo/FriendshipPark.fbx',origin),
'church':('City/Buildings/Skorbyashchenskaya56.fbx',(850.9918212890625,1523.9095764160156)),
'shop':('City/Buildings/ChurchShop56V.fbx',(857.0684814453125,1562.7101440429688))}
def p(u,v,h,O):
 x=origin[0]+c*u+s*v-O[0];y=-(origin[1]-s*u+c*v-O[1]);return Vector((x,y,h))
def world(u,v,h):return [origin[0]+c*u+s*v,h,origin[1]-s*u+c*v]
R={}
for key,(name,O) in models.items():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(assets/name),use_custom_normals=True)
 S=bpy.context.scene
 coll={};vis={};rep={'meshes':[],'vertices':0,'triangles':0}
 for o in S.objects:
  if o.type!='MESH':continue
  vv=[o.matrix_world@v.co for v in o.data.vertices]
  assert all(math.isfinite(x)for v in vv for x in v),o.name
  assert o.data.uv_layers.active is not None
  assert all(math.isfinite(x)for v in o.data.uv_layers.active.data for x in v.uv),o.name
  o.data.calc_loop_triangles()
  rep['meshes'].append({'name':o.name,'vertices':len(vv),'triangles':len(o.data.loop_triangles),'materials':[m.name for m in o.data.materials]})
  rep['vertices']+=len(vv);rep['triangles']+=len(o.data.loop_triangles)
  b=BVHTree.FromPolygons(vv,[list(f.vertices)for f in o.data.polygons],all_triangles=False)
  (coll if '_Collision' in o.name else vis)[o.name]=b
 R[key]={'coll':coll,'vis':vis,'report':rep,'origin':O}
assert len(R['park']['coll'])==5,R['park']['coll'].keys()
assert len(R['church']['coll'])==2,R['church']['coll'].keys()
assert len(R['shop']['coll'])==1,R['shop']['coll'].keys()
checks=[]
def ray(m,key,u,v,h,tol=.005):
 r=R[m];b=next(b for n,b in r['coll'].items()if n.endswith(key))
 O=r['origin'];d=Vector((0,0,-1));q=p(u,v,h+.8,O);hit,n,i,D=b.ray_cast(q,d,1.3)
 assert hit is not None and abs(hit.z-h)<tol and n.z>.2,(m,key,u,v,h,hit,n)
 checks.append({'model':m,'mesh':key,'world':world(u,v,h),'sampleY':h+.8,'height':h,'normalY':n.z})
def horizontal(m,key,u,v,h,du,dv,mustHit=True,maxd=2):
 r=R[m];b=next(b for n,b in r['coll'].items()if n.endswith(key));O=r['origin']
 q=p(u,v,h,O);d=(p(u+du,v+dv,h,O)-q).normalized();hit,n,i,D=b.ray_cast(q,d,maxd)
 assert bool(hit is not None)==mustHit,(key,u,v,h,hit,n)
 if hit is not None:assert d.dot(n)<-.2,(key,n,d)
 checks.append({'model':m,'mesh':key,'world':world(u,v,h),'worldDirection':[c*du+s*dv,0,-s*du+c*dv],'maxDistance':maxd,'expectedHit':mustHit})
for u,v,h in [(-10,119.25,.094),(-.8,135,.094),(-14,159.8,.094),(-17,198.2,.094),
 (15,223.4,.094),(50,202.71,.094),(94,206,.094),(17.2,111,.075),
 (21.5,89.0,.075),(25,89.43,.085),(29.7,89.43,.085),
 (-33,82.04,.04+(.04/2.4)*.054),(-2.25,69.48,.04+(.08/2.4)*.054),
 (-22+.04,73.76,.075),(97.88,223.35,.04+.12/2.4*.054),
 (15,238.86,.04+.06/2.4*.054),
 (16.7,93,.075),(12.32,88.8,.075),(20.,195.0,.094),
 (-20,100,.094),(-25,100,.065),(5.5,101,.065),(51,150,.048),(49,160.8,.165)]:
 ray('park','Surface_Collision',u,v,h,.012)
# Western entrance / oblique socket seam inside the old 0.39 m triangular void.
for u,v in [(-34.,84.60),(-33.5,84.55),(-33.,84.49)]: ray('park','Surface_Collision',u,v,.094,.003)
# Both church flights, intermediate landing and side steps using actual markers.
for j in range(6):ray('church','Steps_Collision',30.32+(j+.50)*.31,89.43,.085+(j+1)*.16)
ray('church','Steps_Collision',32.84,89.43,1.045)
for j in range(7):ray('church','Steps_Collision',33.5+(j+.50)*.31,89.43,1.045+(j+1)*.16)
ray('church','Steps_Collision',35.72,89.43,2.16,.007)
for j in range(12):ray('church','Steps_Collision',46.64,101.17-(j+.50)*.31,.085+(j+1)*.173)
ray('church','Steps_Collision',46.68,96.725,2.16,.007)
# Real main gate closed, separate pedestrian aperture open; terminal stairs remain accessible.
horizontal('park','Fence_Collision',22.6,88.4,1.0,1,0,True,1.5)
horizontal('park','Fence_Collision',22.6,91.0,1.0,1,0,False,1.5)
# New connectors are solid, old Raduga fence and its central opening stay owned there.
horizontal('park','Fence_Collision',26.05,68.3,1.0,0,1,True,3)
horizontal('park','Fence_Collision',92.4,70.1,1.0,0,1,True,2)
horizontal('park','Fence_Collision',48.25,69.7,1.0,0,1,False,3)
# Closed building shell physical rays, exact location of narrow porch and shop.
horizontal('church','Building_Collision',34.8,89.43,3.3,1,0,True,1.8)
horizontal('shop','Building_Collision',29.9,126.3,1.3,1,0,True,2)
# Independently established pavilions & playground measurements: re-test in final combined FBX.
independent=json.load(open(P/'Tools/City/FriendshipPark/pavilions_play_qa.json'))
assert independent['passed']==independent['total']==76
visualChecks=[]
for row in independent['probes']:
    u,v,*ys=row['site'];h=row['expected'];name=row['name']
    if name.startswith('tube-visual-free-'):
        q=p(u,v,ys[0],origin);D=(p(u+.03,v-7.52,ys[0],origin)-q).normalized()
        B=next(b for n,b in R['park']['vis'].items() if n.endswith('_Playground'))
        maxd=math.hypot(.03,7.52)-1.62
        hit,_,_,_=B.ray_cast(q,D,maxd)
        assert hit is None,(name,hit)
        visualChecks.append({'name':name,'world':world(u,v,ys[0]),'expectedHit':False})
    elif h is None:
        B=next(b for n,b in R['park']['coll'].items() if n.endswith('Furniture_Collision'))
        q=p(u,v,6,origin);hit,_,_,_=B.ray_cast(q,Vector((0,0,-1)),8)
        assert hit is None,(name,u,v,hit)
        checks.append({'model':'park','mesh':'Furniture_Collision','world':world(u,v,6),'worldDirection':[0,-1,0],'maxDistance':8,'expectedHit':False})
    else:
        ray('park','Furniture_Collision',u,v,h,.02 if name=='bench-or-bin' else .010 if name.startswith('slide') else .005)
assert len(visualChecks)==5
report=json.load(open(out/'FriendshipPark-report.json'))
hi=[x['name'] for x in R['park']['report']['meshes'] if '_VegHi_' in x['name']]
lo=[x['name'] for x in R['park']['report']['meshes'] if '_VegLow_' in x['name']]
assert len(hi)==len(lo)>=20
assert {x.split('_VegHi_')[1]for x in hi}=={x.split('_VegLow_')[1]for x in lo}
result={'status':'PASS','treeCount':len(report['treePlacements']),'lodSectors':len(hi),'checks':checks,'visualChecks':visualChecks,'reports':{m:r['report']for m,r in R.items()}}
(out/'FriendshipPark-QA.json').write_text(json.dumps(result,indent=2))
print('FRIENDSHIP_OFFLINE_PASS',len(checks),'trees',len(report['treePlacements']),'LOD',len(hi),[(m,r['report']['triangles'])for m,r in R.items()])
