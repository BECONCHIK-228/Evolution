import bpy,math,random,json
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1];O=D/'output';tiles=json.load(open(D/'source/flower-tiles.json'));P=json.load(open(D/'source/flower-placements.json'));r=random.Random(5733)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete();bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('Emerald19Flowers_Atlas');mat.use_nodes=True;nt=mat.node_tree;im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(O/'Emerald19Flowers.png'));im.image.pack();nt.links.new(im.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color']);nt.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.82
class Mesh:
 def __init__(s):s.v=[];s.f=[];s.u=[]
 def face(s,p,k,uv=None):
  i=tiles[k]
  if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)] if len(p)==4 else [(0,0),(1,0),(.5,1)]
  s.f.append(tuple(range(len(s.v),len(s.v)+len(p))));s.v.extend([(a,-b,c) for a,b,c in p]);s.f[-1]=s.f[-1][::-1];s.u.append([((i%4+.018+.964*x)/4,1-(i//4+1-.018-.964*y)/4) for x,y in uv][::-1])
 def make(s,name):
  me=bpy.data.meshes.new(name);me.from_pydata(s.v,[],s.f);me.update();me.materials.append(mat);uv=me.uv_layers.new(name='Atlas_mips')
  for p,coords in zip(me.polygons,s.u):
   for k,x in zip(p.loop_indices,coords):uv.data[k].uv=x
  ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);me.calc_loop_triangles();print(name,len(me.loop_triangles));return ob
def blossom(m,x,y,h,c,rad,angle):
 # Low-relief robust 3D geometry, every flower head shares a texture.
 stem=.015;bot=.105
 for a in range(3):
  b=math.tau*a/3+angle;k=math.tau*(a+1)/3+angle
  m.face([(x+stem*math.cos(b),y+stem*math.sin(b),bot),(x+stem*math.cos(k),y+stem*math.sin(k),bot),(x+stem*math.cos(k),y+stem*math.sin(k),h-.025),(x+stem*math.cos(b),y+stem*math.sin(b),h-.025)],'stem')
 for j in range(3):
  a=angle+j*math.tau/3;dr=r.uniform(.09,.16);z=bot+.04+j*.028;tip=(x+dr*math.cos(a),y+dr*math.sin(a),z+.035)
  left=(x+dr*.45*math.cos(a)-.04*math.sin(a),y+dr*.45*math.sin(a)+.04*math.cos(a),z+.028)
  right=(x+dr*.45*math.cos(a)+.04*math.sin(a),y+dr*.45*math.sin(a)-.04*math.cos(a),z+.028)
  base=(x,y,z);m.face([base,right,tip,left],r.choice(['leaf','leafPale']))
 for j in range(5):
  a=angle+j*math.tau/5;ca,sa=math.cos(a),math.sin(a);T=(x+rad*ca,y+rad*sa,h+.02)
  L=(x+rad*.62*ca-rad*.29*sa,y+rad*.62*sa+rad*.29*ca,h+.008);R=(x+rad*.62*ca+rad*.29*sa,y+rad*.62*sa-rad*.29*ca,h+.008);base=(x,y,h)
  m.face([base,R,T,L],c)
 for j in range(6):
  a=math.tau*j/6;b=math.tau*(j+1)/6;m.face([(x,y,h+.011),(x+rad*.19*math.cos(a),y+rad*.19*math.sin(a),h+.009),(x+rad*.19*math.cos(b),y+rad*.19*math.sin(b),h+.009)],'centers')
def build(near):
 m=Mesh()
 # Low, rounded flowerbed with orange perimeter and violet/white centre as on public summer photo. Not a route element.
 rx,ry=P[0]['sizeM'][0]/2,P[0]['sizeM'][1]/2;n=40 if near else 18;top=.09
 for j in range(n):
  a,b=math.tau*j/n,math.tau*(j+1)/n;x,y=rx*math.cos(a),ry*math.sin(a);xx,yy=rx*math.cos(b),ry*math.sin(b)
  # shallow natural soil bed, no rigid obstacle or duplicate grass/road coverage.
  m.face([(0,0,top),(x,y,top),(xx,yy,top)],'soil' if near else 'flowerCarpet')
 if near:
  for j in range(315):
   a=r.random()*math.tau;rho=math.sqrt(r.random())*.96;x=rx*rho*math.cos(a);y=ry*rho*math.sin(a);h=r.uniform(.19,.35);c='orange' if rho>.76 else (r.choices(['violet','white','pink'],[.60,.31,.09])[0]);blossom(m,x,y,h,c,r.uniform(.055,.105),r.random()*math.tau)
 else:
  # Raised textured foliage silhouette and 30 discrete flower groups preserve hue from afar.
  for j in range(n):
   a,b=math.tau*j/n,math.tau*(j+1)/n;x,y=rx*math.cos(a)*.95,ry*math.sin(a)*.95;xx,yy=rx*math.cos(b)*.95,ry*math.sin(b)*.95;m.face([(0,0,.24),(x,y,.15),(xx,yy,.15)],'flowerCarpet')
 return m.make('Emerald19FlowerBed_'+('LOD0' if near else 'LOD1'))
a=build(True);b=build(False);bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.fbx(filepath=str(O/'Emerald19FlowerBed.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
b.hide_set(True);b.hide_render=True;bpy.ops.wm.save_as_mainfile(filepath=str(O/'Emerald19FlowerBed.blend'))
