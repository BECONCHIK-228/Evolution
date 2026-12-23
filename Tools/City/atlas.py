"""Generate the actual in-game atlas texture and a desktop contact sheet."""
import sys,json,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from city import RES,load,parts,width,bridge
S=3
def font(size,bold=False):
    fil='Arial'+(' Bold' if bold else '')+'.ttf'
    file=Path('/System/Library/Fonts/Supplemental')/fil
    if not file.exists():file=Path('C:/Windows/Fonts')/('arialbd.ttf' if bold else 'arial.ttf')
    return ImageFont.truetype(str(file),round(size*S))
d=load(sys.argv[1])
meta=json.loads((RES/'District.json').read_text(encoding='utf8'))
sky='#131f27';ink='#101b23'; white='#f3f1e7';faded='#9faeb3'; gold='#ffbd60';aqua='#6cdac2'
west,south,east,north=d['extent']
def xy(x,z):return round((x-west)/(east-west)*1000*S),round((north-z)/(north-south)*1000*S)
def pts(seq):return [xy(x,z) for x,z in seq]
im=Image.new('RGB',(1000*S,1000*S),'#24323a')
c=ImageDraw.Draw(im)
for k,fill in [('park','#234a40'),('water','#22557a'),('building','#46535b')]:
    for f in d['items']:
        if f['kind']!=k:continue
        for g in parts(f['geom']):
            c.polygon(pts(g.exterior.coords),fill)
            for r in g.interiors:c.polygon(pts(r.coords),'#24323a')
# The old disconnected bridge is a landmark, outside the road network.
c.polygon(pts(d['bridges']['369587086']),'#948775')
c.polygon(pts(d['bridges']['374798338']),gold)
routes=['проспект Шахтёров','улица Серебряный Бор','Кузнецкий мост']
sort=[]
for f in d['items']:
    if f['kind']!='road':continue
    t=f['tags'];r=t.get('name','')
    route=r in routes or (bridge(f) and t['highway']=='primary' and f['geom'].length>400)
    main=t['highway'].removesuffix('_link') in ('motorway','trunk','primary','secondary','tertiary')
    path=t['highway'] in ('path','footway','steps','track')
    sort.append((3 if route else 2 if main else 0 if path else 1,f))
for group,f in sorted(sort,key=lambda a:a[0]):
    for g in parts(f['geom'],'LineString'):
        col=['#44595f','#65767e','#a6b1b1',gold][group]
        if f['tags'].get('name')=='улица Серебряный Бор':col=gold
        c.line(pts(g.coords),col,round([.45,.95,1.9,2.25][group]*S),joint='curve')
def label(x,z,text,sz,clr,stroke='#1c2a30'):
    c.text(xy(x,z),text,fill=clr,font=font(sz,True),anchor='mm',stroke_width=S*2,stroke_fill=stroke)
label(-230,-975,'РУДНИЧНЫЙ БОР',16,'#99c9a7','#234a40')
label(2850,1220,'СЕРЕБРЯНЫЙ БОР',13,'#99c9a7')
label(0,-2870,'Т  О  М  Ь',22,'#95c9ef','#22557a')
label(-3080,1950,'РУДНИЧНЫЙ',17,'#809398')
label(-3080,1770,'РАЙОН',17,'#809398')
def dot(x,y,i):
    c.ellipse((x-20*S,y-20*S,x+20*S,y+20*S),ink)
    c.ellipse((x-16*S,y-16*S,x+16*S,y+16*S),gold)
    c.text((x,y),str(i),font=font(19,True),fill=ink,anchor='mm')
for stop in meta['stops']:
    x,y=xy(stop['x'],stop['z'])
    c.ellipse((x-2*S,y-2*S,x+2*S,y+2*S),aqua)
for i,p in enumerate(meta['spawns'],1):
    x,y=xy(p['x'],p['z']);dot(x,y,i)
def text(x,y,s,sz,col=white,bold=False,anchor='la'):
    c.text((x*S,y*S),s,font=font(sz,bold),fill=col,anchor=anchor)
def rect(x,y,w,h,fill):c.rectangle((x*S,y*S,(x+w)*S,(y+h)*S),fill=fill)
rect(28,935,116,43,sky)
text(86,942,'500 м',13,white,True,'ma')
bar=round(500*1000/(east-west))
rect(86-bar/2,965,bar,2,white)
rect(86-bar/2,960,2,6,white)
rect(84+bar/2,960,2,6,white)
text(955,33,'С',17,white,True,'ma')
c.polygon([(955*S,55*S),(945*S,82*S),(955*S,76*S),(965*S,82*S)],fill=white)
im.resize((2048,2048),Image.Resampling.LANCZOS).save(RES/'Atlas.png')
poster=Image.new('RGB',(1500*S,1000*S),sky);poster.paste(im,(500*S,0));c=ImageDraw.Draw(poster)
text(45,42,'pAnos',34,white,True);text(155,43,'evolution',33,gold)
text(45,135,'КЕМЕРОВО     /     01',16,aqua,True)
text(43,173,'Рудничный',60,white,True);text(43,235,'район',60,white,True)
text(46,325,'12 × 12 км     •     Лето     •     0.0.2',19,faded)
rect(45,390,405,1,'#34444c')
text(45,426,'ТОЧКИ БЫСТРОГО ПЕРЕХОДА',15,aqua,True)
for i,p in enumerate(meta['spawns'],1):
    y=445+i*44;dot(63*S,y*S,i);text(104,y,p['name'],24,white,True,'lm')
text(48,736,"●   Остановки",16,aqua)
rect(45,765,405,1,'#34444c')
text(45,785,format(meta['stats']['buildings'],',').replace(',',' '),34,white,True);text(244,785,format(meta['stats']['roads'],',').replace(',',' '),34,white,True)
text(46,834,'здания',18,faded);text(245,834,'отрезка дорог',18,faded)
text(45,921,'© OpenStreetMap contributors  ·  ODbL 1.0',15,faded)
text(45,949,'openstreetmap.org/copyright',15,faded)
poster.resize((1800,1200),Image.Resampling.LANCZOS).save(sys.argv[2])
