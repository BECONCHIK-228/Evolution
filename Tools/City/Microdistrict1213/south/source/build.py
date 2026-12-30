"""Aurora estate 93/93A/93D. Model based on unchanged raw KMC rings; accurate shared texture + two explicit LODs, separate simple solid collider mesh.
Source native X,Z -> Blender X,-Z; CityChunk's mirrored FBX placement follows existing House tooling.
"""
import bpy, json, math,random,os
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parents[3];TOOL=Path(__file__).parent; AS=ROOT/'Game/Assets/City/Buildings/South12'; GEN=ROOT/'editable'; GEN.mkdir(exist_ok=True)
KEYS=['panel','brick','brick_dark','brick_light','concrete','gray','ivory','metal','glass','glass2','glass3','roof','roof_light','black','brown','yellow','dark_red','alum','step','papa','maria','flower','optika','vizus','house93','house93A','house93D','stairswin','win','win2','balcony','green','door','shop_glass']
idx={k:i for i,k in enumerate(KEYS)}
RECTS={'maria':(0,1280,1024,256),'flower':(1024,1280,1024,256),'papa':(0,1536,1024,256),'optika':(1024,1536,1024,256),'vizus':(0,1792,1024,128),'house93':(1024,1792,256,256),'house93A':(1280,1792,256,256),'house93D':(1536,1792,256,256)}
KEYS+=['sand','buff','salmon','choc','cream','terra','plaster','mustard','grit','silver','apricot','fawn','logo_green','school_yellow']
idx={k:i for i,k in enumerate(KEYS)}
RECTS={**{f'label_{n}':(i*256,1536,256,256) for i,n in enumerate(['58А','60А','60Б','62А','62Б','66','66А'])},'smile':(0,1792,1024,256),'hardware':(1024,1792,1024,256)}
RECTS.update({**{'large_'+n:((j+3)*256,512,256,256) for j,n in enumerate(['60А','60Б','62Б'])},'school_plaque':(1536,512,256,256)})
def uv(k,u,v):
 if k.startswith(('label_','large_')) or k in ('smile','hardware','school_plaque'):u=1-u
 if k in RECTS:
  x,y,w,h=RECTS[k];return ((x+10+u*(w-20))/2048,1-(y+10+(1-v)*(h-20))/2048)
 i=idx[k];return ((256*(i%8)+10+u*236)/2048,1-(256*(i//8)+10+(1-v)*236)/2048)
def setup():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for datablock in list(bpy.data.meshes):
  if datablock.users==0:bpy.data.meshes.remove(datablock)
 mat=bpy.data.materials.get('South12_Atlas') or bpy.data.materials.new('South12_Atlas');mat.use_nodes=True;nt=mat.node_tree; p=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None) or nt.nodes.new('ShaderNodeBsdfPrincipled'); out=next((x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'),None) or nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs['BSDF'],out.inputs['Surface']);p.inputs['Roughness'].default_value=.83
 im=bpy.data.images.load(str(AS/'South12_Atlas.png'),check_existing=True);im.pack(); n=next((x for x in nt.nodes if x.type=='TEX_IMAGE'),None) or nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.links.new(n.outputs['Color'],p.inputs['Base Color']);return mat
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

# address: floors, typical floor height, ground floor, wall, ground, accent, balcony depth / repeat
PARAM={
'58А':(12,2.85,3.55,'cream','salmon','salmon',.87,4),
'60А':(12,2.82,3.15,'cream','choc','terra',.84,4),
'60Б':(12,2.82,3.16,'apricot','fawn','terra',.93,4),
'62А':(16,2.85,3.25,'plaster','fawn','gray',.78,4),
'62Б':(15,2.82,3.13,'sand','fawn','apricot',.88,4),
'66':(8,2.83,3.13,'buff','mustard','cream',.84,4),
'66А':(2,3.22,3.45,'cream','terra','salmon',.4,6)}
source=json.loads((TOOL/'source.json').read_text());source_ref={r['name']:r for r in json.loads((TOOL/'addresses.json').read_text())}
def g(v):return round(v,4)
def assign_doors(edges,r):
 entries=[q for q in r['entriesLocal'] if q['name'] is not None] or r['entriesLocal'];ret={}
 for k,p in enumerate(entries):
  q=Vector((p['xy'][0],-p['xy'][1]));options=[]
  for i,e in enumerate(edges):
   if e.L<3.6:continue
   raw=(q-e.a).dot(e.t);u=max(1.63,min(e.L-1.63,raw));arr=e.a+u*e.t;dot=(q-arr).dot(e.n);score=(q-arr).length+max(0,-dot)*.7+max(0,8-e.L)*.20
   options.append((score,i,u,(q-arr).length))
  score,i,u,dist=min(options);ret.setdefault(i,[]).append((u,p['name'] or str(k+1),dist))
 return ret
def inside(ring,x,y):
 c=False
 for a,b in zip(ring,ring[1:]+ring[:1]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:c=not c
 return c
def pane(b,e,s,w,z,h,texture,near,offset=.032):
 e.quad(b,s-w/2,s+w/2,z,z+h,offset,texture)
 if near:
  # recessed opening shadow, front & sill faces. The framed insulating glass and mullions are in atlas.
  e.box(b,s-w/2-.055,s+w/2+.055,offset+.006,offset+.18,z-.095,z-.024,'concrete')
def bay(b,e,s,w,z,h,dep,pitched):
 # Glazed facade with side returns and projected physical silhouette. No opaque front box under glazing.
 near=b.lod==0;d0=.035;dx=.24 if pitched else 0
 if near:
  e.box(b,s-w/2,s+w/2,.016,dep-.04,z-.12,z+.047,'silver')
  e.box(b,s-w/2,s+w/2,.025,dep-.04,z+h-.042,z+h+.077,'ivory')
 e.quad(b,s-w/2+dx,s+w/2-dx,z+.015,z+h,dep,'balcony')
 for side in (-1,1):
  a=s+side*w/2;end=a-side*dx
  b.face([e.p(a,d0,z),e.p(end,dep,z),e.p(end,dep,z+h),e.p(a,d0,z+h)],'win2',(side*e.t.x,side*e.t.y,0))
 if near:
  for u in (-w*.23,w*.23):e.box(b,s+u-.026,s+u+.026,dep-.025,dep+.025,z+.06,z+h-.02,'silver')
def entry(b,c,e,s,name,pivot,doors,near):
 bottom=.38;w=1.54
 e.box(b,s-1.04,s+1.04,.02,.22,0,2.63,'grit');e.quad(b,s-w/2,s+w/2,bottom,2.46,.232,'door')
 e.quad(b,s-.61,s+.17,1.21,2.17,.239,'glass');e.box(b,s+.46,s+.49,.238,.28,1.12,1.43,'alum')
 e.box(b,s-1.14,s+1.14,.026,1.44,2.59,2.77,'roof');e.box(b,s-1.14,s+1.14,.045,1.46,2.77,2.82,'alum');e.box(b,s-1.05,s+1.05,0,1.14,.01,bottom,'step')
 if c:e.box(c,s-1.05,s+1.05,0,1.14,0,bottom,'step')
 e.stairs(b,c,s-.98,1.96,1.14,bottom,pivot,'подъезд '+name,doors,near)
 if near:
  for a in (s-.99,s+.99):e.box(b,a-.023,a+.023,1.12,1.19,bottom,2.61,'metal')
def retail(b,e,c,pivot,doors):
 # 58А: separate real street facade, the residential entrances are around the back.
 n=max(1,round((e.L-1)/2.8));step=(e.L-1)/n
 for j in range(n):
  a=.5+j*step;e.quad(b,a+.06,a+step-.06,.64,2.52,.04,'shop_glass')
  if b.lod==0:e.box(b,a,a+.075,.025,.105,.46,2.69,'alum')
 for u,key in ((.22,'smile'),(.72,'hardware')):
  s=e.L*u;e.quad(b,s-4.1,s+4.1,2.58,3.10,.065,key);e.box(b,s-1.2,s+1.2,.03,.77,2.52,2.57,'metal');e.quad(b,s-.76,s+.76,.45,2.48,.085,'door')
  e.box(b,s-1.3,s+1.3,0,.92,0,.42,'step')
  if c:e.box(c,s-1.3,s+1.3,0,.92,0,.42,'step')
  e.stairs(b,c,s-1.08,2.16,.92,.42,pivot,'торговый вход',doors,b.lod==0)
def model(h):
 mat=setup();name=h['name'];nid=str(h['id']);r=source_ref[name];n,fh,ground,wall,base,accent,dep,repeat=PARAM[name];top=ground+(n-1)*fh+.22;ring=h['rings'][0];ar=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]+ring[:1]));rr=ring if ar>0 else list(reversed(ring));ee=[Edge(a,b) for a,b in zip(rr,rr[1:]+rr[:1])];entry_edges=assign_doors(ee,r);hidx=sorted(range(len(ee)),key=lambda i:ee[i].L,reverse=True);retail_i=next((i for i in hidx if i not in entry_edges),-1)
 # pano camera origin identifies which of the short gables bears the address marker
 pano={r['name']:r for r in photo_records}.get(name,{}).get('panorama') or {};cam=(pano.get('point') or {}).get('coordinates')
 adv=Vector((0,-1))
 if cam:adv=Vector(((cam[0]-h['lon'])*63500,-(cam[1]-h['lat'])*111320))
 gableids=[i for i,e in enumerate(ee) if 9.5<e.L<32] or list(range(len(ee)))
 label_i=max(gableids,key=lambda i:(ee[i].n.dot(adv.normalized()),ee[i].L))
 if name=='66А':
  # Unnumbered geocoder marker lies near centre, not at a doorway. Satellite and organisation photos
  # show the main porch on outer western arm, paved apron/gate at its foot and two group exits.
  byout=sorted(range(len(ee)),key=lambda i:(ee[i].a.x+ee[i].b.x));front=byout[0]
  front=min(range(len(ee)),key=lambda i:(ee[i].a.x+ee[i].b.x)/2)
  other=[max(range(len(ee)),key=lambda i:ee[i].a.x+ee[i].b.x),max(range(len(ee)),key=lambda i:ee[i].a.y+ee[i].b.y)]
  entry_edges={i:[(ee[i].L*.50,str(j+1),0)] for j,i in enumerate([front]+other)}
 c=Batch(2);prism(c,rr,top,0,'gray');doors=[];objs=[];stats={};height_max=top+.34
 for lod in (0,1):
  b=Batch(lod);near=lod==0;cc=c if near else None;prism(b,rr,top,0,'roof',False)
  for i,e in enumerate(ee):
   L=e.L;main=L>25;ped=name=='66А';blind=not ped and L<22 and i not in entry_edges and (name in ('58А','62Б','66') or False)
   baseh=ground+2*fh if name=='58А' else .94 if name in ('66','62А') else 1.53
   # Tile coarsely, detailed facade panels only near. Distinct near and far triangles use same layout.
   e.quad(b,0,L,0,min(baseh,top),0,base,near);e.quad(b,0,L,min(baseh,top),top,0,wall,near)
   e.box(b,0,L,-.145,.035,top,top+.33,'silver')
   e.quad(b,0,L,.09,.39,.014,'grit')
   if name in ('60А','60Б') and i==label_i:e.quad(b,.05,L-.05,1.53,top-.24,.02,'choc',near)
   if i==label_i and L>2 and name=='62Б':e.quad(b,.45,3.60,4.77,6.35,.043,'large_'+name)
   if i==label_i and L>2:e.quad(b,.33,min(2.4,L*.52),2.52,3.26,.058,'label_'+name)
   # Actual store floor only (known names at 58A only).
   sells=name=='58А' and i==retail_i
   ent=entry_edges.get(i,[])
   if blind:
    if near:
     for f in range(2,n,3):e.quad(b,.02,L-.02,ground+(f-1)*fh,ground+(f-1)*fh+.048,.034,'grit')
    continue
   if sells:retail(b,e,cc,h['pivot'],doors)
   if name=='58А' and sells:
    # Separate predominantly glazed frontage. Four broad projecting glazing towers on archive street photos,
    # white frame with shallow chamfer returns, solid top crowns, gaps exposing the ivory and salmon cladding.
    for bi in range(4):
     pos=L*((bi+.5)/4);ww=L/4*(.77 if bi in (1,2) else .68)
     for fl in range(1,n):bay(b,e,pos,ww,ground+(fl-1)*fh+.024,fh-.10,.94,True)
     e.box(b,pos-ww*.5,pos+ww*.5,.035,.94,top-.69,top+.35,'cream')
    # raised, continuous accessible shop approach and a dogleg-free slope down to the sidewalk
    a=.2;s1=L*.69;end=min(L-.14,s1+7.40);d=.47
    e.box(b,a,s1,.015,2.25,0,d,'concrete')
    if cc:e.box(cc,a,s1,.015,2.25,0,d,'concrete')
    for target in ([b,cc] if cc else [b]):
     t=[(s1,0),(end,0),(s1,d)];ps=[e.p(u,v,zz) for v in (.015,2.25) for u,zz in t]
     for f in [(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(2,5,4,1)]:
      target.face([ps[x] for x in f],'step',(0,0,1) if f==(2,5,4,1) else None)
    if near:
     for line in (.53,.96):e.box(b,a,s1,2.17,2.21,d+line,d+line+.03,'black')
     for zidx in range(int((s1-a)/1.8)+1):
      loc=a+zidx*1.8;e.box(b,loc,loc+.035,2.16,2.22,d,d+.98,'black')
   if name in ('60А','60Б') and i==label_i and L>8:
    # Public photographs show a dark, occupied gable, with a central projecting white stack; it is not blind.
    e.quad(b,.06,L-.06,.95,top-.23,.026,'choc',near)
    for fl in range(1,n):
     zz=ground+(fl-1)*fh
     bay(b,e,L*.55,min(4.1,L*.33),zz+.07,fh-.16,.86,False)
     for u0 in (.16,.84):pane(b,e,u0*L,1.26,zz+.77,1.43,'win',near,.038)
    e.quad(b,L*.08,L*.29,4.2,5.75,.055,'large_'+name)
    e.quad(b,L*.46,L*.63,.43,2.51,.055,'door')
    e.stairs(b,cc,L*.43,L*.24,.34,.43,h['pivot'],'боковой торговый вход',doors,near)
   if name=='60Б' and i==retail_i and L>25:
    for jj in range(5):
     u0=L*(.12+jj*.16);e.quad(b,u0-1.6,u0+1.6,.65,2.51,.043,'shop_glass');e.box(b,u0-1.65,u0+1.65,.029,.33,2.52,2.67,'terra')

   count=max(1,round(L/(3.8 if ped else 2.98 if name=='66' else 3.13)));step=L/count
   for j in range(count):
    u=(j+.5)*step; near_d=min([abs(a-u) for a,_,_ in ent]+[999])
    stair=near_d<step*.47;loggia=not sells and not ped and main and not stair and (j in (1,count-2) if name=='66' else (j+1)%repeat==0 or (name=='62А' and j in (0,count-1)))
    if not ped and main and ((j%7==3 and name.startswith('60')) or (stair and name in ('66','62А'))):
     e.quad(b,j*step+.045,(j+1)*step-.045,ground,top-.05,.019,'terra' if name.startswith('60') else 'cream')
    for f in range(n):
     h0=0 if f==0 else ground+(f-1)*fh
     if f==0 and (sells or near_d<2.1 or (name=='60Б' and i==retail_i)):continue
     if name in ('60А','60Б') and i==label_i:continue
     if sells and f>0 and any(abs(u-L*(ii+.5)/4)<L/4*(.44 if ii in (1,2) else .40) for ii in range(4)):continue
     if loggia and f>0:bay(b,e,u,min(2.72,step*.92),h0+.07,fh-.16,dep,name=='58А')
     else:
      w=min(step*.69,2.0 if ped else 1.71 if name=='62А' else .9 if stair else 1.46);z=h0+(.72 if ped or stair else .77);ht=1.58 if ped else 1.43
      pane(b,e,u,w,z,ht,'stairswin' if stair else 'win2' if (j*7+f//3+i)%6==0 else 'win',near)
   for a,label,_ in ent:entry(b,cc,e,a,label,h['pivot'],doors,near)
   if ped and i==front:
    w=L*.40;mid=L*.50
    # Cream/rose stepped entrance gable with an actual circular mullioned clerestory.
    e.quad(b,mid-w/2,mid+w/2,2.8,top,.061,'salmon')
    b.face([e.p(mid-w/2,.065,top),e.p(mid+w/2,.065,top),e.p(mid,.065,top+1.33)],'salmon',e.out)
    zc=top-.30; radius=.47
    for jj in range(18):
     a=2*math.pi*jj/18;d=2*math.pi*(jj+1)/18
     b.face([e.p(mid,.085,zc),e.p(mid+radius*math.cos(a),.085,zc+radius*math.sin(a)),e.p(mid+radius*math.cos(d),.085,zc+radius*math.sin(d))],'glass',e.out)
    e.quad(b,mid-.023,mid+.023,zc-radius,zc+radius,.1,'ivory');e.quad(b,mid-radius,mid+radius,zc-.022,zc+.022,.1,'ivory')
    e.box(b,mid-2.12,mid+2.12,.025,1.95,2.89,3.04,'plaster')
    e.quad(b,mid-1.51,mid-.87,1.52,2.11,.104,'school_plaque')
    height_max=max(height_max,top+1.33)
   if near and ped and main:e.quad(b,0,L,ground-.15,ground+.12,.04,'mustard')
  # Place mechanical housings inside roof; orient axes along each mapped courtyard entrance wall. ID-level geometry remains editable.
  for i,rs in entry_edges.items():
   e=ee[i]
   for j,(u,_,_) in enumerate(rs):
    if not all(inside(rr,pt[0],-pt[1]) for pt in (e.p(u-1.6,-2.0,top),e.p(u+1.6,-4.3,top))):continue
    ht=.58 if name=='66А' else 1.25
    e.box(b,u-1.52,u+1.52,-4.20,-2.05,top,top+ht,'grit');e.box(b,u-1.60,u+1.60,-4.27,-1.98,top+ht,top+ht+.11,'roof_light');height_max=max(height_max,top+ht+.11)
    if near:e.box(b,u+1.7,u+2.10,-3.95,-3.55,top,top+.71,'silver')
  nm='South12_'+nid+'_LOD'+str(lod);o=b.object(nm,mat);objs.append(o);stats[nm]=sum(len(f)-2 for f in b.faces)
 col=c.object('COL_'+nid,mat);objs.append(col);stats[col.name]=sum(len(f)-2 for f in c.faces)
 bpy.ops.object.select_all(action='DESELECT')
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0];fname='House_'+nid;dest=AS/(fname+'.fbx');bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,bake_space_transform=False,add_leaf_bones=False,path_mode='RELATIVE',embed_textures=False)
 for o in objs[1:]:o.hide_set(True);o.hide_render=True
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(GEN/(fname+'.blend')),compress=True)
 return dict(id=nid,address='проспект Шахтёров, '+name,name=name,cell=h['cell'],pivot=h['pivot'],pivotXZ=h['pivot'][::2],sourceRingXZ=ring,sourceRawHeight=h['height'],floors=n,height=g(height_max),roofHeight=g(top),blenderModel=True,model=f'Assets/City/Buildings/South12/{fname}.fbx',prefabSuggested=f'Assets/City/Buildings/South12/Prefabs/{fname}.prefab',LOD0=objs[0].name,LOD1=objs[1].name,collider=col.name,material='South12_Atlas',unityMaterial='Assets/City/Buildings/South12/South12_Atlas.mat',texture='Assets/City/Buildings/South12/South12_Atlas.png',triangles=stats,reference=r['canonical'],entryAnchors=[{'number':v,'edge':i,'s':g(u),'mapToWallMeters':g(d)} for i,rs in entry_edges.items() for u,v,d in rs],doors=doors)
photo_records=json.loads((TOOL/'panos.json').read_text()); rows=[]
if os.environ.get('SOUTH12_ONLY_SCHOOL')=='1':rows=[r for r in json.loads((ROOT/'manifest.json').read_text()) if r['name']!='66А']
for h in source:
 if os.environ.get('SOUTH12_ONLY_SCHOOL')=='1' and h['name']!='66А':continue
 if h['name']=='66А' and os.environ.get('SOUTH12_SCHOOL')!='1':continue
 rows.append(model(h));(ROOT/'manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)); print('SOUTH12_GENERATED',rows[-1]['name'],rows[-1]['triangles'],flush=True)
