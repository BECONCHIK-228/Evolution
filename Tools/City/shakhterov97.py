"""Blender -b -P Tools/City/shakhterov97.py -- preview
Avenue and yards referenced to 89918229504. Positive d points toward the tracks.
"""
from pathlib import Path
import sys, random, math
from math import sin,cos,pi,hypot
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shakhterov95 as m
from shakhterov95 import box,poly,disk,text,bay,windows,plane,bpy
from mathutils import Vector
random.seed(97)
for key,color in [('Grass','708943'),('Leaf','3e692e'),('Bud','91ab48'),('Pine','234c37'),
                  ('Wood','91502d'),('Aqua','0098a9'),('Road','5c5b5c'),('Rubber','252529')]:
    m.material(key,color)

def rect(a,b,c,d,z,k,depth=None):
    h=z+.01 if depth is None else depth
    box((a+b)/2,(c+d)/2,z-h/2,b-a,d-c,h,k)

def rod(a,b,r,k='Steel',n=8):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()*r
    v=axis.cross(u)
    ring=[u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
    for i,p in enumerate(ring):
        q=ring[i-1]
        poly([a+p,a+q,b+q,b+p],k)
    poly([a+p for p in ring],k)
    poly([b+p for p in reversed(ring)],k)

def rail(a,b):
    for h in (.48,.9):
        rod((*a[:2],a[2]+h),(*b[:2],b[2]+h),.027)
    n=math.ceil(math.dist(a,b)/1.45)
    for i in range(n+1):
        x,d,z=Vector(a).lerp(Vector(b),i/n)
        rod((x,d,z),(x,d,z+.9),.022)

def bin(x,d,z):
    for s in [-1,1]:box(x+s*.205,d,z+.33,.038,.06,.66,'Black')
    box(x,d,z+.395,.365,.36,.49,'Shadow')
    box(x,d,z+.65,.41,.405,.055,'Steel')
    box(x,d,z+.683,.35,.34,.015,'Black')
    for i in range(6):box(x-.15+i*.06,d+.184,z+.4,.026,.02,.4,'Black')

def bench(x,d,z):
    for s in [-1,1]:
        box(x+s*.75,d,z+.24,.08,.51,.48,'Black')
        box(x+s*.75,d-.23,z+.59,.06,.07,.63,'Black')
    for i in range(5):box(x,d-.19+.103*i,z+.5,1.98,.088,.05,'Wood')
    for i in range(3):box(x,d-.18,z+.65+i*.107,1.98,.053,.092,'Wood')

# Right-hand return extends into the yard, opposite the deep return at 95.
m.group='Shell'
for a,b,c,d in [(-38.94,-19.2,-6.6,7.94),(-19.2,20.4,-2.2,11.06),
                  (20.4,21.65,-2.2,8.35),(21.65,35.6,-14,8.35)]:
    z=31.98 if d>10 else 31.38
    rect(a,b,c,d,z,'Ivory')
    rect(a,b,c,d,z+.06,'Roof',.06)
    for v in [c,d]:
        box((a+b)/2,v,z+.26,b-a,.18,.5,'Ivory')
        box((a+b)/2,v,z+.53,b-a,.25,.055,'Steel')
    for x in [a,b]:box(x,(c+d)/2,z+.24,.16,d-c,.48,'Ivory')
for x,d in [(-29,-3),(-10,1),(10,1),(28,-7)]:
    box(x,d,32.53,6,4.55,2.4,'Ivory')
    box(x,d,33.8,6.32,4.8,.17,'Roof')
    for s in [-1,1]:
        box(x+s*1.6,d-2.31,32.7,1.89,.1,.76,'Shadow')
        for i in range(6):box(x+s*1.6,d-2.4,32.4+i*.12,1.92,.1,.032,'Steel')
    rod((x,d,33.85),(x,d,36),.041)
    for z in [35,35.6]:rod((x-.8,d,z),(x+.8,d,z),.025)

m.group='Avenue'
for x,d,w in [(-29,7.94,12.6),(-9.65,11.06,12.2),(10.65,11.06,12.2),(26,8.35,6.5)]:
    bay(x,d,w,roundel=d>10,double=w>7)
for x,d in [(-37.2,7.94),(-21,7.94),(-17.48,11.06),(-1.75,11.06),(1.72,11.06),
            (18.6,11.06),(21.88,8.35),(30.75,8.35)]:
    windows(x,d,clad='Ivory' if x>30 else 'Brick')
box(33.99,8.4,17.92,3.2,.14,26.35,'Clay')
text('97',34,8.59,8.09,2.28,1.84,'Black','Arial Black')
box(34,8.59,5.83,2.67,.09,.43,'Blue')
text('пр. ШАХТЁРОВ',34,8.67,5.83,2.4,.24,'White')

m.group='Yard'
bay(35.6,-2.9,12.1,-pi/2,True)
for d in [-12,6]:windows(35.6,d,-pi/2,'Clay')
for j in range(3):windows(21.65,-11.99+j*3.86,pi/2,'Ivory')
# Painted end facing the gap toward 95.
p=plane(-38.95,.64,pi/2)
p(0,.02,17.79,14.4,.1,26.43,'Clay')
for z in [9,18,27]:
    poly([(-39.065,-6.5,z-3),(-39.065,-6.5,z+.65),(-39.065,7.8,z+4),(-39.065,7.8,z+.35)][::-1],'Ivory')
entries=[(28.6,-14),(10,-2.2),(-10,-2.2),(-29,-6.6)]
for num,(x,d) in enumerate(entries,1):
    bay(x,d,5.6,pi,False,False)
    for s in (-1,1):
        windows(x+s*4.86,d,pi,'Clay')
        if num!=1:windows(x+s*8.34,d,pi,'Ivory')
    box(x,d-.19,1.63,3.16,.41,3.24,'Granite')
    box(x,d-.46,1.42,1.61,.16,2.62,'Teal')
    box(x,d-.565,2.29,1.32,.08,.56,'Slate')
    box(x-.46,d-.63,1.3,.047,.094,.56,'Steel')
    box(x+1.05,d-.48,1.47,.22,.15,.43,'Black')
    for j in range(4):box(x+1.05,d-.56,1.38+j*.046,.14,.015,.025,'Frame')
    box(x,d-.85,3,3.82,1.8,.15,'Steel')
    box(x,d-1.77,3,3.84,.08,.24,'Navy')
    text('ПОДЪЕЗД  '+str(num),x,d-1.846,3,1.52,.17,'White',angle=pi)
    box(x,d-.93,.155,3.22,1.92,.31,'Stone')
    box(x,d-2.06,.104,3.22,.35,.208,'Stone')
    bin(x-2.1,d-1.37,.135)
    bench(x+3.84,d-1.26,.135)

m.group='Retail'
rect(-39,36.8,7.4,12.25,4.76,'Granite')
rect(-39,36.8,7.36,12.65,4.87,'Roof',.11)
for i in range(60):box(-38.37+1.263*i,12.43,4.22,1.25,.78,1.25,'Gold')
for x in [-38.68,-19.5,1.5,19.5,36.44]:
    box(x,12.44,2.1,.64,.75,3.5,'Gold')
    box(x,12.47,.53,.69,.78,.9,'Granite')
for i in range(50):
    x=-38.25+i*1.5
    door=i in (2,7,11,15,20,25,32,35,42,48)
    if door:
        box(x,12.38,2.09,1.5,.26,3.08,'Bronze')
        box(x,12.53,3.35,1.32,.05,.38,'Glass')
        for s in [-1,1]:
            box(x+s*.34,12.535,1.88,.59,.06,2.29,'Glass')
            box(x+s*.084,12.63,1.76,.032,.14,.46,'Frame')
        disk(x+.34,12.59,1.77,.087,'Yellow')
        box(x-.33,12.596,2.21,.43,.045,.36,'Slate')
        text('ВХОД',x-.33,12.64,2.21,.37,.11,'White')
    else:
        box(x,12.32,2.28,1.48,.13,2.64,'Pale' if i in (18,19,21,22,43,44,45) else 'Glass')
        for s in [-1,1]:box(x+s*.72,12.43,2.28,.064,.1,2.65,'Bronze')
        box(x,12.43,.97,1.5,.17,.08,'Bronze')
    if i in [3,9,16,21,27,34,40,44]:bin(x,13.33,.57)

def sign(x,w,label,bg,fg,h=.49):
    box(x,12.9,4.26,w,.16,.89,bg)
    text(label,x,13.02,4.26,w*.89,h,fg)
sign(-33.8,9.3,'БУЛОЧНАЯ  •  КОНДИТЕРСКАЯ №1','Bronze','White',.39)
sign(-26.1,5.25,'FRIENDS','Navy','White')
sign(-21.75,3.28,'ПАКЕТ','Blue','White')
sign(-16.75,4.55,'ГЕМОТЕСТ','White','Green',.41)
sign(-10.68,6.94,'САЛОН  ЦВЕТЫ  •  ЦВЕТИК','Green','White',.35)
sign(-3.16,7.62,'САЛОН ШТОР','Red','White',.54)
for i in range(7):
    a=i*2*pi/7
    disk(-10.77+.22*cos(a),13.058,4.26+.22*sin(a),.114,'Pink')
disk(-10.77,13.078,4.26,.118,'Yellow')
m.group='Pharmacy'
box(10.49,12.92,4.25,10.38,.22,1.26,'White')
disk(6.52,13.055,4.28,.56,'Aqua')
disk(6.63,13.085,4.27,.49,'Red')
text('Я+',6.62,13.12,4.27,.79,.53,'White')
text('аптека',10.46,13.12,4.32,5.89,.61,'Red','Arial Black')
text('ya-apteka.ru',12.15,13.12,3.84,2.25,.18,'Aqua')
for x,d,z,size in [(14.58,13.06,4.27,.93),(3.75,12.59,2.37,1.38),(3,13.26,4.3,.87)]:
    for j,k in enumerate(['Aqua','White','Red'] if x!=3.75 else ['Aqua']):
        for w,h in [(1,.38),(.38,1)]:box(x,d+j*.06+.008*w,z,(w-.1*j)*size,.09,(h-.1*j)*size,k)
for j in range(3):
    x=3.75+1.5*j
    box(x,12.59,1.23,1.34,.05,.36,'Aqua' if j==1 else 'Red')
    text(['МОБИЛЬНОЕ','ya-apteka.ru','ПРИЛОЖЕНИЕ'][j],x,12.65,1.23,1.18,.144,'White')
for j in range(12):disk(4.66+j*.23,12.57,2.28+.09*sin(j*.64),.049,'Red')
text('→',7.54,12.62,2.37,.45,.32,'Red','Arial')
sign(17.42,3.12,'УЮТ','Wine','White',.41)

m.group='Sber'
box(28,12.86,4.23,15.46,.095,1.22,'Ivory')
box(28,12.958,3.66,15.41,.11,.088,'Green')
text('СБЕР',29.14,13.066,4.29,4.36,.71,'Green','Arial Black')
for x in [25.9,35.13]:
    disk(x,13,4.29,.49,'Green')
    disk(x,13.025,4.29,.37,'Ivory')
    rod((x-.28,13.1,4.31),(x-.065,13.1,4.13),.06,'Green')
    rod((x-.065,13.1,4.13),(x+.45,13.1,4.53),.06,'Green')
for x in [24.19,24.99]:box(x,12.61,1.85,.042,.062,2.4,'Yellow')
for z in [.66,3.02]:box(24.59,12.61,z,.83,.06,.04,'Yellow')
box(23.05,12.54,1.99,1.4,.18,3.15,'Granite')
box(23.05,12.65,2.1,.55,.09,.84,'Green')
text('СБЕР',23.05,12.73,2.3,.46,.13,'White')

# Upper gallery, lower footway and separate longitudinal ramp.
m.group='Gallery'
rect(-39,36.8,12.21,14.28,.57,'Paving')
rect(-39,36.8,14.28,16.51,.091,'Paving')
for d in [15.99,16.32]:box(-1.1,d,.098,75.8,.15,.011,'Stripe')
box(-1.1,16.49,.077,75.8,.14,.154,'Stone')
def wall(a,b):
    rect(a,b,14.28,15.47,.57,'Paving')
    rect(a,b,15.21,15.48,.81,'Stone')
    rect(a,b,15.16,15.53,.85,'Stone',.04)
start=-39
for x in [-34,-22,-12,2.9,13,32]:
    if x==32:
        wall(start,17.4)
        wall(27.5,29.8)
    else:wall(start,x-2.2)
    for j in range(16):
        lo=x-2.2+j*.275
        hi=lo+.275
        for i in range(3):
            z=.25+.16*i
            def edge(u):return 15.49-i*.33-.39*(1-((u-x)/2.2)**2)
            a,b=edge(lo),edge(hi)
            poly([(lo,a,z),(hi,b,z),(hi,14.277,z),(lo,14.277,z)],'Paving')
            poly([(lo,a,z-.16),(hi,b,z-.16),(hi,b,z),(lo,a,z)],'Yellow' if i==2 else 'Stone')
    start=x+2.2
wall(start,36.8)
for x in [29.81,34.19]:rail((x,14.4,.57),(x,15.52,.11))
rect(17.4,27.5,14.28,15.6,.096,'Stone')
rect(19,27.5,15.55,15.81,.85,'Stone')
poly([(19,15.54,.1),(25.65,15.54,.57),(25.65,14.28,.57),(19,14.28,.1)],'Rubber')
rect(25.65,27.5,14.28,15.55,.57,'Paving')
rail((19,14.32,.1),(25.65,14.32,.57))
box(18.86,14.31,.69,.07,.075,1.18,'Frame')
box(18.86,14.32,1.14,.28,.16,.43,'Yellow')
disk(18.86,14.421,1.08,.056,'Black')
text('SOS',18.86,14.44,1.25,.22,.09,'Black')

# The existing road kit owns the avenue, bus bay and through pavement.
# Station 690 is the access between 95 and 97. KMC1 service lanes run at d=19 and -19.
m.group='Lane'
rect(-130,40.2,16.51,27.87,.094,'Road')
rect(-130,-126.9,12.2,16.51,.127,'Paving')
rect(-130,-52,16.39,16.51,.083,'Road')
rect(-47.5,-40.5,-32,35.65,.099,'Road')
rect(-130,20,-22.34,-16.52,.093,'Road')
rect(-129,-126.7,-19,17,.089,'Road')
rect(-133,-129,-22,17,.092,'Road')
rect(-40.5,-39,12,16.52,.112,'Paving')
rect(-52,-47.5,12,16.51,.114,'Paving')
# Fillets at the junction mouths, tangent to the apron and service lane.
def corner(x,d,s,t,r,z,k):
    for i in range(12):
        def at(j):
            a=pi*.5*j/12
            return (x+s*r*(1-cos(a)),d+t*r*(1-sin(a)),z)
        tri=[(x,d,z),at(i),at(i+1)]
        poly(tri if s*t>0 else tri[::-1],k)
        rod(at(i),at(i+1),.072,'Stone')
for x,s in [(-47.5,-1),(-40.5,1)]:
    corner(x,27.87,s,1,3.8,.168,'Road')
    corner(x,16.51,s,-1,2.4,.161,'Road')
    corner(x,-16.52,s,1,2.6,.148,'Road')
    corner(x,-22.34,s,-1,2.3,.119,'Road')
# Two longitudinal footpaths with breaks for the driveway and islands.
m.group='Walks'
for a,b in [(-130,-47.5),(-40.5,40.2)]:
    rect(a,b,27.87,30.22,.156,'Paving')
    lo,hi=(a,b-3.8) if b<0 else (a+3.8,b)
    box((lo+hi)/2,27.92,.109,hi-lo,.18,.218,'Stone')

    for x in range(math.ceil(a)+4,int(b)-1,3):
        if abs(x-4)<8 or x>36 or abs(x+44)<8:continue
        box(x,28.5,.165,.22,.52,.025,'Stone')
# Connect footways to the road kit with its variable-width bus turnout.
def far(x):
    station=734.8+x
    return 47.62+.0103*x-12.03-1.65*max(0,min(1,(station-720)/9,(756-station)/9))
for x in range(-130,41):
    if -48<=x<-40 or x>=40:continue
    for a,b in [(x,x+.5),(x+.5,x+1)]:
        poly([(a,far(a)+.21,.191),(b,far(b)+.21,.191),(b,30.2,.15),(a,30.2,.15)],'Grass')
for x in [-115,-83,-60,-26,-4,5,14,32]:
    rect(x-1.33,x+1.33,30.14,far(x)+.25,.197,'Paving')
for a,b in [(-130,-52),(-39,38)]:
    for x in range(int(a)+1,int(b),3):
        box(x,25.41,.1,.074,4.87,.01,'Frame')
# Rear walks track each change in building depth. Two staggered parking rows at 97A.
rect(-127,-112.74,-19.09,-16.41,.134,'Paving')
rect(-112.74,-71.7,-8.12,-3.81,.135,'Paving')
rect(-71.7,-52.1,-11.89,-8.1,.135,'Paving')
rect(-112.74,-52.1,-16.55,-8.12,.084,'Road')
rect(-52.1,-49.67,-16.55,12.33,.142,'Paving')
rect(-49.67,-47.5,-16.52,12.03,.095,'Road')
rect(-40.5,-38.9,-16.52,12,.139,'Paving')
rect(-38.9,-19.18,-10.51,-6.59,.135,'Paving')
rect(-19.18,21.65,-6.31,-2.16,.135,'Paving')
rect(-38.9,21.65,-16.52,-6.31,.081,'Road')
rect(21.65,37.83,-17.69,-13.99,.135,'Paving')
rect(18.86,21.65,-17.69,-6.31,.136,'Paving')
rect(-39,20,-27.45,-22.34,.078,'Road')
for x in range(-38,20,3):box(x,-24.86,.082,.065,4.78,.01,'Frame')
for x in range(-16,17,3):box(x,-9.41,.09,.078,5.08,.014,'Frame',-.43)
# School34 owns the continuous asphalt promenade up to the avenue.
rect(35.61,50,-23.4,16.51,.087,'Grass')
for x,d in [(-120,-17.5),(-99,-6),(-79,-6),(-63,-10),(-32,-8),(-7,-4.2),(14,-4.2),(33,-15.86)]:
    if x<-50:
        bench(x,d,.135)
        bin(x+1.37,d,.135)

for x in [-120,-107,-94,-80,-67,-55]:bin(x,13.3,.57)
for x in [-109,-75,-34,-16,19]:
    d=29.59
    bench(x,d,.156)
    bin(x-1.44,d,.156)
for x in [-102,-71,-31,0,29]:
    d=-15.3 if x==29 else (-10.9 if x<0 else -7.31)
    rod((x,d,.08),(x,d,4.36),.07,'Shadow')
    box(x,d,4.47,.53,.53,.23,'White')
    box(x,d,4.62,.65,.65,.081,'Shadow')

m.group='Garden'
def shrub(x,d,z,r,k):
    # Irregular low-poly clusters, shared mesh and palette across the block.
    rings=[]
    for i in range(4):
        a=-1.24+i*.84
        ring=[]
        for j in range(7):
            t=2*pi*j/7+i*.22
            v=r*random.uniform(.82,1.18)
            ring.append((x+cos(t)*v*cos(a),d+sin(t)*v*cos(a),z+sin(a)*v))
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for j in range(7):
            poly([a[j],a[j-1],b[j-1]],k)
            poly([a[j],b[j-1],b[j]],k)
    for j in range(7):
        poly([rings[-1][j],rings[-1][j-1],(x,d,z+r)],k)
        poly([rings[0][j-1],rings[0][j],(x,d,z-r)],k)
for i in range(-128,39,2):
    if min(abs(i-x) for x in [-115,-83,-60,-44,-26,-4,5,14,32])<2.1 or abs(i+44)<8:continue
    shrub(i,30.81,.61,random.uniform(.44,.67),random.choice(['Leaf','Bud','Pine']))
for x,d in [(-104,-10.4),(-86,-10.4),(-74,-10.4),(-25,-8.1),(-4,-5.7)]:
    rect(x-1.3,x+1.3,d-1.4,d+1.4,.19,'Grass')
    rod((x,d,.16),(x,d,4),.15,'Wood')
    for i in range(7):shrub(x+cos(i)*1.02,d+sin(i)*1.02,3.6+i*.31,1.6,random.choice(['Leaf','Bud','Pine']))
# Static parked cars. Leave free spaces around the mouth and pedestrian links.
m.group='Parking'
def car(x,d,z,a):
    k=random.choice(['Frame','Slate','White','Wine','Navy','Steel','Black'])
    def v(u,y,h):return (x+u*cos(a)-y*sin(a),d+u*sin(a)+y*cos(a),z+h)
    def part(u,y,h,w,t,b,c):box(*v(u,y,h),w,t,b,c,a)
    part(0,0,.52,1.79,4.35,.49,k)
    part(0,0,.78,1.75,4.24,.15,k)
    part(0,-.24,1.425,1.51,1.95,.078,k)
    for s in [-1,1]:
        for j in [-1,1]:
            rod(v(s*.74,j*1.41,.33),v(s*.94,j*1.41,.33),.33,'Rubber',12)
            rod(v(s*.94,j*1.41,.33),v(s*.95,j*1.41,.33),.205,'Steel',10)
            part(.58*j,s*2.186,.655,.51,.035,.15,'White' if s>0 else 'Red')
        part(0,s*2.189,.443,.45,.036,.13,'Frame')
        part(s*.99,.79,.991,.21,.19,.108,k)
        part(0,s*2.189,.32,1.68,.041,.067,'Shadow')
        for side in (-1,1):
            rod(v(.85*side,-.17+s*1.56,.84),v(.75*side,-.24+s*.975,1.4),.048,k)
        pts=[v(-.85,-.17+s*1.56,.84),v(.85,-.17+s*1.56,.84),v(.75,-.24+s*.975,1.4),v(-.75,-.24+s*.975,1.4)]
        poly(pts if s>0 else pts[::-1],'Slate')
        pts=[v(s*.85,1.39,.84),v(s*.85,-1.73,.84),v(s*.75,-1.215,1.4),v(s*.75,.735,1.4)]
        poly(pts if s>0 else pts[::-1],'Slate')
        rod(v(s*.86,-.24,.84),v(s*.76,-.24,1.4),.044,'Black')
for x in [-125.5,-119.5,-110.5,-107.5,-98.5,-95.5,-89.5,-77.5,-71.5,-68.5,-56.5,
          -36.5,-33.5,-30.5,-21.5,-18.5,-12.5,-9.5,-.5,8.5,11.5,20.5,26.5,29.5,35.5]:
    car(x,25.32,.101,random.choice([0,pi]))
for x in [-36.5,-30.5,-27.5,-24.5,-18.5,-15.5,-9.5,-6.5,-.5,2.5,5.5,11.5,14.5]:
    car(x,-24.88,.096,pi)
for x in [-14.5,-11.5,-8.5,-2.5,.5,6.5,9.5,15.5]:car(x,-9.5,.095,-.43)
for x in [-109,-99,-95,-91,-80,-68,-58]:car(x,-13.7,.095,0)

# Angled view from the promenade toward the existing service lane.
for d in [32.5,41.5,44.5,50.5,56.5,68.5,71.5,77.5,80.5,95.5,101.5]:
    car(66.2,d-85.7,.123,random.choice([pi/2,-pi/2]))
m.export('Shakhterov97','S97_')
if 'preview' in sys.argv:
    # Neighbour for context only. Never include it in the new FBX.
    with bpy.data.libraries.load(str(m.root/'Art/Blender/Shakhterov95.blend')) as (src,dst):
        dst.objects=src.objects
    for o in dst.objects:
        m.scene.collection.objects.link(o)
        o.location+=Vector((-90.85,4.03,0))
    m.preview([('front',(-11,-95,11),(0,-9,14),35),
               ('sber',(17,-22,2.3),(25,-13,2.3),29),
               ('pharmacy',(-1,-22,2.4),(6,-13,2.5),26),
               ('block',(-62,-160,139),(-43,-3,6),34),
               ('yard',(16,87,56),(-6,7,9),32)])
