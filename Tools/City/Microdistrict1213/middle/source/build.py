"""Generate seven campus buildings in base KMC coordinates. Blender X=x,Y=-z,Z=height.
All facade details are editable polygon islands, with semantic vertex groups. No rendered city/map imagery used."""
import bpy,sys,math,json,random,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
R=Path(__file__).parent.parent;S=R/'sources';O=R/'models';tiles=json.loads((S/'tiles.json').read_text())
raw=json.loads((S/'footprints.json').read_text());ev=json.loads((S/'address-evidence.json').read_text())
cfg={'70':(8,3.0,'gold'),'70A':(8,3.0,'gold'),'72':(12,2.88,'cream'),'72A':(10,2.97,'cream'),'70B':(2,3.5,'yellow'),'72V':(2,3.6,'cream'),'72B':(1,3.65,'stone'),'72BFitness':(1,3.95,'stone')}
FWD='-Z'; UP='Y'
def geo(lon,lat,r):
 return ((lon-86.106)*111320*math.cos(math.radians(55.387))-r['x'],-((lat-55.387)*111320-r['z']))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Mesh:
 def __init__(self):self.v=[];self.vm={};self.f=[];self.uv=[];self.g=[];self.group='Shell'
 def face(self,points,key,normal=None,uv=None):
  points=[Vector(p) for p in points];n=(points[1]-points[0]).cross(points[2]-points[0])
  if n.length<.0000001:return
  coords=uv or ([(1,0),(0,0),(0,1),(1,1)] if len(points)==4 else [(0,0),(1,0),(.5,1)] if len(points)==3 else [(.5+.47*math.cos(j*2*math.pi/len(points)),.5+.47*math.sin(j*2*math.pi/len(points))) for j in range(len(points))])
  if normal is not None and n.dot(Vector(normal))<0:points.reverse();coords=list(reversed(coords))
  ids=[]
  for p in points:
   co=tuple(round(float(a),6) for a in p)
   if co not in self.vm:self.vm[co]=len(self.v);self.v.append(co)
   ids.append(self.vm[co])
  if len(set(ids))!=len(ids):return
  tx,ty=tiles[key];self.f.append(ids);self.uv.append([((tx+(9+238*u)/256)/8,1-(ty+(9+238*(1-v))/256)/8)for u,v in coords]);self.g.append(self.group)
 def create(self,name,mat):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update();assert not mesh.validate(),name
  mesh.materials.append(mat); uv=mesh.uv_layers.new(name='AtlasUV')
  import array
  arr=array.array('f',(c for face in self.uv for corner in face for c in corner));uv.uv.foreach_set('vector',arr)
  obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
  # Editable selectable semantic islands in the blend source.
  for g in dict.fromkeys(self.g):
   vg=obj.vertex_groups.new(name=g);ind={n for face,gg in zip(self.f,self.g) if gg==g for n in face}
   if ind:vg.add(list(ind),1,'REPLACE')
  return obj
class Edge:
 def __init__(self,M,a,b,i):
  self.M=M;self.a=Vector(a);self.b=Vector(b);self.t=(self.b-self.a).normalized();self.n=Vector((-self.t.y,self.t.x));self.L=(self.b-self.a).length;self.i=i
 def p(self,s,d,h):
  v=self.a+s*self.t+d*self.n;return (v.x,v.y,h)
 def face(self,a,b,lo,hi,d,k):
  if b-a>.001 and hi-lo>.001:self.M.face([self.p(a,d,lo),self.p(b,d,lo),self.p(b,d,hi),self.p(a,d,hi)],k,(*self.n,0))
 def box(self,a,b,d0,d1,lo,hi,k):
  if b-a<.0001 or d1-d0<.0001 or hi-lo<.0001:return
  p=[Vector(self.p(s,d,h)) for h in (lo,hi) for d in (d0,d1) for s in (a,b)];c=sum(p,Vector())/8
  for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
   v=[p[i]for i in f];self.M.face(v,k,sum(v,Vector())/4-c)
 def qu(self,a,b,d1,d2,z1,z2,k):
  p=[self.p(a,d1,z1),self.p(b,d2,z1),self.p(b,d2,z2),self.p(a,d1,z2)]
  self.M.face(p,k,(*self.n,0))
 def panel(self,s,w,z,h,depth,key,near=True):
  a=s-w*.5;b=s+w*.5
  if near:
   # Tapered exterior reveal and metal sill. Pane stays inboard of the projecting sill.
   for c in [[self.p(a-.08,.012,z-.08),self.p(a,.085,z),self.p(a,.085,z+h),self.p(a-.08,.012,z+h+.08)],
             [self.p(b,.085,z),self.p(b+.08,.012,z-.08),self.p(b+.08,.012,z+h+.08),self.p(b,.085,z+h)],
             [self.p(a-.08,.012,z+h+.08),self.p(a,.085,z+h),self.p(b,.085,z+h),self.p(b+.08,.012,z+h+.08)]]:
    self.M.face(c,'trim',(*self.n,0))
   self.box(a-.09,b+.09,.01,.17,z-.07,z+.008,'silver')
  self.face(a,b,z,z+h,depth,key)
 def pipe(self,s,z,h):
  self.box(s-.035,s+.035,.06,.14,z,h,'silver')
 def ramp(self,a,b,d0,d1,low,high,k):
  # x runs low->high. Closed palisade below surface.
  p=[Vector(self.p(s,d,h)) for s,h in [(a,low),(b,high)]for d in [d0,d1]];norm=(0,0,1);self.M.face([p[0],p[2],p[3],p[1]],k,norm)
  for i,j in [(0,2),(2,3),(3,1),(1,0)]:
   vs=[tuple(p[i]),tuple(p[j]),(p[j].x,p[j].y,-.025),(p[i].x,p[i].y,-.025)]
   n=(p[i]+p[j])*.5-sum(p,Vector())*.25;self.M.face(vs,k,(n.x,n.y,0))
 def rod(self,s0,d0,h0,s1,d1,h1,r=.025):
  a=Vector(self.p(s0,d0,h0));b=Vector(self.p(s1,d1,h1));v=b-a
  if v.length<.0001:return
  v.normalize();t=v.cross(Vector((0,0,1)));t=t.normalized()if t.length>.01 else Vector((1,0,0));u=t.cross(v)
  p=[a+r*(math.cos(k*math.pi/2)*t+math.sin(k*math.pi/2)*u)for k in range(4)]
  for i in range(4):
   j=(i+1)%4;self.M.face([p[i],p[j],p[j]+b-a,p[i]+b-a],'silver',(p[i]+p[j])/2-a)
def splitroof(M,poly,H,k):
 vs=[Vector((x,y,H))for x,y in poly];tris=tessellate_polygon([vs])
 for f in tris:M.face([vs[j]for j in f],k,(0,0,1) if H>0 else (0,0,-1))
def nearest(edges,xy):
 pt=Vector(xy); candidates=[]
 for e in edges:
  s=max(0,min(e.L,(pt-e.a).dot(e.t)));d=(pt-(e.a+s*e.t)).length;candidates.append((d,e.i,s))
 return min(candidates)
def bay(e,s,w,z0,pitch,N,curve,near):
 e.M.group='Bow glazing' if curve else 'Loggias';a=s-w/2;D=1.12 if curve else .72
 # Five facets across a shallow bow, closed sides and roof with shallow overhang.
 xs=[a]+[a+w*j/(6 if curve else 2)for j in range(1,(6 if curve else 2)+1)]
 ds=[D*(.49+.51*math.sin(math.pi*j/(len(xs)-1))) if curve else D for j in range(len(xs))]
 for f in range(N):
  lo=z0+f*pitch;hi=lo+pitch
  for j,(aa,bb) in enumerate(zip(xs,xs[1:])):
   p,q=ds[j:j+2]
   e.qu(aa,bb,p,q,lo,lo+.21,'trim')
   e.qu(aa,bb,p,q,lo+.21,hi-.12,'w'+str((j+f*3)%8) if curve else 'log'+str((j+f)%4))
   if near:e.qu(aa,bb,p+.025,q+.025,hi-.12,hi,'frame')
  if near:
   for u,d,nn in [(a,ds[0],-1),(xs[-1],ds[-1],1)]:
    e.M.face([e.p(u,.005,lo),e.p(u,d,lo),e.p(u,d,hi),e.p(u,.005,hi)],'log'+str(f%4),(*[v*nn for v in e.t],0))
 pts=[e.p(a,-.08,z0+pitch*N+.13)]+[e.p(x,dd+.22,z0+pitch*N+.13)for x,dd in zip(xs,ds)]+[e.p(xs[-1],-.08,z0+pitch*N+.13)]
 cen=sum((Vector(q) for q in pts),Vector())/len(pts)
 for aa,bb in zip(pts,pts[1:]+pts[:1]):e.M.face([aa,bb,cen],'trim',(0,0,1))
 for j in range(len(xs)-1):e.qu(xs[j],xs[j+1],ds[j]+.22,ds[j+1]+.22,z0+pitch*N-.02,z0+pitch*N+.13,'trim')
def porch(e,s,kind,near,coll=False):
 d={'res':1.68,'school':2.1,'shop':2.35}.get(kind,1.56);w=2.4 if kind=='res' else 3.75;r=.37 if kind=='res' else .50;s=max(w*.5+.1,min(e.L-w*.5-.1,s))
 e.M.group='Access'
 for j in range(3):
  z=r*(j+1)/3;dep=d+(.31*(2-j));e.box(s-w*.5,s+w*.5,d-.38 if j<2 else -.01,dep,-.025,z,'concrete')
 # ramp runs parallel to facade ending on the common landing.
 if s-w*.5-4.1>0:
  beg=s-w*.5-4.1;end=s-w*.5;e.ramp(beg,end,.22,d-.10,.025,r,'concrete')
  if near and not coll:
   e.rod(beg,.3,.76,end,.3,r+.76);e.rod(beg,d-.17,.76,end,d-.17,r+.76)
   for i in range(3):
    u=i/2;x=beg+(end-beg)*u;z=.025+(r-.025)*u;e.rod(x,d-.17,z,x,d-.17,z+.75)
 if coll:return
 e.M.group='Portals';e.box(s-w/2-.16,s+w/2+.16,-.02,.16,r,2.88,'base');e.face(s-w*.31,s+w*.31,r,2.64,.177,'door' if kind=='res' else 'shop1')
 if kind=='res' and e.M.house in ('70','70A'):
  e.box(s-1.6,s+1.6,0,d*.77,2.72,2.95,'ochre')
  # Characteristic round-shouldered ochre entrance silhouette.
  xs=[s-1.65+i*3.3/10 for i in range(11)]
  pts=[e.p(x,d*.77+.015,2.88+.48*math.sin(math.pi*j/10)) for j,x in enumerate(xs)]
  for j in range(10):
   e.M.face([e.p(xs[j],d*.77+.015,2.73),e.p(xs[j+1],d*.77+.015,2.73),pts[j+1],pts[j]],'ochre',(*e.n,0));e.M.face([pts[j],pts[j+1],e.p(xs[j+1],.10,pts[j+1][2]),e.p(xs[j],.10,pts[j][2])],'ochre',(0,0,1))
 else:e.box(s-w*.58,s+w*.58,-.03,d*.83,2.81,3.01,'red' if e.M.house=='72V' else 'ochre' if e.M.house=='70B' else 'trim')
 if near:
  for side in (-1,1):
   x=s+side*(w*.5-.12);e.rod(x,d-.05,r+.72,x,d+.58,.83);e.rod(x,d+.52,.08,x,d+.52,.83)
def dentist(e,s,near,collision=False):
 w=9.;s=max(5.5,min(e.L-6,s)); a=s-w/2;D=2.15
 if collision:
  for j in range(3):e.box(s-2.7+j*.16,s+2.7-j*.16,1.5,4.0-j*.32,0,.135*(j+1),'slate')
  e.ramp(s+2.37,s+6.97,1.65,3.05,.405,.015,'concrete');return
 e.M.group='Dentist: cobalt sign, bowed shop glazing'
 # Shallow three-facet storefront, rather than a whole circular annex. 5.2m central doors/front.
 for j in range(5):
  aa=a+j*w/5;bb=a+(j+1)*w/5;p=D+.54*math.sin(math.pi*j/5);q=D+.54*math.sin(math.pi*(j+1)/5)
  e.qu(aa,bb,p,q,.41,2.84,'shop'+str(j%4))
  e.qu(aa,bb,p+.08,q+.08,2.84,3.56,'blue')
  e.M.face([e.p(aa,p+.085,2.9),e.p(bb,q+.085,2.9),e.p(bb,q+.085,3.5),e.p(aa,p+.085,3.5)],'dent',(*e.n,0),[(1-j/5,0),(1-(j+1)/5,0),(1-(j+1)/5,1),(1-j/5,1)])
 # Distinct dark shop step fan and right access, not an ordinary residential entrance
 for j in range(3):e.box(s-2.7+j*.16,s+2.7-j*.16,1.5,4.0-j*.32,0,.135*(j+1),'slate')
 e.ramp(s+2.37,s+6.97,1.65,3.05,.405,.015,'concrete')
 if near:
  for d in [1.71,2.99]:e.rod(s+2.37,d,1.20,s+6.97,d,.83)
def raised(e,s,house,near,H):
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
def buildmesh(key,lod):
 r=raw[key];M=Mesh();M.house=key;poly=[(x,-z)for x,z in r['rings'][0]];assert sum(x*v-u*y for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]))<0
 E=[Edge(M,a,b,i)for i,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1]))]
 N,P,base=cfg[key];res=key in ('70','70A','72','72A');school=key in ('70B','72V');garage=key=='72B';start=3.63 if key=='72' else .30;H=start+(N-1 if key=='72' else N)*P
 if garage:H=3.72
 near=lod==0;coll=lod==2;anchors=[]
 for it in ev[key]['entrances']:
  if res and 'name' not in it:continue
  dist,i,s=nearest(E,geo(*it['coordinates'],r));ee=E[i]
  # if address marker sits on a tiny return, project to neighboring long frontage when within a door width.
  if ee.L<8:
   alt=min((nearest([e],geo(*it['coordinates'],r)) for e in E if e.L>=10),default=(999,i,s))
   if alt[0]-dist<3:dist,i,s=alt
  if all(ei!=i or abs(q-s)>.8 for ei,q,*_ in anchors):anchors.append((i,s,it.get('name',''),round(dist,2)))
 if school:
  chosen=4 if key=='72V' else 2;anchors=[(chosen,E[chosen].L*.5,'Главный вход',None)]
 if garage:anchors=[]
 art=nearest(E,geo(86.12565935,55.40710459,r)) if key=='72A' else None
 dp=geo(86.12439551,55.4066034,r);ds=nearest(E,dp)[2] if key=='72' else None
 for e in E:
  L=e.L;i=e.i;entries=[v[1] for v in anchors if v[0]==i]
  if coll:
   e.face(0,L,-.055,H,0,'concrete')
   if key=='72BFitness':
    for s in entries:public_entry(e,s,'fitness',False,True)
   elif not garage:
    for s in entries:porch(e,s,'res' if res else 'school',False,True)
   if art and art[1]==i:public_entry(e,art[2],'art',False,True)
   if key=='72' and i==8:dentist(e,max(6,min(L-7,ds)),False,True)
   continue
  M.group='Envelope';e.face(0,L,.0,H,0,base);e.face(0,L,.005,.54,.008,'base')
  M.group='Roof';e.box(0,L,-.12,.10,H-.12,H+.23,'pale' if res else base);e.box(0,L,-.16,.14,H+.23,H+.28,'silver')
  if near and L>25:
   for jj in range(1,max(2,round(L/24))):
    s=L*jj/max(2,round(L/24));e.box(s-.5,s+.5,-2.36,-1.5,H,H+.57,'concrete');e.box(s-.57,s+.57,-2.43,-1.43,H+.57,H+.65,'slate')
  if key=='72BFitness':
   if entries or i in (0,2,3,4):
    e.box(0,L,-.02,1.20,H-.32,H+.025,'cream'); kk=max(2,round(L/3.5))
    for j in range(kk):
     u=(j+.5)*L/kk
     if all(abs(u-s)>2.38 for s in entries):e.panel(u,min(2.0,L/kk-.35),.67,1.82,.087,'w'+str(j%8),near)
    for s in entries:public_entry(e,s,'fitness',near,False)
   continue
  if garage:
   if i==1:
    # Front: one wide recessed gate and bank of four narrower gates, laterals have high vents.
    for j,s in enumerate([.19*L,.58*L,.675*L,.77*L,.865*L]):
     w=5.1 if j==0 else 3.45;e.box(s-w/2-.16,s+w/2+.16,.016,.16,.03,2.89,'cream');e.face(s-w/2,s+w/2,.045,2.68,.17,'gate')
     if near:e.box(s-w/2-.24,s+w/2+.24,-.03,.69,2.86,3.04,'slate')
    for s in [.37*L,.44*L]:e.panel(s,1.01,2.22,.47,.091,'vent',near)
   else:
    for j in range(max(1,round(L/10))):e.face((j+.45)*L/max(1,round(L/10))-.46,(j+.45)*L/max(1,round(L/10))+.46,2.29,2.76,.02,'vent')
   continue
  if school:
   M.group='School glazing'; baycount=max(1,int(L//4.0))
   for j in range(baycount):
    s=(j+.5)*L/baycount;w=min(3.0,L/baycount-.71)
    for f in range(2):
     if f==0 and any(abs(s-q)<2.9 for q in entries): continue
     e.panel(s,w,.78+f*P,1.72,.086,'shop'+str((i+j+f)%4),near)
   if key=='72V' and entries:
    for s in entries:
     a=max(0,s-3.85);b=min(L,s+3.85);e.face(a,b,3.20,3.53,.036,'salmon');e.face(a,b,6.12,6.75,.036,'salmon')
     e.face(max(0,s-3.05),min(L,s+3.05),6.2,6.69,.048,'planet')
   if key=='70B':e.face(0,L,2.96,3.29,.018,'ochre')
   for s in entries:
    raised(e,s,key,near,H);porch(e,s,'school',near)
   continue
  # Different treatments on street, entrance/court wing, end wall; bounds never replaced by a route-aligned box.
  street=key=='72' and i in (8,9,5);bow=key=='72' and i==8;end=L<18.1
  span=3.25 if key=='72' else 3.48;cells=max(1,round(L/span)); step=L/cells
  centers=[] if end else ([L*(.075+.211*j)for j in range(5)] if bow else [step*(j+.5)for j in range(1,cells-1) if j%6==2 and all(abs(step*(j+.5)-q)>1.8 for q in entries)])
  if key=='72' and bow:
   for j in range(4):
    q=L*(.18+.21*j);e.face(q-4.0,q+4.0,3.65,H-.16,.015,'pale')
  elif not end:
   for j in range(0,cells,6):
    a=j*step;b=min(L,(j+2)*step)
    e.face(a,b,.55,H-.15,.012,'ochre' if key in ('70','70A') else 'gold' if key=='72A' else 'pale')
  floor0=1 if key=='72' else 0
  for s in centers:
   w=6.9 if bow else min(3.25,step*.92);bay(e,s,w,3.64 if key=='72' else 1.0,P,N-1 if key=='72' else N-1,bow or key=='70' and bool(entries),near)
  M.group='Apartment glazing'
  for j in range(cells):
   s=step*(j+.5)
   if end and (key in ('70','70A') or j not in (1,cells-2)):continue
   if any(abs(s-q)<(4.05 if bow else step*.75) for q in centers):continue
   for f in range(floor0,N):
    if f<1 and any(abs(s-v)<2.55 for v in entries):continue
    core=any(abs(s-v)<1.70 for v in entries) and f>=1
    z=(3.63+(f-1)*P if key=='72' else .30+f*P)+(.96 if not core else 1.15)
    wd=min(step-.66,2.30 if not core else 2.45);ht=1.53 if not core else .67
    e.panel(s,wd,z,ht,.09,'w'+str((17*j+11*f+3*i)%8),near)
  if near and not end:
   M.group='Façade bands';
   for j in range(2,N,3):
    z=(3.63+(j-1)*P if key=='72' else .30+j*P);e.face(0,L,z-.07,z+.02,.027,'trim')
   for q in [.65,L-.65]:e.pipe(q,.68,H-.19)
  elif end and key in ('70','70A'):
   for j in range(1,N):e.face(0,L,.30+j*P-.035,.30+j*P+.025,.018,'base')
  if key=='72' and street:
   M.group='Covered commercial gallery'; aw=2.22
   e.box(.01,L-.01,-.02,aw,3.10,3.58,'cream')
   k=max(1,round(L/5))
   for j in range(k):
    s=(j+.5)*L/k; e.face(s-L/k*.42,s+L/k*.42,.32,2.86,.06,'shop'+str(j%4))
    if near and (not bow or abs(s-ds)>6.1):e.box(s-.17,s+.17,aw-.34,aw-.04,.24,3.19,'pale')
   if bow:dentist(e,max(6,min(L-7,ds)),near)
  if key=='70A' and i==8:e.face(L*.25,L*.75,H-5.8,H-3.7,.038,'number70')
  if art and art[1]==i:public_entry(e,art[2],'art',near,False)
  for s in entries:porch(e,s,'res',near)
 M.group='Roof deck';splitroof(M,poly,H,'roof');splitroof(M,poly,-.055,'concrete')
 return M,anchors,H,poly
def run(key):
 bpy.ops.wm.read_factory_settings(use_empty=True);r=raw[key];mat=bpy.data.materials.new('M12_Middle_Facades');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.79;tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(S/'blender-atlas'/'M12_Middle_Facades.png'));nt.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
 objs=[];stats={};name='Shakhterov'+key
 for level,label in enumerate(['LOD0','LOD1','COL_Shell']):
  m,anchors,h,poly=buildmesh(key,level);o=m.create(label,mat);objs.append(o);o.data.calc_loop_triangles();stats[label]={'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices),'faces':len(o.data.polygons)}
  assert stats[label]['triangles']>0
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0]
 f=O/(name+'.fbx');bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward=FWD,axis_up=UP,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 for o in objs[1:]:o.hide_render=True;o.hide_set(True);o.display_type='WIRE' if o.name.startswith('COL') else 'SOLID'
 bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0; blend=O/(name+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
 meta={'key':key,'id':r['id'],'address':ev[key]['address'],'footprintPivotXZ':[r['x'],r['z']],'cell':r['cell'],'worldOffset':[0,0,0],'rotation':[0,0,0],'scale':[1,1,1],'heightParapetM':round(h+.28,3),'stories':cfg[key][0],'fbx':f.name,'sourceBlend':blend.name,'material':'M12_Middle_Facades','texture':'M12_Middle_Facades.png','footprintRingUnityXZ':r['rings'][0],'entrances':anchors,'stats':stats,'sha256':sha(f),'sourceSha256':sha(blend)}
 (R/'qa'/(name+'.json')).write_text(json.dumps(meta,indent=2,ensure_ascii=False));print('MODEL_OK',name,stats,flush=True)
for nm in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['72','70','70A','72A','72B','70B','72V']):run(nm)
