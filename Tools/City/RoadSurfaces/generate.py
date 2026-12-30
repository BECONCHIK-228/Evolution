"""Generate project-owned stone, concrete and asphalt maps. No external dependencies except NumPy.
Usage: generate.py LIVE_REPO OUTPUT_REPO (or same checkout after integration).
One tile = 5 m, coordinate phases repeat exactly. Existing palette colours and custom assets unchanged.
"""
import re,sys,hashlib,struct,zlib,json
from pathlib import Path
import numpy as np
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
game=Path('Game/Assets');dst=out/game/'Resources/Kemerovo/RoadSurfaces';dst.mkdir(parents=True,exist_ok=True)
pool=src/game/'Resources/Kemerovo'
guide=(pool/'Q7684GroundGrain.png.meta').read_text()
def guid(s):return hashlib.sha256(('Evolution/StreetSurface/highres/2/'+s).encode()).hexdigest()[:32]
def setguid(txt,g):return re.sub(r'^guid: [0-9a-f]{32}','guid: '+g,txt,count=1,flags=re.M)
def metatexture(name,normal):
 t=setguid(guide,guid(name)).replace('filterMode: 1','filterMode: 2').replace('compressionQuality: 50','compressionQuality: 80')
 if normal:t=t.replace('textureType: 0','textureType: 1').replace('sRGBTexture: 1','sRGBTexture: 0')
 (dst/(name+'.png.meta')).write_text(t)
(Path(str(dst)+'.meta')).write_text(setguid((pool/'ApprovedWalks.meta').read_text(),guid('Folder')))
def write_png(path,a):
 a=np.uint8(np.clip(np.round(a),0,255));h,w,c=a.shape
 def chunk(n,v):return struct.pack('>I',len(v))+n+v+struct.pack('>I',zlib.crc32(n+v)&0xffffffff)
 a=np.ascontiguousarray(a[::-1]);sub=a.copy();sub[:,1:]=a[:,1:]-a[:,:-1];data=b''.join(b'\x01'+r.tobytes() for r in sub)
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,8))+chunk(b'IEND',b''))
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
N=2048
def fields(seed,n):
 global N,X,Y,rng
 N=n;Y,X=np.mgrid[:n,:n].astype('f')+.5;rng=np.random.default_rng(seed)
def noise(k,l=None):
 l=l or k;g=rng.uniform(-1,1,(l,k)).astype('f')
 gx=X*(k/N);gy=Y*(l/N);i=gx.astype('i');j=gy.astype('i')
 u=smooth(gx-i).astype('f');v=smooth(gy-j).astype('f')
 return (g[j%l,i%k]*(1-u)+g[j%l,(i+1)%k]*u)*(1-v)+(g[(j+1)%l,i%k]*(1-u)+g[(j+1)%l,(i+1)%k]*u)*v
def chips(k):
 g=rng.uniform(.09,.91,(k,k,2)).astype('f');v=rng.uniform(-1,1,(k,k)).astype('f')
 gx=X*k/N;gy=Y*k/N;i=gx.astype('i');j=gy.astype('i')
 d1=np.full((N,N),9,dtype='f');d2=d1.copy(); val=d1*0
 for oy in (-1,0,1):
  for ox in (-1,0,1):
   ii=(i+ox)%k;jj=(j+oy)%k
   dx=i+ox+g[jj,ii,0]-gx;dy=j+oy+g[jj,ii,1]-gy
   d=(dx*dx+dy*dy).astype('f');a=d<d1
   d2=np.where(a,d1,np.minimum(d2,d));val=np.where(a,v[jj,ii],val);d1=np.minimum(d1,d)
 return np.sqrt(d2)-np.sqrt(d1),val
def make(name,colour,height):
 colour=np.float32(colour)
 if colour.ndim==2:colour=np.repeat(colour[...,None],3,axis=-1)
 # stored in normalized neutral-grey albedo so existing URP base tint is retained
 d=N//1024
 h=height.reshape(1024,d,1024,d).mean(axis=(1,3)); s=1024/10000.;dx=(np.roll(h,1,1)-np.roll(h,-1,1))*s;dy=(np.roll(h,1,0)-np.roll(h,-1,0))*s
 normal=np.stack([dx,dy,np.ones(h.shape,dtype='f')],-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
 for suffix,arr in [('Color',colour),('Normal',(normal*.5+.5)*255)]:
  key=name+'-'+suffix;write_png(dst/(key+'.png'),arr);metatexture(key,suffix=='Normal')
 print(name,colour.shape,round(float(colour.mean()),2),flush=True)
# Fine mineral chips embedded in compact binder; 10–17 mm stone, restrained, rolling patches.
fields(13045,2048)
b,v=chips(326);edge=smooth(b*6.2);stone=smooth((v+.30)*1.5)*edge
big=noise(15)*.6+noise(37)*.4; grain=noise(650);fine=rng.normal(0,1,X.shape).astype('f')
make('Asphalt',236+stone*15+v*edge*4+big*6+grain*5+fine*2.7,stone*.78+grain*.25+fine*.20+big*1.35)
# 500×500 mm concrete paving squares, 5–7 mm joints/arrises, tiny variable grey tones.
fields(13046,2048)
x=(X+noise(78)*.68+noise(244)*.30)*10/N;y=(Y+noise(62)*.68+noise(237)*.30)*10/N
i=np.floor(x).astype('i');j=np.floor(y).astype('i');gx=np.minimum(x%1,1-x%1)*N/10;gy=np.minimum(y%1,1-y%1)*N/10
rng_tiles=rng.uniform(-1,1,(10,10));v=rng_tiles[j%10,i%10]
distance=np.minimum(gx,gy)-np.maximum(0,(3-gx))*np.maximum(0,(3-gy))*.28
bevel=smooth((distance-.80)/2);joints=smooth((distance-.7)/1.5)
grain=noise(450);micro=rng.normal(0,1,X.shape).astype('f');shade=noise(15);mottled=noise(49)
base=236+v*8+grain*5+micro*1.9+shade*3+mottled*2
make('Walk',base-(1-joints)*48,bevel*(3.25+v*.45)+grain*.34+micro*.14+shade*.9)
# Neutral cast curb, no fake paving-grid across the vertical curb faces.
fields(13047,1024)
fine=rng.normal(0,1,X.shape).astype('f');blot=noise(24);grain=noise(220);pits=np.maximum(grain-.40,0)**2
make('Curb',239+blot*5+grain*8+fine*2.5-pits*38,blot*.7+grain*.72+fine*.14-pits*.8)
# Compacted angular gravel: 25–40 mm in a recessed dusty matrix.
fields(13048,2048)
b,v=chips(154);packing=smooth(b*5.7);fine=rng.normal(0,1,X.shape).astype('f');dust=noise(32);large=noise(13)
make('Gravel',219+(v*27+13)*packing+fine*3+dust*6+large*5,packing*4.2+dust*.9+fine*.28)
