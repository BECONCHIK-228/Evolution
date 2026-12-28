#!/usr/bin/env python3
import bpy, math, sys, json, os, random
from pathlib import Path
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT));from facade_core import *
from mathutils.geometry import tessellate_polygon
SRC=ROOT/'source/raw';OUT=ROOT/'models';PRE=ROOT/'preview';OUT.mkdir(exist_ok=True);PRE.mkdir(exist_ok=True)
# height means principal roof plane/eave height, detailed roof samples are specified below for pitched/split roofs.
MPO={
 'smallA':('606531414016','QuarterEastCourtyard592315834',3.65),
 'nog8':('89918246912','Noginskaya8',28.95),
 'tsim6a':('100378354688','Tsimlyanskaya6A',10.95),
 'tsim6':('100378312704','Tsimlyanskaya6',10.25),
 'annex07':('100378323968','QuarterEastAnnex98025707',4.35),
 'annex90':('100378306560','QuarterEastAnnex98025690',3.85)}

def mat_setup():
 init_materials()
 for args in [
 ('Taupe',(151,143,124),'roughcast_taupe',0,.08,(2.25,2.25)),('Olive',(161,151,131),'roughcast_olive',0,.07,(2.25,2.25)),
 ('Sandy',(186,170,135),'facade_sand',0,.09,(2.3,2.3)),('GrayPlaster',(169,166,157),'facade_gray',0,.09,(2.3,2.3)),('Cream',(206,199,179),'facade_cream',0,.10,(2.3,2.3)),('Sage',(158,169,143),'facade_sage',0,.10,(2.3,2.3)),('BlueGray',(158,170,180),'facade_bluegray',0,.10,(2.3,2.3)),('Basement',(113,107,99),'basement',0,.10,(2.3,2.3)),
 ('MauveTile',(166,115,111),'pink_plinth',0,.1,(2.0,2.0)),('RoofMetalGray',(112,118,118),'roof_metal_gray',.18,.21,(2,3)),('RoofSilverBlue',(152,171,182),'roof_silverblue',.35,.27,(2,3)),('RoofMetalGreen',(76,105,82),'roof_metal_green',.16,.22,(2,3)),('RoofMetalRed',(142,85,78),'roof_metal_red',.15,.22,(2,3)),('RoofFiber',(127,128,119),'roof_fiber',.02,.16,(2,3)),('SheetSilver',(176,178,174),None,.13,.35),('DoorGray',(131,137,135),None,.15,.25),('DoorGreen',(76,103,84),None,.09,.19),('DustPink',(189,147,139),'facade_pink',0,.09,(2.2,2.2)),('DustOchre',(192,177,128),'facade_ochre',0,.09,(2.2,2.2)),('OldWhite',(207,203,191),'facade_cream',0,.1,(2.3,2.3)),('DarkJoint',(99,94,89),None,0,.08),('SignN8',(255,255,255),'addr_nog8',0,.24,(1,1)),('Sign6',(255,255,255),'addr_tsim6',0,.24,(1,1)),('SignCampus',(255,255,255),'campus_sign',0,.25,(1,1))]: material(*args)
 for key,base in [('Taupe','roughcast_taupe'),('Olive','roughcast_olive'),('LightPanels','plaster_light'),('PaleBrick','brick_pale'),('YellowBrick','brick_yellow'),('RedBrick','brick_red'),('GrayBrick','brick_gray'),('Concrete','concrete'),('Roof','roof'),('Sandy','facade_sand'),('GrayPlaster','facade_gray'),('Cream','facade_cream'),('Sage','facade_sage'),('BlueGray','facade_bluegray'),('Basement','basement'),('RoofMetalGray','roof_metal_gray'),('RoofMetalGreen','roof_metal_green'),('RoofMetalRed','roof_metal_red'),('RoofFiber','roof_fiber'),('DustPink','facade_pink'),('DustOchre','facade_ochre')]:
  path=TEX/('QE_'+base+'_normal.png');
  if not path.exists():continue
  mat=MATS[key][0];img=bpy.data.images.load(str(path),check_existing=True);img.colorspace_settings.name='Non-Color';nt=mat.node_tree;te=nt.nodes.new('ShaderNodeTexImage');te.image=img;nn=nt.nodes.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.60;nt.links.new(te.outputs['Color'],nn.inputs['Color']);nt.links.new(nn.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal']);MANIFEST[mat.name]['normalPath']='Textures/QuarterEast/'+path.name;MANIFEST[mat.name]['normalStrength']=.60

def rect_cut(e,s,w,z0,z1):return (s-w/2,s+w/2,z0,z1)
def add_plinth(e,h=.48,key='Basement',door_centers=(),vents=True):
 p=0
 for s,w in sorted(door_centers):
  a=max(0,s-w/2);b=min(e.L,s+w/2);e.quad(p,a,0,h,0,key);p=b
 if p<e.L:e.quad(p,e.L,0,h,0,key)
 if vents:
  for i in range(max(1,round(e.L/10))):
   s=(i+.5)*e.L/max(1,round(e.L/10));
   if any(abs(s-q)<w*.5+.35 for q,w in door_centers):continue
   e.box(s-.22,s+.22,.006,.035,h*.27,h*.67,'VentDark','Fixtures')
   for k in range(3):e.box(s-.20,s+.20,.035,.045,h*.30+k*h*.115,h*.34+k*h*.115,'MetalDark','Fixtures')
def gutter(e,H,count=1):
 positions=[];forbidden=[(a-.20,b+.20) for a,b,*_ in getattr(e,'wall_cuts',[])]+getattr(e,'balc_intervals',[])
 for j in range(count):
  target=(j+.5)*e.L/count;opts=[.24+k*.10 for k in range(max(1,int((e.L-.48)/.1))) if not any(a<.24+k*.1<b for a,b in forbidden) and all(abs(.24+k*.1-u)>1.0 for u in positions)]
  if not opts:continue
  s=min(opts,key=lambda x:abs(x-target));positions.append(s);e.rod(s,.11,.44,s,.11,H-.15,.048,'Metal','Fixtures',8)
  e.rod(s,.11,H-.15,s,.20,H+.01,.048,'Metal','Fixtures',8)
  e.rod(s,.11,.44,s,.25,.25,.048,'Metal','Fixtures',8)
  for h in range(1,int(H),3):e.box(s-.075,s+.075,.012,.12,h,h+.045,'MetalDark','Fixtures')

def weather_patch(e,s0,s1,z0,z1,key='RedBrick',seed=0):
 # Chipped render exposes authentic masonry; irregular faceted edge not a photo/decal silhouette.
 rng=random.Random(seed);L=s1-s0;H=z1-z0;pts=[(s0,z0+H*.20),(s0+L*.08,z0+H*.06),(s0+L*.25,z0+H*.02),(s0+L*.47,z0+H*.09),(s0+L*.72,z0),(s1-L*.06,z0+H*.09),(s1,z0+H*.22),(s1-L*.07,z0+H*.46),(s1-L*.035,z1-H*.13),(s1-L*.26,z1-H*.01),(s0+L*.48,z1),(s0+L*.30,z1-H*.1),(s0+L*.04,z1-H*.18),(s0+L*.09,z0+H*.58)]
 # Subtract exact openings (including reveals) from chipped render triangles; brick never floats over installed glass.
 center=Vector((sum(q[0] for q in pts)/len(pts),sum(q[1] for q in pts)/len(pts)));b=e.model.batch('Weathering')
 cuts=[(a-.035,B+.035,c-.035,d+.035) for a,B,c,d in getattr(e,'wall_cuts',[]) if B>s0 and a<s1 and d>z0 and c<z1]
 xs=sorted(set([s0,s1]+[x for a,B,c,d in cuts for x in (a,B) if s0<x<s1]));zs=sorted(set([z0,z1]+[z for a,B,c,d in cuts for z in (c,d) if z0<z<z1]));O=Vector((0,0));X=Vector((1,0));Y=Vector((0,1))
 for lo,hi in zip(xs,xs[1:]):
  for lz,hz in zip(zs,zs[1:]):
   mid=(lo+hi)/2;mh=(lz+hz)/2
   if any(a<=mid<=B and c<=mh<=d for a,B,c,d in cuts):continue
   for i,p in enumerate(pts):
    q=pts[(i+1)%len(pts)];tri=[center,Vector(p),Vector(q)]
    for ax,v,lower in [(X,lo,False),(X,hi,True),(Y,lz,False),(Y,hz,True)]:
     tri=clip_polygon(tri,O,ax,v,lower)
     if len(tri)<3:break
    if len(tri)>=3:b.add([e.p(x,.003,z) for x,z in tri],key,[(x/2.,z/1.5) for x,z in tri],normal=e.out)

def window_course(e,wall,H,bottom,nfloor,columns,ground_door=None,window_height=1.42,window_width=1.35,story=None,base_key='Basement',lower_paint=None,oldwood=False,blocked=(),trim=False):
 story=story or (H-bottom)/nfloor;cuts=[];wins=[];ground_door=ground_door or []
 if lower_paint:e.wall_paint=[(0,e.L,bottom,min(H,bottom+story),lower_paint)]
 for f in range(nfloor):
  z=bottom+f*story
  z0=z+(story-window_height)*.52;z1=min(H-.24,z0+window_height)
  for i,s in enumerate(columns):
   w=window_width if isinstance(s,(int,float)) else s[1];s=s if isinstance(s,(int,float)) else s[0]
   if f==0 and any(abs(s-d)<dw*.5+w*.5+.12 for d,dw in ground_door):continue
   if (f,i) in blocked:continue
   q=rect_cut(e,s,w,z0,z1);cuts.append(q);wins.append((q,i,f))
 for s,w in ground_door:cuts.append((s-w/2,s+w/2,max(.18,bottom-.20),min(H,.25+2.32)))
 e.openwall(wall,bottom,H,cuts);add_plinth(e,bottom,base_key,ground_door)
 for q,i,f in wins:
  frame='FrameWood' if oldwood and (i+f*3)%8 not in (0,1) else 'FrameIvory';e.window(*q,variant=(i*17+f*3+e.i*8),frame=frame,panes=2 if q[1]-q[0]<1.9 else 3,transom=oldwood or window_height>1.8,sill=True)
 if trim:
  for f in range(1,nfloor):e.seam(bottom+f*story,'Seam')
 return wins

def simple_entry(e,s,w,depth=1.55,threshold=.26):
 e.door(s,w,threshold,True,False,depth)

# Pitched roof partition, with actual sloped surfaces and matching simplified colliders. Coordinates are Blender XY.
def clip_polygon(poly,origin,axis,value,low):
 ans=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=(a-origin).dot(axis)-value;db=(b-origin).dot(axis)-value;ina=da<=1e-6 if low else da>=-1e-6;inb=db<=1e-6 if low else db>=-1e-6
  if ina:ans.append(a)
  if ina!=inb:ans.append(a+(b-a)*(-da/(db-da)))
 out=[]
 for q in ans:
  if not out or (q-out[-1]).length>1e-5:out.append(q)
 if len(out)>2 and (out[0]-out[-1]).length<1e-5:out.pop()
 return out

def tris2(poly):
 p=[Vector((v.x,v.y,0)) for v in poly];return [[Vector((p[v].x,p[v].y)) if isinstance(v,int) else Vector((v.x,v.y)) for v in tri] for tri in tessellate_polygon([p])]

def poly_contains(poly,p):
 yes=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a.y>p.y)!=(b.y>p.y) and p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x:yes=not yes
 return yes

def roof_part(M,poly,eave,rise,along,mat='RoofMetalGray',wall='Taupe',visual=True,roof_names='Roof'):
 poly=[Vector(p) for p in poly];along=Vector(along).normalized();cross=Vector((-along.y,along.x));origin=sum(poly,Vector((0,0)))/len(poly);vals=[(q-origin).dot(cross) for q in poly];lo,hi=min(vals),max(vals);mid=(lo+hi)/2;half=(hi-lo)/2
 def h(p):return eave+rise*max(0,1-abs((p-origin).dot(cross)-mid)/max(.001,half))
 def V(p,z):return (p.x,p.y,z)
 C=M.batch('Collision');R=M.batch(roof_names)
 # roof slopes split exactly along ridge to maintain genuine plane normals, trim included.
 for sub in [clip_polygon(poly,origin,cross,mid,True),clip_polygon(poly,origin,cross,mid,False)]:
  if len(sub)<3:continue
  for tri in tris2(sub):
   xyz=[V(q,h(q)) for q in tri];R.add(xyz,mat,uv=[((q-origin).dot(along)/2.8,(q-origin).dot(cross)/2.0) for q in tri],normal=(0,0,1));C.add(xyz,'Collision',normal=(0,0,1))
 for tri in tris2(poly):C.add([V(q,-.08) for q in tri],'Collision',normal=(0,0,-1))
 # Split rim at ridge intersection: exact closure of gable side face and solid collision.
 # Polygon winding Blender negative; outward is left normal to edge. Use orientation from signed area for safe generalized polygons.
 A=sum(q.x*w.y-w.x*q.y for q,w in zip(poly,poly[1:]+poly[:1]))/2
 for a,b in zip(poly,poly[1:]+poly[:1]):
  u=(b-a).normalized();n=Vector((-u.y,u.x,0))*(1 if A<0 else -1);pts=[a]
  da=(a-origin).dot(cross)-mid;db=(b-origin).dot(cross)-mid
  if da*db<-.00001:pts.append(a+(b-a)*(-da/(db-da)))
  pts.append(b)
  for p,q in zip(pts,pts[1:]):
   z0,z1=h(p),h(q);C.add([V(p,-.08),V(q,-.08),V(q,z1),V(p,z0)],'Collision',normal=n)
   if max(z0,z1)>eave+.003 and visual:
    vs=[V(p,eave),V(q,eave),V(q,z1),V(p,z0)]
    unique=[]
    for vs0 in vs:
     if not unique or (Vector(vs0)-Vector(unique[-1])).length>1e-5:unique.append(vs0)
    if len(unique)>2 and (Vector(unique[-1])-Vector(unique[0])).length<1e-5:unique.pop()
    R.add(unique,wall,normal=n)
   if visual:
    # zinc fascia band follows inclined rake, slight outward drip edge.
    v2=Vector((n.x,n.y))*.045;h0=z0+.015;h1=z1+.015;R.add([V(p+v2,h0-.12),V(q+v2,h1-.12),V(q+v2,h1),V(p+v2,h0)],'MetalDark',normal=n)
 # Ridge seam; slim cap on the physical roof, not another collision layer.
 ridge_pts=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=(a-origin).dot(cross)-mid;db=(b-origin).dot(cross)-mid
  if da*db<0:ridge_pts.append(a+(b-a)*(-da/(db-da)))
 if len(ridge_pts)>=2 and rise>.075:
  ridge_pts.sort(key=lambda q:(q-origin).dot(along));p,q=ridge_pts[0],ridge_pts[-1];d=cross*.07;R.add([V(p-d,eave+rise+.02),V(q-d,eave+rise+.02),V(q+d,eave+rise+.02),V(p+d,eave+rise+.02)],'SheetSilver',normal=(0,0,1))
 M.roofParts=getattr(M,'roofParts',[])+[{'poly':[[float(x),float(y)] for x,y in poly],'origin':[origin.x,origin.y],'cross':[cross.x,cross.y],'mid':mid,'half':half,'eave':eave,'rise':rise}];M.custom_collision=True

def roof_sample(M,p):
 if not getattr(M,'roofParts',[]):return M.H
 P=Vector(p)
 for a in M.roofParts:
  poly=[Vector(q) for q in a['poly']]
  if poly_contains(poly,P):return a['eave']+a['rise']*max(0,1-abs((P-Vector(a['origin'])).dot(Vector(a['cross']))-a['mid'])/a['half'])
 return M.H

def roof_vents(e,H,positions,depth=-2.2,key='BrickBand'):
 for s in positions:
  e.box(s-.33,s+.33,depth-.31,depth+.31,H-.12,H+.66,key,'Roof');e.box(s-.41,s+.41,depth-.36,depth+.36,H+.66,H+.75,'MetalLight','Roof');e.box(s-.24,s+.24,depth+.312,depth+.323,H+.38,H+.60,'VentDark','Roof')

def podium_ramp(e,a,b,d0,d1,za,zb,group='Entrances'):
 # Closed sloping trapezoidal ramp in local frontage direction with exact collision faces.
 pts=[e.p(s,d,h) for hidx in (0,1) for d in (d0,d1) for s,h in ((a,za if hidx else 0),(b,zb if hidx else 0))];faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];center=sum((Vector(p) for p in pts),Vector())/8
 for f in faces:
  vs=[pts[i] for i in f];cn=sum((Vector(p) for p in vs),Vector())/4;n=cn-center;e.model.batch(group).add(vs,'Concrete',normal=n);e.model.batch('Collision').add(vs,'Collision',normal=n)
 for d in (d0+.045,d1-.045):
  e.rod(a,d,za+.77,b,d,zb+.77,.021,'Metal','Entrances');e.rod(a,d,za+.46,b,d,zb+.46,.015,'Metal','Entrances')
  for i in range(max(2,round(abs(b-a)/1.2))+1):
   t=i/max(2,round(abs(b-a)/1.2));s=a+(b-a)*t;z=za+(zb-za)*t;e.rod(s,d,z,s,d,z+.77,.017,'Metal','Entrances')

def vestibule(e,s,w,depth,lev,h,kind='dorm',sign=False,ramp=False):
 a=s-w/2;b=s+w/2;wall='OldWhite' if kind=='dorm' else 'StoreWhite';fdep=depth+.025
 # Opaque side structure, broad bay front with real 3D windows/door frames and small plinth.
 e.box(a,b,0,depth,lev,lev+h,wall,'Entrances');e.box(a,b,0,depth+.07,0,lev,'Concrete','Entrances');e.box(a,b,0,depth+.07,0,lev,'Collision','Collision')
 # Opaque built vestibule body is physically solid; exposed landing remains traversable.
 e.box(a,b,0,depth,lev,lev+h,'Collision','Collision')
 if kind=='dorm':
  for ss in (s-w*.25,s+w*.25):
   e.window(ss-.65,ss+.65,lev,lev+2.05,fdep,10,'FrameIvory',2,False,False);e.box(ss-.64,ss+.64,fdep+.054,fdep+.070,lev,lev+.58,'IvorySheet','Entrances');e.rod(ss+.15,fdep+.075,lev+.88,ss+.15,fdep+.075,lev+1.12,.018,'MetalDark','Entrances',6)
  e.prism(a-.16,b+.16,[(-.03,lev+h+.15),(depth+.18,lev+h-.09),(depth+.18,lev+h-.20),(0,lev+h+.03)],'RoofFiber','Roof')
 else:
  # ACP panel casing and spaced glazed doors, observed gray-white rehab/campus vestibule.
  for i in range(1,round(w/.62)):
   q=a+i*w/round(w/.62);e.quad(q-.006,q+.006,lev+.03,lev+h-.08,depth+.013,'Seam','Entrances')
  for z in (lev+.72,lev+2.42):e.quad(a+.05,b-.05,z-.008,z+.008,depth+.014,'Seam','Entrances')
  n=6;bay=w/n
  for i in range(n):
   x=a+i*bay+.11;X=a+(i+1)*bay-.11;c=lev+.02 if i in (2,3) else lev+.64;e.window(x,X,c,lev+2.50,fdep,3+i,'FrameIvory',1,False,False)
   if i in (2,3):e.box(x,X,fdep+.05,fdep+.07,lev,lev+.54,'IvorySheet','Entrances');e.rod((x+X)/2,fdep+.075,lev+.94,(x+X)/2,fdep+.075,lev+1.18,.021,'MetalLight','Entrances',7)
  for dside in (a,b):
   e.box(dside-.045,dside+.045,.10,depth,lev+.74,lev+2.2,'FrameIvory','Entrances')
  e.box(a-.18,b+.18,-.045,depth+.25,lev+h-.04,lev+h+.15,'MetalDark','Roof')
  if sign:e.sign(a+.40,b-.40,lev+h+.19,lev+h+.75,'SignCampus',depth+.14)
 # Steps and wheelchair ramp: centered access to actual path, fully collidable. Outside site surfaces are separate.
 pd0=depth;pd1=depth+.43;e.box(a,b,pd0,pd1,0,lev,'Concrete','Entrances');e.box(a,b,pd0,pd1,0,lev,'Collision','Collision')
 wstep=2.75 if kind!='dorm' else w-.28
 for i in range(max(1,math.ceil(lev/.16))):
  n=max(1,math.ceil(lev/.16));d0=pd1+i*.25;d1=pd1+(i+1)*.25;hh=lev*(n-i-1)/n+.015
  if hh<.018:hh=.018
  e.box(s-wstep/2,s+wstep/2,d0,d1,0,hh,'Concrete','Entrances');e.box(s-wstep/2,s+wstep/2,d0,d1,0,hh,'Collision','Collision')
 toe=pd1+max(1,math.ceil(lev/.16))*.25
 if ramp:
  aa=a-4.1;bb=a+.07;dd0=depth-.05;dd1=depth+1.12;podium_ramp(e,aa,bb,dd0,dd1,.075,lev)
  e.model.approaches=getattr(e.model,'approaches',[])+[{'kind':'accessible ramp toe','world':[e.p(aa,(dd0+dd1)/2,.075)[0]+e.model.pivot[0],.075,-e.p(aa,(dd0+dd1)/2,.075)[1]+e.model.pivot[1]],'width':dd1-dd0}]
 centers=[s-w*.25,s+w*.25] if kind=='dorm' else [s]
 for ss in centers:
  p=e.p(ss,toe,.075);q=e.p(ss,depth,lev);M=e.model;M.entrances.append({'edge':e.i,'s':ss,'kind':'public vestibule','toeWorld':[p[0]+M.pivot[0],.075,-p[1]+M.pivot[1]],'thresholdWorld':[q[0]+M.pivot[0],q[2],-q[1]+M.pivot[1]],'width':wstep,'landingRayDepth':depth+.20})

# Individual authentic facades

def build_dorm(M):
 H=M.H;wall='Taupe';step=(H-.36)/4;entrance_s=32.6
 for e in M.edges:
  L=e.L
  if e.i in (0,2):
   n=round(L/3.35);cols=[(i+.5)*L/n for i in range(n)];blocked=[]
   if e.i==2:
    # photograph: bricked-in window on third visible row counting top; and worn patch beside upper north corner.
    idx=min(range(len(cols)),key=lambda i:abs(cols[i]-5.5));blocked=[(1,idx)]
   wins=window_course(e,wall,H,.36,4,cols,window_height=1.35,window_width=1.39,story=step,base_key='Basement',blocked=blocked)
   if e.i==2:
    # Fill the bricked aperture exactly in wall plane, exposing old brick; not a new window.
    s=cols[idx];z=.36+step+(step-1.35)*.52;e.quad(s-.69,s+.69,z,z+1.35,.004,'RedBrick','Weathering')
    weather_patch(e,5.9,8.05,H-2.95,H-.23,seed=65)
    # Isolated chips next to southern upper aperture and center above entrance.
    weather_patch(e,37.7,38.85,2.20,3.10,seed=22)
    vestibule(e,entrance_s,6.65,2.1,.26,2.47,'dorm')
   gutter(e,H,3)
  else:
   cols=[L*.25,L*.50,L*.75];blocked=[(3,0)] if e.i==3 else []
   window_course(e,wall,H,.36,4,cols,window_height=1.39,window_width=1.33,story=step,base_key='Basement',blocked=blocked)
   if blocked:
    s=cols[0];z=.36+3*step+(step-1.39)*.52;e.quad(s-.665,s+.665,z,z+1.39,.003,'RedBrick','Weathering');weather_patch(e,s-.98,s+.87,z-.26,z+.09,seed=55)
   gutter(e,H,1)
 # Street and satellite show dark, nearly flat low-ridge sheet roof, accurately bounded by source rectangle.
 roof_part(M,M.poly,H,.55,M.edges[0].t,'Roof','Taupe')
 e=M.edges[0];roof_vents(e,H+.34,[9.8,27.,43.9,58.4],depth=-5.0,key='PaleBrick')

def build_campus(M):
 HH=M.H;HL=6.68;front=2
 for e in M.edges:
  L=e.L;hi=HH if e.i in [0,1,2,3,4] else HL;f=3 if hi==HH else 2;step=(hi-.42)/f
  if e.i==1:
   # Western gable of taller wing: one narrow vertical row of 3 tall stair windows toward north; broad blank field and white lower wall.
   cols=[1.55];window_course(e,'Taupe',hi,.42,f,cols,window_height=1.82,window_width=1.12,story=step,base_key='Basement',lower_paint='OldWhite',oldwood=False)
   weather_patch(e,.15,.78,3.30,HH-.52,seed=42);e.sign(L-2.15,L-.28,3.06,3.33,'Sign6',.018);gutter(e,hi,1)
  elif e.i==0:
   # Short setback between low and high wings visible from Noginskaya; worn red-brick corner.
   window_course(e,'Taupe',hi,.42,f,[L*.55],window_height=1.56,window_width=1.15,story=step,base_key='Basement',lower_paint='OldWhite',oldwood=True);weather_patch(e,.12,.52,3.2,6.4,seed=41)
  elif e.i in (2,3,4,5,6,7):
   n=max(2,round(L/(3.25 if e.i==2 else 3.15)));cols=[(i+.5)*L/n for i in range(n)]
   # Existing tall trunk wing south; lower wing NW has characteristic white-painted lower storey and tall crossbar wooden windows.
   wp='OldWhite' if e.i in (3,5,6,7) else None
   width=1.60 if e.i in (7,5,6) else 1.58
   wh=1.93 if hi==HL else 1.65
   wins=window_course(e,'Taupe',hi,.42,f,cols,window_height=wh,window_width=width,story=step,base_key='Basement',lower_paint=wp,oldwood=True)
   if e.i==2:
    vestibule(e,12.2,8.40,2.00,.42,3.21,'campus',sign=True,ramp=True)
    # A narrow Russian flag by door confirmed in 2025 panorama. Thin flagpole, real cloth only a small static folded vector.
    e.rod(17.2,.15,3.8,17.2,.15,7.35,.018,'Metal','Fixtures',6)
    for z,col in [(6.70,'OldWhite'),(6.34,'MarkBlue'),(5.98,'MarkRed')]:e.quad(17.18,17.67,z,z+.35,.17,col,'Fixtures')
   if e.i==7:
    weather_patch(e,L-1.02,L-.07,3.7,6.3,seed=72);weather_patch(e,1.10,1.55,4.0,5.3,seed=63)
   if e.i in (2,4,5,7):gutter(e,hi,max(1,round(L/20)))
 # Exact outline expressed in local basis of the southern façade; high and low wings are separate closed pitched colliders.
 U=M.edges[2].t;V=-M.edges[2].n;P=M.edges[2].a
 def q(u,v):return P+U*u+V*v
 # Use original authored vertices; high wing's split lies along v≈14.023 from inner corner to edge projection.
 p=[Vector(v) for v in M.poly];inner=p[5];vcut=(inner-P).dot(V);pX=p[0]+V*(vcut-(p[0]-P).dot(V));high=[p[2],p[3],p[4],p[5],pX,p[0],p[1]];low=[pX,p[5],p[6],p[7]]
 # Taller main roof and smaller north wing share internal seam. Visible high boundary above low roof closes wall.
 roof_part(M,high,HH,1.18,U,'RoofMetalGray','Taupe');roof_part(M,low,HL,.93,V,'RoofMetalGray','Taupe')
 # Separation at step: fill exposed high wall above low roof optically, using same masonry.
 aa,bb=pX,p[5];M.batch('Shell').add([(aa.x,aa.y,HL),(bb.x,bb.y,HL),(bb.x,bb.y,HH),(aa.x,aa.y,HH)],'Taupe',normal=(V.x,V.y,0))
 e=M.edges[2];roof_vents(e,HH+.64,[7.0,22.0,38.0,47.0],depth=-5.3,key='PaleBrick');e=M.edges[7];roof_vents(e,HL+.45,[8.,25.,33.],depth=-4.5,key='PaleBrick')
 # Low steel safety rail around tall main roof eaves, as visible in the photographed roof silhouette.
 for i in (2,3,4):
  e=M.edges[i];h=HH+.32
  for j in range(max(1,round(e.L/2.1))+1):
   s=e.L*j/max(1,round(e.L/2.1));e.rod(s,-.20,HH,s,-.20,h,.011,'MetalDark','Roof',5)
  e.rod(.0,-.20,h,e.L,-.20,h,.016,'Metal','Roof',6)

def add_balcony_n8(e,c,w,h,story,f,j):
 panel=['DustPink','OldWhite','DustPink','PaleGrey','DustPink','IvorySheet'][(f+j*3)%6];style='closed' if (f*13+j*3)%13!=8 else 'open'
 e.balcony(c,w,h,story,'81A',style,panel,last=f==8)

def build_nog(M):
 H=M.H;pl=.83;floor0=1.0;step=(27.7-floor0)/9
 for e in M.edges:
  L=e.L
  if e.i in (0,2):
   e.wall_paint=[(0,L,pl,4.44,'OldWhite')];e.openwall('DustPink',pl,H,[]);add_plinth(e,pl,'PlinthBrown',[])
   for f in range(1,10):
    zz=floor0+f*step;e.seam(zz,'DarkJoint')
   e.quad(L*.51-.027,L*.51+.026,4.44,H,.003,'DarkJoint','Trim')
   # Observed T-shaped white accent stripes; blind southwest gable is exact reference, other end conservative matching panel system.
   e.quad(0,L,10.18,10.60,.013,'OldWhite','Trim');e.quad(L*.51-.25,L*.51+.25,10.60,13.43,.013,'OldWhite','Trim')
   e.quad(0,L,27.25,27.67,.013,'OldWhite','Trim');e.quad(L*.51-.24,L*.51+.24,27.67,28.80,.013,'OldWhite','Trim');e.quad(0,L*.50,4.37,4.82,.012,'OldWhite','Trim')
   if e.i==2:e.sign(3.66,4.79,5.11,5.37,'SignN8',.026)
  else:
   # Alternating warm ochre and dusty salmon bay panels; use specific public visible facade motifs and cautious opposite side arrangement.
   nsec=2;centers=[L*(i+.50)/6 for i in range(6)];stairs=[L*.25,L*.75] if e.i==1 else []
   # Unglazed central staircase bays and twin residential stacks. Keep openings independent of panel joints.
   balc=[c for c in centers if all(abs(c-s)>2.0 for s in stairs)];bw=2.42
   # Panel pattern vertical ochre strips around ordinary windows, salmon around loggias. Exact public end unchanged.
   bands=[(0,L,pl,4.44,'OldWhite')]
   for k in range(6):
    a=k*L/6;b=(k+1)*L/6;bands.append((a+.15,b-.15,4.44,H,'DustOchre' if k%2==0 else 'DustPink'))
   e.wall_paint=bands;cuts=[];wins=[];door=[]
   for f in range(9):
    bh=floor0+f*step;z0=bh+.68;z1=bh+2.03
    for s in balc:
     # actual inward wall windows behind each projecting balcony; glass and slab separate.
     q=rect_cut(e,s,1.98,z0,z1);cuts.append(q);wins.append((q,3))
    # Ordinary paired windows and stair bays in gaps between balcony stacks.
    pos=[(i+.5)*L/12 for i in range(12)]
    for s in pos:
     if any(abs(s-b)<1.70 for b in balc):continue
     if any(abs(s-t)<1.50 for t in stairs):continue
     w=1.22;q=rect_cut(e,s,w,z0,z1);cuts.append(q);wins.append((q,2))
    for s in stairs:
     if f==0:continue
     q=rect_cut(e,s,.95,bh+.47,bh+2.07);cuts.append(q);wins.append((q,2))
   for s in stairs:cuts.append((s-.82,s+.82,pl,2.54));door.append((s,1.64))
   e.openwall('DustPink',pl,H,cuts);add_plinth(e,pl,'PlinthBrown',door)
   for i,(q,pane) in enumerate(wins):
    e.window(*q,variant=(i*9+e.i*5),frame='FrameIvory' if i%7 else 'FrameWood',panes=pane,transom=False)
    if i%32==7:e.AC((q[0]+q[1])*.5,q[2]-.43)
   for j,s in enumerate(balc):
    for f in range(1,9):add_balcony_n8(e,s,bw,floor0+f*step,step,f,j)
   for s in stairs:simple_entry(e,s,1.64,1.95,.32)
   for f in range(1,10):e.seam(floor0+f*step,'DarkJoint')
   for i in range(1,6):
    s=i*L/6;e.quad(s-.018,s+.018,4.44,H,.004,'DarkJoint','Trim')
 # Flat roof and sparse practical vent/elevator shafts; actual observed gable eaves.
 M.roof(parapet=.30,toptrim='Concrete',wall='DustPink',vents=5)

# Low courtyard structures: exact polygon, visually distinct roof/wall materials, no invented businesses/identifying signs.
def panel_service_door(e,s,w=1.45,h=2.02,z=.12,key='DoorGray',roller=False):
 a=s-w*.5;b=s+w*.5;e.box(a,b,-.13,-.04,z,z+h,'VentDark','Entrances');e.box(a+.05,b-.05,-.05,.025,z+.06,z+h-.06,key,'Entrances');e.box(a-.045,a+.06,-.02,.045,z,z+h,'MetalDark','Trim');e.box(b-.06,b+.045,-.02,.045,z,z+h,'MetalDark','Trim');e.box(a-.04,b+.04,-.02,.045,z+h-.055,z+h+.035,'MetalDark','Trim')
 if roller:
  for k in range(1,round(h/.22)):e.box(a+.07,b-.07,.026,.032,z+k*.22,z+k*.22+.011,'MetalDark','Entrances')
 else:
  e.box(s-.015,s+.015,.026,.043,z+.05,z+h-.06,'MetalDark','Entrances');e.rod(s+.08,.075,z+.91,s+.08,.075,z+1.13,.016,'Metal','Entrances',6)
 # small threshold exactly in front of actual cut;
 e.box(a-.10,b+.10,0,.42,0,z,'Concrete','Entrances');e.box(a-.10,b+.10,0,.42,0,z,'Collision','Collision');p=e.p(s,.42,.075);q=e.p(s,.03,z);M=e.model;M.entrances.append({'edge':e.i,'s':s,'kind':'service entry (appearance estimated)','toeWorld':[p[0]+M.pivot[0],.075,-p[1]+M.pivot[1]],'thresholdWorld':[q[0]+M.pivot[0],q[2],-q[1]+M.pivot[1]],'landingRayDepth':.20,'width':w+.20})

def louver(e,s,w=1.0,z=2.28,h=.43):
 e.box(s-w/2,s+w/2,.006,.038,z,z+h,'MetalDark','Fixtures');n=max(2,round(h/.09))
 for i in range(n):
  q=z+.02+i*h/n;e.box(s-w/2+.03,s+w/2-.03,.038,.065,q,q+.035,'Metal','Fixtures')

def build_service(M,kind):
 H=M.H;wall='GrayPlaster';
 for e in M.edges:
  L=e.L;door_e=1 if kind=='smallA' else 3;cuts=[]
  if e.i==door_e:
   s=L*.50;w=1.66 if kind=='smallA' else 2.05;cuts.append(rect_cut(e,s,w,.15,2.22));e.openwall(wall,.18,H,cuts);add_plinth(e,.18,'Basement',[(s,w)],vents=False);panel_service_door(e,s,w,2.05,.15,'DoorGray' if kind=='smallA' else 'DoorGreen',roller=(kind=='smallB'));louver(e,L*.20,.72,2.52,.40)
  else:e.openwall(wall,.18,H,[]);add_plinth(e,.18,'Basement',[],vents=False)
  if e.i in (0,2) and L>8:louver(e,L*.50,.92,2.53,.39)
  # Small lintel/narrow cap course prevents featureless box, without unverified decoration.
  e.box(.0,L,-.012,.055,H-.15,H-.07,'Concrete','Trim')
 roof_part(M,M.poly,H,.045,M.edges[0].t,'RoofSilverBlue','GrayPlaster')

def build_annex07(M):
 H=M.H
 for e in M.edges:
  L=e.L;wall='BlueGray' # low weathered gray concrete, not proposed commercial building.
  entries=[(L*.53,1.45)] if e.i==5 else []
  cuts=[];wins=[]
  if e.i in (0,4,5):
   n=max(1,round(L/4.55));cols=[(i+.5)*L/n for i in range(n)]
   for i,x in enumerate(cols):
    if entries and any(abs(x-q)<2.7 for q,w in entries):continue
    w=min(2.90,L/n-.66);z0=1.05;z1=2.98
    if e.i==5 and i>=n-2:continue # photo partly blind/filled right-hand bays
    q=rect_cut(e,x,w,z0,z1);cuts.append(q);wins.append((q,i))
  for x,w in entries:cuts.append((x-w/2,x+w/2,.32,2.50))
  e.openwall(wall,.32,H,cuts);add_plinth(e,.32,'Basement',entries,False)
  for q,i in wins:e.window(*q,variant=i*7+e.i*11,frame='FrameIvory',panes=3 if i%2 else 4,transom=False,sill=True)
  for x,w in entries:panel_service_door(e,x,w,2.18,.32,'DoorGray',False)
  if L>15:gutter(e,H,1)
  e.box(0,L,-.09,.075,H-.12,H+.015,'MetalDark','Roof')
 # Flat pale-gray weathered membrane, exact irregular footprint; no logos and no invented purpose.
 roof_part(M,M.poly,H,0.,M.edges[0].t,'RoofFiber','BlueGray')

def build_annex90(M):
 H=M.H
 for e in M.edges:
  L=e.L;cuts=[]
  if e.i==1:
   ss=L*.54;w=2.05;cuts.append(rect_cut(e,ss,w,.16,2.40));e.openwall('PaleBrick',.22,H,cuts);add_plinth(e,.22,'Basement',[(ss,w)],False);panel_service_door(e,ss,w,2.2,.15,'DoorGray',True)
   for s in (L*.20,L*.81):louver(e,s,.87,2.2,.37)
  else:
   # Sparse simple small windows on longer rear elevation, not identifying the building's unknown purpose.
   cols=[L*.30,L*.68] if L>15 else [];window_course(e,'PaleBrick',H,.22,1,cols,window_width=1.05,window_height=.94,base_key='Basement',story=H-.22,oldwood=False)
 roof_part(M,M.poly,H,.035,M.edges[1].t,'RoofSilverBlue','PaleBrick')

BUILD={'smallA':lambda M:build_service(M,'smallA'),'nog8':build_nog,'tsim6a':build_dorm,'tsim6':build_campus,'annex07':build_annex07,'annex90':build_annex90}

def reset():bpy.ops.wm.read_factory_settings(use_empty=True);MATS.clear();MANIFEST.clear();mat_setup()

def make_one(k):
 reset();id,n,h=MPO[k];source=json.load(open(SRC/f'House_{id}-source.json'));M=Model(source,n,h);BUILD[k](M)
 if not getattr(M,'custom_collision',False):M.solid_collision()
 objs=M.finish();used={m.name for o in objs for m in o.data.materials}
 for mat in list(bpy.data.materials):
  if mat.name not in used and mat.users==0:bpy.data.materials.remove(mat)
 for img in list(bpy.data.images):
  if img.users==0:bpy.data.images.remove(img)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=next(o for o in objs if o.name.endswith('_Shell'))
 f=OUT/(n+'.fbx');bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 bpy.ops.file.pack_all();bl=OUT/(n+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(bl),compress=True)
 stats={};bounds=[[] for _ in range(3)]
 for o in objs:
  o.data.calc_loop_triangles();stats[o.name]={'polygonCount':len(o.data.polygons),'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices),'materials':[m.name for m in o.data.materials]}
  for v in o.data.vertices:
   for j in range(3):bounds[j].append(v.co[j])
 # Native QA roof probes use source triangle centroids with mathematically expected collision surface. Include extra per pitched part with explicit height.
 probes=[];ts=source['roof']
 for i in range(0,len(ts),3):
  xy=(sum(v['x'] for v in ts[i:i+3])/3,-sum(v['y'] for v in ts[i:i+3])/3);probes.append({'world':[xy[0]+M.pivot[0],roof_sample(M,xy),-xy[1]+M.pivot[1]],'sourceTriangle':i//3})
 out={'address':source['address'],'id':id,'name':n,'pivot':source['pivot'],'height':h,'worldConvention':'Blender X=x,Y=-world z,Z=h; prefab blenderModel=true, yaw0; no scale','footprint':source['rings'][0]['vertices'],'entrances':M.entrances,'approaches':getattr(M,'approaches',[]),'roofParts':getattr(M,'roofParts',[]),'roofSamples':probes,'boundsLocalBlender':[[min(a),max(a)] for a in bounds],'meshStats':stats,'materials':{q:v for q,v in MANIFEST.items() if q in used}}
 (OUT/(n+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)); print('QE_MODEL',k, sum(x['triangles'] for x in stats.values()),len(stats),len(M.entrances),flush=True)
if __name__=='__main__':
 keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(MPO)
 for k in keys:make_one(k)
