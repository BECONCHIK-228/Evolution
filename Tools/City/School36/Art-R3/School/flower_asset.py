"""Original 4K marigold foliage card atlas. Four botanical clumps, authored directly at 4096²."""
from pathlib import Path
import math,random,hashlib,re,json
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
B=Path(__file__).parent;R=Path.home()/'Documents/GitHub/Evolution';A=B/'assets'/'SchoolSports';A.mkdir(parents=True,exist_ok=True)
rnd=random.Random(236)
N=4096;T=2048;atlas=Image.new('RGBA',(N,N),(0,0,0,0))
for tile in range(4):
 im=Image.new('RGBA',(T,T),(0,0,0,0));d=ImageDraw.Draw(im,'RGBA')
 cx=1024
 # Natural compound foliage and dense compact round bloom heads with layered, uneven folded petals.
 stems=[]
 for j in range(24):
  x=cx+rnd.uniform(-600,600);y=rnd.uniform(470,1350)
  base=(cx+rnd.uniform(-150,150),1820+rnd.uniform(-37,50));mid=((base[0]+x)/2+rnd.uniform(-95,95),(y+base[1])/2)
  d.line([base,mid,(x,y)],fill=(53,106,38,255),width=rnd.randrange(13,25),joint='curve')
  stems.append((x,y,base,mid))
  for t in (0.25,.42,.59,.78):
   xp=base[0]+(x-base[0])*t;yp=base[1]+(y-base[1])*t
   for sign in (-1,1):
    length=rnd.uniform(106,230);a=rnd.uniform(.22,1.14)*sign
    tip=(xp+math.cos(a)*length*sign,yp-abs(math.sin(a))*length)
    for k in range(5):
     v=(k+.8)/5.8;ux=xp+(tip[0]-xp)*v;uy=yp+(tip[1]-yp)*v
     for side in (-1,1):
      angle=math.atan2(tip[1]-yp,tip[0]-xp)+side*rnd.uniform(.48,.97);ll=length*(1-v)*rnd.uniform(.38,.60);width=ll*.24
      dx,dy=math.cos(angle),math.sin(angle);leaf=[]
      for h in range(14):
       q=h/13;ww=math.sin(math.pi*q)*width*(1+(.09 if h%2 else -.13));leaf.append((ux+dx*ll*q-dy*ww,uy+dy*ll*q+dx*ww))
      for h in reversed(range(14)):
       q=h/13;ww=math.sin(math.pi*q)*width*(1+(.09 if h%2 else -.13));leaf.append((ux+dx*ll*q+dy*ww,uy+dy*ll*q-dx*ww))
      color=(rnd.randint(32,74),rnd.randint(78,133),rnd.randint(23,54),255);d.polygon(leaf,fill=color);d.line([(ux,uy),(ux+dx*ll,uy+dy*ll)],fill=(87,142,58,185),width=3)
    d.line([(xp,yp),tip],fill=(79,136,51,255),width=5)
 # Dense layered pompon flowers: silhouette/petal colours biased by natural yellow/orange, varied size and angle.
 blooms=[]
 for x,y,_,_ in stems:
  if rnd.random()<.77:blooms.append((x,y,rnd.uniform(92,154),rnd.uniform(.67,1.02)))
 for x,y,rad,tilt in sorted(blooms,key=lambda v:v[1]):
  d.ellipse((x-rad*.83,y-rad*.67*tilt,x+rad*.83,y+rad*.65*tilt),fill=(156,64,10,255))
  for ring in range(5):
   rr=rad*(1.0-ring*.185);count=max(6,19-ring*3);phase=rnd.uniform(0,math.tau)
   for k in range(count):
    ang=phase+math.tau*k/count+rnd.uniform(-.07,.08)
    px=x+math.cos(ang)*rr*.68;py=y+math.sin(ang)*rr*.68*tilt
    length=rr*rnd.uniform(.38,.58);wid=rr*rnd.uniform(.22,.37)
    vtx=[]
    # Uneven rounded ruffled petal contour, layered inner bright and outer shading.
    for j in range(36):
     phi=math.tau*j/36;fac=1+.095*math.sin(4*phi+rnd.uniform(-.4,.4))+.045*math.sin(7*phi)
     ux=math.cos(phi)*length*fac;uy=math.sin(phi)*wid*fac
     vtx.append((px+math.cos(ang)*ux-math.sin(ang)*uy,py+(math.sin(ang)*ux+math.cos(ang)*uy)*tilt))
    baseG=93+ring*13+rnd.randint(-18,24);col=(rnd.randint(221,252),min(184,baseG),rnd.randint(7,25),255)
    d.polygon(vtx,fill=col)
    # Highlight petal folds rather than a hard outline, subtle fine curved streak.
    mid=(px+math.cos(ang)*length*.41,py+math.sin(ang)*length*.41*tilt);end=(px+math.cos(ang)*length*.74,py+math.sin(ang)*length*.74*tilt)
    d.line([mid,end],fill=(255,min(207,baseG+42),34,180),width=max(2,int(wid*.085)))
  d.ellipse((x-rad*.14,y-rad*.10*tilt,x+rad*.14,y+rad*.10*tilt),fill=(203,94,12,255))
 # Small natural microtexture in original 2048² quadrant, no enlargement from low-res source.
 arr=np.asarray(im).copy();rng=np.random.default_rng(763+tile);noise=rng.normal(0,2.1,(T,T)).astype(np.int16)
 arr[:,:,:3]=np.clip(arr[:,:,:3].astype(np.int16)+noise[:,:,None],0,255);im=Image.fromarray(arr,'RGBA')
 atlas.alpha_composite(im,((tile%2)*T,(tile//2)*T))
atlas.save(A/'SchoolMarigold4K.png',compress_level=4)
uid=lambda s:hashlib.md5(('pAnos-school-r3-art:'+s).encode()).hexdigest()
png='SchoolMarigold4K.png';template=(R/'Game/Assets/Resources/Kemerovo/FriendshipBranches.png.meta').read_text();s=re.sub(r'^guid: [0-9a-f]+','guid: '+uid(png),template,flags=re.M)
s=re.sub(r'(maxTextureSize: )\d+',r'\g<1>4096',s);s=re.sub(r'(enableMipMap: )\d+',r'\g<1>1',s);s=re.sub(r'(textureCompression: )\d+',r'\g<1>1',s);s=re.sub(r'(alphaIsTransparency: )\d+',r'\g<1>1',s);s=re.sub(r'(mipMapPreserveCoverage: )\d+',r'\g<1>1',s)
(A/(png+'.meta')).write_text(s)
ref=(R/'Game/Assets/Resources/Kemerovo/SchoolSports/SchoolTrack.mat')
if not ref.exists():ref=B.parent/'assets/SchoolSports/SchoolTrack.mat'
tm=ref.read_text();meta=(ref.with_suffix('.mat.meta')).read_text();oldguid=re.search(r'_BaseMap:\s+ m_Texture: \{fileID: 2800000, guid: ([a-f0-9]+)',tm)[1]
def mat(name,textureguid,color,clip):
 s=tm.replace('m_Name: SchoolTrack','m_Name: '+name).replace('guid: '+oldguid,'guid: '+textureguid)
 if clip:
  s=s.replace('m_Scale: {x: 2, y: 2}','m_Scale: {x: 1, y: 1}').replace('m_ValidKeywords: []','m_ValidKeywords:\n  - _ALPHATEST_ON').replace('m_CustomRenderQueue: -1','m_CustomRenderQueue: 2450').replace('RenderType: Opaque','RenderType: TransparentCutout')
  s=re.sub(r'(    - _AlphaClip: )[^\n]+',r'\g<1>1',s);s=re.sub(r'(    - _Cutoff: )[^\n]+',r'\g<1>0.42',s);s=re.sub(r'(    - _Cull: )[^\n]+',r'\g<1>0',s)
 s=re.sub(r'(    - _BaseColor: \{r: |    - _Color: \{r: )[^}]+\}',lambda q:q[1]+f'{color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}',s)
 (A/(name+'.mat')).write_text(s);(A/(name+'.mat.meta')).write_text(re.sub(r'^guid: [0-9a-f]+','guid: '+uid(name+'.mat'),meta,flags=re.M))
mat('SchoolMarigold',uid(png),(1,1,1),True)
# Rust-red concrete visual edge; reuse existing sport grain (no duplicate texture).
mat('SchoolGardenCurb',oldguid,(.54,.35,.30),False)
(B/'materials-r3.json').write_text(json.dumps({'materials':{'SchoolMarigold':'Kemerovo/SchoolSports/SchoolMarigold','SchoolGardenCurb':'Kemerovo/SchoolSports/SchoolGardenCurb'},'atlas':{'pixels':[4096,4096],'originalProcedural':True,'alphaClip':True,'mips':True,'materialShared':True},'files':[{'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in A.iterdir()]},indent=2))
