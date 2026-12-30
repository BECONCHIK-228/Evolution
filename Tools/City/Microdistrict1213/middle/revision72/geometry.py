# Mesh/edge and porch primitives shared with the historical Middle12 generator.
import bpy,math
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
tiles={}
def geo(lon,lat,r):
 return ((lon-86.106)*111320*math.cos(math.radians(55.387))-r['x'],-((lat-55.387)*111320-r['z']))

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
