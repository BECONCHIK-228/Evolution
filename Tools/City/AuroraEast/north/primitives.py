def uv(key):
 i=IDX[key]; c=i%8; r=i//8;u=(c+.018)/8;v=1-(r+.982)/8;t=(c+.982)/8;w=1-(r+.018)/8
 return [(u,v),(t,v),(t,w),(u,w)]
class Mesh:
 def __init__(self):self.v=[];self.f=[];self.u=[];self.key=[];self.index={}
 def face(self,points,key='cream',normal=None):
  points=list(map(tuple,points));a,b,c=[Vector(x) for x in points[:3]];nor=(b-a).cross(c-a)
  if nor.length<.0000001:return
  coords=uv(key)[:len(points)]
  if normal is not None and nor.dot(Vector(normal))<0:points.reverse();coords.reverse()
  ids=[]
  for point in points:
   p=tuple(round(q,6)for q in point)
   if p not in self.index:self.index[p]=len(self.v);self.v.append(p)
   ids.append(self.index[p])
  if len(set(ids))!=len(ids):return
  self.f.append(tuple(ids));self.u.append(coords);self.key.append(key)
 def obj(self,name,mat):
  m=bpy.data.meshes.new(name);m.from_pydata(self.v,[],self.f);m.update(); m.materials.append(mat)
  l=m.uv_layers.new(name='Atlas');ar=[a for f in self.u for pair in f for a in pair];l.uv.foreach_set('vector',ar) if hasattr(l,'uv') else l.data.foreach_set('uv',ar)
  obj=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(obj);return obj
class Wall:
 def __init__(self,m,a,b):
  self.m=m;self.a=Vector(a);self.b=Vector(b);self.t=(self.b-self.a).normalized();self.n=Vector((-self.t.y,self.t.x));self.L=(self.b-self.a).length
 def P(self,s,d,z):p=self.a+self.t*s+self.n*d;return (p.x,p.y,z)
 def quad(self,s,t,a,b,d,key):
  if t-s<.001 or b-a<.001:return
  self.m.face([self.P(s,d,a),self.P(t,d,a),self.P(t,d,b),self.P(s,d,b)],key,normal=(*self.n,0))
 def box(self,s,t,d,e,a,b,key,front=None):
  if t-s<.001 or b-a<.001 or e-d<.001:return
  p=[self.P(v,w,h)for h in (a,b)for w in (d,e)for v in(s,t)]
  for f,k,n in [((0,1,3,2),key,(0,0,-1)),((4,5,7,6),key,(0,0,1)),((0,1,5,4),key,(-self.n.x,-self.n.y,0)),((2,3,7,6),front or key,(*self.n,0)),((0,2,6,4),key,(-self.t.x,-self.t.y,0)),((1,3,7,5),key,(*self.t,0))]:self.m.face([p[i]for i in f],k,n)
 def reveal(self,s,t,a,b,d,e,key='concrete'):
  for u,n in ((s,self.t),(t,-self.t)): self.m.face([self.P(u,d,a),self.P(u,e,a),self.P(u,e,b),self.P(u,d,b)],key,(*n,0))
  for z,n in ((a,(0,0,1)),(b,(0,0,-1))):self.m.face([self.P(s,d,z),self.P(t,d,z),self.P(t,e,z),self.P(s,e,z)],key,n)
 def pane(self,s,t,a,b,d,panes,var):self.quad(s,t,a,b,d,'w%d_%d'%(max(1,min(6,panes)),var%4))
 def cutwindow(self,l,r,h,top,s,t,a,b,key,near,var,panes):
  # Partition wall around actual recessed aperture (no double faces behind glass).
  for v in [(l,s,h,top),(t,r,h,top),(s,t,h,a),(s,t,b,top)]:self.quad(*v,0,key)
  depth=-.13 if near else -.01
  if near:
   self.reveal(s,t,a,b,depth,0,key);self.box(s-.035,t+.035,-.14,.074,a-.045,a+.008,'cap')
  self.pane(s,t,a,b,depth,panes,var)
def split_modules(L,spots,design):
 # Reserve staircase bay centred at each documented entrance rather than approximate it with a uniform grid.
 gaps=[];s=0
 for p,i in sorted(spots)+[(L+1.25,None)]:
  l=max(s,min(L,p-1.25));r=min(L,p+1.25);n=max(1,round((l-s)/3.3))
  if l-s>.6:gaps.extend([(s+(l-s)*k/n,s+(l-s)*(k+1)/n,False,k,n)for k in range(n)])
  if i is not None and r-l>.3:gaps.append((l,r,True,i,n))
  s=r
 return gaps
def entrance(w,c,s,hood,near,col,wide):
 half=min(1.47,wide*.48);pc=min(2.07,max(1.47,wide*.63));h=.42
 # Shallow gallery landing, public-facing porch and low bed/planter as seen in courtyard photos.
 w.box(c-half,c+half,-.05,1.08,-.06,h,'concrete')
 if col:col.box(c-half,c+half,-.05,1.08,-.06,h,'concrete')
 for k in range(1,4):
  d=1.08+(k-1)*.29; ht=h*(1-k/4);w.box(c-half,c+half,d,d+.29,-.06,ht,'concrete')
  if col: col.box(c-half,c+half,d,d+.29,-.06,ht,'concrete')
 w.quad(c-.64,c+.64,h,h+2.10,.038,'door'+str(s%3));w.box(c-pc,c+pc,-.035,hood,2.77,3.04,'entry')
 if near:
  w.box(c-pc-.03,c+pc+.03,.02,hood+.045,3.04,3.087,'cap')
  w.box(c-pc,c-pc+.12,.02,hood*.85,.01,2.77,'entry');w.box(c+pc-.12,c+pc,.02,hood*.85,.01,2.77,'entry')
  for ds in (.22,.79):w.box(c-half+.04,c-half+.075,ds,ds+.035,h,h+.77,'rail')
  w.box(c-half+.035,c-half+.082,.19,.85,h+.75,h+.794,'rail')
  w.box(c+.77,c+.91,.018,.052,1.17,1.38,'socle')
