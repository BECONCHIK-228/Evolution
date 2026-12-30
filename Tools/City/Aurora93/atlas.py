from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
import numpy as np
import sys
root=Path(__file__).resolve().parents[3]; src=root/'Game/Assets/City/Buildings/Textures/QuarterEast';src=src if src.exists() else Path.home()/'Evolution-Git/Game/Assets/City/Buildings/Textures/QuarterEast'; dest=root/'Game/Assets/City/Buildings/Aurora93';dest.mkdir(parents=True,exist_ok=True)
N=256;PAD=10; W=N-2*PAD
rng=np.random.default_rng(93)
keys=['panel','brick','brick_dark','brick_light','concrete','gray','ivory','metal','glass','glass2','glass3','roof','roof_light','black','brown','yellow','dark_red','alum','step','papa','maria','flower','optika','vizus','house93','house93A','house93D','stairswin','win','win2','balcony','green','door','shop_glass']
colors={'panel':(183,177,163),'brick':(151,96,76),'brick_dark':(125,77,64),'brick_light':(178,125,94),'concrete':(153,147,138),'gray':(147,150,149),'ivory':(222,224,220),'metal':(91,100,103),'glass':(85,109,122),'glass2':(128,142,146),'glass3':(66,81,91),'roof':(68,73,74),'roof_light':(157,157,150),'black':(46,45,43),'brown':(108,77,62),'yellow':(227,166,43),'dark_red':(123,44,40),'alum':(187,188,183),'step':(130,131,129),'green':(37,103,50),'door':(76,80,74),'shop_glass':(63,86,99)}
def noise(c,amp=3):
 return Image.fromarray(np.uint8(np.clip(np.array(c)[None,None,:]+rng.normal(0,amp,(W,W,1)),0,255)),'RGB')
def tile_texture(name,c):
 f=src/name
 if f.exists():
  im=Image.open(f).convert('RGB').resize((W,W),Image.Resampling.LANCZOS)
  # Mean-colour matching preserves the existing physical texture rather than flat blocks.
  a=np.asarray(im).astype(float); m=a.mean((0,1)); a=np.clip(a*.74+(np.array(c)-m*.74),0,255)
  return Image.fromarray(a.astype('uint8'),'RGB')
 return noise(c,4)
def sign(bg,fg,lines,target=(W,W),wide=False):
 aspect=2.3 if 'ШАХТЁРОВ' in lines else 7.0 if len(lines)==1 else 4.5
 width,height=(target[0]*2,target[1]*2) if wide else (int(180*aspect),180)
 im=Image.new('RGB',(width,height),bg); d=ImageDraw.Draw(im);y=5
 for t in lines:
  h=(height-10)/len(lines); size=int(h*.83)
  while size>9:
   f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size)
   if d.textlength(t,font=f)<width-18:break
   size-=1
  if t.startswith('☀ '):
   t=t[2:]; span=d.textlength(t,font=f);cx=max(h*.55,(width-span)/2-h*.40);cy=y+h*.50; rr=h*.23;d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=fg)
   for j in range(12):
    a=j*6.2831853/12; d.line((cx+np.cos(a)*rr*1.1,cy+np.sin(a)*rr*1.1,cx+np.cos(a)*rr*1.62,cy+np.sin(a)*rr*1.62),fill=fg,width=max(2,int(h*.035)))
   d.text((width/2+h*.16,y+h/2),t,font=f,fill=fg,anchor='mm')
  else:d.text((width/2,y+h/2),t,font=f,fill=fg,anchor='mm')
  y+=h
 return im.resize(target,Image.Resampling.LANCZOS)
def window(k):
 im=noise((66,83,91) if k!='win2' else (101,122,128),2);d=ImageDraw.Draw(im)
 d.rectangle((0,0,W-1,W-1),outline=(225,223,213),width=10)
 d.rectangle((W*.46,0,W*.49,W),fill=(215,217,213));d.rectangle((0,W*.42,W,W*.47),fill=(215,217,213))
 if k=='balcony':d.rectangle((0,W*.72,W,W),fill=(208,209,204));d.rectangle((0,W*.70,W,W*.73),fill=(171,174,172))
 if k=='stairswin':d.rectangle((0,W*.48,W,W*.53),fill=(215,217,213))
 return im
signs={'papa':((28,93,42),(247,246,224),['PAPA JOHNS']), 'maria':((52,50,45),(245,199,46),['☀ Мария-Ра']), 'flower':((146,28,92),(255,241,245),['РАЙСКАЯ','КЛУМБА']), 'optika':((225,222,218),(179,44,39),['ОПТИКА']), 'vizus':((41,77,132),(248,248,241),['СЕТЬ САЛОНОВ']), 'house93':((38,83,137),(255,255,255),['ШАХТЁРОВ','93']), 'house93A':((38,83,137),(255,255,255),['ШАХТЁРОВ','93А']), 'house93D':((38,83,137),(255,255,255),['ШАХТЁРОВ','93Д'])}
atlas=Image.new('RGB',(2048,2048),(100,100,100))
for i,k in enumerate(keys):
 if k in signs: im=sign(*signs[k])
 elif k in ('win','win2','stairswin','balcony'):im=window(k)
 elif k in ('brick','brick_dark','brick_light'):im=tile_texture('QE_brick_red.png',colors[k])
 elif k in ('panel','concrete','step','gray'):im=tile_texture('QE_concrete.png',colors[k]);
 elif k in ('roof','roof_light'):im=tile_texture('QE_roof.png',colors[k]);
 else:im=noise(colors[k],1.6)
 a=np.asarray(im); framed=Image.fromarray(np.pad(a,((PAD,PAD),(PAD,PAD),(0,0)),mode='edge'))
 atlas.paste(framed,((i%8)*N,(i//8)*N))
# Dedicated wide sign rectangles use all free rows in the same 2K atlas.
rects={'maria':(0,1280,1024,256),'flower':(1024,1280,1024,256),'papa':(0,1536,1024,256),'optika':(1024,1536,1024,256),'vizus':(0,1792,1024,128),'house93':(1024,1792,256,256),'house93A':(1280,1792,256,256),'house93D':(1536,1792,256,256)}
for k,(x,y,w,h) in rects.items():
 im=sign(*signs[k],target=(w-2*PAD,h-2*PAD),wide=True);a=np.asarray(im);atlas.paste(Image.fromarray(np.pad(a,((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')),(x,y))
atlas.save(dest/'Aurora93_Atlas.png',optimize=True)
