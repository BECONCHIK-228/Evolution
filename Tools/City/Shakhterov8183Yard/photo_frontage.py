"""Photo-calibrated frontage 83/81Б/81, only the commercial edge of the earlier
approved site. Rebuild mutually exclusive material/curb/parking meshes. Native
arterial, rails, exact house models, yards and unrelated user data are unchanged.
"""
from pathlib import Path
import json,math,numpy as np
from scipy.interpolate import PchipInterpolator
from shapely import constrained_delaunay_triangles,wkt
from shapely.geometry import Polygon, Point,LineString,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from frontage_refinement import clean,join,polygons,ss
W=Path(__file__).parent
REF=json.load(open(W/'photo_reference.json'));O=np.array(REF['frame']['originWorldXZ']);A=np.array([REF['frame']['right'],-np.array(REF['frame']['forward'])]);END=263.0;XMAX=-10.64
SO=REF['northSocket'];NROAD=np.array(SO['road']);NWALK=np.array(SO['walkInner']);NCURB=np.array(SO['curbInner']);NGRASS=np.array(SO['grassInner']);slope=(NWALK[1]-NROAD[1])/(NWALK[0]-NROAD[0]);
def tstart(x):return NROAD[1]+slope*(x-NROAD[0])
def stage(p):return (np.array(p)-O)@A.T
def geo(lon,lat):return stage([(lon-86.106)*111320*math.cos(math.radians(55.387)),(lat-55.387)*111320])
def polycoords(p):return np.array([geo(*q)for q in p],float)
def interpline(p,step=.10):
 p=np.array(p,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];m=np.r_[True,np.diff(d)>1e-6];d,p=d[m],p[m];u=np.linspace(0,d[-1],max(3,int(math.ceil(d[-1]/step))+1));return np.column_stack([PchipInterpolator(d,p[:,i])(u)for i in [0,1]])
def lateral(p,x0,x1):return clean(Polygon([(x0(t),t)for t in p]+[(x1(t),t)for t in p[::-1]]))
def sample(a,b,s=.16):return list(np.linspace(a,b,max(2,int(math.ceil((b-a)/s))+1)))
def safe_surface(g):return clean(g)
# Preserve both sides of actual native highway. Extract precisely the top polygons
# of non-suppressed native street meshes (including the old northern 230m stretch).
HIDDEN={'west_parking_apron_Road','west_shop_walk_Pavers','west_curb_CurbRose','west_verge_Grass','west_walk_Walk','shop_pavement_tiles_Bed','shop_pavement_tiles_Pavers','shop_podium_CurbRose','shop_podium_Pavers','shop_railings_Steel','shop_ramp_Pavers','shop_steps_Pavers'}
def native_preserve(zone):
 V=json.load(open(W/'runtime/8183-world-triangles.json'))['meshes'];keep=[];roads=[]
 for m in V:
  path=m['path'];name=m['mesh']
  if not m.get('collision')or name in HIDDEN or m['material']not in ['Road','Sidewalk','Grass']:continue
  if not('Радуга — южная детализация' in path or 'Шахтёров · Радуга — 230 м'in path or 'Цимлянская — детальный перекрёсток' in path):continue
  # In the last 19m only inbound old shoulder strips are cut by exact source hook.
  oldNorthShoulder='Шахтёров · Радуга — 230 м'in path and '02 · В сторону центра' in path and name in ['Тротуар','Газон','Бордюр']
  if 'Цимлянская — детальный перекрёсток' in path and name in ['walkway_Walk','outer_verge_Grass','corner_curb_CurbRose']:continue
  a=np.array([[p['x'],p['y'],p['z']]for p in m['triangles']]);st=stage(a[:,[0,2]]);pol=[]
  for i in range(0,len(a),3):
   p=st[i:i+3];n=np.cross(a[i+1]-a[i],a[i+2]-a[i]);q=Polygon(p)
   if n[1]>1e-10 and q.area>1e-9 and q.intersects(zone):pol.append(q.intersection(zone))
  if pol:
   g=clean(unary_union(pol))
   if oldNorthShoulder:
    # Source station 27.5 is the verified north driveway opening; keep all old
    # shoulder after the gap s36.5, especially the previous crosswalk.
    oldOutside=Polygon([(-250,-500),(100,-500),(100,tstart(100)),(-250,tstart(-250))]);g=clean(g.intersection(oldOutside))
   keep.append(g)
   if name in ['Асфальт · две полосы','road_west_Road','road_surface_Road']:roads.append(g)
 return join(*keep),join(*roads)
# Exact 3D clipping outside convex polygons. Each removed part is a disjoint
# half-plane piece; unaffected source triangles and material ownership remain.
def clip_half(v,a,b,inside):
 if not v:return []
 sign=1 if inside else -1;A0=np.array(a);B0=np.array(b);d=B0-A0
 def sd(p):return sign*(d[0]*(p[1]-A0[1])-d[1]*(p[0]-A0[0]))
 out=[]
 for p,q in zip(v,v[1:]+v[:1]):
  sp,sq=sd(p),sd(q)
  if sp>=-1e-9:out.append(p)
  if sp*sq< -1e-16:out.append(p+(q-p)*(sp/(sp-sq)))
 res=[]
 for p in out:
  if not res or np.linalg.norm(p-res[-1])>1e-8:res.append(p)
 if len(res)>1 and np.linalg.norm(res[0]-res[-1])<1e-8:res.pop()
 return res

def exclude(v,Z):
 # Z CCW in Blender x,-t. Skip disjoint bounding boxes.
 bb=np.array(v);a=np.array(Z);lo=a.min(axis=0);hi=a.max(axis=0)
 if np.any(bb[:,:2].max(axis=0)<lo+1e-9)or np.any(bb[:,:2].min(axis=0)>hi-1e-9):return[v]
 out=[];inside=v
 for p,q in zip(Z,Z[1:]+Z[:1]):
  if not inside:break
  outside=clip_half(inside,p,q,False);inside=clip_half(inside,p,q,True)
  if len(outside)>=3 and np.linalg.norm(np.cross(outside[1]-outside[0],outside[2]-outside[0]))>1e-10:out.append(outside)
 return out

def apply_photo(D):
 G={k:wkt.loads(p)for k,p in D['polys'].items()};H=G['house_mask'];ports=G['platform'];comfortSite=json.load(open(W/'comfort-site.json'));H=join(H,*[Polygon(v['stage'])for v in comfortSite['retailFootprint']]);ports=join(ports,*[Polygon(v['stage'])for key in ['upperRedPlatform','stairToePolygons','rampPolygons']for v in comfortSite[key]]);G['house_mask']=H;G['platform']=ports;data=json.load(open(W/'exact/raw/house-six-exact.json'));H83=Polygon(stage(data['83']['world_rings'][0]));HB=Polygon(stage(data['81Б']['world_rings'][0]));H81=Polygon(stage(data['81']['world_rings'][0]))
 # All work is East of the housing footprint/within the existing forecourt.
 Z83=box(-28.2,-8.8,XMAX,82.);ZK=box(-44.,-31.0,XMAX,-8.8);ZG=box(-90.,-23.2,-44.,-10.0);ZW=box(-43.,-36.6,-14.,-31.0);ZB=box(-50.25,82.,XMAX,169.8);Z81a=box(-29.,169.8,XMAX,256.63);Z81b=Polygon([(-29.,256.63),(XMAX,256.63),(XMAX,257.2),(-23.89,257.2)]);Z81c=Polygon([(-23.89,257.2),(XMAX,257.2),(XMAX,END),(-16.395,END)]);Z81=join(Z81a,Z81b,Z81c);Z=[Z83,ZK,ZG,ZW,ZB,Z81a,Z81b,Z81c];zone=join(*Z);prev=join(*[G[k]for k in ['road','walk','pavers','curb','grass','dirt']]);preserve_zone,arterial=native_preserve(zone);preserve=join(G['old_preserve'].difference(zone),preserve_zone)
 # Fit smooth photographic curb lines to satellite anchors, no jagged per-point noise.
 P83=polycoords(REF['geoObserved83Outer']);P83S=polycoords(REF['geoObserved83South']);
 # slight true offset near the WB seam; ignore minor isolated pixel jitter.
 # New south kiosk apron is a confirmed pedestrian platform, not the old
 # approximate parking road. At its north edge the measured curved curb separates
 # the adjacent drive. The six kiosks themselves are independent assets.
 apronPts=polycoords(REF['northKioskApronGeo']);lower=polycoords(REF['northKioskApronLowerGeo']);
 o83=apronPts.tolist()+[[-14.,.25],[-13.92,17.1],[-13.92,32.0],[-14.36,45.8],[-14.35,54.9]]+REF['83SouthStage']
 path83=interpline(o83)
 # Main facade front bounded by actual kiosk apron at north and radius at south.
 idx=int(np.argmin(np.linalg.norm(path83-apronPts[-1],axis=1)));path83front=path83[idx:]
 inner83=[[-27.8,path83[-1,1]+.05],[-28.2,78.8],[-28.2,74.9],[-28.2,-8.8],[-22.97,-11.47]]
 plan83=clean(Polygon(path83front.tolist()+inner83));apron=clean(Polygon(apronPts.tolist()+lower.tolist()));plan83=join(plan83,apron)
 # Confirmed two lawns, silver fence runs and narrow transverse footway. Preserve
 # the older garden west of x−90, remove only the demonstrably too-long east end.
 grassLong=clean(Polygon([(-90.,-22.44),(-57.91,-22.53),(-56.93,-22.50),(-56.47,-15.30),(-90.,-15.15)]));grassSmall=clean(Polygon(polycoords(REF['northGardenSmallGeo'])));gardenGrass=join(grassLong,grassSmall)
 gardenWalk=clean(ZG.difference(gardenGrass).difference(H).difference(ports))
 # The measured curb extends from the apron into the 83 facade only, not across
 # the driveway. Reclaim at most 1–2m of the unpaved north edge of the service road
 # to maintain the user's confirmed ~6m clear access; source metadata preserved.
 widening=clean(Polygon([(-43.,-36.6),(-25.,-36.6),(-20.,-36.25),(-17.2,-35.0),(-14.,-33.5),(-14.,-31.0),(-19.3,-30.13),(-23.18,-30.59),(-35.19,-30.11),(-43.,-30.5)]))
 # Actual Comfort broad pedestrian forecourt, separately raised red podium retained.
 PB=polycoords(REF['geoObservedComfortOuter']);PBS=polycoords(REF['geoObservedComfortSouth']);
 oB=REF.get('ComfortStage',[[ -42.1,88.8],[-29.0,88.6],[-24.0,88.8],[-21.5,89.3],[-20.2,91.0],[-19.85,103.0],[-19.55,120.0],[-19.05,139.0],[-18.9,147.4],[-19.05,157.5]]+PBS.tolist()+[[-31.2,165.2],[-43.1,163.6]])
 pathB=interpline(oB);planB=clean(Polygon(pathB.tolist()+[[-35.6,164.45],[-35.6,84.5]]))
 # Opposite north corner of #81; independent visual contour, gradual southern
 # reconnection to the already confirmed junction transition. No artificial asphalt
 # parking inside pedestrian forecourt.
 o81=REF.get('81Stage',[[-26.8,173.55],[-21.3,172.95],[-17.9,173.1],[-15.8,174.8],[-14.85,178.0],[-14.9,186.0],[-15.5,203.0],[-15.4,222.0],[-14.4,236.0],[-14.38,END]])
 path81=interpline(o81);plan81=clean(Polygon(path81.tolist()+[[-16.395,END],[-23.89,257.2],[-29.,256.63],[-29.,171.1]]))
 # Curb path along two measured rounded islands; include the existing exact
 # north socket grass taper and south grass socket only if actual seam requires.
 def roadedge(t):
  from shapely.geometry import LineString
  p=arterial.intersection(LineString([(-50,t),(8,t)]))
  if p.is_empty:return -11.62
  return p.bounds[0]
 # Beginning of photographed 83 leaves the old north turf behind, with a tiny real
 # transition beyond the confirmed facade: match original .19 grass cross-section.
 tN=-30.6;gg=gardenGrass
 # Replace narrow inherited lawn right where real photos prove concrete; at the
 # original R5 boundary reconnect its confirmed 2.2m grass only in the last metres.
 if REF.get('southGrassRejoin',True):
  a=REF.get('southGrassStart',237.0);ts=sample(a,END,.08)
  gs=lateral(ts,lambda t:roadedge(t)-.18-2.2*ss(a,END,t),lambda t:roadedge(t)-.18)
 else:gs=Polygon()
 support=join(plan83,planB,plan81,gg,gs,gardenWalk,widening)
 # Include the observed contiguous parking band beside the real outer curb, but not
 # arbitrary grass elsewhere. Only add the lane within the existing street frontage.
 supp0=join(Z83,apron.buffer(.25).intersection(ZK),widening)
 support=join(support,supp0,ZB,Z81)
 available=clean(join(prev.intersection(zone),support.intersection(zone)).difference(H.buffer(.012,quad_segs=3)).difference(ports).difference(preserve))
 # Existing low podium & modeled ramps are distinct. All front materials partition
 # the same plan, thus cannot overlay old asphalt or make surface slivers.
 plaza=clean(join(plan83,planB,plan81,gardenWalk).intersection(available));grass=clean(join(gg,gs).intersection(available).difference(plaza))
 # Stone curb on the outermost 0.19m of the walk (inward of the photographic
 # road-facing boundary). Do not cut through access ramps or leave a raised cap.
 pathlines=[LineString(path83),LineString(pathB),LineString(path81)];pathall=join(*[l.buffer(.001)for l in pathlines]);
 curbplan=join(*[l.buffer(.192,cap_style='flat',join_style='round')for l in pathlines])
 curb=clean(plaza.intersection(curbplan))
 # Short original grass sockets: low curb outer ring, no double cap at source join.
 grasscurb=clean(grass.buffer(.18,quad_segs=14).difference(grass).intersection(available).difference(plaza))
 curb=join(curb,grasscurb)
 # Curbs stop at the exact source cross-section, no cross-walk endcap.
 foot=clean(plaza.difference(curb).difference(grass));
 # Object toe grades remain at surveyed height. Material boundaries are purely
 # visual, continuous and intentionally slightly angled like the photos.
 def colourline(t0,tilt):
  return clean(Polygon([(-30,-30),(0,-30),(0,t0+tilt*(0+21.8)),(-30,t0+tilt*(-30+21.8))]))
 north=colourline(REF['estimated83ColorBreaks'][0],0.0);red_end=colourline(25.3,.10);tan_end=colourline(58.2,.16)
 p83=clean(foot.intersection(plan83));rose=clean(p83.intersection(red_end).difference(north));tan=clean(p83.intersection(tan_end).difference(red_end));comfort=clean(foot.intersection(planB).difference(rose).difference(tan));walk=clean(foot.difference(rose).difference(tan).difference(comfort));pave=clean(available.difference(grass).difference(curb).difference(foot))
 parts_plan=[grass,curb,rose,tan,comfort,walk,pave];combined=join(*parts_plan);assert available.symmetric_difference(combined).area<.008
 assert max(parts_plan[i].intersection(parts_plan[j]).area for i in range(len(parts_plan))for j in range(i))<.003
 # Exact old parking connections remain open; the source axes are preserved, and
 # new paved drive space is continuous through every throat, not painted over.
 print('areas photo',dict(zip(['grass','curb','rose','tan','comfort','walk','road'],[round(q.area,2)for q in parts_plan])),flush=True)
 # Preserve old mesh geometry outside bounded repair (all interior assets unchanged).
 groups=D['groups'];target={'west_parking_apron_reconstruction','interior_road','rounded_curb','curb_faces','asphalt_footways','commercial_paver_walk','observed_gravel_paths','planted_verges'};parts={}
 Zclip=[[(x,-t)for x,t in list(orient(p,sign=-1.).exterior.coords)[:-1]]for p in Z]
 for g in groups:
  if g['name'] not in target:continue
  p=np.array(g['vertices']);vv=[];ff=[]
  for f in g['faces']:
   v=[q.copy()for q in p[f]];pieces=[v]
   for z in Zclip:pieces=[q for v0 in pieces for q in exclude(v0,z)]
   for q in pieces:
    ff.append(list(range(len(vv),len(vv)+len(q))));vv+=[a.tolist()for a in q]
  g['vertices']=vv;g['faces']=ff;parts[(g['name'],g['material'],g['solid'])]=g
 def face(n,m,solid,pts,roadbind=False):
  key=(n,m,solid)
  if key not in parts:
   g={'name':n,'material':m,'solid':solid,'road':roadbind,'vertices':[],'faces':[]};parts[key]=g;groups.append(g)
  g=parts[key];v,f=g['vertices'],g['faces'];f.append(list(range(len(v),len(v)+len(pts))));v.extend([list(q)for q in pts])
 # Remove old wrongly positioned star groups only. No existing street lamps touched.
 for g in list(groups):
  if g['name'] in ['81b_radial_metal_sculpture','north_83_gray_diamond_fence','north_83_green_bowls']:groups.remove(g)
 land=[]
 E0=json.load(open(W/'entrances.json'));E=[e for e in E0 if not(e['address']=='81Б' and e['kind'].startswith('commercial'))]
 for e in comfortSite['entrances']:
  a=np.array(e['toeWorld'])[[0,2]];b=np.array(e['thresholdWorld'])[[0,2]];u=a-b;u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);w=float(e['width'])/2
  E.append({'address':'81Б','kind':e['kind'],'frame':'world','toe':a.tolist(),'outward':u.tolist(),'width':e['width'],'height':e['toeWorld'][1],'footprint':[(a-v*w).tolist(),(a+v*w).tolist(),(b+v*w).tolist(),(b-v*w).tolist()]})
 (W/'photo_entrances.json').write_text(json.dumps(E,indent=2,ensure_ascii=False))
 for e in E:
  xy=stage(e['toe']);u=A@np.array(e['outward'],float);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);p=LineString([xy-v*(float(e['width'])/2+.065),xy+v*(float(e['width'])/2+.065)]);land.append((p,float(e['height']),p.bounds))
 # Retain exact neighboring existing south socket by sampling prior geometry
 # just beyond the cut. User-approved source model stair/panduses stay untouched.
 # Physical grade of all three material zones is continuous; no slabs stacked.
 original_top=[]
 for g in groups:
  if g['name'] not in ['asphalt_footways','commercial_paver_walk']:continue
  v=np.array(g['vertices']);ts=[]
  for f in g['faces']:
   if len(f)<3:continue
   for j in range(1,len(f)-1):
    p=v[[f[0],f[j],f[j+1]]];t=-p[:,1];
    if np.min(t)<=END+.025<=np.max(t):ts.append(p)
  for q in ts:
   p=q.copy();p[:,1]*=-1;station=END+.025;pp=[]
   for a,b in zip(p,np.roll(p,-1,axis=0)):
    if abs(b[1]-a[1])<1e-10:continue
    u=(station-a[1])/(b[1]-a[1]);
    if -1e-7<=u<=1+1e-7:pp.append(a+u*(b-a))
   if len(pp)>=2:
    a,b=sorted(pp,key=lambda v:v[0])[0],sorted(pp,key=lambda v:v[0])[-1]
    if b[0]-a[0]>1e-7:original_top.append((a,b))
 def southheight(x):
  vals=[a[2]+(b[2]-a[2])*((x-a[0])/(b[0]-a[0]))for a,b in original_top if a[0]<=x<=b[0]];return max(vals)if vals else .19
 def wh(x,t):
  d0=t-tstart(x);base=.19;near=Point(x,t);dmin=3.;target=.075
  if t>END-2.4:base=.19
  for q,h,(x0,t0,x1,t1) in land:
   if x<x0-2.0 or x>x1+2.0 or t<t0-2.0 or t>t1+2.0:continue
   d=near.distance(q)
   if d<dmin:dmin=d;target=h
  return target+(base-target)*ss(.15,1.8,dmin)if dmin<1.8 else base
 def ch(x,t):
  a=t-tstart(x);y=.19
  if a<2.4 and x>NGRASS[0]+.1:y=.19
  if t>END-2.4:y=.21+(.19-.21)*ss(0,2.4,END-t)
  return y
 def geom(n,m,g,h,step=.8,grid=False,roadbind=False):
  def emit(p):
   for tr in constrained_delaunay_triangles(p).geoms:
    pts=[list(map(float,np.float32((x,-t,h(x,t)if callable(h)else h))))for x,t in list(tr.exterior.coords)[:-1]];a,b,c=np.array(pts);z=np.cross(b-a,c-a)[2]
    if abs(z)<1e-10:continue
    if z<0:pts.reverse()
    face(n,m,True,pts,roadbind)
  for p in polygons(g):
   if p.is_empty or p.area<1e-10:continue
   x0,t0,x1,t1=p.bounds;ts=np.linspace(t0,t1,max(2,int(math.ceil((t1-t0)/step))+1))
   for a,b in zip(ts,ts[1:]):
    q=p.intersection(box(x0-.01,a,x1+.01,b))
    if grid:
     xs=np.linspace(x0,x1,max(2,int(math.ceil((x1-x0)/step))+1))
     for c,d in zip(xs,xs[1:]):
      for v in polygons(q.intersection(box(c,a-.01,d,b+.01))):emit(v)
    else:
     for v in polygons(q):emit(v)
 # Grid only around exact toe grades; broad flat paver area can use large triangles.
 zland=join(*[q.buffer(1.84,quad_segs=5)for q,_,_ in land],box(-50.3,tN-.02,XMAX,tN+2.5),box(-50.3,END-2.5,XMAX,END))
 def footgeom(n,m,p):
  geom(n,m,p.difference(zland),.19,.8)
  local=clean(p.intersection(zland));fine=join(box(-50.3,tN-.02,XMAX,tN+.72),box(-50.3,END-.72,XMAX,END))
  geom(n,m,local.difference(fine),wh,.26,True);geom(n,m,local.intersection(fine),wh,.08,True)
 from north_entry_grade import reference_edges,grade_fn
 oldGrade=reference_edges();gradeBox=box(-19.0,-37.4,-10.65,-26.0);gradePart=clean(pave.intersection(gradeBox))
 geom('west_parking_apron_reconstruction','Road',pave.difference(gradePart),.075,1.25,False,True)
 geom('interior_road','Road',gradePart,lambda x,t:grade_fn(oldGrade,x,t),.12,True,True)
 footgeom('asphalt_footways','Walk',walk);footgeom('photo_83_tan_paving','TanPavers',tan);footgeom('photo_83_rose_paving','RosePavers',rose);footgeom('photo_comfort_paving','ComfortPavers',comfort)
 geom('photo_stone_curb','PhotoCurb',curb,ch,.32)
 geom('planted_verges','Grass',grass,lambda x,t:.19 if t<0 else .17,.34)
 # Side faces on the true stone outline without caps across neighboring sockets.
 for p in polygons(curb):
  o=orient(p,sign=1)
  for ring in [o.exterior,*o.interiors]:
   for (x,t),(a,b)in zip(list(ring.coords),list(ring.coords)[1:]):
    mid=Point((x+a)/2,(t+b)/2)
    if abs(mid.y-tstart(mid.x))<.0002 or abs(mid.y-END)<.0002 or mid.distance(H)<.018 or mid.distance(ports)<.015:continue
    v=[(x,-t,.075),(a,-b,.075),(a,-b,ch(a,b)),(x,-t,ch(x,t))]
    face('photo_stone_curb_faces','PhotoCurb',True,v);face('photo_stone_curb_faces','PhotoCurb',False,v[::-1])
 # Actual metre-scale curb stone joints; fine seams on top and front, not
 # artificial paint or a continuous flat red strip. Colliders remain watertight.
 for l in pathlines:
  for d in np.arange(.55,l.length-.35,1.00):
   p=l.interpolate(float(d));a=l.interpolate(float(d-.035));b=l.interpolate(float(d+.035));xy=np.array([p.x,p.y]);u=np.array([b.x-a.x,b.y-a.y]);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
   if not plaza.covers(Point(*(xy+v*.08))):v=-v
   if not curb.buffer(.005).covers(Point(*(xy+v*.095))):continue
   q0=xy+v*.012;q1=xy+v*.173;w=.0032;j=[q0-u*w,q1-u*w,q1+u*w,q0+u*w];p0=np.array([(x,-t,ch(x,t)+.00085)for x,t in j]);
   if np.cross(p0[1]-p0[0],p0[2]-p0[0])[2]<0:p0=p0[::-1]
   face('photo_stone_joints','CurbJoint',False,p0.tolist());
   # thin dark vertical edge, 0.7mm outward to avoid coplanar flickering.
   z0=xy-v*.0007-u*w;z1=xy-v*.0007+u*w;j0=[(z0[0],-z0[1],.083),(z1[0],-z1[1],.083),(z1[0],-z1[1],ch(*z1)-.008),(z0[0],-z0[1],ch(*z0)-.008)];face('photo_stone_joints','CurbJoint',False,j0);face('photo_stone_joints','CurbJoint',False,j0[::-1])
 # Photograph-confirmed radial metal ornament and orange sign structure.
 # No fabricated writing on the panels, no cars/foliage added.
 def pt(x,t,z):return (x,-t,z)
 def rod(n,m,a,b,r1,r2=None,facets=10,solid=False):
  a,b=np.array(a,float),np.array(b,float);r2=r1 if r2 is None else r2;d=b-a;L=np.linalg.norm(d)
  if L<1e-5:return
  d/=L;u=np.cross(d,(0,0,1)if abs(d[2])<.9 else(0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u);pa=[a+r1*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)];pb=[b+r2*(u*math.cos(j*2*math.pi/facets)+v*math.sin(j*2*math.pi/facets))for j in range(facets)];face(n,m,solid,pa[::-1]);face(n,m,solid,pb)
  for j in range(facets):k=(j+1)%facets;face(n,m,solid,[pa[j],pa[k],pb[k],pb[j]])
 def bx(n,m,x,t,z,w,l,h,solid=False):
  y=-t;v=[(x+u,y+v,z+zz)for zz in(-h/2,h/2)for u,v in[(-w/2,-l/2),(w/2,-l/2),(w/2,l/2),(-w/2,l/2)]]
  for f in[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,m,solid,[v[i]for i in f])
 # Real grey diamond metal sections on two northern lawn edges, with the
 # confirmed transverse path left open. Concrete hexagonal green bowls stand
 # on the asphalt apron edge; no invented flowers or vegetation.
 for f in REF['northFenceGeo']:
  a,b=polycoords(f);d=b-a;L=np.linalg.norm(d);N=max(2,int(math.ceil(L/1.82))+1);pp=np.linspace(a,b,N);name='north_83_gray_diamond_fence_photo'
  for q in pp:rod(name,'Steel',pt(*q,.09),pt(*q,.85),.022,facets=10,solid=True)
  for a,b in zip(pp,pp[1:]):
   mid=(a+b)/2
   for h in (.25,.74):rod(name,'Steel',pt(*a,h),pt(*b,h),.018,facets=8,solid=True)
   pp0=[pt(*a,.50),pt(*mid,.72),pt(*b,.50),pt(*mid,.27),pt(*a,.50)]
   for e,f in zip(pp0,pp0[1:]):rod(name,'Steel',e,f,.012,facets=8)
 for g0 in REF['northBowlsGeo']:
  x,t=geo(*g0);h=.19;name='north_83_hex_green_bowls_photo'
  rod(name,'Green',pt(x,t,h),pt(x,t,h+.13),.30,.30,facets=6,solid=True);rod(name,'Green',pt(x,t,h+.13),pt(x,t,h+.40),.31,.64,facets=6,solid=True);rod(name,'Green',pt(x,t,h+.40),pt(x,t,h+.47),.64,.65,facets=6,solid=True);rod(name,'Dirt',pt(x,t,h+.471),pt(x,t,h+.478),.54,.54,facets=6)
 star=geo(*REF['geoStarApprox']);board=geo(*REF['geoBoardApprox']);
 # Controlled later adjustments are documented in reference if supplied.
 star=np.array(REF.get('starStage',star));board=np.array(REF.get('boardStage',board));assert comfort.buffer(-.15).covers(Point(*star)),('star not plaza',star);assert comfort.buffer(-.06).covers(Point(*board)),('board not plaza',board)
 x,t=star;h=wh(x,t);n='81b_radial_metal_sculpture_photo';rod(n,'PhotoCurb',pt(x,t,h),pt(x,t,h+.08),.18,.16,facets=18,solid=True);rod(n,'StarMetal',pt(x,t,h+.08),pt(x,t,h+4.56),.042,.033,facets=12,solid=True)
 center=np.array(pt(x,t,h+4.52));rod(n,'StarMetal',center+(0,0,-.12),center+(0,0,.12),.10,.10,facets=16);gold=math.pi*(3-math.sqrt(5))
 for k in range(40):
  hz=.93-1.86*k/39;rad=math.sqrt(max(0.,1-hz*hz));theta=k*gold;u=np.array([rad*math.cos(theta),rad*math.sin(theta),hz]);a=center+u*(1.46 if k%4 else 1.24);rod(n,'StarMetal',center+u*.09,a,.011,.0045,facets=6)
 x,t=board;h=wh(x,t);n='81b_confirmed_orange_sign_frame';
 for dt in (-.37,.37):rod(n,'SignOrange',pt(x,t+dt,h),pt(x-.025,t+dt*.65,h+3.12),.054,.035,facets=8,solid=True)
 for i,(z,w,m) in enumerate([(2.81,.94,'SignPale'),(2.42,.97,'SignBlue'),(2.04,.97,'SignPale'),(1.66,.86,'SignPale')]):
  bx(n,'Steel',x-.025,t,h+z,.07,w,.34);bx(n,m,x+.015,t,h+z,.015,w-.035,.30)
 # update geo polygons; distinct visual tile zones stored for native QA.
 for k in ['road','walk','pavers','curb','grass','dirt']:G[k]=clean(G[k].difference(zone))
 for k,p in [('road',pave),('walk',walk),('pavers',join(tan,rose,comfort)),('curb',curb),('grass',grass)]:G[k]=join(G[k],p)
 G['old_preserve']=preserve;G['comfort_pavers']=comfort;G['83_tan_pavers']=tan;G['83_rose_pavers']=rose;D['polys']={k:p.wkt for k,p in G.items()};M=D['meta'];M['photoFrontage']={'sourceStation':27.5,'zones':[list(p.exterior.coords)for p in Z],'reference':REF,'partitionAreaM2':available.area,'maxOverlapM2':max(parts_plan[i].intersection(parts_plan[j]).area for i in range(len(parts_plan))for j in range(i)),'starStage':star.tolist(),'boardStage':board.tolist(),'areas':dict(zip(['grass','curb','rose','tan','comfort','walk','road'],[round(q.area,3)for q in parts_plan]))};M['area']={k:round(p.area,3)for k,p in G.items()};return D
if __name__=='__main__':
 p=W/'yard_geometry.json';d=json.load(open(p));assert 'photoFrontage'not in d['meta'];apply_photo(d);p.write_text(json.dumps(d,separators=(',',':')));(W/'yard_meta.json').write_text(json.dumps(d['meta'],indent=2,ensure_ascii=False));print('PHOTO FRONTAGE PASS',d['meta']['photoFrontage']['areas'])
