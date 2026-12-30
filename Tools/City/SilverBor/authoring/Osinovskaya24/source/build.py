"""Generate five single-pivot buildings. Run with Blender in background, see README."""
import math,sys,hashlib,json,random
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from layout import ROOT,setup
tex=json.loads((ROOT/'source/uv.json').read_text())
def region(key,x=0,y=0,w=512,h=256):
 a,b,c,d=tex[key];return (a+(c-a)*x/512,d-(d-b)*(y+h)/256,a+(c-a)*(x+w)/512,d-(d-b)*y/256)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
class Mesh:
 def __init__(self,m,lod):
  self.m=m;self.n=m['k'];self.lod=lod;self.near=lod==0;self.col=lod==2
  self.v=[];self.f=[];self.uv=[];self.mat=[];self.L=m['length'];self.D=m['depth']
  self.dx,self.dz=m['centerOffsetUV'];self.theta=math.radians(m['angleDeg'])
  self.cos=math.cos(self.theta);self.sin=math.sin(self.theta);self.N=m['floors']
  self.B=1.38 if self.n==3 else .96
  self.pitch=2.91 if self.n==3 else 2.88
  self.H=self.B+self.N*self.pitch;self.roof=self.H+(2.53 if self.n==3 else 1.77)
 def side(self,side):
  self.sideid=side;self.u,self.vv=[(1,0),(0,1),(-1,0),(0,-1)][side]
  self.r=(self.D if side%2==0 else self.L)/2;self.W=self.L if not side%2 else self.D
 def pt(self,t,d,h):
  u=self.dx+self.u*(self.r+d)-self.vv*t;v=self.dz+self.vv*(self.r+d)+self.u*t
  return (self.cos*u-self.sin*v,-self.sin*u-self.cos*v,h)
 def quad(self,points,key='white',gloss=False):
  uv=tex[key] if isinstance(key,str) else key
  a,b,c,d=uv;idx=len(self.v);self.v.extend(points);self.f.append((idx,idx+1,idx+2,idx+3))
  self.uv.extend([(a,b),(a,d),(c,d),(c,b)]);self.mat.append(int(gloss))
 def panel(self,x1,x2,z1,z2,d,k,g=False):
  p=self.pt;self.quad([p(x1,d,z1),p(x1,d,z2),p(x2,d,z2),p(x2,d,z1)],k,g)
 def box(self,x1,x2,d1,d2,z1,z2,k='white',front=True,back=True,sides=True,top=True,bottom=True):
  assert x2>x1 and d2>d1 and z2>z1,(x1,x2,d1,d2,z1,z2)
  p=self.pt
  a,b,c,d=[p(x,y,z1) for x,y in [(x1,d1),(x2,d1),(x2,d2),(x1,d2)]]
  e,f,g,h=[p(x,y,z2) for x,y in [(x1,d1),(x2,d1),(x2,d2),(x1,d2)]]
  if top:self.quad([e,f,g,h],k)
  if bottom:self.quad([a,d,c,b],k)
  if front:self.quad([d,h,g,c],k)
  if back:self.quad([b,f,e,a],k)
  if sides:self.quad([a,e,h,d],k);self.quad([c,g,f,b],k)
 def wedge(self,l,r,d0,d1,h0,h1,k='asphalt',base=-.035):
  p=self.pt
  a,b,c,d=[p(x,y,base) for x,y in [(l,d0),(r,d0),(r,d1),(l,d1)]]
  e,f,g,h=p(l,d0,h0),p(r,d0,h0),p(r,d1,h1),p(l,d1,h1)
  for q in [[e,f,g,h],[a,d,c,b],[d,h,g,c],[b,f,e,a],[a,e,h,d],[c,g,f,b]]:self.quad(q,k)
 def beam(self,x,y,h,Y,H,w,k):
  p=self.pt;u=w*.5
  ends=[[p(x+dx,d,z+dz) for dx,dz in [(-u,-u),(-u,u),(u,u),(u,-u)]] for d,z in ((y,h),(Y,H))]
  a,b=ends;self.quad(a[::-1],k);self.quad(b,k)
  for i in range(4):self.quad([a[i-1],a[i],b[i],b[i-1]],k)
 def window(self,x,z,w,h,panes,seed,d=0):
  a,b=x-w/2,x+w/2
  if self.near:
   self.box(a-.075,b+.075,d-.015,d+.072,z-.045,z+h+.075,'trim',back=False)
   for xx in (a-.045,b):self.box(xx,xx+.045,d+.067,d+.119,z,z+h,'pvc',back=False)
   self.box(a-.105,b+.105,d+.055,d+.207,z-.045,z+.018,'pvc',back=False)
  idx={1:4,2:0,3:2}[panes]+int(self.n==3 or (seed%9==3))
  self.panel(a,b,z,z+h,d+.076,'win'+str(idx),True)
  if self.near and seed%27==5:self.ac(x+.16,z-.49,d+.03)
 def ac(self,x,z,d):
  self.box(x-.399,x+.399,d,d+.36,z-.264,z+.264,'white')
  self.panel(x-.37,x+.103,z-.24,z+.24,d+.367,'fan')
  self.panel(x+.145,x+.356,z-.195,z+.187,d+.367,'vent')
  for o in (-.26,.26):self.box(x+o-.033,x+o+.033,d-.05,d+.38,z-.308,z-.262,'iron')
 def bay(self,a,b,depth,groups,mode=0,basecol='white'):
  # Cantilevered glazed stacks with side returns, projecting sill caps and vertical frame covers.
  P=self.pitch;B=self.B;H=self.H;w=(b-a)/groups;rand=random.Random(79*self.sideid+round(a*290)+17*self.n)
  if self.col:
   self.box(a,b,0,depth,B,self.roof)
   for x in (a+.07,b-.07):self.box(x-.07,x+.07,0,depth,-.06,B)
   return
  self.box(a,b,0,depth,B,self.roof,basecol,front=False,back=False)
  for x in (a+.07,b-.07):self.box(x-.07,x+.07,0,depth,-.05,B,'base',back=False)
  for j in range(groups):
   l=a+w*j;r=l+w
   for f in range(self.N):
    z=B+f*P
    if mode==3:
     column=j if self.sideid==0 else self.section
     k=('green','grey')[(column+int(f>=2)+int(f>=6))%2]
     self.panel(l,r,z,z+P,depth,k)
     self.panel(l+.24,r-.24,z+.19,z+P-.86,depth+.019,region('bay'+str((j+f)%7),0,1,512,151),True)
     if f==0:
      self.panel(l,l+.25,B,self.roof,depth+.03,'edge');self.panel(r-.25,r,B,self.roof,depth+.03,'edge')
     if self.near:
      self.box(l+.22,r-.22,depth+.01,depth+.11,z+.13,z+.205,'pvc',back=False)
      self.box(l+.22,r-.22,depth+.01,depth+.1,z+P-.9,z+P-.83,'trim',back=False)
     continue
    idx=6
    if mode==1:
     idx=([0,0,0,3,3,3,6,6,4,4,1,1,1,1,1,1][f] if j%2==0 else [0,0,1,1,1,6,6,4,4,4,1,1,6,6,1,1][f])
    elif mode==2:idx=0 if f<2 else [1,2,6,6,1,1,2,1][(f//3+2*j)%8]
    elif mode==4:idx=(0 if j==groups-1 and f<4 and self.n==5 else [6,6,2,1,1,2,6,1][(f//2+j)%8])
    if rand.random()<.13:idx=rand.choice([1,6,7])
    self.panel(l,r,z,z+P,depth,'bay'+str(idx),True)
    if mode==2 and f==0 and self.sideid==2 and l>12:
     self.panel(l,r,z+1.25,z+P-.07,depth+.012,'vent')
    if self.near:
     self.box(l,r,depth-.01,depth+.094,z-.025,z+.068,'aqua' if idx in [0,2] and self.n!=1 else 'pvc',back=False)
     self.box(l+.014,l+.093,depth,depth+.083,z+.068,z+P-.025,'pvc',back=False)
     if f<3:
      for j2 in range(1,6):
       t=l+w*j2/6;self.box(t-.025,t+.025,depth,depth+.044,z+.07,z+P-.025,'pvc',back=False)
      self.box(l,r,depth+.047,depth+.08,z+1.12,z+1.173,'pvc',back=False)
     if f>0 and rand.random()<.074:self.ac(r-.62,z+.37,depth+.02)
   self.panel(l,r,H,self.roof,depth,basecol if mode!=3 else ['green','grey'][column%2])
  if mode==3:
   for f in (2,6):self.panel(a,b,B+f*P-.44,B+f*P+.14,depth+.04,'edge')
  if self.near:
   self.box(b-.11,b,depth,depth+.091,B,H,'pvc',back=False)
   self.box(a-.055,b+.055,-.02,depth+.065,self.roof,self.roof+.094,'trim',bottom=False)
 def wall(self,l,r,style,windows=(),skip=0):
  # Colour breaks follow the actual 5/6/5, 2/4/4/3 and four-storey sections.
  P=self.pitch;B=self.B
  breaks={1:[0,5,11,16],2:[0,2,6,10,13],3:[0,2,6,10],4:[0,4,8,12,16],5:[0,4,8,12,16]}[self.n]
  for j,(f,g) in enumerate(zip(breaks,breaks[1:])):
   color=style[j%len(style)];z=B+f*P;top=self.roof if g==self.N else B+g*P
   self.panel(l,r,z,top,0,color)
   if self.n==3:
    if f:self.panel(l,r,z-.44,z+.14,.018,'edge')
    if self.near:
     for e in range(f+1,g):self.panel(l,r,B+e*P-.021,B+e*P+.021,.009,'slate')
   for e in range(max(f,skip),g):
    for j2,(x,w,h,p,off) in enumerate(windows):
     self.window(x,B+P*e+off,w,h,p,round(x*33)+11*e+7*self.sideid)
 def block(self):
  n=self.n;L=self.L;D=self.D;side=self.side
  side(0)
  if self.col:self.box(-L/2,L/2,-D,0,-.08,self.roof)
  else:
   self.box(-L/2,L/2,-D,0,-.08,self.B,'slate' if n==3 else 'base')
   self.box(-L/2,L/2,-D,0,self.roof-.18,self.roof,'roof',front=False,back=False,sides=False)
  for i in range(4):
   side(i);a=self.W/2
   if self.near:
    for j in range(int(a//4)):
     t=-a+3+j*8;self.panel(t-.318,t+.318,.25,.58,.007,'vent')
    self.box(-a,a,-.125,.03,self.roof,self.roof+.19,'trim')
    for h in (.48,.82):self.box(-a,a,-.092,-.053,self.roof+h,self.roof+h+.034,'iron')
    count=math.ceil(2*a/2.7)
    for j in range(count):
     t=-a+j*2*a/count;self.box(t,t+.036,-.09,-.054,self.roof+.19,self.roof+.82,'iron')
   if n==1:self.one(i,a)
   elif n==2:self.two(i,a)
   elif n==3:self.three(i,a)
   else:self.tower(i,a)
  self.side(0 if n==1 else 2)
  for ent in self.m['entrances']:
   self.entrance(ent)
   t=ent['t'];h=self.roof
   self.box(t-3.13,t+3.13,-D*.54,.008,h,h+1.41,'white' if n!=1 else 'sand')
   if not self.col:
    self.box(t-3.26,t+3.26,-D*.54-.14,.13,h+1.41,h+1.54,'slate')
    if self.near:
     self.panel(t+.38,t+2.32,h+.36,h+1.13,.027,'vent')
     for a in [-2,1]:
      self.box(t+a,t+a+.84,-4.2,-3.3,h+1.54,h+2.15,'trim')
      self.box(t+a-.1,t+a+.94,-4.3,-3.2,h+2.15,h+2.22,'iron')
    if n==3:
     self.box(t-1.6,t+1.6,-D+2.1,-D+4.4,h,h+1.07,'brick')
     self.box(t-1.85,t+1.85,-D+1.95,-D+4.55,h+1.07,h+1.16,'iron')
    else:
     for j in (-1,1):
      x=t+j*4.4;self.box(x-.75,x+.75,-D+.84,-D+2.28,h,h+.68,'trim');self.box(x-.84,x+.84,-D+.75,-D+2.37,h+.68,h+.8,'white')
 def blue(self,t,z=3.92,d=.05):
  if not self.near:return
  name='addr'+str(self.n);p=self.pt
  self.box(t-.49,t+.68,d-.05,d,z-.117,z+.117,'trim',front=False)
  self.panel(t-.49,t+.68,z-.117,z+.117,d+.002,region(name,1,1,510,91))
  c=t-.55
  self.quad([p(c,d+.01,z-.205),p(c-.205,d+.01,z),p(c,d+.01,z+.205),p(c+.205,d+.01,z)],'iron')
  self.quad([p(c,d+.013,z-.189),p(c-.189,d+.013,z),p(c,d+.013,z+.189),p(c+.189,d+.013,z)],'pvc')
  self.quad([p(c,d+.016,z-.174),p(c-.174,d+.016,z),p(c,d+.016,z+.174),p(c+.174,d+.016,z)],region(name,1,1,10,5))
  self.panel(c-.119,c+.119,z-.117,z+.117,d+.019,region(name,8,105,135,150))
  if self.n!=1:self.panel(t+.83,t+1.14,z-.64,z-.31,d,region(name,162,106,136,144))
 def digit(self,t,z):
  if self.col:return
  k='iron';p=self.panel
  if self.n in (1,3):
   x=t+.35
   p(x-.056,x-.021,z,z+.286,.048,k)
   for sign in (-1,1):
    self.quad([self.pt(x-.024,.05,z+.126),self.pt(x-.024,.05,z+.18),self.pt(x+.102,.05,z+.16+sign*.136),self.pt(x+.052,.05,z+.15+sign*.136)],k)
  for i,s in enumerate('24'+str(self.n)):
   x=t+(i-1)*.52+(.18 if i==2 else 0)
   if s=='1':p(x-.05,x+.055,z,z+.78,.04,k);p(x-.16,x-.05,z+.55,z+.672,.04,k)
   elif s=='4':
    p(x+.045,x+.145,z,z+.78,.04,k);p(x-.193,x+.22,z+.191,z+.288,.04,k)
    self.quad([self.pt(x-.193,.04,z+.288),self.pt(x+.045,.04,z+.78),self.pt(x+.135,.04,z+.78),self.pt(x-.083,.04,z+.288)],k)
   else:
    for y in (0,.34,.68):p(x-.164,x+.164,z+y,z+y+.10,.04,k)
    for j in range(2):
     m=(1 if s=='3' or (s=='2')==bool(j) else -1)*.148
     p(x+m-.047,x+m+.047,z+.05+j*.34,z+.388+j*.34,.042,k)
 def leaf(self,x,z,w,h,flip=1):
  if self.col:return
  for j in range(22):
   def row(v):
    a=math.sin(math.pi*v)**.83
    return (x+w*(-.5*a+flip*.11*(v-.5)),x+w*(.5*a+flip*.11*(v-.5)),z+h*v)
   l,r,y=row(max(.003,j/22));L,R,Y=row(min(.997,(j+1)/22))
   self.quad([self.pt(l,.063,y),self.pt(L,.063,Y),self.pt(R,.063,Y),self.pt(r,.063,y)],'lemon')
 def one(self,i,a):
  c=['brick','cream','gold'];b=['orange','white','sand']
  if i==0:
   for j,t in enumerate((-23.2,0,23.2)):
    if not self.col:
     self.wall(t-3.18,t+3.18,b,[(t+o,1.34,1.35,2,.75) for o in (-1.47,1.47)],1)
     for s in (-1,1):
      x=t+s*4.68;self.wall(x-1.50,x+1.50,c,[(x,1.4,1.91,2,.38)])
      x=t+s*8.89
      self.wall(x-2.71,x+2.71,b,[(x,1.56,1.84,2,.42)] if (j==0 and s==-1) or (j==2 and s==1) else [])
     self.diamond(t,self.H+.8,1.16,'cream')
    for s in (-1,1):
     if (j==0 and s==-1) or (j==2 and s==1):continue
     x=t+s*8.89;self.bay(x-2.705,x+2.705,1.12,1,1,'sand')
  elif i==2:
   spans=[(-30.6,-11.4),(-7.6,11.6),(15.6,34.8)]
   for j,(l,r) in enumerate(spans):
    prev=spans[j-1][1] if j else -a
    if not self.col:self.wall(prev,l,[c,b,c][j],[((l+prev)/2,2.1,1.91,3,.37)])
    self.bay(l,r,1.49,3,1,'cream')
    if not self.col:
     self.panel(l,r,self.H+.67,self.H+1.10,1.507,'sand')
     self.diamond((l+r)/2,self.H+.85,.75,'sand',1.528)
  elif i==3:
   if not self.col:
    self.wall(-a,a,['cream'])
    h=self.roof
    for j,(y,Y,k) in enumerate([(self.B,h*.32,'brick'),(h*.32,h*.65,'cream'),(h*.65,h,'gold')]):
     self.panel(-a+.21,a-.21,y,Y,.02,k)
    self.panel(-a+.21,a-3.1,h*.325,h*.424,.032,'orange')
    self.panel(a-5.8,a-3.1,self.B,h*.325,.033,'orange')
    self.panel(-a+.21,a-2.5,h*.572,h*.654,.035,'sand')
    self.panel(a-5.6,a-2.5,h*.654,h-3,.034,'sand')
    self.digit(-4.3,14.4);self.blue(-5.65,4.42)
  else:
   if not self.col:self.wall(-a,a,c)
   self.bay(-a+.25,a-.27,1.13,3,1,'cream')
 def diamond(self,x,y,w,k,d=.04):
  self.quad([self.pt(x-w,d,y),self.pt(x,d,y+w),self.pt(x+w,d,y),self.pt(x,d,y-w)],k)
 def two(self,i,a):
  g=['green','white','lime','white'];f=['white','green','white','lime']
  if i==2:
   for l,r,k,j in [(-20.4,-13.35,1,'lime'),(-6.95,6.95,2,'white'),(13.35,20.4,1,'white')]:
    self.bay(l,r,1.22,k,2,j)
   if self.col:return
   for j,t in enumerate((-10.15,10.15)):
    self.wall(t-3.20,t+3.20,[g,f][j],[(t+x,1.27,1.35,1,.75) for x in (-1.45,1.45)],1)
   self.wall(-a,-20.4,f);self.wall(20.4,a,f);self.blue(21.86,4.25)
   for y in (12.2,30.2):
    self.leaf(22.1,y,2.45,7.23)
    self.quad([self.pt(20.64,.075,y+4.4),self.pt(20.64,.075,y+5.23),self.pt(23.37,.075,y+3.08),self.pt(23.37,.075,y+2.35)],'green')
  elif i==0:
   self.bay(-a+.42,-1.69,1.31,3,2,'white');self.bay(1.69,a-.42,1.31,3,2,'lime')
   if not self.col:
    self.wall(-a,-a+.42,g);self.wall(a-.42,a,f)
    self.wall(-1.69,1.69,g,[(0,1.64,1.97,2,.34)])
  elif i==1:
   if not self.col:
    self.wall(-a,0,g,[(-1.97,2.08,1.88,3,.45)])
    self.wall(0,a,f,[(1.97,2.08,1.88,3,.45)])
  else:
   self.bay(.35,a-1.23,1.13,1,2,'mint')
   if not self.col:
    self.wall(-a,.35,g,[(-1.94,2.1,1.89,3,.47)]);self.wall(a-1.23,a,g)
    self.digit(-5.27,6.1)
    for y in (12.2,30.2):self.leaf(-5.51,y,2.86,7.23)
 def three(self,i,a):
  s=['grey','green','grey'];q=['green','grey','green']
  if i==0:self.bay(-a,a,1.18,8,3,'grey')
  elif i==2:
   edges=[-a,-16.10,-9.70,-3.23,3.23,9.70,16.10,20.95,a]
   for j,(l,r) in enumerate(zip(edges,edges[1:])):
    t=(l+r)/2;self.section=j
    if j in (1,5):
     # Measured core axes coincide with the two projecting porch centres.
     if not self.col:
      self.wall(l,r,s,[(t-1.46,1.59,.85,2,1.54),(t+1.46,1.59,.85,2,.22)],1)
      self.panel(l,l+.19,self.B,self.roof,.023,'edge');self.panel(r-.19,r,self.B,self.roof,.023,'edge')
      if self.near:
       for j2 in range(24):
        def arc(jj,radius):
         ang=math.tau*jj/24
         return self.pt(t+radius*math.cos(ang),.044,self.H+1.22+radius*math.sin(ang))
        self.quad([arc(j2,.90),arc(j2+1,.90),arc(j2+1,.83),arc(j2,.83)],'trim')
    else:self.bay(l,r,1.16,1,3,'grey')
  elif not self.col:
   self.wall(-a,0,s);self.wall(0,a,q)
   self.panel(-.36,.36,self.B,self.roof,.035,'edge')
   self.leaf(-.88,7.45,4.2,10.35);self.leaf(.78,19.26,4.16,10.47,-1)
   if i==1:self.blue(a-2.05,3.54);self.water()
   if i==3:self.digit(-4.72,4.66)
 def tower(self,i,a):
  n=self.n;g=['green','white','green','white'];f=['white','lime','white','lime']
  if i==2:
   if n==4:
    self.bay(-6.45,-3.15,1.31,1,4);self.bay(3.15,6.45,1.31,1,4)
    if not self.col:
     for s in (-1,1):
      self.wall(*sorted((6.45*s,10.35*s)),f,[(8.4*s,2.15,2.05,3,.35)])
      self.wall(*sorted((10.35*s,a*s)),g,[(11.87*s,1.39,1.95,2,.4),(14.93*s,2.15,1.95,3,.4)])
   else:
    self.bay(-6.67,-3.15,1.27,1,4);self.bay(3.15,13.4,1.54,2,4)
    if not self.col:
     self.wall(-a,-10.51,g,[(-14.97,2.1,1.94,3,.41),(-11.86,1.34,1.94,2,.41)])
     self.wall(-10.51,-6.67,f,[(-8.57,2.17,1.94,3,.41)])
     self.wall(13.4,a,g,[(15.05,2.11,1.94,3,.41)])
   if not self.col:
    self.wall(-3.15,3.15,['lime','white','green','white'] if n==4 else g,[(-1.47,1.24,1.46,1,.63),(1.47,1.24,1.46,1,.63)],1)
    self.blue(a-1.97,3.56)
  elif i==0:
   # Shallow faceted central stack on the east elevation.
   for j in range(4):self.bay((j-2)*3.37,(j-1)*3.37,1.08+(.44 if j in (1,2) else 0),1,4,'white')
   if self.col:return
   for s in (-1,1):
    self.wall(*sorted((6.74*s,10.48*s)),f,[(8.52*s,2.1,1.88,3,.42)])
    self.wall(*sorted((10.48*s,a*s)),g,[(11.98*s,1.40,1.88,2,.42),(14.86*s,2.10,1.88,3,.42)])
  elif n==4:
   self.bay(-3.45,3.45,1.18,2,4,'lime')
   if not self.col:
    self.wall(-a,-3.45,g if i==3 else f);self.wall(3.45,a,f if i==3 else g)
    if i==1:self.digit(5.67,4.75)
  elif not self.col:
   self.wall(-a,-3.47,g);self.wall(-3.47,3.47,f,[(x,1.40,1.88,2,.41) for x in (-1.67,1.67)]);self.wall(3.47,a,['lime','white','lime','white'])
 def water(self):
  # North short wall. Physical facade service, no freestanding kiosk.
  t=-2.07
  self.box(t-.45,t+.45,.025,.48,.61,2.13,'white')
  self.panel(t-.437,t+.437,1.64,2.106,.49,'water')
  self.panel(t-.366,t+.058,.841,1.59,.49,'trim')
  self.panel(t-.328,t+.02,.893,1.53,.503,'slate')
  if not self.near:return
  self.box(t-.42,t+.36,.473,.609,.764,.833,'pvc')
  self.panel(t+.093,t+.346,.924,1.564,.497,'lime')
  self.panel(t+.111,t+.331,1.263,1.532,.499,'iron')
  for j in range(3):self.panel(t+.121+j*.067,t+.166+j*.067,1.278,1.32,.502,['orange','aqua','pvc'][j])
  for s in (-1,1):
   x=t+s*.69;self.panel(x-.204,x+.204,.76,2.186,.041,'white')
   if s>0:
    for j in range(10):self.panel(x-.149,x+.137,.94+j*.103,.95+j*.103,.049,'edge')
  for j in range(12):
   d=j*.065
   self.beam(t-.84,d,2.549-.55*d*d,d+.065,2.549-.55*(d+.065)**2,.043,'trim')
   self.beam(t+.84,d,2.549-.55*d*d,d+.065,2.549-.55*(d+.065)**2,.043,'trim')
   a,b=2.549-.55*d*d,2.549-.55*(d+.065)**2
   p=[self.pt(t-.84,d,a),self.pt(t+.84,d,a),self.pt(t+.84,d+.065,b),self.pt(t-.84,d+.065,b)]
   self.quad(p,'trim');self.quad(p[::-1],'pvc')
 def entrance(self,e):
  n=self.n;t=e['t'];s=e['start'];end=e['end'];c=e['doorT'];y=e['thresholdWorld'][1];b=self.box
  if n==3:
   # Tapered approach with two steel handrails, separate flight on the right.
   b(t-3.1,t+3.1,0,s,-.04,3.54,'white')
   b(t-3.1,t-1.6,s,s+.88,-.04,3.68,'green')
   b(t+1.52,t+3.1,s,s+.91,-.04,3.72,'cream')
   b(t-1.60,t+1.52,s,s+.88,2.82,3.54,'sage')
   b(t-1.59,t+1.51,s,s+1,-.04,y,'concrete')
   self.wedge(t-1.52,t-.08,s+1,end,y,.012)
   for j in range(3):b(t-.08,t+1.52,s+1+j*.304,s+1.304+j*.304,-.04,y*(3-j)/4,'concrete')
   for x in (t-1.495,t-.106):
    if self.col:self.wedge(x-.034,x+.034,s+1,end,y+.90,.911,'iron')
    elif self.near:
     for step in (0,.5,1):
      d=s+1+(end-s-1)*step;h=y*(1-step)
      b(x-.026,x+.026,d-.025,d+.025,h,h+.91,'iron')
     for h in (.48,.91):self.beam(x,s+1,h+y,end,h+.014,.049,'iron')
   if self.col:self.wedge(t+1.45,t+1.51,s+1,s+1.91,y+.9,.91,'iron')
   if not self.col:
    self.panel(c-.63,c+.63,y,2.81,s+.014,'brown')
    self.panel(c+.38,c+.46,1.12,1.47,s+.031,'trim')
    self.panel(t+.08,t+1.31,y,2.8,s+.017,'dark')
    if self.near:
     for step in (0,.5,1):
      d=s+1+step*.91;h=y*(1-step)
      b(t+1.453,t+1.5,d-.02,d+.02,h,h+.91,'iron')
     for h in (.48,.91):self.beam(t+1.478,s+1,h+y,s+1.91,h+.014,.049,'iron')
    if self.near:
     for j in range(26):
      a=math.tau*j/26;A=math.tau*(j+1)/26
      def pt(x,rad):return self.pt(t+2.29+math.cos(x)*rad,s+.923,1.94+math.sin(x)*rad)
      self.quad([pt(a,.519),pt(A,.519),pt(A,.359),pt(a,.359)],'iron')
     self.panel(t+2.224,t+2.36,1.33,2.55,s+.924,'iron')
     self.panel(t-.06,t+.08,1.22,1.57,s+.036,'edge')
   return
  col={1:'orange',2:'mint',4:'lime',5:'green'}[n];cap={1:'sand',2:'sage',4:'white',5:'pvc'}[n]
  b(t-3.12,t+3.12,0,s,-.062,3.27,col)
  b(t-3.14,t+3.14,-.024,s+1.44,3.22,3.86,cap)
  if n==2:
   b(t-3.12,t+3.12,s,s+.88,-.04,y,'asphalt')
   b(t-3.12,t+1.22,s+.88,s+1.54,-.04,.15,'asphalt')
   b(t-3.12,t+1.22,s+1.54,s+2.55,-.04,.075,'asphalt')
   self.wedge(t+1.22,t+3.12,s+.88,end,y,.01)
   if self.near:
    for d,h in ((.88,.22),(1.54,.15),(2.55,.075)):
     self.panel(t-3.12,t+1.22,h-.052,h,s+d+.002,'concrete')
  else:
   b(t-3.12,t+3.12,s,s+.71,-.04,y,'asphalt')
   self.wedge(t-3.12,t+3.12,s+.71,end,y,.011)
  if self.col:return
  self.panel(t-2.67,t-1.69,y,2.39,s+.011,'brown')
  self.panel(t-1.045,t+3.054,y,3.22,s+.02,'lobby',True)
  if not self.near:return
  # Glazed side return and spaced metal sill above the paved landing.
  self.quad([self.pt(t+3.131,s,y),self.pt(t+3.131,s,3.21),self.pt(t+3.131,0,3.21),self.pt(t+3.131,0,y)],'lobby',True)
  for z in [y+.031,y+.97,y+2.239,3.15]:b(t+3.12,t+3.165,0,s+.09,z-.035,z+.035,'pvc')
  for x in [-1.04,-.846,.14,.56,1.40,2.24,3.048]:
   b(t+x-.034,t+x+.034,s+.022,s+.12,y,3.22,'pvc',back=False)
  for z in [y+.031,y+.97,y+2.239,3.15]:b(t-1.05,t+3.09,s+.028,s+.123,z-.035,z+.035,'pvc',back=False)
  for x in (-.828,.084):b(t+x-.039,t+x+.039,s+.121,s+.148,y,y+2.29,'pvc')
  b(t-.003,t+.039,s+.168,s+.217,y+.84,y+1.37,'pvc')
  for z in (.86,1.35):b(t-.003,t+.039,s+.124,s+.217,y+z-.02,y+z+.02,'pvc')
  b(t-1.298,t-1.148,s,s+.084,1.09,1.41,'iron')
  self.panel(t-1.264,t-1.172,1.295,1.361,s+.089,'aqua')
  b(t-1.638,t-1.327,s,s+.055,1.44,1.935,'white')
  for j in range(6):self.panel(t-1.596,t-1.365,1.787-.044*j,1.799-.044*j,s+.061,'trim')
  b(t-1.85,t-1.71,s+.02,s+.072,1.12,1.16,'trim')
  for j in range(13):
   x=t-3.05+j*.506
   b(x,x+.025,s+1.439,s+1.481,3.25,3.835,'trim',back=False)
  b(t-.16,t+.16,s+1.424,s+1.574,3.85,4.031,'iron')
  self.panel(t-.125,t+.125,3.886,4.004,s+1.578,'white')
  for x in (-2,1.65):b(t+x-.212,t+x+.212,s+.47,s+.69,3.162,3.218,'pvc')
 def save(self):
  name='SB24K'+str(self.n)+['_LOD0','_LOD1','_Collision'][self.lod]
  me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
  layer=me.uv_layers.new();layer.data.foreach_set('uv',[x for p in self.uv for x in p])
  me.materials.append(MATS[0])
  if not self.col:me.materials.append(MATS[1]);me.polygons.foreach_set('material_index',self.mat)
  assert not me.validate(verbose=True),name
  ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
  return ob

def main():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for name in ('SB24_Mineral','SB24_Glass'):
  MATS.append(bpy.data.materials.new(name))
 models=setup()
 for m in models:
  obs=[];stats={}
  for lod in range(3):
   mesh=Mesh(m,lod);mesh.block();ob=mesh.save();obs.append(ob);ob.select_set(True)
   stats[ob.name]=dict(vertices=len(mesh.v),triangles=2*len(mesh.f))
  path='models/SB24K%d.fbx'%m['k']
  bpy.ops.export_scene.fbx(filepath=str(ROOT/path),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
  m.update(fbx=path,fbxSHA256=sha(ROOT/path),sha256=sha(ROOT/path),height=round(mesh.roof+(1.54 if m['k']==3 else 2.22),3),meshStats=stats,lod=.069,bakeAxis=False,
   materialSpecs=[dict(name=mat.name,baseColor=[1,1,1,1],albedoPath='models/textures/SB24.png',metallic=.12*i,smoothness=[.19,.46][i],clamp=True) for i,mat in enumerate(MATS)])
  print(path,stats)
  for ob in obs:bpy.data.objects.remove(ob,do_unlink=True)
 (ROOT/'integration_manifest.json').write_text(json.dumps(dict(models=models),ensure_ascii=False,indent=2))
MATS=[]
if __name__=='__main__':main()
