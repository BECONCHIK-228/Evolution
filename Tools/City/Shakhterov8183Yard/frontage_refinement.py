"""One coherent western frontage, replacing abutting R4/R7 strips at #83 and #81.
Original confirmed driveway/arterial geometry intact. Only two bounded rectangles
x[-27.6,-10.65], t[0,72] and [174,243.2196058] are remeshed.
"""
from pathlib import Path
import json,math,numpy as np
from shapely import constrained_delaunay_triangles,set_precision,wkt
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
from shapely.validation import make_valid
from shapely.geometry.polygon import orient
W=Path(__file__).parent
O=np.array([667.3954,1398.01343]);A=np.array([[.877472765,-.479626466],[-.479626466,-.877472765]])
TEND=243.2196058;XMIN=-27.6;XMAX=-10.65
ZONES=[(XMIN,0.,XMAX,72.),(XMIN,174.,XMAX,TEND)]
OLD={'west_curb_CurbRose','west_verge_Grass','west_walk_Walk'}
def polygons(g):return [p for p in (list(g.geoms) if hasattr(g,'geoms')else[g])if p.geom_type=='Polygon']
def clean(g):
 if g.is_empty:return g
 try:g=set_precision(make_valid(g),.00005)
 except:g=make_valid(g.buffer(0))
 return unary_union([p for p in polygons(g)if p.area>1e-8]).buffer(0)
def join(*g):return clean(unary_union([p for p in g if not p.is_empty]))
def ss(a,b,v):u=float(np.clip((v-a)/(b-a),0,1));return u*u*(3-2*u)
def stages(a):return (np.array(a)-O)@A.T

def native_polys():
 V=json.load(open(W/'runtime/8183-world-triangles.json'))['meshes'];native={};old=[]
 for m in V:
  if m['mesh'] not in OLD|{'road_west_Road'}or not m.get('collision') or 'Радуга — южная детализация'not in m['path']:continue
  a=np.array([[p['x'],p['y'],p['z']]for p in m['triangles']]);st=stages(a[:,[0,2]]);pol=[]
  for i in range(0,len(a),3):
   p=st[i:i+3];n=np.cross(a[i+1]-a[i],a[i+2]-a[i]);q=Polygon(p)
   if n[1]>1e-10 and q.area>1e-9:pol.append(q)
  native[m['mesh']]=clean(unary_union(pol))
 assert set(native)==OLD|{'road_west_Road'}
 return native

def clip(v,axis,c,positive):
 if not v:return []
 out=[];s=1 if positive else -1
 for a,b in zip(v,v[1:]+v[:1]):
  da=s*(a[axis]-c);db=s*(b[axis]-c)
  if da>=-1e-9:out.append(a)
  if da*db< -1e-16:
   q=a+(b-a)*((c-a[axis])/(b[axis]-a[axis]));q[axis]=c;out.append(q)
 p=[]
 for x in out:
  if not p or np.linalg.norm(x-p[-1])>1e-8:p.append(x)
 if len(p)>1 and np.linalg.norm(p[0]-p[-1])<1e-8:p.pop()
 return p

def exclude_rect(v,b):
 # 3D Sutherland-Hodgman: preserves exact original slopes and vertical curb faces
 # outside the rectangle instead of dropping full triangles.
 xmin,tmin,xmax,tmax=b;y0=-tmax;y1=-tmin
 a=np.array(v)
 if np.max(a[:,0])<xmin+1e-8 or np.min(a[:,0])>xmax-1e-8 or np.max(a[:,1])<y0+1e-8 or np.min(a[:,1])>y1-1e-8:return [v]
 out=[clip(v,0,xmin,False),clip(v,0,xmax,True)]
 mid=clip(clip(v,0,xmin,True),0,xmax,False)
 out+=[clip(mid,1,y0,False),clip(mid,1,y1,True)]
 return [p for p in out if len(p)>=3 and np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))>1e-10]

def replace_frontage(D):
 G={k:wkt.loads(v)for k,v in D['polys'].items()};N=native_polys();old=join(*[N[k]for k in OLD]);road=N['road_west_Road'];zone=join(*[box(*a)for a in ZONES]);
 # Old shoulder renderers can be hidden only because both original shoulder islands
 # lie completely inside these bounded work regions (precision rounding allowance).
 assert old.difference(zone.buffer(.0003)).area<.002,old.difference(zone).area
 # Remove only the two confirmed old shoulder zones. Subtract the entire
 # bounded strip, not a resampled shoulder contour: that would retain tiny
 # (0.05mm) legacy-polygon slivers and produce green/flickering seams.
 preserve=join(G['old_preserve'].difference(zone),road)
 H=G['house_mask'];ports=G['platform'];available=clean(zone.difference(H.buffer(.012,quad_segs=3)).difference(ports).difference(preserve))
 S=json.load(open(W/'exact/raw/house-six-exact.json'));H83=Polygon(stages(S['83']['world_rings'][0]));H81=Polygon(stages(S['81']['world_rings'][0]));
 def edge(g,t,side):
  t=float(np.clip(t,.00001,TEND-.00001)) if g is road else t
  p=g.intersection(LineString([(-90,t),(8,t)]))
  if p.is_empty:
   raise RuntimeError(f'No frontage edge {t}, {g.bounds}')
  return p.bounds[0 if side=='min'else 2]
 def roadedge(t):return edge(road,t,'min')
 def side83(t):return edge(H83,t,'max')+3.49
 def side81(t):return edge(H81,t,'max')+3.49
 def target83(t):r=roadedge(t)-2.38;return r+(side83(t)-r)*ss(45.,64.,t)
 def target81(t):r=roadedge(t)-2.38;return side81(t)+(r-side81(t))*ss(203.,225.,t)
 # Sample curves finely and include exact native road vertex stations, so no gaps
 # occur at the surveyed, slightly curved arterial edge.
 def stations(a,b,step=.16):
  v=list(np.linspace(a,b,int(math.ceil((b-a)/step))+1));
  for p in polygons(road):v+= [t for x,t in p.exterior.coords if a<t<b]
  return sorted(set(v))
 def lateral_poly(ts,x0,x1):return clean(Polygon([(x0(t),t)for t in ts]+[(x1(t),t)for t in ts[::-1]]))
 ts0=stations(0.,72.);ts1=stations(174.,TEND)
 walkplan=join(lateral_poly(ts0,lambda t:XMIN,target83),lateral_poly(ts1,lambda t:XMIN,target81))
 # Smooth closed grass ends: half-elliptical noses, no wedge/square or detached chord.
 # Northern island starts from existing road cross-section at t0. Southern island ends
 # exactly at the following stage, using same 2.2m grass section. End cap is tangent.
 def ghalf83(t):return 1.1*(1. if t<=46.0 else math.sqrt(max(0.,1.-((t-46.)/3.2)**2)))
 def ghalf81(t):return 1.1*(1. if t>=223.8 else math.sqrt(max(0.,1.-((223.8-t)/3.2)**2)))
 gn=stations(0.,49.2,.10);gs=stations(220.6,TEND,.10)
 grass=join(lateral_poly(gn,lambda t:roadedge(t)-1.28-ghalf83(t),lambda t:roadedge(t)-1.28+ghalf83(t)),lateral_poly(gs,lambda t:roadedge(t)-1.28-ghalf81(t),lambda t:roadedge(t)-1.28+ghalf81(t)))
 grass=clean(grass.intersection(available));
 # One rounded curb ring per turf island plus one continuously curved retail curb
 # where the pedestrian space meets parking asphalt. Connect, don't overlap.
 grasscurb=clean(grass.buffer(.18,quad_segs=16).difference(grass).intersection(available))
 # Preserve the exact historic cross-section at either end; inner ring grows
 # gradually over 2.5m from zero rather than an abrupt 18cm cap.
 north_seam=stations(0.,2.5,.1);south_seam=stations(TEND-2.5,TEND,.1)
 cutn=lateral_poly(north_seam,lambda t:XMIN,lambda t:roadedge(t)-2.38-.18*ss(0,2.5,t))
 cuts=lateral_poly(south_seam,lambda t:XMIN,lambda t:roadedge(t)-2.38-.18*(1-ss(TEND-2.5,TEND,t)))
 grasscurb=clean(grasscurb.difference(cutn).difference(cuts))
 walkcurb=join(lateral_poly(ts0,target83,lambda t:target83(t)+.175),lateral_poly(ts1,target81,lambda t:target81(t)+.175))
 walkcurb=clean(walkcurb.intersection(available).difference(grass).difference(grasscurb))
 # Along the fully grass-separated straight part this strip is turf/grasscurb; at the
 # rounded noses the two curb regions are unified. At outer joins match old cross-section.
 curb=join(grasscurb,walkcurb)
 walk=clean(walkplan.intersection(available).difference(grass).difference(curb))
 pave=clean(available.difference(grass).difference(curb).difference(walk))
 # At the two end stations, joins the existing other surface. Never create curb caps
 # across longitudinal road or footway boundaries. Physical surfaces partition the zone.
 merged=join(grass,curb,walk,pave)
 assert available.symmetric_difference(merged).area<.006,available.symmetric_difference(merged).area
 pairs=[(grass,curb),(grass,walk),(grass,pave),(curb,walk),(curb,pave),(walk,pave)]
 assert max(p.intersection(q).area for p,q in pairs)<.0025
 # Obtain exact longitudinal seam heights from the installed preimage. This
 # retains the earlier hand-authored frontage grades on the other side of
 # t=0 and t=243.2196. Use old mesh triangles in native stage projection,
 # not a guessed flat step. Each boundary segment gives height at exact x.
 edge_segments={0.:[],TEND:[]}
 def project_edge(ts,station,items):
  # tris coordinates x,t,h; return linear cross-section through actual top faces
  for tri in ts:
   if np.min(tri[:,1])>station or np.max(tri[:,1])<station:continue
   a,b,c=tri
   if abs(np.cross(b-a,c-a)[2])<1e-10:continue
   pp=[]
   for a,b in zip(tri,np.roll(tri,-1,axis=0)):
    if abs(b[1]-a[1])<1e-10:continue
    u=(station-a[1])/(b[1]-a[1])
    if -1e-7<=u<=1+1e-7:pp.append(a+u*(b-a))
   if len(pp)<2:continue
   a,b=sorted(pp,key=lambda v:v[0])[0],sorted(pp,key=lambda v:v[0])[-1]
   if b[0]-a[0]>1e-7:items.append((float(a[0]),float(b[0]),float(a[2]),float(b[2])))
 for g in D['groups']:
  if g['name'] not in ['asphalt_footways','commercial_paver_walk']:continue
  V=np.array(g['vertices']);P=V[:,[0,1,2]].copy();P[:,1]*=-1
  ts=np.array([P[f]for f in g['faces']if len(f)==3]);
  for t,a in edge_segments.items():project_edge(ts,t+(-.022 if t==0. else .022),a)
 native=json.load(open(W/'runtime/8183-world-triangles.json'))['meshes']
 for m in native:
  if m['mesh'] not in ['Тротуар','walkway_Walk']or not m.get('collision') or not('Шахтёров · Радуга — 230 м'in m['path']or 'Цимлянская — детальный перекрёсток' in m['path']):continue
  v=np.array([[p['x'],p['y'],p['z']]for p in m['triangles']]);p=np.column_stack([stages(v[:,[0,2]]),v[:,1]]);ts=p.reshape(-1,3,3)
  for t,a in edge_segments.items():project_edge(ts,t+(-.022 if t==0. else .022),a)
 assert all(edge_segments.values()),'native sidewalk socket missing'
 def endpoint_height(t,x):
  a=edge_segments[t];h=[]
  for x0,x1,y0,y1 in a:
   if x0-.0001<=x<=x1+.0001:h.append(y0+(y1-y0)*float(np.clip((x-x0)/(x1-x0),0,1)))
  if h:return max(h)
  v=min([(abs(x-x0),y0)for x0,x1,y0,y1 in a]+[(abs(x-x1),y1)for x0,x1,y0,y1 in a]);return v[1] if v[0]<.35 else .19
 # Preserve *all* old data outside this site repair; exactly clip 3D existing groups.
 groups=D['groups'];target={'west_parking_apron_reconstruction','interior_road','rounded_curb','curb_faces','asphalt_footways','commercial_paver_walk','observed_gravel_paths','planted_verges'};parts={}
 for g in groups:
  if g['name'] not in target:continue
  p=np.array(g['vertices']);vv=[];ff=[];removed=0
  for f in g['faces']:
   v=[q.copy()for q in p[f]];pieces=[v]
   for z in ZONES:pieces=[q for v0 in pieces for q in exclude_rect(v0,z)]
   if not pieces:removed+=1
   for q in pieces:
    ff.append(list(range(len(vv),len(vv)+len(q))));vv+=[a.tolist()for a in q]
  g['vertices']=vv;g['faces']=ff;parts[(g['name'],g['material'],g['solid'])]=g
 def face(n,m,solid,pts):
  g=parts[(n,m,solid)];v,f=g['vertices'],g['faces'];f.append(list(range(len(v),len(v)+len(pts))));v.extend([list(q)for q in pts])
 # All exact porch/ramp toes retained, with height interpolated over the whole edge.
 em=json.load(open(W/'entrances.json'));land=[]
 for e in em:
  xy=stages(e['toe']);u=A@np.array(e['outward'],float);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);p=LineString([xy-v*(float(e['width'])/2+.065),xy+v*(float(e['width'])/2+.065)]);land.append((p,float(e['height']),p.bounds))
 def wh(x,t):
  p=Point(x,t);base=.19;nearest=10.;height=.075
  # Exact seam matches at t0 and t243.2196, grade to existing .17 at
  # t72, and a flush, accessible beginning at the verified parking mouth t174.
  if t<=72.00002:base=.17+.02*ss(0,2.,72-t)
  elif t>=174-.00002:base=.075+.115*ss(0,2.4,t-174)
  if t<=2.4:base=endpoint_height(0.,x)+(.19-endpoint_height(0.,x))*ss(0,2.4,t)
  if t>=TEND-2.4:base=endpoint_height(TEND,x)+(.19-endpoint_height(TEND,x))*ss(0,2.4,TEND-t)
  for q,h,(x0,t0,x1,t1) in land:
   if x<x0-1.6 or x>x1+1.6 or t<t0-1.6 or t>t1+1.6:continue
   d=p.distance(q)
   if d<nearest:nearest=d;height=h
  return base+(height-base)*(1-ss(.15,1.6,nearest))if nearest<1.6 else base
 def geom(n,m,g,h,step=.8,grid=False):
  def emit(p):
   for tr in constrained_delaunay_triangles(p).geoms:
    pts=[list(map(float,np.float32((x,-t,h(x,t)if callable(h)else h))))for x,t in list(tr.exterior.coords)[:-1]]
    a,b,c=np.array(pts);z=np.cross(b-a,c-a)[2]
    if abs(z)<1e-10:continue
    if z<0:pts.reverse()
    face(n,m,True,pts)
  for p in polygons(g):
   x0,t0,x1,t1=p.bounds;ts=np.linspace(t0,t1,max(2,int(math.ceil((t1-t0)/step))+1))
   for a,b in zip(ts,ts[1:]):
    q=p.intersection(box(x0-.01,a,x1+.01,b))
    if grid:
     xs=np.linspace(x0,x1,max(2,int(math.ceil((x1-x0)/step))+1))
     for c,d in zip(xs,xs[1:]):
      for v in polygons(q.intersection(box(c,a-.01,d,b+.01))):emit(v)
    else:
     for v in polygons(q):emit(v)
 geom('west_parking_apron_reconstruction','Road',pave,.075,1.0)
 # Subdivide the short sockets more finely so an existing transverse height
 # break is not interpolated across wide triangles into the new path.
 fine=join(box(XMIN,0.,XMAX,.65),box(XMIN,TEND-.65,XMAX,TEND))
 geom('asphalt_footways','Walk',walk.difference(fine),wh,.38,True)
 geom('asphalt_footways','Walk',walk.intersection(fine),wh,.064,True)
 def curb_height(x,t):
  if t<=2.4:return .23+(.19-.23)*ss(0,2.4,t)
  if t>=TEND-2.4:return .209+.0+(.19-.209)*ss(0,2.4,TEND-t)
  if t<=72.00002:return .185+.005*ss(0,2.,72-t)
  if t>=174-.00002:return .075+.115*ss(0,2.4,t-174)
  return .19
 geom('rounded_curb','CurbRose',curb,curb_height,.38)
 geom('planted_verges','Grass',grass,lambda x,t:.19+(.17-.19)*ss(0,2.4,t)if t<2.4 else .17,.38)
 # Curb vertical faces (both sides only for rendering), no caps across four joins;
 # native road y=.075 and grass/footway y=.17/.19.
 for p in polygons(curb):
  for ring in [orient(p,sign=1).exterior,*orient(p,sign=1).interiors]:
   rr=list(ring.coords)
   for (x,t),(a,b)in zip(rr,rr[1:]):
    mid=Point((x+a)/2,(t+b)/2)
    if any(abs(mid.y-z)<.00015 for z in [0.,72.,174.,TEND])or mid.distance(H)<.017 or mid.distance(ports)<.015:continue
    # road-facing curb wall should physically connect to old/new asphalt, including
    # actual arterial edge; no gap; grass face covered to height .17 naturally.
    v=[(x,-t,.075),(a,-b,.075),(a,-b,curb_height(a,b)),(x,-t,curb_height(x,t))]
    face('curb_faces','CurbRose',True,v);face('curb_faces','CurbRose',False,v[::-1])
 # Source geometry and material partitions; 81Б arcade untouched outside zones.
 for k in ['road','walk','pavers','curb','grass','dirt']:G[k]=clean(G[k].difference(zone))
 for k,p in [('road',pave),('walk',walk),('curb',curb),('grass',grass)]:G[k]=join(G[k],p)
 G['old_preserve']=preserve
 D['polys']={k:p.wkt for k,p in G.items()};M=D['meta'];M['replaceLegacy']=sorted(set(M['replaceLegacy'])|OLD);M['frontageRefinement']={'zones':ZONES,'northernWalkEnd':72.0,'southernWalkStart':174.0,'northSidewalkTransition':[45.,64.],'southSidewalkTransition':[203.,225.],'grassEnds':[49.2,220.6],'legacyShoulderMeshes':sorted(OLD),'partitionAreaM2':available.area,'maxOverlapM2':max(p.intersection(q).area for p,q in pairs)}
 M['area']={k:round(p.area,3)for k,p in G.items()}
 return D

if __name__=='__main__':
 p=W/'yard_geometry.json';d=json.load(open(p));assert 'frontageRefinement' not in d['meta'];replace_frontage(d);p.write_text(json.dumps(d,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(d['meta'],indent=2,ensure_ascii=False));print('FRONTAGE',d['meta']['frontageRefinement'])
