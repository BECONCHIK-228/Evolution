"""Original source pixels; no reference images sampled or redistributed."""
from pathlib import Path
import math,random,json,hashlib
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parents[3];P=D/'Game/Assets/City/Buildings/SilverSouth';P.mkdir(parents=True,exist_ok=True)
palette={'ivory':'e5dfcc','cream':'d8cab3','sand':'ccab89','stone':'a7978e','ruby':'a45442','terracotta':'b97255','rose':'bb8279','orange':'dd985e','ochre':'bd8748','maroon':'7e534e','roof':'787a80','flashing':'a8adb1','white':'ecece5','concrete':'b9b8b2','metal':'717e81','shadow':'39484a','mint':'a3c7ac','redcap':'9a4240','yellow':'e3ce83','blue':'669cc4','slateblue':'5585a5','indigo':'696b9f','coral':'e38d6c','violet':'8c73ae','charcoal':'45474b','brick':'ad6850','signBlue':'356e99','doorBrown':'715349'}
n=192;atlas=Image.new('RGB',(n*8,n*8));meta={}
for i,(k,h) in enumerate(palette.items()):
 rng=random.Random(i*171);col=tuple(bytes.fromhex(h));m=Image.new('RGB',(n,n));pix=[]
 for y in range(n):
  for x in range(n):
   z=rng.uniform(-2.0,2.0)+1.2*math.cos(x*.15+math.cos(y*.11))+.6*math.sin(y*.34)
   if k=='brick' and (y%12==1 or (x+(y//12)%2*19)%39==1):z+=10
   pix.append(tuple(max(0,min(255,round(c+z))) for c in col))
 m.putdata(pix);atlas.paste(m,(i%8*n,i//8*n));meta[k]=i
for j in range(32):
 i=32+j;k='glass'+str(j);r=random.Random(j+311);m=Image.new('RGB',(n,n));dr=ImageDraw.Draw(m);px=m.load();base=r.choice([(106,126,137),(126,140,148),(91,108,119),(143,153,155),(136,143,141)])
 for y in range(n):
  for x in range(n):
   reflection=(1-y/n)*12+3*math.sin(.041*x+.02*y)+r.random()*2
   px[x,y]=tuple(min(255,int(c+reflection)) for c in base)
 panes=2 if j<12 else 4 if j<24 else 5
 if j%3!=1:
  w=r.randint(34,84);off=1 if j%2 else n-w
  for x in range(max(0,off),min(n,off+w)):
   for y in range(8,n-8):
    val=(math.sin((x-off)*.34)+1)*7;v=px[x,y];px[x,y]=tuple(int(c*.65+(.35*(197+val))) for c in v)
 # black reveal and white painted mullion faces. 4px padded atlas edges.
 dr.rectangle([2,2,n-3,n-3],outline=(64,72,74),width=4);dr.rectangle([6,6,n-7,n-7],outline=(221,223,218),width=6)
 for z in range(1,panes):x=round(8+(n-16)*z/panes);dr.rectangle([x-2,9,x+2,n-10],fill=(222,223,218))
 if j>=12:dr.rectangle([9,54,n-10,58],fill=(222,223,219))
 if j in (20,21,23,26,29):dr.rectangle([8,124,n-9,n-9],fill=(194,201,200))
 atlas.paste(m,(i%8*n,i//8*n));meta[k]=i
atlas.save(P/'SilverSouthAtlas.png',compress_level=8)
(Path(__file__).parent/'tiles.json').write_text(json.dumps(meta))
