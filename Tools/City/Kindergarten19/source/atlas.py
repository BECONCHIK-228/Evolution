"""Original 4096-pixel material/graphic atlas: no copied source photographs."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,math,json,random
from pathlib import Path
D=Path(__file__).resolve().parents[1]; O=D/'output';O.mkdir(exist_ok=True)
rng=np.random.default_rng(18241);random.seed(18241)
palette={'salmon':(227,139,104),'cream':(232,222,193),'blue':(50,76,151),'purple':(127,89,158),'yellow':(211,177,73),'green':(61,131,86),'base':(88,80,74),'roof':(92,99,102),'metal':(123,130,129),'white':(223,225,222),'shadow':(56,60,61),'skyglass':(105,135,156),'blindglass':(154,174,177),'greenGlass':(100,127,116),'darkglass':(63,80,89),'concrete':(156,151,142),'steel':(81,88,88),'ivory':(231,225,203),'orangeDark':(177,89,62),'sand':(183,167,137),'mint':(102,176,112),'red':(195,51,48),'brown':(123,91,67)}
tile=512;A=Image.new('RGB',(4096,4096),(100,100,100));idx={}
def place(n,im):
 i=len(idx);idx[n]=i;A.paste(im,((i%8)*tile,(i//8)*tile))
def noise(rgb):
 hi=rng.normal(0,2.1,(tile,tile));low=Image.fromarray(np.uint8(np.clip(rng.normal(128,12,(32,32)),0,255))).resize((tile,tile),Image.Resampling.BICUBIC)
 lo=(np.asarray(low,dtype=float)-128)*.32;arr=np.clip(np.array(rgb)[None,None,:]+(hi+lo)[:,:,None],0,255).astype(np.uint8);return Image.fromarray(arr,'RGB')
for n,rgb in palette.items():
 im=noise(rgb);d=ImageDraw.Draw(im)
 if n=='base':
  for k in range(0,tile,170):d.line((0,k,tile,k),fill=(68,66,63),width=2)
  for j in range(0,tile,256):d.line((j,0,j,tile),fill=(73,70,66),width=2)
 if 'glass' in n.lower():
  for y in range(tile):
   # understated distant sky and reflection; no photographs or view through the building
   f=.16*(1-y/tile);d.line((0,y,tile,y),fill=tuple(int(c*(1-f)+min(255,c+25)*f) for c in rgb))
  if n=='blindglass':
   for j in range(8,512,17):d.line((j,5,j,510),fill=(134,154,158),width=2)
 if n=='roof':
  for j in range(0,tile,128):d.line((j,0,j,tile),fill=(73,78,79),width=1)
 place(n,im)
for n in ('smallWindow','wideWindow','tallWindow'):
 im=Image.new('RGB',(tile,tile),(62,73,80));d=ImageDraw.Draw(im);d.rectangle((7,7,505,505),fill=(219,222,221));d.rectangle((20,20,492,492),fill=(110,138,151))
 count=4 if n=='wideWindow' else 2
 for j in range(count):
  l=22+j*468/count;r=20+(j+1)*468/count;rgb=(126+j*9,152+j*4,160+j*2)
  d.rectangle((l+3,22,r-4,491),fill=rgb)
  if j%2==0:
   for x in range(int(l+5),int(r-3),12):d.line((x,135,x,492),fill=(151,169,170),width=1)
  d.line((l+1,20,l+1,492),fill=(231,232,225),width=5)
 d.line((20,153,492,153),fill=(232,232,224),width=6);d.rectangle((2,495,510,509),fill=(236,234,222))
 place(n,im)
fontpath='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
def font(size):return ImageFont.truetype(fontpath,size)
im=Image.new('RGB',(tile,tile),palette['cream']);d=ImageDraw.Draw(im)
# Recreated public emblem: multi-colour arched lettering, stylised town turrets, lower word.
cx,cy=256,235; cols=['#DF463B','#EDAB31','#2B9D73','#3B7DC1','#894AAF']
d.ellipse((111,112,401,402),fill='#F5E9BA',outline='#3A985A',width=9)
for i,(l,h,w,c) in enumerate([(145,295,58,'#DFA02E'),(197,251,54,'#2AA971'),(246,219,55,'#1A8E79'),(296,257,49,'#397EC2'),(335,304,42,'#D66A45')]):
 bx=l;by=h;d.rectangle((bx,by,bx+w,359),fill=c,outline='#355B50',width=4);d.polygon([(bx-4,by),(bx+w/2,by-32),(bx+w+4,by)],fill=cols[i%5],outline='#375A50');d.rectangle((bx+w*.33,by+9,bx+w*.64,by+34),fill='#EAE8A7')
word='ИЗУМРУДНЫЙ'
for i,c in enumerate(word):
 angle=math.radians(218+i*104/(len(word)-1)); x=cx+181*math.cos(angle);y=cy+181*math.sin(angle)
 tmp=Image.new('RGBA',(61,61),(0,0,0,0));tt=ImageDraw.Draw(tmp);tt.text((30,30),c,font=font(43),fill=cols[i%5],stroke_width=1,stroke_fill='#F4E9BD',anchor='mm');tmp=tmp.rotate(270-math.degrees(angle),resample=Image.Resampling.BICUBIC);im.paste(tmp,(int(x-30),int(y-30)),tmp)
d=ImageDraw.Draw(im)
for i,c in enumerate('ГОРОД'):d.text((128+i*64,428),c,font=font(52),fill=cols[i%5],anchor='mm')
place('emblem',im)
im=Image.new('RGB',(tile,tile),palette['cream']);d=ImageDraw.Draw(im);d.rectangle((3,3,509,509),outline=(139,124,99),width=8);d.text((256,256),'19',font=font(120),anchor='mm',fill=(80,95,84));place('number19',im)
A.save(O/'Emerald19Facade.png',optimize=False);(D/'source/tiles.json').write_text(json.dumps(idx));print('atlas',A.size,len(idx))
