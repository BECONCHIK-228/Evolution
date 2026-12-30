from pathlib import Path
import json
s=Path(__file__).parent
p=s/'extract.py';t=p.read_text();p.write_text(t.replace("558412131328:'72V'","558412131328:'72V',1632977246208:'72BFitness'").replace(" or math.hypot(x-1329.8,z-2072.8)<6",""));exec(compile(p.read_text(),str(p),'exec'),{'__file__':str(p)})
p=s/'address-evidence.json';q=json.loads(p.read_text());q['72BFitness']={**q['72B'],'address':q['72B']['address']+' · фитнес-центр «Смайл»','coordinates':[86.124833,55.405977],'entrances':[{'coordinates':[86.12480208,55.40597649],'name':'SMILE'}]};p.write_text(json.dumps(q,ensure_ascii=False,indent=2))
p=s/'atlas.py';t=p.read_text();point=t.index('atlas=Image.new(');t=t[:point]+"""
for k,txt in [('fitness','SMILE'),('number70','70А')]:
 im=Image.new('RGB',(800,240),(230,228,209) if k=='fitness' else P['gold']);dr=ImageDraw.Draw(im);ff=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',125)
 if k=='fitness':
  dr.text((450,95),txt,font=ff,anchor='mm',fill=(53,50,73));f2=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',40);dr.text((455,170),'ФИТНЕС-ЦЕНТР',font=f2,anchor='mm',fill=(91,80,87))
  for j in range(7):
   x=128+38*math.cos(j*2*math.pi/7);y=112+38*math.sin(j*2*math.pi/7);dr.ellipse((x-25,y-22,x+25,y+22),fill=[(179,61,124),(213,89,151),(179,73,137)][j%3])
  dr.ellipse((110,94,147,131),fill=(234,166,112))
 else:dr.text((400,123),txt,font=ff,anchor='mm',fill=(67,111,78))
 put(k,im.resize((256,256),Image.Resampling.LANCZOS))
""" +t[point:];p.write_text(t)
p=s/'build.py';t=p.read_text().replace("'72B':(1,3.65,'stone')","'72B':(1,3.65,'stone'),'72BFitness':(1,3.95,'stone')").replace(" if collision:porch(e,s,'shop',False,True);return"," if collision:\n  for j in range(3):e.box(s-2.7+j*.16,s+2.7-j*.16,1.5,4.0-j*.32,0,.135*(j+1),'slate')\n  e.ramp(s+2.37,s+6.97,1.65,3.05,.405,.015,'concrete');return")
t=t.replace('def buildmesh(key,lod):',"""def raised(e,s,house,near,H):
 # Raised central pediment, four sloping fascia faces and genuine 3D shallow gabled canopy.
 a=s-3.1;b=s+3.1;middle=(a+b)*.5
 for left,right,zl,zr in [(a,middle,H+.12,H+.92),(middle,b,H+.92,H+.12)]:
  pts=[e.p(left,.11,H-.25),e.p(right,.11,H-.25),e.p(right,.11,zr),e.p(left,.11,zl)]
  e.M.face(pts,'salmon',(*e.n,0));e.M.face([e.p(left,.11,zl),e.p(right,.11,zr),e.p(right,-1.2,zr),e.p(left,-1.2,zl)],'roof',(0,0,1))
 e.face(a,b,.55,H-.24,.038,'salmon')
 if house=='72V':
  e.face(a-1.6,b+1.6,6.17,6.82,.14,'planet')
  e.face(s-1.1,s+1.1,4.78,5.75,.15,'w1')
 else:e.face(a-1.5,b+1.5,3.12,3.43,.047,'ochre');e.panel(s,1.95,4.74,1.52,.092,'w3',near)
 z=2.99;w=2.29;dep=2.34;k='red' if house=='72V' else 'pale'
 for x0,x1,h0,h1 in [(s-w,s,z,z+.43),(s,s+w,z+.43,z)]:
  e.M.face([e.p(x0,-.03,h0),e.p(x1,-.03,h1),e.p(x1,dep,h1),e.p(x0,dep,h0)],k,(0,0,1))
  e.M.face([e.p(x0,dep,2.88),e.p(x1,dep,2.88),e.p(x1,dep,h1),e.p(x0,dep,h0)],k,(*e.n,0))
 for x in (s-w+.17,s+w-.17):e.box(x-.08,x+.08,dep-.18,dep-.02,.13,2.94,k)
def public_entry(e,s,mode,near,coll):
 s=max(2.4,min(e.L-2.4,s));w=3.12 if mode=='fitness' else 2.45
 for j in range(4):e.box(s-w*.5-.14*(3-j),s+w*.5+.14*(3-j),.02,1.35+.30*(3-j),-.04,(j+1)*.119,'slate' if mode=='fitness' else 'concrete')
 if mode=='fitness' and s+6<e.L:e.ramp(s+w*.5,s+6,.21,1.26,.476,.017,'concrete')
 if coll:return
 e.M.group='SMILE entrance' if mode=='fitness' else 'Childrens art centre entrance'
 e.face(s-.84,s+.84,.48,2.64,.17,'shop1')
 if mode=='fitness':e.face(s-1.48,s+1.48,2.72,3.58,.18,'fitness')
 else:
  e.box(s-1.54,s+1.54,-.07,1.94,2.73,2.87,'slate')
  if near:
   for j in range(7):
    x=s-1.52+j*.43;e.rod(x,1.90,2.72,x+.23,1.90,2.46,.035);e.rod(x+.23,1.90,2.46,x+.43,1.90,2.72,.035)
   for j in range(4):e.box(s-.43,s+.43,1.34+.3*(3-j)-.22,1.34+.3*(3-j),.119*(j+1),.119*(j+1)+.012,'wet')
 if near:
  for x in [s-w*.5,s+w*.5]:
   e.rod(x,1.30,1.24,x,2.23,.84);e.rod(x,2.23,.05,x,2.23,.84)
def buildmesh(key,lod):""")
t=t.replace(" dp=geo("," if school:\n  chosen=4 if key=='72V' else 2;anchors=[(chosen,E[chosen].L*.5,'Главный вход',None)]\n if garage:anchors=[]\n art=nearest(E,geo(86.12565935,55.40710459,r)) if key=='72A' else None\n dp=geo(")
t=t.replace("   if not garage:\n    for s in entries", "   if key=='72BFitness':\n    for s in entries:public_entry(e,s,'fitness',False,True)\n   elif not garage:\n    for s in entries")
t=t.replace("   if key=='72' and i==8:dentist", "   if art and art[1]==i:public_entry(e,art[2],'art',False,True)\n   if key=='72' and i==8:dentist",1)
t=t.replace("  if garage:\n   if i==1:", """  if key=='72BFitness':
   if entries or i in (0,2,3,4):
    e.box(0,L,-.02,1.20,H-.32,H+.025,'cream'); kk=max(2,round(L/3.5))
    for j in range(kk):
     u=(j+.5)*L/kk
     if all(abs(u-s)>2.38 for s in entries):e.panel(u,min(2.0,L/kk-.35),.67,1.82,.087,'w'+str(j%8),near)
    for s in entries:public_entry(e,s,'fitness',near,False)
   continue
  if garage:
   if i==1:""")
t=t.replace("   for s in entries:porch(e,s,'school',near)", "   for s in entries:\n    raised(e,s,key,near,H);porch(e,s,'school',near)")
t=t.replace("  for s in entries:porch(e,s,'res',near)", """  if key=='70A' and i==8:e.face(L*.25,L*.75,H-5.8,H-3.7,.038,'number70')
  if art and art[1]==i:public_entry(e,art[2],'art',near,False)
  for s in entries:porch(e,s,'res',near)""")
p.write_text(t)
