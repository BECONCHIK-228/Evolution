"""One shared original 2K atlas. Procedural source colors sampled/selected by eye, NOT reusing street photographs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
p=Path(__file__).resolve().parents[3];src=p/'Game/Assets/City/Buildings/Aurora93/Aurora93_Atlas.png'
if not src.exists():src=Path.home()/'Evolution-Git/Game/Assets/City/Buildings/Aurora93/Aurora93_Atlas.png'
im=Image.open(src).convert('RGB');draw=ImageDraw.Draw(im);rng=np.random.default_rng(1266)
palette={'sand':(195,169,132),'buff':(200,181,137),'salmon':(199,133,111),'choc':(118,90,78),'cream':(217,207,181),'terra':(150,101,83),'plaster':(204,200,188),'mustard':(197,171,105),'grit':(149,139,122),'silver':(215,217,210),'apricot':(202,177,142),'fawn':(162,145,121),'logo_green':(108,150,99),'school_yellow':(214,182,112)}
def pad(a):return Image.fromarray(np.pad(np.array(a),((10,10),(10,10),(0,0)),mode='edge'))
for i,(k,c) in enumerate(palette.items(),34):
 n=rng.normal(0,1.9,(236,236,1)); a=np.clip(np.array(c)[None,None,:]+n,0,255).astype('uint8');tile=Image.fromarray(a);d=ImageDraw.Draw(tile);color=tuple(int(x*.91) for x in c)
 if k not in ('silver','plaster'):
  for x in range(0,236,59):d.line((x,0,x,236),fill=color,width=1)
  for y in range(0,236,47):d.line((0,y,236,y),fill=color,width=1)
 im.paste(pad(tile),((i%8)*256,(i//8)*256))
def textrect(x,y,w,h,bg,fg,lines):
 rect=Image.new('RGB',(w-20,h-20),bg); d=ImageDraw.Draw(rect);fw,fh=rect.size
 for i,t in enumerate(lines):
  size=int(fh/len(lines)*.82);font=None
  while size>7:
   font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size)
   if d.textlength(t,font=font)<fw*.94:break
   size-=1
  d.text((fw/2,fh*(i+.50)/len(lines)),t,font=font,fill=fg,anchor='mm')
 im.paste(pad(rect),(x,y))
for i,n in enumerate(['58А','60А','60Б','62А','62Б','66','66А']):textrect(i*256,1536,256,256,(68,84,108),(247,246,236),['ШАХТЁРОВ',n])
textrect(0,1792,1024,256,(237,232,218),(40,47,51),['ДИЗАЙН УЛЫБКИ'])
textrect(1024,1792,1024,256,(66,63,58),(248,241,221),['КРЕПЁЖ И ИНСТРУМЕНТ'])
for i,n in enumerate(['60А','60Б','62Б']):
 textrect((i+3)*256,512,256,256,(115,85,76) if i<2 else (189,164,129),(248,247,237),[n])
textrect(1536,512,256,256,(51,121,129),(255,236,163),['ДЕТСКИЙ САД','АНТОШКА'])
# FBX hands X to Unity's importer; CityChunk reflects X again on Blender-authored buildings.
# Existing UVs put text in Blender exterior reading order, so atlas text is authored horizontally
# mirrored to read correctly after placement in game. Non-sign materials remain untouched.
for x,y,w,h in [(i*256,1536,256,256) for i in range(7)]+[(i*256,512,256,256) for i in range(3,7)]+[(0,1792,1024,256),(1024,1792,1024,256)]:
 im.paste(im.crop((x,y,x+w,y+h)).transpose(Image.Transpose.FLIP_LEFT_RIGHT),(x,y))
out=p/'Game/Assets/City/Buildings/South12';out.mkdir(parents=True,exist_ok=True);im.save(out/'South12_Atlas.png',compress_level=6)
