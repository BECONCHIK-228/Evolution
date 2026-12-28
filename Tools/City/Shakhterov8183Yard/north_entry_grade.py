"""Narrow north driveway grade matching the *actual* native 2026-12-28 expansion.
Only interior-road triangles close to the surveyed existing boundary are refined.
No changed plan alignment, curb, building, paint, source-road id or prior stage.
"""
from pathlib import Path
import numpy as np
import json, math
W=Path(__file__).resolve().parent
O=np.array([667.3954,1398.01343]);A=np.array([[.877472765,-.479626466],[-.479626466,-.877472765]])
def reference_edges(path=W/'runtime/8183-world-triangles.json'):
 d=json.load(open(path))['meshes'];ms=[m for m in d if m['mesh']=='Расширения въездов' and m.get('collision') and len(m['triangles'])==6 and '02 · В сторону центра' in m['path']]
 assert len(ms)==1,'native north expansion precondition'
 a=np.array([[v['x'],v['y'],v['z']]for v in ms[0]['triangles']]);pts=np.column_stack(((a[:,[0,2]]-O)@A.T,a[:,1]));edges={}
 for p in (pts[:3],pts[3:]):
  for v,w in zip(p,np.roll(p,-1,axis=0)):
   k=tuple(sorted([tuple(v.round(7)),tuple(w.round(7))]));edges.setdefault(k,[]).append((v,w))
 ex=[vs[0]for vs in edges.values()if len(vs)==1];assert len(ex)==4
 assert np.min(pts[:,0])<-17.3 and np.max(pts[:,0])>-11.8 and -.001<np.max(pts[:,2])-.1<.001
 return ex

def grade_fn(edges,x,t):
 p=np.array([x,t]);c=[]
 for a,b in edges:
  q=b[:2]-a[:2];u=np.clip(np.dot(p-a[:2],q)/np.dot(q,q),0,1);c.append((np.linalg.norm(p-a[:2]-q*u),a[2]+(b[2]-a[2])*u))
 d,h=min(c);s=max(0.,min(1.,1.-d/1.10));smooth=s*s*(3.-2.*s)
 return .075+(float(h)-.075)*smooth

def clip(poly,axis,coord,positive):
 if not poly:return []
 out=[];sign=1 if positive else -1
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=sign*(a[axis]-coord);db=sign*(b[axis]-coord)
  if da>=-1e-10:out.append(a)
  if (da>1e-10 and db<-1e-10)or(da<-1e-10 and db>1e-10):
   p=a+(b-a)*((coord-a[axis])/(b[axis]-a[axis]));p[axis]=coord;out.append(p)
 q=[]
 for p in out:
  if not q or np.linalg.norm(q[-1]-p)>1e-8:q.append(p)
 if len(q)>1 and np.linalg.norm(q[0]-q[-1])<1e-8:q.pop()
 return q

def intervals(lo,hi,low,high,step=.16):
 v=sorted(set([lo,hi]+[float(x)for x in np.linspace(low,high,int(math.ceil((high-low)/step))+1)if lo+1e-8<x<hi-1e-8]));return list(zip(v,v[1:]))

def apply_grade(D,edges=None):
 edges=reference_edges()if edges is None else edges
 N=D['groups'];g=next(q for q in N if q['name']=='interior_road'and q['material']=='Road');V=np.array(g['vertices']);vv=[];ff=[];old_count=0;new_count=0
 P=np.concatenate([np.array(e)for e in edges]);x0,t0=P[:,:2].min(axis=0)-1.21;x1,t1=P[:,:2].max(axis=0)+1.21
 # preserve original polygons for every unmodified face, remesh only the few near seam.
 for face in g['faces']:
  original=V[face]
  p=original[:,[0,1]].copy();p[:,1]*=-1;mn=p.min(axis=0);mx=p.max(axis=0)
  if mx[0]<x0 or mn[0]>x1 or mx[1]<t0 or mn[1]>t1:
   ff.append(list(range(len(vv),len(vv)+len(original))));vv+=original.tolist();continue
  old_count+=1
  # Grid cuts extend across whole original triangle; outside region only intersecting
  # triangles split. The boundary ends at grade 0, so no change in upstream surface.
  for xa,xb in intervals(mn[0],mx[0],x0,x1):
   q=clip(clip(list(p),0,xa,True),0,xb,False)
   if len(q)<3:continue
   for ta,tb in intervals(mn[1],mx[1],t0,t1):
    z=clip(clip(q,1,ta,True),1,tb,False)
    if len(z)<3:continue
    pts=[list(map(float,np.float32([a[0],-a[1],grade_fn(edges,*a)])))for a in z]
    for i in range(1,len(pts)-1):
     tri=[pts[0],pts[i],pts[i+1]];v=np.array(tri);nz=np.cross(v[1]-v[0],v[2]-v[0])[2]
     if abs(nz)<1e-10:continue
     if nz<0:tri.reverse()
     ff.append(list(range(len(vv),len(vv)+3)));vv+=tri;new_count+=1
 g['vertices']=vv;g['faces']=ff
 D['meta']['northDriveGrade']={'reference':'native Расширения въездов, 02 · В сторону центра, exact triangles','blendDistanceM':1.10,'oldHeightM':[.085,.1],'bounds':[float(x0),float(t0),float(x1),float(t1)],'originalFacesRefined':old_count,'newFaces':new_count}
 print('NORTH GRADE',D['meta']['northDriveGrade'])
 return D

if __name__=='__main__':
 p=W/'yard_geometry.json';q=json.load(open(p));assert 'northDriveGrade' not in q['meta'];apply_grade(q);p.write_text(json.dumps(q,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(q['meta'],indent=2,ensure_ascii=False))
