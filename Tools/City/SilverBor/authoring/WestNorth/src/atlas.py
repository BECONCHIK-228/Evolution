from PIL import Image,ImageDraw,ImageFont
import numpy as np,random,os
from layout import *
random.seed(409);rng=np.random.default_rng(92);atlas=Image.new('RGB',(2048,2048));uv={}
def put(key,img,x,y,b=5):
 w,h=img.size
 atlas.paste(Image.fromarray(np.pad(np.array(img),((b,b),(b,b),(0,0)),mode='edge')),(x-b,y-b))
 uv[key]=(x+.5,y+.5,x+w-.5,y+h-.5)
palette={'cream':'dedbd0','red':'bd5435','ochre':'d59a50','lemon':'e7cc8e','rose':'995e57','blue':'4472af','navy':'284c93','green':'91a373','sand':'d6c6a9','white':'f1eee5','base':'878384','roof':'706a68','metal':'413e40','silver':'c6c6c2','dark':'393335','step':'a6a29a','orange':'df602c','wine':'a73e2c','pink':'dfb4a9','gold':'b39b63','gray':'b3aca4','black':'222326','yellow':'ffbd23','sky':'72969b'}
for j,(key,hx) in enumerate(palette.items()):
 rgb=np.asarray(list(bytes.fromhex(hx)));a=np.zeros((240,240,3))+rgb
 a+=rng.normal(0,4 if key in ['base','step','roof'] else 2,(240,240,1))
 a+=np.asarray(Image.fromarray(rng.integers(0,12,(16,16),dtype=np.uint8)).resize((240,240)),float)[:,:,None]-6
 if key not in ('metal','dark','silver','black','roof','white','step','base','yellow','sky'):
  for i in [0,60,120,180]:
   a[i]*=.74;a[i+1]*=1.07;a[:,i]*=.8;a[:,i+1]*=1.05
 if key=='step':a[::80]*=.75;a[:,::80]*=.7
 put(key,Image.fromarray(a.clip(0,255).astype('uint8')),8+256*(j%8),8+256*(j//8))
def canvas(w,h,bg):
 global g,im
 im=Image.new('RGB',(w,h),bg);g=ImageDraw.Draw(im)
def typefit(s,x,y,w,h,col,font='Arial Bold',stroke=0):
 f=ImageFont.truetype(os.getenv('SILVER_FONT_DIR','/System/Library/Fonts/Supplemental')+'/'+font+'.ttf',144)
 l,t,r,b=f.getbbox(s);m=Image.new('L',(r-l+10,b-t+10));ImageDraw.Draw(m).text((5-l,5-t),s,255,font=f,stroke_width=stroke)
 im.paste(col,(x,y,x+w,y+h),m.resize((w,h),Image.Resampling.LANCZOS))
def glass(x,y,w,h,bal):
 # layered glass, shadowed reveals, sky and blinds
 c=random.choice([(91,113,127),(77,85,91),(111,114,112),(99,111,125),(70,74,78),(125,127,124)])
 a=np.zeros((h,w,3))+c;a+=np.linspace(23,-22,h)[:,None,None]
 a+=rng.normal(0,2,(h,w,1));a[:8]*=.68;a[:,:4]*=.75
 k=random.randrange(8)
 if k<5:
  size=random.randint(7,w-4);x0=random.choice([0,w-size]); curtain=random.choice([(189,180,161),(176,182,183),(160,143,128),(122,146,153),(123,117,127)])
  a[:,x0:x0+size]=np.array(curtain)+np.sin(np.arange(size)*.89)[None,:,None]*17+np.linspace(-22,12,h)[:,None,None]
 elif k==5:a[::4]+=22
 if bal:a[int(h*.63):]=a[int(h*.63):]*.51+np.array((74,81,84))
 im.paste(Image.fromarray(a.clip(0,255).astype('uint8')),(x,y))
for j in range(32):
 canvas(240,240,'#f2eee3');bal=j>=16
 cols=5 if bal else 4 if j>=12 else [2,3,2,2][j%4]
 g.rectangle((0,0,239,239),outline='#75746e',width=3)
 for i in range(cols):
  a,b=round(4+232*i/cols),round(4+232*(i+1)/cols)
  glass(a+3,8,b-a-5,222,bal)
  if bal:g.line((a,149,b,149),'#dadbd6',5)
  elif j<12 and (j%5==1 or (j%3==1 and i==0)):g.line((a,66,b,66),'#edeae1',6)
  g.line((b-2,7,b-2,232),'#b2b1ab',2)
 g.line((0,234,240,234),'#aaa9a1',3)
 put('w'+str(j),im,8+256*(j%8),776+256*(j//8))
# Narrow bottom band for high-density original sign artwork
for j,(key,c) in enumerate([('logoRed','#bf171d'),('magenta','#b01159'),('pharm','#04789a'),('signal','#16cb59')]):
 put(key,Image.new('RGB',(46,42),c),8+j*60,1800)
for j,(k,c,a,b) in enumerate([('magHours','#c5302c','08:00','22:00'),('cosHours','#bb1460','09:30','21:30'),('pharmHours','#147a99','09:30','21:30')]):
 canvas(68,104,c);typefit(a,2,17,64,28,'white');typefit(b,2,46,64,28,'white');g.line((6,83,59,83),'white');put(k,im,248+j*85,1800)
canvas(110,43,'#e7e2c6');typefit('СИНЯЯ ПТИЦА',1,21,107,19,'#305187');g.ellipse((35,2,65,21),'#f2c532');g.arc((37,3,76,15),0,179,'#2e77ac',4);put('bird',im,8,1860)
canvas(103,45,'#218855');typefit('АПТЕКА',1,3,101,17,'white');typefit('Фармакопейка',1,24,101,17,'white');put('hours',im,132,1860)
def icon(c,x,y,pharm=False):
 g.rounded_rectangle((x,y,x+84,y+79),radius=20,width=11,outline=c)
 if pharm:
  g.rectangle((x+34,y+19,x+49,y+60),fill=c);g.rectangle((x+21,y+32,x+63,y+47),fill=c)
 else:g.line([(x+20,y+59),(x+20,y+21),(x+42,y+45),(x+64,y+21),(x+64,y+59)],c,10)
for j,(s,k,c) in enumerate([('КОСМЕТИК','mk','#b4165b'),('АПТЕКА','ma','#007596'),('МАГНИТ','mm','#cb2323')]):
 canvas(496,104,'#b39b63');icon(c,6,12,j==1);typefit(s,100,16,388,73,c,'Arial Bold',3);put(k,im,520+512*j,1800)
canvas(500,112,'#d6c6a9');s='Город мастеров';cols=['#d83522','#d77719','#1e75af','#6b9124','#f0b52c']
for j,c in enumerate(s):
 if c!=' ':typefit(c,j*35,12 if c.isupper() else 31,35,78 if c.isupper() else 59,cols[j%5],'Arial Bold',3)
put('school',im,8,1926)
canvas(492,112,'#995e57')
for j in range(3):g.rounded_rectangle((16+j*28,22 if j!=1 else 4,38+j*28,90 if j!=1 else 107),8,'#008550','white',3)
typefit('АПТЕКА',110,4,375,63,'white','Arial Bold Italic',3);typefit('Фармакопейка',117,66,356,42,'white','Arial Bold Italic',1);put('farm',im,520,1926)
canvas(252,112,'#995e57');typefit('OZON',1,21,250,76,'#18459b','Arial Bold',4);typefit('OZON',2,14,249,74,'white','Arial Bold',2);put('ozon',im,1028,1926)
canvas(344,112,'#b22038');typefit('Парикмахерская',3,20,338,70,'white','Arial Italic');put('salon',im,1296,1926)
for j,key in enumerate(['86','88','90','92','25','27']):
 canvas(110,46,'#304978' if j in [1,4,5] else '#dedbd0');typefit(key,11,3,88,40,'white' if j in [1,4,5] else '#242424')
 put('no'+key,im,1656+(j%3)*129,1926+(j//3)*64)
atlas.save(root/'Textures/SilverWest.png');write('src/uv.json',uv)
