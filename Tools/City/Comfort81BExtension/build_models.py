#!/usr/bin/env python3
import bpy, math, sys, json, os, random
from pathlib import Path
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT));from facade_core import *
SRC=ROOT/'source'/'raw';OUT=ROOT/'models';PRE=ROOT/'preview';OUT.mkdir(exist_ok=True);PRE.mkdir(exist_ok=True)
MPO={'81':('89918280704','Shakhterov81',15.0),'81A':('89918261248','Shakhterov81A',14.55),'81B':('89918237696','Shakhterov81B',18.55),'81V':('99072876544','Shakhterov81V',7.0)}

def mat_setup():
 init_materials()
 material('Taupe',(151,143,124),'roughcast_taupe',0,.08,(2.25,2.25));material('Olive',(161,151,131),'roughcast_olive',0,.07,(2.25,2.25));material('MauveTile',(166,115,111),'pink_plinth',0,.10,(2,2))
 material('ComfortPavers',(165,161,152),'comfort_pavers',0,.12,(4,4));material('ComfortCoping',(185,115,118),None,0,.12);material('ComfortRailBlue',(74,90,104),None,.22,.33);material('ComfortRailLight',(170,171,165),None,.18,.28);material('ComfortRed',(179,42,61),None,.05,.22)
 for name in ['papa','komfort','meitan','directory','akvarelik','rossko','rossko_window','moyatsena','gratsiya','cson','bakery','81addr','81aaddr','81baddr','81vaddr','begemag','bikerack']:
  material('Sign_'+name,(205,203,190),name,0,.24,(1,1))
 # normal maps use standard imported +Y tangent-space PNGs; retain explicit manifest.
 for key,base in [('Taupe','roughcast_taupe'),('Olive','roughcast_olive'),('LightPanels','plaster_light'),('PaleBrick','brick_pale'),('YellowBrick','brick_yellow'),('RedBrick','brick_red'),('Concrete','concrete'),('Roof','roof'),('ComfortPavers','comfort_pavers')]:
  if not (TEX/('S81_'+base+'_normal.png')).is_file():continue
  mat=MATS[key][0];img=bpy.data.images.load(str(TEX/('S81_'+base+'_normal.png')),check_existing=True);img.colorspace_settings.name='Non-Color';nt=mat.node_tree;te=nt.nodes.new('ShaderNodeTexImage');te.image=img;nn=nt.nodes.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.55;nt.links.new(te.outputs['Color'],nn.inputs['Color']);nt.links.new(nn.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal']); MANIFEST[mat.name]['normalPath']='Textures/Shakhterov81/S81_'+base+'_normal.png'; MANIFEST[mat.name]['normalStrength']=.55

def gaps(L,balcs,bw,margin=.7):
 parts=[];p=margin
 for s in sorted(balcs):
  a=s-bw/2-.45;b=s+bw/2+.45
  if a>p:parts.append((p,a))
  p=max(p,b)
 if L-margin>p:parts.append((p,L-margin))
 return [(a,b) for a,b in parts if b-a>1.45]
def make_balconies(e,centers,w,start,step,F,kind):
 for j,s in enumerate(centers):
  for f in range(F):
   style='closed'; rnd=(e.i*73+j*19+f*7)%17
   if rnd in (0,1,7) and kind!='81B':style='open'
   if kind=='81':panel=['Mustard','IvorySheet','Concrete','Mustard','PaleGrey'][(j+f*2+e.i)%5]
   elif kind=='81B':panel=['Concrete','Olive','PaleGrey','IvorySheet','Concrete'][(j+f+e.i)%5]
   else:panel='BlueSheet' if (j*7+f*5+e.i)%19 in (2,5) else ('IvorySheet' if rnd%4 else 'PaleGrey')
   e.balcony(s,w,start+f*step,step,kind,style,panel,last=f==F-1)
def regular(e,wall,bottom,top,floor_n,balcs=None,bw=2.8,balc_kind='81',entries=None,blank=False,shop=False,step=None,no_window_after=None):
 # Five-storey residential elevation assembled from exact panel bands/openings.
 L=e.L;M=e.model;step=step or (top-bottom)/floor_n;cuts=[];win=[];entries=entries or [];balcs=balcs or []
 if blank:
  e.openwall(wall,bottom,top,[],group='Shell');return
 for f in range(floor_n):
  bh=bottom+f*step; wz0=bh+.88;wz1=min(top-.42,bh+2.28)
  for a,b in gaps(L,balcs,bw,1.05):
   count=max(1,round((b-a)/3.45))
   for j in range(count):
    s=a+(j+.5)*(b-a)/count; w=1.28 if (j+f+e.i)%5 else .92
    w=min(w,(b-a)/count-.32)
    if f==0 and any(abs(s-ss)<1.50 for ss in entries):continue
    if no_window_after is not None and s>no_window_after:continue
    if w<.58:continue
    cuts.append((s-w/2,s+w/2,wz0,wz1));win.append((s-w/2,s+w/2,wz0,wz1,2 if w>.95 else 1,False))
  for s in balcs:
   w=min(bw-.5,2.40);a=s-w/2;b=s+w/2
   if f==0 and entries and any(abs(s-q)<1.6 for q in entries):continue
   cuts.append((a,b,bh+.57,min(top-.26,bh+2.38)));win.append((a,b,bh+.57,min(top-.26,bh+2.38),3,False))
 # narrow split-height staircase windows above each residential doorway, avoiding overlaps by excluding windows if necessary.
 for s in entries:
  cuts.append((s-.74,s+.74,.27,2.51))
  for f in range(1,floor_n):
   c=bottom+f*step+.44;d=min(top-.42,c+1.55)
   # remove underlying residential opening if overlaps stairwell
   keep=[(x,x[0:4]) for x in win if not (x[0]<s+.63 and x[1]>s-.63 and x[2]<d and x[3]>c)]
   old=[x[0:4] for x in win];win=[x[0] for x in keep];new=[x[0:4] for x in win]
   cuts=[q for q in cuts if q not in old or q in new]
   cuts.append((s-.56,s+.56,c,d));win.append((s-.56,s+.56,c,d,2,True))
 e.openwall(wall,bottom,top,cuts)
 # If doors start below bottom, cut the plinth separately outside this routine.
 for i,(a,b,c,d,panes,trans) in enumerate(win):
  frame='FrameIvory' if (i*37+e.i*5)%9 not in (0,1) else 'FrameWood'
  e.window(a,b,c,d,variant=(i*17+e.i*9),frame=frame,panes=panes,transom=trans)
  if f and (i+e.i*7)%31==2:e.AC((a+b)*.5,c-.47)
 for s in entries:e.door(s,1.48,.27,True,False,1.65)

def plinth(e,height,key,doors):
 # Same aperture boundaries as entrance ground level; no doubled mesh at threshold.
 p=0
 for s in sorted(doors):
  a=max(0,s-.74);b=min(e.L,s+.74);e.quad(p,a,0,height,0,key);e.box(p,a,-.02,.04,height-.045,height+.015,key,'Trim');p=b
 if p<e.L:e.quad(p,e.L,0,height,0,key);e.box(p,e.L,-.02,.04,height-.045,height+.015,key,'Trim')
 for i in range(max(1,round(e.L/9.5))):
  s=(i+.5)*e.L/max(1,round(e.L/9.5))
  if any(abs(s-ss)<1.1 for ss in doors):continue
  e.box(s-.21,s+.21,.002,.013,max(.10,height*.3),min(height-.08,height*.3+.20),'VentDark','Fixtures')
  for k in range(3):e.box(s-.2,s+.2,.014,.026,height*.3+.045*k,height*.3+.018+.045*k,'MetalDark','Fixtures')

def seams(e,z0,z1,step,panel=False,gaps_around=None):
 z=z0+step
 while z<z1-.25:
  e.seam(z,'PanelJoint' if panel else 'Seam');z+=step
 # Rare vertical seam lines in wide flat wall columns. Avoid visually crossing glass areas via shallow joints only.
 if panel:
  for i in range(1,round(e.L/3.5)):
   s=i*e.L/round(e.L/3.5);p=z0
   for c,d in sorted((c,d) for a,b,c,d in getattr(e,'wall_cuts',[]) if a-.025<s<b+.025):
    if c>p:e.quad(s-.009,s+.009,p,c,.004,'PanelJoint','Trim')
    p=max(p,d)
   if p<z1:e.quad(s-.009,s+.009,p,z1,.004,'PanelJoint','Trim')

def roof_ribs(e,n,H,depth=.17,height=.58,mat='Concrete'):
 for i in range(n):
  s=(i+.5)*e.L/n;e.box(s-.08,s+.08,-.035,depth,H-.17,H+height,mat,'Roof')

def gutters(e,H,n):
 for i in range(n):
  target=.45+(e.L-.9)*(i+.5)/n
  forbidden=[(a-.20,b+.20) for a,b,*_ in getattr(e,'wall_cuts',[])]+getattr(e,'balc_intervals',[])
  candidates=[.33+k*.08 for k in range(max(1,int((e.L-.66)/.08))) if not any(a<=.33+k*.08<=b for a,b in forbidden)]
  if not candidates:continue
  # avoid another pipe on same local pier.
  used=getattr(e,'pipe_positions',[]);candidates=[x for x in candidates if all(abs(x-y)>1.3 for y in used)]
  if not candidates:continue
  s=min(candidates,key=lambda x:abs(x-target));e.pipe_positions=used+[s]
  e.rod(s,.08,.28,s,.08,H-.15,.045,'MetalDark','Fixtures',8)
  for h in range(1,int(H),3): e.box(s-.08,s+.08,.01,.095,h,h+.04,'Metal','Fixtures')

def storefront81B(e):
 import copy
 L=e.L;M=e.model;lev=.45;lower=.19
 U=lambda s:.70-.25*max(0,min(1,(s-18)/27.))
 F=lambda s:11.50+(36.4-s)*.014+(1.2*max(0,-s)/5.4 if s<0 else 0)
 P=lambda s:F(s)+6.69
 # Front-cladding reference plane; move only original stores and signs. Roof line has ~.55m observed eave,
 # bottom still attaches to the unchanged OSM main tower; south bakery is a separate short volume.
 def shifted(offset):
  q=copy.copy(e);q.p=lambda s,d=0,h=0:e.p(s,offset(s)+d,h);return q
 f=shifted(lambda s:F(s)-.557);f.p=lambda s,d=0,h=0:e.p(s,F(s)-.557+d,h+(U(s)-.45)*max(0,min(1,(3.83-h)/(3.83-.45))));g=shifted(P)
 def slab(s0,s1,back,front,z0,z1,key,group):
  zl=z0 if callable(z0) else lambda s:z0;zh=z1 if callable(z1) else lambda s:z1
  if s1-s0<.0005 or min(zh(s0)-zl(s0),zh(s1)-zl(s1))<.0005:return
  pts=[e.p(s0,back(s0),zl(s0)),e.p(s1,back(s1),zl(s1)),e.p(s1,front(s1),zl(s1)),e.p(s0,front(s0),zl(s0)),e.p(s0,back(s0),zh(s0)),e.p(s1,back(s1),zh(s1)),e.p(s1,front(s1),zh(s1)),e.p(s0,front(s0),zh(s0))]
  B=M.batch(group)
  for inds,n in [([0,3,2,1],(0,0,-1)),([4,5,6,7],(0,0,1)),([0,1,5,4],-e.out),([1,2,6,5],e.t.to_3d()),([2,3,7,6],e.out),([3,0,4,7],-e.t.to_3d())]:B.add([pts[j] for j in inds],key,uv=[(Vector(pts[j]).dot(e.out)/4.,Vector(pts[j]).dot(e.t.to_3d())/4.) for j in inds] if key=='ComfortPavers' and n==(0,0,1) else None,normal=n)
 # Original tower's ground facade remains exactly where it was; tower and residence above 6.38m unchanged.
 e.quad(0,L,0,6.38,-.01,'StoreCream','Shell')
 # Individual attached low commercial volume, flat membrane roofs with subtle edge profile.
 for a,b,back in [(0,L,lambda s:0.),(-5.4,0.,lambda s:-3.)]:
  slab(a,b,back,lambda s:F(s)-.077,0,6.22,'StoreCream','RetailVolume')
  slab(a,b,back,lambda s:F(s)-.077,0,6.22,'Collision','Collision')
  slab(a,b,back,lambda s:F(s)+.55,6.22,6.32,'Roof','RetailRoof')
  slab(a,b,back,lambda s:F(s)+.55,6.22,6.32,'Collision','Collision')
  # Low roof flashing at exposed perimeter; red/white fascia already present below on original storefront.
  slab(a,b,lambda s:F(s)+.46,lambda s:F(s)+.55,6.315,6.352,'MetalDark','RetailRoof')
  for ss in (a,b):
   x0=max(a,ss-.045);x1=min(b,ss+.045)
   if x1>x0:slab(x0,x1,back,lambda s:F(s)+.53,6.315,6.352,'MetalDark','RetailRoof')
  # Original membranes split longitudinally into visually subtle welded strips; no photos on the asset.
  for i in range(1,1+int(11.45//1.45)):
   dd=i*1.45
   if dd>=min(F(a),F(b))-.35:continue
   slab(a+.10,b-.10,lambda s,dd=dd:dd-.010,lambda s,dd=dd:dd+.010,6.32,6.328,'Seam','RetailRoof')
  n=max(1,round((b-a)/4.3))
  for j in range(1,n):
   ss=a+j*(b-a)/n;slab(ss-.012,ss+.012,lambda s:back(s)+.12,lambda s:F(s)+.38,6.32,6.328,'Seam','RetailRoof')
 # Satellite clearly shows two compact pale rooftop HVAC units side by side near mid length, no extra machines on roads.
 for ss in (38.2,39.65):
  dd=F(ss)-1.95
  e.box(ss-.54,ss+.54,dd-.40,dd+.40,6.32,6.82,'MetalLight','RetailRoof');e.box(ss-.52,ss+.52,dd-.38,dd+.38,6.82,6.88,'FixtureWhite','RetailRoof');e.box(ss-.41,ss+.41,dd+.401,dd+.423,6.44,6.73,'VentDark','RetailRoof')
  for j in range(5):e.box(ss-.39,ss+.39,dd+.423,dd+.439,6.45+j*.053,6.471+j*.053,'MetalDark','RetailRoof')
  e.rod(ss,dd,6.878,ss,dd,6.897,.30,'VentDark','RetailRoof',20);e.rod(ss,dd,6.897,ss,dd,6.909,.11,'MetalLight','RetailRoof',12)
  for angle in range(0,360,45):
   u=math.radians(angle);e.rod(ss+.10*math.cos(u),dd+.10*math.sin(u),6.909,ss+.28*math.cos(u),dd+.28*math.sin(u),6.909,.008,'MetalDark','RetailRoof',6)
 # Real photo: 4 shallow steps on the south (Begemag), 3 mid, 2 north; grade upper .70->.45 (gentle 0.9% gradient), lower .19.
 stairs=[(3.0,2.8,4,1.28),(15.0,3.8,4,1.28),(34.8,3.4,3,.96),(55.0,3.3,2,.90),(64.55,3.5,2,.90),(-2.7,2.24,4,1.10)]
 for a,b in [(0,18.),(18.,45.),(45.,L),(-5.4,0.)]:
  slab(a,b,lambda s:F(s)-.12,P,0,lambda s:U(s)-.032,'PlinthRed','Entrances');slab(a,b,lambda s:F(s)-.12,P,lambda s:U(s)-.032,U,'ComfortPavers','Entrances');slab(a,b,lambda s:F(s)-.12,P,0,U,'Collision','Collision')
  intervals=sorted((max(a,x-w/2),min(b,x+w/2)) for x,w,_,_ in stairs if x+w/2>a and x-w/2<b);ptr=a
  for lo,hi in intervals+[(b,b)]:
   if lo>ptr+.004:slab(ptr,lo,lambda s:P(s)-.13,P,lambda s:U(s)-.040,lambda s:U(s)+.006,'ComfortCoping','Entrances')
   ptr=max(ptr,hi)
  n=max(1,round((b-a)/.315))
  for i in range(1,n):
   ss=a+i*(b-a)/n;g.quad(ss-.004,ss+.004,lower+.010,U(ss)-.045,.001,'PlinthBrown','Entrances')
 # Each stair is real tiled treads with concrete risers and matching cup at upper cap. Narrow stroller ramp on Begemag left visible in 2024 photo.
 for s,w,n,toe in stairs:
  a=s-w/2;b=s+w/2;ra=a+.68 if s==15. else a
  # The photo shows gray step nosing and no horizontal red/rose curb across stair mouths.
  M.batch('Entrances').add([g.p(ra,.002,U(ra)-(U(ra)-lower)/n),g.p(b,.002,U(b)-(U(b)-lower)/n),g.p(b,.002,U(b)),g.p(ra,.002,U(ra))],'Concrete',normal=e.out)
  for i in range(n):
   d0=i*toe/n;d1=(i+1)*toe/n;hh=lambda x,i=i:U(x)-(i+1)*(U(x)-lower)/n
   slab(ra,b,lambda x,d0=d0:P(x)+d0,lambda x,d1=d1:P(x)+d1,0,lambda x:hh(x)-.025,'Concrete','Entrances');slab(ra,b,lambda x,d0=d0:P(x)+d0,lambda x,d1=d1:P(x)+d1,lambda x:hh(x)-.025,hh,'ComfortPavers','Entrances');slab(ra,b,lambda x,d0=d0:P(x)+d0,lambda x,d1=d1:P(x)+d1,0,hh,'Collision','Collision')
  if s==15.:
   # short actual stroller ramp, not claimed accessible; trapezoidal top connects lower paving exactly to upper podium.
   pts=[e.p(a,P(a),.02),e.p(ra,P(ra),.02),e.p(ra,P(ra)+toe,.02),e.p(a,P(a)+toe,.02),e.p(a,P(a),U(a)),e.p(ra,P(ra),U(ra)),e.p(ra,P(ra)+toe,lower),e.p(a,P(a)+toe,lower)]
   for idx,normal in [([0,3,2,1],(0,0,-1)),([4,5,6,7],(0,0,1)),([0,1,5,4],-e.out),([1,2,6,5],e.t.to_3d()),([2,3,7,6],e.out),([3,0,4,7],-e.t.to_3d())]:
    for key,grp in [('Concrete','Entrances'),('Collision','Collision')]:M.batch(grp).add([pts[j] for j in idx],key,normal=normal)
  # Railing top profile is muted dark-blue/steel as latest panorama, light double horizontal members based on close entrance photographs.
  for u in (a+.06,b-.06):
   g.rod(u,-.19,U(u)+.04,u,-.19,U(u)+.88,.022,'ComfortRailBlue','Entrances');g.rod(u,toe-.04,lower,u,toe-.04,lower+.82,.022,'ComfortRailBlue','Entrances');g.rod(u,-.19,U(u)+.88,u,toe-.04,lower+.82,.025,'ComfortRailBlue','Entrances')
   for shift in (.30,.54):g.rod(u,-.19,U(u)+shift,u,toe-.04,lower+shift,.015,'ComfortRailLight','Entrances')
  pp=e.p(s,P(s)+toe,lower);base=e.p(s,F(s)+.05,U(s));M.entrances.append({'edge':e.i,'s':s,'kind':'commercial annex' if s<0 else 'commercial','toeWorld':[pp[0]+M.pivot[0],lower,-pp[1]+M.pivot[1]],'thresholdWorld':[base[0]+M.pivot[0],U(s),-base[1]+M.pivot[1]],'width':w,'landingRayDepth':F(s)+.30})
 p=-5.4;sites=[]
 for s,w,n,toe in sorted(stairs):
  a=s-w/2;b=s+w/2;sites.append((p,a));p=b
 sites.append((p,L))
 for a,b in sites:
  if b-a<.4:continue
  n=max(1,math.ceil((b-a)/1.9))
  for i in range(n+1):
   ss=a+(b-a)*i/n;g.rod(ss,-.12,U(ss),ss,-.12,U(ss)+.76,.020,'ComfortRailBlue','Entrances')
  g.rod(a,-.12,U(a)+.76,b,-.12,U(b)+.76,.023,'ComfortRailBlue','Entrances')
  for y in (.22,.48):
   g.rod(a,-.12,U(a)+y,b,-.12,U(b)+y,.014,'ComfortRailLight','Entrances')
   for j in range(1,n*2):
    ss=a+(b-a)*j/(n*2);g.rod(ss,-.12,U(ss)+.22,ss,-.12,U(ss)+.48,.010,'ComfortRailLight','Entrances',6)
 # Actual 2024/25 bicycle stand to north of Begemag stairs: silver arcs and original small sign, not an imaginary bike/car.
 for ss in [17.12+i*.34 for i in range(7)]:
  pts=[(.20+.94*j/12,lower+.72*math.sin(math.pi*j/12)) for j in range(13)]
  for (d0,z0),(d1,z1) in zip(pts,pts[1:]):g.rod(ss,d0,z0,ss,d1,z1,.016,'MetalLight','Entrances',7)
 for dd in (.20,1.14):g.rod(17.02,dd,lower+.03,19.26,dd,lower+.03,.021,'MetalLight','Entrances',7)
 for ss in (17.02,19.26):g.rod(ss,.20,lower,ss,.20,lower+.92,.017,'MetalLight','Entrances',7)
 g.sign(17.02,19.26,lower+.72,lower+1.01,'Sign_bikerack',.22)
 # Original shop signs, now placed by two independent public panorama ray projections to the observed outer facade.
 # Keep all old confirmed brand materials; revise only visible/logo artwork using photo cards and add Begemag, verified in March/summer 2025.
 # Split along the confirmed southern roof kink and terrain grade breakpoints. A chord across the kink would obscure the red signs.
 for aa,bb in [(0,18.),(18.,45.),(45.,L),(-5.4,0.)]:f.box(aa,bb,-.02,.48,.43,6.39,'StoreCream','Shopfront')
 for aa,bb in [(-5.4,0.),(0.,20.80)]:f.box(aa,bb,.47,.54,3.83,6.45,'ComfortRed','Shopfront')
 f.box(20.80,L,.47,.54,3.83,6.45,'StoreWhite','Shopfront')
 divisions=[-5.4,0,11.8,20.8,26.2,35.1,38.2,41.4,44.7,45.4,L]
 segs=[('bakery',-5.28,11.73),('begemag',11.85,20.66),('papa',20.85,26.12),('komfort',26.30,35.02),('meitan',35.18,38.12),('directory',38.26,41.32),('akvarelik',41.52,44.62),('rossko',45.46,L-.27)]
 for aa,bb in [(-5.4,0.),(0.,L)]:f.box(aa,bb,.48,.54,6.26,6.45,'StoreWhite','Shopfront')
 for name,a,b in segs:
  if name=='bakery':f.sign(a,0.,4.03,6.27,'Sign_bakery',.557);f.sign(0.,b,4.03,6.27,'Sign_bakery',.557) # section seam handled below with explicit continuous UVs
  else:f.sign(a,b,4.03,6.27,'Sign_'+name,.557)
 # Continuous red bakery graphic across two sloped segments: UV crop proportional to full measured frontage, not twice repeated words.
 # Replace bakery face UV for exact two partial runs; remove duplicated bakery text impression by assigning matching U intervals.
 bat=M.batch('Signage');ids=[i for i,k in enumerate(bat.keys) if k=='Sign_bakery']
 if len(ids)==2:
  frac=(0-(-5.28))/(11.73-(-5.28))
  for j,i in enumerate(ids):
   lo,hi=(0,frac) if j==0 else (frac,1.)
   bat.uvs[i]=[(lo+u*(hi-lo),v) for u,v in bat.uvs[i]]
 # Glazed fronts follow observed partitioning; actual Begemag red entrance pilasters and Rossko white double solid portal from its photos.
 shopstairs=[r[0] for r in stairs]
 for a,b in zip(divisions,divisions[1:]):
  if b-a<.8:continue
  span=b-a;cnt=max(1,round(span/3.5))
  for i in range(cnt):
   s0=a+.21+i*(span-.42)/cnt;s1=a+.21+(i+1)*(span-.42)/cnt;gap=.17
   if s1-s0<.8:continue
   f.box(s0-.05,s1+.06,.54,.56,.45,.67,'DarkTile','Shopfront');isdoor=any(s0<x<s1 for x in shopstairs);base=.45 if isdoor else .69
   if a>=45.4 and s0<55.0<s1:
    # white closed double door, slight frame grooves, two handles and header glass (shown on ROSSKO card/pano).
    f.box(s0+gap,s1-gap,.55,.615,.45,3.43,'StoreWhite','Shopfront');c=(s0+s1)/2;f.quad(c-.018,c+.018,.46,3.40,.616,'Seam','Shopfront');f.window(s0+gap,s1-gap,3.44,3.82,.575,31,'FrameIvory',2,False,False)
    for x in (c-.10,c+.10):f.rod(x,.644,1.44,x,.644,1.71,.017,'MetalDark','Entrances',6)
   else:
    f.window(s0+gap,s1-gap,base,3.82,.557,3+i+int(a),'FrameIvory',max(2,round((s1-s0)/.92)),True,False)
    if a>=45.4 and not isdoor:
     # actual red diagonal automotive window covering; original texture slots preserved.
     j=(i+int(a))%4;u0=(j%2)*.5+.002;u1=u0+.496;v1=1-(j//2)*.5-.002;v0=v1-.496;f.quad(s0+.22,s1-.22,base+.08,3.76,.615,'Sign_rossko_window','Signage',[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
    if isdoor:
     ss=(s0+s1)*.5;f.rod(ss-.10,.63,1.47,ss-.10,.63,1.76,.018,'MetalLight','Entrances');f.rod(ss+.1,.63,1.47,ss+.1,.63,1.76,.018,'MetalLight','Entrances')
 for ss in divisions[1:-1]:
  if ss==0:continue
  f.box(ss-.105,ss+.105,.48,.60,.45,3.83,'ComfortRed' if 11.6<=ss<=20.9 else 'StoreCream','Shopfront')
 for ss in (13.7,16.9):f.box(ss-.12,ss+.12,.51,.64,.45,3.83,'ComfortRed','Shopfront')
 # Platform side-return rails on actual outer corners; no fabricated long accessible ramp.
 for ss in (-5.355,L-.045):
  for dd in (-6.25,-3.15,-.15):g.rod(ss,dd,U(ss),ss,dd,U(ss)+.76,.021,'ComfortRailBlue','Entrances')
  g.rod(ss,-6.25,U(ss)+.76,ss,-.15,U(ss)+.76,.021,'ComfortRailBlue','Entrances')
  for h in (.22,.48):g.rod(ss,-6.25,U(ss)+h,ss,-.15,U(ss)+h,.017,'ComfortRailLight','Entrances')

def build81B(M):
 for e in M.edges:
  L=e.L
  if e.i==1:
   storefront81B(e);centers=[11.95,17.4,29.3,40.9,51.0,58.4];res_top=16.78;ground=6.38;step=(res_top-ground)/4
   regular(e,'Taupe',ground,res_top,4,centers,2.9,'81B',[],step=step,no_window_after=62.6);e.quad(0,L,res_top,M.H,0,'Taupe')
   for f in range(1,4):
    z=ground+f*step-.55;e.quad(63.0,L-.55,z+.80,z+1.99,.008,'BrickBand','Trim')
   make_balconies(e,centers,2.98,ground+.02,step,4,'81B')
   for j,s in enumerate(centers):
    # Continuous slender expressive fins punctuate high blind upper cornice.
    for side in (-1,1): e.prism(s+side*1.72-.11,s+side*1.72+.11,[(0,ground),(.18,ground),(.22,M.H-.17),(.19,M.H+.50),(0,M.H+.50)],'Olive','Trim')
   seams(e,ground,res_top,step)
  elif e.i==3:
   entries=[(i+.5)*L/4 for i in range(4)];centers=[L*(i+.48)/6 for i in range(6)];
   # only add balconies away from stairwell columns (no direct view, conservative layout).
   centers=[s for s in centers if all(abs(s-q)>2.35 for q in entries)]
   regular(e,'Taupe',.62,6.38,1,[],2.65,'81B',entries,step=5.76);plinth(e,.62,'PlinthBrown',entries);regular(e,'Taupe',6.38,16.78,4,centers,2.65,'81B',[],step=2.60);e.quad(0,L,16.78,M.H,0,'Taupe');make_balconies(e,centers,2.65,6.40,2.60,4,'81B');seams(e,6.38,16.78,2.60);gutters(e,M.H,3)
  else:
   # Both narrow gables: the north one seen striped with horizontal pale masonry bands and paired small windows.
   cuts=[];wins=[];step=2.60
   for z in [.60,6.38,8.98,11.58,14.18]:
     a=L*.22;b=a+1.05;cuts.append((a,b,z+.86,z+2.18));wins.append((a,b,z+.86,z+2.18))
   e.openwall('Taupe',.60,M.H,cuts);plinth(e,.60,'PlinthBrown',[])
   for i,q in enumerate(wins):e.window(*q,variant=i*5,panes=2)
   for z in [6.38,8.98,11.58,14.18]:
    e.quad(L*.47,L-.45,z+.68,z+1.94,.008,'BrickBand','Trim')
   gutters(e,M.H,1)
 M.roof(parapet=.29,wall='Taupe',vents=5)

def front81_shops(e):
 # Street facade visible ground-floor stores in three observed positions, remainder masonry/residential.
 # Position bearings from 2025 panorama: CSOn s≈38.75; Gratsiya s≈66.62; Moya Tsena near N corner.
 signs=[(34.85,42.70,'cson',38.75,2.35),(64.15,69.10,'gratsiya',66.62,1.80),(74.12,e.L-.10,'moyatsena',78.48,2.10)]
 for a,b,tag,s,w in signs:
  e.box(a,b,-.01,.26,.38,3.15,'StoreCream' if tag!='cson' else 'LightPanels','Shopfront');e.box(a,b,.25,.31,2.63,3.26,'MarkBlue' if tag=='cson' else 'StoreWhite','Shopfront');e.sign(a+.08,b-.08,2.72,3.20,'Sign_'+tag,.33)
  e.window(a+.25,s-w/2-.22,.86,2.56,.285,5,'FrameIvory',2,True,False) if s-w/2-a>.72 else None
  e.window(s+w/2+.22,b-.25,.86,2.56,.285,9,'FrameIvory',2,True,False) if b-s-w/2>.72 else None
  e.door(s,w,.33,True,True,2.15)
  if tag=='cson':
   e.box(a,b,-.02,1.26,2.70,3.16,'MarkBlue','Shopfront')
   # Ribbed deep blue entry cornice and two slender warm yellow supports.
   for u in range(1,round((b-a)/.19)):
    ss=a+u*(b-a)/round((b-a)/.19);e.box(ss-.015,ss+.012,1.258,1.297,2.72,3.14,'MarkBlue','Shopfront')
   e.quad(a+.09,b-.09,2.76,3.10,1.305,'Sign_cson','Signage',[(0,0),(1,0),(1,1),(0,1)])
   for ss in (s-w*.83,s+w*.83):e.box(ss-.055,ss+.055,1.17,1.28,.33,2.72,'MarkYellow','Entrances')
 return [(a,b) for a,b,tag,s,w in signs]

def build81(M):
 for e in M.edges:
  L=e.L;H=M.H;entries=[]
  if e.i in (1,2,3):
   n={1:4,2:4,3:2}[e.i];entries=[(j+.5)*L/n for j in range(n)]
  # Main street and north wing rows of rectangular concrete pilasters and loggias, selected by observed image.
  if L>20:
   n=max(2,round(L/9.7));centers=[(j+.50)*L/n for j in range(n)];centers=[s for s in centers if all(abs(s-q)>2.1 for q in entries)]
   if e.i==6:centers=[4.1,7.55,11.0,19.1,22.55,26.0,34.0,37.45,40.90,49.0,52.45,55.9,67.2,70.65,74.10,77.55]
   if e.i==7:centers=[4.8,8.25,11.7,21.0,24.45,27.9,38.2,41.65,45.10,56.9,60.35]
  else:centers=[]
  # 81 external frontage has first floor retail, mostly solid/dwelling elsewhere. Main street balcony ground starts floor two.
  step=(H-.68)/5
  regular(e,'Olive',.68,H,5,centers,2.74,'81',entries,step=step);plinth(e,.68,'MauveTile' if e.i in (6,7) else 'PlinthBrown',entries)
  if e.i==6:front81_shops(e)
  if e.i==7:
   # Store wraps corner; observed sign near north end, do not invent extra businesses.
   pass
  make_balconies(e,centers,2.82,.68+step,step,4,'81')
  for s in centers:
   for side in(-1,1):e.box(s+side*1.55-.09,s+side*1.55+.09,-.02,.28,.70,H+.51,'Concrete','Trim')
  seams(e,.68,H,step)
  # Upright concrete rib ends reach just over flat parapet on observed façade.
  if e.i in (6,7):roof_ribs(e,round(L/4.0),H,.21,.53,'Concrete')
  if e.i in (1,2,3,5):gutters(e,H,max(1,round(L/27)))
 M.roof(parapet=.35,wall='Olive',vents=5)

def build81A(M):
 for e in M.edges:
  L=e.L;H=M.H;step=(H-.60)/5;entries=[(j+.5)*L/3 for j in range(3)] if e.i==1 else []
  if L<20:
   regular(e,'LightPanels',.6,H,5,blank=True);plinth(e,.6,'PlinthBrown',[])
   seams(e,.60,H,step,True);roof_ribs(e,round(L/.55),H-.40,.10,.46,'StoreCream');gutters(e,H,1)
  else:
   centers=[(j+.5)*L/8 for j in range(8)];centers=[s for s in centers if all(abs(s-q)>2.2 for q in entries)]
   regular(e,'LightPanels',.60,H,5,centers,2.60,'81A',entries,step=step);plinth(e,.60,'PlinthBrown',entries)
   make_balconies(e,centers,2.63,.60+step,step,4,'81A');seams(e,.60,H,step,True);roof_ribs(e,round(L/.56),H-.38,.14,.50,'StoreCream')
   gutters(e,H,3)
 M.roof(parapet=.28,toptrim='BrickBand',wall='LightPanels',vents=5)

def build81V(M):
 # Exact outline and two floors are corroborated. Facade and doorway arrangement are a conservative original approximation where no street view exists.
 # Long wing perimeter gets large classroom grouped glazing, unadorned brick and simple porch canopy.
 entrance_edges={4:[4.668],1:[8.0],14:[12.0]}
 for e in M.edges:
  L=e.L;H=M.H;entries=entrance_edges.get(e.i,[]);cuts=[];wins=[]
  step=(H-.65)/2
  for f in range(2):
   z=.65+step*f;wz0=z+.78;wz1=z+2.44
   if L>4.5:
    n=max(1,round(L/3.5))
    for i in range(n):
     s=(i+.5)*L/n;w=min(2.26,L/n-.65)
     if f==0 and any(abs(s-q)<2.05 for q in entries):continue
     a=s-w/2;b=s+w/2;cuts.append((a,b,wz0,wz1));wins.append((a,b,wz0,wz1))
  for s in entries:cuts.append((s-.82,s+.82,.31,2.55))
  e.openwall('PaleBrick',.65,H,cuts);plinth(e,.65,'PlinthBrown',entries)
  for i,w in enumerate(wins):e.window(*w,variant=(i+e.i*5)%16,frame='FrameIvory',panes=3,transom=True)
  for s in entries:e.door(s,1.64,.31,True,False,1.7)
  if L>4:
   e.box(.02,L-.02,-.025,.07,.63,.74,'Concrete','Trim');e.box(.02,L-.02,-.02,.045,3.57,3.67,'Concrete','Trim');e.box(.0,L,-.035,.13,H-.18,H-.06,'Concrete','Trim')
  if L>12:gutters(e,H,1)
 M.roof(parapet=.29,wall='PaleBrick',vents=3)

BUILD={'81':build81,'81A':build81A,'81B':build81B,'81V':build81V}
# Exact building models only; ground is a temporary rendering stage, not exported.
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True);MATS.clear();MANIFEST.clear();mat_setup()

def make_one(k):
 reset();id,n,h=MPO[k];source=json.load(open(SRC/f'House_{id}-source.json'));M=Model(source,n,h);BUILD[k](M);M.solid_collision();objs=M.finish()
 # Pack images in editable separate Blender source; exporter uses external paths manifest.
 used={m.name for o in objs for m in o.data.materials};
 for mat in list(bpy.data.materials):
  if mat.name not in used and mat.users==0:bpy.data.materials.remove(mat)
 for img in list(bpy.data.images):
  if img.users==0:bpy.data.images.remove(img)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=next(o for o in objs if o.name.endswith('_Shell'))
 # Export including hidden-render collision marker. Mesh only, exact conventional axis.
 f=OUT/(n+'.fbx');bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 bpy.ops.file.pack_all();bl=OUT/(n+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(bl),compress=True)
 stats={};bounds=[[] for _ in range(3)]
 for o in objs:
  o.data.calc_loop_triangles();stats[o.name]={'polygonCount':len(o.data.polygons),'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices),'materials':[m.name for m in o.data.materials]}
  for v in o.data.vertices:
   for j in range(3):bounds[j].append(v.co[j])
 out={'address':source['address'],'id':id,'name':n,'pivot':source['pivot'],'height':h,'worldConvention':'Blender X=x,Y=-world z,Z=h; prefab blenderModel=true, yaw0; no scale','footprint':source['rings'][0]['vertices'],'entrances':M.entrances,'boundsLocalBlender':[[min(a),max(a)] for a in bounds],'meshStats':stats,'materials':{q:v for q,v in MANIFEST.items() if q in used}}
 (OUT/(n+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)); print('S81_MODEL',k, sum(x['triangles'] for x in stats.values()),len(stats),len(M.entrances),flush=True)

if __name__=='__main__':
 keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(MPO)
 for k in keys:make_one(k)
