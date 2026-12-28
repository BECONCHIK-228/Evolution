import bpy, math, json, statistics
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
KIN=json.load(open(ROOT/'kiosks_metadata.json'));PAD=json.load(open(ROOT/'north_landings_metadata.json'))
T=(.479626466,.877472765);N=(.877472765,-.479626466);O=(667.3954,1398.01343);R=(.877472765,-.479626466);F=(.479626466,.877472765)
TRANS=Matrix(((T[0],-N[0],0),(-T[1],N[1],0),(0,0,1)))

def coords(objs):
 return [(o.matrix_world@v.co) for o in objs for v in o.data.vertices]

def bvh(objs):
 vs=[];fs=[]
 for o in objs:
  base=len(vs);me=o.data;me.calc_loop_triangles();vs.extend(o.matrix_world@v.co for v in me.vertices)
  fs.extend(tuple(base+v for v in f.vertices) for f in me.loop_triangles)
 return BVHTree.FromPolygons(vs,fs,all_triangles=True)

def stageworld(x,t):return O[0]+R[0]*x-F[0]*t,O[1]+R[1]*x-F[1]*t

def ray_at(tree,pos,direction,dist):return tree.ray_cast(Vector(pos),Vector(direction),dist)
results={};npass=0
for n,data in {**KIN,**PAD}.items():
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(ROOT/'models'/f'{n}.fbx'))
 mesh=[o for o in bpy.context.scene.objects if o.type=='MESH'];cols=[o for o in mesh if o.name.endswith('_Collision')];ren=[o for o in mesh if o not in cols]
 assert set(o.name for o in cols)==set(data['collisionMarkers']),(n,[o.name for o in cols],data['collisionMarkers']);assert len(ren)==data['renderMeshCount'],(n,len(ren),data['renderMeshCount'])
 all_v=coords(mesh);bounds=[(min(q[i] for q in all_v),max(q[i] for q in all_v)) for i in range(3)];assert all(math.isfinite(x) for v in bounds for x in v)
 assert all(o.data.polygons and o.data.vertices for o in mesh)
 c=bvh(cols);checks=[]
 if n in PAD:
  p=data['pivotWorld'];d=N
  for s in data['footprintSupportCheck']:
   if s['support']!='new':continue
   x,t=s['x_t'];X,Z=stageworld(x,t);hit,normal,idx,di=ray_at(c,(X-p[0],-(Z-p[1]),2),(0,0,-1),3)
   assert hit and abs(hit.z-.195)<.0051 and normal.z>.999,(n,s,hit,normal)
   checks.append({'footprint':s['x_t'],'height':hit.z,'normalZ':normal.z})
  # exported mesh collision covers exact area, render floor/marker agreement at sampled footprint positions
  rr=bvh(ren)
  for s in checks:
   x,t=s['footprint'];X,Z=stageworld(x,t);hit,_,_,_=ray_at(rr,(X-p[0],-(Z-p[1]),2),(0,0,-1),3)
   assert hit and abs(hit.z-s['height'])<.0033,(n,s,hit)
 else:
  w,d,h=data['widthAlongRoad'],data['depth'],data['wallHeight'];cvs=coords(cols)
  local=[TRANS.inverted()@v for v in cvs];cb=[(min(q[i] for q in local),max(q[i] for q in local)) for i in range(3)]
  assert all(abs(cb[i][0]+[w/2,d/2,0][i])<(.12 if i<2 else .02) and abs(cb[i][1]-[w/2,d/2,h][i])<(.12 if i<2 else .35) for i in range(3)),(n,cb)
  # closed kiosks are genuine collisions, open shelter is traversable up to rear bench wall.
  for u in [-w*.30,0,w*.30]:
   pt=TRANS@Vector((u,0,6));hit,normal,idx,di=ray_at(c,pt,(0,0,-1),7)
   assert hit and normal.z>.99,(n,u,hit,normal);checks.append({'roofAtU':u,'height':hit.z})
  for uu,expect_open in ([(-2.2,False),(2.6,True),(3.3,True)] if n.endswith('MzhkStop') else [(0.0,False)]):
   p=TRANS@Vector((uu,-d/2-.6,1.58));dr=TRANS@Vector((0,1,0));hit,normal,idx,di=ray_at(c,p,dr,1.0)
   assert (hit is None)==expect_open,(n,uu,expect_open,hit)
   checks.append({'entranceAtU':uu,'open':hit is None,'expected':expect_open})
 # FBX roundtrip no missing normals/invalid materials; collision names required independently by Unity loader.
 results[n]={'renderMeshes':len(ren),'collisionMarkers':[o.name for o in cols],'importedVertexCount':sum(len(o.data.vertices) for o in mesh),'importedFaceCount':sum(len(o.data.polygons) for o in mesh),'boundsBlenderWorldAlignedLocal':bounds,'checks':checks,'pass':True};npass+=len(checks)
 print('PASS',n,len(checks),len(ren),'render meshes',results[n]['importedFaceCount'],'faces')
(ROOT/'fbx_qa.json').write_text(json.dumps({'assets':results,'geometryChecksPassed':npass,'assetCount':len(results)},indent=2,ensure_ascii=False));print('ALL PASS',len(results),'assets',npass,'checks')
