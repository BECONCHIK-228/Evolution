"""Blender -b --factory-startup --python Tools/City/mall_site.py
Shared Shakhterov 87,89,89A site. XY metres from 89A, +X toward avenue.
Google/Yandex satellite 55.402080,86.117100, Yandex 2025 street views
55.402130,86.117157 / 55.402482,86.118064 / 55.401618,86.117922 /
55.401902,86.116517 / 55.402282,86.116838 / 55.402150,86.118336.
Widths fitted to existing KMC1 lanes and FBX doors, not survey elevations.
"""
from pathlib import Path
from collections import defaultdict
import math
import bpy
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt

bpy.ops.wm.read_factory_settings(use_empty=True)
root=Path.cwd()
palette=dict(gutter='43433e',asphalt='59595a',walk='979693',brick='977e73',grass='799353',
             curb='c1bfba',white='e2e0d9',orange='ea6926',metal='7b8488',
             dark='343d43',blue='245898',yellow='e6b645',green='315342')
materials={}
for k,c in palette.items():
    m=bpy.data.materials.new('Mall_'+k)
    m.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(c))+(1,)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=.86
    materials[k]=m
batches=defaultdict(lambda:([],[],[]))
def face(group,c,points):
    v,f,s=batches[group]
    f.append(tuple(range(len(v),len(v)+len(points))))
    v.extend(points)
    s.append(c)
def beam(c,a,b,width,z,h,group='Fixtures'):
    x,y=a
    u,v=b
    t=width*.5/math.hypot(u-x,v-y)
    dx,dy=(v-y)*t,(x-u)*t
    p=[(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)]
    face(group,c,[(i,j,z+h) for i,j in p])
    if h:
        for i,j in zip(p,p[1:]+p[:1]):
            face(group,c,[(*i,z),(*j,z),(*j,z+h),(*i,z+h)])
def box(c,x,y,w,d,z,h):
    beam(c,(x-w/2,y),(x+w/2,y),d,z,h)
def line(a,b,w=.1,c='white',z=.117):
    beam(c,a,b,w,z,0,'Paint')
def rect(x,y,u,v):
    return [(x,y),(u,y),(u,v),(x,v)]
def rounded(x,y,u,v,r):
    return [(a+r*math.cos((i+j/6)*math.pi/2),b+r*math.sin((i+j/6)*math.pi/2))
            for i,(a,b) in enumerate(((u-r,v-r),(x+r,v-r),(x+r,y+r),(u-r,y+r)))
            for j in range(7)]
layers=[]
def layer(p,c='asphalt',z=.105):
    if sum(u*y-v*x for (u,v),(x,y) in zip(p,p[1:]+p[:1]))<0:
        p=p[::-1]
    layers.append((p,c,z))
def curb(p,closed=False,z=.105,h=.065,c='curb'):
    for a,b in zip(p,p[1:]+(p[:1] if closed else [])):
        if math.dist(a,b)>.001: beam(c,a,b,.155,z,h,'Kerbs')
def island(p):
    layer(p,'grass',.154)
    curb(p,True,h=.073)
# One triangulation for all vehicle and foot surfaces, including irregular
# boundaries. Later regions replace earlier ones, never double the pavement.
layer([(-65,16),(-42,16),(-42,35),(-49,35),(-53,34),(-61,29),(-65,27)])
layer([(46,-28),(58,-28),(58,-96),(63,-102),(80,-104),(80,-115),
       (62,-115),(54,-111),(49,-105),(46,-98)])
layer(rect(134,-105,160.8,-24))
layer(rect(153,-32,158,36))
layer([(143,23),(152,23),(156,32),(153,40),(150,41),(145,42)])
layer(rect(44,23,56,35))
layer(rounded(-65,-25,-42,27,3))
layer(rect(-44,19,45,35))
layer(rect(43,-34,73,33))
layer(rect(26.75,-29.65,43.3,-19.3))
layer(rect(70,21.8,151,63))
layer(rect(111,-33,155,25))
layer(rect(71,-32,145,-15))
layer(rect(49,-98,88,-29))
layer(rect(68,-32,87,-23))
layer(rect(79,-109,157,-96))
layer(rect(130,-115,157,-103))
layer(rect(130,-107,158,-29))
# Southwest service aisle and street mouths. Feather 30 mm into the road mesh.
layer([(-61,-26),(-43,-26),(-32,-26),(-10,-30),(-8,-34),(-44,-32),(-62,-31)])
layer(rect(-65,-34,-59,33))
layer(rect(-43,-32,-31.75,-24.48))
layer(rect(-61,-26,-43,-23))
for x in (-63,52,76,147):
    w=3.35
    layer([(x-w,22),(x+w,22),(x+w,63),(x+w+.6,65),(x+w+2.6,68),
           (x-w-2.6,68),(x-w-.6,65),(x-w,63)],z=lambda x,y:.105-.03*max(0,(y-63)/5))
layer([(150,-111),(164,-111),(169,-113),(171,-113),(171,-101),
       (165,-103),(150,-103)],z=lambda x,y:.105-.03*max(0,(x-164)/7))
# Parking and walk by Domingo, lowered to pavement at the two ends and doors.
layer(rect(-43.18,19.36,43.25,20.78),'walk',.163)
layer([(43.1,-19.48),(46.7,-19.48),(47.9,-19.1),(48.65,-18.1),
       (48.65,18.1),(48,19.06),(46.7,19.48),(43.1,19.48)],'brick',.204)
for lo,hi in [(-18.1,-2.4),(2.4,18.1)]: curb([(48.6,lo),(48.6,hi)],h=.107)
layer(rect(47.12,-2.4,48.65,2.4),'brick',lambda x,y:.105+.099*(48.65-x)/1.53)
for sign in (-1,1):
    layer(rect(43.1,sign*18,46.7,sign*19.48),'brick',lambda x,y:.105+.099*(19.48-abs(y))/1.48)
for lo,hi in [(-43,-1),(1,34),(38,43)]: curb([(lo,20.76),(hi,20.76)])
# Narrow approaches and front/rear links to Sever, x=104.7-ySever, y=-66+xSever.
layer(rect(46,-101,57,-30))
layer(rect(57,-104,87,-97))
layer(rounded(49,-110,88,-97,5))
layer(rect(58,-115,157,-105))

layer(rect(133,-28,149,-20))

layer(rect(65,-29,78,-18))
layer(rect(72,-20,79,23))
# Grass wedge: real stairs between lots replaced with a level walk for this flat map.
island([(62,-36.6),(62,-28),(65,-28),(71.1,-21.9),(73.5,-22.3),(67,-30.3)])
layer([(64.9,-26.85),(66.7,-25.05),(71.3,-29.65),(69.5,-31.45)],'brick',.175)
for x,y in [(64.9,-26.85),(66.7,-25.05)]:
    for t in (0,2.1,4.6):box('metal',x+t,y-t,.055,.055,.17,.84)
    beam('metal',(x,y),(x+4.6,y-4.6),.065,.97,.055)

layer(rect(137.8,21.3,154.6,26))
layer(rect(145,-26,158.55,41))
layer([(147,24),(155,24),(159,35),(162,56),(163,65),(151,67),(146,67)])
layer([(141,58),(154,58),(158,63),(160,67),(142,67)],z=lambda x,y:.105-.028*max(0,(y-63)/4))
# Rio parking dividers, northern grass tongues, pickup islands and foot access.
island(rounded(55.42,33,72.55,63.95,2.8))
island(rounded(46,27.7,48.5,35.6,1.2))
island(rounded(81,59.7,141.9,63.95,2.1))
island(rounded(81,37,85,41,1.99))
# Restaurant pickup. The two hatched pockets stop at the islands.
def arc(x,y,r,a,b,n=12):
    return [(x+r*math.cos(math.radians(a+(b-a)*i/n)),
             y+r*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]
def smooth(p,passes=3):
    for _ in range(passes):
        p=[(a[0]*t+b[0]*(1-t),a[1]*t+b[1]*(1-t)) for a,b in zip(p,p[1:]+p[:1]) for t in (.75,.25)]
    return p
def channel(p,width=.24):
    for a,b in zip(p,p[1:]):
        if math.dist(a,b)>.005:line(a,b,width,'gutter',.109)
def grate(x,y):
    line((x,y-.45),(x,y+.45),.41,'dark',.113)
    for i in range(10):
        line((x-.19,y-.41+.09*i),(x+.19,y-.41+.09*i),.025,'metal',.115)
pickup=smooth([(139,12.5),(144.4,12.5),(147,15),(147,19.5),(143.7,23),
               (140,23),(138.9,21)],2)
island(pickup)
island(smooth([(139.5,-12),(146.5,-9.6),(146.5,-5),(139.5,-5)],2))
# Round end of restaurant terrace, then level access across the drive.
layer([(135.18,16),(138.55,16)]+arc(136.86,21.5,1.69,0,180),'brick',.255)
# Boulevard edge follows the angled street, avoiding interleaved road and tile patches.
def walk_grade(x,y):
    return min(.2,.151+max(0,x-157.8)*.015)
front=[(160.8,-102),(160.8,-33)]+arc(156.8,-33,4,0,90)+arc(156.8,-27,2,-90,-180)+[(154.8,32)]
layer(front+[(155.2,36),(157,39),(162,39),(163.95,-34),(164.65,-100),(164.65,-103)],'walk',walk_grade)
for section in ([(160.8,-99.98),(160.8,-67.45)],[(160.8,-64.55),(160.8,-33)],front[2:]):
    curb(section,h=.067)
    channel([(x-.21,y) for x,y in section])
for y in (-22,-2,18,31):grate(154.5,y)
layer(rect(70,22.94,72.2,29.8),'walk',.155)
layer(rect(70,29.8,72.2,31.2),'walk',lambda x,y:.105+.05*(31.2-y)/1.4)
layer(rect(70.25,-18.9,71.64,17.4),'walk',.156)
layer(rect(70.25,-20.4,71.64,-18.9),'walk',lambda x,y:.105+.051*(y+20.4)/1.5)
# Pedestrian paths and curb returns to Shakhterov and Mamontova.
# Flush links cut into the curb rather than dark road stubs crossing the sidewalk.
layer(rect(137.69,-67.4,160.8,-64.6))
layer(rect(155,-103,160.8,-100))
layer(rect(158.9,-67.4,163.7,-64.6),'walk',lambda x,y:.105+.095*min(1,(x-158.9)/3.7))
layer(rect(158.9,-103,162.6,-100),'walk',lambda x,y:.105+.095*(x-158.9)/3.7)
for x0,x1 in [(-44,43),(83,139)]: curb([(x0,35 if x0<0 else 59.6),(x1,35 if x0<0 else 59.6)])
for y0,y1 in [(-106,-68),(-64,-26)]: curb([(137.65,y0),(137.65,y1)],h=.058)
# Corner at Mamontova. Angled lawn, broad apron, hatched separator and
# rounded curb return. Main crossing and road are supplied by ShakhterovNorth.
bend=arc(159.45,57.65,6.65,0,90)
layer([(154.8,30),(162,30),(161.5,57.65)]+bend+[(155.5,64.3),(151.8,58.4),(151.8,38),(154.8,33)],'walk',walk_grade)
lawn=smooth([(150.7,36.8),(156.8,37.5),(158.7,41.4),(158.4,55.8),
             (157.4,59.1),(152.1,56.9),(149.5,52.8),(149.5,41.4)],3)
# Continuous kerb and drain running up to the verge.
curb([(154.8,32),(154.8,33),(151.8,38)],h=.072)
channel([(154.6,32),(154.6,33),(151.6,38)])
island(lawn)
# Galvanized pedestrian fence seen on the return, leaving the ramps open.
def rail(a,b):
    x,y=a
    u,v=b
    for i in range(4):
        t=i/3
        box('metal',x+(u-x)*t,y+(v-y)*t,.065,.065,.19,.91)
    for h in (.38,1.05):
        beam('metal',a,b,.055,h,.045)
    for i in range(3):
        for direction in (-1,1):
            t=(i+.5)/3
            q=t+direction*.15
            r=t-direction*.15
            px=(v-y)*.003
            py=(x-u)*.003
            for side in (-1,1):
                f=[(x+(u-x)*r+side*px,y+(v-y)*r+side*py,.40),
                   (x+(u-x)*q+side*px,y+(v-y)*q+side*py,1.03),
                   (x+(u-x)*q+side*px,y+(v-y)*q+side*py,1.07),
                   (x+(u-x)*r+side*px,y+(v-y)*r+side*py,.44)]
                face('Fixtures','metal',f if side*direction>0 else f[::-1])
rail((165.9,51.25),(165.83,56.9))
rail((155.6,63.88),(160.1,63.88))
# Fan out to the zebra and stop at the avenue edge.
layer(bend+[(150,64.3),(150,66.8),(166.36,66.8),(166.36,57.65)],z=.083)
curb(bend,z=.08,h=.126)
channel([(159.45+(x-159.45)*1.034,57.65+(y-57.65)*1.034) for x,y in bend])
layer([(141.8,57.7),(150.6,57.7),(158.9,63),(159,66.9),(141.8,66.9)],z=lambda x,y:.105-.006*max(0,y-63))
for i in range(12):
    x=142.3+i*1.37
    dy=min(8.35,(66.5-58-.637*(x-149.8))/(1+.637*.445))
    line((x,66.5),(x+.445*dy,66.5-dy),.33,z=.116)
line((142.1,66.67),(157.6,66.67),.13,z=.111)
line((145.7,57.97),(149.8,57.97),.13,z=.111)
line((149.8,57.97),(159.2,63.96),.13,z=.112)
# North-facing side of the junction. Existing sidewalks end at station 379.
def corner(x,y,sx,sy,r):
    path=[(x+sx*r*math.cos(i*math.pi/28),y+sy*r*math.sin(i*math.pi/28)) for i in range(15)]
    layer([(x,y)]+path,'walk',.2)
    layer(path+[(x+sx*r,y+sy*r)],z=.08)
    curb(path,z=.076,h=.133)
layer(rect(158.6,73.73,166.4,82),z=.096)
layer([(149,74),(159,74),(159,81.97),(157.85,81.97),(157.85,79)]+arc(155.3,79,2.55,0,-90)+[(149,76.45)],'walk',.199)
layer(rect(135,74,155,76.45),'walk',.18)
corner(158.6,81.97,1,-1,7.99)

layer(rect(194.22,73.6,206.45,82.64),z=.097)
layer(rect(199,75.2,206.35,82.64),'walk',.196)
corner(202.95,82.64,-1,-1,7.93)
layer(rect(196.95,51.25,200.3,53),'walk',.2)
# Finish the turning carriageway before the tram crossing instead of joining
# the two base-map centre lines in a pointed V.
layer([(185.6,66.5),(194.91,66.5),(194.91,56.9),(203.2,57.95),
       (200,65.8),(201,68.1),(200.9,74.18),(194.86,74.18),(185.6,74.18)],z=.096)
layer(rect(165.95,66.6,173,73.75),z=.096)
layer(rect(159,64.3,166.3,74),z=.098)
layer(rect(201.25,56.9,206,64.8),z=.098)
layer(rect(201.25,68.6,206,76.1),z=.098)
layer(rect(194.8,57.8,201.25,68.8),z=.098)
layer(rect(194.72,54.1,204.6,59.42),z=.098)
layer(rect(194.75,52.28,201.25,58.6),z=.098)
layer(rect(197,51.7,206.65,57.8),'walk',.201)
corner(201.25,52.28,-1,1,6.3)
# The crosswalks have dropped landings on either side, with a central refuge.
layer(rect(200.9,64.71,206.4,68.68),'walk',.139)
layer(rect(160.8,62.2,164.95,64.33),'walk',lambda x,y:.098+.102*(64.33-y)/2.13)
layer(rect(160.8,73.99,164.95,76.1),'walk',lambda x,y:.098+.102*(y-73.99)/2.11)
layer(rect(201.55,55.7,205.6,57.8),'walk',lambda x,y:.098+.102*(57.8-y)/2.1)
layer(rect(201.55,76.1,205.6,78.2),'walk',lambda x,y:.098+.102*(y-76.1)/2.1)
# Keep hatched shoulders below both approach walks.
# Close the two sidewalk returns behind the curb, not across the hatching.
layer([(156,62.1),(160.8,62.1),(160.8,64.28),(159.92,64.28)],'walk',.198)


layer([(200,50.9),(204.9,52.55),(206,53.42),(206,57),(200,57)],'walk',.204)
layer(rect(194.25,55.25,195.32,62.6),z=.101)
layer(rect(194.34,74,195.2,78.2),z=.099)
# Rounded ends for the small lawn between the two road crossings.
layer([(201.2,64.74),(205.93,64.74),(206.55,65.53),(206.55,68.65),(201.25,68.65)],'walk',.145)

# Continuations to the crossing across Mamontova.
for i in range(10):
    line((161.05,65.1+i*.89),(164.8,65.1+i*.89),.39,z=.114)
for i in range(9):
    line((201.65,58.15+i*.77),(205.48,58.15+i*.77),.37,z=.114)
    line((201.65,68.98+i*.8),(205.48,68.98+i*.8),.37,z=.114)

# Curb cuts at the foot of the entry platform. Door threshold retained.

# Rear access around the projecting loading bay and clear pedestrian link.
layer(rect(69,-95.6,72.4,-78.8),'walk',.156)

# Triangulate with all intersections split. Keep the highest-priority input face.
pts=[];rings=[]
for p,_,_ in layers:
    rings.append(list(range(len(pts),len(pts)+len(p))))
    pts.extend(Vector(q) for q in p)
verts,_,tris,_,_,_=delaunay_2d_cdt(pts,[],rings,0,.0001,False)
# The CDT face IDs can leak across coincident edges. Classify each
# constrained triangle by its interior, including nested grass islands.
def contains(poly,x,y):
    inside=False
    for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1]):
        if (y1>y)!=(y2>y) and x<x1+(x2-x1)*(y-y1)/(y2-y1):
            inside=not inside
    return inside
# Ensure nested faces cannot silently paint the tram tracks or lawns again.
def material_at(x,y):
    return next((c for poly,c,_ in reversed(layers) if contains(poly,x,y)),None)
assert material_at(181,15) is None
assert all(material_at(x,y)=='grass' for x,y in [(143,17),(143,-8),(155,47),(63,45)])
assert material_at(157,27)=='walk'
for tri in tris:
    mid=sum((verts[i] for i in tri),Vector((0,0)))/3
    for poly,c,z in reversed(layers):
        if contains(poly,*mid):break
    else:continue
    points=[(x,y,z(x,y) if callable(z) else z) for x,y in (verts[i] for i in tri)]
    face('Surface',c,points)
# Marking is visual only, the continuous road carries the collider.
def bays(x,y,n,pitch,depth,across=False,skip=()):
    for i in range(n+1):
        if i in skip:continue
        u,v=(x,y+i*pitch) if across else (x+i*pitch,y)
        line((u,v),(u+depth,v) if across else (u,v+depth))
def accessible(x,y):
    # Wheel, seat, bent leg and head, painted on the stall.
    for i in range(14):
        def at(j):
            a=math.radians(80+j*20)
            return x+.47*math.cos(a),y+.47*math.sin(a)
        line(at(i),at(i+1),.093)
    line((x-.1,y+.86),(x+.04,y+.1),.119)
    line((x,y+.14),(x+.53,y+.14),.12)
    line((x+.48,y+.17),(x+.72,y-.39),.11)
    line((x-.13,y+1),(x-.13,y+1.23),.21)
bays(-42,34.8,32,2.62,-5.28)
bays(55.6,32.7,6,2.6,-4.95)
bays(55.3,3,7,2.7,10.3,True)
line((60.45,3),(60.45,21.9))
bays(55.3,-12,4,3.7,10.3,True)
line((60.45,-12),(60.45,2.8))
bays(55.3,-26.8,3,3.76,9.1,True)
for x in (57.6,62.4):
    for y in (-25.1,-21.4,-17.6): accessible(x,y)
for i in range(9):line((49,19.75+i*.56),(54.6,19.75+i*.56),.3)
# Rio front row lines live in the original entrance mesh.
bays(84.9,37.75,18,2.8,10.1)
line((84.9,42.8),(135.3,42.8))
bays(84,59.45,21,2.7,-5.24)
for i in range(9):line((138.25+i*.91,23.72),(138.25+i*.91,26.85),.40)
for y in (-4.35,4.35):
    for i in range(6):line((139.2,y+i*1.13),(145.45,y+1.62+i*1.13),.45)
    line((139,y-.38),(145.6,y+1.24),.09,'yellow')
# The two facing rows at Sever share the same 2.65 m pitch.
for x,d in [(138,5.86),(160.5,-5.54),(57,5.6)]:
    bays(x,-102,28,2.65,d,True,skip=([14] if x>100 else []))
bays(81.9,-75.5,17,2.65,-5.6,True,skip=(3,4))
bays(81.9,-99.5,2,2.65,-5.6,True)
bays(63,-114.7,34,2.65,4.96)
for j in range(3):
    y=-14.3+j*4.85
    for v in (y-2,y+2):box('orange',55,v,.103,.105,.105,.68)
    box('orange',55,y,.107,4.1,.72,.106)
for j in range(7):
    y=4.75+j*.39
    for x in (43.8,44.36):box('orange',x,y,.035,.035,.204,.65)
    box('orange',44.08,y,.59,.035,.84,.035)
for y in (-4.2,4.2):box('dark',44,y,.49,.49,.204,.96)
for x,y in [(60.45,-14),(60.45,23.5),(82.9,39.1)]:
    box('curb',x,y,.82,.82,.105,.22)
    box('metal',x,y,.145,.145,.325,6.45)
    box('metal',x,y,2.7,.095,6.65,.115)
    for dx in (-1.25,1.25):box('dark',x+dx,y,.63,.32,6.6,.14)
for i,y in enumerate((3.72,12)):
    box('green',145,y,.81,.41,.105,2.23)
    for j in range(i+1):box('white',145.42,y+j*.13-.06,.04,.06,1.85,.26)
# Keep the apron free at driveways. Short bollards guard the service passage.
for i in range(5):box('dark',83+1.5*i,-25.15,.12,.12,.105,.78)
out=root/'Game/Assets/Resources/Kemerovo/MallSite.fbx'
convert=Matrix.Diagonal((1,-1,1,1)) @ Matrix.Rotation(math.radians(-28.36),4,'Z')
for name,(v,f,s) in batches.items():
    m=bpy.data.meshes.new(name)
    m.from_pydata([convert@Vector(p) for p in v],[],[q[::-1] for q in f])
    keys=list(dict.fromkeys(s))
    for k in keys:m.materials.append(materials[k])
    for p,k in zip(m.polygons,s):p.material_index=keys.index(k)
    m.update()
    uv=m.uv_layers.new(name='UVMap')
    # CityChunk projects horizontal UVs in 1024 m chunk coordinates.
    for loop in m.loops:
        east,south,_=m.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=((648.44336+east)*.2,(721.34174-south)*.2)
    o=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(o)
    o.select_set(True)
    print(name,len(f))
bpy.ops.export_scene.fbx(filepath=str(out),use_selection=True,object_types={'MESH'},
                         axis_forward='-Z',axis_up='Y',bake_anim=False)
