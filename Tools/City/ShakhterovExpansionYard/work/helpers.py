import numpy as np,math
from shapely import set_precision, constrained_delaunay_triangles
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union, nearest_points
from shapely.geometry.polygon import orient
from shapely.validation import make_valid
O=np.array([667.3954,1398.01343]);R=np.array([.877472765,-.479626466]);F=np.array([.479626466,.877472765]);A=np.array([R,-F])
def stage(p):p=np.array(p);return (p-O)@A.T
def world(x,t):return O+x*R-t*F
def geo(lon,lat):return stage([(lon-86.106)*111320*math.cos(math.radians(55.387)),(lat-55.387)*111320])
def sample(a,b,step=.45):return np.linspace(a,b,max(2,int(math.ceil(abs(b-a)/step))+1))
def ss(a,b,v):u=float(np.clip((v-a)/(b-a),0,1));return u*u*(3-2*u)
def polygons(g):return [p for p in (list(g.geoms)if hasattr(g,'geoms')else[g])if p.geom_type=='Polygon']
def clean(g,minarea=.000004):
 if g.is_empty:return g
 try:g=set_precision(make_valid(g),.0001)
 except:g=make_valid(g.buffer(0))
 p=[v for v in polygons(g)if v.area>minarea];return unary_union(p).buffer(0)
def join(*g):return clean(unary_union([p for p in g if not p.is_empty]))
def rounded(g,r):return clean(g.buffer(r,quad_segs=18).buffer(-r,quad_segs=18))
def soft(g,r):return clean(g.buffer(-r,quad_segs=16).buffer(r,quad_segs=16))
def line(p,w,cap='flat'):return LineString(p).buffer(w,cap_style=cap,join_style='round',quad_segs=16)
def curve_points(points,r=3.0,step=.28):
 q=np.array(LineString(points).simplify(.11,preserve_topology=False).coords);out=[q[0]]
 for i in range(1,len(q)-1):
  a,b,c=q[i-1:i+2];u=a-b;v=c-b;d,e=np.linalg.norm(u),np.linalg.norm(v)
  if min(d,e)<.02:continue
  u/=d;v/=e
  if np.dot(u,v)<-.997:out.append(b);continue
  rr=min(r,d*.42,e*.42);p=b+u*rr;z=b+v*rr
  out.append(p)
  for t in sample(0,1,.075)[1:-1]:out.append((1-t)**2*p+2*t*(1-t)*b+t*t*z)
  out.append(z)
 out.append(q[-1]);return np.array(out)
def axis(id):return np.array([[p['x'],p['y']]for p in NR[id]['stage']])
def rib(points,width,r=2.8):
 p=curve_points(points,r);return line(p,width*.5)
def variable_rib(points,fn,r=3.0):
 p=curve_points(points,r);d=np.gradient(p,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-8);norm=np.column_stack([-d[:,1],d[:,0]]);width=np.array([fn(x,t)*.5 for x,t in p]);return clean(Polygon(np.vstack([p+norm*width[:,None],(p-norm*width[:,None])[::-1]])))

B={}
def face(n,m,pts,solid=False,roadbind=False):
 v,f=B.setdefault((n,m,solid,roadbind),[[],[]]);f.append(tuple(range(len(v),len(v)+len(pts))));v.extend([list(q)for q in pts])
def geom(n,m,g,h,solid=False,roadbind=False,step=0):
 g=clean(g)
 if g.is_empty:return
 if step:
  x0,t0,x1,t1=g.bounds;ts=sample(t0,t1,step)
  for a,b in zip(ts,ts[1:]):geom(n,m,g.intersection(box(x0-.1,a,x1+.1,b)),h,solid,roadbind)
  return
 for p in polygons(g):
  for tr in constrained_delaunay_triangles(p).geoms:
   pts=[tuple(float(u)for u in np.float32((x,-t,h(x,t)if callable(h)else h)))for x,t in list(tr.exterior.coords)[:-1]]
   a,b,c=np.array(pts);cross=np.cross(b-a,c-a)[2]
   if abs(cross)<1e-9:continue
   if cross<0:pts.reverse()
   face(n,m,pts,solid,roadbind)
def vertical(n,m,g,h0,h1,solid=False):
 for p in polygons(g):
  p=orient(p,sign=1.)
  for ring in [p.exterior,*p.interiors]:
   pp=list(ring.coords)
   for (x,t),(a,b) in zip(pp,pp[1:]):
    mid=Point((x+a)/2,(t+b)/2)
    if mid.distance(PRESERVE)<.018 or mid.distance(Hmask)<.025 or mid.distance(PORTALS)<.025:continue
    lo=lambda x,t:h0(x,t)if callable(h0)else h0;hi=lambda x,t:h1(x,t)if callable(h1)else h1
    pts=[(x,-t,lo(x,t)),(a,-b,lo(a,b)),(a,-b,hi(a,b)),(x,-t,hi(x,t))]
    face(n,m,pts,solid);face(n,m,pts[::-1],False)

def bx(n,m,x,t,z,w,l,h,angle=0,solid=False):
 c,s=math.cos(angle),math.sin(angle);y=-t
 vv=[(x+u*c-v*s,y+u*s+v*c,z+zz)for zz in(-h/2,h/2) for u,v in [(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,m,[vv[i]for i in f],solid)
def rod(n,m,a,b,r1,r2=None,facets=10,solid=False):
 a,b=np.array(a,float),np.array(b,float);r2=r1 if r2 is None else r2;d=b-a;ll=np.linalg.norm(d)
 if ll<.0001:return
 d/=ll;u=np.cross(d,(0,0,1)if abs(d[2])<.9 else(0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u)
 pa=[a+r1*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)];pb=[b+r2*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)]
 face(n,m,pa[::-1],solid);face(n,m,pb,solid)
 for j in range(facets):k=(j+1)%facets;face(n,m,[pa[j],pa[k],pb[k],pb[j]],solid)
def pt(x,t,z):return (x,-t,z)
def stroke(n,m,p,r,solid=False):
 for a,b in zip(p,p[1:]):rod(n,m,a,b,r,facets=8,solid=solid)
