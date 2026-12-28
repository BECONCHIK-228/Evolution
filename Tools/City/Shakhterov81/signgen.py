"""Draw original vector-like sign panels matching observed public 2025 shop signs. No copied photo texture."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
D=Path(__file__).parent/'textures';D.mkdir(exist_ok=True)
F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';COND='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf';ITAL='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-BoldOblique.ttf';SER='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf'
def make(name,w,h,bg):return Image.new('RGB',(w,h),bg)
def textfit(im,label,box,fill,font=F,align='center',stroke_width=0,stroke_fill=None):
 d=ImageDraw.Draw(im);x0,y0,x1,y1=box;h=y1-y0;w=x1-x0
 n=max(5,int(h*1.16))
 while n>5:
  f=ImageFont.truetype(font,n);l,t,r,b=d.textbbox((0,0),label,font=f,stroke_width=stroke_width)
  if r-l<=w and b-t<=h:break
  n-=1
 x=x0+(w-(r-l))/2-l if align=='center' else x0-l; y=y0+(h-(b-t))/2-t
 d.text((x,y),label,font=f,fill=fill,stroke_width=stroke_width,stroke_fill=stroke_fill)
def save(im,name):im.save(D/('S81_'+name+'.png'),optimize=True)
# 81B north/south ordering from 2025 panorama. Physical widths are calculated from camera bearings.
im=make('papa',768,176,(33,34,32));textfit(im,'ПАПА',(24,17,300,91),(243,237,217),COND);textfit(im,'СУШИ',(300,17,583,91),(235,202,79),COND);textfit(im,'216-615',(25,106,492,154),(242,238,223),COND);d=ImageDraw.Draw(im);d.rounded_rectangle((648,37,739,137),22,fill=(229,226,218));d.line((665,88,717,88),fill=(34,33,32),width=10);d.line((696,65,717,88,696,111),fill=(34,33,32),width=10,joint='curve');save(im,'papa')
im=make('komfort',1024,180,(211,204,186));textfit(im,'КОМФОРТ',(20,5,1000,105),(157,27,22),COND,stroke_width=2,stroke_fill=(129,36,32));textfit(im,'ТОРГОВЫЙ КОМПЛЕКС',(22,112,763,165),(54,85,129),COND);textfit(im,'OZON',(790,116,1005,160),(41,42,37),ITAL);save(im,'komfort')
im=make('meitan',512,216,(167,43,38));textfit(im,'МЕЙТАН',(10,10,502,132),(245,234,222),REG);textfit(im,'натуральная косметика',(18,145,494,194),(245,221,214),REG);save(im,'meitan')
im=make('directory',512,216,(38,63,105));textfit(im,'ФОТО',(12,12,168,91),(248,245,232),COND);textfit(im,'ПЕЧАТЬ',(12,92,168,162),(242,240,229),COND);d=ImageDraw.Draw(im);d.line((184,8,184,207),fill=(215,216,215),width=3)
for i,t in enumerate(['ПЕЧАТЬ','КОПИИ','ФОТО НА','ДОКУМЕНТЫ']):textfit(im,t,(195,8+i*50,500,53+i*50),(232,234,225),COND,align='left')
save(im,'directory')
im=make('akvarelik',512,216,(163,30,31));textfit(im,'АКВАРЕЛИК',(10,38,502,127),(246,235,222),REG);d=ImageDraw.Draw(im);d.line([(55,164),(138,144),(252,155),(352,130),(456,158)],fill=(234,187,172),width=3);save(im,'akvarelik')
im=make('rossko',2048,220,(170,24,21));textfit(im,'АВТОЗАПЧАСТИ',(280,46,1040,163),(243,241,232),ITAL);textfit(im,'ROSSKO',(1055,63,1315,152),(244,241,229),ITAL,stroke_width=1,stroke_fill=(90,55,47));save(im,'rossko')
# Glass decal artwork observed diagonal red graphic for Rossko windows, no invented phone numbers.
im=make('rossko_window',512,512,(42,43,41))
for j in range(4):
 block=Image.new('RGB',(256,256),(45,45,43)); d=ImageDraw.Draw(block); red=(174+j*3,37+j*2,30+j*2)
 if j==0:d.polygon([(0,0),(110,0),(256,144),(256,224)],fill=red)
 elif j==1:d.polygon([(0,170),(147,0),(235,0),(0,256)],fill=red)
 elif j==2:d.polygon([(12,0),(117,0),(256,146),(256,239)],fill=red);d.polygon([(0,202),(0,256),(65,256)],fill=red)
 else:d.polygon([(3,0),(69,0),(256,127),(256,206)],fill=red);d.polygon([(0,213),(62,256),(0,256)],fill=red)
 white=(223,226,217)
 for i,(cx,cy) in enumerate([(44,44),(104,104),(169,169),(217,219)]):
  if j%2:cy=255-cy
  k=(i+j)%4
  if k==0:
   d.ellipse((cx-13,cy-13,cx+13,cy+13),outline=white,width=2);d.ellipse((cx-5,cy-5,cx+5,cy+5),outline=white,width=2);d.line((cx-9,cy,cx+9,cy),fill=white,width=1)
  elif k==1:
   d.polygon([(cx-13,cy-7),(cx+6,cy-7),(cx+15,cy+1),(cx+6,cy+7),(cx-13,cy+7)],outline=white);d.line((cx-7,cy-3,cx-7,cy+3),fill=white,width=2)
  elif k==2:
   d.line((cx-12,cy-10,cx-12,cy+10,cx+12,cy+10,cx+12,cy-10,cx-12,cy-10),fill=white,width=2);d.line((cx-6,cy-6,cx+6,cy+6),fill=white,width=2)
  else:
   for off in (-7,0,7):d.line((cx-11,cy+off,cx+11,cy+off),fill=white,width=2)
 im.paste(block,((j%2)*256,(j//2)*256))
save(im,'rossko_window')
# 81 actual signs in 2025 panorama.
im=make('moyatsena',1024,220,(232,194,44));textfit(im,'магазин',(28,19,335,87),(155,28,30),COND);textfit(im,'МОЯ ЦЕНА',(24,84,925,198),(157,32,28),F);d=ImageDraw.Draw(im);d.polygon([(960,64),(994,23),(1017,63),(1000,74),(1000,167),(960,167)],fill=(176,40,38));save(im,'moyatsena')
im=make('gratsiya',512,164,(103,40,57));textfit(im,'Грация',(12,15,500,147),(235,218,191),SER);save(im,'gratsiya')
im=make('cson',768,180,(38,70,126));textfit(im,'ЦСОН',(19,20,749,158),(230,228,216),COND);save(im,'cson')
for name,title in [('81addr','ШАХТЁРОВ 81'),('81aaddr','ШАХТЁРОВ 81А'),('81baddr','ШАХТЁРОВ 81Б'),('81vaddr','ШАХТЁРОВ 81В')]:
 im=make(name,512,128,(49,86,125));textfit(im,title,(13,10,499,117),(239,240,226),COND);save(im,name)
# Southern low commercial gallery, bakery name legible in independent 2025 panorama.
im=make('bakery',768,200,(103,40,44));textfit(im,'Пекарня Тандыр',(21,24,747,177),(244,229,206),COND);save(im,'bakery')
