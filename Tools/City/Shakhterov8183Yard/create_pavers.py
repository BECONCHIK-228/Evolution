"""Original periodic paving texture (no imagery extraction). 5m square per UV tile."""
from PIL import Image,ImageDraw
import numpy as np, random
from pathlib import Path
r=random.Random(582);N=1024; # 25cm x 12.5cm, nominal 20 x 40 per 5m
im=Image.new('RGB',(N,N),(80,75,68));d=ImageDraw.Draw(im)
for j in range(40):
 for i in range(-1,21):
  x0=(i+(j%2)*.5)*N/20;y0=j*N/40
  x1=x0+N/20;y1=y0+N/40
  # understated irregular rose/grey stone, 5mm joints, not bright fake checkerboard
  base=r.choice([(155,148,138),(150,145,135),(162,153,143),(147,143,138),(153,148,140),(145,138,128)])
  d.rounded_rectangle((x0+.68,y0+.64,x1-.68,y1-.64),radius=1.5,fill=base)
arr=np.array(im,dtype=np.float32);rng=np.random.default_rng(42);n=rng.normal(0,3.8,(N,N,1));arr=np.clip(arr+n,0,255).astype('uint8')
Image.fromarray(arr).save(Path(__file__).with_name('Quarter8183Pavers.png'),optimize=True)
