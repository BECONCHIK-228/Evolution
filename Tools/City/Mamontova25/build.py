"""Blender 5.3, metres. See README for the baseline FBXs and printshop.py."""
import bpy
import json
import math
from collections import defaultdict
from pathlib import Path
from mathutils import Matrix, Vector

root = Path.cwd()
assets = root / 'Game/Assets/City/Buildings'
work = root / 'work/Mamontova25'
tiles = json.loads((work/'uv.json').read_text())
bpy.context.preferences.filepaths.save_version = 0


def load(name, yaw, discard):
    global batches, transform, print_mat, fonts
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(work/'Base'/(name+'.fbx')), use_custom_normals=False)
    transform = Matrix.Identity(4)
    if yaw:
        transform = Matrix.Diagonal((1,-1,1,1)) @ Matrix.Rotation(math.radians(-yaw),4,'Z')
    for o in list(bpy.context.scene.objects):
        if discard(o.name):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.data.transform(transform.inverted() @ o.matrix_world)
        if yaw:
            o.data.flip_normals()
        o.matrix_world = Matrix.Identity(4)
        o.data.update()
    print_mat=bpy.data.materials.new('Mamontova25')
    print_mat.use_nodes=True
    nodes=print_mat.node_tree
    tex=nodes.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(assets/'Mamontova25.png'))
    tex.image.pack()
    nodes.links.new(tex.outputs['Color'],nodes.nodes.get('Principled BSDF').inputs['Base Color'])
    batches=defaultdict(lambda:([],[],[]))
    fonts={}


def export(name):
    for key,(verts,faces,uvs) in batches.items():
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(verts,[],faces)
        mesh.materials.append(bpy.data.materials['Sever_ReflectiveGlass'] if key.endswith('_Mirrors') else print_mat)
        uv=mesh.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',[s for pair in uvs for s in pair])
        mesh.update()
        assert not mesh.validate(), key
        ob=bpy.data.objects.new(key,mesh)
        bpy.context.collection.objects.link(ob)
    objects=list(bpy.context.scene.objects)
    print(name,len(objects),sum(len(o.data.polygons) for o in objects),'polygons')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Art/Blender'/(Path(name).name+'_2025.blend')))
    for o in objects:
        o.data.transform(transform)
        if transform.determinant()<0:
            o.data.flip_normals()
        o.data.update()
        o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.fbx(filepath=str(assets/(name+'.fbx')), use_selection=True,
        object_types={'MESH'}, axis_forward='-Z',axis_up='Y',bake_anim=False,path_mode='STRIP')


# Wall coordinates are metres to the viewer's right, out from the wall, and up.
# This left-handed frame needs reversed winding, including lettering and UVs.
def wall(key,axis,offset):
    global group, origin, right, outward
    section(key)
    outward=Vector(dict(N=(0,1,0),E=(1,0,0),S=(0,-1,0),W=(-1,0,0))[axis])
    right=Vector((-outward.y,outward.x,0))
    origin=outward*offset


def section(key):
    global group
    group='2025_'+key


def add(c,pts,polys,front=None):
    v,f,s=batches[group+'_Mirrors' if c=='reflection' else group]
    start=len(v)
    v.extend(tuple(origin+right*x+outward*y+Vector((0,0,z))) for x,y,z in pts)
    a,b,w,h=(0,0,1,1) if c=='reflection' else tiles[c]
    for i,face in enumerate(polys):
        f.append(tuple(start+j for j in reversed(face)))
        if i==0 and front:
            u0,v0,u1,v1=front
            s.extend([(a+w*u1,b+h*v1),(a+w*u0,b+h*v1),(a+w*u0,b+h*v0),(a+w*u1,b+h*v0)])
        else:
            s.extend([(a+w*.5,b+h*.5)]*len(face))


full=(0,0,1,1)
def box(c,x,y,z,w,d,h,uv=None):
    pts=[(x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    add(c,pts,[(2,3,7,6),(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7),(3,2,1,0)],uv)


def tube(c,a,b,r,n=8):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()*r
    v=axis.cross(u)
    add(c,[p+math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v for p in (a,b) for i in range(n)],
        [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))])


def path(c,points,r,n=8):
    for a,b in zip(points,points[1:]):
        tube(c,a,b,r,n)


def text(c,string,x,y,z,w,h,depth=.08,font='Arial Black'):
    if font not in fonts:
        fonts[font]=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/'+font+'.ttf')
    a=bpy.data.curves.new(string,'FONT')
    a.font=fonts[font]
    a.body=string
    a.resolution_u=5
    a.extrude=.036
    obj=bpy.data.objects.new(string,a)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.update()
    m=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    coords=[v.co for v in m.vertices]
    def normal(t):
        lo,hi=min(t),max(t)
        return [(v-lo)/(hi-lo)-.5 for v in t]
    # Font XY is horizontal/vertical; swapping the depth and vertical axes flips winding.
    add(c,[(x+i*w,y+k*depth,z+j*h) for i,j,k in zip(*(normal(t) for t in zip(*coords)))],
        [tuple(reversed(p.vertices[:])) for p in m.polygons])
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(m)
    bpy.data.curves.remove(a)


def sign(c,x,y,z,w,h,depth=.14):
    box('frame',x,y+depth*.46,z,w,depth*.92,h)
    box(c,x,y+depth*.96,z,w-.016,depth*.08,h-.016,full)


def cladding(c,x0,x1,y,z0,z1,n,m,seam='frame',depth=.09):
    w,h=(x1-x0)/n,(z1-z0)/m
    box(seam,(x0+x1)/2,y-depth*.7,(z0+z1)/2,x1-x0,depth*.6,z1-z0)
    for i in range(n):
        for j in range(m):
            box(c,x0+w*(i+.5),y-depth*.28,z0+h*(j+.5),w-.018,depth*.56,h-.016,full)


def glazed(x0,x1,y,z0,z1,n,m,metal='frame',variant=0,brace=False):
    w=(x1-x0)/n
    box('black',(x0+x1)/2,y-.045,(z0+z1)/2,x1-x0,.08,z1-z0)
    for i in range(n):
        x=x0+w*i
        j=i%12
        box('reflection' if variant==2 else 'glass'+str(variant),x+w/2,y+.01,(z0+z1)/2,w-.02,.03,z1-z0,(j/12,0,(j+1)/12,1))
        if brace:
            tube(metal,(x,y+.09,z1 if i%2 else z0),(x+w,y+.09,z0 if i%2 else z1),.035,5)
    for i in range(n+1):
        box(metal,x0+i*w,y+.04,(z0+z1)/2,.057,.12,z1-z0+.04)
    for i in range(m+1):
        box(metal,(x0+x1)/2,y+.047,z0+(z1-z0)*i/m,x1-x0+.03,.101,.06)


def doors(x,y,z,trim='silver',w=2.1):
    glazed(x-w/2,x+w/2,y,z,z+2.42,2,1,trim,1)
    for dx in [-.125,.125]:
        tube('silver',(x+dx,y+.2,z+.49),(x+dx,y+.2,z+1.86),.023)
        for h in [.56,1.8]:
            tube('silver',(x+dx,y+.08,z+h),(x+dx,y+.2,z+h),.022)
    for dx in [-.55,.55]:
        tube('yellow',(x+dx,y+.03,z+1.39),(x+dx,y+.042,z+1.39),.097,16)
    box('metal',x,y+.1,z+.02,w+.1,.33,.045)


def ac(x,y,z,case='ash'):
    box(case,x,y+.23,z,1.09,.46,.78)
    for j in [-.4,.4]:
        box('metal',x+j,y+.27,z-.42,.06,.56,.052)
        tube('metal',(x+j,y,z-.75),(x+j,y+.42,z-.44),.022)
    tube('frame',(x-.14,y+.46,z),(x-.14,y+.48,z),.32,24)
    for i in range(1,6):
        path('metal',[(x-.14+.055*i*math.sin(j*math.pi/10),y+.49,z+.055*i*math.cos(j*math.pi/10)) for j in range(21)],.009,4)
    for i in range(6):
        box('metal',x+.37,y+.468,z-.18+i*.06,.18,.018,.018)


def ladder(x,z0,z1):
    for i in (-.32,.32):
        tube('metal',(x+i,.34,z0),(x+i,.34,z1),.029)
    for i in range(int((z1-z0)/.32)):
        z=z0+i*.32
        box('silver',x,.34,z,.65,.045,.038)
        if i%4==0:
            for j in (-.32,.32):
                box('metal',x+j,.17,z,.055,.34,.055)
            if i>=6:
                path('metal',[(x+.39*math.cos(j*math.pi/12),.34+.7*math.sin(j*math.pi/12),z) for j in range(13)],.024,5)
    for j in (3,6,9):
        box('metal',x+.39*math.cos(j*math.pi/12),.34+.7*math.sin(j*math.pi/12),(z0+z1)/2+1,.021,.022,z1-z0-2)


def rio():
    # Keep the existing fitted footprint, terrace, stands, service entry and 3D bag artwork.
    load('TRC_Rio',28,lambda n: n[:2] in ('02','04','05','08') or
         n.endswith(('_051daf0','_4366d25','_8f00193','_a5da5c1')))
    for key,hexcode in [('Бордовый пакет','d23139'),('Жёлтый пакет','f3ac10'),('Зелёный пакет','469144'),
                        ('Зелёный логотип','71bf35'),('Красная эмаль','f33337'),('Синяя эмаль','365cdc'),
                        ('Ткань · тёмно-зелёная','195639')]:
        mat=bpy.data.materials[key]
        mat.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(hexcode))+(1,)
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
    for ob in list(bpy.context.scene.objects):
        if not ob.name.startswith('03'):
            continue
        copy=ob.copy()
        copy.data=ob.data.copy()
        bpy.context.collection.objects.link(copy)
        for v in ob.data.vertices:
            x,y,z=v.co
            v.co=(-3.72+(x-16.75)*.68,12.77+(y-12.4),6.07+(z-13.85)*.62)
        for v in copy.data.vertices:
            x,y,z=v.co
            v.co=(13.99+(y-12.4),8.65-(x-16.75),13.65+(z-13.85)*.91)
        copy.name='2025_Rio_East_'+ob.name[-7:]
    wall('Rio_Podium','N',12)
    box('cream',16.15,.048,2.4,30.7,.095,4.4)
    cladding('cream',11.9,31.5,.18,.27,4.42,8,4,'sand')
    box('slate',21.7,.189,.49,19.5,.084,.5)
    section('Rio_Orange')
    box('rust',15.84,.305,8.52,31.92,.59,8.44)
    cladding('siding',-.12,31.8,.66,4.33,12.79,6,8,'rust')
    for i in range(7):
        box('rust',-.12+i*5.32,.68,8.56,.09,.078,8.46)
    box('orange',6.25,.78,4.57,12.9,.55,.69)
    section('Rio_Atrium')
    glazed(-5.64,-.09,.24,.28,11.38,4,11)
    cladding('cream',-5.7,0,.26,11.4,12.74,2,1,'sand')
    section('Rio_Lobby')
    glazed(-.09,12.41,.24,.28,4.32,10,4)
    section('Rio_Entrance')
    doors(6.11,.41,.275,'frame')
    for dx in [-1.12,1.12]:
        box('yellow',6.11+dx,.531,1.54,.054,.06,2.52)
    box('yellow',6.11,.531,2.8,2.29,.061,.063)
    for j,x in enumerate([.95,8.52]):
        # Portrait hours stickers on the main lobby glass, from December 2025 photograph.
        box('rio_hours_'+str(j),x,.331,1.50,1.05,.012,.94,full)
    section('Rio_EntranceSteps')
    for i in range(3):
        box('stone',8.4,2.8-.35*i,.285+i*.041,26.8,2.48-.32*i,.05)
    section('Rio_AnchorSigns')
    sign('five',7.45,.699,9.79,14.95,1.84,.21)
    sign('rbt',23.93,.7,9.71,14.59,1.77,.2)
    section('Rio_Directory')
    edges=[.04,3.54,7,14.4,20.18,24.53,31.27]
    for i,key in enumerate(['zone','kids','fix','mk','bee','clean']):
        a,b=edges[i:i+2]
        sign(key,(a+b)/2,.713,7.77,b-a-.07,1.31)
    for x in [2.26,5.18]:
        box('brown',x,.732,6.17,.071,.18,2.34)
    section('Rio_CinemaPylon')
    box('green',-9.62,.175,6.8,8.02,.36,13.61)
    cladding('greenwall',-13.65,-5.58,.44,.27,13.52,4,6,'spruce')
    for x in [-13.54,-5.71]:
        box('green',x,.48,6.9,.18,.23,13.45)
    glazed(-11.82,-7.12,.495,.28,3.35,4,2)
    doors(-9.45,.63,.28,'frame')
    section('Rio_Marquee')
    sign('film',-9.64,.52,12.72,7.24,1.24,.24)
    sign('screen',-9.64,.514,10.47,7.28,3.1,.22)
    section('Rio_Shops')
    for i,x in enumerate([-11.85,-7.38]):
        box('frame',x,.51,6.04,.066,.12,5.63)
    for key,z,h in [('wald',8.17,.92),('t2',6.92,.91),('pharm',5.56,1.13),('curtain',3.84,.84)]:
        sign(key,-9.6,.59,z,4.88,h,.19)
    sign('flower',-10.83,.56,4.59,2.42,.61,.17)
    section('Rio_Meat')
    doors(27.12,.24,.99,'frame',1.64)
    sign('meat',27.14,.36,3.92,2.13,.91)
    box('silver',29.25,.23,2.17,1.33,.16,2.44)
    box('slate',28.86,.309,2.13,.18,.07,.07)
    box('frame',28.13,1.1,.59,5.61,1.85,.85)
    for side in (-1,1):
        for i in range(6):
            box('metal',28.13+side*(2.94+.28*i),1.11,.94-.128*i,.3,1.68,.083)
        for y in [.34,1.94]:
            for i in range(3):
                box('metal',28.13+side*(2.79+.84*i),y,1.49-i*.36,.05,.05,1)
            path('metal',[(28.13+side*2.79,y,2),(28.13+side*4.48,y,1.23)],.029)
    for i in range(18):
        box('yellow',25.41+.32*i,2.035,.95,.16,.03,.096)

    wall('Rio_Cafe','N',12)
    cladding('graphite',-31.93,-13.56,.14,.29,10.54,8,8,'black')
    box('black',-22.72,.19,10.53,18.55,.47,.21)
    cladding('sand',-31.92,-29.77,.21,.27,10.47,2,10,'stone')
    section('Rio_CafeWindows')
    glazed(-24.44,-13.69,.238,.86,4.29,7,3)
    glazed(-24.44,-13.69,.238,5.08,8.55,7,3)
    cladding('sand',-29.78,-13.66,.25,.27,.87,10,1,'stone')
    section('Rio_Wood')
    cladding('oak',-29.77,-24.46,.214,.87,4.15,3,3)
    for i in range(10):
        box('oak',-25.24,.275,4.16+i*.104,9.01,.12,.064,full)
    section('Rio_CafeLetters')
    text('white','ВКУСНО — И ТОЧКА',-19.43,.245,9.54,10.12,.69,.19)
    section('Rio_CafeDoor')
    doors(-21.34,.375,.28,'frame')
    box('white',-21.34,.94,3.19,3.1,1.54,.195)
    box('white',-21.34,.39,4.41,2.05,.34,2.43)
    sign('point',-21.34,.56,4.48,1.44,1.69,.065)
    section('Rio_Terrace')
    for x in [-30.8,-28.4,-25.9,-18.96,-16.18]:
        box('brown',x,4.79,.786,.075,.075,1.05)
        tube('wood',(x,4.79,1.21),(x,4.79,1.99),.042)
        tube('silver',(x,4.79,1.94),(x,4.79,2.23),.079)
    for x in [-28.43,-17.05]:
        box('wood',x,4.73,.63,.73,.32,.49)
        for i in range(13):
            dx=.28*math.sin(13*i)
            tube('spruce',(x+dx,4.74,.81),(x+dx*1.21,4.74+.12*math.cos(i),1.02),.093,6)
            tube(['white','pink','yellow'][i%3],(x+dx,4.74+.13*math.cos(i),1.04),(x+dx,4.74+.13*math.cos(i),1.12),.065,6)
    section('Rio_Blade')
    box('frame',-32.83,.041,8.31,1.63,.19,3.5)
    for z in [7.03,8.55,9.56]:
        box('black',-31.97,.027,z,.55,.14,.085)
    sign('hours',-32.83,.14,8,1.62,1.43)
    section('Rio_Pole')
    tube('slate',(-40.6,-1.4,.09),(-40.6,-1.4,13.36),.221,14)
    box('frame',-40.6,-1.4,13.44,2.12,.67,2.51)
    sign('hours',-40.6,-1.06,13.42,2.16,1.61)
    wall('Rio_PoleSouth','S',-10.6)
    sign('hours',40.6,.34,13.42,2.16,1.61)

    wall('Rio_Express','E',31.9)
    cladding('graphite',-7.99,12.02,.124,.28,10.52,10,8,'black')
    box('black',2,.16,10.53,20.37,.46,.21)
    glazed(-7.93,9.84,.212,5.11,8.54,11,3)
    cladding('sand',9.87,12.02,.214,.27,10.43,2,10,'stone')
    cladding('sand',-7.99,9.85,.218,.26,.87,12,1,'stone')
    section('Rio_ExpressWindows')
    glazed(-7.95,-5.78,.214,.88,4.14,2,2)
    glazed(-2.31,.53,.215,.88,4.14,2,2)
    glazed(3.82,6.29,.215,.88,4.14,2,2)
    cladding('oak',.54,3.82,.217,.88,4.14,2,3)
    for i in range(10):
        box('oak',.95,.28,4.16+i*.104,17.8,.103,.063,full)
    for j,x in enumerate([-4.04,8.06]):
        section(['Rio_Payment','Rio_Pickup'][j])
        box('ash',x,.211,2.49,3.44,.15,3.27)
        for i in range(31):
            z=.91+i*.104
            if 1.17<z<2.39:
                for side in [-1,1]:
                    box('oak',x+side*1.31,.341,z,.82,.127,.069,full)
            else:
                box('oak',x,.341,z,3.43,.127,.069,full)
        glazed(x-.93,x+.93,.315,1.14,2.39,2,1)
        box('silver',x,.57,1.13,2.19,.69,.093)
        box('white',x,.81,3.16,3.39,1.42,.16)
        box('white',x,.479,4.14,1.74,.22,1.96)
        sign('point',x,.595,4.18,1.28,1.43,.055)
        text('white',['ОПЛАТА','ПОЛУЧЕНИЕ'][j],x,.435,2.78,1.69,.207,.052)
    section('Rio_ExpressSign')
    text('white','ВКУСНО — И ТОЧКА',1.22,.265,9.57,11.63,.71,.18)

    wall('Rio_DriveReturn','S',7.96)
    cladding('graphite',13.55,31.92,.11,.26,10.54,8,7,'black')
    box('black',22.74,.137,10.53,18.42,.45,.21)
    cladding('oak',13.58,24.28,.177,.86,3.96,6,3)
    glazed(24.28,31.91,.198,.86,4.04,5,3)
    glazed(24.28,31.91,.198,5.08,8.55,5,3)
    for i in range(10):
        box('oak',28.09,.27,4.14+i*.104,7.69,.11,.063,full)
    section('Rio_ServiceDoors')
    for x in [15.43,18.11,21.13]:
        box('black',x,.211,1.46,1.48,.21,2.54)
        box('frame',x,.34,1.46,1.37,.069,2.48)
        box('silver',x+.49,.392,1.42,.159,.05,.038)
    box('ash',18.34,.88,3.25,8.39,1.79,.18)
    section('Rio_Menu')
    box('oak',29.82,1.33,1.64,3.31,.32,2.97,full)
    sign('menu',29.82,1.5,1.68,3.1,2.16)
    box('white',29.82,1.47,3.19,4.12,2.78,.17)
    box('slate',31.24,2.46,1.6,.29,.26,2.83)
    sign('point',31.24,2.61,2.24,.51,.51)
    section('Rio_Clearance')
    box('oak',30.99,5.34,1.82,.82,.44,3.35,full)
    sign('hours',30.99,5.58,2.15,.73,.73)
    sign('limit',33.42,5.19,3.2,5.74,.54,.33)
    for x in [30.59,31.38]:
        tube('black',(x,5.91,.1),(x,5.91,.9),.064)
        for z in [.54,.73]:
            tube('white',(x,5.91,z),(x,5.91,z+.09),.068)
    wall('Rio_SouthPylon','E',13.53)
    cladding('greenwall',-19.78,12.06,.35,.27,13.45,8,8,'spruce',.37)
    for key,z,h in [('film',12.23,1.43),('rbt',10.48,1.46),('five',8.62,1.66),('fix',6.69,1.69),('mk',5.11,1.13)]:
        sign(key,-13.57,.412,z,8.27,h,.242)
    sign('89',-18.42,.37,5.51,1.07,.27)
    for x in [6.64,8.65,10.64]:
        box('frame',x,.413,12.85,.084,.162,1.92)
    section('Rio_Ladder')
    ladder(-8.66,.24,13.98)
    section('Rio_Ramp')
    box('slate',-14.04,1.59,.48,6.69,2.71,1.01)
    box('metal',-14.04,1.62,3.74,6.87,2.81,.145)
    for x in [-17.19,-10.84]:
        box('metal',x,2.84,2.27,.102,.107,2.9)
    box('frame',-13.72,.46,2.19,3.91,.19,2.39)
    for i in range(15):
        box('silver',-13.72,.6,1.13+i*.15,3.69,.12,.14)
    for i in range(6):
        box('metal',-17.54-.25*i,1.64,.92-.133*i,.27,1.51,.091)
    wall('Rio_South','S',24.3)
    cladding('greenwall',-31.53,1.22,.16,4.47,12.67,6,7,'spruce')
    cladding('cream',-31.5,1.21,.17,.27,4.46,6,4,'sand')
    section('Rio_SouthTower')
    cladding('cream',-31.48,-26.44,.235,.32,13.62,2,6,'sand')
    glazed(-30.11,-28.24,.26,4.21,12.13,2,7)
    ac(-6.31,.22,3.13)
    ladder(-23.51,2.16,13.7)
    wall('Rio_DockTower','S',19.76)
    cladding('greenwall',1.18,13.63,.136,4.35,12.7,4,7,'spruce')
    cladding('cream',10.99,13.61,.14,.29,12.72,1,7,'sand')
    glazed(11.62,13,.166,4.3,11.57,2,7)
    wall('Rio_Return','E',1.21)
    cladding('greenwall',-24.32,-19.77,.116,4.36,12.67,1,7,'spruce')
    cladding('cream',-24.32,-19.77,.118,.24,4.36,1,4,'sand')
    wall('Rio_West','W',31.5)
    cladding('siding',-9.56,17.57,.62,4.47,12.77,5,8,'rust',.58)
    for x in [18.3,-10.7]:
        glazed(x-1,x+.9,.24,4.65,11.9,2,7)
    section('Rio_WestPlant')
    for i in range(3):
        for j in range(2):
            ac(12+i*1.22,.21,2.23+j*.96)
    export('TRC_Rio')


def fascia(c,x0,x1,profile):
    # Closed extrusion along the frontage. Profile runs counterclockwise in depth/height.
    n=len(profile)
    add(c,[(x,y,z) for x in (x0,x1) for y,z in profile],
        [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))])


def stairs(x,w):
    for i in range(5):
        h=.122*(i+1)
        box('grey',x,2.85-i*.19,.16+h/2,w,4.7-i*.38,h)
        box('silver',x,5.19-i*.38,.156+h,w,.048,.026)
    for dx in [-w*.5+.15,w*.5-.15]:
        for y,z in [(1.1,.77),(3.62,.77),(5,.29)]:
            tube('silver',(x+dx,y,z),(x+dx,y,z+.9),.033)
        for h in (.48,.9):
            path('silver',[(x+dx,1.1,.77+h),(x+dx,3.62,.77+h),(x+dx,5,.29+h)],.032)


def sever():
    load('TRC_Sever',0,lambda n:n in ('Sever_01','Sever_02','Sever_03'))
    wall('Sever_01','S',27.2)
    box('slate',1.85,-23.75,5.76,71.7,47.5,11.58)
    box('slate',1.85,-23.75,12.67,71.7,47.5,2.35)
    box('silver',1.85,-23.75,13.89,71.85,47.6,.15)
    for x in [-25,1,18]:
        box('grey',x,-25,14.61,8,7,1.42)
        box('silver',x,-25,15.38,8.2,7.2,.17)
        for i in range(3):
            tube('metal',(x+2*i-2,-25,15.46),(x+2*i-2,-25,15.91),.71,16)
    section('Sever_03')
    # Rolled metal nose and four blue ribs with the glazing truss below.
    arc=[(-1.43+3.46*math.cos(i*math.pi/28),10.79+3.46*math.sin(i*math.pi/28)) for i in range(15)]
    fascia('ash',-34.16,37.86,[(-1.43,10.79)]+arc)
    for x in [-9.12,-2.93,3.26,9.45]:
        fascia('blue',x,x+1.43,[(-1.44,10.77)]+[(y+.033,z+.034) for y,z in arc])
    for i in range(50):
        x=-33.3+i*1.436
        path('grey',[(x,y+.012,z+.013) for y,z in arc],.012,4)
    box('navy',1.85,1.02,10.74,71.92,2.1,.155)
    for i in range(10):
        x=-30.6+7.13*i
        tube('metal',(x,.4,13.66),(x,1.72,15.85),.033)
        box('frame',x,1.72,15.85,.29,.45,.129)
        box('white',x,1.71,15.778,.27,.39,.025)
    section('Sever_RoofLetters')
    for x in [9.42,14.82,20.22]:
        box('slate',x,-1.47,15.67,.105,.1,3.14)
        tube('metal',(x,-1.47,16.62),(x,-3.94,14),.055)
    for z in [14.55,14.83,16.52,17.24]:
        box('slate',14.82,-1.42,z,12.74,.083,.086)
    text('blue','СЕВЕР',14.85,-1.23,15.71,11.53,1.68,.3,'Arial Bold')
    text('slate','Т О Р Г О В Ы Й   Ц Е Н Т Р',14.85,-1.26,17.01,11.63,.43,.115,'Arial Bold')
    for i in range(4):
        a,b=i*math.pi/2,(i+1)*math.pi/2
        pt=lambda t,r:(8.17+math.cos(t)*r,-1.18,15.32+math.sin(t)*r)
        for j,c in enumerate(['navy','blue']):
            face=[pt(a if not j else b,1.71),pt((a+b)*.5,.42),(8.17,-.87,15.32)]
            add(c,face+face,[(0,1,2),(5,4,3)])
    sign('87',-32.83,2.03,11.19,1.56,.36)
    section('Sever_02')
    glazed(-33.99,37.68,.26,9.28,10.69,44,1,'metal',1,True)
    box('navy',1.85,.48,9.23,71.86,1.02,.16)
    glazed(-34,37.7,.139,4.58,9.25,44,3,'metal')
    cladding('slate',-16.85,13.7,.34,.16,4.62,28,5,'frame',.35)
    box('silver',-1.6,.36,4.63,30.73,.27,.087)
    section('Sever_KariPortraitNiches')
    for i,x in enumerate([-13.84,-7.76,9.4]):
        # Narrow recessed advertisement niches, blue metal jambs/protruding sill: never stretch the landscape kari KIDS sign.
        z=2.87
        box('blue',x,.365,z,.99,.09,1.87)
        box('black',x,.414,z,.82,.025,1.71)
        box('kari_portrait_'+str(i),x,.435,z,.80,.018,1.64,full)
        for dx in [-.45,.45]:box('blue',x+dx,.473,z,.065,.185,1.82)
        for dz in [-.875,.875]:box('blue',x,.473,z+dz,.93,.185,.049)
        box('blue',x,.493,1.968,1.03,.226,.059)
    section('Sever_02')
    for i in range(17):
        box('silver',.94,.39,2.28+.069*i,1.28,.071,.047)
    for x0,x1 in [(-34,-16.88),(13.71,37.69)]:
        glazed(x0,x1,.283,.44,4.65,round((x1-x0)/1.44),3,'navy',2)
        box('blue',(x0+x1)/2,.32,.412,x1-x0,.18,.1)
    section('Sever_Lobbies')
    for x in [-27.09,29.52]:
        stairs(x,9.71)
        glazed(x-5.19,x+5.19,.41,.76,9.24,7,6,'navy',2)
        for dx in [-1.66,1.66]:
            doors(x+dx,.61,.773,'blue')
        for dx in [-3.61,3.61]:
            box('metal',x+dx,2.83,1.2,.41,.46,.88)
            box('black',x+dx,2.83,1.64,.39,.43,.033)
        box('navy',x,1.24,9.18,10.54,2.67,.24)
    doors(-18.38,.42,.18,'blue')
    sign('flowerdoor',-18.34,.57,2.99,3.38,.58,.23)
    section('Sever_Left')
    arc=[(.35+1.83*math.cos(i*math.pi/22),6.95+2.03*math.sin(i*math.pi/22)) for i in range(-10,11)]
    for a,b in [(-23.69,-6.47),(11.74,28.89)]:
        fascia('grey',a,b,[(.21,4.92)]+arc+[(.21,8.98)])
        for i in range(1,11):
            path('metal',[(a+(b-a)*i/11,y+.012,z) for y,z in arc],.013,5)
        for x in [a+.42,(a+b)*.5,b-.42]:
            box('slate',x,1.09,6.91,.083,2.11,.16)
        for z in [5.89,7.38,8.21]:
            box('metal',(a+b)/2,2.19,z,b-a-.64,.075,.069)
    for i in range(8):
        box('metal',-23+i*2.15,2.22,7.05,.05,.058,3.33)
    sign('metro',-18.38,2.29,7.83,8.54,1.35)
    sign('cheap',-18.46,2.29,6.19,9.52,1.65)
    text('white','sin',-10.38,2.37,7.91,3.52,1.03,.24,'Arial Bold')
    section('Sever_Centre')
    for key,x,z,w,h in [('bright',-3.15,8.01,6.17,1.62),('mom',5.04,8.08,3.93,1.09),
            ('market',9.36,8.08,4.36,1.1),('jungle',-2.85,6.14,3.89,1.52),
            ('farma',1.12,6.14,3.75,1.52),('linen',5.11,6.14,3.92,1.52),('boss',9.43,6.14,4.44,1.52)]:
        sign(key,x,.26,z,w,h)
    section('Sever_Right')
    for i,key in enumerate(['kari0','kari1','familia','magnet']):
        x=16.78 if i<2 else 24.79
        sign(key,x,2.24,7.96-1.86*(i%2),9.24 if i<2 else 6.32,1.58,.22)
    wall('Sever_Lane','E',37.7)
    for axis,edge in [('E',37.7),('W',34)]:
        wall('Sever_Side'+axis,axis,edge)
        lo,hi=(-27.2,20.3) if axis=='E' else (-20.3,27.2)
        cladding('slate',lo,hi,.18,.17,9.24,42,10,'frame',.19)
        cladding('ash',lo,hi,.18,10.73,13.94,42,4,'grey',.19)
        glazed(lo,hi,.187,9.26,10.7,30,1,'silver',1,True)
        for x in [-11,5,14]:
            for z in [7.64,12.41]:
                glazed(x-.65,x+.65,.205,z-.43,z+.43,1,1,'silver')
        signx=lo+3.24 if axis=='E' else hi-3.24
        glazed(signx-1.09,signx+1.09,.2,.3,9.27,2,6,'silver',1,True)
        doors(signx,.375,.18)
        box('blue',signx,.373,3.54,2.14,.11,1.68)
        tube('silver',(signx-1.07,.445,2.74),(signx+1.07,.445,4.37),.049)
    wall('Sever_Machinery','E',37.7)
    cladding('slate',-15.31,-.42,2.56,.16,3.65,14,4,'frame',2.45)
    box('metal',-7.86,1.44,3.73,15.2,2.71,.19)
    doors(-13.25,2.69,.176,'blue')
    for x in [-10.64,-7.06,-3.35]:
        box('blue',x,.63,7.36,.91,.86,6.69)
        box('silver',x,.63,12.51,.91,.86,3.64)
        path('silver',[(x,.63,14.19),(x,.93,14.72),(x,1.59,14.72),(x,1.88,14.42)],.44,8)
        path('metal',[(x,.63,7.12),(x,.65,6.22),(x,1.71,5.26),(x,1.71,4.22)],.54,8)
        box('metal',x,1.63,4.28,1.64,1.26,1.02)
        for i in range(7):
            box('blue',x,2.31,3.92+.137*i,1.68,.17,.065)
    for i in range(3):
        for j in range(2):
            ac(.52+i*1.29,.29,1.58+j*1.06,'sand')
    for x in [-.28,1.08,2.37,3.92]:
        box('metal',x,.93,1.91,.052,.054,3.49)
    for z in [.97,2.07,3.26]:
        box('metal',1.82,.94,z,4.31,.063,.072)
    box('grey',1.82,.67,3.4,4.42,1.07,.112)
    section('Sever_LaneCanopy')
    fascia('grey',-21.51,-12.1,[(.21,5),(.92,5.21),(1.98,5.98),(2.65,7.46),(2.84,8.79),(.21,8.79)])
    wall('Sever_Back','N',20.3)
    cladding('slate',-37.71,34,.137,.16,9.16,63,10,'frame',.14)
    cladding('ash',-37.71,34,.137,9.16,13.94,63,6,'grey',.14)
    for x in [-33,-25,-20,-14,-8,-5,-2,4,10,16,22,27,31]:
        for z in [7.37,11.21]:
            glazed(x-.71,x+.71,.178,z-.44,z+.44,1,1,'silver')
    for x in [-31,8]:
        ladder(x,.48,14.67)
    for x in [-28,1.5,19]:
        box('blue',x,.32,6.37,.47,.45,6.7)
        box('silver',x,.32,11.85,.47,.45,4.41)
    box('navy',-14.15,1.31,4.63,23.2,2.53,.256)
    for x in [-24.18,-21.89,-4.71]:
        box('metal',x,.21,1.56,1.59,.18,2.66)
        box('frame',x,.34,1.56,1.38,.116,2.51)
    for x in [-18.84,-14.5,-9.17]:
        box('metal',x,.18,2.39,3.21,.17,3.36)
        for j in range(16):
            box('ash',x,.322,1.01+j*.189,3.01,.15,.181)
        box('grey',x,1.17,.48,3.44,2.14,.89)
    for i,x in enumerate([-11.93,-6.85,-1.35,3.37,6.32]):
        ac(x,.19,4.14+i%3,'blue')
    section('Sever_BrickAnnex')
    box('rust',21.35,5.6,2.49,14.9,12,5.03)
    box('grey',21.35,5.6,5.07,15.09,12.08,.17)
    cladding('rust',13.9,28.8,11.67,.2,4.94,9,21,'brown')
    for x in [16.12,19.36]:
        box('frame',x,11.78,2.25,2.89,.24,4.18)
    export('Sever/TRC_Sever')


def domingo():
    load('Domingo89A',28.36,lambda n:n in ('Domingo_Signs','Domingo_Entrance','Domingo_Shell'))
    wall('Domingo_Shell','E',43.15)
    box('orange',0,-43.15,4.52,38.8,86.3,9.12)
    box('slate',0,-43.15,.24,38.94,86.44,.56)
    box('orange',-21.95,-80.6,4.52,5.1,11.4,9.12)
    cladding('siding',-19.4,19.4,.092,.52,9.1,7,9,'rust')
    for i in range(8):
        box('rust',-19.33+5.52*i,.096,4.81,.068,.084,8.52)
    glazed(11.25,12.42,.146,5.53,6.52,2,1,'metal')
    section('Domingo_Entrance')
    glazed(-3.78,3.78,.198,.21,3.64,9,3,'metal')
    for x in [-1.76,1.76]:
        doors(x,.345,.216,'silver',1.87)
        box('slate',x,.413,2.77,2.11,.26,.17)
        for dx in [-.47,.47]:
            box('orange',x+dx,.473,1.67,.37,.017,.089)
    sign('89А',13.37,.147,3.19,1.48,.37)
    sign('benefit',-15.09,.176,3.04,6.33,3.23)
    sign('roof',15.21,.176,3.04,6.36,3.24)
    section('Domingo_Canopy')
    for x in [-10.45,-5.22,0,5.22,10.45]:
        box('ash',x,3.19,.309,.95,.99,.24)
        box('stone',x,3.19,.433,.79,.83,.021)
        box('metal',x,3.19,5.02,.16,.17,9.42)
        for z in [4.24,9.71]:
            box('metal',x,1.61,z,.145,3.22,.164)
        tube('slate',(x,.08,7.53),(x,3.18,9.65),.058)
    for z in [3.77,4.26,9.86]:
        box('silver',0,3.34,z,21.5,.18,.122)
    box('grey',0,1.59,9.79,21.45,3.36,.096)
    for i in range(22):
        box('frame',i-10.5,1.59,9.67,.078,3.28,.153)
    for i in range(10):
        box('mesh',-9.63+i*2.14,3.32,7.06,2.138,.064,5.52,full)
    for i in range(11):
        box('grey',i*2.14-10.7,3.382,7.06,.049,.097,5.61)
    for i in [-1,1]:
        box('silver',10.71*i,3.38,7.06,.131,.17,5.67)
    section('Domingo_Logo')
    for i,c in enumerate(('blue','rust','orange','green')):
        box(c,-9.41+1.68*(i%2),3.57,7.67-1.11*(i//2),1.53,.39,1)
    # Rounded squared O's and open top bar on the last Г.
    for x in [-3.31,8.96]:
        pts=[]
        for i,(dx,dz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for j in range(7):
                t=(i+j/6)*math.pi/2
                pts.append((dx*.68,dz*.26,math.cos(t),math.sin(t)))
        vs=[(x+u+r*co,y,7.58+v+r*si) for y in (3.4,3.73) for r in (.47,.105) for u,v,co,si in pts]
        n=len(pts)
        faces=[]
        for i in range(n):
            j=(i+1)%n
            for a,b in [(0,n),(n,3*n),(3*n,2*n),(2*n,0)]:
                faces.append((a+i,a+j,b+j,b+i))
        add('orange',vs,faces)
    # The corporate wordmark uses a distinctive open-left, rounded D rather than the standard Cyrillic triangular Д.
    section('Domingo_LogoD')
    cx=-5.86; cz=7.55
    # Clockwise outer edge then the inner open notch; a single closed extruded solid.
    outline=[(-1.09,.72),(.43,.72),(.76,.67),(1.00,.49),(1.12,.24),(1.12,-.24),(1.00,-.49),(.76,-.67),(.43,-.72),(-1.09,-.72),(-1.09,-.34),(.42,-.34),(.61,-.30),(.71,-.18),(.71,.18),(.61,.30),(.42,.34),(-1.09,.34)]
    n=len(outline)
    add('orange',[(cx+x,y,cz+z) for y in (3.40,3.73) for x,z in outline], [tuple(range(n,2*n)), tuple(reversed(range(n)))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
    section('Domingo_Logo')
    for letter,x,w in [('М',-.64,2.49),('И',1.97,2.19),('Н',4.38,2.16),('Г',6.62,1.87)]:
        text('orange',letter,x,3.57,7.55,w,1.44,.33)
    text('blue','ЦЕНТР ДОМАШНИХ УЛУЧШЕНИЙ',1.92,3.558,6.08,16.54,.69,.288,'Arial Bold')
    section('Domingo_Bikes')
    box('rust',6,.116,1.59,2.65,.042,.237)
    text('white','ПАРКОВКА',5.58,.157,1.61,.91,.106,.022)
    for x in (6.28,6.68):
        path('white',[(x+.1*math.cos(j*math.pi/8),.16,1.57+.082*math.sin(j*math.pi/8)) for j in range(17)],.009,5)
    path('white',[(6.28,.16,1.57),(6.41,.16,1.67),(6.53,.16,1.57),(6.68,.16,1.66)],.011,5)
    for x in [-6.14,4.36]:
        for i in range(6):
            tube('wood',(x,3.19,.21+i*.067),(x,3.19,.277+i*.067),.224+.022*i,16)
        for j in range(13):
            u=x+.231*math.cos(2.4*j)
            y=3.19+.23*math.sin(2.4*j)
            tube('spruce',(u,y,.61),(u,y,.74),.093,6)
            tube(['red','pink','white'][j%3],(u,y,.74),(u,y,.79+.009*j),.063,6)
    wall('Domingo_Mamontova','N',19.4)
    cladding('siding',-43.17,43.17,.111,.52,9.11,14,9,'rust')
    cladding('grey',-32,32,.201,.48,5.53,11,5,'metal')
    glazed(-32,32,.21,5.54,6.69,40,1,'metal',1)
    for x in (-31.2,-10.4,10.4,31.2):
        glazed(x-.8,x+.8,.225,.52,5.53,1,4,'metal',1)
    for x in (-36,37.9):
        glazed(x-.62,x+.62,.17,4.53,6.69,1,1,'rust',1)
        w,h=(1.34,2.49) if x<0 else (3.63,3.41)
        box('frame',x,.231,.14+h/2,w,.21,h)
        box('metal',x,.35,.15+h/2,w-.13,.051,h-.11)
        box('frame',x,1.22,h+.78,4.39,2.32,.109)
        for dx in [-1.89,1.89]:
            tube('slate',(x+dx,.13,h+1.64),(x+dx,2.26,h+.81),.027)
        box('white',x,.39,1.89,.226,.03,.29)
        box('rust',x,.394,2.15,.51,.041,.107)
    sign('89А',-39.23,.154,3.32,1.48,.37)
    section('Domingo_LoadingIdentification')
    text('white','ДОМИНГО!',38.35,.13,4.085,1.03,.095,.028,'Arial Bold')
    text('white','Отгрузка',37.9,.13,3.92,1.48,.20,.028,'Arial')
    text('white','товара',37.9,.13,3.69,1.01,.18,.028,'Arial')
    section('Domingo_Posters')
    for i,key in enumerate(['delivery','paint','bonus','garden','knauf','decor']):
        x=-25.68+10.27*i
        sign(key,x,.311,3.05,6.51,3.21,.126)
        for j in [-1,1]:
            box('metal',x+j*3.32,.44,3.05,.044,.061,3.39)
            box('metal',x,.44,3.05+j*1.67,6.69,.06,.044)
            for k in range(14):
                xx=x-3.15+.49*k
                box('silver',xx,.485,3.05+1.62*j,.023,.042,.14)
                tube('frame',(xx-.075,.452,3.05+1.58*j),(xx+.06,.475,3.05+1.69*j),.010,5)
            for k in range(7):
                zz=1.53+k*.49
                tube('frame',(x+3.26*j,.446,zz-.071),(x+3.33*j,.477,zz+.066),.011,5)
    section('Domingo_EV')
    box('white',18.57,1.18,1.14,.91,.52,1.93)
    box('frame',18.57,1.47,1.26,.68,.093,1.47)
    box('mint',18.57,1.54,1.73,.46,.06,.212)
    path('black',[(18.87,1.56,1.45),(18.98,1.73,.69),(18.71,1.79,.43),(18.39,1.8,.47),(18.23,1.77,.68),(18.24,1.61,1.21)],.024)
    for x in [17.9,19.23]:
        for i in range(5):
            tube('yellow' if i%2 else 'frame',(x,1.94,.11+.146*i),(x,1.94,.256+.146*i),.071)
    wall('Domingo_Garden','S',19.4)
    cladding('grey',-31.73,26.86,.11,.52,5.69,15,5,'metal')
    glazed(-31.71,26.86,.17,5.71,6.68,44,1,'metal',1)
    cladding('siding',-31.73,43.15,.12,6.69,9.06,14,3,'rust')
    for x in [27.12,30.16,33.31,36.57,39.82]:
        tube('metal',(x,5.12,.34),(x+3.06,5.12,5.48),.035)
        tube('metal',(x,5.13,5.48),(x+3.06,5.13,.34),.035)
    export('Domingo89A')


rio()
sever()
domingo()
