import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;source=R/'mzhk-marking-native.json';S=json.loads(source.read_text());SHA=hashlib.sha256(source.read_bytes()).hexdigest()
assert SHA=='7e1ac314b14969696ab1078d48e70cf86f33a166f62ef8609b86ee8e1f98cfcb'
O=(667.3954,1398.01343);RR=(.877472765,-.479626466);FF=(.479626466,.877472765)
GEO='86.117492,55.400850~0.000031,-0.000010~-0.000052,-0.000009~0.000027,-0.000018~-0.000046,-0.000010~0.000013,-0.000021~-0.000040,-0.000010~0.000015,-0.000022~-0.000044,-0.000009~0.000013,-0.000021~-0.000044,-0.000011~0.000013,-0.000024~-0.000043,-0.000008~0.000011,-0.000027~-0.000042,-0.000008~0.000011,-0.000024'

# Measured 16-point original zigzag, actual longitudinal stations. Relative transverse position is
# adapted to native road's existing (offset) curb, not arbitrary source imagery coordinates.
def geo_stage(lon,lat):
 X=(lon-86.106)*63233.15460909115-O[0];Z=(lat-55.387)*111320-O[1];return X*RR[0]+Z*RR[1], -(X*FF[0]+Z*FF[1])

def world(x,t):return O[0]+RR[0]*x-FF[0]*t,O[1]+RR[1]*x-FF[1]*t

def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))*.5

def clip(p,fn):
 if not p:return []
 out=[];a=p[-1];fa=fn(a)
 for b in p:
  fb=fn(b);ia=fa>=-1e-10;ib=fb>=-1e-10
  if ia!=ib:
   v=fa/(fa-fb);out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
  if ib:out.append(b)
  a=b;fa=fb
 return out if len(out)>=3 and abs(area(out))>1e-12 else []

def cliptri(p,q):
 q=[(x,t) for x,t,*_ in q]
 if area(q)<0:q=list(reversed(q))
 for a,b in zip(q,q[1:]+q[:1]):
  p=clip(p,lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0]))
  if not p:return []
 return p

def tris(p):
 if area(p)<0:p=list(reversed(p))
 return [(p[0],p[i],p[i+1]) for i in range(1,len(p)-1)]

meshes={m['mesh']:m['triangles'] for m in S['meshes']};asphalt=meshes['Асфальт · две полосы'];gutter=meshes['Водоотводная кромка'];curb=meshes['Бордюр'];lane=meshes['Прерывистая разметка полос']

def x_range(mesh,t):
 v=[]
 for q in mesh:
  for a,b in zip(q,q[1:]+q[:1]):
   if (a[1]-t)*(b[1]-t)>0:continue
   if abs(a[1]-b[1])<1e-10:
    if abs(t-a[1])<1e-8:v.extend((a[0],b[0]))
   else:
    u=(t-a[1])/(b[1]-a[1]);v.append(a[0]+(b[0]-a[0])*u)
 return min(v),max(v)

geo=[];stage=[];lon=lat=0
for d in GEO.split('~'):
 dl,da=map(float,d.split(','));lon+=dl;lat+=da;geo.append([round(lon,6),round(lat,6)]);stage.append(geo_stage(lon,lat))
# Actual line from photo: first nearly transverse stroke, then ordinary periodic zigzag. 0.12m painted width.
# measured lateral amplitude ~2.0-2.4m; base follows asphalt roadside edge + 0.25 and inner points +2.35m.
W=.12;P=[]
for i,(x,t) in enumerate(stage):
 roadedge=x_range(asphalt,t)[0];P.append((roadedge+(.25 if i%2==0 else 2.35),t))
# Single miter-jointed continuous ribbon (flat ends, no duplicate segments). Each part exact triangle clipping.
left=[];right=[]
for i,p in enumerate(P):
 a=Vector(P[i-1] if i>0 else P[i]);b=Vector(P[i+1] if i+1<len(P) else P[i]);q=Vector(p)
 n1=Vector((-(q-a).y,(q-a).x)).normalized() if i else None;n2=Vector((-(b-q).y,(b-q).x)).normalized() if i+1<len(P) else None
 if n1 is None:k=n2*W/2
 elif n2 is None:k=n1*W/2
 else:
  n=(n1+n2).normalized();k=n*(W/2/max(.35,n.dot(n1)))
 left.append(tuple(q+k));right.append(tuple(q-k))
outline=left+right[::-1]
# Blender triangulation for simple non-convex original paint outline.
base=[]
for t in tessellate_polygon([[Vector((x,y,0)) for x,y in outline]]):
 p=[outline[i] for i in t] if all(isinstance(i,int) for i in t) else [(v.x,v.y) for v in t];base.append(p if area(p)>0 else list(reversed(p)))
A=sum(abs(area(q)) for q in base);assert abs(A-abs(area(outline)))<1e-6

# Highest visible native surface has priority: asphalt beyond gutter inner (max X) and intact gutter itself.
# Get piecewise-linear inner envelope at exact source triangle vertex stations, including switching points.
lines=[]
for q in gutter:
 for a,b in zip(q,q[1:]+q[:1]):
  if abs(a[1]-b[1])<1e-10:continue
  k=(b[0]-a[0])/(b[1]-a[1]);c=a[0]-k*a[1];lines.append((min(a[1],b[1]),max(a[1],b[1]),k,c))
lo=min(p[1] for p in outline);hi=max(p[1] for p in outline)
bs=sorted(set([lo,hi]+[v for a,b,k,c in lines for v in (a,b) if lo<v<hi]));strips=[]
for a,b in zip(bs,bs[1:]):
 if b-a<1e-8:continue
 ac=[(k,c) for l,r,k,c in lines if l<(a+b)/2<r];ts=[a,b]
 for i,(k,c) in enumerate(ac):
  for k2,c2 in ac[:i]:
   if abs(k-k2)<1e-9:continue
   t=(c2-c)/(k-k2)
   if a+1e-8<t<b-1e-8:ts.append(t)
 ts=sorted(set(ts))
 for l,r in zip(ts,ts[1:]):
  if r-l<1e-8:continue
  k,c=max(ac,key=lambda q:q[0]*(l+r)/2+q[1]);strips.append((l,r,k,c))

def get_height(surf,p):
 a,b,c=surf;x,y=p;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;return u*a[2]+v*b[2]+(1-u-v)*c[2]

pieces=[];offset=.008
for q in base:
 for mesh,nm in [(gutter,'gutter'),(asphalt,'asphalt')]:
  for a in mesh:
   p=cliptri(q,a)
   if not p:continue
   if nm=='asphalt':
    arr=[]
    for t0,t1,k,cc in strips:
     u=clip(clip(p,lambda z:z[1]-t0),lambda z:t1-z[1]);u=clip(u,lambda z:z[0]-k*z[1]-cc)
     if u:arr.append(u)
   else:arr=[p]
   for p in arr:
    for tri in tris(p):pieces.append((nm,a,[(x,t,get_height(a,(x,t))+offset) for x,t in tri]))
areaOut=sum(abs(area([q[:2] for q in t])) for _,_,t in pieces)
assert abs(areaOut-A)<1e-7,(A,areaOut)

def intersect(a,b):return abs(area(cliptri([v[:2] for v in a],b)))
for k in ['Бордюр','Прерывистая разметка полос','Тротуар','Газон']:
 ov=sum(intersect(p,q) for _,_,p in pieces for q in meshes[k] if abs(area(q))>1e-10);assert ov<1e-7,(k,ov)

pivot=world(sum(x for x,t in P)/len(P),sum(t for x,t in P)/len(P));verts=[];faces=[];unique={}
for _,_,tri in pieces:
 ids=[]
 for x,t,h in tri:
  X,Z=world(x,t);a=(X-pivot[0],-(Z-pivot[1]),h);k=tuple(round(q,8) for q in a)
  if k not in unique:unique[k]=len(verts);verts.append(a)
  ids.append(unique[k])
 faces.append(ids)
bpy.ops.wm.read_factory_settings(use_empty=True);me=bpy.data.meshes.new('MzhkYellowZigzagPaint');me.from_pydata(verts,[],faces);me.update();assert all(f.normal.z>.999 for f in me.polygons),min(f.normal.z for f in me.polygons)
o=bpy.data.objects.new('MzhkYellowZigzagPaint',me);bpy.context.collection.objects.link(o);m=bpy.data.materials.new('MzhkYellowRoadPaint');m.diffuse_color=(.81,.61,.055,1);m.use_nodes=True;nd=m.node_tree.nodes.get('Principled BSDF');nd.inputs['Base Color'].default_value=m.diffuse_color;nd.inputs['Roughness'].default_value=.84;o.data.materials.append(m);o.select_set(True);bpy.context.view_layer.objects.active=o
fbx=R/'Raduga85MzhkYellowZigzag.fbx';bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,add_leaf_bones=False,mesh_smooth_type='FACE');bpy.ops.wm.save_as_mainfile(filepath=str(R/'Raduga85MzhkYellowZigzag.blend'))
# Verify reimport actual ray at each triangle centroid vs maximum existing road surface. Purely visual; no _Collision.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx));ob=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(ob)==1 and not ob[0].name.endswith('_Collision');o=ob[0];o.data.calc_loop_triangles();tree=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(t.vertices) for t in o.data.loop_triangles],all_triangles=True)
checks=[]
for nm,surf,p in pieces:
 x=sum(q[0] for q in p)/3;t=sum(q[1] for q in p)/3;X,Z=world(x,t);hit,no,idx,dist=tree.ray_cast(Vector((X-pivot[0],-(Z-pivot[1]),2)),Vector((0,0,-1)),3);expected=get_height(surf,(x,t))+offset;assert hit and abs(hit.z-expected)<1e-5 and no.z>.999,(nm,x,t,hit,expected,no);checks.append(abs(hit.z-expected))
meta={'name':'Raduga85MzhkYellowZigzag','sourceSHA256':SHA,'sourcePhoto':'Yandex satellite manual ruler, 16 points, original line length 42.1m and 28.03m longitudinal. 2025 panorama confirms yellow paint. Native road shifted east vs satellite; lateral position adapted to native curb.','sourceGeo':geo,'measuredStage':stage,'actualStageCenterline':P,'lineWidthM':W,'heightOffsetM':offset,'pivotWorld':pivot,'groundY':0,'authorConvention':'Blender (worldX,-worldZ,height), importer blenderModel=true, yaw0, scale1','renderMeshCount':1,'collisionMarkers':[],'materials':{'MzhkYellowRoadPaint':[[.81,.61,.055],.84,0]},'ribbonArea':A,'clippedAreaSqM':areaOut,'areaDifferenceSqM':abs(A-areaOut),'triangles':len(pieces),'nativeReimportRays':len(checks),'maxRayErrorM':max(checks),'pureVisualNoCollider':True,'noExistingYellowMarkVerifiedByIntegrator':True,'overlapExistingCurbDashedGrassSidewalkSqM':0}
(R/'mzhk_zigzag_metadata.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False));print('PASS',meta['nativeReimportRays'],'rays, max error',meta['maxRayErrorM'],'area',areaOut,'composed from exact asphalt/gutter triangles')
