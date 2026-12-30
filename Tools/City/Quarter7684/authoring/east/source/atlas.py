"""Original RGB/UV facade maps; no imagery or logos from the map service are baked into game assets."""
import json,math,random
from PIL import Image,ImageDraw,ImageFilter
from design import *
D=json.loads((ROOT/'source/houses.json').read_text());OD=ROOT/'models/textures';OD.mkdir(exist_ok=True,parents=True)
for nm,src in D.items():
 ps=plan(nm,src); N=2048
 for px in range(42,8,-1):
  x=y=4;slots=[];hh=math.ceil(H*px)+1
  for e in ps:
   w=math.ceil(e['L']*px)+1
   if x+w+4>N:x=4;y+=hh+8
   slots.append([x,y,w,hh]);x+=w+8
  if max(s[1]+s[3] for s in slots)<N-3:break
 im=Image.new('RGB',(N,N),(155,150,144));random.seed(112+len(nm))
 for ei,(pl,(X,Y,W,V)) in enumerate(zip(ps,slots)):
  L=pl['L'];tile=Image.new('RGB',(W,V));gr=ImageDraw.Draw(tile);sx=(W-1)/L;sy=(V-1)/H
  def rect(a,b,c,d,col,outline=None):
   if b<=a or d<=c:return
   gr.rectangle((round(a*sx),round((H-d)*sy),round(b*sx),round((H-c)*sy)),fill=col,outline=outline)
  def darker(c,d):return tuple(max(0,min(255,round(a+d))) for a in c)
  bands=sorted({0,P,4.2,5.9,6.85,7.,7.64,9.73,10.64,11.15,11.6,13.2,H,12.})
  edges=sorted({0,L,*[k for b in pl['bays'] for k in b],*[min(L,max(0,k)) for k in [3.,15.,39.,L*.20,L*.16,L*.77]]})
  for a,b in zip(edges,edges[1:]):
   typ='bay' if any(u<(a+b)/2<v for u,v in pl['bays']) else 'wall'
   for c,d in zip(bands,bands[1:]):rect(a,b,c,d,color(nm,ei,(a+b)*.5,(c+d)*.5,typ,L))
  # Fine precast joints, drip traces, slab returns below the continuous parapet.
  for f in range(11):
   h=min(H,P+FL*f)
   gr.line((0,round((H-h)*sy),W,round((H-h)*sy)),fill=(147,131,111),width=1)
  spacing=3.0 if L>18 else L/3
  for j in range(math.ceil(L/spacing)):
   a=j*spacing
   gr.line((round(a*sx),0,round(a*sx),V),fill=(160,145,124),width=1)
  for j in range(int(L/.55)+1):rect(j*.55,j*.55+.024,0,P,(89,105,120))
  for j in range(max(1,int(L//8))):
   s=2.3+j*8;rect(s,s+.42,.47,.70,(56,66,72))
   for q in range(4):rect(s+.05+q*.095,s+.065+q*.095,.47,.70,(121,127,124))
  for a,b,c,d,typ,f,j in pl['windows']:
   if b<=a:continue
   rect(a-.045,b+.045,c-.052,d+.072,(143,132,111));rect(a,b,c,d,(207,209,200));num=max(2,round((b-a)/(.90 if typ=='ribbon' else .71)))
   for k in range(num):
    aa=a+k*(b-a)/num+.034;bb=a+(k+1)*(b-a)/num-.034
    if bb-aa<=.03:continue
    tonal=random.uniform(-18,20);base=random.choice([(98,113,125),(115,123,128),(89,104,116),(122,124,122)])
    for syi in range(9):
     # Different light reflected behind individual panes, restrained variations throughout.
     rect(aa,bb,c+.045+(d-c-.10)*syi/9,c+.045+(d-c-.10)*(syi+1)/9,darker(base,tonal-9+syi*2.35))
    if typ=='ribbon' and random.random()<.38:
     curtain=random.choice([(159,152,145),(185,181,172),(131,140,147),(148,138,129)])
     rect(aa,aa+(bb-aa)*random.uniform(.26,.94),c+.25,d-.05,curtain)
    if typ=='ribbon' and random.random()<.18:rect(aa,bb,c+.22,c+.27,(168,171,166))
   rect(a-.03,b+.04,c-.045,c+.035,(180,182,174))
  for e in pl['doors']:
   s=e['s'];shop=e['kind']=='sushisell'
   rect(s-1.64,s+1.64,0,3.90 if shop else 2.85,(149,87,68) if shop else (138,102,90))
   rect(s-.10,s+1.35,.20,2.52 if not shop else 3.64,(93,112,118))
   if not shop:rect(s-2.38,s+2.38,2.66,3.12,(195,179,140))
  # Noise is generated mathematically, not derived from building photos.
  try:
   import numpy as np
   rng=np.random.default_rng(ei+int(src['way'])%193);arr=np.asarray(tile).astype('int16'); noise=rng.normal(0,1.55,(V,W,1));tile=Image.fromarray(np.clip(arr+noise,0,255).astype('uint8'),'RGB')
  except ImportError:pass
  im.paste(tile,(X,Y))
  for k in range(1,4):
   im.paste(tile.crop((0,0,W,1)),(X,Y-k));im.paste(tile.crop((0,V-1,W,V)),(X,Y+V-1+k));im.paste(tile.crop((0,0,1,V)),(X-k,Y));im.paste(tile.crop((W-1,0,W,V)),(X+W-1+k,Y))
 im.save(OD/(NAMES[nm]+'_Facade.png'),optimize=True);(ROOT/'source'/(nm+'_uv.json')).write_text(json.dumps(slots));print(nm,px)
