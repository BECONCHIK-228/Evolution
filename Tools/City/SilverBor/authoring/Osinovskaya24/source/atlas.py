"""One shared original paint, glazing, trim and sign sheet. No photos used as game textures."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np,math,random,json
from layout import ROOT
rng=np.random.default_rng(24)
random.seed(24)
A=Image.new('RGB',(2048,2048));uv={}
def add(name,im,x,y,gutter=6):
 x*=256;y*=256
 w,h=im.size
 a=im.resize((w-gutter*2,h-gutter*2),Image.Resampling.LANCZOS)
 A.paste(Image.fromarray(np.pad(np.array(a),((gutter,gutter),(gutter,gutter),(0,0)),mode='edge')),(x,y))
 uv[name]=[(x+gutter+.5)/2048,1-(y+h-gutter-.5)/2048,(x+w-gutter-.5)/2048,1-(y+gutter+.5)/2048]
colors={'white':'eeeDE6','cream':'f5edd9','orange':'df613e','brick':'c4513c','gold':'ecae54','sand':'f1c97a','mint':'6dc595','green':'49a372',
 'lime':'9cc96d','sage':'92b899','grey':'cbd0d1','edge':'545e69','base':'4c4143','slate':'43464c','roof':'818589','iron':'343537',
 'pvc':'f5f5ee','trim':'bcc3c5','aqua':'5aaea7','dark':'29262a','asphalt':'68676a','lemon':'f8e388','brown':'432f29','concrete':'a9a7a3'}
def rgb(c):return np.array(list(bytes.fromhex(c)))
for i,(k,c) in enumerate(colors.items()):
 n=rng.normal(0,1,(256,256));v=8 if i<16 else 3
 low=np.array(Image.fromarray(rng.normal(0,2,(14,14)).astype('f')).resize((256,256)))
 arr=rgb(c)+(n*v+low+np.roll(n,1,axis=1)*(-.45*v))[:,:,None]
 add(k,Image.fromarray(np.clip(arr,0,255).astype('uint8')),i%8,i//8)
def glass(w,h,idx):
 sky=rgb(['a9becd','7c98ad','c6ccd1','b8cdda','798c99','b3c5cf','8a9ba8','a1aeb5'][idx%8])
 y,x=np.mgrid[0:h,0:w];x=x/w;y=y/h
 cloud=10*np.sin(10*y+3*x)+5*np.sin(31*y+6*x)
 base=sky*(.89-.44*y[:,:,None])+cloud[:,:,None]
 blur=np.array(Image.fromarray(rng.normal(0,8,(22,30)).astype('f')).resize((w,h)))
 mask=(y>.52+.08*np.sin(x*11+idx)+.035*np.cos(x*17)+.004*blur)
 base[mask]=base[mask]*.45+[5,13,10]+blur[mask,None]*.7
 for j in range(4):
  col=random.choice(['e4d6c3','eee3df','b7c8c0','a5a9ae','f6f1e8','bcc0b9'])
  a=random.uniform(.07,.53); b=random.uniform(.55,.93)
  drape=np.logical_and((x*4>=j)&(x*4<j+1),((x*4-j<a)|(x*4-j>b)))
  base[drape]=base[drape]*.44+.56*(rgb(col)+((np.sin(x*225)+np.cos(x*336))*16-y*33)[drape,None])
 base*=.74+.26*np.minimum(1,np.minimum(x*26,y*8))[:,:,None]
 return Image.fromarray(np.clip(base+rng.normal(0,2,(h,w,1)),0,255).astype('uint8'))
for i in range(8):
 t=glass(256,256,i);d=ImageDraw.Draw(t)
 count=[2,2,3,3,1,1,3,2][i]
 d.rectangle((0,0,255,255),outline='#545354',width=11);d.rectangle((6,7,249,250),outline='#e3e3df',width=9)
 for j in range(1,count):d.line((256*j/count,9,256*j/count,247),fill='#e8e8e5',width=8)
 if i in (0,2,4):d.line((10,189,248,189),fill='#e8e8e3',width=7)
 add('win'+str(i),t,i,3)
for i,col in enumerate(['272e36','e6e5df','8fccc8','e9c5bf','d2c8dc','a3c6b3','afb6bf','bdc7be']):
 t=glass(512,256,i);d=ImageDraw.Draw(t)
 d.rectangle((0,152,512,256),fill='#'+col)
 if not i or i==6:t.paste(glass(512,100,i).point(lambda a:int(a*(.38 if not i else .86))),(0,155))
 for j in range(7):
  x=round(j*512/6)
  d.rectangle((x-4,0,x+4,255),fill='#909c9c');d.rectangle((x-3,0,x+2,255),fill='#f1f1ea')
 for y in [2,152,253]:d.rectangle((0,y-3,511,y+3),fill='#ecece8')
 add('bay'+str(i),t,i%4*2,4+i//4)
def font(size):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size)
for n in range(1,6):
 t=Image.new('RGB',(512,256),'#2d5286');d=ImageDraw.Draw(t)
 d.rectangle((2,2,509,93),outline='white',width=4)
 d.text((181,4),'улица',font=font(31))
 d.text((28,32),'Серебряный бор',font=font(54))
 d.text((75,154),'24',font=font(95),anchor='mm');d.text((75,225),'к. '+str(n),font=font(37),anchor='mm')
 d.rectangle((160,104,300,253),fill='white');d.text((230,185),'С' if n==3 else 'В',fill='black',font=font(103),anchor='mm')
 d.rectangle((318,104,512,256),fill='#403735');d.text((420,180),'24 '+str(n),font=font(74),anchor='mm')
 add('addr'+str(n),t,(n-1)%4*2,6+(n-1)//4)
t=Image.new('RGB',(512,256),'#f4f6e8');d=ImageDraw.Draw(t);ink='#2e424a'
for j in range(8):
 a=j*math.pi/4;x,y=80+math.cos(a)*51,122+math.sin(a)*51
 d.line((80+math.cos(a)*23,122+math.sin(a)*23,x,y),fill=ink,width=6)
 d.ellipse((x-12,y-12,x+12,y+12),outline=ink,width=5,fill='#edf4f0')
d.ellipse((61,103,99,141),fill='#f5cb26',outline=ink,width=4)
d.text((155,67),'ЖИВАЯ ВОДА',fill=ink,font=font(48))
d.text((155,135),'10 СТУПЕНЕЙ ОЧИСТКИ',fill=ink,font=font(25));d.text((215,175),'alivewater.ru',fill=ink,font=font(23))
add('water',t,2,7)
t=Image.new('RGB',(256,256),'#d0d4d0');d=ImageDraw.Draw(t)
for i in range(114,1,-7):d.ellipse((128-i,128-i,128+i,128+i),outline='#51585b',width=4)
for i in range(0,360,30):d.line((128,128,128+112*math.cos(math.radians(i)),128+112*math.sin(math.radians(i))),fill='#55595d',width=3)
add('fan',t,4,7)
t=Image.new('RGB',(256,256),'#46616a');d=ImageDraw.Draw(t)
for i in range(18):d.line((0,i*15,255,i*15),fill='#9ea9a6',width=7)
add('vent',t,5,7)
# The common entry vestibules reflect adjacent rows of apartments, with an inner door.
lobby=glass(512,256,1);overlay=Image.new('RGB',(512,256),'#75888b');d=ImageDraw.Draw(overlay)
d.rectangle((0,0,512,110),fill='#b9bbb3')
for i in range(12):
 for j in range(4):
  x=46*i;y=32*j-7
  d.rectangle((x,y,x+29,y+21),fill='#909c9c',outline='#e3ded8',width=2)
  d.line((x+15,y,x+15,y+20),fill='#e2e4df',width=2)
for i in range(240):
 x=random.randrange(512);y=random.randrange(117,144)
 d.ellipse((x-9,y-7,x+9,y+8),fill=random.choice(['#495746','#4f6454','#65715c']))
d.rectangle((0,151,511,255),fill='#686660')
d.rectangle((193,65,363,248),fill='#383f3d',outline='#b7b6ac',width=6)
for x in (259,312):d.line((x,65,x,248),fill='#aaa99e',width=5)
for y in (134,228):d.line((193,y,363,y),fill='#aaa99e',width=5)
add('lobby',Image.blend(lobby,overlay,.54),6,7)
A.save(ROOT/'models/textures/SB24.png')
(ROOT/'source/uv.json').write_text(json.dumps(uv))
