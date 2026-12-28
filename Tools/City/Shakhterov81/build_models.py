#!/usr/bin/env python3
import bpy, math, sys, json, os, random
from pathlib import Path
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT));from facade_core import *
SRC=ROOT/'source'/'raw';OUT=ROOT/'models';PRE=ROOT/'preview';OUT.mkdir(exist_ok=True);PRE.mkdir(exist_ok=True)
MPO={'81':('89918280704','Shakhterov81',15.0),'81A':('89918261248','Shakhterov81A',14.55),'81B':('89918237696','Shakhterov81B',18.55),'81V':('99072876544','Shakhterov81V',7.0)}

def mat_setup():
 init_materials()
 material('Taupe',(151,143,124),'roughcast_taupe',0,.08,(2.25,2.25));material('Olive',(161,151,131),'roughcast_olive',0,.07,(2.25,2.25));material('MauveTile',(166,115,111),'pink_plinth',0,.10,(2,2))
 for name in ['papa','komfort','meitan','directory','akvarelik','rossko','rossko_window','moyatsena','gratsiya','cson','bakery','81addr','81aaddr','81baddr','81vaddr']:
  material('Sign_'+name,(205,203,190),name,0,.24,(1,1))
 # normal maps use standard imported +Y tangent-space PNGs; retain explicit manifest.
 for key,base in [('Taupe','roughcast_taupe'),('Olive','roughcast_olive'),('LightPanels','plaster_light'),('PaleBrick','brick_pale'),('YellowBrick','brick_yellow'),('RedBrick','brick_red'),('Concrete','concrete'),('Roof','roof')]:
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
 L=e.L;H0=6.38;M=e.model
 # The observed elongated commercial frontage is a continuous white fascia above partitioned cream shops.
 e.quad(0,L,0,H0,-.01,'StoreCream','Shell')
 # Long raised dark tile podium with crimson edge. Steps cut into front rail positions, no duplicated r4.2.
 toe=3.10;depth=2.20;lev=.45
 e.box(0,L,0,depth,0,lev,'PlinthRed','Entrances');e.box(0,L,0,depth-.025,lev-.03,lev,'DarkTile','Entrances');e.box(0,L,0,depth,0,lev,'Collision','Collision')
 # actual photo shows step interruptions near multiple shop door groups. Exact front geometry based on estimated projected position.
 stairs=[(6.0,2.8),(19.0,2.8),(32.0,2.55),(45.0,2.9),(59.0,3.0)]
 for s,w in stairs:
  a=s-w/2;b=s+w/2
  for i in range(3):
   d0=depth+i*(toe-depth)/3;d1=depth+(i+1)*(toe-depth)/3;hh=.45-(i+1)*.142
   e.box(a,b,d0,d1,0,hh,'Concrete','Entrances');e.box(a,b,d0,d1,hh-.021,hh,'DarkTile','Entrances');e.box(a,b,d0,d1,0,hh,'Collision','Collision')
  for u in (a+.06,b-.06):
   e.rod(u,depth-.22,lev+.05,u,depth-.22,lev+.92,.018,'Metal','Entrances');e.rod(u,toe-.04,.04,u,toe-.04,.75,.019,'Metal','Entrances');e.rod(u,depth-.22,lev+.92,u,toe-.04,.75,.022,'Metal','Entrances')
  p=e.p(s,toe,0);base=e.p(s,.5,lev);M.entrances.append({'edge':e.i,'s':s,'kind':'commercial','toeWorld':[p[0]+M.pivot[0],.075,-p[1]+M.pivot[1]],'thresholdWorld':[base[0]+M.pivot[0],lev,-base[1]+M.pivot[1]],'width':w})
 p=0;sites=[]
 for s,w in stairs:
  a=s-w/2;b=s+w/2;sites.append((p,a));p=b
 sites.append((p,L))
 for a,b in sites:
  if b-a<.4:continue
  n=max(1,math.ceil((b-a)/1.9))
  for i in range(n+1):
   s=a+(b-a)*i/n;e.rod(s,depth-.12,lev,s,depth-.12,lev+.76,.021,'Metal','Entrances')
  for y in (.40,.76):e.rod(a,depth-.12,lev+y,b,depth-.12,lev+y,.018,'Metal','Entrances')
 # Continuous ground level background sign board with observed panels in order, geometric bounds from panorama pinhole ray projection.
 e.box(0,L,-.02,.48,.43,6.39,'StoreCream','Shopfront'); e.box(0,L,.47,.54,3.83,6.45,'StoreWhite','Shopfront')
 # Gaps/pillars between storefronts: glass groups alternating 3-pane units, signs positioned above.
 divisions=[0,7.8,21.5,26.35,31.2,36.3,L]
 segs=[('papa',0.15,7.55),('komfort',8.02,21.28),('meitan',21.70,26.10),('directory',26.48,30.98),('akvarelik',31.35,36.10),('rossko',37.2,L-.27)]
 e.box(0,L,.48,.54,6.26,6.45,'StoreWhite','Shopfront')
 for name,a,b in segs:
  e.sign(a,b,4.03,6.27,'Sign_'+name,.557)
 for a,b in zip(divisions,divisions[1:]):
  span=b-a;cnt=max(1,round(span/3.5))
  for i in range(cnt):
   s0=a+.21+i*(span-.42)/cnt;s1=a+.21+(i+1)*(span-.42)/cnt;g=.19
   if s1-s0<.8:continue
   e.box(s0-.05,s1+.06,.54,.56,.45,.67,'DarkTile','Shopfront')
   isdoor=any(s0<x<s1 for x,_ in stairs);base=.45 if isdoor else .69
   e.window(s0+g,s1-g,base,3.82,.557,3+i+int(a),'FrameIvory',max(2,round((s1-s0)/.92)),True,False)
   if a>=36.3 and not isdoor:
    # Distinct red diagonal visual branding on observed side of Rossko store windows.
    j=(i+int(a))%4;u0=(j%2)*.5+.002;u1=u0+.496;v1=1-(j//2)*.5-.002;v0=v1-.496;e.quad(s0+.22,s1-.22,base+.08,3.76,.615,'Sign_rossko_window','Signage',[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
   if isdoor:
    s=(s0+s1)*.5; e.rod(s-.10,.63,1.47,s-.10,.63,1.76,.018,'MetalLight','Entrances');e.rod(s+.1,.63,1.47,s+.1,.63,1.76,.018,'MetalLight','Entrances')
 # The photographed low gallery extends before the main southern block. Keep only the verified available envelope, not over the real cross-driveway.
 a=-5.4;b=0.; e.box(a,b,-3.0,.48,0,6.25,'StoreCream','Shopfront');e.box(a,b,-3.06,.54,6.25,6.40,'Roof','Roof');e.box(a,b,-3.0,.48,0,6.25,'Collision','Collision')
 e.box(a,b,.48,.54,3.83,6.38,'StoreWhite','Shopfront');e.sign(a+.10,b-.10,4.03,6.25,'Sign_bakery',.557)
 e.window(a+.24,a+1.65,.68,3.82,.557,8,'FrameIvory',2,True,False);e.window(a+1.85,a+3.45,.45,3.82,.557,6,'FrameIvory',2,True,False);e.window(a+3.6,b-.18,.68,3.82,.557,5,'FrameIvory',2,True,False)
 e.box(a,b,.48,2.2,0,.45,'PlinthRed','Entrances');e.box(a,b,.48,2.175,.42,.45,'DarkTile','Entrances');e.box(a,b,.48,2.2,0,.45,'Collision','Collision')
 for i in range(3):
  d0=2.2+i*.15;d1=2.2+(i+1)*.15;hh=.45-(i+1)*.142;e.box(a+1.58,a+3.82,d0,d1,0,hh,'Concrete','Entrances');e.box(a+1.58,a+3.82,d0,d1,0,hh,'Collision','Collision')
 p=e.p(-2.7,2.65,0);base=e.p(-2.7,.557,.45);M.entrances.append({'edge':e.i,'s':-2.7,'kind':'commercial annex (confirmed gallery, approximate envelope)','toeWorld':[p[0]+M.pivot[0],.075,-p[1]+M.pivot[1]],'thresholdWorld':[base[0]+M.pivot[0],.45,-base[1]+M.pivot[1]],'width':2.24})
 # storefront posts between glass; fascia edge caps and narrow downspouts.
 for s in divisions[1:-1]:e.box(s-.11,s+.11,.48,.60,.45,3.83,'StoreCream','Shopfront')

 # Decorative star is recreated at its true external site position by the common-yard model.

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
  # CSON already has the photographed deep ribbed BLUE canopy below. Do not layer a second generic concrete canopy across its visible lettering.
  e.door(s,w,.33,tag!='cson',True,2.15)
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
  # 2025 panorama: the recognizable mauve paint covers the full lower story around the windows south of Gratsiya/CSO. Gray base below, no pink beyond observed commercial boundary.
  if e.i==6:e.wall_paint=[(0,64.0,.68,.68+step,'MauveTile')]
  regular(e,'Olive',.68,H,5,centers,2.74,'81',entries,step=step);plinth(e,.68,'Concrete' if e.i==6 else 'PlinthBrown',entries)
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
