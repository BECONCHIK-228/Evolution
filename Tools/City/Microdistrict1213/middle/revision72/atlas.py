"""Repaint only this building, including legible, reference-drawn storefronts. No map pixels."""
from PIL import Image,ImageDraw,ImageFont,ImageOps
from pathlib import Path
import math,sys,hashlib,random,re,json
P,O,Q=map(Path,sys.argv[1:4]); Q.mkdir(parents=True,exist_ok=True)
rel=Path('Game/Assets/City/Buildings/Middle12'); A=P/rel; B=O/rel; B.mkdir(parents=True,exist_ok=True)
S=P/'Tools/City/Microdistrict1213/middle/source'; tiles=json.loads((S/'tiles.json').read_text())
atlas=Image.open(A/'M12_Middle_Facades.png').convert('RGB'); rng=random.Random(72)
def col(c,d):return tuple(max(0,min(255,round(v+d))) for v in c)
# Mineral render, ochre-coated crown, olive loggia returns, limestone, granite base.
for k,c in {'cream':(202,177,150),'gold':(167,152,105),'ochre':(172,149,91),'pale':(227,220,192),'base':(143,102,83),'trim':(218,215,201),'frame':(232,232,224),'roof':(116,119,119),'pecan':(162,122,92),'shadow':(127,114,94),'dark':(64,53,48)}.items():
 i,j=tiles[k]; x=rng.random()*6
 tile=Image.new('RGB',(256,256));tile.putdata([col(c,rng.gauss(0,1.8)+.8*math.sin(a*.12+b*.08+x)) for b in range(256) for a in range(256)]);atlas.paste(tile,(i*256,j*256))
specs=[
 ('fri','FRIDAY','ПИВНОЙ РЕСТОРАН','#ab803b','#fff1d2','Georgia Bold'),
 ('flower','ЦВЕТЫ','','#f0d7cb','#d44c77','Georgia Bold'),
 ('pharma','аптека','', '#6ba944','#faf8da','Arial Bold Italic'),
 ('drive','777-454','НАБОР ВОДИТЕЛЕЙ','#eeeadc','#262a30','Arial Bold'),
 ('ox','ОКСФОРД','ЯЗЫКОВОЙ ЦЕНТР','#9b3334','#f8eaca','Georgia Bold'),
 ('wb','WILDBERRIES','','#f2eef0','#b52d79','Arial Bold'),
 ('ym','Я Маркет','','#da4336','#fffcdf','Arial Bold Italic'),
 ('drink','НАПИТКИ','','#343b3c','#ece1b7','Arial Narrow Bold'),
 ('sol','Солярий','','#e0c282','#974e4e','Georgia Italic'),
 ('lady','Леди','САЛОН КРАСОТЫ','#d19652','#fff1e0','Georgia Bold Italic'),
 ('dent2','УЛЫБКА на РАДУГЕ','ПРАВИЛЬНАЯ|СТОМАТОЛОГИЯ','#25418c','#fffdf2','Georgia Bold'),
 ('auto','АВТОСТАТУС','АВТОШКОЛА','#ede8dc','#762d2c','Arial Bold'),
 ('clinic','Поликлиническое','отделение № 3','#2c629a','#fff8e4','Arial Bold'),
 ('clinicp','Поликлиническое отделение №3','КЛИНИЧЕСКАЯ ПОЛИКЛИНИКА','#cebd94','#635a4c','Arial'),
 ('number','72','','#cab196','#619d84','Arial Bold'),
 ('plate','проспект Шахтёров','','#548c75','#f1f0df','Arial Bold')]
def font(name,size):return ImageFont.truetype('/System/Library/Fonts/Supplemental/'+name+'.ttf',int(size))
def line(draw,txt,cx,cy,mw,mh,fam,fg):
 if not txt:return
 size=mh
 while size>6:
  f=font(fam,size); box=draw.textbbox((0,0),txt,font=f);w=box[2]-box[0];h=box[3]-box[1]
  if w<=mw and h<=mh:break
  size-=1
 draw.text((cx-(box[0]+box[2])*.5,cy-(box[1]+box[3])*.5),txt,font=f,fill=fg)
for j,(bg,shade,curtain) in enumerate([('#91a4aa','#657d8a','#c1c4b8'),('#99a9b0','#748694','#ddd8c6'),('#a8b7b9','#829099','#b8c2c0'),('#899ca6','#607883','#c9c6af')]):
 pane=Image.new('RGB',(256,256),'#e1e2d9');dr=ImageDraw.Draw(pane); n=3 if j!=2 else 4
 for h in range(n):
  l=round(5+246*h/n);rr=round(5+246*(h+1)/n)-3
  dr.rectangle((l,5,rr,250),fill=shade);dr.rectangle((l+2,7,rr-2,247),fill=bg)
  if (h+j)%4==2:dr.rectangle((l+3,10,rr-3,72+8*j),fill=curtain)
  elif (h+j)%4==1:dr.rectangle((l+3,153,rr-3,246),fill=curtain)
  else:dr.rectangle((l+3,164,rr-3,246),fill=shade)
  dr.rectangle((l,151,rr,156),fill='#e0e1d7')
 x0,y0=tiles['log'+str(j)];atlas.paste(pane,(x0*256,y0*256))
glyph={}
author=atlas.copy();game=atlas.copy()
for i,(k,title,sub,bg,fg,face) in enumerate(specs):
 w,h=1024,256; im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im)
 if k=='dent2':
  line(d,'ПРАВИЛЬНАЯ',104,107,185,39,'Georgia Bold',fg);line(d,'СТОМАТОЛОГИЯ',104,155,190,39,'Georgia Bold',fg)
  line(d,title,551,132,667,126,face,fg)
  # Small drawn molar with split root and face; not a map icon.
  d.polygon([(888,75),(910,63),(927,66),(942,71),(955,64),(976,67),(990,83),(986,111),(973,141),(965,178),(956,183),(949,169),(943,148),(937,145),(928,166),(923,183),(913,185),(904,148),(894,122),(885,100)],fill=fg)
  for xx in (923,950):d.ellipse((xx-3,93,xx+3,100),fill=bg)
  d.arc((926,99,950,119),12,168,fill=bg,width=3)
 elif k in ('drive','auto'):
  line(d,sub,510,62,915,61,'Arial Bold',fg);line(d,title,512,163,930,129,face,fg)
 else:
  line(d,title,w*.5,103 if sub else 129,944,144 if sub else 171,face,fg)
  if sub:line(d,sub,w*.5,204,928,50,'Arial Bold',fg)
 if k=='number':
  # Balance a compact painted numeral to a near-square physical decal, not a wide signboard.
  d.rectangle((0,0,w,h),fill=bg);ff=font('Arial Bold',202);b=d.textbbox((0,0),'72',font=ff)
  crop=Image.new('RGB',(b[2]-b[0]+5,b[3]-b[1]+4),bg);ImageDraw.Draw(crop).text((2-b[0],2-b[1]),'72',font=ff,fill=fg);im=crop.resize((w,h),Image.Resampling.LANCZOS)
 xx=(i%4)*512;yy=1536+(i//4)*128
 uv=(xx+5,yy+4,xx+506,yy+123);glyph[k]=uv
 src=im.resize((502,120),Image.Resampling.LANCZOS)
 for tgt,part in [(author,src),(game,ImageOps.mirror(src))]:
  d2=ImageDraw.Draw(tgt);d2.rectangle((xx,yy,xx+511,yy+127),fill=bg); tgt.paste(part,(xx+5,yy+4))
(Q/'glyph.json').write_text(json.dumps(glyph));author.save(Q/'S72_Atlas_Author.png',optimize=True);game.save(B/'S72_Facade.png',optimize=True)
def guid(s):return hashlib.md5(('pAnos::raduga::72::'+s).encode()).hexdigest()
tg,mg=guid('atlas-v1'),guid('material-v1'); orig='M12_Middle_Facades_b622c6b522db'; m=A/'IntegrationMaterials'/f'{orig}.mat';target=B/'IntegrationMaterials'/'S72_Facade.mat';target.parent.mkdir(exist_ok=True)
(B/'S72_Facade.png.meta').write_text((A/'M12_Middle_Facades.png.meta').read_text().replace('a94f6031b2f3e476887429dfb2857440',tg))
target.write_text(m.read_text().replace(orig,'S72_Facade').replace('a94f6031b2f3e476887429dfb2857440',tg))
Path(str(target)+'.meta').write_text(Path(str(m)+'.meta').read_text().replace('4ff7b0aadcc8c4043a47b024d65dc22c',mg))
pref=(A/'Shakhterov72.prefab').read_text();assert pref.count('4ff7b0aadcc8c4043a47b024d65dc22c') in (0,2)
(B/'Shakhterov72.prefab').write_text(pref.replace('4ff7b0aadcc8c4043a47b024d65dc22c',mg))
