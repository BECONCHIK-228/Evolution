"""One-time rebuild of the two authored RDS4 tiles at Shakhterov 46A. No runtime deformation.
Run on the original packed Miners tiles (after build_miners_blender.py). Output preserves
the manual network, rails, switches, sockets, platforms, grade, sidewalks and outer curbs.
Pure Python 3; recomputes lateral demand from real asphalt and outermost baked rail surfaces.
"""
import argparse, bisect, hashlib, math, struct
from pathlib import Path
NAMES={'MinersSouthStage_00.bytes':'0da05b7a52691744a96166184c02167250d2ff129b832534a3e38ad173935776',
       'MinersSouthStage_01.bytes':'6282ecfe468caaa459e1a8e2d74272a306e52dc4d24a59764012dc027f8ec2f4'}
MOVABLE={'road_surface_Road','lane_dash_Paint','edge_paint_Paint','median_tiles_Pavers','median_tiles_Bed','median_foundation_Grass'}
K=.479626466/.877472765
# Local transverse warp preserves WORLD z exactly, hence the loaded-cell seam and both halves of any clipped face.
# Validated positive-side 9m road only. Same affine map on pavement, collision, bedding and stripes.
xs=[1.,4.8,8.2,13.8]
wx=[0.,1.,1.,0.]
s0=405.137;ds=2.;N=55
stations=[s0+i*ds for i in range(N+1)]
def ss(a,b,v):
 u=min(1.,max(0.,(v-a)/(b-a)));return u*u*(3-2*u)
def S(v):return -v[2]+K*v[0]
def blocks(data):
 magic,version,n=struct.unpack_from('<4sII',data)
 assert (magic,version)==(b'RDS4',1)
 p=12
 for _ in range(n):
  start=p;strings=[]
  for i in range(3):
   l,=struct.unpack_from('<H',data,p);p+=2
   strings.append(data[p:p+l].decode());p+=l
  solid,road,nv,ni=struct.unpack_from('<BBII',data,p);prefix=data[start:p+2];p+=10
  verts=list(struct.iter_unpack('<5f',data[p:p+20*nv]));p+=20*nv
  tris=list(struct.iter_unpack('<3I',data[p:p+4*ni]));p+=4*ni
  yield strings[0],prefix,verts,tris,data[start:p]
 assert p==len(data)
def scan(files):
 R=[-1e4]*(N+1);A=[1e4]*(N+1)
 for data in files.values():
  for name,_,vs,inds,_ in blocks(data):
   if name not in ('road_surface_Road','tram_rails_Rail'):continue
   for ids in inds:
    tri=[vs[k]for k in ids]; sx=[S(v) for v in tri]
    if min(v[0] for v in tri)<0 and name.startswith('road'):continue # west carriageway
    lo=max(0,bisect.bisect_left(stations,min(sx)));hi=min(N+1,bisect.bisect_left(stations,max(sx)))
    for i in range(lo,hi):
     t=stations[i];hits=[]
     for j,k in ((0,1),(1,2),(2,0)):
      if (sx[j]<=t<sx[k])or(sx[k]<=t<sx[j]):
       a=tri[j][0];b=tri[k][0];hits.append(a+(b-a)*((t-sx[j])/(sx[k]-sx[j])))
     if len(hits)!=2:continue
     if name=='tram_rails_Rail':R[i]=max(R[i],*hits)
     else:A[i]=min(A[i],*hits)
 assert all(0<a-r<3 for a,r in zip(A,R)),(min(A),min(R),max(A),max(R))
 return R,A
def demand(R,A):
 # RDS4 rail + kerb envelope; in the direct view keep a constant clearance and blend down
 # to the pre-existing parking constraint 0.26m without a sudden change in heading.
 out=[]
 c0=A[0]-R[0]; slope=((A[1]-R[1])-c0)/ds; blend=22.
 top=c0+slope*blend*.5
 for s,r,a in zip(stations,R,A):
  u=min(1.,(s-s0)/blend)
  clear=c0+slope*blend*(u-.5*u*u)+(0.260-top)*ss(440.,512.,s)
  d=(r+clear-a)*(1-ss(507.,stations[-1],s))
  out.append(d)
 assert max(abs(x)for x in out)<1.25
 return out
def split(poly,values):
 if min(values)>=-1e-8:return (),poly
 if max(values)<=1e-8:return poly,()
 lo=[];hi=[]
 for i,p in enumerate(poly):
  j=(i+1)%len(poly);q=poly[j];a,b=values[i],values[j]
  if a<=1e-8:lo.append(p)
  if a>=-1e-8:hi.append(p)
  if min(a,b)<-1e-8 and max(a,b)>1e-8:
   f=a/(a-b);v=tuple(u+(z-u)*f for u,z in zip(p,q));lo.append(v);hi.append(v)
 return lo,hi
def cut(pol,bounds,axis):
 for bound in bounds:
  lo,pol=split(pol,[axis(p)-bound for p in pol])
  if len(lo)>2:yield lo
  if len(pol)<3:return
 if len(pol)>2:yield pol
def orient(a,b,c):
 return (b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2])
def remesh(vs,inds,delta):
 ip={};points=[];faces=[]
 def vertex(v):
  data=struct.pack('<5f',*v)
  if data not in ip:ip[data]=len(points);points.append(data)
  return ip[data]
 def emit(poly,i=None,j=None,upper=False):
  out=[]
  for p in poly:
   if i is not None:
    s=S(p);u=min(1.,max(0.,(s-stations[i])/ds));v=min(1.,max(0.,(p[0]-xs[j])/(xs[j+1]-xs[j])))
    a,b,c,d=delta[i]*wx[j],delta[i+1]*wx[j],delta[i]*wx[j+1],delta[i+1]*wx[j+1]
    shift=(1-v)*a+(v-u)*c+u*d if upper else (1-u)*a+(u-v)*b+v*d
    p=(p[0]+shift,p[1],p[2]+K*shift,p[3],p[4])
   out.append(vertex(p))
  for k in range(1,len(out)-1):
   face=out[0],out[k],out[k+1]
   if len(set(face))<3:continue
   coords=[struct.unpack('<5f',points[x]) for x in face]
   if abs(orient(*coords))<1e-11:continue
   # Only these groups' upward horizontal triangles were filtered. A last-bit sliver
   # cannot provide a downward collision/normal after final float32 quantization.
   if orient(*coords)<0:face=(face[0],face[2],face[1])
   faces.append(struct.pack('<3I',*face))
 for ids in inds:
  tri=[vs[k] for k in ids]
  sx=[S(p) for p in tri]; xx=[p[0] for p in tri]
  if max(sx)<=stations[0] or min(sx)>=stations[-1] or max(xx)<=xs[0] or min(xx)>=xs[-1]:
   faces.append(struct.pack('<3I',*(vertex(p)for p in tri)));continue
  # Piecewise AFFINE triangulated map: different original tessellations end up watertight,
  # including long skinny triangles in paint. Interpolate the UVs and heights at every cut.
  for row in cut(tri,stations[bisect.bisect_right(stations,min(sx)):bisect.bisect_left(stations,max(sx))],S):
   i=bisect.bisect_right(stations,sum(S(v) for v in row)/len(row))-1
   if i<0 or i>=N:emit(row);continue
   XX=[v[0]for v in row]
   for q in cut(row,xs[bisect.bisect_right(xs,min(XX)):bisect.bisect_left(xs,max(XX))],lambda p:p[0]):
    j=bisect.bisect_right(xs,sum(p[0]for p in q)/len(q))-1
    if j<0 or j+1>=len(xs):emit(q);continue
    if wx[j]==wx[j+1] or abs(delta[i]-delta[i+1])<1e-10:emit(q,i,j);continue
    a,b=split(q,[(p[0]-xs[j])/(xs[j+1]-xs[j])-(S(p)-stations[i])/ds for p in q])
    if len(a)>2:emit(a,i,j)
    if len(b)>2:emit(b,i,j,True)
 return struct.pack('<II',len(points),len(faces)*3)+b''.join(points)+b''.join(faces)
def fit(src,dst):
 files={n:(src/n).read_bytes() for n in NAMES}
 for n,d in files.items():
  if hashlib.sha256(d).hexdigest()!=NAMES[n]:raise ValueError(n+': expected original stage after packing; do not apply on edited geometry')
 R,A=scan(files)
 field=demand(R,A)
 dst.mkdir(parents=True,exist_ok=True)
 for name,d in files.items():
  out=bytearray(d[:12]); seen=set()
  for n,p,v,inds,raw in blocks(d):
   if n in MOVABLE:
    out+=p+remesh(v,inds,field);seen.add(n)
   else:out+=raw
  assert seen==MOVABLE,seen
  (dst/name).write_bytes(out);print(name,len(out),hashlib.sha256(out).hexdigest())
 return field
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path)
 a=p.parse_args();fit(a.source,a.output)
