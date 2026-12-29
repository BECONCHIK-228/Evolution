"""Original hand drawn 2025 shop graphics for Evolution. Only observed graphic elements.
No panorama, external photo, or screenshot used as a texture. Physical face ratios from live FBX;
source dimensions of graphic labels are visual estimates. Run: python redraw_81_signs.py TEXTURE_DIR.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from pathlib import Path
import sys, random, math, hashlib
D=Path(sys.argv[1]);D.mkdir(parents=True,exist_ok=True)
MAC=Path('/System/Library/Fonts/Supplemental');LIN=Path('/usr/share/fonts/truetype')
F={'r':('Arial.ttf','liberation2/LiberationSans-Regular.ttf'),'b':('Arial Bold.ttf','liberation2/LiberationSans-Bold.ttf'),'c':('Arial Narrow Bold.ttf','liberation2/LiberationSans-Bold.ttf'),'i':('Arial Narrow Bold Italic.ttf','liberation2/LiberationSans-BoldItalic.ttf'),'s':('Times New Roman.ttf','liberation2/LiberationSerif-Regular.ttf'),'sb':('Times New Roman Bold.ttf','liberation2/LiberationSerif-Bold.ttf'),'si':('Times New Roman Italic.ttf','liberation2/LiberationSerif-Italic.ttf'),'round':('Arial Rounded Bold.ttf','dejavu/DejaVuSans-Bold.ttf')}
WHITE=(239,239,231);RED=(185,43,50);INK=(34,33,38);LIME=(175,204,21)

def font(k,n):
 a,b=F[k];p=MAC/a if (MAC/a).is_file() else LIN/b
 return ImageFont.truetype(str(p),max(5,int(n)))
def canvas(w,h,base,seed=1,seams=(),border=None):
 global im,d,W,H
 W,H=w,h;im=Image.new('RGB',(w,h),base);p=im.load();rr=random.Random(seed)
 # A little low-amplitude coating irregularity, no directional fake lighting.
 for y in range(h):
  g=1.8*math.cos(2.1*y/max(1,h))+0.55*math.sin(5.2*y/max(1,h))
  for x in range(w):
   off=round(g+1.1*rr.choice([-1,0,0,0,1]));p[x,y]=tuple(max(0,min(255,c+off)) for c in base)
 d=ImageDraw.Draw(im)
 if border:
  bx,by,col=border;d.rectangle((0,0,w-1,h-1),fill=col);d.rectangle((bx,by,w-bx-1,h-by-1),fill=base)
  d.line((bx,by,w-bx,by),fill=tuple(max(0,c-22) for c in col),width=max(1,h//160))
 for x in seams:
  px=round(w*x);d.line((px,0,px,h),fill=tuple(max(0,c-7) for c in base),width=max(1,w//1300));d.line((px+2,0,px+2,h),fill=tuple(min(255,c+5) for c in base),width=1)

def mask(txt,w,h,kind='b',squeeze=1.0):
 f=font(kind,180);b=f.getbbox(txt);m=Image.new('L',(max(1,b[2]-b[0]+4),max(1,b[3]-b[1]+4)));ImageDraw.Draw(m).text((2-b[0],2-b[1]),txt,font=f,fill=255)
 # Uniform fit. Optional width override deliberately only for observed custom lettering.
 sc=min(w/(m.width*squeeze),h/m.height);return m.resize((max(1,round(m.width*sc*squeeze)),max(1,round(m.height*sc))),Image.Resampling.LANCZOS)
def paste_mask(m,xy,color,relief=False):
 if relief:
  ox,oy=xy;shadow=max(1,round(H*.009));im.paste((72,43,38),(ox+shadow,oy+shadow),m.filter(ImageFilter.GaussianBlur(max(.4,H*.003))))
  # Soft flanges seen on raised acrylic lettering.
  im.paste(tuple(max(0,c-22) for c in color),(ox+1,oy+1),m)
 im.paste(color,xy,m)
def txt(s,box,color=WHITE,k='b',widthfit=1.0,align='center',rel=False):
 x,y,X,Y=map(int,box);m=mask(s,X-x,Y-y,k,widthfit);xx=x if align=='left' else X-m.width if align=='right' else x+(X-x-m.width)//2;yy=y+(Y-y-m.height)//2;paste_mask(m,(xx,yy),color,rel)
def rect(box,col,outline=None,w=1):d.rectangle(tuple(map(int,box)),fill=col,outline=outline,width=w)
def line(points,color,width=1):d.line([(int(x),int(y)) for x,y in points],fill=color,width=max(1,int(width)),joint='curve')
def save(n):
 im.save(D/('S81_'+n+'.png'),optimize=True)
 print(n,im.size)
def hippo(x,y,w,h,rel=True):
 # 2025 close photograph: low rectangular hippo, tiny tail, two square feet, round snout, one nostril, one upright ear.
 m=Image.new('L',(W,H));g=ImageDraw.Draw(m);q=lambda a,b,c,e:(round(x+w*a),round(y+h*b),round(x+w*c),round(y+h*e))
 g.rounded_rectangle(q(.06,.13,.98,.80),radius=round(h*.15),fill=255);g.rounded_rectangle(q(.08,.70,.30,.99),radius=round(h*.055),fill=255);g.rounded_rectangle(q(.53,.69,.74,1),radius=round(h*.05),fill=255);g.ellipse(q(.57,.00,.66,.28),fill=255);g.rounded_rectangle(q(.00,.3,.10,.46),radius=round(h*.05),fill=255)
 paste_mask(m,(0,0),LIME,rel);d.ellipse(q(.59,.17,.64,.27),fill=(43,55,26));d.ellipse(q(.89,.29,.95,.40),fill=(49,58,25))
# Physical graphic aspect: W/H from actual 81B face 17.01/2.24.
canvas(2048,270,(177,43,57),3,seams=[.18,.40,.65,.87]);txt('Пекарня',(400,92,740,174),WHITE,'r',1,'center',True);line([(752,101),(752,171)],WHITE,3);txt('Тандыр',(771,92,1037,174),WHITE,'r',1,'center',True)
# The 2025 panorama and photo show remnants of older emblem, NOT a currently pigmented new wordmark.
txt('ХОРОШИЙ',(1650,100,1904,132),(166,43,54),'b');txt('ВЫБОР',(1703,133,1904,165),(167,43,54),'b');save('bakery')
canvas(1536,390,(177,43,55),4,seams=[.29,.56,.81]);line([(110,102),(110,297)],(236,215,203),5);hippo(218,116,430,208);txt('универсам',(830,98,1423,163),LIME,'r',1,'right',True);txt('бегемаг',(702,158,1434,315),WHITE,'b',.96,'center',True);save('begemag')
# 2025 Papa sign from Komfort March card: black face white border, correct phone and real right arrow.
canvas(1280,544,(38,37,42),6,border=(19,15,(230,230,224)))
txt('ПАПА',(38,38,580,247),WHITE,'b',.90,'left');txt('СУШИ',(594,38,1037,247),(222,204,63),'b',.90,'left')
d.rounded_rectangle((41,281,649,468),radius=14,fill=(240,240,234));txt('215-615',(136,288,627,458),INK,'b',.88);d.arc((54,304,130,440),112,255,fill=INK,width=22);d.rounded_rectangle((53,300,88,348),radius=8,fill=INK);d.rounded_rectangle((75,406,113,451),radius=8,fill=INK);txt('суши, роллы',(681,287,1009,355),WHITE,'r');txt('ДОСТАВКА',(681,355,1009,446),WHITE,'b');d.rounded_rectangle((1049,108,1240,425),radius=20,fill=WHITE)
# Bold narrow directional arrow, with the original bottom bar; shapes rather than emoji.
d.polygon([(1074,237),(1160,237),(1125,205),(1158,174),(1220,267),(1158,360),(1125,330),(1160,297),(1074,297)],fill=INK);line([(1072,394),(1221,394)],INK,10);save('papa')
# Original geometric angular custom wordmark for КОМФОРТ (rectangular O/F, pointed M in photo).
canvas(2048,526,(218,216,205),7,seams=[.20,.50,.78]);d.rectangle((0,0,2047,525),outline=(241,239,227),width=8)
red=(184,32,31)
# vector path in 100x100 glyph cells; octagonal counters and 16%-width stroke.
maskim=Image.new('L',(1750,250));gd=ImageDraw.Draw(maskim)
def glyph(ch,x,y,sx,sy):
 def P(a,b):return(round(x+sx*a/100),round(y+sy*b/100))
 def poly(points,v=255):gd.polygon([P(*q) for q in points],fill=v)
 def bar(points,w=15):gd.line([P(*q) for q in points],fill=255,width=round(min(sx,sy)*w/100),joint='curve')
 if ch=='К':bar([(10,3),(10,97)],17);bar([(94,4),(48,50),(94,96)],16);bar([(18,50),(54,50)],16)
 if ch in 'ОФР':
  poly([(6,18),(22,4),(83,4),(98,20),(98,80),(83,96),(20,96),(6,82)]);poly([(23,28),(32,21),(74,21),(82,28),(82,72),(74,79),(32,79),(23,72)],0)
  if ch=='Ф':bar([(51,0),(51,100)],16)
  if ch=='Р':
   poly([(6,59),(98,59),(98,100),(6,100)],0);bar([(14,4),(14,98)],15);bar([(14,58),(81,58),(90,49)],14)
 if ch=='М':bar([(9,98),(9,9),(50,52),(91,9),(91,98)],17)
 if ch=='Т':bar([(4,10),(96,10)],17);bar([(50,12),(50,99)],17)
for i,c in enumerate('КОМФОРТ'):glyph(c,5+i*249,10,224,225)
paste_mask(maskim,(48,30),red,True);txt('ТОРГОВЫЙ КОМПЛЕКС',(166,316,1500,458),(57,76,105),'c');txt('OZON',(1588,331,1994,460),(116,120,128),'b',.91,'center',True);save('komfort')
# Meitan: high contrast narrow straight uppercase with its little brand mark. Small copy is limited to photographed phrase.
canvas(928,704,(181,33,43),8,border=(19,16,(227,225,219)));txt('МЕЙТАН',(55,110,873,365),WHITE,'c',.94,'center',True)
# Original leaf/flower mark above the name, observed in the photo; not a new symbol.
for angle in (0,90,180,270):
 r=math.radians(angle);cx=465+20*math.cos(r);cy=70+20*math.sin(r);d.ellipse((int(cx-15),int(cy-15),int(cx+15),int(cy+15)),outline=WHITE,width=3)
txt('Природная косметика Востока',(58,413,870,470),WHITE,'r')
# Remaining fine printed copy is unreadable: only subordinate pale typographic lines, no guessed offers.
for y,w in [(565,630),(593,510),(619,430)]:line([((928-w)/2,y),((928+w)/2,y)],(227,195,186),3)
save('meitan')
# Actual photo centre: dark blue panel, left white ФОТО/ФОТОСАЛОН, right white service list in separated rounded strips.
canvas(960,704,(42,70,126),9,border=(15,14,(231,229,218)));txt('ФОТО',(36,38,356,135),WHITE,'c');txt('САЛОН',(36,135,356,228),WHITE,'c')
for j,(symbol,word) in enumerate([('camera','ФОТО НА ДОКУМЕНТЫ'),('page','КОПИРОВАНИЕ'),('paper','РАСПЕЧАТКА'),('frame','ФОТОПЕЧАТЬ'),('disc',''),('card','ПЕЧАТЬ')]):
 y=40+j*99;d.ellipse((381,y+13,431,y+63),outline=(225,229,238),width=3);d.rounded_rectangle((450,y,918,y+75),radius=12,fill=(230,231,228));txt(word,(466,y+5,902,y+69),(45,61,97),'c') if word else line([(500,y+36),(875,y+36)],(78,93,125),3)
# visual subordinate content on dark column (confirmed list, small unconfirmed wording omitted).
for y,wd in [(362,235),(404,248),(451,211),(499,240),(550,222),(601,196)]:line([(47,y),(47+wd,y)],(182,199,219),5)
save('directory')
# Akvarelik: thin tall custom logo, swept brush stroke across A and visible small white baseline.
canvas(974,704,(179,37,47),10,border=(18,16,(230,225,217)));txt('АКВАРЕЛИК',(53,228,921,426),WHITE,'r',.93)
line([(428,114),(472,180),(501,257),(513,328),(554,442),(598,562)],WHITE,8);line([(116,425),(379,423),(626,414),(856,424)],(236,221,214),3)
# Tiny wordmark base text is not legible; keep a modest graphic baseline.
line([(218,474),(731,474)],(219,180,175),3);save('akvarelik')
# Photo-correct white/silver perimeter around red ROSSKO field, smaller custom white logo, actual upright oblique condensed lettering.
canvas(4096,432,(183,33,32),11,border=(101,38,(221,221,217)));d.rectangle((103,40,3993,392),outline=(201,49,46),width=3)
# Real banner lettering is left of center, with broad quiet red field to the right.
txt('АВТОЗАПЧАСТИ',(500,105,2375,326),WHITE,'i',1.0,'center',True)
# Redrawn observed white ROSSKO mark: condensed slanted word, tiny crown/check accent above O, underline below.
txt('ROSSKO',(2405,136,3020,314),WHITE,'i',.88,'center',True);line([(2473,316),(3009,316)],WHITE,7);line([(2624,134),(2652,159),(2690,114)],WHITE,9);save('rossko')
# True Rossko 4 pane image variants: two square-icon grids, two asymmetric diagonals. Trace product pictograms from visible classes.
canvas(1024,1024,(64,63,61),12)
def icon(draw,kind,x,y,r):
 c=(239,235,222);w=max(2,r//11)
 def L(p):draw.line([(x+int(a*r),y+int(b*r)) for a,b in p],fill=c,width=w,joint='curve')
 def ell(a,b,aa,bb):draw.ellipse((x+int(a*r),y+int(b*r),x+int(aa*r),y+int(bb*r)),outline=c,width=w)
 if kind=='filter':ell(-.64,-.52,.64,-.18);ell(-.64,.18,.64,.53);L([(-.64,-.34),(-.64,.33)]);L([(.64,-.34),(.64,.33)]);[L([(i/7,-.25),(i/7,.26)]) for i in range(-3,4)]
 elif kind=='shock':L([(-.16,.65),(-.16,.18),(-.48,.06),(.47,-.09),(-.46,-.23),(.48,-.38),(.03,-.52),(.03,-.77)]);ell(-.2,.43,.2,.79)
 elif kind=='brake':ell(-.69,-.61,.69,.61);ell(-.30,-.27,.30,.27);L([(-.40,-.56),(-.70,-.16),(-.63,.37)]);[ell(a-.05,b-.05,a+.05,b+.05) for a,b in ((-.4,0),(.4,0),(0,.39),(0,-.39))]
 elif kind=='oil':L([(-.40,.53),(-.56,.36),(-.16,-.31),(.20,-.26),(.56,-.56),(.79,-.29),(.47,.02),(.26,.64),(-.40,.53)]);L([(-.08,-.28),(.16,.05),(.48,.1)])
 elif kind=='bearing':ell(-.68,-.68,.68,.68);ell(-.28,-.28,.28,.28);[ell(.45*math.cos(i*math.pi/4)-.10,.45*math.sin(i*math.pi/4)-.10,.45*math.cos(i*math.pi/4)+.10,.45*math.sin(i*math.pi/4)+.10) for i in range(8)]
 elif kind=='lamp':L([(-.24,-.56),(.43,-.56),(.58,-.34),(.58,.34),(.43,.56),(-.24,.56),(-.55,.29),(-.55,-.29),(-.24,-.56)]);[L([(-.18,i/7),(.50,i/7)]) for i in range(-3,4)]
 elif kind=='plug':L([(-.53,.61),(-.30,.35),(-.17,.20),(-.39,-.07),(.13,-.57),(.46,-.30),(.0,.13),(.23,.35),(.02,.61),(-.19,.43)]);L([(.13,-.57),(.30,-.73),(.65,-.42),(.46,-.23)])
 else:L([(-.62,-.43),(.36,-.43),(.67,.18),(.37,.5),(-.60,.5),(-.62,-.43)]);ell(-.3,-.08,.04,.27);L([(.18,-.21),(.39,-.21),(.39,.15)])
for j in range(4):
 b=Image.new('RGB',(512,512),(55,54,53));bd=ImageDraw.Draw(b);red=(182,37,31)
 # Window grid uses real 2x2 square red blocks with rounded corners; ample dark margin.
 if j in (1,3):
  kinds=['plug','oil','bearing','lamp'] if j==1 else ['filter','shock','brake','belt']
  for k,kind in enumerate(kinds):
   x=118+(k%2)*141;y=120+(k//2)*141;bd.rounded_rectangle((x,y,x+126,y+126),radius=10,fill=red);icon(bd,kind,x+63,y+63,46)
 else:
  if j==0:
   bd.polygon([(0,0),(153,0),(512,360),(512,512),(360,512),(0,154)],fill=red);centers=[(77,61),(203,188),(318,305),(446,437)]
  else:
   bd.polygon([(0,357),(356,0),(512,0),(512,143),(141,512),(0,512)],fill=red);centers=[(71,438),(196,314),(324,189),(445,62)]
  for k,(x,y) in enumerate(centers):icon(bd,['filter','shock','oil','bearing'][k],x,y,45)
 im.paste(b,((j%2)*512,(j//2)*512))
# Preserve four windows' UV identity in upper 50% of atlas; new actual placards below, no new materials.
old=im.copy();im=Image.new('RGB',(2048,2048),(62,62,60));im.paste(old.resize((2048,1024),Image.Resampling.LANCZOS),(0,0));d=ImageDraw.Draw(im);W,H=im.size
# Lower actual placards: Victoria Zoologoods, rent notice, underwear, three Begemag offer placards.
def bandtile(name,box,base,content):
 global im,d,W,H
 atlas=im;ad=d;aw,ah=W,H;x,y,w,h=box;im=Image.new('RGB',(w,h),base);d=ImageDraw.Draw(im);W,H=w,h;content();tile=im;im=atlas;d=ad;W,H=aw,ah;im.paste(tile,(x,y));
 # 8px bleed-safe tile border repeated from edge at all sides.
 for xa,xb,xx,ww in [(0,1,x-8,8),(0,w,x,w),(w-1,w,x+w,8)]:
  for ya,yb,yy,hh in [(0,1,y-8,8),(0,h,y,h),(h-1,h,y+h,8)]:im.paste(tile.crop((xa,ya,xb,yb)).resize((ww,hh)),(xx,yy))
 return [(x+1)/2048,1-(y+h-1)/2048,(x+w-1)/2048,1-(y+1)/2048]
def vika():
 txt('Виктория',(18,14,500,118),(164,55,47),'si');d.rounded_rectangle((14,139,513,288),radius=7,fill=(178,40,39));txt('ЗООТОВАРЫ',(22,148,503,275),WHITE,'c')
def rent():
 txt('АРЕНДА',(26,31,472,160),(175,34,32),'b');line([(47,201),(459,201)],(91,91,92),3);line([(100,230),(403,230)],(120,119,116),3)
def underwear():
 d.rectangle((15,18,162,291),fill=(160,202,209));d.polygon([(43,72),(74,48),(94,60),(116,48),(148,74),(136,117),(118,103),(118,241),(70,241),(70,104),(53,123)],fill=(232,203,75),outline=(148,117,43));txt('НИЖНЕЕ',(172,53,499,132),(170,74,60),'s');txt('БЕЛЬЁ',(172,163,499,239),(170,74,60),'s')
def promo(j):
 d.rectangle((7,7,225,314),outline=(233,230,220),width=4);txt('ЦЕНА',(13,22,222,82),WHITE,'c');txt('НЕДЕЛИ',(13,84,222,127),WHITE,'c');d.rectangle((17,141,215,304),fill=(233,225,201));
 # Simplified product graphics, original and no fabricated numeric pricing.
 if j==0:d.rounded_rectangle((53,184,179,265),radius=23,fill=(170,142,88));line([(75,195),(151,214)],(233,209,146),10)
 elif j==1:d.ellipse((63,160,169,281),fill=(143,96,55));d.ellipse((83,182,155,250),fill=(216,179,110))
 else:d.rounded_rectangle((64,163,160,282),radius=8,fill=(202,170,75));rect((75,205,149,250),(226,219,179))
import json
uv={};uv['victoria']=bandtile('victoria',(16,1040,524,304),(230,228,214),vika);uv['rent']=bandtile('rent',(556,1040,500,286),(228,228,220),rent);uv['underwear']=bandtile('underwear',(1072,1040,524,312),(236,224,196),underwear)
for j in range(3):uv['promo'+str(j)]=bandtile('promo'+str(j),(16+252*j,1400,234,322),(172,48,42),lambda j=j:promo(j))
# White plaque on actual Rossko door: hours are readable in card photo (Mon-Fri 09-20, Sat-Sun 09-18).
def hours():
 txt('ROSSKO',(25,12,190,52),(181,41,38),'i');txt('РЕЖИМ РАБОТЫ',(10,62,222,97),(41,42,42),'c');txt('ПН–ПТ',(10,107,222,143),(182,48,39),'c');txt('09:00 — 20:00',(10,148,222,190),(36,37,35),'c');txt('СБ–ВС',(10,197,222,225),(182,48,39),'c');txt('09:00 — 18:00',(10,234,222,275),(36,37,35),'c')
uv['rossko_hours']=bandtile('hour',(784,1400,234,322),(235,232,224),hours)
(D/'quarter-sign-uv.json').write_text(json.dumps(uv,indent=2));save('rossko_window')
# Separate, physically proportioned 81 letter signs: actual current photo yellow red branding.
canvas(1536,225,(231,186,17),13,seams=[.47,.72]);red=(180,31,34)
# Original visible left red rounded-square M symbol, open yellow counter and thicker top extension.
rr=(52,27,243,198);d.rounded_rectangle(rr,radius=30,outline=red,width=18);d.rectangle((210,24,245,56),fill=(231,186,17));line([(235,34),(193,34)],red,18)
line([(94,159),(94,72),(146,129),(197,72),(197,159)],red,25)
txt('МАГНИТ',(300,24,817,96),red,'b',.96,'left',True);paste_mask(mask('МОЯ ЦЕНА',1182,101,'b').resize((1160,101),Image.Resampling.LANCZOS),(299,100),red,True);save('moyatsena')
# Gratsiya maroon left typography and real four white product lines right, swirl motif from 2025 pano.
canvas(1536,244,(90,37,52),14);txt('Грация',(35,24,804,227),(232,218,191),'s',1.05,'left',True)
# subtle overlapping muted cranberry swoops below logo
line([(10,216),(218,193),(443,170),(647,146),(883,91),(1110,49)],(134,58,72),8)
for i,t in enumerate(['НИЖНЕЕ БЕЛЬЁ','ДОМАШНИЙ ТРИКОТАЖ','ЧУЛОЧНО-НОСОЧНЫЕ','ИЗДЕЛИЯ']):txt(t,(796,14+i*57,1503,66+i*57),WHITE,'sb',.94,'right')
save('gratsiya')
# Photo confirms plain six horizontal blue folded ribs, not giant letters. Small actual plaque separate in Blender geometry.
canvas(2048,96,(34,75,137),15);base=(34,73,137)
for i in range(7):
 y=round(i*96/7);line([(0,y),(2047,y)],(21,51,101),2);line([(0,y+3),(2047,y+3)],(55,94,153),2)
plain=im.copy();im=Image.new('RGB',(2048,512),(35,73,137));im.paste(plain.resize((2048,160),Image.Resampling.LANCZOS),(0,0));d=ImageDraw.Draw(im);W,H=im.size
# Small separate real dark-blue organization plaque at door. Name known, exact fine print not legible.
d.rectangle((20,176,278,496),fill=(32,62,113),outline=(204,201,187),width=4)
for i,t in enumerate(['ЦЕНТР','СОЦИАЛЬНОГО','ОБСЛУЖИВАНИЯ']):txt(t,(30,208+i*68,269,266+i*68),WHITE,'c')
line([(45,435),(251,435)],(198,199,191),3);save('cson')
# Actual bike rack has red rectangular panel, small lower-case line and no generic giant logo.
canvas(1024,132,(160,75,78),16);txt('Велопарковка',(22,20,1002,111),WHITE,'r',1);save('bikerack')
