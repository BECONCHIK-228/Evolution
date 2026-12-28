from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import numpy as np
R=Path(__file__).parent/'textures';R.mkdir(exist_ok=True);N=768;rng=np.random.default_rng(814724)
def field(n=N):
 a=np.zeros((n,n));
 for scale,amp in [(5,6),(17,4.0),(45,3.8),(125,2.4),(344,2),(n,2)]:
  x=rng.normal(127,26,(scale,scale)).clip(0,255).astype('uint8');a+=(np.asarray(Image.fromarray(x).resize((n,n),Image.Resampling.BICUBIC),float)-127)/26*amp
 return a
def normal(name,strength=3):
 q=Image.open(R/('QE_'+name+'.png')).convert('L').filter(ImageFilter.GaussianBlur(.6));h=np.array(q,dtype=np.float32)/255.;dx=(np.roll(h,-1,1)-np.roll(h,1,1))*strength;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*strength
 n=np.stack((-dx,dy,np.ones_like(h)),axis=2);n=n/np.linalg.norm(n,axis=2)[:,:,None];Image.fromarray(((n*.5+.5)*255).astype('uint8')).save(R/('QE_'+name+'_normal.png'),optimize=True)
def tile(name,c,rough=1):
 a=np.ones((N,N,3))*np.array(c);a+=field()[:,:,None]*rough;Image.fromarray(np.uint8(a.clip(0,255))).save(R/('QE_'+name+'.png'),optimize=True);normal(name,2.5)
def brick(name,c,mortar):
 a=np.zeros((N,N,3))+np.array(mortar);pix=N//8;row=N//24
 for j in range(24):
  for i in range(-1,9):
   x=i*pix+(pix//2 if j%2 else 0);y=j*row;l=max(x+3,0);r=min(x+pix-3,N);t=y+3;b=min(y+row-3,N)
   if r<=l:continue
   a[t:b,l:r]=np.array(c)+rng.normal(0,6)+rng.normal(0,2,(1,1,3));a[t:t+1,l:r]+=10;a[b-1:b,l:r]-=13
 a+=field()[...,None]*.6; Image.fromarray(np.uint8(a.clip(0,255))).save(R/('QE_'+name+'.png'),optimize=True);normal(name,3.6)
brick('brick_yellow',(184,168,132),(148,144,127));brick('brick_red',(155,103,77),(148,136,119));brick('brick_gray',(164,158,143),(139,135,125));tile('plaster_gray',(157,155,145),.8)
# Distinct warm and cool painted masonry and roof-sheet finishes; matching references selects colors per building.
tile('facade_sand',(186,170,135),.65);tile('facade_gray',(169,166,157),.75);tile('facade_cream',(206,199,179),.65);tile('facade_sage',(158,169,143),.65);tile('facade_bluegray',(158,170,180),.55);tile('basement',(113,107,99),.9)
# Galvanized profiled roof, repeated standing seams in physical UV (wide tile ≈ 2m).
for name,c in [('roof_metal_gray',(112,118,118)),('roof_metal_green',(76,105,82)),('roof_metal_red',(142,85,78)),('roof_fiber',(127,128,119))]:
 a=np.ones((N,N,3))*np.array(c);a+=field()[:,:,None]*.7
 for x in range(0,N,96):
  a[:,x:x+2]-=18;a[:,x+2:x+4]+=15
 if name=='roof_fiber':
  for y in range(0,N,192):a[y:y+2]-=17
 Image.fromarray(np.uint8(a.clip(0,255))).save(R/('QE_'+name+'.png'),optimize=True);normal(name,2.8)
tile('facade_pink',(191,155,149),.9);tile('facade_ochre',(190,175,127),.85)

# Derive the original pale blue galvanized court-roof texture from our gray profile.
a=np.asarray(Image.open(R/'QE_roof_metal_gray.png').convert('RGB')).astype(float);mu=a.mean(axis=(0,1));a=a*.76+(np.array([152,171,182])-mu*.76);Image.fromarray(np.uint8(np.clip(a,0,255))).save(R/'QE_roof_silverblue.png')
