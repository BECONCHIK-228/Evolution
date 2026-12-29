"""Original illustrations of confirmed EXTERIOR signs, based on the supplied 2025 street photographs, not an image pasted onto the building. Vector-like drawing; atlas padding and separate graphics at native panel aspect."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageChops
import math, json,random,sys
OUT=Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)
F=Path('/System/Library/Fonts/Supplemental')
r=random.Random(818385); sizes={}; img=None
def start(w,h,top,bot,noise=0):
 global img,d,W,H
 W,H=w,h;img=Image.new('RGB',(w,h));d=ImageDraw.Draw(img)
 for y in range(h):
  t=y/max(h-1,1); d.line((0,y,w,y), fill=tuple(round(a+(b-a)*t) for a,b in zip(top,bot)))
 if noise:
  for _ in range(w*h//22):
   x=r.randrange(w);y=r.randrange(h);c=img.getpixel((x,y));j=r.randrange(-noise,noise+1);d.point((x,y),fill=tuple(max(0,min(255,a+j)) for a in c))
def write(s,box,face,color,align='center',rel=False,fit=False):
 l,t,rr,bb=box; f=ImageFont.truetype(str(F/face),200)
 bx=f.getbbox(s);m=Image.new('L',(bx[2]-bx[0]+16,bx[3]-bx[1]+16));ImageDraw.Draw(m).text((8-bx[0],8-bx[1]),s,font=f,fill=255);m=m.crop(m.getbbox()); maxwidth=rr-l; maxheight=bb-t
 # fit actual face incl ascenders and descenders; keep letter proportion.
 k=min(maxwidth/m.width,maxheight/m.height);m=m.resize((max(1,round(m.width*k)),max(1,round(m.height*k))),Image.Resampling.LANCZOS)
 if fit:
  # Constrain the face stretch; a long sign reads as spaced characters, not squashed lettering.
  if s=='КРАСОТКА':
   glyph=[f.getbbox(c) for c in s];can=Image.new('L',(round(m.width*1.25+(len(s)-1)*m.height*.72),m.height)); advance=0
   for c,b0 in zip(s,glyph):
    gm=Image.new('L',(b0[2]-b0[0]+4,b0[3]-b0[1]+4));ImageDraw.Draw(gm).text((2-b0[0],2-b0[1]),c,font=f,fill=255);gm=gm.crop(gm.getbbox());bw=max(1,round(gm.width*k*1.25));bh=max(1,round(gm.height*k));gm=gm.resize((bw,bh),Image.Resampling.LANCZOS);can.paste(gm,(round(advance),max(0,m.height-bh)));advance+=bw+m.height*.72
   m=can.crop(can.getbbox())
  else: m=m.resize((min(rr-l,round(m.width*(1.20 if s!='НОТАРИУС' else 1.10))),m.height),Image.Resampling.LANCZOS)
 x=round(l if align=='left' else (rr-m.width if align=='right' else (rr+l-m.width)/2));y=round((t+bb-m.height)/2)
 if rel: img.paste((50,40,34),(x+2,y+3),m.filter(ImageFilter.GaussianBlur(1.3)))
 img.paste(color,(x,y),m)
def save(n):
 img.save(OUT/(n+'.png'));sizes[n]=[W,H]
oldgold=(224,194,115);iv=(242,235,214);ruby=(163,44,37);dark=(53,34,32)
# Commission north. Thin gold ring and intertwined corner glyph rather than generic K disk.
start(1800,180,(171,53,43),(155,42,36),5);d.ellipse((23,13,176,166),outline=oldgold,width=8);d.ellipse((33,23,166,156),outline=(189,144,72),width=3)
d.line([(60,116),(60,65),(103,65),(103,115)],fill=oldgold,width=9);d.line([(88,110),(88,72),(139,72),(139,110)],fill=oldgold,width=8)
write('КомиссионТорг',(206,9,1662,113),'Georgia Bold.ttf',iv,'left',True,True);write('СЕТЬ КОМИССИОННЫХ МАГАЗИНОВ',(216,119,1530,161),'Arial Narrow Bold.ttf',iv,'left',False,True);save('commission')
# Shop-window signs seen in the photograph, no invented phone numbers, offers, or fine print.
start(330,490,(162,44,34),(135,30,27),8)
d.rectangle((5,5,324,484),outline=(187,85,59),width=3)
write('№1',(78,183,250,284),'Georgia Bold.ttf',(246,225,172));d.line((50,352,280,352),fill=(234,210,165),width=2)
write('БЕРЁМ',(12,363,318,415),'Georgia Bold.ttf',iv);write('ВСЁ!',(18,420,311,480),'Georgia Bold.ttf',iv);save('takeall')
start(160,500,(168,40,36),(125,31,34),6)
for i,c in enumerate('ДЕНЬГИ'):write(c,(29,9+i*80,132,80+i*80),'Georgia Bold.ttf',iv)
save('cash')
start(290,460,(174,54,49),(137,31,33),8);d.rectangle((6,7,283,452),outline=(199,93,76),width=3);write('0%',(6,84,284,239),'Georgia Bold.ttf',iv)
save('zero')
start(160,160,(156,55,43),(117,32,31));d.ellipse((4,4,155,155),fill=(166,55,43),outline=(227,206,169),width=4);write('24',(27,28,133,98),'Times New Roman Bold Italic.ttf',iv);write('часа',(21,95,142,134),'Georgia Italic.ttf',iv);save('24h')
# Triumf: silver gray band, slim warm script centered, salon identifier and fine crown.
start(2384,152,(101,104,101),(86,90,90),5);write('салон красоты',(52,83,650,126),'Georgia.ttf',(196,180,143),'right');write('Триумф',(680,13,1590,147),'SnellRoundhand.ttc',(225,217,193),'center',True,True)
c=(196,181,146);x=1614;y=30;d.line([(x,y+21),(x+19,y+47),(x+32,y+13),(x+52,y+47),(x+68,y+10),(x+85,y+47),(x+105,y+18),(x+92,y+59),(x+14,y+59),(x,y+21)],fill=c,width=3)
for xx,yy in ((x,y+18),(x+32,y+11),(x+68,y+8),(x+105,y+16)):d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=c)
save('triumf')
# Gold foil / marbled yellow panel at the cosmetics storefront, variegation grouped into broad patches.
start(2384,112,(195,147,35),(199,151,31)); noise=Image.frombytes('L',(196,14),bytes(max(0,min(255,round(r.gauss(128,46)))) for _ in range(196*14))).resize((W,H),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(6))
img=ImageOps.colorize(noise,(156,111,30),(224,187,45));d=ImageDraw.Draw(img)
d.line((0,H-6,W,H-6),fill=(156,44,31),width=6);write('КРАСОТКА',(280,8,1870,96),'Georgia.ttf',(139,42,28),'left',True,True);save('krasotka')
# 85: green horizontal metal fascia. Cream tall serif and narrow second line on main face, square plaque cast in front is separate.
def green(w,h):
 start(w,h,(36,67,54),(27,52,48),4)
 for y in range(10,h,16):d.line((0,y,w,y),fill=(46,76,59),width=3)
def kruger(w,h,small=False):
 green(w,h)
 if small:write('КРЮГЕР',(int(w*.05),int(h*.07),int(w*.94),int(h*.90)),'Times New Roman Bold.ttf',iv,'center',True)
 else:
  write('КРЮГЕР',(int(w*.08),int(h*.04),int(w*.54),int(h*.91)),'Times New Roman Bold.ttf',iv,'center',True)
  write('ФИРМЕННЫЙ МАГАЗИН',(int(w*.54),int(h*.43),int(w*.98),int(h*.90)),'Arial Narrow Bold.ttf',iv,'center',True)
kruger(2384,146);save('krugermain');kruger(1340,152,True);save('krugerside')
# Engraved tankard: original drawing from photographed badge, distinguish hoop, fluted glass, swan-neck handle and foam.
start(340,346,(219,218,206),(202,204,194),5);d.rectangle((4,4,335,341),outline=(51,64,55),width=7);ci=(51,54,49)
def line(a,w=3):d.line(a,fill=ci,width=w,joint='curve')
line([(80,116),(90,254),(104,267),(223,268),(234,256),(243,113)],5)
line([(82,136),(105,146),(220,146),(240,134)],4);line([(91,239),(107,247),(221,246),(235,239)],4)
for x in [103,119,136,155,176,196,216]:
 line([(x,153),(x+1,231)],2);line([(x+3,156),(x+4,226)],1)
for x,y,a in [(90,117,16),(111,105,19),(136,97,23),(163,98,19),(187,95,22),(207,105,19),(227,118,16)]:d.arc((x-a,y-a,x+a,y+a),167,372,fill=ci,width=3)
line([(240,143),(254,137),(268,139),(276,152),(270,192),(259,220),(237,226)],5);line([(242,156),(255,153),(263,158),(257,191),(249,207),(238,212)],3)
for y in [275,281]:line([(70,y),(245,y)],3)
save('tankard')
start(1470,145,(140,51,48),(117,41,43),4);WHT=(234,226,210);x,y=190,24
d.polygon([(x,y),(x+84,y),(x+79,y+57),(x+42,y+85),(x+8,y+62)],fill=WHT);d.polygon([(x+6,y+5),(x+78,y+5),(x+73,y+54),(x+42,y+77),(x+13,y+59)],fill=(144,52,49));d.line((x+19,y+60,x+62,y+16),fill=WHT,width=5)
write('НОТАРИУС',(311,18,1374,128),'Arial Narrow.ttf',WHT,'center',True,True);save('notary')
(OUT/'sizes.json').write_text(json.dumps(sizes))
