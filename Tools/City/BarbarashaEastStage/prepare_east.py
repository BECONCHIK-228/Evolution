"""Generate the eastern approach from the project's OSM axes and visual checks of 2025 street panoramas.
Metres. x=SE along Barbarasha, t=SW. Photos are observations only, never textures."""
import json, math, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely import constrained_delaunay_triangles, make_valid,wkt
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.ops import unary_union as union, transform, orient
W=Path(__file__).parent
J=json.loads((W/'east_reference.json').read_text())
R={r['id']:r for r in J['roads']}
A=55.; B=249.; DETAIL_END=238.
m='188392946688'; first='1012343452672'; n1='1361397368832';n2='1361397367808';n3='1627971174400'; loop='194209147904'; south='194209126400'; north='191038895104'; foot='1494009831424'
cuts={m:[A,B,236,295],first:[A,100,276,285],n1:[81,94,250,275],n2:[108,121,251,274],n3:[125,137,251,272],loop:[135,212,260,288],south:[199,215,260,289],north:[210,221,247,270],foot:[210,239,249,262]}
def ss(a,b,v):
 u=np.clip((np.asarray(v)-a)/(b-a),0,1);return u*u*(3-2*u)
def samp(a,b,d=.45):return np.linspace(a,b,1+max(1,int(math.ceil(abs(b-a)/d))))
def lerp(a,b,u):return a+(b-a)*u
def fn(id):
 a=np.array(R[id]['stage'],float);a=a[np.argsort(a[:,0])];return PchipInterpolator(a[:,0],a[:,1])
main=fn(m);track=PchipInterpolator(*np.array(J['track']).T)
def trackt(x):return float(track(x))+(275.7470122803-float(track(55)))*(1-ss(55,75,x))
def mc(x):return float(main(x))
def cen(x):return np.array([x,mc(x)])
def fram(x): # normal points towards rail (t increasing), use exact native axis tangent at endpoint
 slope=float(main.derivative()(x));a=sorted(R[m]['stage']);i=min(len(a)-2,max(0,int(np.searchsorted([p[0]for p in a],x))-1));dn=(a[i+1][1]-a[i][1])/(a[i+1][0]-a[i][0])
 u=ss(238,248,x);slope=lerp(slope,dn,u)
 return np.array([-slope,1.])/math.hypot(slope,1)
def pos(x,d):return cen(x)+fram(x)*d
def nw(x):return lerp(lerp(9.0,6.15,ss(102,148,x)),3.5,ss(237,249,x))
def sw(x):return 3.5
def band(a,b,f,g,d=.4):
 xs=samp(a,b,d);return Polygon([f(x) for x in xs]+[g(x) for x in reversed(xs)]).buffer(0)
def ribbon(a,b,start,end):
 return band(a,b,lambda x:pos(x,start(x) if callable(start) else start),lambda x:pos(x,end(x) if callable(end) else end))
def poly(k):return wkt.loads(J['oldEdge'][k])
def warpXY(x,t): # small socket correction old x26-56, widened northern gutter, don't touch tram or southern service
 x=np.asarray(x);t=np.asarray(t);c=266.551258-(x-55.)*.01359
 old=3.5+3.1*(1-ss(39,55,x)); k=ss(27,39,x)*(9.-old)
 return x,t-k*np.clip((c+3.5-t)/(3.5+old),0,1)*ss(249,254,t)
old={k:transform(warpXY,poly(k)) for k in ('road','walk','branch','curb','rail')}
mainP=ribbon(54.6,B,lambda x:-nw(x),sw)
# Runtime clips raw axes only inside explicit x,t boxes. Perpendicular end-points join original strip.
def cutstrip(id):
 x0,x1,t0,t1=cuts[id]; clip=LineString(R[id]['stage']).intersection(box(x0,t0,x1,t1));return clip.buffer(R[id]['width']/2,cap_style='flat',join_style='round')
driveIds=[first,n1,n2,n3,loop,south,north]
driveStrips={k:cutstrip(k) for k in driveIds}
# Authentic frontage asphalt extends around first turning head and two courtyard entrances;
# no speculative parking rows or synthetic second highway. Protect project buildings below.
pocket=Polygon([(55.4,279.05),(79.5,278.1),(85.6,278.4),(87.9,280.5),(87.1,284.3),(83.8,287.25),(72,287.30),(62,286.1),(55.4,282.55)]).buffer(1.05,quad_segs=12).buffer(-1.05,quad_segs=12)
pocket=pocket.intersection(box(55,-999,98,999))
parking=band(143,202.5,lambda x:(x,279.4-(x-143)*.016),lambda x:(x,282.4+3.2*ss(143,151,x)*(1-ss(194,202.5,x))),.5)
# Separate rounded northern driveway mouths; do not fill the raised nose between them.
cross87=LineString([(86.81,265.98),(86.5,274.5),(85.9,280.5)]).buffer(2.42,cap_style='flat',join_style='round')
# Narrow convex northern grass nose between the two known paved access points (survey).
island=Polygon([(117.05,256.36),(117.25,255.7),(120.15,255.29),(128.0,255.36),(128.6,256.21),(127.4,256.85),(121.5,256.95)]).buffer(.48,quad_segs=12)
apron=Polygon([(112,260.3),(111.9,251.95),(133.5,251.3),(133.65,259.9)]).difference(island)
base=union([mainP,*driveStrips.values(),pocket,parking,cross87,apron]).buffer(0)
rounded=base.buffer(3.0,quad_segs=14).buffer(-3.0,quad_segs=14)
road=union([base,rounded.intersection(box(62,252,226,286)).difference(island)]).difference(old['road']).buffer(0)
# Protected exact building footprints; no bulk replacement of static local assets.
buildings=[]
for h in J['houses']:
 x,t=h['stage'];buildings.append(Polygon([(x+.877472765*i-.479626466*j,t-.479626466*i-.877472765*j)for i,j in h['ring'][0]]))
buildings=union(buildings)
# Start on the single 1524-mm track. The bed stays separate, except at vehicle mouths and at the crossing.
def tr(x,d):
 e=.01;s=(trackt(x+e)-trackt(x-e))/(2*e);return np.array([x,trackt(x)])+np.array([-s,1])*d/math.hypot(s,1)
def tb(a,b,l,r):return band(a,b,lambda x:tr(x,l),lambda x:tr(x,r),.43)
cross=230.0
cx=box(cross-2.05,250,cross+2.05,288)
railend=239.0
bed0=tb(55,railend,-1.50,1.50)
# The access at x86/114 is on the north edge; the southern rail crossings are separate.
embedded=union([cx,driveStrips[loop].buffer(.3),driveStrips[south].buffer(.3),cross87.buffer(.3)]).intersection(bed0)
ballast=bed0.difference(embedded).difference(road).difference(old['branch'])
# Joined sidewalks: continuous northside by sport building, planted divider; shoulder at southern track edge
# plus entry apron to visible parking. End of OSM footpath is joined not hidden.
def northOuter(x):
 return -(nw(x)+.18+lerp(2.69,2.38,ss(66,98,x))+1.64*ss(106,140,x)*(1-ss(227,240,x)))
def nvg(x):return 1.64*ss(106,140,x)*(1-ss(221,231,x))
def northInner(x):return -(nw(x)+.16+nvg(x))
nside=ribbon(54.9,239,lambda x:northOuter(x),northInner)
# At the surveyed pedestrian crossing the northern footpath follows its own OSM alignment.
footnative=cutstrip(foot)
nside=union([nside,footnative,LineString([(214.8,253.83),(222.4,255.7),(230,257.3)]).buffer(1.15,cap_style='round')])
southedge=band(55,239,lambda x:tr(x,1.68),lambda x:tr(x,3.98+.42*ss(76,112,x)),.46)
approach=ribbon(cross-2.05,cross+2.05,lambda x:northOuter(x),lambda x:trackt(x)-mc(x)+4.05)
# Soft local corners follow compound intersections instead of tessellated square driveways.
walkBand=union([nside,southedge,approach,road.buffer(2.31,quad_segs=14).difference(road).intersection(box(56,277,204,288.6))])
# Remove lawn islands and fade modelled socket surfaces to legacy at next section.
# Urban verge is a low, editable surface only; never bushes, instanced grass or trees.
grassBase=ribbon(55,238,lambda x:-(nw(x)+.16+nvg(x)),lambda x:-(nw(x)+.16))
trackEdges=union([tb(55,railend,-1.65,-1.50),tb(55,railend,1.50,1.65)]).difference(embedded.buffer(.35)).difference(road)
roadCurb=road.buffer(.18,quad_segs=12).difference(road)
scope=union([ribbon(54.98,238.4,lambda x:-nw(x)-.30,3.72),box(58,277.2,204,287.9)])
# Restrict to actual roadside or frontage boundaries, never build a cross-curb over a retained road.
curb=roadCurb.intersection(scope).difference(embedded.buffer(.4)).difference(cx).difference(trackEdges)
curb=curb.difference(box(54,245,55.35,290)).difference(box(237.5,245,249.5,290))
walk=walkBand.difference(road).difference(ballast).difference(bed0).difference(trackEdges).difference(curb).difference(old['walk']).difference(old['road']).difference(buildings.buffer(.10))
accessible=embedded.difference(road).difference(old['branch'])
grass=grassBase.difference(road).difference(curb).difference(walk).difference(buildings)
# The previous stage intentionally omitted a curb cap at its endpoint. Retain the old
# .bytes; close only the longitudinal missing stone between x54.65 and x55.35.
socket=union([old['road'],road])
socketCurb=socket.buffer(.18,quad_segs=14).difference(socket).intersection(box(54.648,254,55.66,271.25)).difference(old['curb'])
curb=union([curb,island.difference(island.buffer(-.15,quad_segs=10)),socketCurb]).difference(buildings)
grass=union([grass,island.buffer(-.15,quad_segs=10)]).difference(walk)
# Deck immediately north of track, very narrow through vehicle mouths; no decorative boulevard median.
shoe=band(55,238,lambda x:pos(x,3.52),lambda x:tr(x,-1.65)).difference(road).difference(curb).difference(embedded).difference(old['walk'])
walk=union([walk,shoe]).difference(old['road']).difference(ballast).difference(trackEdges).difference(old['walk']).difference(buildings).buffer(0)
# Northern walk joins the real continuing OSM footpath at x239. Both edges of the asphalt
# end in the exact 1.4-m stock strip. The landing tapers to base only beyond the surveyed zebra.
skirt=union([ribbon(238,249,lambda x:-(nw(x)+lerp(2.4,1.4,ss(238,249,x))),lambda x:-nw(x)),ribbon(238,249,3.5,lambda x:3.5+lerp(.60,1.40,ss(238,249,x)))])
walk=union([walk,skirt]).difference(road).difference(curb).difference(ballast).difference(trackEdges).difference(embedded).difference(buildings).buffer(0)
# Fill both lowered shoulder sockets at rail crossings rather than leaving a 15 cm void
# where the raised track-edge curb and ballast terminate.
landings=tb(55,railend,-1.69,1.69).intersection(embedded.buffer(.39)).difference(bed0).difference(road).difference(trackEdges)
walk=union([walk,landings]).difference(curb).buffer(0)
road=road.difference(buildings)
def accessfactor(x,t):
 d=min(abs(x-cross)*.80,*(abs(x-v) for v in([86.8,114.3,131.7,214.8]if t<mc(x)else [140.5,209.3])));return float(ss(2.0,5.0,d))
def wh(x,t):return float(lerp(.035,lerp(.082,.185,accessfactor(x,t)),ss(55.8,61,x))*(1-ss(234,239,x))+.04*ss(234,239,x))
def ch(x,t):return float(lerp(.210 if t<271.25 else .081,lerp(.086,.202,accessfactor(x,t)),ss(55.,60,x)))
BATCH={}
def face(name,mat,pts,solid=False,owner=False):
 k=(name,mat,solid,owner); verts,faces=BATCH.setdefault(k,([],[]));ns=len(verts);pts=[(float(x),float(-t),float(h)) for x,t,h in pts];verts.extend(pts);faces.append(tuple(range(ns,ns+len(pts))))
def polys(geo):
 if geo.geom_type=='Polygon':yield geo
 elif hasattr(geo,'geoms'):
  for p in geo.geoms:yield from polys(p)
def geom(name,mat,geo,h,solid=False,owner=False,step=0):
 if geo.is_empty:return
 if step:
  x0,y0,x1,y1=geo.bounds;xs=samp(x0,x1,step)
  for a,b in zip(xs,xs[1:]):geom(name,mat,geo.intersection(box(a,y0-.2,b,y1+.2)),h,solid,owner)
  return
 for p in polys(make_valid(geo)):
  for tri in constrained_delaunay_triangles(p).geoms:
   if tri.area<1e-8:continue
   co=list(orient(tri,sign=-1.).exterior.coords)[:3];face(name,mat,[(x,t,h(x,t) if callable(h)else h)for x,t in co],solid,owner)
def sides(name,mat,geo,h0,h1,solid=False):
 for p in polys(geo):
  for ring in [orient(p,sign=-1.).exterior,*orient(p,sign=-1.).interiors]:
   for a,b in zip(ring.coords,list(ring.coords)[1:]):
    if np.linalg.norm(np.array(a)-b)<1e-5:continue
    def ph(p,h):return (*p,h(*p)if callable(h)else h)
    face(name,mat,[ph(a,h0),ph(b,h0),ph(b,h1),ph(a,h1)],solid)
geom('road_surface_east','Road',road,.075,True,True,1.8)
geom('continuous_footpaths','Walk',walk,wh,True,True,.85)
# Prefabricated curb: aris chamfer of 9 mm over 17 mm, real joints every metre.
# Joint tops replace, never overlay, cap triangles; colliders remain contiguous.
innerCap=curb.buffer(-.016,quad_segs=5)
shoulder=curb.difference(innerCap)
def bevel(x,t):
 d=min(1.,curb.boundary.distance(Point(x,t))/.01595)
 return ch(x,t)-.0085*(1.-d)*ss(54.65,56.15,x)
joints=[]
for x in np.arange(55.22,238.,1.0):
 for a,b in [(-nw(x)-.35,-nw(x)+.3),(3.25,3.83)]:
  joints.append(LineString([pos(x,a),pos(x,b)]).buffer(.008,cap_style='flat'))
joints=union(joints).intersection(curb)
for part,h in [(innerCap,ch),(shoulder,bevel)]:
 geom('curb_caps','CurbRose',part.difference(joints),h,True,True,.9)
 geom('curb_unit_joints','Gravel',part.intersection(joints),h,True,True,.95)
sides('curb_fronts','CurbRose',curb,.054,bevel,True)
geom('outer_verge_north','Grass',grass,.139,True,True,1.25)
geom('ballast_shoulders','Gravel',ballast,.092,True,True,.9)
geom('inset_track_crossing_panels','Walk',accessible,.078,True,True,.7)
geom('railside_curbs','Curb',trackEdges,.17,True,True);sides('railside_curb_faces','Curb',trackEdges,.074,.17,True)
def slab(name,mat,g,h,bottom=None):
 geom(name,mat,g,h)
 if bottom!=None:sides(name,mat,g,bottom,h)
# Tie + fastening relief on open track, never over a flush crossing or past the section.
for x in np.arange(55.35,railend,.62):
 a,b=tr(x,-1.14),tr(x,1.14);p=LineString([a,b]).buffer(.107,cap_style='flat').intersection(ballast)
 if not p.is_empty:slab('precast_tram_sleepers','Bed',p,.097,.092)
for sign in [-1,1]:
 rr=tb(55,railend,sign*.762-.034,sign*.762+.034)
 geom('single_tram_railheads','Rail',rr,.104,False,False,.85)
 if not embedded.is_empty:geom('embedded_flange_channels','Groove',tb(55,railend,sign*.762-.085,sign*.762+.085).intersection(embedded),.082)
# Longitudinal line segments use coherent stationing, break the opposing divider at the verified access throats.
def mark(name,a,b,off,halfw=.065):
 p=ribbon(a,b,lambda x:off(x)-halfw,lambda x:off(x)+halfw)
 geom(name,'Paint',p.intersection(union([road,old['road']])),.081)
def centerline(x):return sw(x)-3.12
for lo,hi in [(55,137),(144,206),(215,226.2),(233,238)]:
 mark('opposing_direction_line',lo,hi,centerline,.066)
for lo,hi in [(137,144),(206,215)]:
 for x in np.arange(lo,hi,2.7):mark('courtyard_access_dash',x,min(x+1.3,hi),centerline,.065)
for x in np.arange(55.5,225.7,7.9):mark('approach_white_dashes',x,min(x+3.8,225.7),lambda xx:sw(xx)-6.33)
for x in np.arange(56,120,7.9):
 if nw(x)>6.7:mark('third_approach_lane_dash',x,min(x+3.8,122),lambda xx:sw(xx)-9.45)
# Pedestrian crossing stripes length along traffic. Road + embedded rail paving; no painted ballast.
rmin=mc(cross)-nw(cross);rmax=mc(cross)+sw(cross)
for t in np.arange(rmin+.27,rmax-.15,.94):
 g=box(cross-1.8,t,cross+1.8,min(t+.48,rmax-.10)).intersection(road)
 geom('pedestrian_zebra','Paint',g,.082)
mark('transition_to_base_center_paint',239,249,lambda x:lerp(.38,0,ss(239,249,x)),.055)
stop=ribbon(224.1,224.55,centerline,lambda x:sw(x)-.17);geom('eastbound_stop_line','Paint',stop.intersection(road),.082)
# Tactile assemblies: two 1200x600 modules, original relief dome pattern; dropped approaches in same surface mesh.
for s in [-1,1]:
 x=cross+(0.22 if s==1 else -.25);t=mc(cross)-nw(cross)-.61 if s<0 else trackt(cross)+2.25
 mat=box(x-.78,t-.31,x+.78,t+.31);geo=mat.intersection(walk)
 geom('tactile_warning_tiles','Yellow',geo,lambda x,t:wh(x,t)+.005)
 for a in np.arange(x-.71,x+.72,.13):
  for b in np.arange(t-.25,t+.26,.12):
   if geo.covers(Point(a,b)):slab('tactile_domestuds','Amber',Point(a,b).buffer(.020,quad_segs=2),wh(a,b)+.011)
# Gutter drains at northern sports centre. Not distributed on the opposite side.
for x in [147.,178.]:
 a,b=pos(x,-nw(x)+.07),pos(x,-nw(x)+.40);g=LineString([a,b]).buffer(.29,cap_style='flat')
 geom('gutter_grate_frames','Dark',g,.080)
 for d in np.arange(-.23,.25,.083):
  p1,p2=a+np.array([d,.01]),b+np.array([d,-.025]);geom('grate_ribs','Steel',LineString([p1,p2]).buffer(.012,cap_style='flat'),.083)
# Geometry + semantic audit.
# After widening the older approach use the correctly spaced markings all the way to its zebra.
for a,b in [(31.0,55.)]:
 for d in [.38]:
  geom('legacy_socket_line','Paint',ribbon(a,b,d-.066,d+.066),.081)
 for x in np.arange(32.,55.,7.9):
  for d in [-2.83,-5.95]:
   geom('legacy_socket_dashes','Paint',ribbon(x,min(x+3.8,55),d-.065,d+.065),.081)
def output():
 audit=dict(detail_start=A,detail_end=DETAIL_END,adapter_end=B,center_length=LineString([cen(x)for x in samp(A,DETAIL_END)]).length,area={k:g.area for k,g in [('road',road),('walk',walk),('curb',curb),('grass',grass),('ballast',ballast)]},road_walk=road.intersection(walk).area,road_curb=road.intersection(curb).area,walk_grass=walk.intersection(grass).area,buildings_road=buildings.intersection(road).area,cut_ids=cuts)
 (W/'east_geometry.json').write_text(json.dumps({'meta':{'A':55,'E':249,'origin':J['origin'],'right':J['right'],'forward':J['forward']},'groups':[{'name':k[0],'material':k[1],'solid':k[2],'road':k[3],'vertices':v,'faces':f} for k,(v,f) in BATCH.items()]},separators=(',',':')))
 (W/'audit.json').write_text(json.dumps(audit,indent=2));print(audit)
# Batched real hardware only. All rods use a consistent local frame; no per-stick Unity GameObjects.
def rod(n,material,start,end,r,sides=8):
 a=np.array(start,float);b=np.array(end,float);d=b-a;d/=np.linalg.norm(d)
 u=np.cross(d,(0,0,1) if abs(d[2])<.9 else (0,1,0));u/=np.linalg.norm(u);v=np.cross(d,u)
 ab=[(np.cos(k*2*np.pi/sides)*u+np.sin(k*2*np.pi/sides)*v)*r for k in range(sides)]
 for k,e in enumerate(ab):
  f=ab[(k+1)%sides];face(n,material,[a+e,a+f,b+f,b+e][::-1])
 face(n,material,[a+e for e in ab]);face(n,material,[b+e for e in ab[::-1]])
def fence(n,xs,f):
 for lo,hi in xs:
  p=samp(lo,hi,2.4)
  def P(x,h):return (*f(x),h)
  for x in p:rod(n,'Steel',P(x,.11),P(x,1.08),.031)
  for x,y in zip(p,p[1:]):
   for h in [.31,.99]:rod(n,'Steel',P(x,h),P(y,h),.022,6)
   rod(n,'Steel',P(x,.33),P(y,.966),.014,6);rod(n,'Steel',P(x,.966),P(y,.33),.014,6)
fence('pedestrian_X_frontage',[(55.7,79.8),(174,204.5),(214,226.0)],lambda x:tr(x,1.86))
fence('pedestrian_X_north',[(56.8,80.8),(174,208.3),(218.5,226.2),(233.8,237.5)],lambda x:pos(x,-nw(x)-.29-(nvg(x)+.37)*ss(156,174,x)))
# Steel poles on the tram verge; two lamp arms and bracket wires. No supports at crossing mouths.
poles=[62.,94.,126.,157.,187.,219.]
for x in poles:
 t=trackt(x)-1.81
 rod('joint_contact_lamp','Steel',(x,t,.079),(x,t,7.88),.104,12)
 for d in [-1,1]:
  rod('joint_contact_lamp','Steel',(x,t,7.65),(x,t+d*1.72,8.52),.052)
  rod('joint_contact_lamp','Steel',(x,t+d*1.72,8.52),(x,t+d*2.83,8.68),.044)
  rod('luminaire_shell','Dark',(x,t+d*2.58,8.61),(x,t+d*3.23,8.61),.106)
  rod('luminaire_lens','White',(x,t+d*2.65,8.55),(x,t+d*3.17,8.55),.074)
 rod('tram_contact_cantilevers','CurbRose',(x,t,5.98),(x,trackt(x)+.39,5.98),.061)
 rod('tram_contact_cantilevers','Steel',(x,t,6.69),(x,trackt(x)+.35,6.0),.027)
 rod('contact_insulators','Dark',(x,trackt(x),5.98),(x,trackt(x),5.68),.052)
for a,b in zip([55,*poles],[*poles,239]):
 st=samp(a,b,4.)
 for u,v in zip(st,st[1:]):
  def h(x):return 5.67-.065*np.sin((x-a)/(b-a)*np.pi)
  rod('tram_contact_wire','Dark',(u,trackt(u),h(u)),(v,trackt(v),h(v)),.013,5)
# Faces drawn locally (Y/Z), never copied from panoramic imagery.
def board(n,center,w,h,frontmat,side=1,border=True,back=False):
 x,t,z=center
 def corners(dx,w,h):
  q=[(x+dx,t-w/2,z-h/2),(x+dx,t+w/2,z-h/2),(x+dx,t+w/2,z+h/2),(x+dx,t-w/2,z+h/2)]
  return q[::-1] if side>0 else q
 def panel(dx,w,h,mat):face(n,mat,corners(dx,w,h))
 panel(0,w,h,'Steel');panel(.016*side,w*.98,h*.98,'White' if border else frontmat)
 if border:panel(.024*side,w*.90,h*.90,frontmat)
 if back:
  # Actual aluminium rear plates and folded metal edges. Correct opposing winding,
  # no two-sided decal, no rear pictograms; Unity culls backfaces on every side.
  front=corners(0,w,h);rear=corners(-.032*side,w,h)
  face(n+'_rear','Steel',rear[::-1])
  for i in range(4):
   j=(i+1)%4;face(n+'_folded_edges','Steel',[front[i],rear[i],rear[j],front[j]])
  # Two modest supports on the back of the sheet.
  for d in [-.27,.27]:
   rod(n+'_rear_mounts','Steel',(x-.045*side,t+w*d,z-h*.27),(x-.045*side,t+w*d,z+h*.38),.020,6)
def glyph(n,xyz,pts,side=1,r=.025):
 x,t,z=xyz
 for (dy,dz),(dy2,dz2) in zip(pts,pts[1:]):rod(n,'White',(x+.031*side,t+dy,z+dz),(x+.031*side,t+dy2,z+dz2),r,6)
sg=91.;tel=mc(sg)
for t in [tel-nw(sg)-2.4,trackt(sg)-1.8]:rod('overhead_sign_masts','Steel',(sg,t,.13),(sg,t,7.05),.079)
rod('direction_board_span','Dark',(sg,tel-nw(sg)-2.4,6.95),(sg,trackt(sg)-1.8,6.87),.023)
for k in range(3):
 t=tel+.38-(k+.5)*3.12; p=(sg,t,5.98)
 board('lane_assignment_boards',p,.78,.85,'SignBlue',1,back=True)
 for o in [-.24,.24]:rod('board_hangers','Steel',(sg,t+o,6.38),(sg,t+o,6.91),.018,6)
 # signs face the drivers approaching the junction from the east.
 if k>0: glyph('blue_board_arrows',p,[(0,-.24),(0,.03),(-.13,.14),(-.22,.14),(-.13,.20)]);glyph('blue_board_arrows',p,[(-.22,.14),(-.14,.055)])
 else:
  glyph('blue_board_arrows',p,[(0,-.24),(0,.23),(-.07,.15)]);glyph('blue_board_arrows',p,[(0,.23),(.07,.15)]);glyph('blue_board_arrows',p,[(0,-.025),(.15,.12),(.23,.12),(.16,.19)]);glyph('blue_board_arrows',p,[(.23,.12),(.16,.05)])
# Street-facing orange signal columns outside tactile landing and street, with front and rear signal heads.
for s in [-1,1]:
 x=227.15 if s==1 else 232.9;t=trackt(x)-1.79 if s==1 else mc(x)-nw(x)-.44
 rod('crossing_signal_posts','SignalOrange',(x,t,.16),(x,t,3.98),.077,10)
 if s<0:
  # The observed northern cantilever carries a high rectangular sign. Keep the
  # original lower posts and signal heads, and raise the end above the roadway.
  rod('crossing_signal_posts','SignalOrange',(x,t,3.98),(x,t,5.67),.076,10)
  rod('crossing_signal_posts','SignalOrange',(x,t,5.67),(x,t+.38,5.83),.071)
  rod('crossing_signal_posts','SignalOrange',(x,t+.38,5.83),(x,t+2.35,5.83),.064)
  # The rear (west-facing) plate was observed directly. The eastern face is
  # a provisional 5.19-type pedestrian-crossing pictogram, matching the
  # adjacent confirmed ground sign; its exact upper symbol is not verified.
  p=(x+.112,t+1.99,5.43)
  board('crossing_overhead_plate',p,.72,.72,'Yellow',1,False,back=True)
  px,pt,h=p
  def front(n,mat,dx,pts):face(n,mat,[(px+dx,pt+u,h+v)for u,v in reversed(pts)])
  front('crossing_overhead_blue','SignBlue',.022,[(-.29,-.29),(.29,-.29),(.29,.29),(-.29,.29)])
  front('crossing_overhead_triangle','White',.028,[(-.253,-.219),(.253,-.219),(0,.254)])
  # Dark painted markings and a walking figure on the white triangle.
  for u in [-.151,-.087,-.023,.041,.105]:
   front('crossing_overhead_zebra','Dark',.033,[(u,-.191),(u+.031,-.191),(u+.049,-.158),(u+.019,-.158)])
  qx=px+.035
  def pictoline(a,b,r):
   rod('crossing_overhead_walker','Dark',(qx,pt+a[0],h+a[1]),(qx,pt+b[0],h+b[1]),r,7)
  pictoline((-.038,.143),(-.038,.169),.025)
  pictoline((-.032,.108),(.006,-.013),.020)
  pictoline((-.032,.101),(-.097,.037),.013)
  pictoline((-.097,.037),(-.131,.079),.012)
  pictoline((-.021,.088),(.064,.061),.013)
  pictoline((.064,.061),(.107,.011),.012)
  pictoline((.006,-.011),(-.056,-.071),.019)
  pictoline((-.056,-.071),(-.100,-.141),.015)
  pictoline((.005,-.011),(.050,-.091),.019)
  pictoline((.050,-.091),(.108,-.144),.015)
  for u in [-.22,.22]:
   rod('crossing_overhead_mounts','Steel',(x,pt+u,5.83),(px-.047,pt+u,5.80),.023)
   rod('crossing_overhead_mounts','Steel',(px-.047,pt+u,5.81),(px-.047,pt+u,5.55),.023)
  for hh in [.67,.83,.975]:rod('post_reflector_bands','Dark',(x,t,hh),(x,t,hh+.065),.079)
 for direction in [-1,1]:
  px=x+direction*.115
  board('pedestrian_crossing_head',(px,t,3.12),.33,.79,'Dark',direction,False)
  for i,mat in enumerate(['SignalRed','Dark','Dark']):
   rr=.088;hh=3.36-i*.23;rod('road_signal_optics',mat,(px+direction*.022,t,hh),(px+direction*.048,t,hh),rr,14)
# Real stop-line information board, placed on pole preceding crossing. No fictitious stop octagon.
tx=219.;tt=trackt(tx)-1.81
board('stop_line_plate',(tx-.14,tt,2.12),.66,.25,'White',-1,False)
# Legible CТОП pictograms as planar vector linework, no fonts or textures required.
chars={'C':[(.65,1),(0,1),(0,0),(.65,0)],'T':[(0,1),(.72,1),(.36,1),(.36,0)],'O':[(0,0),(0,1),(.67,1),(.67,0),(0,0)],'P':[(0,0),(0,1),(.67,1),(.67,0)]}
for j,letter in enumerate('CTOP'):
 p=chars[letter];dy=tt+.24-j*.132
 for (a,b),(c,d) in zip(p,p[1:]):rod('stop_plate_letters','Dark',(tx-.161,dy-a*.118,2.057+b*.125),(tx-.161,dy-c*.118,2.057+d*.125),.009,6)
# Main-road priority diamond.
p=(tx-.14,tt,2.72)
for d,mat,r in [(0,'Steel',.36),(-.014,'White',.34),(-.023,'Yellow',.27)]:
 x,t,z=p;q=[(x+d,t-r,z),(x+d,t,z+r),(x+d,t+r,z),(x+d,t,z-r)];face('priority_diamond',mat,q);face('priority_diamond',mat,q[::-1])
output()
