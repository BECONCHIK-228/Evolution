"""Generate original near-window reflections/interior silhouettes. NO external photos used."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,math,random
from pathlib import Path
w=192;h=224;out=Image.new('RGB',(w*4,h*4))
for j in range(16):
 r=random.Random(7403+79*j);rng=np.random.default_rng(744+j);Y,X=np.mgrid[0:h,0:w];x=X/w;y=Y/h
 # Cool skylight against warmer masonry, uncertain details deliberately indistinct behind glass.
 tint=np.array([(129,149,160),(114,139,145),(135,142,146),(106,127,139),(137,140,132),(125,140,142)])[j%6]
 tnoise=Image.fromarray(rng.integers(10,246,(6,7),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(6))
 v=13*(1-y)+np.asarray(tnoise)*.075-10
 arr=np.clip(tint+v[...,None],0,255).astype('uint8');im=Image.fromarray(arr);bg=Image.new('RGBA',(w,h));dr=ImageDraw.Draw(bg)
 mode=j%5
 if mode in (0,1,3):
  yt=r.randrange(54,130);step=r.randrange(30,75)
  for ix in range(-10,w+40,step):
   ht=r.randrange(7,42);dr.rectangle((ix,yt-ht,ix+step-2,yt+75),fill=(83,86,80,40))
   for k in range(3):
    for iy in range(yt-ht+3,yt+60,14):dr.rectangle((ix+k*step/3+3,iy,ix+k*step/3+9,iy+7),fill=(60,78,83,56))
  # Hazy, non-site-specific reflected tree line. No billboards or depicted individuals.
  for q in range(14):
   a=r.randrange(-14,w);b=r.randrange(130,192);rr=r.randrange(12,40);dr.ellipse((a-rr,b-rr/2,a+rr,b+rr),fill=(68,85,83,48))
 else:
  dr.polygon([(0,h*.20),(w*.44,0),(w*.46,h),(0,h)],fill=(91,92,88,57))
  dr.rectangle((w*.6,26,w*.89,h*.88),fill=(75,84,86,47))
 if j in (2,4,5,7,9,10,12,14): # A portion of flats has a soft vertical curtain, rather than one flat mirror per house.
  width=r.randrange(w//4,w*4//5);start=-7 if j%2 else w-width
  z=r.randrange(6,23);b=h-r.randrange(15,35)
  dr.rectangle((start,z,start+width,b),fill=(190,181,160,119))
  for xx in range(start,start+width,7):dr.line((xx,z,xx+2,b),fill=(112,113,105,66),width=2)
 if j in (3,8):
  for yy in range(6,r.randrange(70,170),8):dr.line((0,yy,w,yy+1),fill=(176,179,164,92),width=3)
 if j in (0,1,4,11):dr.rectangle((6,h-25,w-9,h-17),fill=(153,153,140,90))
 fg=Image.alpha_composite(im.convert('RGBA'),bg.filter(ImageFilter.GaussianBlur(.78))).convert('RGB');pix=np.asarray(fg).astype(float);edge=np.minimum(X,w-1-X)
 # contact shade below jambs and subtle sheen
 pix+=(-9*np.exp(-edge/5)-9*np.exp(-Y/6)+2*np.sin(x*5+y*3))[...,None];pix+=rng.normal(0,.88,(h,w,1))
 out.paste(Image.fromarray(np.clip(pix,0,255).astype('uint8')),(j%4*w,j//4*h))
out.save(Path(__file__).parent.parent/'models/textures/Yunost_Glass.png',optimize=True)
