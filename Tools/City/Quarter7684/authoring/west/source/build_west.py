"""Reproducible project-space Blender authoring. Metres; open sources in references.md."""
import bpy, math, json, pathlib, random, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from west_fonts import name as font_path
from math import sin,cos,pi,sqrt
from mathutils import Vector
D=pathlib.Path(__file__).resolve().parents[1]
A=json.load(open(D/'source/atlas-regions.json')); W,H=2048,1024
MAT='Q7684_WestAtlas'
def ptex(name):
 x,y,b,c=A.get(name,A['silver']);return [(x/W,1-c/H),(b/W,1-c/H),(b/W,1-y/H),(x/W,1-y/H)]
class M:
 def __init__(self):self.v=[];self.f=[];self.uv=[]
 def face(self,points,key='silver',tex=False):
  # Input ENU vertices are CCW as seen from outside; X,Y=-Z reflected in Blender.
  start=len(self.v);uv=ptex(key)
  self.v.extend([(a*U[0]+b*V[0],-(a*U[1]+b*V[1]),h) for a,b,h in points])
  self.f.append(tuple(reversed(range(start,start+len(points)))))
  if not tex:uv=[uv[0]]*len(points)
  self.uv.append(list(reversed(uv)))
 def box(self,a,b,c,d,lo,hi,k):
  if abs(a-c)<.00001 or abs(b-d)<.00001 or abs(lo-hi)<.00001:return
  a,c=min(a,c),max(a,c);b,d=min(b,d),max(b,d)
  low=[(a,b,lo),(c,b,lo),(c,d,lo),(a,d,lo)]
  high=[(u,v,hi) for u,v,_ in low]
  self.face(low[::-1],k);self.face(high,k)
  for n in range(4):self.face([low[n],low[(n+1)%4],high[(n+1)%4],high[n]],k)
 def wedge(self,u1,v1,u2,v2,w,h1,h2,th,k):
  L=math.hypot(u2-u1,v2-v1);du=-(v2-v1)/L*w/2;dv=(u2-u1)/L*w/2
  top=[(u1-du,v1-dv,h1),(u2-du,v2-dv,h2),(u2+du,v2+dv,h2),(u1+du,v1+dv,h1)]
  bot=[(u,v,z-th) for u,v,z in top];self.face(top,k);self.face(bot[::-1],k)
  for i in range(4):self.face([bot[i],bot[(i+1)%4],top[(i+1)%4],top[i]],k)
 def cyl(self,x,y,r,b,t,k,n=12,cap=True):
  lo=[(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n),b) for i in range(n)]
  hi=[(u,v,t) for u,v,z in lo]
  if cap:self.face(lo[::-1],k);self.face(hi,k)
  for i in range(n):j=(i+1)%n;self.face([lo[i],lo[j],hi[j],hi[i]],k)
 def ring(self,x,y,r1,r2,z0,z1,a,b,k,n,thick,sidewall=0):
  for i in range(n):
   t=i/n;s=(i+1)/n
   def p(r,f,h):return (x+r*cos(a+(b-a)*f),y+r*sin(a+(b-a)*f),z0+(z1-z0)*f+h)
   top=[p(r1,t,0),p(r2,t,0),p(r2,s,0),p(r1,s,0)];bottom=[p(r1,t,-thick),p(r2,t,-thick),p(r2,s,-thick),p(r1,s,-thick)]
   if b<a:top.reverse();bottom.reverse()
   self.face(top,k);self.face(bottom[::-1],k)
   self.face([p(r2,t,-thick),p(r2,s,-thick),p(r2,s,0),p(r2,t,0)][::1 if b>a else -1],k)
   self.face([p(r1,s,-thick),p(r1,t,-thick),p(r1,t,0),p(r1,s,0)][::1 if b>a else -1],k)
 def obj(self,name,collision=False):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update()
  obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
  if not collision:
   mesh.materials.append(bpy.data.materials[MAT]); uv=mesh.uv_layers.new(name='UVMap')
   for p,coords in zip(mesh.polygons,self.uv):
    for li,co in zip(p.loop_indices,coords):uv.data[li].uv=co
  return obj
def flat(m,side,at,c,w,lo,hi,k):
 s=side
 def p(x,h):
  return (at,c+x*(1 if s=='E' else -1),h) if s in 'WE' else (c+x*(1 if s=='S' else -1),at,h)
 m.face([p(-w/2,lo),p(w/2,lo),p(w/2,hi),p(-w/2,hi)],k,True)
def wall(m,side,at,c,w,lo,hi,d,k):
 if side in 'WE':m.box(at-d/2,c-w/2,at+d/2,c+w/2,lo,hi,k)
 else:m.box(c-w/2,at-d/2,c+w/2,at+d/2,lo,hi,k)
def off(side):return -1 if side in ('W','S') else 1
def glass(m,side,at,c,w,lo,hi,n,door=None):
 ds=off(side);wall(m,side,at,c,w,lo,hi,.11,'deep')
 for j in range(n):
  mid=c-w/2+w/n*(j+.5);flat(m,side,at+.07*ds,mid,w/n-.075,lo+.09,hi-.11,'pane'+str(1+j%3))
 for z in [lo+.04,hi-.05,lo+.69*(hi-lo)]:wall(m,side,at+ds*.085,c,w,z,z+.065,.07,'aluminium')
 for j in range(n+1):wall(m,side,at+ds*.085,c-w/2+j*w/n,.06,lo,hi,.085,'aluminium')
 if door is not None:
  wall(m,side,at+ds*.12,door,.055,lo+.08,hi-.15,.05,'silver')
  for sign in (-1,1):wall(m,side,at+ds*.18,door+sign*.17,.025,lo+.94,lo+1.4,.05,'aluminium')
def air(m,side,at,c,z,w=1.04):
 s=off(side);wall(m,side,at+s*.25,c,w,z,z+.66,.45,'bright')
 wall(m,side,at+s*.48,c-.11,w*.62,z+.08,z+.58,.03,'rail')
 for j in range(6):wall(m,side,at+s*.51,c-.11,w*.6,z+.11+j*.075,z+.128+j*.075,.02,'silver')
 for k in (-1,1):wall(m,side,at+s*.15,c+k*w*.31,.07,z-.09,z+.06,.45,'rail')
def extruded_letters(m,txt,x,vc,z,width,height,colour,font='Arial Bold Italic',facing='W'):
 cv=bpy.data.curves.new('font-tmp','FONT');cv.body=txt;cv.size=1;cv.resolution_u=3;cv.extrude=.016;cv.bevel_depth=.0025;cv.bevel_resolution=0
 cv.font=bpy.data.fonts.load(font_path(font),check_existing=True)
 o=bpy.data.objects.new('font-tmp',cv);bpy.context.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update();oo=o.evaluated_get(dg);mesh=oo.to_mesh()
 pts=[v.co.copy() for v in mesh.vertices];xx=[q.x for q in pts];yy=[q.y for q in pts];a,b=min(xx),max(xx);c,d=min(yy),max(yy)
 # map physical X glyph toward viewer right on front. Source orientation XY cross +Z -> outward.
 scale=-1 if facing=='W' else 1
 def pt(q):return (x+scale*q.z*2,vc+scale*((q.x-a)/(b-a)-.5)*width,z+(q.y-c)/(d-c)*height)
 for poly in mesh.polygons:m.face([pt(pts[i]) for i in poly.vertices],colour)
 oo.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(cv)
def socket(s,side,at,c,reach,w,height=.08):
 local=(at,c) if side in 'WE' else (c,at); outside=(at+off(side)*reach,c) if side in 'WE' else (c,at+off(side)*reach)
 world=lambda p,z:[round(PX+U[0]*p[0]+V[0]*p[1],3),round(z,3),round(PZ+U[1]*p[0]+V[1]*p[1],3)]
 ent.append(dict(kind=s,width=w,toeWorld=world(outside,.055),thresholdWorld=world(local,height)))
def market(m,col,detail):
 rng=random.Random(493205420);l=L/2;v=B/2
 m.box(-l,-v,l,v,-.13,4.53,'panel');m.box(-l-.02,-v-.02,l+.02,v+.02,-.08,.47,'plinth')
 m.box(-l-.08,-v-.08,l+.08,v+.08,4.5,4.65,'silver');m.box(-l+.12,-v+.12,l-.12,v-.12,4.64,4.68,'roof')
 for side,at,c,w in [('S',-v,0,L),('N',v,0,L),('W',-l,0,B),('E',l,0,B)]:
  s=off(side)
  for i in range(round(w/2.95)+1):
   if detail:wall(m,side,at+s*.011,-w/2+i*w/round(w/2.95),.024,.48,4.48,.018,'joint')
  nx=round(w/2.95);ny=5 if side=='W' else 4
  for i in range(nx):
   for j in range(ny):
    if not detail and j%2:continue
    zh=.28 if detail else .55
    wall(m,side,at+s*.037,-w/2+(i+.5)*w/nx,w/nx-.022,4.48-(j+1)*.28,4.48-(j+1)*.28+zh-.015,.028,rng.choice(['yellow','green','green','silver','lime','yellow2','silver']))
 # floor-to-fascia green/yellow centre with visible board joints on either wing
 for i in range(8):
  for j in range(11):
   wall(m,'W',-l-.046,-9.90+(i+.5)*1.8625,1.833,.42+j*.29,.695+j*.29,.025,rng.choice(['yellow','green','green2','lime','green']))
 # glazed commercial bands on either flank and actual entrance projecting gray portal
 for xx,w,n,c in [(-12.50,5.21,5,-12.67),(8.64,6.83,6,9.1)]:
  glass(m,'W',-l-.075,xx,w,.09,3.19,n,c)
 glass(m,'W',-l-.14,-1.58,5.46,.11,3.55,5,-1.58)
 if detail:flat(m,'W',-l-.231,-2.36,.71,1.20,1.51,'marketHours')
 for e in (-4.65,1.49):m.box(-l-1.10,e-.18,-l+.03,e+.18,.055,4.00,'silver')
 m.box(-l-1.10,-4.84,-l+.05,1.69,3.64,4.02,'silver')
 m.box(-l-1.10,-4.84,-l+.07,1.69,.035,.092,'concrete')
 if detail:
  for i in range(9):m.box(-l-.54,i*3.4-14.5,-l-.47,i*3.4-14.44,4.55,5.31,'rail')
  extruded_letters(m,'Мария',-l-.52,-2.79,4.81,3.95,1.26,'green','Arial Bold Italic')
  extruded_letters(m,'Ра',-l-.52,-5.56,4.88,1.60,1.38,'marigold','Arial Bold Italic')
  # Projecting 12-rayed orange/yellow sun. Profile measured visually from photographed emblem,
  # built with both front/back faces and 80 mm relief; centred, original ligature.
  # In u,v,h space the outward west face must wind clockwise in v,h (negative-u normal).
  zc,vc=5.41,.20
  num=12
  def turn_ring(scale,x,mat):
   poly=[]
   for i in range(num):
    aa=-i*2*pi/num
    # Deliberately unequal curved petals around rounded centre, alternating tips.
    rr=(1.03 if i%2==0 else .97)
    for da,r in [(0,.46),(-.12,.63),(-.25,.78*rr),(-.38,.67*rr)]:
     ang=aa+da
     poly.append((x,vc+scale*r*cos(ang),zc+scale*r*sin(ang)))
   return poly
  def face_loop(front,back,key,edge):
   center=(front[0][0],vc,zc)
   bc=(back[0][0],vc,zc)
   for i in range(len(front)):
    j=(i+1)%len(front)
    m.face([center,front[i],front[j]],key)
    m.face([bc,back[j],back[i]],edge)
    m.face([front[j],front[i],back[i],back[j]],edge)
  front=turn_ring(1.0,-l-.585,'orange');back=turn_ring(1.0,-l-.505,'orange')
  face_loop(front,back,'orange','orange')
  # Bright yellow inset, orange centre and manually drawn yellow cursive «Ра» ligature.
  face_loop(turn_ring(.87,-l-.606,'marigold'),turn_ring(.87,-l-.585,'marigold'),'marigold','orange')
  def disk(r,x):return [(x,vc+r*cos(-i*2*pi/32),zc+r*sin(-i*2*pi/32)) for i in range(32)]
  face_loop(disk(.41,-l-.637),disk(.41,-l-.605),'orange','orange')
  # Photo's hand-painted strokes: oblique long initial stem, oversized loop, joined flowing
  # Cyrillic а bowl and raised exit tail. Not a substituted font. Coordinates are viewer x/h.
  def stroke(curves,depth,wmin,wmax):
   pos=[]
   for a,b,c,d in curves:
    for i in range(11):
     if i==0 and pos:continue
     t=i/10;it=1-t
     pos.append((it**3*a[0]+3*it*it*t*b[0]+3*it*t*t*c[0]+t**3*d[0],
                 it**3*a[1]+3*it*it*t*b[1]+3*it*t*t*c[1]+t**3*d[1]))
   top=[];bot=[]
   for i,(x,h) in enumerate(pos):
    p=pos[max(0,i-1)];q=pos[min(i+1,len(pos)-1)]
    tx,th=q[0]-p[0],q[1]-p[1];mag=math.hypot(tx,th) or 1
    # slight italic contrast: upstrokes narrow, descending curves fuller, ends tapered
    w=(wmin+(wmax-wmin)*abs(th/mag))*.5
    if i==0 or i==len(pos)-1:w*=.40
    nx,nh=-th/mag*w,tx/mag*w
    top.append((depth,vc-(x+nx),zc+h+nh));bot.append((depth,vc-(x-nx),zc+h-nh))
   def facing(qs):
    # Viewer x grows right (-v), h grows up. Ensure outward west-facing winding.
    area=sum((q[1]*r[2]-r[1]*q[2]) for q,r in zip(qs,qs[1:]+qs[:1]))
    m.face(qs if area<0 else qs[::-1],'marigold')
   for i in range(len(top)-1):
    facing([top[i],bot[i],bot[i+1],top[i+1]])
  # «Р»: rising italic stem, top flourish sweeping clockwise into long loop.
  stroke([
   ((-.35,-.37),(-.303,-.22),(-.22,-.015),(-.136,.16)),
   ((-.136,.16),(-.09,.24),(-.055,.287),(-.038,.325))
  ],-l-.656,.047,.067)
  stroke([
   ((-.29,.155),(-.22,.212),(-.11,.317),(.006,.330)),
   ((.006,.330),(.195,.37),(.207,.22),(.109,.13)),
   ((.109,.13),(.044,.075),(-.056,.023),(-.152,-.007)),
   ((-.152,-.007),(-.115,-.018),(-.067,-.018),(-.026,.017))
  ],-l-.659,.039,.056)
  # «а»: closed counter and the tall joined exit flourish. Shares the same orange disk.
  stroke([
   ((.165,.095),(.092,.122),(.023,.055),(-.016,-.026)),
   ((-.016,-.026),(-.077,-.137),(-.028,-.203),(.037,-.187)),
   ((.037,-.187),(.096,-.171),(.157,-.087),(.165,.095))
  ],-l-.660,.047,.064)
  stroke([
   ((.182,.13),(.167,.041),(.105,-.077),(.106,-.138)),
   ((.106,-.138),(.102,-.207),(.150,-.188),(.186,-.170)),
   ((.186,-.170),(.211,-.157),(.249,-.111),(.269,-.072))
  ],-l-.662,.038,.061)
 else:
  flat(m,'W',-l-.1,0,9.,4.62,5.32,'green')
 # upper bars and individually confirmed signs; projecting legacy sign rails are slender
 for c,w,z,key in [(-12.50,5.24,3.09,'bez'),(-11.16,2.56,3.85,'kolm'),(-13.78,2.57,3.85,'optics'),(6.91,3.32,3.80,'three'),(8.42,6.37,3.08,'skovoroda'),(14.75,6.25,3.08,'brew'),(-17.10,1.72,3.85,'apteka'),(-16.99,1.94,3.08,'1000')]:
  wall(m,'W',-l-.12,c,w,z,z+.61,.11,'deep');flat(m,'W',-l-.187,c,w-.035,z+.024,z+.585,key)
 if detail:
  for q in (8.76,10.12,11.50,12.86,14.23,-15.99):
   m.wedge(-l-.15,q,-l-.15,q+.95,.044,3.80,4.41,.039,'silver')
   m.wedge(-l-.15,q+.95,-l-.15,q+1.27,.044,4.41,3.80,.039,'silver')
  for c,w in [(11.56,12.86),(-13.89,8.)]:
   for z in [3.77,4.46]:wall(m,'W',-l-.15,c,w,z,z+.034,.04,'silver')
  # Orange light outlines of the restaurant doorway and inward chevrons from actual photo.
  for c in (-13.26,-12.10):wall(m,'W',-l-.185,c,.029,.10,2.18,.025,'orange')
  wall(m,'W',-l-.185,-12.68,1.18,2.18,2.214,.025,'orange')
  for c,sg in [(-14.0,1),(-11.3,-1)]:
   for zz in (1.35,1.79):m.wedge(-l-.19,c,-l-.19,c+.27*sg,.024,zz,1.57,.026,'orange')
  for u in (-20.1,-.60,1.0,20.0,21.5):air(m,'S',-v,u,2.28)
  for u in (-16.4,6.6,8.0,16.9):air(m,'N',v,u,2.25)
  for u in (-l+3.1,-l+14.2,l-5.2):
   for b in (-v,v):m.cyl(u,b*1.005,.074,.42,4.42,'silver',8)
  for xx,yy in [(-14,4),(1,5),(12,1),(-7,-8),(20,6),(15,12)]:m.cyl(xx,yy,.17,4.67,5.05,'plinth',8);m.cyl(xx,yy,.26,5.04,5.10,'silver',8)
 # Service door and loading platform on ref opposite shopping entrance. Vehicle lot by yard pack.
 for side,where in [('S',-l+6.0),('N',l-5.)]:
  at=-v if side=='S' else v;s=off(side)
  wall(m,side,at+s*.038,where,1.32,.36,2.62,.08,'joint');wall(m,side,at+s*.091,where,1.12,.42,2.51,.028,'silver')
  for mm in [m]+([col] if col else []):
   mm.box(where-2.8,min(at,at+s*1.38),where+2.10,max(at,at+s*1.38),.012,.38,'concrete')
   mm.wedge(where-6.95,at+s*.68,where-2.80,at+s*.68,1.34,.075,.38,.07,'concrete')
  if detail:
   for u,h in [(where-6.9,.075),(where-4.9,.22),(where-2.8,.38),(where-.5,.38),(where+2.1,.38)]:
    m.cyl(u,at+s*1.36,.026,h,h+1.00,'rail',8)
   for dh in (.52,.97):
    m.wedge(where-6.9,at+s*1.36,where-2.8,at+s*1.36,.048,.075+dh,.38+dh,.048,'rail')
    m.wedge(where-2.8,at+s*1.36,where+2.1,at+s*1.36,.048,.38+dh,.38+dh,.048,'rail')
 if col:
  col.box(-l,-v,l,v,-.13,4.65,'panel');col.box(-l-1.10,-4.84,-l+.04,1.69,.02,.092,'concrete')
  for e in (-4.65,1.49):col.box(-l-1.10,e-.18,-l+.03,e+.18,.055,4.,'silver')
  socket('Мария-Ра / общий вход', 'W',-l,-1.58,1.3,4.9,.092);socket('Безумно — отдельный вход', 'W',-l,-12.67,1.1,1.54);socket('витрина и боковой вход слева', 'W',-l,9.1,1.02,1.60)
def garage(m,col,detail):
 l=L/2;v=B/2;a=-l+17.1;b=47.28;h=15.81; pitch=3.12
 # Car-park decks, not a hollow outline or a solid collider. Separate from nonphysical pane meshes.
 def slab(a,b,c,d,z,dep,k):
  m.box(a,b,c,d,z-dep,z,k)
  if col:col.box(a,b,c,d,z-dep,z,k)
 def structural(a,b,c,d,z0,z1,k):
  m.box(a,b,c,d,z0,z1,k)
  if col:col.box(a,b,c,d,z0,z1,k)
 for level in range(6):
  z=.065+level*pitch;slab(a,-v,b,v,z,.24 if level else .15,'roof' if level==5 else 'concrete')
 if detail:
  for u in [a+6+i*12 for i in range(7)]:
   if u>b-1:continue
   for y in (-v+5.,0,v-5.):structural(u-.22,y-.22,u+.22,y+.22,.06,h-.14,'plinth')
 # Rectangular retail end (SE). Ribbons are narrow continuous slots, not a giant curtain-wall.
 for level in range(5):
  z=.065+level*pitch
  for side,at,c,w in [('E',b,0,B),('N',v,(a+b)/2,b-a),('S',-v,(a+b)/2,b-a)]:
   sg=off(side)
   if level==0:basecolor='graphite'
   elif level==3:basecolor='brown'
   else:basecolor='sand'
   if side=='E':
    wall(m,side,at,c,w,z,z+pitch,.16,basecolor)
    if col:wall(col,side,at,c,w,z,z+pitch,.15,'concrete')
    if level:
     lo=z+1.94;hi=lo+.60
     wall(m,side,at+sg*.094,c,w-.25,lo,hi,.065,'deep')
     if detail:
      n=math.ceil(w/3.15)
      for j in range(n):
       cc=c-w/2+(j+.5)*w/n;flat(m,side,at+sg*.136,cc,w/n-.10,lo+.045,hi-.04,'pane'+str(1+j%3))
      for j in range(n+1):wall(m,side,at+sg*.145,c-w/2+j*w/n,.058,lo,hi,.035,'aluminium')
     for z2 in (lo,hi):wall(m,side,at+sg*.13,c,w,z2-.036,z2+.035,.06,'aluminium')
    if detail:
     for i in range(1,round(w/1.82)):
      c0=c-w/2+i*w/round(w/1.82);z0=z+.005;z1=z+pitch-.06
      if level: # do not paint a seam across ribbon glazing
       wall(m,side,at+sg*.089,c0,.019,z0,z+1.94,.014,'joint')
       wall(m,side,at+sg*.089,c0,.019,z+2.55,z1,.014,'joint')
      else:wall(m,side,at+sg*.089,c0,.021,z0,z1,.015,'joint')
     wall(m,side,at+sg*.088,c,w,z+1.44,z+1.455,.014,'joint')
   else:
    # Main side: 60m boxlike beige field with staggered vertical apertures and recessed long low grille.
    left=a;right=b;end=b-20.2; bulk=end-left
    if level==0 and side=='N':
     # An uninterrupted open car-wash bay on the northeast long face; no fictitious brand lettering.
     cut=b-12.;ww=8.5
     for aa,bb in [(left,cut-ww/2),(cut+ww/2,right)]:
      if bb>aa:
       wall(m,side,at,(aa+bb)/2,bb-aa,z,z+pitch,.18,basecolor)
       if col:wall(col,side,at,(aa+bb)/2,bb-aa,z,z+pitch,.18,'concrete')
     wall(m,side,at,cut,ww,z+2.73,z+pitch,.18,basecolor)
     if col:wall(col,side,at,cut,ww,z+2.73,z+pitch,.18,'concrete')
    else:
     wall(m,side,at,c,w,z,z+pitch,.18,basecolor)
     if col:wall(col,side,at,c,w,z,z+pitch,.18,'concrete')
    if level==1:
     wall(m,side,at+sg*.10,(left+end)/2,bulk-.1,z+.2,z+1.37,.085,'deep')
     if detail:
      for i in range(int(bulk/.56)):
       wall(m,side,at+sg*.16,left+.3+.56*i,.031,z+.23,z+1.36,.059,'rail')
    if level>1:
     for i in range(13):
      c0=left+(i+.5)*bulk/13
      wall(m,side,at+sg*.118,c0,.42,z+.015,z+pitch-.25,.07,'shadow')
      if detail:
       flat(m,side,at+sg*.16,c0,.28,z+.13,z+pitch-.31,'pane'+str(1+i%3))
       wall(m,side,at+sg*.17,c0,.40,z+1.34+.31*(i%2),z+1.48+.31*(i%2),.034,'silver')
    if level>=1:
     wall(m,side,at+sg*.101,(end+right)/2,right-end,z+1.97,z+2.57,.065,'darkglass')
     if detail:
      for i in range(8):
       cc=end+(i+.5)*(right-end)/8
       flat(m,side,at+sg*.14,cc,(right-end)/8-.092,z+2.01,z+2.53,'pane'+str(1+i%3))
    if detail:
     for i in range(1,round((end-left)/1.8)):
      cc=left+i*(end-left)/round((end-left)/1.8)
      wall(m,side,at+sg*.097,cc,.022,z+.025,z+pitch-.045,.012,'joint')
     wall(m,side,at+sg*.098,(left+end)/2,bulk,z+1.51,z+1.529,.01,'joint')
   wall(m,side,at+sg*.086,c,w,z+pitch-.075,z+pitch-.05,.018,'joint')
 # White canopies and projecting detail bands, individual shop doors not 1 long glass strip.
 for c0,w,key in [(-16.58,5.77,'wb'),(-9.45,5.87,'pivo'),(-1.32,5.45,None)]:
  glass(m,'E',b+.11,c0,w,.085,2.77,4,(-17.4 if key=='wb' else c0))
  wall(m,'E',b+.33,c0,w+.30,2.80,2.94,.64,'cream')
  if key:
   wall(m,'E',b+.19,c0,w,3.54,4.27,.12,'warmwhite' if key=='pivo' else 'sandB')
   if detail:flat(m,'E',b+.26,c0,w-.11,3.57,4.24,key)
   if key=='wb' and detail:
    flat(m,'E',b+.22,c0+w/2+.63,.50,1.51,1.91,'schedule')
   if key=='pivo' and detail:
    for s in (-1,1):air(m,'E',b+.12,c0+s*(w/2+.36),2.23,.86)
 # Do not speculate the third purple board's name; canopy, glazing, rectangle supported.
  else:wall(m,'E',b+.2,c0,w*.93,3.58,4.24,.11,'brown')
 if detail:
  for i in range(6):
   u=a+3.3+i*8.9
   flat(m,'S',-v-.126,u,1.12,.95,1.43,'pane2');wall(m,'S',-v-.14,u,1.22,.91,.96,.055,'silver')
  for ux,w in [(a+17.1,13.7),(a+44.0,12.25)]:
   for zz in (6.65,13.47):wall(m,'S',-v-.20,ux,w,zz,zz+.106,.11,'rail')
   for yy in (-1,1):wall(m,'S',-v-.20,ux+yy*w/2,.095,6.65,13.58,.11,'rail')
 # Twin independent WHITE helical ramps. Keep both circles on NW end only.
 for gy,turn in [(-v*.494,-1),(v*.494,1)]:
  gx=-l+7.0; r=min(B*.244,9.78);inn=r-5.0
  # Confirmed hard surface visible underneath both raised spirals on Yandex 2025 panorama.
  # Stay within the actual tower projection, never fill the adjacent lawn or separate driveway.
  # Flat foundation is 45 mm high, below 65 mm ramp toe; no additional obstacle across opening.
  m.cyl(gx,gy,r-.06,-.10,.045,'plinth',48 if detail else 24)
  if col:col.cyl(gx,gy,r-.06,-.10,.045,'plinth',40)
  for j in range(4):
   z=.065+j*pitch
   n=44 if detail else 24
   m.ring(gx,gy,inn,r,z,z+pitch,0,turn*2*pi,'concrete',n,.20)
   if col:col.ring(gx,gy,inn,r,z,z+pitch,0,turn*2*pi,'concrete',32,.20)
   # white hand-height safety band & deeper skirt read as five white sweeping ribbons. Skip sector pointing into deck.
   a0=.34;endth=2*pi-.34
   m.ring(gx,gy,r-.13,r,z+pitch*a0/(2*pi)+1.15,z+pitch*endth/(2*pi)+1.15,turn*a0,turn*endth,'cream',n,1.32)
   if col:col.ring(gx,gy,r-.12,r,z+pitch*a0/(2*pi)+1.09,z+pitch*endth/(2*pi)+1.09,turn*a0,turn*endth,'cream',32,1.1)
   if detail:
    m.ring(gx,gy,inn,inn+.09,z+.68,z+pitch+.68,0,turn*2*pi,'rail',36,.055)
    for k in range(12):
     ang=k*2*pi/12;m.cyl(gx+(inn+.06)*cos(ang),gy+(inn+.06)*sin(ang),.045,z+pitch*k/12,z+pitch*k/12+.69,'rail',6) if turn==1 else m.cyl(gx+(inn+.06)*cos(-ang),gy+(inn+.06)*sin(-ang),.045,z+pitch*k/12,z+pitch*k/12+.69,'rail',6)
  # flat deck branch at zero azimuth connects each turn to main rectangle.
  for level in range(5):
   z=.065+level*pitch;slab(gx+r-2.7,gy-1.42,a+.12,gy+1.42,z,.17,'concrete')
  for n in range(9):
   t=2*pi*n/9+.16;m.cyl(gx+(r-.7)*cos(t),gy+(r-.7)*sin(t),.25,-.06,.54+pitch*(.5 if n>3 else 1),'concrete',8)
  m.cyl(gx,gy,.44,.03,15.92,'concrete',14)
  m.ring(gx,gy,r-.14,r,15.56,15.56,0,2*pi,'cream',44 if detail else 24,.84)
  m.cyl(gx,gy,r,15.67,15.88,'graphite',44 if detail else 24)
  if col:col.cyl(gx,gy,r,15.67,15.88,'roof',32)
 # Two distinct roof materials and shallow ridge above top floor, satellite NW graphite, SE bluish sheet.
 ridge=16.48;eave=15.95
 for left,right,k in [(a,b-25.3,'graphite'),(b-25.3,b,'skyglass')]:
  for side in (-1,1):
   yy=side*(v-.09)
   q=[(left,0,ridge),(right,0,ridge),(right,yy,eave),(left,yy,eave)]
   if side<0:q.reverse()
   m.face(q,k)
   if col:col.face(q,k)
   if detail:
    for n in range(1,round((right-left)/2.65)):
     uu=left+n*(right-left)/round((right-left)/2.65)
     m.wedge(uu,0,uu,yy,.035,ridge+.015,eave+.015,.022,'rail' if k=='graphite' else 'silver')
 # Satellite plate accents: exposed fascia, short end apron and covered metal ridge.
 m.wedge(a,0,b,0,.24,ridge+.025,ridge+.025,.034,'silver')
 # barriers at closed end, thin parapet around depot rectangular perimeter, not floating over ramps.
 for s,at,c,w in [('S',-v,(a+b)/2,b-a),('N',v,(a+b)/2,b-a),('E',b,0,B)]:
  wall(m,s,at,c,w,15.66,15.93,.17,'sandB');wall(m,s,at,c,w,16.58,16.64,.055,'rail')
  if detail:
   for n in range(round(w/2.5)+1):wall(m,s,at,c-w/2+n*w/round(w/2.5),.048,15.90,16.61,.045,'rail')
 if col:
  socket('Wildberries — отдельная дверь', 'E',b,-17.4,1.1,1.65);socket('Пивточка №1 — отдельная дверь','E',b,-9.45,1.08,1.55)
  socket('Витрина соседней секции — бренд не доказан','E',b,-1.32,1.0,1.5)
  socket('Автомобильные ворота / сервис, северо-восточная сторона','N',v,b-12.,1.15,8.5)
  # Face toward courtyard allowed approach: ring front actually behind twin cylinders, no fake portals.
  def probe(label,u,y,h):
   ww=[round(PX+u*U[0]+y*V[0],3),round(h,3),round(PZ+u*U[1]+y*V[1],3)];probes.append(dict(label=label,world=ww))
  probe('Drive gate clear below lintel',b-12.,v,1.4);probe('Side wall solid outside gate',b-22.,v,1.3);probe('Direct NW ramp centre opening',-l+7.0,-v*.494,6.72)
def setup():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 mat=bpy.data.materials.get(MAT) or bpy.data.materials.new(MAT);mat.use_nodes=True
 nodes=mat.node_tree.nodes;n=nodes.get('WestAtlas') or nodes.new('ShaderNodeTexImage');n.name='WestAtlas';n.image=bpy.data.images.load(str(D/'models/WestStreetAtlas.png'),check_existing=True);n.image.filepath='//WestStreetAtlas.png'
 bs=nodes.get('Principled BSDF');mat.node_tree.links.new(n.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.68
result=[]
for nr,fn in [('76',market),('78',garage)]:
 if '--' in sys.argv and nr not in sys.argv[sys.argv.index('--')+1:]:continue
 setup()
 data=json.load(open(D/('source/house-'+nr+'.json')));PX,_,PZ=data['pivot'];rr=data['rings'][0];u0=min(rr,key=lambda p:p[0]);neigh=[rr[(rr.index(u0)+i)%4] for i in [-1,1]];u1=max(neigh,key=lambda p:math.dist(u0,p))
 L=math.dist(u0,u1);U=((u1[0]-u0[0])/L,(u1[1]-u0[1])/L);V=(-U[1],U[0]); B=min(math.dist(u0,p) for p in neigh)
 name='Shakhterov'+nr+'West';ent=[];probes=[]
 M0=M();M1=M();MC=M();fn(M0,MC,True);fn(M1,None,False)
 ob=[M0.obj(name+'_LOD0'),M1.obj(name+'_LOD1'),MC.obj(name+'_Collision',True)]
 bpy.ops.object.select_all(action='DESELECT')
 for o in ob:o.select_set(True)
 bpy.context.view_layer.objects.active=ob[0]
 bpy.ops.export_scene.fbx(filepath=str(D/('models/'+name+'.fbx')),use_selection=True,object_types={'MESH'},use_mesh_modifiers=True,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',apply_unit_scale=True,use_tspace=False,path_mode='STRIP',mesh_smooth_type='FACE')
 counts={}
 for o in ob:
  m=o.data;m.calc_loop_triangles();counts[o.name]=dict(vertices=len(m.vertices),triangles=len(m.loop_triangles))
 result.append(dict(address='проспект Шахтёров, '+nr,id=data['id'],osmWay=data['osmWay'],name=name,fbx='models/'+name+'.fbx',pivot=dict(x=PX,y=0,z=PZ),height=6.37 if nr=='76' else 16.64,footprint=[dict(x=x,y=z) for x,z in rr],footprintWorldXZ=[[x+PX,z+PZ] for x,z in rr],entrances=ent,probes=probes,meshStats=counts,materials=[dict(name=MAT,baseColor=[1,1,1,1],albedoPath='models/WestStreetAtlas.png',metallic=.11,smoothness=.32)],frame=dict(uWorld=U,vWorld=V,long=L,short=B)))
 print('WEST',nr,counts,L,B,ent)
if '--' in sys.argv:
 old=json.load(open(D/'integration_manifest.json'))['models'];result.extend([m for m in old if m['name'] not in {r['name'] for r in result}]);result.sort(key=lambda m:m['name'])
json.dump(dict(schema=1,placementConvention=dict(blenderModel=True,yaw=0,offset=[0,0,0],scale=[1,1,1],fbxAxisForward='-Z',fbxAxisUp='Y',bakeAxisConversion=False,useFileScale=True,globalScale=1,addColliders=False,collisionSuffix='_Collision',collisionRendererEnabled=False,collisionType='MeshCollider'),models=result),open(D/'integration_manifest.json','w'),ensure_ascii=False,indent=2)
