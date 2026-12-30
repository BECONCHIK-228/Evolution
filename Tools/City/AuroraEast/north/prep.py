"""Generate cadastral room-to-street orientation and texture assets from a distinct facade palette."""
from pathlib import Path
from math import *
import json,re
D=Path(__file__).resolve().parents[1]
SG=Path.home()/'Evolution-Git/Tools/City/Microdistrict1213/north/source'
# Based on our previous project kit, but different shades and new signage for this block, not copied photography.
src=(SG/'atlas.py').read_text().replace('S=160','S=256').replace("colors={'cream':(220,208,174)","colors={'cream':(217,207,181)").replace("'red':(174,77,62)","'red':(121,71,68)").replace("'rose':(180,140,132)","'rose':(148,68,71)").replace("'clay':(207,133,98)","'clay':(223,156,111)").replace("'pale':(230,223,203)","'pale':(221,220,210)").replace("'amber':(213,154,99)","'amber':(167,85,54)").replace("'rust':(183,108,76)","'rust':(164,93,69)").replace("'sand':(195,174,139)","'sand':(214,191,153)").replace("'ivory':(229,225,209)","'ivory':(241,238,222)")
p=src.index("r.joinpath('assets/Textures")
src=src[:p]+"""for key,label,fg,bg in [('num10','10',(228,228,228),(45,75,105)),('num14','14',(54,64,69),(221,211,182)),('clinic','АРХИДЕНТ',(246,248,255),(39,64,142)),('planet','ПЛАНЕТА   ДЕТСТВА',(229,175,59),(212,203,177))]:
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
"""
(D/'source/atlas.py').write_text(src)
b=(SG/'build.py').read_text();prim=b[b.index('def uv('):b.index('class Build:')];prim=prim[:prim.index('def painted(')]+prim[prim.index('def entrance('):];(D/'source/primitives.py').write_text(prim)
# Raw input from address card and corrected projection on section (centroids of different wings cannot be used as doors).
for d in json.loads((D/'source/footprints.json').read_text()):
 s=(D/('refs/'+d['name']+'.html')).read_text();i=s.index('"entrances":')+12;e=json.JSONDecoder().raw_decode(s[i:])[0]
 if d['name']=='10':
  out=[]
  for k in e:
   if not k.get('name','').isdigit():continue
   n=int(k['name']);lon,lat=k['coordinates'];x=(lon-d['lon'])*111320*cos(radians(55.387));y=(lat-d['lat'])*111320
   edge=10 if n in [1,2] else 7 if n in [3,4,5,6] else 6
   a=d['rings'][0][edge];b=d['rings'][0][(edge+1)%len(d['rings'][0])];dx,dy=b[0]-a[0],b[1]-a[1];L=hypot(dx,dy);f=((x-a[0])*dx+(y-a[1])*dy)/L**2
   f=min(1-2.95/L,max(2.95/L,f));out.append(dict(index=n,edge=edge,t=round(f,5)))
  data=json.loads((D/'source/doors.json').read_text());data['10']=out;data['10A']=[dict(index=1,edge=7,t=.44)];(D/'source/doors.json').write_text(json.dumps(data,indent=2))
