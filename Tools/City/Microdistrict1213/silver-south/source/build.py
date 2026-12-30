"""Blender 5.3. Independently authored metre geometry. KMC local east/north => Blender (east,-north,up) for CityChunk blenderModel mirrored import. One atlas and one draw per visual LOD."""
import bpy,math,json,random,sys,hashlib
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[3];S=Path(__file__).parent;O=D/'Game/Assets/City/Buildings/SilverSouth';B=D/'Art/Blender/SilverSouth';O.mkdir(exist_ok=True,parents=True);B.mkdir(exist_ok=True,parents=True)
G=json.loads((S/'geometry.json').read_text());tiles=json.loads((S/'tiles.json').read_text());rend=[]
cfg={'1':(7,'brick','white'),'3':(7,'ivory','cream'),'3a':(10,'ivory','stone'),'3b':(10,'cream','ivory'),'5':(8,'cream','orange'),'5w':(8,'ivory','orange'),'7':(8,'ivory','orange'),'9':(8,'cream','orange'),'11':(9,'terracotta','ivory'),'7a':(2,'coral','cream')}
def bounds(p):return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)
def height_at(a,x,y):
 f=cfg[a][0];return f-(2 if a in ('5','7','9') and x>12 else 0)
class Mesh:
 def __init__(s):s.vert=[];s.idx={};s.poly=[];s.uv=[]
 def face(s,points,key,coord=None):
  if len(points)<3:return
  pts=[(x,-y,z) for x,y,z in points]
  if len({tuple(round(k,5) for k in v) for v in pts})<len(pts):return
  if (Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[2])-Vector(pts[0])).length<1e-6:return
  if coord is None:coord=([(0,0),(1,0),(1,1),(0,1)] if len(pts)==4 else [(0,0),(1,0),(0,1)] if len(pts)==3 else [(0.5+.45*math.cos(i*math.tau/len(pts)),.5+.45*math.sin(i*math.tau/len(pts))) for i in range(len(pts))])
  p=[];idx=tiles[key];uv=[]
  for v,(u,w) in zip(pts,coord):
   q=tuple(round(c,5) for c in v)
   if q not in s.idx:s.idx[q]=len(s.vert);s.vert.append(v)
   p.append(s.idx[q]);uv.append(((idx%8+.028+.944*u)/8,1-(idx//8+1-.028-.944*w)/8))
  s.poly.append(p[::-1]);s.uv.append(uv[::-1])
 def object(s,name,mat):
  m=bpy.data.meshes.new(name);m.from_pydata(s.vert,[],s.poly);m.update();m.materials.append(mat);uv=m.uv_layers.new(name='Atlas_mips')
  for p,coords in zip(m.polygons,s.uv):
   for j,xy in zip(p.loop_indices,coords):uv.data[j].uv=xy
  o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
class E:
 def __init__(s,a,b):s.x,s.y=a;s.l=math.dist(a,b);s.tx=(b[0]-a[0])/s.l;s.ty=(b[1]-a[1])/s.l
 def p(s,u,d,h):return (s.x+u*s.tx+d*s.ty,s.y+u*s.ty-d*s.tx,h)
 def face(s,m,l,r,d0,d1,bot,top,k):
  m.face([s.p(l,d0,bot),s.p(r,d1,bot),s.p(r,d1,top),s.p(l,d0,top)],k)
 def box(s,m,l,r,d0,d1,bot,top,k,cap=None):
  if r<=l or top<=bot or d1<=d0:return
  a,b,c,d=s.p(l,d0,bot),s.p(r,d0,bot),s.p(r,d1,bot),s.p(l,d1,bot);A,B,C,D=[(x,y,top) for x,y,z in (a,b,c,d)]
  for vs in ((a,b,c,d),(b,a,A,B),(a,d,D,A),(c,b,B,C),(d,c,C,D)):m.face(vs,k)
  m.face([D,C,B,A],cap or k)
def clip(poly,val,less):
 out=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  k=p[0]<=val+1e-7 if less else p[0]>=val-1e-7;v=q[0]<=val+1e-7 if less else q[0]>=val-1e-7
  if k:out.append(p)
  if k!=v and abs(q[0]-p[0])>1e-9:out.append((val,p[1]+(q[1]-p[1])*(val-p[0])/(q[0]-p[0])))
 return out
def ztop(n,a):return (.32 if a=='7a' else .45)+n*(3.25 if a=='7a' else 2.85)+(.19 if a=='7a' else .42)
def roof(m,g,a):
 step=a in ('5','7','9');rc=g['roof']
 for i in range(0,len(rc),3):
  poly=[tuple(x) for x in rc[i:i+3]];area=sum(x*v-u*y for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]))
  if area<0:poly.reverse()
  if not area:continue
  for sec in ([clip(poly,12,True),clip(poly,12,False)] if step else [poly]):
   if len(sec)<3:continue
   n=height_at(a,*[sum(t)/len(sec) for t in zip(*sec)]);h=ztop(n,a)
   for j in range(1,len(sec)-1):m.face([(*x,h) for x in [sec[0],sec[j],sec[j+1]]],'roof')
 if step:
  r=g['rings'][0];ys=[]
  for (x,y),(xx,yy) in zip(r,r[1:]+r[:1]):
   if (x<12)!=(xx<12):ys.append(y+(12-x)*(yy-y)/(xx-x))
  ys.sort()
  for lo,hi in zip(ys[::2],ys[1::2]):
   a1=ztop(cfg[a][0]-2,a);a2=ztop(cfg[a][0],a);m.face([(12,lo,a1),(12,hi,a1),(12,hi,a2),(12,lo,a2)],cfg[a][1])
def sections(e,a):
 if a not in ('5','7','9') or abs(e.tx)<1e-9:return [(0,e.l)]
 t=(12-e.x)/e.tx
 return [(0,t),(t,e.l)] if 0<t<e.l else [(0,e.l)]
def kColor(a,i,u,l,f):
 if a=='7a':
  return {0:'yellow',1:'coral',2:'coral',3:'coral',4:'blue',5:'blue',6:'blue',7:'ivory',8:'indigo',9:'violet',10:'violet',11:'yellow'}.get(i,'cream')
 if a=='1':return 'white' if f<=0 else 'brick'
 if a=='11':return 'ivory' if int(u/8)%3==0 else 'terracotta'
 if a=='3a':return 'stone' if i in (0,1,6) and (int(u/7)%3!=2) else 'ivory'
 if a in ('5','5w','7','9'):
  if f<2:return 'rose' if i%3 else 'terracotta'
  return 'orange' if i%4==0 else 'cream'
 return cfg[a][1]
def bays(e,a,i):
 # Narrow KMC returns are offsets of loggia walls, not extra matching flats.
 if e.l<4.2:return []
 if a=='7a':
  count=max(1,int(round(e.l/5.15)));return [(e.l*(j+.5)/count,e.l/count*.71,'school') for j in range(count)]
 if a in ('3','3b') and i in (1,3):return []
 if a=='3a' and i in (0,2):return [] if i==0 else [(e.l*.5,min(9.7,e.l*.76),'arc')]
 if a in ('1','11') and (a=='1' and i in (3,7,9) or a=='11' and i in (3,6)):return []
 if a in ('7','9') and i in (1,6,8,12,13,15,17,18):return []
 if a in ('5','7','9') and i==5 and a=='5' or a in ('7','9') and i==10:
  return [(e.l*.34,e.l*.47,'arc'),(e.l*.83,1.3,'window')]
 if a=='5w' and i in (0,5):return [(e.l*.47,e.l*.61,'arc')]
 if a in ('5','7','9','5w') and e.l<17 and i in (2,8,19,20):return []
 groups=max(1,round(e.l/9.3));unit=e.l/groups;out=[]
 for j in range(groups):
  c=(j+.5)*unit
  if unit<6.4:out.append((c,min(1.63,unit*.5),'window'));continue
  typ='arc' if a in ('1','11','3a') and j%2==0 else 'balcony'
  if a in ('5','5w','7','9') and j%3!=1:typ='band'
  out.append((c-unit*.18,min(unit*.53,5.25),typ))
  out.append((c+unit*.34,min(unit*.21,1.8),'window'))
 return out
def glazed(m,e,c,w,base,story,f,kind,near,a,i,j):
 h=story;z=base;seed=(f*73+j*27+i*47+len(a)*11)
 if kind=='school':
  e.face(m,c-w/2,c+w/2,.055,.055,z+.85,z+h-.40,'glass'+str(12+seed%10))
  if near:e.box(m,c-w/2-.06,c+w/2+.06,0,.14,z+.78,z+.87,'white')
  return
 if kind=='window':
  e.face(m,c-w/2,c+w/2,.055,.055,z+.89,z+h-.39,'glass'+str(seed%12))
  if near:e.box(m,c-w/2-.042,c+w/2+.042,0,.14,z+.81,z+.90,'white')
  return
 bot=z+(.11 if a in ('1','3a','11') or kind=='arc' else .36);top=z+h-.13
 # Faceted bow bay curves rather than boxes for the projecting stair-end glazing.
 ns=(6 if near else 3) if kind=='arc' else (3 if kind=='band' and near else 1);edge=.08;bulge=(.85 if kind=='arc' else .37 if kind=='band' else .30)
 coords=[]
 for q in range(ns+1):
  t=q/ns;dd=edge+(bulge*math.sin(math.pi*t) if ns>1 else bulge);coords.append((c+w*(t-.5),dd))
 frame='white' if a not in ('5','5w','7','9') else ('orange' if kind!='arc' else 'white')
 for q,((u,d),(v,k)) in enumerate(zip(coords,coords[1:])):
  e.face(m,u,v,d,k,bot,top,'glass'+str((1+seed%9 if kind=='arc' and near else 12+seed%12)))
  e.face(m,u,v,d+.014,k+.014,top,z+h+.018,frame)
  if near: e.face(m,u,v,d+.032,k+.032,bot-.06,bot+.045,'flashing')
 for ind in (0,-1):
  u,d=coords[ind]
  if ind==0:m.face([e.p(u,0,bot),e.p(u,d,bot),e.p(u,d,top),e.p(u,0,top)],frame)
  else:m.face([e.p(u,d,bot),e.p(u,0,bot),e.p(u,0,top),e.p(u,d,top)],frame)
 if f==0 or near:
  for (u,d),(v,k) in zip(coords,coords[1:]):m.face([e.p(u,0,top),e.p(u,d,top),e.p(v,k,top),e.p(v,0,top)],frame)
def entrance(m,e,u,a,near=True,col=False):
 u=max(1.25,min(e.l-1.25,u));rise=.34 if a in ('3','3b') else .61 if a=='7a' else .64;wide=1.97 if a=='7a' else 1.57;end=1.55
 # Small collision ramp over the actual treads instead of a forest of box colliders.
 if col:
  h=rise;hw=wide/2+.14
  m.face([e.p(u-hw,0,h),e.p(u-hw,end,h),e.p(u+hw,end,h),e.p(u+hw,0,h)],'concrete')
  m.face([e.p(u-hw,end,h),e.p(u-hw,end+1.6,.035),e.p(u+hw,end+1.6,.035),e.p(u+hw,end,h)],'concrete')
  return
 k='mint' if a=='3b' else 'cream' if a!='7a' else 'white'
 e.box(m,u-wide/2-.11,u+wide/2+.11,.017,.09,rise,rise+2.10,'white')
 e.face(m,u-wide*.5,u+wide*.5,.1,.1,rise+.04,rise+2.025,'doorBrown' if a in ('3','3b','3a') else 'shadow')
 e.face(m,u-wide*.42,u+wide*.42,.12,.12,rise+.95,rise+1.91,'glass13')
 if near:e.box(m,u+wide*.28,u+wide*.33,.13,.20,rise+.77,rise+1.0,'metal')
 e.box(m,u-wide*.59,u+wide*.59,0,end,0,rise,'concrete')
 for s in range(5):e.box(m,u-wide*.57,u+wide*.57,end+s*.31,end+(s+1)*.31,0,rise*(5-s)/6,'concrete')
 e.box(m,u-wide*.85,u+wide*.85,0,1.98,rise+2.28,rise+2.48,k,'flashing')
 if near:
  for side in (-1,1):
   v=u+side*wide*.73;e.box(m,v-.035,v+.035,1.70,1.77,0,rise+2.3,'metal')
   if a in ('5','5w','7','9','11','7a'):
    x=u+side*(wide*.55); e.box(m,x-.025,x+.025,1.25,1.31,rise,rise+1.04,'metal')
    e.box(m,x-.025,x+.025,2.95,3.01,.04,1.04,'metal')
    # Tread-side railing with one sloping top; exact slope, not a cuboid across entrance.
    for y0,y1,t0,t1 in [(1.26,1.57,rise+1.02,rise+1.02),(1.57,3,rise+1.02,1.02)]:
     m.face([e.p(x-.026,y0,t0),e.p(x-.026,y1,t1),e.p(x-.026,y1,t1+.055),e.p(x-.026,y0,t0+.055)],'metal')
def render_build(a,h):
 id=h['id'];name='House_'+id;r=h['rings'][0];assert sum(x*v-u*y for (x,y),(u,v) in zip(r,r[1:]+r[:1]))>0
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
 mat=bpy.data.materials.new('SilverSouthAtlas');mat.use_nodes=True;nt=mat.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(O/'SilverSouthAtlas.png'));nt.links.new(tex.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
 vis=[];stat={};story=3.25 if a=='7a' else 2.85;base=.32 if a=='7a' else .45
 for qual in ('LOD0','LOD1','Collision'):
  m=Mesh();ro=qual=='Collision';near=qual=='LOD0';roof(m,h,a)
  for i,(p,q) in enumerate(zip(r,r[1:]+r[:1])):
   e=E(p,q);entr=[x for x in h['entrances'] if x['edge']==i];b=bays(e,a,i)
   for l,rr in sections(e,a):
    n=height_at(a,*e.p((l+rr)/2,0,0)[:2]);top=ztop(n,a)
    if rr-l<.0005:continue
    if ro:
     e.face(m,l,rr,0,0,-.04,top,'roof');continue
    e.face(m,l,rr,0,0,-.04,base,'maroon' if a!='7a' else 'charcoal')
    units=max(1,int((rr-l)/6+.5)) if near else 1
    for z in range(units):
     left=l+(rr-l)*z/units;right=l+(rr-l)*(z+1)/units
     if not near:
      e.face(m,left,right,0,0,base,top,kColor(a,i,(left+right)*.5,e.l,3))
     else:
      for f in range(n):
       bot=base+story*f;co=kColor(a,i,(left+right)*.5,e.l,f)
       e.face(m,left,right,0,0,bot,bot+story,co)
       if a in ('3','3b','3a','11') and f!=0:
        e.face(m,left,right,.004,.004,bot-.009,bot+.009,'stone')
      e.face(m,left,right,0,0,base+story*n,top,kColor(a,i,left,e.l,5))
    if near:e.box(m,l,rr,-.03,.095,top-.10,top+.035,'flashing')
    if near and a=='1' and rr-l>12:e.box(m,l+(rr-l)*.16,l+(rr-l)*.82,0,.18,top-.015,top+.41,'brick','flashing')
    if a=='11' and i in (3,6) and near:
     # Verified white geometric crown/towers + diamond on the otherwise blind rust gable.
     e.face(m,l+.2,rr-.22,.03,.03,base,base+3.9,'ivory');c=(l+rr)/2
     for dx,ht,ww in [(-2.4,6.3,1.7),(0,12.4,2.15),(2.3,6.3,1.6)]:
      e.face(m,c+dx-ww*.5,c+dx+ww*.5,.04,.04,base,ht,'ivory')
      for dd in (-.34,.34):e.face(m,c+dx+dd-.09,c+dx+dd+.09,.052,.052,ht-.70,ht-.18,'maroon')
     m.face([e.p(c-1.2,.045,top-5.8),e.p(c,.045,top-7.15),e.p(c+1.2,.045,top-5.8),e.p(c,.045,top-4.45)],'ivory')
   if not ro:
    for j,(u,w,kind) in enumerate(b):
     n=height_at(a,*e.p(u,0,0)[:2])
     for f in range(n):
      if f==0 and any(abs(x['u']-u)<w*.5+1.38 for x in entr):continue
      # Keep the far outline; flatten small reveals at long distances.
      if not near:
       z=base+f*story;e.face(m,u-w/2,u+w/2,.09,.09,z+(.84 if kind in ('window','school') else .28),z+story-.30,'glass'+str((f*7+i+j)%10+(0 if kind=='window' else 12)));continue
      glazed(m,e,u,w,base+f*story,story,f,kind,near,a,i,j)
     if a=='3' and kind!='window' and near:
      z=ztop(n,a); m.face([e.p(u-w/2-.1,.02,z-.10),e.p(u+w/2+.1,.02,z-.10),e.p(u+w*.32,.42,z+.48),e.p(u-w*.32,.42,z+.48)],'redcap')
   if a=='7a' and not ro and i in (2,8):
    u=e.l*.5;sh=ztop(2,'7a');tint='ivory';back='coral' if i==2 else 'slateblue'
    for side in (-1,1):
     v=u+side*2.08;e.face(m,v-.17,v+.17,.075,.075,.32,sh+.10,tint)
     e.face(m,v-.15,v+.15,.080,.080,.34,sh-1.42,tint)
     e.face(m,v-.09,v+.09,.084,.084,.5,sh-1.5,back)
    m.face([e.p(u-2.27,.09,sh-.12),e.p(u+2.27,.09,sh-.12),e.p(u+2.27,.09,sh+.45),e.p(u,.09,sh+1.24),e.p(u-2.27,.09,sh+.45)],tint)
    e.face(m,u-.38,u+.38,.105,.105,sh-.02,sh+.68,'glass16')
    if near:
     e.box(m,u-4.9,u-2.15,0,.1,sh-.15,sh+.27,back)
     e.box(m,u+2.15,u+4.9,0,.1,sh-.15,sh+.27,back)
   for en in entr:entrance(m,e,en['u'],a,near,ro)
  ob=m.object(name+'_'+qual,mat);ob['sourceAddress']='Серебряный Бор, '+a;ob['nativeHouseID']=id
  ob.data.calc_loop_triangles();stat[qual]=len(ob.data.loop_triangles);vis.append(ob)
 # Export exactly the model meshes; all geometries at source transform origin. Blender project opens displaying only LOD0, with embedded original atlas.
 bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.fbx(filepath=str(O/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
 for o in vis[1:]:o.hide_set(True);o.hide_render=True
 bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(B/(name+'.blend')),compress=True)
 assert 0<stat['Collision']<stat['LOD1']<stat['LOD0']
 rend.append(dict(id=id,address='улица Серебряный Бор, '+{'3a':'3А','3b':'3Б','5w':'5 (западный корпус)','7a':'7А'}.get(a,a),type='kindergarten'if a=='7a'else'residential',pivot=h['pivot'],cell=h['tile'],minimumHeight=ztop(height_at(a,60,0),a),maximumHeight=ztop(cfg[a][0],a),asset='Assets/City/Buildings/SilverSouth/'+name+'.prefab',fbxAsset='Assets/City/Buildings/SilverSouth/'+name+'.fbx',blenderModel=True,modelScale=[1,1],rotationY=0,modelHeight=0,source='Art/Blender/SilverSouth/'+name+'.blend',entrances=len(h['entrances']),stats=stat))
 print('SILVER_BUILT',id,a,stat,flush=True)
for a,h in G.items():
 if a=='7a':continue
 render_build(a,h)
(D/'manifest-residential.json').write_text(json.dumps(rend,ensure_ascii=False,indent=2))
render_build('7a',G['7a'])
(D/'manifest.json').write_text(json.dumps(rend,ensure_ascii=False,indent=2))
