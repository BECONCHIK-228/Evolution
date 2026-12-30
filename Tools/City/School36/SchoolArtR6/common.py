"""Utilities for game-art geometry revisions. Existing fictional art only."""
from pathlib import Path
import hashlib,struct,json,ctypes as C,sys,re,math
import numpy as np
from shapely import to_wkb,from_wkb
from shapely.geometry import Polygon,GeometryCollection,MultiPoint,Point,LineString,box
from shapely.ops import unary_union as union
D=Path(__file__).parent
R5=D.parent.parent/'SchoolRefineR5/package-final/payload/Game/Assets/Resources/Kemerovo'
LIVE=Path.home()/'Documents/GitHub/Evolution/Game/Assets/Resources/Kemerovo'
sha=lambda a:hashlib.sha256(a).hexdigest()
def parse(d):
 magic,ver,N=struct.unpack_from('<4sII',d);assert (magic,ver)==(b'RDS4',1);p=12;out=[]
 for i in range(N):
  st=p;ls=[]
  for k in range(3):ss=struct.unpack_from('<H',d,p)[0];p+=2;ls.append(d[p:p+ss].decode());p+=ss
  so,ro,nv,ni=struct.unpack_from('<BBII',d,p);p+=10;v=np.frombuffer(d,'<f4',5*nv,p).reshape(-1,5);p+=20*nv;ii=np.frombuffer(d,'<u4',ni,p).reshape(-1,3);p+=4*ni
  out.append(dict(name=ls[0],mat=ls[1],aux=ls[2],solid=so,road=ro,v=v,ii=ii,block=d[st:p]))
 assert p==len(d)and len({r['name']for r in out})==len(out)
 return out
def strp(s):b=s.encode();return struct.pack('<H',len(b))+b
def pack(name,mat,v,ii,solid=0,road=0,aux=''):
 v=np.asarray(v,dtype='<f4').reshape(-1,5);ii=np.asarray(ii,dtype='<u4').reshape(-1,3);assert np.isfinite(v).all() and len(ii) and ii.max()<len(v)
 return strp(name)+strp(mat)+strp(aux)+struct.pack('<BBII',solid,road,len(v),len(ii)*3)+v.tobytes()+ii.tobytes()
def encode(blocks):return struct.pack('<4sII',b'RDS4',1,len(blocks))+b''.join(blocks)
def comp(r,cell=(1,1)):
 p=r['v'][:,[0,2]].astype(float)+1024*np.array(cell)
 return [Polygon(p[k])for k in r['ii']if Polygon(p[k]).area>1e-8]
def geom(r,cell=(1,1)):return union(comp(r,cell))
def polys(g):return [g]if g.geom_type=='Polygon'and not g.is_empty else [v for a in getattr(g,'geoms',[])for v in polys(a)]
lib=C.CDLL(str(Path.home()/'Documents/GitHub/Evolution/work/yardlibs/shapely/.dylibs/libgeos_c.1.17.4.dylib'))
def cc(name,args,ret):
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn
ptr=C.c_void_p;size=C.c_size_t
ctx=cc('GEOS_init_r',[],ptr)();fr=cc('GEOSGeomFromWKB_buf_r',[ptr,C.c_char_p,size],ptr);geomtri=cc('GEOSConstrainedDelaunayTriangulation_r',[ptr,ptr],ptr);wkb=cc('GEOSGeomToWKB_buf_r',[ptr,ptr,C.POINTER(size)],ptr);freeG=cc('GEOSGeom_destroy_r',[ptr,ptr],None);freeB=cc('GEOSFree_r',[ptr,ptr],None)
def tri(p):
 b=to_wkb(p);h=fr(ctx,b,len(b));o=geomtri(ctx,h);assert o,('GEOS CDT failed',p.area)
 n=size();v=wkb(ctx,o,C.byref(n));gg=from_wkb(C.string_at(v,n.value));freeB(ctx,v);freeG(ctx,o);freeG(ctx,h);return list(gg.geoms)
def emit_top(name,mat,gg,y,cell=(1,1),uv=None):
 vv=[];ii=[];seen={};cov=[];off=1024*np.array(cell)
 if uv is None:uv=lambda x,z: (x,z) if mat=='KG238Paving' else (x/4,z/4)
 # Add each individual polygon independently, preserving holes.
 for g in polys(gg):
  if g.area<1e-7:continue
  for t in tri(g):
   a=np.asarray(t.exterior.coords[:3],dtype=float)-off;a=a.astype(np.float32).astype(float)
   det=float(np.linalg.det(np.stack([a[1]-a[0],a[2]-a[0]])))
   if abs(det)<.00000008:continue
   if det>0:a=a[::-1]
   ids=[]
   for x,z in a:
    u,w=uv(x+off[0],z+off[1]);v=(x,y,z,u,w)
    if v not in seen:seen[v]=len(vv);vv.append(v)
    ids.append(seen[v])
   ii.append(ids);cov.append(Polygon(a+off))
 if not ii:return None,GeometryCollection(),0
 return pack(name,mat,vv,ii),union(cov),len(ii)
def save(path,data):p=D/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return sha(data)
def jwrite(path,data): p=D/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2));return sha(p.read_bytes())
def load_resource(name):
 p=R5/name
 if not p.exists():p=LIVE/name
 return p,p.read_bytes()
