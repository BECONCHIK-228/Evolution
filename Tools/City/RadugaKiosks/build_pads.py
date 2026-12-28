import bpy, math, json, statistics
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parent
O=(667.3954,1398.01343);R=(.877472765,-.479626466);F=(.479626466,.877472765)
GEO_RULER={
 'Raduga85NorthKioskLanding':'86.116512,55.400130~0.000042,-0.000012~0.000024,-0.000009~0.000023,-0.000004~0.000040,0.000002~0.000047,0.000006~0.000021,0.000029~0.000042,0.000004~0.000040,-0.000023~-0.000005,-0.000020~-0.000038,-0.000054~-0.000035,-0.000026~-0.000025,-0.000021~-0.000066,-0.000034~-0.000094,0.000022~-0.000095,0.000033~0.000048,0.000061',
 'Raduga85MzhkLanding':'86.117048,55.400663~0.000030,-0.000006~0.000047,-0.000015~0.000040,-0.000009~0.000017,0.000034~0.000030,0.000027~0.000046,-0.000001~0.000043,-0.000015~-0.000028,-0.000032~-0.000048,-0.000049~-0.000098,0.000029~-0.000091,0.000024'}
FOOTPRINTS={'Raduga85NorthKioskLanding':[(-20.7867,-53.7815,5.25,7.50),(-19.1347,-60.6471,3.55,3.65),(-27.4177,-51.8062,3.22,3.2)],'Raduga85MzhkLanding':[(-21.4465,-127.7633,9.0,3.15)]}
MATS={'KioskLandingMortar':(.24,.22,.21),'KioskLandingPaver01':(.33,.31,.29),'KioskLandingPaver02':(.36,.34,.31),'KioskLandingPaver03':(.32,.28,.25),'KioskLandingPaver04':(.40,.37,.33),'KioskLandingPaver05':(.42,.30,.24),'KioskLandingPaver06':(.39,.28,.22),'KioskLandingAsphalt01':(.295,.29,.28),'KioskLandingAsphalt02':(.305,.300,.29),'KioskLandingAsphalt03':(.284,.28,.27),'KioskLandingOuterSide':(.31,.30,.285)}

def geo(x,y):
 X=(x-86.106)*63233.15460909115-O[0];Z=(y-55.387)*111320-O[1]
 return X*R[0]+Z*R[1], -(X*F[0]+Z*F[1])

def stageworld(x,t):return O[0]+R[0]*x-F[0]*t,O[1]+R[1]*x-F[1]*t

def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))*.5

def trim(p,func):
 if not p:return []
 out=[];a=p[-1];fa=func(a)
 for b in p:
  fb=func(b);ia=fa>=-1e-10;ib=fb>=-1e-10
  if ia!=ib:
   v=fa/(fa-fb);out.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v))
  if ib:out.append(b)
  a=b;fa=fb
 return out if len(out)>=3 and abs(area(out))>1e-10 else []

def clip_rect(p,x0,x1,t0,t1):
 for fn in [lambda a:a[0]-x0,lambda a:x1-a[0], lambda a:a[1]-t0,lambda a:t1-a[1]]:p=trim(p,fn)
 return p

OLD=json.load(open(ROOT/'raduga-west-north-kiosk-legacy-triangles.json'))['meshes'];TRIS=[]
for m in OLD:
 if m['mesh'] not in ['Тротуар','Пониженные подходы к переходу','Газон','Бордюр','Асфальт · две полосы']:continue
 for q in m['triangles']:
  p=[(v[0],v[1]) for v in q]
  if abs(area(p))<1e-8:continue
  TRIS.append(p if area(p)>0 else list(reversed(p)))
# outermost horizontal projection of ALL legacy road assets; avoids their projected footprint.
lines=[]
for p in TRIS:
 for a,b in zip(p,p[1:]+p[:1]):
  if abs(a[1]-b[1])<1e-8:continue
  k=(b[0]-a[0])/(b[1]-a[1]);c=a[0]-k*a[1];lines.append((min(a[1],b[1]),max(a[1],b[1]),k,c))

def edge_at(t):
 a=[k*t+c for l,r,k,c in lines if l-1e-8<=t<=r+1e-8]
 if not a:raise ValueError(f'No existing strip at {t}')
 return min(a)

def strips(tmin,tmax):
 bp=sorted(set([tmin,tmax]+[t for l,r,k,c in lines for t in (l,r) if tmin<t<tmax]))
 seq=[]
 for a,b in zip(bp,bp[1:]):
  if b-a<1e-7:continue
  active=[(k,c) for l,r,k,c in lines if l<(a+b)*.5<r]
  if not active:raise ValueError('Missing source')
  # lower envelope may change at exact line crossings inside an interval
  ts=[a,b]
  for i,(k,c) in enumerate(active):
   for k2,c2 in active[:i]:
    if abs(k-k2)<1e-8:continue
    ct=(c2-c)/(k-k2)
    if a+1e-7<ct<b-1e-7:ts.append(ct)
  ts=sorted(set(ts))
  for l,r in zip(ts,ts[1:]):
   if r-l<1e-7:continue
   km,cm=min(active,key=lambda q:q[0]*(l+r)*.5+q[1]); seq.append((l,r,km,cm))
 # merge contiguous identical lines (many triangulation crossings have no bearing on lower envelope)
 out=[]
 for q in seq:
  if out and abs(out[-1][1]-q[0])<1e-7 and abs(out[-1][2]-q[2])<1e-7 and abs(out[-1][3]-q[3])<1e-5:out[-1]=(out[-1][0],q[1],q[2],q[3])
  else:out.append(q)
 return out

def make_poly(name):
 lon=lat=0;p=[];coords=[]
 for c in GEO_RULER[name].split('~'):
  a,b=map(float,c.split(','));lon+=a;lat+=b;coords.append((round(lon,6),round(lat,6)));p.append(geo(lon,lat))
 # Extend measured stop roof corners by ca.0.5m around hidden foliage to support exact 9m roof and doorstep, not over asphalt.
 if name.endswith('MzhkLanding'):
  p[5]=(-24.62,-132.83);p[6]=(-21.54,-132.91);p[7]=(-18.353,-132.6)
 else:
  # complete rounded corner support where roof measurement is very close to apron edge; measured corners uncertain 0.2m
  p[4]=(-24.83,-56.62)
  p=trim(p,lambda a:-42.0-a[1]) # beyond the delivered exact legacy geometry
 return p,coords

def mkmesh(name,polys,k,pivot,height,collision=False):
 verts=[];faces=[]
 for poly in polys:
  if area(poly)<0:poly=list(reversed(poly))
  base=len(verts)
  for x,t in poly:
   X,Z=stageworld(x,t);verts.append((X-pivot[0],-(Z-pivot[1]),height(x,t)))
  faces.append(tuple(range(base,base+len(poly))))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
 m=bpy.data.materials.get(k) or bpy.data.materials.new(k);m.diffuse_color=(*MATS[k],1);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=m.diffuse_color;m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.92;o.data.materials.append(m)
 return o

def inside(p,q):
 x,y=q;res=False
 for a,b in zip(p,p[1:]+p[:1]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:res=not res
 return res

def point_on_any(pieces,q):return any(inside(p,q) for p in pieces)

def overlap(p,q):
 if max(v[0] for v in p)<min(v[0] for v in q) or max(v[0] for v in q)<min(v[0] for v in p) or max(v[1] for v in p)<min(v[1] for v in q) or max(v[1] for v in q)<min(v[1] for v in p):return 0
 for a,b in zip(q,q[1:]+q[:1]):
  p=trim(p,lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0]))
  if not p:return 0
 return abs(area(p))

def h(x,t):return .19+.01*max(0,min(1,1-(edge_at(t)-x)/.5))

summary={}
for name in GEO_RULER:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 p,geo_pts=make_poly(name);p=p if area(p)>0 else list(reversed(p));tmin=min(v[1] for v in p);tmax=max(v[1] for v in p);parts=[]
 # triangulate exact measured concave ring, clip all pieces at the exact legacy outer edge in each strip
 for tri in tessellate_polygon([[Vector((x,t,0)) for x,t in p]]):
  q=[p[i] for i in tri] if all(isinstance(i,int) for i in tri) else [(v.x,v.y) for v in tri]
  for a,b,k,c in strips(tmin,tmax):
   v=trim(q,lambda a1:a1[1]-a);v=trim(v,lambda a1:b-a1[1]);v=trim(v,lambda a1:k*a1[1]+c-.0002-a1[0])
   if v:
    qleft=trim(v,lambda a1:k*a1[1]+c-.50-a1[0]);qright=trim(v,lambda a1:a1[0]-(k*a1[1]+c-.50));parts.extend(q for q in [qleft,qright] if q)
 # QA exact surface overlap and footprint support. Existing sidewalk may support corners beyond our trimmed polygon.
 ov=sum(overlap(a,b) for a in parts for b in TRIS);assert ov<1e-7,(name,ov)
 samples=[]
 for cx,ct,w,d in FOOTPRINTS[name]:
  for x in [cx-d/2,cx,cx+d/2]:
   for t in [ct-w/2,ct,ct+w/2]:
    there=point_on_any(parts,(x,t));old=point_on_any(TRIS,(x,t));samples.append({'x_t':[x,t],'support':'new' if there else 'legacy' if old else 'MISSING'})
 assert not any(v['support']=='MISSING' for v in samples),(name,samples)
 pivot=stageworld(statistics.mean(v[0] for v in p),statistics.mean(v[1] for v in p))
 base=mkmesh('LandingBed',parts,'KioskLandingMortar',pivot,lambda x,t:h(x,t)-.003)
 collision=mkmesh('LandingSurface_Collision',parts,'KioskLandingMortar',pivot,h,True);outputs=[base,collision]
 # Gray/brown rectangular tile pavers. Around cafe and bus stop the narrow access is visible paver;
 # wider southern grey apron uses large darker pavement panels, a restrained color variation.
 tiles={};asphalt_parts=[]
 for poly in parts:
  if name.endswith('NorthKioskLanding'):
   paving=trim(poly,lambda q:-50.7-q[1]);asph=trim(poly,lambda q:q[1]+50.7)
   if asph:asphalt_parts.append(asph)
   poly=paving
  if not poly:continue
  xmin,xmax=min(v[0] for v in poly),max(v[0] for v in poly);ta,tb=min(v[1] for v in poly),max(v[1] for v in poly)
  for i in range(math.floor(ta/.18),math.ceil(tb/.18)):
   t0=i*.18;t1=t0+.18;offset=(i%2)*.15
   for j in range(math.floor((xmin-offset)/.30),math.ceil((xmax-offset)/.30)):
    x0=j*.30+offset;x1=x0+.30;tile=clip_rect(poly,x0+.003,x1-.003,t0+.003,t1-.003)
    if not tile:continue
    # source-based large apron gray, along kiosk threshold reddish rectangular tile, bus stop neutral-gray.
    if name.endswith('NorthKioskLanding') and (x0<-25.0 or t0<-59.4):
     key='KioskLandingPaver0'+str(5+((i*83+j*19)%2))
    else:key='KioskLandingPaver0'+str(1+((i*97+j*37)%4))
    tiles.setdefault(key,[]).append(tile)
 for k,polys in tiles.items():outputs.append(mkmesh('pavers_'+k,polys,k,pivot,h))
 if asphalt_parts:outputs.append(mkmesh('SmoothAsphaltApron',asphalt_parts,'KioskLandingAsphalt01',pivot,h));tiles['KioskLandingAsphalt01']=[]
 # Edge side wall around the observed outer ring only; no interior slab walls or artificial border along existing sidewalk.
 # Clip each boundary segment against exact strip outer edge and sample at <=0.50m along it.
 vs=[];fs=[]
 for a,b in zip(p,p[1:]+p[:1]):
  n=max(1,math.ceil(math.dist(a,b)/.45))
  for i in range(n):
   a1=(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n);b1=(a[0]+(b[0]-a[0])*(i+1)/n,a[1]+(b[1]-a[1])*(i+1)/n)
   if a1[0]>=edge_at(a1[1])-.001 or b1[0]>=edge_at(b1[1])-.001:continue
   k0=len(vs)
   for x,t in [a1,b1]:
    X,Z=stageworld(x,t);vs.extend([(X-pivot[0],-(Z-pivot[1]),.00),(X-pivot[0],-(Z-pivot[1]),h(x,t)-.002)])
   fs.append((k0,k0+2,k0+3,k0+1))
 if fs:
  me=bpy.data.meshes.new('Outer slab edge');me.from_pydata(vs,[],fs);me.update();obj=bpy.data.objects.new('LandingOuterSide',me);bpy.context.collection.objects.link(obj);m=bpy.data.materials.new('KioskLandingOuterSide');m.diffuse_color=(*MATS['KioskLandingOuterSide'],1);obj.data.materials.append(m);outputs.append(obj)
 # save exact author source and exported selection (marker separate)
 for o in bpy.context.selected_objects:o.select_set(False)
 for o in outputs:o.select_set(True)
 bpy.context.view_layer.objects.active=outputs[0];bpy.ops.export_scene.fbx(filepath=str(ROOT/'models'/f'{name}.fbx'),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,add_leaf_bones=False,mesh_smooth_type='FACE');collision.hide_set(True);collision.hide_render=True
 bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/f'{name}.blend'))
 summary[name]={'sourceRulerGeo':geo_pts,'outlineStage':p,'exactCutFragmentsStage':parts,'pivotWorld':pivot,'groundY':0,'authorConvention':'Blender (worldX,-worldZ,height), importer blenderModel=true, yaw0, scale1','areaSqM':sum(abs(area(q)) for q in parts),'projectedOverlapSqM':ov,'footprintSupportCheck':samples,'collisionMarkers':['LandingSurface_Collision'],'renderMeshCount':len(outputs)-1,'vertices':sum(len(o.data.vertices) for o in outputs),'faces':sum(len(o.data.polygons) for o in outputs),'materials':{k:[MATS[k],.92,0] for k in ['KioskLandingMortar','KioskLandingOuterSide']+list(tiles)}}
 print(name,'area',summary[name]['areaSqM'],'supports',samples,'overlap',ov,'faces',summary[name]['faces'])
(ROOT/'north_landings_metadata.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))
