from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import random,json
D=Path(__file__).resolve().parents[1]
P={'chalk':'#e5e1d2','linen':'#d3c9b0','cream':'#decda1','butter':'#e3cf90','sand':'#c6af8a','wheat':'#d8bd8f','clay':'#bc8270','salmon':'#cf8c7c','terracotta':'#b96547','coral':'#b85744','brown':'#82695a','umber':'#6c6259','graphite':'#535859','stone':'#98998f','concrete':'#b5b4aa','lemon':'#e5d79d','zinc':'#929997','membrane':'#676e71','base':'#777875','joint':'#8c8d86','enamel':'#ebe9df','poolblue':'#4089ac','schoolbrick':'#c4ab90','steel':'#515d62','passage':'#6a716f','entryrust':'#a85343','fascia':'#857767','rooflight':'#b0b3ad','tanbrick':'#ba9b7c','brickred':'#b47866','ash':'#b5b4a8','pink':'#c48787','window1':'#5f7580','window2':'#718590','window3':'#536b75','window4':'#687980','window5':'#829398','loggia1':'#7d939a','loggia2':'#819299','loggia3':'#627b86','loggia4':'#78909a','ribbon':'#598195','door':'#596366','double':'#59676b','shop':'#6a8389','vent':'#707573','digits19a':'#c58069','number19a':'#cb826a'}
P.update({'alisasign':'#d86130','schoolname':'#e2e4dc'})
N=128;A=Image.new('RGB',(N*8,N*8),'#aaaaaa')
for idx,(name,cl) in enumerate(P.items()):
 rng=random.Random(926+idx); col=tuple(bytes.fromhex(cl[1:]));im=Image.new('RGB',(N,N));px=im.load()
 for y in range(N):
  for x in range(N):
   j=int(rng.gauss(0,1.5 if name not in ('membrane','base','schoolbrick') else 2.4));px[x,y]=tuple(max(0,min(255,i+j)) for i in col)
 d=ImageDraw.Draw(im)
 if name in ('schoolbrick','tanbrick','brickred'):
  for y in range(0,N,10):
   d.line((0,y,N,y),fill=tuple(int(c*.83)for c in col));dx=10 if y//10%2 else 0
   for x in range(-10+dx,N,20):d.line((x,y,x,y+9),fill=tuple(int(c*.83)for c in col))
 elif name.startswith(('window','loggia')) or name in ('ribbon','shop'):
  balcony=name.startswith('loggia'); nn=4 if balcony or name in ('shop','ribbon') else (3 if name in ('window3','window5') else 2);fr=(201,205,198) if name!='ribbon' else (194,207,208);dark=(75,84,86);d.rectangle((1,1,126,126),fill=dark)
  for n in range(nn):
   xa=round(4+n*120/nn);xb=round(4+(n+1)*120/nn)-1;t=rng.uniform(-.13,.14)
   for y in range(4,123):
    mod=1.09-y/520+t+(.10 if y<54 else -.03);c=tuple(max(0,min(255,int(v*mod)))for v in col);d.line((xa,y,xb,y),fill=c)
   if (idx+n)%4==0:
    d.rectangle((xa,4,xa+max(2,(xb-xa)//5),119),fill=(156,159,151))
    for yy in range(9,115,5):d.line((xa,yy,xa+max(2,(xb-xa)//5),yy),fill=(144,151,145))
   d.line((xa-1,4,xa-1,123),fill=fr,width=3)
  d.rectangle((2,2,125,125),outline=fr,width=4)
  if balcony or name in ('shop','ribbon'):d.line((3,76 if balcony else 38,124,76 if balcony else 38),fill=fr,width=3)
  elif idx%2:d.line((68,38,124,38),fill=fr,width=3)
 elif name in ('door','double'):
  d.rectangle((5,2,122,126),outline=(166,172,166),width=5);d.rectangle((16,14,106,65),fill=(102,126,132),outline=(146,155,153),width=3)
  if name=='double':d.line((63,4,63,124),fill=(150,155,150),width=3)
  d.rectangle((100,73,103,87),fill=(201,203,194))
 elif name in ('alisasign','schoolname'):
  from PIL import ImageFont
  sign=Image.new('RGB',(480,80),col);ds=ImageDraw.Draw(sign);fontfile='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
  if name=='alisasign':
   font=ImageFont.truetype(fontfile,57);ds.text((248,40),'АЛИСА',anchor='mm',font=font,fill='#fff3c9');ds.ellipse((26,31,53,49),fill='#fff3c9')
   for f,g in [(24,27),(31,20),(41,19),(52,24)]:ds.ellipse((f,g,f+7,g+8),fill='#fff3c9')
  else:
   font=ImageFont.truetype(fontfile,29);ds.text((242,42),'ШКОЛА №36',anchor='mm',font=font,fill='#423e44')
  im=sign.resize((128,128),Image.Resampling.LANCZOS)
 elif name=='vent':
  for y in range(8,124,8):d.line((7,y,119,y),fill=(57,65,66),width=4)
 elif name=='number19a':
  from PIL import ImageFont
  try:font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',48)
  except:font=ImageFont.load_default()
  d.text((64,64),'19А',anchor='mm',font=font,fill=(57,51,45))
 # 4px duplicated border surrounding interior; UV stays within 5.5..122.5
 inner=im.resize((120,120),Image.Resampling.LANCZOS); tile=Image.new('RGB',(128,128))
 tile.paste(inner,(4,4));tile.paste(inner.crop((0,0,1,120)).resize((4,120)),(0,4));tile.paste(inner.crop((119,0,120,120)).resize((4,120)),(124,4));tile.paste(tile.crop((0,4,128,5)).resize((128,4)),(0,0));tile.paste(tile.crop((0,123,128,124)).resize((128,4)),(0,124));A.paste(tile,((idx%8)*N,(idx//8)*N))
A.save(D/'textures/SBor_Facades.png',optimize=True);(D/'sources/palette.json').write_text(json.dumps(list(P)))
