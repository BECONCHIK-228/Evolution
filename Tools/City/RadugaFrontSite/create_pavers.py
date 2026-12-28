"""Original periodic brick paver texture matching user-supplied visual pattern.
No map pixels used. 40x40 cells, 12.5cm units: 2:1 herringbone over 5m UV repeat.
"""
from PIL import Image,ImageDraw
import numpy as np, random
from pathlib import Path
N=1024;U=N/40;im=Image.new('RGB',(N,N),(78,69,62));d=ImageDraw.Draw(im)
basecolors=[(142,125,111),(146,129,117),(133,121,111),(148,132,119),(138,122,112),(143,126,116)]
# Stable color per tile modulo 40 preserves texture continuity across UV boundaries.
for j in range(-2,42):
 for i in range(-2,42):
  k=(i-j)%4
  if k not in (0,3):continue
  w,h=(2,1) if k==0 else (1,2)
  r=random.Random((i%40)*5021+(j%40)*137+582);c=r.choice(basecolors)
  x0,y0=i*U,j*U;x1,y1=(i+w)*U,(j+h)*U
  # Narrow rounded edges and small natural aggregate noise. No exaggerated joints.
  d.rounded_rectangle((x0+.64,y0+.64,x1-.64,y1-.64),radius=1.1,fill=c)
arr=np.array(im,dtype=np.float32);rng=np.random.default_rng(42);n=rng.normal(0,3.8,(N,N,1));arr=np.clip(arr+n,0,255).astype('uint8')
Image.fromarray(arr).save(Path(__file__).with_name('RadugaFrontPavers.png'),optimize=True)
