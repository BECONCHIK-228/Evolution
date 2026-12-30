"""One 1024px original PBR-albedo sheet, padded, using no external imagery; swatches mimic observed materials."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,numpy as np, math
P=Path(__file__).resolve().parents[1];N=128;A=Image.new('RGB',(1024,1024),(128,128,128));rng=np.random.default_rng(746)
C={'limestone':(192,179,148),' ochre':(196,174,132),'plum':(122,83,79),'earth':(128,101,85),'sand':(213,190,170),'rose':(195,163,148),'plaster':(222,221,214),'ivory':(229,226,217),'plinth':(116,102,92),'steel':(106,112,112),'roof':(104,108,109),'darkroof':(72,77,79),'shadow':(60,64,65),'silver':(166,173,171),'yellow':(233,202,45),'green':(109,165,55),'grassgreen':(81,148,45),'ochre':(196,174,132),'brickred':(126,74,63),'clay':(164,132,119),'window':(87,106,116),'win2':(112,128,131),'glaze':(95,114,124),'stairs':(116,138,142),'bal':(107,121,125),'shop':(59,76,80),'door':(70,80,81),'garage':(116,120,121),'sign':(82,149,50),'panel':(154,159,161),'vent':(81,86,86),'concrete':(161,157,150),'step':(148,151,145)}
del C[' ochre']
names=list(C)
def paint(k,c):
 z=124; a=np.clip(np.array(c)[None,None,:]+rng.normal(0,2.4,(z,z,1)),0,255).astype('uint8');im=Image.fromarray(a,'RGB');d=ImageDraw.Draw(im)
 if k in ['limestone','ochre','plum','earth','sand','rose','plaster','plinth','brickred','clay','panel','green','yellow','grassgreen']:
  dark=tuple(int(x*.92) for x in c)
  for j in (0,61,123):d.line((0,j,123,j),fill=dark,width=1)
  for j in (0,61,123):d.line((j,0,j,123),fill=dark,width=1)
 if k in ['window','win2','glaze','stairs','bal','shop','door']:
  dark=tuple(int(v*.72) for v in c);frame=(202,206,197) if k not in ('shop','door') else (130,138,138)
  d.rectangle((0,0,123,123),outline=dark,width=6);d.rectangle((5,5,118,118),outline=frame,width=4)
  for x in ((33,74) if k in ('bal','shop','stairs') else ( sixty:=61,)):d.line((x,7,x,116),fill=frame,width=3)
  if k in ('glaze','stairs','shop','door','bal'):d.line((7,42,116,42),fill=frame,width=3)
  if k=='bal':d.rectangle((7,90,116,115),fill=(191,181,173))
 if k=='garage':
  d.rectangle((0,9,123,107),fill=(62,68,70));d.rectangle((5,19,118,93),fill=(49,56,58))
  for j in [17,35,53,71,89]:d.line((6,j,117,j),fill=(83,91,92),width=2)
  d.rectangle((0,98,123,110),fill=(154,159,157));d.rectangle((0,0,4,123),fill=(145,150,147))
 if k=='vent':
  for j in range(10,121,9):d.line((3,j,120,j),fill=(111,113,113),width=3)
 return im
for i,(k,c) in enumerate(C.items()):
 im=paint(k,c);a=np.asarray(im);im=Image.fromarray(np.pad(a,((2,2),(2,2),(0,0)),mode='edge'));A.paste(im,((i%8)*N,(i//8)*N))
# Photographed rooftop tenant lettering. A hand-drawn plaque; no photographic content in the asset.
im=Image.new('RGB',(508,124),(81,144,43)); d=ImageDraw.Draw(im);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',72);d.text((259,63),'Мария-Ра',font=f,anchor='mm',fill=(250,215,59));A.paste(Image.fromarray(np.pad(np.array(im),((2,2),(2,2),(0,0)),mode='edge')),(0,640));A.save(P/'models/NorthMid_Atlas.png',optimize=True);(P/'sources/palette.json').write_text(json.dumps(names))
