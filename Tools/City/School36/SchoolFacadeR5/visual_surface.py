"""Visual-only refinement of pre-existing invented game art, without real access detail."""
from pathlib import Path
import hashlib,struct,json,ctypes as C
import numpy as np
from shapely import to_wkb,from_wkb
from shapely.geometry import Polygon
from shapely.ops import unary_union as union
D=Path(__file__).parent
base=D.parent/'R4/package/replacement/School36Landscape_1_1.bytes'
raw=base.read_bytes();sha=lambda a:hashlib.sha256(a).hexdigest()
assert sha(raw)=='12f0dda4050d637df015c6627888fe8831da82342163151a82520cfec4d78649'
chosen=['Asphalt_4_12_Asphalt','Asphalt_4_13_Asphalt','Asphalt_5_12_Asphalt']
def parse(d):
 magic,ver,N=struct.unpack_from('<4sII',d);assert (magic,ver)==(b'RDS4',1);p=12;out=[]
 for i in range(N):
  st=p;ls=[]
  for k in range(3):ss=struct.unpack_from('<H',d,p)[0];p+=2;ls.append(d[p:p+ss].decode());p+=ss
  so,ro,nv,ni=struct.unpack_from('<BBII',d,p);p+=10;v=np.frombuffer(d,'<f4',5*nv,p).reshape(-1,5);p+=20*nv;ii=np.frombuffer(d,'<u4',ni,p).reshape(-1,3);p+=4*ni
  out.append(dict(name=ls[0],mat=ls[1],aux=ls[2],solid=so,road=ro,v=v,ii=ii,block=d[st:p]))
 assert p==len(d)and len({r['name']for r in out})==len(out)
 return out
old=parse(raw);selected=[r for r in old if r['name']in chosen];assert len(selected)==3
assert all(r['mat']=='Asphalt'and not r['solid']and not r['road']and np.allclose(r['v'][:,1],.071)for r in selected)
y=float(selected[0]['v'][0,1]);orig_tris=[Polygon(r['v'][ind][:,[0,2]].astype(float))for r in selected for ind in r['ii']]
orig=union(orig_tris);assert orig.is_valid
# Round the decorative central inlay only; the true outer extent is exactly the existing visual triangles.
shape=orig.buffer(.008,quad_segs=5).buffer(-.008,quad_segs=5)
center=shape.buffer(-1.35,quad_segs=6).buffer(.45,quad_segs=6).intersection(orig)
assert center.area>orig.area*.5 and center.area<orig.area*.85
edge=orig.difference(center)
# Existing general materials; use same metric UV rules as previous landscape. Contrasting edge is decorative paving, not a new route.
lib=C.CDLL(str(Path.home()/'Documents/GitHub/Evolution/work/yardlibs/shapely/.dylibs/libgeos_c.1.17.4.dylib'))
def cc(name,args,ret):
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn
ptr=C.c_void_p;size=C.c_size_t
ctx=cc('GEOS_init_r',[],ptr)();fr=cc('GEOSGeomFromWKB_buf_r',[ptr,C.c_char_p,size],ptr);geomtri=cc('GEOSConstrainedDelaunayTriangulation_r',[ptr,ptr],ptr);wkb=cc('GEOSGeomToWKB_buf_r',[ptr,ptr,C.POINTER(size)],ptr);freeG=cc('GEOSGeom_destroy_r',[ptr,ptr],None);freeB=cc('GEOSFree_r',[ptr,ptr],None)
def polys(g):return [g]if g.geom_type=='Polygon'and not g.is_empty else [v for a in getattr(g,'geoms',[])for v in polys(a)]
def tri(p):
 b=to_wkb(p);h=fr(ctx,b,len(b));o=geomtri(ctx,h)
 assert o,('GEOS CDT failed',p.area)
 n=size();v=wkb(ctx,o,C.byref(n));gg=from_wkb(C.string_at(v,n.value));freeB(ctx,v);freeG(ctx,o);freeG(ctx,h);return list(gg.geoms)
def string(s): b=s.encode();return struct.pack('<H',len(b))+b
def pack(name,mat,v,ii):return string(name)+string(mat)+string('')+struct.pack('<BBII',0,0,len(v),len(ii)*3)+np.array(v,'<f4').tobytes()+np.array(ii,'<u4').tobytes()
new=[];parts=[];coverage=[]
for name,mat,g in [('SGArtR5_Inlay','KG238Paving',center),('SGArtR5_Edge','CourtWalk',edge)]:
 vs=[];ii=[];seen={};tt=[];removed=0
 # Intersect against each original face to retain its exact footprint (including any tiny slivers). No physical/collision changes.
 for q in orig_tris:
  for p in polys(q.intersection(g)):
   if p.area<.00000008:removed+=p.area;continue
   for t in tri(p):
    a=np.asarray(t.exterior.coords[:3],dtype=np.float32)
    det=float(np.linalg.det(np.stack([a[1].astype(float)-a[0],a[2].astype(float)-a[0]])))
    if abs(det)<.00000008:removed+=t.area;continue
    if det>0:a=a[::-1]
    f=[]
    for x,z in a:
     x=float(x);z=float(z);WX=x+1024;WZ=z+1024;v=(x,y,z,WX if mat=='KG238Paving' else WX/4,WZ if mat=='KG238Paving' else WZ/4)
     if v not in seen:seen[v]=len(vs);vs.append(v)
     f.append(seen[v])
    ii.append(f);tt.append(Polygon(a.astype(float)))
 u=union(tt);coverage.append(u)
 assert u.is_valid and g.symmetric_difference(u).area<.02,(name,g.symmetric_difference(u).area)
 data=pack(name,mat,vs,ii);new.append(data);parts.append({'name':name,'mat':mat,'verts':len(vs),'trias':len(ii),'m2':u.area,'coverageErrorM2':g.symmetric_difference(u).area,'subprecisionM2':removed})
a,b=coverage;newu=a.union(b);error=orig.symmetric_difference(newu).area;overlap=a.intersection(b).area
assert error<.03 and overlap<.02,(error,overlap)
blocks=[r['block']for r in old if r['name']not in chosen];out=struct.pack('<4sII',b'RDS4',1,len(blocks)+len(new))+b''.join(blocks+new)
parsed=parse(out);keep=[r for r in parsed if not r['name'].startswith('SGArtR5_')];before=[r for r in old if r['name']not in chosen];assert [r['block']for r in keep]==[r['block']for r in before]
assert [r['block']for r in parsed if r['solid']]==[r['block']for r in old if r['solid']]
for r in parsed[-2:]:
 v=r['v'];t=v[r['ii'],:3].astype(float);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);assert np.isfinite(v).all()and (norm[:,1]>7.9e-8).all() and np.all(v[:,1]==np.float32(y)) and not r['solid']and not r['road'];assert v[:,[0,2]].min()>=0 and v[:,[0,2]].max()<=1024
orig_other=[]
for r in before:
 if r['solid']or r['road']or r['mat'] not in ['Asphalt','Grass','Soil','KG238Paving','CourtWalk','SchoolGardenCurb']:continue
 for ind in r['ii']:
  q=Polygon(r['v'][ind][:,[0,2]].astype(float));
  if q.is_valid and q.area>0:orig_other.append(q)
other=union(orig_other);oldov=other.intersection(orig).area;newov=other.intersection(newu).area
assert newov-oldov<.02,(oldov,newov)
main=D/'School36Landscape_1_1.bytes';main.write_bytes(out)
meta={'resource':main.name,'baseSHA256':sha(raw),'newSHA256':sha(out),'removedVisual':chosen,'newVisual':parts,'oldVisualTriangles':sum(len(r['ii'])for r in selected),'oldVisualAreaM2':orig.area,'newVisualAreaM2':newu.area,'coverageSymmetricDifferenceM2':error,'maxPairOverlapM2':overlap,'existingVisualOverlapBeforeM2':oldov,'existingVisualOverlapAfterM2':newov,'sameRemainingBlocks':len(keep),'samePhysicalBlocks':sum(1 for r in old if r['solid']),'unchangedBlocksDigestSHA256':sha(b''.join(blocks)),'numNewParts':len(parsed),'baseY':y,'sourceFile':str(base),'artOnly':True,'newAssets':[],'noRouteAccessAlteration':True,'noLiveChanges':True}
(D/'manifest.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))
