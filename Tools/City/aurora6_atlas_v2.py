"""Texture-only refinement of the 4K Aurora6 atlas, exact same UV rectangles.
All untouched pixels remain unchanged; does not modify the source atlas by default.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,math,sys
r=Path(__file__).resolve().parents[2]; src=Path(sys.argv[1]) if len(sys.argv)>1 else r/'Game/Assets/City/Buildings/Aurora6/Aurora6Atlas.png'; out=Path(sys.argv[2]) if len(sys.argv)>2 else r/'texture-v2/Aurora6Atlas.png';out.parent.mkdir(exist_ok=True,parents=True)
A=Image.open(src).convert('RGB'); original=np.array(A); rng=np.random.default_rng(6062);fontroot=Path('/System/Library/Fonts/Supplemental')
font=lambda s,f='Arial Bold.ttf':ImageFont.truetype(str(fontroot/f),s)
# Realistic muted reflective glass. Soft gradients/silhouettes, never diagonal cartoon streaks.
for key,base in [(9,(58,71,73)),(10,(91,111,118)),(11,(83,99,106)),(44,(80,96,98)),(47,(95,113,115))]:
 x=np.linspace(0,1,512)[None,:];y=np.linspace(0,1,512)[:,None]
 fine=rng.normal(0,.65,(512,512));n=np.asarray(Image.fromarray(np.uint8(np.clip(rng.normal(128,18,(9,9)),0,255))).resize((512,512),Image.Resampling.BICUBIC),float)-128
 # Sky brighter toward top, darker low, extremely subtle irregular cloud and foliage.
 sky=(.48-y)*14 + np.sin(x*math.pi*1.1+key)*2.1 + n*.10+fine
 # Lower third picks up blurred softly varied green-grey reflection; no literal horizons/lines.
 low=np.clip((y-.55)*2.3,0,1); haze=np.sin(x*math.pi*2.7+key)*low*1.8
 t=np.array(base)[None,None,:]+sky[:,:,None]+haze[:,:,None]*np.array([.8,1.3,.7]);t+=low[:,:,None]*np.array([-2.3,1.4,-3.0]);im=Image.fromarray(np.uint8(np.clip(t,0,255)))
 A.paste(im,(key%8*512,key//8*512))
rects={48:(0,3072,2048,512),49:(2048,3072,1024,512),50:(3072,3072,1024,512),51:(0,3584,2048,512),52:(2048,3584,1024,512),53:(3072,3584,512,512),54:(3584,3584,512,512)}
def sign(k,logical,bg):
 im=Image.new('RGB',logical,bg);return im,ImageDraw.Draw(im)
def fit(d,xy,s,maxw,sz,color,f='Arial Bold.ttf'):
 while sz>10 and d.textlength(s,font=font(sz,f))>maxw:sz-=1
 d.text(xy,s,font=font(sz,f),fill=color)
def logo(d,x,y,w):
 d.ellipse((x,y,x+w,y+w),fill=(43,128,63))
 # white flying arrow of the actual CDEK brand mark, over green medallion
 d.polygon([(x+.08*w,y+.24*w),(x+.93*w,y+.31*w),(x+.39*w,y+.51*w),(x+.26*w,y+.71*w),(x+.20*w,y+.43*w)],fill=(245,249,242))
 d.polygon([(x+.22*w,y+.78*w),(x+.39*w,y+.52*w),(x+.93*w,y+.32*w),(x+.46*w,y+.70*w)],fill=(213,231,210))
def word(d,x,y,w,h):
 # Actual brand glyphs: slanted dark sans C,D,K and the three detached E strokes.
 ink=(38,43,43);f='Arial Bold Italic.ttf';sz=round(h*1.20);fnt=font(sz,f)
 d.text((x,y),'CD',font=fnt,fill=ink,stroke_width=1);cw=d.textlength('CD',font=fnt);x0=x+cw+.03*w
 ew=w*.205;hh=h*.19; top=y+h*.36
 for j in range(3):
  yy=top+j*h*.28; length=ew if j!=1 else ew*.83
  d.polygon([(x0+hh*.24,yy),(x0+length+hh*.24,yy),(x0+length,yy+hh),(x0,yy+hh)],fill=ink)
 d.text((x0+ew+.023*w,y),'K',font=fnt,fill=ink,stroke_width=1)
def finish(k,im):
 x,y,w,h=rects[k];A.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
# Main sign aspect ratio 4.36/.73m. Preserve correct character proportions after UV stretch.
im,d=sign(48,(2048,343),(239,240,234));logo(d,72,48,210);word(d,320,18,690,197)
fit(d,(1070,35),'логистические',905,105,(41,117,82),'Arial Italic.ttf');fit(d,(1070,151),'решения',905,105,(41,117,82),'Arial Italic.ttf')
for j,col in enumerate([(212,220,85),(129,176,68),(28,134,79)]):d.rectangle((0,299+j*12,2047,310+j*12),fill=col)
finish(48,im)
# Left tall CDEK vinyl in exact green style, readable proportions.
im,d=sign(49,(512,1234),(38,130,77));d.rectangle((0,0,511,354),fill=(243,242,235));logo(d,35,81,104);word(d,153,67,290,110)
for j,col in enumerate([(216,227,75),(131,179,62),(42,122,52)]):d.rectangle((0,315+j*14,511,329+j*14),fill=col)
lines=['Экспресс-доставка','документов','и грузов','по России и миру','','Доставка','для компаний','дистанционной','торговли']
for j,s in enumerate(lines):fit(d,(44,403+j*77),s,425,42,(249,249,238),'Arial Bold.ttf')
finish(49,im)
im,d=sign(50,(1024,330),(239,240,233));logo(d,45,43,78);word(d,147,24,280,88);d.rectangle((0,186,1023,329),fill=(37,136,77));fit(d,(51,212),'УДОБНЫЕ ТАРИФЫ',920,62,(242,245,236));finish(50,im)
# The red/white logo actually spans a very wide shallow sign.
im,d=sign(51,(2048,198),(158,161,160));ff=font(145,'Georgia Bold.ttf');w0=d.textlength('Красное',font=ff);w1=d.textlength('&Белое',font=ff);left=(2048-w0-w1-10)/2;d.text((left,23),'Красное',font=ff,fill=(189,24,26));d.text((left+w0+10,23),'&Белое',font=ff,fill=(245,243,235));finish(51,im)
im,d=sign(52,(512,512),(221,222,215));d.ellipse((37,37,475,475),fill=(191,28,28));d.ellipse((54,54,458,458),outline=(252,245,232),width=10);fit(d,(86,166),'К&Б',345,142,(248,243,232),'Georgia Bold.ttf');finish(52,im)
im,d=sign(54,(512,256),(49,54,49));fit(d,(34,58),'9–22',444,128,(241,243,238));finish(54,im)
A.save(out,compress_level=7)
changed=np.any(original!=np.array(A),axis=2);allowed=np.zeros((4096,4096),dtype=bool)
for key in [9,10,11,44,47]:x=key%8*512;y=key//8*512;allowed[y:y+512,x:x+512]=True
for key in [48,49,50,51,52,54]:x,y,w,h=rects[key];allowed[y:y+h,x:x+w]=True
assert not np.any(changed & ~allowed)
print('AURORA6_TEXTURE_V2_PASS',int(changed.sum()),'changed pixels only in 5 glass tiles + 6 sign regions; exact texture dimensions',A.size)
