"""Editable Blender source + packed Unity meshes. Built on Artem's two exact manual avenue axes."""
from pathlib import Path
import bpy, json, math, random, struct, sys
from mathutils import Vector
import bmesh
from math import sin,cos,pi,sqrt,ceil
HERE=Path(__file__).resolve().parent
# The pre-existing Blender blockout is the measured baseline. Apply our precise
# reservation fit to its original vertex groups after developing its UVs.
import runpy
reservation=runpy.run_path(str(HERE/'raduga_reservation.py'))
D=json.loads((HERE/'raduga_stage_source.json').read_text())
L=D['length'];L1=D['length1'];H=D['manual_roads'][0]['width']/2;MED=5.2348056/2
random.seed(428)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials):
 if m.users==0:bpy.data.materials.remove(m)
# Colors are native authored approximations; no panorama imagery.
PAL={
 'Road':(.27,.27,.25),'Walk':(.37,.37,.35),'Curb':(.55,.53,.48),'CurbRose':(.53,.36,.33),
 'Grass':(.25,.36,.15),'Pavers':(.52,.48,.42),'Bed':(.52,.52,.49),'Groove':(.16,.16,.15),
 'Rail':(.54,.56,.58),'Paint':(.84,.83,.75),'Yellow':(.99,.74,.07),'Dark':(.12,.13,.13),
 'Steel':(.42,.45,.46),'White':(.83,.82,.77),'LeafA':(.27,.40,.12),'LeafB':(.17,.30,.095),
 'LeafC':(.38,.47,.16),'Bark':(.26,.18,.11),'Facade':(.66,.62,.52),'FacadeLight':(.80,.77,.68),
 'Panel':(.49,.46,.39),'Brick':(.43,.25,.18),'GlassBlue':(.18,.27,.31),'GlassDark':(.075,.12,.15),
 'Glass':(.36,.48,.51),'Roof':(.24,.25,.24),'SignBlue':(.035,.18,.55),'SignRed':(.78,.045,.045),
 'Amber':(.96,.41,.035),'CarSilver':(.52,.59,.63),'CarBlue':(.06,.18,.30),'CarRed':(.52,.06,.035),
 'CarWhite':(.83,.84,.83),'CarBlack':(.09,.10,.11),'Rubber':(.035,.035,.035),'Wood':(.38,.24,.13)
}
def mat(name):
 m=bpy.data.materials.new(name);m.diffuse_color=(*PAL[name],1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*PAL[name],1)
 p.inputs['Roughness'].default_value=.84 if name in ['Road','Walk','Grass','Pavers','Bed','Brick'] else .5
 if name in ['Road','Walk','Pavers','Bed','Curb','CurbRose','Facade','Brick','Grass','Bark']:
  nodes=m.node_tree.nodes; links=m.node_tree.links; tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=35 if name=='Road' else 21
  tex.inputs['Detail'].default_value=3.0; tex.inputs['Roughness'].default_value=.75
  coord=nodes.new('ShaderNodeTexCoord');links.new(coord.outputs['Geometry'] if 'Geometry' in coord.outputs else coord.outputs['Object'],tex.inputs['Vector'])
  ramp=nodes.new('ShaderNodeValToRGB'); c=PAL[name];factor=.12 if name=='Road' else .18
  ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*[max(.0,x*(1-factor)) for x in c],1)
  ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*[min(1,x*(1+factor)) for x in c],1)
  links.new(tex.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs['Color'],p.inputs['Base Color'])
  bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.012;links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],p.inputs['Normal'])
 if name in ['Steel','Rail','CarSilver']:p.inputs['Metallic'].default_value=.62;p.inputs['Roughness'].default_value=.31
 if name.startswith('Car'):p.inputs['Roughness'].default_value=.25;p.inputs['Metallic'].default_value=.25
 if name in ['GlassDark','GlassBlue','Glass']:p.inputs['Metallic'].default_value=.20;p.inputs['Roughness'].default_value=.20
 return m
MAT={k:mat(k)for k in PAL}
B={}
def batch(n,m,solid=False,road=False,house=''):
 k=(n,m,solid,road,house)
 if k not in B:B[k]=[[],[],[]]
 return B[k]
def face(n,m,pts,solid=False,road=False,house='',smooth=False):
 v,f,sm=batch(n,m,solid,road,house);a=len(v);v.extend([tuple(x)for x in pts]);f.append(tuple(range(a,len(v))));sm.append(smooth)
def strip(n,m,rows,solid=False,road=False,house='',smooth=False):
 v,f,sm=batch(n,m,solid,road,house);base=len(v);k=len(rows[0]);v.extend(p for row in rows for p in row)
 for i in range(len(rows)-1):
  for j in range(k-1):
   a=base+i*k+j; inds=(a,a+k,a+k+1,a+1)
   q0,q1,q2=(Vector(v[b])for b in inds[:3]);norm=(q1-q0).cross(q2-q0)
   if norm.length<1e-8:continue
   if m in ['Road','Walk','Curb','CurbRose','Grass','Pavers','Bed','Groove','Rail','Paint','Yellow','Glass'] and norm.z<0:inds=tuple(reversed(inds))
   f.append(inds);sm.append(smooth)
def box(n,m,x,y,z,w,d,h,angle=0,solid=False,road=False,house=''):
 c=cos(angle);s=sin(angle);pts=[(x+u*c-v*s,y+u*s+v*c,z+zz)for zz in (-h/2,h/2) for u,v in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,m,[pts[i]for i in f],solid,road,house)
def rod(n,m,a,b,r1,r2=None,facets=9,solid=False,house=''):
 a,b=Vector(a),Vector(b);r2=r1 if r2 is None else r2;d=b-a
 if d.length<.0001:return
 d.normalize();u=d.orthogonal().normalized();v=d.cross(u)
 ring=lambda p,r:[p+u*r*cos(j*2*pi/facets)+v*r*sin(j*2*pi/facets)for j in range(facets)]
 aa,bb=ring(a,r1),ring(b,r2)
 face(n,m,list(reversed(aa)),solid,False,house)
 face(n,m,bb,solid,False,house)
 for j in range(facets):k=(j+1)%facets;face(n,m,[aa[j],aa[k],bb[k],bb[j]],solid,False,house,True)
def rounded_polygon(poly,radius):
 out=[]
 for i,p in enumerate(poly):
  prev=Vector(poly[i-1]);v=Vector(p);nxt=Vector(poly[(i+1)%len(poly)])
  a=prev-v;b=nxt-v
  f=min(radius,a.length*.38,b.length*.38)
  if f<.01:out.append(tuple(v));continue
  p0=v+a.normalized()*f;p1=v+b.normalized()*f
  for u in vals(0,1,.09):
   q=(1-u)**2*p0+2*(1-u)*u*v+u*u*p1
   out.append(tuple(q))
 return out
def slab(n,m,poly,z,solid=False,road=False,house='',radius=0):
 if radius:poly=rounded_polygon(poly,radius)
 # CCW in Blender XY is upward; explicit Unity export reverses handedness.
 area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
 if area<0:poly=list(reversed(poly))
 face(n,m,[(a,b,z)for a,b in poly],solid,road,house)
def clamp(v,a,b):return max(a,min(b,v))
def smooth(a,b,t):
 u=clamp((t-a)/(b-a),0,1);return u*u*(3-2*u)
def lin(a,b,t):return a+(b-a)*t
def vals(a,b,step=1.):
 N=max(1,ceil((b-a)/step));return [lin(a,b,i/N)for i in range(N+1)]
# stage-local x is east relative to the avenue; y is north, t grows south.
# Last 12m transition to measured local OSM axes; start matches the exact legacy socket.
def shift(side,t):return (.47655 if side>0 else -.38038)*smooth(L-13,L,t)
def outer(side,t):return side*H+shift(side,t)
def inner(side,t):return side*MED+shift(side,t)
def split(side,t):return (outer(side,t)+inner(side,t))*.5
def crown(x,t,side):return .075+(.041*(1-abs(x-split(side,t))/4.5))*(smooth(0,7,t)*(1-smooth(L-8,L,t)))
def roadpt(x,t,h=.075):return (x,-t,h)
for side,tag in [(1,'east'),(-1,'west')]:
 rows=[]
 for t in vals(0,L,.6):
  xs=[inner(side,t),split(side,t),outer(side,t)]
  xs=sorted(xs);rows.append([roadpt(x,t,crown(x,t,side))for x in xs])
 strip('road_'+tag,'Road',rows,True,True)
 for t in range(2,int(L)-1,9):
  rows=[]
  for u in vals(t,min(t+3,L-1),.5):
   x=split(side,u);h=crown(x,u,side)+.0045
   rows.append([roadpt(x-.067,u,h),roadpt(x+.067,u,h)])
  strip('paint_lanes','Paint',rows)
 for j in (-1,1):
  rows=[]
  for t in vals(0,L,.8):
   x=(inner(side,t)+side*.22 if j<0 else outer(side,t)-side*.23)
   # Do not draw solid curb line across the two observed eastern entrances or
   # the west open parking frontage. Median line stays continuous.
   if j>0 and ((side>0 and (17<t<31 or 156<t<178 or 86<t<144)) or(side<0 and 45<t<210)):
    if len(rows)>1:strip('paint_edges','Paint',rows)
    rows=[];continue
   h=crown(x,t,side)+.0045;rows.append([roadpt(x-.052,t,h),roadpt(x+.052,t,h)])
  if len(rows)>1:strip('paint_edges','Paint',rows)
 # continuous shallow gutter.
 rows=[[roadpt(outer(side,t)-side*.26,t,.079),roadpt(outer(side,t),t,.079)]for t in vals(0,L)]
 strip('gutter','Curb',rows)
# Median base, jointed concrete slabs with a narrow grassy seam; never leave collision holes.
rows=[[roadpt(inner(-1,t),t,.052),roadpt(inner(1,t),t,.052)]for t in vals(0,L)]
strip('median_foundation','Grass',rows,True,True)
for a,b in zip(vals(0,L,.95),vals(0,L,.95)[1:]):
 # Small individual concrete pavers on a continuous foundation.
 for j in range(8):
  rows=[]
  for t in (a+.014,b-.014):
   lo=inner(-1,t);hi=inner(1,t)
   x0=lin(lo,hi,j/8)+.014;x1=lin(lo,hi,(j+1)/8)-.014
   rows.append([roadpt(x0,t,.068),roadpt(x1,t,.068)])
  strip('median_slabs','Bed' if (j+int(a))%5 else 'Pavers',rows,False,False)
# Existing track centres +/-1.24 at seam. Use actual r3 open track geometry
# south of the endpoint; here a continuous four-rail tram reservation.
for o in [-2,-.48,.48,2]:
 def rx(t):
  # widening median fades gently towards original source axes at southern join
  return o+(.5355898 if o>0 else .1991112)*smooth(L-13,L,t)
 strip('rail_grooves','Groove',[[roadpt(rx(t)-.09,t,.074),roadpt(rx(t)+.09,t,.074)]for t in vals(0,L,.5)])
 strip('four_continuous_rails','Rail',[[roadpt(rx(t)-.0325,t,.104),roadpt(rx(t)+.0325,t,.104)]for t in vals(0,L,.5)])
 for t in vals(0,L,4.)[:-1]:
  pass
# The 2025 southern panoramas show an open paved reservation, without a long barrier.
# East frontage. Rounded entrances are a single polygonal apron joined to the road;
# no separate path strip crossing the paved throat. The lip rounds on analytic quarter circle.
def bay(t):return 2.45*smooth(86,96,t)*(1-smooth(132,144,t))
def verge_e(t):
 # match old 2.2m at northern end, gradually approach main sidewalk at bus stop.
 v=lin(2.2,3.15,smooth(0,12,t))
 v=lin(v,.18,smooth(183,204,t))
 v=lin(v,2.2,smooth(223,L,t));return v
def walkway_e(t):return lin(3.2,2.7,smooth(0,12,t))
def walk_offset(side,t,h=0):return outer(side,t)+side*h+(bay(t) if side>0 else 0)
gaps=[(24.1,3.8,3.5,29.74),(167.0,3.4,4.7,37.5)]
def gap_width(g,h):
 c,w,r,d=g
 return w+r-sqrt(max(0,r*r-(max(0,r-h))**2)) if h<r else w
def eastx(t,h):return outer(1,t)+bay(t)+h
def hrow(a,b,ha,hb,z,n,m,solid=True,road=True):
 # a,b are neighbouring gap tuples or None; boundary varies with cross-section.
 rows=[]
 N=max(3,ceil(((L if b is None else b[0])-(0 if a is None else a[0]))/.8))
 for j in range(6):
  u=j/5
  def h(t):return lin(ha(t),hb(t),u)
  aa=0 if a is None else a[0]+gap_width(a,0 if n=='east_curb' else h(a[0]))
  bb=L if b is None else b[0]-gap_width(b,0 if n=='east_curb' else h(b[0]))
  if bb-aa<.05:return
  row=[]
  for k in range(N+1):
   t=lin(aa,bb,k/N);row.append(roadpt(eastx(t,h(t)),t,z(t)))
  rows.append(row)
 # rows run in lateral direction; mesh's front faces checked in exporter.
 strip(n,m,rows,solid,road)
# main road bay apron: exact pavement strip from outside lane to smoothly tapered bay.
strip('east_parking_bay','Road',[[roadpt(outer(1,t),t,.075),roadpt(outer(1,t)+bay(t),t,.075)]for t in vals(85,145,.4)],True,True)
for a,b in zip([None]+gaps,gaps+[None]):
 hrow(a,b,lambda t:0,lambda t:.18,lambda t:.21,'east_curb','CurbRose',True,True)
 hrow(a,b,lambda t:.18,lambda t:.18+verge_e(t),lambda t:.185,'east_verge','Grass',True,True)
 hrow(a,b,lambda t:.18+verge_e(t),lambda t:.18+verge_e(t)+walkway_e(t),lambda t:.19,'east_walk','Walk',True,True)
 # fine curb face follows the edge, including bay curve.
 t0=0 if a is None else a[0]+gap_width(a,0)
 t1=L if b is None else b[0]-gap_width(b,0)
 for u,v in zip(vals(t0,t1,.7),vals(t0,t1,.7)[1:]):
  x1=eastx(u,0);x2=eastx(v,0)
  face('east_curb','CurbRose',[(x1,-u,.075),(x2,-v,.075),(x2,-v,.21),(x1,-u,.21)],True,True)
for g in gaps:
 c,w,r,depth=g;hmax=depth-outer(1,c);rows=[]
 for h in vals(0,hmax,.25):
  w0=gap_width(g,h)
  # first throat ends on old OSM service road (width 3.5), second on parking.
  if c<50:w0=lin(w0,1.75,smooth(max(r,hmax-5),hmax,h))
  rows.append([roadpt(eastx(c-w0,h),c-w0,.075),roadpt(eastx(c+w0,h),c+w0,.075)])
 strip('driveway_east','Road',rows,True,True)
 # Exact tangent fillet: curb inner boundary joins the straight curb
 # at h=0, outer edge is displaced into the verge. Continuous shared vertices,
 # equal 0.21 m top height and capped throat end (no slit/step).
 for ss in (-1,1):
  points=[]
  for ang in vals(0,pi/2,.055):
   h=r*(1-cos(ang));t=c+ss*(w+r-r*sin(ang));points.append(Vector((eastx(t,h),-t,.21)))
  tang0=points[1]-points[0];initial=Vector((-tang0.y,tang0.x,0)).normalized()
  sign=1 if initial.x>0 else -1
  rows=[]
  for i,q in enumerate(points):
   if i==0:normal=Vector((1,0,0))
   elif i==len(points)-1:normal=Vector((0,-ss,0))
   else:
    tangent=points[i+1]-points[i-1];normal=Vector((-tangent.y,tangent.x,0)).normalized()*sign
   outerq=q+normal*.18
   rows.append([tuple(q),tuple(outerq)])
  strip('rounded_driveway_curbs','CurbRose',rows,True,True)
  for a,b in zip(rows,rows[1:]):
   p0,p1=Vector(a[0]),Vector(a[1]);q0,q1=Vector(b[0]),Vector(b[1])
   face('rounded_driveway_curbs','CurbRose',[p0-Vector((0,0,.135)),q0-Vector((0,0,.135)),q0,p0],True,True)
   face('rounded_driveway_curbs','CurbRose',[p1-Vector((0,0,.025)),p1,q1,q1-Vector((0,0,.025))],True,True)
  a,b=map(Vector,rows[-1]);face('rounded_driveway_curbs','CurbRose',[a-Vector((0,0,.135)),a,b,b-Vector((0,0,.135))],True,True)
# West side: open parking frontage rather than invented grass strip; blend from the old seam.
def parking_width(t):
 return 32*smooth(45,76,t)*(1-smooth(188,220,t))
def west_lip(t):return .19*(1-smooth(48,68,t)+smooth(170,194,t)) if 48<t<194 else .19
# West verge and pavement. Smooth, single continuous apron from lane edge to facade.
rows=[]
for t in vals(0,L,.55):
 p=parking_width(t);edge=outer(-1,t)
 rows.append([roadpt(edge,t,.075),roadpt(edge-2.2-p,t,.075 if p>2 else .11)])
strip('west_parking_apron','Road',rows,True,True)
# Short intact green strips near both ends, curb heights deliberately taper.
for t0,t1 in [(0,55),(212,L)]:
 rows=[];rows2=[];rows3=[]
 for t in vals(t0,t1,.5):
  edge=outer(-1,t);fade=min(1,(55-t)/9 if t0==0 else (t-212)/9)
  fade=clamp(fade,0,1);grass=2.2*fade
  rows.append([roadpt(edge,t,.075+.115*fade),roadpt(edge-.18,t,.075+.115*fade)])
  rows2.append([roadpt(edge-.18,t,.17),roadpt(edge-.18-grass,t,.17)])
  rows3.append([roadpt(edge-.18-grass,t,.19),roadpt(edge-.18-grass-3.2,t,.19)])
 strip('west_curb','CurbRose',rows,True,True);strip('west_verge','Grass',rows2,True,True);strip('west_walk','Walk',rows3,True,True)
 for a,b in zip(rows,rows[1:]):
  pa=a[0];pb=b[0]
  face('west_curb','CurbRose',[(pa[0],pa[1],.075),(pb[0],pb[1],.075),pb,pa],True,True)
# Frontage sidewalk at shop side, continuous stone surface and gently curving approach.
rows=[]
for t in vals(51,214,.6):
 edge=outer(-1,t)-2.5-parking_width(t)
 rows.append([roadpt(edge,t,.12),roadpt(edge-3.0,t,.17)])
strip('west_shop_walk','Pavers',rows,True,True)
for a,b in zip(vals(90,155,.53),vals(90,155,.53)[1:]):
 for j in range(7):
  x0=-43.84-j*.50-.015;x1=x0-.47
  slab('shop_pavement_tiles','Bed' if j%3 else 'Pavers',[(x0,-a-.012),(x1,-a-.012),(x1,-b+.012),(x0,-b+.012)],.397,False)

# Slightly raised paved retail approach alongside the observed storefront frontage.
# Red low wall, broad steps, ramps and simple grey handrails.
podium=[(-43.8,-90),(-47.5,-90),(-47.5,-155),(-43.8,-155)]
slab('shop_podium','Pavers',podium,.39,True,False)
for a,b in [(90,100),(107,130),(138,155)]:
 box('shop_podium','CurbRose',-43.9,-(a+b)/2,.195,.22,b-a,.39,solid=True)
 rod('shop_railings','Steel',(-43.9,-a,.39),(-43.9,-a,1.12),.027,facets=7)
 for t in vals(a,b,1.8):
  rod('shop_railings','Steel',(-43.9,-t,.39),(-43.9,-t,1.12),.022,facets=7)
 for h in (.82,1.12):rod('shop_railings','Steel',(-43.9,-a,h),(-43.9,-b,h),.025,facets=7)
for t in (103.5,134):
 for j in range(3):box('shop_steps','Pavers',-42.7-j*.42,-t,(j+1)*.063,.45,3.8,(j+1)*.126,solid=True)
 # Short ramp from existing parking plane.
 strip('shop_ramp','Pavers',[[(-40.5,-t-2.2,.075),(-40.5,-t-1.0,.075)],
                             [(-43.8,-t-2.2,.39),(-43.8,-t-1.0,.39)]],True)
# Local parking #50 and diagonal connection to shelter. Use low aprons, actual OSM positions.
slab('east_shop_parking','Road',[(32,-161),(52,-160),(57,-194),(57,-214),(32,-214),(28,-190),(28,-177)],.072,True,radius=3.0)
# Stop plaza joins continuous sidewalk to parking, with a lowered outer ramp.
rows=[]
for t in vals(194,226,.6):
 fade=smooth(194,200,t)*(1-smooth(220,226,t))
 inner_x=eastx(t,.18+verge_e(t)+walkway_e(t))
 outer_x=lin(inner_x+0.15,32,fade)
 rows.append([roadpt(inner_x,t,.19),roadpt(lin(inner_x,outer_x,.82),t,.18),roadpt(outer_x,t,.075)])
strip('east_stop_plaza','Walk',rows,True,True)
strip('east_diagonal_walk','Walk',[[roadpt(x-.9,t,.169),roadpt(x+.9,t,.169)]for t,x in [(185,18),(189,20),(194,24),(199,27)]],True)
# Fence of the technical school: black vertical rods, smooth stepped gates.
def fence(n,x,t0,t1,step=2.05):
 spans=vals(t0,t1,step)
 for t in spans:
  box(n,'Curb',x,-t,.17,.26,.26,.26)
  box(n,'Dark',x,-t,.87,.082,.082,1.42)
  box(n,'Dark',x,-t,1.60,.112,.112,.055)
 for a,b in zip(spans,spans[1:]):
  for h in (.28,1.47):box(n,'Dark',x,-(a+b)/2,h,.043,b-a-.07,.055)
  for t in vals(a+.13,b-.13,.17):
   box(n,'Dark',x,-t,.88,.023,.023,1.16)
   box(n,'Dark',x,-t,1.475,.031,.031,.04)
for a,b in [(39,74),(83,155)]:
 fence('college_fence',20.5,a,b)
# Gate and small raised barrier, observed on opposite side of west entrance.
# Two open black framed gate leaves, hinge hardware and red-white barrier.
# Join the exact same sidewalk edge and height: no grass slit or coplanar overlap.
gate_walk_edge=eastx(74,.18+verge_e(74)+walkway_e(74))
slab('college_entry','Walk',[(gate_walk_edge,-72.8),(25.2,-72.8),(25.8,-84.5),(gate_walk_edge,-84.5)],.19,True,radius=.8)
for t in (74,83):
 box('college_gate','Curb',20.5,-t,.2,.34,.34,.34)
 box('college_gate','Dark',20.5,-t,.93,.14,.14,1.55)
 box('college_gate','Dark',20.5,-t,1.73,.19,.19,.07)
 for h in (.51,1.39):rod('college_gate','Steel',(20.5,-t,h),(20.68,-t,h),.025,facets=8)
 # approximately open inward, so no fictitious blockage of the approach.
 sx=1;sy=-1 if t==74 else 1
 ax,ay=20.62,-t;bx,by=ax+3.1,ay+sy*.74
 angle=math.atan2(by-ay,bx-ax);distance=math.hypot(bx-ax,by-ay)
 for z in (.3,1.57):box('college_gate','Dark',(ax+bx)/2,(ay+by)/2,z,distance,.06,.062,angle)
 for k in range(16):
  u=k/15;x=lin(ax,bx,u);y=lin(ay,by,u)
  box('college_gate','Dark',x,y,.94,.045 if k in (0,15)else .023,.055 if k in (0,15)else .023,1.23)
box('barrier','Amber',21.0,-81,.62,.42,.45,1.12)
rod('barrier','White',(21,-81,1.14),(21,-76,1.14),.055,facets=8)
for t in (77,78.4,79.8):box('barrier','SignRed',21,-t,1.14,.11,.44,.11)
# Shelter with an exact curved translucent roof, metal columns, bench and real stop symbol.
def arc_roof(n,x,t,w=4.8,depth=1.65):
 # oriented front/back towards carriageway; curved across depth.
 rows=[]
 for v in vals(-depth/2,depth/2,.09):
  h=2.58+.32*(1-(2*v/depth)**2)
  rows.append([(x+v,-t-w/2,h),(x+v,-t+w/2,h)])
 strip(n,'Glass',rows)
 for y in (-t-w/2,-t+w/2):
  pts=[(x+v,y,2.58+.32*(1-(2*v/depth)**2))for v in vals(-depth/2,depth/2,.08)]
  for a,b in zip(pts,pts[1:]):rod(n,'Steel',a,b,.037,facets=7)
def shelter(t,x):
 n='bus_shelter'
 for y in (-t-2.25,-t+2.25):
  for dx in (-.70,.70):rod(n,'Steel',(x+dx,y,.18),(x+dx,y,2.52),.06,facets=9)
 arc_roof(n,x,t)
 for i in range(8):
  box(n,'Panel',x+.70,-t-2.05+i*.58,1.40,.065,.55,2.05)
 box(n,'Steel',x+.15,-t,1.1,.08,4.5,.06)
 for i in range(4):box(n,'Wood',x+.28+i*.115,-t,.68,.10,4.35,.055)
 for y in (-t-1.6,-t+1.6):box(n,'Steel',x+.48,y,.39,.45,.055,.55)
 for h in (1.0,1.11,1.22):box(n,'Wood',x+.67,-t,h,.055,4.35,.075)
shelter(209,15.1)
def sign(t,x,kind,side=1,h=2.55):
 n='sign_'+kind
 rod(n,'Steel',(x,-t,.04),(x,-t,h+.45),.035,facets=9)
 # orient signs toward oncoming traffic; models have signs on both faces for readability.
 y=-t
 if kind=='no_stop':
  for ss in (-1,1):
   face(n,'SignRed',[(x+.34*cos(a),y+ss*.04,h+.34*sin(a))for a in vals(0,2*pi,pi/18)[:-1]])
   face(n,'SignBlue',[(x+.275*cos(a),y+ss*.052,h+.275*sin(a))for a in vals(0,2*pi,pi/18)[:-1]])
   rod(n,'SignRed',(x-.18,y+ss*.066,h-.18),(x+.18,y+ss*.066,h+.18),.034,facets=6)
   rod(n,'SignRed',(x+.18,y+ss*.066,h-.18),(x-.18,y+ss*.066,h+.18),.034,facets=6)
 else:
  box(n,'SignBlue',x,y,h,.66,.07,.69)
  if kind=='bus':
   for face_side in (-1,1):
    box(n,'White',x,y+face_side*.048,h,.46,.018,.48);box(n,'Dark',x,y+face_side*.062,h+.02,.32,.017,.24)
    box(n,'Dark',x-.09,y+face_side*.064,h-.12,.075,.016,.075);box(n,'Dark',x+.09,y+face_side*.064,h-.12,.075,.016,.075)
  elif kind=='parking':
   for h0 in (-.19,.08,.2): box(n,'White',x+.02,y-.052,h+h0,.25,.018,.047)
   box(n,'White',x-.14,y-.052,h,.05,.018,.39);box(n,'White',x+.16,y-.052,h+.135,.05,.018,.15)
  elif kind=='lanes':
   for dx in (-.17,.17):
    box(n,'White',x+dx,y-.052,h-.05,.055,.016,.37);face(n,'White',[(x+dx-.09,y-.064,h+.08),(x+dx+.09,y-.064,h+.08),(x+dx,y-.064,h+.23)])
sign(214,13.2,'bus',h=2.75)
sign(16,12.9,'no_stop')
sign(143,-22,'parking')
sign(153,-13.5,'lanes',h=2.95)
sign(153,-13.5,'no_stop',h=2.12)
# Yellow zigzag on the same curbside lane, not a fictional bus bay.
zz=[]
for i in range(15):
 t=198+i*1.45;x=outer(1,t)-(.62 if i%2==0 else 1.65);zz.append((x,-t,.091))
for a,b in zip(zz,zz[1:]):
 v=Vector(b)-Vector(a);n=Vector((-v.y,v.x,0)).normalized()*.0725
 face('stop_zigzag','Yellow',[Vector(a)+n,Vector(a)-n,Vector(b)-n,Vector(b)+n])
# Tall two-arm streetlights, lamps and contact supports, not unsupported floating wires.
def lamp(t,x):
 n='avenue_lamps'
 box(n,'Curb',x,-t,.11,.48,.48,.22)
 rod(n,'Steel',(x,-t,.2),(x,-t,8.15),.13,.072,facets=12,solid=True)
 for side in (-1,1):
  pts=[(x+side*2.15*u*u,-t,8.05+1.3*sin(u*pi/2))for u in vals(0,1,.1)]
  for a,b in zip(pts,pts[1:]):rod(n,'Steel',a,b,.05,.038,facets=8)
  a=pts[-1];box(n,'Dark',a[0],a[1],a[2]-.06,.75,.30,.14);box(n,'White',a[0],a[1],a[2]-.137,.59,.24,.018)
for t in (31,74,114,155,185,227):lamp(t,outer(-1,t)-.75)
for t in (47,96,146,190,224):
 lamp(t,outer(1,t)+bay(t)+.85)
 # transverse traction support lines over the four rails; the wires hang lower.
 for side in (-1,1):
  x=outer(side,t)+side*.85
  rod('contact_poles','Steel',(x,-t,.18),(x,-t,6.45),.067,.045,facets=8)
 rod('contact_spans','Dark',(outer(-1,t)-.85,-t,6.4),(outer(1,t)+.85,-t,6.4),.018,facets=6)
 for x in (-1.24,1.24):rod('contact_spans','Dark',(x,-t,6.4),(x,-t,5.8),.012,facets=6)
for x in (-1.24,1.24):
 for a,b in zip(vals(0,L,5),vals(0,L,5)[1:]):rod('contact_wires','Dark',(x,-a,5.8),(x,-b,5.8),.018,facets=6)
# Irregular deciduous trees with branch geometry and several foliage shades.
def sph(n,m,p,r,scales,seed):
 rng=random.Random(seed);x,y,z=p;N=12;M=7
 rings=[]
 for i in range(1,M):
  ph=pi*i/M;row=[]
  for j in range(N):
   th=2*pi*j/N;jit=rng.uniform(.88,1.13)*r
   row.append((x+jit*scales[0]*sin(ph)*cos(th),y+jit*scales[1]*sin(ph)*sin(th),z+jit*scales[2]*cos(ph)))
  rings.append(row)
 for i in range(len(rings)-1):
  for j in range(N):face(n,m,[rings[i][j],rings[i][(j+1)%N],rings[i+1][(j+1)%N],rings[i+1][j]],smooth=True)
 for j in range(N):
  face(n,m,[(x,y,z+r*scales[2]),rings[0][j],rings[0][(j+1)%N]],smooth=True)
  face(n,m,[(x,y,z-r*scales[2]),rings[-1][(j+1)%N],rings[-1][j]],smooth=True)
def tree(x,t,h,seed):
 rng=random.Random(seed);n='street_trees';y=-t
 rod(n,'Bark',(x,y,.15),(x+.09,y-.10,h*.78),.14,.045,facets=10)
 rod(n,'White',(x,y,.16),(x+.008,y,.92),.151,.115,facets=10)
 for i in range(6):
  th=i*2*pi/6+rng.uniform(-.35,.35);rr=h*rng.uniform(.13,.21)
  a=(x,y,h*rng.uniform(.37,.54));b=(x+rr*cos(th),y+rr*sin(th),h*rng.uniform(.68,.87))
  rod(n,'Bark',a,b,.068,.018,facets=7)
  for j in range(6):
   pt=(b[0]+rng.uniform(-1.6,1.6),b[1]+rng.uniform(-1.6,1.6),b[2]+rng.uniform(-.9,1.5))
   sph(n,rng.choice(['LeafA','LeafB','LeafC']),pt,h*rng.uniform(.095,.145),(1.15,1.0,1.1),rng.randrange(100000))
 sph(n,'LeafA',(x+.3,y,h*.91),h*.17,(1,1,1.1),seed+1)
# No placed trees or shrubs: Artem wants vegetation handled later with his own library.
# No vehicles or buildings: user will build/position those separately.
# Continuation visible outside the scoped stage, only in Blender previews.
# Axes and widths come from existing base carriageways. Never export these context faces.
for ident in ('258312743936','1363121982464','222115135488','258312744960'):
 r=D['road_refs'].get(ident)
 if r is None:continue
 pts=r['points']
 for a,b in zip(pts,pts[1:]):
  ta,tb=-a[1],-b[1]
  lo=max(min(ta,tb),L);hi=min(max(ta,tb),L+90)
  if hi-lo<.005 or abs(tb-ta)<.001:continue
  x0=lin(a[0],b[0],(lo-ta)/(tb-ta));x1=lin(a[0],b[0],(hi-ta)/(tb-ta));hw=r['width']/2
  strip('PREVIEW_continuation','Road',[[roadpt(x0-hw,lo,.075),roadpt(x0+hw,lo,.075)],
   [roadpt(x1-hw,hi,.075),roadpt(x1+hw,hi,.075)]])
# Build Blender mesh batches, exact same geometry will be packed for Unity.
objs=[]
for k,(verts,faces,sm) in B.items():
 if not verts or not faces:continue
 name,m,solid,road,house=k
 mesh=bpy.data.meshes.new(name+'_'+m);mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new(name+'_'+m,mesh);bpy.context.scene.collection.objects.link(obj);mesh.materials.append(MAT[m])
 for poly,shade in zip(mesh.polygons,sm):poly.use_smooth=shade
 if name=='street_trees' and m.startswith('Leaf'):
  bm=bmesh.new();bm.from_mesh(mesh)
  bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001)
  bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
  bm.to_mesh(mesh);bm.free();mesh.update()
  for poly in mesh.polygons:poly.use_smooth=True
 uv=mesh.uv_layers.new(name='WorldUV')
 for poly in mesh.polygons:
  for loop in poly.loop_indices:
   x,y,z=mesh.vertices[mesh.loops[loop].vertex_index].co
   wx=D['origin'][0]+D['right'][0]*x+D['forward'][0]*y
   wz=D['origin'][1]+D['right'][1]*x+D['forward'][1]*y
   uv.data[loop].uv=(wx*.2,wz*.2)if abs(poly.normal.z)>.6 else ((wx if abs(poly.normal.y)>.6 else wz)*.2,z*.2)
 if obj.name in reservation['TARGET']:
  for v in mesh.vertices:
   v.co.x=reservation['refit_x'](obj.name,v.co.x,-v.co.y)
  mesh.update()
 obj['stage_material']=m;obj['collider']=solid;obj['road_binding']=road;obj['house_id']=house
 obj['preview_only']=name.startswith('PREVIEW')
 objs.append(obj)
# A true 3D preview, not exported ground/background proxies.
bpy.ops.mesh.primitive_plane_add(size=900,location=(0,-L/2,-.025));ground=bpy.context.object;ground.name='PREVIEW_base_ground';ground.data.materials.append(MAT['Grass'])
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=1500;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.40,.58,.82,1)
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.48
scene.view_settings.exposure=-.25;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN',location=(10,-60,100));sun=bpy.context.object;sun.rotation_euler=(math.radians(26),math.radians(-26),math.radians(-32));sun.data.energy=2.85;sun.data.angle=math.radians(18)
bpy.ops.object.light_add(type='AREA',location=(-24,-115,85));fill=bpy.context.object;fill.data.energy=2600;fill.data.shape='DISK';fill.data.size=110
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
def camera(pos,target,lens=35):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='PERSP';cam.data.lens=lens
# Save actual model including editable groups.
camera((18,-36,3.0),(4,-150,6),30)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'RadugaSouthStage.blend'))
# Export the modeled mesh only, no preview-only geometry, lights or camera.
bpy.ops.object.select_all(action='DESELECT')
for ob in objs:
 if not ob['preview_only']:ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(HERE/'RadugaSouthStage.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
# Compact explicit Unity mesh asset in stage-local X / height / forward coordinates.
# Reverse winding when swapping Blender Y and Z. Preserve UVs, actual material names.
actual=[o for o in objs if not o['preview_only']]
with (HERE/'RadugaSouthStage.bytes').open('wb') as f:
 f.write(struct.pack('<4sII',b'RDS4',1,len(actual)))
 def string(s):
  b=s.encode();f.write(struct.pack('<H',len(b)));f.write(b)
 for ob in actual:
  mesh=ob.data;mesh.calc_loop_triangles()
  string(ob.name);string(ob['stage_material']);string(ob['house_id']);f.write(struct.pack('<BB',ob['collider'],ob['road_binding']))
  # Reuse vertices by exact pos+uv; careful not to discard UV splits.
  vs=[];inds=[];keys={};uv=mesh.uv_layers.active.data
  for tri in mesh.loop_triangles:
   if tri.area<1e-9:continue
   for loop in reversed(tri.loops):
    v=mesh.vertices[mesh.loops[loop].vertex_index].co
    uvp=uv[loop].uv
    key=tuple(round(float(a),6)for a in (*v,*uvp))
    i=keys.get(key)
    if i is None:
     i=len(vs);keys[key]=i;vs.append((v.x,v.z,v.y,uvp.x,uvp.y))
    inds.append(i)
  f.write(struct.pack('<II',len(vs),len(inds)))
  for v in vs:f.write(struct.pack('<5f',*v))
  f.write(struct.pack('<'+'I'*len(inds),*inds))
print('RDS4 groups',len(actual),'vertices',sum(len(o.data.vertices)for o in actual),'faces',sum(len(o.data.polygons)for o in actual))
if '--mesh-only' in sys.argv:print('STAGE_MESH_PASS');sys.exit(0)
# Accurate previews from these meshes. Ground-level and oblique overview.
for name,pos,target,lens in [
 ('Raduga_stage_eye', (8,-14,2.1),(6,-135,4.5),29),
 ('Raduga_stage_east_stop', (8,-171,2.25),(15,-216,3.8),34),
 ('Raduga_stage_overview', (136,-114,117),(0,-117,0),36),
 ('Raduga_stage_west',(-4,-75,2.45),(-25,-142,5.6),28)]:
 camera(pos,target,lens);scene.render.filepath=str(HERE/(name+'.png'));bpy.ops.render.render(write_still=True)
print('STAGE_RENDER_PASS')
