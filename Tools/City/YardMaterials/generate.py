"""Generate original, tileable courtyard finishes and the material palette (no downloads).
Run with NumPy (e.g. Blender's bundled Python): generate.py REPO [OUTPUT_REPO].
Units: the texture repeats over 4m by default. Arrays are bottom-up until PNG encoding.
Albedo contains colour only, not a directional 'emboss'; slopes come from shared normal maps.
The grass deliberately reuses the already approved Friendship turf without copying its texels.
"""
from pathlib import Path
import struct,zlib,hashlib,sys,re
import numpy as np
root=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root
rel=Path('Game/Assets/Resources/Kemerovo/YardFinishes'); dst=out/rel; dst.mkdir(parents=True,exist_ok=True)
pool=root/'Game/Assets/Resources/Kemerovo'
N=1024
Y,X=np.mgrid[:N,:N].astype('f')+.5
rng=np.random.default_rng(72068)
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def rand_grid(lx,ly):return rng.uniform(-1,1,(ly,lx)).astype('f')
def noise(lx,ly=None):
    ly=ly or lx; g=rand_grid(lx,ly); gx=X*lx/N;gy=Y*ly/N
    i=gx.astype('i');j=gy.astype('i');u=smooth(gx-i);v=smooth(gy-j)
    return (g[j%ly,i%lx]*(1-u)+g[j%ly,(i+1)%lx]*u)*(1-v)+(g[(j+1)%ly,i%lx]*(1-u)+g[(j+1)%ly,(i+1)%lx]*u)*v
def png(path,arr):
    arr=np.uint8(np.clip(arr,0,255)); h,w,channel=arr.shape
    def ck(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    # Sub filter matches local differences; deterministic. File scanlines top down.
    arr=np.ascontiguousarray(arr[::-1]); sub=arr.copy(); sub[:,1:]=arr[:,1:]-arr[:,:-1]
    data=b''.join(b'\x01'+r.tobytes() for r in sub)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+ck(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+ck(b'IDAT',zlib.compress(data,8))+ck(b'IEND',b''))
def guid(s):return hashlib.sha256(('Evolution.YardFinishes/2/'+s).encode()).hexdigest()[:32]
def set_guid(s,id):return re.sub(r'^guid: [0-9a-f]+','guid: '+id,s,count=1,flags=re.M)
def metatexture(name,normal=False):
    data=(pool/'Q7684GroundGrain.png.meta').read_text()
    data=set_guid(data,guid(name));data=data.replace('filterMode: 1','filterMode: 2').replace('compressionQuality: 50','compressionQuality: 80').replace('maxTextureSize: 2048','maxTextureSize: 1024')
    if normal:data=data.replace('textureType: 0','textureType: 1').replace('sRGBTexture: 1','sRGBTexture: 0')
    (dst/(name+'.png.meta')).write_text(data)
folder=(pool/'ApprovedWalks.meta').read_text();Path(str(dst)+'.meta').write_text(set_guid(folder,guid('directory')))
material=(pool/'ApprovedWalks/CourtWalk.mat').read_text()
def make_material(name,albedo,normal,smoothness,albedo_guid=None):
    target=material.replace('m_Name: CourtWalk','m_Name: '+name)
    target=target.replace('32881fbc07bd4c67bb940ab0534e503b',albedo_guid or guid(albedo))
    target=target.replace('m_Scale: {x: 0.5, y: 0.5}','m_Scale: {x: 1, y: 1}')
    target=target.replace('{r: 1.18, g: 1.14, b: 1.07, a: 1}','{r: 1, g: 1, b: 1, a: 1}')
    target=target.replace('m_EnableInstancingVariants: 0','m_EnableInstancingVariants: 1').replace('_Smoothness: 0.07','_Smoothness: '+str(smoothness))
    if normal:
        target=target.replace('m_ValidKeywords: []','m_ValidKeywords:\n  - _NORMALMAP')
        target=target.replace('- _BumpMap:\n        m_Texture: {fileID: 0}', '- _BumpMap:\n        m_Texture: {fileID: 2800000, guid: '+guid(normal)+', type: 3}')
    (dst/(name+'.mat')).write_text(target)
    (dst/(name+'.mat.meta')).write_text(set_guid((pool/'ApprovedWalks/CourtWalk.mat.meta').read_text(),guid('mat/'+name)))
def pigment(base,value,warm=0):
    return np.stack([base[0]+value+warm,base[1]+value,base[2]+value-warm],axis=-1)
def mix(a,b,t):return a*(1-t[...,None])+b*t[...,None]
def vor(k):
    # deterministic periodic jittered angular chips; the nearest two distances give angular boundaries.
    g=(rng.uniform(.09,.91,(k,k,2))).astype('f');grain=rand_grid(k,k)
    gx=X*(k/N); gy=Y*(k/N);i=gx.astype('i');j=gy.astype('i')
    d1=np.full((N,N),9,dtype='f');d2=d1.copy(); val=d1*0
    for oy in (-1,0,1):
        for ox in (-1,0,1):
            ii=(i+ox)%k;jj=(j+oy)%k
            dx=i+ox+g[jj,ii,0]-gx;dy=j+oy+g[jj,ii,1]-gy
            d=(dx*dx+dy*dy).astype('f')
            a=d<d1;d2=np.where(a,d1,np.minimum(d2,d));val=np.where(a,grain[jj,ii],val);d1=np.minimum(d1,d)
    return np.sqrt(d2)-np.sqrt(d1), val, np.sqrt(d1)
f= noise(180); mid=noise(54); blot=noise(9)*.58+noise(17)*.42
white=rng.normal(0,1,(N,N)).astype('f'); speck=np.minimum(np.maximum(white-.7,0),2)
smoothness={'Mineral':.14,'Paving':.24,'Rose':.21,'Tan':.23,'Square':.19,'Concrete':.22,'Asphalt':.16,'Worn':.12,'Gravel':.13,'Dirt':.1,'Sand':.11,'Rubber':.17,'Grass':.13}
swatches={}
def store(name,col,h,nsize=N):
    col=np.uint8(np.clip(col,0,255));an=name+'-Color';nn=name+'-Normal'
    png(dst/(an+'.png'),col);metatexture(an)
    if nsize==N//2:h=h.reshape(nsize,2,nsize,2).mean(axis=(1,3))
    # h expressed in millimetres. R/G encode the tangent slopes in UV coordinates.
    s=nsize/8000.; nx=(np.roll(h,1,1)-np.roll(h,-1,1))*s;ny=(np.roll(h,1,0)-np.roll(h,-1,0))*s
    inv=1/np.sqrt(1+nx*nx+ny*ny);n=np.stack([nx*inv,ny*inv,inv],-1)
    png(dst/(nn+'.png'),(n*.5+.5)*255+.5);metatexture(nn,True)
    make_material(name,an,nn,smoothness[name])
    # Small palette buttons show an ~1.5m patch of the actual albedo, not a placeholder color.
    swatches[name]=np.uint8(col[196:580,196:580].reshape(128,3,128,3,3).mean(axis=(1,3)))
def pavers(name,layout,base):
    # Edges use only tiny periodic irregularities; stone/brick sizes stay architectural.
    xp=(X+noise(57)*.32+noise(210)*.26)/N;yp=(Y+noise(66)*.37+noise(200)*.27)/N
    if layout=='basket':
        xx=xp*10; yy=yp*10; ix=np.floor(xx).astype(int);iy=np.floor(yy).astype(int);x=xx%1;y=yy%1
        hor=(ix+iy)%2==0
        dx=np.minimum(x,1-x)*N/10;dy=np.minimum(y,1-y)*N/10
        divider=np.where(hor,np.abs(y-.5),np.abs(x-.5))*N/10
        dist=np.minimum(np.minimum(dx,dy),divider)
        q=(ix%10)+(iy%10)*10+(np.where(hor,y>.5,x>.5))*100
    else:
        nx,ny={'square':(8,8),'stretcher':(16,32),'ashlar':(10,20)}[layout]
        gy=yp*ny;j=np.floor(gy).astype(int);phase=0 if layout=='square' else (j%2)*.5
        gx=xp*nx+phase;i=np.floor(gx).astype(int);fx=gx%1;fy=gy%1
        dx=np.minimum(fx,1-fx)*N/nx;dy=np.minimum(fy,1-fy)*N/ny
        # A small rounded arris rather than black ruler-straight cracks.
        r=2.15; dist=np.minimum(dx,dy)-np.maximum(0,(r-dx))*np.maximum(0,(r-dy))*.19
        q=i%nx+(j%ny)*nx
    seed= rng.uniform(-1,1,2048).astype('f')[q]
    chipped=np.maximum(0,noise(130)-.40)*2.1
    edge=dist-chipped;bevel=smooth((edge-.34)/1.8);seam=smooth((edge-.3)/1.0)
    grit=2.4*white+f*3.1+mid*2.7+blot*3.8
    surface=pigment(base,grit+seed*(9 if layout!='basket' else 13),seed*1.6+noise(45)*1.1)
    joints=pigment([96,92,84] if layout!='basket' else [103,92,82],mid*6+f*7+white*4)
    h=bevel*(3.25+seed*.8)+np.clip(white,-1.7,1.7)*.38+mid*.9+blot*1.5
    store(name,mix(joints,surface,seam),h)
pavers('Paving','stretcher',[153,151,143])
pavers('Rose','basket',[171,122,110])
pavers('Tan','ashlar',[182,164,136])
pavers('Square','square',[167,166,158])
# Cast/broom concrete, sparse pinholes, perpendicular control joints and a quiet directional broom.
gx=np.minimum(X%(N/2),N/2-X%(N/2));gy=np.minimum(Y%(N/2),N/2-Y%(N/2))
joint=smooth((np.minimum(gx,gy)-.22)/1.8)
broom=noise(41,340)*1.6+noise(17,180)*1.2
pits=np.maximum(f-.56,0)*5
store('Concrete',pigment([165,164,156],blot*6+broom+white*1.8+mid*3-pits*5-(1-joint)*29),joint*2.8+broom*.19+white*.29-pits*.55)
# Separate bonded granite, loose angular gravel and aged asphalt: particle shapes, packing, colour and relief differ.
B,V,D=vor(156);largeB,largeV,largeD=vor(99)
packing=smooth(B*5.7);large=smooth((largeV-.23)*4.5)*smooth(largeB*6.2)
chips=V*packing
store('Mineral',pigment([153,146,129],chips*19+large*(largeV*14-4)+packing*5+white*2.3+blot*5,V*3+largeV*2),packing*2.3+large*2.1+mid*1.1+white*.45)
store('Gravel',pigment([134,130,120],(largeV*23+9)*large+(V*27+13)*packing-15+white*2.1+blot*6,largeV*6+V*3),packing*4.9+large*5+mid*2+white*.5)
# Binder and exposed stone. Worn asphalt has irregular hairline cracks, never a regular black craquelure grid.
fine=smooth((f+.12)*2);polished=smooth((V-.1)*2.5)*packing
asphalt=white*2.3+fine*4+mid*2+blot*3+polished*12-np.maximum(-f-.35,0)*4
store('Asphalt',pigment([64,66,67],asphalt,mid*.8),fine*.8+polished*1.35+white*.31+noise(36)*.55,N//2)
fractB,_,_=vor(5);fract=smooth((.010-fractB-.004*noise(74))/.010)*smooth((noise(7)+.42)*2)
# Keep the exposed chips appreciably smaller than loose gravel. Generate an
# independent periodic 17 mm aggregate so revising it never shifts the other seeds.
main_rng=rng;rng=np.random.default_rng(72683)
worn_b,worn_v,_=vor(236);rng=main_rng
worn_chip=smooth((worn_v-.1)*2.5)*smooth(worn_b*5.7)
worn_base=asphalt-polished*12+worn_chip*12.5
store('Worn',pigment([92,91,88],worn_base+blot*7-fract*32,blot*2),fine*.97+worn_chip*.88+white*.32-fract*2.9)
# Compacted loam with clods and dispersed mineral inclusions; fine, much lower-relief sand.
clod=noise(35)*.5+noise(75)*.5;inclusion=smooth((largeV-.70)*8)*smooth(largeB*7)
store('Dirt',pigment([126,104,80],clod*11+blot*10+white*2.5+inclusion*23+f*2.6,blot*3+largeV),clod*4.4+inclusion*3.1+blot*3+white*.47,N//2)
wave=np.sin(2*np.pi*(Y/N*14+np.sin(2*np.pi*(X/N*2+noise(3)*.07))*.31+noise(7)*.18))
store('Sand',pigment([194,174,136],white*2.7+blot*4+wave*1.9+mid*2.5+speck*3,blot*1.3),white*.35+mid*.7+wave*1.2+speck*.22,N//2)
# Fine EPDM crumb: broken-colour granules and pinholes instead of a red tint on road gravel.
crumb=V*packing;light=smooth((V-.64)*6)*packing
store('Rubber',pigment([143,74,63],crumb*13+light*11+white*1.9+f*3+blot*2,V*3.6),packing*1.05+white*.28+f*.42,N//2)
# Read existing PNG using only standard library and NumPy, to generate a matching grass button.
def thumb(path):
    raw=path.read_bytes();p=8;data=[]
    while p<len(raw):
        ln=struct.unpack('>I',raw[p:p+4])[0];tag=raw[p+4:p+8];v=raw[p+8:p+8+ln];p+=ln+12
        if tag==b'IHDR':
            w,h,depth,t,*_=struct.unpack('>IIBBBBB',v);assert depth==8 and t in (2,6)
        if tag==b'IDAT':data.append(v)
    bpp=4 if t==6 else 3;rows=np.frombuffer(zlib.decompress(b''.join(data)),dtype='uint8').reshape(h,1+w*bpp)
    # For files using a Paeth filter, decode only through the upper edge of the crop (needed predictors).
    prev=np.zeros((w,bpp),dtype='uint8');result=[]
    for y,row in enumerate(rows):
        if y>=384:break
        a=row[1:].reshape(w,bpp).copy();ft=row[0]
        if ft==1:a=np.cumsum(a,axis=0,dtype='uint8')
        elif ft==2:a+=prev
        elif ft>=3:
            # Scalar loop over packed channel ints for portability, used once for the 128px grass chip.
            cur=bytearray(a.tobytes());up=prev.tobytes()
            for k in range(len(cur)):
                l=cur[k-bpp] if k>=bpp else 0;t0=up[k];ul=up[k-bpp] if k>=bpp else 0
                if ft==3:pred=(l+t0)//2
                else:
                    pa=abs(t0-ul);pb=abs(l-ul);pc=abs(l+t0-2*ul);pred=l if pa<=pb and pa<=pc else t0 if pb<=pc else ul
                cur[k]=(cur[k]+pred)&255
            a=np.frombuffer(cur,dtype='uint8').reshape(w,bpp)
        prev=a;result.append(a[:384,:3])
    return np.uint8(np.stack(result)[::-1].reshape(128,3,128,3,3).mean(axis=(1,3)))
turf='FriendshipTurf';g=re.search(r'^guid: (\w+)',(pool/(turf+'.png.meta')).read_text(),re.M)[1]
make_material('Grass',turf,None,smoothness['Grass'],g);swatches['Grass']=thumb(pool/(turf+'.png'))
atlas=np.full((512,512,3),78,dtype='uint8')
for i,name in enumerate(smoothness):
    # Correct top-to-bottom for Unity lower-left texture UV.
    x=i%4*128;y=(3-i//4)*128;atlas[y:y+128,x:x+128]=swatches[name]
png(dst/'Swatches.png',atlas);metatexture('Swatches')
print('13 finish materials, 12 original albedos, 12 tangent normals, 1 shared existing turf, 1 palette atlas.')
