"""One original shared 2048px texture; no panorama pixels are shipped. Tiles have a 6px wrap gutter."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,random,json
r=Path(__file__).resolve().parents[1]; out=r/'models'; out.mkdir(exist_ok=True)
P={'cream':(208,194,163),'gold':(191,164,103),'ochre':(172,135,71),'pale':(227,217,186),'pecan':(158,131,109),'pink':(198,150,132),'salmon':(193,124,102),'stone':(188,180,158),'base':(135,124,99),'trim':(222,221,202),'frame':(229,229,219),'slate':(80,85,85),'concrete':(153,154,144),'roof':(115,120,119),'shadow':(84,84,78),'silver':(165,171,168),'blue':(64,95,148),'red':(171,59,46),'gravel':(102,96,83),'dark':(78,75,68),'yellow':(221,189,111),'maroon':(155,102,81),'wet':(117,129,130)}
rng=random.Random(63225); N=256
tiles=[];keys=[]
for k,c in P.items():
 im=Image.new('RGB',(N,N));q=im.load()
 for y in range(N):
  for x in range(N):
   g=round(rng.gauss(0,2.1 if k not in ('trim','frame','blue','red') else .7)+.75*math.sin(x*.17+y*.061))
   q[x,y]=tuple(max(0,min(255,u+g)) for u in c)
 tiles.append(im);keys.append(k)
def drawpane(dr,box,idx):
 x,y,X,Y=box;dr.rectangle(box,fill=(56,65,68));dr.rectangle((x+1,y+1,X-1,Y-1),fill=(191,192,184));dr.rectangle((x+4,y+4,X-4,Y-4),fill=(53,65,70))
 hue=[(125,149,162),(113,134,147),(153,166,171),(103,126,136),(157,154,147),(119,133,141),(141,157,164),(103,121,133)][idx%8]
 for t in range(int(y+6),int(Y-5)):
  u=(t-y)/max(Y-y,1);dr.line((x+6,t,X-6,t), fill=tuple(max(0,min(255,round(h*(1.12-.43*u)))) for h in hue))
 if idx%5==1: dr.polygon([(x+7,y+6),(x+(X-x)*.64,y+6),(x+(X-x)*.23,(y+Y)/2),(x+7,Y-6)],fill=(166,163,148))
 if idx%6==0: dr.rectangle((x+7,y+6,X-6,y+(Y-y)*.31),fill=(153,151,134))
 for i in range(2 if idx%2 else 1):
  xx=x+(X-x)*(.3 if i==0 else .7)
  dr.line((xx,y+4,xx,Y-4),fill=(203,205,198),width=3)
 if idx%3==0: dr.line((x+4,y+(Y-y)*.29,X-4,y+(Y-y)*.29),fill=(199,199,192),width=3)
def put(k,im):keys.append(k);tiles.append(im)
for j in range(8):
 im=Image.new('RGB',(N,N),(226,225,214)); drawpane(ImageDraw.Draw(im),(6,5,249,250),j);put('w'+str(j),im)
for j in range(4):
 im=Image.new('RGB',(N,N),(224,225,212));dr=ImageDraw.Draw(im)
 for k in range(4): drawpane(dr,(4+k*62,5,64+k*62,250),j+k+9)
 put('log'+str(j),im)
for j in range(4):
 im=Image.new('RGB',(N,N),(207,208,198));dr=ImageDraw.Draw(im)
 for k in range(3):drawpane(dr,(5+k*82,6,84+k*82,249),j+k+4)
 put('shop'+str(j),im)
for k,c in [('door',(73,76,72)),('gate',(82,77,74)),('vent',(76,82,82))]:
 im=Image.new('RGB',(N,N),c);dr=ImageDraw.Draw(im)
 if k=='door':
  dr.rectangle((5,5,250,250),outline=(143,145,132),width=6);dr.line((165,5,165,249),fill=(44,47,45),width=3);dr.rectangle((20,22,148,128),fill=(103,120,127),outline=(145,151,144),width=4);dr.rounded_rectangle((138,137,148,172),radius=3,fill=(185,190,181))
 elif k=='gate':
  dr.rectangle((3,4,252,252),outline=(142,132,119),width=5)
  for y in range(16,246,14): dr.line((7,y,249,y),fill=(68,66,61),width=2)
  dr.rectangle((80,91,178,117),fill=(161,164,155),outline=(48,47,44),width=4)
 else:
  for j in range(10,250,13): dr.rectangle((8,j,247,j+4),fill=(138,142,133))
 put(k,im)
# Red/sandy ceramic brick from field observation. Repeat per structural bay and storey.
for k,body,mortar in [('brick',(164,86,59),(161,121,99)),('honey',(192,144,90),(187,159,118)),('wine',(133,72,61),(146,106,94)),('whitebrick',(210,205,181),(180,181,160))]:
 im=Image.new('RGB',(N,N),mortar);dr=ImageDraw.Draw(im)
 for row in range(24):
  y=round(row*N/24)
  for col in range(-1,15):
   x=round((col+.5*(row%2))*20.3);delta=rng.randint(-6,6)
   dr.rectangle((x,y,x+19,y+9),fill=tuple(max(0,min(255,v+delta)) for v in body))
 put(k,im)
# One individual light or tinted pane per facet; this avoids multiplying a bank of four windows across every facet.
for j,color in enumerate([(137,155,163),(161,170,171),(117,138,150),(172,166,145),(135,151,154),(106,131,144)]):
 im=Image.new('RGB',(N,N),(202,204,196));dr=ImageDraw.Draw(im)
 for y in range(5,251):
  t=y/255; c=tuple(int(v*(1.09-.25*t)) for v in color)
  dr.line((5,y,250,y),fill=c)
 if j in (0,1,3):dr.rectangle((6,6,249,73),fill=tuple(min(255,v+6)for v in color))
 dr.line((5,76,250,76),fill=(191,194,188),width=4)
 if j%3!=2: dr.line((123,6,123,249),fill=(207,208,198),width=5)
 put('bay'+str(j),im)
for k,txt,bg,fg in [('kdl','KDL  АНАЛИЗЫ',(162,28,83),(250,239,236)),('sharm','Шармэль',(163,94,68),(243,177,200)),('furniture','МЕБЕЛЬ',(69,72,73),(220,221,207)),('99','99',(48,83,119),(243,243,235)),('103','103',(48,83,119),(243,243,235)),('101A','101А',(48,83,119),(243,243,235))]:
 im=Image.new('RGB',(900,180),bg);dr=ImageDraw.Draw(im);ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial '+('Italic' if k=='sharm' else 'Bold')+'.ttf',95);dr.text((450,88),txt,font=ff,anchor='mm',fill=fg);put(k,im.resize((256,256),Image.Resampling.LANCZOS))
atlas=Image.new('RGB',(2048,2048),(125,125,120)); meta={}
for n,(k,im) in enumerate(zip(keys,tiles)):
 x=n%8*N;y=n//8*N
 # border duplicates texture edges to prevent neighbor bleed in mipmaps.
 im=im.resize((244,244),Image.Resampling.LANCZOS);atlas.paste(im,(x+6,y+6));atlas.paste(im.crop((0,0,244,1)).resize((244,6)),(x+6,y));atlas.paste(im.crop((0,243,244,244)).resize((244,6)),(x+6,y+250));atlas.paste(im.crop((0,0,1,244)).resize((6,256)),(x,y));atlas.paste(im.crop((243,0,244,244)).resize((6,256)),(x+250,y));meta[k]=[n%8,n//8]
# Blender sources face the ordinary local camera; CityChunk reflects handedness on X.
# Keep the normal editable atlas, only mirror the four text tiles in Unity's exported PNG.
author=r/'sources/blender-atlas';author.mkdir(exist_ok=True);atlas.save(author/'AuroraSW_Facades.png',optimize=True)
for k in ['kdl','sharm','furniture','99','103','101A']:
 x,y=meta[k];x*=N;y*=N;atlas.paste(atlas.crop((x,y,x+N,y+N)).transpose(Image.Transpose.FLIP_LEFT_RIGHT),(x,y))
atlas.save(out/'AuroraSW_Facades.png',optimize=True); (r/'sources/tiles.json').write_text(json.dumps(meta))
