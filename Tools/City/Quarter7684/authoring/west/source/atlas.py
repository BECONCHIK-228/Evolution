"""Original paint & lettering atlas. No third-party photos embedded."""
from PIL import Image,ImageDraw,ImageFont
from west_fonts import name as font_path
import json,pathlib,math
base=pathlib.Path(__file__).resolve().parents[1]
(base/'models').mkdir(exist_ok=True)
W=2048; H=1024
im=Image.new('RGB',(W,H),(70,74,76));d=ImageDraw.Draw(im); spec={}
pal={'silver':'#B7BEC1','aluminium':'#CCD0D0','panel':'#C3C6C1','joint':'#777C78','deep':'#343B3E','rubber':'#292D2D','darkglass':'#3B4B50','glassA':'#55727A','glassB':'#657C81','glassC':'#53636D','bright':'#D9DAD4','sand':'#C1B5A2','sandA':'#C9BDA8','sandB':'#B6A998','sandC':'#C5B9A7','brown':'#898178','graphite':'#777775','plinth':'#686B69','concrete':'#B3B2A6','cream':'#E3E1D2','white':'#EEEEE4','warmwhite':'#EAE6D4','rail':'#545A5B','shadow':'#454B4B','green':'#309C2D','green2':'#4DAC34','lime':'#78BD33','yellow':'#EAC600','yellow2':'#F2CB20','orange':'#F57E13','marigold':'#FFC628','roof':'#CDCFCA','dirt':'#948B7B','skyglass':'#8A9DA7','red':'#B43F3D','black':'#292A2A','wood':'#86694F'}
for n,(k,col) in enumerate(pal.items()):
 x=16+(n%20)*48;y=12+(n//20)*48;d.rectangle((x,y,x+42,y+42),fill=col);spec[k]=[x+20,y+20,x+22,y+22]
fonts='/System/Library/Fonts/Supplemental/'
def font(f,n):return ImageFont.truetype(font_path(f),n)
def face(key,row,bg,segments,accent=None):
 x0=16+(row%2)*1015; y0=132+(row//2)*119;w=990;h=99
 if row>=10:x0=805;y0=750+(row-10)*66;w=1130;h=58
 loc=Image.new('RGB',(w,h),bg);q=ImageDraw.Draw(loc)
 if accent:accent(q,w,h)
 lengths=[q.textlength(s,font=font(f,72)) for s,c,f in segments]
 m=sum(lengths); factor=min(1.,(w-32)/m,(h-5)/65.)
 fs=round(72*factor)
 lengths=[q.textlength(s,font=font(f,fs)) for s,c,f in segments]
 x=(w-sum(lengths))/2
 for s,c,f in segments:
  ft=font(f,fs);q.text((x,h/2),s,font=ft,fill=c,anchor='lm',stroke_width=0);x+=q.textlength(s,font=ft)
 im.paste(loc,(x0,y0));spec[key]=[x0+1,y0+1,x0+w-2,y0+h-2]
def logo(q,w,h):
 for x in range(w):
  t=x/w;q.line([(x,0),(x,h)],fill=(int(201*(1-t)+98*t),int(43*(1-t)+53*t),int(124*(1-t)+140*t)))
face('bez',0,'#262725',[('Безумно.','#FF7623','Arial Bold'),(' Крутая шаурма','#F5F1E8','Arial')])
face('three',1,'#302D22',[('ТРИ БАТОНА','#F7D55B','Arial Narrow Bold')])
face('flower',2,'#633E55',[('ЦВЕТЫ','#F5E9E6','Arial Bold')])
face('optics',3,'#E7E1D0',[('Новая оптика','#44783C','Arial Bold')])
face('kolm',4,'#42362D',[('КОЛМАКОВСКИЕ','#EEE4C6','Arial Narrow Bold'),('   МЯСНЫЕ ДЕЛИКАТЕСЫ','#EEE4C6','Arial Narrow Bold')])
face('flower2',5,'#EBE0C8',[('ЦВЕТЫ','#926A30','Arial Bold')])
face('wb',6,'#C2B5A2',[('WILDBERRIES','#A43F82','Arial Bold')])
# Physical rose-to-violet edge-lit letters directly on the beige ACP, rather than the older fuchsia board.
x0,y0,x1,y1=spec['wb'];bw=x1-x0+1;bh=y1-y0+1
mask=Image.new('L',(bw,bh));mq=ImageDraw.Draw(mask);ft=font('Arial Bold',73)
mq.text((bw/2,bh/2),'WILDBERRIES',font=ft,anchor='mm',fill=255)
colour=Image.new('RGB',(bw,bh));cq=ImageDraw.Draw(colour)
for x in range(bw):
 t=max(0,min(1,(x/bw-.16)/.68));cq.line((x,0,x,bh),fill=(int(201*(1-t)+100*t),int(35*(1-t)+60*t),int(112*(1-t)+145*t)))
im.paste('#C2B5A2',(x0,y0,x1+1,y1+1));im.paste(colour,(x0,y0),mask)
face('pivo',7,'#F1EDE5',[('ПИВТОЧКА','#C63D41','Arial Black'),('  №1','#B43438','Arial Black')])
face('schedule',8,'#A23A83',[('WILDBERRIES   10:00 – 21:00','#F9EAF3','Arial Narrow Bold')])
face('marketHours',9,'#F0EEDA',[('МАРИЯ-РА     8:00 – 23:00','#3E6750','Arial Narrow Bold')])
face('skovoroda',10,'#9D3528',[('◉  СКОВОРОДОВНА','#F7E5CB','Arial Narrow Bold')])
face('brew',11,'#664836',[('ЩЕГЛОВСКИЙ ПИВОВАР','#F3E9D1','Arial Narrow Bold')])
face('apteka',12,'#2C7D89',[('✚   АПТЕКА','#F6F1E3','Arial Bold')])
face('1000',13,'#B2BBBB',[('1000','#355B7F','Arial Black'),('  ДЛЯ УДОБНОЙ ЖИЗНИ','#40618B','Arial Narrow Bold')])
# Unbranded dark aperture swatches with subtle daylight appearance, no painted-on foliage.
for j,(key,a,b) in enumerate([('pane1',(123,148,151),(65,80,81)),('pane2',(108,132,142),(51,63,70)),('pane3',(115,137,142),(62,73,71))]):
 x=16+j*240;y=750;w=198;h=240
 for r in range(h):
  k=r/(h-1); c=tuple(int(a[p]*(1-k)+b[p]*k) for p in range(3));d.line((x,y+r,x+w,y+r),fill=c)
 spec[key]=[x+2,y+2,x+w-2,y+h-2]
im.save(base/'models/WestStreetAtlas.png',optimize=True);json.dump(spec,open(base/'source/atlas-regions.json','w'))
