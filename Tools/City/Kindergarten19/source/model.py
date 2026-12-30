"""Public visual façade rebuild of KMC building ID 326932763648. Existing collision mesh is retained."""
import bpy,math,json,random
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1];O=D/'output';src=D/'source';idx=json.loads((src/'tiles.json').read_text());g=json.loads((src/'reference-shapes.json').read_text());rings=g['rings'][0];ID='House_326932763648'
raw=json.loads((src/'preserved-collision.json').read_text());v0=raw['v'];f0=raw['f']
for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('Emerald19_Atlas');mat.use_nodes=True;nt=mat.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(O/'Emerald19Facade.png'));tex.image.pack();nt.links.new(tex.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color']);nt.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.79
class Mesh:
 def __init__(s):s.v=[];s.f=[];s.uv=[];s.map={}
 def face(s,p,k,uv=None):
  p=[(x,-y,z) for x,y,z in p]
  if len({tuple(round(q,6) for q in v) for v in p})<3:return
  if (Vector(p[1])-Vector(p[0])).cross(Vector(p[2])-Vector(p[0])).length<1e-8:return
  if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)] if len(p)==4 else [(0,0),(1,0),(.5,1)] if len(p)==3 else [(0.5+.47*math.cos(2*math.pi*j/len(p)),.5+.47*math.sin(2*math.pi*j/len(p))) for j in range(len(p))]
  i=idx[k];a=[]
  for t in p:
   key=tuple(round(q,5) for q in t)
   if key not in s.map:s.map[key]=len(s.v);s.v.append(t)
   a.append(s.map[key])
  s.f.append(tuple(reversed(a)));s.uv.append(list(reversed([((i%8+.012+.976*u)/8,1-(i//8+1-.012-.976*w)/8) for u,w in uv])))
 def make(s,name):
  me=bpy.data.meshes.new(name);me.from_pydata(s.v,[],s.f);me.update();me.materials.append(mat)
  uv=me.uv_layers.new(name='Atlas_mips')
  for poly,coords in zip(me.polygons,s.uv):
   for j,xy in zip(poly.loop_indices,coords):uv.data[j].uv=xy
  o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.calc_loop_triangles();return o
class Edge:
 def __init__(s,a,b):s.x,s.y=a;s.l=math.dist(a,b);s.tx,s.ty=(b[0]-a[0])/s.l,(b[1]-a[1])/s.l
 def p(s,u,d,h):return (s.x+u*s.tx+d*s.ty,s.y+u*s.ty-d*s.tx,h)
 def wall(s,m,a,b,d,bot,top,k):
  if b-a>.0001 and top-bot>.0001:m.face([s.p(a,d,bot),s.p(b,d,bot),s.p(b,d,top),s.p(a,d,top)],k)
 def quad(s,m,points,k):m.face([s.p(*v) for v in points],k)
 def cube(s,m,a,b,d,e,h,z,k):
  if b<=a or e<=d or z<=h:return
  p=[s.p(u,x,y) for y in (h,z) for x in (d,e) for u in (a,b)]
  for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:m.face([p[i] for i in f],k)
def window(m,e,u,width,z,h,near,style='wide'):
 l,r=u-width/2,u+width/2
 if not near:
  e.wall(m,l-.07,r+.07,.018,z-.07,z+h+.07,'wideWindow' if width>3.1 else 'smallWindow');return
 # Closed external glazing, realistic sill, rubber seal and aluminium framing. No interior.
 e.cube(m,l-.09,r+.09,.009,.062,z-.09,z+h+.08,'shadow');e.wall(m,l+.01,r-.01,.065,z,z+h,'blindglass' if int(u*7)%4==0 else 'skyglass')
 for a,b in [(l-.017,l+.070),(r-.070,r+.017)]:e.cube(m,a,b,.065,.132,z,z+h,'white')
 for a,b in [(z-.015,z+.078),(z+h-.065,z+h+.018)]:e.cube(m,l,r,.065,.13,a,b,'white')
 count=4 if width>=3.55 else 2 if width>1.3 else 1
 for n in range(1,count):e.cube(m,l+width*n/count-.031,l+width*n/count+.031,.065,.13,z,z+h,'white')
 # Transom of the tall pair as seen on public photographs.
 if h>1.2:e.cube(m,l,r,.067,.12,z+h*.66-.027,z+h*.66+.027,'white')
 e.cube(m,l-.12,r+.12,-.005,.19,z-.10,z-.045,'white')
def doorfront(m,e,u,near,col):
 # Visual-only enclosed vestibule colour mass; underlying current collision is not altered.
 w=2.86;l=u-w/2;r=u+w/2
 if near:
  e.cube(m,l-.11,r+.11,0,.26,.08,2.52,'white');e.wall(m,l+.11,r-.11,.273,.24,2.43,'blindglass')
  for x in (l+.10,u-.66,u-.035,u+.035,u+.66,r-.10):e.cube(m,x-.033,x+.033,.275,.326,.24,2.44,'white')
  e.cube(m,l+.03,r-.03,.27,.325,1.81,1.865,'white')
  e.cube(m,l-.12,r+.12,.02,.30,.05,.13,'concrete')
 else:e.wall(m,l,r,.018,.1,2.5,'tallWindow')
 # Photo-supported cream canopy with metal trim: moderate pitch and shallow projection.
 w=5.1;ll=u-w/2;rr=u+w/2;dd=1.30
 e.quad(m,[(ll,.02,2.75),(rr,.02,2.75),(rr,dd,2.75),(ll,dd,2.75)],'ivory')
 e.quad(m,[(ll,.02,2.78),(u,.02,3.04),(u,dd,3.04),(ll,dd,2.78)],'metal')
 e.quad(m,[(u,.02,3.04),(rr,.02,2.78),(rr,dd,2.78),(u,dd,3.04)],'metal')
 e.quad(m,[(ll,dd,2.75),(rr,dd,2.75),(u,dd,3.04)],'cream')
 if near:
  for x in (ll+.32,rr-.32):e.cube(m,x-.10,x+.10,dd-.14,dd+.018,.12,2.74,col)
def circle(m,e,c,d,z,r,k,N):
 # Build away from a facade not a hole; original collider remains intact.
 p0=e.p(c,d,z)
 for i in range(N):
  a=math.tau*i/N;b=math.tau*(i+1)/N;m.face([e.p(c+r*math.cos(a),d,z+r*math.sin(a)),e.p(c+r*math.cos(b),d,z+r*math.sin(b)),p0],k)
def gable(m,e,c,col,which,near):
 L=e.l;w=L*.24;left=c-w/2;right=c+w/2;top=7.01
 # Full-height cream central projection, actual peaked roof trim and two horizontal bands.
 e.wall(m,left,right,.027,.57,top,'cream');e.quad(m,[(left,.027,top),(right,.027,top),(c,.027,top+.63)],'cream')
 # Continue gable roof cap into wall, not a huge artificial roof.
 for a,b in ((left,c),(c,right)):
  ha=top+(.63 if a==c else 0);hb=top+(.63 if b==c else 0)
  e.quad(m,[(a,.11,ha+.035),(b,.11,hb+.035),(b,-.75,top+.10),(a,-.75,top+.10)],'white')
 # Cream wide painted stripe runs over coloured masses and steps down beside windows.
 for a,b in [(.42,left),(right,L-.42)]:e.wall(m,a,b,.019,5.63,6.03,'cream')
 for a,b in [(left-1.10,left),(right,right+1.10)]:e.wall(m,a,b,.022,2.18,5.83,'cream')
 if which=='orange':
  sz=1.50;z=6.16;e.wall(m,c-sz/2,c+sz/2,.045,z-.75,z+.75,'emblem')
  if near:e.wall(m,c-.40,c+.40,.042,4.24,4.58,'orangeDark')
 else:
  z=6.31;circle(m,e,c,.045,z,.48,'white',28 if near else 18);circle(m,e,c,.061,z,.419,'darkglass',24 if near else 16)
  e.wall(m,c-.025,c+.025,.081,z-.417,z+.417,'white');e.wall(m,c-.417,c+.417,.081,z-.025,z+.025,'white')
 for u in [L*.20,L*.80]:
  width=e.l*.205
  for bot in [1.01,3.78]:window(m,e,u,width,bot,1.37,near)
 for bot in ([3.53] if which=='orange' else [3.34,4.68]):window(m,e,c,1.76 if which=='orange' else 1.65,bot,.80,near)
 for u in (left-.65,right+.65):
  for bot in (1.0,3.86):
   # narrower intermediate windows in cream band
   window(m,e,u,1.11,bot,1.31,near)
 doorfront(m,e,c,near,col)
 # Simple small facade lights / roof ventilation accents, not security hardware.
 if near:
  for u in (c-w*.83,c+w*.83):
   e.cube(m,u-.11,u+.11,.02,.31,5.41,5.55,'metal');e.wall(m,u-.16,u+.16,.017,6.34,6.63,'shadow')
colors=['yellow','salmon','salmon','salmon','blue','blue','blue','green','blue','purple','purple','yellow']
def generate(near):
 m=Mesh();H=7.01
 for i in range(0,len(g['roof']),3):
  poly=[tuple(v) for v in g['roof'][i:i+3]];area=sum(a*d-c*b for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]));
  if area<0:poly.reverse()
  m.face([(*p,H-.12) for p in poly],'roof')
 for j,(aa,bb) in enumerate(zip(rings,rings[1:]+rings[:1])):
  e=Edge(aa,bb);color=colors[j];L=e.l
  e.wall(m,0,L,0,-.045,.56,'base')
  n=max(1,int(round(L/4.5))) if near else 1
  for k in range(n):
   a,b=L*k/n,L*(k+1)/n;e.wall(m,a,b,0,.56,H,color)
  e.cube(m,.0,L,-.028,.105,H-.065,H+.065,'white')
  if j in (2,8):
   gable(m,e,L/2,color,'orange' if j==2 else 'blue',near);continue
  # The long wings retain pale stripes and big paired windows; unknown decoration kept modest.
  e.wall(m,.04,L-.04,.019,5.64,6.05,'cream')
  count=max(1,int(round(L/5.15)))
  for k in range(count):
   c=L*(k+.5)/count
   for z in [1.01,3.78]:window(m,e,c,min(L/count*.66,3.35),z,1.36,near)
  if near:
   # Minimal visible downpipes; no doors or security details added.
   for c in (.22,L-.22):e.cube(m,c-.033,c+.033,.02,.10,.53,H-.07,'metal')
 # Retain exact old low collision silhouette via independently selected existing collision mesh; visuals only above.
 return m
near=generate(True).make(ID+'_LOD0');far=generate(False).make(ID+'_LOD1')
me=bpy.data.meshes.new(ID+'_Collision');me.from_pydata(v0,[],f0);me.update();me.materials.append(mat)
co=bpy.data.objects.new(ID+'_Collision',me);bpy.context.scene.collection.objects.link(co)
for o in (near,far,co):
 o.data.name=o.name
 o.data.calc_loop_triangles()
 print(o.name,len(o.data.loop_triangles))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=str(O/(ID+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
for o in (far,co):o.hide_set(True);o.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=str(O/(ID+'.blend')))
