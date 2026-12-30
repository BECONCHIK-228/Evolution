"""Generate an original seamless 3.6 m dark concrete tile texture. 12x12 0.30m squares.
No source photography, no dependence beyond numpy and Pillow. Texture filtering/mips
replace geometry grout lines that flicker in grazing Unity camera views."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
N=1024;T=12
rng=np.random.default_rng(815390)
yy,xx=np.mgrid[0:N,0:N].astype(float)
u=(xx+.5)*T/N;v=(yy+.5)*T/N
ix=u.astype(int)%T;iy=v.astype(int)%T
f=u%1;g=v%1
d=np.minimum.reduce([f,1-f,g,1-g])
# ~7mm softened joints with a tiny eased shoulder. Natural, subdued not jet-black grid.
a=np.clip((d-.009)/.014,0,1);a=a*a*(3-2*a)
tile=rng.normal(0,4.0,(T,T))[iy,ix]
phase=(rng.uniform(-np.pi,np.pi,5))
low=1.3*np.sin(2*np.pi*(3*xx/N+2*yy/N)+phase[0])+1.2*np.sin(2*np.pi*(5*xx/N-4*yy/N)+phase[1])
grain=rng.normal(0,2.2,(N,N))
# Periodic concrete patches on modular tile, coarse variation remains seamless.
cloud=1.2*np.sin(2*np.pi*(2*xx/N+yy/N)+phase[2])+1.1*np.cos(2*np.pi*(xx/N+7*yy/N)+phase[3])
base=109+tile+low+cloud+grain
joint=83+grain*.45
edge=4*np.exp(-((d-.028)/.018)**2)
gray=joint*(1-a)+(base+edge)*a
# Rare tiny aggregate flecks, not fake photograph overlays.
speck=rng.random((N,N));gray+=np.where(speck>.9985,9,0)-np.where(speck<.002,7,0)
rgb=np.stack([gray,gray+1.6,gray+1.2],axis=2)
out=Path(sys.argv[1])
Image.fromarray(np.uint8(np.clip(rgb,0,255)),mode="RGB").save(out,optimize=True)
print(out,N,T,"3.6m repeat")
