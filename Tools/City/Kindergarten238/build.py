from pathlib import Path
import math,json,sys,bpy,hashlib
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
P=Path(__file__).parent.parent;S=P/'source';O=P/'deliver/Game/Assets/City/Buildings/Middle12';A=P/'deliver/Art/Blender/Microdistrict1213/middle'
UV=json.loads((S/'atlas.json').read_text());h=json.loads((S/'footprint.json').read_text())
def uv(k,u,v):
 x,y,w,ht=UV[k if k in UV else 'concrete'];m=7 if w==256 else 3
 return ((x+m+u*(w-2*m))/2048,1-(y+m+(1-v)*(ht-2*m))/2048)
exec((S/'primitives.py').read_text())
def quad(e,b,s0,s1,z0,z1,d,key,tile=False):
 if not tile or b.lod==1:e.quad(b,s0,s1,z0,z1,d,key);return
 n=max(1,math.ceil((s1-s0)/3.6));m=max(1,math.ceil((z1-z0)/3.2))
 for i in range(n):
  for j in range(m):e.quad(b,s0+(s1-s0)*i/n,s0+(s1-s0)*(i+1)/n,z0+(z1-z0)*j/m,z0+(z1-z0)*(j+1)/m,d,key)
def beam(b,a,z,key,r=.022,seg=4):
 a=Vector(a);c=Vector(z);v=c-a
 if v.length<1.e-6:return
 t=v.normalized().cross(Vector((0,0,1)))
 if t.length<.05:t=Vector((1,0,0))
 t.normalize();u=t.cross(v.normalized())
 rr=[r*(math.cos(math.tau*i/seg)*t+math.sin(math.tau*i/seg)*u)for i in range(seg)]
 for i in range(seg):
  j=(i+1)%seg;b.face([a+rr[i],a+rr[j],c+rr[j],c+rr[i]],key,(rr[i]+rr[j])*.5)
def win(e,b,s,w,z0,z1,doors=False,cols=None,brow=False):
 a=s-w/2;z=s+w/2; kk='glass'
 if cols is None:cols=max(1,round(w/.88))
 if b.lod==1 or e is not FRONT:
  e.quad(b,a-.025,z+.025,z0-.025,z1+.025,.05,'shadow');e.quad(b,a,z,z0,z1,.060,'win4' if cols>=3 else 'win2')
  if b.lod==0:e.box(b,a-.065,z+.065,.02,.145,z0-.07,z0-.015,'coping')
  return
 # A dark reveal around the white frame and physically thin sill.
 e.box(b,a-.037,z+.035,.012,.045,z0-.04,z1+.045,'shadow')
 e.quad(b,a+.045,z-.045,z0+.045,z1-.045,.062,kk)
 if cols is None:cols=max(1,round(w/.88))
 if b.lod==0:
  for ss in [a+.026,z-.026]+[a+w*i/cols for i in range(1,cols)]:e.box(b,ss-.033,ss+.033,.055,.103,z0,z1,'frame')
  for hh in [z0+.028,z1-.027,z0+(z1-z0)*.62]:e.box(b,a,z,.055,.103,hh-.024,hh+.024,'frame')
  e.box(b,a-.08,z+.08,.02,.16,z0-.065,z0-.013,'coping')
  if doors:
   for ss in (s-.075,s+.075):e.box(b,ss-.014,ss+.014,.102,.164,z0+.75,z0+1.12,'coping')
 else:
  e.quad(b,a,z,z0,z1,.079,'win4' if cols>=3 else 'win2')
 if brow:e.box(b,a-.065,z+.065,.005,.11,z1+.055,z1+.11,'brown')
def polyroof(b,r,H):
 # unchanged building footprint; closed roof plate. No interior layout.
 if b.lod==2:prism(b,r,H,0,'concrete',True)
 else:prism(b,r,H,0,'roof',False)
def slab(b,c,e,s,w,d0,d1,hi):
 e.box(b,s-w/2,s+w/2,d0,d1,0,hi,'concrete')
 if c:e.box(c,s-w/2,s+w/2,d0,d1,0,hi,'concrete')
def rail(e,b,s,d,lo,hi):beam(b,e.p(s,d,lo),e.p(s,d,hi),'steel',.022,4)
def ramp(b,c,e,s0,s1,d0,d1,H):
 for tgt in [b,c]:
  if tgt is None:continue
  pts=[e.p(s,d,h)for s,d,h in [(s0,d0,0),(s0,d1,0),(s0,d0,H),(s0,d1,H),(s1,d0,0),(s1,d1,0)]]
  m=sum((Vector(p)for p in pts),Vector())/6
  for f in [(0,1,3,2),(4,5,1,0),(2,3,5,4),(0,2,4),(1,5,3)]:
   pp=[pts[i]for i in f];tgt.face(pp,'concrete',sum((Vector(p)for p in pp),Vector())/len(pp)-m)
 if b.lod==0:
  for d in [d1-.045]:
   for i in range(5):u=i/4;rail(e,b,s0+(s1-s0)*u,d,H*(1-u),H*(1-u)+.87)
   for y in (.45,.83):beam(b,e.p(s0,d,H+y),e.p(s1,d,y),'steel')
def color_glyph(b,e,s,ch,width,height,z,d,k):
 f=bpy.data.curves.new('Letter','FONT');f.font=FONT;f.body=ch;f.align_x='CENTER';f.align_y='CENTER';f.size=1;f.extrude=.036;f.bevel_depth=0;f.bevel_resolution=0;f.resolution_u=2;ob=bpy.data.objects.new('Letter',f);bpy.context.scene.collection.objects.link(ob)
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=bpy.data.meshes.new_from_object(ev);m.calc_loop_triangles()
 XX=[v.co.x for v in m.vertices];YY=[v.co.y for v in m.vertices];xx=(min(XX)+max(XX))/2;yy=(min(YY)+max(YY))/2;sx=width/max(max(XX)-min(XX),.01);sy=height/max(max(YY)-min(YY),.01)
 for p in m.polygons:
  co=[m.vertices[i].co for i in p.vertices];pt=[e.p(s+(v.x-xx)*sx,d+v.z,z+(v.y-yy)*sy)for v in co];nn=Vector((e.t.x*p.normal.x+e.n.x*p.normal.z,e.t.y*p.normal.x+e.n.y*p.normal.z,p.normal.y));b.face(pt,k,nn)
 bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(m);bpy.data.curves.remove(f)
def sign(e,b,s):
 # Actual word order is encoded left→right in mirrored imported building workflow; no screenshot used as texture.
 centers=[s-4.45,s+4.46];labels=['ПЛАНЕТА','ДЕТСТВА'];pal=[['blue','green','yellow','purple','sky','green','yellow'],['green','sky','purple','blue','pink','blue','green']]
 for i,(center,word) in enumerate(zip(centers,labels)):
  if b.lod==0:
   for j,ch in enumerate(word):color_glyph(b,e,center+(j-3)*.65,ch,.51,.55,6.49,.128,pal[i][j])
  else:e.quad(b,center-2.23,center+2.23,6.19,6.81,.08,['left','right'][i])
 # Physical sky-blue ring with two crossing ovals and radial decorative celestial figures, as in facade photos.
 zc=7.20;levels=30 if b.lod==0 else 12
 def ellipse(rx,ry,a,zc,depth,stroke):
  cs=math.cos(a);sn=math.sin(a);pts=[e.p(s+math.cos(math.tau*j/levels)*rx*cs-math.sin(math.tau*j/levels)*ry*sn,depth,zc+math.cos(math.tau*j/levels)*rx*sn+math.sin(math.tau*j/levels)*ry*cs)for j in range(levels)]
  for i,q in enumerate(pts):beam(b,q,pts[(i+1)%levels],'blue',stroke,6 if b.lod==0 else 4)
 ellipse(.72,.60,.05,zc,.16,.075);ellipse(.77,.28,-.35,zc+.06,.23,.055);ellipse(.62,.27,-.28,zc-.22,.19,.052)
 for i,(dx,dh,k) in enumerate([(-.94,.37,'yellow'),(.91,.42,'yellow'),(-.93,-.35,'yellow'),(.93,-.35,'green'),(0,.82,'blue'),(.0,-.82,'sky')]):
  a=s+dx;z=zc+dh;r=.16;pts=[e.p(a+math.cos(math.tau*j/10+math.pi/2)*r*(1 if j%2==0 else .44),.17,z+math.sin(math.tau*j/10+math.pi/2)*r*(1 if j%2==0 else .44))for j in range(10)];cen=e.p(a,.19,z)
  for j,q in enumerate(pts):b.face([cen,q,pts[(j+1)%10]],k,e.out)
  if b.lod==0:
   for j,q in enumerate(pts):
    w=pts[(j+1)%10];b.face([q,w,e.p(a+(math.cos(math.tau*(j+1)/10+math.pi/2)*r*(1 if (j+1)%2==0 else .44)),.095,z+math.sin(math.tau*(j+1)/10+math.pi/2)*r*(1 if (j+1)%2==0 else .44)),e.p(a+math.cos(math.tau*j/10+math.pi/2)*r*(1 if j%2==0 else .44),.095,z+math.sin(math.tau*j/10+math.pi/2)*r*(1 if j%2==0 else .44))],k)
def front(e,b,c):
 L=e.L;s=L*.5;H=7.18
 # Image proportions: cream wings, salmon centre and straight 0.42 m belt, small attic vents.
 quad(e,b,0,L,.52,H,.018,'cream',True);quad(e,b,s-3.1,s+3.1,.52,H,.031,'salmon',True)
 quad(e,b,0,L,6.29,6.67,.037,'salmon',True)
 e.box(b,0,s-4.25,-.11,.055,H,H+.10,'coping');e.box(b,s+4.25,L,-.11,.055,H,H+.10,'coping')
 # Raised roof parapet at the centre, a physically connected silhouette.
 for a,z0,z in [(s-4.25,H,s),(s,H+.60,s+4.25)]:
  z1=H+.60 if a<s else H
  b.face([e.p(a,.04,H-.05),e.p(z,.04,H-.05),e.p(z,.04,z1),e.p(a,.04,z0)],'salmon',e.out)
  b.face([e.p(a,.04,z0+.035),e.p(z,.04,z1+.035),e.p(z,-.18,z1+.035),e.p(a,-.18,z0+.035)],'coping',(0,0,1))
  b.face([e.p(a,-.18,H-.04),e.p(z,-.18,H-.04),e.p(z,-.18,z1),e.p(a,-.18,z0)],'salmon',tuple(-v for v in e.out))
 # two groups of wide windows on left and right; white mullions, slate sills.
 for p in (-1,1):
  win(e,b,s+p*(L*.299),3.15,.88,2.52,cols=4,brow=True)
  win(e,b,s+p*(L*.299),3.15,3.98,5.55,cols=4,brow=True)
  win(e,b,s+p*2.50,1.08,.90,2.49,cols=1,brow=True)
  win(e,b,s+p*2.64,1.41,4.0,5.62,cols=2,brow=True)
  e.quad(b,s+p*5.85-.15,s+p*5.85+.15,6.77,7.07,.043,'vent')
 win(e,b,s,1.61,4.95,5.88,cols=2,brow=True)
 win(e,b,s,1.45,3.64,4.29,cols=2)
 # Front-facing low decorative roof layered in red, no security equipment. Tile steps and symbolic entrance.
 w=3.35;D=2.1;H0=.45;e.box(b,s-w*.55,s-1.12,.025,.18,H0,2.9,'orange');e.box(b,s+1.12,s+w*.55,.025,.18,H0,2.9,'orange');e.box(b,s-1.12,s+1.12,.025,.18,2.64,2.9,'orange');win(e,b,s,2.22,.47,2.63,True,cols=3)
 slab(b,c,e,s,w,.02,1.64,.45)
 for j in range(3):slab(b,c,e,s,w,1.64+j*.30,1.64+(j+1)*.30,.45-j*.15)
 # The portal itself has wide, shallow wing ledges and an actual gabled red canopy.
 e.box(b,s-4.0,s+4.0,-.10,.96,2.84,3.02,'canopy')
 e.box(b,s-1.72,s+1.72,-.03,D,2.84,3.00,'red2')
 for a,dd,h0,h1 in [(s-1.84,s,3.02,3.34),(s,s+1.84,3.34,3.02)]:
  b.face([e.p(a,-.06,h0),e.p(dd,-.06,h1),e.p(dd,D+.05,h1),e.p(a,D+.05,h0)],'canopy',(0,0,1))
  b.face([e.p(a,D+.05,2.91),e.p(dd,D+.05,2.91),e.p(dd,D+.05,h1),e.p(a,D+.05,h0)],'canopy',e.out)
  beam(b,e.p(a,D+.066,h0+.015),e.p(dd,D+.066,h1+.015),'red2',.035)
 for x in (s-1.52,s+1.52):e.box(b,x-.075,x+.075,D-.30,D-.15,.42,2.87,'orange')
 if b.lod==0:
  for p in (-1,1):
   x=s+p*(1.60);beam(b,e.p(x,1.58,1.28),e.p(x,2.43,.93),'steel',.027)
   for i in range(3):rail(e,b,x,1.5+i*.44,.45-(i*.15),1.28-(i*.15))
 if c:e.box(c,s-1.86,s+1.86,.02,D,2.90,3.28,'concrete')
 sign(e,b,s)
def body(b,c):
 global FRONT
 r=h['rings'][0];es=[Edge(a,r[(i+1)%len(r)])for i,a in enumerate(r)];FRONT=es[4];H=7.18
 # The foot outline is the project's native building contour, no internal yard layout.
 polyroof(b,r,H)
 if c:
  polyroof(c,r,H)
 for i,e in enumerate(es):
  L=e.L;quad(e,b,0,L,0,.52,0,'brown',True);e.box(b,0,L,-.02,.08,.51,.58,'coping')
  if i==4:
   front(e,b,c);continue
  quad(e,b,0,L,.56,H,0,'cream',True)
  for aa,zz in ((0,.84),(L-.84,L)):quad(e,b,aa,zz,.56,H,.014,'sidePeach',True)
  quad(e,b,0,L,6.29,6.67,.025,'salmon',True)
  kw=max(2,round(L/3.5));step=L/kw
  for j in range(kw):
   s=(j+.5)*step
   for z0,z1 in ((1.02,2.51),(4.07,5.63)):
    win(e,b,s,min(2.12,step*.68),z0,z1,cols=2,brow=(i%2==0 and z0>3))
  e.box(b,0,L,-.13,.052,H,H+.10,'coping')
  if b.lod==0:
   for x in (.12,L-.14):e.box(b,x-.027,x+.027,.09,.16,.63,6.95,'brown')
 # Simple roof mass. Low generic vents, not exact equipment or service positions.
 e=es[4];s=e.L*.5
 for t in (s-4.5,s+4.5):
  e.box(b,t-.35,t+.35,-4.2,-3.45,H,H+.44,'roof')
  e.box(b,t-.40,t+.40,-4.26,-3.40,H+.43,H+.53,'coping')
 return es
bpy.ops.wm.read_factory_settings(use_empty=True);FONT=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
mat=bpy.data.materials.new('Kindergarten238_Facades');mat.use_nodes=True;nt=mat.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(O/'Kindergarten238_Facades.png'));tex.image.pack();nt.links.new(tex.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color']);nt.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.82
col=Batch(2);objects=[];counts={}
for i in (0,1):
 b=Batch(i);es=body(b,col if i==0 else None);obj=b.object('LOD'+str(i),mat);objects.append(obj);counts[obj.name]=sum(len(p.vertices)-2 for p in obj.data.polygons)
obj=col.object('COL_Shell',mat);objects.append(obj);counts[obj.name]=sum(len(p.vertices)-2 for p in obj.data.polygons)
for o in objects:o.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
name='Shakhterov72V'
# Live prefab previously used identity child transform; retain baked -Z/Y export from prior pipeline.
bpy.ops.export_scene.fbx(filepath=str(O/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,path_mode='STRIP',embed_textures=False)
for o in objects[1:]:o.hide_set(True);o.hide_render=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(A/(name+'.blend')),compress=True)
(P/'generation.json').write_text(json.dumps({'id':'558412131328','key':name,'counts':counts,'nativeRingPreserved':True,'frontVisualReference':'public exterior, original styles','usesSingleMaterial':True,'publicDecorOnly':True},ensure_ascii=False,indent=2));print('COUNTS',counts)
