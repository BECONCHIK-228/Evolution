"""Original hand-authored material atlas. Project tools middle12 provides window textures, deterministic source not actual photo textures."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,random,math
R=Path(__file__).parent.parent;S=R/'sources';O=R/'models';root=Path.home()/'Evolution-Git'; A='AuroraSE_Facades';P=root/'Tools/City/Microdistrict1213/middle/source/atlas.py';base=P.read_text().split("for k,txt,bg,fg in [('dent'")[0].replace('r=Path(__file__).resolve().parents[1]','r=R');exec(base)
for k,c,br in [('redbrick',(165,77,52),True),('beigebrick',(208,188,153),True),('ochreclad',(178,148,63),False),('nightblue',(35,83,147),False),('lead',(139,150,152),False)]:
 im=Image.new('RGB',(N,N),c);dr=ImageDraw.Draw(im)
 if br:
  for y in range(-10,N,8):
   dr.line((0,y,N,y),fill=tuple(int(a*.88) for a in c));off=9 if (y//8)%2 else 0
   for x in range(-18+off,N,18):dr.line((x,y,x,y+7),fill=tuple(round(a*.91) for a in c));
 else:
  for x in range(0,N,10 if k=='nightblue' else 64):dr.line((x,0,x,N),fill=tuple(int(a*.87) for a in c));dr.line((x+1,0,x+1,N),fill=tuple(min(255,round(a*1.1)) for a in c))
 put(k,im)
brands={'tc':('СЕМЕЙНЫЙ     7Я     ТОРГОВЫЙ',(174,148,79),(32,76,122)),'fix':('FIX price',(92,177,49),(246,247,246)),'kb':('Красное&Белое',(238,235,222),(173,37,44)),'med':('Здоровье  |  ИНВИТРО',(229,233,229),(38,126,133)),'farm':('СЕЛЬСКИЙ ЦЕНТР',(66,108,58),(248,224,107)),'magn':('МАГНИТ',(177,41,43),(255,255,255)),'oz':('OZON',(22,78,180),(245,245,245))}
for j in range(4):
 im=Image.new('RGB',(N,N));d=ImageDraw.Draw(im);c=[(132,157,166),(120,142,152),(148,165,164),(117,139,145)][j];
 for y in range(N):
  fac=1.06-y/N*.22;d.line((0,y,N,y),fill=tuple(round(q*fac) for q in c))
 d.line((2,0,2,255),fill=(191,198,193),width=3);d.line((252,0,252,255),fill=(100,113,117),width=2);put('pane'+str(j),im)
brands.update({'tc7':('7Я',(173,148,74),(21,68,124)),'tcL':('СЕМЕЙНЫЙ',(173,148,74),(26,60,104)),'tcR':('ТОРГОВЫЙ',(173,148,74),(26,60,104)),'tcc':('ЦЕНТР',(169,139,65),(26,60,104))});
for k,(t,bg,fg) in brands.items():
 im=Image.new('RGB',(1024,180),bg);d=ImageDraw.Draw(im);ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',151 if k in ('tc7','tcR','tcL','tcc','med','fix','kb','farm','magn') else 95)
 while d.textlength(t,font=ff)>975:ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',ff.size-2)
 d.text((512,86),t,font=ff,anchor='mm',fill=fg)
 if k in ('tc7','tcL','tcR','tcc'):
  tw=d.textlength(t,font=ff);im=im.crop((max(0,int(512-tw/2-8)),3,min(1024,int(512+tw/2+8)),176))
 put(k,im.resize((256,256),Image.Resampling.LANCZOS))
atlas=Image.new('RGB',(2048,2048));meta={}
for n,(k,im) in enumerate(zip(keys,tiles)):
 x=n%8*256;y=n//8*256;atlas.paste(im,(x,y));meta[k]=[n%8,n//8]
(S/'blender-atlas').mkdir(exist_ok=True);atlas.save(S/'blender-atlas'/(A+'.png'));(S/'tiles.json').write_text(json.dumps(meta))
for k in brands:
 x,y=[i*256 for i in meta[k]];atlas.paste(atlas.crop((x,y,x+256,y+256)).transpose(Image.Transpose.FLIP_LEFT_RIGHT),(x,y))
atlas.save(O/(A+'.png'),optimize=True)
