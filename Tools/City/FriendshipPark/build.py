"""Blender 5.3 batch generator. Site frame u towards Institutskaya, v towards Kuzbassky."""
import bpy, sys, random, json, math
from math import sin, cos, radians, pi, tau, sqrt, dist, ceil
from mathutils import Vector, Matrix
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,'work/yard313') # pinned Shapely 2.1, native Python for each Blender
from shapely import Point, LineString, Polygon, box as rect, union_all, constrained_delaunay_triangles, set_precision
from shapely.geometry.polygon import orient

bpy.ops.wm.read_factory_settings(use_empty=True)
root=Path.cwd()
assets=root/'Game/Assets'
res=assets/'Resources/Kemerovo'
rng=random.Random(5601)
rnd=rng.uniform
palette=dict(snow='f2efe9',eaveBrass='ad9156',wood='572e25',oak='6b3726',groove='371e1e',iron='27282b',roof='256450',
    ridge='194537',rail='e6e5dc',gold='f5bc47',glass='455963',black='242224',clay='a65437',
    concrete='aaa9a1',tin='b0b8bc',bench='5c4036',bark='624538',bronze='554a41',
    red='ad3732',yellow='e8b742',orange='df6828',play='49716b',stone='47474c',slate='726e6a',
    rose='c59472',sand='e7d4b8',soil='674c39',pink='de577c',foliage='53712a',bud='ed9a2c',
    Burgundy='8a424d',Branches='ffffff',Turf='ffffff',Gravel='ffffff',Brick='ffffff',
    collision='1b8c20', bronzeLight='615549', bronzeDark='4b433b', granite='38312d', bronzeMemorial='4f473d', pavingA='c5a976', pavingB='d7c6a9', pavingC='b98771',
    skate='6c7377',plate='908b7e',angelBlue='426187',pineBark='563e2d',concretePale='bfbcb2',curb='adaaa0', yellowPlay='eab747', redPlay='c94431',
    bluePlay='356a94',rubber='456b59', paleRoof='777875', moss='576b3b',cream='ebe5d7', darkMetal='393c3a',leafLight='77933c',leafDark='3e5828',constructionFence='a2a9a8',flowerPot='37786f')
materials={}
for key,hexcolor in palette.items():
    m=bpy.data.materials.new('FP_'+key)
    m.diffuse_color=tuple((b/255)**2.2 for b in bytes.fromhex(hexcolor))+(1,)
    m.metallic=.67 if key in ['gold','bronze'] else .1 if key in ['roof','iron','ridge'] else 0
    m.roughness=.24 if key in ['gold','glass'] else .37 if key=='granite' else .52 if key=='plate' else .72
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=m.metallic
    bs.inputs['Roughness'].default_value=m.roughness
    if key in ['Branches','Turf','Gravel','Brick']:
        ti=m.node_tree.nodes.new('ShaderNodeTexImage');ti.image=bpy.data.images.load(str(res/('Friendship'+key+'.png')),check_existing=True);ti.image.pack()
        m.node_tree.links.new(ti.outputs['Color'],bs.inputs['Base Color'])
        if key=='Branches':
            mathN=m.node_tree.nodes.new('ShaderNodeMath');mathN.operation='GREATER_THAN';mathN.inputs[1].default_value=.42
            m.node_tree.links.new(ti.outputs['Alpha'],mathN.inputs[0]);m.node_tree.links.new(mathN.outputs[0],bs.inputs['Alpha'])
            bs.inputs['Roughness'].default_value=.81
    if key.startswith('bronze'):
        m.metallic=.48;m.roughness=.43;bs.inputs['Metallic'].default_value=.48;bs.inputs['Roughness'].default_value=.43
    if key in ('granite','bronzeMemorial'):
        imageName='FriendshipMemorial'+('Granite' if key=='granite' else 'Bronze')+'.png'
        tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(res/imageName),check_existing=True);tex.image.pack()
        m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        m.metallic=.04 if key=='granite' else .48; m.roughness=.63 if key=='granite' else .72
        bs.inputs['Metallic'].default_value=m.metallic;bs.inputs['Roughness'].default_value=m.roughness
    materials[key]=m

batches=defaultdict(lambda:([],[],[],[]))
def add(mat,pts,faces,uv=None,part=None):
    verts,polys,colors,mapping=batches[group if part is None else part]
    n=len(verts)
    verts.extend(pts)
    for f in faces:
        polys.append(tuple(i+n for i in f))
        colors.append(mat)
        mapping.append(uv)

def box(m,x,y,z,w,d,h,part=None):
    add(m,[(x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],part=part)

def rod(m,a,b,r,n=8,r2=None,part=None):
    a,b=Vector(a),Vector(b)
    v=(b-a).normalized()
    u=v.orthogonal().normalized()
    w=v.cross(u)
    add(m,[p+size*(u*cos(tau*i/n)+w*sin(tau*i/n)) for p,size in [(a,r),(b,r if r2 is None else r2)] for i in range(n)],
        [(i,(i+1)%n,n+(i+1)%n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))],part=part)

def chain(m,points,r,n=8):
    for a,b in zip(points,points[1:]):
        rod(m,a,b,r,n)

def skin(m,rings,close=True):
    n=len(rings[0])
    faces=[]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i
            b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    if close:
        faces.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))])
    add(m,[p for ring in rings for p in ring],faces)

def lathe(m,x,y,levels,n=16):
    skin(m,[[(x+r*cos(tau*i/n),y+r*sin(tau*i/n),z) for i in range(n)] for z,r in levels])

def surface(m,shape,z,physical=True):
    if shape.is_empty:return
    g=set_precision(shape.buffer(0),.002)
    for tri in constrained_delaunay_triangles(g).geoms:
        if tri.area<.0000001:continue
        vs=[(x,y,z(x,y) if callable(z) else z) for x,y in list(orient(tri).exterior.coords)[:3]]
        add(m,vs,[(0,1,2)])
        if physical and group in ('Paths','Lawn','Churchyard','ParkDetails','Skatepark','Playground','NewChurchSite'):
            add('collision',vs,[(0,1,2)],part='Surface_Collision')


def path(points,width):
    return LineString(points).buffer(width/2,cap_style='flat',join_style='mitre')

export_report={}
def export(name,origin=None):
    bpy.ops.object.select_all(action='DESELECT')
    parts=[]
    turn=Matrix.Rotation(radians(-27.96887),4,'Z')
    shift=Vector((765.5341,1468.4088,0))-Vector((*origin,0)) if origin else Vector((0,0,0))
    convert=Matrix.Diagonal((1,-1,1,1)) @ Matrix.Translation(shift) @ turn
    rep={'parts':[],'origin':list(origin) if origin else [765.5341,1468.4088]}
    for part,(verts,faces,colors,mapping) in batches.items():
        if not verts or not faces:continue
        mesh=bpy.data.meshes.new(name+'_'+part)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        mesh.validate(verbose=False)
        slots=list(dict.fromkeys(colors))
        for c in slots: mesh.materials.append(materials[c])
        tex=mesh.uv_layers.new(name='UVMap')
        for p,c,uv in zip(mesh.polygons,colors,mapping):
            p.material_index=slots.index(c)
            if ((c in ('bark','pineBark','bronze','bronzeLight','bronzeDark','gold') and part not in ('Fence','Porch') and len(p.vertices)==4) or (part=='Memorial' and c.startswith('bronze'))):p.use_smooth=True
            for i,j in enumerate(p.loop_indices):
                x,y,z=mesh.vertices[mesh.loops[j].vertex_index].co
                if uv: coord=uv[i]
                elif c=='Brick' and abs(p.normal.z)<.7: coord=((x if abs(p.normal.y)>.7 else y)/2.75,z/2.75)
                elif part=='Memorial' and c in ('granite','bronzeMemorial'):
                    # Cube-project relative site coordinates by dominant face normal. Vertical stone faces
                    # have valid metric UVs. 0.42 m stone tile shows ~2-6 mm grains at pedestrian distance.
                    # Dominant projection guarantees >= 0.577 of true triangle area for both materials.
                    n=p.normal; X=x-hub[0];Y=y-hub[1];span=.42 if c=='granite' else .36
                    uv0=(Y,z) if abs(n.x)>=max(abs(n.y),abs(n.z)) else (X,z) if abs(n.y)>=abs(n.z) else (X,Y)
                    coord=(uv0[0]/span,uv0[1]/span)
                else: coord=(x/4,y/4)
                tex.data[j].uv=coord
        o=bpy.data.objects.new(mesh.name,mesh)
        bpy.context.collection.objects.link(o)
        parts.append(o)
        o.select_set(True)
        mesh.transform(convert)
        mesh.flip_normals()
        mesh.calc_loop_triangles()
        rep['parts'].append({'part':part,'mesh':mesh.name,'verts':len(verts),'triangles':len(mesh.loop_triangles),'materials':slots})
        print(name,part,len(verts),len(faces))
    bpy.context.view_layer.objects.active=parts[0]
    dest=assets/'City/Buildings' if origin else res
    bpy.ops.export_scene.fbx(filepath=str(dest/(name+'.fbx')),use_selection=True,
        object_types={'MESH'},axis_forward='-Z',axis_up='Y',bake_anim=False,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,mesh_smooth_type='OFF')

    for o in parts:
        o.data.transform(convert.inverted())
        o.data.flip_normals()
        if '_Collision' in o.name or '_VegLow_' in o.name:o.hide_render=True;o.hide_set(True)
    export_report[name]=rep
    batches.clear()

def gable(x1,x2,y,w,h,rise,m='roof',wall='wood'):
    # Cross section of seamed sheet metal and closed timber gable ends.
    for sign in (-1,1):
        a,b=y+sign*w/2,y
        verts=[(x,t,z+k) for k in (-.13,0) for x,t,z in
            [(x1,a,h),(x2,a,h),(x2,b,h+rise),(x1,b,h+rise)]]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        add(m,verts,[f if sign<0 else f[::-1] for f in faces])
        for i in range(ceil((x2-x1)/.54)+1):
            x=x1+i*(x2-x1)/ceil((x2-x1)/.54)
            rod('ridge',(x,a,h),(x,b,h+rise),.023,5)
    for side,x in enumerate([x1+.22,x2-.22]):
        add(wall,[(x,y-w/2,h-.1),(x,y+w/2,h-.1),(x,y,h+rise-.09)],[(0,1,2) if side else (2,1,0)])

def cross(x,y,z,h):
    rod('gold',(x,y,z),(x,y,z+h),.033*h)
    for f,w,slope in [(.72,.31,0),(.9,.15,0),(.32,.23,.09)]:
        rod('gold',(x,y-w*h,z+(f-slope)*h),(x,y+w*h,z+(f+slope)*h),.028*h)

def onion(x,y,z,r):
    lathe('gold',x,y,[(z+t*r,s*r) for t,s in [(0,.51),(.15,.71),(.34,.91),(.61,1),(.85,.96),
        (1.1,.84),(1.32,.62),(1.51,.35),(1.78,.11),(1.97,.055)]],32)
    cross(x,y,z+r*1.95,r*1.5)

def tent(x,y,z,r,h,cap):
    lathe('roof',x,y,[(z,r),(z+.18,r*1.02),(z+h,r*.14)],8)
    for i in range(8):
        dx,dy=cos(i*pi/4)*r,sin(i*pi/4)*r
        rod('gold',(x+dx*1.02,y+dy*1.02,z+.17),(x+dx*.14,y+dy*.14,z+h),.031)
    lathe('snow',x,y,[(z+h-.07,r*.18),(z+h+.22,r*.18)])
    onion(x,y,z+h+.22,cap)

def window(x,y,z,w,h,side=1,west=False):
    def point(a,b,c):
        return (x-b,y+a,z+c) if west else (x+a,y+side*b,z+c)
    for m,t,d in [('groove',0,.22),('snow',.04,.11),('glass',.08,0)]:
        dims=(.06,w+d,h+d) if west else (w+d,.06,h+d)
        box(m,*point(0,t,0),*dims)
    for sign in [-1,1]:
        for i in range(-4,5):
            k=i*w*.32
            low=max(-w/2,-h*.33-k)
            high=min(w/2,h*.33-k)
            if high>low:
                rod('iron',point(low,.13,sign*(low+k)/.66),point(high,.13,sign*(high+k)/.66),.014,5)

def timber(x1,x2,y1,y2,h):
    w,d=x2-x1,y2-y1
    x,y=(x1+x2)/2,(y1+y2)/2
    box('snow',x,y,1.08,w+.07,d+.07,2.16)
    box('wood',x,y,h/2+1.08,w,d,h-2.16)
    box('collision',x,y,h/2,w,d,h,part='Building_Collision')
    for i in range(int((h-2.16)/.18)):
        box('groove',x,y,2.18+.18*i,w+.018,d+.018,.015)
    for u in (x1,x2):
        for v in (y1,y2):
            box('oak',u,v,h/2+1.08,.14,.14,h-2.16)

group='Nave'
timber(42.2,56.2,83.25,95.55,5.63)
timber(55.25,61,82,94.45,5.86)
timber(47.8,55.1,95.55,101.5,5.14)
timber(37,42.2,85.57,93.3,5.28)
for side,y in [(-1,83.25),(1,95.55),(-1,82),(1,94.45)]:
    for x in ([43.8,46.2,49.5,52.4,54.1] if side==-1 else [43.7,46.1]) if y in [83.25,95.55] else [56.8,59.45]:
        window(x,y,3.83,1.14,1.64,side)
        window(x,y,1.05,.72,1.19,side)
window(51.5,101.5,3.44,1.12,1.52)
window(51.5,101.5,1.1,.72,1.14)
window(47.8,99.25,3.6,1.16,1.53,west=True)
box('snow',47.75,96.9,3.24,.12,1.06,2.16)
for y in [83.28,95.5,101.5,82]:
    x=55 if y==101.5 else 61 if y==82 else 42.12
    chain('ridge',[(x,y+.12,.18),(x,y,.42),(x,y,5.01),(x-.2,y,5.36)],.082)
group='Steeples'
gable(41.7,56.5,89.4,13.4,5.68,3.34)
gable(54.95,61.55,88.22,13.45,5.9,2.6)
gable(36.53,42.55,89.43,8.85,5.32,2.45)
# Narrow weathered gilt strips, distinct from the vivid gold of the lower porch.
# Only the outer rake to the eaves on the forward gable, not every roof edge.
for side in (-1,1):
    rod('eaveBrass',(36.51,89.43+side*4.426,5.325),(36.51,89.43,7.777),.035,7)

box('roof',50.66,98.64,5.19,9.95,6.78,.18)
skin('roof',[[(x+i*w,y+j*d,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for x,y,w,d,z in [(51.45,98.5,4.22,3.59,5.25),(51.45,98.5,1.16,1.16,6.88)]])
lathe('wood',51.45,98.5,[(6.63,1.29),(8.58,1.29)],8)
tent(51.45,98.5,8.48,1.73,2.16,.5)
box('snow',53.96,96.41,7,.6,.62,3.4)
box('iron',53.96,96.41,8.76,.75,.77,.15)
lathe('wood',40.24,89.43,[(6.5,2.05),(10.16,2.05)],8)
lathe('ridge',40.24,89.43,[(10.05,2.21),(10.24,2.21)],8)
for i in range(8):
    a=tau*i/8
    for sign in (-1,1):
        rod('snow',(40.24+2*cos(a),89.43+2*sin(a),10.18),
            (40.24+2*cos(a+.28*sign),89.43+2*sin(a+.28*sign),11.94),.105)
lathe('bronze',40.24,89.43,[(10.65,.62),(10.93,.44),(11.6,.31),(11.8,.17)])
tent(40.24,89.43,11.86,2.55,4.48,.65)
lathe('wood',49.2,89.4,[(7.9,2.55),(10.35,2.55)],8)
lathe('roof',49.2,89.4,[(10.24,2.95),(12.48,.89)],8)
onion(49.2,89.4,12.41,1.14)
for x,y,z in [(44,85.7,7.23),(44,93.1,7.23),(53.6,85.7,7.23),(53.6,93.1,7.23),(57.9,88.2,8.43)]:
    lathe('snow',x,y,[(z-.31,.26),(z+.51,.26)],8)
    onion(x,y,z+.51,.32)
group='Porch'
cy=89.43
outline=[(-2.16,4.92),(-1.64,5.21),(-1.41,5.58),(-1.26,6.03),(-1.06,6.31),
    (-.82,6.54),(0,6.94),(.82,6.54),(1.06,6.31),(1.26,6.03),(1.41,5.58),(1.64,5.21),(2.16,4.92)]
skin('wood',[[(x,cy+u,z) for u,z in outline[::-1]] for x in [35.8,37.18]])
for (u,z),(v,t) in zip(outline,outline[1:]):
    add('roof',[(35.63,cy+u,z+.04),(37.4,cy+u,z+.04),(37.4,cy+v,t+.04),(35.63,cy+v,t+.04)],[(0,1,2,3)])
    rod('gold',(35.62,cy+u,z),(35.62,cy+v,t),.047)
    count=ceil(dist((u,z),(v,t))/.135)
    for i in range(count):
        a=(i+.5)/count
        box('gold',35.63,cy+u+(v-u)*a,z+(t-z)*a-.085,.06,.062,.1)
box('wood',36.42,cy,3.54,1.22,3.63,2.81)
box('snow',36.42,cy,1.08,1.26,3.65,2.16)
box('gold',35.61,cy,4.9,.09,4.22,.07)
onion(36.75,cy,6.88,.27)
for y in [cy-1.28,cy+1.28]:
    box('iron',35.77,y,3.79,.09,.48,.62)
box('snow',35.76,cy,3,.12,1.85,1.68)
rod('snow',(35.7,cy,3.77),(35.82,cy,3.77),.924,40)
for i in range(4):
    for z,h in [(2.46,.39),(3.27,1.12)]:
        box('concrete',35.686,cy+(i-1.5)*.394,z,.035,.352,h)
        box('snow',35.661,cy+(i-1.5)*.394,z,.026,.316,h-.04)
for sign in (-1,1):
    rod('gold',(35.59,cy+sign*.068,2.96),(35.59,cy+sign*.068,3.15),.023)
box('groove',35.72,cy,5.85,.21,.94,.92)
box('bronze',35.58,cy,5.85,.08,.74,.72)
rod('gold',(35.52,cy,5.86),(35.56,cy,5.86),.235,32)
cross(35.48,cy,5.68,.37)

def stairs(start,count,width,bottom,rise,along=False):
    x,y=start
    def p(i,d,z):
        return (x+d,y-i*.31,z) if along else (x+i*.31,y+d,z)
    for i in range(count):
        top=bottom+(i+1)*rise
        box('concrete',*p(i+.5,0,top/2),*((width,.31,top) if along else (.31,width,top)))
        box('collision',*p(i+.5,0,top/2),*((width,.31,top) if along else (.31,width,top)),part='Steps_Collision')
        box('iron',*p(i+.5,0,top+.009),*((width-.18,.26,.018) if along else (.26,width-.18,.018)))
    for sign in (-1,1):
        d=sign*(width/2+.11)
        ends=[]
        for i in (0,count):
            z=bottom+i*rise
            ends.append(p(i,d,z+.91))
            rod('rail',p(i,d,z+.4),ends[-1],.028)
        rod('rail',*ends,.038)
        verts=[p(i,d+q,z) for i in [0,count] for q,z in
            [(-.12,0),(.12,0),(.12,bottom+i*rise+.56),(-.12,bottom+i*rise+.56)]]
        add('snow',verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
stairs((30.32,cy),6,2.47,.085,.16)
box('concrete',32.84,cy,.522,1.32,3.06,1.045)
box('collision',32.84,cy,.522,1.32,3.06,1.045,part='Steps_Collision')
stairs((33.5,cy),7,2.47,1.045,.16)
box('concrete',35.72,cy,1.08,.24,2.65,2.16)
box('collision',35.72,cy,1.08,.24,2.65,2.16,part='Steps_Collision')
for s in [-1,1]:
    chain('snow',[(32.2,cy+s*1.35,1.56),(32.85,cy+s*1.35,1.56),(33.5,cy+s*1.35,1.56)],.14)
    rod('rail',(32.19,cy+s*1.35,1.955),(33.51,cy+s*1.35,1.955),.038)
    for i in range(6):
        box('snow',32.86,cy+s*(1.59+i*.31),.82-i*.121,1.33,.315,1.64-i*.242)
    rod('rail',(32.86,cy+s*1.43,1.98),(32.86,cy+s*3.35,.49),.034)
stairs((46.64,101.17),12,1.51,.085,.173,True)
box('snow',46.68,96.725,1.08,2.14,1.45,2.16)
box('collision',46.68,96.725,1.08,2.14,1.45,2.16,part='Steps_Collision')
for y in(96.03,97.42):rod('rail',(45.71,y,2.16),(45.71,y,3.04),.028,8)
rod('rail',(45.71,96.03,3.04),(45.71,97.42,3.04),.038,10)

for y in (95.57,101.4):
    rod('rail',(45.87,y,0),(45.87,y,5.18),.055)
# Small observed blue angel-shaped reliefs beside arched entrance above door.
for side in(-1,1):
    y=cy+side*.69
    # wings, flowing robe and round head as shallow painted relief, proportions from photo.
    xyz=[(35.625,y,4.52),(35.625,y+side*.15,4.66),(35.625,y+side*.22,4.31),(35.625,y+side*.07,4.35),(35.625,y+side*.11,4.12),(35.625,y-side*.09,4.12),(35.625,y-side*.04,4.37),(35.625,y-side*.16,4.25),(35.625,y-side*.18,4.52)]
    add('angelBlue',xyz,[tuple(range(len(xyz)-1,-1,-1)),tuple(range(len(xyz)))])
    rod('angelBlue',(35.615,y,4.53),(35.585,y,4.53),.063,18)
box('collision',36.42,cy,2.50,1.22,3.63,5.0,part='Building_Collision')
export('Skorbyashchenskaya56',(850.9918212890625,1523.9095764160156))

group='Shop'
box('wood',36.7,126.3,1.54,8.67,6.56,3.08)
box('wood',31.57,126.3,1.42,1.57,2.34,2.84)
gable(31.99,41.41,126.3,7.27,3.09,.94,'Burgundy')
gable(30.42,32.62,126.3,2.93,2.86,.57,'Burgundy')
window(37.8,123,1.7,1.62,1.42,-1)
box('snow',30.76,126.3,1.16,.11,1.41,2.32)
box('glass',30.67,126.3,1.41,.1,1.19,1.54)
for i in range(16):
    box('oak',36.7,122.99,.23+i*.17,8.66,.025,.02)
box('collision',36.7,126.3,1.54,8.67,6.56,3.08,part='Building_Collision')
box('collision',31.57,126.3,1.42,1.57,2.34,2.84,part='Building_Collision')
export('ChurchShop56V',(857.0684814453125,1562.7101440429688))

# Field measurements in the same frame as the two retained Raduga parking meshes.
# The curb along Shakhterov already has a sidewalk and grass strip.
group='Paths'
hub=(-.8,119.25)
paths=[Polygon([(-3.15,69.4),(-1.35,69.4),(.175,72.7),(-4.675,72.7)]),path([(-2.25,72.7),(-2.25,75),hub,(-.5,221.3)],4.85),
       Polygon([(-33.9,82),(-32.1,82),(-30.55188,83.95859),(-34.23842,84.88022)]),path([(-32.4,84.4),(-30,94),(-29,159),(-28.5,221),(-29,236)],3.8),
       Polygon([(-30.9,235.6),(-27.1,235.6),(-28.284,239.953),(-30.084,239.953)]),
       path([(-32,119.25),(13.1,119.25)],4.1),
       path([(11.05,119.3),(11.05,79.7)],2.14),
       path([(-29,159.8),(-.6,159.8)],4.34),
       path([(-28.6,198.2),(16,198.2)],4.76),
       path([(-29,221.3),(92,221.3),(96,223.35)],4.3),Polygon([(95.5,221.50),(95.5,225.18),(98.0,224.25),(98.0,222.45)]),
       path([(15,188.3),(15,238.92)],4.3),
       path([(54,204),(54,221.3)],3.4),
       path([(94,188.3),(94,221.5)],3.5),
       path([(-29.9,79.5),(-10,119.25),(-21.8,159.8),(-12.2,198.2),(-29,235.6)],1.86),
       rect(12.85,188.3,95.75,210.7),Point(*hub).buffer(6.39,quad_segs=32)]
# Narrow symmetric bench pockets face the crossing walks.
benches=[(-18,119.25),(-6.9,119.25),(7.7,119.25),(-14.6,159.8),(-9.2,198.2),(-21,198.2)]
for x,y in benches:
    for side in (-1,1):
        paths.append(rect(x-1.94,y+side*2.7-.81,x+1.94,y+side*2.7+.81))
drive=union_all([path([(-22,73.75),(-17,75.2),(14.6,75.2),(16.4,77.8),(16.4,119.3)],6.4),
    rect(12.12,78.05,22.17,119.3),rect(11.02,72.05,22.17,90.88),
    rect(-21.9,67,22.17,75.2)]).buffer(1.7).buffer(-1.7)
drive=drive.difference(rect(-4.68,67,.18,78.42))
# exact 3.5m socket at old front-stage boundary u=-22, v=73.768.
drive=drive.intersection(rect(-22,65,22.17,121))
drive=drive.difference(rect(-22,65,-20.4,81)).union(Polygon([(-22,72.018),(-22,75.518),(-20.4,78.3),(-20.4,71.8)]))

walk=union_all(paths).difference(drive)
play=Polygon([(17.47,211.34),(42.96,212.14),(43.20,193.62),(17.83,193.13)])
circle=Point(*hub).buffer(3,quad_segs=32)
def walk_level(u,v):
    # exact plane transitions: retain original height across whole 1.8m sockets.
    distances=[999.]
    if u<-26 and v<87:distances.append(abs(v-82))
    if -7<u<4 and v<74:distances.append(abs(v-69.4))
    if -34<u<-25 and v>236.8:distances.append(abs(v-239.953))
    if 11<u<19 and v>235:distances.append(abs(v-238.92))
    if u>94 and 219<v<227:distances.append(abs(u-98.0))
    return .04+min(1.,min(distances)/2.4)*.054
# break triangulation at each independent exact ramp strip, no lengthy shallow gradient
# over large polygons from sparse tessellation.
_w=walk.difference(union_all([play,circle]))
_seams=[rect(-36,81.99,-26,84.4),rect(-7,69.39,4,71.8),rect(-34,237.55,-25,240),
        rect(11,236.52,19,239),rect(95.6,219,98.01,227)]
for _s in _seams:
    surface('Gravel',_w.intersection(_s),walk_level);_w=_w.difference(_s)
surface('Gravel',_w,.094)

surface('rubber',play,.094)
surface('bench',Polygon([(23.69,207.71),(29.7,208),(30.39,197.65),(23.84,197.32)]),.098,False)
surface('slate',drive,.075)
surface('sand',circle,.094)
# actual pale paved circle, individual rectangular pavers with fine joints and muted colors.
for j in range(-11,11):
    for i in range(-11,11):
        u=hub[0]+i*.29+(j%2)*.145;v=hub[1]+j*.29
        piece=rect(u+.008,v+.008,u+.282,v+.282).intersection(circle)
        if not piece.is_empty:surface(['pavingA','pavingB','pavingA','pavingC'][((i//3+j//2)%4)],piece,.097,False)

ground=union_all([rect(-31,79,12.4,235),rect(11.7,119.4,23.5,135.7),rect(10.4,182.5,95.8,232.7)])
kerb=walk.buffer(.145).difference(walk).intersection(ground).difference(drive)
grass=ground.difference(walk.buffer(.145)).difference(drive).difference(play.buffer(.145))
surface('curb',kerb,.102)
# Small actual concrete side faces rather than a painted curb.
for shape in ([kerb] if kerb.geom_type=='Polygon' else kerb.geoms):
    for ring0 in [shape.exterior,*shape.interiors]:
        for (u,v),(x,y) in zip(list(ring0.coords),list(ring0.coords)[1:]):
            if dist((u,v),(x,y))>.01:add('curb',[(u,v,.066),(x,y,.066),(x,y,.102),(u,v,.102)],[(0,1,2,3)])

group='Lawn'
surface('Turf',grass,.065)
group='Churchyard'
yard=rect(23.5,71,115,135.5)
green=union_all([rect(23.5,71,115,74.9),rect(23.5,74,26.6,86),rect(23.5,92.4,26.6,135.5),
    rect(30,102,34.4,115.9),rect(39.4,106,82.2,132.3),rect(87,106,112.6,132.3),
    rect(68,74.8,115,100.7),Polygon([(32,86.6),(35,80),(61.9,80),(62,96.2),(57,96.2),
    (57,103),(44.5,103),(34.5,99.7),(32,92)])]).intersection(yard)
green=green.difference(union_all([rect(29,87.57,37,91.29),rect(31.5,85.33,33.8,93.5),
    rect(45.4,95,47.87,102.0),rect(32,121.8,42,130.3),rect(37,95.6,44.7,99.7)]))
apron=yard.difference(green)
surface('Gravel',apron,.085)
surface('Gravel',rect(22.17,86,23.5,92.4),.085)
surface('snow',green.difference(green.buffer(-.15)),.135)
surface('Turf',green.buffer(-.15),.085)
for i in range(12):
    for j in range(2):
        box('concrete',63+j*1.52,107.2+i*2.09,.092,1.48,2.01,.04)
box('wood',101,86,2.15,11.8,21,4.3)
box('collision',101,86,2.15,11.8,21,4.3,part='Furniture_Collision')
skin('roof',[[(101+dx*w,86+dy*d,z) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for w,d,z in [(6.56,11.1,4.3),(.11,5.6,7.3)]])
for y in range(78,95,3):
    window(95.1,y,2.32,1.46,1.79,west=True)
# Garden structures and shopfront along the north boundary.
box('wood',30.1,132.9,1.37,10.96,4.26,2.74)
box('collision',30.1,132.9,1.37,10.96,4.26,2.74,part='Furniture_Collision')
box('groove',30.1,132.9,2.8,11.43,4.64,.18)
box('iron',31.4,130.74,1.2,1.75,.11,2.4)
box('wood',26.5,76.8,1.36,2.76,2.74,2.72)
gable(24.93,28.07,76.8,3.2,2.78,.78,'Burgundy')
for x in [39.34,41.92]:
    for y in [114.1,117.36]:
        box('oak',x,y,1.13,.14,.14,2.26)
gable(38.91,42.33,115.72,4.15,2.3,.99,'bench')
box('wood',41.93,115.7,.6,.18,3.3,1.2)
box('wood',40.02,97.92,.47,1.03,1.03,.86)
lathe('roof',40.02,97.92,[(.9,.86),(1.54,.18)],8)
onion(40.02,97.92,1.51,.19)
# Painted tubular arch and hanging planters visible in the September photos.
for x in [52,54.1]:
    chain('roof',[(x,117+2.35*cos(i*pi/20),.12+2.15*sin(i*pi/20)) for i in range(21)],.047)
    for i in range(3,18,2):
        v=117+2.35*cos(i*pi/20)
        h=.12+2.15*sin(i*pi/20)
        lathe('clay',x,v,[(h,.11),(h+.23,.23)],10)
        lathe('foliage',x,v,[(h+.21,.21),(h+.39,.08)],9)
        for k in range(5):
            lathe('pink',x+.14*cos(k*1.26),v+.14*sin(k*1.26),[(h+.27,.04),(h+.345,.05)],6)
flowerbeds=[(53,110,6.6,2.2),(69,128,8,2.15),(57,128,3.1,1.8)]
for x,y,w,d in flowerbeds:
    surface('soil',rect(x-w,y-d,x+w,y+d).buffer(.48),.094)
    for i in range(170):
        u,v,h=x+rnd(-w,w),y+rnd(-d,d),rnd(.18,.49)
        lathe('foliage',u,v,[(.09,.052),(h,.14),(h+.08,.047)],5)
        lathe(rng.choice(['bud','red','pink','snow']),u,v,[(h+.04,.07),(h+.13,.088)],7)

group='Fence'
def fence(x,y,X,Y,solid=False,decorative=False):
    length=dist((x,y),(X,Y))
    steps=ceil(length/2.5)
    for i in range(steps+1):
        u,v=x+(X-x)*i/steps,y+(Y-y)*i/steps
        box('iron',u,v,1.08,.104,.104,2.16)
    if solid:
        box('constructionFence',(x+X)/2,(y+Y)/2,1.13,abs(X-x)+.068,abs(Y-y)+.068,2.21)
        for i in range(12):
            rod('tin',(x,y,.17+.18*i),(X,Y,.17+.18*i),.024,6)
    # only solid simplified fence collision, openings remain free
    if abs(X-x)<.01 or abs(Y-y)<.01:
        box('collision',(x+X)/2,(y+Y)/2,1.08,abs(X-x)+.075,abs(Y-y)+.075,2.16,part='Fence_Collision')
    else:
        # Oriented narrow solid, outward winding (top +Z), not an axis-aligned
        # over-wide bounding rectangle. Keeps the adjacent parking approach free.
        dx,dy=(X-x)/length,(Y-y)/length
        nx,ny=-dy*.0375,dx*.0375
        P=[(x+nx,y+ny),(x-nx,y-ny),(X-nx,Y-ny),(X+nx,Y+ny)]
        add('collision',[(a,b,h) for h in (0,2.16) for a,b in P],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],part='Fence_Collision')
    if not solid:
        for h in [.32,1.72,1.94]:
            rod('iron',(x,y,h),(X,Y,h),.034)
        per=8 if decorative else 12
        for i in range(steps*per):
            u,v=x+(X-x)*i/(steps*per),y+(Y-y)*i/(steps*per)
            rod('iron',(u,v,.32),(u,v,2.04),.019,5)
        if decorative:
            # The dated Aug 2026 view shows circular motifs and diagonal lattice
            # behind the monument, in the old church west perimeter.
            dx,dy=(X-x)/length,(Y-y)/length
            w=length/steps
            for i in range(steps):
                u=x+(X-x)*(i+.5)/steps;v=y+(Y-y)*(i+.5)/steps
                def F(t,z):return (u+dx*t,v+dy*t,z)
                r=.30
                chain('iron',[F(r*cos(j*tau/24),1.26+r*sin(j*tau/24)) for j in range(25)],.020,8)
                for t in(-1,1):
                    chain('iron',[F(-w*.45,.67 if t==1 else 1.65),F(0,1.18),F(w*.45,1.65 if t==1 else .67)],.018,6)
# The existing native Raduga rear stage already contains the real u28.6–69.8
# decorative fence in two spans. Preserve its posts, curb and 3.3 m gate gap.
# Only connect both endpoints outside those spans; no new collider across the old gate.
fence(23.5,71,28.6,69.407815234375)
fence(69.8,71.3,115,71)
fence(23.5,71,23.5,86.83)
fence(23.5,91.73,23.5,135.5,decorative=True)
# 2026 actual black two-leaf main gate with diamond lattice/gilded rosettes.
gate0,gate1=86.83,90.23
for a,b in [(gate0,(gate0+gate1)/2),((gate0+gate1)/2,gate1)]:
    for y in(a,b):rod('iron',(23.5,y,.10),(23.5,y,2.16),.042,8)
    for z in(.23,1.88,2.04):rod('iron',(23.5,a,z),(23.5,b,z),.032,8)
    # Fine black diamond infill on the two photographed western gate leaves,
    # clipped to the inner edges. Decorative bars only: do not touch the actual
    # pedestrian aperture or the separate original full-height gate collision.
    lo,hi=a+.024,b-.024
    z0,z1=.25,2.025
    grid=.205; slope=1.43
    for direction in (-1,1):
        ss=slope*direction
        def at(y,base): return base+ss*(y-lo)
        for i in range(-20,25):
            base=z0+i*grid*slope
            y0,y1=sorted((lo+(z0-base)/ss,lo+(z1-base)/ss))
            A,B=max(lo,y0),min(hi,y1)
            if B-A>.018:rod('iron',(23.5,A,at(A,base)),(23.5,B,at(B,base)),.0105,5)
    for j in range(7):
        y=a+(b-a)*j/6
        rod('iron',(23.5,y,2.015),(23.5,y,2.14),.020,7)
    rod('gold',(23.46,(a+b)/2,.95),(23.5,(a+b)/2,.95),.038,10)
box('collision',23.5,(gate0+gate1)/2,1.02,.08,gate1-gate0,2.04,part='Fence_Collision')
# gate pedestrian opening remains clear as a light independent leaf parallel to walkway
rod('iron',(23.5,gate1,.10),(23.5,gate1,2.18),.052,8)

fence(115,71,115,135.5)
fence(12.45,135.6,12.45,182.4,True)
fence(12.45,182.4,98,182.4,True)
fence(12.45,135.6,98,135.6,True)
fence(98,135.6,98,155,True)
fence(98,163,98,182.4,True)


# Takeover modules: verified furniture & current park + dense three-dimensional botanical work.
for filename in ('botanical_geometry.py','park_details.py','memorial_upgrade.py','current_site.py'):
    exec(compile((Path(__file__).parent/filename).read_text(),filename,'exec'),globals())
export('FriendshipPark')
art=root/'Art/Blender';art.mkdir(parents=True,exist_ok=True)
for o in bpy.context.scene.objects:
    if '_Collision' in o.name or '_VegLow_' in o.name:o.hide_render=True;o.hide_set(True)
bpy.context.scene['Reference']='2022 aerial vs Yandex 2025, dated park cards and regional catalogue; current incomplete temple, removed skate course.'
bpy.context.scene['Frame']='Reference mall origin 765.5341,1468.4088; local u/v oriented -27.96887°; no arbitrary relocation.'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(art/'FriendshipPark.blend'),compress=True)
(root/'work/outputs').mkdir(parents=True,exist_ok=True)
(root/'work/outputs/FriendshipPark-report.json').write_text(json.dumps({'export':export_report,'treePlacements':tree_report},indent=2))
