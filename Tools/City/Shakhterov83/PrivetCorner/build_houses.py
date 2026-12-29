"""Reconstructed exterior assets for Shakhterov 83 / 83A (original geometry + procedural material maps).
No street pictures used as textures. Coordinates measured from the exact game footprint.
Run with Blender -b -t 4 --python build_houses.py -- 83|83A .
"""
import bpy,math,random,json,sys,os
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,sqrt
from collections import defaultdict
W=Path(__file__).parent.resolve()
key=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '83'
ID='89918276608' if key=='83' else '89918270464'
address='83' if key=='83' else '83А'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.unit_settings.system='METRIC'
J=json.loads((W/'snap/raw'/f'House_{ID}-source.json').read_text())
ring=[Vector((v['x'],v['y'])) for v in J['rings'][0]['vertices']]
roofraw=[Vector((v['x'],v['y'])) for v in J['roof']]
dst=W/'stage'
texroot=dst/'Game/Assets/City/Buildings/Textures/Shakhterov83'
fontpath=Path(os.environ.get('S83_FONT_DIR',W))
fonts={'n':bpy.data.fonts.load(str(fontpath/'DejaVuSans.ttf')),'b':bpy.data.fonts.load(str(fontpath/'DejaVuSans-Bold.ttf')),'c':bpy.data.fonts.load(str(fontpath/'DejaVuSansCondensed-Bold.ttf')),'i':bpy.data.fonts.load(str(fontpath/'DejaVuSans-BoldOblique.ttf')),'s':bpy.data.fonts.load(str(fontpath/'DejaVuSerif-Bold.ttf'))}
for f in fonts.values():f.pack()
def srgb(c):
 return tuple((p/12.92 if p<.04045 else ((p+.055)/1.055)**2.4) for p in c)
Mats={};manifest={}
def material(k,c,metal=0.,rough=.55,tex=None,smooth=None,em=0.,alpha=1.):
 n='S'+('83_' if key=='83' else '83A_')+k
 m=bpy.data.materials.new(n);m.use_nodes=True;m.diffuse_color=(*srgb(c),alpha);m.metallic=metal;m.roughness=rough
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*srgb(c),1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 bs.inputs['Alpha'].default_value=alpha
 if em:bs.inputs['Emission Color'].default_value=(*srgb(c),1);bs.inputs['Emission Strength'].default_value=em
 entry={'name':m.name,'baseColor':[*srgb(c),alpha],'metallic':metal,'smoothness':(1-rough if smooth is None else smooth),'emission':em,'emissionColor':[*[v*em for v in srgb(c)],1.0],'alpha':alpha}
 if tex:
  a=texroot/(tex+'_Albedo.png');nn=texroot/(tex+'_Normal.png')
  ti=nt.nodes.new('ShaderNodeTexImage');ti.image=bpy.data.images.load(str(a),check_existing=True);ti.image.pack()
  mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*srgb(c),1);nt.links.new(ti.outputs['Color'],mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
  normal=nt.nodes.new('ShaderNodeTexImage');normal.image=bpy.data.images.load(str(nn),check_existing=True);normal.image.colorspace_settings.name='Non-Color';normal.image.pack()
  bm=nt.nodes.new('ShaderNodeNormalMap');bm.inputs['Strength'].default_value=.48;nt.links.new(normal.outputs['Color'],bm.inputs['Color']);nt.links.new(bm.outputs['Normal'],bs.inputs['Normal'])
  entry['albedoPath']=str(a.relative_to(dst/'Game'));entry['normalPath']=str(nn.relative_to(dst/'Game'));entry['normalStrength']=.48;entry['normalScale']=.48
 Mats[k]=m;manifest[m.name]=entry;return k
# Texture colors use white-ish tint; PBR receives real map color. Physical material alternatives
# for visible individual windows have subdued saturated/pale colors and variable opacity.
for a in [
 ('wall',(1,1,1),.01,.76,'S83_RoughPlaster'),
 ('wallSide',(.96,.97,.98),.01,.78,'S83_RoughPlaster'),
 ('balcony',(1,1,1),.02,.76,'S83_BalconyConcrete'),
 ('balconyDark',(.84,.84,.83),.02,.80,'S83_BalconyConcrete'),
 ('lightbrick',(1,1,1),.01,.79,'S83A_SilicateBrick'),
 ('redbrick',(1,1,1),.01,.79,'S83_WeatheredRedBrick'),
 ('redbrickDark',(.84,.85,.85),.01,.83,'S83_WeatheredRedBrick'),
 ('base',(1,1,1),.01,.82,'S83_PlasterBase'),
 ('roof',(1,1,1),.01,.84,'S83_RoofFelt'),
 ('granite',(1,1,1),.05,.64,'S83_GreyGranite'),
 ('plinthDark',(.21,.22,.21),.02,.68,None),
 ('seam',(.20,.20,.17),0,.87,None),
 ('reveal',(.37,.37,.31),.02,.83,None),
 ('black',(.105,.119,.122),.1,.55,None),
 ('cream',(.88,.87,.82),.02,.46,None),
 ('pvc',(.88,.89,.86),.02,.36,None),
 ('pvcOld',(.71,.70,.65),.04,.47,None),
 ('wood',(.40,.27,.19),.04,.57,None),
 ('darkWood',(.27,.23,.21),.02,.69,None),
 ('aluminum',(.63,.65,.66),.44,.36,None),
 ('metalGreen',(.19,.36,.25),.25,.47,None),
 ('metalIvory',(.64,.65,.60),.22,.47,None),
 ('metalBrown',(.35,.29,.24),.22,.48,None),
 ('glass1',(.29,.39,.45),.23,.16,None),
 ('glass2',(.42,.49,.52),.20,.17,None),
 ('glass3',(.53,.57,.57),.22,.20,None),
 ('glass4',(.23,.29,.31),.20,.16,None),
 ('glassTan',(.43,.43,.38),.13,.22,None),
 ('curtain',(.79,.80,.76),.05,.38,None),
 ('curtainGrey',(.65,.66,.64),.04,.32,None),
 ('steelBlue',(.29,.38,.43),.20,.53,None),
 ('steelBrown',(.28,.225,.185),.20,.50,None),
 ('yellowGold',(.78,.61,.09),.55,.31,None),
 ('shopWhite',(.85,.87,.87),.21,.39,None),
 ('shopSlate',(.31,.33,.32),.14,.42,None),
 ('shopRed',(.72,.08,.08),.18,.41,None),
 ('shopBlue',(.07,.24,.55),.18,.44,None),
 ('shopTurquoise',(.025,.85,.88),.06,.55,None),
 ('shopOrange',(.88,.26,.04),.16,.43,None),
 ('shopWine',(.58,.12,.19),.22,.42,None),
 ('shopGreen',(.20,.49,.34),.20,.43,None),
 ('signWhite',(.94,.94,.89),.02,.42,None),
 ('signRed',(.79,.07,.07),.13,.42,None),
 ('signYellow',(.94,.68,.18),.10,.42,None),
 ('address',(.018,.28,.59),.20,.41,None),
 ('light',(.86,.82,.67),.05,.35,None),
 ('pipe',(.36,.38,.37),.45,.46,None),
 ('collision',(.2,.8,.2),0,.6,None),
 ]:material(*a)
material('shopGlass',(.36,.47,.49),.22,.15,alpha=.58)
material('entranceGlass',(.34,.42,.45),.12,.15,alpha=.50)
# Some materials share true glass-alpha; Unity importer remaps via manifest.
rng=random.Random(831987 if key=='83' else 831981)
batches={};meshStats=defaultdict(int);thresholds=[];labelInfos=defaultdict(list);exportLabelRanges=[]
def add(group,m,verts,faces,uvs=None,rev=False):
 # Structural collections remain separately editable and semantic at Blender level.
 name=group+'__'+m
 b=batches.setdefault(name,{'m':m,'group':group,'v':[],'f':[],'uv':[]})
 off=len(b['v']);b['v'].extend([tuple(v) for v in verts])
 for i,f in enumerate(faces):
  ff=list(f[::-1] if rev else f);b['f'].append([off+x for x in ff])
  if uvs:
   vv=uvs[i][::-1] if rev else uvs[i];b['uv'].append(vv)
  else:
   vs=[Vector(verts[x]) for x in ff];normal=(vs[1]-vs[0]).cross(vs[2]-vs[0])
   n=(max(range(3),key=lambda q:abs(normal[q])) if normal.length>.000001 else 2)
   axes=tuple(i for i in range(3) if i!=n)
   b['uv'].append([(v[axes[0]]/2.5,v[axes[1]]/1.8) for v in vs])
 meshStats[group]+=len(faces)
# Project raw Unity local X,Z exactly into Blender local direct x,-z. Native scene uses
# house.Model's pivot and CityChunk mirrors imported prefab (native QA contract).
SIGNX=1
def world(p,z):return Vector((SIGNX*p[0],-p[1],z))
class F:
 def __init__(self,a,b,name):
  self.a=Vector(a);self.b=Vector(b);self.d=self.b-self.a;self.L=self.d.length;self.u=self.d/self.L;self.v=Vector((-self.u.y,self.u.x));self.name=name
 def p(self,t,n,z):return world(self.a+self.u*t+self.v*n,z)
 def xy(self,t,n):
  a=self.a+self.u*t+self.v*n;return [a.x+J['pivot']['x'],a.y+J['pivot']['z']]
 def rect(self,g,m,a,b,z0,z1,n=0,scale=(2.5,1.8)):
  if b-a<.0005 or z1-z0<.0005:return
  vv=[self.p(a,n,z0),self.p(b,n,z0),self.p(b,n,z1),self.p(a,n,z1)]
  # Outward face, reverse canonical t-up ordering because X,-Z coordinate handedness.
  u0=a/scale[0];u1=b/scale[0];v0=z0/scale[1];v1=z1/scale[1]
  add(g,m,vv,[[0,1,2,3]], [[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]],rev=(SIGNX==1))
 def box(self,g,m,a,b,n0,n1,z0,z1):
  if min(b-a,n1-n0,z1-z0)<.0001:return
  v=[self.p(t,n,z) for z in(z0,z1) for n in(n0,n1) for t in(a,b)]
  faces=[[0,2,3,1],[4,5,7,6],[0,1,5,4],[1,3,7,5],[3,2,6,7],[2,0,4,6]]
  # coordinates t,n,z have negative determinant under SIGNX=1.
  add(g,m,v,faces,rev=(SIGNX==1))
 def pbox(self,g,m,t,n,z,wt,wn,h):self.box(g,m,t-wt/2,t+wt/2,n-wn/2,n+wn/2,z-h/2,z+h/2)
 def ppoly(self,g,m,t0,t1,zz):
  # Extruded polygonal railing/chamfered balcony fins, cross section in inward/height plane.
  N=len(zz);v=[self.p(t,n,z) for t in (t0,t1) for n,z in zz]
  fs=[list(range(N-1,-1,-1)),list(range(N,2*N))]+[[i,(i+1)%N,(i+1)%N+N,i+N]for i in range(N)]
  area=sum((x[0]*y[1]-y[0]*x[1]) for x,y in zip(zz,zz[1:]+zz[:1]))*.5
  add(g,m,v,fs,rev=((area>0)==(SIGNX==1)))
 def facadepoly(self,g,m,n0,n1,xy):
  # x-height polygon, thin 3D logo / facade emblem.
  nv=len(xy);v=[self.p(t,n,z) for n in(n0,n1) for t,z in xy]
  fs=[list(range(nv)),list(range(2*nv-1,nv-1,-1))]+[[i,i+nv,(i+1)%nv+nv,(i+1)%nv] for i in range(nv)]
  # first face should point external -n; canonical t,z face in handedness-reversed basis points +n
  area=sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(xy,xy[1:]+xy[:1]))
  add(g,m,v,fs,rev=((area>0)==(SIGNX==1)))
 def rod(self,g,m,A,B,r,N=8):
  a=self.p(*A);b=self.p(*B);v=(b-a);q=v.to_track_quat('Z','Y')
  vv=[a+q@Vector((r*cos(k*2*pi/N),r*sin(k*2*pi/N),0)) for k in range(N)]+[b+q@Vector((r*cos(k*2*pi/N),r*sin(k*2*pi/N),0)) for k in range(N)]
  fs=[list(range(N-1,-1,-1)),list(range(N,2*N))]+[[k,(k+1)%N,(k+1)%N+N,k+N]for k in range(N)]
  add(g,m,vv,fs)
 def disk(self,g,m,t,n,z,r,depth=.03,N=20):
  self.facadepoly(g,m,n-depth/2,n+depth/2,[(t+r*cos(k*2*pi/N),z+r*sin(k*2*pi/N)) for k in range(N)])
 def label(self,g,m,body,t,n,z,width,height,font='b',depth=.025,align='CENTER'):
  cu=bpy.data.curves.new(g+'__'+body,'FONT');cu.font=fonts[font];cu.body=body;cu.align_x='CENTER';cu.align_y='CENTER';cu.resolution_u=4;cu.extrude=depth/2
  ob=bpy.data.objects.new(g+'__'+body,cu);S.collection.objects.link(ob);cu.materials.append(Mats[m])
  bpy.context.view_layer.update()
  d=bpy.context.evaluated_depsgraph_get();tmp=ob.evaluated_get(d);me=tmp.to_mesh()
  if not me or not me.vertices:
   if me:tmp.to_mesh_clear()
   bpy.data.objects.remove(ob,do_unlink=True);return
  vs=[v.co.copy() for v in me.vertices];x0=min(v.x for v in vs);x1=max(v.x for v in vs);z0=min(v.y for v in vs);z1=max(v.y for v in vs);xx=(x0+x1)/2;zz=(z0+z1)/2
  vv=[self.p(t-(v.x-xx)*width/max(.001,x1-x0),n-v.z,z+(v.y-zz)*height/max(.001,z1-z0)) for v in vs]
  # font structure t,z,-n transformed via x,-z reverses orientation depending chosen sign.
  # Editable Blender source remains normally readable. Unity projects world X/-Z/H
  # into a left-handed scene; verified native camera showed these labels mirrored.
  # Register ONLY this individual label, then adjust the temporary export mesh at its own
  # fixed center (no sign panel, doorway, physical geometry, or other objects touched).
  name=g+'__'+m
  first=len(batches.get(name,{}).get('v',[])); pf=len(batches.get(name,{}).get('f',[]))
  add(g,m,vv,[list(p.vertices) for p in me.polygons],rev=(SIGNX!=1))
  alt=[tuple(self.p(t+(v.x-xx)*width/max(.001,x1-x0),n-v.z,z+(v.y-zz)*height/max(.001,z1-z0))) for v in vs]
  labelInfos[name].append({'text':body,'center':list(self.p(t,n,z)),'axis':list(Vector((self.u.x,-self.u.y,0))),'start':first,'count':len(alt),'faceStart':pf,'faceCount':len(me.polygons),'vertices':alt})

  tmp.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True)
 def sign(self,g,text0,t,z,w,h,bg,fg,font='b',ratio=.87):
  self.pbox(g,bg,t,-.20,z,w,.16,h)
  self.label(g,fg,text0,t,-.29,z,w*ratio,h*.61,font,.035)
 def seam(self,g,t,z0,z1,n=-.008):self.rect(g,'seam',t-.006,t+.006,z0,z1,n)
# Planar wall grid with real holes around recessed windows. The backside behind glass is dark, not
# a blank tinted overlay on the exterior surface. Large rectangles have physical UV tiling.
def panelrow(f,g,material,a,b,z0,z1,openings,n=0,panel=2.70):
 ops=sorted(openings,key=lambda x:x[0]);points=[a,b]+[x for o in ops for x in o[:2]]
 for j in range(1,math.ceil((b-a)/panel)):points.append(a+j*panel)
 cuts=sorted(set(max(a,min(b,x)) for x in points))
 for l,r in zip(cuts,cuts[1:]):
  mid=(l+r)/2; active=[o for o in ops if o[0]<mid<o[1]]
  if active:
   # One opening per t interval. Skip exact hole.
   lo,hi=active[0][2],active[0][3]
   f.rect(g,material,l+.005,r-.005,z0+.005,min(z1,lo)-.006,n)
   f.rect(g,material,l+.005,r-.005,max(z0,hi)+.006,z1-.005,n)
  else:f.rect(g,material,l+.004,r-.004,z0+.005,z1-.005,n)
 # straight mortar/panel joints and floor slab line: tiny depth, not huge black stripes.
 f.rect(g,'seam',a,b,z0-.007,z0+.005,n+.007)
 for t in cuts[1:-1]:
  active=[o for o in ops if o[0]+.01<t<o[1]-.01]
  if not active:f.seam(g,t,z0,z1,n+.003)
 for a0,b0,l,h in ops:
  if a0<a or b0>b: continue
  f.box(g,'reveal',a0-.035,a0,0,.19,l,h)
  f.box(g,'reveal',b0,b0+.035,0,.19,l,h)
  f.box(g,'reveal',a0,b0,0,.19,h,h+.033)
  f.box(g,'reveal',a0,b0,0,.19,l-.033,l)
  f.rect(g,'black',a0,b0,l,h,.198)
def win(f,g,a,b,z0,z1,depth=.10,style='pvc',idx=0,sill=True,split=True,curtain=False):
 n=depth
 f.box(g,'black',a,b,n+.028,n+.055,z0,z1)
 w=b-a;H=z1-z0;frame=.055 if w<1.6 else .062
 mat=style
 for xx in(a+frame/2,b-frame/2):f.pbox(g,mat,xx,n,z0+H/2,frame,.062,H)
 for yy in(z0+frame/2,z1-frame/2):f.pbox(g,mat,(a+b)/2,n,yy,w,.066,frame)
 mid=a+w*(.57 if idx%5==1 else .50)
 panes=[(a+frame,mid-frame*.62),(mid+frame*.62,b-frame)] if split else [(a+frame,b-frame)]
 if split:f.pbox(g,mat,mid,n,z0+H/2,frame*1.13,.065,H-.035)
 for i,(l,r) in enumerate(panes):
  gm=([ 'glass1','glass2','glass3','glass4','glassTan'][((idx+i*3)%17)%5])
  if curtain and (idx+i)%4==0:gm='curtain'
  elif curtain and (idx+i*2)%7==0:gm='curtainGrey'
  f.rect(g,gm,l,r,z0+frame,z1-frame,n+.025)
  if (idx+i)%11==0 and split: # occasional transom and small weather seal
   hh=z0+H*.79;f.box(g,mat,l,r,n-.02,n+.02,hh-.021,hh+.021)
 if sill:
  f.box(g,'aluminum',a-.045,b+.045,-.12,n+.07,z0-.055,z0-.022)
 # visible frame drainage channel and handle, tiny not emphasized.
 if split and w>1.0:f.pbox(g,'aluminum',mid+.065,n-.028,z0+H*.52,.027,.035,.126)
def aircon(f,g,t,z):
 # Bright compressor body, fan mesh / louvers, two brackets + condensation tube.
 f.pbox(g,'pvcOld',t,-.242,z,.70,.34,.49)
 f.disk(g,'black',t-.106,-.416,z,.179,.012,20)
 for k in range(8):
  a=k*2*pi/8;b=a+pi/4
  f.rod(g,'aluminum',(t-.106,-.427,z),(t-.106+.165*cos(a),-.427,z+.165*sin(a)),.009,6)
 for i in range(7):f.pbox(g,'aluminum',t+.225,-.416,z-.16+i*.052,.13,.024,.016)
 for side in (-.22,.22):
  f.rod(g,'pipe',(t+side,-.11,z-.24),(t+side,-.39,z-.24),.020,6)
  f.rod(g,'pipe',(t+side,0,z-.46),(t+side,-.39,z-.24),.017,6)
 f.rod(g,'metalIvory',(t+.35,-.10,z),(t+.53,-.006,z-.48),.013,6)
def plaques(f,g,t,z,rad=.24):
 # 83's characteristic relief medallions beside sloping loggia concrete ribs.
 shape=[(t-rad*.83,z-rad*.49),(t,z-rad),(t+rad*.83,z-rad*.49),(t+rad*.83,z+rad*.52),(t,z+rad),(t-rad*.83,z+rad*.52)]
 f.facadepoly(g,'reveal',-.052,-.007,shape)
 f.facadepoly(g,'balcony',-.067,-.051,[(t+(x-t)*.81,z+(y-z)*.81)for x,y in shape])
def balcony(f,g,a,b,z,storey=2.88,style=0,depth=.87,sculpt=True,last=False,idx=0):
 # Separate balcony slab, steel/brick trim and exact slanted end brackets. The loggia is not
 # a billboard; individual glazed and open variants show actual recess and rail depth.
 slabZ=z+.12;railZ=z+1.02;top=z+storey-.18
 f.box(g,'balconyDark',a-.045,b+.045,-depth-.037,.04,slabZ-.16,slabZ)
 f.box(g,'balcony',a+.04,b-.04,-depth-.007,-depth+.10,slabZ,railZ)
 for x in(a+.12,b-.12):f.box(g,'balcony',x-.065,x+.065,-depth+.10,-.01,slabZ,railZ)
 # A narrow actual exposed red-brick strip below window frame visible repeatedly on house 83.
 if sculpt and (idx+int(z*100))%4!=0:f.box(g,'redbrick',a+.09,b-.09,-depth-.012,-depth+.06,railZ-.13,railZ)
 f.box(g,'balcony',a-.045,b+.045,-depth-.042,.04,top,top+.13)
 if style<3:
  fw=('pvc','wood','darkWood')[style];openingH=top-railZ-.11;NG=4 if b-a>2.65 else 3
  for i in range(NG):
   l=a+.072+(b-a-.144)*i/NG;r=a+.072+(b-a-.144)*(i+1)/NG
   # Directly glazed weathered loggias have 3–4 individual panes, not one flat strip.
   win(f,g,l,r,railZ+.024,top-.036,depth=-depth+.042,style=fw,idx=idx+i*3,sill=False,split=False,curtain=(style==0))
 else:
  f.box(g,'metalBrown',a+.10,b-.10,-depth-.012,-depth+.04,railZ-.02,railZ+.043)
  for i in range(max(2,round((b-a)/.19))):
   x=a+.12+(b-a-.24)*(i+.5)/max(2,round((b-a)/.19))
   f.box(g,'metalBrown',x-.011,x+.011,-depth+.015,-depth+.04,slabZ,railZ)
 if sculpt:
  # Strong hexagon / angular slab cheek exactly the observed Soviet individual-project motif.
  shape=[(-.025,z+.06),(-depth-.02,z+.09),(-depth-.13,z+.52),(-depth-.06,z+1.30),(-depth+.10,z+1.77),(-.01,z+2.10)]
  for x in(a-.055,b+.055):f.ppoly(g,'balcony',x-.19,x+.19,shape)
  if (idx%2)==0:
   for x in(a-.43,b+.43):plaques(f,g,x,z+1.50,.27)
 if last:
  f.box(g,'balcony',a-.24,b+.24,-depth-.32,.10,top+.08,top+.31)
  if sculpt:
   for x in(a-.07,b+.07):
    f.ppoly(g,'balcony',x-.22,x+.22,[(-.06,top+.16),(-depth-.22,top+.19),(-depth-.21,top+.40),(-.30,top+1.01),(.02,top+1.29)])
# Numbered address board, generic only where actual number confirmed. No fictional commercial
# names: retail facade name/art recreated only from public photos/research.
def address_board(f,g,t,z=2.95):
 f.pbox(g,'address',t,-.106,z,.63,.090,.35)
 f.label(g,'signWhite',address,t,-.162,z,.44,.20,'b')
def ramp(f,g,a,b,nOuter,nInner,top,base=.055):
 # Normal coordinates outward are negative. Stair landings and exterior approaches have real
 # slopes and are separately named simplified collision geometry in Unity.
 v=[f.p(t,n,z) for t in(a,b) for n,z in [(nOuter,base),(nInner,base),(nInner,top),(nOuter,base+.045)]]
 fs=[[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[0,1,5,4],[3,7,6,2]]
 add(g,'granite',v,fs,rev=(SIGNX==1))
 add('EntryRamp_Collision','collision',v,fs,rev=(SIGNX==1))
def steps(f,g,t,width,top=.54,outer=1.61,land=.64,treads=3,rail=True,rampside=0):
 a=t-width/2;b=t+width/2
 # Door face at n0, land to -land; top geometry intended to meet project_recon's sidewalk.
 f.box(g,'granite',a,b,-land,.015,.0,top)
 f.box('EntrySteps_Collision','collision',a,b,-land,.015,.0,top)
 for j in range(treads):
  inner=-land-(outer-land)*j/treads;out=-land-(outer-land)*(j+1)/treads;h=top*(treads-(j+1))/(treads+0.0)+top/(treads+1)*.92
  h=max(.045,min(top-.065,h))
  f.box(g,'granite',a,b,out,inner,0,h)
  f.box(g,'granite',a-.022,b+.022,out-.012,out+.05,h-.035,h+.003)
  f.box('EntrySteps_Collision','collision',a,b,out,inner,0,h)
 if rail:
  for x in(a+.10,b-.10):
   m='aluminum'
   f.rod(g,m,(x,-outer+.06,.84),(x,-land+.10,top+.86),.024)
   f.rod(g,m,(x,-land+.10,top+.86),(x,-.06,top+.86),.024)
   for y,h in[(-outer+.10,.08),(-land-.15,top-.12),(-.08,top)]:
    f.rod(g,m,(x,y,h),(x,y,h+.87),.018)
 rp=None
 if rampside:
  # Adjacent metal-assisted short accessible ramp, approximate silhouette only if observed.
  if rampside>0:ra=b+.10;rb=ra+1.04
  else:rb=a-.10;ra=rb-1.04
  ramp(f,g,ra,rb,-outer-.30,-land+.04,top,.035)
  rp={'polygon':[f.xy(ra,-outer-.30),f.xy(rb,-outer-.30),f.xy(rb,-land+.04),f.xy(ra,-land+.04)],'toeWorld':f.xy((ra+rb)/2,-outer-.30),'top':top,'bottom':.080}
 threshold={'address':address,'kind':g,'centreWorld':f.xy(t,-outer),'doorWorld':f.xy(t,0),'width':width,'outer':outer,'top':top,
      'polygon':[f.xy(a,-outer),f.xy(b,-outer),f.xy(b,0),f.xy(a,0)]}
 if rp:threshold['ramp']=rp
 thresholds.append(threshold)
def residential_entry(f,g,t,zTop=.51,style='steelBlue',number=False):
 width=1.78;a=t-width/2;b=t+width/2;z0=zTop+.016;z1=z0+2.20
 # Flat gray/green metal steel doors, small side frames and top light. Not falsely accessible.
 f.box(g,'reveal',a-.12,b+.12,.07,.21,z0-.07,z1+.18)
 f.box(g,style,a,b,-.05,.12,z0,z1)
 f.box(g,'metalIvory',a-.056,a+.033,-.087,.06,z0,z1+.045)
 f.box(g,'metalIvory',b-.033,b+.056,-.087,.06,z0,z1+.045)
 f.box(g,'metalIvory',a,b,-.083,.06,z1-.025,z1+.046)
 f.pbox(g,'black',t-.47,-.103,z0+1.05,.09,.055,.17)
 f.rod(g,'aluminum',(t-.18,-.126,z0+1.01),(t-.18,-.126,z0+1.34),.019,8)
 # concrete canopy with drip edge, modest side brackets, working-sized steps and landing.
 f.box(g,'balcony',a-.51,b+.51,-1.23,.035,z1+.16,z1+.335)
 f.box(g,'pipe',a-.55,b+.55,-1.25,-1.20,z1+.17,z1+.22)
 for x in(a-.35,b+.35):
  f.rod(g,'metalBrown',(x,-.09,z1-.13),(x,-1.07,z1+.156),.025,8)
 f.pbox(g,'light',t,-.48,z1+.13,.34,.16,.055)
 steps(f,g,t,2.38,zTop,outer=1.39,land=.58,rail=True)
 if number:address_board(f,g,t+1.02,z1+.46)
 # Return opening in wall for the actual door group.
 return (a-.06,b+.06,z0,z1+.02)
def stair_windows(f,g,t,zfloor,fh,idx):
 # Smaller vertical stair well lights between floor slabs, realistic alternate half-landings.
 a=t-.61;b=t+.61;z0=zfloor+.94;z1=z0+1.36
 return(a,b,z0,z1)
def group(name):return name
def wall_finish(f,g,h,wallmat='wall',base=.73,ent=()):
 # Stop the foundation/skirting at each actual entrance. A continuous raised strip across a
 # door would incorrectly create an overlapping visual/physics step.
 cuts=[0.,f.L]+[max(0.,min(f.L,e+d)) for e in ent for d in (-1.10,1.10)]
 cuts=sorted(set(cuts))
 for lo,hi in zip(cuts,cuts[1:]):
  if any(abs((lo+hi)/2-e)<1.10 for e in ent):continue
  f.box(g,'base',lo,hi,-.032,.04,.055,base-.12)
  f.box(g,'plinthDark',lo,hi,-.036,.025,.0,.10)
  f.box(g,'balconyDark',lo,hi,-.092,.037,base-.03,base+.075)
 # Narrow roof coping and rain flashing. Top rails will be added to actual flat roof.
 f.box(g,'balcony',0,f.L,-.075,.035,h-.24,h+.10)
 f.box(g,'pipe',0,f.L,-.088,.041,h+.09,h+.138)
def roofrail(f,g,h,dist=2.3):
 # Low thin top perimeter rail characteristic of the front 83. No arbitrary roof tower.
 for n0 in (.13,):
  for z0 in(h+.29,h+.58):f.rod(g,'pipe',(.07,n0,z0),(f.L-.07,n0,z0),.017,6)
  count=max(1,math.ceil(f.L/dist))
  for j in range(count+1):
   t=.08+(f.L-.16)*j/count;f.rod(g,'pipe',(t,n0,h+.11),(t,n0,h+.60),.015,6)
def home_facade(f,g,levels,ground,ent=(),sculpt=False,wallmat='wall',balcony_mode=True,front=False,term=False,storefront_until=0.):
 # Model independent front/rear observations; balcony policy avoids mirroring residential entrance
 # stairwell bays. Last windows differ mechanically instead of duplicating a uniform house texture.
 wall_finish(f,g,ground+levels*2.85,wallmat,.68 if levels==5 else .74,ent)
 L=f.L;fh=2.85
 if front:raise ValueError('commercial main built separately')
 e0=list(ent)
 other=[]; balcony_positions=[]
 # Regular 3.04m rooms on each side, paired 5.4-6.2m balcony windows spaced per actual stretched
 # footprint. Where stairs are known, keep the full-height stairwell free of balconies.
 spacing=3.10 if key=='83' else 3.05
 cells=max(1,round((L-.75)/spacing));step=(L-1.10)/cells
 for i in range(cells):
  t=.55+(i+.50)*step
  if any(abs(t-e)<1.9 for e in e0):continue
  if term:
   # Side ends in original photo plain with small apartment windows or closed, never huge loggias.
   if i%2==1 or L<8:other.append(t)
  elif balcony_mode and ((i%5 in (0,1)) if sculpt else (i%4 in(0,))):
   if t-1.35>.07 and t+1.35<L-.07:balcony_positions.append((t-1.30,t+1.30))
   else:other.append(t)
  else:other.append(t)
 for lev in range(levels):
  zz=ground+lev*fh;op=[]; details=[]; bal=balcony_positions if lev or not e0 or key=='83' else [(a,b)for a,b in balcony_positions if min((abs((a+b)/2-e) for e in e0),default=100)>2.0]
  if lev==0:
   for i,e in enumerate(e0):
    # All documented residential portals on the courtyard side. Number plaque only on one house
    # entrance, no invented apartment/entrance numbers.
    op.append(residential_entry(f,g+'-entrance',e,.43 if key=='83' else .39,('steelBrown','steelBlue','metalGreen')[(i+len(g))%3],number=(i==0 and 'court-center' in g)))
  for i,t in enumerate(other):
   if lev==0 and storefront_until>0 and t-1.<storefront_until:continue
   if lev==0 and ground<.61:z=zz+.94
   else:z=zz+.85
   ww=1.30 if i%6==0 else 1.49
   a=t-ww/2;b=t+ww/2
   if a<.07 or b>L-.07:continue
   if lev==0 and any(abs(t-e)<1.9 for e in e0):continue
   wi=(a,b,z,z+1.39)
   op.append(wi);details.append((*wi,'wood' if (i+lev*2+len(g))%12 in(0,9) else 'pvc' if (i+lev)%5 else 'pvcOld',i+lev*13,True))
   if lev>0 and (i+5*lev+len(g))%31==1 and not term:aircon(f,g,t+.05,z-.39)
  for i,e in enumerate(e0):
   if lev==0:continue
   a,b,z0,z1=stair_windows(f,g,e,zz,fh,i)
   op.append((a,b,z0,z1));details.append((a,b,z0,z1,'pvcOld',i+lev,False))
  for i,(a,b) in enumerate(bal):
   if lev==0 and a<storefront_until:continue
   za=zz+.67;zb=zz+2.55;ww=b-a
   # Two windows/door openings to apartment behind analog real recessed bay.
   aa,bb=a+.20,b-.21
   op.append((aa,bb,za,zb));details.append((aa,bb,za,zb,'pvcOld' if (i+lev)%3 else 'wood',i+lev,False))
   q=(i*17+lev*11+len(g))%13;style=0 if q<7 else 1 if q<10 else 2 if q<12 else 3
   if not (key=='83' and g=='north-outer-6' and (a+b)/2<3.6):
    balcony(f,g+'-balconies',a,b,zz+.05,fh,style,.89 if sculpt else .69,sculpt,last=lev==levels-1,idx=i+lev*7)
  panelrow(f,g,wallmat,0,L,zz,zz+fh,op,panel=2.94 if key=='83' else 3.15)
  for a,b,z0,z1,style,idx,cur in details:win(f,g+'-windows',a,b,z0,z1,depth=.104,style=style,idx=idx,sill=True,curtain=cur)
 # base band and roof coping separately; vertical rain drains are localized to ends where visible.
 if L>8:
  for t in(.38,L-.42):
   for j in range(3): f.rod(g,'pipe',(t,-.08,ground+j*(levels*fh)/3),(t,-.08,ground+(j+1)*(levels*fh)/3),.038,8)
 if key=='83' and sculpt:roofrail(f,g+'-roof',ground+levels*fh)
# Exact street-long F83 facade, individual 2025 shopfronts and the dramatic repeated angular loggias.
def shopfront(f,g,a,b,door,top,facade,brand=None,signBg='shopWhite',signFg='shopBlue',wide=False,accessible=False,second=False,signlines=()):
 # First storey masonry wall may be clad in dark lower granite/white ACP; row of actual openings
 # with sill and metal frames. Different businesses have separate door centers and stoops.
 A=a+.075;B=b-.075;z0=top;doorw=1.20 if B-A<6.2 else 1.76
 dl=door-doorw/2;dr=door+doorw/2
 glassh=2.20 if top>.29 else 2.44
 highs=2.68 if not second else 2.72
 if facade=='plain':
  facade='shopSlate'
 f.box(g,'plinthDark',A,B,-.21,.04,.045,.30)
 f.box(g,facade,A,B,-.145,.03,.30,highs)
 # Insert real glazed shopfront pane subdivisions, facade box is behind but glass remains at
 # architectural plane with reveals. Window side and lower frames appear true metal.
 for l,r in [(A+.28,dl-.18),(dr+.18,B-.28)]:
  if r-l<.42:continue
  n=max(1,round((r-l)/1.62))
  for i in range(n):
   x0=l+i*(r-l)/n;x1=l+(i+1)*(r-l)/n
   win(f,g+'-glass',x0,x1,max(.45,top+.15),highs-.13,-.19,'aluminum',idx=i+int(a*5),sill=False,split=False,curtain=False)
 # Doors and handles: glass in front of shallow kiosk dark reveal, closed collision as project.
 for i in range(2 if doorw>1.45 else 1):
  x=dl+i*doorw/(2 if doorw>1.45 else 1);xx=dl+(i+1)*doorw/(2 if doorw>1.45 else 1)
  win(f,g+'-glass',x+.014,xx-.014,top+.026,top+2.13,-.238,'aluminum',idx=i+int(a),sill=False,split=False)
  f.rod(g,'aluminum',(door+(-.17 if i==0 else .17),-.304,top+.89),(door+(-.17 if i==0 else .17),-.304,top+1.26),.018,8)
 # Sign frieze is thin independent building-mounted geometry; no generic large fake adverts.
 if brand:
  # Give every raised emblem its own reserved area, so logos never cover the name.
  if brand in ('ДЕРЖАВА','Я+АПТЕКА','Хлебная','КомиссионТорг') or (brand=='ПРИВЕТ ИЗ СИБИРИ' and g.startswith('North_')):
   reserved=1.10
  elif brand=='ШВЕЙНЫЕ МАШИНЫ':
   reserved=1.25
  else:reserved=0.
  font='s' if brand=='КРАСОТКА' else 'i' if brand in ('Триумф','Хлебная') else 'b'
  f.pbox(g+'-sign',signBg,(A+B)/2,-.20,highs+.30,B-A-.04,.16,.57)
  f.label(g+'-sign',signFg,brand,(A+B+reserved)/2,-.29,highs+.30,(B-A-reserved)*.89,.57*.61,font,.035)
  if signlines:
   for i,line in enumerate(signlines):
    f.label(g+'-sign',signFg,line,(A+B)/2,-.300,highs+.30+(i-.5)*.18,(B-A)*.77,.135,'c')
 elif second:f.pbox(g,facade,(A+B)/2,-.19,highs+.28,B-A,.16,.51)
 if second:
  # 'Красотка' has an unusually large second level glazed showcase above the golden frieze;
  # fill that strip independently of the adjacent residential balcony rows.
  f.box(g,'shopWhite',A,B,-.122,.034,3.20,3.66)
  width=B-A;cols=max(2,round(width/2.44));w=width/cols
  for i in range(cols):win(f,g+'-upper-shop',A+.045+i*w,A+.045+(i+1)*w-.09,3.70,5.75,-.16,'aluminum',i,sill=False,split=False)
  f.box(g,'shopWhite',A,B,-.13,.025,5.75,6.04)
 # Threshold/steps exact visible outside, some accessible ramp where observed. Photo dark red-grey
 # foot steps with stainless rails are separately physically collidable.
 steps(f,g+'-entrance',door,min(doorw+1.05,max(2.34,B-A-.4)),top,outer=1.62 if top>.29 else 1.12,land=.64 if top>.29 else .57,treads=3 if top>.29 else 2,rail=True,rampside=(-1 if accessible else 0))
def front83(f):
 L=f.L
 # Distinct six-level avenue elevation. Commercial row spans frontage; 5 residential floors
 # above, except the two-floor apparel showcase. Source photos 2025 and public house passport.
 gf=3.22;fh=2.85;walltop=gf+5*fh
 # Physical side boundaries chosen from the sequence visible in street panoramas; measured
 # OSM front width is unchanged, shop module boundaries approximate where obscured.
 # Confirmed branding and white/grey/metallic colour treatment by panos; no map pins disguised as signs.
 # Southernmost panel remains residential, as confirmed by opposite-side street panoramas.
 panelrow(f,'Avenue_SouthPlain','wall',0,8.9,.05,gf,[(2.0,3.55,.93,2.38),(5.63,7.17,.93,2.38)],panel=2.9)
 win(f,'Avenue_SouthPlain',2.0,3.55,.93,2.38,.10,'pvcOld',1);win(f,'Avenue_SouthPlain',5.63,7.17,.93,2.38,.10,'pvc',5)
 shopSpecs=[
 (8.90,18.75,14.55,.42,'shopSlate',None,'shopWhite','shopWine',True,False),
 (18.75,24.70,21.98,.43,'shopWhite','WILDBERRIES','shopWhite','shopWine',True,False),
 (24.70,31.00,27.90,.43,'shopWhite','ДЕРЖАВА','shopWhite','shopRed',False,False),
 (31.00,36.10,33.20,.38,'shopWhite','НЕДВИЖИМОСТЬ','shopWhite','shopBlue',False,False),
 (36.10,48.55,38.50,.59,'shopWhite','КРАСОТКА','yellowGold','shopWine',False,True),
 (48.55,53.35,50.92,.51,'base','ШВЕЙНЫЕ МАШИНЫ','shopWine','signYellow',False,False),
 (53.35,59.45,56.12,.49,'shopWhite','Я+АПТЕКА','shopWhite','signRed',False,False),
 (59.45,65.60,62.15,.42,'shopOrange',None,'shopWhite','shopGreen',False,False),
 (65.60,73.20,70.88,.38,'shopSlate','Хлебная','darkWood','signWhite',False,False),
 (73.20,L-.18,77.88,.30,'shopSlate','ПРИВЕТ ИЗ СИБИРИ','shopTurquoise','signWhite',False,False)]
 for i,(a,b,d,top,c,brand,bg,fg,ada,two) in enumerate(shopSpecs):
  if brand=='ПРИВЕТ ИЗ СИБИРИ':continue
  shopfront(f,'Avenue_Shop_%02d'%(i+1),a,b,d,top,c,brand,bg,fg,second=two,accessible=ada)
  # Small door-side branding and logos explicitly visible in 2025 panorama.
  if 'ДЕРЖАВА'==brand:
   t=a+.73
   f.facadepoly('RetailEmblems','shopBlue',-.335,-.285,[(t-.28,3.18),(t+.28,3.18),(t+.22,2.83),(t,2.68),(t-.22,2.83)])
   f.label('RetailEmblems','signWhite','Д',t,-.35,2.985,.29,.26,'b')
  elif 'Я+АПТЕКА'==brand:
   t=a+.53
   f.disk('RetailEmblems','shopRed',t,-.35,2.98,.27,.030)
   f.pbox('RetailEmblems','signWhite',t,-.374,2.98,.28,.036,.08)
   f.pbox('RetailEmblems','signWhite',t,-.375,2.98,.08,.037,.30)
  elif brand=='ШВЕЙНЫЕ МАШИНЫ':
   f.pbox('RetailEmblems','shopWine',a+.55,-.26,2.98,1.08,.12,.58)
   f.label('RetailEmblems','signYellow','ТОВАРЫ',a+.55,-.333,3.081,.91,.118,'c')
   f.label('RetailEmblems','signYellow','ДЛЯ РУКОДЕЛИЯ',a+.55,-.333,2.885,.91,.135,'c')
  elif brand=='Хлебная':
   t=a+.72
   f.disk('RetailEmblems','signWhite',t,-.335,2.99,.245,.023,24)
   f.rod('RetailEmblems','darkWood',(t,-.355,2.81),(t,-.355,3.17),.014,6)
   for k in range(3):
    f.rod('RetailEmblems','darkWood',(t,-.355,2.93+k*.067),(t+.095,-.355,2.97+k*.067),.012,6)
    f.rod('RetailEmblems','darkWood',(t,-.355,2.93+k*.067),(t-.095,-.355,2.97+k*.067),.012,6)
   for k in range(7):
    x=a+.17+k*(b-a-.34)/6
    f.rod('RetailEmblems','pipe',(x,-.27,2.65),(x,-.27,2.46),.009,6)
    f.pbox('RetailEmblems','light',x,-.27,2.45,.036,.038,.045)
  elif brand=='ПРИВЕТ ИЗ СИБИРИ':
   for l,r in [(a+.23,d-.95),(d+.95,b-.24)]:
    for x in [l+i*.29 for i in range(math.floor((r-l)/.29))]:
     z=.83+(int(x*10)%2)*.10
     f.rod('RetailEmblems','signWhite',(x,-.237,z),(x+.18,-.237,z+.25),.012,6)
     f.rod('RetailEmblems','signWhite',(x+.18,-.237,z+.25),(x+.29,-.237,z+.07),.012,6)
  elif brand is None and a>55:
   f.pbox('RetailEmblems','shopWhite',(a+b)/2,-.20,3.005,b-a-.1,.12,.52)
   for k in range(6):
    x=a+.53+k*(b-a-1.06)/5
    f.disk('RetailEmblems',['shopGreen','shopOrange','shopRed','shopBlue','shopOrange','shopGreen'][k],x,-.28,3.00,.112,.016,12)
 # Concrete balcony standing rhythm. Each pair at one distinct module separated by a two-window
 # solid vertical pier. Specific glazed/open variants deliberately differ like the photographed facade.
 # Panorama from distant carriageway allowed counting five groups: 4 paired and last triple.
 stacks=[[14.,18.],[28.,32.],[43.,47.],[55.,59.],[70.,74.,77.]]
 quiet=[3.9,7.7,22.30,25.12,36.2,39.07,50.65,63.14,66.30,81.40]
 for lev in range(5):
  z=gf+lev*fh;op=[];details=[]
  for group0,centres in enumerate(stacks):
   for bi,c in enumerate(centres):
    p,q=c-1.49,c+1.49
    if lev==0 and 36.1<c<48.55:continue
    za=z+.64;zb=z+2.57
    op.append((p+.15,q-.15,za,zb));details.append((p+.15,q-.15,za,zb,'pvc' if (lev+bi)%3 else 'wood',bi+group0*3+lev*11,False))
    code=(group0*11+lev*7+bi*5)%14;style=0 if code<7 else 1 if code<10 else 2 if code<13 else 3
    if group0==3 and lev in(2,3) and bi==1:style=3
    if group0==4 and bi in (1,2):avenue_bowed_loggia(f,p,q,z+.04,lev,bi)
    else:balcony(f,f'Avenue_Balcony_{group0+1:02d}',p,q,z+.04,fh,style,1.04,True,last=lev==4,idx=group0*8+lev*3+bi)
  for i,t in enumerate(quiet):
   if lev==0 and 35.8<t<48.9:continue
   ww=1.35 if i%4==0 else 1.53;a1=t-ww/2;b1=t+ww/2
   q0=z+.86;q1=q0+1.37
   op.append((a1,b1,q0,q1));details.append((a1,b1,q0,q1,'wood' if (i+lev)%10==0 else 'pvc',i+lev*13,True))
   if (i+lev*3)%17==2:aircon(f,'Avenue_SmallEquipment',t,q0-.32)
  # Large two-storey showcase must be physically unclipped by underlying balcony openings: cut
  # first residential band where upper retail is, leaving all other stories intact.
  if lev==0:op.append((36.10,48.55,z+.01,z+fh-.01))
  panelrow(f,'Avenue_Wall', 'wall',0,L,z,z+fh,op,panel=2.78)
  for a,b,z0,z1,style,idx,cur in details:win(f,'Avenue_Windows',a,b,z0,z1,.104,style,idx,True,True,cur)
 # First narrow horizontal architectural seam, upper edge, cap and dark rain-water guard.
 f.box('Avenue_Roof','balcony',0,L,-.145,.035,walltop-.22,walltop+.16)
 f.box('Avenue_Roof','pipe',0,L,-.137,.044,walltop+.147,walltop+.198)
 roofrail(f,'Avenue_Roof',walltop,.0+2.28)
 # Actual corner building label on wall near the shop fascia.
 address_board(f,'Avenue_Address',37.65,5.75)
 # Thin plated AC wall add-ons and corners, no artificial street object.
 # At north side wall, Ovum small grey yellow oval directly around corner (done separately).
 return walltop
def clp(pts,origin,inside,lim,test):
 # Clip a polygon in raw local game (x,z) against the transverse depth line.
 res=[]
 for a,b in zip(pts,pts[1:]+pts[:1]):
  va=(a-origin).dot(inside)-lim;vb=(b-origin).dot(inside)-lim
  ina=(va<=.00001 if test<0 else va>=-.00001);inb=(vb<=.00001 if test<0 else vb>=-.00001)
  if ina:res.append(a)
  if ina!=inb:res.append(a+(b-a)*(-va/(vb-va)))
 return res
def roofpoly(pts,z,g,m='roof',collision=False):
 if len(pts)<3:return
 vv=[world(p,z) for p in pts]
 # ensure top normal facing up.
 area=sum(a.x*b.y-a.y*b.x for a,b in zip(pts,pts[1:]+pts[:1]))
 rev=(area*SIGNX>0)
 add(g,m,vv,[list(range(len(vv)))],rev=rev)
 if collision:add('HouseRoof_Collision','collision',vv,[list(range(len(vv)))],rev=rev)
def wall_collision(f,H):
 # All exterior structural surfaces exact in plan and closed from player perspective.
 f.box('HouseWall_Collision','collision',0,f.L,.018,.13,.0,H)
def roof_vents(origin,U,V,boxes,H,g):
 # Low brick roof-service stacks with galvanized caps, small rounded pipe covers. Only
 # conservative positions on flat roof; never high fictitious towers or exaggerated chimneys.
 for i,(u,v) in enumerate(boxes):
  e=F(origin+U*u+V*v,origin+U*(u+1)+V*v,g)
  e.box(g,'wallSide',-.43,.45,-.34,.32,H,H+.78+(i%3)*.10)
  e.box(g,'pipe',-.5,.52,-.40,.38,H+.78+(i%3)*.10,H+.85+(i%3)*.10)
  e.box(g,'black',-.29,.29,-.37,-.31,H+.42,H+.68)
  for j in range(6):e.box(g,'pipe',-.28,.28,-.393,-.365,H+.43+j*.043,H+.45+j*.043)

# Focused reconstructed storefront from Nov 2025 card photos, and rounded upper
# loggia stack visible above the entrance. No photograph used as an asset.
import bisect
class CPath:
 def __init__(self,f0,f1,tangent,offset,side0,side1,small_offset=.24):
  # Quarter-arc at the exact 89.98-degree exterior corner, with smoothly
  # tapering wings matching adjacent non-target facade offsets.
  self.f0=f0;self.f1=f1;self.C=f0.b;u=f0.u;v=f0.v;self.u=u;self.v=v
  self.r=tangent+offset;self.L0=side0-tangent;self.L1=side1-tangent
  points=[];arc_index0=None;arc_index1=None
  def blend(a):return a*a*(3-2*a)
  N=max(2,math.ceil(self.L0/.30))
  for i in range(N+1):
   t=i/N;d=small_offset+(offset-small_offset)*blend(t);points.append(self.C-u*(side0-self.L0*t)-v*d)
  arc_index0=len(points)-1
  N=max(10,math.ceil(self.r*pi/2/.28))
  for i in range(1,N+1):
   q=i/N*pi/2;points.append(self.C-u*tangent+v*tangent+self.r*(u*sin(q)-v*cos(q)))
  arc_index1=len(points)-1
  N=max(2,math.ceil(self.L1/.30))
  for i in range(1,N+1):
   t=i/N;d=offset+(small_offset-offset)*blend(t);points.append(self.C+f1.u*(tangent+self.L1*t)-f1.v*d)
  self.ps=points;self.ss=[0.]
  for a,b in zip(points,points[1:]):self.ss.append(self.ss[-1]+(b-a).length)
  self.L=self.ss[-1];self.arc0=self.ss[arc_index0];self.arc1=self.ss[arc_index1];self.mid=(self.arc0+self.arc1)/2
 def raw0(self,s):
  s=min(self.L,max(0.,s));i=max(0,min(len(self.ss)-2,bisect.bisect_right(self.ss,s)-1));t=(s-self.ss[i])/max(1e-8,self.ss[i+1]-self.ss[i]);return self.ps[i].lerp(self.ps[i+1],t)
 def tangent(self,s):
  a=self.raw0(max(0.,s-.045));b=self.raw0(min(self.L,s+.045));u=b-a;return u.normalized()
 def raw(self,s,n=0):
  u=self.tangent(s);return self.raw0(s)+Vector((-u.y,u.x))*n
 def p(self,s,n,z):return world(self.raw(s,n),z)
 def xy(self,s,n):
  a=self.raw(s,n);return [a.x+J['pivot']['x'],a.y+J['pivot']['z']]
 def plane(self,s0,s1,name):return F(self.raw0(s0),self.raw0(s1),name)
 def breakpoints(self,a,b):return sorted(set([a,b]+[s for s in self.ss if a+.00001<s<b-.00001]))
 def sweep(self,g,m,a,b,n0,n1,z0,z1):
  if b-a<.0002:return
  ts=self.breakpoints(a,b);vv=[];ff=[]
  for s in ts:vv.extend([self.p(s,n0,z0),self.p(s,n1,z0),self.p(s,n0,z1),self.p(s,n1,z1)])
  for k in range(len(ts)-1):
   i=4*k;j=i+4;ff.extend([[i,i+1,j+1,j],[i+2,j+2,j+3,i+3],[i,j,j+2,i+2],[j+1,i+1,i+3,j+3]])
  n=len(vv)-4;ff.extend([[1,0,2,3],[n,n+1,n+3,n+2]])
  add(g,m,vv,ff,rev=(SIGNX==1))
 def sign_text(self,g,m,body,s,n,z,width,height,depth=.055):
  # Editable .blend sign reads normally; same per-label chirality correction as
  # earlier calibrated FBX pipeline, mapped along the gently rounded fascia.
  cu=bpy.data.curves.new(g+'__'+body,'FONT');cu.font=fonts['c'];cu.body=body;cu.align_x='CENTER';cu.align_y='CENTER';cu.resolution_u=4;cu.extrude=depth/2
  ob=bpy.data.objects.new(g+'__'+body,cu);S.collection.objects.link(ob);cu.materials.append(Mats[m]);bpy.context.view_layer.update();tmp=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=tmp.to_mesh();vs=[v.co.copy() for v in me.vertices];x0=min(v.x for v in vs);x1=max(v.x for v in vs);z0=min(v.y for v in vs);z1=max(v.y for v in vs);xx=(x0+x1)/2;zz=(z0+z1)/2
  def cv(v,sign):return self.p(s+sign*(v.x-xx)*width/max(.001,x1-x0),n-v.z,z+(v.y-zz)*height/max(.001,z1-z0))
  name=g+'__'+m;first=len(batches.get(name,{}).get('v',[]));pf=len(batches.get(name,{}).get('f',[]));add(g,m,[cv(v,-1) for v in vs],[list(p.vertices)for p in me.polygons],rev=(SIGNX!=1));u=self.tangent(s)
  labelInfos[name].append({'text':body,'center':list(self.p(s,n,z)),'axis':list(Vector((u.x,-u.y,0))),'start':first,'count':len(vs),'faceStart':pf,'faceCount':len(me.polygons),'vertices':[tuple(cv(v,1))for v in vs]})
  tmp.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True)

class WallFollowingPath(CPath):
 """The glass stays on the surveyed two wall planes, 0.18m in front.
 Door and single logo face Shakhterov avenue, not the house-corner bisector.
 """
 def __init__(self,f0,f1,tangent,offset,side0,side1,d=.18):
  self.f0=f0;self.f1=f1;self.C=f0.b;self.u=f0.u;self.v=f0.v
  assert abs(f0.u.dot(f1.u))<.003
  a=self.C-f0.u*side0-f0.v*d; b=self.C+f1.u*side1-f1.v*d
  # Exact miter of two offset supporting lines. Do not bulge toward the street.
  e=self.C-f0.v*d;q=self.C-f1.v*d;det=f0.u.x*f1.u.y-f0.u.y*f1.u.x
  delta=q-e;k=(delta.x*f1.u.y-delta.y*f1.u.x)/det;v=e+f0.u*k
  self.ps=[a,v,b];self.ss=[0.,(v-a).length,(v-a).length+(b-v).length];self.L=self.ss[-1]
  assert abs(self.ss[1]-(side0+d))<.004
  # Door sits in original avenue entrance bay, under the two rounded loggias.
  # t=76.55 retained source line; glass plane t=76.55, n=-0.18.
  self.mid=76.55-(f0.L-side0);self.doorHalf=1.09
  self.arc0=0.;self.arc1=self.ss[1];self.joins=[self.ss[1]]
  assert self.mid-2.7>0 and self.mid+2.25<self.ss[1]
 def cap_to_shell(self):
  # Narrow drip cap from thin fascia directly to the real building wall.
  # No annex canopy. Miter is filled by overlapping two tiny plates.
  self.sweep('Privet_Corner_SealedDeck','roof',0,self.L,.12,.43,3.285,3.299)
  print('R13 WALL LINE 0.18 m; nominal street view glass = n -0.21, fascia = n -0.357m, columns = -0.45m, lengths',self.ss,'door station',self.mid,flush=True)

def leaf_patch(f,g,t,z,r=.069,rot=pi/4,n0=-.032,n1=-.028):
 # Four separate geometric white leaf petals; an alternating lattice gives the
 # distinctive frosted-glass band without photographic texture/copyright asset.
 for k in range(4):
  a=rot+k*pi/2;ux,uy=cos(a),sin(a);vx,vy=-uy,ux
  poly=[]
  for h,w in [(r*.15,0),(r*.58,r*.30),(r*.98,0),(r*.58,-r*.30)]:poly.append((t+ux*h+vx*w,z+uy*h+vy*w))
  f.facadepoly(g,'signWhite',n0,n1,poly)
def frost_band(f,g,l,r):
 # Two and a half staggered rows of opaque white petals, small dark gaps.
 step=.172
 for j,z in enumerate((.575,.735,.895)):
  x=l+.105+(step*.5 if j%2 else 0)
  while x<r-.105:
   leaf_patch(f,g,x,z,.106,pi/4);x+=step

def curved_glass_panel(f,g,lo,hi,z0,z1,mat='glass1',frost=True,door=False):
 # Flat glazing facets with separately modeled gray aluminium rails; window is
 # recessed a few millimetres from painted mullions. No duplicate panel boxes.
 if hi-lo<.08:return
 f.rect(g,mat,lo+.044,hi-.044,z0+.035,z1-.035,.013,scale=(2.0,2.0))
 f.box(g,'black',lo+.012,hi-.012,.056,.105,z0+.012,z1-.012)
 for x in(lo,hi):f.box(g,'aluminum',x-.025,x+.025,-.03,.04,z0,z1)
 for z in(z0,z1):f.box(g,'aluminum',lo+.026,hi-.026,-.03,.04,z-.026,z+.026)
 if frost:frost_band(f,g+'-Frost',lo+.045,hi-.045)
 if door:
  x=hi-.14 if (lo+hi)/2<f.L/2 else lo+.14
  f.rod(g,'aluminum',(x,-.085,z0+.90),(x,-.085,z0+1.31),.015,8)
  f.rod(g,'aluminum',(x,-.055,z0+.90),(x,-.085,z0+.90),.013,8)
  f.rod(g,'aluminum',(x,-.055,z0+1.31),(x,-.085,z0+1.31),.013,8)
  for z in(z0+.22,z1-.26):f.pbox(g,'pipe',lo+.055 if (hi+lo)/2<f.L/2 else hi-.055,-.042,z,.046,.039,.096)

def snow_logo(path,s,z):
 # Raised sixfold turquoise-backed white Siberian snowflake, center hexagonal
 # ring and six stylized sprigs. Approximate geometric recreation from the 2025 card.
 f=path.plane(s-.37,s+.37,'PrivetLogo');c=f.L/2;r=.293
 star=[(c+(r if k%2==0 else r*.77)*cos(pi/6+k*pi/6),z+(r if k%2==0 else r*.77)*sin(pi/6+k*pi/6)) for k in range(12)]
 f.facadepoly('Privet_Corner_Logo','shopTurquoise',-.227,-.174,star)
 for rr in(.066,.108):
  pts=[(c+rr*cos(pi/6+i*pi/3),z+rr*sin(pi/6+i*pi/3)) for i in range(7)]
  for (x,y),(xx,yy) in zip(pts,pts[1:]):f.rod('Privet_Corner_Logo','signWhite',(x,-.238,y),(xx,-.238,yy),.010,6)
 for k in range(6):
  a=pi/2+k*pi/3;ux,uy=cos(a),sin(a);vx,vy=-uy,ux
  A=(c+ux*.108,z+uy*.108);B=(c+ux*.267,z+uy*.267);f.rod('Privet_Corner_Logo','signWhite',(A[0],-.239,A[1]),(B[0],-.239,B[1]),.009,6)
  for q in(.153,.192,.230):
   for sm in(-1,1):
    p=[(c+ux*q,z+uy*q),(c+ux*(q+.023)+vx*sm*.049,z+uy*(q+.023)+vy*sm*.049),(c+ux*(q+.052)+vx*sm*.033,z+uy*(q+.052)+vy*sm*.033),(c+ux*(q+.032),z+uy*(q+.032))];f.facadepoly('Privet_Corner_Logo','signWhite',-.254,-.239,p)
  # tip leaf, like the photographed six-branch decorative flower
  p=[(c+ux*.249,z+uy*.249),(c+ux*.269+vx*.017,z+uy*.269+vy*.017),(c+ux*.291,z+uy*.291),(c+ux*.269-vx*.017,z+uy*.269-vy*.017)];f.facadepoly('Privet_Corner_Logo','signWhite',-.254,-.239,p)

def privet_corner(f0,f1):
 # Bright continuous fascia, original 20.3m retail envelope; taper back to the
 # immediately adjacent Bakery / Commission facade, only this corner replaced.
 p=WallFollowingPath(f0,f1,3.40,1.77,f0.L-73.20,11.50,.18);s=p.mid;p.cap_to_shell()
 doorA=s-p.doorHalf;doorB=s+p.doorHalf
 # A continuous narrow light tile plinth, exactly interrupted at the flat entrance.
 for a,b in ((0,doorA),(doorB,p.L)):
  p.sweep('Privet_Corner_Plinth','shopWhite',a,b,-.023,.135,.185,.305)
  p.sweep('Privet_Corner_Sill','aluminum',a,b,-.045,.04,.305,.352)
 p.sweep('Privet_Corner_MasonryBacking','shopSlate',0,p.L,.16,.28,.19,2.62)
 p.sweep('Privet_Corner_Soffit','black',0,p.L,-.19,.25,2.60,2.70)
 p.sweep('Privet_Corner_ContinuousFrieze','shopTurquoise',0,p.L,-.154,.22,2.70,3.285)
 p.sweep('Privet_Corner_ParapetCap','aluminum',0,p.L,-.165,.23,3.285,3.307)
 # Narrow dark fascia underside shadow line; deliberately not two boxed stores.
 p.sweep('Privet_Corner_TransomTrim','black',0,p.L,-.092,.075,2.565,2.60)
 # Perimeter glazing divided into realistic panels and upper transom. Actual
 # centered doors face the plaza, and adjacent columns conceal panel joints.
 def side_panels(a,b,n0):
  n=max(1,round((b-a)/1.20));cuts=[a+(b-a)*i/n for i in range(n+1)]
  for i in range(n):
   f=p.plane(cuts[i],cuts[i+1],'PrivetPanel');mat=('glass1','glass2','glass1','glass4')[(i+n0)%4];curved_glass_panel(f,'Privet_Corner_Vitrines',.0,f.L,.35,2.11,mat,True);curved_glass_panel(f,'Privet_Corner_Transoms',.0,f.L,2.136,2.555,'glass2',False)
 for a,b,seed in ((.025,doorA,0),(doorB,p.L-.025,2)):
  cuts=[a]+[j for j in p.joins if a+.02<j<b-.02]+[b]
  for i,(l,r) in enumerate(zip(cuts,cuts[1:])):side_panels(l,r,seed+i)
 # Chord, not a curved glass leaf: real pair of near-flush doors, transom and frame.
 f=p.plane(doorA,doorB,'PrivetEntrance');D=f.L;curved_glass_panel(f,'Privet_Corner_Entrance',0,D/2,.225,2.11,'glass1',True,True);curved_glass_panel(f,'Privet_Corner_Entrance',D/2,D,.225,2.11,'glass1',True,True);curved_glass_panel(f,'Privet_Corner_EntranceTransom',0,D,2.136,2.555,'glass2',False)
 # Low threshold above measured .165-.178m approach; underside overlaps it. No stairs.
 f.box('Privet_Corner_Threshold','plinthDark',-.05,D+.05,-.135,.19,.140,.225)
 f.box('EntrySteps_Collision','collision',-.05,D+.05,-.135,.19,.140,.225)
 # Glass line physically closes the exterior; no new interior or pass-through void.
 p.sweep('PrivetShopWall_Collision','collision',0,p.L,.072,.16,.2,2.60)
 for off in(-1.78,1.78):
  cs=s+off;fcl=p.plane(cs-.34,cs+.34,'PrivetColumn');c=fcl.L/2
  fcl.box('Privet_Corner_Columns','shopWhite',c-.27,c+.27,-.245,.085,.19,2.415)
  fcl.box('Privet_Corner_Columns','aluminum',c-.273,c+.273,-.247,-.228,.985,.995)
  # Chamfered projecting square capital as photographed.
  fcl.ppoly('Privet_Corner_Capitals','shopWhite',c-.47,c+.47,[(-.29,2.48),(-.245,2.415),(.085,2.415),(.145,2.48),(.18,2.605),(-.32,2.605)])
  for t in (c-.16,c+.16):
   fcl.disk('Privet_Corner_BaseVents','aluminum',t,-.254,.295,.050,.024,12);fcl.disk('Privet_Corner_BaseVents','black',t,-.270,.295,.033,.020,12)
 # One clear sign, only at entrance. Retain source readability and corrected FBX chirality.
 p.sign_text('Privet_Corner_SingleSign','signWhite','ПРИВЕТ ИЗ СИБИРИ',s+.36,-.188,2.995,3.65,.32,.066);snow_logo(p,s-2.25,2.995)
 # Storefront-end closure panels join the exact neighbors without altering them.
 for a in(0,p.L-.045):p.sweep('Privet_Corner_EndClosure','shopSlate',a,min(p.L,a+.045),-.175,.30,.19,2.70)
 # Physical threshold manifest uses the outer lip and central door exactly.
 t=D/2;threshold={'address':address,'kind':'Privet_Corner_Entrance-flat','centreWorld':f.xy(t,-.135),'toeWorld':f.xy(t,-.135),'doorWorld':f.xy(t,0.),'thresholdWorld':f.xy(t,0.),'width':D+.10,'outer':.135,'top':.225,'bottom':.140,'flatThreshold':True,'polygon':[f.xy(-.05,-.135),f.xy(D+.05,-.135),f.xy(D+.05,.19),f.xy(-.05,.19)]};thresholds.append(threshold);threshold['outward']=[float(-f.v.x),float(-f.v.y)]
 # Native probe contract from exact authored path and threshold; all rays in world X/Z.
 probes=[]
 for f0a in (.12,.28,.50,.72,.88):
  u0=p.L*f0a;orig=p.xy(u0,-1.05);tar=p.xy(u0,.072);dx=tar[0]-orig[0];dz=tar[1]-orig[1];ln=math.hypot(dx,dz)
  for y in (.70,1.65):probes.append(dict(label=f"Privet arc {f0a:.2f} {y:.2f}",mesh="PrivetShopWall_Collision",origin=[orig[0],y,orig[1]],direction=[dx/ln,0,dz/ln],distance=ln,tolerance=.025))
 for off in (-.72,0.,.72):
  for n in (-.09,.075):
   x,y=f.xy(D/2+off,n);probes.append(dict(label=f"Privet flat threshold {off:.2f} {n:.2f}",mesh="EntrySteps_Collision",origin=[x,1.3,y],direction=[0,-1,0],height=.225,distance=1.3-.225,tolerance=.006))
 (W/"privet-physics-probes.json").write_text(json.dumps({"rays":probes,"removedEntries":["Avenue_Shop_10-entrance","North_Shop_01-entrance"],"threshold":threshold},ensure_ascii=False,indent=2))
 print('PRIVET_CORNER',p.L,'center',threshold,'arc',p.arc0,p.arc1,flush=True)
 # Exact lower facade ray and view contract: avenue entrance along real facade.
 X,Y=f.xy(D/2,0.); ux,uy=-f.v.x,-f.v.y; tx,ty=f.u.x,f.u.y
 def cam(name,offset,dist,h,aim=1.8):
  return {'name':name,'eye':[X+tx*offset+ux*dist,h,Y+ty*offset+uy*dist], 'look':[X,aim,Y]}
 views=[cam('01-avenue-face-13',0,12,2.0),cam('02-avenue-oblique-13',6.9,10,2.25),cam('03-north-edge-13',11.3,6.6,2.6),cam('04-avenue-facade-overhead',4.,10.,11.,3.2)]
 (W/'r13-contract.json').write_text(json.dumps({'doorWorld':[X,Y],'toeWorld':threshold['toeWorld'],'outward':threshold['outward'],'thresholdTopM':.225,'viewContracts':views,'maxGlazingProjectionM':.21,'maxFriezeProjectionM':.345,'maxColumnProjectionM':.47,'streetFacadePlane':[[f0.a.x+J['pivot']['x'],f0.a.y+J['pivot']['z']],[f0.b.x+J['pivot']['x'],f0.b.y+J['pivot']['z']]],'northFacadePlane':[[f1.a.x+J['pivot']['x'],f1.a.y+J['pivot']['z']],[f1.b.x+J['pivot']['x'],f1.b.y+J['pivot']['z']]]},indent=2))

class BPath(CPath):
 # A shallow convex loggia on ONE avenue wall, not a 90-degree wrap.
 # Outer endpoints are fixed to the previous bay edges; centre bow ~29cm.
 def __init__(self,f,a,b,d=.91,bow=.29):
  self.ps=[]
  for i in range(19):
   u=i/18;t=a+(b-a)*u;n=-d-bow*sin(pi*u)
   self.ps.append(f.a+f.u*t+f.v*n)
  self.ss=[0.]
  for p0,p1 in zip(self.ps,self.ps[1:]):self.ss.append(self.ss[-1]+(p1-p0).length)
  self.L=self.ss[-1];self.arc0=0.;self.arc1=self.L;self.mid=self.L/2

def avenue_bowed_loggia(f,a,b,z,lev,bi):
 # Nov 2025 card photo #38: the curved bay stack is in front of the avenue,
 # several metres before a plain right-angle building corner. Two adjacent
 # gently faceted concrete balconies share the native architectural end fins.
 q=BPath(f,a,b);g='Privet_Avenue_BowedLoggia_%s_%02d'%(('A' if bi==1 else 'B'),lev+1)
 slab=z+.12;rail=z+1.02;top=z+2.67
 q.sweep(g,'balconyDark',0,q.L,-.043,1.30,slab-.16,slab)
 q.sweep(g,'balcony',0,q.L,-.014,.102,slab,rail)
 q.sweep(g,'balconyDark',0,q.L,-.033,.125,rail-.095,rail-.055)
 q.sweep(g,'balcony',0,q.L,-.045,1.30,top,top+.13)
 q.sweep(g,'pipe',0,q.L,-.047,.10,top+.111,top+.142)
 N=4
 style='pvc' if lev in (0,1,3) or (lev==2 and bi==1) else 'wood'
 for i in range(N):
  ff=q.plane(q.L*i/N,q.L*(i+1)/N,g);mat=('glass2','glass1','glass3','glass2')[(i+lev+bi)%4]
  ff.rect(g,mat,.035,ff.L-.035,rail+.035,top-.036,.018)
  ff.rect(g,'black',.025,ff.L-.025,rail+.012,top-.015,.105)
  for x in(0,ff.L):ff.box(g,style,x-.029,x+.029,-.032,.053,rail,top)
  for zz in(rail+.02,top-.02):ff.box(g,style,.028,ff.L-.028,-.032,.053,zz-.025,zz+.025)
 # Direct returns back to the existing wall and the original angular fins.
 for x in(a+.05,b-.05):
  f.box(g,'balcony',x-.065,x+.065,-.91,.045,slab,rail)
 for x in(a-.055,b+.055):
  f.ppoly(g,'balcony',x-.19,x+.19,[(-.025,z+.06),(-.96,z+.09),(-1.06,z+.52),(-.99,z+1.30),(-.81,z+1.77),(-.01,z+2.10)])
 if lev==4:
  q.sweep(g,'balcony',0,q.L,-.21,1.33,top+.08,top+.31)
  for x in(a-.07,b+.07):
   f.ppoly(g,'balcony',x-.22,x+.22,[(-.06,top+.16),(-1.13,top+.19),(-1.12,top+.40),(-.30,top+1.01),(.02,top+1.29)])

if key=='83':
 Fmain=F(ring[6],ring[10],'avenue')
 Hfront=front83(Fmain);Hwing=.56+5*2.85
 # Exact ring boundary of the courtyard three wings. Shared stair placement relative to the
 # source house contour: 3 north wing + 4 central + 3 south wing = 10 documented entries.
 fs=[
  (F(ring[0],ring[1],'north-end'),'north-end',5,[],False,'wallSide',False,True),
  (F(ring[1],ring[2],'court-north'),'court-north',5,[6.72,20.05,33.41,46.76],True,'wall',True,False),
  (F(ring[2],ring[3],'court-center'),'court-center',5,[9.20,27.7,46.05],True,'wall',True,False),
  (F(ring[3],ring[4],'court-south'),'court-south',5,[6.08,18.26,30.45],True,'wall',True,False),
  (F(ring[4],ring[5],'south-end'),'south-end',5,[],False,'wallSide',False,True),
 ]
 D=14.58
 def depth(p):return (p-Fmain.a).dot(Fmain.v)
 # Split both long external flanks at the front mass to preserve 5 floors on wings.
 for a,b,pref in [(ring[5],ring[6],'south-outer'),(ring[10],ring[0],'north-outer')]:
  da,db=depth(a),depth(b);v=a+(b-a)*((D-da)/(db-da))
  for x,y in[(a,v),(v,b)]:
   high=6 if depth((x+y)/2)<D else 5
   fs.append((F(x,y,pref),pref+'-'+str(high),high,[],True,'wall',True,False))
 for f,g,lev,ents,sculpt,wm,bal,term in fs:
  shop_until=f.L if g=='north-outer-6' else (37.6-D if g=='north-outer-5' else 0.)
  home_facade(f,g,lev,.56 if lev==5 else .36,ents,sculpt,wm,bal,False,term,storefront_until=shop_until)
  wall_collision(f,.56+lev*2.85)
 # Central courtyard wall at D14.58 actually behind the higher front mass, add upper floor
 # structurally and a row of smaller residential windows. Roof step is not an invented additional wing.
 center=F(ring[2],ring[3],'upper-court')
 z0=Hwing;z1=Hfront
 if z1-z0>.15:
  upper=[];nb=max(1,round(center.L/3.2))
  for i in range(nb):
   x=(i+.5)*center.L/nb; upper.append((x-.61,x+.61,z0+.80,z0+2.05))
  panelrow(center,'UpperCourtWall','wall',0,center.L,z0,z1,upper,panel=3.04)
  for i,(l,r,lo,hi) in enumerate(upper):
   win(center,'UpperCourtWindows',l,r,lo,hi,.05,'pvc',i,True)
  center.box('RoofStepWall_Collision','collision',0,center.L,.018,.12,z0,z1)
 for t0,t1 in[(0.,13.53),(68.94,Fmain.L)]:
  f=F(Fmain.a+Fmain.v*D+Fmain.u*t1,Fmain.a+Fmain.v*D+Fmain.u*t0,'RoofStep')
  f.rect('RoofStepWall','wallSide',0,f.L,Hwing,Hfront,.0)
  f.box('RoofStepWall_Collision','collision',0,f.L,.03,.11,Hwing,Hfront)
 wall_collision(Fmain,Hfront)
 for i in range(0,len(roofraw),3):
  poly=roofraw[i:i+3]
  roofpoly(clp(poly,Fmain.a,Fmain.v,D,-1),Hfront,'Avenue_FlatRoof',collision=True)
  roofpoly(clp(poly,Fmain.a,Fmain.v,D,1),Hwing,'Wing_FlatRoof',collision=True)
 roof_vents(Fmain.a,Fmain.u,Fmain.v,[(7+14*i,6.2+(i%2)*2.1)for i in range(6)],Hfront,'Avenue_RoofService')
 roof_vents(Fmain.a,Fmain.u,Fmain.v,[(5.5,22),(7.5,35),(6.1,45),(77.,22),(77.,35),(76.,48),(76.,61)],Hwing,'Wing_RoofService')
 # Independently verified 2025 north exterior: 5 named businesses in this exact order from
 # avenue corner to west. Coordinate in one continuous wall avoids splitting storefronts at roof step.
 f=F(ring[10],ring[0],'north-ground')
 northSpecs=[
  (0.18,11.50,5.75,.30,'shopSlate','ПРИВЕТ ИЗ СИБИРИ','shopTurquoise','signWhite',False),
  (11.50,17.4,14.38,.40,'shopWine','КомиссионТорг','shopRed','signYellow',False),
  (17.40,27.15,21.20,.43,'shopSlate','Триумф','shopSlate','signWhite',False),
  (27.15,35.65,29.88,.42,'shopWhite',None,'shopWhite','shopBlue',True),
  (35.65,37.60,36.64,.36,'shopSlate',None,'shopSlate','shopSlate',False)]
 for i,(a,b,d,top,c,brand,bg,fg,ada) in enumerate(northSpecs):
  if i==0:continue
  if i!=4:
   shopfront(f,'North_Shop_%02d'%(i+1),a,b,d,top,c,brand,bg,fg,accessible=ada)
  else:
   # The Ovum sign is observed separately; no separate doorway is invented where photography
   # doesn't establish one.
   f.box('North_Shop_05','plinthDark',a,b,-.21,.04,.045,.30)
   f.box('North_Shop_05','shopWhite',a,b,-.145,.03,.30,2.68)
   win(f,'North_Shop_05',a+.19,b-.19,.67,2.56,-.19,'aluminum',40,sill=False,split=True)
  if i==0:
   p=a+.65
   f.disk('North_RetailEmblem','signWhite',p,-.348,2.99,.23,.024,24)
   f.label('North_RetailEmblem','shopTurquoise','С',p,-.369,2.99,.22,.21,'b')
   for l,r in [(a+.25,d-1.0),(d+1.0,b-.25)]:
    for x in [l+k*.35 for k in range(math.floor((r-l)/.35))]:
     f.rod('North_RetailEmblem','signWhite',(x,-.237,.88),(x+.19,-.237,1.10),.011,6)
     f.rod('North_RetailEmblem','signWhite',(x+.19,-.237,1.10),(x+.35,-.237,.89),.011,6)
  elif i==1:
   q=a+.50
   f.disk('North_RetailEmblem','signYellow',q,-.348,2.98,.22,.026,24)
   f.label('North_RetailEmblem','shopRed','К',q,-.372,2.98,.21,.23,'b')
   for t in (a+.28,b-.28):f.pbox('North_RetailEmblem','shopRed',t,-.254,1.72,.43,.09,1.13)
  elif i==2:
   # narrow silver gray frieze with its cursive name, high horizontal cladding seams.
   for h in (.56,.96,1.36,1.76,2.16):f.rect('North_RetailEmblem','plinthDark',a+.19,b-.19,h,h+.016,-.157)
  elif i==3:
   # Two confirmed named boards of the same medical centre. Small coloured medical emblem.
   f.pbox('North_RetailEmblem','shopWhite',a+2.35,-.20,2.95,4.52,.16,.51)
   f.pbox('North_RetailEmblem','shopWhite',b-1.90,-.20,2.95,3.72,.16,.51)
   for k in range(6):
    th=2*pi*k/6;x=a+.46+.105*cos(th);h=2.98+.105*sin(th)
    f.disk('North_RetailEmblem',['shopBlue','shopOrange','shopGreen'][k%3],x,-.304,h,.062,.025,12)
   f.label('North_RetailEmblem','shopBlue','Аве-Медико',a+2.49,-.302,3.037,3.37,.234,'b')
   f.label('North_RetailEmblem','shopBlue','ВРАЧЕБНЫЙ ПРИЕМ',a+2.49,-.302,2.812,3.31,.128,'b')
   f.label('North_RetailEmblem','shopBlue','МЕДИЦИНСКИЕ',b-1.90,-.305,3.048,3.26,.162,'b')
   f.label('North_RetailEmblem','shopBlue','АНАЛИЗЫ',b-1.90,-.305,2.832,2.33,.188,'b')
  elif i==4:
   t=(a+b)/2
   xy=[(t+.74*cos(k*2*pi/36),2.96+.23*sin(k*2*pi/36))for k in range(36)]
   f.facadepoly('OvumSideSign','signYellow',-.35,-.23,xy)
   f.label('OvumSideSign','shopSlate','ОВУМ',t,-.374,2.96,1.05,.26,'b')

 privet_corner(Fmain,F(ring[10],ring[0],'north-ground'))

else:
 # 83A five-story standalone brick residence. Long narrow exact rectangle, beige-gray rough skin,
 # simpler straight rectangular enclosed loggias (Yandex distant views confirmed), not 83's ornate
 # hexagonal ribs. Four entrance slots inferred from 58 flats; note approximation separately.
 H=.54+5*2.85
 Fmain=F(ring[1],ring[2],'front-court')
 facades=[
  (Fmain,'83A_CourtFront',[7.6,22.6,37.7,52.7],True,False),
  (F(ring[2],ring[3],'north-end'),'83A_NorthEnd',[],False,True),
  (F(ring[3],ring[0],'opposite'),'83A_WestRear',[],True,False),
  (F(ring[0],ring[1],'south-end'),'83A_SouthEnd',[],False,True)]
 for f,g,ents,bals,term in facades:
  home_facade(f,g,5,.54,ents,False,wallmat='wallSide' if not term else 'lightbrick',balcony_mode=bals,term=term)
  wall_collision(f,H)
 # Different from 83: pale silicate brick flank reveals, straight vertical bays and small
 # preserved greenish patch of upper loggia cladding, no sculptural hexagon protrusions.
 for f,g,ents,bals,term in facades:
  if term:
   for x in(.25,f.L-.26):f.box(g,'wallSide',x-.075,x+.075,-.033,.023,.70,H-.25)
 roofpoly([*ring],H,'83A_FlatRoof',collision=True)
 roof_vents(Fmain.a,Fmain.u,Fmain.v,[(8.,6.75),(23.,6.60),(38.,6.76),(53.,6.48)],H,'83A_RoofServices')
 address_board(Fmain,'83A_Address',5.22,2.95)
# Native editable collections with batched mesh subsets; clean material names/UV and small draw
# call numbers. Collider-only groups remain editable and separately identifiable.
# Preserve base source objects exactly, despite Blender platform-level floating
# round-off on regenerated rods/fonts. Only the named corner changes.
BASE=Path(os.environ.get('S83_BASE_BLEND',W/'base.blend'))
assert BASE.is_file()
with bpy.data.libraries.load(str(BASE),link=False) as (source,dest):dest.objects=list(source.objects)
loaded=list(dest.objects);baseMeshes={};baseMats=set();baseDatas=[]
for ob in loaded:
 if not ob or ob.type!='MESH':continue
 me=ob.data;baseDatas.append(me)
 for m in me.materials:baseMats.add(m)
 baseMeshes[ob.name]={'v':[tuple(q.co)for q in me.vertices],'f':[list(q.vertices)for q in me.polygons],'uv':[[tuple(me.uv_layers.active.data[j].uv)for j in q.loop_indices]for q in me.polygons]}
for ob in loaded:
 if ob:bpy.data.objects.remove(ob,do_unlink=True)
for me in baseDatas:
 if me.users==0:bpy.data.meshes.remove(me)
# Remove orphan copied mats only, not the live generated Mats registry.
for m in baseMats:
 if m not in Mats.values() and m.users==0:bpy.data.materials.remove(m)
import struct
from collections import defaultdict,deque
def float32(x):return struct.unpack('<f',struct.pack('<f',float(x)))[0]
def coord(v):return tuple(round(float32(x),4)for x in v)
def fkey(B,f):return tuple(sorted(coord(B['v'][i])for i in f))
def filtered_mixed(old,new,expected_new_add=0):
 # Match regenerated subset faces to exact old face geometry, preserving old
 # winding, UVs and vertex values. Remaining only new threshold six faces.
 by=defaultdict(deque)
 for i,f in enumerate(old['f']):by[fkey(old,f)].append(i)
 oldset=set();newids=[]
 for i,f in enumerate(new['f']):
  key=fkey(new,f)
  if by[key]:oldset.add(by[key].popleft())
  else:newids.append(i)
 assert len(newids)==expected_new_add,('unexpected mixed subgroup changes',new.get('group'),len(newids),expected_new_add)
 v=[];faces=[];uv=[];maps={}
 for B,ids,tag in [(old,sorted(oldset),'old'),(new,newids,'new')]:
  for i in ids:
   f=B['f'][i];nf=[]
   for j in f:
    k=(tag,j)
    if k not in maps:maps[k]=len(v);v.append(B['v'][j])
    nf.append(maps[k])
   faces.append(nf);uv.append(B['uv'][i])
 return dict(v=v,f=faces,uv=uv)
restored=0;mixed=[]
for name,b in batches.items():
 bn=b['group'] if '_Collision' in b['group'] else name
 old=baseMeshes.get(bn)
 if old is None:continue
 if name.startswith('Privet_'):continue
 if name.startswith(('north-outer-6-balconies__','Avenue_Balcony_05__')) or bn=='EntrySteps_Collision':
  result=filtered_mixed(old,b,6 if bn=='EntrySteps_Collision' else 0);b.update(result);mixed.append((name,len(result['f'])))
 elif name=='RetailEmblems__signWhite':
  # The discarded old Siberian zig-zags occurred at the end of this exact batch.
  nv,nf=len(b['v']),len(b['f']);assert all(max(f)<nv for f in old['f'][:nf]);b.update(v=old['v'][:nv],f=old['f'][:nf],uv=old['uv'][:nf]);mixed.append((name,len(b['f'])))
 else:
  assert (len(old['v']),len(old['f']))==(len(b['v']),len(b['f'])),('unintended object count change',name)
  b.update(old);restored+=1
 # For preserved preexisting labels, mathematically reflect each original
 # vertex range about its exact facade-centered tangent only in export.
 # New curved label keeps its nonlinear alternate mapping generated separately.
 for r in labelInfos.get(name,[]):
  c=Vector(r['center']);u=Vector(r['axis']).normalized();alt=[]
  for v in b['v'][r['start']:r['start']+r['count']]:
   q=Vector(v);alt.append(tuple(q-2*(q-c).dot(u)*u))
  r['vertices']=alt
print('BASE EXACT RESTORED',restored,'mixed subset groups',mixed,flush=True)

collections={};objects=[]
for name,b in batches.items():
 gn=b['group'];m=b['m']
 iscoll=('_Collision' in gn)
 cName='COLLIDERS (Unity only)' if iscoll else ('03 Roof and fittings' if 'Roof' in gn or 'roof' in gn else '02 Exterior shops and signs' if 'Shop' in gn or 'Retail' in gn or 'Sign' in gn else '01 Facades and architectural parts')
 if cName not in collections:
  c=bpy.data.collections.new(cName);S.collection.children.link(c);collections[cName]=c
 col=collections[cName];mesh=bpy.data.meshes.new(name)
 mesh.from_pydata(b['v'],[],b['f']);mesh.update()
 uv=mesh.uv_layers.new(name='SurfaceUV')
 for p,coords in zip(mesh.polygons,b['uv']):
  for j,uv0 in zip(p.loop_indices,coords):uv.data[j].uv=uv0
 mesh.materials.append(Mats[m])
 ob=bpy.data.objects.new((gn if iscoll else name).replace(' ','_'),mesh);col.objects.link(ob)
 if iscoll:ob.display_type='WIRE';ob.hide_render=True
 objects.append(ob)
# Optimization: split numerous architectural tags into fewer render batches by material and side,
# while preserving native editable object groups as originally constructed in the .blend.
S['Construction']='Шахтёров '+address+' — exact Unity house outline, architectural photo reconstruction, metrics in metres.'
S['ModelOrigin']=str(J['pivot']);S['OriginalId']=ID;S['Refs']='Yandex street panoramic 2025, open house data. No photo textures. Geometry of obscured courtyard facades approximate.'
# Set native scene to a neutral workable view with all geometry intact; only source asset meshes.
art=dst/'Art/Blender/Shakhterov83';art.mkdir(parents=True,exist_ok=True)
fbx=dst/'Game/Assets/City/Buildings'/f'House_{ID}.fbx';fbx.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(art/f'Shakhterov{key}.blend'),compress=True)
# FBX optimized by material and broad building component group, maintaining UV/collision tags.
# Instead of many material meshes for every shop, merge all visible material geometry into one
# mesh per material. Native source remains grouped by architectural element.
# Saved editable .blend keeps named source parts; in temporary export scene release duplicate
# Blender datablock names so collider children in Unity retain exact marker suffix.
for ob in objects:
 if '_Collision' in ob.name:
  ob.data.name='NativeSource__'+ob.data.name
  ob.name='NativeSource__'+ob.name
exp=bpy.data.scenes.new('ExportBatches');bpy.context.window.scene=exp
ms=defaultdict(list)
for name,b in batches.items():
 tag=b['group'] if '_Collision' in b['group'] else 'Visual_'+b['m']
 ms[tag].append((name,b))
rep={'objects':len(objects),'fbxMeshes':len(ms),'vertices':0,'triangles':0,'colliders':[]}
for k,vs in ms.items():
 v=[];faces=[];u=[];names=set()
 for name,b in vs:
  off=len(v);foff=len(faces)
  v.extend(b['v']);faces.extend([[off+x for x in f]for f in b['f']]);u.extend(b['uv']);names.add(b['m'])
  for rr in labelInfos.get(name,[]):
   a=off+rr['start'];z=a+rr['count'];fa=foff+rr['faceStart'];fz=fa+rr['faceCount']
   v[a:z]=rr['vertices']
   for q in range(fa,fz):faces[q].reverse();u[q]=u[q][::-1]
   exportLabelRanges.append({'mesh':k,'text':rr['text'],'vertexStart':a,'vertexCount':rr['count'],'faceStart':fa,'faceCount':rr['faceCount'],'centerBlender':rr['center'],'axisBlender':rr['axis']})

 assert len(names)==1
 m=next(iter(names));me=bpy.data.meshes.new(k);me.from_pydata(v,[],faces);me.update();me.materials.append(Mats[m])
 layer=me.uv_layers.new(name='SurfaceUV')
 for p,ls in zip(me.polygons,u):
  for j,uv0 in zip(p.loop_indices,ls):layer.data[j].uv=uv0
 ob=bpy.data.objects.new(k,me);exp.collection.objects.link(ob)
 rep['vertices']+=len(v);rep['triangles']+=sum(len(f)-2 for f in faces)
 if '_Collision' in k:rep['colliders'].append(k)
bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=False,object_types={'MESH'},use_visible=True,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',use_space_transform=True,bake_space_transform=True,mesh_smooth_type='OFF',use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,path_mode='AUTO',embed_textures=False)
used=set(n for _,b in batches.items() for n in [Mats[b['m']].name])
report={'id':ID,'address':address,'cell':[0,1],'pivot':[J['pivot']['x'],J['pivot']['y'],J['pivot']['z']],'rotationY':0,'modelScale':[1,1],'blenderModel':True,'rawRings':J['rings'],'fbxPath':str(fbx.relative_to(dst)),'blendPath':str((art/f'Shakhterov{key}.blend').relative_to(dst)),'materials':[m for n,m in manifest.items() if n in used and not n.endswith('_collision')],'stats':rep,'entryThresholds':thresholds,'floorCount':6 if key=='83' else 5,'notes':'83 street body 6 levels, 5 in rear wings; 83A 5. Entry dimensions fitted from street photos where visible; court entry placements approximate. Preserve terrain/manual site and all outside vegetation.'}
(W/f'house-{key}-placement.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
(W/f'house-{key}-export-label-ranges.json').write_text(json.dumps(exportLabelRanges,ensure_ascii=False,indent=2))
print('HOUSE_READY',key,rep,'LABELS',len(exportLabelRanges))
