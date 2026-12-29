"""Авроры 6, Кемерово: world-metre model from the unchanged KMC1 survey ring.
Build in a staging checkout with Python3 + Pillow + numpy; writes only Aurora6 resources.
AUR6 stores two vertex/uv/index meshes and simplified oriented box colliders.
"""
from pathlib import Path
import math, struct, random, json, re, uuid, sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
R=Path(__file__).resolve().parents[2]
D=R/'Game/Assets/City/Buildings/Aurora6'; D.mkdir(parents=True,exist_ok=True)
EDIR=R/'Game/Assets/Editor/CityBuild'; EDIR.mkdir(parents=True,exist_ok=True)
# The raw city contour exactly, in world XZ. No modifications to City.bytes.
PIV=(784.1796264648438,2013.3001098632812)
RING=[(729.0276679992676,2002.680181503296),(763.4012126922607,2065.442398071289),(848.7912673950195,2018.7213940620422),(856.1136627197266,2032.0797939300537),(777.0911898612976,2075.3164825439453),(775.0487585067749,2071.5983924865723),(757.6280250549316,2081.1273880004883),(712.2455902099609,1998.2719097137451),(808.733060836792,1945.4728317260742),(814.4619846343994,1955.92578125)]
HEIGHT=28.15; PLINTH=.64; STEP=(HEIGHT-PLINTH-.32)/9
# Fine 4K shared atlas; one texture, physically repeated panels, mip padding. 512 px tiles.
SIZE=4096;TILE=512;PAD=20
fontroot=Path('/System/Library/Fonts/Supplemental')
font=lambda s,f='Arial Bold.ttf':ImageFont.truetype(str(fontroot/f),s)
random.seed(606);rng=np.random.default_rng(606)
COLORS={0:(164,165,158),1:(118,113,102),2:(181,179,174),3:(121,124,119),4:(188,143,128),5:(68,134,135),6:(180,157,76),7:(137,77,65),8:(209,214,208),9:(61,74,78),10:(116,141,148),11:(105,115,119),12:(171,172,165),13:(115,117,112),14:(89,91,88),15:(173,175,169),16:(120,103,91),17:(82,86,82),18:(185,188,186),19:(34,126,91),20:(120,170,102),21:(228,223,202),22:(197,41,38),23:(206,211,205),24:(80,90,88),25:(141,144,141),26:(147,136,127),27:(95,96,98),28:(181,168,160),29:(63,80,74),30:(186,179,167),31:(42,46,43),32:(185,181,173),33:(92,157,142),34:(200,198,195),35:(134,135,133),36:(184,189,188),37:(129,132,129),38:(169,171,166),39:(132,134,132),40:(173,153,140),41:(222,220,217),42:(101,108,109),43:(140,138,130),44:(87,99,102),45:(170,166,156),46:(118,124,116),47:(110,119,118)}
A=Image.new('RGB',(SIZE,SIZE),(120,120,115)); imgs={}
for k,c in COLORS.items():
 # Independent coarse and fine grain. Avoid obvious procedural seams.
 raw=rng.normal(0,1,(512,512)); low=np.array(Image.fromarray(np.uint8(np.clip(rng.normal(128,28,(32,32)),0,255))).resize((512,512),Image.Resampling.BICUBIC),float)-128
 amp=9 if k in (0,1,2,3,4,43) else 3.5
 n=raw*amp+low*(.25 if k in (0,1,2,3,4,43) else .08)
 arr=np.uint8(np.clip(np.array(c)[None,None,:]+n[:,:,None],0,255)); im=Image.fromarray(arr);d=ImageDraw.Draw(im)
 if k in (0,2):
  # Reference: small square ceramic tiles and thin seams.
  for v in range(0,512,17):d.line((v,0,v,512),(133,135,132),1);d.line((0,v,512,v),(139,142,138),1)
 if k in (18,25):
  for v in range(0,512,127):d.line((v,0,v,512),(107,110,108),2);d.line((0,v,512,v),(105,108,106),2)
 if k==28:
  for v in range(0,512,85):
   d.line((0,v,512,v),(142,131,125),2)
   for u in range(-85,512,85):d.line((u+(v//85%2)*42,v,u+(v//85%2)*42,v+85),(145,133,126),2)
 if k in (9,10,11,44,47):
  for v in range(512):
   blend=.62+.35*(1-v/512);co=tuple(int(a*blend+25*(1-blend)) for a in c);d.line((0,v,512,v),fill=co)
  for shift in (-220,80,380):d.polygon([(shift,0),(shift+75,0),(shift+410,512),(shift+320,512)],fill=tuple(min(255,a+16) for a in c))
 if k==42:
  for u in range(0,512,34):d.line((u,0,u,512),(75,81,80),2);d.line((u+2,0,u+2,512),(138,144,141),1)
 imgs[k]=im; A.paste(im,((k%8)*TILE,(k//8)*TILE))
# Sign atlas occupies last two rows. All lettering is reconstructed from confirmed photographs.
rects={48:(0,3072,2048,512),49:(2048,3072,1024,512),50:(3072,3072,1024,512),51:(0,3584,2048,512),52:(2048,3584,1024,512),53:(3072,3584,512,512),54:(3584,3584,512,512)}
def sign(k,bg):
 w,h=rects[k][2:];im=Image.new('RGB',(w,h),bg);return im,ImageDraw.Draw(im)
def fit(d,xy,s,maxw,sz,color,f='Arial Bold.ttf'):
 while sz>10 and d.textlength(s,font=font(sz,f))>maxw:sz-=1
 d.text(xy,s,font=font(sz,f),fill=color)
def logo(d,x,y,r):
 d.ellipse((x,y,x+r,y+r),fill=(43,128,63));d.polygon([(x+r*.12,y+r*.25),(x+r*.9,y+r*.29),(x+r*.33,y+r*.49),(x+r*.24,y+r*.64),(x+r*.18,y+r*.39)],fill=(246,249,242)); d.polygon([(x+r*.22,y+r*.64),(x+r*.48,y+r*.47),(x+r*.9,y+r*.35),(x+r*.25,y+r*.83)],fill=(219,230,212))
def paste(k,im):A.paste(im,rects[k][:2])
im,d=sign(48,(236,239,229));logo(d,70,95,275);fit(d,(380,55),'CDEK',880,285,(35,44,43),'Arial Black.ttf');fit(d,(1195,95),'логистические',760,142,(40,117,79),'Arial Italic.ttf');fit(d,(1195,250),'решения',760,142,(40,117,79),'Arial Italic.ttf');
for j,col in enumerate([(212,220,85),(129,176,68),(28,134,79)]):d.rectangle((0,450+j*19,2047,469+j*19),fill=col)
paste(48,im)
im,d=sign(49,(32,129,76));d.rectangle((0,0,1023,145),fill=(244,244,238));logo(d,29,25,92);fit(d,(142,18),'CDEK',850,104,(26,38,34),'Arial Black.ttf');
for j,c in enumerate([(216,227,75),(131,179,62),(42,122,52)]):d.rectangle((0,142+j*13,1023,155+j*13),fill=c)
for i,t in enumerate(['Экспресс-доставка','документов и грузов','по России и миру','Доставка для компаний','дистанционной торговли']):fit(d,(45,198+58*i),t,920,47,(248,249,236))
paste(49,im)
im,d=sign(50,(236,238,232));d.rectangle((0,315,1023,511),fill=(33,135,75));logo(d,32,28,112);fit(d,(180,24),'CDEK',790,135,(40,43,41),'Arial Black.ttf');fit(d,(38,351),'УДОБНЫЕ ТАРИФЫ',950,73,(241,245,236));paste(50,im)
im,d=sign(51,(160,163,162));fit(d,(80,80),'Красное',1110,286,(186,24,24),'Georgia Bold.ttf'); w=d.textlength('Красное',font=font(225,'Georgia Bold.ttf')); fit(d,(1135,80),'&Белое',850,240,(245,243,235),'Georgia Bold.ttf');paste(51,im)
im,d=sign(52,(217,218,210));d.ellipse((255,10,765,500),fill=(185,28,26));d.ellipse((275,30,745,480),outline=(250,245,229),width=10);fit(d,(305,130),'К&Б',445,181,(251,245,231),'Georgia Bold.ttf');paste(52,im)
im,d=sign(53,(51,75,73));fit(d,(155,85),'6',350,340,(239,241,232),'Arial Bold.ttf');paste(53,im)
im,d=sign(54,(49,54,49));fit(d,(35,75),'9–22',440,156,(242,243,238));paste(54,im)
A.save(D/'Aurora6Atlas.png',compress_level=7)

class Mesh:
 def __init__(self):self.v=[];self.i=[]
 def quad(self,points,key):
  if key in rects: x,y,w,h=rects[key]
  else:x,y,w,h=key%8*TILE,key//8*TILE,TILE,TILE
  # Contract: V uses Unity image-bottom origin. UVs inset avoids seams in mips.
  uv=[((x+PAD)/SIZE,1-(y+h-PAD)/SIZE),((x+PAD)/SIZE,1-(y+PAD)/SIZE),((x+w-PAD)/SIZE,1-(y+PAD)/SIZE),((x+w-PAD)/SIZE,1-(y+h-PAD)/SIZE)]
  j=len(self.v);self.v.extend([(*p,*t) for p,t in zip(points,uv)]);self.i.extend([j,j+1,j+2,j,j+2,j+3])
 def dump(self,f):
  f.write(struct.pack('<ii',len(self.v),len(self.i)));f.write(np.array(self.v,dtype='<f4').tobytes());f.write(np.array(self.i,dtype='<i4').tobytes())
M=[Mesh(),Mesh()];C=[];REPORT=[];E=[]
# Source OSM way 1211207520 service layer=-1: passage actual road centres.
ARCH={0:(5.2422942388,4.7),6:(77.5132667732,4.7)}; ARCH_H=5.55
for i,(a,b) in enumerate(zip(RING,RING[1:]+RING[:1])):
 L=math.dist(a,b);u=((b[0]-a[0])/L,(b[1]-a[1])/L);n=(u[1],-u[0]);E.append((a,L,u,n))

def pos(i,t,y,d):
 a,L,u,n=E[i];return (a[0]-PIV[0]+u[0]*t+n[0]*d,y,a[1]-PIV[1]+u[1]*t+n[1]*d)
def q(i,l,r,b,t,d,k,far=True,cut=True):
 if cut and i in ARCH and b<ARCH_H:
  x,w=ARCH[i];lo,hi=x-w/2,x+w/2
  if r>lo and l<hi:
   if l<lo:q(i,l,min(r,lo),b,t,d,k,far,False)
   if r>hi:q(i,max(l,hi),r,b,t,d,k,far,False)
   if t>ARCH_H:q(i,max(l,lo),min(r,hi),max(b,ARCH_H),t,d,k,far,False)
   return
 pts=[pos(i,l,b,d),pos(i,l,t,d),pos(i,r,t,d),pos(i,r,b,d)]
 M[0].quad(pts,k)
 if far:M[1].quad(pts,k)
def box(i,l,r,b,t,d0,d1,k,side=None,far=True,solidfar=None):
 if i in ARCH and b<ARCH_H:
  x,w=ARCH[i]
  if r>x-w/2 and l<x+w/2:return # trim/decoration cannot bridge the open portal
 a,b0,c,d=[pos(i,l,b,d1),pos(i,l,t,d1),pos(i,r,t,d1),pos(i,r,b,d1)];e,f,g,h=[pos(i,l,b,d0),pos(i,l,t,d0),pos(i,r,t,d0),pos(i,r,b,d0)]
 q(i,l,r,b,t,d1,k,far=far);side=k if side is None else side
 for quad in [(e,f,b0,a),(d,c,g,h),(b0,f,g,c),(e,a,d,h)]:
  M[0].quad(quad,side)
  if far and (solidfar if solidfar is not None else d1-d0>.18):M[1].quad(quad,side)

def coll(i,l,r,b,t,d0,d1,name):
 p=pos(i,(l+r)/2,(b+t)/2,(d0+d1)/2);u=E[i][2];yaw=math.degrees(math.atan2(-u[1],u[0]));C.append((*p,r-l,t-b,d1-d0,yaw));REPORT.append({'kind':name,'edge':i,'center':[round(p[0]+PIV[0],4),round(p[1],4),round(p[2]+PIV[1],4)],'size':[r-l,t-b,d1-d0]})

# Three inner facades have distinct spans (11 real residential entrances total).
ENT={0:[10,43,61],1:[12,35,59,82],9:[12,36,60,84]}
# These are survey-derived exact placements for storefronts. Their pin location was projected to the wall.
SHOP={0:(31.7,35.9),5:(.5,17.8)}
# Sections alternate exposed rough grey/brown aggregate and white fine square mosaic. The outer
# street face's long whites include mustard balcony bands; inner façades have oxidised red panels.
for i,(a,L,u,n) in enumerate(E):
 inner=i in ENT
 short=L<22
 ends=short or i==6
 # Continuous foundation and shallow parapet. Preserve shell with no accidental protrusions.
 plinth=5 if i in (1,3,4,5,9) else 4
 for j in range(max(1,math.ceil(L/4))):
  p0=L*j/math.ceil(L/4);p1=L*(j+1)/math.ceil(L/4);q(i,p0,p1,0,PLINTH,.035,plinth)
 # Panel widths kept around 2.8–3.3 m. Segment boundaries anchored to actual corners.
 bays=max(1,round(L/3.15));bw=L/bays
 # Whites clustered as in panorama; darker strip around the corners.
 entries=ENT.get(i,[])
 def retail(t):return i in SHOP and SHOP[i][0]-.4<t<SHOP[i][1]+.4
 for j in range(bays):
  l=j*bw;r=(j+1)*bw;x=(l+r)/2
  white=not short and i in (0,1,3,6,7,9) and ((j//6+i)%4 in (1,2,3))
  if i==0 and 24<x<35.9:white=False
  if i==5:white=False
  if i==6:white=16<x<73.6
  if i==0 and 24<x<35.9:white=False
  wall=0 if white else 1
  for f in range(9):
   y=PLINTH+f*STEP
   # Thin dark panel joints are physical detail retained in UV geometry, not a fat grid.
   q(i,l,r,y,y+STEP,.031,3)
   q(i,l+.015,r-.015,y+.015,y+STEP-.016,.037,wall)
   # Window patterns derived from visible 9-storey facade rhythm: mostly two-light white sash.
   stairs=any(abs(x-s)<bw*.68 for s in entries)
   balcony=not short and not stairs and white and ((j in (10,19)) if i==6 else (j%6 in (2,5))) and f>0
   if f==0 and (retail(x) or any(abs(x-s)<2 for s in entries)):continue
   if short and i not in (2,5,8) and j%2==0:continue
   if stairs and f>0:
    w=.91;h=1.48;bot=y+.92
   else:w=(2.32 if (not white and j%4 in (0,3) and bw>=2.9) else 1.53) if bw>=2.6 else min(1.25,bw-.4);h=1.42;bot=y+.83
   # A portal replaces the whole window bay at affected levels. Never clip a visible
   # fragment of window glass/frame along the opening's top or jamb.
   if i in ARCH and bot<ARCH_H:
    ax,aw=ARCH[i]
    if x+w/2+.12>ax-aw/2 and x-w/2-.12<ax+aw/2:continue
   if balcony:
    w=min(bw-.25,2.77);bot=y+.18;panel=7 if inner or i==3 else 6
    # Balcony slabs cast real shadows; glazed upper part varies gently, not randomly patterned.
    box(i,x-w/2-.055,x+w/2+.055,bot,bot+.15,0,1.04,13,35)
    box(i,x-w/2,x+w/2,bot+.15,bot+1.0,.03,1.02,panel,panel)
    box(i,x-w/2,x+w/2,bot+1.0,bot+2.42,.03,1.01,10 if (j+f)%5 else 11,13)
    for t0 in [x-w/2,x,x+w/2]:box(i,t0-.035,t0+.035,bot+1.0,bot+2.42,1.01,1.06,8,8,far=False)
    box(i,x-w/2,x+w/2,bot+2.42,bot+2.52,0,1.04,13,35)
    continue
   if short and i in (2,8) and j%4==0:continue
   # 3D reveal and slender frame; high fidelity near, simple atlas/front pane far.
   box(i,x-w/2-.09,x+w/2+.09,bot-.07,bot+h+.07,.04,.092,17,13,far=False)
   q(i,x-w/2,x+w/2,bot,bot+h,.096,8)
   q(i,x-w/2+.068,x+w/2-.068,bot+.065,bot+h-.068,.101,10 if (f+j)%7 else 9)
   box(i,x-.032,x+.032,bot+.065,bot+h-.068,.102,.127,8,8,far=False)
   box(i,x-w/2-.08,x+w/2+.08,bot-.095,bot-.03,.032,.23,8,8,far=False)
 # Parapet/roof trim and subtle rain pipe on long segments. LOD preserves the long skyline.
 box(i,0,L,HEIGHT-.32,HEIGHT+.21,-.12,.13,13,13,solidfar=True)
 for x in [2,L-2] if L>20 else []:
  box(i,x-.053,x+.053,.1,HEIGHT-.3,.07,.19,13,13,far=False)
 for k,x in enumerate(entries):
  # Entrance: recessed glazing visual, shallow steel door, dark reddish canopy, nonidentical steps.
  w=2.14;yy=.18+(.06 if (i+k)%3==0 else 0);rw=2.95
  box(i,x-w/2-.1,x+w/2+.1,yy,2.67,.04,.16,17,13)
  box(i,x-w/2,x+w/2,yy+.03,2.48,.16,.21,27,17)
  q(i,x-.63,x+.63,1.46,2.30,.215,9);q(i,x-.032,x+.032,yy+.03,2.48,.22,13)
  box(i,x+.51,x+.58,1.03,1.50,.24,.31,8,13,far=False)
  box(i,x-rw/2,x+rw/2,2.61,2.78,.02,1.52,7,13)
  box(i,x-rw/2-.04,x+rw/2+.04,2.78,2.83,.03,1.58,13,13)
  box(i,x-rw/2,x+rw/2,0,yy,.02,1.52,28,32);coll(i,x-rw/2,x+rw/2,0,yy,.02,1.52,'entrance-platform')
  box(i,x-rw/2,x+rw/2,0,yy*.5,1.52,1.85,32,32);coll(i,x-rw/2,x+rw/2,0,yy*.5,1.52,1.85,'entrance-step')
  for s in (-1,1):
   box(i,x+s*1.35-.055,x+s*1.35+.055,yy,2.61,1.39,1.51,13,13,far=False)
  # Tiny handrails only where needed on raised landing. Not duplicated at every porch.
  if yy>.2:
   for s in (-1,1):box(i,x+s*1.32-.042,x+s*1.32+.042,yy,yy+.76,.88,1.0,13,13,far=False)
   box(i,x+1.29,x+1.36,yy+.71,yy+.78,.3,1.58,13,13,far=False)
 # Number plate: actual building number, not invented entrance labels.
 if i in (6,3,7):q(i,2.1,3.05,3.05,3.9,.13,53)

# Shop at e0. Confirmed CDEK white banner/green swallow, teal posts, glass doors,
# black entrance mat on low pink-paved landing. Side panel faces southwest.
i=0;x=33.34;l=x-2.1;r=x+2.1
box(i,l,r,.16,2.66,.08,.23,41,34)
q(i,l+.11,r-.11,.28,2.20,.24,10);q(i,l+.11,x-.13,.25,.90,.245,50)
for t in [l+.1,l+1.39,x-.14,x+.69,r-.11]:box(i,t-.037,t+.037,.22,2.22,.24,.31,23,23,far=False)
q(i,x+.01,r-.18,.23,.91,.247,41);box(i,x+.38,x+.44,1.03,1.45,.31,.38,23,23,far=False)
box(i,l-.08,r+.08,2.25,2.98,.12,1.28,48,41)
# canopy slopes and gutter
box(i,l-.16,r+.16,2.98,3.06,.04,1.42,42,42)
box(i,l-.15,r+.15,2.95,3.05,1.39,1.48,17,17)
for t in [l-.02,r+.02]:box(i,t-.055,t+.055,.16,2.98,1.15,1.27,33,19,far=True)
# Side banner on left face: actual full green panel (same CDEK logo/content). winding from wall to outer side.
pts=[pos(i,l,.16,.07),pos(i,l,2.98,.07),pos(i,l,2.98,1.24),pos(i,l,.16,1.24)];M[0].quad(pts,49);M[1].quad(pts,49)
box(i,l-.2,r+.2,0,.16,.02,2.15,28,32);coll(i,l-.2,r+.2,0,.16,.02,2.15,'CDEK tiled landing')
qmat=[pos(i,l+.12,.167,2.02),pos(i,l+.12,.167,.68),pos(i,r-.14,.167,.68),pos(i,r-.14,.167,2.02)];M[0].quad(qmat,31);M[1].quad(qmat,31)
# Side yard: metal enclosure only as seen beside the shop, no random plant or obstructing fences.
for t in [r+.32,r+2.1,r+3.9]:box(i,t-.035,t+.035,0,1.1,.65,.72,19,19,far=False)
for j in range(15):t=r+.3+j*.26;box(i,t-.014,t+.014,.08,1.11,.665,.685,13,13,far=False)
for y in (.16,.94):box(i,r+.3,r+3.98,y,y+.028,.64,.71,19,19,far=True)

# K&B at the north corner e5, grey ceramic siding, shallow sloped steel awning,
# front glazed entrance left, red/white lettering center, old corrugated steel cover at right.
i=5;l=.7;r=17.4
for j in range(9):
 a=l+j*(r-l)/9;b=l+(j+1)*(r-l)/9
 for f in range(3):q(i,a+.012,b-.012,.15+f*1.02,.15+(f+1)*1.02-.015,.071,25)
box(i,l+.85,l+4.40,.11,2.73,.075,.22,34,25)
q(i,l+.99,l+4.25,.25,2.52,.226,10)
for t in [l+1.01,l+1.96,l+2.9,l+4.25]:box(i,t-.038,t+.038,.21,2.54,.23,.30,36,36,far=False)
box(i,l+.8,l+4.45,2.77,2.9,.11,.67,42,42)
q(i,l+1.06,l+1.9,.37,1.12,.309,52);q(i,l+1.06,l+1.90,1.44,1.86,.309,54)
box(i,l+6.01,l+10.98,2.62,3.10,.075,.13,51,25)
# Round projecting brand sign at visible corner.
box(i,r-.52,r+.16,2.64,3.15,.08,.58,22,22);q(i,r-.47,r+.10,2.67,3.13,.584,52)
box(i,l+.8,l+4.4,0,.11,.03,1.30,32,32);coll(i,l+.8,l+4.4,0,.11,.03,1.3,'KB threshold')
# Metal cellar/utility cover with long slope (no interior invented).
a=l+6.4;b=l+13.9;d0=.1;d1=1.72
box(i,a,b,.0,.58,d0,d1,42,42)
for m in M:
 m.quad([pos(i,a,.92,d0),pos(i,a,.58,d1),pos(i,b,.58,d1),pos(i,b,.92,d0)],42)
 m.quad([pos(i,a,.58,d1),pos(i,a,.92,d0),pos(i,a,.58,d0),pos(i,a,.58,d1)],42)
 m.quad([pos(i,b,.58,d0),pos(i,b,.92,d0),pos(i,b,.58,d1),pos(i,b,.58,d0)],42)
coll(i,a,b,0,.65,d0,d1,'KB cellar cover')
# AC units only on actual pictured retail end. Two stacked beside door and two over cover.
for a,y in [(l+4.95,1.75),(l+4.95,2.46),(l+10.7,2.52),(l+11.85,2.52)]:
 box(i,a-.36,a+.36,y-.27,y+.27,.075,.39,23,36,far=False);q(i,a-.27,a+.27,y-.21,y+.21,.395,11,far=False)
 for j in range(5):q(i,a-.27,a+.27,y-.17+j*.085,y-.163+j*.085,.398,17,far=False)

# Two actual portal jambs and roof: inset behind skin avoids a hollow black sticker.
# Exterior e6 direction is reversed relative to e0, therefore left boundary pairs with right.
def jamb(i,s,y):
 x,w=ARCH[i];return pos(i,x+s*w/2,y,0.008)
for m in M:
 m.quad([jamb(0,-1,0),jamb(0,-1,ARCH_H),jamb(6,1,ARCH_H),jamb(6,1,0)],1)
 m.quad([jamb(6,-1,0),jamb(6,-1,ARCH_H),jamb(0,1,ARCH_H),jamb(0,1,0)],1)
 m.quad([jamb(0,-1,ARCH_H),jamb(0,1,ARCH_H),jamb(6,-1,ARCH_H),jamb(6,1,ARCH_H)],13)
# Roof service volumes on each long spine, only silhouettes visible on surveyed satellite.
# Small closed roof boxes. Inward coordinate avoids any overhang; no new collider needed for vents.
for i,x in [(0,13),(0,56),(1,18),(1,44),(1,76),(9,17),(9,47),(9,77)]:
 box(i,x-1.6,x+1.6,HEIGHT,HEIGHT+.85,-3.3,-1.2,13,35,solidfar=True)

with open(EDIR/'Aurora6Facade.bytes','wb') as f:
 f.write(b'AUR6');f.write(struct.pack('<f',HEIGHT));
 for m in M:m.dump(f)
 f.write(struct.pack('<i',len(C)));f.write(np.array(C,dtype='<f4').tobytes())
report={'id':'89918233600','cell':[0,1],'worldPivot':PIV,'buildingHeight':HEIGHT,'floors':9,'KMC1Ring':RING,'nearTriangles':len(M[0].i)//3,'farTriangles':len(M[1].i)//3,'nearVertices':len(M[0].v),'farVertices':len(M[1].v),'boxes':REPORT,'entryCount':11,'arch':{'width':4.7,'height':ARCH_H,'axis':[[731.54583045,2007.27806218],[720.39146459,2013.14397024]],'OSM':1211207520},'texture':{'size':[SIZE,SIZE],'mipmaps':True,'materialCount':1,'isReadable':False},'sourceLimit':'Residential door positions are distributed on identified courtyard wings; individual closed details not verifiable in panoramic coverage. Two-storey rectangular portal verified in Google Street View July 2012; height estimated, OSM layer=-1. CDEK and KB verified actual address; no invented Hmel/PROfeels signage.'}
(R/'aurora6-metrics.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps({k:v for k,v in report.items() if k not in ('boxes','KMC1Ring')},ensure_ascii=False))
