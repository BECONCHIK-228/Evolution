from pathlib import Path
w=Path(__file__).parent;t=(w/'privet_corner_module.py').read_text();i=t.index('class EntryFacets');j=t.index('def leaf_patch');t=t[:i]+'''class WallFollowingPath(CPath):
 """The glass stays on the surveyed two wall planes, 0.18m in front.
 Door and single logo face Shakhterov avenue, not the house-corner bisector.
 """
 def __init__(self,f0,f1,tangent,offset,side0,side1,d=.18):
  self.f0=f0;self.f1=f1;self.C=f0.b;self.u=f0.u;self.v=f0.v
  assert abs(f0.u.dot(f1.u))<.003
  a=self.C-f0.u*side0-f0.v*d; b=self.C+f1.u*side1-f1.v*d
  # Exact miter of two offset supporting lines. Do not bulge toward the street.
  e=self.C-f0.v*d;q=self.C-f1.v*d;det=f0.u.x*f1.u.y-f0.u.y*f1.u.x
  delta=q-e;k=(delta.x*f1.u.y-delta.y*f1.u.x)/det;v=e+f0.u*k
  self.ps=[a,v,b];self.ss=[0.,(v-a).length,(v-a).length+(b-v).length];self.L=self.ss[-1]
  assert abs(self.ss[1]-(side0+d))<.004
  # Door sits in original avenue entrance bay, under the two rounded loggias.
  # t=76.55 retained source line; glass plane t=76.55, n=-0.18.
  self.mid=76.55-(f0.L-side0);self.doorHalf=1.09
  self.arc0=0.;self.arc1=self.ss[1];self.joins=[self.ss[1]]
  assert self.mid-2.7>0 and self.mid+2.25<self.ss[1]
 def cap_to_shell(self):
  # Narrow drip cap from thin fascia directly to the real building wall.
  # No annex canopy. Miter is filled by overlapping two tiny plates.
  self.sweep('Privet_Corner_SealedDeck','roof',0,self.L,.12,.43,3.285,3.299)
  print('R13 WALL LINE 0.18 m; nominal street view glass = n -0.21, fascia = n -0.357m, columns = -0.45m, lengths',self.ss,'door station',self.mid,flush=True)

''' + t[j:];t=t.replace('p=EntryFacets(f0,f1,3.40,1.77,f0.L-73.20,11.50,.245)','p=WallFollowingPath(f0,f1,3.40,1.77,f0.L-73.20,11.50,.18)')
# Slightly compress sign panel thickness and column thickness (the actual columns
# are proud of glazing, but the glass is physically at the house plane).
t=t.replace("p.sweep('Privet_Corner_ContinuousFrieze','shopTurquoise',0,p.L,-.177,.22,2.70,3.285)","p.sweep('Privet_Corner_ContinuousFrieze','shopTurquoise',0,p.L,-.154,.22,2.70,3.285)")
t=t.replace("p.sweep('Privet_Corner_ParapetCap','aluminum',0,p.L,-.181,.23,3.285,3.307)","p.sweep('Privet_Corner_ParapetCap','aluminum',0,p.L,-.165,.23,3.285,3.307)")
t=t.replace("p.sign_text('Privet_Corner_SingleSign','signWhite','ПРИВЕТ ИЗ СИБИРИ',s+.36,-.208,2.995,5.62,.385,.066);snow_logo(p,s-3.04,2.995)","p.sign_text('Privet_Corner_SingleSign','signWhite','ПРИВЕТ ИЗ СИБИРИ',s+.36,-.188,2.995,3.65,.32,.066);snow_logo(p,s-2.25,2.995)")
# Preserve source neighborhood; no arbitrary added new short rows, two straight wings.
t=t.replace('for off in(-1.78,1.78):','for off in(-1.78,1.78):')
t=t.replace("thresholds.append(threshold)","thresholds.append(threshold);threshold['outward']=[float(-f.v.x),float(-f.v.y)]",1)
t=t.replace('u0=p.L*f0a;orig=p.xy(u0,-1.05);tar=p.xy(u0,.072);','u0=p.L*f0a;orig=p.xy(u0,-1.05);tar=p.xy(u0,.072);')
t=t.replace('print(\'PRIVET_CORNER\',p.L,\'center\',threshold,\'arc\',p.arc0,p.arc1,flush=True)',"""print('PRIVET_CORNER',p.L,'center',threshold,'arc',p.arc0,p.arc1,flush=True)
 # Exact lower facade ray and view contract: avenue entrance along real facade.
 X,Y=f.xy(D/2,0.); ux,uy=-f.v.x,-f.v.y; tx,ty=f.u.x,f.u.y
 def cam(name,offset,dist,h,aim=1.8):
  return {'name':name,'eye':[X+tx*offset+ux*dist,h,Y+ty*offset+uy*dist], 'look':[X,aim,Y]}
 views=[cam('01-avenue-face-13',0,12,2.0),cam('02-avenue-oblique-13',6.9,10,2.25),cam('03-north-edge-13',11.3,6.6,2.6),cam('04-avenue-facade-overhead',4.,10.,11.,3.2)]
 (W/'r13-contract.json').write_text(json.dumps({'doorWorld':[X,Y],'toeWorld':threshold['toeWorld'],'outward':threshold['outward'],'thresholdTopM':.225,'viewContracts':views,'maxGlazingProjectionM':.21,'maxFriezeProjectionM':.345,'maxColumnProjectionM':.47,'streetFacadePlane':[[f0.a.x+J['pivot']['x'],f0.a.y+J['pivot']['z']],[f0.b.x+J['pivot']['x'],f0.b.y+J['pivot']['z']]],'northFacadePlane':[[f1.a.x+J['pivot']['x'],f1.a.y+J['pivot']['z']],[f1.b.x+J['pivot']['x'],f1.b.y+J['pivot']['z']]]},indent=2))""")
(w/'privet_corner_module.py').write_text(t)
