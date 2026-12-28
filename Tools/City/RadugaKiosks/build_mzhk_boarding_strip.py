import json,math,bpy,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;source=R/'raduga-west-north-kiosk-legacy-triangles.json';S=json.loads(source.read_text())
M=[m for m in S['meshes'] if m['mesh']=='Газон'][0];old=M['triangles'];T0=-134.;T1=-119.;O=(667.3954,1398.01343);RR=(.877472765,-.479626466);FF=(.479626466,.877472765)
SHA=hashlib.sha256(source.read_bytes()).hexdigest()
assert SHA=='c74a95d07c41ce98c46f1480efb270d28baec0f1b7535947ea75626513a09c00'

def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))*.5

def clip(p,fn):
 if not p:return []
 out=[];a=p[-1];fa=fn(a)
 for b in p:
  fb=fn(b);ia=fa>=-1e-10;ib=fb>=-1e-10
  if ia!=ib:
   v=fa/(fa-fb);out.append(tuple(a[i]+(b[i]-a[i])*v for i in range(len(a))))
  if ib:out.append(b)
  a=b;fa=fb
 return out if len(out)>=3 and abs(area(out))>1e-11 else []

def overlap(p,q):
 if abs(area(q))<1e-10:return 0
 if area(q)<0:q=list(reversed(q))
 for a,b in zip(q,q[1:]+q[:1]):
  p=clip(p,lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0]))
  if not p:return 0
 return abs(area(p))

def clip_zone(p):return clip(clip(p,lambda v:v[1]-T0),lambda v:T1-v[1])

def world(x,t):return O[0]+RR[0]*x-FF[0]*t,O[1]+RR[1]*x-FF[1]*t

def tris(p):
 if area(p)<0:p=list(reversed(p))
 return [(p[0],p[i],p[i+1]) for i in range(1,len(p)-1)]

removed=[];preserved=[];new=[];src_ids=[]
for i,t in enumerate(old):
 t=list(map(tuple,t));g=clip_zone(t)
 if g:
  removed.extend(tris(g));src_ids.append(i)
  # Exact vertex height from old lane edge/sidewalk identity. Across full grass strip y=.19→.20 linear.
  assert all(abs(q[2]-.19)<1e-6 for q in t)
  q=[(xx,tt,.20 if xx < -15.0 else .19) for xx,tt,yy in t]
  new.extend(tris(clip_zone(q)))
  for x in [clip(t,lambda v:T0-v[1]),clip(t,lambda v:v[1]-T1)]:
   if x:preserved.extend(tris(x))
 else:preserved.extend(tris(t))

ar=lambda pp:sum(abs(area(p)) for p in pp)
Aold=ar(old);Aremoved=ar(removed);Anew=ar(new);Aremain=ar(preserved)
assert abs(Aold-Aremain-Aremoved)<1e-7 and abs(Anew-Aremoved)<1e-8
assert abs(Anew-33)<.03,Anew
removerlap=sum(overlap(a,b) for a in new for b in preserved);assert removerlap<1e-8,removerlap
others={}
for m in S['meshes']:
 if m['mesh']=='Газон':continue
 total=sum(overlap(a,b) for a in new for b in m['triangles']);others[m['mesh']]=total
 assert total<1e-7,(m['mesh'],total)

P=world(-14.8,(T0+T1)/2)
def xyz(v):X,Z=world(v[0],v[1]);return (X-P[0],-(Z-P[1]),v[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
ms=bpy.data.materials.new('MzhkBoardingAsphalt');ms.diffuse_color=(.295,.29,.28,1);ms.use_nodes=True;nd=ms.node_tree.nodes.get('Principled BSDF');nd.inputs['Base Color'].default_value=ms.diffuse_color;nd.inputs['Roughness'].default_value=.94
verts=[];faces=[];imap={}
for tri in new:
 ids=[]
 for v in tri:
  p=xyz(v);key=tuple(round(q,9) for q in p)
  if key not in imap:imap[key]=len(verts);verts.append(p)
  ids.append(imap[key])
 faces.append(ids)
me=bpy.data.meshes.new('MzhkAccessibleBoardingStrip');me.from_pydata(verts,[],faces);me.update()
assert all(f.normal.z>.999 for f in me.polygons),[f.normal.z for f in me.polygons]
o=bpy.data.objects.new('MzhkAccessibleBoardingStrip',me);bpy.context.collection.objects.link(o);o.data.materials.append(ms)
c=bpy.data.objects.new('MzhkBoardingStrip_Collision',me.copy());bpy.context.collection.objects.link(c)
for v in [o,c]:v.select_set(True)
bpy.context.view_layer.objects.active=o
fbx=R/'Raduga85MzhkBoardingStrip.fbx';bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,add_leaf_bones=False,mesh_smooth_type='FACE');c.hide_render=True;c.hide_set(True);bpy.ops.wm.save_as_mainfile(filepath=str(R/'Raduga85MzhkBoardingStrip.blend'))
# actual round-trip ray QA. Sample each station, 5 width fractions including near shared edges.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx));objs=[v for v in bpy.context.scene.objects if v.type=='MESH'];c=[v for v in objs if v.name.endswith('_Collision')];assert len(objs)==2 and len(c)==1;c=c[0]
cs=[c.matrix_world@v.co for v in c.data.vertices];c.data.calc_loop_triangles();tree=BVHTree.FromPolygons(cs,[tuple(f.vertices) for f in c.data.loop_triangles],all_triangles=True)

def range_at(st):
 xs=[]
 for a in new:
  for p,q in zip(a,a[1:]+a[:1]):
   if (p[1]-st)*(q[1]-st)>0 or abs(p[1]-q[1])<1e-9:continue
   u=(st-p[1])/(q[1]-p[1]);xs.append(p[0]+(q[0]-p[0])*u)
 return min(xs),max(xs)

samples=[]
for t in [T0+.001]+[T0+.5+i for i in range(15)]+[T1-.001]:
 lo,hi=range_at(t)
 for f in [.001,.25,.5,.75,.999]:
  x=lo+(hi-lo)*f;X,Z=world(x,t);hit,no,idx,dist=tree.ray_cast(Vector((X-P[0],-(Z-P[1]),1)),Vector((0,0,-1)),2)
  expected=.2-.01*f
  assert hit and abs(hit.z-expected)<.00002 and no.z>.999,(x,t,hit,expected,no)
  samples.append({'stage':[x,t],'actualHeight':hit.z,'expectedHeight':expected})
Mdata={'name':'Raduga85MzhkBoardingStrip','sourceFileSHA256':SHA,'sourceMesh':'Газон','sourceMeshCollision':M['collision'],'scope':{'side':'west carriageway','stageTMin':T0,'stageTMax':T1,'clipOnlyGrassSource':True,'requireSourceTrimming':True,'preserveCurbRoadSidewalk':True},'sourceTriangleIndices':src_ids,'removedGrassStageTriangles':removed,'replacementStageTriangles':new,'preservedOutsideGrassStageTriangles':preserved,'replacementAreaSqM':Anew,'originalGrassAreaSqM':Aold,'preservedGrassAreaSqM':Aremain,'partitionAreaErrorSqM':abs(Aold-Aremain-Aremoved),'overlapPreservedGrassSqM':removerlap,'overlapOtherSourceSqM':others,'worldPivot':P,'pivotWorld':P,'groundY':0,'authorConvention':'Blender (worldX,-worldZ,height), importer blenderModel=true, yaw0, scale1','renderMeshCount':1,'collisionMarkers':['MzhkBoardingStrip_Collision'],'materials':{'MzhkBoardingAsphalt':[[.295,.29,.28],.94,0]},'raycastQA':samples,'maxRayHeightError':max(abs(q['actualHeight']-q['expectedHeight']) for q in samples),'markingStatus':'Yellow zigzag photoconfirmed at approx t=-155..-126; known exact native geometry only to t=-138. Do not invent partial line or overlap a possible existing marking. Preserve confirmed current markings. Need native road/curb t=-157..-123 if new marking absent.'}
(R/'mzhk_boarding_strip_metadata.json').write_text(json.dumps(Mdata,indent=2,ensure_ascii=False))
print('PASS: source trim',len(src_ids),'triangles; new',len(new),'triangles area',Anew,'partition error',Mdata['partitionAreaErrorSqM'],'all projected overlaps',removerlap,others,'rays',len(samples),'max err',Mdata['maxRayHeightError'])
