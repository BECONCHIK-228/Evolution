"""4096x4096 original botanical atlas rendered at native resolution."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,math,random,json
from pathlib import Path
D=Path(__file__).resolve().parents[1];O=D/'output';N=1024
rng=np.random.default_rng(41193);random.seed(41193);A=Image.new('RGB',(4096,4096));tiles={}
def place(n,im):
 i=len(tiles);tiles[n]=i;A.paste(im,((i%4)*N,(i//4)*N))
def grain(rgb,amp=5):
 hi=rng.normal(0,amp,(N,N));lo=(np.asarray(Image.fromarray(np.uint8(np.clip(rng.normal(128,26,(96,96)),0,255))).resize((N,N),Image.Resampling.BICUBIC)).astype(float)-128)*.16
 return Image.fromarray(np.clip(np.array(rgb)[None,None,:]+(hi+lo)[:,:,None],0,255).astype(np.uint8))
soil=grain((77,59,39),8);d=ImageDraw.Draw(soil);r=random.Random(44)
for j in range(6000):
 x,y=r.randint(0,N-1),r.randint(0,N-1);q=r.randint(1,7);c=r.choice([(91,67,45),(55,44,31),(116,86,59),(70,55,36)]);d.ellipse((x,y,x+q,y+q*.5),fill=c)
place('soil',soil)
for name,rgb in [('leaf',(63,119,51)),('leafPale',(91,144,61)),('stem',(66,108,49)),('orange',(234,123,24)),('violet',(157,58,186)),('white',(232,226,223)),('pink',(209,82,151)),('centers',(221,163,39))]:
 im=grain(rgb,3);d=ImageDraw.Draw(im)
 if name.startswith('leaf'):
  d.line((15,N//2,N-15,N//2),fill=(124,155,74),width=7)
  for x in range(100,N-150,80):
   for j in [-1,1]:d.line((x,N//2,x+125,N//2+j*250),fill=(67,105,43),width=3)
 if name in ('orange','violet','white','pink'):
  # fine radial tissue striation, visible on individual petals rather than a blurry flat colour.
  for j in range(300):
   y=r.randint(0,N);x=r.randint(0,100);end=r.randint(600,N-1);col=tuple(max(0,min(255,c+r.randint(-9,12))) for c in rgb);d.line((x,N//2,end,y),fill=col,width=r.choice([1,1,2]))
 place(name,im)
# Far LOD: 4k atlas contains independent dense blossom canopy texture, drawn at full tile resolution.
im=grain((80,124,53),6);d=ImageDraw.Draw(im)
cols=[(192,75,208),(239,228,237),(230,115,23),(230,129,183)]
for j in range(1650):
 x,y=r.randrange(N),r.randrange(N);rad=r.randint(5,14);c=r.choice(cols)
 for k in range(5):
  ang=math.tau*k/5;xx=x+.5*rad*math.cos(ang);yy=y+.5*rad*math.sin(ang);d.ellipse((xx-.47*rad,yy-.47*rad,xx+.47*rad,yy+.47*rad),fill=c)
 d.ellipse((x-2,y-2,x+2,y+2),fill=(246,194,44))
place('flowerCarpet',im)
A.save(O/'Emerald19Flowers.png');(D/'source/flower-tiles.json').write_text(json.dumps(tiles));print(A.size,len(tiles))
