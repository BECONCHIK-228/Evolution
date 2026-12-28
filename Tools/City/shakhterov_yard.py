"""From repo root: Blender 5.3 -b --factory-startup --python Tools/City/shakhterov_yard.py
Requires shapely 2.1 in Blender Python or work/yard313. East, north, up in metres.
KMC1 footprints, Yandex satellite 86.12195,55.40310. Panorama 2025 views
86.120666,55.403096 / 86.122495,55.403774 / 86.123099,55.403842.
Blind sides, porch dimensions, play equipment and individual glazing are estimates.
"""
import bpy, sys, random, math
from pathlib import Path
from mathutils import Matrix, Vector
from collections import defaultdict
sys.path.insert(0,'work/yard313')
from shapely import Polygon, LineString, Point, union_all, constrained_delaunay_triangles, set_precision
from shapely.geometry.polygon import orient

root=Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(5864)
houses={
 '60':(976.36,1830.03,10,[(997.1,1884.7),(940.4,1784),(955.6,1775.4),(1012.4,1876.1)]),
 '58':(935.82,1744.09,12,[(914.5,1731.4),(948.5,1712.8),(957.1,1728.4),(937.4,1739.2),(952.9,1767.6),(938.6,1775.4)]),
 '58B':(1026.66,1783.73,16,[(1011.3,1791.2),(1015.9,1770.5),(1042,1776.2),(1037.4,1797)]),
 '62':(1078.97,1796.43,18,[(1069.9,1811.9),(1061.1,1795.4),(1088.1,1781),(1096.9,1797.4)]),
 '64':(1065.93,1840.88,16,[(1056.4,1857.5),(1046.8,1839.6),(1075.5,1824.3),(1085,1842.1)])}
palette=dict(cream='e1c98d',amber='ad573b',pink='ba8170',sand='cdbfa9',ivory='e2ded1',
 cocoa='74544e',taupe='a08d83',clay='bc775a',stone='aaa39a',plum='604844',slate='55555a',
 frame='e4e6df',silver='abb7b9',steel='465259',black='242e35',dark='293b4a',glass='567488',
 cloud='8196a2',curtain='b5b4ac',sky='96b0bf',blue='295b94',yellow='efbd45',red='be4735',
 green='38775b',asphalt='55565a',walk='a49e94',curb='bab5aa',joint='756f69',patch='494d51',
 play='ba9a73',court='668481',soil='787057',roof='696b70',grass='73894f')
palette.update(berry='c32a58',leaf='29854a',chocolate='422e29',gold='f5c739',navy='263f88',
               wheat='f7d598',orange='f18346',aqua='54bbce',scarlet='bf352d',violet='825e98')
mats={}
for k,v in palette.items():
    m=bpy.data.materials.new('Yard_'+k)
    m.diffuse_color=tuple((b/255)**2.2 for b in bytes.fromhex(v))+(1,)
    m.roughness=.24 if k in ('dark','glass','sky','cloud') else .78
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=m.roughness
    mats[k]=m
batches=defaultdict(lambda:([],[],[]))
def add(c,pts,faces):
    v,f,s=batches[group]
    n=len(v)
    v.extend((x-ox,y-oy,z) for x,y,z in pts)
    for face in faces:
        f.append(tuple(n+i for i in face))
        s.append(c)
def axis(a,b):
    global ax,ay,dx,dy
    ax,ay=a
    length=math.dist(a,b)
    dx,dy=(b[0]-ax)/length,(b[1]-ay)/length
    return length
def loc(x,d):
    return ax+x*dx+d*dy,ay+x*dy-d*dx
def box(c,x,d,z,w,t,h):
    # Positive depth points out of a counterclockwise footprint.
    add(c,[(*loc(x+i*w/2,d+j*t/2),z+k*h/2) for k in (-1,1)
           for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))],
        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def face(c,x,d,z,w,h):
    add(c,[(*loc(x+i*w/2,d),z+j*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,2,3)])
def surface(c,shape,z):
    for tri in constrained_delaunay_triangles(set_precision(shape,.002)).geoms:
        add(c,[(x,y,z) for x,y in list(orient(tri).exterior.coords)[:3]],[(0,1,2)])
def beam(c,a,b,r):
    a,b=Vector(a),Vector(b)
    v=(b-a).normalized()
    u=v.orthogonal().normalized()*r
    w=v.cross(u)
    add(c,[p+u*math.cos(i*math.pi/4)+w*math.sin(i*math.pi/4) for p in (a,b) for i in range(8)],
        [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]+[tuple(range(7,-1,-1)),tuple(range(8,16))])
def rail(c,x,a,z,b,h,r=.025):
    beam(c,(*loc(x,a),z),(*loc(x,b),h),r)
font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial.ttf')
fonts={'plain':font,'bold':bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Black.ttf'),
       'script':bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf')}
def lettering(txt,x,d,z,w,h,color='frame',style='plain'):
    f=bpy.data.curves.new(txt,'FONT')
    f.font=fonts[style]
    f.body=txt
    f.resolution_u=5
    o=bpy.data.objects.new(txt,f)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    xs=[v.co.x for v in mesh.vertices]; ys=[v.co.y for v in mesh.vertices]
    bounds={id(a):(min(a),max(a)-min(a)) for a in (xs,ys)}
    def norm(a,v):
        low,span=bounds[id(a)]
        return (v-low)/span-.5
    add(color,[(*loc(x+w*norm(xs,v.co.x),d),z+h*norm(ys,v.co.y)) for v in mesh.vertices],
        [tuple(p.vertices) for p in mesh.polygons])
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.curves.remove(f)
def window(x,d,z,w,h,n,bal=False):
    style=rng.choice(['frame','frame','silver','ivory'])
    box('slate',x,d+.033,z,w+.14,.09,h+.14)
    if not bal:
        for sign in (-1,1):
            box('stone',x+sign*(w/2+.065),d+.085,z,.077,.14,h+.14)
        box('stone',x,d+.083,z+h/2+.055,w+.2,.156,.085)
    face(style,x,d+.084,z,w+.04,h+.04)
    glass=rng.choice(['glass','dark','sky','cloud','glass'])
    for j in range(n):
        xx=x-w/2+w*(j+.5)/n
        face(rng.choice([glass]*6+['dark','curtain','cloud']),xx,d+.096,z,w/n-.062,h-.095)
        if rng.random()<.13:face('curtain',xx-w/n*.29,d+.10,z,w/n*.24,h-.105)
    box('silver',x,d+.091,z-h/2,w+.17,.20,.055)
    if bal:
        face(style,x,d+.116,z-h*.25,w,.048)
        face('silver',x,d+.118,z-h*.33,w,.028)
        if rng.random()<.24:face(rng.choice(['ivory','taupe','cloud']),x,d+.113,z-h*.38,w-.04,h*.21)
    elif rng.random()<.25:face(style,x,d+.111,z+.32,w,.048)
def ac(x,z,d):
    box('ivory',x,d+.2,z,.79,.38,.52)
    for j in range(7):face('steel',x-.09,d+.396,z-.165+j*.055,.43,.028)
    for k in (-.25,.25):box('steel',x+k,d+.19,z-.29,.047,.42,.05)
walks=[]
tiled=[]
landings=[]
def path(width,*points):walks.append(LineString(points).buffer(width/2,quad_segs=6))
def flight(x,w,top,count,start=1.65,ramp=0,color='stone',sides=True):
    end=start+count*.31
    for j in range(count):
        h=.204+(top-.204)*(count-j)/(count+1)
        d=start+(j+.5)*.31
        box('joint',x,d,h/2,w,.311,h)
        box(color,x,d,h,w+.024,.314,.034)
        box('silver',x,d+.123,h+.019,w-.04,.026,.008)
    if ramp:
        u=x+ramp*(w/2+.5)
        add('slate' if color=='pink' else 'curb',[(*loc(v,d),h) for d,h in
            ((start,top),(end+.28,.208),(start,.1),(end+.28,.1)) for v in (u-.5,u+.5)],
            [(0,2,3,1),(4,6,2,0),(5,1,3,7),(6,7,3,2)])
    if not sides:return
    for u in (x-w/2,x+w/2)+((x+ramp*(w/2+1),) if ramp else ()):
        for d,h in ((.42,top),(start,top),(end,.22)):
            rail('steel',u,d,h-.05,d,h+.91)
        for h in (.48,.91):
            rail('silver',u,.42,top+h,start,top+h)
            rail('silver',u,start,top+h,end,.22+h,.031)

def doors(x,d,top,trim='black',glass='glass',double=True):
    box(trim,x,d,top+1.16,1.82,.19,2.32)
    for k in (-1,1):
        u=x+k*.44
        face(glass,u,d+.101,top+1.29,.797,1.52)
        face(trim,u,d+.107,top+1.92,.8,.064)
        if k==1 and not double:continue
        face('silver',u,d+.11,top+.23,.79,.33)
        rail('silver',x+k*.105,d+.17,top+.84,d+.17,top+1.28)
    box('ivory',x,d+.43,top+2.39,.51,.19,.072)
    box('steel',x+.997,d+.07,top+1.23,.154,.09,.32)
    for j in range(4):face('silver',x+.997,d+.12,top+1.15+.04*j,.09,.014)

def apron(label,x,w,depth,length):
    path(w+.22,loc(x,.1),loc(x,length))
    p=Polygon([loc(x+u,d) for u,d in ((-w/2,0),(w/2,0),(w/2,depth),(-w/2,depth))])
    landings.append((label,p))
    print('Porch',label,*[round(t,2) for t in loc(x,2.85 if label.startswith('60/') else 1.18)])

def entrance(x,name,number=1):
    if name=='60':
        color=['plum','red','green','cream'][number-1]
        apron('60/'+str(number),x,5.25,3.55,9)
        box('stone',x,1.49,.27,5,3,.54)
        box('slate',x,1.14,1.75,4.76,2.26,2.39)
        for u in (-2.23,2.23):
            box('stone',x+u,1.29,1.75,.34,2.56,2.45)
        for u in (-1.53,1.53):window(x+u,2.26,1.69,1.05,2.15,2)
        doors(x,2.33,.54,'frame','dark')
        flight(x,5,.54,2,3,sides=False)
        box(color,x,1.53,3.47,5.63,3.24,1.08)
        for j in range(8):box(color,x,3.177,3.01+.13*j,5.61,.062,.083)
        box('silver',x,1.55,4.04,5.72,3.32,.06)
        face('blue',x-1.97,2.624,2.04,.43,.33)
        lettering(str(number),x-1.97,2.637,2.04,.17,.23)
        return
    tower=name in ('62','64')
    w=7.1 if tower else 6.85 if name=='58B' else 3.85
    h=1.35 if tower else .84 if name=='58B' else .94
    n=7 if tower else 4
    apron(name+'/'+str(number),x,w,1.65+n*.31,6.6 if tower else 5.5)
    box('joint',x,.81,(h-.06)/2,w,1.69,h-.06)
    box('stone',x,.84,h-.03,w,1.7,.06)
    flight(x,w,h,n,color='taupe' if tower else 'stone')
    if tower:
        for u in (-1.98,1.98):doors(x+u,.156,h,'black','dark')
        for u in (-.58,.58):
            rail('black',x+u,1.65,h,1.65,h+.95)
            rail('black',x+u,3.82,.2,3.82,1.18)
            rail('black',x+u,1.65,h+.95,3.82,1.18,.042)
        for u in (-.3,.3):
            for r in (-.095,.095):rail('steel',x+u+r,1.65,h+.08,4.14,.274,.036)
        box('sand',x,.06,h+1.22,2.02,.16,2.42)
        window(x,.17,h+1.66,.68,1.13,2)
        box('cocoa',x,1.24,h+2.66,w+.76,2.61,.46)
        box('plum',x,1.24,h+2.94,w+.92,2.73,.113)
        for u in (-1.48,1.48):
            d=10 if name=='64' else 7
            rail('black',x+u,d,.11,d,.94,.055)
            for z,c in ((.69,'red'),(.77,'frame')):rail(c,x+u,d,z,d,z+.07,.057)
    elif name=='58B':
        doors(x-1.55,.18,h,'black','black',False)
        window(x+1.65,.07,h+1.44,1.24,1.39,2)
        for k in range(23):box('plum',x,2.67-k*.122,h+2.49+k*.022,7.36,.134,.09)
        for u in (-3.42,3.42):
            rail('plum',x+u,0,h+1.8,2.6,h+2.45,.065)
    else:
        doors(x,.24,h,'steel','dark')
        box('taupe',x,1.02,h+2.54,w+.31,2.21,.29)
        face('blue',x+1.37,.11,h+1.72,.59,.36)
        lettering(str(number),x+1.37,.12,h+1.72,.21,.23)
    for u in (-w/2+.08,w/2-.08):box('steel',x+u,1.48,h+1.25,.115,.115,2.5)

def disc(c,x,d,z,r):
    add(c,[(*loc(x+r*math.cos(j*math.pi/12),d),z+r*math.sin(j*math.pi/12)) for j in range(24)],[tuple(range(24))])
def berries(x,d,z,s):
    for row in range(3):
        for j in range(3-row):
            u=x+s*(j-(2-row)/2)*.29
            v=z-row*s*.26
            disc('ivory',u,d,v,.153*s)
            disc('berry',u,d+.009,v,.137*s)
            disc('frame',u-.044*s,d+.015,v+.052*s,.026*s)
    for k in (-1,1):
        beam('leaf',(*loc(x,d),z+.15*s),(*loc(x+k*.18*s,d),z+.35*s),.052*s)
def sign(kind,x,w,z,d):
    def panel(c):box(c,x,d-.075,z,w,.14,.83)
    def label(t,u=0,width=None,height=.48,c='frame',style='bold'):
        lettering(t,x+u,d+.026,z,width or w-.24,height,c,style)
    if kind=='kalina':
        panel('chocolate')
        label('Калина',-1.55,2.23,.43,'ivory','script')
        label('Малина',1.55,2.23,.43,'ivory','script')
        berries(x,d+.03,z+.12,.81)
    elif kind=='pack':
        panel('gold')
        lettering('УПАКЦЕНТР',x+.425,d+.011,z-.009,w-1.11,.57,'ivory','bold')
        label('УПАКЦЕНТР',.43,w-1.16,.54,'navy')
        for i in range(3):
            box('chocolate',x-w/2+.49+i*.084,d+.02,z-.14+i*.12,.51,.055,.046)
            box('chocolate',x-w/2+.23+i*.084,d+.02,z+.01+i*.12,.049,.055,.33)
    elif kind=='bread':
        panel('chocolate')
        label('Булочная-кондитерская №1',-.28,w-.94,.314,'wheat','script')
        disc('wheat',x+w/2-.43,d+.03,z,.277)
        for k in range(3):disc('amber',x+w/2-.54+k*.105,d+.044,z-.06+k*.054,.048)
    elif kind=='fish':
        panel('steel')
        label('РЫБА',-.96,1.84,.52,'orange')
        label('ТОРИЯ',.94,1.91,.52,'aqua')
        for k in (-1,1):
            for j,c in enumerate(('aqua','orange')):
                u=x+k*(w/2-.38)
                v=z-.12+j*.26
                add(c,[(*loc(u+a*k,d+.02),v+b) for a,b in [(-.28,0),(.075,-.12),(.23,0),(.075,.12)]],[(0,1,2,3) if k>0 else (3,2,1,0)])
    elif kind=='pharmacy':
        for k,c in [(-1,'leaf'),(1,'scarlet')]:box(c,x+k*w/4,d-.07,z,w/2,.14,.76)
        label('АПТЕКА',-w/4-.145,w/2-.64,.36)
        label('ЭКОНОМ',w/4+.145,w/2-.64,.36)
        for a,b in ((.19,.67),(.6,.21)):box('frame',x,d+.04,z,a,.068,b)
    elif kind=='salon':
        panel('ivory')
        label('Ирэн',0,2.39,.73,'violet','script')
        label('САЛОН',-1.91,1.18,.22,'violet')
        label('КРАСОТЫ',1.88,1.22,.22,'violet')
    elif kind=='castle':
        panel('navy')
        for j,t in enumerate(('БЕЛЫЙ','ЗАМОК')):
            lettering(t,x+.29,d+.03,z+.19-j*.38,w-.85,.29,'frame','bold')
        disc('frame',x-w/2+.34,d+.02,z,.304)
        for j in range(3):box('navy',x-w/2+.19+j*.15,d+.046,z,.123,.052,.25+.12*(j%2))
    elif kind=='beer':
        panel('scarlet')
        label('ПИВО',0,w-.22,.48,'wheat')
    elif kind=='yellow':
        panel('gold')
        box('navy',x,d+.018,z-.34,w,.06,.17)
        for j in range(2):
            for i in range(5):box('navy',x-.62+i*.32,d+.019,z+.13-j*.19,.28,.039,.096)

def shop(kind,x,w,top,n,ramp=0):
    # Local x runs left to right as seen from the service lane.
    trim='frame' if kind!='pack' else 'silver'
    commercial=kind not in ('clinic','salon60')
    width={'kalina':4.8,'pack':5.65,'fish':2.8,'castle':6.8,'clinic':2.28,'salon60':2.7}.get(kind,2.95)
    dx={'kalina':-1.94,'clinic':1.32,'salon60':-.94,'pack':-.94}.get(kind,0)
    u=x+dx
    start=1.38 if commercial else 1.63
    apron(kind,u+ramp*.5,width+abs(ramp),start+n*.31+.24,7.3)
    if kind in ('salon','pharmacy','fish','pack','kalina','bread','castle'):
        # Flat edges at the curb, with a continuous paved forecourt at paired doors.
        reach=7.15 if kind in ('salon','pharmacy','fish') else 8.68
        walks.append(Polygon([loc(x+a,b) for a,b in
            ((-w/2,0),(w/2,0),(w/2,reach),(-w/2,reach))]))
    if kind=='salon':
        tiled.append(Polygon([loc(x+a,b) for a,b in ((-2.5,4),(2.3,4),(2.3,6.45),(-2.5,6.45))]))
        for j in range(7):
            for i in range(14):
                c=('pink','stone','cream','clay','taupe')[(7*j+3*i+j*i)%5]
                box(c,x-2.27+i*.33,4.27+j*.31,.209,.322,.301,.014)
    box('joint',x,start/2,(top-.06)/2,w,start,top-.06)
    box('curb',x,start/2,top-.032,w,start,.064)
    flight(u,width,top,n,start,ramp,'pink' if kind in ('castle','pharmacy') else 'curb',kind not in ('kalina','pack'))
    if kind=='pack':
        box('plum',x-w/2,1.79,1.99,.16,3.67,3.99)
        box('pink',x-w/2+.09,1.79,2,.05,3.58,3.64)
        box('pink',x,1.74,3.76,w,3.58,.66)
        box('silver',x,1.74,4.12,w+.1,3.66,.08)
        sign(kind,x,w,3.74,3.63)
        doors(u,.23,top,trim,'dark',False)
        return
    if kind=='kalina':
        face('pink',x,.09,top+1.21,w,2.42)
        berries(u-1.82,.168,top+1.51,1.96)
        for j in range(3):window(x+.13+1.34*j,.13,top+1.34,1.23,1.64,1)
        box('chocolate',x+1.25,.49,top+2.92,5.72,.94,.71)
        sign(kind,x+1.25,5.72,top+2.95,1.12)
        doors(u,.28,top,trim,'dark',False)
        return
    # Glazed outer vestibules, door sidelights, flashing and corner posts.
    dep=1.02 if not commercial else .66
    box('dark',x,dep/2,top+1.18,w-.09,dep,2.36)
    for side in (-1,1):
        box(trim,x+side*(w/2-.05),dep/2,top+1.22,.113,dep+.15,2.5)
        a,b=sorted((x+side*(w/2-.14),u+side*.95))
        if b-a>.26:window((a+b)/2,dep,top+1.21,b-a-.07,2.13,max(1,round((b-a)/1.07)))
    doors(u,dep+.081,top,trim,'glass')
    box('ivory',x,dep/2,top+2.52,w+.11,dep+.31,.19)
    if not commercial:
        box('ivory',x,.73,top+2.55,w+.31,1.62,.39)
        face('navy',u+.48,dep+.2,top+1.55,.36,.48)
        return
    if kind=='castle':
        for j,t in enumerate(('castle','beer','yellow')):sign(t,x+(j-1)*w/3,w/3-.055,top+2.86,dep+.34)
    else:sign(kind,x,w,top+2.82,dep+.34)

def arch(x,z):
    for i in range(20):
        def p(j,r):return (*loc(x+r*math.cos(j*math.pi/20),.345),z+r*math.sin(j*math.pi/20))
        add('cream',[p(i,1.26),p(i,1.55),p(i+1,1.55),p(i+1,1.26)],[(0,1,2,3)])
    rail('cream',x,.31,z+.35,.37,z+.35,.38)
    for k in (-1,1):face('cream',x+k*1.95,.35,z,.98,.28)
def build(name,n,pts):
    global group
    group='Shell'
    poly=Polygon(pts)
    assert poly.exterior.is_ccw
    H=n*2.9+1.1
    surface('roof',poly,H)
    wall={'60':'cream','58':'sand','58B':'clay','64':'taupe','62':'stone'}[name]
    for i,a in enumerate(pts):
        L=axis(a,pts[(i+1)%len(pts)])
        group='Shell'
        face(wall,L/2,0,H/2,L,H)
        box('slate',L/2,0,.49,L,.15,.98)
        box(wall,L/2,-.09,H+.28,L,.23,.57)
        box('silver',L/2,-.09,H+.6,L+.04,.29,.075)
        for j in range(int(L/4)):face('black',2+j*4,.083,.54,.65,.25)
        tower=name in ('62','64','58B')
        if name=='60' and L>100:
            # Four stair cores, nine gallery bays per half of the long slab.
            pitch=L/4
            for j in range(4):
                x=pitch*(j+.5)
                if i==2:
                    box('amber',x,.075,H/2+1,4.75,.24,H+1)
                    arch(x,H-.72)
                    box('amber',x,-3,H+1.07,5,6.6,1.55)
                    entrance(x,name,j+1)
                    path(2.4,loc(x,3),loc(x,8))
                if i==0 and j==0:
                    shop('salon60',8.4,5.97,1.58,8)
                    shop('clinic',20.5,5.97,1.58,8)
                for f in range(n):
                    z=2.48+f*2.9
                    if i==2:
                        face(['cream','cream','cream','pink','pink','pink','amber'][min(6,f)],x,.2,z,4.74,2.89)
                        if f:
                            for k in (-1,1):window(x+k*1.23,.21,z-.32,1.18,.55,2)
                    for k in (-1,1):
                        for b in range(2):
                            u=x+k*(2.4+(b+.5)*(pitch-4.8)/4)
                            if f==0 and i==0 and j==0 and b==0:continue
                            c='amber' if f<4 or (i==0 and b==0) else 'cream'
                            box(c,u,.21,z-.04,6.01,.5,2.875)
                            window(u,.46,z+.06,5.75,2.04,7,True)
                            if rng.random()<.11:ac(u+2,z-1.22,.48)
                    if i==0:
                        box('amber',x,.205,z,4.81,.49,2.88)
                        window(x,.45,z+.06,4.57,2.04,6,True)
            continue
        if name=='60':
            if i==1:
                lettering('60',3.65,.048,8.48,2.1,1.68,'black','bold')
                for k in range(10):window(11.13,.05,2.57+2.9*k,.82,1.46,1)
            for j in range(4):face('amber',L/2,.016,1.23+j*2.9,L,.78)
            for j in range(1,6):face('stone',L*j/6,.021,H/2,.028,H)
            continue
        if tower and i==3:
            entrance(L/2,name)
            box(wall,L/2,-4,H+1.24,7,7,2.55)
        if name=='58':
            if i==2:entrance(8.35,name,1)
            if i==3:
                entrance(2.6,name,2)
                entrance(18.85,name,3)
            if i==5:
                shop('castle',4.93,8.72,.92,4,-1)
                shop('bread',14.42,4.52,1.1,5,-1)
                shop('pack',33.42,5.82,.97,4)
                shop('kalina',40.75,8.45,.97,4)
            if i==0:
                shop('fish',21.84,5.44,1.18,6,-1)
                shop('pharmacy',30.62,4.78,1.58,8,-1)
                shop('salon',35.72,5.3,1.58,8,-1)
        count=9 if tower and i in (1,3) else max(4,round(L/3.35))
        pitch=L/count
        for f in range(n):
            z=2.5+f*2.9
            color=wall
            if name=='58':color='pink' if f<4 or f>=10 else 'sand'
            if name=='58B':color='sand' if f<4 or f in (5,8) else 'clay'
            if name in ('64','62') and f<4:color='cocoa' if name=='64' else 'taupe'
            face(color,L/2,.012,z,L,2.886)
            for j in range(count):
                x=(j+.5)*pitch
                front=tower and i==3
                if front and abs(j-4)<=1:
                    if f and j==4 and name!='58B':
                        face('slate',x,.05,z,6.7,2.88)
                        window(x,.06,z,2.4,2.22,3)
                        box('stone',x,.62,z-1.35,6.85,1.35,.18)
                        box(color,x,1.23,z-.94,4.1,.16,.76)
                        for k in (-1,1):
                            for r in range(4):box('steel',x+k*2.67,1.23,z-1.16+.2*r,1.32,.05,.044)
                            box('steel',x+k*3.3,1.23,z-.92,.05,.05,.87)
                    elif name=='58B' and f:
                        if j!=4:box('ivory',x,.24,z,pitch,.57,2.9)
                        window(x,.54 if j!=4 else .06,z,1.05,1.35,2)
                    continue
                if not f and name=='58' and i in (0,2,3,5):
                    doors={0:[21.84,30.62,35.72],5:[3,7,14.42,33.42,39,43],2:[8.35],3:[2.6,18.85]}[i]
                    if min(abs(x-u) for u in doors)>3.94:
                        window(x,.04,z-.12,2.52 if i in (0,5) else 1.55,1.84,3)
                    continue
                edge=j in (0,count-1)
                loggia=(tower and edge and i in (0,1,2)) or (name=='58' and (j%4==1 or (i in (0,5) and j%4==2)))
                if loggia:
                    box('plum' if tower else 'sand',x,.35,z,pitch-.04,.8,2.89)
                    window(x,.75,z,pitch-.15,2.68,3,True)
                    box('silver',x,.43,z-1.405,pitch,.97,.105)
                else:
                    if tower and edge and name!='58B':face('plum',x,.025,z,pitch,2.888)
                    window(x,.04,z,1.37 if j%3 else 1.77,1.5,2 if j%3 else 3)
                    if f and rng.random()<.083:ac(x+.62,z-1.1,.07)
        for j in range(1,count*3):face('joint',j*pitch/3,.027,H/2,.016,H)
        for j in range(1,n*3):face('joint',L/2,.029,1.05+j*2.9/3,L,.015)
    axis(pts[0],pts[1])
    for j in range(3):
        x=3+j*3
        box('stone',x,-4,H+.56,1.35,1.14,1.13)
        box('steel',x,-4,H+1.16,1.56,1.32,.12)
        for k in range(4):face('slate',x,-3.42,H+.72+k*.08,1.09,.043)

def strip(width,*pts):
    return LineString(pts).buffer(width/2,quad_segs=8,cap_style='flat')
def edges(shape):
    for p in getattr(shape,'geoms',[shape]):
        for ring in [p.exterior,*p.interiors]:
            yield from zip(ring.coords,list(ring.coords)[1:])
def bench(a,b):
    axis(a,b)
    for u in (-.72,.72):
        box('steel',u,0,.37,.075,.46,.54)
        box('steel',u,-.22,.65,.065,.065,.84)
    for j in range(4):box('amber',0,-.17+.115*j,.65,1.94,.101,.055)
    for j in range(3):box('clay',0,-.2,.82+j*.11,1.94,.048,.095)
def playground(x,y):
    axis((x,y),(x+1,y))
    for k in (-1,1):
        cx=1.75*k
        for u in (-.79,.79):
            for v in (-.79,.79):box('blue',cx+u,v,1.54,.092,.092,2.88)
        box('red',cx,0,1.33,1.73,1.72,.14)
        for v in (-.8,.8):
            for j in range(7):box('yellow',cx-.65+.216*j,v,1.79,.17,.07,.87)
        add('green' if k<0 else 'red',[(*loc(cx+u,v),2.88) for u,v in
            ((-1,1),(1,1),(1,-1),(-1,-1))]+[(*loc(cx,0),3.81)],[(i,(i+1)%4,4) for i in range(4)])
    box('blue',0,0,1.3,1.9,1.24,.15)
    for v in (-.58,.58):
        box('yellow',0,v,2.1,1.9,.08,.08)
        for j in range(8):box('blue',-.8+j*.23,v,1.71,.04,.05,.79)
    for j in range(6):box('red',-2.7-j*.23,0,1.19-j*.174,.25,1,.1)
    for v in (-.43,.43):beam('red',(*loc(2.48,v),1.52),(*loc(5,v),.38),.09)
    add('silver',[(*loc(u,v),h) for u,h in ((2.5,1.4),(5,.25)) for v in (.43,-.43)],[(0,2,3,1)])
def yard():
    global group
    group='Paving'
    # Satellite and numbered entrance layer at z19, Dec 2026. Control points
    # (86.12065,55.40255), (86.12195,55.40310), (86.123163,55.40348).
    # All marks below are in the same east/north metres as City.bytes.
    roads=[
      # Shakhterov service lane and its turn towards Kuzbassky.
      strip(3.55,(1024,1968),(983,1892)),
      strip(10.2,(994,1912),(981,1888),(925,1786),(903,1744),(902,1736),
            (907,1728),(914,1721)),
      strip(7.7,(910,1724),(915,1720),(951,1701),(1012,1671)),
      strip(4.6,(914,1723),(916,1711),(919,1681)),
      strip(4.6,(1011,1670),(1027,1698)),
      # Northern fork wraps a small lawn between the two driveway arms.
      strip(6.6,(989,1903),(1018,1887),(1022,1883),(1027,1869),(1045,1812),
            (1053,1789),(1058,1773),(1058,1764),(1052,1753),(1027,1697)),
      strip(6.8,(1022,1883),(1020,1875),(995,1830),(962,1770),(952,1750),
            (952,1744),(955,1739),(965,1733),(985,1722),(1027,1698)),
      strip(5.2,(1013,1861),(1020,1868),(1027,1869)),
      strip(5.7,(954,1753),(965,1733),(952,1703)),
      strip(5.5,(965,1733),(952,1704)),
      # Dead end in front of 58B. No through-road to 60.
      strip(6.25,(1046,1811),(998,1797)),
      # East parking aisle bends round 64. 62 is served by a parking spur.
      strip(6.25,(1028,1857),(1041,1862),(1061,1868),(1078,1873),(1093,1878)),
      strip(6.6,(1072,1872),(1084,1864),(1095,1848),(1100,1833),(1100,1822),
            (1105,1811),(1110,1802),(1117,1786)),
      strip(5.8,(1087,1817),(1104,1809),(1117,1812))]
    parking=[
      ((990,1909),(978,1887)),((984,1902),(932,1807)),((928,1801),(902,1750)),
      ((971,1886),(915,1780)),((912,1775),(891,1736)),
      ((909,1732),(920,1725)),((934,1708),(975,1687)),
      ((964,1765),(973,1781)),((991,1810),(1001,1827)),((957,1745),(963,1757)),
      ((947,1749),(954,1762)),((970,1736),(980,1731)),((982,1729),(1001,1719)),
      ((998,1791.7),(1039,1803)),((1048,1859),(1075,1867)),
      ((1069,1862),(1089,1851)),((1089,1846),(1095,1832)),((1095,1832),(1089,1815)),
      ((1093,1858),(1101,1836)),((1097,1814),(1107,1794)),
      ((1029,1888),(1035,1870)),((1109,1806),(1117,1788)),((1032,1699),(1057,1744))]
    bays=[strip(5.65,a,b) for a,b in parking]
    # Preserve the 58A footprint and the lawn island between 58 and the shops.
    other=Polygon([(964.5,1721.4),(957.4,1708.9),(1005.3,1681.6),(1012.5,1694.1)])
    buildings=union_all([Polygon(h[3]) for h in houses.values()]+[other])
    reserve=union_all([p.buffer(1.42) for _,p in landings]+[buildings.buffer(1.75)]+[p.buffer(.48) for p in tiled])
    asphalt=union_all(roads+bays).buffer(1.45).buffer(-1.45).difference(reserve)
    asphalt=asphalt.buffer(-.48).buffer(.48).simplify(.026)
    if asphalt.geom_type!='Polygon':
        print('Islands',[(p.bounds,p.area) for p in asphalt.geoms])
    walks.append(buildings.buffer(1.15))
    for a,b in [((968,1719),(970,1724)),((985,1709),(988,1715)),((1001,1700),(1006,1708)),
                ((964,1706),(961,1699)),((982,1696),(979,1690)),((1004,1684),(1000,1677))]:
        path(1.96,a,b)
    # Longitudinal walks at front and back of 60 plus access from the avenue.
    for width,points in [
        (2.35,[(912,1736),(935,1781),(993,1886),(1015,1874)]),
        (2.6,[(905,1727),(911,1729),(934,1779)]),
        (2.35,[(908,1728),(929,1719),(953,1707),(969,1697)]),
        (2.45,[(907,1784),(925,1785),(936,1781),(967,1765),(994,1773)]),
        (2.3,[(954,1769),(1015,1874)]),
        (1.95,[(938,1743),(955,1771)]),(2.3,[(940,1742),(959,1732)]),
        # 58B forecourt, triangle and continuous loop around the tower.
        (1.96,[(981,1797),(991,1790),(1000,1769),(1017,1703)]),
        (1.87,[(977,1794),(984,1790),(1004,1796)]),
        (1.95,[(994,1791),(1007,1796),(1016,1763),(1049,1772),(1056,1774)]),
        (1.87,[(996,1779),(1007,1796)]),(1.96,[(998,1773),(1016,1763),(1022,1749)]),
        (1.95,[(1042,1804),(1049,1772),(1052,1765),(1046,1742)]),
        (1.96,[(1003,1756),(1048,1734)]),
        (2.05,[(1000,1794),(1043,1806),(1048,1798)]),
        # Split the playgrounds at the blue shelter, not through the slides.
        (1.74,[(1002,1835),(1012,1831),(1019,1803)]),
        (1.78,[(1033,1859),(1046,1810),(1059,1783),(1083,1771)]),
        (1.98,[(1036,1855),(1051,1859),(1061,1867)]),
        (2.05,[(1044,1810),(1071,1820),(1090,1827)]),
        (2.07,[(1039,1840),(1046,1832),(1088,1810),(1104,1799)]),
        (1.88,[(1046,1832),(1057,1857)]),(1.9,[(1087,1829),(1093,1849)]),
        (2.1,[(1057,1777),(1078,1782),(1091,1776),(1104,1799)]),
        (2.2,[(1059,1790),(1069,1812),(1087,1821)]),
        (2.46,[(1084,1806),(1089,1815)]),(2.5,[(1071,1851),(1077,1862)]),
        (2.04,[(1090,1776),(1113,1778),(1122,1774)]),
        (1.97,[(1044,1770),(1052,1786),(1067,1788)])]:
        path(width,*points)
    # Anchor apron edges to the actual sidewalks along both shopping facades.
    for label,p in landings:
        x,y=p.centroid.coords[0]
        if label in ('fish','pharmacy','salon'):path(3.92,(x,y),(x-4.9,y-9.05))
        if label in ('pack','kalina','bread','castle','clinic','salon60'):path(3.65,(x,y),(x-8.5,y+4.67))
    court=Polygon([(980.4,1764.3),(990.1,1733.1),(1008.4,1738.4),(998.3,1769.3)])
    sand=union_all([
        Polygon([(995,1806),(1007,1829),(1030,1834),(1034,1820)]),
        Polygon([(1017,1840),(1026,1845),(1028,1836),(1015,1834)]),
        Polygon([(976,1768),(988,1792),(993,1790),(999,1772),(980,1766)]),
        Polygon([(999,1770),(1017,1763),(1022,1759),(1049,1766),(1036,1739),(1020,1746),(1010,1734)]),
        Polygon([(991,1732),(1008,1738),(1013,1720)]),
        Polygon([(1045,1831),(1069,1819),(1052,1810)])])
    path(2.1,(1044,1810),(1052,1810),(1069,1819))
    path(1.91,(1052,1810),(1060,1783))
    path(1.97,(1007,1796),(1009,1801))
    path(1.93,(1043,1806),(1049,1809))
    path(2.1,(1057,1857),(1066,1864))
    hard=union_all(walks).buffer(.66).buffer(-.66).simplify(.025)
    # Both sides of the sports court can be reached without crossing its boards.
    hard=hard.difference(court.buffer(.22))
    for num,p in landings:
        assert p.distance(asphalt)>1.21,(num,p.distance(asphalt))
    hard=hard.difference(asphalt.union(buildings))
    assert all(g.distance(asphalt)<.1 for g in hard.geoms)
    assert all(hard.covers(p) for p in tiled)
    for label,landing in landings:
        assert hard.intersection(landing).area>.88*landing.area,label
    surface('asphalt',asphalt.buffer(-.21),.112)
    surface('patch',asphalt.difference(asphalt.buffer(-.21)),.112)
    surface('walk',hard,.204)
    sand=sand.difference(union_all([hard,asphalt,buildings,court]))
    surface('play',sand,.148)
    for a,b in edges(sand):
        length=axis(a,b)
        if length>.01:box('soil',length/2,0,.074,length,.058,.149)
    for a,b in edges(asphalt):
        length=axis(a,b)
        if length>.01:box('patch',length/2,0,.055,length,.035,.11)
    surface('court',court.difference(union_all([hard,asphalt,buildings])),.156)
    cuts=[(1024,1968),(919,1681),(1027,1698),(1040,1862),(1081,1874),(1117,1786),(1117,1812),(1093,1878),(1110,1793)]
    group='Kerbs'
    for a,b in edges(asphalt):
        L=axis(a,b)
        count=math.ceil(L/1.01)
        if L<.035:continue
        for j in range(count):
            u=(j+.5)*L/count
            p=Point(loc(u,0))
            if any(p.distance(Point(q))<4 for q in cuts) or buildings.distance(p)<.33:continue
            h=.205 if hard.distance(p)<.14 else .255
            box('curb' if j%5 else 'stone',u,0,h/2,max(.024,L/count-.009),.154,h)
            box('stone',u,0,h+.006,max(.022,L/count-.011),.126,.015)
    for a,b in edges(hard):
        L=axis(a,b)
        if L>.14 and asphalt.distance(Point(loc(L/2,0)))>.22:
            box('joint',L/2,0,.093,L,.075,.202)
    # Expansion joints between sidewalk panels.
    for a,b in [((959,1773),(1016,1875)),((1009,1797),(1040,1804)),((1048,1859),(1078,1867)),((941,1739),(957,1768))]:
        length=axis(a,b)
        for j in range(1,int(length/1.5)):
            u=j*1.5
            if hard.contains(LineString([loc(u,-.94),loc(u,.94)])):
                box('joint',u,0,.206,.014,1.88,.006)
    clear=union_all([asphalt,hard,buildings,court,sand])
    shrubs=[]
    for a,b in [((918,1724),(930,1719)),((922,1750),(926,1757)),((960,1778),(963,1785)),((1009,1863),(1013,1871)),((1002,1858),(1006,1864)),((986,1788),(987,1773)),((1011,1809),(1037,1816)),((1016,1841),(1027,1842)),((1032,1820),(1043,1790)),((1048,1845),(1041,1825)),((1010,1764),(1044,1774)),((1014,1749),(1036,1743)),((974,1744),(983,1765)),((1055,1809),(1069,1783)),((996,1779),(1002,1791)),((935,1787),(998,1891))]:
        for j in range(10):
            x,y=LineString([a,b]).interpolate(j/10,normalized=True).coords[0]
            if clear.distance(Point(x,y))>1.8:shrubs.append((x,y))
    group='Green'
    # Batch the local street library into one non-colliding planting mesh.
    for model,positions in [('Bush',shrubs),('Rowan',shrubs[::7])]:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.fbx(filepath=str(root/'Game/Assets/Resources/Street'/(model+'.fbx')))
        for ob in list(bpy.context.selected_objects):
            if ob.type=='MESH':
                verts=[ob.matrix_world@v.co for v in ob.data.vertices]
                base=min(v.z for v in verts)
                height=max(v.z for v in verts)-base
                for x,y in positions:
                    size=rng.uniform(3.2,5.7) if model=='Rowan' else rng.uniform(.72,1.52)
                    rot=Matrix.Rotation(rng.uniform(0,6.28),3,'Z')
                    vs=[Vector((x,y,0))+rot@(v-Vector((0,0,base)))*(size/height) for v in verts]
                    for slot,m in enumerate(ob.data.materials):
                        mats[m.name]=m
                        faces=[tuple(f.vertices) for f in ob.data.polygons if f.material_index==slot]
                        if faces:
                            used=sorted({i for face in faces for i in face})
                            remap={i:j for j,i in enumerate(used)}
                            add(m.name,[vs[i] for i in used],[[remap[i] for i in f] for f in faces])
            bpy.data.objects.remove(ob,do_unlink=True)
    group='Furniture'

    for x,y in [(970,1784),(1018,1801),(1048,1802),(1044,1862),(1088,1852),(991,1717)]:
        if not asphalt.buffer(-.5).contains(Point(x,y)):continue
        axis((x,y),(x+1,y))
        rail('steel',0,0,.112,0,.125,.36)
        rail('joint',0,0,.125,0,.131,.32)
        for j in range(7):box('steel',0,(j-3)*.07,.136,.51-abs(j-3)*.05,.024,.009)
    for a,b in [((1006,1814),(1007,1814)),((1012,1760),(1013,1760)),((1033,1757),(1032,1757)),((1051,1821),(1052,1821))]:
        bench(a,b)
    # Open-sided blue shelter in the north play area.
    axis((1017,1825),(1018,1822))
    for u in (-2.2,0,2.2):
        for v in (-1.1,1.1):
            box('blue',u,v,1.18,.077,.077,2.36)
        for k in (-1,1):rail('blue',u,0,2.94,k*1.35,2.38,.045)
    for k in (-1,1):
        for j in range(12):
            t=(j+.5)/12
            box('blue',0,k*1.42*t,2.96-.59*t,4.84,.132,.064)
    bench((1017,1825),(1018,1822))
    playground(1025,1822)
    playground(1024,1752)
    for a,b in [((997,1808),(1009,1829)),((999,1808),(1033,1818)),((1007,1765),(1013,1761))]:
        L=axis(a,b)
        for j in range(int(L/2)):
            x=2*j
            box('green',x,0,.45,.056,.055,.94)
            for h in (.28,.87):box('green',x+1,0,h,2,.044,.044)
            for k in (0,1):beam('green',(*loc(x,0),.28+.59*k),(*loc(x+2,0),.87-.59*k),.018)
    # Low goals on short sides, gates only on the two long sides.
    for a,b in edges(court):
        L=axis(a,b)
        if L>24:continue
        for sign in (-1,1):
            rail('frame',L/2+sign*1.52,0,.15,0,2.18,.05)
            rail('frame',L/2+sign*1.52,0,2.18,.85,.18,.039)
        box('frame',L/2,0,2.18,3.13,.098,.1)
        for j in range(14):rail('silver',L/2-1.43+j*.22,0,2.16,.85,.17,.011)
    # Low boards with two open gates.
    for a,b in edges(court):
        L=axis(a,b)
        for s,e in (((0,L/2-1),(L/2+1,L)) if L>24 else ((0,L/2-1.52),(L/2+1.52,L))):
            box('ivory',(s+e)/2,0,.62,e-s,.105,.94)
            box('blue',(s+e)/2,0,1.11,e-s,.13,.065)
            for j in range(math.ceil((e-s)/2)+1):
                box('steel',min(e,s+j*2),0,.64,.14,.15,1.03)
    # Separate swings and sand boxes on the small satellite pads.
    for x,y in [(988,1776),(1053,1823),(1006,1818),(1013,1750)]:
        axis((x,y),(x+3,y+1))
        for u in (-2,2):
            for v in (-1,1):rail('red',u,v,.09,0,2.64,.046)
        box('blue',0,0,2.65,4.25,.12,.1)
        for u in (-.87,.87):
            for r in (-.28,.28):rail('steel',u+r,0,.73,0,2.62,.017)
            box('yellow',u,0,.71,.64,.34,.075)
    for x,y in [(982,1772),(1020,1838),(1034,1754),(1052,1818),(1001,1731)]:
        axis((x,y),(x+3,y+1))
        for k in (-1,1):
            box('red',k*1.22,0,.27,.11,2.55,.32)
            box('blue',0,k*1.22,.27,2.55,.11,.32)
        box('wheat',0,0,.198,2.35,2.35,.107)
    # Painted dividers only in the marked east bays.
    for a,b in [((1089,1846),(1095,1832)),((1095,1832),(1089,1815)),((1097,1814),(1107,1794))]:
        length=axis(a,b)
        count=round(length/2.63)
        for j in range(1,count):
            x=length*j/count
            if asphalt.contains(LineString([loc(x,-2.36),loc(x,2.36)])):
                box('stone',x,0,.115,.084,4.72,.008)
    for x,y in [(1007,1811),(1041,1774),(1047,1852),(1010,1751),(1061,1789),(975,1766)]:
        axis((x,y),(x+1,y))
        if asphalt.distance(Point(x,y))<.5 or hard.distance(Point(x,y))<.4:continue
        rail('steel',0,0,0,0,5.1,.068)
        rail('steel',0,0,5,1.3,5.42,.041)
        box('steel',0,1.46,5.42,.38,.76,.11)
        box('ivory',0,1.46,5.352,.3,.68,.04)
    assert len(landings)==19
    assert asphalt.geom_type=='Polygon'
    print('Areas',asphalt.area,hard.area,'overlap',hard.intersection(asphalt).area)
    assert hard.intersection(asphalt).area<.001
    for p in [(1022,1882),(1046,1809),(1052,1753),(966,1734),(1080,1870),(1023,1804),(1025,1805),(926,1785),(904,1743),(952,1703),(1099,1833),(1000,1798)]:
        assert asphalt.contains(Point(p)),p

def export(name):
    bpy.ops.object.select_all(action='DESELECT')
    objects=[]
    for part,(verts,faces,colors) in batches.items():
        mesh=bpy.data.meshes.new(name+'_'+part)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        assert not mesh.validate(),part
        slots=list(dict.fromkeys(colors))
        for c in slots:mesh.materials.append(mats[c])
        for p,c in zip(mesh.polygons,colors):p.material_index=slots.index(c)
        uv=mesh.uv_layers.new(name='UVMap')
        for loop in mesh.loops:
            x,y,z=mesh.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=((ox+x)*.2,(oy+y-1024)*.2)
        o=bpy.data.objects.new(mesh.name,mesh)
        bpy.context.collection.objects.link(o)
        objects.append(o)
        o.select_set(True)
        print(name,part,len(verts),len(faces))
        mesh.transform(Matrix.Diagonal((1,-1,1,1)))
        mesh.flip_normals()
    bpy.context.view_layer.objects.active=objects[0]
    directory='Resources/Kemerovo' if name=='Yard5864' else 'City/Buildings'
    bpy.ops.export_scene.fbx(filepath=str(root/'Game/Assets'/directory/(name+'.fbx')),
        use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',bake_anim=False)
    for o in objects:
        o.data.transform(Matrix.Diagonal((1,-1,1,1)))
        o.data.flip_normals()
        o.location=(ox-1000,oy-1800,0)
    batches.clear()
for name,(ox,oy,n,pts) in houses.items():
    build(name,n,pts)
    export('Shakhterov'+name)
ox,oy=1000,1800
yard()
export('Yard5864')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Art/Blender/ShakhterovYard.blend'),compress=True)
