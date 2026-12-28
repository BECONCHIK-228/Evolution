from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
w=Path(__file__).parent;D=json.load(open(w/(sys.argv[1] if len(sys.argv)>1 else 'plan.json')));x0,t0,x1,t1=-83,-176,-10,-29;sc=10
im=Image.new('RGB',(800,1540),'#92a181');d=ImageDraw.Draw(im);panel=(x0,t0,x1,t1);tf=lambda p:(35+(p[0]-x0)*sc,35+(p[1]-t0)*sc)
F=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15);S=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',12)
colors={'grass':'#768c5c','native_Grass':'#7f995d','road':'#57585a','native_Road':'#494b4d','walk':'#b0a7a0','pavers':'#b38b78','native_Sidewalk':'#ccd0c4','curb':'#8c8987','house_mask':'#706a61','portal_mask':'#b09f8b','kiosks':'#9e7b60','retail_porches':'#aa8a22','newWalk':'#ba7656','newPavers':'#be9678','newCurb':'#cfbca2'}
for k in ['grass','native_Grass','road','native_Road','walk','pavers','native_Sidewalk','curb','house_mask','portal_mask','kiosks','retail_porches','newWalk','newPavers','newCurb']:
 for p in D['layers'].get(k,[]):
  # mask hollow regions without painting over previous layers
  mask=Image.new('1',im.size);m=ImageDraw.Draw(mask);m.polygon([tf(p0) for p0 in p['outer']],fill=1)
  for h in p['holes']:m.polygon([tf(p0) for p0 in h],fill=0)
  im.paste(colors[k],(0,0),mask)
for n,p,u,wd in D['toes']:
 q=tf(p);d.ellipse((q[0]-4,q[1]-4,q[0]+4,q[1]+4),fill='#2d22ff',outline='black');d.text((q[0]-155,q[1]-8),n.replace('Retail85_','').replace('-Entry',''),fill='#ffffff',font=S,stroke_width=1,stroke_fill='#151515')
for n,p in D['rays']:
 q=tf(p);d.ellipse((q[0]-3,q[1]-3,q[0]+3,q[1]+3),fill='#ff2020')
for t in range(-170,-29,10):
 q=tf((x0,t));d.text((q[0]-30,q[1]),str(t),fill='white',font=S);d.line((q[0],q[1],q[0]+10,q[1]),fill='white')
for x in range(-80,-9,10):
 q=tf((x,t0));d.text((q[0]-12,q[1]-20),str(x),fill='white',font=S)
im.save(w/(sys.argv[2] if len(sys.argv)>2 else 'plan.png'))
