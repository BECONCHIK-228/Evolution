"""Execute with Blender -b --factory-startup --python-exit-code 1 -P src/build.py"""
import bpy,sys,hashlib,random,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import *
from mathutils import Vector
atlas=json.load(open(root/'src/uv.json'))
MATERIAL='SB_West_CeramicGlass'
class Part:
 def __init__(self):self.verts=[];self.faces=[];self.uv=[];self.table={};self.seen=set()
 def face(self,points,key='base',flat=False):
  face=[]
  for p in points:
   v=tuple(round(c,5) for c in p)
   if v not in self.table:self.table[v]=len(self.verts);self.verts.append(v)
   face.append(self.table[v])
  if len(set(face))<len(face):return
  if tuple(sorted(face)) in self.seen:return
  self.seen.add(tuple(sorted(face)));self.faces.append(face)
  l,t,r,b=atlas[key]
  if flat:l,t,r,b=l+12,t+12,l+42,t+42
  self.uv.extend((x/2048,1-y/2048) for x,y in [(l,b),(l,t),(r,t),(r,b)][:len(face)])
 def bake(self,name):
  m=bpy.data.meshes.new(name);m.from_pydata(self.verts,[],self.faces);m.update()
  assert not m.validate(),name
  m.materials.append(mat)
  uv=m.uv_layers.new(name='Atlas')
  uv.data.foreach_set('uv',[x for pair in self.uv for x in pair])
  ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob)
  return sum(len(f)-2 for f in self.faces)
def vec(x,z,y):return (x,-z,y)
def axes(a,b):
 global u,v,o,L
 o=a;L,u,v=seg(a,b)
def pt(t,h,d):
 return vec(o[0]+u[0]*t+v[0]*d,o[1]+u[1]*t+v[1]*d,h)
def panel(t,h,w,H,d,key,flat=False):
 a=t-w/2;b=t+w/2
 g.face([pt(a,h,d),pt(a,h+H,d),pt(b,h+H,d),pt(b,h,d)],key,flat)
def box(t,h,w,H,d0,d1,key,front=None,rise=0,tilt=0,back=True):
 assert w>0 and H>0 and d1>d0
 a=t-w/2;b=t+w/2
 p=[pt(x,y+(rise if z==d1 else 0)+(tilt if x==b else 0),z) for z in (d0,d1) for x,y in [(a,h),(a,h+H),(b,h+H),(b,h)]]
 for ids in ((4,5,6,7),(0,1,5,4),(7,6,2,3),(5,1,2,6),(0,4,7,3),(3,2,1,0)):
  if not back and ids[0]==3:continue
  top=ids[0]==4
  g.face([p[k] for k in ids],front if front and top else key,not(top and front) and (min(H,w)<.8 or not top))
def cap(H,base=-.28):
 for j in range(0,len(d['roof']),3):
  poly=[vec(x,z,H) for x,z in d['roof'][j:j+3]]
  if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[0])).z<0:poly.reverse()
  g.face(poly,'roof')
  if phys:g.face([(x,y,base) for x,y,h in reversed(poly)])
def stair(e):
 t=e['offset'];w=e['width'];landing=e['landing'];h=e['thresholdWorld'][1];b=e['door'];r=landing+b;steps=e['steps'];shop=e['kind']!='residential';garden=n=='86А';store=n=='90M'
 if b>0:box(t,-.12,w+.27,h+2.56,-.1,b,'navy' if garden else 'white')
 box(t,-.12,w,h+.12,b,r,'step')
 for j in range(steps):
  if j+1<steps:box(t,-.12,w,h-(j+1)*.15+.12,r+.31*j,r+.31*(j+1),'step')
  if near and j+1<steps:box(t,h-(j+1)*.15-.027,w,.027,r+.31*(j+1)-.045,r+.31*(j+1)+.014,'yellow' if n=='88' and t<20 else 'silver')
 if phys:return
 dual=near and n=='88' and t<20 and shop
 if dual:
  for dx in [-1.03,1.03]:
   box(t+dx,h,1.91,2.38,b-.05,b+.19,'white')
   panel(t+dx,h+.33,1.65,1.93,b+.203,'w0')
   box(t+dx,h+.03,.066,2.29,b+.21,b+.25,'white')
   box(t+dx,h+.75,1.74,.073,b+.21,b+.25,'white')
   box(t+dx,h+1.93,1.79,.069,b+.21,b+.25,'white')
   panel(t+dx-.4,h+1.0,.6,.77,b+.251,'bird' if dx<0 else 'hours')
   box(t+dx+.14,h+.91,.042,.46,b+.25,b+.34,'silver')
 if not store:
  roof='ochre' if n=='27' else ('orange' if b>2 else 'blue') if garden else 'silver' if shop else 'cream'
  box(t,h+2.48,w+.54,.31 if n=='27' or garden else .16,-.05,r+.26,roof)
  if near:
   box(t,h+2.45,w+.53,.04,b-.04,r+.25,'dark')
   for side in (-1,1):
    box(t+side*(w*.5-.07),h,.10,2.48,r-.21,r-.11,roof)
 if far:
  panel(t,h,1.48,2.24,b+.04,'dark');return
 wide=shop or n in ('90','92','88')
 doorW=1.64 if wide else 1.16
 box(t,h,doorW+.24,2.34,b-.02,b+.08,'white' if shop else 'gray')
 for j in range(0 if dual else 2 if wide else 1):
  x=t+(j-.5)*doorW/2 if wide else t;dw=doorW/2 if wide else doorW
  box(x,h+.014,dw-.035,2.19,b+.075,b+.115,'white' if shop else 'dark')
  if shop:panel(x,h+.39,dw-.16,1.68,b+.123,'w5')
  if n=='88' and t<20 and shop and not j:
   panel(x,h+.63,.59,1.1,b+.14,'white')
   for k in range(5):panel(x,h+1.54-.1*k,.45,.042,b+.15,'navy')
  if store and e['edge']==1:
   panel(x,h+1,.49,.59,b+.14,'pink' if j==0 else 'sky')
   for k in range(3):panel(x,h+1.37-.11*k,.39,.044,b+.15,'white')
  xx=x+(.32*dw if not j else -.32*dw)
  box(xx,h+.81,.035,.43,b+.12,b+.18,'silver')
 if b>0 and not (n=="88" and t<20):
  for s in (-1,1):
   if w>2.65:panel(t+s*(w/4+.5),h+.34,w/2-.98,1.86,b+.025,'w0' if not garden else 'blue')
 if not shop:
  if levels==16:
   box(t+2.42,h-.3,1.1,2.36,-.03,.12,'dark')
   panel(t+2.42,h+1.02,.36,.33,.13,'gray')
   box(t+2.42,h+2.48,1.97,.16,-.06,r+.26,'cream')
   box(t+2.96,h,.09,2.48,r-.21,r-.11,'white')
  box(t+doorW*.56+.15,h+1.15,.146,.26,b,b+.11,'metal')
  panel(t+doorW*.56+.15,h+1.28,.074,.05,b+.112,'green')
  panel(t,h+2.24,.45,.15,b+.09,'navy')
  box(t,h+2.34,.42,.055,b+.37,b+.55,'white')
 if garden and b>2:
  panel(t-.97,h+1.5,.38,.42,b+.13,'wine')
  panel(t-1.42,h+1.5,.38,.42,b+.13,'wine')
  panel(t-.97,h+.72,.37,.73,b+.13,'yellow')
  box(t+1.73,h-.3,.64,3.54,b-.45,b+.47,'navy')
  for j in range(10):panel(t+1.73,h+1+j*.085,.32,.022,b+.49,'sky')
 if store:
  panel(t-.33,h+.99,.48,.62,b+.20,'cosHours' if e['edge']==1 else 'magHours')
  if e['edge']==1:panel(t+.33,h+.99,.48,.62,b+.20,'pharmHours')
  side=1 if e['edge']==1 else -1
  for k in range(3):box(t+side*(1.15+k*.86),0,.05,.97,1.7,1.75,'silver')
  for y in [.16,.49,.93]:box(t+side*2.01,y,1.81,.045,1.7,1.75,'silver')
  return
 for side in (-1,1):
  x=t+side*(w/2-.067)
  for y in (.42,.87):
   if not (side==1 and not shop and levels==16 or side==-1 and b>2):box(x,h+y,.045,.045,b+.04,r,'metal')
   if steps:box(x,h+y,.045,.045,r,r+steps*.31,'metal',rise=-h)
  for j in range(0,steps+1):
   a=r+.31*j
   box(x,h-.15*j,.04,.89,a-.02,a+.02,'metal')
 if n=='88' and shop:
  for dx in [-.84,-.19]:box(t+dx,h+.03,.115,.042,r-.08,r+.31*steps,'metal',rise=-h)
 # Lateral ramp alongside the three tower lobbies and the principal nursery entrance
def ramp(e):
 t=e['offset'];w=e['width'];h=e['thresholdWorld'][1];b=e['door'];r=b+e['landing'];length=8.6 if h>1 else 3.6
 side=-1 if n=='86А' else 1;x=t+side*(w+length)*.5
 box(x,h-.115 if side==1 else -.115,length,.115,b+.08,r,'step',tilt=-side*h)
 if not near:return
 for z in [b+.1,r-.06]:
  for j in range(8):
   xx=t+side*(w*.5+j*length/7);box(xx,h*(1-j/7),.045,.92,z,z+.05,'metal')
  for a in [.46,.91]:box(x,a+(h if side==1 else 0),length,.04,z,z+.05,'metal',tilt=-side*h)
def win(t,y,w,H,key,d0=.048):
 if near:
  box(t,y-.05,w+.12,H+.11,d0-.047,d0+.004,'metal',back=False)
  box(t,y,w,H,d0,d0+.05,'silver',key,back=False)
  box(t,y-.061,w+.21,.06,d0,d0+.154,'silver',back=False)
  if y<6:
   box(t,y,.052,H,d0+.05,d0+.089,'white')
 else:panel(t,y,w,H,d0+.03,key)
def facade(t,w,y,h,key):
 if w<.04:return
 k=max(1,round(w/4.5)) if near else 1
 for j in range(k):panel(t-w/2+(j+.5)*w/k,y,w/k,h,0,key)
def balcony(a,b,k,col,mode='full',depth=.59,accent=None):
 y=pl+k*fh;w=b-a;t=(a+b)*.5;hi=fh-.054
 if mode=='ribbon':dh=1.09
 elif mode=='full':dh=.13
 else:dh=.86
 if near:
  box(t,y,w,fh,-.004,depth-.024,col,back=False)
  box(t,y+dh-.045,w,.055,depth-.03,depth+.045,'silver',back=False)
  if mode!='ribbon':
   for edge in [a+.008,b-.008]:box(edge,y+.08,.042,fh-.08,.04,depth+.025,'white')
 m=max(1,round(w/(3.68 if mode=='ribbon' else 3.7)))
 for l in range(m):
  sw=w/m;x=a+sw*(l+.5);tile='w'+str((k*5+l*7+int(t*4))%16+(16 if mode!='ribbon' else 0))
  if mode=='ribbon':tile='w'+str(12+(k*5+l*7+int(t*4))%4)
  if far and l==0:box(t,y,w,fh,-.004,depth-.024,col,back=False)
  panel(x,y+dh,sw-.026 if near else sw,hi-dh,depth,tile)
  if accent:
   lower=accent(l,m,k)
   if lower:
    panel(x,y+.10,sw-.035,fh*.33,depth+.025,lower)
    if near:
     for step in range(1,5):panel(x+sw*(step/5-.5),y+.10,.045,fh*.33,depth+.032,'silver',True)
  if near:
   box(x-sw*.5+.022,y+dh,.057,hi-dh,depth-.02,depth+.04,'white',back=False)
   if k<3:
    for s in ([.2,.4,.6,.8] if mode!='ribbon' else [.25,.5,.75]):box(x+sw*(s-.5),y+dh,.038,hi-dh,depth,depth+.034,'white',back=False)
 if near and k==0:box(t,y-.11,w,.11,0,depth+.01,'base')
 if k==levels-1:
  box(t,y+fh,w,.98,-.10,depth+.06,col)
  if near:box(t,y+fh+.96,w+.06,.06,-.12,depth+.13,'silver')
def chevron(t,w,y):
 if near:
  for j in (-1,1):
   box(t+j*(w/4+.63),y+.59,w*.5-1.26,.32,.6,.73,'ochre')
   box(t+j*.64,y+.59 if j<0 else y-.24,1.28,.32,.6,.73,'ochre',tilt=.83*j)
def avoid(t,y,delta=1.58):
 return y==0 and any(abs(t-e['offset'])<max(delta,e['width']/2+.82) for e in doors)
def plant_ac(t,y):
 if near:
  box(t,y,.85,.58,.02,.46,'cream')
  box(t,y+.064,.47,.45,.46,.493,'gray')
  for j in range(6):panel(t,y+.11+j*.063,.44,.018,.5,'metal',True)
def towers():
 # Work on the uninterrupted west elevation of No 90 across the collinear KMC join.
 west=i==(4 if n=='90' else 3);east=i==(2 if n=='90' else 1);north=i==(3 if n=='90' else 2)
 if n=='90' and i==0:return
 if west and n=='90':axes(p[4],p[1])
 for k in range(levels):
  y=pl+k*fh
  color=('rose' if n=='88' else 'red') if k<2 else 'cream'
  if west:
   threshold={'88':4,'90':3,'92':4}[n]
   if k<threshold:facade(L/2,L,y,fh,color)
   else:facade(3.35,6.7,y,fh,color)
   if n=='88':panel(3.4,y,6.8,fh,.012,'red')
   for j in range(12):
    t=(j+.5)*L/12
    if (k<threshold or j<2) and not avoid(t,k,2.1) and not(n=='90' and k==0 and t<15.2):win(t,y+.81,1.52,1.55,'w'+str((k+3*j)%16))
   if k>=threshold:
    def accent(j,m,k):
     if n=='88':
      if j>=m//2 and k<8:return 'wine'
      if k==10 and j>1:return 'pink'
     if n=='90' and (j in (2,m-2) and k>=9 or k==9 and 2<=j<=m-2):return 'wine'
     if n=='92' and (k==9 and 1<=j<m-1 or j in (1,m-2) and k>9):return 'red'
    balcony(6.32,L-.10,k,'sand' if n=='88' else 'cream',depth=.89,accent=accent)
   if near and k in (3,6,10,12):plant_ac(5.85,y+.45)
  elif east:
   facade(L/2,L,y,fh,color)
   if 4<=k<7:panel(L*.245,y,L*.49,fh,.012,'ochre' if n=='88' else 'red')
   if k>=13:panel(L*.553,y,L*.17,fh,.018,'red')
   for j in range(13):
    t=L*(j+.5)/13
    if (3<=j<=4 and k>=4) or (9<=j<=10 and k>=2) or avoid(t,k,2.7):continue
    win(t,y+.87,.86 if j in (6,7) else 1.53,1.47,'w'+str((j*5+k)%16))
   if k>=4:balcony(L*.225,L*.4,k,'sand',depth=.83)
   if k>=2:balcony(L*.694,L*.883,k,'sand',depth=.83)
  else:
   if north and n=='88':color='red'
   if not north and 2<=k<=5:color='ochre' if n=='88' else 'red'
   facade(L/2,L,y,fh,color)
   if k>=(1 if n=='88' and north else 3):
    off=L*.50 if north else L*.81
    balcony(off-2.55,off+2.55,k,'sand',depth=.61,accent=lambda j,m,k:'red' if n=='90' and k in (3,7,8,11,14) else None)
   if north and k==2:panel(L-1.42,y+.26,1.26,.84,.09,'no'+n)
 if west:
  box(6.32+(L-6.42)*.5,top-.04,L-6.42,1.57,-.15,.975,'sand' if n=='88' else 'cream')
  box(L*.6,top-.02,L*.53,1.55,.97,1.01,'red' if n=='90' else 'ochre')
  if n=='88':
   box(13.54,3.40,4.63,1.09,2.38,2.547,'rose','farm')
   box(20.12,2.74,2.38,.76,.068,.22,'rose','ozon')
   box(22.84,2.68,2.47,.76,.068,.239,'wine','salon')
   if near:
    box(16.34,3.72,1.0,.37,2.31,2.58,'green')
    box(16.34,3.41,.36,1.0,2.32,2.59,'green')
    box(18.14,1.84,.93,.91,.05,.54,'orange')
    for j in range(5):panel(18.14,1.95+j*.14,.83,.03,.55,'wine')
    plant_ac(24.28,2.32)
 if east and n=='90':
  box(1.09,0,1.02,2.1,.01,.58,'white')
  panel(1.09,.65,.79,1.12,.60,'sky')
  panel(1.09,.78,.47,.66,.61,'dark')
def slab():
 main=(i==3 if n=='86' else i==1)
 if i in (0,2):
  for k in range(levels):
   y=pl+k*fh;col=('red' if k<4 else 'cream') if n=='25' else ('cream' if k>=4 else 'lemon')
   facade(L/2,L,y,fh,col)
   if n=='86':
    if i==2:panel(L*.746,y,L*.508,fh,.015,'red')
    if k in (1,2,4,5):panel(L/2,y,L,.86,.032,'red' if i==0 else 'cream')
    win(L*.78 if i==0 else L*.54,y+.85,.82,1.47,'w'+str(k))
   elif k in (2,3,8,9):panel(L/2,y,L,.79,.023,'lemon')
  if i==0:panel(L*.18,6.48,1.55,.82,.055,'no'+n)
  return
 for k in range(levels):
  y=pl+k*fh
  if main and n=='86':
   for j in range(12):
    a=j*L/12;b=(j+1)*L/12
    col='red' if j%3==0 or k in (4,5) else ('lemon' if k<3 else 'cream')
    balcony(a+.025,b-.025,k,col,'ribbon',.36 if j%3 else .55)
    if near and j in [1,5,7,10] and k in [1,5,8]:plant_ac(b-.43,y+.22)
  elif main:
   for j in range(4):
    a=j*L/4;b=(j+1)*L/4
    color='red' if j==0 or k<4 else 'cream'
    facade(b-2.26,4.52,y,fh,color)
    if j==3 and k in (2,3,8,9):panel(b-2.26,y,4.52,.79,.017,'lemon')
    if j!=0:
     for x in ([b-3.32,b-1] if j==3 else [b-2.26]):win(x,y+.94,1.22 if x>b-1.1 else 1.62,1.47,'w'+str((k+j)%16))
    col='lemon' if k in [2,3,7,8,9] else ('red' if (j==0 and k in (0,4,6)) or (j==3 and k==0) else 'cream')
    balcony(a+.03,b-4.55,k,col,'ribbon',.80)
    if near and j in (0,3) and k in (2,6):plant_ac(b-3.94,y+.24)
  else:
   facade(L/2,L,y,fh,'cream' if k>=3 else 'lemon')
   for e in doors:
    t=e['offset'];panel(t,y,4.05,fh,.018,'red' if k<5 or n=='86' else 'cream')
    if k:win(t,y+.5,1.9,1.37,'w'+str((k+3)%16),.075)
   for j in range(27):
    t=(j+.5)*L/27
    if any(abs(t-e['offset'])<2.96 for e in doors):continue
    if j%4==0:balcony(t-1.46,t+1.46,k,'cream' if k>3 else 'lemon','ribbon',.71)
    else:win(t,y+.92,1.48,1.48,'w'+str((j*3+k)%16))
def north27(bays):
 # Osinovskaya elevation. Four paired staircase strips, with the old
 # thresholds retained exactly. The top trim stays below the roof services.
 for j,((_,a),(b,_)) in enumerate(zip(bays,bays[1:])):
  x=(a+b)*.5;w=b-a
  cuts=[(5,8),(6,9),(5,8),(5,8)][j]
  for k in range(levels):
   y=pl+k*fh
   col='red' if k<cuts[0] else 'cream' if k<cuts[1] else 'ochre'
   facade(x,w,y,fh,col)
   if not k:continue
   for side in (-1,1):
    t=x+side*w*.241
    win(t,y+1.09,1.26,.696,'w'+str((k*2+j+(2 if side>0 else 0))%12))
  box(x,top-.10,w,1.43,-.23,.131,'ochre')
  box(x,top+1.29,w*.79,.42,-.22,.13,'ochre')
  box(x,top+1.68,w*.61,.32,-.22,.13,'ochre')
  # A separate white lozenge above the V, continuing into both balcony returns.
  for side in [-1,1]:
   box(x+side*(w/4+.68),top-.61,w*.5-1.36,.40,.138,.20,'white')
   box(x+side*.68,top-.61 if side<0 else top-1.60,1.36,.40,.132,.21,'white',tilt=side*.99)
  g.face([pt(x,top-.92,.225),pt(x-.60,top-.35,.225),pt(x,top+.23,.225),pt(x+.60,top-.35,.225)],'white',True)
  e=min(doors,key=lambda e:abs(e['offset']-x))
  t=e['offset'];r=e['landing'];h=e['thresholdWorld'][1]
  box(x,h+2.42,w,.57,.03,r+.39,'ochre')
  box(x,h+2.96,w+.06,.055,.02,r+.42,'lemon')
  if near:
   for side in [-1,1]:
    box(t+side*(e['width']*.50-.07),h,.126,2.47,r-.232,r-.081,'yellow')
    box(x+side*(w/2-.16),.08,.22,h+2.40,.01,.23,'ochre')
   box(t-.88,h+1.10,.25,.19,.014,.134,'white')
   box(t,h+2.31,.45,.08,.56,.82,'white')
  if j==2:panel(x,pl+3.45,1.57,.79,.124,'no27')
 for j,(a,b) in enumerate(bays):
  for k in range(levels):
   balcony(a,b,k,'cream','full',.56,lambda l,m,k:'pink' if (k+2*l+j)%7==2 else None)
  chevron((a+b)*.5,b-a,top)
 for a,b in [(0,bays[0][0]),(bays[-1][1],L)]:
  for k in range(levels):
   facade((a+b)*.5,b-a,pl+k*fh,fh,'red' if k<5 else 'cream' if k<8 else 'ochre')

def court():
 inner=i in [0,1,2];cross=i in (1,7)
 if i not in (0,1,2,4,7,10):
  for k in range(levels):
   y=pl+k*fh
   facade(L*.5,L,y,fh,'red' if k<5 else 'ochre' if k>8 else 'cream')
   if i in (3,11):
    panel(L*.35,y,L*.55,fh,.012,'ochre' if k not in [5,6,7] else 'cream')
    if i==11 and k==0:
     panel(L-.89,y+1.35,1.4,.51,.04,'no27')
     box(L-3.35,.49,.79,1.36,.017,.37,'white')
     panel(L-3.35,.67,.47,.87,.38,'sky')
     panel(L-3.35,.72,.28,.46,.39,'metal')
  return
 if i==1:bays=[(8,23.36),(29.62,44.22),(50.84,65.3),(71.53,84.19)]
 elif i==7:bays=[(1,9.1),(16.4,28.8),(36.3,48.74),(56.4,68.43),(76.14,L-.33)]
 elif i in (0,2):
  bays=[(.4,16.3),(23.1,43.32),(50.2,L-.32)] if i==0 else [(.41,13.3),(20.3,39.6),(46.55,L-.37)]
 else:bays=[(4.47,20.18),(26.42,41.33),(47.86,L-4.48)]
 if i==7:return north27(bays)
 for k in range(levels):
  y=pl+k*fh
  gaps=list(zip([0]+[b for a,b in bays],[a for a,b in bays]+[L]))
  for j,(a,b) in enumerate(gaps):
   if b-a<.08:continue
   col=('red','ochre','cream')[(j+i+(1 if k>=6 else 0)+(1 if k>=9 else 0))%3]
   if not cross and not inner:col='red' if k<5 or j in (1,2) and k<9 else ('ochre' if k>=9 else 'cream')
   if i==1 and k>=9:col=['cream','red','ochre','cream','ochre'][j]
   facade((a+b)/2,b-a,y,fh,col)
   if b-a<2.25:continue
   for r in range(2 if b-a>4.05 else 1):
    t=a+(r+.5)*(b-a)/(2 if b-a>4.05 else 1)
    if avoid(t,k,1.86):continue
    narrow=inner and not cross
    win(t,y+(1.17 if narrow else .81),1.1 if narrow else 1.57,.73 if narrow else 1.51,'w'+str((k+3*j+5*r)%16))
  for j,(a,b) in enumerate(bays):
   mode='full' if not cross or j==3 else 'hybrid'
   if k==0 and i in (0,2) and j==2 and b-a<5:continue
   balcony(a,b,k,'cream',mode,.56,lambda l,m,k:'pink' if mode=='hybrid' and (l+k+j)%5==2 else None)
   if k==levels-1:chevron((a+b)/2,b-a,top)
 if inner and i!=1:
  for e in doors:
   t=e['offset']
   box(t,top-.24,6.51,1.46,-.14,.28,'ochre')
   if near:
    box(t,top+1.19,5.91,.54,-.06,.27,'ochre')
    for j in (-1,1):box(t+j*1.1,top+.51 if j<0 else top-.32,2.2,.26,.28,.31,'white',tilt=j*.83)
def nursery_plan(original):
 from mathutils.geometry import tessellate_polygon
 shape=[];intervals=[]
 for edge,a in enumerate(original):
  shape.append(a);b=original[(edge+1)%4]
  if edge in (1,3):
   _,along,out=seg(a,b)
   for low,high in [(16.1,19.65),(39.1,42.26)]:
    if edge==1 and low<19:high=18.45
    if edge==3 and low>35:low,high=42.2,45.21
    for s,off in [(low,0),(low,-2.16),(high,-2.16),(high,0)]:
     shape.append([a[0]+s*along[0]+off*out[0],a[1]+s*along[1]+off*out[1]])
    intervals.append((edge,low,high))
 pts=[Vector((x,z,0)) for x,z in shape]
 tris=tessellate_polygon([pts]);assert len(tris)==len(pts)-2
 d['roof']=[shape[k] for tri in tris for k in tri]
 return intervals
def nursery_faces():
 cuts=[(0,L,0)]
 for edge,lo,hi in recesses:
  if edge!=i:continue
  start=cuts.pop()[0];cuts.extend([(start,lo,0),(lo,hi,-2.16),(hi,L,0)])
  for t,s in [(lo,-1),(hi,1)]:
   q=[pt(t,-.28,0),pt(t,top+.77,0),pt(t,top+.77,-2.16),pt(t,-.28,-2.16)]
   g.face(q if s>0 else q[::-1],'sand')
   if not phys:box(t+s*.145,top,.29,.77,-2.19,.04,'sand')
 for a,b,off in cuts:
  w=b-a;t=(a+b)*.5
  if phys:panel(t,-.28,w,top+.28,off,'base');continue
  panel(t,-.28,w,pl+.28,off,'base')
  box(t,top,w,.77,off-.26,off+.02,'sand')
  if off:
   panel(t,pl,w,top-pl,off,'sand')
   for k in range(3):win(t,pl+k*fh+.8,min(w-.38,2.23),1.81,'w1',off+.08)
   continue
  for k in range(3):
   y=pl+k*fh;count=max(1,round(w/3.5));sw=w/count
   for j in range(count):
    x=a+(j+.5)*sw;idx=min(17,int(18*x/L))
    if i==1:col=['green','sand','green','green','sand','green','sand','ochre','ochre','green','orange','green','sand','blue','blue','sand','blue','blue'][idx]
    elif i==3:col=['blue','blue','sand','blue','sand','blue','orange','ochre','ochre','orange','ochre','sand','green','green','sand','green','green','orange'][idx]
    else:col=['sand','ochre','cream','sand','orange','orange','ochre'][j%7]
    if i in (0,2) and k==2:col='sand' if j>1 else 'orange'
    if k==0 and i==1 and 6<=idx<12:col='navy'
    facade(x,sw,y,fh,'cream' if col=='sand' else col)
    if k>0 and col not in ('orange','blue'):panel(x,y,sw,1.01,.014,'sand')
    if not avoid(x,k,1.98) and (i in [1,3] or j in (1,3,4)):
     win(x,y+.82,2.05 if i in [1,3] and j%4 else 1.27,1.84,'w'+str([1,4,7,10,13][(j+2*k)%5]),.125)
def nursery():
 if i==1:
  box(30.87,top-.23,18.42,1.45,-.08,.24,'sand')
  if near:
   lettering('Город мастеров',30.87,top-.05,12.88,1.18,.31,'red',['wine','orange','ochre','green','blue','blue','navy','wine','orange','ochre','green','blue','navy'])
  else:panel(30.87,top-.07,12.88,1.33,.259,'school')
  if near:
   for j in [9.4,19.7,30.6,42.4,54.1]:
    box(j,4.92,.17,.13,.06,.42,'metal')
    box(j,5.03,.39,.2,.26,.56,'white')
 if i==0:
  for t,key in [(4.83,'orange'),(19.72,'sand')]:box(t,-.12,8.35,3.86,-.04,2.81,key)
  for t in (5,19):win(t,1.03,1.14,1.68,'w4',2.92)
def lettering(txt,t,y,w,h,depth,key,each=None):
 # Triangulated, extruded type merged into the LOD0 mesh.
 import os
 c=bpy.data.curves.new('type','FONT');c.body=txt;c.size=1;c.resolution_u=4;c.extrude=.038
 fpath=os.getenv('SILVER_FONT_DIR','/System/Library/Fonts/Supplemental')+'/Arial Bold.ttf'
 c.font=bpy.data.fonts.load(fpath,check_existing=True)
 ob=bpy.data.objects.new('text',c);bpy.context.collection.objects.link(ob)
 bpy.context.view_layer.update();m=ob.to_mesh();m.calc_loop_triangles()
 X=[v.co.x for v in m.vertices];Y=[v.co.y for v in m.vertices];x0=min(X);y0=min(Y);sx=w/(max(X)-x0);sy=h/(max(Y)-y0)
 for tri in m.loop_triangles:
  verts=[m.vertices[j].co for j in reversed(tri.vertices)]
  col=key if not each else each[min(len(each)-1,int((sum(V.x for V in verts)/3-x0)*sx/w*len(each)))]
  g.face([pt(t-w/2+(a-x0)*sx,y+(b-y0)*sy,depth+c) for a,b,c in verts],col,True)
 ob.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(c)
def emblem(t,y,size,key,kind):
 def segment(a,b,r):
  x,z=a;dx=b[0]-x;dz=b[1]-z;norm=math.hypot(dx,dz);ox=-dz*r/(2*norm);oz=dx*r/(2*norm)
  poly=[(x-ox,z-oz),(x+ox,z+oz),(x+dx+ox,z+dz+oz),(x+dx-ox,z+dz-oz)]
  def pos(i,d):return pt(t+poly[i][0]*size,y+poly[i][1]*size,d)
  g.face([pos(j,.677) for j in range(4)],key,True)
  for j in range(4):g.face([pos(j,.677),pos(j,.54),pos((j+1)%4,.54),pos((j+1)%4,.677)],key,True)
 for s in (1,-1):
  line=[(.40*s,.43*s),(-.28*s,.43*s)]+[((-.28+.15*math.cos(j*math.pi/12))*s,(.28+.15*math.sin(j*math.pi/12))*s) for j in range(7,13)]+[(-.43*s,-.09*s)]
  for a,b in zip(line,line[1:]):segment(a,b,.147)
 if kind==0:lettering('М',t,y-size*.235,.5*size,.47*size,.62,key)
 elif kind==1:
  for j in range(5):
   a=math.pi*2*j/5;segment((0,0),(.244*math.sin(a),.244*math.cos(a)),.152)
 else:
  segment((-.22,0),(.22,0),.14);segment((0,-.22),(0,.22),.14)

def store():
 facade(L/2,L,.17,3.26,'orange' if i in (0,1,2,3,4) else 'red')
 box(L/2,3.40,L+.025,1.57,-.02,.04 if i==8 else .53,'gold')
 if i in (0,1,4):
  for x in {0:[1.52,4.65,7.88,10.06],1:[4.45,7.97,10.85,13.55],4:[2.15,5.34,9.93,14.4]}[i]:
   w=1.28 if (i==1 and x>10 or i==0 and x>9) else 2.71
   win(x,.74,w,2.32,'w1')
   if near:
    box(x,2.52,w,.077,.08,.134,'white')
    for j in [-1,1]:box(x+w*.29*j,.74,.071,2.29,.08,.133,'white')
  if i==1:
   for j,(t,w,key,word,color) in enumerate([(2.63,4.23,'mm','МАГНИТ','logoRed'),(7.28,4.25,'mk','КОСМЕТИК','magenta'),(12.61,3.51,'ma','АПТЕКА','pharm')]):
    if near:
     emblem(t-w/2+.42,4.22,.84,color,j)
     lettering(word,t+.50,3.93,w-.96,.58,.624,color)
    else:box(t,3.77,w,.9,.534,.65,'gold',key)
   box(10.15,4.07,.83,.26,.56,.81,'signal')
   box(10.15,3.78,.26,.83,.56,.82,'signal')
   if near:
    for x in [1.32,5.25,9.95,13.89]:
     box(x,4.73,.053,.05,.51,.96,'metal')
     box(x,4.69,.25,.12,.89,1.04,'metal')
     box(x,4.65,.18,.045,.93,1.01,'white')
 if i==4:
  box(7.64,0,1.47,2.71,0,.074,'white','w2')
  panel(7.64,.06,1.29,.54,.093,'white')
 if i==0 and near:
  for j in range(10):box(L-3.86+.37*j,3.33,.09,.08,.25,.35,'white')
def create():
 global g,near,far,phys,doors,i,p,n,pl,fh,levels,top,recesses
 n=d['code'];levels=d['floors'];p=d['rings'][0];pl,fh=(.17,4.80) if n=='90M' else (.27,3.53) if n=='86А' else (.66,2.91) if levels==16 else (1.14,2.88)
 top=pl+levels*fh;counts={}
 if n=='86А':recesses=nursery_plan(p)
 for tag in ['LOD0','LOD1','Collision']:
  near=tag=='LOD0';far=tag=='LOD1';phys=tag=='Collision'
  g=Part();cap(top)
  for i,a in enumerate(p):
   axes(a,p[(i+1)%len(p)])
   doors=[e for e in d['entrances'] if e['edge']==i]
   if n=='86А':
    nursery_faces()
    if not phys:nursery()
    if phys and i==0:
     for t in [4.83,19.72]:box(t,-.12,8.35,3.86,-.04,2.81,'base')
   elif phys:panel(L/2,-.28,L,top+.28,0,'base')
   else:
    panel(L/2,-.28,L,pl+.28,0,'base')
    if n in ('25','86','88','90','92','27'):panel(L/2,pl,L,top-pl,-.14,'base')
    if near and pl>.6:
     for j in range(int(L/7)):
      t=3.5+j*7
      if not avoid(t,0):panel(t,.31,.52,.21,.03,'dark')
    if n!='90M':
     box(L/2,top,L,.77,-.32,.014,'sand' if n=='86А' else 'cream')
     if near:box(L/2,top+.76,L,.084,-.37,.07,'silver')
    if n in ('25','86'):slab()
    elif levels==16:towers()
    elif n=='27':court()
    else:store()
   for e in doors:
    stair(e)
    if levels==16 and e['kind']=='residential' or e['kind']=='Город мастеров':ramp(e)
   if n!='90M' and L>25 and i in ([1] if n=='86А' else [1,2] if n=='90' else [1] if levels==16 else [0,7,2] if n=='27' else [3] if n=='25' else [1]):
    if n=='90' and i!=2:continue
    for t in ([L*.54] if levels==16 else [L*.3,L*.65] if n=='86А' else [e['offset'] for e in doors]):
     if n=='27' and i==7:off=-11
     else:off=-7.6
     box(t,top-.03,4.35,2.06,off-2.4,off+1.84,'sand' if n=='86А' else 'gray')
     if near:
      box(t,top+2.02,4.61,.14,off-2.54,off+1.98,'dark')
      box(t-1.47,top+2.16,.83,.7,off-.47,off+.48,'wine')
      box(t-1.47,top+2.84,1.08,.12,off-.65,off+.63,'metal')
      for j in range(5):panel(t,top+.43+j*.14,1.17,.085,off+1.86,'metal')
  counts[tag]=g.bake('SB'+n.replace('А','A')+'_'+tag)
 return counts
def export():
 path=root/'Models'/('House_'+d['id']+'.fbx')
 bpy.ops.object.select_all(action='SELECT')
 bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 return path
if __name__=='__main__':
 result=[]
 single='--north27' in sys.argv
 old={m['id']:m for m in json.load(open(root/'qa/candidate.json'))['models']} if single else {}
 for d in layout():
  if single and d['code']!='27':
   result.append(old[d['id']]);continue
  bpy.ops.wm.read_factory_settings(use_empty=True);mat=bpy.data.materials.new(MATERIAL)
  count=create();path=export();print(d['code'],count,flush=True)
  result.append({k:d[k] for k in ['id','address','osmWay','pivotWorld','kmcPolygonXZ','entrances','floors','code']}|dict(fbx=path.relative_to(root).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),lod=.115 if n=='27' else .086 if n in ('86','25') else .067,materialSpecs=[dict(name=MATERIAL,baseColor=[1,1,1,1],albedoPath='Textures/SilverWest.png',metallic=0,smoothness=.22)],triangles=count,roofY=top))
 write('qa/candidate.json',dict(models=result))
