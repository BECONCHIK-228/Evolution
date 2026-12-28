import json,math
from pathlib import Path
R=Path(__file__).parent;q=json.load(open(R/'source/raw/House_89918237696-source.json'));ring=q['rings'][0]['vertices'];p=q['pivot'];a=ring[1];b=ring[2];tx=b['x']-a['x'];tz=b['y']-a['y'];L=math.hypot(tx,tz);tx/=L;tz/=L;nx=tz;nz=-tx
F=lambda s:11.5+(36.4-s)*.014+1.2*max(0,-s)/5.4;P=lambda s:F(s)+6.69;U=lambda s:.70-.25*max(0,min(1,(s-18)/27.));W=lambda s,d,y=0:[p['x']+a['x']+s*tx+d*nx,y,p['z']+a['y']+s*tz+d*nz]
def stage(w):return [(w[0]-667.3954)*.877472765+(w[2]-1398.01343)*-.479626466,-((w[0]-667.3954)*.479626466+(w[2]-1398.01343)*.877472765)]
def polygon(s0,s1,back,front,y,label):
 c=[(s0,back(s0)),(s1,back(s1)),(s1,front(s1)),(s0,front(s0))];Y=y if callable(y) else lambda s:y;ws=[W(s,d,Y(s)) for s,d in c];return {'name':label,'polygonSD':c,'world':ws,'stage':[stage(w) for w in ws],'height':Y((s0+s1)/2),'variableGrade':callable(y)}
retail=[polygon(0,L,lambda s:0,F,0,'main-retail'),polygon(-5.4,0,lambda s:-3,F,0,'bakery-annex')];platform=[polygon(0,18,lambda s:F(s)-.12,P,U,'upper-platform-south'),polygon(18,45,lambda s:F(s)-.12,P,U,'upper-platform-gentle-grade'),polygon(45,L,lambda s:F(s)-.12,P,U,'upper-platform-north'),polygon(-5.4,0,lambda s:F(s)-.12,P,U,'bakery-upper-red-platform')]
stairs=[];entrances=[];ramps=[]
for s,w,n,run in [(3.0,2.8,4,1.28),(15.0,3.8,4,1.28),(34.8,3.4,3,.96),(55.0,3.3,2,.90),(64.55,3.5,2,.90),(-2.7,2.24,4,1.10)]:
 aa=s-w/2;bb=s+w/2;ra=aa+.68 if s==15 else aa
 for i in range(n):stairs.append(polygon(ra,bb,lambda x,i=i:P(x)+run*i/n,lambda x,i=i:P(x)+run*(i+1)/n,lambda x,i=i:U(x)-(i+1)*(U(x)-.19)/n,f'step-{s}-{i+1}'))
 if s==15:
  qpoly=polygon(aa,ra,P,lambda x:P(x)+run,U,'short observed stroller ramp');qpoly['world'][2][1]=qpoly['world'][3][1]=.19;ramps.append(qpoly)
 toe=W(s,P(s)+run,.19);threshold=W(s,F(s)+.05,U(s));entrances.append({'edge':1,'s':s,'kind':'commercial annex' if s<0 else 'commercial','toeWorld':toe,'thresholdWorld':threshold,'toeStage':stage(toe),'thresholdStage':stage(threshold),'width':w,'stepCount':n,'run':run,'landingRayDepth':F(s)+.30})
model={'schema':2,'id':'89918237696','address':'Шахтёров 81Б','pivot':p,'faceEdge':1,'L':L,'formula':{'F':'11.5+(36.4-s)*.014 + 1.2*max(0,-s)/5.4','P':'F+6.69','upperY':'0.70-0.25*clamp((s-18)/27,0,1)','lowerY':.19},'retailFootprint':retail,'upperRedPlatform':platform,'stairToePolygons':stairs,'rampPolygons':ramps,'entrances':entrances};(R/'comfort-site.json').write_text(json.dumps(model,ensure_ascii=False,indent=2));print('FINAL comfort-site.json 2 retail /',len(platform),'upper /',len(stairs),'treads /',len(ramps),'ramp, 6 entries');print('\n'.join(f'{e["s"]} stage toe {e["toeStage"]} upper {e["thresholdWorld"][1]}' for e in entrances))
