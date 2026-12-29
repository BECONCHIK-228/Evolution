import sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
P=Path(__file__).parent/'textures';P.mkdir(exist_ok=True)
rng=np.random.default_rng(9177);N=1024
# Metric repeated board finish: gentle material grain, four modular cassette rows/cols and recessed seams. All pixels generated here.
def panel(name,base,rows,cols,jitter=2.7):
 a=np.zeros((N,N,3),float);a[:]=base;noise=rng.normal(0,jitter,(N,N));small=np.array(Image.fromarray((rng.random((64,64))*255).astype('uint8')).resize((N,N),Image.Resampling.BICUBIC),float);noise+=(small-128)*.016
 h=np.full((N,N),.7);yy,xx=np.mgrid[:N,:N];dy=np.minimum(yy%(N//rows),(N//rows)-yy%(N//rows));dx=np.minimum(xx%(N//cols),(N//cols)-xx%(N//cols));seam=np.minimum(dx,dy);mask=seam<2; bevel=(seam>=2)&(seam<4);a+=noise[:,:,None];a[mask]*=.70;a[bevel]*=.92;h[mask]=.2;h[bevel]=.5
 for i in range(rows):
  for j in range(cols):a[i*N//rows:(i+1)*N//rows,j*N//cols:(j+1)*N//cols]+=rng.uniform(-1.6,1.8)
 Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/f'A91_{name}.png',optimize=True)
 nx=(np.roll(h,-1,1)-np.roll(h,1,1))*.32;ny=(np.roll(h,-1,0)-np.roll(h,1,0))*.32;norm=np.sqrt(nx*nx+ny*ny+1);Image.fromarray(np.uint8(np.stack((.5-.5*nx/norm,.5+.5*ny/norm,.5+.5/norm),axis=2)*255)).save(P/f'A91_{name}_normal.png',optimize=True)
panel('cream',(188,183,166),4,4);panel('red',(145,84,81),4,4);panel('plinth',(142,91,79),4,5)
# Dark grey brick building; the fine low-contrast brick pattern matches publicly visible masonry rather than tiled facade panels.
N=1024;y,x=np.mgrid[:N,:N];h=rng.normal(.62,.016,(N,N));periodx=92;periody=26;xs=(x+((y//periody)%2)*periodx//2)%periodx;ys=y%periody;mortar=(ys<=1)|(xs==0);h[mortar]-=.13;fl=np.random.default_rng(27).normal(0,2.4,(N,N));a=np.stack((120+fl,119+fl,111+fl),axis=2);a[mortar]+=8.0
for yy in range(0,N,periody):
 for xx in range(-periodx,N,periodx):
  start=xx-((yy//periody)%2)*periodx//2;lo=max(0,start);hi=min(N,start+periodx)
  if hi>lo:a[yy:min(N,yy+periody),lo:hi]+=rng.normal(0,2.1)
Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/'A91_graybrick.png',optimize=True)
nx=(np.roll(h,-1,1)-np.roll(h,1,1))*.45;ny=(np.roll(h,-1,0)-np.roll(h,1,0))*.45;norm=np.sqrt(nx*nx+ny*ny+1);Image.fromarray(np.uint8(np.stack((.5-.5*nx/norm,.5+.5*ny/norm,.5+.5/norm),axis=2)*255)).save(P/'A91_graybrick_normal.png',optimize=True)
# 4x4 atlas of glazed interior curtains/sky reflections, no photographic pixels.
N=1024;G=Image.new('RGB',(N,N));sz=N//4
for k in range(16):
 bg=[(81,103,116),(122,139,145),(135,142,146),(89,104,116),(161,160,148),(104,119,128),(54,72,86),(134,150,159),(83,96,109),(105,115,129),(153,150,128),(87,107,124),(127,142,146),(64,78,79),(146,139,133),(100,123,128)][k]
 a=np.zeros((sz,sz,3),float);a[:]=bg;yy,xx=np.mgrid[:sz,:sz];a+=((.55-yy/sz)*18+np.sin((xx+yy*.3)*.035)*2+rng.normal(0,.6,(sz,sz)))[:,:,None]
 if k%4==0 or k%4==2:
  # softly translucent folded white/brown curtains, variable opening
  fold=np.sin(xx*(.20 if k%2 else .13))*4;mask=(xx<sz*(.30 if k%2 else .22))|(xx>sz*(.72 if k%2 else .84));a[mask]=a[mask]*.45+np.array((177,173,165))*.55+fold[mask,None]
 elif k%4==1:
  a+=np.where(yy%9==0,-4,0)[:,:,None]
 G.paste(Image.fromarray(np.uint8(np.clip(a,0,255))),(k%4*sz,k//4*sz))
G.save(P/'A91_glass.png',optimize=True)
# Two authentic photographed sign designs, vector redraws. Shared high-resolution strip atlas through UV subregions.
F='/System/Library/Fonts/Supplemental/';font=lambda name,size:ImageFont.truetype(F+name+'.ttf',size)
S=Image.new('RGB',(2048,512),(35,90,90));D=ImageDraw.Draw(S)
# Upper half: Adora exact dark cyan sign with white floral emblem and white serif letters.
D.rectangle((0,0,2048,255),fill=(0,119,111));D.ellipse((35,30,225,222),outline=(241,245,236),width=17);D.line([(129,198),(129,72),(103,41),(90,72),(106,110),(129,127)],fill=(244,244,235),width=12,joint='curve');D.line([(129,190),(84,144),(64,135),(74,180),(129,196),(181,172),(191,130),(153,143),(129,167)],fill=(244,244,235),width=12,joint='curve');D.line([(129,128),(159,91),(158,63),(135,37)],fill=(244,244,235),width=11,joint='curve');D.text((254,20),'ADORA',font=font('Georgia Bold',175),fill=(245,244,236));D.text((1110,92),'цветочная галерея',font=font('Arial',64),fill=(237,243,235))
# Lower half: Сибдента turquoise with exposed white tooth pictograms, white sans Russian heading.
D.rectangle((0,256,2048,511),fill=(21,149,181));D.rectangle((14,273,354,494),fill=(217,235,229));D.text((30,280),'SIB',font=font('Arial Bold',122),fill=(53,119,128));D.text((38,403),'denta',font=font('Arial Bold',64),fill=(56,129,130));D.text((390,320),'СТОМАТОЛОГИЯ',font=font('Arial Bold',130),fill=(245,248,244))
def tooth(cx,cy,scale=1):
 pts=[(-48,-40),(-37,-64),(-18,-67),(0,-55),(20,-65),(41,-57),(51,-26),(44,9),(30,45),(14,74),(7,32),(-1,15),(-11,34),(-19,71),(-36,46),(-49,8)];D.polygon([(cx+x*scale,cy+y*scale) for x,y in pts],fill=(248,249,245))
tooth(1945,380,.87);S.save(P/'A91_signs.png',optimize=True)
# Standalone narrow traditional house number black letters on transparent-free cream field, scaled to observed address position.
A=Image.new('RGB',(256,256),(188,183,166));d=ImageDraw.Draw(A);d.text((128,128),'91',font=font('Arial Bold',156),fill=(17,17,17),anchor='mm');A.save(P/'A91_number.png')
