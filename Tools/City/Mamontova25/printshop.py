"""Print artwork and glazing UV tiles for the three FBXs. No photographs as inputs.
Run from the repo root with Python 3 + Pillow (macOS system fonts).
"""
import json
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path("work/Mamontova25")
out.mkdir(parents=True, exist_ok=True)
tiles = {}
W, K, R, B, Y, G = '#fffdf5', '#1d2430', '#cb2132', '#243890', '#ffd34a', '#76b842'
bold, italic, thin, heavy = 'Arial Bold', 'Georgia Bold Italic', 'Arial', 'Arial Black'


def tile(name, color, w=600, h=160):
    global canvas, d
    canvas = Image.new("RGB", (w, h), color)
    tiles[name] = canvas
    d = ImageDraw.Draw(canvas)


def label(s, x, y, w, h, color=W, font=bold, relief=True):
    face = ImageFont.truetype('/System/Library/Fonts/Supplemental/' + font + '.ttf', 180)
    a, b, c, e = face.getbbox(s)
    mask = Image.new('L', (c-a, e-b))
    ImageDraw.Draw(mask).text((-a, -b), s, font=face, fill=255)
    mask = mask.resize((int(w), int(h)), Image.Resampling.LANCZOS)
    if relief:
        canvas.paste('#151725', (x+2, y+4, x+2+w, y+4+h), mask)
    canvas.paste(color, (x, y, x+w, y+h), mask)


def circle(x, y, r, c):
    d.ellipse((x-r, y-r, x+r, y+r), c)


def dots(w, h, gap, c):
    for y in range(gap//2, h, gap):
        for x in range(gap//2, w, gap):
            circle(x, y, 3, c)


def multicolor(word, x, y, w, h):
    for i, char in enumerate(word):
        label(char, x+i*w, y+4*(i%2), w-4, h, [R,'#3b99e8',Y,'#f96132',G,'#ee4684'][i%6], heavy)


tile('film', '#263480', 720)
for i in range(17):
    for y in [10, 136]:
        d.rectangle((15+41*i, y, 35+41*i, y+13), '#bebedc')
label('КИНОТЕАТР', 32, 38, 656, 84, W, heavy)
tile('screen', '#408fca', 640, 384)
for i in range(380):
    d.line((0,i,640,i), (49+i//2,110+i//3,178+i//6))
for x,y,s in [(13,213,50),(235,185,90),(63,146,74),(385,236,36),(5,175,40)]:
    d.ellipse((x,y,x+s*2,y+s),'#c9e6f4')
d.polygon([(35,288),(340,201),(480,221),(359,280),(90,318)], '#152749')
d.polygon([(147,274),(349,219),(488,216),(340,246)], '#eeeeff')
for i in range(4):
    x=131+i*64
    circle(x,193-6*i,19,'#fa7043')
    d.polygon([(x-26,253-7*i),(x-17,211-6*i),(x+18,211-6*i),(x+40,239-6*i)],B)
label('ФАНТАСТИЧЕСКАЯ',44,25,427,44,K,heavy,False)
label('ЧЕТВЁРКА',110,80,330,43,K,heavy,False)
circle(534,76,57,B)
circle(534,76,48,'#bdddf6')
label('4',501,40,67,71,B,heavy,False)
label('В КИНО',470,299,139,26,B,italic,False)
label('С 9 АВГУСТА',363,337,246,30,B,italic,False)
for y in range(0,384,4):
    d.line((0,y,640,y),'#3a638d')

tile('five', '#da282e', 1100, 186)
for x in range(90,1100,145):
    d.line((x,0,x,186),'#b61f27',2)
d.line((0,117,1100,117),'#b61f27',2)
circle(147,98,78,'#8e1e27')
circle(145,93,78,W)
circle(145,93,69,R)
label('5',89,34,105,125,W,italic,False)
d.polygon([(116,41),(150,18),(198,16),(176,45),(150,58)],W)
d.polygon([(133,38),(161,23),(190,22),(168,42),(148,48)],G)
d.line([(251,57),(421,23),(596,47)],W,10)
label('Пятёрочка',270,54,713,100,W,'Trebuchet MS Bold Italic')
label('У Н И В Е Р С А М',758,26,226,20,W,bold,False)

tile('rbt','#181c23',1080,176)
dots(1080,176,15,'#596171')
d.rounded_rectangle((24,19,531,154),68,'#b7351c',W,5)
label('www.RBT.ru',57,52,441,70,W,heavy)
d.arc((394,40,509,143),268,350,W,5)
label('БЫТОВАЯ ТЕХНИКА',577,34,474,44,W,heavy)
label('И ЭЛЕКТРОНИКА',621,99,406,41,W,heavy)
tile('fix','#51833a')
for r,c in [(71,B),(65,G),(54,W)]:
    circle(114,79,r,c)
label('F',85,39,58,79,B,heavy,False)
label('FIX',202,45,165,83,B,heavy)
label('price',369,48,148,52,W,thin)
for i in range(3):
    circle(425+i*33,119,13,W if i<2 else B)
tile('mk','#ce246a')
d.rounded_rectangle((103,31,195,124),14,None,W,9)
label('м',123,61,52,34,W,heavy)
label('МАГНИТ',219,31,235,40)
label('КОСМЕТИК',219,88,296,40)
tile('bee',W)
d.rectangle((12,122,586,149),'#f4c314')
circle(88,74,55,'#ffb90a')
for i in [51,87]:
    d.arc((34,i-32,142,i+19),4,176,K,16)
label('Билайн',166,40,376,66,K,thin,False)
tile('clean','#2569a9')
label('ХИМЧИСТКА',53,26,484,61)
label('НЕМЕЦКАЯ МАРКА',152,103,299,30,W,'Arial Bold Italic')
tile('zone','#23274c',345)
label('GAME',19,21,232,48,Y,heavy)
label('ZONE',104,88,221,49,Y,heavy)
tile('kids','#152b69',345)
label('Г',12,17,71,121,G,heavy)
label('Г О Р О Д',107,16,198,30)
multicolor('ЕРОЕВ',68,51,53,60)
label('Д Е Т С К И Й   Ц Е Н Т Р',74,124,251,18)
tile('wald','#efecdf')
circle(76,80,61,'#416c57')
label('W',39,49,73,59,W,italic,False)
label('wiener wald',157,45,405,68,'#365341','Trebuchet MS Bold Italic',False)
tile('t2','#22242b')
label('t2',220,24,151,108,W,heavy)
d.rectangle((202,51,229,70),'#df2173')
tile('pharm',W)
for i,(s,c,l) in enumerate([('А П Т Е К А',R,W),('Э К О Н О М',Y,K),('К Л А С С А',G,R)]):
    d.rectangle((96,53*i,599,53*i+53),c)
    label(s,131,i*53+7,426,39,l,'Georgia Bold',False)
d.rectangle((36,43,60,117),G)
d.rectangle((12,68,84,92),G)
tile('curtain','#fcebd5')
d.polygon([(0,0),(131,0),(20,160),(0,160)],'#97243b')
label('Шторы',97,49,173,63,'#753334',italic,False)
label('ФИРМЕННЫЙ',307,12,271,31,R,bold,False)
label('АКАРА',325,58,222,39,'#246856',heavy,False)
label('ЗООМАГАЗИН',306,112,267,30,R,bold,False)
tile('flower','#361e2e',323)
for i in range(4):
    circle(59,79,47-i*10,('#922651','#c02370')[i%2])
label('Эделина',119,51,179,52,W,italic)
tile('meat','#3e312b',512,224)
for i,s in enumerate(['СВЕЖЕЕ МЯСО','КОЛБАСЫ','ДЕЛИКАТЕСЫ','СОБСТВЕННОГО','ПРОИЗВОДСТВА']):
    label(s,189,19+i*39,275,26)
circle(90,95,67,W)
d.rectangle((5,89,174,124),R)
label('МЯСО',26,95,127,23)

tile('hours','#794531',288,288)
d.arc((32,32,255,255),105,344,W,11)
d.polygon([(222,106),(258,130),(266,78)],W)
label('24',88,90,104,75,'#f4d791','Georgia Bold',False)
label('Ч А С А',87,172,110,24)
tile('point','#153e36',320,320)
circle(92,209,40,'#ed4a24')
for x in (93,174):
    d.line((x,82,x+80,227),'#fd5526',40)
    circle(x,82,20,'#fd5526')
    circle(x+80,227,20,'#fd5526')
tile('menu',K,534,408)
for i in range(3):
    x=8+i*176
    d.rectangle((x,6,x+165,401),'#392923')
    for j in range(3):
        y=18+j*128
        d.pieslice((x+28,y,x+127,y+57),180,360,'#f7ac4c')
        for k,c in enumerate([G,R,Y,'#995134','#e89935']):
            d.rounded_rectangle((x+27,y+30+8*k,x+128,y+39+8*k),4,c)
        label(['БУРГЕРЫ','КОМБО','ЗАВТРАКИ'][i],x+21,y+81,121,15)
        d.rectangle((x+35,y+105,x+109,y+107),W)
tile('limit','#293833',832,94)
for x in range(-24,861,47):
    d.polygon([(x,94),(x+18,94),(x+57,0),(x+39,0)],W)
d.rectangle((26,14,244,93),'#253732')
label('2.80',104,29,130,48,W,thin)
d.polygon([(39,26),(94,26),(66,73)],W)
for i,color in enumerate(['#932d64','#263f94']):
    tile('kari'+str(i), color,788,180)
    label('karı',37,38,343,112,W,'Trebuchet MS Bold')
    circle(355,30,18,W)
    d.arc((292,12,383,124),164,279,W,5)
    label(['ГИПЕР','K   I   D   S'][i],412,63,322,62,W,heavy)
    for j in range(3 if i else 9):
        circle(477+j*94 if i else 431+j*34,103 if i else 145,11,
               ['#9a2c69',G,'#fa5722'][j] if i else ['#df471c','#28a3dc',Y][j//3])
tile('familia','#674772')
label('familia',73,19,454,119,W,'Trebuchet MS')
tile('magnet','#434342')
d.rounded_rectangle((35,9,565,146),38,None,'#e3281b',9)
label('МАГНИТ',76,26,451,80,'#f33625',heavy)
label('У ДОМА',362,112,149,30,'#f33625',heavy)
tile('cheap','#ba3329',786,224)
for x in (74,710):
    circle(x,102,60,Y)
    d.arc((x-47,61,x+47,151),12,168,K,6)
    for i in [-19,19]:
        circle(x+i,84,7,K)
label('СМЕШНЫЕ ЦЕНЫ',160,17,465,52,W,heavy)
label('ОДЕЖДА И ОБУВЬ',154,91,334,32)
label('ДЛЯ ВСЕХ',501,91,137,32,Y)
label('НАДОЕЛО ВЫБИРАТЬ, ВЫГОДНО ПОКУПАТЬ',86,174,616,25)
tile('metro','#444348',674,173)
label('СПОРТ-КЛУБ',291,9,285,37,R,heavy)
label('МетроFitness',66,59,555,91,Y,'Trebuchet MS Bold')
tile('bright','#35383b')
label('Ярче!',23,40,199,89,G,italic)
d.line((71,141,200,125),G,5)
label('ПРОДУКТЫ',257,26,241,40)
label('КАЖДЫЙ ДЕНЬ',257,90,306,39)
tile('jungle','#352845',450,185)
label('ДЕТСКИЙ ЦЕНТР',68,10,306,31)
multicolor('ДЖУНГЛИ',9,60,62,99)
tile('farma',W,440,185)
d.rounded_rectangle((24,57,79,112),10,None,R,5)
label('ФАРМАКОПЕЙКА',92,58,327,35,R,heavy,False)
label('аптечный магазин',174,112,229,22,R,thin,False)
tile('linen','#b61f50',433,186)
label('Мир',37,16,207,80,'#f7cc75',italic)
label('белья',152,88,247,83,'#f7cc75',italic)
tile('boss','#2a2827',526,201)
d.rectangle((31,39,233,106),outline='#c2a15b',width=4)
label('BOSS',260,28,228,70,'#e8c260',thin)
label('Сделано с любовью',35,114,234,17,'#e8c260',thin)
label('Мебельный салон  2 этаж',45,154,431,29,'#e8c260')
tile('mom','#1a2636',448,124)
label('КАЛЬЯН МАМА',12,33,420,65,W,'Comic Sans MS Bold')
tile('market','#172334',448,124)
circle(53,61,45,R)
label('Я',32,31,43,59)
label('М',94,28,80,62,Y,italic)
label('Маркет',184,27,249,73,W,'Arial Bold Italic')
tile('flowerdoor','#292627')
label('ОРХИДЕЯ',17,39,265,54,'#fde7c1')
label('ЦВЕТЫ',352,39,219,54)
for num in ['87','89','89А']:
    tile(num,'#164284',372,96)
    label(num,12,18,91,62)
    label('проспект',128,11,205,20)
    label('ШАХТЁРОВ',116,40,243,37)

# Advertising canvases above the car park. Small copy is omitted where obscured.
def advert(key,bg):
    tile(key,bg,600,300)
    d.rectangle((0,259,600,300),W)
    for j,c in enumerate([B,R,'#fc7213',G]):
        x=428+j%2*21
        y=266+j//2*14
        d.rectangle((x,y,x+18,y+11),c)
    label('ДОМИНГО',476,271,111,17,'#3b4e60',heavy,False)

advert('paint','#c7e0f3')
d.rectangle((0,149,600,259),'#233b78')
label('Euro Power 7',26,78,263,51,B,'Georgia Bold',False)
d.polygon([(382,101),(338,22),(408,79),(429,10),(461,64),(532,20),(496,128)],R)
for x,y in [(333,12),(426,6),(540,14)]:
    circle(x,y,6,R)
d.rounded_rectangle((355,95,529,231),20,'#23294b',W,4)
d.rectangle((359,102,524,129),R)
label('Euro Power 7',367,149,149,27,W,'Georgia Bold')
advert('knauf','#e3edf6')
label('ГИПСОВАЯ ШТУКАТУРКА',14,34,364,27,K,bold,False)
label('КНАУФ-РОТБАНД',14,76,293,27,K,bold,False)
d.rectangle((0,119,330,150),'#438dba')
label('Подходит для любых комнат',23,126,287,17)
for x,y in [(358,46),(419,23),(470,62)]:
    d.polygon([(x,y),(x+77,y-7),(x+101,253),(x+15,251)],W)
    d.rectangle((x+8,y+65,x+79,y+95),R)
    label('РОТБАНД',x+11,y+74,66,12)
advert('decor','#482d39')
label('КРАСКИ',29,41,284,50)
label('CAPAROL',31,108,235,43)
for i,c in enumerate(['#c54462','#6ca581','#ea9463']):
    x=323+i*76
    y=48+i*42
    d.rounded_rectangle((x,y,x+103,y+115),9,c,W,4)
    d.rectangle((x+2,y+22,x+99,y+70),'#332439')
advert('roof','#e8f1f8')
d.rectangle((0,0,314,258),'#35547c')
for i in range(2):
    x=6+i*118
    y=86+i*37
    d.rectangle((x+20,y,x+182,y+106),'#efc7a6')
    d.polygon([(x,y),(x+81,y-67),(x+200,y-67),(x+218,y+4)],'#6c4037')
    d.polygon([(x+20,y),(x+81,y-47),(x+138,y)],W)
    for j in range(3):
        d.rectangle((x+36+44*j,y+18,x+62+44*j,y+59),'#3d5267')
label('СКИДКА',360,47,193,35,B,heavy,False)
label('−70%',325,103,251,86,B,heavy,False)
label('НА ЧЕРЕПИЦУ',355,209,207,21,K,bold,False)
for key,title,base,accent in [('benefit','ВЫБЕРИ СВОЮ ВЫГОДУ','#4595bc','#d2462c'),
        ('delivery','ДОСТАВКА НА ДОМ','#569bc4','#638252'),
        ('garden','САД И ОГОРОД','#83b142','#de6726'),
        ('bonus','БОНУСНАЯ КАРТА','#eb7a35','#518eb1')]:
    advert(key,'#eaf0ee')
    d.rectangle((0,0,599,68),base)
    label(title,27,15,546,40)
    for j,c in enumerate([accent,base,accent]):
        x=22+190*j
        d.rounded_rectangle((x,89,x+169,227),8,c)
        d.rectangle((x,118,x+169,133),K)
        d.rectangle((x+20,153,x+51,177),'#efd5a1')
        for k in range(3):
            d.line((x+20,195+k*6,x+123,195+k*6),W,2)


# Reflections painted in long strips, so adjacent panes share a continuous horizon.
rng = random.Random(89)
for n in range(2):
    tile('glass'+str(n),'#263a4e',1536,544)
    for y in range(544):
        t = 1-y/544
        d.line((0,y,1536,y),(int(26+30*t),int(35+44*t),int(41+64*t)))
    for i in range(8):
        x=rng.randint(-140,1490)
        y=rng.randint(115,292)+80*n
        d.rectangle((x,y,x+197,441),'#2d3844')
        for u in range(x+4,x+190,21):
            d.rectangle((u,y,u+1,428),'#39434d')
            for v in range(y+13,411,26):
                d.rectangle((u,v,u+12,v+15),rng.choice(['#202e39','#263443','#35414d']))
                d.line((u,v,u+13,v),'#484e54',2)
    for i in range(130):
        circle(rng.randrange(1536),rng.randint(365,443),rng.randint(9,43),rng.choice(['#1a2e32','#1c3234','#233639']))
    d.rectangle((0,437,1536,544),'#293136')
    for i in range(9):
        x=rng.randrange(1536)
        d.polygon([(x,520),(x-40,520),(x-80,481),(x-59,481)],'#414748')
    for x in range(0,1536,128):
        d.rectangle((x,0,x+6,543),'#17212b')
        for y in [196,365]:
            d.rectangle((x+15,y,x+105,y+3),'#76766a')
        d.polygon([(x,0),(x+34,0),(x+126,410),(x+127,509)],'#354454' if n else '#2c3b49')

palette = dict(white='fffdf6',cream='ead599',silver='b7bdc2',metal='7f8a93',slate='48566a',
    frame='29323a',black='151e25',sand='c2bab0',blue='19428b',navy='152a53',
    yellow='faba19',red='d22c33',green='13724a',lime='64b438',wine='922938',
    orange='eb5925',rust='b94420',graphite='34413f',wood='975135',brown='613825',
    mint='438363',spruce='205744',stone='82766c',grey='9c9b9b',peach='c08557',
    ash='dee0de',pink='da4472',light='e6bc71')
for key,hexcode in palette.items():
    tile(key,'#'+hexcode,48,48)
for name,c,line in [('oak','#975539','#78412b'),('siding','#eb6027','#cf5021'),
                    ('greenwall','#17774c','#146843'),('mesh','#997c6d','#886e60')]:
    tile(name,c,512,256)
    for y in range(1,256,7 if name=='oak' else 5):
        d.line((0,y,512,y),line)
        if name=='oak':
            x=rng.randrange(400)
            d.line((x,y+3,x+rng.randint(25,150),y+3),'#ab6648')
    if name=='mesh':
        for x in range(0,512,4):
            d.line((x,0,x,256),'#837972')
# Pack with edge extrusion to keep mipmaps clean at a distance.
atlas=Image.new('RGB',(4096,4096),'#64676a')
uv={}
x=y=row=0
pad=12
for key,img in sorted(tiles.items(),key=lambda item:-item[1].height):
    w,h=img.size
    if x+w+2*pad>4096:
        x=0
        y+=row
        row=0
    assert y+h+2*pad<=4096, key
    row=max(row,h+2*pad)
    for i in (-1,0,1):
        for j in (-1,0,1):
            a,b,u=[(0,w,w),(w-1,w,pad),(0,1,pad)][i]
            e,f,v=[(0,h,h),(h-1,h,pad),(0,1,pad)][j]
            atlas.paste(img.crop((a,e,b,f)).resize((u,v)),(x+[pad,pad+w,0][i],y+[pad,pad+h,0][j]))
    uv[key]=[(x+pad+.5)/4096,1-(y+pad+h-.5)/4096,(w-1)/4096,(h-1)/4096]
    x+=w+2*pad
print(len(uv),'tiles, height',y+row)
atlas.save('Game/Assets/City/Buildings/Mamontova25.png')
(out/'uv.json').write_text(json.dumps(uv))

