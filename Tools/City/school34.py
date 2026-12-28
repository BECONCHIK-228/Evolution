"""Blender -b -P Tools/City/school34.py -- preview
Local metres along Shakhterov and toward the avenue. KMC1 pivot applied at export.
"""
import sys, random, math
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.city_export_name='School34'
import shakhterov95 as m
from shakhterov95 import box,poly,text,plane,bpy
random.seed(34)
# User-requested cleanup, 2026-12-28: only the four sports-side benches and
# trees/hedges WITHIN the fenced campus. Preserve bins, sport props, stone
# planters, flowers and the exterior public approach alley (depth >20m).
_school34_removed=[]
def _school34_face_count():
    g=m.groups.get(m.group)
    return len(g[1]) if g else 0
def _school34_mark(first,kind,x,d):
    end=_school34_face_count()
    if end>first:_school34_removed.append({'group':m.group,'first':first,'end':end,'kind':kind,'x':x,'depth':d})
def _school34_campus(x,d):
    return -115<=x<=76 and -99<=d<=20

for k,c in dict(Grass='708943',Leaf='3e692e',Bud='91ab48',Pine='234c37',Wood='91502d',Road='5c5b5c',
    Meadow='658449',Fence='195b48',Court='315e61',Track='a46a56',Bark='624733',
    Lime='749442',Birch='a7ba61',Zinc='a5b2bf',Maroon='842d37',ClayCourt='843e45').items():
    m.material(k,c)
m.material('Panels34','a7baba',tile=(6,3.3,2,2))
m.material('Turf34','608451',tile=(7,7,1,1))
m.material('Asphalt34','737374',tile=(4,4,1,1))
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

def block(a,b,c,d,h,base=0):
    rect(a,b,c,d,h,'Panels34',h-base if base else None)
    if base:rect(a-.04,b+.04,c-.04,d+.04,base+.24,'Frame',.36)
    else:rect(a-.04,b+.04,c-.04,d+.04,1.42,'Frame')
    rect(a-.19,b+.19,c-.19,d+.19,h+.14,'Slate',.16)
    rect(a,b,c,d,h+.2,'Roof',.06)

def facade(x,d,length,angle=0,floors=3,main=False,raised=False):
    p=plane(x,d,angle)
    n=round(length/6)
    bay=length/n
    for i in range(n):
        u=(i+.5)*bay-length/2
        if main and i==n-1:continue
        for j in range(floors):
            if main and j==0 and abs(x+u+15.5)<5:continue
            glass=random.choice(['Glass','Glass','Glass','Smoke','Teal'])
            world_x=x+u*cos(angle)
            if raised and j==0 and -30.69<world_x<3.92:continue
            if raised and d==-27 and j==0 and -33.5<world_x<6.7:continue
            if raised and j==1 and d==-40 and abs(world_x+17)<5:continue
            z=3.12+j*3.3
            w=bay-1.08
            h=1.22 if main and j==0 and abs(x+u+15.5)<16 else 1.94
            p(u,.049,z,w+.19,.11,h+.16,'Ivory')
            p(u,.11,z,w,.032,h,glass)
            p(u,.15,z+h*.26,w,.055,.064,'Frame')
            for l in range(1,6):p(u+w*(l/6-.5),.145,z,.067,.06,h,'White')
            p(u,.17,z-h/2-.06,w+.31,.34,.078,'Frame')
        if floors==3 and i%2==0:
            p(u,.09,11.86,1.23,.18,.43,'Shadow')
            for l in range(4):p(u,.19,11.72+l*.09,1.23,.035,.03,'Steel')
    for s in [-1,1]:
        u=s*(length/2-.23)
        low=.1
        top=3.9+3.3*floors
        p(u,.135,(top+low)/2,.14,.15,top-low,'Steel')
        for z in range(1,4+3*floors,3):p(u,.145,z,.185,.19,.06,'Slate')

m.group='Main'
block(-48,27,-7,6,12.25)
block(-48,27,-40,-27,12.25,4.52)
rect(-48,27,-43,-27,.14,'Asphalt34')
# Keep solid end bays. The colonnade is confined to the connector area.
for a,b in [(-48,-30.69),(3.92,27)]:
    rect(a,b,-40,-27,4.4,'Panels34')
    rect(a-.03,b+.03,-40.03,-26.97,1.42,'Frame')
for d in (-39.55,-27.45):
    box(-13.385,d,4.28,34.61,.62,.27,'Frame')
    for i in range(1,8):
        x=-30.69+i*34.61/8
        box(x,d,2.18,.44,.44,4.28,'Frame')
        box(x,d,.96,.46,.46,1.7,'Stripe')
        if d<-30:box(x,-33.5,4.26,.42,12.5,.29,'Frame')
for a,b in [(-48,-35),(14,27)]:block(a,b,-27,-7,12.25)
facade(-10.5,6,75,main=True)
facade(-10.5,-40,75,pi,raised=True)
for x,a in [(-48,pi/2),(27,-pi/2)]:facade(x,-17,46,a)
for d,a in [(-27,0),(-7,pi)]:facade(-10.5,d,49,a,raised=d==-27)
# A single narrow opening on the courtyard side of each solid end.
for x in (-32.85,5.86):
    box(x,-26.94,3.12,2.4,.13,2.04,'Frame')
    box(x,-26.85,3.12,2.24,.06,1.88,'Glass')
    for u in (-.38,.38):box(x+u,-26.8,3.12,.064,.06,1.9,'White')
    box(x,-26.8,3.58,2.27,.06,.062,'White')
for x,a in [(-35,-pi/2),(14,pi/2)]:facade(x,-17,20,a)
# Continuous hipped roof around the courtyard.
def ring(a,b,c,d,z):return [(a,d,z),(b,d,z),(b,c,z),(a,c,z)]
outer=ring(-48.4,27.4,-40.4,6.4,12.5)
ridge=ring(-41.5,20.5,-33.5,-.5,14.24)
inner=ring(-34.7,13.7,-26.7,-7.3,12.5)
for i in range(4):
    for r,t in [(outer,ridge),(ridge,inner)]:
        poly([r[i-1],r[i],t[i],t[i-1]],'Zinc')
    rod(ridge[i-1],ridge[i],.105,'Steel')
    rod(outer[i],ridge[i],.08)
    for r in [outer,inner]:
        n=round(math.dist(r[i-1],r[i])/1.35)
        for j in range(1,n):
            rod(Vector(r[i-1]).lerp(Vector(r[i]),j/n),Vector(ridge[i-1]).lerp(Vector(ridge[i]),j/n),.022,'Steel',4)
for x in [-39,-23,7,18]:
    for d in [-34,-1]:
        box(x,d,14.22,1.3,1.1,1.1,'Steel')
        box(x,d,14.82,1.56,1.36,.14,'Slate')
rect(-35,14,-27,-7,.14,'Asphalt34')
m.group='West'
# The extension has a separate ventilated facade and narrow classroom windows.
for k,c in [('Ocean34','527890'),('Honey34','e9ac4b'),('Apricot34','f39349'),('Sand34','d8c6ae')]:
    m.material(k,c)

def glazing(p,u,z,w=1.66,h=2.06,panes=3):
    p(u,.083,z,w+.14,.105,h+.14,'Ivory')
    p(u,.148,z,w,.04,h,'Glass')
    for j in range(1,panes):p(u+w*(j/panes-.5),.18,z,.055,.05,h,'White')
    p(u,.185,z+h*.26,w,.05,.058,'White')
    p(u,.19,z-h/2-.06,w+.24,.29,.068,'Frame')

def cladding(p,width,bands):
    bottom=.08
    for top,color in bands:
        p(0,.013,(top+bottom)/2,width,.061,top-bottom,color)
        bottom=top
    for i in range(1,math.ceil(width/1.53)):
        p(-width/2+i*1.53,.046,top/2,.012,.008,top-.12,'Steel')
    for i in range(1,round(top/.6)):
        p(0,.046,i*.6,width,.009,.012,'Steel')

bands=[(1.12,'Roof'),(1.6,'Apricot34'),(4.21,'Honey34'),(4.71,'Apricot34'),
       (7.47,'Sand34'),(9.26,'Ocean34')]
for bounds in [(-50,27,-70,-58),(-50,-25,-78,-70),(10,27,-87,-70)]:
    block(*bounds,9.12)
for x,d,w,a in [(-11.5,-58,77,0),(-7.5,-70,35,pi),(-37.5,-78,25,pi),
                (18.5,-87,17,pi),(-25,-74,8,-pi/2),(10,-78.5,17,pi/2)]:
    p=plane(x,d,a)
    cladding(p,w,bands)
    count=round(w/3.15)
    for i in range(count):
        u=((i+.5)/count-.5)*w
        if d==-58 and -21<x+u<-13:continue
        for z in [2.91,6.18]:
            if d==-58 and z<4 and 11<x+u<24:continue
            glazing(p,u,z)
    for sign in (-1,1):p(sign*(w/2-.31),.092,4.7,.59,.15,9.14,'Ocean34')

# Projecting end stairwells with striped returns and continuous glazing.
for x,d,w,a,centre,s in [(27,-72.5,29,-pi/2,-65,1),(-50,-68,20,pi/2,-69,-1)]:
    cladding(plane(x,d,a),w,bands)
    box(x+s*.88,centre,5.62,1.76,5.7,11.24,'Ocean34')
    box(x+s*.88,centre,11.26,1.94,5.87,.11,'Steel')
    p=plane(x+s*1.76,centre,a)
    for i,z in enumerate([1.54,2.56,3.8,5.22,6.67,7.86,9.04]):
        color='Apricot34' if i%3==0 else 'Honey34'
        p(0,.018,z,5.72,.07,.63,color)
        for t in [-1,1]:box(x+s*.88,centre+t*2.85,z,1.77,.062,.63,color)
    glazing(p,0,4.96,2.14,8.94)
    for j in range(1,12):p(0,.2,.49+j*.741,2.19,.06,.105 if j%2==0 else .045,'White')
    for u in [-.54,.54]:p(u,.245,1.31,1.05,.08,1.73,'Slate')
    for j in range(8):p(0,.298,.61+j*.12,2.12,.025,.039,'Steel')
    for t in [-1,1]:
        rod((x+s*.76,centre+t*1.44,11.28),(x+s*.76,centre+t*1.44,11.93),.16)
        box(x+s*.76,centre+t*1.44,11.95,.49,.48,.1,'Slate')

# Enclosed second-storey link. Two transverse support lines leave the middle open.
block(-20,-14,-58,-40,7.99,4.52)
for x,a in [(-20,pi/2),(-14,-pi/2)]:
    p=plane(x,-49,a)
    p(0,.025,6.31,18,.08,3.45,'Sand34')
    p(0,.026,4.49,18,.091,.35,'Slate')
    for u in [-8.44,4.33]:p(u,.08,6.31,1.12,.062,3.43,'Honey34')
    for u,w in [(-3.42,1.22),(-1.06,1.14),(1.3,1.23),(6.98,4.05)]:
        p(u,.087,6.18,w,.064,1.89,'Ocean34')
        p(u,.129,6.13,w,.034,.36,'Honey34')
    for u in [-4.6,-2.23,.12,2.49,4.94]:
        glazing(plane(x+.11*(-sin(a)),-49,a),u,6.42,1.16,1.42,2)
    box(x-sin(a)*(-.35),-49,4.21,.48,18,.37,'Slate')
    for d in [-52.6,-45.4]:box(x+sin(a)*.35,d,2.11,.41,.42,4.07,'Roof')

# Covered entrance facing the original building.
for x in [14.5,16.3,18.1,19.9]:
    box(x,-57.86,2.69,1.8,.22,2.97,'Ocean34')
    for j in [-1,1]:
        box(x+j*.43,-57.73,2.84,.77,.07,2.38,'Glass')
        box(x+j*.09,-57.64,2.45,.035,.09,.55,'White')
rect(11.4,23,-58,-54.85,1.21,'Stone')
for j in range(7):
    rect(11.4,23,-54.85+j*.34,-54.51+j*.34,1.205-.155*j,'Stone')
for x in [11.63,15.38,19.06,22.77]:
    box(x,-54.98,2.97,.34,.38,3.6,'Ocean34')
    rail((x,-54.83,1.21),(x,-52.47,.15))
box(17.2,-55.97,4.83,12.4,4.16,.65,'Ocean34')
box(17.2,-55.97,5.21,12.48,4.24,.13,'Pale')
for j in range(11):box(11.2+j*1.2,-53.878,4.83,.014,.017,.65,'Slate')
for x in range(-46,26,8):
    box(x,-66,9.72,1.46,1.35,.8,'Steel')
    box(x,-66,10.17,1.61,1.57,.14,'Slate')
m.group='Porch'
X=-15.5
rect(X-5.8,X+5.8,6,12,1.94,'Stone')
for i in range(12):
    rect(X-5.8,X+5.8,12+i*.32,12.32+i*.32,1.94-.15*i,'Stone')
    box(X,12.295+i*.32,1.922-.15*i,11.62,.052,.04,'Gold')
box(X,6.5,3.52,7,1,3.16,'Maroon')
for j in range(6):
    x=X+(j-2.5)*1.08
    box(x,7.035,3.23,1.035,.09,2.53,'Bronze')
    box(x,7.095,3.52,.91,.04,1.63,'Glass')
    box(x+.39*(-1)**j,7.17,3.04,.04,.12,.43,'Gold')
box(X,7.11,4.82,7.1,.16,.59,'Gold')
text('ШКОЛА № 34',X,7.22,4.82,4.94,.39,'Maroon')
for s in [-1,1]:
    for d in [7.6,11.55]:rod((X+s*4.44,d,1.94),(X+s*4.44,d,6.42),.147,'Maroon',12)
    u=X+s*5.61
    rail((u,6.2,1.94),(u,12,1.94))
    rail((u,12,1.94),(u,15.84,.16))
    for h in [.27,.69]:rod((u,12,1.94+h),(u,15.84,.16+h),.023,'Maroon')
for x in range(-5,6):box(X+x,9.5,6.23,.13,7,.25,'Shadow')
box(X,9.54,6.52,11.85,7.1,.46,'Frame')
for i in range(82):box(X-5.85+i*.144,13.104,6.54,.038,.045,.41,'Steel')
rod((X,12.85,6.67),(X,12.85,8.74),.036)
for j,c in enumerate(['White','Blue','Red']):
    for i in range(12):
        box(X+.075+i*.15,12.85+.11*sin(i*.7),8.56-j*.34-i*.014,.165,.04,.342,c)
text('105',23.85,6.15,5.48,2.57,1.31,'Navy')
box(23.85,6.08,3.74,2.9,.13,.55,'Blue')
text('пр. Шахтёров',23.85,6.19,3.74,2.56,.31,'White')
box(23.85,6.08,2.38,1.45,.14,.85,'Bronze')
text('им. С. А. Амелина',23.85,6.19,2.4,1.28,.14,'Gold')
m.group='Ground'
rect(-115,76,-99,20,.102,'Grass')
rect(-54,34,-93,19,.119,'Meadow')
rect(-55,-50,-106,20,.138,'Asphalt34')
rect(-54,34,14,19,.139,'Asphalt34')
rect(29,34,-94,18,.137,'Asphalt34')
rect(-52,31,-48,-43,.136,'Asphalt34')
rect(-52,31,-57,-48,.125,'Asphalt34')
rect(-44,-41,-45,-39,.144,'Paving')
rect(-4,-1,-45,-39,.144,'Paving')
rect(-53,31,-95,-91,.14,'Asphalt34')
rect(-22,-9,6,20,.149,'Asphalt34')
rect(-113,-55,-91,-88,.143,'Asphalt34')
rect(-109,-54,16,19,.146,'Asphalt34')
rect(-62,-54,-35,-32,.148,'Paving')
rect(-100,-56,-94,-91,.126,'Paving')
# Existing KMC1 workshop 89918296064 occupies x=57.9..70.9, d=-76.4..-41.7.
# Keep the original building, with a paved approach across the former canopy site.
rect(34,53,-90,-53,.13,'Turf34')
rect(35,47,-46,7,.13,'Turf34')
rect(50,72,-38,12,.13,'Turf34')
rect(31,58.4,-52,-48,.154,'Paving')
rect(54,58.3,-78,-40,.158,'Asphalt34')
rect(58.3,72,-42,-40,.158,'Asphalt34')
rect(54,57,-93,-78,.15,'Asphalt34')
rect(30,57,-95,-91,.152,'Asphalt34')
# Only the sheet metal roof is in this FBX. The 3.5 m walls belong to the
# existing workshop in the same city tile. Align the ridge with its long axis.
def roof_point(u,v,z):
    return (64.4693+u-.00459*v,-59.0429+v+.00528*u,z)
for sign in (-1,1):
    e=sign*6.66
    def slope(v):
        return [roof_point(0,v,4.52),roof_point(e,v,3.64),
                roof_point(e,v,3.47),roof_point(0,v,3.47)]
    a,b=slope(-17.56),slope(17.56)
    for i in range(4):
        face=[a[i-1],a[i],b[i],b[i-1]]
        if i:poly(face if sign<0 else face[::-1],'Blue')
    poly(a if sign<0 else a[::-1],'Blue')
    poly(b if sign>0 else b[::-1],'Blue')
    for j in range(1,32):
        v=-17.56+j*35.12/32
        rod(roof_point(0,v,4.52),roof_point(e,v,3.64),.018,'Ocean34',4)
rod(roof_point(0,-17.57,4.52),roof_point(0,17.57,4.52),.068,'Blue')
# The promenade is a single continuous surface, from the gate to the avenue.
m.group='Walk'
rect(-47,-26,19,64,.103,'Meadow')
rect(-28,-10,19,64,.11,'Grass')
rect(-10.7,22,20,121,.106,'Grass')
rect(-20.3,-10.7,19,121.95,.16,'Asphalt34')
rect(-47,-26,31,33.4,.15,'Asphalt34')
rect(-28,-25.6,20,65,.151,'Asphalt34')
rect(-41,-20.3,36,38.5,.153,'Asphalt34')
rect(-41.51,-20.3,64.1,67.16,.154,'Asphalt34')
rect(-23.7,-21.37,66.6,102.21,.141,'Asphalt34')
for d in [73.7,88.7,100.63]:rect(-22.7,-20.3,d-1.1,d+1.1,.153,'Asphalt34')
rect(-24,-20.3,33.8,40.5,.157,'Asphalt34')
rect(-25.5,-20.3,60.9,66,.158,'Asphalt34')
# Access lane, bays and three circular pedestrian nodes.
rect(3,26,29,106,.123,'Asphalt34')
rect(3,22,106,109,.122,'Asphalt34')
rect(-10.7,22,114,117,.156,'Asphalt34')
for d in range(31,105,3):
    if min(abs(d-i) for i in [37,64,90])>2:
        box(5.65,d,.128,5.1,.068,.008,'Frame')
def round_pad(x,d,r,z):
    for i in range(40):
        a,b=i*pi/20,(i+1)*pi/20
        def rim(t,h):return (x+r*cos(t),d+r*sin(t),h)
        poly([(x,d,z),rim(b,z),rim(a,z)],'Asphalt34')
        poly([rim(a,z),rim(b,z),rim(b,.095),rim(a,.095)],'Asphalt34')
for d in [37,64,90]:
    rect(-10.7,3.2,d-1.42,d+1.42,.155,'Asphalt34')
    round_pad(-4.5,d,4.62,.159)
    for side in (-1,1):
        p=plane(-4.5,d+side*3.86,pi if side>0 else 0)
        for u in (-.77,.77):
            p(u,0,.4,.086,.51,.5,'Black')
            p(u,-.24,.75,.08,.08,.75,'Black')
        for j in range(5):p(0,-.2+j*.1,.68,2,.084,.06,'Wood')
        for j in range(3):p(0,-.23,.84+j*.12,2,.063,.1,'Wood')
    bin(-6.25,d+3.46,.159)
for d in [26,44,57,72,83,98,112]:
    for s in [-1,1]:
        x=X+s*4.68
        rod((x,d,.16),(x,d,4.11),.069,'Slate')
        box(x,d,.5,.21,.21,.78,'Shadow')
        rod((x,d,4.1),(x-s*.79,d,4.43),.053,'Slate')
        box(x-s*.81,d,4.43,.75,.33,.13,'Slate')
        box(x-s*.81,d,4.355,.59,.29,.05,'Ivory')
# Oval with three marked lanes and two distinct ball courts.
m.group='Track'
cx,cd=-84,-37
rect(-107,-61,-91,17,.15,'Turf34')
def oval(r):
    return [(cx+r*cos(t),cd+s*30+r*sin(t)) for s in (1,-1)
            for t in [(0 if s==1 else pi)+pi*j/40 for j in range(41)]]
def ribbon(a,b,z,k):
    for i in range(len(a)):
        poly([(*p,z) for p in (a[i-1],a[i],b[i],b[i-1])],k)
ribbon(oval(18),oval(22.1),.165,'Track')
for r in [18.1,19.4,20.7,22]:
    ribbon(oval(r),oval(r+.07),.17,'Ivory')
for d in [-61,-60,-59,-58,-57,-56,-37]:box(-63.95,d,.172,4,.065,.008,'White')
def stripe(x,d,w,t):box(x,d,paint,w,t,.006,'Ivory')
def circle(x,d,r):
    def loop(v):return [(x+v*cos(i*pi/24),d+v*sin(i*pi/24)) for i in range(48)]
    ribbon(loop(r),loop(r+.088),paint+.005,'Ivory')
def pitch(x,d,w,t):
    if w<t:stripe(x,d,w,.092)
    for s in [-1,1]:
        stripe(x+s*w/2,d,.094,t)
        stripe(x,d+s*t/2,w,.094)
paint=.154
pitch(cx,-25,28,44)
circle(cx,-25,4.1)
for s in [-1,1]:
    d=-25+22*s
    stripe(cx,d-s*6,14,.1)
    for j in [-1,1]:
        stripe(cx+j*7,d-3*s,.09,6)
        u=cx+j*2.5
        rod((u,d,.16),(u,d,2.21),.06,'White')
        rod((u,d,2.21),(u,d+s*1.48,.18),.045,'Frame')
        rod((u,d,.18),(u,d+s*1.48,.18),.045,'Frame')
    rod((cx-2.5,d,2.21),(cx+2.5,d,2.21),.061,'White')
    for j in range(-9,10):rod((cx+j*.25,d,2.21),(cx+j*.25,d+s*1.48,.18),.009,'Frame',4)
    for j in range(1,8):
        v=d+s*1.48*j/8
        rod((cx-2.5,v,2.21-j*.254),(cx+2.5,v,2.21-j*.254),.009,'Frame',4)
rect(-100,-68,-72,-55,.177,'ClayCourt')
rect(-98,-70,-71,-56,.185,'Court')
paint=.189
pitch(cx,-63.5,28,15)
# Basketball halfway line runs across the short axis.
stripe(cx,-63.5,.1,15)
circle(cx,-63.5,1.81)
for s in [-1,1]:
    x=cx+14*s
    stripe(x-s*5.8,-63.5,.1,4.9)
    for j in [-1,1]:stripe(x-2.9*s,-63.5+j*2.45,5.8,.09)
    circle(x-s*5.8,-63.5,1.8)
    box(x+s*.84,-63.5,1.95,.16,.16,3.8,'Blue')
    box(x-s*.15,-63.5,3.77,2,.16,.16,'Blue')
    box(x-s*1.15,-63.5,3.79,.11,1.84,1.12,'Ivory')
    for j in [-1,1]:
        box(x-s*1.22,-63.5+j*.32,3.51,.045,.045,.51,'Maroon')
        box(x-s*1.22,-63.5,3.51+j*.25,.045,.66,.04,'Maroon')
    for j in range(16):
        def hoop(k):return (x-s*1.49+.23*cos(k*pi/8),-63.5+.23*sin(k*pi/8),3.24)
        rod(hoop(j),hoop(j+1),.024,'Red',5)
        if j%2==0:rod(hoop(j),(x-s*1.49+.15*cos(j*pi/8),-63.5+.15*sin(j*pi/8),2.9),.012,'Frame',4)
rect(-114,-108,-30,10,.149,'Court')
for d in range(-28,10,4):
    for x in [-113,-109]:box(x,d,1,.065,.06,1.72,'White')
    box(-111,d,1.84,4.06,.07,.07,'White')
rect(-73,-58,-88,-81,.154,'Gold')
for j in range(5):
    x=-71+j*2.6
    h=1.6+j*.21
    for d in [-86,-84]:rod((x,d,.15),(x,d,h),.055,'Navy')
    rod((x,-86,h),(x,-84,h),.044,'Yellow')
for d in [-78,-71,-64,-57]:
    _first_bench=_school34_face_count()
    bench(-57,d,.14)
    _school34_mark(_first_bench,'bench',-57,d)
    bin(-55.63,d,.14)
m.group='Fence'
def fence(x,d,u,v,h=1.96):
    length=math.hypot(u-x,v-d)
    a=math.atan2(v-d,u-x)
    p=plane(x,d,a)
    n=math.ceil(length/2.54)
    for i in range(n+1):p(i*length/n,0,h/2+.1,.079,.08,h,'Fence')
    for j in range(5):p(length/2,0,.24+j*(h-.26)/4,length,.026,.027,'Fence')
    for i in range(int(length/.162)):
        t=(i+.5)*.162
        pts=[(x+cos(a)*(t+w),d+sin(a)*(t+w),z) for w,z in [(-.009,.23),(.009,.23),(.009,h+.09),(-.009,h+.09)]]
        poly(pts,'Fence')
        poly(pts[::-1],'Fence')
for line in [(-115,-99,-115,20),(-115,20,-90,20),(-87,20,-19,20),(-12,20,76,20),
             (76,20,76,-99),(76,-99,36,-99),(28,-99,-50,-99),(-55,-99,-115,-99),
             (-101,-73,-67,-73,3),(-101,-54,-67,-54,3),(-101,-73,-101,-54,3),
             (-67,-73,-67,-65,3),(-67,-62,-67,-54,3)]:fence(*line)
for s in [-1,1]:
    u=X+s*3.5
    rod((u,20,.14),(u+s*2.7,20,2.1),.057,'Green')
    box(u,20,1.26,.15,.15,2.3,'Green')
    box(u,20,2.44,.2,.2,.09,'Steel')
for a,b in [(-46,-27),(-12,-4),(0,9)]:
    rect(a,b,-55,-50,.184,'Stone')
    rect(a+.14,b-.14,-54.86,-50.14,.2,'Grass')
rect(11,24,-52.46,-47,.154,'Paving')
m.group='Park'
def crown(x,d,z,r,h,k):
    _first_crown=_school34_face_count()
    rings=[]
    for j in range(3):
        ring=[]
        for i in range(7):
            t=i*2*pi/7+j*.39
            v=r*random.uniform(.81,1.16)*(.76 if j!=1 else 1)
            ring.append((x+v*cos(t),d+v*sin(t),z+h*((j-1)*.62+random.uniform(-.14,.14))))
        rings.append(ring)
    for i in range(7):
        poly([rings[2][i],rings[2][i-1],(x,d,z+h)],k)
        poly([rings[0][i-1],rings[0][i],(x,d,z-h)],k)
        for a,b in zip(rings,rings[1:]):
            poly([a[i],a[i-1],b[i-1]],k)
            poly([a[i],b[i-1],b[i]],k)
    # Low hedge/bush crowns only; tree crowns belong to tree() as a single piece.
    if z<1.6 and _school34_campus(x,d):_school34_mark(_first_crown,'bush',x,d)
for a,b in [(-46,-27),(-12,-4),(0,9)]:
    for x in range(a+1,b):crown(x,-52.5,.7,.76,.62,'Leaf')
def tree(x,d,r=2.2):
    _first_tree=_school34_face_count()
    k=random.choice(['Leaf','Lime','Pine'])
    z=random.uniform(4.5,6.1)
    rod((x,d,.09),(x,d,z),.14,'Bark',7)
    for j in range(3):
        a=j*2*pi/3+d
        u,v=x+r*.55*cos(a),d+r*.55*sin(a)
        rod((x,d,2.1),(u,v,z),.077,'Bark',5)
        crown(u,v,z,r*.77,r*1.16,k)
    crown(x,d,z+r*.84,r*.83,r,random.choice(['Lime','Leaf','Birch']))
    if _school34_campus(x,d):_school34_mark(_first_tree,'tree',x,d)
for x,d in [(-7,24),(-4,28),(-8,45),(-6,49),(-7,55),(-5,73),(-7,78),(-5,82),(-6,101),
            (-22,26),(-23,32),(-23,45),(-22,51),(-23,56),(-20.87,70),(-20.87,79),(-20.87,93),(-20.87,97)]:
    tree(x,d,random.uniform(1.7,2.52))
for x in range(-109,49,6):
    if -24<x<-7 or -98<x<-70:continue
    tree(x,12.2 if -50<x<30 else 14,random.uniform(1.6,2.4))
for x in range(-111,49,6):
    if -60<x<-48 or 24<x<40:continue
    tree(x,-97,2.38)
for d in range(-84,14,6):
    if d<-32 or d>10:tree(-111,d)
    if d>-51:tree(48,max(d,-46))
for x in range(-46,27):
    if abs(x-X)>7.1:
        crown(x,8.52,.83,.76,.76,random.choice(['Leaf','Pine']))
        if x%3==0:crown(x,9.79,.49,.59,.42,'Lime')
for d in range(-39,6,2):
    crown(28,d,.69,.88,.72,'Leaf')
    crown(-49,d,.69,.86,.72,'Lime')
# Paired tapered planters point inward, leaving a gap down the middle.
def flowerbed(d,side):
    def point(t,k,z):
        w=1.42*math.sqrt(max(0,1-t*t))*(1-.82*t)
        return (X+side*(.4*t+k*w),d+side*(3.92-3.39*t),z)
    for j in range(30):
        a,b=(j-15)/15,(j-14)/15
        for sign in (-1,1):
            rod(point(a,sign,.31),point(b,sign,.31),.075,'Stone',5)
            v=[point(a,sign,.16),point(b,sign,.16),point(b,sign,.31),point(a,sign,.31)]
            poly(v if sign<0 else v[::-1],'Stone')
        color=(['White','Yellow','Leaf','Wine'] if side<0 else ['Leaf','Wine','Red','Blue'])[int(j*4/30)]
        bed=[point(a,-1,.32),point(b,-1,.32),point(b,1,.32),point(a,1,.32)]
        poly(list(dict.fromkeys(bed)),color)
        for k in range(-3,4):
            t=(a+b)*.5
            if abs(k)*.38+.23>1.42*math.sqrt(1-t*t)*(1-.82*t):continue
            u=X+side*(.4*t+k*.38)
            v=d+side*(3.92-3.39*t)
            color=(['White','Yellow','Leaf','Wine'] if side<0 else ['Leaf','Wine','Red','Blue'])[int((t+1)*1.99)]
            # Small faceted flower clusters kept inside the stone rim.
            ring=[(u+.197*cos(i*pi/3),v+.134*sin(i*pi/3),.327) for i in range(6)]
            for i in range(6):
                poly([ring[i],ring[i-1],(u,v,.42+.04*sin(k+j))],color if (i+j+k)%17 else 'Ivory')
for d in [47,76,105]:
    for side in [-1,1]:flowerbed(d,side)
for i in range(12):
    a=i*pi/6
    crown(X+cos(a)*.96,28.5+sin(a)*.96,.415,.38,.28,'Leaf')
    crown(X+cos(a)*.79,28.5+sin(a)*.79,.65,.26,.23,'Yellow')
crown(X,28.5,.5,.68,.43,'Wine')
# Convert reference grid to building-local coordinates before UV projection.
shift=Vector((8.7,-37.3,0))
for verts,faces,colors in m.groups.values():
    verts[:]=[tuple(Vector(p)+shift) for p in verts]
for o in m.scene.objects:o.location+=shift
# Optional audit mode yields exact original face digests + target ranges for
# verifying selective edits on the existing editable .blend without rebuilding it.
if 'school34-cleanup-manifest' in sys.argv:
    import hashlib,struct,json
    def baseline_digest(verts,faces,colors):
        h=hashlib.sha256()
        for face,k in zip(faces,colors):
            mat=('S95_'+k).encode('utf-8');h.update(struct.pack('<II',len(face),len(mat)));h.update(mat)
            for i in face:h.update(struct.pack('<3f',*verts[i]))
        return h.hexdigest()
    output={'groups':{key:{'faces':len(faces),'vertices':len(verts),'digest':baseline_digest(verts,faces,colors)}for key,(verts,faces,colors)in m.groups.items()},'removed':_school34_removed}
    (m.out/'school34-cleanup-manifest.json').write_text(json.dumps(output,indent=2,ensure_ascii=False))
    print('SCHOOL34_CLEANUP_MANIFEST',len(_school34_removed),flush=True)
    sys.exit(0)
# Compact only the two altered generated meshes, preserving every other face,
# material assignment, planter and source random sample exactly.
for key in {r['group'] for r in _school34_removed}:
    verts,faces,colors=m.groups[key]
    removed={i for r in _school34_removed if r['group']==key for i in range(r['first'],r['end'])}
    new_v=[];new_f=[];new_c=[]
    for i,(face,k) in enumerate(zip(faces,colors)):
        if i in removed:continue
        new_f.append(tuple(range(len(new_v),len(new_v)+len(face))))
        new_v.extend(verts[j] for j in face);new_c.append(k)
    m.groups[key]=(new_v,new_f,new_c)
m.palette[:]=[item for item in m.palette if item[0][4:] in {k for _,_,keys in m.groups.values() for k in keys} or item[0][4:] in ['Navy','White','Maroon','Gold']]
m.export('School34','S34_')
if 'preview' in sys.argv:
    # Render-only stand-in for the map mesh. Never export it in the school FBX.
    bpy.ops.mesh.primitive_cube_add(size=1,location=Vector((64.4693,59.0429,1.75))+shift)
    workshop=bpy.context.object
    workshop.dimensions=(12.85,34.65,3.5)
    workshop.rotation_euler.z=-.00459
    workshop.data.materials.append(m.mats['Frame'])
    def at(x,d,z):return Vector((x,-d,z))+shift
    # Neighbour for context only.
    with bpy.data.libraries.load(str(m.root/'Art/Blender/Shakhterov97.blend')) as (src,dst):
        dst.objects=src.objects
    for o in dst.objects:
        m.scene.collection.objects.link(o)
        o.location+=at(-60.5,85.7,0)
    views=[('link',at(26,-49,2.05),at(-17,-49,3.55),31),
               ('west',at(37,-43,3),at(24,-66,4.7),29),
               ('overview',at(56,-14,46),at(-9,-61,2),35),
               ('columns',at(10,-10,2.1),at(-11,-33,4.4),25),
               ('passage',at(-40,-51,2),at(-17,-39,4.2),24),
               ('entrance',at(-15.5,31,3.1),at(-15,6,5),33),
               ('grounds',at(-157,138,178),at(-31,-22,0),34),
               ('alley',at(-17,68,2.1),at(-15,9,5),38),
               ('sport',at(-112,-82,15),at(-75,-41,2),27)]
    if 'alley-only' in sys.argv:
        m.preview([('promenade',at(-17,70,134),at(-15.5,70,0),31),
                   ('alley',at(-18.3,95,2.15),at(-15,10,5),33)])
        sys.exit(0)
    m.preview([('yard',at(63,45,103),at(13,-36,0),31),
               ('workshop',at(-28,-83,67),at(42,-51,0),36)])
    if 'yard-only' not in sys.argv:m.preview(views[:4] if 'west-only' in sys.argv else views)
