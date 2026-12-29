"""Procedural editable geometry construction for the Shakhterov estate.
Exact base polygon supplied by live Unity snapshot; local blender X=x, Y=-world z, Z=elevation.
Render and collision batches are distinct. Face UVs are baked, texture source remains editable.
"""
import bpy, math, random, json
from collections import defaultdict
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
TEX=ROOT/'textures'
if not TEX.is_dir(): TEX=ROOT.parents[2]/'Game/Assets/City/Buildings/Textures/QuarterEast'

def srgb(c):
 return tuple((v/255/12.92 if v/255<.04045 else ((v/255+.055)/1.055)**2.4) for v in c)
MATS={}; MANIFEST={}
def material(key,c,texture=None,metal=0,smooth=.18,repeat=(2,2)):
 mat=bpy.data.materials.new('A91_'+key); mat.diffuse_color=(*srgb(c),1);mat.use_nodes=True
 p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*srgb(c),1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=1-smooth
 path=None
 if texture:
  path='A91_'+texture+'.png'; img=bpy.data.images.load(str(TEX/path),check_existing=True);n=mat.node_tree.nodes.new('ShaderNodeTexImage');n.image=img;n.extension='REPEAT';mat.node_tree.links.new(n.outputs['Color'],p.inputs['Base Color']);
  # Native FBX only uses the source basecolor texture. Roughness is in material manifest, no procedural runtime shader.
 MATS[key]=(mat,repeat)
 MANIFEST[mat.name]={'baseColor':[v/255 for v in c]+[1.0] if not texture else [1,1,1,1], 'albedoPath':('Textures/Aurora91/'+path if path else None),'normalPath':None,'metallic':metal,'smoothness':smooth}
 return mat

def init_materials():
 for args in [
 ('Roughcast',(151,146,131),'plaster_gray',0,.08,(2.25,2.25)),
 ('CreamRoughcast',(178,160,119),'plaster_cream',0,.06,(2.25,2.25)),
 ('LightPanels',(195,188,171),'plaster_light',0,.1,(2.8,2.8)),
 ('YellowBrick',(186,168,124),'brick_yellow',0,.08,(2,1.5)),
 ('PaleBrick',(185,175,153),'brick_pale',0,.08,(2,1.5)),
 ('RedBrick',(151,96,72),'brick_red',0,.08,(2,1.5)),
 ('GrayBrick',(160,157,145),'brick_gray',0,.08,(2,1.5)),
 ('Concrete',(130,126,118),'concrete',0,.1,(2.4,2.4)),
 ('Roof',(78,77,73),'roof',0,.07,(3.5,3.5)),
 ('Glass',(88,99,106),'glazing',.04,.52,(1,1)),
 ('FrameIvory',(225,223,213),None,.03,.35),('FrameWood',(130,113,86),None,0,.2),('FrameDark',(98,100,95),None,.10,.34),
 ('Shadow',(86,83,73),None,0,.03),('Seam',(125,121,108),None,0,.05),('PanelJoint',(166,160,145),None,0,.08),
 ('Metal',(111,113,109),None,.42,.42),('MetalDark',(69,70,66),None,.38,.35),('MetalLight',(185,185,173),None,.25,.35),
 ('IvorySheet',(205,201,187),None,.10,.28),('Mustard',(167,125,65),None,.06,.24),('Rust',(151,99,64),None,.02,.2),('PaleGrey',(170,169,159),None,.05,.22),('BlueSheet',(63,107,148),None,.08,.28),('PlinthRed',(155,66,56),None,0,.12),('PlinthMauve',(164,107,104),None,0,.10),('PlinthBrown',(105,72,64),None,0,.08),('DarkTile',(83,82,76),None,0,.2),('StoreCream',(211,201,176),None,0,.2),('StoreWhite',(208,206,191),None,.12,.28),('VentDark',(60,58,50),None,0,.1),('DoorBrown',(105,83,65),None,.18,.22),('DoorBlue',(62,87,105),None,.12,.25),('Light',(237,231,194),None,0,.17),('FixtureWhite',(205,204,190),None,.04,.25),('BrickBand',(164,151,115),None,0,.12),('MarkRed',(167,38,34),None,.06,.35),('MarkBlue',(44,87,153),None,0,.25),('MarkYellow',(206,177,49),None,0,.28),('Collision',(80,90,100),None,0,.09)
 ]: material(*args)

class Batch:
 def __init__(self):self.verts=[];self.inds={};self.fac=[];self.uvs=[];self.keys=[]
 def add(self,vs,key,uv=None,normal=None):
  vs=[tuple(float(f) for f in p) for p in vs]
  # Collapse repeated vertices, e.g. the zero-height toe of a sloped landing, before triangulation/export.
  keep=[];seen=set()
  for i,v in enumerate(vs):
   k=tuple(round(q,7) for q in v)
   if k not in seen:seen.add(k);keep.append(i)
  vs=[vs[i] for i in keep]
  if uv is not None:uv=[uv[i]for i in keep]
  if len(vs)<3:return
  norm=(Vector(vs[1])-Vector(vs[0])).cross(Vector(vs[2])-Vector(vs[0]));
  if norm.length<1e-8:return
  if normal is not None and norm.dot(Vector(normal))<0:
   vs.reverse();norm.negate()
   if uv is not None:uv=list(reversed(uv))
  if uv is None:
   n=norm.normalized();rw,rh=MATS[key][1]
   if abs(n.z)>.75: uv=[(v[0]/rw,v[1]/rh) for v in vs]
   else:
    t=Vector((n.y,-n.x,0)).normalized(); uv=[(Vector(v).dot(t)/rw,v[2]/rh) for v in vs]
  ids=[]
  for v in vs:
   k=tuple(round(q,6) for q in v)
   if k not in self.inds:self.inds[k]=len(self.verts);self.verts.append(v)
   ids.append(self.inds[k])
  if len(set(ids))<3:return
  self.fac.append(ids);self.uvs.append(uv);self.keys.append(key)
 def object(self,name,col):
  if not self.fac:return None
  # Eliminate coincident face sets before export. FBX's importer otherwise silently removes duplicated tile caps.
  # Opposed exact faces are internal; same-facing overlays retain the last (finish) material.
  unique={}
  for i,f in enumerate(self.fac):
   key=tuple(sorted(f));prev=unique.get(key)
   if prev is None:unique[key]=i;continue
   pf=self.fac[prev];a,b,c=[Vector(self.verts[k]) for k in f[:3]];d,e,g=[Vector(self.verts[k]) for k in pf[:3]]
   if (b-a).cross(c-a).dot((e-d).cross(g-d))<0:unique.pop(key,None)
   else:unique[key]=i
  keep=sorted(unique.values());faces=[self.fac[i] for i in keep];uvs=[self.uvs[i] for i in keep];face_keys=[self.keys[i] for i in keep]
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.verts,[],faces);mesh.update()
  keys=list(dict.fromkeys(face_keys)); [mesh.materials.append(MATS[k][0]) for k in keys];idx={k:i for i,k in enumerate(keys)}
  uv=mesh.uv_layers.new(name='UVMap')
  for poly,coords,k in zip(mesh.polygons,uvs,face_keys):
   poly.material_index=idx[k]; poly.use_smooth=False
   for li,v in zip(poly.loop_indices,coords):uv.data[li].uv=v
  o=bpy.data.objects.new(name,mesh);col.objects.link(o);return o

class Edge:
 def __init__(self,model,i):
  self.model=model;self.i=i;self.a=Vector(model.poly[i]);self.b=Vector(model.poly[(i+1)%len(model.poly)]);self.L=(self.b-self.a).length;self.t=(self.b-self.a)/self.L
  self.n=Vector((-self.t.y,self.t.x)) # raw world polygon CCW, now Blender clockwise; outward left normal
  self.out=Vector((self.n.x,self.n.y,0))
 def p(self,s,d=0,h=0):
  xy=self.a+self.t*s+self.n*d;return (xy.x,xy.y,h)
 def quad(self,s0,s1,z0,z1,d,key,group='Shell',uv=None,normal=None):
  if s1-s0<.0005 or z1-z0<.0005:return
  if uv is None:
   rw,rh=MATS[key][1];uv=[(s0/rw,z0/rh),(s1/rw,z0/rh),(s1/rw,z1/rh),(s0/rw,z1/rh)]
  self.model.batch(group).add([self.p(s0,d,z0),self.p(s1,d,z0),self.p(s1,d,z1),self.p(s0,d,z1)],key,uv,normal or self.out)
 def box(self,s0,s1,d0,d1,z0,z1,key,group='Trim'):
  if s1-s0<.0005 or d1-d0<.0005 or z1-z0<.0005:return
  pts=[self.p(s,d,h) for h in (z0,z1) for d in (d0,d1) for s in (s0,s1)];faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
  m=Vector(tuple(sum(v[i] for v in pts)/8 for i in range(3)))
  for f in faces:
   vs=[pts[i] for i in f];cn=sum((Vector(v) for v in vs),Vector())/4;self.model.batch(group).add(vs,key,normal=cn-m)
 def prism(self,s0,s1,profile,key,group='Trim'):
  # profile in outward depth and local height; extrude along façade.
  a=[self.p(s0,d,h) for d,h in profile];b=[self.p(s1,d,h) for d,h in profile];t=Vector((self.t.x,self.t.y,0));bat=self.model.batch(group)
  bat.add(a,key,normal=-t);bat.add(b,key,normal=t)
  m=sum((Vector(p) for p in a+b),Vector())/(len(a)+len(b))
  for i in range(len(a)):
   j=(i+1)%len(a);vs=[a[i],b[i],b[j],a[j]];cn=sum((Vector(p) for p in vs),Vector())/4;bat.add(vs,key,normal=cn-m)
 def rod(self,s0,d0,h0,s1,d1,h1,r,key='MetalDark',group='Fixtures',sides=8):
  a=Vector(self.p(s0,d0,h0));b=Vector(self.p(s1,d1,h1)); axis=(b-a).normalized()
  basis=axis.cross(Vector((0,0,1)))
  if basis.length<.05:basis=axis.cross(Vector((1,0,0)))
  v=basis.normalized()*r;w=axis.cross(v)
  al=[a+v*math.cos(j*2*math.pi/sides)+w*math.sin(j*2*math.pi/sides) for j in range(sides)];bl=[x+b-a for x in al];bat=self.model.batch(group)
  for i in range(sides):
   j=(i+1)%sides;bat.add([al[i],al[j],bl[j],bl[i]],key,normal=(al[i]+al[j])/2-a)
  bat.add(al,key,normal=-axis);bat.add(bl,key,normal=axis)
 def openwall(self,key,bottom,top,cuts,group='Shell'):
  # horizontal-strip partition explicitly excludes apertures. Returns beveled/recessed reveals.
  cuts=[(max(.025,a),min(self.L-.025,b),max(bottom,c),min(top,d)) for a,b,c,d in cuts if b-a>.01 and d-c>.01]
  cuts=[c for c in cuts if c[1]-c[0]>.01 and c[3]-c[2]>.01]
  self.wall_cuts=cuts
  bands=getattr(self,'wall_paint',[])
  def color(s,z):
   for a,b,c,d,mat in bands:
    if a-.0001<=s<=b+.0001 and c-.0001<=z<=d+.0001:return mat
   return key
  def emit(a,b,c,d):
   parts=sorted(set([a,b]+[x for f,g,h,k,m in bands for x in (f,g) if a<x<b and h<d and k>c]))
   for p,q in zip(parts,parts[1:]):self.quad(p,q,c,d,0,color((p+q)*.5,(c+d)*.5),group)
  levels=sorted(set([bottom,top]+[z for a,b,c,d in cuts for z in (c,d)]+[z for a,b,c,d,mat in bands for z in (c,d) if bottom<z<top]))
  for low,high in zip(levels,levels[1:]):
   ranges=sorted((a,b) for a,b,c,d in cuts if c<=low+1e-5 and d>=high-1e-5); ptr=0
   for a,b in ranges:
    if a>ptr:emit(ptr,a,low,high)
    ptr=max(ptr,b)
   if ptr<self.L:emit(ptr,self.L,low,high)
  bat=self.model.batch(group)
  for a,b,c,d in cuts:
   dep=-.185;paint=color((a+b)*.5,(c+d)*.5)
   bat.add([self.p(a,0,c),self.p(a,dep,c),self.p(a,dep,d),self.p(a,0,d)],paint,normal=self.t.to_3d())
   bat.add([self.p(b,0,c),self.p(b,0,d),self.p(b,dep,d),self.p(b,dep,c)],paint,normal=-self.t.to_3d())
   bat.add([self.p(a,0,c),self.p(b,0,c),self.p(b,dep,c),self.p(a,dep,c)],'Concrete',normal=(0,0,1))
   bat.add([self.p(a,0,d),self.p(a,dep,d),self.p(b,dep,d),self.p(b,0,d)],'Shadow',normal=(0,0,-1))
 def glazing(self,a,b,c,d,dep,idx):
  j=idx%16;u0=(j%4)/4+.002;u1=(j%4+1)/4-.002;v1=1-(j//4)/4-.002;v0=1-(j//4+1)/4+.002
  self.quad(a,b,c,d,dep,'Glass','Glazing',[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
 def window(self,a,b,c,d,dep=-.165,variant=0,frame='FrameIvory',panes=2,transom=False,sill=True):
  fw=.058 if b-a<1.6 else .084;fdep=.052
  if b-a<.42:panes=1
  self.box(a,b,dep-.06,dep-.025,c,d,'Shadow','Frames') # opaque backing
  self.box(a,a+fw,dep,dep+fdep,c,d,frame,'Frames');self.box(b-fw,b,dep,dep+fdep,c,d,frame,'Frames');self.box(a+fw,b-fw,dep,dep+fdep,c,c+fw,frame,'Frames');self.box(a+fw,b-fw,dep,dep+fdep,d-fw,d,frame,'Frames')
  span=(b-a-2*fw)/panes
  for j in range(panes):
   left=a+fw+span*j;right=a+fw+span*(j+1)
   if j>0:self.box(left-fw/2,left+fw/2,dep,dep+fdep,c+fw,d-fw,frame,'Frames')
   la=left+(fw/2 if j>0 else 0);rb=right-(fw/2 if j<panes-1 else 0)
   if transom:
    z=c+(d-c)*.73;self.box(la,rb,dep,dep+fdep,z-fw/2,z+fw/2,frame,'Frames');self.glazing(la,rb,c+fw,z-fw/2,dep+.008,variant+j);self.glazing(la,rb,z+fw/2,d-fw,dep+.008,variant+j+7)
   else:self.glazing(la,rb,c+fw,d-fw,dep+.008,variant+j)
  if sill:self.box(a-.075,b+.075,dep-.008,.075,c-.06,c-.008,'PaleGrey','Trim')
 def balcony(self,s,w,h,story,kind='81',style='closed',panel='Concrete',last=False):
  # Slab and parapet are actual 3D surfaces, not just decals.
  self.balc_intervals=getattr(self,'balc_intervals',[])+[(s-w/2-.35,s+w/2+.35)]
  a=s-w/2;b=s+w/2;D=.91 if kind in ('81','81B') else .79;hs=h+story-0.18
  self.box(a-.10,b+.10,-.055,D+.07,h-.11,h+.075,'Concrete','Balconies')
  q=h+.07;k=h+.89
  if style=='open':
   self.box(a,b,D-.05,D+.015,q,k,'Concrete','Balconies');self.box(a+.035,b-.035,D+.015,D+.047,q+.07,k-.04,panel,'Balconies');
   for ss in (a+.04,b-.04):self.box(ss-.038,ss+.038,.02,D,h+.075,k,'MetalDark','Balconies')
   self.rod(a,D+.04,k,b,D+.04,k,.026,'MetalDark','Balconies')
   for u in range(1,8):self.rod(a+(b-a)*u/8,D+.045,k,a+(b-a)*u/8,D+.045,q+.02,.012,'MetalDark','Balconies',6)
  else:
   self.box(a,b,D-.065,D+.025,q,k,panel,'Balconies');
   if panel in ('IvorySheet','Mustard','BlueSheet','PaleGrey') and (int(s*4+10*h)%3==0):
    for u in range(1,max(2,int(w/.19))):
     ss=a+u*w/max(2,int(w/.19));self.box(ss-.007,ss+.007,D+.024,D+.035,q+.015,k-.012,'PaleGrey' if panel=='IvorySheet' else panel,'Balconies')
   frame='FrameIvory' if int(s*100+h*10)%5 not in (0,1) else 'FrameWood'
   upper=hs-.30
   self.window(a+.025,b-.025,k+.025,upper,D-.025,int(s*19+h*3),frame,max(3,int(w/.72)),False,False)
   self.box(a,b,D-.065,D+.028,upper,hs,'Concrete','Balconies')
   for side in (a,b):
    self.box(side-.035,side+.035,.02,D,h+.075,k,panel,'Balconies')
    # side-facing recessed panes framed, rather than a full white slab.
    self.box(side-.035,side+.035,.02,D,upper,hs,'Concrete','Balconies')
    self.box(side-.045,side+.045,.02,.095,k,upper,frame,'Balconies');self.box(side-.045,side+.045,D-.065,D+.012,k,upper,frame,'Balconies');self.box(side-.045,side+.045,.095,D-.065,k,k+.055,frame,'Balconies');self.box(side-.045,side+.045,.095,D-.065,upper-.055,upper,frame,'Balconies')
    n=Vector((self.t.x,self.t.y,0))*(1 if side==b else -1);ss=side+(.021 if side==b else -.021);v=[self.p(ss,.09,k+.052),self.p(ss,D-.06,k+.052),self.p(ss,D-.06,upper-.052),self.p(ss,.09,upper-.052)];self.model.batch('Glazing').add(v,'Glass',[(.004,.503),(.246,.503),(.246,.746),(.004,.746)],n)
  if kind=='81B':
   # Characteristic angled concrete fins follow the stepped balcony slabs and recur at each floor.
   prof=[(-.025,h+.12),(D*.62,h+.12),(D+0.17,h+.40),(D+0.16,h+1.12),(D*.47,h+1.54),(D*.49,hs),(0,hs)]
   self.prism(a-.32,a-.045,prof,'CreamRoughcast','Balconies');self.prism(b+.045,b+.32,prof,'CreamRoughcast','Balconies')
   if last:self.prism(a-.31,b+.31,[(0,hs-.05),(D+.28,hs-.05),(D+.02,hs+.40),(0,hs+1.67)],'Concrete','Balconies')
  elif last:self.box(a-.10,b+.10,-.02,D+.10,hs-.08,hs+.10,'Concrete','Balconies')
 def door(self,s,w,z=0.25,canopy=True,commercial=False,depth=1.5,sign=None,frame='FrameIvory'):
  a=s-w/2;b=s+w/2;h=2.24 if not commercial else 2.4
  self.box(a-.06,b+.06,-.2,-.13,z,z+h,'Shadow','Entrances')
  if commercial:self.window(a,b,z,z+h,.336,int(s*3),frame,2,True,False)
  else:
   self.box(a,b,-.12,-.055,z,z+h,'DoorBrown','Entrances');self.box(a+.065,a+.12,-.05,-.018,z+.08,z+h-.07,'MetalDark','Entrances');self.box(s-.022,s+.022,-.048,-.015,z,z+h,'MetalDark','Entrances');self.window(a+.19,b-.19,z+h*.63,z+h-.16,-.05,9,'FrameDark',2,False,False)
   for ss in (s-.095,s+.09): self.rod(ss,-.015,z+.9,ss,.05,z+.9,.018,'MetalLight','Entrances',6); self.rod(ss,.05,z+.9,ss,.05,z+1.13,.018,'MetalLight','Entrances',6)
  # front threshold and step run, no exterior sidewalks (handled by site actor).
  wide=w+.75;aa=s-wide/2;bb=s+wide/2;dist=depth;platform=max(.45,depth-.8);steps=max(1,math.ceil(z/.17))
  for i in range(steps):
   y=z*(steps-i)/steps; ds=platform+i*(dist-platform)/steps;de=platform+(i+1)*(dist-platform)/steps
   if i==0:ds=0
   self.box(aa,bb,ds,de,0,y,'Concrete','Entrances');self.box(aa,bb,ds,de,y-.025,y,'DarkTile' if commercial else 'Concrete','Entrances');self.box(aa,bb,ds,de,0,y,'Collision','Collision')
  if canopy:
   elev=z+h+.13; self.box(aa-.12,bb+.12,-.04,depth*.8,elev,elev+.16,'Concrete','Entrances'); self.box(aa-.14,bb+.14,0,depth*.82,elev+.16,elev+.19,'MetalDark','Entrances');
   for ss in (aa+.04,bb-.04):self.rod(ss,.08,elev-.48,ss,depth*.73,elev,.03,'MetalDark','Entrances',7)
  if depth>1.3 and z>.23:
   for side in (aa+.065,bb-.065):
    self.rod(side,.48,z+.04,side,.48,z+.85,.018,'Metal','Entrances');self.rod(side,depth-.06,.04,side,depth-.06,.78,.018,'Metal','Entrances');self.rod(side,.48,z+.85,side,depth-.06,.78,.022,'Metal','Entrances')
  street=self.p(s,depth,0); base=self.p(s,0,z);self.model.entrances.append({'edge':self.i,'s':s,'kind':'commercial' if commercial else 'residential','toeWorld':[street[0]+self.model.pivot[0],.075,-street[1]+self.model.pivot[1]],'thresholdWorld':[base[0]+self.model.pivot[0],base[2],-base[1]+self.model.pivot[1]],'width':wide})
  if not commercial:self.box(a-.29,a-.13,.01,.04,z+1.16,z+1.34,'MetalLight','Entrances')
 def sign(self,a,b,c,d,key,depth=.31):
  self.box(a,b,depth-.06,depth,c,d,'StoreWhite','Signage')
  # Source polygon order is world CCW, s increases left-to-right in Unity.
  self.quad(a,b,c,d,depth+.003,key,'Signage',[(0,0),(1,0),(1,1),(0,1)])
 def AC(self,s,z):
  self.box(s-.38,s+.38,.025,.32,z,z+.43,'FixtureWhite','Fixtures');self.box(s-.32,s+.32,.322,.338,z+.075,z+.35,'VentDark','Fixtures')
  for v in range(4):self.box(s-.31,s+.31,.339,.36,z+.092+v*.061,z+.111+v*.061,'MetalLight','Fixtures')
  for ss in (s-.27,s+.27):self.rod(ss,0,z-.1,ss,.30,z,.020,'MetalDark','Fixtures',6)
 def seam(self,z,mat='Seam'):
  self.quad(.02,self.L-.02,z-.008,z+.008,.002,mat,'Trim')

class Model:
 def __init__(self,source,name,H):
  self.source=source;self.name=name;self.H=H;self.pivot=(source['pivot']['x'],source['pivot']['z']); self.poly=[(v['x'],-v['y']) for v in source['rings'][0]['vertices']];self.batches={};self.entrances=[];self.rand=random.Random(int(source['id'])%100000)
  self.edges=[Edge(self,i) for i in range(len(self.poly))]
 def batch(self,g):return self.batches.setdefault(g,Batch())
 def roof(self,z=None,parapet=.35,toptrim='Concrete',wall='Roughcast',vents=5):
  H=self.H if z is None else z;tri=self.source['roof'];B=self.batch('Roof')
  for i in range(0,len(tri),3):
   t=[(p['x'],-p['y'],H) for p in tri[i:i+3]];B.add(t,'Roof',normal=(0,0,1))
  for e in self.edges:
   e.box(.0,e.L,-.19,.075,H-.12,H+parapet,wall,'Roof');e.box(.0,e.L,-.24,.115,H+parapet,H+parapet+.055,toptrim,'Roof')
  # Vent cores placed 2.8 m inside long façade, avoid corners and visual mass outside footprint.
  for i,e in enumerate(self.edges):
   if e.L<14:continue
   n=max(1,round(e.L/(18 if vents>3 else 32)))
   for k in range(n):
    s=(k+.5)*e.L/n;d=-2.2 if self.name!='Shakhterov81V' else -1.7
    e.box(s-.50,s+.50,d-.44,d+.44,H,H+.64,'PaleBrick','Roof');e.box(s-.57,s+.57,d-.5,d+.5,H+.64,H+.73,'Concrete','Roof'); e.box(s-.33,s+.33,d-.47,d-.45,H+.39,H+.53,'VentDark','Roof')
 def solid_collision(self):
  C=self.batch('Collision');H=self.H
  for e in self.edges:
   C.add([e.p(0,0,-.08),e.p(e.L,0,-.08),e.p(e.L,0,H),e.p(0,0,H)],'Collision',normal=e.out)
  Q=self.source['roof']
  for i in range(0,len(Q),3):
   p=[(v['x'],-v['y'],H) for v in Q[i:i+3]];C.add(p,'Collision',normal=(0,0,1));C.add([(x,y,-.08) for x,y,z in p],'Collision',normal=(0,0,-1))
 def finish(self):
  col=bpy.data.collections.new(self.name+' · editable geometry');bpy.context.scene.collection.children.link(col)
  objs=[]
  for k,b in self.batches.items():
   o=b.object(self.name+'_'+k,col)
   if o:
    if k=='Collision':o.hide_render=True;o.display_type='WIRE';o['purpose']='Simplified physical envelope. Disable renderer in Unity prefab; MeshCollider only.'
    objs.append(o)
  return objs
