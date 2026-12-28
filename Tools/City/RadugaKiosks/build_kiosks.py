import bpy, math, mathutils, bmesh, json, os, random
from mathutils import Vector, Matrix
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'models'; OUT.mkdir(exist_ok=True)
PRE=ROOT/'preview'; PRE.mkdir(exist_ok=True)
random.seed(17)
# Original geometry only: no panorama imagery embedded. Local model front is -Y; X goes northward along avenue.
PALETTE={
 'WarmYellow':((.95,.58,.035),.47,.05),'YellowLight':((1,.78,.035),.48,.05),'Green':((.025,.34,.15),.53,.1),'SignGreen':((.035,.39,.17),.43,.05),
 'Red':((.70,.022,.035),.48,.04),'RedDark':((.50,.014,.025),.53,.06),'Orange':((.96,.21,.035),.52,.05),'Rust':((.33,.12,.035),.66,.25),
 'Cream':((.84,.85,.82),.54,.12),'White':((.93,.94,.92),.42,.15),'GrayLight':((.57,.60,.59),.60,.14),'PanelGray':((.31,.34,.35),.55,.18),
 'GrayDark':((.13,.16,.17),.63,.18),'Black':((.018,.022,.023),.42,.1),'Brown':((.19,.12,.09),.65,.08),'BrownRed':((.38,.13,.075),.61,.08),
 'Zinc':((.50,.57,.60),.40,.57),'Steel':((.37,.41,.42),.34,.73),'Glass':((.18,.27,.29),.14,.20),'GlassLight':((.34,.45,.46),.18,.16),
 'DarkGlass':((.045,.085,.09),.19,.07),'Interior':((.40,.31,.22),.78,0),'Wood':((.54,.35,.17),.68,0), 'Turquoise':((.025,.57,.57),.48,.04),
 'Sand':((.66,.57,.43),.83,0),'PosterRed':((.85,.07,.07),.51,0),'PosterBlue':((.045,.32,.72),.52,0),'PosterGreen':((.10,.58,.18),.50,0),'PosterGold':((.96,.77,.13),.50,0),
 'PosterCream':((.92,.91,.72),.58,0),'Concrete':((.52,.51,.47),.87,0),'Paving':((.46,.36,.28),.87,0),'IceBlue':((.17,.77,.83),.54,0),'SignWhite':((.99,.99,.97),.45,.05),'SignGold':((.98,.73,.11),.50,.05), 'SignPurple':((.43,.15,.61),.42,.04)}
MATS={}
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; SERIF='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
# (lon,lat,width along street,depth,wall h) sizes estimated from measured satellite/photo.
ASSETS={
 'Raduga85Podorozhnik':(86.116674,55.400072,5.25,7.50,2.77),
 'Raduga85Stoloto':(86.116749,55.400119,3.55,3.65,2.85),
 'Raduga85SnezhnyGorodok':(86.116567,55.400085,3.22,3.20,2.58),
 'Raduga83SibirskieBlinyT2':(86.116430,55.399818,7.25,4.55,2.84),
 'Raduga83ShoeRepair':(86.116358,55.399860,3.45,3.18,2.60),
 'Raduga83TabakVape':(86.116287,55.399880,3.65,4.40,2.62),
 'Raduga85MzhkStop':(86.117226,55.400658,9.0,3.15,2.88)}
# tangent derived from exact Evolution frame; front ('out') points ESE. Blender world aligned x,-worldZ, z height.
TAN=(.479626466,.877472765); NORM=(.877472765,-.479626466)
# local map x=u along TAN, y=v inward (-NORM). reflection because Unity prefab mirror compensates.
TRANS=Matrix(((TAN[0],-NORM[0],0,0),(-TAN[1],NORM[1],0,0),(0,0,1,0),(0,0,0,1)))
PARTS=[]; COLL=[]; ALT=[]

def mat(k):
 if k in MATS:return MATS[k]
 rgb,rough,metal=PALETTE[k]; m=bpy.data.materials.new(k);m.diffuse_color=(*rgb,1);m.use_nodes=True
 node=m.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(*rgb,1);node.inputs['Roughness'].default_value=rough;node.inputs['Metallic'].default_value=metal
 if 'Glass' in k:node.inputs['Coat Weight'].default_value=.35
 MATS[k]=m;return m

def add(o,k,kind='render'):
 o.data.materials.append(mat(k)); (COLL if kind=='collision' else ALT if kind=='alt' else PARTS).append(o);return o

def cube(name,x,y,z,dx,dy,dz,k,kind='render',bev=0):
 if min(dx,dy,dz)<=0:return None
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.name=name;o.dimensions=(dx,dy,dz);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if bev>0 and kind=='render':
  md=o.modifiers.new('Small material edge','BEVEL');md.width=min(bev,min(dx,dy,dz)*.12);md.segments=2; bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=md.name)
 return add(o,k,kind)

def cyl(name,x,y,z,r,depth,k,verts=20,rot=(0,0,0),kind='render'):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=(x,y,z),rotation=rot);o=bpy.context.object;o.name=name;return add(o,k,kind)

def box_between(name,p1,p2,thick,k):
 p1,p2=Vector(p1),Vector(p2);d=p2-p1;o=cube(name,*((p1+p2)/2),thick,thick,d.length,k);o.rotation_euler=d.to_track_quat('Z','Y').to_euler();return o

def prism(name,poly,z0,z1,k,kind='render'):
 vs=[(x,y,z) for z in (z0,z1) for x,y in poly];n=len(poly);fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);return add(o,k,kind)

def roundrect(w,d,r):
 p=[]
 for cx,cy,a in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)]:
  for ang in [a,a+22.5,a+45,a+67.5,a+90]:p.append((cx+r*math.cos(math.radians(ang)),cy+r*math.sin(math.radians(ang))))
 return p

def facepos(u,v,face):
 # u is horizontal in plane, v is normal outward coordinate positive
 if face=='front':return u,-v,0
 if face=='back':return -u,v,math.pi
 if face=='right':return v,u,math.pi/2
 if face=='left':return -v,-u,-math.pi/2

def panel(name,u,v,z,w,h,thickness,k,face='front',kind='render',bev=0):
 x,y,r=facepos(u,v,face);o=cube(name,x,y,z,w,thickness,h,k,kind,bev);o.rotation_euler[2]=r;return o

def label(txt,u,v,z,w,h,k='SignWhite',face='front',bold=True,extr=.009,kind='render',name='Lettering'):
 # physically extruded independent vector lettering. Keep words readable; no screenshots used.
 cu=bpy.data.curves.new(name,'FONT');cu.body=txt;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=1;cu.extrude=extr;cu.bevel_depth=.0018;cu.resolution_u=4;cu.bevel_resolution=1
 try:cu.font=bpy.data.fonts.load(FONT if bold else REG,check_existing=True)
 except:pass
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o);bpy.context.view_layer.update();dims=o.dimensions.copy(); f=min(w/max(dims.x,1e-4),h/max(dims.y,1e-4));o.scale=(f,f,f);x,y,r=facepos(u,v,face);o.location=(x,y,z);o.rotation_euler=(math.pi/2,0,r);
 for q in bpy.context.selected_objects:q.select_set(False)
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False);return add(o,k,kind)

def sign_poly(name, points, u,v,z,scale,k,face='front',th=.006):
 # Extruded independent vector contour drawn from geometric reference. Points are normalized local image plane.
 vs=[]
 for off in [-th/2,th/2]:
  for px,pz in points:
   x,y,_=facepos(u+px*scale,v+off,face);vs.append((x,y,z+pz*scale))
 n=len(points);fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 return add(o,k)

def leaf_mark(u,v,z,s,k,face='front'):
 sign_poly('Original leaf emblem',[(0,-.18),(-.19,-.02),(-.27,.20),(-.20,.32),(0,.22),(.19,.03),(.18,-.15)],u,v,z,s,k,face)
 sign_poly('Original leaf emblem',[(0,-.10),(.10,.19),(.30,.30),(.27,.12),(.17,-.07),(.04,-.22)],u,v,z,s,k,face)
 sign_poly('Emblem stem',[(-.012,-.30),(.018,-.30),(.025,.20),(-.005,.20)],u,v+.008,z,s,k,face)

def facade_glass(u,v,z,w,h,face='front',door=False,lower=False,frame='White',glass='Glass'):
 panel('Glass',u,v,z,w-.075,h-.075,.026,glass,face)
 for a in [-1,1]:
  panel('Mullion',u+a*(w/2-.022),v+.026,z,.048,h,.055,frame,face)
  panel('Rail',u,v+.026,z+a*(h/2-.025),w,.05,.055,frame,face)
 if door or lower: panel('Transom',u,v+.032,z-h*.13,w,.047,.052,frame,face)
 if door:
  x,y,r=facepos(u+w*.32,v+.073,face);o=cyl('Door handle',x,y,z,.016,.25,'Steel',12);o.rotation_euler[2]=r
  panel('Kickplate',u,v+.032,z-h*.37,w-.085,h*.20,.03,'PanelGray',face)

def glazed_row(u0,u1,v,z0,z1,n,face='front',door_i=(),frame='White',glass='Glass'):
 for i in range(n):
  w=(u1-u0)/n; facade_glass(u0+(i+.5)*w,v,(z0+z1)/2,w,z1-z0,face,i in door_i,False,frame,glass if i%4 else 'GlassLight')

def seam_lines(face,w,v,h,panelh=.58,k='GrayDark'):
 for z in [panelh*i for i in range(1,int(h/panelh)+1)]:panel('Panel horizontal seam',0,v+.005,z,w,.012,.008,k,face)

def roof(w,d,h,r=0,k='Zinc'):
 if r:prism('Rounded metal fascia roof',roundrect(w+.09,d+.09,r),h-.05,h+.12,k)
 else:cube('Flat folded roof',0,0,h+.025,w+.16,d+.16,.17,k,bev=.025)
 # raised narrow profile seams; simple non-shadow-cluttering standing seams
 for i in range(max(2,int(d/.55))):
  y=-d/2+.24+i*.55
  if y<d/2-.12:cube('Standing seam',0,y,h+.12,max(.2,w-.22),.015,.026,'Steel')

def vent(x,y,h,s=.25):
 cube('Roof duct base',x,y,h+.12,s*1.6,s*1.6,.18,'Zinc',bev=.012);cyl('Exhaust pipe',x,y,h+.32,s*.30,.36,'Steel');cyl('Vent hood',x,y,h+.52,s*.58,.07,'Zinc')

def bins(x,y,z=0):
 cyl('Litter bin',x,y,z+.30,.19,.59,'GrayDark',16);cyl('Bin rim',x,y,z+.58,.21,.055,'Black',16)

def shelf_inside(x,y,w,h=1.5):
 for z in [.45,.85,1.25,1.65]:
  cube('Display shelf',x,y,z,w,.29,.035,'Steel');
  for i in range(max(2,int(w/.19))):
   rgb=['PosterRed','PosterCream','PosterGreen','PosterBlue','PosterGold'][int((i*3+z*13)%5)];cube('Product box',x-w/2+.1+i*.19,y-.015,z+.078,.13,.16,.13,rgb,bev=.006)

def poster(u,v,z,w,h,face='front',base='PosterCream'):
 panel('Poster backing',u,v,z,w,h,.014,base,face)
 for i in range(5):
  c=['PosterRed','PosterGreen','PosterBlue','PosterGold','PosterCream'][i];panel('Stylised non-branded menu strip',u,v+.012,z+h*.32-i*h*.14,w*.76,h*.085,.011,c,face)

def plate(w,d,h,k='Concrete'):
 cube('Low foundation skirting',0,0,.045,w+.05,d+.05,.09,k,bev=.015)

def marker_body(w,d,h,name='Body_Collision',cx=0,cy=0):cube(name,cx,cy,h/2,w,d,h,'Concrete','collision')

def podorozhnik(w,d,h):
 # Chamfered/octagonal metal kiosk. Closed body with separate front service glazing.
 r=.67;poly=roundrect(w,d,r)
 prism('Deep green base plinth',poly,0,.37,'Green');prism('Ochre painted envelope',poly,.36,h-.30,'WarmYellow')
 # exterior facade skin not photo; front windows overlay actual recessed cut-like openings
 y=d/2+.012
 panel('Service glazing recess',-.58,y,1.40,3.42,1.72,.035,'GrayDark');
 glazed_row(-2.20,-.94,y+.028,.42,2.37,1,door_i=(0,),frame='YellowLight')
 glazed_row(-.90,1.66,y+.028,1.18,2.37,3,frame='YellowLight'); panel('Service counter green',.38,y+.12,1.11,2.60,.14,.26,'Green',bev=.012)
 for q in [-1.25,.25,1.5]:poster(q,y+.06,.84,.40,.48,base='PosterCream')
 prism('Continuous rounded yellow cornice',roundrect(w+.07,d+.07,r),h-.33,h+.05,'YellowLight')
 # front and side yellow slogan with green vector lettering
 label('мини  КАФЕ',0,d/2+.07,h-.12,w-1,.27,'SignGreen')
 label('ПОДОРОЖНИК',0,w/2+.07,1.91,d-1.10,.32,'SignGreen','right')
 label('Чтобы подкрепиться',0,w/2+.07,1.48,d-1.2,.26,'SignGreen','right',bold=False)
 label('С УДОВОЛЬСТВИЕМ',0,w/2+.07,1.02,d-1.25,.25,'SignGreen','right')
 # raised round signature sign on slender pole, guy supports visible above roof
 roof(w,d,h,r,'Zinc');vent(-.8,.4,h,.25);vent(1.0,.2,h,.28)
 cyl('Tall kiosk sign mast',.55,.20,h+1.00,.035,1.9,'WarmYellow');cyl('Sign disc',.55,.05,h+2.10,.57,.17,'YellowLight',40,(math.pi/2,0,0))
 label('ПОДОРОЖНИК',.55,.055,h+1.94,1.0,.13,'SignGreen');leaf_mark(.55,.058,h+2.24,1.02,'SignGreen')
 box_between('Sign support guy',(.55,.20,h+1.52),(-1.6,-1.7,h+.13),.016,'Steel');box_between('Sign support guy',(.55,.20,h+1.52),(1.6,1.7,h+.13),.016,'Steel')
 marker_body(w-.08,d-.08,h-.08)

def stoloto(w,d,h):
 plate(w,d,h,'Concrete');y=d/2
 # opaque rear & small sides + visible glass row. Interior seating/desk seen behind glazing.
 panel('Rear insulated panel',0,y,.5*(h-.25),w,h-.25,.12,'GrayLight','back');
 for face in ['front','right','left']:
  v=y if face=='front' else w/2;ww=w if face=='front' else d
  glazed_row(-ww/2+.09,ww/2-.09,v,.12,h-.38,3,face,(2,) if face=='front' else (),frame='White')
  panel('Fascia silver perimeter',0,v+.035,h-.18,ww+.09,.48,.12,'GrayLight',face,bev=.02);panel('Bright yellow fascia',0,v+.111,h-.18,ww-.12,.36,.025,'YellowLight',face)
  label('●  СТОЛОТО',0,v+.135,h-.19,ww-.27,.27,'Black',face)
 for q in [-1.16,.06]:poster(q,y+.06,1.66,.33,.41)
 cube('Ticket counter',-.4,.60,1.04,1.9,.55,.10,'Wood');cube('Counter base',-.4,.60,.50,1.8,.45,.95,'GrayLight');cube('Seat',.72,.5,.49,.40,.40,.08,'GrayDark');cyl('Seat leg',.72,.5,.24,.04,.48,'Steel')
 roof(w,d,h,0,'Zinc');vent(-.75,.65,h,.16);marker_body(w-.05,d-.05,h-.1)

def snow(w,d,h):
 # service window faces southwest/dwelling side: front and left visible from branch
 plate(w,d,h);cube('Insulated gray booth',0,0,h/2,w,d,h,'GrayLight',bev=.012)
 for face in ['front','left']:
  v=d/2 if face=='front' else w/2;ww=w if face=='front' else d
  panel('Turquoise icecream brand fascia',0,v+.075,h-.17,ww+.10,.35,.11,'Turquoise',face)
  label('МОРОЖЕНОЕ',0,v+.14,h-.17,ww-.15,.23,'SignWhite',face)
  panel('Navy roof drip edge',0,v+.110,h+.022,ww+.12,.10,.045,'GrayDark',face)
  if face!='left':continue
  panel('Recess frame',0,v+.045,1.40,ww-.40,1.23,.055,'White',face)
  poster(-.28,v+.085,1.40,ww-.96,1.02,face,'PosterBlue')
  panel('Square service window',ww*.34,v+.115,1.37,.68,.77,.024,'DarkGlass',face);panel('Service sill',ww*.34,v+.15,.96,.78,.08,.28,'White',face)
  panel('White shutter roller',0,v+.15,2.035,ww-.38,.20,.18,'White',face)
  panel('Partly lowered shutter',0,v+.125,1.87,ww-.55,.16,.035,'Cream',face)
  for zz in [1.84,1.88,1.92]:panel('Rolled slat',0,v+.15,zz,ww-.58,.009,.009,'GrayLight',face)
  # stylized colorful ice cream packaging on service panel
  for i in range(6):
   for j in range(3):panel('Individual ice cream product block',-1.11+i*.26,v+.106,.98+j*.28,.19,.20,.012,['IceBlue','PosterGold','PosterCream','PosterGreen','PosterRed'][(i+j*2)%5],face)
 # Irregular pastel side advertisement synthesized as colored original geometric product silhouettes.
 panel('Side poster',0,d/2+.03,1.35,w-.25,1.95,.016,'PosterCream','front')
 for k in range(5):
  uu=-w/2+.43+k*.53;panel('Pastel advertisement tile',uu,d/2+.045,1.37,.50,1.63,.016,['IceBlue','PosterCream','PosterGold','PosterBlue','PosterCream'][k],'front')
  panel('Stylised ice cream bar',uu,d/2+.06,1.48,.23,.70,.02,['White','Brown','PosterRed','PosterCream','BrownRed'][k],'front');panel('Wooden stick',uu,d/2+.067,1.02,.054,.21,.014,'Wood','front')
 cube('Small waste bin',-w/2+.12,-d/2-.23,.48,.30,.38,.96,'GrayLight',bev=.012);cube('Bin slot',-w/2+.12,-d/2-.43,.78,.19,.018,.13,'Black')
 roof(w,d,h,0,'Zinc');marker_body(w-.08,d-.08,h-.08)

def bliny(w,d,h):
 y=d/2;plate(w,d,h,'Concrete');
 # kiosk two contiguous volumes: small newspaper/T2 retail at south (negative X), glazed bistro north.
 cut=-1.35;ua=-w/2;ub=w/2
 panel('Kiosk rear metal',0,y,(h-.35)/2,w,h-.35,.15,'GrayLight','back');
 panel('Dark bistro plinth',0,y+.04,.08,w,.17,.12,'RedDark','front');
 # T2: thin silver posts and black sign strip; retail display and roll-up header.
 glazed_row(ua+.055,cut-.055,y,.16,h-.55,3,frame='White');
 panel('Ёж white fascia',(ua+cut)/2,y+.045,h-.22,cut-ua-.06,.45,.10,'White');label('ЁЖ', (ua+cut)/2-.63,y+.110,h-.21,.63,.30,'RedDark');label('Агентство ежедневных', (ua+cut)/2+.24,y+.110,h-.13,1.42,.090,'Black');label('новостей', (ua+cut)/2+.24,y+.110,h-.28,1.42,.10,'Black')
 panel('T2 business advertising placard',ua+.43,y+.075,1.35,.61,.43,.024,'Black');label('t2',ua+.43,y+.096,1.35,.36,.25,'SignWhite')
 panel('Newsagent silver end wall',0,-ua,(h-.44)/2,d,h-.44,.10,'PanelGray','left');glazed_row(-d/2+.19,d/2-.19,-ua,.18,h-.55,3,'left',(1,),frame='White')
 panel('Газеты Журналы side rail',0,-ua+.075,h-.22,d+.05,.45,.12,'White','left');label('Газеты  Журналы',0,-ua+.150,h-.21,d-.14,.22,'Black','left')
 for q in [ua+.13,cut-.075]:panel('Broad gray angle',q,y+.07,1.22,.13,2.38,.14,'PanelGray')
 panel('Narrow red skirt',(ua+cut)/2,y+.06,.12,cut-ua,.23,.09,'RedDark')
 for i in range(3):
  for j in range(4):
   xx=ua+.31+i*.66;zz=.43+j*.40;panel('Original colourful printed journal',xx,y+.075,zz,.29,.30,.015,['PosterCream','PosterRed','PosterBlue','PosterGreen','PosterGold'][(i+j)%5])
 box_between('Red service protector horizontal',(ua+.60,-y-.18,.84),(cut-.34,-y-.18,.84),.038,'RedDark');box_between('Red protector left',(ua+.60,-y-.18,.84),(ua+.60,-y-.18,.55),.038,'RedDark');box_between('Red protector right',(cut-.34,-y-.18,.84),(cut-.34,-y-.18,.55),.038,'RedDark')
 panel('Rolling shutter header',(ua+cut)/2,y+.048,h-.64,cut-ua-.10,.22,.07,'GrayLight');shelf_inside((ua+cut)/2,.06,cut-ua-.2)
 # restaurant translucent full-height modules with white frames and red corner posts.
 glazed_row(cut+.10,ub-.06,y,.14,h-.48,4,door_i=(3,),frame='White');
 glazed_row(-y+.09,y-.09,ub,.14,h-.48,3,'right',(1,),frame='White');
 panel('Pancake red fascia',(cut+ub)/2,y+.08,h-.22,ub-cut+.02,.47,.13,'Red');panel('Pancake red fascia end',0,ub+.08,h-.22,d+.05,.47,.13,'Red','right');
 label('Сибирские блины',(cut+ub)/2,y+.16,h-.22,ub-cut-.21,.28,'SignWhite');label('Сибирские блины',0,ub+.16,h-.22,d-.20,.28,'SignWhite','right');
 for a,b in [(cut,y),(ub,y),(ub,-y)]:cube('Red steel corner column',a,b,h*.48,.115,.115,h*.96,'Red',bev=.008)
 panel('Menu poster divider',cut-.02,y+.075,1.18,.36,2.10,.07,'PosterRed');
 for z in [.55,1.15,1.75]:panel('Round menu graphic',cut-.02,y+.12,z,.26,.25,.012,'SignGold')
 cube('Bistro counter',.75,.72,1.01,3.15,.62,.11,'Wood');cube('Counter body',.75,.80,.52,3.15,.5,.98,'RedDark');
 for xx in [-.45,.75,1.95]:cube('Bench seat',xx,-.05,.48,.48,.45,.08,'Wood');cyl('Seat support',xx,-.05,.23,.035,.46,'Steel')
 roof(w,d,h,0,'Zinc');vent(1.25,.20,h,.24);vent(-.6,.40,h,.30);vent(2.40,-.2,h,.22)
 # chimney, sign pole and two logos from 2025 panorama. Thin signs modelled as separate visual objects.
 cyl('Pancakes tall sign pole',1.45,.25,h+1.12,.036,2.10,'Steel');cyl('Red-edge round disc',1.45,.18,h+2.13,.49,.155,'Red',40,(math.pi/2,0,0));cyl('Yellow round face',1.45,.09,h+2.13,.427,.02,'SignGold',40,(math.pi/2,0,0))
 # original stylised squirrel silhouette (curled tail + body + head) approximates photographed icon
 sign_poly('Squirrel curved silhouette',[(-.06,-.29),(-.25,-.25),(-.40,-.12),(-.43,.04),(-.38,.22),(-.28,.32),(-.13,.34),(.00,.27),(.02,.13),(-.05,.06),(-.14,.11),(-.19,.18),(-.26,.15),(-.30,.04),(-.24,-.08),(-.11,-.13),(-.08,-.05),(-.02,.05),(.10,.09),(.15,.16),(.12,.28),(.18,.34),(.23,.23),(.29,.25),(.30,.13),(.39,.06),(.34,-.01),(.24,-.02),(.25,-.10),(.32,-.16),(.30,-.20),(.16,-.16),(.20,-.26),(.30,-.29),(.22,-.33),(-.02,-.33)],1.45,-.064,h+2.14,.92,'Red')
 sign_poly('Squirrel eye',[(.20,.11),(.22,.11),(.22,.13),(.20,.13)],1.45,-.057,h+2.14,.92,'SignGold')
 cyl('Ёж sign mast',-1.65,.56,h+.85,.026,1.68,'Steel');panel('White Ёж panel',-1.65,-.50,h+1.73,.70,.70,.065,'Cream');label('ЁЖ',-1.65,-.46,h+1.73,.58,.35,'RedDark')
 box_between('Ёж mast guy',(-1.65,.56,h+1.06),(-2.39,.95,h+.11),.014,'Steel');box_between('Ёж mast guy',(-1.65,.56,h+1.06),(-1.04,-.40,h+.11),.014,'Steel')
 bins(ub-.15,-y-.29)
 panel('Yellow cream side decorative belt',0,ub+.023,1.19,d-.08,.49,.013,'PosterCream','right')
 for k in range(5):
  u=-d/2+.48+k*.85;panel('Pancake circular motif',u,ub+.045,1.19,.40,.34,.014,['SignGold','Red','SignGold','Red','SignGold'][k],'right')
 marker_body(w-.05,d-.05,h-.10)

def repair(w,d,h):
 plate(w,d,h);cube('White corrugated repair booth',0,0,h*.5,w,d,h,'Cream',bev=.01)
 for face in ['front','back','right','left']:
  v=d/2 if face in ['front','back'] else w/2;ww=w if face in ['front','back'] else d
  panel('Dark brown lower skirt',0,v+.025,.18,ww,.36,.055,'Brown',face)
  for i in range(int(ww/.19)):
   u=-ww/2+.1+i*.19;panel('Thin corrugation seam',u,v+.015,1.35,.015,2.01,.018,'GrayLight',face)
 # north/drive side (right in U): dark door and small glass window
 v=w/2+.04;panel('Black service door',-.62,v,1.14,.86,2.06,.08,'Black','right');facade_glass(.51,v+.02,1.31,1.02,1.0,'right',False,frame='White');poster(.51,v+.07,1.31,.65,.69,'right','PosterCream')
 for face in ['right','front']:
  vv=w/2 if face=='right' else d/2;ww=d if face=='right' else w
  panel('White signage',0,vv+.04,h-.19,ww-.03,.38,.05,'White',face)
  label('РЕМОНТ ОБУВИ и СУМОК',0,vv+.075,h-.08,ww-.12,.11,'Black',face)
  label('ЗАМЕНА МОЛНИЙ',0,vv+.075,h-.20,ww-.12,.09,'Black',face)
  label('КОЖАНЫЕ ИЗДЕЛИЯ',0,vv+.075,h-.31,ww-.12,.09,'Black',face)
 roof(w,d,h,0,'Zinc');marker_body(w-.05,d-.05,h-.09)

def tobacco(w,d,h):
 r=.47; poly=roundrect(w,d,r)
 prism('Brick skirt',poly,0,.10,'BrownRed');prism('Cream base envelope',poly,.10,h,'Cream');prism('Wide black horizontal cladding',[(x*1.007,y*1.007) for x,y in poly],.63,1.48,'GrayDark');prism('Thin cyan fascia at roof',[(x*1.010,y*1.010) for x,y in poly],h-.23,h-.14,'Turquoise');
 # drive-facing entry on outer corner, not fictional storefront on rear.
 panel('White sign backing',-.50,w/2+.068,h-.31,2.30,.43,.075,'White','right');label('ТАБАК',-.82,w/2+.117,h-.26,1.48,.24,'Red','right');label('& VAPE',.25,w/2+.117,h-.36,.91,.16,'Red','right')
 panel('Dark entrance recess',-.60,w/2+.035,1.085,.98,2.02,.075,'Black','right');facade_glass(-.62,w/2+.08,1.08,.83,2.01,'right',True,frame='White',glass='DarkGlass')
 roof(w,d,h,r,'Zinc'); marker_body(w-.12,d-.12,h-.08)

def busstop(w,d,h):
 # 2025 panorama: unified single-story metal-clad building and open L-shaped bus bay.
 cut=1.47;ua=-w/2;ub=w/2; y=d/2
 cube('Retail closed shell center',(ua+cut)/2,0,(h-.37)/2,cut-ua,d,h-.37,'PanelGray',bev=.015)
 # inset glass row, broad service counter and tall gray narrow pilasters, orange horizontal stripe.
 glazed_row(ua+.56,cut-.80,y+.027,.65,h-.54,6,door_i=(1,),frame='White',glass='DarkGlass')
 panel('Gray sill counter',(ua+cut)/2-.05,y+.11,.65,cut-ua-.85,.09,.16,'Steel',bev=.006)
 panel('Gray front lower cladding',(ua+cut)/2,y+.03,.31,cut-ua,.62,.08,'PanelGray');
 panel('Vape orange accent stripe',cut-.38,y+.045,2.16,.76,.38,.08,'Orange')
 for face in ['front','back','left']:
  v=y if face in ['front','back'] else -ua
  if face=='front':
   for z in [.33,.60,1.12,1.55,2.04]:panel('Panel seam',cut-.39,v+.045,z,.76,.014,.012,'GrayDark')
  else:seam_lines(face,(cut-ua if face=='back' else d),v,h,.58)
 # shared continuous fascia and roof
 cube('Continuous folded canopy',0,0,h+.015,w+.15,d+.16,.18,'PanelGray',bev=.02)
 cube('Deep gray roof fascia',0,-y+.01,h-.20,w,.12,.46,'PanelGray');
 for i in range(int(d/.49)):cube('Roof seam',0,-y+.2+i*.49,h+.111,w-.1,.017,.024,'Zinc')
 # current 2026 image, old Doner only editable alt group
 panel('Cafe black sign',-2.85,y+.095,h-.12,3.42,.48,.075,'Black');label('БИСТРО',-2.78,y+.147,h+.013,1.25,.11,'Orange');label('БРАТСКОЕ СЕРДЦЕ',-2.68,y+.147,h-.19,3.08,.24,'SignWhite');
 # simple orange heart badge and tiny overhead lamps
 label('♥',-4.19,y+.153,h-.13,.40,.32,'Orange');
 for a in [-3.9,-2.8,-1.75]:cube('Sign spotlight',a,-y-.09,h+.14,.12,.16,.09,'GrayDark',bev=.01)
 panel('DaBro black sign',.12,y+.098,h-.12,2.25,.48,.075,'Black');label('DA.BRO',.12,y+.15,h-.012,2.0,.22,'SignWhite');label('VAPE SHOP',.12,y+.15,h-.25,2.05,.17,'SignWhite')
 cyl('Round 24 lightbox',cut-.14,-y-.07,h-.07,.24,.14,'White',32,(math.pi/2,0,0));label('24',cut-.14,y+.155,h-.07,.37,.31,'Red');
 label('Doner Home',-2.85,y+.149,h-.08,3.1,.30,'SignWhite',kind='alt',name='2025 alternative old lettering');
 # light poster graphics and section window lettering for photograph detail
 poster(-3.3,y+.075,1.32,.56,.81,'front','PosterGold');label('Vape',cut-1.00,y+.07,1.95,.53,.17,'SignPurple');label('Da.Bro',cut-1.00,y+.07,1.70,.61,.17,'RedDark');label('Shop',cut-1.00,y+.07,1.45,.46,.17,'SignPurple')
 # open bus bay, true three walls/roof and L-benches, not a closed block. Back corrugation and orange exposed end.
 cube('Shelter back steel wall',(cut+ub)/2,y-.07,(h-.3)/2,ub-cut,.14,h-.3,'GrayDark');
 for i in range(int((ub-cut)/.18)):cube('Vertical back ribs',cut+.11+i*.18,y-.159,(h-.3)/2,.022,.035,h-.3,'Steel')
 cube('Shelter right return',ub-.06,0,(h-.30)/2,.14,d,h-.30,'PanelGray');cube('Orange end accent',ub+.006,-.28,(h-.30)/2,.05,1.28,h-.30,'Orange');
 # Side flat wall with real opening at front; continuous canopy spans bay.
 cube('Shelter rear bench seat',(cut+ub)/2,y-.45,.47,ub-cut-.18,.42,.066,'Steel');cube('Shelter rear bench back',(cut+ub)/2,y-.235,.75,ub-cut-.18,.056,.12,'Steel');
 for a in [cut+.22,(cut+ub)/2,ub-.22]:cube('Bench post',a,y-.44,.235,.055,.055,.47,'Steel')
 cube('Shelter side bench',ub-.32,.20,.47,.43,1.45,.066,'Steel');cube('Shelter side bench back',ub-.15,.20,.75,.05,1.45,.12,'Steel');
 for v in [-.37,.72]:cube('Bench side post',ub-.31,v,.24,.055,.055,.47,'Steel')
 poster((cut+ub)/2,y+.002,1.55,.68,.64,'back','PosterCream');bins(ub-.25,-y+.31)
 vent(-3.3,.32,h,.28);cube('Roof HVAC',-3.85,.45,h+.28,.62,.62,.44,'GrayLight',bev=.02)
 # separate collision hull pieces. No collision blocks access to open bay.
 marker_body(cut-ua,d,h-.28,'Retail_Collision',(ua+cut)/2,0);cube('RearWall_Collision',(cut+ub)/2,y-.06,(h-.30)/2,ub-cut,.14,h-.30,'Concrete','collision');cube('RightWall_Collision',ub-.06,0,(h-.30)/2,.14,d,h-.3,'Concrete','collision');cube('Roof_Collision',0,0,h+.015,w,d,.18,'Concrete','collision')

FUN=[podorozhnik,stoloto,snow,bliny,repair,tobacco,busstop]

def transform(o):
 # Bake world-alignment without changing local pivot; reflection winding reversed to retain normal orientation.
 for q in bpy.context.selected_objects:q.select_set(False)
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);o.select_set(False)
 o.data.transform(TRANS)
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()

def join_render(objs):
 by={}
 for o in objs:by.setdefault(o.data.materials[0].name,[]).append(o)
 out=[]
 for k,ls in by.items():
  for o in bpy.context.selected_objects:o.select_set(False)
  for o in ls:o.select_set(True)
  bpy.context.view_layer.objects.active=ls[0]
  if len(ls)>1:bpy.ops.object.join()
  o=bpy.context.object;o.name='Facade_'+k;out.append(o);o.select_set(False)
 return out

def setup_render(name,w,d,h):
 # Local unreflected original orientation for reference renders; export comes after alignment. Real geometry only.
 scene=bpy.context.scene
 scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=5;scene.render.resolution_x=1250;scene.render.resolution_y=850;scene.render.resolution_percentage=100
 scene.world=bpy.data.worlds.new('Studio exterior');scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.24,.27,.31,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.65
 def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.light_add(type='AREA',location=(-3,-7,11));l=bpy.context.object;l.data.energy=1250;l.data.shape='DISK';l.data.size=8;aim(l,(0,0,1.2))
 bpy.ops.object.light_add(type='AREA',location=(7,3,6));l=bpy.context.object;l.data.energy=800;l.data.size=5;aim(l,(0,0,1.8))
 bpy.ops.object.camera_add(location=(max(w,d)*.95,-max(w,d)*1.58,4.0+max(w,d)*.11));cam=bpy.context.object;aim(cam,(0,0,1.8 if h<3 else h*.5));cam.data.type='ORTHO';cam.data.ortho_scale=max(w,d)*1.48+3.1;scene.camera=cam
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015));floor=bpy.context.object;floor.name='Render-only ground';floor.data.materials.append(mat('Concrete'))
 scene.render.image_settings.file_format='PNG';scene.render.filepath=str(PRE/f'{name}-front.png');scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 bpy.ops.render.render(write_still=True)
 # second opposite-facing drive angle
 cam.location=(-max(w,d)*1.3,-max(w,d)*1.05,4.5);aim(cam,(0,0,1.7));scene.render.filepath=str(PRE/f'{name}-side.png');bpy.ops.render.render(write_still=True)
 for o in list(bpy.data.objects):
  if o.type in ['CAMERA','LIGHT'] or o.name=='Render-only ground':bpy.data.objects.remove(o,do_unlink=True)

def world(lon,lat):return ((lon-86.106)*63233.15460909115,(lat-55.387)*111320)

def run():
 only=os.environ.get('KIOSK_ONLY','').split(',');report=json.loads((ROOT/'kiosks_metadata.json').read_text()) if only!=[''] and (ROOT/'kiosks_metadata.json').exists() else {}
 for n,vals in ASSETS.items():
  if only!=[''] and n not in only:continue
  func=FUN[list(ASSETS).index(n)];lon,lat,w,d,h=vals
  bpy.ops.wm.read_factory_settings(use_empty=True);MATS.clear();PARTS.clear();COLL.clear();ALT.clear()
  func(w,d,h)
  # Avoid renders of disabled historical fascia and physics markers.
  for o in COLL+ALT:o.hide_render=True
  setup_render(n,w,d,h)
  # Keep raw, separate editable source objects; render batch single combined-by-material on export.
  for o in PARTS+COLL+ALT:transform(o)
  for o in COLL:o.hide_render=True;o.hide_set(True)
  for o in ALT:o.hide_render=True;o.hide_set(True)
  for o in bpy.context.selected_objects:o.select_set(False)
  bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(n+'.blend')))
  # deterministic render meshes grouped by material. Collision objects remain explicitly separate.
  joined=join_render(PARTS)
  for o in bpy.context.selected_objects:o.select_set(False)
  for o in joined+COLL:o.hide_set(False);o.hide_render=False;o.select_set(True)
  bpy.context.view_layer.objects.active=joined[0]
  bpy.ops.export_scene.fbx(filepath=str(OUT/(n+'.fbx')),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,add_leaf_bones=False,mesh_smooth_type='FACE')
  cx,cz=world(lon,lat);corners=[]
  for u,v in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]:corners.append([cx+TAN[0]*u-NORM[0]*v,cz+TAN[1]*u-NORM[1]*v])
  verts=sum(len(o.data.vertices) for o in joined+COLL);faces=sum(len(o.data.polygons) for o in joined+COLL)
  report[n]={'geo':[lon,lat],'pivotWorld':[cx,cz],'groundY':.19,'widthAlongRoad':w,'depth':d,'wallHeight':h,'worldFootprintApprox':corners,'authorConvention':'Blender (worldX,-worldZ,height), importer blenderModel=true, yaw0, scale1','renderMeshCount':len(joined),'collisionMarkers':[o.name for o in COLL],'vertexCount':verts,'polygonCount':faces,'materials':{o.data.materials[0].name:PALETTE[o.data.materials[0].name] for o in joined}}
 (ROOT/'kiosks_metadata.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
run()
