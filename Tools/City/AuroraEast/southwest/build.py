"""Generate seven campus buildings in base KMC coordinates. Blender X=x,Y=-z,Z=height.
All facade details are editable polygon islands, with semantic vertex groups. No rendered city/map imagery used."""
import bpy,sys,math,json,random,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
R=Path(__file__).parent.parent;S=R/'sources';O=R/'models';tiles=json.loads((S/'tiles.json').read_text())
raw=json.loads((S/'footprints.json').read_text());ev=json.loads((S/'address-evidence.json').read_text())
cfg={'70':(8,3.0,'gold'),'70A':(8,3.0,'gold'),'72':(12,2.88,'cream'),'72A':(10,2.97,'cream'),'70B':(2,3.5,'yellow'),'72V':(2,3.6,'cream'),'72B':(1,3.65,'stone'),'72BFitness':(1,3.95,'stone')}
FWD='-Z'; UP='Y'
def geo(lon,lat,r):
 return ((lon-86.106)*111320*math.cos(math.radians(55.387))-r['x'],-((lat-55.387)*111320-r['z']))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Mesh:
 def __init__(self):self.v=[];self.vm={};self.f=[];self.uv=[];self.g=[];self.group='Shell';self.unique=set()
 def face(self,points,key,normal=None,uv=None):
  points=[Vector(p) for p in points];n=(points[1]-points[0]).cross(points[2]-points[0])
  if n.length<.0000001:return
  coords=uv or ([(1,0),(0,0),(0,1),(1,1)] if len(points)==4 else [(0,0),(1,0),(.5,1)] if len(points)==3 else [(.5+.47*math.cos(j*2*math.pi/len(points)),.5+.47*math.sin(j*2*math.pi/len(points))) for j in range(len(points))])
  if normal is not None and n.dot(Vector(normal))<0:points.reverse();coords=list(reversed(coords))
  ids=[]
  for p in points:
   co=tuple(round(float(a),6) for a in p)
   if co not in self.vm:self.vm[co]=len(self.v);self.v.append(co)
   ids.append(self.vm[co])
  facekey=tuple(sorted(ids))
  if len(set(ids))!=len(ids) or facekey in self.unique:return
  self.unique.add(facekey)
  tx,ty=tiles[key];self.f.append(ids);self.uv.append([((tx+(9+238*u)/256)/8,1-(ty+(9+238*(1-v))/256)/8)for u,v in coords]);self.g.append(self.group)
 def create(self,name,mat):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update();assert not mesh.validate(),name
  mesh.materials.append(mat); uv=mesh.uv_layers.new(name='AtlasUV')
  import array
  arr=array.array('f',(c for face in self.uv for corner in face for c in corner));uv.uv.foreach_set('vector',arr)
  obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
  # Editable selectable semantic islands in the blend source.
  for g in dict.fromkeys(self.g):
   vg=obj.vertex_groups.new(name=g);ind={n for face,gg in zip(self.f,self.g) if gg==g for n in face}
   if ind:vg.add(list(ind),1,'REPLACE')
  return obj
class Edge:
 def __init__(self,M,a,b,i):
  self.M=M;self.a=Vector(a);self.b=Vector(b);self.t=(self.b-self.a).normalized();self.n=Vector((-self.t.y,self.t.x));self.L=(self.b-self.a).length;self.i=i
 def p(self,s,d,h):
  v=self.a+s*self.t+d*self.n;return (v.x,v.y,h)
 def face(self,a,b,lo,hi,d,k):
  if b-a>.001 and hi-lo>.001:self.M.face([self.p(a,d,lo),self.p(b,d,lo),self.p(b,d,hi),self.p(a,d,hi)],k,(*self.n,0))
 def box(self,a,b,d0,d1,lo,hi,k):
  if b-a<.0001 or d1-d0<.0001 or hi-lo<.0001:return
  p=[Vector(self.p(s,d,h)) for h in (lo,hi) for d in (d0,d1) for s in (a,b)];c=sum(p,Vector())/8
  for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
   v=[p[i]for i in f];self.M.face(v,k,sum(v,Vector())/4-c)
 def qu(self,a,b,d1,d2,z1,z2,k):
  p=[self.p(a,d1,z1),self.p(b,d2,z1),self.p(b,d2,z2),self.p(a,d1,z2)]
  self.M.face(p,k,(*self.n,0))
 def panel(self,s,w,z,h,depth,key,near=True):
  a=s-w*.5;b=s+w*.5
  if near:
   # Tapered exterior reveal and metal sill. Pane stays inboard of the projecting sill.
   for c in [[self.p(a-.08,.012,z-.08),self.p(a,.085,z),self.p(a,.085,z+h),self.p(a-.08,.012,z+h+.08)],
             [self.p(b,.085,z),self.p(b+.08,.012,z-.08),self.p(b+.08,.012,z+h+.08),self.p(b,.085,z+h)],
             [self.p(a-.08,.012,z+h+.08),self.p(a,.085,z+h),self.p(b,.085,z+h),self.p(b+.08,.012,z+h+.08)]]:
    self.M.face(c,'trim',(*self.n,0))
   self.box(a-.09,b+.09,.01,.17,z-.07,z+.008,'silver')
  self.face(a,b,z,z+h,depth,key)
 def pipe(self,s,z,h):
  self.box(s-.035,s+.035,.06,.14,z,h,'silver')
 def ramp(self,a,b,d0,d1,low,high,k):
  # x runs low->high. Closed palisade below surface.
  p=[Vector(self.p(s,d,h)) for s,h in [(a,low),(b,high)]for d in [d0,d1]];norm=(0,0,1);self.M.face([p[0],p[2],p[3],p[1]],k,norm)
  for i,j in [(0,2),(2,3),(3,1),(1,0)]:
   vs=[tuple(p[i]),tuple(p[j]),(p[j].x,p[j].y,-.025),(p[i].x,p[i].y,-.025)]
   n=(p[i]+p[j])*.5-sum(p,Vector())*.25;self.M.face(vs,k,(n.x,n.y,0))
 def rod(self,s0,d0,h0,s1,d1,h1,r=.025):
  a=Vector(self.p(s0,d0,h0));b=Vector(self.p(s1,d1,h1));v=b-a
  if v.length<.0001:return
  v.normalize();t=v.cross(Vector((0,0,1)));t=t.normalized()if t.length>.01 else Vector((1,0,0));u=t.cross(v)
  p=[a+r*(math.cos(k*math.pi/2)*t+math.sin(k*math.pi/2)*u)for k in range(4)]
  for i in range(4):
   j=(i+1)%4;self.M.face([p[i],p[j],p[j]+b-a,p[i]+b-a],'silver',(p[i]+p[j])/2-a)
def splitroof(M,poly,H,k):
 vs=[Vector((x,y,H))for x,y in poly];tris=tessellate_polygon([vs])
 for f in tris:M.face([vs[j]for j in f],k,(0,0,1) if H>0 else (0,0,-1))
def nearest(edges,xy):
 pt=Vector(xy); candidates=[]
 for e in edges:
  s=max(0,min(e.L,(pt-e.a).dot(e.t)));d=(pt-(e.a+s*e.t)).length;candidates.append((d,e.i,s))
 return min(candidates)
FLOORS={'99':15,'101A':10,'103':15}
def crown(e,s,width,deep,h):
 a=s-width/2;b=s+width/2
 e.box(a,b,-deep-.15,-.15,h,h+.86,'brick')
 e.box(a-.1,b+.1,-deep-.25,-.05,h+.86,h+.96,'slate')
def bow(e,s,w,lo,n,p,mode,near):
 # A shallow, projecting faceted loggia with full-height individually framed panes;
 # the ribbon balcony has curved brick spandrels, not all-glass cladding.
 slices=4 if near else 2
 xs=[s-w/2+w*j/slices for j in range(slices+1)]
 ds=[.73+1.14*math.sin(math.pi*j/slices) for j in range(slices+1)]
 for f in range(n):
  a=lo+f*p;h=a+p
  for j in range(slices):
   if mode=='brickbay':
    e.qu(xs[j],xs[j+1],ds[j],ds[j+1],a,a+.87,'brick')
   else:
    e.qu(xs[j],xs[j+1],ds[j],ds[j+1],a,a+.15,'trim')
   e.qu(xs[j],xs[j+1],ds[j],ds[j+1],a+(.87 if mode=='brickbay' else .15),h-.075,'bay'+str((j+f//2+e.i)%6))
   if near:e.qu(xs[j],xs[j+1],ds[j]+.015,ds[j+1]+.015,h-.075,h,'silver')
  for x,d,sign in [(xs[0],ds[0],-1),(xs[-1],ds[-1],1)]:
   e.M.face([e.p(x,0,a),e.p(x,d,a),e.p(x,d,h),e.p(x,0,h)], 'w'+str(f%8),(*[v*sign for v in e.t],0))
 z=lo+n*p
 e.M.face([e.p(xs[0],0,z),e.p(xs[-1],0,z)]+[e.p(x,d,z)for x,d in reversed(list(zip(xs,ds)))],'roof',(0,0,1))
 e.M.face([e.p(xs[0],0,lo),e.p(xs[-1],0,lo)]+[e.p(x,d,lo)for x,d in reversed(list(zip(xs,ds)))],'base',(0,0,-1))
def steps(e,s,kind,near,collision):
 m=e.M;is_hi=kind in ('kdl','sharm','furniture');h=.91 if is_hi else .48;w=1.65 if is_hi else 2.9
 n=6 if is_hi else 3;start=1.12 if is_hi else 1.53
 m.group='Entrance stair and porch'
 e.box(s-w/2,s+w/2,.01,start,-.04,h,'concrete')
 for k in range(n):
  bk=start+k*.31;z=h*(n-k)/n;e.box(s-w/2,s+w/2,bk,bk+.312,-.04,z,'concrete')
 if collision:return
 m.group='Doors and handrails'
 e.box(s-.83,s+.83,-.015,.155,h,h+2.18,'base');e.face(s-.72,s+.72,h,h+2.05,.17,'door')
 if is_hi:
  if kind=='kdl':e.box(s-2.95,s+2.95,.00,.65,h+2.33,h+2.96,'maroon');e.face(s-2.9,s+2.9,h+2.36,h+2.92,.67,'kdl')
  elif kind=='sharm':e.face(s-2.26,s+2.26,h+2.30,h+2.94,.18,'sharm')
 else:
  # canopy with shallow pitched sheet above two-section doorway.
  W=3.45
  for a,b,z0,z1 in [(s-W/2,s,h+2.25,h+2.9),(s,s+W/2,h+2.9,h+2.25)]:
   pts=[e.p(a,-.08,z0),e.p(b,-.08,z1),e.p(b,1.58,z1),e.p(a,1.58,z0)]
   m.face(pts,'slate',(0,0,1));m.face([e.p(a,1.58,h+2.16),e.p(b,1.58,h+2.16),e.p(b,1.58,z1),e.p(a,1.58,z0)],'stone',(*e.n,0))
 if near:
  for x in [s-w*.5+.04,s+w*.5-.04]:
   e.rod(x,start-.14,h+.83,x,start+n*.31-.08,.84,.025)
   e.rod(x,start+n*.31-.08,.12,x,start+n*.31-.08,.84,.025)
def flattenpoly(ring):
 poly=[(x,-z)for x,z in ring]
 assert sum(x*v-u*y for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]))<0
 return poly
def buildmesh(key,lod):
 r=raw[key];M=Mesh();M.house=key;poly=flattenpoly(r['rings'][0]);E=[Edge(M,a,b,i)for i,(a,b)in enumerate(zip(poly,poly[1:]+poly[:1]))]
 N=FLOORS[key];P=2.86 if N==15 else 2.92;base=.79;H=base+N*P+.38;large=key!='101A';near=lod==0;coll=lod==2
 anchor=[]
 for v in ev[key]['entrances']:
  if not v.get('name'):continue
  dist,i,s=nearest(E,geo(*v['coordinates'],r));anchor.append((i,s,v['name'],round(dist,3),'res'))
 if key=='103':
  # №2 mapped, company profiles say two apartment entrances; derive matching location
  # symmetrically on same visible rear facade. Surveyed vs inferred kept in manifest.
  i,s,*_=anchor[0];anchor.append((i,E[i].L-s,'1 (approx.)',None,'res'))
 if key=='99':
  # Small gabled salons sit in the unglazed centre of the roadside elevation.
  m=E[0].L;anchor.extend([(0,m*.453,'KDL',None,'kdl'),(0,m*.568,'Шармэль',None,'sharm')])
 if key=='103':anchor.append((1,E[1].L*.64,'Торговый вход',None,'furniture'))
 for e in E:
  L=e.L;i=e.i;doors=[(s,k)for j,s,n,d,k in anchor if j==i]
  if coll:
   e.face(0,L,-.055,H,0,'concrete')
   for s,k in doors:steps(e,s,k,False,True)
   continue
  M.group='Building structure'
  e.face(0,L,-.04,.8,0,'stone')
  long=L>23
  # Twin towers use broad glass-and-brick corner loggias. Smaller 101A has two pairs
  # of slender full-height bows enclosing the real two stair cores.
  bowls=([(L*f,w,k)for f,w,k in ([(.18,7.3,'glass'),(.50,6.1,'glass'),(.81,7.3,'glass')] if i==0 else [(.13,5.5,'glass'),(.30,5.1,'brickbay'),(.68,5.2,'glass'),(.83,5.3,'brickbay')])]if large and long else
        [(L*f,3.8,'glass')for f in (.13,.36,.65,.88)]if long else [])
  # Leave the two verified independent commercial entrances unobstructed on 99.
  if key=='99' and i==0:bowls=[(L*f,w,k)for f,w,k in [(.20,8.0,'glass'),(.75,7.9,'glass'),(.925,3.3,'brickbay')]]
  bays=max(1,round(L/(3.18 if large else 3.5)));pitch=L/bays
  for j in range(bays):
   a=j*pitch;b=(j+1)*pitch;s=(a+b)*.5
   for f in range(N):
    z=base+P*f
    # Colored masonry blocks of lower and upper storeys differ; 101A cream panels
    # framed by deep red pilasters, high-rises mostly red and honey in the lower quarter.
    tile=('brick' if f>=4 else 'honey') if large else ('whitebrick' if (j%4 in (0,1)) else 'wine')
    if not long and not large:tile='whitebrick' if i in (4,10) and j!=0 else 'wine'
    if large and not long and j==0:tile='brick'
    M.group='Masonry bays';e.face(a,b,z,z+P,0,tile)
    if large and near and f>0:e.face(a,b,z-.035,z+.045,.009,'trim')
    if any(abs(s-q)<w*.5+.38 for q,w,k in bowls):continue
    if f<1 and any(abs(s-q)<1.9 for q,k in doors):continue
    if not long:
     if large and i in (1,3):
      continue # separately placed verified side windows and stair ribbon below
     elif not large and (L<9 or j not in (1,bays-2)):continue
    ww=min(pitch*.68,2.13)
    if ww<.88:continue
    M.group='Apartment glazing'
    e.panel(s,ww,z+.91,1.45,.09,'w'+str((i+j*3+f*7)%8),near and (f<3 or f%4==0))
    if near and f>1 and f<10 and j%5==1 and (f+j)%6==2:
     e.box(s+.66,s+1.09,.025,.32,z+.41,z+.77,'trim');e.face(s+.69,s+1.06,z+.44,z+.75,.326,'vent')
  e.face(0,L,base+P*N,H,0,'brick' if large else 'wine')
  M.group='Glazed projecting loggias'
  for s,w,mode in bowls:
   bow(e,s,w,base,N,P,mode,near)
  if large and i in (1,3):
   # Real 99/103 end wall: broad white-framed lower floor glazing, narrow
   # vertical stair glazing on the end above it, without inventing businesses.
   a=L*.06;b=L*.94
   for f in range(4):
    z=base+f*P
    if i==1 and key=='103' and f==0:
     e.face(a,b,z+1.10,z+2.42,.105,'shop1');e.face(a,b,z+2.52,z+2.95,.118,'slate')
    else:e.face(a,b,z+.17,z+P-.12,.105,'log'+str(f%4))
   for f in range(4,N):
    z=base+f*P;e.face(L*.448,L*.583,z+.04,z+P-.075,.105,'bay'+str(f%6))
    for q in (.21*L,.80*L):e.panel(q,1.67,z+.9,1.45,.09,'w'+str((f+i)%8),near and f%4==0)
  elif not large and i in (4,10):
   for f in range(N):e.face(.13*L,.36*L,base+f*P+.07,base+(f+1)*P-.09,.11,'log'+str(f%4))
  M.group='Cornices and roof'
  e.box(0,L,-.11,.05,H-.06,H+.18,'brick' if large else 'wine');e.box(0,L,-.13,.09,H+.18,H+.28,'slate')
  if long:
   for q in [.30*L,.72*L]:
    if (large and i==0) or (not large and i==1):
     # One centrally set service core per stair section as visible on overhead imagery.
     M.group='Lift overruns';e.box(q-2.65,q+2.65,-9.6,-4.8,H,H+1.92,'concrete')
     e.box(q-2.78,q+2.78,-9.74,-4.66,H+1.92,H+2.06,'roof')
     if near:e.face(q-1.10,q+1.10,H+.65,H+1.31,-4.78,'vent')
     M.group='Cornices and roof'
    if near:e.pipe(q+3.0,.95,H-.35)
  for s,k in doors:steps(e,s,k,near,False)
  if i==(0 if large else 1):
   q=2.0 if large else L*.52;e.face(q-.45,q+.45,4.49,4.90,.12,key)
 M.group='Roof deck';splitroof(M,poly,H,'roof');splitroof(M,poly,-.055,'concrete')
 return M,anchor,H,poly
def run(key):
 bpy.ops.wm.read_factory_settings(use_empty=True);r=raw[key];mat=bpy.data.materials.new('AuroraSW_Facades');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.79;tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(S/'blender-atlas'/'AuroraSW_Facades.png'));nt.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
 objs=[];stats={};name='Shakhterov'+key
 for level,label in enumerate(['LOD0','LOD1','COL_Shell']):
  m,anchors,h,poly=buildmesh(key,level);o=m.create(label,mat);objs.append(o);o.data.calc_loop_triangles();stats[label]={'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices),'faces':len(o.data.polygons)}
  assert stats[label]['triangles']>0
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 f=O/(name+'.fbx');bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward=FWD,axis_up=UP,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 for o in objs[1:]:o.hide_render=True;o.hide_set(True);o.display_type='WIRE' if o.name.startswith('COL') else 'SOLID'
 bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0; blend=O/(name+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
 meta={'key':key,'id':r['id'],'address':ev[key]['address'],'footprintPivotXZ':[r['x'],r['z']],'cell':r['cell'],'worldOffset':[0,0,0],'rotation':[0,0,0],'scale':[1,1,1],'heightParapetM':round(h+.28,3),'stories':FLOORS[key],'fbx':f.name,'sourceBlend':blend.name,'material':'AuroraSW_Facades','texture':'AuroraSW_Facades.png','footprintRingUnityXZ':r['rings'][0],'entrances':anchors,'stats':stats,'sha256':sha(f),'sourceSha256':sha(blend)}
 (R/'qa'/(name+'.json')).write_text(json.dumps(meta,indent=2,ensure_ascii=False));print('MODEL_OK',name,stats,flush=True)
for nm in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['99','101A','103']):run(nm)
