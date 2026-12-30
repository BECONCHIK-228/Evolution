"""Original paintwork atlas. No third-party image sampling."""
from pathlib import Path
import math,json,random
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).parent.parent
N=256;o=Image.new('RGB',(N*8,N*8),'#555e61');d={};font='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
colors={'panel':'#e5e3d9','cocoa':'#51453e','trim':'#e5e7e5','silver':'#aeb4b6','stone':'#a29a8d','plinth':'#76767a','clay':'#bc8983','offwhite':'#ddd7c8','garage':'#b0a698','brick':'#c69777','rgray':'#869397','rwine':'#6d434c','rblue':'#49686d','glint':'#c9d6d3','dark':'#343e47','orange':'#c77d4e','concrete':'#929699','white':'#eeede9','blue':'#385984','cream':'#dde0ca','shale':'#788681'}
def save(k,im):
 n=len(d);d[k]=[n%8,n//8];o.paste(im,((n%8)*N,(n//8)*N))
def textf(dr,box,m,col):
 x0,y0,x1,y1=box;sz=95
 while sz>10:
  f=ImageFont.truetype(font,sz);b=dr.textbbox((0,0),m,font=f)
  if b[2]-b[0]<x1-x0 and b[3]-b[1]<y1-y0:break
  sz-=2
 dr.text(((x0+x1)/2,(y0+y1)/2),m,anchor='mm',font=f,fill=col)
for k,c in colors.items():
 im=Image.new('RGB',(N,N),c);dr=ImageDraw.Draw(im);rgb=im.getpixel((1,1));rng=random.Random(k)
 for i in range(1450):
  a=rng.randrange(1,9)*rng.choice([-1,1]);dr.point((rng.randrange(N),rng.randrange(N)),fill=tuple(max(0,min(255,n+a))for n in rgb))
 if k in ('panel','cocoa','stone','offwhite','clay','white','dark'):
  for y in (16,125,235): dr.line((2,y,254,y),fill=tuple(int(n*.94)for n in rgb))
  for x in (4,248):dr.line((x,1,x,254),fill=tuple(int(n*.91)for n in rgb))
 if k in ('rwine','rgray','rblue'):
  for x in range(5,255,16):dr.line((x,1,x,254),fill=tuple(int(n*.90)for n in rgb))
 save(k,im)
for k in range(8):
 im=Image.new('RGB',(256,256),'#e1e3df');dr=ImageDraw.Draw(im);rng=random.Random(k);c=rng.choice([(106,126,133),(104,126,138),(126,143,147),(93,110,117)])
 for y in range(12,245):
  f=y/250;dr.line((12,y,244,y),fill=tuple(int(n*(1.17-.41*f)) for n in c))
 dr.polygon([(13,20),(155,13),(88,240),(13,240)],fill=tuple(int(n*.97)for n in c));dr.rectangle((11,11,245,245),outline='#43525a',width=3)
 if k in (3,5):dr.rectangle((17,17,118,84+k*10),fill='#b0aca0')
 for x in ([121]if k%2 else [85,169]):dr.rectangle((x,11,x+7,245),fill='#e4e6df')
 for x in ([121]if k%2 else [85,169]):dr.line((x+7,13,x+7,243),fill='#77858a',width=2)
 if k in (0,3,7):dr.rectangle((12,73,243,79),fill='#dce1df')
 save('w'+str(k),im)
for k,c,m in [('entry','#365c78',None),('gate','#875552',None),('hospital','#2b5593','ПОЛИКЛИНИКА'),('mag','#536781','МАГНЕСИЯ'),('kk','#2b5593','ККРБ'),('number','#366288','18')]:
 im=Image.new('RGB',(256,256),c);dr=ImageDraw.Draw(im)
 if k=='entry':
  dr.rectangle((10,12,246,242),outline='white',width=8);dr.rectangle((124,15,132,240),fill='white');dr.rectangle((18,66,235,74),fill='#d5d9d3');dr.line((154,125,154,176),fill='#f2ecd5',width=5)
 elif k=='gate':
  dr.rectangle((10,10,245,245),outline='#6c4141',width=6);dr.line((128,10,128,245),fill='#6c4141',width=5);dr.rectangle((151,130,161,137),fill='#aaa99e')
 else:
  col='#e6eceb' if k=='mag' else c
  banner=Image.new('RGB',(960,160),col);bd=ImageDraw.Draw(banner);textf(bd,(28,7,932,152),m,('#316c90' if k=='mag' else 'white'))
  if k=='mag':bd.rectangle((48,148,912,152),fill='#b85554')
  im=banner.resize((256,256),Image.Resampling.LANCZOS)
 save(k,im)
# An independently drawn exterior panel echoing the large cool-toned MRI frontage.
im=Image.new('RGB',(256,256),'#e1e4dc');dr=ImageDraw.Draw(im);dr.rectangle((3,184,252,239),fill='#b06965')
dr.ellipse((63,29,212,191),fill='#c3ced1',outline='#adbcc2',width=7);dr.ellipse((106,61,173,136),fill='#f0eee3',outline='#9daeb4',width=5)
dr.polygon([(49,184),(127,114),(153,122),(103,185)],fill='#edf1e9');dr.polygon([(49,184),(104,183),(100,194),(44,194)],fill='#709098');save('mripanel',im)
(R/'sources/tiles.json').write_text(json.dumps(d));o.save(R/'fbx/AuroraHospital_Facades.png',optimize=True)
