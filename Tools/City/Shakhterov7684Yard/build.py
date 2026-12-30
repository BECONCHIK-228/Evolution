"""Generate site-only RDS4. No global scene or shared material writes. Input geometry is in metres."""
from geom import *
from shapely import set_precision
from shapely.geometry import GeometryCollection,MultiLineString
from shapely.ops import nearest_points
from math import sin,cos,pi
G=defaultdict(list); layers=defaultdict(list); sources={}; J=OUT
for f in ('Game/Assets/Scripts','Game/Assets/Resources/Kemerovo','Tools/City/Shakhterov7684Yard','Docs/City'): (J/f).mkdir(exist_ok=True,parents=True)
tool=D; res=J/'Game/Assets/Resources/Kemerovo'; qa=OUT/'qa';qa.mkdir(parents=True,exist_ok=True)
def poly(*xy):return P(xy)
def rect(x0,y0,x1,y1):return poly((x0,y0),(x1,y0),(x1,y1),(x0,y1))
def fillet(g,r=.95):return g.buffer(-r,quad_segs=3).buffer(r,quad_segs=3)
def walk(pts,w,material='Walk'):layers[material].append(L(pts).buffer(w/2,quad_segs=3,cap_style=2,join_style=1))
def drive(*pts):layers['Road'].append(fillet(poly(*pts)))
def lane(pts,w):walk(pts,w,'Road')
def lawn(*pts):layers['Reserve'].append(fillet(poly(*pts),.85))
# Variable-width asphalt parking aprons observed on World Imagery; join the original OSM lanes, not a replacement network.
drive((7,49),(177,51),(172,86),(164,99),(56,102),(58,261),(157,261),(164,267),(162,285),(8,280))
drive((25,90),(63,88),(63,260),(24,260))
lane([(25,63),(246,72),(252,79)],4.4);lane([(151,271),(251,272),(273,276)],3.8)
lane([(264,58),(265,275),(273,288),(273,508),(276,816)],6.4)
drive((258,59),(329,60),(327,89),(310,94),(299,105),(292,149),(317,151),(320,134),(567,136),(580,151),(582,168),(301,173),(284,166),(265,164))
drive((580,63),(602,63),(604,164),(580,175),(565,163),(569,90))
drive((259,171),(295,174),(302,197),(296,221),(294,277),(296,295),(292,344),(298,374),(308,388),(333,388),(339,407),(263,413))
drive((363,182),(378,173),(556,170),(552,192),(536,198),(450,200),(432,206),(432,264),(431,370),(440,385),(532,386),(544,378),(547,207),(555,186),(579,175),(595,182),(588,231),(591,401),(579,414),(399,418),(380,409),(386,381),(384,229))
drive((572,414),(596,406),(655,416),(677,409),(678,447),(646,444),(632,445),(631,455),(610,465),(583,468),(567,462))
drive((268,409),(409,402),(571,406),(578,426),(566,437),(552,437),(541,432),(480,430),(367,429),(323,435),(299,443),(298,481),(290,494),(302,501),(297,517),(265,518))
drive((276,504),(306,496),(551,496),(565,483),(586,486),(583,554),(552,556),(548,539),(502,539),(400,541),(364,540),(358,532),(304,532),(291,540),(275,540))
drive((379,541),(409,531),(423,538),(423,667),(430,680),(538,683),(551,673),(550,555),(580,548),(590,556),(589,805),(574,823),(546,811),(556,786),(555,723),(546,717),(428,716),(403,724),(379,716))
drive((283,798),(316,798),(332,804),(546,807),(553,798),(590,795),(608,802),(659,807),(678,805),(678,832),(281,833))
lane([(678,168),(678,417),(678,460),(680,819)],5.4)
# 78 frontage + twin ramp apron + SE service access. Tight outside verge retained.
drive((7,278),(163,278),(180,289),(177,316),(169,329),(165,345),(153,346),(148,338),(60,340),(55,351),(40,352),(30,343),(10,340))
drive((5,299),(50,296),(54,318),(53,342),(46,349),(37,371),(21,373),(7,367))
lane([(149,275),(177,287),(181,321),(174,344),(163,355)],4.0)
drive((8,619),(43,614),(54,627),(165,626),(175,624),(184,634),(181,653),(157,671),(7,668))
# Courtyard pavement, entrances, narrow pedestrian strips and separate pink walkway visible at 82A.
walk([(6,265),(55,268),(163,269)],2)
walk([(49,93),(49,263),(65,265)],2.3)
walk([(65,98),(156,99),(164,103)],2.25)
walk([(170,67),(171,91),(243,95),(263,91)],1.8)
walk([(171,105),(239,133),(256,143)],1.7)
walk([(50,358),(46,378),(48,615),(53,634)],2.0)
walk([(165,360),(170,369),(173,605),(169,618),(157,626)],1.9)
walk([(192,361),(192,627),(184,662),(187,842)],2.1)
walk([(222,366),(223,652),(230,680),(233,840)],2.1)
walk([(165,344),(200,353),(244,354),(272,356)],2.35)
# Service side footways follow frontage, not simple rings around buildings.
for pts,w in [([(316,91),(313,131),(321,146),(562,148),(573,143)],2.15), ([(321,82),(562,85)],1.45), ([(315,202),(313,362),(317,377),(365,378)],1.85), ([(371,202),(371,371),(381,387),(399,392)],1.95), ([(598,230),(596,399),(604,412),(650,413)],1.85), ([(655,237),(657,407)],1.85), ([(604,540),(604,778),(610,791),(651,795)],1.85), ([(658,543),(660,787)],1.8), ([(319,614),(322,781),(329,789),(517,791),(527,783)],1.82), ([(379,621),(378,730),(523,731)],1.85), ([(320,432),(335,433),(546,435),(564,437)],1.8), ([(321,486),(331,489),(548,491),(559,486)],1.8), ([(300,391),(319,379),(323,374)],1.85)]:walk(pts,w)
walk([(275,479),(300,480),(314,484),(324,483),(334,488)],2.2,'RosePavers')
# The long footprint footways on each side must open onto the perimeter drives, not end within a lawn.
for pts in [[(660,772),(660,787),(659,803),(659,812)],[(603,773),(605,786),(604,803),(595,812)],[(659,547),(665,535),(676,535)],[(602,545),(601,532),(575,519)],[(653,245),(656,235),(665,227),(676,224)],[(658,400),(659,410),(669,417),(677,417)],[(599,240),(596,230),(587,219)],[(596,391),(596,405),(588,415)]]:walk(pts,1.9)
# Central footpaths: contemporary map, including a real circular meeting point and approach diagonals.
core=Point(W((480,311)))
for pts,w in [([(398,166),(431,199),(448,216)],1.8), ([(571,162),(539,199),(529,212)],1.8), ([(400,411),(419,392),(437,378),(470,343),(479,319)],2.0), ([(571,414),(543,390),(512,358),(488,319)],2.0), ([(421,390),(421,220),(428,210),(537,209),(549,217),(549,379),(541,394),(425,394)],1.82), ([(426,277),(541,277)],1.86), ([(422,269),(451,287),(474,305)],1.9), ([(541,272),(508,288),(487,306)],1.9), ([(421,325),(450,325),(470,317)],1.55), ([(504,286),(506,345),(490,355),(458,352),(451,341),(451,302)],1.55), ([(507,322),(547,324)],1.55), ([(432,380),(540,381)],1.7)]: walk(pts,w,'CourtWalk')
layers['CourtWalk'].append(core.buffer(4.2,quad_segs=10).difference(core.buffer(2.4,quad_segs=10)))
# Soil/mixed play grounds traced along the southern section instead of painting a single stock green plane.
layers['Sand'].append(fillet(poly((432,279),(468,283),(477,300),(461,316),(451,323),(449,346),(469,349),(477,362),(457,375),(433,376)),1))
layers['FineGravel'].append(fillet(poly((491,282),(535,282),(536,369),(517,367),(505,347),(510,325),(492,313)),.8))
# 82B and 84A: four unequal activity/landscape patches divided by paths; substrate from satellite, no speculative play apparatus.
for pts,w,m in [([(398,520),(399,693),(411,715),(574,717)],2,'Walk'), ([(401,536),(549,536),(552,543),(553,687),(550,694),(418,693)],1.75,'Walk'), ([(408,614),(555,616),(574,615)],2.2,'CourtWalk'), ([(492,538),(494,608),(495,690),(495,714)],2.05,'CourtWalk'), ([(400,596),(376,596),(354,578)],1.7,'Walk'), ([(277,525),(317,573),(336,588),(357,594),(398,596)],1.9,'Walk'), ([(313,779),(280,812)],1.7,'Walk')]:walk(pts,w,m)
layers['FineGravel'].append(fillet(rect(424,547,491,612),1.25));layers['Sand'].append(fillet(rect(424,621,492,676),1.2));layers['FineGravel'].append(fillet(rect(501,622,547,688),1.2));layers['FineGravel'].append(fillet(rect(500,577,546,612),1))
# The green map icon is not turf. The broader northern court interior is dust/sand with only small vegetated islands.
nsoil=fillet(poly((429,267),(538,267),(543,279),(541,375),(530,380),(441,381),(430,371)),1.0)
islands=union([core.buffer(2.35,quad_segs=12),fillet(poly((447,280),(458,283),(456,291),(446,287)),1),fillet(poly((468,323),(479,320),(490,327),(486,335),(475,333)),1)])
layers['FineGravel'].append(nsoil.difference(islands))
layers['FineGravel'].append(fillet(rect(417,542,548,686),1.2).difference(fillet(rect(505,544,540,556),1)))
layers['Sand'].append(fillet(rect(501,628,546,685),1.1))
# Two actual court baskets, basketball boundaries and orientation from OSM + aerial. Points are actual OSM nodes.
court=next(Polygon(g.coords) for i,g,t in ow if t.get('sport')=='basketball')
layers['Rubber'].append(court.buffer(-.85,join_style=2));layers['CourtEdge'].append(court)
# Clean reserves for natural grass strips/islands. Keep terrain itself (paint and vegetation not duplicated).
lawn((173,143),(246,146),(251,259),(244,272),(173,269))
lawn((171,63),(236,59),(251,69),(251,86),(173,88))
lawn((298,542),(337,546),(341,570),(323,583),(322,612),(300,611))
lawn((587,413),(612,412),(630,421),(626,443),(607,457),(588,457))
def exactstrip(ls,hw):
 a=np.array(ls.coords);u=np.diff(a,axis=0);u=u/np.maximum(np.linalg.norm(u,axis=1)[:,None],1e-8);v=np.column_stack((-u[:,1],u[:,0]));p=np.vstack(([0,0],v));n=np.vstack((v,[0,0]));side=p+n;side/=np.maximum(np.linalg.norm(side,axis=1)[:,None],1e-8);side/=np.maximum(.45,np.maximum((p*side).sum(1),(n*side).sum(1)))[:,None]
 e0=a-side*hw;e1=a+side*hw;return union([Polygon([a,b,c,d]).buffer(0) for a,b,c,d in zip(e0,e1,e1[1:],e0[1:])])
roadcut=union([exactstrip(g,w/2+(1.4 if k>=2 else 0)) for i,w,k,g in rr])
for a,i in IDs.items():
 if a=='78':continue # no generic ring on the open mouths!
 # concrete blind area at wall base; not a 3m road running under storefront.
 h=houses[i];layers['Bed'].append(h.buffer(.68,join_style=2).difference(h))
# Direct, partially flared service gate approach and curbed bay; photographed in the address gallery, not an arbitrary additional through-road.
gate=fillet(poly((166,580),(176,581),(193,584),(240,585),(262,582),(272,579),(273,609),(261,603),(245,602),(190,601),(174,605),(165,606)),.45)
layers['Road'].append(gate)
for mm in ('Walk','CourtWalk','Bed'):
 layers[mm]=[q.difference(gate) for q in layers[mm]]
# Exact inferred and photo-confirmed building sockets delivered by the building agents
sockets=[]; toeBuffers=[]; keptStairs=[]
def sock(a,name,threshold,toe,width):
 tx,tz=threshold; x,z=toe;d=np.array([x-tx,z-tz]);ln=np.linalg.norm(d)
 if ln<.05:return
 n=d/ln; q=Point(x,z);s=np.array([x,z]);walks=union(layers['Road']+layers['Walk']+layers['RosePavers']+[roadcut]); side=s+n*.25
 # Select the first forward contact beyond the toe, not a nearer lane behind a wall.
 wlink=LineString([s,s+n*15]); t1=wlink.intersection(walks); 
 if not t1.is_empty:dist=min(max(.85,q.distance(t1)+.15),14.9)
 else:dist=4
 g=LineString([s,s+n*dist]).buffer(width*.50,quad_segs=2,cap_style=2)
 dest=s+n*dist
 if not walks.intersects(Point(*dest).buffer(.2)):
  near=nearest_points(Point(*dest),walks)[1]
  if near.distance(Point(*dest))<9:g=union([g,LineString([dest,near.coords[0]]).buffer(width*.5,cap_style=2,join_style=1)])
 base=LineString([[tx,tz],s]).buffer(width*.5,cap_style=2)
 if a in ('76','78'):
  # At-grade forecourt runs uninterrupted up to the shop/service threshold (no physical flight in this model).
  base=LineString([np.array([tx,tz])-n*.035,s+n*.2]).buffer(width*.50,cap_style=2)
  g=union([g,base])
 else:keptStairs.append(base)
 layers['Road' if width>7 else 'Entry'].append(g);toeBuffers.append(g.buffer(.30));sockets.append({'building':a,'id':name,'toe':tuple(toe),'width':width})
for stage in ['west','north','east']:
 socketFile=tool/(stage+'-sockets.json')
 if socketFile.exists():
  for s in json.loads(socketFile.read_text()):sock(**s)
# Every surface is single-valued (except intentionally thin painted lines). Cut native strips, building footprints & physical stairs first.
domain=rect(4,42,678,833)
# KMC78 is a conservative footprint, not its final imaged SE counter section: use actual built extent for flush portals.
garage=json.loads((tool/'west-garage.json').read_text());frm=garage['frame'];gu=np.array(frm['uWorld']);gv=np.array(frm['vWorld']);gc=np.array(garage['pivot']);gl=frm['long']/2;gb=frm['short']/2
gp=lambda u,v:gc+gu*u+gv*v
a=garage['rectNearU'];b=garage['rectFarU'];r=min(frm['short']*.244,9.78)
g78=union([Polygon([gp(u,v) for u,v in [(a,-gb),(b,-gb),(b,gb),(a,gb)]]),*[Point(gp(-gl+7,gy)).buffer(r,quad_segs=12) for gy in [-gb*.494,gb*.494]]])
buildings=union([h for i,h in houses.items() if i!=IDs['78'] and h.intersects(area)]+[g78])
# Paved forecourt below retail thresholds fills the space between the old conservative outline and the final foot of the facade.
layers['Walk'].append(Polygon([gp(u,v) for u,v in [(b,-gb-1.6),(gl+2,-gb-1.6),(gl+2,gb+1),(b,gb+1)]]))
# real ramp apron meets both circles and remains below the helical deck (never through the ramp, shops or parking wall)
layers['Road'].append(Polygon([gp(u,v) for u,v in [(-gl-2,-gb-2),(-gl+17.4,-gb-2),(-gl+17.4,gb+2),(-gl-2,gb+2)]]))

forbidden=union([roadcut,buildings,union(keptStairs),union(layers['Reserve'])])
used=forbidden
surf={}
# The path remains walkable across aprons, but its visible surfacing terminates flush at the asphalt boundary.
# Do not leave a pale radial strip/tongue printed into the driveway. Walkable graph stays connected.
drivingAprons=union(layers['Road'])
for k in ('CourtWalk','RosePavers'):
 layers[k]=[p.difference(drivingAprons) for p in layers[k]]
priority=['Entry','Rubber','CourtEdge','RosePavers','CourtWalk','Bed','Walk','Road','Sand','FineGravel']
for m in priority:
 g=set_precision(union(layers[m]).intersection(domain).difference(used).buffer(0),.00001)
 surf[m]=g;used=union([used,g])
# Actual road-edge curb only: do not trace arbitrary bounding rectangle boundaries or barricade any walkway, door or road.
curbInterfaces=surf['Road'].boundary
excl=union([roadcut.buffer(.52),buildings.buffer(.95),domain.boundary.buffer(1),union(toeBuffers),union([surf[k] for k in ('Walk','Entry','CourtWalk','RosePavers','Bed')]).buffer(.40)])
curbInterfaces=curbInterfaces.difference(excl)
# Geometry emission: single mesh/material/physics behavior. Global positions emitted in local cell units; no material/mesh per curb or line.
meshes={}; stats={};qaRays=[];plannedRays=[];triA={}
def bucket(mat,solid=True,road=False,group=''):
 key=(group or mat,mat,solid,road)
 if key not in meshes:meshes[key]=[[],[],{}]
 return meshes[key]
def put(t,mat,solid=True,road=False,group=''):
 a,b,c=np.array(t,dtype=float); cross=np.cross(b-a,c-a)
 if np.linalg.norm(cross)<.000003:return
 # Drop sub-millimetre slivers that collapse or reverse sign after float32 cell-space export.
 tf=(np.array(t)-[1024,0,2048]).astype(np.float32).astype(float);qc=np.cross(tf[1]-tf[0],tf[2]-tf[0])
 if np.linalg.norm(qc)<.000003 or qc@cross<=0:return
 v,idx,cache=bucket(mat,solid,road,group)
 for x,y,z in (a,b,c):
  r=tuple(round(float(n),5) for n in (x-1024,y,z-2048,x/2.0,z/2.0))
  k=cache.get(r)
  if k is None:k=cache[r]=len(v);v.append(r)
  idx.append(k)
def coords3(pt,y):return (pt[0],y,pt[1])
def tri2(pts,y,mat,solid,road,group):
 v=list(pts)[:3];t=[coords3(p,y) for p in v]
 if np.cross(np.subtract(t[1],t[0]),np.subtract(t[2],t[0]))[1]<0:t[1],t[2]=t[2],t[1]
 put(t,mat,solid,road,group)
def polys(g):
 if g.geom_type=='Polygon':return [g]
 if hasattr(g,'geoms'):return [p for x in g.geoms for p in polys(x)]
 return []
def lines(g):
 if g.geom_type in ('LineString','LinearRing'):return [g]
 if hasattr(g,'geoms'):return [p for x in g.geoms for p in lines(x)]
 return []
def planar(g,y,mat,solid=True,road=False,group=''):
 # Delaunay-triangulate then partition at all cutlines. Recursion on boundary fragments keeps concavities and any interior holes.
 areaDone=0.
 def tess(p,k):
  nonlocal areaDone
  if p.area<.000008:return
  if len(p.exterior.coords)==4 and not p.interiors:
   tri2(p.exterior.coords,y,mat,solid,road,group);areaDone+=p.area;return
  for t in triangulate(p):
   if t.within(p) or p.covers(t):
    tri2(t.exterior.coords,y,mat,solid,road,group);areaDone+=t.area;continue
   if k>5:continue
   ip=t.intersection(p)
   for frag in polys(ip):
    if frag.area<.000008:continue
    tess(frag,k+1)
 for p in polys(set_precision(g,0)):tess(p,0)
 if abs(areaDone-g.area)>max(.02,g.area*.0001):raise RuntimeError(('coverage',mat,g.area,areaDone))
 return areaDone
def extruded(g,bottom,top,mat,solid,road=False,group=''):
 planar(g,top,mat,solid,road,group)
 for p in polys(g):
  for r in [p.exterior,*p.interiors]:
   co=list(r.coords)
   if (r==p.exterior) != r.is_ccw:co.reverse()
   for a,b in zip(co,co[1:]):
    p0,p1,p2,p3=coords3(a,bottom),coords3(b,bottom),coords3(b,top),coords3(a,top)
    put((p0,p2,p1),mat,solid,road,group);put((p0,p3,p2),mat,solid,road,group)
zBy={'CourtEdge':.075,'Road':.075,'Walk':.075,'Bed':.08,'Entry':.075,'CourtWalk':.075,'RosePavers':.075,'FineGravel':.041,'Sand':.039,'Rubber':.075}
for mat,g in surf.items():
 areaDone=planar(g,zBy[mat],mat,True,mat in ['Road','Walk','CourtWalk','RosePavers','Entry']);stats[mat]=round(areaDone,2)
 cells=sorted(polys(g),key=lambda p:-p.area)
 for pp in cells[:min(12,len(cells))]:
  pt=pp.representative_point();qaRays.append([round(pt.x,4),zBy[mat],round(pt.y,4),mat])
# Visible separation along verges; skip very short fragments; nearby paths remain clear and traversable.
cg=union([l.buffer(.075,quad_segs=2,cap_style=2,join_style=2) for l in lines(curbInterfaces) if l.length>.7])
extruded(cg,.005,.153,'Curb',True)
# primary pedestrian connectors get dropped-curb treatment: no upstanding curb at driveway crossings.
# Sport court: measurable regulation family, scaled into actual footprint rather than imposing full FIBA geometry.
ring=[np.array(p) for p in list(court.exterior.coords)[:-1]];longest=max(range(4),key=lambda j:np.linalg.norm(ring[j-1]-ring[j]));ex=ring[longest]-ring[longest-1];spanX=np.linalg.norm(ex);ex=ex/spanX;ez=np.array([-ex[1],ex[0]]);center=np.array(court.centroid.coords[0]); spanZ=(max((p-center)@ez for p in ring)-min((p-center)@ez for p in ring));hx=spanX/2-.85;hz=spanZ/2-.85
def cu(x,z):return center+ex*x+ez*z
def cl(points,width=.075):return LineString([cu(*p) for p in points]).buffer(width/2,quad_segs=2,cap_style=2,join_style=2)
def ellipse(x,z,r,a0=0,a1=2*pi,n=48):return [(x+r*cos(a0+(a1-a0)*j/n),z+r*sin(a0+(a1-a0)*j/n)) for j in range(n+1)]
mark=[cl([(-hx,-hz),(hx,-hz),(hx,hz),(-hx,hz),(-hx,-hz)]),cl([(0,-hz),(0,hz)]),cl(ellipse(0,0,1.8))]
for side in [-1,1]:
 x=side*hx;xp=x-side*5.15
 mark.append(cl([(x,-2.46),(xp,-2.46),(xp,2.46),(x,2.46)]));mark.append(cl(ellipse(xp,0,1.8,pi/2 if side==1 else -pi/2,pi*1.5 if side==1 else pi/2,22)))
 bpos=x-side*1.20; mark.append(cl(ellipse(bpos,0,6.20,pi/2 if side==1 else -pi/2,pi*1.5 if side==1 else pi/2,35)));mark.append(cl([(x,-6.20),(bpos,-6.20)]));mark.append(cl([(x,6.2),(bpos,6.2)]))
planar(union(mark).intersection(court),.082,'Paint',False,False,'court_worn_lines')
# Tubes with correct surface winding, welded, small section count for hoops/fencing. Collider separate from display when needed.
def tube(a,b,r,mat,sides=5,solid=False,group=''):
 a=np.array(a);b=np.array(b);d=b-a;l=np.linalg.norm(d)
 if l<.0001:return
 d/=l;q=np.cross(d,[0.,1.,0.]);q=np.cross(d,[1.,0.,0.]) if np.linalg.norm(q)<.001 else q;q/=np.linalg.norm(q);t=np.cross(d,q);rs=[r*(cos(2*pi*j/sides)*q+sin(2*pi*j/sides)*t) for j in range(sides)]
 for j,va in enumerate(rs):
  vb=rs[(j+1)%sides];put([a+va,a+vb,b+vb],mat,solid,False,group);put([a+va,b+vb,b+va],mat,solid,False,group)
def c3(x,y,z):
 p=cu(x,z);return np.array([p[0],y,p[1]])
def courtBox(x,y,z,dx,dy,dz,mat,solid=False):
 g=Polygon([cu(x+dx*a*.5,z+dz*b*.5) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
 extruded(g,y-dy*.5,y+dy*.5,mat,solid)
# Open player entrances at opposite corner side, not a closed inaccessible fence. Top/bottom rails + sparse welded wire in a single batched mesh.
for side in [-1,1]:
 x=side*(hx+.74);span=hz+.66
 fx=side*(hx+.18);rx=side*(hx-1.42);bx=side*(hx-1.1)
 tube(c3(fx,.075,0),c3(fx,3.8,0),.087,'CourtPost',8,True);tube(c3(fx,3.15,0),c3(bx,3.70,0),.065,'CourtPost',6)
 courtBox(bx,3.48,0,.065,1.02,1.55,'Board')
 for fromZ,toZ in [(-.28,.28)]:
  for h in [3.1,3.55]:tube(c3(bx-side*.039,h,fromZ),c3(bx-side*.039,h,toZ),.014,'Ring',4)
  for z0 in [fromZ,toZ]:tube(c3(bx-side*.039,3.1,z0),c3(bx-side*.039,3.55,z0),.014,'Ring',4)
 n=18;arr=[c3(rx+.23*cos(2*pi*j/n),3.05,.23*sin(2*pi*j/n)) for j in range(n)]
 for a,b in zip(arr,arr[1:]+arr[:1]):tube(a,b,.017,'Ring',5)
 # Mesh perimeter evidenced by sport image boundary, do not add unsupported logos or colours.
def fenceSpan(a,b,h=2.65):
 u=np.array(a);v=np.array(b);length=np.linalg.norm(v-u);n=max(1,round(length/2.6));vec=v-u
 for j in range(n+1):
  x,z=u+vec*(j/n);tube((x,.07,z),(x,h,z),.045,'CourtPost',5,False)
 for y in [.18,1.35,h-.08]:tube(coords3(u,y),coords3(v,y),.027,'CourtPost',5)
 # Single double-sided alpha-tested wire sheet rather than tens of thousands of tube triangles.
 nm='court_welded_mesh';vs,idc,cache=bucket('MeshWire',False,False,nm);i=len(vs)
 for (x,z),y,ax,ay in [(u,.2,0,0),(v,.2,length,0),(v,h-.08,length,h-.28),(u,h-.08,0,h-.28)]:vs.append((x-1024,y,z-2048,ax,ay))
 idc.extend(i+j for j in [0,1,2,0,2,3])
 # Invisible physics surface with the same gate gap (no collision renderer obstacle at an opening).
 g=LineString([a,b]).buffer(.035,cap_style=2);extruded(g,.08,h-.08,'PhysicsOnly',True)
fenceSpan(cu(-hx-.77,-hz-.7),cu(-hx-.77,hz+.7));fenceSpan(cu(hx+.77,-hz-.7),cu(hx+.77,hz+.7))
fenceSpan(cu(-hx-.77,-hz-.7),cu(hx-3.85,-hz-.7));fenceSpan(cu(hx-2.25,-hz-.7),cu(hx+.77,-hz-.7))
fenceSpan(cu(-hx-.77,hz+.7),cu(-hx+2,hz+.7));fenceSpan(cu(-hx+3.6,hz+.7),cu(hx+.77,hz+.7))
# Two separately observed play areas, NOT equipment from the adjacent fenced kindergarten.
# Sighting rays registered to sand/gravel cutouts. Widths/heights of the upper silhouettes are visual estimates.
# Lower fittings/number of chutes and the precise as-built equipment model are obscured; no imaginary extra chutes or seats.
pu=np.array(W((1,0)))-np.array(W((0,0)));pu/=np.linalg.norm(pu);pv=np.array([-pu[1],pu[0]])
def play3(a,x,y,z):
 p=a+pu*x+pv*z;return np.array([p[0],y,p[1]])
def playbox(a,x,y,z,dx,dy,dz,mat,col=True):
 g=Polygon([tuple((a+pu*(x+dx*k/2)+pv*(z+dz*l/2)).tolist()) for k,l in [(-1,-1),(1,-1),(1,1),(-1,1)]])
 extruded(g,max(.039,y-dy*.5),y+dy*.5,mat,col)
def playbeam(a,x0,y0,z0,x1,y1,z1,r,m,col=False,n=7):
 tube(play3(a,x0,y0,z0),play3(a,x1,y1,z1),r,m,n,col,'play_'+m+('_solid' if col else ''))
def playroof(a,width,length,eave,pitch,mat):
 # sheet and thin folded rim, not a closed house. Stable normals, eaves are visible from child's height.
 prof=[(-width/2,eave),(0,eave+pitch),(width/2,eave)]
 for (x0,y0),(x1,y1) in zip(prof,prof[1:]):
  p0=play3(a,x0,y0,-length*.5);p1=play3(a,x0,y0,length*.5);p2=play3(a,x1,y1,length*.5);p3=play3(a,x1,y1,-length*.5)
  put([p0,p1,p2],mat,True);put([p0,p2,p3],mat,True)
  d=np.array([0,.058,0]);put([p0-d,p2-d,p1-d],mat,True);put([p0-d,p3-d,p2-d],mat,True)
  for b,c in [(p0,p1),(p2,p3),(p1,p2),(p3,p0)]:
   put([b,c,b-d],mat,True);put([c,c-d,b-d],mat,True)
def deck(a,l,w,deckHeight,roof,roofMat,panelMat):
 playbox(a,0,deckHeight-.08,0,l,.16,w,'PlayDeck')
 for x in [-l/2+.074,l/2-.074]:
  for z in [-w/2+.074,w/2-.074]:playbeam(a,x,.055,z,x,roof-.04,z,.044,'Frame',True)
 playroof(a,l+.51,w+.48,roof,.36,roofMat)
 # Observed open sides (do not infill with a solid wall).
 playbox(a,l*.5-.045,deckHeight+.34,.06,.073,.61,w*.74,panelMat)
 for z in [-w/2,w/2]:playbeam(a,-l/2,deckHeight+.61,z,l/2,deckHeight+.61,z,.029,'Frame')
def slantedPanel(a,xa,ya,xb,yb,z,w,mat):
 P=[play3(a,xa,ya,z-w/2),play3(a,xa,ya,z+w/2),play3(a,xb,yb,z+w/2),play3(a,xb,yb,z-w/2)]
 if np.cross(P[1]-P[0],P[2]-P[0])[1]<0:P.reverse()
 b=np.array([0,.065,0]);put([P[0],P[1],P[2]],mat,True);put([P[0],P[2],P[3]],mat,True)
 for i in range(4):
  u=P[i];v=P[(i+1)%4];put([v,u,v-b],mat,True);put([u,u-b,v-b],mat,True)
central1=np.array(W((489,367)));central2=np.array(W((495,362)));crossbar=np.array(W((461,368)));south=np.array(W((462,586)))
deck(central1,1.3,1.25,1.05,2.38,'PlayBlue','PlayRed')
deck(central2,1.10,1.05,.72,1.94,'PlayRed','PlayRed')
# Yellow sloping panel is visible to the right of the blue tower; its hidden lower mechanism isn't asserted to be a slide.
slantedPanel(central1,.60,1.05,1.94,.34,.12,.43,'PlayGold')
for xx in [-1.4,1.4]:
 playbeam(crossbar,xx,.055,0,xx,2.08,0,.052,'PlayBlue',True)
playbeam(crossbar,-1.45,2.10,0,1.45,2.10,0,.058,'PlayBlue',True)
deck(south,1.42,1.28,.97,2.28,'PlayGreen','PlayGold')
# Adjacent reddish open element with dark uprights, as seen in the 185-degree panorama.
for xx in [-.82,-2.05]:
 for zz in [-.42,.42]:
  playbeam(south,xx,.055,zz,xx,1.48,zz,.044,'Frame',True)
for zz in [-.42,.42]:
 playbeam(south,-2.10,1.45,zz,-.74,1.45,zz,.039,'PlayRed')
 playbeam(south,-2.10,.95,zz,-.80,.95,zz,.038,'PlayRed')
playbox(south,-1.47,.72,0,1.35,.095,.85,'PlayDeck')
for tag,pos,z in [('central_blue_tower',central1,2.75),('central_low_red_tower',central2,2.31),('central_blue_frame',crossbar,2.15),('southern_green_tower',south,2.65)]:
 plannedRays.append([round(float(pos[0]),3),z,round(float(pos[1]),3),tag])
(qa/'landmark-rays.json').write_text(json.dumps(plannedRays))

stats['curb_length_m']=round(sum(l.length for l in lines(curbInterfaces) if l.length>.7),1);stats['pitch_m']=[round(spanX,2),round(spanZ,2)]
def ss(f,s):
 bb=s.encode('utf-8');f.write(struct.pack('<H',len(bb))+bb)
with (res/'Shakhterov7684Yard.bytes').open('wb') as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(meshes)))
 for (group,mat,solid,road),(vs,idx,_) in meshes.items():
  ss(f,'Q76_'+group+('_solid' if mat=='CourtPost' and solid else ''));ss(f,mat);ss(f,'');f.write(struct.pack('<BBII',solid,road,len(vs),len(idx)));f.write(np.array(vs,dtype='<f4').tobytes());f.write(np.array(idx,dtype='<u4').tobytes())
stats.update(meshes=len(meshes),triangles=sum(len(v[1])//3 for v in meshes.values()),colliderGroups=sum(1 for g in meshes if g[2]),sockets=len(sockets),guardRoadIds=[str(r[0]) for r in rr if r[3].intersects(domain)])
(qa/'stats.json').write_text(json.dumps(stats,indent=2));(qa/'rays.json').write_text(json.dumps(qaRays));(qa/'sockets.json').write_text(json.dumps(sockets,ensure_ascii=False,indent=2));print(json.dumps(stats,ensure_ascii=False))
# Plan QA truth of authored polygons, independent of in-engine rasterization.
im=satPlan();d=ImageDraw.Draw(im,'RGBA')
for mat,g in surf.items():
 color={'CourtEdge':(100,160,169,255),'Road':(55,70,94,115),'CourtWalk':(255,235,150,155),'Walk':(203,231,236,190),'Bed':(215,215,215,165),'Entry':(230,110,60,220),'RosePavers':(225,129,114,200),'FineGravel':(160,164,159,165),'Sand':(226,202,150,170),'Rubber':(126,40,44,132)}[mat]
 for p in polys(g):
  for e in [p.exterior,*p.interiors]:d.line([S(pt) for pt in e.coords],fill=color,width=2)
im.save(qa/'coverage.jpg')
