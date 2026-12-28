from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
R=Path(__file__).parent/'textures';F='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf';G='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';I='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf';C='/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf';CI='/usr/share/fonts/truetype/liberation2/LiberationSans-BoldItalic.ttf'
def fit(d,txt,box,col,pa=F):
 x,y,X,Y=box;h=Y-y;w=X-x;n=int(h*1.35)
 while n>5:
  f=ImageFont.truetype(pa,n);l,t,r,b=d.textbbox((0,0),txt,font=f)
  if r-l<=w and b-t<=h:break
  n-=1
 d.text((x+(w-r+l)/2-l,y+(h-b+t)/2-t),txt,font=f,fill=col)
red=(179,42,61);lime=(170,202,18);white=(245,244,235)
def hippo(d,x,y,w,h):
 # simple observed yellow-green hippo silhouette with blocky legs, tiny ear and eyes. Original geometry, no photo pixels.
 col=lime;d.rounded_rectangle((x,y+h*.14,x+w*.93,y+h*.72),radius=int(h*.14),fill=col);d.rounded_rectangle((x+w*.79,y+h*.18,x+w,y+h*.70),radius=int(h*.13),fill=col);d.ellipse((x+w*.48,y,x+w*.61,y+h*.29),fill=col);d.rectangle((x+w*.12,y+h*.60,x+w*.32,y+h),fill=col);d.rectangle((x+w*.53,y+h*.60,x+w*.72,y+h*.96),fill=col);d.rounded_rectangle((x-w*.045,y+h*.17,x+w*.06,y+h*.35),radius=6,fill=col);d.ellipse((x+w*.91,y+h*.27,x+w*.96,y+h*.38),fill=(59,74,20));d.ellipse((x+w*.52,y+h*.20,x+w*.56,y+h*.28),fill=(59,74,20))
# Exterior photos 2024/25: long red fascia, lime hippo and uppercase small universal shop text, white lowercase brand.
im=Image.new('RGB',(1400,300),red);d=ImageDraw.Draw(im);d.line((44,47,44,254),fill=(230,212,208),width=7);hippo(d,140,68,335,178);fit(d,'универсам',(830,42,1290,106),lime,G);fit(d,'бегемаг',(505,93,1350,266),white,C);im.save(R/'S81_begemag.png')
# Bakery fascia shares red field with white text, placed toward southern portion; main frontage text confirmed in pano.
im=Image.new('RGB',(2048,300),red);d=ImageDraw.Draw(im);fit(d,'Пекарня Тандыр',(65,82,1080,225),white,G);im.save(R/'S81_bakery.png')
# Papa sushi directional sign: exact photographed front sign 215-615, white PAPA and yellow SUSHI, white boxed arrow.
im=Image.new('RGB',(1000,356),(25,33,39));d=ImageDraw.Draw(im);fit(d,'ПАПА',(24,17,435,170),white);fit(d,'СУШИ',(447,17,794,170),(240,210,70));d.rounded_rectangle((25,192,490,320),radius=7,fill=white);fit(d,'☎ 215-615',(36,203,479,309),(27,34,41),F);fit(d,'суши, роллы',(510,199,811,245),white,G);fit(d,'ДОСТАВКА',(516,249,811,313),white,F);d.rounded_rectangle((833,89,966,258),18,fill=white);d.polygon([(851,155),(911,155),(891,131),(914,111),(954,175),(914,238),(891,216),(911,194),(851,194)],fill=(25,33,39));im.save(R/'S81_papa.png')
# Shop cards confirmed white serif/slab-letter appearance on red, with actual smaller phrase on the shop's own photo.
im=Image.new('RGB',(768,342),(190,41,47));d=ImageDraw.Draw(im);fit(d,'МЕЙТАН',(50,22,718,215),white,'/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf');fit(d,'Природная косметика Востока',(28,239,740,302),white,I);im.save(R/'S81_meitan.png')
# Red/magenta artistic fascia from Akvarelik card and panorama, compact script and white stylized brush/underline.
im=Image.new('RGB',(768,300),(171,23,71));d=ImageDraw.Draw(im);fit(d,'Акварелик',(43,54,722,226),white,I);d.line((92,220,310,237,675,209),fill=white,width=3);im.save(R/'S81_akvarelik.png')
# Small Rossko white italic wordmark, underline and check accent; long red fascia seen head-on in real storefront pictures.
im=Image.new('RGB',(2048,260),(178,25,26));d=ImageDraw.Draw(im);fit(d,'АВТОЗАПЧАСТИ',(254,52,1240,218),white,CI);fit(d,'ROSSKO',(1260,72,1680,207),white,CI);d.line((1352,207,1678,207),fill=white,width=6);d.line((1374,78,1394,93,1420,63),fill=white,width=4);im.save(R/'S81_rossko.png')
# Real bicycle rack small fascia.
im=Image.new('RGB',(640,180),(160,97,103));d=ImageDraw.Draw(im);hippo(d,22,34,118,90);fit(d,'Велопарковка',(153,32,621,146),white,G);im.save(R/'S81_bikerack.png')
# Lower shared measured block pattern, separate derived cool gray-beige upper material. Long block dimensions unchanged.
p=Path(__file__).parent.parent/'Shakhterov8183Yard/Quarter8183ComfortPavers.png';src=np.asarray(Image.open(p).convert('RGB')).astype(float);gray=src.mean(axis=2,keepdims=True);a=gray*.42+src*.58+np.array([-9,-6,-2]);Image.fromarray(np.uint8(a.clip(0,255))).save(R/'S81_comfort_pavers.png',optimize=True)
# Mild original tangent normal from brick joints.
h=Image.open(R/'S81_comfort_pavers.png').convert('L').filter(ImageFilter.GaussianBlur(.35));x=np.asarray(h,dtype=float)/255.;dx=(np.roll(x,-1,1)-np.roll(x,1,1))*2.5;dy=(np.roll(x,-1,0)-np.roll(x,1,0))*2.5;n=np.stack((-dx,dy,np.ones_like(x)),axis=2);n/=np.linalg.norm(n,axis=2)[:,:,None];Image.fromarray(np.uint8((n*.5+.5)*255)).save(R/'S81_comfort_pavers_normal.png',optimize=True)
