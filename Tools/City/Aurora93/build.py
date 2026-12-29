"""Aurora estate 93/93A/93D. Model based on unchanged raw KMC rings; accurate shared texture + two explicit LODs, separate simple solid collider mesh.
Source native X,Z -> Blender X,-Z; CityChunk's mirrored FBX placement follows existing House tooling.
"""
import bpy, json, math,random,os
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parents[3];TOOL=Path(__file__).parent; AS=ROOT/'Game/Assets/City/Buildings/Aurora93'; GEN=ROOT/'generated'; GEN.mkdir(exist_ok=True)
KEYS=['panel','brick','brick_dark','brick_light','concrete','gray','ivory','metal','glass','glass2','glass3','roof','roof_light','black','brown','yellow','dark_red','alum','step','papa','maria','flower','optika','vizus','house93','house93A','house93D','stairswin','win','win2','balcony','green','door','shop_glass']
idx={k:i for i,k in enumerate(KEYS)}
RECTS={'maria':(0,1280,1024,256),'flower':(1024,1280,1024,256),'papa':(0,1536,1024,256),'optika':(1024,1536,1024,256),'vizus':(0,1792,1024,128),'house93':(1024,1792,256,256),'house93A':(1280,1792,256,256),'house93D':(1536,1792,256,256)}
def uv(k,u,v):
 if k in RECTS:
  x,y,w,h=RECTS[k];return ((x+10+u*(w-20))/2048,1-(y+10+(1-v)*(h-20))/2048)
 i=idx[k];return ((256*(i%8)+10+u*236)/2048,1-(256*(i//8)+10+(1-v)*236)/2048)
def setup():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for datablock in list(bpy.data.meshes):
  if datablock.users==0:bpy.data.meshes.remove(datablock)
 mat=bpy.data.materials.get('Aurora93_Atlas') or bpy.data.materials.new('Aurora93_Atlas');mat.use_nodes=True;nt=mat.node_tree; p=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None) or nt.nodes.new('ShaderNodeBsdfPrincipled'); out=next((x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'),None) or nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs['BSDF'],out.inputs['Surface']);p.inputs['Roughness'].default_value=.83
 im=bpy.data.images.load(str(AS/'Aurora93_Atlas.png'),check_existing=True);im.pack(); n=next((x for x in nt.nodes if x.type=='TEX_IMAGE'),None) or nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.links.new(n.outputs['Color'],p.inputs['Base Color']);return mat
class Batch:
 def __init__(self,lod): self.verts=[];self.faces=[];self.uvs=[]; self.lod=lod
 def face(self,ps,k,normal=None,us=None):
  ps=[Vector(p) for p in ps];n=(ps[1]-ps[0]).cross(ps[2]-ps[0]);
  if n.length<1e-8:return
  if us is None: us=[uv(k,*p) for p in ((0,0),(1,0),(1,1),(0,1))[:len(ps)]]
  if normal is not None and n.dot(Vector(normal))<0:ps.reverse();us=list(reversed(us))
  i=len(self.verts);self.verts+=ps;self.faces.append(tuple(range(i,i+len(ps))));self.uvs.append(us)
 def object(self,name,mat):
  m=bpy.data.meshes.new(name);m.from_pydata(self.verts,[],self.faces);m.update();m.materials.append(mat); u=m.uv_layers.new(name='UVMap')
  for p,coords in zip(m.polygons,self.uvs):
   for i,c in zip(p.loop_indices,coords):u.data[i].uv=c
  o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
class Edge:
 def __init__(self,a,b):
  self.a=Vector((a[0],-a[1]));self.b=Vector((b[0],-b[1]));self.L=(self.b-self.a).length;self.t=(self.b-self.a).normalized();self.n=Vector((-self.t.y,self.t.x));self.out=(self.n.x,self.n.y,0)
 def p(self,s,d,z):
  a=self.a+s*self.t+d*self.n;return (a.x,a.y,z)
 def world(self,s,d,pivot):
  a=self.p(s,d,0);return [round(a[0]+pivot[0],3),round(-a[1]+pivot[2],3)]
 def quad(self,b,s0,s1,z0,z1,d,k,tile=False):
  if s1-s0<.001 or z1-z0<.001:return
  if tile:
   n=max(1,math.ceil((s1-s0)/(2.3 if b.lod==0 else 7.0)));m=max(1,math.ceil((z1-z0)/(2.5 if b.lod==0 else 7.0)))
   for i in range(n):
    a=s0+(s1-s0)*i/n;c=s0+(s1-s0)*(i+1)/n
    for j in range(m):
     x=z0+(z1-z0)*j/m;y=z0+(z1-z0)*(j+1)/m;self.quad(b,a,c,x,y,d,k)
   return
  b.face([self.p(s0,d,z0),self.p(s1,d,z0),self.p(s1,d,z1),self.p(s0,d,z1)],k,self.out,None)
 def box(self,b,s0,s1,d0,d1,z0,z1,k):
  if min(s1-s0,d1-d0,z1-z0)<.0001:return
  ps=[self.p(s,d,h) for h in (z0,z1) for d in (d0,d1) for s in (s0,s1)]
  fs=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)];center=sum((Vector(x) for x in ps),Vector())/8
  for f in fs:
   q=[ps[i] for i in f];b.face(q,k,sum((Vector(x) for x in q),Vector())/4-center)
 def window(self,b,s,w,z,h,k,near):
  # Authored visible windows: same opening shape/placement at both LODs, detailed relief only near.
  self.quad(b,s,s+w,z,z+h,.022,k)
  if near:
   self.box(b,s-.04,s+w+.04,.025,.095,z-.08,z-.025,'concrete')
   # White perimeter frames are raised; use dark-backed textured pane behind.
   for a,c in ((s-.025,s+.035),(s+w-.035,s+w+.025)):
    self.box(b,a,c,.026,.076,z,z+h,'ivory')
   for a,c in ((z-.025,z+.035),(z+h-.035,z+h+.025)):
    self.box(b,s,s+w,.026,.076,a,c,'ivory')
 def balcony(self,b,s,w,z,near,style):
  # Visible glazed projecting loggia, with physical horizontal white beam and side jambs.
  dep=.90 if style=='93A' else .82
  self.box(b,s,s+w,.035,dep,z-.09,z+.12,'ivory' if style=='93A' else 'concrete');self.box(b,s,s+w,.035,dep,z+2.03,z+2.18,'ivory')
  self.quad(b,s,s+w,z+.12,z+2.03,dep,'balcony');
  self.box(b,s,s+.10,.035,dep,z+.12,z+2.03,'ivory');self.box(b,s+w-.1,s+w,.035,dep,z+.12,z+2.03,'ivory')
  if near:
   for i in range(1,3): self.box(b,s+w*i/3-.025,s+w*i/3+.025,dep-.06,dep+.025,z+.75,z+2.03,'ivory')
   self.box(b,s,s+w,dep-.055,dep+.018,z+.74,z+.80,'ivory')
 def stairs(self,b,c,s,w,depth,h,pivot,label,doors,near):
  count=max(1,round(h/.16));t=.30
  for j in range(count):
   self.box(b,s,s+w,depth+j*t,depth+(j+1)*t,0,h*(count-j)/count,'step')
  if near:
   for side in (s+.07,s+w-.07):
    for j in range(count+1):
     dz=depth+j*t;z=h*(count-j)/count
     self.box(b,side-.025,side+.025,dz-.025,dz+.025,z,z+1,'metal')
    b.face([self.p(side-.025,depth,h+1),self.p(side-.025,depth+count*t,1),self.p(side+.025,depth+count*t,1),self.p(side+.025,depth,h+1)],'metal',(0,0,1))
  if c is not None:
   # Stair collision is a single wedge prism; no visible collider geometry.
   ps=[self.p(x,d,z) for x in (s,s+w) for d,z in ((depth,0),(depth+count*t,0),(depth,h))]
   for f,n in [((0,1,2),(-self.t.x,-self.t.y,0)),((3,5,4),(self.t.x,self.t.y,0)),((0,3,4,1),(0,0,-1)),((0,2,5,3),(-self.n.x,-self.n.y,0)),((2,1,4,5),(0,0,1))]:c.face([ps[i] for i in f],'gray',n)
   doors.append({'kind':label,'foot':self.world(s+w/2,depth+count*t+.25,pivot),'front':self.world(s+w/2,depth,pivot),'width':round(w,2)})
def height(style,n):return (3.15 if style=='93A' else 2.85)+(n-1)*(2.83 if style=='93A' else 2.82)+.45
# Building blocks: exact given exterior polygon. The roof changes are split by surveyed satellite-visible steps.
def prism(b,ring,h,base,roof,walls=True):
 pts=[Vector((x,-z,0)) for x,z in ring]; tris=tessellate_polygon([pts]);
 for tri in tris:
  tri=[pts[v] if isinstance(v,int) else v for v in tri]
  q=[(p.x,p.y,h) for p in tri]; x0=min(p.x for p in pts);x1=max(p.x for p in pts);y0=min(p.y for p in pts);y1=max(p.y for p in pts);b.face(q,roof,(0,0,1),[uv(roof,(p.x-x0)/max(.001,x1-x0),(p.y-y0)/max(.001,y1-y0)) for p in tri])
  if b.lod==2:b.face([(p.x,p.y,base) for p in tri],roof,(0,0,-1))
 # Rings generated by Shapely may reverse. Reorder native XY CCW for outward Edge normals.
 area=sum(ring[i][0]*ring[(i+1)%len(ring)][1]-ring[i][1]*ring[(i+1)%len(ring)][0] for i in range(len(ring)))
 if area<0:ring=list(reversed(ring))
 if walls:
  for i,a in enumerate(ring):Edge(a,ring[(i+1)%len(ring)]).quad(b,0,Edge(a,ring[(i+1)%len(ring)]).L,base,h,0,'gray' if b.lod==2 else 'panel',b.lod!=2)
 return ring

def shell_sections(b,h):
 style=h['name']
 for sec in h['sections']:
  ring=sec['ring'];top=height(style,sec['floors']);rr=prism(b,ring,top,0,'roof' if style!='93' or sec['floors']>=8 else 'roof_light',b.lod==2)
  if b.lod==2:continue
  # Only the internal step edge needs shell cladding; exterior walls rendered below to avoid duplicate surfaces.
  for i,a in enumerate(rr):
   q=rr[(i+1)%len(rr)];e=Edge(a,q)
   if abs(a[1]-q[1])<.00001 and abs(a[1]) in (8,10,15,22):e.quad(b,0,e.L,0,top,0,'brick_dark' if style!='93' else 'panel',True)
   e.box(b,0,e.L,-.15,.03,top,top+.42,'ivory' if style!='93' else 'concrete')
  # roof fixtures conservative: roof vent shafts inside section, no invented roof terrace.
  if b.lod==0:
   p=Vector(tuple(sum(x[j] for x in rr)/len(rr) for j in (0,1)))
   if len(rr)>3:
    e=Edge((p.x-.65,p.y),(p.x+.65,p.y));e.box(b,0,1.3,-.4,.4,top,top+.65,'gray');e.box(b,-.05,1.35,-.46,.46,top+.65,top+.72,'roof')

def details(b,h,coll,doors):
 style=h['name']; near=b.lod==0; rng=random.Random(h['id']);
 for part in h['edges']:
  e=Edge(part['a'],part['b']);ie=part['id'];floor=part['floors'];top=height(style,floor); L=e.L
  wall='panel' if style=='93' else 'brick' if style=='93A' else 'brick_light'; lower='gray' if style=='93A' else 'concrete' if style=='93' else 'brick_dark'
  e.quad(b,0,L,0,min(1.0,top),0,lower,True);e.quad(b,0,L,1.0,top,0,wall,True)
  if style=='93':
   # Panel construction is expressed with horizontal and vertical construction joints, not brick.
   for f in range(1,floor): e.quad(b,.02,L-.02,2.85+2.82*(f-1),2.89+2.82*(f-1),.012,'concrete')
  # window bays are distributed in section length; reserve a coherent doorway stack in courtyard.
  n=max(1,round(L/(3.05 if style!='93A' else 2.75)));step=L/n
  courtyard=(ie in (0,1,9,10) if style=='93' else ie in (0,1,6,7) if style=='93A' else ie in (3,4,6,7)); entry=[]
  if courtyard and L>=10:
   width_limit=19 if style!='93A' else 16
   for j in range(max(1,round(L/width_limit))): entry.append(min(n-1,max(0,round((j+.5)*n/max(1,round(L/width_limit))-.5))))
  # Keep store fronts rather than accidental door collision on the documented retail side.
  if style=='93A' and ie in (0,1):entry=[]
  for j in range(n):
   s=(j+.5)*step; w=min(1.38,step*.60); variant='win' if (j*7+ie*3)%5 else 'win2'; stair=j in entry
   for f in range(floor):
    z=(.86 if f==0 else 3.03+(f-1)*2.82+.64); w0=w
    if f==0 and stair: continue
    if f==0 and style=='93A' and ie in (2,3):continue
    if f==0 and style=='93' and ie in (4,5):continue
    if stair and f>0: bkey='stairswin'; w0=.86; e.window(b,s-w0/2,w0,z,1.45,bkey,near)
    elif f>0 and (style=='93A' and (j+ie)%3==1 or style=='93D' and (j+2*ie)%4==2 or style=='93' and (j+2*ie)%4==1):
     bw=min(step*.89,2.48);e.balcony(b,s-bw/2,bw,z-.53,near,style)
    else:e.window(b,s-w/2,w,z,1.33 if style!='93A' else 1.42,variant,near)
   if stair:
    w=1.65; z=.36 if style!='93A' else .48; a=max(.15,s-w/2);q=min(L-.15,s+w/2)
    e.box(b,a-.08,q+.08,.012,.16,z,z+2.13,'black'); e.quad(b,a,q,z+.04,z+2.06,.165,'door');e.quad(b,a+.06,q-.06,z+1.24,z+1.93,.171,'shop_glass'); e.box(b,a-.18,q+.18,.03,1.18,z+2.14,z+2.29,'gray');
    e.stairs(b,coll,a-.14,q-a+.28,.08,z,h['pivot'],f'{style} подъезд',doors,near)
    if coll is not None: e.box(coll,a-.18,q+.18,.03,1.18,z+2.14,z+2.29,'gray')
  if ie==2 and L>3:e.quad(b,.6,min(1.45,L-.15),2.4,2.95,.035,'house'+style)

def retail(b,h,coll,doors):
 style=h['name'];ring=h['rings'][0];near=b.lod==0
 if style=='93':
  # Satellite-visible independent flat-roof single-level restaurant extension attached to house knee.
  e=Edge(ring[4],ring[6]); a=1.0;q=e.L-1.0;D=6.1;H=3.55
  e.box(b,a,q,.01,D,0,H,'gray'); e.box(b,a-.08,q+.08,.01,D+.09,H,H+.22,'roof_light');
  # No unverified menu graphics: the address-specific confirmed Papa John's sign only.
  e.quad(b,max(a+.6,(a+q)/2-4.25),min(q-.6,(a+q)/2+4.25),H-.80,H-.22,D+.013,'papa');
  for i in range(5):
   lo=a+.36+i*(q-a-.72)/5; hi=a+.36+(i+1)*(q-a-.72)/5-.15;e.quad(b,lo,hi,.72,2.55,D+.018,'shop_glass'); e.box(b,lo-.03,lo+.045,D+.015,D+.075,.72,2.55,'alum')
  s=(a+q)/2-1.0;e.quad(b,s,s+2.0,.22,2.55,D+.021,'door');e.stairs(b,coll,s-.15,2.30,D,.22,h['pivot'],'Papa Johns',doors,near)
  if coll is not None:e.box(coll,a,q,.01,D,0,H+.22,'gray')
 if style=='93A':
  # Official Maria-Ra rental gallery: broad grey tile extension, yellow portal right, flower shop on left, optician on side/rear.
  e=Edge(ring[2],ring[3]);a=.25;q=e.L-.25;D=3.6;H=3.74
  e.box(b,a,q,.005,D,0,H,'gray');e.box(b,a-.06,q+.06,.01,D+.06,H,H+.13,'roof_light')
  for i in range(max(1,int((q-a)/1.20))):
   s=a+i*1.2;e.quad(b,s,s+.022,.2,H-.10,D+.012,'concrete')
  e.quad(b,a+.6,a+6.85,2.98,3.54,D+.025,'flower'); e.quad(b,q-8.8,q-.40,3.0,3.62,D+.026,'maria');e.box(b,a+.15,q-.15,D+.003,D+.055,2.87,2.96,'yellow')
  for z in (.6,1.30,1.95,2.6):e.quad(b,a+.06,q-.06,z,z+.016,D+.011,'concrete')
  for i in range(8):
   lo=a+.40+i*(q-a-.8)/8;hi=a+.40+(i+1)*(q-a-.8)/8-.14;e.quad(b,lo,hi,.85,2.62,D+.024,'shop_glass')
  # Highlight only the right entrance from actual gallery; no guessed protruding pizzeria in 93A.
  s=q-4.9;w=3.5;h0=.82;e.box(b,s-.16,s+w+.16,D,D+.18,h0,h0+2.12,'yellow');e.quad(b,s,s+w,h0+.05,h0+1.98,D+.19,'shop_glass');e.box(b,s+w*.49,s+w*.51,D+.19,D+.22,h0,h0+1.98,'alum')
  e.stairs(b,coll,s-.2,w+.4,D+.20,h0,h['pivot'],'Мария-Ра',doors,near)
  s=a+2.0;e.quad(b,s,s+1.7,.26,2.68,D+.032,'door');e.stairs(b,coll,s-.1,1.9,D,.26,h['pivot'],'Райская клумба',doors,near)
  if coll is not None:e.box(coll,a,q,.005,D,0,H+.13,'gray')
  # Official photo of optician with tiled gray base, protected windows and visible accessible side ramp.
  o=Edge(ring[6],ring[7]);a=1.1;q=min(o.L-1.0,11.8);D=.18;H=3.15;o.quad(b,a,q,.1,H,D,'gray');o.quad(b,a+5.35,q-.15,2.57,3.03,D+.02,'optika');o.quad(b,a+5.65,q-.45,2.30,2.56,D+.021,'vizus')
  o.quad(b,a+.25,a+3.45,.64,2.4,D+.022,'shop_glass');o.quad(b,a+3.7,a+6.1,.64,2.4,D+.022,'shop_glass');o.quad(b,a+6.5,a+8.45,.48,2.4,D+.024,'door');o.stairs(b,coll,a+6.25,2.45,D,.48,h['pivot'],'Визус-2',doors,near)
  if near:
   for x in [a+.45+i*.36 for i in range(17)]:o.box(b,x,x+.025,D+.035,D+.07,.75,2.35,'metal')
  # 4.0 m gently ascending ramp, parallel to facade, against the photo-confirmed right edge.
  sa=a+8.6;sb=min(q+3.9,o.L-.2)
  if sb-sa>2.9:
   pts=[o.p(i,d,z) for i,z in ((sa,.48),(sb,0)) for d in (.10,1.45)]; b.face(pts[:2]+pts[2:][::-1],'step',(0,0,1));
   if coll is not None:
    ps=[o.p(i,d,z) for i,z in ((sa,.48),(sb,0)) for d in (.10,1.45)];coll.face(ps[:2]+ps[2:][::-1],'gray',(0,0,1))

def model(h):
 mat=setup();style=h['name'];name='House_'+str(h['id']);c=Batch(2);shell_sections(c,h);doors=[];objs=[];count={}
 for i in range(2):
  b=Batch(i);shell_sections(b,h);details(b,h,c if i==0 else None,doors);retail(b,h,c if i==0 else None,doors)
  o=b.object('Aurora_'+style+'_LOD'+str(i),mat);objs.append(o);count['LOD'+str(i)]={'faces':len(b.faces),'tris':sum(len(f)-2 for f in b.faces),'vertices':len(b.verts)}
 o=c.object('Aurora_'+style+'_Collision',mat);objs.append(o);count['collision']={'faces':len(c.faces),'tris':sum(len(f)-2 for f in c.faces),'vertices':len(c.verts)}
 bpy.ops.object.select_all(action='DESELECT');[x.select_set(True) for x in objs];bpy.context.view_layer.objects.active=objs[0]
 bpy.ops.export_scene.fbx(filepath=str(AS/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,bake_space_transform=False,add_leaf_bones=False,path_mode='RELATIVE',embed_textures=False)
 # Editable file includes all levels; near level is the default visible one.
 objs[1].hide_set(True);objs[1].hide_render=True;objs[2].hide_set(True);objs[2].hide_render=True
 bpy.ops.wm.save_as_mainfile(filepath=str(GEN/(name+'.blend')))
 count.update({'id':h['id'],'style':style,'pivot':h['pivot'],'source_ring':h['rings'][0],'doors':doors,'max_height':max(height(style,x['floors']) for x in h['sections'])+.72})
 # FBX/CityChunk uses mirrored X (opposite handedness). Signs intentionally look reversed in Blender but read correctly in ACTUAL Unity.
 if os.environ.get('AURORA_SKIP_PREVIEW')=='1':return count
 # Render an intermediate textured unity-like screenshot from two exterior views. CPU workbench default unavailable for texture render, use Eevee.
 bpy.context.scene.render.engine='BLENDER_EEVEE';sc=bpy.context.scene;sc.render.resolution_x=1440; sc.render.resolution_y=1000;sc.render.resolution_percentage=85;sc.world.color=(.55,.55,.55); sc.view_settings.view_transform='AgX';sc.view_settings.exposure=.30
 # Ground plane and two broad light sources give a legible context; not exported.
 bpy.ops.mesh.primitive_plane_add(size=350,location=(0,0,-.045)); ground=bpy.context.object; gm=bpy.data.materials.new('PreviewGround');gm.diffuse_color=(.21,.25,.16,1);ground.data.materials.append(gm)
 bpy.ops.object.light_add(type='SUN',location=(40,-60,130));sun=bpy.context.object;sun.rotation_euler=(math.radians(24),math.radians(-38),math.radians(-33));sun.data.energy=2.6
 bpy.ops.object.light_add(type='AREA',location=(-60,35,100));sun2=bpy.context.object;sun2.data.energy=3500;sun2.data.shape='DISK';sun2.data.size=100
 bpy.ops.object.light_add(type='SUN');fill=bpy.context.object;fill.rotation_euler=(math.radians(42), math.radians(33), math.radians(151));fill.data.energy=1.6
 bpy.ops.object.light_add(type='SUN');frontlight=bpy.context.object;frontlight.data.energy=2.2
 bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';
 scale=165 if style=='93' else 104 if style=='93D' else 73; target=Vector((0,0,10 if style!='93A' else 16));
 for j,loc in enumerate(((110,-95,75),(-100,90,75))):
  cam.location=loc;cam.rotation_euler=(target-Vector(loc)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;frontlight.rotation_euler=(target-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(GEN/(style+'_'+str(j)+'.png'));bpy.ops.render.render(write_still=True)
 if style in ('93','93A'):
  ring=h['rings'][0];e=Edge(ring[4],ring[6]) if style=='93' else Edge(ring[2],ring[3]); cam.data.type='PERSP';cam.data.lens=34
  # Street-level shows fascia, glass, curb-height doors and steps, not roof.
  d=33 if style=='93A' else 33;cam.location=e.p(e.L*.57,d,2.1); tgt=Vector(e.p(e.L*.52,3.0,5.6));cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler();frontlight.rotation_euler=(tgt-Vector(cam.location)-Vector((0,0,14))).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(GEN/(style+'_street.png'));bpy.ops.render.render(write_still=True)
 return count

all=json.loads((TOOL/'layout.json').read_text());result=[]
for h in all: result.append(model(h));(GEN/'manifest.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
