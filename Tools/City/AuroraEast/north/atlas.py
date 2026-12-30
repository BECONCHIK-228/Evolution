"""One original shared exterior atlas. No third-party photos embedded. Regenerate with Pillow."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,random,json
r=Path(__file__).resolve().parents[1]; S=256; N=8; im=Image.new('RGB',(N*S,N*S)); indexes={};rnd=random.Random(3842)
colors={'cream':(217,207,181),'sand':(214,191,153),'rust':(164,93,69),'clay':(223,156,111),'red':(121,71,68),'pale':(221,220,210),'grey':(153,154,144),'plinth':(96,101,99),'socle':(64,67,65),'roof':(90,88,82),'cap':(180,181,173),'concrete':(156,150,137),'entry':(189,177,150),'soil':(85,71,55),'brick':(145,91,69),'buff':(216,189,145),'shadow':(58,61,61),'rail':(131,137,135),'olive':(149,157,117),'amber':(167,85,54),'rose':(148,68,71),'ivory':(241,238,222)}
def tile(k,c,mode='s'):
 n=len(indexes);indexes[k]=n;tm=Image.new('RGB',(S,S)); px=tm.load()
 for y in range(S):
  for x in range(S):
   factor=(rng:=rnd.gauss(0,1.5))+(1.6*math.sin(2*math.pi*x/S)*math.sin(4*math.pi*y/S))
   if mode=='brick':factor+=-17 if y%23<2 or ((x+(y//23%2)*30)%57<2) else 0
   if mode=='ribs':factor+=-12 if x%10<2 else 1
   px[x,y]=tuple(max(0,min(255,round(v+factor))) for v in c)
 return tm
def place(k,tm):
 n=indexes[k];im.paste(tm,(n%8*S,n//8*S))
for k,c in colors.items(): place(k,tile(k,c,'brick' if k=='brick' else 'ribs' if k in ('entry','plinth','socle')else 's'))
for panes in (1,2,3,4,5,6):
 for v in range(4):
  k='w%d_%d'%(panes,v);tm=tile(k,(85,102,110));d=ImageDraw.Draw(tm);d.rectangle((2,2,S-3,S-3),fill=(59,69,72));fw=3 if panes<=2 else 2
  for j in range(panes):
   l=6+(S-12)*j/panes;rgt=6+(S-12)*(j+1)/panes; f=(j+v*3)%7; co=[(82,103,116),(94,113,120),(110,121,123),(120,131,129),(89,104,109),(101,121,134),(114,123,128)][f];d.rectangle((l,7,rgt-1,S-8),fill=co)
   for yy in range(10,S-10,2):
    fr=(S-yy)/S*11-6; c=tuple(int(max(0,min(255,a+fr)))for a in co);d.line((l+1,yy,rgt-2,yy),fill=c,width=2)
   if (v+j)%5==1:d.rectangle((l+2,9,l+(rgt-l)*.31,S-10),fill=(150,153,145))
   if v==2 and j%2==0:d.rectangle((l+2,8,rgt-2,int(S*.37)),fill=(139,148,146))
   if v==3 and j==0:d.polygon([(l+2,S*.6),(rgt-4,S*.39),(rgt-4,S*.75),(l+2,S*.9)],fill=(149,158,153))
   if j>0:d.rectangle((int(l-fw*.5),5,int(l+fw*.55),S-6),fill=(209,213,205))
  d.rectangle((3,4,S-4,S-5),outline=(219,222,213),width=fw);d.line((4,S-5,S-5,S-5),fill=(167,172,166),width=2)
  if panes>2 and v in (1,3):d.line((4,int(S*.32),S-5,int(S*.32)),width=2,fill=(196,201,194))
  place(k,tm)
for v in range(3):
 k='door'+str(v);tm=tile(k,(83+v*4,84+v*5,77+v*4));d=ImageDraw.Draw(tm);d.rectangle((5,4,S-5,S-3),outline=(65,67,64),width=6); d.rectangle((11,10,S*.28,S-12),fill=(132,150,149),outline=(186,185,173),width=4);d.rectangle((S*.35,12,S*.93,S-13),outline=(126,131,124),width=3);d.rectangle((S*.78,S*.52,S*.80,S*.68),fill=(215,211,196));place(k,tm)
k='82A_label';tm=tile(k,colors['sand']);d=ImageDraw.Draw(tm)
try: f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',72)
except: f=ImageFont.load_default(size=60)
d.text((S/2,S/2),'82А',font=f,fill=(66,65,58),anchor='mm');place(k,tm)
# Additional palette for the public preschool, appended so existing UV references stay stable.
for k,c in {'schoolGreen':(100,142,102),'schoolYellow':(215,166,63),'schoolOrange':(217,116,43),'schoolBlue':(71,112,154),'schoolIndigo':(75,77,136),'dusty':(155,126,112)}.items():place(k,tile(k,c))
for key,label,fg,bg in [('num10','10',(228,228,228),(45,75,105)),('num14','14',(54,64,69),(221,211,182)),('clinic','АРХИДЕНТ',(246,248,255),(39,64,142)),('planet','ПЛАНЕТА   ДЕТСТВА',(229,175,59),(212,203,177))]:
 tm=tile(key,bg); draw=ImageDraw.Draw(tm); ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',168)
 if key in ['num14','num10']:draw.text((S/2,S*.52),label,fill=fg,font=ff,anchor='mm')
 else:
  ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',160); bb=ff.getbbox(label);tm2=Image.new('RGB',(bb[2]+12,194),bg); d2=ImageDraw.Draw(tm2);d2.text((tm2.width/2,tm2.height/2),label,fill=fg,font=ff,anchor='mm')
  if key=='planet':
   letters=list(label); colors=[(62,115,146),(94,148,106),(188,83,100),(240,179,73),(81,144,167)]
   width=sum(ff.getlength(c)for c in label);pos=(tm2.width-width)*.5
   for j,c in enumerate(letters):
    d2.text((pos,tm2.height/2),c,font=ff,fill=colors[j%5],anchor='lm');pos+=ff.getlength(c)
  tm.paste(tm2.resize((S-9,S-25),Image.Resampling.LANCZOS),(4,12))
 place(key,tm)
r.joinpath('assets/Textures/AuroraNorthFacade.png').parent.mkdir(parents=True,exist_ok=True);im.save(r/'assets/Textures/AuroraNorthFacade.png',optimize=True);json.dump(indexes,open(r/'source/atlas-index.json','w'))
