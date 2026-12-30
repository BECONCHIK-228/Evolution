"""Visual-only repair of broad fictional elevation surfaces already in the game.
No external layout data, entrances, routes, collision, grounds, or registration are read/changed.
"""
from pathlib import Path
from collections import Counter
from mathutils import Vector
import math, json, bpy, hashlib
D=Path(__file__).resolve().parents[1]
BASE=D/'sources/baseline.blend'; bpy.ops.wm.open_mainfile(filepath=str(BASE))
OPAQUE_TILE={'chalk':0,'graphite':12,'zinc':16,'membrane':17,'base':18,'joint':19,'enamel':20,'steel':23,'schoolNavy':55,'schoolRoyal':56,'schoolCyan':57,'schoolAir':58,'schoolGold':59,'schoolOrange':60,'schoolRed':61,'schoolWine':62,'schoolBeige':63}
def tile(m,p):
 uv=m.uv_layers.active.data
 ks={int(uv[i].uv.x*8)+8*(7-int(uv[i].uv.y*8)) for i in p.loop_indices}
 return next(iter(ks)) if len(ks)==1 else None
def candidates(m):
 rows=[]
 for p in m.polygons:
  if len(p.vertices)!=4 or abs(p.normal.z)>.001 or tile(m,p) not in (56,63):continue
  pts=[m.vertices[i].co.copy()for i in p.vertices];z0=min(x.z for x in pts);z1=max(x.z for x in pts)
  if z0<=3.5 or z1-z0<2.0 or p.area<6:continue
  n=p.normal.normalized();u=Vector((n.y,-n.x,0));q=min(x.dot(u)for x in pts);r=max(x.dot(u)for x in pts);w=r-q
  if w<1.6:continue
  a=u*q+n*pts[0].dot(n);a.z=0
  rows.append(dict(a=a,u=u,n=n,w=w,z0=z0,z1=z1,k=tile(m,p),area=p.area))
 return rows

def geom_hash(o):
 m=o.data;m.calc_loop_triangles();V=[tuple(round(v,5)for v in x.co)for x in m.vertices]
 return hashlib.sha256(json.dumps(sorted(tuple(sorted(V[i]for i in p.vertices))for p in m.loop_triangles)).encode()).hexdigest()

def uv_box(k):
 k=OPAQUE_TILE[k];u,v=(k%8)/8,(7-k//8)/8;lo=4.5/1024;sz=119/1024
 return [(u+lo+su*sz,v+lo+sv*sz)for su,sv in ((0,0),(0,1),(1,1),(1,0))]

class Append:
 def __init__(self,m):
  self.v=[tuple(x.co) for x in m.vertices]; self.f=[tuple(p.vertices)for p in m.polygons];self.uv=[[tuple(m.uv_layers.active.data[i].uv)for i in p.loop_indices]for p in m.polygons];self.n=len(self.f);self.v0=len(self.v);self.meta=[];self.boxes=0
 def box(self,r,x0,x1,z0,z1,d0,d1,mat,side=None):
  if min(x1-x0,z1-z0,d1-d0)<.0005:return
  a,u,n=r['a'],r['u'],r['n'];p=lambda x,z,d:tuple(a+u*x+n*d+Vector((0,0,z)))
  pts=[p(x0,z0,d0),p(x1,z0,d0),p(x1,z1,d0),p(x0,z1,d0),p(x0,z0,d1),p(x1,z0,d1),p(x1,z1,d1),p(x0,z1,d1)]
  faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  center=sum((Vector(x)for x in pts),Vector())/8;start=len(self.v);self.v+=pts
  for i,s in enumerate(faces):
   vs=[Vector(pts[j])for j in s];nrm=(vs[1]-vs[0]).cross(vs[2]-vs[0]);fcenter=sum(vs,Vector())/4
   if nrm.dot(fcenter-center)<0:s=s[::-1]
   self.f.append(tuple(start+j for j in s));self.uv.append(uv_box(mat if i==1 else (side or mat)))
  self.boxes+=1
 def obj(self,o):
  old=o.data;me=bpy.data.meshes.new(old.name+'_R5');me.from_pydata(self.v,[],self.f);me.update(); assert not me.validate(verbose=False)
  for m in old.materials:me.materials.append(m)
  layer=me.uv_layers.new(name=old.uv_layers.active.name)
  import array
  layer.data.foreach_set('uv',array.array('f',(float(z)for face in self.uv for pair in face for z in pair)))
  assert all(tuple(me.polygons[i].vertices)==self.f[i] for i in range(self.n))
  o.data=me
  # Original vertices/faces/UVs preserved on all visible areas.
  for i in range(self.n):
   assert list(me.polygons[i].vertices)==list(old.polygons[i].vertices)
  assert all(max(abs(a-b)for a,b in zip(layer.data[i].uv,old.uv_layers.active.data[i].uv))<1e-7 for i in range(len(old.loops)))
  me.calc_loop_triangles();orig=sum(len(p.vertices)-2 for p in old.polygons);new=len(me.loop_triangles)
  checks=[]
  for index in range(self.n,len(me.polygons),6):
   polys=me.polygons[index:index+6];pts=set(i for p in polys for i in p.vertices);center=sum((me.vertices[i].co for i in pts),Vector())/len(pts)
   counts=Counter(tuple(sorted((a,b)))for p in polys for a,b in zip(list(p.vertices),list(p.vertices[1:])+list(p.vertices[:1])))
   assert len(pts)==8 and len(counts)==12 and all(v==2 for v in counts.values())
   assert all(p.area>1e-7 and p.normal.dot(p.center-center)>1e-5 for p in polys)
   checks.append(1)
  assert len(checks)==self.boxes
  if old.users==0:bpy.data.meshes.remove(old)
  me.name=o.name
  return dict(beforeTriangles=orig,afterTriangles=new,boxes=self.boxes,closedOutwardBoxes=len(checks),baseFacesPreserved=self.n,materialSlots=len(me.materials))

def repair(a,r,far):
 w,z0,z1=r['w'],r['z0'],r['z1'];h=z1-z0;pad=min(.07,w*.02)
 # Upper dark-grey coping has thickness, returns, and a light metal seam/underside.
 a.box(r,pad,w-pad,z1-.13,z1+.16,-.18,.15,'graphite','graphite')
 a.box(r,pad,w-pad,z1+.16,z1+.194,-.19,.17,'zinc','graphite')
 # Opaque flashing breaks the visually unsupported edge at the lower roof.
 a.box(r,pad,w-pad,z0-.015,z0+.16,-.11,.115,'graphite','graphite')
 # Closed side returns; same original elevation, no change to physical shell.
 ret=min(.10,w*.07)
 for x0,x1 in ((pad,pad+ret),(w-pad-ret,w-pad)):
  a.box(r,x0,x1,z0+.16,z1-.13,-.11,.125,'zinc','graphite')
 # Deliberately nonfunctional facade art: blind spandrel cladding and neutral vertical reveals.
 # Rhythm is generic and derives solely from the existing game's blank face size; no survey of actual windows.
 if w<5.0 or h<3.0:return
 n=max(1,round(w/4.2));pitch=(w-2*pad)/n
 for j in range(1,n):
  x=pad+pitch*j;rw=.065 if far else .09
  a.box(r,x-rw,x+rw,z0+.20,z1-.20,.022,.129,'zinc','graphite')
  if not far:a.box(r,x+.09,x+.13,z0+.2,z1-.2,.018,.05,'joint','joint')
 # Horizontal shadow grooves approximate facade-panel construction; not floors or apertures.
 bands=max(1,round(h/3.15));
 for j in range(1,bands):
  z=z0+h*j/bands
  a.box(r,pad+.10,w-pad-.10,z-.050,z+.035,.018,.104,'graphite','graphite')
 # Broad blind relief panels in existing family; no opening, translucent surface, or exact window pattern.
 if r['k']==63 or h<6.0 or w<8:return
 for j in range(n):
  x=pad+pitch*(j+.5);half=min(1.04,pitch*.27)
  if half<.40:continue
  # Two panels separated by deep existing color bands, offset only centimetres from facade.
  for f,k in (((bands-1.5)/bands,'schoolAir'),((bands-.5)/bands,'schoolRoyal')):
   z=z0+h*f;hh=min(.86,h*.09)
   a.box(r,x-half-.04,x+half+.04,z-hh-.05,z+hh+.05,.020,.071,'graphite','graphite')
   a.box(r,x-half,x+half,z-hh,z+hh,.073,.086,k,'steel')
   if not far:
    a.box(r,x-half,x-half+.044,z-hh,z+hh,.089,.111,'zinc','zinc')
    a.box(r,x+half-.044,x+half,z-hh,z+hh,.089,.111,'zinc','zinc')

name='SBor11B';colliders=['COL_'+name+'_Shell','COL_'+name+'_Entrances'];base={key:geom_hash(bpy.data.objects[key])for key in colliders}
stat={};near=None
for tag in ('LOD0','LOD1'):
 o=bpy.data.objects[name+'_'+tag];m=o.data;rs=candidates(m) if near is None else near;assert len(rs)>0
 a=Append(m);basecount=len(m.polygons)
 for r in rs:repair(a,r,tag=='LOD1')
 stat[tag]={'blankRiserCount':len(rs),**a.obj(o)}
 if tag=='LOD0':near=rs
assert all(geom_hash(bpy.data.objects[k])==v for k,v in base.items())
# Avoid changing FBX mesh names / shared material / prefab bindings, and do not write anywhere live.
objs=[bpy.data.objects[name+'_LOD0'],bpy.data.objects[name+'_LOD1'],*(bpy.data.objects[k]for k in colliders)]
for ob in objs:ob.hide_set(False);ob.hide_render=False
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True)for o in objs];bpy.context.view_layer.objects.active=objs[0]
bpy.ops.export_scene.fbx(filepath=str(D/'models'/f'{name}.fbx'),axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP',use_selection=True)
for o in objs[1:]:o.hide_set(True);o.hide_render=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'models'/f'{name}.blend'),compress=True)
# Camera targets are only the fictional opaque relief repairs in the existing game asset.
# Camera closeups do not provide a site plan, access scheme, or actual exterior measurements.
near.sort(key=lambda r:r['area'],reverse=True);r=near[0];rr=next((x for x in near if x['k']==63),near[2]);ss=next((x for x in near if x['z0']>8 and x['k']==56 and x is not r),near[-1]);targets=[]
for tag,v,frac,dist,side,up in [('annex-relief',r,.47,17,-8,8),('junction-coping',rr,.5,13,5,8),('rainbow-edge',ss,.55,13,-3,6)]:
 c=v['a']+v['u']*(v['w']*frac)+Vector((0,0,(v['z0']+v['z1'])/2));eye=c+v['n']*dist+v['u']*side+Vector((0,0,up));targets.append(dict(tag=tag,eye=list(eye),target=list(c)))
(D/'qa'/'art-cameras.json').write_text(json.dumps(targets,indent=2));(D/'qa'/'mesh-verification.json').write_text(json.dumps({'scope':'opaque decoration, coping and closed return geometry only','model':stat,'colliderHashesUnchanged':True,'colliderHashes':base,'noNewMaterials':True,'noAccessChanges':True},indent=2));print('ART_REPAIR',stat)
