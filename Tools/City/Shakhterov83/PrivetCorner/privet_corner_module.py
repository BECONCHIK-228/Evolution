# Focused reconstructed storefront from Nov 2025 card photos, and rounded upper
# loggia stack visible above the entrance. No photograph used as an asset.
import bisect
class CPath:
 def __init__(self,f0,f1,tangent,offset,side0,side1,small_offset=.24):
  # Quarter-arc at the exact 89.98-degree exterior corner, with smoothly
  # tapering wings matching adjacent non-target facade offsets.
  self.f0=f0;self.f1=f1;self.C=f0.b;u=f0.u;v=f0.v;self.u=u;self.v=v
  self.r=tangent+offset;self.L0=side0-tangent;self.L1=side1-tangent
  points=[];arc_index0=None;arc_index1=None
  def blend(a):return a*a*(3-2*a)
  N=max(2,math.ceil(self.L0/.30))
  for i in range(N+1):
   t=i/N;d=small_offset+(offset-small_offset)*blend(t);points.append(self.C-u*(side0-self.L0*t)-v*d)
  arc_index0=len(points)-1
  N=max(10,math.ceil(self.r*pi/2/.28))
  for i in range(1,N+1):
   q=i/N*pi/2;points.append(self.C-u*tangent+v*tangent+self.r*(u*sin(q)-v*cos(q)))
  arc_index1=len(points)-1
  N=max(2,math.ceil(self.L1/.30))
  for i in range(1,N+1):
   t=i/N;d=offset+(small_offset-offset)*blend(t);points.append(self.C+f1.u*(tangent+self.L1*t)-f1.v*d)
  self.ps=points;self.ss=[0.]
  for a,b in zip(points,points[1:]):self.ss.append(self.ss[-1]+(b-a).length)
  self.L=self.ss[-1];self.arc0=self.ss[arc_index0];self.arc1=self.ss[arc_index1];self.mid=(self.arc0+self.arc1)/2
 def raw0(self,s):
  s=min(self.L,max(0.,s));i=max(0,min(len(self.ss)-2,bisect.bisect_right(self.ss,s)-1));t=(s-self.ss[i])/max(1e-8,self.ss[i+1]-self.ss[i]);return self.ps[i].lerp(self.ps[i+1],t)
 def tangent(self,s):
  a=self.raw0(max(0.,s-.045));b=self.raw0(min(self.L,s+.045));u=b-a;return u.normalized()
 def raw(self,s,n=0):
  u=self.tangent(s);return self.raw0(s)+Vector((-u.y,u.x))*n
 def p(self,s,n,z):return world(self.raw(s,n),z)
 def xy(self,s,n):
  a=self.raw(s,n);return [a.x+J['pivot']['x'],a.y+J['pivot']['z']]
 def plane(self,s0,s1,name):return F(self.raw0(s0),self.raw0(s1),name)
 def breakpoints(self,a,b):return sorted(set([a,b]+[s for s in self.ss if a+.00001<s<b-.00001]))
 def sweep(self,g,m,a,b,n0,n1,z0,z1):
  if b-a<.0002:return
  ts=self.breakpoints(a,b);vv=[];ff=[]
  for s in ts:vv.extend([self.p(s,n0,z0),self.p(s,n1,z0),self.p(s,n0,z1),self.p(s,n1,z1)])
  for k in range(len(ts)-1):
   i=4*k;j=i+4;ff.extend([[i,i+1,j+1,j],[i+2,j+2,j+3,i+3],[i,j,j+2,i+2],[j+1,i+1,i+3,j+3]])
  n=len(vv)-4;ff.extend([[1,0,2,3],[n,n+1,n+3,n+2]])
  add(g,m,vv,ff,rev=(SIGNX==1))
 def sign_text(self,g,m,body,s,n,z,width,height,depth=.055):
  # Editable .blend sign reads normally; same per-label chirality correction as
  # earlier calibrated FBX pipeline, mapped along the gently rounded fascia.
  cu=bpy.data.curves.new(g+'__'+body,'FONT');cu.font=fonts['c'];cu.body=body;cu.align_x='CENTER';cu.align_y='CENTER';cu.resolution_u=4;cu.extrude=depth/2
  ob=bpy.data.objects.new(g+'__'+body,cu);S.collection.objects.link(ob);cu.materials.append(Mats[m]);bpy.context.view_layer.update();tmp=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=tmp.to_mesh();vs=[v.co.copy() for v in me.vertices];x0=min(v.x for v in vs);x1=max(v.x for v in vs);z0=min(v.y for v in vs);z1=max(v.y for v in vs);xx=(x0+x1)/2;zz=(z0+z1)/2
  def cv(v,sign):return self.p(s+sign*(v.x-xx)*width/max(.001,x1-x0),n-v.z,z+(v.y-zz)*height/max(.001,z1-z0))
  name=g+'__'+m;first=len(batches.get(name,{}).get('v',[]));pf=len(batches.get(name,{}).get('f',[]));add(g,m,[cv(v,-1) for v in vs],[list(p.vertices)for p in me.polygons],rev=(SIGNX!=1));u=self.tangent(s)
  labelInfos[name].append({'text':body,'center':list(self.p(s,n,z)),'axis':list(Vector((u.x,-u.y,0))),'start':first,'count':len(vs),'faceStart':pf,'faceCount':len(me.polygons),'vertices':[tuple(cv(v,1))for v in vs]})
  tmp.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True)

class WallFollowingPath(CPath):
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

def leaf_patch(f,g,t,z,r=.069,rot=pi/4,n0=-.032,n1=-.028):
 # Four separate geometric white leaf petals; an alternating lattice gives the
 # distinctive frosted-glass band without photographic texture/copyright asset.
 for k in range(4):
  a=rot+k*pi/2;ux,uy=cos(a),sin(a);vx,vy=-uy,ux
  poly=[]
  for h,w in [(r*.15,0),(r*.58,r*.30),(r*.98,0),(r*.58,-r*.30)]:poly.append((t+ux*h+vx*w,z+uy*h+vy*w))
  f.facadepoly(g,'signWhite',n0,n1,poly)
def frost_band(f,g,l,r):
 # Two and a half staggered rows of opaque white petals, small dark gaps.
 step=.172
 for j,z in enumerate((.575,.735,.895)):
  x=l+.105+(step*.5 if j%2 else 0)
  while x<r-.105:
   leaf_patch(f,g,x,z,.106,pi/4);x+=step

def curved_glass_panel(f,g,lo,hi,z0,z1,mat='glass1',frost=True,door=False):
 # Flat glazing facets with separately modeled gray aluminium rails; window is
 # recessed a few millimetres from painted mullions. No duplicate panel boxes.
 if hi-lo<.08:return
 f.rect(g,mat,lo+.044,hi-.044,z0+.035,z1-.035,.013,scale=(2.0,2.0))
 f.box(g,'black',lo+.012,hi-.012,.056,.105,z0+.012,z1-.012)
 for x in(lo,hi):f.box(g,'aluminum',x-.025,x+.025,-.03,.04,z0,z1)
 for z in(z0,z1):f.box(g,'aluminum',lo+.026,hi-.026,-.03,.04,z-.026,z+.026)
 if frost:frost_band(f,g+'-Frost',lo+.045,hi-.045)
 if door:
  x=hi-.14 if (lo+hi)/2<f.L/2 else lo+.14
  f.rod(g,'aluminum',(x,-.085,z0+.90),(x,-.085,z0+1.31),.015,8)
  f.rod(g,'aluminum',(x,-.055,z0+.90),(x,-.085,z0+.90),.013,8)
  f.rod(g,'aluminum',(x,-.055,z0+1.31),(x,-.085,z0+1.31),.013,8)
  for z in(z0+.22,z1-.26):f.pbox(g,'pipe',lo+.055 if (hi+lo)/2<f.L/2 else hi-.055,-.042,z,.046,.039,.096)

def snow_logo(path,s,z):
 # Raised sixfold turquoise-backed white Siberian snowflake, center hexagonal
 # ring and six stylized sprigs. Approximate geometric recreation from the 2025 card.
 f=path.plane(s-.37,s+.37,'PrivetLogo');c=f.L/2;r=.293
 star=[(c+(r if k%2==0 else r*.77)*cos(pi/6+k*pi/6),z+(r if k%2==0 else r*.77)*sin(pi/6+k*pi/6)) for k in range(12)]
 f.facadepoly('Privet_Corner_Logo','shopTurquoise',-.227,-.174,star)
 for rr in(.066,.108):
  pts=[(c+rr*cos(pi/6+i*pi/3),z+rr*sin(pi/6+i*pi/3)) for i in range(7)]
  for (x,y),(xx,yy) in zip(pts,pts[1:]):f.rod('Privet_Corner_Logo','signWhite',(x,-.238,y),(xx,-.238,yy),.010,6)
 for k in range(6):
  a=pi/2+k*pi/3;ux,uy=cos(a),sin(a);vx,vy=-uy,ux
  A=(c+ux*.108,z+uy*.108);B=(c+ux*.267,z+uy*.267);f.rod('Privet_Corner_Logo','signWhite',(A[0],-.239,A[1]),(B[0],-.239,B[1]),.009,6)
  for q in(.153,.192,.230):
   for sm in(-1,1):
    p=[(c+ux*q,z+uy*q),(c+ux*(q+.023)+vx*sm*.049,z+uy*(q+.023)+vy*sm*.049),(c+ux*(q+.052)+vx*sm*.033,z+uy*(q+.052)+vy*sm*.033),(c+ux*(q+.032),z+uy*(q+.032))];f.facadepoly('Privet_Corner_Logo','signWhite',-.254,-.239,p)
  # tip leaf, like the photographed six-branch decorative flower
  p=[(c+ux*.249,z+uy*.249),(c+ux*.269+vx*.017,z+uy*.269+vy*.017),(c+ux*.291,z+uy*.291),(c+ux*.269-vx*.017,z+uy*.269-vy*.017)];f.facadepoly('Privet_Corner_Logo','signWhite',-.254,-.239,p)

def privet_corner(f0,f1):
 # Bright continuous fascia, original 20.3m retail envelope; taper back to the
 # immediately adjacent Bakery / Commission facade, only this corner replaced.
 p=WallFollowingPath(f0,f1,3.40,1.77,f0.L-73.20,11.50,.18);s=p.mid;p.cap_to_shell()
 doorA=s-p.doorHalf;doorB=s+p.doorHalf
 # A continuous narrow light tile plinth, exactly interrupted at the flat entrance.
 for a,b in ((0,doorA),(doorB,p.L)):
  p.sweep('Privet_Corner_Plinth','shopWhite',a,b,-.023,.135,.185,.305)
  p.sweep('Privet_Corner_Sill','aluminum',a,b,-.045,.04,.305,.352)
 p.sweep('Privet_Corner_MasonryBacking','shopSlate',0,p.L,.16,.28,.19,2.62)
 p.sweep('Privet_Corner_Soffit','black',0,p.L,-.19,.25,2.60,2.70)
 p.sweep('Privet_Corner_ContinuousFrieze','shopTurquoise',0,p.L,-.154,.22,2.70,3.285)
 p.sweep('Privet_Corner_ParapetCap','aluminum',0,p.L,-.165,.23,3.285,3.307)
 # Narrow dark fascia underside shadow line; deliberately not two boxed stores.
 p.sweep('Privet_Corner_TransomTrim','black',0,p.L,-.092,.075,2.565,2.60)
 # Perimeter glazing divided into realistic panels and upper transom. Actual
 # centered doors face the plaza, and adjacent columns conceal panel joints.
 def side_panels(a,b,n0):
  n=max(1,round((b-a)/1.20));cuts=[a+(b-a)*i/n for i in range(n+1)]
  for i in range(n):
   f=p.plane(cuts[i],cuts[i+1],'PrivetPanel');mat=('glass1','glass2','glass1','glass4')[(i+n0)%4];curved_glass_panel(f,'Privet_Corner_Vitrines',.0,f.L,.35,2.11,mat,True);curved_glass_panel(f,'Privet_Corner_Transoms',.0,f.L,2.136,2.555,'glass2',False)
 for a,b,seed in ((.025,doorA,0),(doorB,p.L-.025,2)):
  cuts=[a]+[j for j in p.joins if a+.02<j<b-.02]+[b]
  for i,(l,r) in enumerate(zip(cuts,cuts[1:])):side_panels(l,r,seed+i)
 # Chord, not a curved glass leaf: real pair of near-flush doors, transom and frame.
 f=p.plane(doorA,doorB,'PrivetEntrance');D=f.L;curved_glass_panel(f,'Privet_Corner_Entrance',0,D/2,.225,2.11,'glass1',True,True);curved_glass_panel(f,'Privet_Corner_Entrance',D/2,D,.225,2.11,'glass1',True,True);curved_glass_panel(f,'Privet_Corner_EntranceTransom',0,D,2.136,2.555,'glass2',False)
 # Low threshold above measured .165-.178m approach; underside overlaps it. No stairs.
 f.box('Privet_Corner_Threshold','plinthDark',-.05,D+.05,-.135,.19,.140,.225)
 f.box('EntrySteps_Collision','collision',-.05,D+.05,-.135,.19,.140,.225)
 # Glass line physically closes the exterior; no new interior or pass-through void.
 p.sweep('PrivetShopWall_Collision','collision',0,p.L,.072,.16,.2,2.60)
 for off in(-1.78,1.78):
  cs=s+off;fcl=p.plane(cs-.34,cs+.34,'PrivetColumn');c=fcl.L/2
  fcl.box('Privet_Corner_Columns','shopWhite',c-.27,c+.27,-.245,.085,.19,2.415)
  fcl.box('Privet_Corner_Columns','aluminum',c-.273,c+.273,-.247,-.228,.985,.995)
  # Chamfered projecting square capital as photographed.
  fcl.ppoly('Privet_Corner_Capitals','shopWhite',c-.47,c+.47,[(-.29,2.48),(-.245,2.415),(.085,2.415),(.145,2.48),(.18,2.605),(-.32,2.605)])
  for t in (c-.16,c+.16):
   fcl.disk('Privet_Corner_BaseVents','aluminum',t,-.254,.295,.050,.024,12);fcl.disk('Privet_Corner_BaseVents','black',t,-.270,.295,.033,.020,12)
 # One clear sign, only at entrance. Retain source readability and corrected FBX chirality.
 p.sign_text('Privet_Corner_SingleSign','signWhite','ПРИВЕТ ИЗ СИБИРИ',s+.36,-.188,2.995,3.65,.32,.066);snow_logo(p,s-2.25,2.995)
 # Storefront-end closure panels join the exact neighbors without altering them.
 for a in(0,p.L-.045):p.sweep('Privet_Corner_EndClosure','shopSlate',a,min(p.L,a+.045),-.175,.30,.19,2.70)
 # Physical threshold manifest uses the outer lip and central door exactly.
 t=D/2;threshold={'address':address,'kind':'Privet_Corner_Entrance-flat','centreWorld':f.xy(t,-.135),'toeWorld':f.xy(t,-.135),'doorWorld':f.xy(t,0.),'thresholdWorld':f.xy(t,0.),'width':D+.10,'outer':.135,'top':.225,'bottom':.140,'flatThreshold':True,'polygon':[f.xy(-.05,-.135),f.xy(D+.05,-.135),f.xy(D+.05,.19),f.xy(-.05,.19)]};thresholds.append(threshold);threshold['outward']=[float(-f.v.x),float(-f.v.y)]
 # Native probe contract from exact authored path and threshold; all rays in world X/Z.
 probes=[]
 for f0a in (.12,.28,.50,.72,.88):
  u0=p.L*f0a;orig=p.xy(u0,-1.05);tar=p.xy(u0,.072);dx=tar[0]-orig[0];dz=tar[1]-orig[1];ln=math.hypot(dx,dz)
  for y in (.70,1.65):probes.append(dict(label=f"Privet arc {f0a:.2f} {y:.2f}",mesh="PrivetShopWall_Collision",origin=[orig[0],y,orig[1]],direction=[dx/ln,0,dz/ln],distance=ln,tolerance=.025))
 for off in (-.72,0.,.72):
  for n in (-.09,.075):
   x,y=f.xy(D/2+off,n);probes.append(dict(label=f"Privet flat threshold {off:.2f} {n:.2f}",mesh="EntrySteps_Collision",origin=[x,1.3,y],direction=[0,-1,0],height=.225,distance=1.3-.225,tolerance=.006))
 (W/"privet-physics-probes.json").write_text(json.dumps({"rays":probes,"removedEntries":["Avenue_Shop_10-entrance","North_Shop_01-entrance"],"threshold":threshold},ensure_ascii=False,indent=2))
 print('PRIVET_CORNER',p.L,'center',threshold,'arc',p.arc0,p.arc1,flush=True)
 # Exact lower facade ray and view contract: avenue entrance along real facade.
 X,Y=f.xy(D/2,0.); ux,uy=-f.v.x,-f.v.y; tx,ty=f.u.x,f.u.y
 def cam(name,offset,dist,h,aim=1.8):
  return {'name':name,'eye':[X+tx*offset+ux*dist,h,Y+ty*offset+uy*dist], 'look':[X,aim,Y]}
 views=[cam('01-avenue-face-13',0,12,2.0),cam('02-avenue-oblique-13',6.9,10,2.25),cam('03-north-edge-13',11.3,6.6,2.6),cam('04-avenue-facade-overhead',4.,10.,11.,3.2)]
 (W/'r13-contract.json').write_text(json.dumps({'doorWorld':[X,Y],'toeWorld':threshold['toeWorld'],'outward':threshold['outward'],'thresholdTopM':.225,'viewContracts':views,'maxGlazingProjectionM':.21,'maxFriezeProjectionM':.345,'maxColumnProjectionM':.47,'streetFacadePlane':[[f0.a.x+J['pivot']['x'],f0.a.y+J['pivot']['z']],[f0.b.x+J['pivot']['x'],f0.b.y+J['pivot']['z']]],'northFacadePlane':[[f1.a.x+J['pivot']['x'],f1.a.y+J['pivot']['z']],[f1.b.x+J['pivot']['x'],f1.b.y+J['pivot']['z']]]},indent=2))

class BPath(CPath):
 # A shallow convex loggia on ONE avenue wall, not a 90-degree wrap.
 # Outer endpoints are fixed to the previous bay edges; centre bow ~29cm.
 def __init__(self,f,a,b,d=.91,bow=.29):
  self.ps=[]
  for i in range(19):
   u=i/18;t=a+(b-a)*u;n=-d-bow*sin(pi*u)
   self.ps.append(f.a+f.u*t+f.v*n)
  self.ss=[0.]
  for p0,p1 in zip(self.ps,self.ps[1:]):self.ss.append(self.ss[-1]+(p1-p0).length)
  self.L=self.ss[-1];self.arc0=0.;self.arc1=self.L;self.mid=self.L/2

def avenue_bowed_loggia(f,a,b,z,lev,bi):
 # Nov 2025 card photo #38: the curved bay stack is in front of the avenue,
 # several metres before a plain right-angle building corner. Two adjacent
 # gently faceted concrete balconies share the native architectural end fins.
 q=BPath(f,a,b);g='Privet_Avenue_BowedLoggia_%s_%02d'%(('A' if bi==1 else 'B'),lev+1)
 slab=z+.12;rail=z+1.02;top=z+2.67
 q.sweep(g,'balconyDark',0,q.L,-.043,1.30,slab-.16,slab)
 q.sweep(g,'balcony',0,q.L,-.014,.102,slab,rail)
 q.sweep(g,'balconyDark',0,q.L,-.033,.125,rail-.095,rail-.055)
 q.sweep(g,'balcony',0,q.L,-.045,1.30,top,top+.13)
 q.sweep(g,'pipe',0,q.L,-.047,.10,top+.111,top+.142)
 N=4
 style='pvc' if lev in (0,1,3) or (lev==2 and bi==1) else 'wood'
 for i in range(N):
  ff=q.plane(q.L*i/N,q.L*(i+1)/N,g);mat=('glass2','glass1','glass3','glass2')[(i+lev+bi)%4]
  ff.rect(g,mat,.035,ff.L-.035,rail+.035,top-.036,.018)
  ff.rect(g,'black',.025,ff.L-.025,rail+.012,top-.015,.105)
  for x in(0,ff.L):ff.box(g,style,x-.029,x+.029,-.032,.053,rail,top)
  for zz in(rail+.02,top-.02):ff.box(g,style,.028,ff.L-.028,-.032,.053,zz-.025,zz+.025)
 # Direct returns back to the existing wall and the original angular fins.
 for x in(a+.05,b-.05):
  f.box(g,'balcony',x-.065,x+.065,-.91,.045,slab,rail)
 for x in(a-.055,b+.055):
  f.ppoly(g,'balcony',x-.19,x+.19,[(-.025,z+.06),(-.96,z+.09),(-1.06,z+.52),(-.99,z+1.30),(-.81,z+1.77),(-.01,z+2.10)])
 if lev==4:
  q.sweep(g,'balcony',0,q.L,-.21,1.33,top+.08,top+.31)
  for x in(a-.07,b+.07):
   f.ppoly(g,'balcony',x-.22,x+.22,[(-.06,top+.16),(-1.13,top+.19),(-1.12,top+.40),(-.30,top+1.01),(.02,top+1.29)])
