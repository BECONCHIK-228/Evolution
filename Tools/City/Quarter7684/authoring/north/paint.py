"""Generate original facade maps in metres, not cropped third-party panoramas."""
from layout import *
from PIL import Image,ImageDraw,ImageFont,ImageChops
import random,math
try:import numpy as np
except ImportError:np=None
import os
FONT=os.environ.get('Q7684_FONT','/System/Library/Fonts/Supplemental/Arial Bold.ttf')
def jitter(col,n):return tuple(max(0,min(255,round(t+n))) for t in col)
def addr(im,x,y,txt,size,c):
 d=ImageDraw.Draw(im);f=ImageFont.truetype(FONT,size);d.text((x,y),txt,font=f,fill=c,anchor='lm')
import os
for k in SPECS:
 if os.environ.get('Q7684_REBUILD') and k!=os.environ['Q7684_REBUILD']:continue
 raw,edges=house(k);rng=random.Random(int(raw['osmWay']))
 im=Image.new('RGB',(2048,2048),(145,144,133));d=ImageDraw.Draw(im)
 for e in edges:
  x0,y0,x1,y1=e['atlas'];sx=(x1-x0)/e['L'];sy=(y1-y0)/29.5
  def xy(s,h):return round(x0+s*sx),round(y1-h*sy)
  def box(a,b,c,f,color):
   x,y=xy(a,f);X,Y=xy(b,c);d.rectangle((x,y,X,Y),fill=color)
  def line(s,h,S,H,color,w=1):d.line([xy(s,h),xy(S,H)],fill=color,width=w)
  for j,(u,v,c) in enumerate(e['bays']):
   for fl in range(10):
    bottom=.55+fl*2.85;top=bottom+2.85
    if c=='end':
     if k=='82А':
      box(u,v,bottom,top,COLOURS['brown'] if fl<3 else COLOURS['offwhite']); 
      if fl>=3:box(u,u+(v-u)*.60,bottom,top,jitter(COLOURS['salmon'],rng.randint(-3,3)))
     else:
      box(u,v,bottom,top,jitter(COLOURS['rust'] if fl<4 else COLOURS['offwhite'],rng.randint(-3,3)))
      if fl in (2,3):box(u,v,bottom,bottom+.44,COLOURS['cream'])
    else:
     if k=='80':
      col='rust' if fl<2 and j%5!=3 else ('offwhite' if j%5!=3 else 'cream');col='rust' if fl==9 and e['axis']==0 and j%3!=0 else col
     elif k=='82':
      col='cream' if c=='loggia' else ('rust' if fl<4 else 'offwhite')
     else:
      col=('salmon' if c=='loggia' else 'offwhite') if fl>=3 else ('salmon' if c=='loggia' else 'brown')
     box(u,v,bottom,top,jitter(COLOURS[col],rng.randint(-4,4)))
     if k=='82' and fl in (2,3) and c!='loggia':box(u,v,bottom,bottom+.5,COLOURS['cream'])
    line(u,bottom,v,bottom,(137,132,120),1)
    if c=='end':
     for m in [e['L']/3,2*e['L']/3]:line(m,bottom,m,top,(143,137,124))
    else:line(u,bottom,u,top,(136,132,118))
   box(u,v,29.03,29.5,jitter(COLOURS['cream' if k=='82' else 'offwhite'],rng.randint(-3,3)))
   box(u,v,0,.55,COLOURS['base'])
  for jj in range(math.ceil(e['L']/.9)):
   s=jj*.9;line(s,.03,s,.54,(108,110,107))
   if jj%5==1:box(s,s+.23,.24,.33,(84,87,84))
  if k=='80' and e['axis']==2:
   # The avenue-facing elevation stands on an inset dark foundation, with a bright pier at each loggia division.
   box(0,e['L'],0,.91,(38,43,43));box(0,e['L'],.05,.16,(62,67,65));box(0,e['L'],.82,.91,(43,47,45))
   for la,lb,typ in e['bays']:
    if la>.01:box(la-.12,la+.12,.01,.90,(153,157,150))
  if k=='82А' and e['i']==3:
   # Painted address about one third across the southern blind gable above brown lower section.
   x,y=xy(e['L']*.26,9.97);addr(im,x,y,'82А',max(12,round(sy*.95)),(47,44,41))
  for t,(a,b,c,h,dep,p,kind,fl,j) in enumerate(e['windows']):
   # Painted mullions and window variants also stay in low LOD.
   box(a-.05,b+.05,c-.047,h+.04,(104,105,98));box(a,b,c,h,(218,216,205))
   ll=a+.065;rr=b-.065;bb=c+.067;tt=h-.065;pw=(rr-ll)/p
   age=rng.randrange(12);idx=rng.randrange(5);warm=age in (1,4,8);sky=(101,121,133) if not warm else (132,131,122); shade=rng.randrange(-17,22)
   for pi in range(p):
    u=ll+pw*pi+.016;v=u+pw-.035;rest=rng.randrange(-11,9)
    col=jitter(sky,rest+shade);box(u,v,bb,tt,col)
    var=(pi+age)%8
    if var in (0,1,3):
     # vertical curtain pleats behind glazing
     amt=rng.choice([.28,.43,.70,.9]); curtain=jitter(((184,178,160),(175,164,151),(172,179,174),(148,132,131),(155,160,169))[idx],rest)
     box(u,u+(v-u)*amt,bb,tt,curtain)
     for g in range(1,8):
      s=u+(v-u)*amt*g/8;line(s,bb,s,tt,jitter(curtain,-9 if g%2 else 4))
    elif var==5:
     for z in range(1,13):
      y=bb+(tt-bb)*z/13;line(u,y,v,y,jitter(col,13))
    elif var==7 and kind=='loggia':
     box(u,u+.16*(v-u),bb,tt,(68,73,71))
    line(u,tt,v,tt,jitter(col,-15))
    if kind=='loggia' and age%3==0:line(u,bb+.20,v,bb+.20,(155,157,150))
   line(a,c-.04,b,c-.04,(132,128,118));line(a,h+.025,b,h+.025,(215,210,191))
  for dd in e['doors']:
   s,z,kind=dd['s'],dd['z'],dd['kind'];box(s-.58,s+.58,z,z+2.12,(102,107,101));box(s-.42,s+.42,z+.05,z+1.93,(76,82,74));box(s-.34,s+.34,z+1.05,z+1.81,(116,127,124))
  # duplicate a few edge texels into padding to prevent atlas bleed (also used on simplified LOD).
  crop=im.crop((x0,y0,x1,y1));im.paste(crop.crop((0,0,1,crop.height)).resize((5,crop.height)),(x0-5,y0));im.paste(crop.crop((crop.width-1,0,crop.width,crop.height)).resize((5,crop.height)),(x1,y0));im.paste(crop.crop((0,0,crop.width,1)).resize((crop.width,5)),(x0,y0-5));im.paste(crop.crop((0,crop.height-1,crop.width,crop.height)).resize((crop.width,5)),(x0,y1))
 # Material/fixture swatches, drawn in unoccupied UV area; repeated base textures for flat roof and fittings.
 for i,(name,col) in enumerate(COLOURS.items()):
  x=814+(i%8)*136;y=1360+(i//8)*96;d.rectangle((x,y,x+114,y+75),fill=col)
 # Correct fascia typography for the documented single business. Independent vector-like redraw.
 if k=='82':
  x,y,X,Y=816,1680,2032,1842;d.rectangle((x,y,X,Y),fill=(43,43,43))
  f=ImageFont.truetype(FONT,112);d.text((x+122,y+77),'по  KRASÔTE',anchor='lm',font=f,fill=(238,236,227),stroke_width=0)
  d.ellipse((x+43,y+23,x+62,y+42),fill=(190,105,98));d.line([(x+51,y+47),(x+50,y+94),(x+33,y+133)],fill=(190,105,98),width=10);d.line([(x+50,y+90),(x+64,y+129)],fill=(190,105,98),width=8);d.line([(x+50,y+56),(x+27,y+71),(x+32,y+37)],fill=(190,105,98),width=7);d.line([(x+51,y+56),(x+73,y+49),(x+65,y+29)],fill=(190,105,98),width=7)
  # Independent service board on wall; original small service names below resolution remain non-semantic lines.
  x,y,X,Y=816,1848,1640,2024;d.rectangle((x,y,X,Y),fill=(43,42,39))
  d.text((x+44,y+25),'по  KRASÔTE',font=ImageFont.truetype(FONT,24),anchor='lm',fill=(222,217,201))
  for j,w in enumerate([.79,.65,.82,.52,.71,.64,.85,.58]):
   yp=y+49+j*14;d.rounded_rectangle((x+36,yp,x+30+int(710*w),yp+2),radius=1,fill=(186,184,177))
  # Tall physical post has its own vertical text patch; second face receives the same artwork.
  x,y=1944,1350;d.rectangle((x,y,2023,1667),fill=(48,47,45))
  for i,t in enumerate('ПАРИКМАХЕРСКАЯ'):
   d.text((1984,1354+i*21),t,font=ImageFont.truetype(FONT,21),fill=(236,235,228),anchor='mt')
 if np is not None:
  A=np.asarray(im).astype(np.int16);R=np.random.default_rng(int(raw['osmWay']));grain=R.normal(0,1.35,(2048,2048,1));A=np.clip(A+grain,0,255).astype('uint8');im=Image.fromarray(A)
 im.save(ROOT/'textures'/(label(k)+'_Facade.png'),optimize=True)
 print(k,'atlas',im.size,flush=True)
