"""Editable reconstruction of Шахтёров, 72. Run atlas.py before this Blender script."""
import bpy,sys,math,json,random,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent)); import geometry as g
P,O,Q=map(Path,sys.argv[sys.argv.index('--')+1:][:3]); A=Path('Game/Assets/City/Buildings/Middle12'); S=P/'Tools/City/Microdistrict1213/middle/source'; r=json.loads((S/'footprints.json').read_text())['72']; evidence=json.loads((S/'address-evidence.json').read_text())['72']
g.tiles.update(json.loads((S/'tiles.json').read_text())); glyph=json.loads((Q/'glyph.json').read_text())
poly=[(x,-z)for x,z in r['rings'][0]]; H=35.31; pitch=2.88; first=3.63; GH=3.90
apertures=[(41.8,4.50),(134.5,4.30)]
def sign(e,k,a,b,z0,z1,d):
 m=e.M; before=len(m.f);e.face(a,b,z0,z1,d,'cream')
 if len(m.f)==before:return
 x,y,X,Y=glyph[k];coords=[]
 for idx in m.f[-1]:
  p=Vector(m.v[idx]);s=(p.xy-e.a).dot(e.t);u=max(0,min(1,(s-a)/(b-a)));v=max(0,min(1,(p.z-z0)/(z1-z0)))
  coords.append(((X+(x-X)*u)/2048,1-(Y+(y-Y)*v)/2048))
 m.uv[-1]=coords
def blankseg(L,holes):
 prev=0
 for a,b in sorted(holes):
  if a>prev: yield prev,a
  prev=max(prev,b)
 if prev<L:yield prev,L
def clear(s,holes,rad=0):
 return all(s+rad<a or s-rad>b for a,b in holes)
def interp(e,s,R):
 p=Vector(e.p(s,0,0)).xy; a=R.a; v=R.t; d=-e.n
 dist=(a-p).cross(v)/d.cross(v);xy=p+dist*d
 return ((xy-a).dot(v),dist)
def surround(M,e,lo,hi,z0,z1,d,k):
 e.box(lo,hi,-.01,d,z0,z1,k)
def slabs(e,ctr,w,dcenter,facets,lo,hi,k,edge_depth=.10):
 """Closed convex roof/cap with an arc-shaped leading edge, not a row of sharp cuboids."""
 aa=ctr-w/2;bb=ctr+w/2; uv=[(aa,-edge_depth)]+[(aa+w*j/facets,dcenter-.92*(2*j/facets-1)**2) for j in range(facets+1)]+[(bb,-edge_depth)]
 pp=lambda i,z:e.p(*uv[i],z)
 for j in range(len(uv)):
  n=(j+1)%len(uv); midpoint=Vector(pp(j,(lo+hi)/2))+Vector(pp(n,(lo+hi)/2));center=Vector(e.p(ctr,dcenter*.35,(lo+hi)/2))
  e.M.face([pp(j,lo),pp(n,lo),pp(n,hi),pp(j,hi)],k,midpoint*.5-center)
 for j in range(1,len(uv)-1):
  e.M.face([pp(0,hi),pp(j,hi),pp(j+1,hi)],k,(0,0,1));e.M.face([pp(0,lo),pp(j+1,lo),pp(j,lo)],k,(0,0,-1))
def bow(e,s,w,near,holes):
 M=e.M; M.group='Street / glazed bay and curved crown'
 a=s-w/2;b=s+w/2
 base=GH+.02 if any(a-.72<hi and b+.72>lo for lo,hi in holes) else first-.12
 # Ochre flanks and pale enclosed loggia: broad, nearly plane twin glazed fields, not cylindrical glass tubes.
 e.box(a-.72,b+.72,.003,.23,base,H+.01,'gold')
 strips=[(-.5,-.35,.72,1.08,'trim'),(-.35,-.28,1.08,1.14,'trim'),(-.28,0,1.14,1.32,'frame'),(0,.28,1.32,1.14,'frame'),(.28,.35,1.14,1.08,'trim'),(.35,.5,1.08,.72,'trim')]
 for u,v,du,dv,k in strips:
  A=s+w*u;B=s+w*v
  e.qu(A,B,du,dv,max(first-.10,base),H+.01,k)
 for f in range(11):
  z=first+pitch*f
  for j,(u,v,du,dv,k) in enumerate(strips):
   if j in (1,4):continue
   A=s+w*u;B=s+w*v; df=.14 if j in (0,5) else .08
   z0=z+(.66 if j in (0,5) else .37);z1=z+pitch-.19
   e.qu(A+.09,B-.09,du+df,dv+df,z0,z1,('w' if j in(0,5)else 'log')+str((f*11+j+int(s))%(8 if j in(0,5)else 4)))
   if near:e.qu(A+.06,B-.06,du+df+.075,dv+df+.075,z0-.065,z0+.005,'silver')
  if near:
   for side in (-1,1):
    x=s+side*(w*.5+.34);e.face(x-.27,x+.27,z+.91,z+2.35,.245,'w'+str((f+int(s))%8))
 for x,d,ds in [(a,.72,-1),(b,.72,1)]:
  e.M.face([e.p(x,0,max(first,base)),e.p(x,d,max(first,base)),e.p(x,d,H),e.p(x,0,H)],'trim',(*(e.t*ds),0))
 # Crown overlaps topmost slab; upper profile distinctly arcs over the double bays in plan.
 F=12 if near else 6
 slabs(e,s,w+1.50,2.13,F,H-.17,H+.135,'frame')
 slabs(e,s,w+1.45,2.10,F,H+.135,H+1.28,'ochre')
 slabs(e,s,w+1.51,2.14,F,H+1.28,H+1.39,'trim')
def cg(e,s,w,near,holes):
 """Rectilinear glazed stacks on the courtyard side; no bowed street profile behind."""
 base=GH+.02 if any(s-w*.5<hi and s+w*.5>lo for lo,hi in holes) else first-.04
 e.box(s-w*.5,s+w*.5,-.01,.71,base,H,'pale')
 for f in range(11):
  z=first+pitch*f;e.face(s-w*.5+.10,s+w*.5-.10,z+.52,z+pitch-.22,.725,'log'+str((int(s)+f)%4))
  if near:e.box(s-w*.5-.025,s+w*.5+.025,.66,.79,z+.40,z+.52,'trim')
def wpanel(e,cent,w,z,f,near,salt):
 idx=(salt+f*7)%8
 if near:
  # Narrow reveals + sills are welded independently of plaster.
  e.face(cent-w/2-.055,cent+w/2+.055,z-.08,z+1.49,.051,'shadow')
  e.face(cent-w/2,cent+w/2,z,z+1.44,.065,'w'+str(idx))
  e.box(cent-w/2-.05,cent+w/2+.05,.031,.15,z-.055,z,'silver')
 else:e.face(cent-w/2,cent+w/2,z,z+1.44,.063,'w'+str(idx))
def upper(e,bays,back,near,level,holes):
 M=e.M;L=e.L;M.group='Plaster / panel panels'
 if e.i in (0,4): # plain inner endwall seen from access drive
  for f in range(2,12,2):e.face(0,L,first+(f-1)*pitch-.022,first+(f-1)*pitch+.018,.025,'pecan')
  return
 if L<4.2:return
 N=max(2,round(L/3.55));step=L/N
 for c,w in bays:bow(e,c,w,near,holes)
 for c,w in back:cg(e,c,w,near,holes)
 free=list(blankseg(L,[(max(0,c-w/2-.83),min(L,c+w/2+.83))for c,w in bays]+[(c-w/2-.10,c+w/2+.10) for c,w in back]))
 M.group='Apartment glazing / recessed rows'
 for lo,hi in free:
  gap=hi-lo
  if gap<1.6:continue
  n=max(1,round(gap/3.55));step=gap/n
  for j in range(n):
   x=lo+(j+.50)*step
   if x<.75 or x>L-.75:continue
   w=min(step*.69,2.16 if j%3!=1 else 1.65)
   for f in range(11):
    wpanel(e,x,w,first+f*pitch+.79,f,near,int(17*x+e.i))
    if near and f>0 and (int(x*11)+f*17+e.i*3)%23==0 and step>2.5:
     q=x+w/2-.25;z=first+f*pitch+.33;e.box(q-.31,q+.31,.04,.32,z,z+.43,'pale');e.face(q-.21,q+.19,z+.06,z+.35,.326,'vent')
   if near and n>=2 and j%2==1:
    seam=lo+j*step; zbase=GH if any(a-.014<seam<b+.014 for a,b in holes) else first
    e.face(seam-.014,seam+.014,zbase,H,.018,'pecan')
  if near:
   for f in (2,4,6,8,10):
    z=first+f*pitch;e.face(lo,hi,z-.016,z+.014,.021,'pecan')
 if near:
  for s in [e.L*.18,e.L*.63] if L>45 else []:
   if not any(abs(s-c)<w*.5+1 for c,w in bays+back):e.box(s-.04,s+.04,.03,.13,.6,H-.09,'silver')
def run_arcade_block(e,a,b,d0,d1,lo,hi,k):
 # Miter the gallery along the authored short returns rather than intersecting coplanar decks.
 def pt(s,d,h):
  adjacent=(e.i-1)%len(poly) if abs(s)<.001 and e.i>5 else (e.i+1)%len(poly) if abs(s-e.L)<.001 and e.i<9 else None
  if adjacent is not None:
   i=adjacent;v=(Vector(poly[(i+1)%len(poly)])-Vector(poly[i])).normalized();nn=Vector((-v.y,v.x));den=e.t.dot(nn)
   if abs(den)>.0001:s+=d*(1-e.n.dot(nn))/den
  return Vector(e.p(s,d,h))
 pts=[pt(s,d,z)for z in (lo,hi) for d in (d0,d1)for s in (a,b)]; center=sum(pts,Vector())/8
 for jj,indices in enumerate(((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))):
  if jj==4 and abs(a)<.001 and e.i>5 or jj==5 and abs(b-e.L)<.001 and e.i<9:continue
  vs=[pts[j]for j in indices];e.M.face(vs,k,sum(vs,Vector())/4-center)
def decal_gap(e,target,bays):
 free=list(blankseg(e.L,[(c-w/2-.83,c+w/2+.83)for c,w in bays]))
 positions=[]
 for a,b in free:
  gap=b-a
  if gap<1.6:continue
  N=max(1,round(gap/3.55));step=gap/N
  for j in range(1,N):
   left=min(step*.69,2.16 if (j-1)%3!=1 else 1.65);right=min(step*.69,2.16 if j%3!=1 else 1.65)
   x=a+j*step+(left-right)/4; wid=step-(left+right)*.5-.14
   if wid>1.0:positions.append((abs(x-target),x,wid))
 if not positions:return target,1.12
 _,x,w=min(positions);return x,min(1.76,w)
def arcade(e,holes,near,coll):
 L=e.L;i=e.i;M=e.M;M.group='Retail / covered gallery'
 aw=2.77
 # The entrance passage does not end at a waist-high step, fence, or shopfront.
 for a,b in blankseg(L,holes):
  if b-a<.08:continue
  run_arcade_block(e,a,b,-.04,aw-.09,-.02,.37,'base' if not coll else 'concrete')
 if not coll:
  # The canopy follows the retail segments but is open to the sky at both passage approaches.
  for a,b in blankseg(L,holes):
   if b-a<.08:continue
   run_arcade_block(e,a,b,-.02,aw,3.33,3.83,'pale')
   run_arcade_block(e,a,b,aw-.13,aw+.055,3.79,3.89,'silver')
 # mix arcade openings; keep extra width before photographed major entrances
 shops={8:[(5.3,9.3,'fri'),(15,5.60,'flower'),(22.0,6.45,'pharma'),(29.3,6.7,'drive'),(36.5,6.25,'ox'),
           (47.4,6.4,'wb'),(62,7.1,'ym'),(72.5,5.40,'drink'),(79,6,'sol'),(86,6.4,'lady'),
           (98,13.4,'dent2'),(108.6,6.7,'auto'),(143.3,6.5,'clinic')],
        5: [(L-6.1,7.6,'fri')],9:[(L*.53,5.15,'clinicp')]}.get(i,[])
 intervals=[(c-w*.5,c+w*.5) for c,w,k in shops]
 posts=[0.35,L-.35]+[c-w/2-.16 for c,w,k in shops]+[c+w/2+.16 for c,w,k in shops]
 for j in range(1,math.ceil(L/5.20)):
  x=L*j/math.ceil(L/5.20)
  if clear(x,intervals,.42) and all(abs(x-y)>1.65 for y in posts):posts.append(x)
 prev=-5
 for x in sorted(posts):
  if x-prev<.64 or i in (6,7) and (x<1.20 or x>L-1.20) or not clear(x,holes,.32):continue
  prev=x;e.box(x-.21,x+.21,aw-.47,aw+.015,.0,4.07,'gold')
  if near and not coll:
   e.box(x-.23,x+.23,aw-.49,aw+.04,3.99,4.09,'trim');e.box(x-.19,x+.19,aw-.42,aw+.023,.02,.35,'base')
 st=[(c,k) for c,w,k in shops if k in ('drive','wb','ym','auto','clinic','dent2','fri','clinicp','ox')]
 for c,k in st:
  isd=k=='dent2';fc=k in ('clinic','clinicp'); w=5.1 if isd or fc else 2.5
  n=5 if fc else 3; p=.37
  for j in range(n):
   dep=aw+(.34*(n-j));e.box(c-w*.5,c+w*.5,aw-.16,dep,-.014,p*(j+1)/n,'slate' if isd else 'concrete')
  if isd or fc:
   side=1 if isd else -1
   beg,end=(c+w/2+.05,c+w/2+5.25)if side==1 else (c-w/2-5.25,c-w/2-.05)
   if clear((beg+end)/2,holes,(end-beg)*.5):
    lo,hi=(.37,.025)if side==1 else(.025,.37)
    e.ramp(beg,end,aw-.15,aw+1.02,lo,hi,'base')
    if near and not coll:
     for d in (aw-.07,aw+.95):
      e.rod(beg,d,lo+.85,end,d,hi+.85)
      for q in (0,.5,1):
       z=lo+(hi-lo)*q;e.rod(beg+(end-beg)*q,d,z,beg+(end-beg)*q,d,z+.85)
  if near and fc and not coll:
   for x in (c-w/2+.13,c+w/2-.13):
    e.rod(x,aw+.10,1.18,x,aw+.34*n,.75,.028)
    e.rod(x,aw+.34*n,.075,x,aw+.34*n,.75,.028)
 if coll:return
 # The ochre wood-and-stone eatery's gallery turns with the facade, across the two short returns.
 if i in (6,7):
  for z in (.52,1.28):
   run_arcade_block(e,0,L,aw-.33,aw-.19,z,z+.09,'dark')
  for j in range(5):run_arcade_block(e,0,L,aw-.10,aw-.015,2.54+.10*j,2.58+.10*j,'dark')
 strips=list(blankseg(L,holes))
 for a,b in strips:
  n=max(1,round((b-a)/3.18));step=(b-a)/n
  for j in range(n):
   x=a+(j+.5)*step
   e.face(x-step*.46,x+step*.46,.46,2.97,.052,'shop'+str((j+i)%4))
   if near:e.box(x+step*.44,x+step*.46,.02,.12,.43,3.13,'gold')
 # Distinct primary doors at each actual shop: separate from residential courtyard entries.
 for c,w,k in shops:
  e.face(c-.83,c+.83,.38,2.91,.083,'door' if k=='fri' else 'shop1')
  pillar=aw+.085
  zlo,zhi=(2.91,4.11) if k=='dent2' else (3.02,3.90)
  e.box(c-w/2-.035,c+w/2+.035,pillar-.16,pillar,zlo-.035,zhi+.032,'concrete')
  sign(e,k,c-w/2,c+w/2,zlo,zhi,pillar+.006)
  if k=='dent2':
   # Photograph shows a shallow glass entry forward to the blue fascia, broad steps and ramp.
   for j in range(5):
    aa=c-w*.5+j*w/5;bb=aa+w/5; d0=1.97+.39*math.sin(math.pi*j/5);d1=1.97+.39*math.sin(math.pi*(j+1)/5)
    e.qu(aa+.04,bb-.04,d0,d1,.38,2.90,'shop1' if j==2 else 'shop'+str(j%4))
   if near:
    for side in (-1,1):
     xx=c+side*(w*.5-.20);e.box(xx-.075,xx+.075,aw+.61,aw+.74,.03,2.30,'blue')
     # Glazed white globe on a blue post, inside the actual dentist entrance zone.
     verts=[];rad=.24;cz=2.44
     for rj in range(6):
      angle=-math.pi/2+(rj+.025)*math.pi/5.05; cr=rad*math.cos(angle)
      verts.append([e.p(xx+cr*math.cos(j*2*math.pi/8),aw+.68+cr*math.sin(j*2*math.pi/8),cz+rad*math.sin(angle)) for j in range(8)])
     for ll in range(5):
      for j in range(8):
       jj=(j+1)%8;v=[Vector(verts[ll][j]),Vector(verts[ll][jj]),Vector(verts[ll+1][jj]),Vector(verts[ll+1][j])];M.face(v,'frame',sum(v,Vector())*.25-Vector(e.p(xx,aw+.68,cz)))
  if k=='fri' and near:
   # Central gap on each photographed FRIDAY stair: no rail crosses the entry.
   for low,high in ((c-w/2+.18,c-.88),(c+.88,c+w/2-.20)):
    for z in (.54,1.32):e.box(low,high,aw-.27,aw-.13,z,z+.085,'dark')
    count=max(1,round((high-low)/1.8))
    for j in range(count):
     a=low+(high-low)*j/count;b=low+(high-low)*(j+1)/count
     e.rod(a,aw-.2,.59,b,aw-.2,1.31,.048);e.rod(a,aw-.2,1.31,b,aw-.2,.59,.048)
   for j in range(5):e.box(c-w/2,c+w/2,aw-.06,aw+.035,2.49+.092*j,2.54+.092*j,'dark')
 # Side arcade rail with a central diamond; stop at doors to keep stairs open.
 if near:
  cuts=holes+[(c-(3.5 if k in ('clinic','clinicp','dent2') else 1.7),c+(3.5 if k in ('clinic','clinicp','dent2') else 1.7))for c,k in st]
  for a,b in blankseg(L,[(max(0,a),min(b,L))for a,b in cuts]):
   n=int((b-a)/3.2)
   for j in range(n):
    aa=a+(b-a)*j/n+.13;bb=a+(b-a)*(j+1)/n-.13;mid=(aa+bb)/2; dep=aw-.29
    for z in (.51,1.16):e.rod(aa,dep,z,bb,dep,z,.019)
    for x in (aa,bb):e.rod(x,dep,.37,x,dep,1.16,.024)
    e.rod(aa,dep,1.1,mid,dep,.59,.013);e.rod(mid,dep,.59,bb,dep,1.1,.013)
def make(level):
 near=level==0;coll=level==2;M=g.Mesh();M.house='72';E=[g.Edge(M,a,b,i)for i,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1]))]
 anchors=[]
 for it in evidence['entrances']:
  if not it.get('name'):continue
  dist,i,s=g.nearest(E,g.geo(*it['coordinates'],r));assert i in (1,2,3)
  anchors.append((i,s,it['name'],dist))
 assert len(anchors)==7
 F,R=E[8],E[2]; openings={i:[] for i in range(len(E))}; passages=[]
 for center,width in apertures:
  a=center-width/2;b=center+width/2; sa,da=interp(F,a,R);sb,db=interp(F,b,R)
  openings[8].append((a,b));openings[2].append((min(sa,sb),max(sa,sb)));passages.append((a,b,sa,sb,da,db))
 for e in E:
  L=e.L;i=e.i;holes=openings[i];M.group='Envelope and portal jambs'
  for a,b in blankseg(L,holes):
   e.face(a,b,-.055,GH,0,'cream')
   if not coll:e.face(a,b,-.004,.40,.01,'base')
  e.face(0,L,GH,H,0,'cream')
  if not coll:
   e.box(.01,L-.01,-.10,.075,H-.12,H+.18,'cream');e.box(.01,L-.01,-.13,.098,H+.18,H+.27,'trim')
   if near and L>25:
    for j in range(1,1+int(L/24)):
     s=L*(j-.3)/(1+int(L/24));e.box(s-.64,s+.64,-2.14,-1.23,H,H+.63,'concrete');e.box(s-.72,s+.72,-2.22,-1.15,H+.63,H+.74,'slate')
   cset={8:[(16.0,7.85),(47.0,8.0),(79.5,8.05),(111.9,8.0),(145.55,7.95)],5:[(12.05,7.6)],9:[(19.2,7.6)]}.get(i,[])
   back=[]
   if i in (1,2,3):
    for cc in ([(8,3.8),(25,4)] if i==1 else [(6,3.8),(18,3.95)] if i==3 else [(6.+j*14.15,4.4 if j%2==0 else 3.55) for j in range(11)]):
     if cc[0]-cc[1]/2>.2 and cc[0]+cc[1]/2<L-.2:back.append(cc)
   upper(e,cset,back,near,level,holes)
   if i in (5,8):
    xs,w=decal_gap(e,4.8 if i==5 else 137.0,cset);sign(e,'number',xs-w/2,xs+w/2,9.23,10.47,.049)
    if i==5:
     q=12.05;sign(e,'plate',q-.88,q+.88,4.25,4.52,1.42)
  if i in (5,6,7,8,9):arcade(e,holes,near,coll)
  for ii,s,num,dist in anchors:
   if ii!=i:continue
   M.group='Courtyard / entrance '+str(num);g.porch(e,s,'res',near,coll)
   if not coll:
    # Thin warm side walls of a residential vestibule, canopy and intercom/exterior light.
    for q in (s-1.23,s+1.23):e.box(q-.105,q+.105,.015,.61,.36,2.88,'gold')
    e.box(s-1.35,s+1.35,.04,1.52,2.91,3.06,'pale')
    if near:e.face(s+.85,s+1.01,1.06,1.32,.196,'slate');e.box(s-.22,s+.22,.15,.25,2.65,2.78,'pale')
 for idx,(a,b,sa,sb,da,db) in enumerate(passages):
  M.group='Through passage '+str(idx+1); fv=[F.p(a,0,0),F.p(b,0,0)];rv=[R.p(sa,0,0),R.p(sb,0,0)];pts=[fv[0],fv[1],rv[1],rv[0]]
  for n,m,NN in [(0,3,F.t),(1,2,-F.t)]:
   v=pts[n];w=pts[m];M.face([v,w,(w[0],w[1],GH),(v[0],v[1],GH)],'shadow',(*NN,0))
  M.face([(x,y,GH)for x,y,z in pts],'pale',(0,0,-1));M.face([(x,y,.005)for x,y,z in pts],'concrete',(0,0,1))
  if near:
   for s in (a-.11,b+.11):F.box(s-.082,s+.082,-.02,.08,.03,GH,'trim')
 M.group='Roof deck';g.splitroof(M,poly,H,'roof');g.splitroof(M,poly,-.059,'concrete')
 return M,anchors,passages,E
def tests(obj,passages,E):
 bvh=BVHTree.FromPolygons([v.co.copy()for v in obj.data.vertices],[tuple(p.vertices)for p in obj.data.polygons])
 F=E[8];total=0
 for a,b,sa,sb,dep,dp in passages:
  c=(a+b)/2
  for x in (a+.28,c,b-.28):
   for z in (.15,.9,1.9,2.9,GH-.20):
    h=bvh.ray_cast(Vector(F.p(x,3.5,z)),Vector((*(-F.n),0)),(dep+dp)*.5+4.0)
    assert h[0] is None,(obj.name,'passage blocked',x,z,h[0]); total+=1
  for x,z in [(a-.9,1.7),(b+.9,1.7),(c,GH+.75)]:
   hit=bvh.ray_cast(Vector(F.p(x,3.5,z)),Vector((*(-F.n),0)),7)
   assert hit[0] is not None,('no wall at',x,z);total+=1
  if obj.name.startswith('LOD'):
   for x in (a+.28,c,b-.28):
    for d in (1.35,2.45):
     hit=bvh.ray_cast(Vector(F.p(x,d,5.5)),Vector((0,0,-1)),3)
     assert hit[0] is None,(obj.name,'canopy over opening',x,d,hit[0]); total+=1
   for x in (a-.3,b+.3):
    hit=bvh.ray_cast(Vector(F.p(x,1.35,5.5)),Vector((0,0,-1)),3)
    assert hit[0] is not None,(obj.name,'adjacent canopy missing',x); total+=1
 return total
bpy.ops.wm.read_factory_settings(use_empty=True);mat=bpy.data.materials.new('S72_Facade');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.82;tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(Q/'S72_Atlas_Author.png'));tx.image.name='S72_Facade';nt.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
objs=[];stats={};rays={}
for level,label in enumerate(['LOD0','LOD1','COL_Shell']):
 M,entries,passages,E=make(level);obj=M.create(label,mat);objs.append(obj);obj.data.calc_loop_triangles();stats[label]={'triangles':len(obj.data.loop_triangles),'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons)};rays[label]=tests(obj,passages,E)
 assert all(all(math.isfinite(x)and -.00001<=x<=1.00001 for x in uv.uv)for uv in obj.data.uv_layers.active.data)
assert stats['LOD1']['triangles']<stats['LOD0']['triangles']*.62 and stats['COL_Shell']['triangles']<4200,stats
for o in objs:o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
fbx=O/A/'Shakhterov72.fbx'; blend=O/'Art/Blender/Microdistrict1213/middle/Shakhterov72.blend';blend.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
for o in objs[1:]:o.hide_render=True;o.hide_set(True);o.display_type='WIRE' if o.name.startswith('COL')else 'SOLID'
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
# Verify Blender's actual binary FBX importer, including not losing the two holes in conversion.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx),use_image_search=False)
roundtrip={}
for nm in stats:
 ob=bpy.data.objects[nm];ob.data.calc_loop_triangles();roundtrip[nm]=len(ob.data.loop_triangles);assert stats[nm]['triangles']==roundtrip[nm]
 # Exporter bakes FBX coordinates; evaluate in world, never assume identity local matrix.
 vs=[ob.matrix_world@v.co for v in ob.data.vertices];low=min(v.z for v in vs);top=max(v.z for v in vs);assert abs(low+.059)<.015 and top>35.30,(nm,low,top)
 for v in ob.data.vertices:v.co=ob.matrix_world@v.co
 rays[nm+' FBX']=tests(ob,passages,E)
hashfile=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
F=E[8]
receipt={'id':r['id'],'address':evidence['address'],'pivotXZ':[r['x'],r['z']],'cell':r['cell'],'ringXZ':r['rings'][0],'entrances':entries,'roofM':H+.27,'crownM':H+1.39,'mesh':stats,'roundtrip':roundtrip,'geometryRays':rays,'passages':[{'centerFrontBlender':list(F.p((a+b)*.5,0,0)), 'inwardBlender':list(-F.n),'depthM':(d0+d1)*.5,'widthM':b-a,'heightM':GH}for a,b,sa,sb,d0,d1 in passages],'sha256':hashfile(fbx),'blendSha256':hashfile(blend)}
(Q/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False))
print('HOUSE72_REVISION_PASS',stats,'rays',rays,flush=True)
