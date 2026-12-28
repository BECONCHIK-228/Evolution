"""Original seamless worn block pavers from observed material dimensions/colors.
No imagery from Yandex is downloaded, traced or copied. A 4m texture tile contains
nominal 200×100mm staggered cobbles oriented long side along the facade (stage t).
"""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
import math
W=Path(__file__).parent
N=1024;period=4.;cols=40;rows=20;cw=N/cols;rh=N/rows
for name,palette,seed in [
 ('Quarter8183ComfortPavers',[(163,147,114),(172,155,121),(154,139,112),(168,150,119),(160,143,109),(177,159,127)],23081),
 ('Quarter8183TanPavers',[(155,141,120),(163,146,124),(149,137,116),(166,151,131),(158,142,120),(150,140,123)],23083),
 ('Quarter8183RosePavers',[(145,106,94),(153,111,97),(139,103,92),(154,116,102),(148,109,96),(140,103,91)],23084)]:
 rng=np.random.default_rng(seed);colors={ (x,y):palette[int(rng.integers(len(palette)))]for x in range(cols)for y in range(rows)}
 mortar=np.array((105,96,79)if 'Rose'not in name else(101,78,70),float)
 im=Image.new('RGB',(N,N),tuple(mortar.astype(int)));d=ImageDraw.Draw(im)
 joint=.72
 for ix in range(-1,cols+1):
  st=(ix%2)*rh*.5
  for iy in range(-1,rows+1):
   x=ix*cw;y=iy*rh+st;col=colors[(ix%cols,iy%rows)]
   d.rounded_rectangle((x+joint,y+joint,x+cw-joint,y+rh-joint),radius=1.65,fill=tuple(max(0,c-8)for c in col))
   d.rounded_rectangle((x+joint+.75,y+joint+.8,x+cw-joint-.75,y+rh-joint-.8),radius=.85,fill=col)
 # periodic multiscale granular surface, sparse fine pores and subtle stone wear.
 a=np.array(im,dtype=np.float32);yy,xx=np.mgrid[0:N,0:N];cloud=np.zeros((N,N),np.float32)
 for i in [3,5,11,17,29]:
  phase=rng.uniform(0,2*math.pi,2);cloud+=np.sin(2*math.pi*(i*xx/N+(i//2+1)*yy/N)+phase[0])*.65+np.cos(2*math.pi*((i//3+1)*xx/N+i*yy/N)+phase[1])*.45
 noise=rng.normal(0,2.1,(N,N))+cloud;pores=rng.random((N,N))<.021;noise[pores]-=rng.uniform(6,15,pores.sum());a=np.clip(a+noise[:,:,None],0,255).astype('uint8');Image.fromarray(a).save(W/(name+'.png'),optimize=True)
 print(name,'original 4m repeat')
