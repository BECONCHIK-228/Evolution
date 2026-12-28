"""2025 field-reference refinements. Reuse Astra's atlas; draw unique new advertisement artwork.
No photos are included as textures. Unreadable fine print deliberately omitted or represented by lines.
Run after printshop.py, from repo root (Pillow)."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
import math,json,random,subprocess
root=Path.cwd(); ap=root/'Game/Assets/City/Buildings/Mamontova25.png'; up=root/'work/Mamontova25/uv.json'
atlas=Image.open(ap).convert('RGB');uv=json.loads(up.read_text());N=4096;pad=12
F=Path('/usr/share/fonts/truetype/dejavu');mac=Path('/System/Library/Fonts/Supplemental')
fontnames={'b':('DejaVuSans-Bold.ttf','Arial Bold.ttf'),'r':('DejaVuSans.ttf','Arial.ttf'),'i':('DejaVuSerif-BoldItalic.ttf','Georgia Bold Italic.ttf'),'s':('DejaVuSerif.ttf','Georgia.ttf'),'c':('DejaVuSansCondensed-Bold.ttf','Arial Bold.ttf')}
def font(k,n):
 a,b=fontnames[k];return ImageFont.truetype(str(F/a if (F/a).is_file() else mac/b),n)
def new(color,size=(896,448)):
 global im,d;im=Image.new('RGB',size,color);d=ImageDraw.Draw(im)
def fit(s,b,c='#ffffff',f='b',outline=None):
 x,y,w,h=b;face=font(f,150);a,b,cx,dy=face.getbbox(s);m=Image.new('L',(max(1,cx-a),max(1,dy-b)));ImageDraw.Draw(m).text((-a,-b),s,font=face,fill=255);m=m.resize((int(w),int(h)),Image.Resampling.LANCZOS)
 if outline:
  m2=m.filter(ImageFilter.MaxFilter(5));im.paste(outline,(x,y,x+w,y+h),m2)
 im.paste(c,(x,y,x+w,y+h),m)
def lines(ss,x,y,w,h,c='white',f='r',gap=7):
 for i,s in enumerate(ss):fit(s,(x,y+(h+gap)*i,min(w,round(w*len(s)/max(map(len,ss)))),h),c,f)
def grad(box,top,bottom):
 x0,y0,x1,y1=map(int,box);a=tuple(bytes.fromhex(top.strip('#')));b=tuple(bytes.fromhex(bottom.strip('#')))
 for y in range(y0,y1):
  t=(y-y0)/max(1,y1-y0-1);d.line((x0,y,x1,y),tuple(round(i+(j-i)*t) for i,j in zip(a,b)))
def logo(x,y,s=1,dark='#273341'):
 for i,c in enumerate(('#7fbe36','#efbb2f','#f26a34','#23a5cb')):
  a=x+int(i%2*34*s);b=y+int(i//2*24*s);d.rounded_rectangle((a,b,a+int(31*s),b+int(20*s)),radius=max(1,int(s*3)),fill=c)
 fit('ДОМИНГО!',(x+int(78*s),y+int(8*s),int(175*s),int(30*s)),dark,'b')
def fine(x,y,w,rows,col='#79818a',seed=1):
 rr=random.Random(seed)
 for j in range(rows):
  xx=x
  for _ in range(rr.randrange(4,8)):
   ln=rr.randint(8,28);d.line((xx,y+j*6, min(x+w,xx+ln),y+j*6),col,1);xx+=ln+3
   if xx>=x+w:break
def can(x,y,w,h,body,cap,title,sub='',textcol='white'):
 # Cylindrical packaging gradient and actual ellipse. Original graphic, not a copied product photo.
 r=int(h*.11);colors=tuple(bytes.fromhex(body.strip('#')))
 d.ellipse((x-7,y+h-5,x+w+10,y+h+16),fill='#242c37')
 for a in range(w):
  t=a/(w-1);factor=.56+.47*math.sin(math.pi*t)**.65;co=tuple(int(k*factor) for k in colors)
  d.line((x+a,y+r,x+a,y+h-r),fill=co)
 d.ellipse((x,y+h-2*r,x+w-1,y+h),fill=tuple(int(k*.74) for k in colors));d.rectangle((x,y+r,x+w-1,y+h-r),outline=None)
 d.ellipse((x,y,x+w-1,y+2*r),fill=cap,outline='#b1b8c2',width=max(1,int(w*.025)))
 d.arc((x+3,y+3,x+w-5,y+2*r-5),2,178,fill='#dce2e7',width=max(1,int(w*.025)))
 d.rectangle((x+int(w*.05),y+int(h*.25),x+int(w*.95),y+int(h*.77)),outline='#bbc4cb',width=1)
 fit(title,(int(x+w*.10),int(y+h*.31),int(w*.80),int(h*.13)),textcol,'b')
 if sub:fit(sub,(int(x+w*.10),int(y+h*.51),int(w*.80),int(h*.09)),textcol,'r')
 for i in range(3):
  cx=x+int(w*(.23+.27*i));cy=y+int(h*.71);d.ellipse((cx-6,cy-6,cx+6,cy+6),outline='#aab4c1',width=1)
def worker(x,y,w,h,vest='#ea7833'):
 # Illustrated shop employee / worker with folded arms (no identifying face).
 def P(a,b):return (x+int(a*w),y+int(b*h))
 d.ellipse((*P(.34,.02),*P(.66,.34)),fill='#cdb5a0');d.polygon([P(.32,.08),P(.47,.02),P(.63,.06),P(.67,.14),P(.61,.2),P(.35,.17)],fill='#4c4a4b')
 d.polygon([P(.2,.36),P(.37,.27),P(.63,.27),P(.82,.36),P(.92,.9),P(.08,.9)],fill=vest)
 d.polygon([P(.4,.30),P(.5,.43),P(.58,.30),P(.56,.9),P(.44,.9)],fill='#fdf1e5')
 d.polygon([P(.20,.35),P(.33,.31),P(.33,.88),P(.23,.9)],fill='#d4cec3');d.polygon([P(.68,.31),P(.8,.35),P(.77,.9),P(.66,.88)],fill='#d4cec3')
 d.line([P(.18,.54),P(.38,.72),P(.72,.76)],fill='#c7a38c',width=int(w*.115));d.line([P(.82,.54),P(.62,.69),P(.30,.73)],fill='#d3b39c',width=int(w*.115));d.line([P(.25,.55),P(.31,.67),P(.62,.73)],fill='#ede2cf',width=int(w*.04))
def place(name,xy=None):
 w,h=im.size
 if xy is None:
  a,b,s,t=uv[name];x=int(round(a*N-.5));y=int(round((1-b-t)*N-.5));ow=round(s*N)+1;oh=round(t*N)+1
  patch=im.resize((ow,oh),Image.Resampling.LANCZOS);w,h=patch.size
 else:
  x,y=xy;patch=im;uv[name]=[(x+.5)/N,1-(y+h-.5)/N,(w-1)/N,(h-1)/N]
 atlas.paste(patch,(x,y))
 # Extrude all sides + corners to avoid UV bleed when distant.
 for xa,xb,xx,ww in [(0,1,x-pad,pad),(0,w,x,w),(w-1,w,x+w,pad)]:
  for ya,yb,yy,hh in [(0,1,y-pad,pad),(0,h,y,h),(h-1,h,y+h,pad)]:
   atlas.paste(patch.crop((xa,ya,xb,yb)).resize((ww,hh)),(xx,yy))
# Reserve old 79 UV rectangles exactly, 8 larger illustrations placed in unused lower rows.
spots=[(16+(i%4)*1000,2634+(i//4)*477) for i in range(8)]
# 1 Delivery: pale aqua rectangle and white delivery truck with printed cargo side.
new('#e6eee9');d.rounded_rectangle((16,16,880,430),8,'#75b8ca');d.rectangle((28,27,868,98),fill='#6ab2c5')
lines(['ДОСТАВИМ','ПОКУПКИ'],48,38,472,39,'#ffffff','c',6);d.rectangle((816,33,867,119),fill='#e8f4f3');fit('ДОМИНГО!',(669,45,177,22),'#465b67','b')
d.ellipse((207,345,815,416),fill='#4d777f')
d.polygon([(196,204),(725,157),(725,334),(201,369)],fill='#edf1ee',outline='#405c6a',width=3);d.polygon([(725,157),(800,194),(831,259),(829,348),(725,334)],fill='#c1d9df',outline='#425563',width=3)
d.polygon([(742,184),(787,211),(807,246),(744,239)],fill='#497d94');d.rectangle((196,352,829,371),fill='#52606a');d.rectangle((216,237,702,340),fill='#f4f2e8')
for j in range(2):
 for i in range(3):
  x=234+80*i;y=255-46*j;d.rectangle((x,y,x+72,y+43),fill=['#c29b67','#d0b38b','#98a78b'][(i+j)%3],outline='#9b805b');d.rectangle((x+29,y,x+36,y+42),fill='#e5cda9')
logo(485,273,.72)
for x in [282,751]:
 d.ellipse((x-41,333,x+41,415),fill='#202731',outline='#63747a',width=3);d.ellipse((x-20,354,x+20,394),fill='#a8b7bd',outline='#566772',width=3)
place('delivery',spots[0])
# 2. Tikkurila high chroma blue with the distinctive red crown over a single dark blue can.
new('#5b99c6');grad((0,0,896,448),'#69a9da','#20457d');d.rectangle((0,235,896,448),fill='#244679');d.rectangle((123,20,245,126),fill='#bf2930');d.arc((146,37,220,89),2,178,'#ffffff',width=9)
for xx in [149,168,190,213]:d.line((xx,38,xx,58),fill='white',width=4)
fit('TIKKURILA',(132,95,105,19),'white','c');lines(['ПРЕВОСХОДСТВО','КАЧЕСТВА'],39,263,401,42,'#eaf0ee','s',10);fit('КРАСКА ДЛЯ БЕЗУПРЕЧНОГО РЕЗУЛЬТАТА',(41,382,413,19),'#e0e9f2','r')
can(544,185,235,242,'#24274a','#bcb7b3','Euro Power 7','МОЮЩАЯСЯ КРАСКА')
d.polygon([(542,192),(516,71),(575,130),(622,35),(671,126),(713,46),(752,133),(810,47),(780,196)],fill='#aa3037');d.polygon([(541,185),(550,164),(772,179),(781,197)],fill='#df4348')
for x,y in [(516,68),(622,27),(713,38),(810,40)]:d.ellipse((x-7,y-7,x+7,y+7),fill='#bb3543')
place('paint',spots[1])
# 3. Recruitment: white, orange masthead, cyan list, actual photographed placement.
new('#efeee8');d.rounded_rectangle((14,14,640,86),14,'#dc7949');fit('ПРИГЛАШАЕМ',(31,28,591,42),'white','c');d.rounded_rectangle((14,96,610,324),18,'#7dbdd6')
lines(['› Продавцов-консультантов','› Комплектовщиков','› Электрослесарей'],35,119,539,44,'#eaf5f6','c',23)
# original photographed worker illustration only, small copy is an estimate.
worker(628,45,183,300,'#e98a4a');fit('Без опыта • обучение',(26,338,355,20),'#342e2a','r');fit('Акция «Приведи друга» — вознаграждение 10 000 руб.',(26,366,554,19),'#42392e','r');fine(26,399,460,5,'#746e65',8)
d.rounded_rectangle((550,382,852,423),7,'#ebc436');fit('8-923-469-69-74',(564,391,272,23),'#2c2922','b');m=Image.new('RGB',(354,45),'#efeee8');md=ImageDraw.Draw(m);md.text((3,0),'ДОМИНГО!',font=font('b',37),fill='#2b2e31');im.paste(m.rotate(270,expand=True),(850,23));place('bonus',spots[2])
# 4. Garden loyalty exact visual hierarchy, green card and orange month panel.
new('#f4f2ec');d.rounded_rectangle((15,18,445,365),16,'#70a64d');fit('ВЕРНЁМ 10%',(31,35,317,39),'#eaf5dc','r');d.rounded_rectangle((149,117,356,241),12,'#386b43',outline='#98c479',width=3)
fit('КАРТА',(186,154,136,18),'white','b');fit('САДОВОДА',(167,182,168,26),'white','b');d.rectangle((149,210,356,235),fill='#e8e8dc');logo(165,211,.62)
# hand silhouette with fingers around card
p=[(21,224),(61,199),(107,154),(157,150),(174,162),(166,178),(132,191),(146,208),(176,205),(188,215),(176,228),(145,240),(155,254),(144,280),(111,303),(64,299),(18,272)]
d.polygon(p,fill='#d4c7bc');d.line(p[:8],fill='#eee6dc',width=8,joint='curve');fit('С КАРТОЙ САДОВОДА',(29,319,390,29),'#edf2d7','r');d.rounded_rectangle((460,19,868,59),13,'#6eb6ce');fit('domingo.su',(477,30,245,20),'#e6f4f5','r');d.rounded_rectangle((460,69,869,286),14,'#cf7556')
for j,m in enumerate(['МАРТ','АПРЕЛЬ','МАЙ','ИЮНЬ','ИЮЛЬ','АВГУСТ']):
 fit(m,(476,86+j*30,90,16),'#f8e3d5','r');fine(584,88+j*30,263,3,'#f3d9c8',j)
logo(20,384,1.30);fine(460,302,231,20,'#777c70',6)
for x,y,w,h,c in [(751,344,60,74,'#c23b33'),(806,340,50,91,'#e6b342'),(729,369,62,54,'#dd5232')]:
 d.rounded_rectangle((x,y,x+w,y+h),16,c);d.arc((x+6,y-25,x+52,y+13),156,327,'#4d7639',width=6);d.ellipse((x+9,y+8,x+22,y+26),fill='#f5c988')
place('garden',spots[3])
# 5. Knauf: one bag at front left, worker-family to the right, pale blue-gray architectural field.
new('#b5cbe0');grad((0,0,896,448),'#c4d6e5','#829eb9');d.polygon([(466,0),(896,0),(896,448),(542,448)],fill='#95aec6');d.line((655,0,527,448),fill='#d3dfe9',width=5)
lines(['ГИПСОВАЯ ШТУКАТУРКА','КНАУФ-РОТБАНД'],30,49,454,32,'#334657','r',11);d.rectangle((0,138,492,189),fill='#3a92be');fit('Подходит для любой бригады',(17,151,459,24),'#f0f3f5','r');worker(491,149,156,270,'#6a8eac');worker(625,95,199,324,'#6885a6');worker(755,154,124,266,'#7694b0')
d.polygon([(80,253),(423,241),(456,389),(88,409)],fill='#f8f4e7',outline='#bcbbba',width=4);d.polygon([(80,253),(124,267),(133,389),(88,409)],fill='#d9d7d0');d.rectangle((138,277,402,318),fill='#cb3340');fit('ROTBAND',(165,287,214,21),'#ffffff','b');d.rectangle((141,277,160,319),fill='#2d87ba');fit('30 кг',(151,366,77,22),'#5889ab','b');d.polygon([(277,328),(358,328),(402,376),(263,381)],fill='#b69a82');d.line((277,328,402,376),fill='#77766b',width=2)
place('knauf',spots[4])
# 6. Paint assortment, dark wine background, distinct blue/red/turquoise cans.
new('#432e46');grad((0,0,896,448),'#684652','#37263d')
lines(['КРАСКИ','DULUX'],42,44,274,35,'#f7edeb','r',7);fit('для интерьера',(535,54,300,30),'#f3dfda','r');fit('и наружных работ',(503,93,331,25),'#f6e8df','r')
for i,(c,t) in enumerate([('#293b74','КРАСКА'),('#a33d4b','КРАСКА'),('#337f8d','КРАСКА')]):
 x=[213,403,590][i];y=[179,161,188][i];can(x,y,[162,177,159][i],[202,221,185][i],c,'#d7e0df',t)
fine(38,381,172,7,'#c9b5b4',4);fine(640,395,192,6,'#d3bfbd',5);place('decor',spots[5])
# 7. Exact TEKS -70% promotion observed directly on 2025 panorama.
new('#b9d1e6');grad((0,0,896,448),'#bed6e8','#5e91b6');d.rectangle((0,286,896,448),fill='#315985')
# Timber house with siding boards, intersecting gables, windows and eaves.
d.polygon([(24,237),(206,87),(379,236)],fill='#344a5f');d.polygon([(117,140),(271,38),(455,177)],fill='#384b5c');d.rectangle((158,145,407,303),fill='#a46f4d')
for v in range(147,302,10):d.line((159,v,408,v),fill='#744b35',width=2)
d.polygon([(145,150),(269,55),(425,159),(404,177),(268,83),(164,176)],fill='#3c4551');d.rectangle((239,165,326,235),fill='#423d37');d.rectangle((244,170,321,230),fill='#c5d5d9');d.line((282,168,282,231),fill='#554637',width=5);d.polygon([(4,244),(117,155),(249,241),(237,257),(114,174),(17,259)],fill='#44505a');d.rectangle((44,246,210,297),fill='#aa7953')
for v in range(248,297,9):d.line((44,v,210,v),fill='#775038',width=2)
fit('ТЕКС',(20,14,105,27),'white','c');fit('СКИДКА',(486,37,233,38),'#294a76','r');fit('−70%',(474,85,374,83),'#284976','b');lines(['НА ТРЕТЬЮ','БАНКУ В ЧЕКЕ'],502,185,328,28,'#2b465e','r',9)
for i,(xx,co,n) in enumerate([(344,'#376b9d','ТЕКС'),(500,'#784a38','БИОТЕКС'),(665,'#285e99','ТЕКС')]):can(xx,263,147,157,co,'#dbe1e6',n,'ЗАЩИТА')
lines(['АНТИСЕПТИКИ,','КРАСКИ, ЭМАЛИ'],22,329,272,21,'#e9edf0','r',6);logo(24,386,.95,'#eaf3f7');place('roof',spots[6])
# 8. 2025 entrance-left offer. Exact headline, two different programs, terms and cards confirmed on panorama.
new('#f4f2e9');fit('ВЫБЕРИ СВОЮ ВЫГОДУ',(29,19,842,52),'#26353d','b');d.rounded_rectangle((24,91,431,409),12,'#72b7cf');d.rounded_rectangle((465,91,872,409),12,'#c6b8a7');fit('БОНУСЫ',(47,113,360,47),'white','b');fit('СКИДКИ',(489,113,360,47),'white','b');fit('Карта Доминго Бонус',(46,177,359,30),'#253642','r');lines(['Карта Доминго Профи','доступна для всех покупателей'],484,176,370,23,'#374049','r',6);fit('30%',(79,237,318,87),'#f4fcff','b');fit('7–9%',(501,237,333,87),'#f8f6f1','b');fit('ИЛИ',(409,206,81,39),'#27313a','i')
for j,(xx,yy,col) in enumerate([(59,333,'#d7e8eb'),(222,346,'#4289a9'),(621,342,'#edece8')]):
 d.rounded_rectangle((xx,yy,xx+181,yy+58),7,col,outline='#506271',width=2);logo(xx+10,yy+12,.57,'#344858' if j!=1 else '#e6f4f7');fit('Бонус' if j!=2 else 'Профи',(xx+50,yy+40,72,12),'#3b4d57' if j!=1 else '#f7fbfa','r')
place('benefit',spots[7])
# 3 distinct vertical footwear illustrations. Inspired by actual panorama: dusty grey/blue, 4 products vertically.
for idx in range(3):
 new('#c4c6c5',(220,426));grad((0,0,220,426),['#a8b2bc','#b8b8b6','#a2adb9'][idx],'#e1e2dd');d.rectangle((0,0,220,55),fill='#3d495b');fit('kari',(45,12,126,31),'#f1f0eb','b')
 # Draw authentic shoe silhouettes: toe/heel/sole and upper seam, varied angles.
 for i,col in enumerate((['#b97d47','#eeece5','#242b35','#35624e'],['#cfb097','#e6e2d9','#333839','#55745f'],['#a56b47','#d9dedb','#343943','#456750'])[idx]):
  x=14+(i%2)*14;y=70+i*81;w=176;h=58
  shoe=Image.new('RGBA',(202,92));sd=ImageDraw.Draw(shoe)
  sd.ellipse((14,67,194,81),fill=(59,69,74,65));pts=[(16,54),(35,46),(70,38),(87,12),(119,12),(133,25),(157,42),(184,51),(192,66),(176,72),(34,70),(16,63)]
  sd.polygon(pts,fill=col,outline='#53565a',width=2);sd.rounded_rectangle((16,62,191,73),6,fill='#524f4d' if i in (0,2,3) else '#a7a5a2');sd.line([(33,50),(73,43),(91,22),(119,22)],fill='#a59c91',width=2,joint='curve')
  for j in range(3):sd.line((85+j*10,33+j*3,106+j*10,35+j*3),fill='#d4c5b7',width=2)
  shoe=shoe.rotate(-13+((i+idx)%3)*13,resample=Image.Resampling.BICUBIC,expand=False);im.paste(shoe,(x,y),shoe)
 place('kari_portrait_'+str(idx),(16+idx*250,3594))
# Rio stickers: glass-mounted orange multicolor R I O bags, hours and pictograms; no burger menu.
for i in range(2):
 new('#23313b',(326,292));d.rounded_rectangle((22,20,304,230),14,outline='#e28b39',width=5)
 for j,c in enumerate(['#529b4d','#e4bc42','#bc513c']):
  x=64+j*64;d.rounded_rectangle((x,34,x+54,85),4,c);d.arc((x+14,21,x+40,51),0,180,'#e1decb',width=3);fit('РИО'[j],(x+13,44,32,31),'#efe9c9','b')
 fit('РЕЖИМ РАБОТЫ',(42,105,243,29),'#f1b35e','b');fit('08:00 — 22:00',(42,147,243,39),'#f0aa53','b');d.rectangle((68,202,258,208),fill='#edac62')
 for j in range(6):
  x=31+j*49;d.ellipse((x,239,x+39,279),outline='#d8873a',width=3);d.line((x+8,245,x+30,270),fill='#d8873a',width=2)
 place('rio_hours_'+str(i),(800+i*366,3594))
# Correct individual Sever sign details in existing UV slots; no atlas changes elsewhere.
new('#242626',(526,201));d.rectangle((25,34,217,104),outline='#cdb184',width=4);fit('DIVAN',(37,47,166,45),'#cdb184','c');fit('BOSS',(232,34,265,68),'#d0b381','r');fit('Сделано с любовью',(30,116,237,20),'#c5ad7f','r');fit('Мебельный салон 2 этаж',(34,153,435,25),'#cead73','r');place('boss')
new('#25323e',(448,124));# pale cutout sign with thin red embellishments
for i,w in enumerate(['Кальяна','Мама']):
 xx=12 if i==0 else 244;fit(w,(xx,37,222 if i==0 else 192,58),'#f7f5eb','i','#e0b0aa')
place('mom')
# MetroFitness 2025 red top strip is opening notice, not generic category.
a,b,uu,vv=uv['metro'];sx=round(a*N-.5);sy=round((1-b-vv)*N-.5);sw=round(uu*N)+1;sh=round(vv*N)+1
im=atlas.crop((sx,sy,sx+sw,sy+sh));d=ImageDraw.Draw(im);d.rectangle((274,0,sw-1,49),fill='#444348');fit('СКОРО ОТКРЫТИЕ',(284,7,375,34),'#b82f26','c');place('metro')
# Retain the prior approximate cinema art (small source details not legible).
atlas.save(ap,optimize=True);up.write_text(json.dumps(uv,ensure_ascii=False,indent=2));print('Updated unique tiles:',len(uv));
