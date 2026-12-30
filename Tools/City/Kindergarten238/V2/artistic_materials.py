from pathlib import Path
import math,json,hashlib,re
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
D=Path(__file__).parent;R=Path.home()/'Documents/GitHub/Evolution';P=D/'deliver';U=P/'Game/Assets/Resources/Kemerovo/ApprovedWalks';U.mkdir(parents=True,exist_ok=True)
# Original seamless small-format warm gray-rose concrete paver, no copied photo texture.
T=2048;rng=np.random.default_rng(238);im=Image.new('RGB',(T*3,T*3),(87,82,80));d=ImageDraw.Draw(im)
w=T/10;h=T/20
for j in range(-1,62):
 for i in range(-2,33):
  xx=i*w+(j%2)*w*.5; yy=j*h
  rr=np.random.default_rng((i%10)*131+(j%20)*399+238);warm=int(rr.integers(0,4));col=np.array([(132,123,118),(151,137,129),(145,143,134),(162,147,138)][warm])+rr.integers(-9,10,3);col=tuple(int(x)for x in col)
  # bevel and worn granular texture, with 4 mm sand joints
  d.rounded_rectangle((xx+3,yy+3,xx+w-3,yy+h-3),radius=8,fill=tuple(max(0,x-18)for x in col))
  d.rounded_rectangle((xx+7,yy+7,xx+w-8,yy+h-8),radius=5,fill=col)
  d.line((xx+10,yy+7,xx+w-10,yy+7),fill=tuple(min(255,x+11)for x in col),width=2)
  d.line((xx+7,yy+12,xx+7,yy+h-12),fill=tuple(min(255,x+7)for x in col),width=2)
# Tile centre exactly repeats stagger course count; use deterministic cell sample repeated by cropping and repeating, no mismatched seam.
tile=im.crop((T,T,2*T,2*T));arr=np.asarray(tile).astype(np.int16);grain=rng.normal(0,2.8,(T,T,1));tile=Image.fromarray(np.uint8(np.clip(arr+grain,0,255)));tile.save(U/'KG238Paving.png',optimize=True)
source=R/'Game/Assets/Resources/Kemerovo/ApprovedWalks/CourtWalk.mat';src=source.read_text();oldg=re.search(r'_BaseMap:\s+.*?guid: ([0-9a-f]{32})',src,re.S)[1]
texguid='f7b0df37724648fbbe8cbd3acb9fdecc';matguid='4ff350d5a38242bb94d013dc11aa8f5d'
def meta(f,o,g):o.write_text(re.sub(r'^guid: [0-9a-f]{32}','guid: '+g,f.read_text(),count=1,flags=re.M))
meta(R/'Game/Assets/Resources/Kemerovo/FriendshipGravel.png.meta',U/'KG238Paving.png.meta',texguid)
mat=src.replace('m_Name: CourtWalk','m_Name: KG238Paving').replace(oldg,texguid);mat=re.sub(r'(_BaseColor: \{r: )[^}]+\}',r'\g<1>1, g: 1, b: 1, a: 1}',mat);mat=re.sub(r'(_Color: \{r: )[^}]+\}',r'\g<1>1, g: 1, b: 1, a: 1}',mat)
(U/'KG238Paving.mat').write_text(mat);meta(Path(str(source)+'.meta'),U/'KG238Paving.mat.meta',matguid)
# New reusable red-leaf variation on the exact existing approved 4K atlas, mesh, alpha, mip, and LODs.
# No additional atlas or geometry. Integrator performs final native registration and acceptance.
base=R/'Game/Assets/City/ApprovedPool/PlantMaterials';out=P/'Game/Assets/City/ApprovedPool/PlantMaterials';out.mkdir(parents=True,exist_ok=True);mp={}
defs=[('FP_Branches','f88e4c31018444c5bcaf7c84d5a67dd1',(1.18,.52,.56)),('FP_foliage','1fa1945ea578418b930269e06fd641a4',(.33,.093,.122)),('FP_leafDark','cb83c4fc3ac944d1b3d20427b3d81e67',(.24,.065,.09)),('FP_leafLight','ec2f5c80c8dd4e90a45387523bc8f06d',(.47,.20,.20))]
for old,g,c in defs:
 f=base/(old+'.mat');fm=Path(str(f)+'.meta');oldg=re.search(r'^guid: ([0-9a-f]{32})',fm.read_text(),re.M)[1];new=old+'_Burgundy';txt=f.read_text().replace('m_Name: '+old,'m_Name: '+new)
 for k in ['_BaseColor','_Color']:
  txt=re.sub('('+k+r': \{r: )[^}]+\}',r'\g<1>'+f'{c[0]}, g: {c[1]}, b: {c[2]}, a: 1'+'}',txt)
 (out/(new+'.mat')).write_text(txt);meta(fm,out/(new+'.mat.meta'),g);mp[oldg]=g
f=R/'Game/Assets/Resources/Street/Park4K_Hedge.prefab';o=P/'Game/Assets/Resources/Street/Park4K_HedgeBurgundy.prefab';o.parent.mkdir(parents=True,exist_ok=True);txt=re.sub(r'(?m)^(  m_Name: )Park4K_Hedge$',r'\g<1>Park4K_HedgeBurgundy',f.read_text())
for a,b in mp.items():txt=txt.replace(a,b)
o.write_text(txt);meta(Path(str(f)+'.meta'),Path(str(o)+'.meta'),'cf4fdce8582f4899b0b0305f1e564942')
print('MATERIALS',U,out)
