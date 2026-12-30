from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import json
src=Path('work/mh')
out=Path('work/ResidentQA/Assets/Residents')
def load(pattern):return Image.open(next(src.glob(pattern)))
skin=load('skins/jartur69_middleage*/*.png').convert('RGB')
mask=Image.new('L',skin.size)
draw=ImageDraw.Draw(mask)
for f in json.loads((out.parent.parent/'mask.json').read_text()):
    draw.polygon([(x*skin.width,(1-y)*skin.height) for x,y in f],fill=255)
mask=mask.filter(ImageFilter.MaxFilter(13))
Image.composite(skin,Image.new('RGB',skin.size,(164,106,81)),mask).save(out/'Skin.png')
for label,pattern in [('Fabric','clothes/male_casualsuit01/'),('Boot','clothes/shoes01/')]:
    for kind,suffix in [('diffuse',''),('normal','N')]:
        load(pattern+'*'+kind+'.png').convert('RGB').save(out/(label+suffix+'.png'))
for name,pattern,size in [('Hair','hair/short02/*diffuse.png',1024),('Eye','eyes/materials/brownlight_eye.png',512),('Brow','eyebrows/eyebrow009/*.png',512)]:
    load(pattern).convert('RGBA').resize((size,size),Image.Resampling.LANCZOS).save(out/(name+'.png'))
load('hair/short02/*normal.png').convert('RGB').resize((1024,1024)).save(out/'HairN.png')
normal=load('skins/mindfront_aksel_skin/*NRM.png').convert('RGB')
Image.composite(normal.resize(skin.size),Image.new('RGB',skin.size,(128,128,255)),mask).save(out/'SkinN.png')
load('eyelashes/eyelashes01/*.png').convert('RGBA').resize((256,256)).save(out/'Lash.png')
from random import Random
from math import sin
rng=Random(37)
strands=Image.new('RGBA',(512,1024),(56,36,22,0))
pen=ImageDraw.Draw(strands)
for i in range(58):
    x=rng.uniform(40,472)
    drift=rng.uniform(-42,42)
    light=rng.uniform(.55,1.35)
    length=rng.randint(680,1018)
    for y in range(0,length,4):
        t=y/length
        u=x+drift*t+16*sin(t*4+x)*t
        shade=light*(.8+.25*t)
        pen.line((u,1024-y,u,1020-y),tuple(int(a*shade) for a in (79,52,36))+(int(242*min(1,(1-t)*6)),),width=int(8-5*t))
strands.resize((256,512),Image.Resampling.LANCZOS).save(out/'Strands.png')
