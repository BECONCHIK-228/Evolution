"""Blender background authoring tool for three separate Unity overrides; one draw material per LOD."""
import sys,pathlib,math,json,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).parent));from layout import *
from mathutils import Vector
import bpy
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
quadindices=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def uv(px,py):return px/2048,1-py/2048
def flat(key):
 i=list(COLOURS).index(key); x=814+(i%8)*136+56; y=1360+(i//8)*96+38;return [uv(x-3,y+3),uv(x+3,y+3),uv(x+3,y-3),uv(x-3,y-3)]
def tex(e,s,h):
 a,b,c,d=e['atlas'];return uv(a+(c-a)*s/e['L'],d-(d-b)*h/29.5)
class Batch:
 def __init__(self):self.v=[];self.f=[];self.uv=[];self.vi={}
 def add(self,v,u,n):
  vs=[Vector(p) for p in v]; cross=(vs[1]-vs[0]).cross(vs[2]-vs[0])
  if cross.length<1e-8:return
  if cross.dot(Vector(n))<0:vs.reverse();u=list(reversed(u))
  ind=[]
  for p in vs:
   p=tuple(round(float(x),6) for x in p)
   if p not in self.vi:self.vi[p]=len(self.v);self.v.append(p)
   ind.append(self.vi[p])
  if len(set(ind))!=len(ind):return
  self.f.append(ind);self.uv.append(u)
 def end(self,name,mat):
  m=bpy.data.meshes.new(name);m.from_pydata(self.v,[],self.f);m.materials.append(mat);m.update()
  u=m.uv_layers.new(name='Map'); 
  for p,coords in zip(m.polygons,self.uv):
   for j,xy in zip(p.loop_indices,coords):u.data[j].uv=xy
  o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
def normal(e):
 a=point(e,0,0,0);b=point(e,0,1,0);return Vector(b)-Vector(a)
def face(B,e,a,b,c,h,d,key=None,us=None):
 if b-a<.00015 or h-c<.00015:return
 ss=[(a,c),(b,c),(b,h),(a,h)];B.add([point(e,s,d,z) for s,z in ss],us or (flat(key) if key else [tex(e,s,z) for s,z in ss]),normal(e))
def box(B,e,a,b,di,do,c,h,key):
 if min(b-a,do-di,h-c)<.00015:return
 pts=[point(e,s,d,z) for z in [c,h] for d in [di,do] for s in [a,b]]; mid=sum((Vector(p) for p in pts),Vector())/8
 for inds in quadindices:
  v=[pts[i] for i in inds];B.add(v,flat(key),sum((Vector(p) for p in v),Vector())/4-mid)
def rod(B,e,s1,d1,z1,s2,d2,z2,r,key='metal'):
 a=Vector(point(e,s1,d1,z1));b=Vector(point(e,s2,d2,z2));v=b-a
 if not v.length:return
 n=v.normalized();p=n.cross(Vector((0,0,1)))
 if p.length<.05:p=n.cross(Vector((1,0,0)))
 p.normalize();q=n.cross(p);cs=[(p*math.cos(j*2*math.pi/6)+q*math.sin(j*2*math.pi/6))*r for j in range(6)]
 for j in range(6):
  i=(j+1)%6;B.add([a+cs[j],b+cs[j],b+cs[i],a+cs[i]],flat(key),cs[j]+cs[i])
def cap(B,raw,h,key,sign):
 vs=[(x,-z,h) for x,z in raw['rings'][0]];B.add(vs,flat(key),(0,0,sign))
def shadow_hull(B,raw):
 # Closed opaque internal backing for rendering only. Its volume blocks pinholes at adjoining facade pieces; no global shadow override.
 pts=[Vector(p) for p in shadow_hull80(raw)]
 for band in range(3):
  for i in range(4):
   j=(i+1)%4;ids=[band*4+i,band*4+j,(band+1)*4+j,(band+1)*4+i]
   q=[pts[idx] for idx in ids]
   outward=(Vector((0,0,-1)) if band==1 else sum((v for v in q),Vector())/4-Vector((0,0,sum(v.z for v in q)/4)))
   B.add(q,flat('gray'),outward)
 B.add(pts[:4],flat('gray'),Vector((0,0,-1)))
 B.add(pts[-4:],flat('gray'),Vector((0,0,1)))
def returns(B,e,s,c,h,a,b,key):
 if min(h-c,abs(b-a))<.001:return
 base=Vector(point(e,s,c,0));tar=Vector(point(e,s+(-1 if b>a else 1),c,0));B.add([point(e,s,a,c),point(e,s,b,c),point(e,s,b,h),point(e,s,a,h)],flat(key),tar-base)
def store(B,C,e,d):
 s=d['s'];z=d['z'];a=s-1.10;b=s+.8;dep=2.15
 # Side cast-metal clad stairs and elevated landing; not a front protruding generic shop module.
 for bt in [B,C]:box(bt,e,a,b,-.015,dep,z-.21,z,'base')
 box(B,e,a,b,-.012,dep,0,z-.21,'base')
 # Light protective equipment cabinet / upper solid gate on landing left; detail in Po Krasote summer photo.
 for bt in [B,C]:box(bt,e,a-.23,a+.08,.28,dep-.15,z,z+.88,'gray')
 box(B,e,a-.28,a+.105,.24,dep-.11,z+.86,z+.92,'silver')
 box(B,e,a-.27,a+.13,dep-.17,dep-.10,z+.02,z+.88,'silver')
 for off in (.29,.68,1.08,1.54):
  box(B,e,a-.25,a-.235,off,off+.018,z+.035,z+.86,'silver')
 # Solid gray slab-panel guard/skirt at outside edge. Same vertical section as stair; slim joints, side rails still clear.
 for i in range(11):
  y=z*(10-i)/11+.025;sa=b+i*.3;sb=sa+.3
  box(B,e,sa,sb,dep-.015,dep+.025,0,max(.016,y-.04),'base')
  if i%2==0 and y>.10:box(B,e,sa+.009,sa+.021,dep+.025,dep+.027,0,y-.06,'gray')
 for i in range(11):
  y=z*(10-i)/11+.025;sa=b+i*.30;sb=sa+.30
  box(B,e,sa,sb,.73,dep,0,y,'silver');box(C,e,sa,sb,.73,dep,-.04,y,'gray')
  box(B,e,sa+.04,sb-.055,.83,dep-.10,y,y+.013,'black')
 for dd in [.76,dep-.06]:
  for sst in (b,b+1.50,b+3.26):rod(B,e,sst,dd,z*(1-(sst-b)/3.35),sst,dd,z*(1-(sst-b)/3.35)+.92,.025)
  for hh in (.55,.93):rod(B,e,b,dd,z+hh,b+3.26,dd,.051+hh,.030)
  for hh in (.56,.92):rod(B,e,a+.12,dd,z+hh,b,dd,z+hh,.026)
 signh=z+2.35;box(B,e,s-1.42,s+1.10,-.04,dep+.16,signh,signh+.47,'silver')
 uvb=lambda xy:[uv(xy[0],xy[3]),uv(xy[2],xy[3]),uv(xy[2],xy[1]),uv(xy[0],xy[1])]
 face(B,e,s-1.42,s+1.10,signh,signh+.44,dep+.164,us=uvb((816,1680,2032,1842)))
 pos=s+.58;box(B,e,pos-.16,pos+.16,dep-.2,dep+.06,0,signh,'gray')
 face(B,e,pos-.14,pos+.14,z+.10,signh-.03,dep+.063,us=uvb((1944,1350,2023,1667)))
 # Return shiny placard on adjacent column face, projecting glyphs top to bottom here also.
 vs=[point(e,pos+.162,dd,hh) for dd,hh in [(dep+.043,z+.1),(dep-.18,z+.1),(dep-.18,signh-.03),(dep+.043,signh-.03)]];B.add(vs,uvb((1944,1350,2023,1667)),Vector(point(e,1,0,0))-Vector(point(e,0,0,0)))
 # Ground panels on this bay stand proud of the structural wall; draw the placard in front of loggia trim.
 box(B,e,s+.54,s+1.43,.335,.363,z+.70,z+2.13,'black')
 face(B,e,s+.55,s+1.42,z+.71,z+2.12,.365,us=uvb((816,1848,1640,2024)))

 # Door glass inset backing and five slim metal frame profiles.
 box(B,e,s-.54,s+.48,-.015,.15,z,z+2.12,'silver');face(B,e,s-.46,s+.405,z+.08,z+2.04,.154,'light');face(B,e,s-.396,s+.336,z+.82,z+1.98,.158,'blue');box(B,e,s+.32,s+.355,.155,.210,z+.85,z+1.18,'silver')
 for rz in (z+.79,z+1.49):face(B,e,s-.43,s+.39,rz,rz+.035,.159,'silver')
def simpledoor(B,C,e,d):
 s,z,dep,w=d['s'],d['z'],d['d'],d['w'];ann=d['kind']=='annex';clip='yellow' if ann else 'cream'
 box(B,e,s-w*.54,s+w*.54,-.08,.61 if ann else .13,0,z+2.32,clip)
 depth=.62 if ann else .14;box(B,e,s-.52,s+.52,depth,depth+.045,z,z+2.08,'silver');face(B,e,s-.45,s+.44,z+.045,z+2.02,depth+.05,'door');face(B,e,s-.39,s+.38,z+1.02,z+1.91,depth+.052,'blue');box(B,e,s+.26,s+.31,depth+.05,depth+.12,z+.75,z+1.06,'silver');box(B,e,s-.81,s-.64,depth-.08,depth+.045,z+1.04,z+1.20,'black')
 for bt in (B,C):
  box(bt,e,s-w/2,s+w/2,.01,dep-.38,0,z,'base');box(bt,e,s-w/2,s+w/2,dep-.38,dep,0,z/2,'gray')
 box(B,e,s-w*.60,s+w*.60,-.04,dep*.89,z+2.28,z+2.48,clip);box(B,e,s-w*.63,s+w*.63,-.06,dep*.91,z+2.48,z+2.53,'metal')
 if ann:
  box(B,e,s-w*.51,s-w*.43,.48,dep*.85,z,z+2.28,'silver');box(B,e,s+w*.43,s+w*.51,.48,dep*.85,z,z+2.28,'silver')
 else:
  for ss in (s-w*.45,s+w*.45):
   rod(B,e,ss,.05,z+1.90,ss,dep*.69,z+2.29,.032)
def build(k):
 bpy.ops.wm.read_factory_settings(use_empty=True);raw,edges=house(k);nm=label(k);H=29.5
 mat=bpy.data.materials.new('Q7684_'+nm+'_PaintedFacade');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.79
 atlas=ROOT/'textures'/(nm+'_Facade.png');img=bpy.data.images.load(str(atlas));node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=img;mat.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
 B=Batch();F=Batch();C=Batch()
 for e in edges:
  L=e['L'];face(F,e,0,L,-.025,H,0);face(C,e,0,L,-.08,H,0,'gray')
  for j,(a,b,kind) in enumerate(e['bays']):
   dep=.34 if kind=='loggia' else 0
   # Atlas-painted wall surrounding true recessed window apertures; no hidden faces behind the openings.
   wins=[z for z in e['windows'] if z[-1]==j]
   cuts=list(wins)
   # Sculpt the salon door aperture through the projecting cream cladding. An overlay in the door plane would be hidden from the street.
   for od in e['doors']:
    if od['kind']!='commercial':continue
    ds=od['s'];z=od['z'];la=max(a,ds-.52);lb=min(b,ds+.465)
    if lb>la:
     cuts.append((la,lb,z,z+2.105))
     if dep>.157:
      returns(B,e,la,z,z+2.105,.149,dep,'silver');returns(B,e,lb,z,z+2.105,dep,.149,'silver')
      for hv,sg in [(z,1),(z+2.105,-1)]:B.add([point(e,sx,dd,hv) for sx,dd in [(la,.149),(lb,.149),(lb,dep),(la,dep)]],flat('gray'),(0,0,sg))
   plinth=(k=='80' and e['axis']==2)
   levels=sorted(set([-.025,H]+([.91] if plinth else [])+[q for z in cuts for q in z[2:4]]))
   if plinth:
    B.add([point(e,ss,dd,.91) for ss,dd in [(a,-.37),(b,-.37),(b,dep),(a,dep)]],flat('gray'),(0,0,-1))
    if a>.01:box(B,e,a-.12,a+.12,-.38,dep-.09,-.02,.91,'base')
   for lo,hi in zip(levels,levels[1:]):
    row=[z for z in cuts if z[2]<=(lo+hi)/2<z[3]];s=a;df=(-.37 if plinth and hi<=.91 else dep)
    for z in sorted(row):
     aa,bb=z[0:2];face(B,e,s,aa,lo,hi,df);s=max(s,bb)
    face(B,e,s,b,lo,hi,df)
   if dep:
    returns(B,e,a,-.025,H,0,dep,'cream' if k!='82А' else 'salmon');returns(B,e,b,-.025,H,dep,0,'cream' if k!='82А' else 'salmon')
    box(B,e,a,b,-.055,dep+.068,H-.062,H+.03,'cap')
   for a1,b1,c,h,_,cnt,typ,fl,jj in wins:
    rec=dep-(.095 if typ=='loggia' else .115);face(B,e,a1,b1,c,h,rec)
    returns(B,e,a1,c,h,rec,dep,'base');returns(B,e,b1,c,h,dep,rec,'gray')
    for hv,sg in [(c,1),(h,-1)]:
     vs=[point(e,sx,dx,hv) for sx,dx in [(a1,rec),(b1,rec),(b1,dep),(a1,dep)]];B.add(vs,flat('silver' if sg>0 else 'gray'),(0,0,sg))
    # Fine projecting lower sill; window panes/muntins and curtains in the atlas prevent thousands of renderers.
    if typ!='loggia':box(B,e,a1-.025,b1+.025,dep-.006,dep+.060,c-.043,c-.016,'silver')
  for d in e['doors']:
   if d['kind']=='commercial':store(B,C,e,d)
   else:simpledoor(B,C,e,d)
  # Roof coping/conditional low-rise rusty metal lifts seen on satellite.
  box(B,e,.01,L-.01,-.17,.055,H-.10,H+.13,'cap')
  if e['axis']==0:
   for dd in e['doors']:
    if dd['kind']!='residential':continue
    s=dd['s'];box(B,e,s-1.85,s+1.85,-5.7,-2.5,H,H+1.5,'cream')
    box(F,e,s-1.85,s+1.85,-5.7,-2.5,H,H+1.53,'cream');box(B,e,s-1.97,s+1.97,-5.84,-2.38,H+1.50,H+1.60,'roof')
    box(B,e,s-.55,s+.55,-2.5,-2.48,H+.69,H+1.16,'black')
  if e['L']>45:
   for i in range(int(e['L']/15)):
    z=.63+(2+(i*3+e['i'])%6)*2.85;ss=min(e['L']-1.2,(i+.47)*15);box(B,e,ss-.33,ss+.33,.34,.65,z,z+.43,'silver')
    face(B,e,ss-.19,ss+.19,z+.07,z+.34,.657,'gray')
    for v in range(3):face(B,e,ss-.18,ss+.18,z+.13+.057*v,z+.145+.057*v,.659,'silver')
 if k=='80':
  for bt in [B,F]:shadow_hull(bt,raw)
 for bt in [B,F,C]:cap(bt,raw,H,'roof',1)
 cap(C,raw,-.08,'gray',-1)
 obs=[bt.end(nm+s,mat) for bt,s in [(B,'_LOD0'),(F,'_LOD1'),(C,'_Collision')]]
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];target=ROOT/'models'/(nm+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 triang=lambda o:sum(len(poly.vertices)-2 for poly in o.data.polygons)
 return dict(address='проспект Шахтёров '+k,name=nm,id=raw['id'],osmWay=raw['osmWay'],pivot={'x':raw['pivot'][0],'y':0,'z':raw['pivot'][2]},height=H,footprint=[dict(x=x,y=z) for x,z in raw['rings'][0]],footprintWorld=[[round(raw['pivot'][0]+x,4),round(raw['pivot'][2]+z,4)] for x,z in raw['rings'][0]],entrances=entry_manifest(k),fbxPath=str(target.relative_to(ROOT)),fbxSHA256=sha(target),meshStats={o.name:{'vertices':len(o.data.vertices),'triangles':triang(o)} for o in obs},materials=[{'name':mat.name,'baseColor':[1,1,1,1],'albedoPath':str(atlas.relative_to(ROOT)),'metallic':0,'smoothness':.21}],atlasSHA256=sha(atlas))
import os
only=os.environ.get('Q7684_REBUILD')
if only and (ROOT/'integration_manifest.json').exists():
 prev=json.loads((ROOT/'integration_manifest.json').read_text())['models'];by={m['name']:m for m in prev};by[label(only)]=build(only);models=[by[label(k)] for k in SPECS]
else:models=[build(k) for k in SPECS]
manifest=dict(schema=1,placementConvention={'blenderModel':True,'yaw':0,'scale':[1,1,1],'offset':[0,0,0],'fbxAxisForward':'-Z','fbxAxisUp':'Y','bakeAxisConversion':False,'useFileScale':True,'globalScale':1,'addColliders':False,'collisionSuffix':'_Collision','collisionRendererEnabled':False,'collisionType':'MeshCollider'},models=models)
(ROOT/'integration_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print('STATS',[(m['name'],m['meshStats']) for m in models])
