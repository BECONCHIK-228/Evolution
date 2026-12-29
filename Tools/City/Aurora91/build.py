import bpy, math, sys, json, random
from pathlib import Path
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT));from facade import *
from mathutils.geometry import tessellate_polygon
from mathutils import Vector
SOURCES=json.load(open(ROOT/'source/nearby.json'));OUT=ROOT/'models';PRE=ROOT/'preview';OUT.mkdir(exist_ok=True);PRE.mkdir(exist_ok=True)
# The raw KMC ring is retained. The existing ManualEdits transform for 91 is recorded only in metadata;
# actual art coordinates remain relative to its original pivot.
ITEMS={'91':('194199482368','Shakhterov91',(39.762085,-37.30481),46.9),'91A':('89918309376','Shakhterov91A',(0,0),26.6),'Service':('369652520960','AuroraCourtService360988790',(0,0),4.2)}

def mat_setup():
 MATS.clear();MANIFEST.clear()
 def M(key,c,tex=None,met=0,sm=.13,rep=(2.5,2.5)):return material(key,c,tex,met,sm,rep)
 for key,c,tex,rep in [('Cream',(188,183,166),'cream',(2.4,2.4)),('Red',(145,84,81),'red',(2.4,2.4)),('Plinth',(142,91,79),'plinth',(2.4,2.4)),('GreyBrick',(120,119,111),'graybrick',(3.2,0.92))]:
  m=M(key,c,tex,0,.12,rep);p=ROOT/'textures'/('A91_'+tex+'_normal.png');img=bpy.data.images.load(str(p),check_existing=True);img.colorspace_settings.name='Non-Color';nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=img;n=nt.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.45 if tex!='graybrick' else .65;nt.links.new(t.outputs['Color'],n.inputs['Color']);nt.links.new(n.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal']);MANIFEST[m.name]['normalPath']='Textures/Aurora91/'+p.name;MANIFEST[m.name]['normalStrength']=.5
 M('Glass',(95,115,128),'glass',.04,.58,(1,1));M('SignAtlas',(255,255,255),'signs',0,.26,(1,1));M('Number',(255,255,255),'number',0,.13,(1,1))
 # Four common existing materials are linked directly by the installation script; only these shared new procedural tiles are unique.
 for key,c,met,sm in [('Concrete',(143,137,126),0,.14),('Roof',(88,87,84),0,.08),('MetalLight',(201,199,192),.30,.42),('FrameIvory',(232,233,226),.03,.39),('FrameWood',(128,102,75),0,.18),('FrameDark',(81,81,75),.03,.30),('Shadow',(56,58,56),0,.06),('PaleGrey',(175,171,160),0,.13),('VentDark',(54,53,49),0,.12),('MetalDark',(69,57,51),.21,.43),('Metal',(111,107,99),.32,.42),('FixtureWhite',(209,213,207),.07,.26),('DoorBrown',(105,82,61),.10,.22),('IvorySheet',(205,201,187),0,.20),('PaleBrick',(167,146,127),0,.1),('DarkTile',(111,92,81),0,.22),('StoreWhite',(227,225,217),.02,.35),('StoreGreen',(0,105,98),.10,.32),('StoreBlue',(25,128,157),.05,.32),('RoofBrick',(153,83,56),0,.1),('Light',(229,218,191),0,.16),('Collision',(80,90,100),0,.1),('RoofCap',(164,158,143),.17,.23),('ServiceWall',(159,158,147),0,.1),('GreenDoor',(90,103,87),.12,.23),('RedWindow',(168,104,75),0,.15)]:M(key,c,None,met,sm)

def edge(M,a,b,i):
 e=Edge.__new__(Edge);e.model=M;e.i=i;e.a=Vector(a);e.b=Vector(b);e.L=(e.b-e.a).length;e.t=(e.b-e.a)/e.L;e.n=Vector((-e.t.y,e.t.x));e.out=Vector((e.n.x,e.n.y,0));return e

def polytri(poly):
 p=[Vector((v[0],v[1],0))for v in poly];return [[p[v] if isinstance(v,int) else v for v in ts] for ts in tessellate_polygon([p])]
def addroof(M,poly,H,det=True):
 for ts in polytri(poly):
  uv=[(v.x/2.5,v.y/2.5)for v in ts];M.batch('Roof').add([(v.x,v.y,H)for v in ts],'Roof',uv,normal=(0,0,1))
  if det:
   M.batch('Collision').add([(v.x,v.y,H)for v in ts],'Collision',normal=(0,0,1));M.batch('Collision').add([(v.x,v.y,-.06)for v in ts],'Collision',normal=(0,0,-1))

def wallphysical(M,e,z0,z1,det):
 if det:M.batch('Collision').add([e.p(0,0,z0),e.p(e.L,0,z0),e.p(e.L,0,z1),e.p(0,0,z1)],'Collision',normal=e.out)

def parapet(e,roof,wall,height=.38,cap=True,det=True):
 e.box(0,e.L,-.16,.045,roof-.09,roof+height,wall,'Roof')
 if cap:e.box(0,e.L,-.19,.075,roof+height,roof+height+.05,'RoofCap','Roof')
 # A low simplified parapet body on the physically accessible roof.
 if det:e.box(0,e.L,-.16,.045,roof-.09,roof+height,'Collision','Collision')

def simplewin(e,a,b,z0,z1,dep,idx,panes=2,det=True,frame='FrameIvory',sill=False):
 if det:e.window(a,b,z0,z1,dep,idx,frame,panes,False,sill);return
 # Distant model: opaque recess, visible glazing and face-only white frames.
 e.quad(a,b,z0,z1,dep-.003,'Shadow','Frames');fw=.065;span=(b-a-2*fw)/panes
 for x in (a,b-fw):e.quad(x,x+fw,z0,z1,dep+.025,frame,'Frames')
 for h in (z0,z1-fw):e.quad(a+fw,b-fw,h,h+fw,dep+.025,frame,'Frames')
 for j in range(panes):
  l=a+fw+span*j;r=l+span
  if j>0:e.quad(l-fw*.5,l+fw*.5,z0+fw,z1-fw,dep+.025,frame,'Frames')
  e.glazing(l+(fw*.5 if j>0 else 0),r-(fw*.5 if j<panes-1 else 0),z0+fw,z1-fw,dep+.008,idx+j)

def loggia(e,a,b,h,story,idx,det=True,full=False,depth=.34):
 # Visible projecting slab, the glass facade sits outward of the original wall; anchor at source edge.
 # Through-glazed Soviet/new-development balcony colours; no fake depth on upper facade.
 e.box(a-.06,b+.06,-.03,depth+.07,h-.11,h+.045,'FrameIvory','Loggia')
 e.box(a-.04,b+.04,-.025,depth+.065,h+story-.13,h+story-.045,'FrameIvory','Loggia')
 z0=h+.10 if full else h+.82;z1=h+story-.18
 if not full:e.box(a,b,depth-.03,depth+.01,h+.04,z0,'Cream','Loggia')
 simplewin(e,a+.02,b-.02,z0,z1,depth-.015,idx,max(2,round((b-a)/.76)),det,'FrameIvory')
 for side in (a,b):
  if not full:e.box(side-.04,side+.04,.03,depth,h+.04,z0,'Cream','Loggia')
  out=e.t.to_3d()*(1 if side==b else -1);pts=[e.p(side,.05,z0),e.p(side,depth,z0),e.p(side,depth,z1),e.p(side,.05,z1)];e.model.batch('Glazing').add(pts,'Glass',[(.004,.503),(.246,.503),(.246,.746),(.004,.746)],normal=out)
  if det:e.box(side-.04,side+.04,.0,depth+.035,z0,z0+.05,'FrameIvory','Loggia');e.box(side-.04,side+.04,.0,depth+.035,z1-.05,z1,'FrameIvory','Loggia')

def sign(e,a,b,z0,z1,style,det=True,short=False):
 uv=([(0,.51),(.60 if short else 1,.51),(.60 if short else 1,.996),(0,.996)] if style=='adora' else [(0,.004),(1,.004),(1,.49),(0,.49)])
 e.box(a,b,.055,.17,z0,z1,'StoreGreen' if style=='adora' else 'StoreBlue','Signage')
 e.quad(a,b,z0,z1,.174,'SignAtlas','Signage',uv)

def stepentry(e,s,width,h,depth=2.2,commercial=False,det=True):
 if det:e.door(s,width,h,canopy=not commercial,commercial=commercial,depth=depth)
 else:
  a=s-width/2;b=s+width/2;e.quad(a,b,h,h+2.25,-.04,'Glass' if commercial else 'DoorBrown','Entrance');e.box(a-.35,b+.35,0,depth,0,h,'Concrete','Entrance')
  if not commercial:e.box(a-.48,b+.48,0,depth*.7,h+2.25,h+2.43,'Concrete','Entrance')

def ramp(e,s0,s1,depth,z0,z1,det=True):
 # A real sloped threshold approach adjacent to the Adora landing; attach only at the door side.
 pr=[e.p(s,d,h)for k in (0,1)for d in (.05,depth)for s,h in ((s0,z0 if k else 0),(s1,z1 if k else 0))];faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];mid=sum((Vector(p)for p in pr),Vector())/8
 for f in faces:
  vs=[pr[i]for i in f];norm=sum((Vector(v)for v in vs),Vector())/4-mid;e.model.batch('Entrance').add(vs,'Concrete',normal=norm)
  if det:e.model.batch('Collision').add(vs,'Collision',normal=norm)
 if det:
  for d in (.10,depth-.1):
   for h in (.48,.85):e.rod(s0,d,z0+h,s1,d,z1+h,.024,'MetalDark','Entrance',6)
   for i in range(5):
    t=i/4;ss=s0+(s1-s0)*t;h=z0+(z1-z0)*t;e.rod(ss,d,h,ss,d,h+.85,.018,'MetalDark','Entrance',6)
 # Toe of ramp at ground, registered for continuous yard route.
 if det:
  s=s1 if z1==0 else s0;pt=e.p(s,depth*.55,0);e.model.entrances.append({'edge':e.i,'s':s,'kind':'commercial_ramp','toeWorld':[pt[0]+e.model.pivot[0],.075,-pt[1]+e.model.pivot[1]],'width':depth})

def roofunit(e,s,d,h,key='RoofBrick',det=True):
 e.box(s-.48,s+.48,d-.45,d+.45,h,h+.86,key,'Roof');e.box(s-.58,s+.58,d-.52,d+.52,h+.86,h+.96,'RoofCap','Roof')
 if det:e.box(s-.48,s+.48,d-.45,d+.45,h,h+.96,'Collision','Collision')

# 91 modern complex: each level of its L-shaped plan has the exact base KMC perimeter.
# Full height is restricted to the real corner tower, not all of both 10-storey wings.
def facade91(e,roof,floors,kind,det,entry=None,redframe=False,store=None,stepBase=0):
 L=e.L;base=3.68;story=(roof-base-.16)/(floors-1);cuts=[];wins=[];bays=[]
 # Cabinet module groups model real broad strips of white-framed glass rather than identical flat squares.
 if kind=='tower0': bays=[(.13,.41),(.49,.70)];marks=[(.42,.48),(.70,.77)];blank=[(.78,1.)]
 elif kind=='tower1': bays=[(.19,.42),(.57,.84)];marks=[(.43,.49)];blank=[(0,.18)]
 elif kind=='lowerMam': bays=[(.15,.31),(.49,.65),(.76,.91)];marks=[];blank=[]
 elif kind=='lowerRoad': bays=[(.075,.35),(.55,.88)];marks=[(.35,.40)];blank=[]
 elif kind=='inner': bays=[(.19,.38),(.65,.84)] if L>13 else [(.32,.68)];marks=[];blank=[]
 else:bays=[(.18,.42),(.61,.85)] if L>=11 else [(.27,.73)];marks=[];blank=[]
 for aa,bb in bays:
  a=max(.44,aa*L);b=min(L-.43,bb*L)
  if b-a>1.3: bays0=e.model.__dict__.setdefault('_dummy',[])
 # Exterior upper envelope with cream stoneware field and burgundy base / vertical accents.
 bandTop=base+story*1.65
 paint=[(0,L,max(0,stepBase),min(roof,bandTop),'Red')]
 if store=='adora':paint.insert(0,(0,L,.60,2.77,'Cream'))
 for a,b in marks:paint.append((a*L,b*L,max(bandTop,stepBase),roof,'Red'))
 # Lower 10-floor Mamontova facade has a rectangular reddish picture frame enclosing the central bay.
 frameBand=None
 if redframe:
  a,b=.08*L,.41*L;z0=base+story*4;z1=roof-.55;th=.63
  paint.extend([(a,b,z1-th,z1,'Red'),(a,b,z0,z0+th,'Red'),(a,a+th,z0,z1,'Red'),(b-th,b,z0,z1,'Red')]);frameBand=(a,b,z0,z1)
 if kind.startswith('tower'):
  paint.append((0,L,roof-1.6,roof,'Red'))
 e.wall_paint=paint
 # Ground storefront base: Adora corner blind wall, neighboring dental has actual low wide strip windows.
 entries=[] if not entry else list(entry)
 if stepBase==0:
  if store=='adora':ground=[]
  elif store=='sib':ground=[(L*.24,2.6),(L*.68,2.6),(L*.88,1.9)]
  else:ground=[((i+.5)*L/max(1,round(L/3.3)),1.63) for i in range(max(1,round(L/3.3)))]
  for ss,w in ground:
   if any(abs(ss-x)<w/2+dw/2+.24 for x,dw,h,c,depth in entries):continue
   cuts.append((ss-w/2,ss+w/2,.83,2.48));wins.append((cuts[-1],11+len(wins),False))
  for ss,w,h,c,depth in entries:cuts.append((ss-w/2,ss+w/2,h,h+2.26))
 # Repeat flat units with clipped vertical loggia strips and separate regular windows.
 openings=[]
 for aa,bb in bays:
  a=max(.5,aa*L);b=min(L-.5,bb*L)
  if b-a>1.25:openings.append((a,b))
 n=max(1,round(L/2.8));centers=[(k+.5)*L/n for k in range(n)]
 for f in range(1,floors):
  h=base+(f-1)*story
  if h+story<stepBase+.04:continue
  # Crown of high tower is an almost continuous white-framed glazed top belt (observed above the two vertical stacks).
  upper=kind.startswith('tower') and f>=floors-2
  if upper:
   if h+.08>=stepBase:cuts.append((.36,L-.36,h+.13,h+story-.33));wins.append((cuts[-1],f*7+e.i*3,True))
   continue
  for j,(a,b) in enumerate(openings):
   if h+.07<stepBase:continue
   # The projected slabs have their own close-range geometry; reveal cut behind glass at the wall plane.
   z0=h+.10;z1=h+story-.18;cuts.append((a,b,z0,z1))
   wins.append((cuts[-1],f*9+j*3,('bay',h,story,(kind.startswith('tower') and (f>floors-4 or j%2==0)))))
  for j,s in enumerate(centers):
   w=min(1.38,L/n-.45)
   if any(a-.26<s+w/2 and b+.26>s-w/2 for a,b in openings) or any(a*L<s<b*L for a,b in blank) or any(a*L<s<b*L for a,b in marks):continue
   if h+.75<stepBase:continue
   cuts.append((s-w/2,s+w/2,h+.68,h+2.11));wins.append((cuts[-1],f*4+j*5,False))
 e.openwall('Cream',max(0,stepBase),roof,cuts)
 # Actual visible casement glass, step recessed openings and true boxed projections.
 for q,idx,k in wins:
  a,b,z0,z1=q
  if isinstance(k,tuple):_,h,dy,full=k;loggia(e,a,b,h,dy,idx,det,full,.38 if kind.startswith('tower') else .28)
  else:simplewin(e,a,b,z0,z1,-.15,idx,round((b-a)/.8) if b-a>2 else 2,det,sill=det)
 if stepBase==0:
  for ss,w,h,c,depth in entries:stepentry(e,ss,w,h,depth,c,det)
  # Brick/cassette decorative ground line and actual vents/fixtures, not collidable signage.
  if store=='adora':e.box(.08,L-.08,.007,.035,.01,.58,'Plinth','GroundTrim')
 if det and L>12:
  for f in (2,4,8):
   if f<floors-1 and (f+e.i)%2==0:
    s=L*.82
    if not any(a-.35<s<b+.35 for a,b in openings):e.AC(s,base+(f-1)*story+.32)
 wallphysical(e.model,e,max(0,stepBase)-(.05 if stepBase==0 else 0),roof,det);parapet(e,roof,'Red' if kind.startswith('tower') else 'Cream',.80 if kind.startswith('tower') else .58,det=det)

def make91(M,det):
 A,B,C,D,E,F=map(Vector,M.poly);u=(B-A).normalized();v=(C-B).normalized();P=B+u*(E-B).dot(u);Q=B+v*(E-B).dot(v)
 # Main tower 16 floor facade and upper parapet; two 10-floor lower blocks, one source KMC outline.
 H=46.02;L=28.35;L2=31.10
 facade91(edge(M,A,P,0),L,10,'lowerMam',det,redframe=True)
 e0=edge(M,P,B,0);facade91(e0,H,17,'tower0',det,store='adora');sign(e0,e0.L-8.6,e0.L-.05,2.70,3.43,'adora',det,short=True)
 e1=edge(M,B,Q,1);facade91(e1,H,17,'tower1',det,entry=[(8.65,2.1,.71,True,2.65)],store='adora');sign(e1,.05,7.40,2.70,3.43,'adora',det);ramp(e1,9.95,14.4,1.67,.71,0,det)
 e1.quad(.52,1.67,8.4,9.6,.005,'Number','Signage',[(0,0),(1,0),(1,1),(0,1)])
 e2=edge(M,Q,C,1);facade91(e2,L2,11,'lowerRoad',det,entry=[(4.65,1.55,.47,True,1.72)],store='sib');sign(e2,2.25,8.2,2.93,3.54,'sib',det)
 facade91(edge(M,C,D,2),L2,11,'side',det)
 facade91(edge(M,D,E,3),L2,11,'inner',det,entry=[((D-E).length*.52,1.36,.33,False,1.75)])
 e4=edge(M,E,F,4);facade91(e4,L,10,'inner',det,entry=[(e4.L*.27,1.36,.34,False,1.68),(e4.L*.76,1.36,.34,False,1.68)])
 facade91(edge(M,F,A,5),L,10,'side',det)
 # At the two real changes of roof height, exposed tower faces begin at the adjacent roof plane.
 facade91(edge(M,Q,E,11),H,17,'tower1',det,stepBase=L2);facade91(edge(M,E,P,12),H,17,'tower0',det,stepBase=L)
 for poly,h in [([A,P,E,F],L),([P,B,Q,E],H),([Q,C,D,E],L2)]:addroof(M,poly,h,det)
 for e,d,h,s in [(edge(M,A,P,0),-2.8,L,9),(edge(M,B,Q,1),-3.6,H,8),(edge(M,Q,C,1),-2.8,L2,9)]:roofunit(e,s,d,h,'RoofBrick',det)
 M.roofParts=[([tuple(p)for p in a],h)for a,h in [([A,P,E,F],L),([P,B,Q,E],H),([Q,C,D,E],L2)]]

# 91A's real three stepped wings, enclosed balconies and cylindrical stair projections are distinct from newer house 91.
def facade91a(e,roof,floors,courtyard,det,entries=(),stepBase=0,columns=None):
 L=e.L;plinth=.55;story=(roof-plinth-.12)/floors;cuts=[];wins=[];bal=[];entries=list(entries)
 if columns is None:
  n=max(1,round(L/(3.1 if courtyard else 2.95)));columns=[(i+.5)*L/n for i in range(n)]
 for f in range(floors):
  h=plinth+f*story
  for j,s in enumerate(columns):
   islog=(j%3==1 or (j%4==2 and L>18))and f>0
   w= min(2.42 if islog else 1.48,L/max(1,len(columns))-.36)
   if h+story<stepBase+.02 or w<.62 or s-w/2<.40 or s+w/2>L-.40:continue
   if f==0 and any(abs(s-q)<w*.5+dw*.5+.2 for q,dw,z in entries):continue
   if courtyard and islog:
    q=(s-w/2,s+w/2,h+.15,h+story-.27);cuts.append(q);bal.append((s,w,h,story,j,f))
   elif islog:
    q=(s-w/2,s+w/2,h+.63,h+2.00);cuts.append(q);wins.append((q,j,f,True))
   else:q=(s-w/2,s+w/2,h+.76,h+2.15);cuts.append(q);wins.append((q,j,f,False))
 if stepBase==0:
  for s,w,z in entries:cuts.append((s-w/2,s+w/2,z,z+2.24))
 e.wall_paint=[(0,L,0,min(plinth,roof),'Concrete')]
 e.openwall('GreyBrick',max(0,stepBase),roof,cuts)
 for q,j,f,islog in wins:
  a,b,z0,z1=q;k=j+f*11+e.i*17;closed=islog and k%10==2
  if closed:
   e.quad(a,b,z0,z1,-.17,'GreyBrick','Window');e.quad(a,b,z0,z0+.12,-.12,'RedWindow','Window');simplewin(e,a+.16,b-.16,z0+.20,z1-.13,-.11,k,3,det,'FrameWood',False)
  else:simplewin(e,a,b,z0,z1,-.16,k,max(2,round((b-a)/.61)),det,'FrameWood' if k%11 in (2,6) else 'FrameIvory',det)
 for s,w,h,dy,j,f in bal:
  a=s-w/2;b=s+w/2;D=.78;k=j*19+f*7+e.i
  e.box(a-.09,b+.09,-.02,D+.07,h-.13,h+.05,'Concrete','Balcony')
  e.box(a,b,D-.06,D+.03,h+.04,h+.84,'GreyBrick','Balcony')
  for pos in (a,b):e.box(pos-.042,pos+.042,.04,D,h+.05,h+.84,'GreyBrick','Balcony')
  if k%13 not in (0,1):
   simplewin(e,a+.04,b-.04,h+.88,h+dy-.27,D-.03,k,max(3,round(w/.79)),det,'FrameDark' if k%7==0 else 'FrameIvory',False)
   e.box(a,b,D-.06,D+.04,h+dy-.25,h+dy-.06,'Concrete','Balcony')
   if det:
    for pos in (a,b):e.box(pos-.036,pos+.036,.03,D,h+.84,h+dy-.08,'FrameIvory','Balcony')
  else:
   e.quad(a,b,h+.08,h+dy-.12,-.16,'GreyBrick','Balcony');simplewin(e,a+.22,b-.18,h+.25,h+dy-.36,-.10,k,2,det,'FrameWood' if k%2 else 'FrameIvory')
   if det:e.rod(a,D+.04,h+.84,b,D+.04,h+.84,.022,'MetalDark','Balcony',6)
 if stepBase==0:
  for s,w,z in entries:stepentry(e,s,w,z,1.6,False,det)
  if det and L>17:
   for f in range(2,floors-1,3):
    s=L*.58
    if any(abs(s-q)<1.0 for q in columns):e.AC(min(L-.6,s+.9),plinth+f*story+.4)
 wallphysical(e.model,e,max(0,stepBase)-(.05 if stepBase==0 else 0),roof,det);parapet(e,roof,'GreyBrick',.38,det=det)

def staircore(e,s,r,H,det):
 # Visible rounded gray shaft photographed on Mamontova. Half-cylinder, not a fictional windowed tower.
 n=18 if det else 8;M=e.model
 for i in range(n):
  t0=math.pi*i/n;t1=math.pi*(i+1)/n;a=e.p(s+r*math.cos(t0),r*math.sin(t0),0);b=e.p(s+r*math.cos(t1),r*math.sin(t1),0);q=[a,b,(b[0],b[1],H),(a[0],a[1],H)];norm=Vector((math.cos((t0+t1)/2)*e.t.x+math.sin((t0+t1)/2)*e.n.x,math.cos((t0+t1)/2)*e.t.y+math.sin((t0+t1)/2)*e.n.y,0));M.batch('StairTowers').add(q,'GreyBrick',normal=norm)
  if det:M.batch('Collision').add(q,'Collision',normal=norm)
 for z in (H,):
  pts=[e.p(s+r*math.cos(math.pi*i/n),r*math.sin(math.pi*i/n),z)for i in range(n+1)];M.batch('StairTowers').add(pts,'Roof',normal=(0,0,1))
  if det:M.batch('Collision').add(pts,'Collision',normal=(0,0,1))
 # Real shadowed horizontal roof canopy and narrow side slit windows of stair column.
 e.box(s-r-.20,s+r+.20,-.025,r+.26,H-.25,H-.035,'Concrete','StairTowers')
 for f in range(1,int(H/2.85)):
  h=f*2.85-.15
  for ss in (s-r-.32,s+r+.32):simplewin(e,ss-.18,ss+.18,h,h+.48,-.10,f+e.i,1,det,'FrameDark',False)

def make91a(M,det):
 V=[Vector(p)for p in M.poly];A,B,C,D,E,F,G,H=V;u=(B-A).normalized();v=(C-B).normalized();P=B+v*(E-B).dot(v);Q=A+u*(F-A).dot(u)
 mh=26.10;mid=23.20;low=17.45
 # External long wing has a two-storey height change near the shorter wing.
 e0=edge(M,A,Q,0);facade91a(e0,low,6,False,det,columns=[e0.L*.50] if e0.L>2 else[])
 e0b=edge(M,Q,B,0);facade91a(e0b,mid,8,False,det,columns=[e0b.L*.15,e0b.L*.43,e0b.L*.78]);staircore(e0b,e0b.L*.48,1.27,mid-.20,det)
 e1a=edge(M,B,P,1);facade91a(e1a,mid,8,False,det,columns=[e1a.L*.50])
 e1=edge(M,P,C,1);facade91a(e1,mh,9,False,det,columns=[2.5,5.25,8.1,11.0,14.0,17.1,20.0,22.9,25.9,28.8,31.8,34.8]);staircore(e1,7.30,1.55,mh-.45,det)
 facade91a(edge(M,C,D,2),mh,9,False,det)
 e3=edge(M,D,E,3);facade91a(e3,mh,9,True,det,entries=[(7.5,1.25,.25),(23.8,1.25,.26)])
 e4=edge(M,E,F,4);facade91a(e4,mid,8,True,det,entries=[(e4.L*.56,1.25,.27)])
 e5=edge(M,F,G,5);facade91a(e5,low,6,True,det,entries=[(e5.L*.55,1.25,.25)])
 facade91a(edge(M,G,H,6),low,6,False,det);facade91a(edge(M,H,A,7),low,6,False,det)
 facade91a(edge(M,F,Q,10),mid,8,False,det,stepBase=low,columns=[2.4,5.0,7.6])
 facade91a(edge(M,E,P,11),mh,9,False,det,stepBase=mid,columns=[3.0,6.0,9.0])
 # Split heights match the real staggered roof silhouette while retaining the exact raw perimeter.
 for p,h in [([A,Q,F,G,H],low),([Q,B,P,E,F],mid),([P,C,D,E],mh)]:addroof(M,p,h,det)
 for e,s,d,h in [(e0b,e0b.L*.62,-2.4,mid),(e1,e1.L*.47,-2.4,mh),(e5,e5.L*.36,-2.4,low)]:roofunit(e,s,d,h,'RoofBrick',det)
 M.roofParts=[([tuple(v)for v in p],h)for p,h in [([A,Q,F,G,H],low),([Q,B,P,E,F],mid),([P,C,D,E],mh)]]

def make_service(M,det):
 roof=4.05
 for e in M.edges:
  # Small light utility roof observed on satellite; exact function, hidden facades, and signage unverified.
  e.quad(0,e.L,0,roof,0,'ServiceWall');e.box(0,e.L,0,.03,0,.35,'Concrete','GroundTrim');wallphysical(M,e,-.05,roof,det);parapet(e,roof,'ServiceWall',.17,det=det)
 # Restrained service door on the approach side, deliberately no labels or invented businesses.
 e=M.edges[1];s=e.L*.50;e.box(s-.59,s+.59,.012,.075,.05,2.36,'GreenDoor','Door');e.box(s-.64,s+.64,.018,.036,.03,2.43,'MetalDark','DoorTrim')
 if det:e.rod(s+.42,.09,.96,s+.42,.09,1.15,.016,'MetalLight','Door',6)
 addroof(M,list(map(Vector,M.poly)),roof,det);M.roofParts=[(list(M.poly),roof)]

BUILD={'91':make91,'91A':make91a,'Service':make_service}

def source_for(k):
 id,n,offset,h=ITEMS[k];q=next(x for x in SOURCES if x['id']==id);src=dict(q);src['rings']=[{'vertices':[{'x':v['x'],'y':-v['y']}for v in ring['vertices']]}for ring in q['rings']];src['roof']=[{'x':v[0],'y':v[1]}for v in q['roof']];src['address']={'91':'проспект Шахтёров 91','91A':'проспект Шахтёров 91А','Service':'Дворовой корпус (назначение неизвестно)'}[k];return src

def build(k):
 bpy.ops.wm.read_factory_settings(use_empty=True);mat_setup();id,name,offset,H=ITEMS[k];src=source_for(k);M=Model(src,name,H);M.pivot=(M.pivot[0]+offset[0],M.pivot[1]+offset[1]);BUILD[k](M,True);near=M.finish()
 for o in near:
  if not o.name.endswith('_Collision'):o.name+='_LOD0'
 farM=Model(src,name+'_Far',H);BUILD[k](farM,False);far=[]
 for o in farM.finish():
  if o.name.endswith('_Collision'):bpy.data.objects.remove(o,do_unlink=True);continue
  o.name+='_LOD1';far.append(o)
 all=near+far
 for o in all:o.select_set(True)
 bpy.context.view_layer.objects.active=near[0]
 f=OUT/(name+'.fbx');bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 # Far mesh hidden for the editable Blender file; FBX contains both LODs, prefab authoring sets LODGroup.
 for o in far:o.hide_render=True;o.hide_set(True)
 bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'.blend')),compress=True)
 used={m.name for o in all for m in o.data.materials};stats={};bounds=[[]for _ in range(3)]
 for o in all:
  o.data.calc_loop_triangles();stats[o.name]={'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices),'materials':[m.name for m in o.data.materials]}
  if o not in far:
   for v in o.data.vertices:
    for j in range(3):bounds[j].append(v.co[j])
 report={'id':id,'name':name,'address':src['address'],'pivot':src['pivot'],'offset':{'x':offset[0],'y':0,'z':offset[1]},'height':H,'footprint':src['rings'][0]['vertices'],'entrances':M.entrances,'roofParts':M.roofParts,'boundsLocalBlender':[[min(a),max(a)]for a in bounds],'meshStats':stats,'materials':{q:v for q,v in MANIFEST.items() if q in used}}
 (OUT/(name+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False));print('A91_MODEL',name,'near',sum(s['triangles']for n,s in stats.items() if '_LOD0' in n),'far',sum(s['triangles']for n,s in stats.items() if '_LOD1' in n),'collision',sum(s['triangles']for n,s in stats.items() if n.endswith('_Collision')),'entrances',M.entrances,flush=True)

if __name__=='__main__':
 keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(ITEMS)
 for k in keys:build(k)
