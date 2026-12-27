"""Second-pass Sever facade/site, from TRC_Sever_Refined.blend.
blender -b Art/Blender/TRC_Sever_Refined.blend --python Tools/City/detail_sever.py -- <blend> <fbx> <palette> <glass.png> [preview-prefix]
Local XY coordinates are metres from the KMC1 footprint, front = -Y.
"""
import bpy, bmesh, math, sys, random, json
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
blend,fbx,palette,texture,*preview=map(Path,sys.argv[sys.argv.index('--')+1:])
rng=random.Random(1027)
scene=bpy.context.scene
groups={c.name[:2]:c for c in bpy.data.collections if c.name[:2] in {f'{i:02}' for i in range(1,9)}}
assert len(groups)==8
def mat(n,c,rough=.5,metal=0):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m
def old(i):return bpy.data.materials[f'Sever_{i:02}']
steel=mat('Sever_Sculpture',(.54,.62,.68),.26,.66)
white=mat('Sever_LetterWhite',(.96,.97,.98),.32,.08)
blue=mat('Sever_LetterBlue',(.025,.16,.51),.32,.12)
red=mat('Sever_LogoRed',(.76,.035,.045),.42)
green=mat('Sever_LogoGreen',(.045,.38,.16),.45)
orange=mat('Sever_LogoOrange',(.93,.31,.025),.42)
black=mat('Sever_LetterDark',(.028,.036,.045),.5)
asphalt=mat('Sever_ParkingAsphalt',(.36,.37,.39),.93)
road=mat('Sever_CirculationAsphalt',(.32,.33,.365),.93)
paving=mat('Sever_Paving',(.44,.45,.43),.85)
mark=mat('Sever_RoadPaint',(.9,.89,.82),.75)
grass=mat('Sever_Lawn',(.12,.25,.07),.97)
curb=mat('Sever_Curb',(.54,.55,.53),.85)
glass=mat('Sever_ReflectiveGlass',(1,1,1),.115,.35)
# Original, procedural reflected skyline: blue sky, wispy clouds, distant residential silhouettes.
w,h=512,256
u,v=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
cl=np.clip((np.sin(u*19+v*13)+np.sin(u*36-v*23)+np.sin(u*78+v*42)-.7)*.23,0,.65)*np.exp(-((v-.7)/.2)**2)
sky=np.stack([.15+.34*v+cl*.33,.28+.44*v+cl*.30,.39+.47*v+cl*.26],axis=-1)
for j in range(13):
    x0=j/13; x1=x0+rng.uniform(.042,.073); top=rng.uniform(.24,.51)
    mask=(u>=x0)&(u<x1)&(v<top)
    sky[mask]=np.array([.18,.27,.32])*rng.uniform(.68,1.3)
    windows=mask & ((u-x0)*180%1<.32)&(v*34%1<.36)&(v>.055)&(v<top-.018)
    sky[windows]=(.45,.55,.59)
sky*= (.86+.14*np.clip(v*2,0,1))[...,None]
pixels=np.concatenate([np.clip(sky,0,1),np.ones((h,w,1))],axis=2).astype('float32')
im=bpy.data.images.new('Sever | reflected neighbourhood',width=w,height=h,alpha=True)
im.pixels.foreach_set(pixels.ravel());im.filepath_raw=str(texture);im.file_format='PNG';im.save();im.pack()
p=glass.node_tree.nodes.get('Principled BSDF');tn=glass.node_tree.nodes.new('ShaderNodeTexImage');tn.image=im
glass.node_tree.links.new(tn.outputs['Color'],p.inputs['Base Color'])
def move(o,g):
    for c in list(o.users_collection):c.objects.unlink(o)
    groups[g].objects.link(o);return o
def box(n,loc,dim,m,g='02'):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return move(o,g)
def rod(n,a,b,r,m,g='07',sides=12):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides,radius=r,depth=d.length,location=(a+b)*.5)
    o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(m);return move(o,g)
def slab(n,pts,z,m,g='04'):
    mesh=bpy.data.meshes.new(n);mesh.from_pydata([(x,y,z) for x,y in pts],[],[tuple(range(len(pts)))]);mesh.update()
    # Surface normal up; site colliders are also generated for these surfaces.
    if mesh.polygons[0].normal.z<0: mesh.flip_normals()
    o=bpy.data.objects.new(n,mesh);groups[g].objects.link(o);mesh.materials.append(m);return o
def rectangle(n,x0,x1,y0,y1,z,m,g='04'):
    return slab(n,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z,m,g)
def strip(n,pts,width,z,m,g='04'):
    vs=[]
    for i,pt in enumerate(pts):
        d=Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(0,i-1)])
        d.normalize();normal=Vector((-d.y,d.x))*width/2
        a,b=Vector(pt)+normal,Vector(pt)-normal;vs.extend([(a.x,a.y,z),(b.x,b.y,z)])
    mesh=bpy.data.meshes.new(n);mesh.from_pydata(vs,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pts)-1)]);mesh.update()
    o=bpy.data.objects.new(n,mesh);groups[g].objects.link(o);mesh.materials.append(m);return o
def line(a,b,width=.10,z=.145,m=mark,g='06'):
    return strip('Разметка / шов', [a,b],width,z,m,g)
def lettering(n,word,x,y,z,width,height,m,back=False,g='02'):
    cu=bpy.data.curves.new(n,'FONT');cu.body=word;cu.font=font;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=1;cu.extrude=.025;cu.bevel_depth=.006;cu.resolution_u=5
    o=bpy.data.objects.new(n,cu);groups[g].objects.link(o);o.rotation_euler=(math.pi/2,0,math.pi if back else 0);o.location=(x,y,z);cu.materials.append(m)
    bpy.context.view_layer.update();s=min(width/max(o.dimensions.x,.001),height/max(o.dimensions.z,.001));o.scale=(s,s,s)
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');return bpy.context.object
font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
# Replace placeholder stripes, retain original architectural form.
for key in ('01','02','03'):
    for o in list(groups[key].objects):
        if o.name.startswith(('Панель каталога','Строка каталога','Подстрока каталога','Строка вставки','Рекламная вставка','Рамка рекламной панели','Открытая кровельная вывеска','Малая строка кровельной вывески','Стойка кровельной вывески','Поперечина кровельной вывески','Графическая полоса фасадной вывески','Красная вывеска Магнит','Вывеска фермерского рынка')):
            bpy.data.objects.remove(o,do_unlink=True);continue
        if o.type!='MESH':continue
        o.data=o.data.copy();o.data.transform(o.matrix_world);o.parent=None;o.matrix_world=Matrix.Identity(4)
        for vert in o.data.vertices:
            vert.co.x=vert.co.x*(71.7/70.68)+1.85;vert.co.y=vert.co.y*(47.5/46.12)-3.45
        o.data.update()
        for i,m in enumerate(o.data.materials):
            if m and m.name in ('Sever_19','Sever_23','Sever_33'):o.data.materials[i]=glass
        if glass in list(o.data.materials):
            uv=o.data.uv_layers.active or o.data.uv_layers.new(name='Glazing')
            for poly in o.data.polygons:
                for li in poly.loop_indices:
                    co=o.data.vertices[o.data.loops[li].vertex_index].co
                    uv.data[li].uv=((co.x if abs(poly.normal.y)>.6 else co.y)/13,co.z/8)
# Exact rear footprint projection, with flat metal roof.
box('Задний выступ контура OSM',(-21.35,25.9,3.8),(14.9,12.0,7.6),old(39),'01')
box('Кровля заднего выступа',(-21.35,25.9,7.7),(15.1,12.2,.25),old(27),'01')
for x in [-27,-24,-21,-18,-15]:box('Шов заднего выступа',(x,31.98,3.8),(.065,.04,7.4),steel,'01')
# Legible raised signage with actual letters; directory tenant set is illustrative where unreadable.
for x in (8,18):
    rod('Стойка кровельной вывески',(x,-3.45,17.8),(x,-3.45,21.6),.07,steel,'03')
box('Белый щит СЕВЕР',(13,-3.47,20.05),(11.3,.24,2.95),white,'03')
box('Синяя рамка вывески',(13,-3.63,20.05),(11.05,.05,2.7),blue,'03')
box('Лицевая панель вывески',(13,-3.69,20.05),(10.77,.06,2.46),white,'03')
lettering('Объёмная надпись СЕВЕР','СЕВЕР',13,-3.78,19.77,9.7,1.34,blue,g='03')
lettering('Малая надпись','ТОРГОВЫЙ ЦЕНТР',13,-3.79,20.98,8.7,.40,blue,g='03')
# Directory stands forward of the lower canopy.
labels=[('МАГНИТ',red),('АПТЕКА',green),('ОДЕЖДА',blue),('ОБУВЬ',black),('КОСМЕТИКА',red),('DNS',orange),('САЛОН СВЯЗИ',blue),('СПОРТ',green),('КАФЕ',orange),('УСЛУГИ',black)]
for i,(label,col) in enumerate(labels):
    x=.0+(i%5)*2.87;z=7.02+(i//5)*1.13
    box('Объёмная кассета каталога',(x,-28.18,z),(2.72,.19,1.02),steel)
    box('Фон каталога',(x,-28.30,z),(2.58,.04,.89),white)
    logo_x=x-1.0;box('Цветной знак',(logo_x,-28.35,z),(.41,.06,.47),col)
    lettering('Символ марки',label[0],logo_x,-28.41,z,.30,.34,white)
    lettering('Название арендатора '+label,label,x+.20,-28.41,z,1.84,.50,col)
# Large storefront signs: the original model identifies Magnet and farmers' market.
box('Красный фриз Магнит',(22.8,-30.58,7.13),(7.7,.18,1.0),red)
lettering('Магнит — объёмные буквы','МАГНИТ',22.8,-30.72,7.13,7.1,.71,white)
box('Фриз рынка',(29.55,-28.06,8.49),(10.05,.19,1.19),white)
lettering('Фермерский рынок','ФЕРМЕРСКИЙ РЫНОК',29.55,-28.20,8.49,9.5,.80,green)
for x,word,col in [(-29.0,'АПТЕКА',green),(-18.9,'ОДЕЖДА',blue)]:
    box('Световой короб',(x,-28.12,6.65),(5.2,.2,.79),col)
    lettering('Буквы витринной вывески',word,x,-28.27,6.65,4.7,.55,white)
# Add full-height glass end bays and mullions, above the solid shell surface.
def pane(n,x,y,z,w,h,g='02'):
    o=box(n,(x,y,z),(w,.07,h),glass,g)
    uv=o.data.uv_layers.active
    for p in o.data.polygons:
        for i in p.loop_indices:
            co=o.data.vertices[o.data.loops[i].vertex_index].co
            uv.data[i].uv=((x+co.x)/13,(z+co.z)/8)
    return o
for x0,x1 in [(-33,-23),(-20,-8),(20,37)]:
    for x in np.arange(x0+.9,x1-.3,1.8):
        pane('Отражающий стеклопакет',float(x),-27.60,9.22,1.70,2.03)
        box('Вертикальный алюминиевый импост',(float(x)-.88,-27.68,9.22),(.08,.14,2.20),steel)
    for z in (8.12,9.2,10.32):box('Горизонтальный алюминиевый ригель',((x0+x1)/2,-27.68,z),(x1-x0,.13,.075),steel)
# Rear doors and silver cassette joints; the rear is accessible from the car park.
for x in (4,28):
    box('Обрамление заднего входа',(x,20.71,1.9),(4.1,.20,3.8),steel,'01')
    o=box('Стеклянный задний вход',(x,20.84,1.86),(3.85,.08,3.5),glass,'01')
    for p in o.data.polygons:
        for i in p.loop_indices:
            co=o.data.vertices[o.data.loops[i].vertex_index].co
            o.data.uv_layers.active.data[i].uv=((co.x+x)/8,(co.z+1.86)/4)
    for dx in (-.95,0,.95):box('Импост заднего входа',(x+dx,20.92,1.86),(.09,.09,3.5),steel,'01')
    box('Козырёк заднего входа',(x,21.32,3.9),(4.6,1.3,.22),old(26),'01')
    box('Короб заднего входа',(x,20.93,4.35),(3.6,.12,.66),blue,'01')
    lettering('Задний вход','ВХОД',x,21.02,4.35,3.1,.46,white,back=True,g='01')
for y in range(-25,20,4):
    for x in (-34.06,37.76):
        box('Вертикальный шов боковых кассет',(x,y,5.8),(.045,.065,10.5),steel,'01')
# Street View close-up: freestanding upright, pointed oval steel frames.
# A narrow base and rounded tip widen around a circular aperture; the rails
# are flat metal sections, not a ladder or a diagonal roof brace.
def sculpture_band(name, points, width, depth, closed=False):
    points=[Vector(p) for p in points]
    verts=[];faces=[]
    for i,p in enumerate(points):
        before=points[(i-1)%len(points)] if closed or i else points[0]
        after=points[(i+1)%len(points)] if closed or i+1<len(points) else points[-1]
        tangent=(after-before).normalized()
        normal=Vector((tangent.z,0,-tangent.x))*width/2
        for sign in (-1,1):
            for d in (-1,1):
                verts.append(tuple(p+sign*normal+Vector((0,d*depth/2,0))))
    for i in range(len(points) if closed else len(points)-1):
        a=i*4;b=((i+1)%len(points))*4
        for j,k in ((0,1),(1,3),(3,2),(2,0)):
            faces.append((a+j,a+k,b+k,b+j))
    if not closed:faces.extend([(0,2,3,1),tuple((len(points)-1)*4+j for j in (0,1,3,2))])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);groups['07'].objects.link(obj);mesh.materials.append(steel)
    return obj
profile=[(0,.12),(.12,.22),(.27,.40),(.43,.64),(.55,.72),(.66,.62),(.81,.37),(.94,.15),(1,.025)]
def sculpt_width(t):
    for i in range(len(profile)-1):
        if t<=profile[i+1][0]:
            a,w=profile[i];b,v=profile[i+1];dt=b-a;f=(t-a)/dt
            left=profile[max(0,i-1)];right=profile[min(len(profile)-1,i+2)]
            m0=(v-left[1])/(b-left[0]);m1=(right[1]-w)/(right[0]-a)
            return max(.025,(2*f**3-3*f*f+1)*w+(f**3-2*f*f+f)*dt*m0+(-2*f**3+3*f*f)*v+(f**3-f*f)*dt*m1)
    return profile[-1][1]
for x in (-30,-23,25,32):
    y=-32.10;base=.22;height=6.45
    # Straight vertical central axis, both sides taper to the same axis.
    for sign in (-1,1):
        points=[(x+sign*sculpt_width(t),y,base+height*t) for t in [i/48 for i in range(49)]]
        sculpture_band('Вертикальная изогнутая стойка',points,.145,.20)
    box('Анкерная плита опоры',(x,y,.22),(.60,.54,.15),old(24),'07')
    ring_z=base+height*.56;radius=.63
    ring=[(x+radius*math.cos(t),y,ring_z+radius*math.sin(t)) for t in [i*math.tau/48 for i in range(48)]]
    sculpture_band('Круглое кольцо опоры',ring,.135,.18,closed=True)
    for t in (.37,.74):
        w=sculpt_width(t)
        sculpture_band('Поперечная связь опоры',[(x-w,y,base+height*t),(x+w,y,base+height*t)],.105,.18)
# Site rebuilt from local OSM centre lines, not rectangular generic pad.
for g in ('04','05','06','07'):
    for o in list(groups[g].objects):
        if g=='07' and o.name.startswith(('Вертикальная изогнутая','Анкерная','Круглое кольцо','Поперечная')):continue
        bpy.data.objects.remove(o,do_unlink=True)
# Driveable circulation: west and rear OSM route, front OSM route, east link before Rio.
strip('Западный и задний проезд OSM',[(-41.8,-63),(-41.8,-43.5),(-41.5,-4.8),(-41.1,34),(-38.9,38.7),(-36.6,43.4),(-32.3,46.7),(-27.9,50),(0,51.1),(26.7,52.2),(43,52.6)],6.0,.106,road)
strip('Передний проезд OSM',[(-41.8,-43.5),(-15,-43.8),(11.7,-44.2),(38.5,-44.5),(46.6,-46.2),(48,-46.4)],6.0,.111,road)
strip('Боковой проезд к Рио',[(43,-45.5),(43,-20),(43,2),(43,30),(43,52.6)],5.5,.114,road)
rectangle('Основание передней парковки',-39.2,40.5,-57,-33,.101,asphalt)
rectangle('Основание задней парковки',-13.6,40.5,22,48.4,.101,asphalt)
rectangle('Передняя парковка у фасада',-38.5,40,-41,-33,.108,asphalt)
rectangle('Передняя парковка внешний ряд',-38.5,40,-57,-46.9,.108,asphalt)
rectangle('Задняя парковка внешняя половина',-34,40,36,48.4,.108,asphalt)
rectangle('Задняя парковка внутренний ряд',-13.6,40,22,36,.108,asphalt)
rectangle('Западный карман задней парковки',-37.6,-29.2,22,36,.108,asphalt)
rectangle('Внешняя часть западного кармана',-37.6,-34,36,42,.108,asphalt)
rectangle('Площадка перед входами',-37.3,40,-33,-27.15,.16,paving,'05')
rectangle('Задний тротуар',-13.5,39.8,20.5,22,.16,paving,'05')
rectangle('Тротуар у выступа',-29,-13.6,32,34,.16,paving,'05')
# Pedestrian paths and curbs kept outside carriageways.
for a,b in [((-37.3,-33),(40,-33)),((-13.5,22),(39.8,22)),((-29,34),(-13.6,34)),((-38.5,-57),(40,-57))]:
    line(a,b,.19,.18,curb,'07')
for x in np.arange(-36,39,2.65):
    if -3<x<3:continue
    for y0,y1 in [(-40.7,-34),(-56.6,-50.5),(41.7,48)]:
        line((float(x),y0),(float(x),y1))
    if x>-12:line((float(x),22.5),(float(x),28.6))
for a,b in [((-36,-34),(39,-34)),((-36,-56.6),(39,-56.6)),((-34,48),(39,48)),((-12,22.5),(39,22.5))]:line(a,b)
for y in np.arange(-55,-33,.85):rectangle('Пешеходный переход',-1.4,1.4,float(y),float(y)+.36,.148,mark,'06')
for y in np.arange(22.5,48,.85):rectangle('Задний переход',-1.4,1.4,float(y),float(y)+.36,.148,mark,'06')
# Parking lights, parking signs, landscape strips outside the drive.
for x,y in [(-30,-58),(0,-58),(30,-58),(-31,46),(12,46),(35,46)]:
    rod('Опора освещения',(x,y,.11),(x,y,6.3),.105,steel)
    for dx in (-.9,.9):
        rod('Кронштейн фонаря',(x,y,6.15),(x+dx,y,6.45),.045,steel)
        box('Светильник парковки',(x+dx,y,6.42),(.55,.28,.13),old(8),'07')
for x,y in [(-36,-33.5),(38,-33.5),(-12,34.4),(38,35)]:
    rod('Стойка знака парковки',(x,y,.12),(x,y,2.7),.045,steel)
    box('Знак парковки',(x,y,2.45),(.65,.06,.65),blue,'07')
    lettering('P','P',x,y-.05,2.45,.4,.48,white,g='07')
for x0,x1 in [(-38,-5),(5,40)]:rectangle('Газон вдоль проспекта',x0,x1,-61.5,-57.2,.11,grass,'07')
# Relocate the original cars to actual parking slots; duplicate some for the rear.
cars=list(groups['08'].objects)
def carpos(o,x,y):
    bpy.context.view_layer.update()
    # meshes are world-baked; translate their current centre to target without rotating.
    verts=[o.matrix_world@v.co for v in o.data.vertices];cx=(min(v.x for v in verts)+max(v.x for v in verts))/2;cy=(min(v.y for v in verts)+max(v.y for v in verts))/2
    o.location.x+=x-cx;o.location.y+=y-cy;bpy.context.view_layer.update()
for i,o in enumerate(cars):
    carpos(o,[-34.675,-29.375,-21.425,-13.475,-5.525,5.075,13.025,20.975,28.925,36.875][i%10],-53.5)
    q=o.copy();q.data=o.data.copy();groups['08'].objects.link(q);carpos(q,[-29.375,-24.075,-16.125,-8.175,5.075,10.375,18.325,23.625,31.575,36.875][i%10],45)
# Palette and editable source. Text is already baked to meshes.
entries=[]
used=sorted({m for c in groups.values() for o in c.objects if o.type=='MESH' for m in o.data.materials if m},key=lambda m:m.name)
for m in used:
    p=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
    entries.append(dict(name=m.name,color=list(m.diffuse_color),rough=float(p.inputs['Roughness'].default_value) if p else .55,metal=float(p.inputs['Metallic'].default_value) if p else 0,texture=m==glass))
palette.write_text(json.dumps(entries,indent=2))
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
batch=[]
for key,c in groups.items():
    objs=[o for o in c.objects if o.type=='MESH']
    if not objs:continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join();o=bpy.context.object;o.name='Sever_'+key
    # Stable FBX origin: joining onto the first tube otherwise changes the whole
    # group's pivot/rotation when that tube is edited, distorting existing instances.
    o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
    if key=='02':
        # The facade lettering includes concave faces. Export explicit triangles
        # rather than letting Unity discard self-intersecting polygon loops.
        mod=o.modifiers.new('FBX triangulation','TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=mod.name)
    batch.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in batch:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
print('SEVER_V2_EXPORT',len(batch),sum(len(o.data.polygons) for o in batch),len(used),flush=True)
if preview:
    # Render facade and rear separately for visual inspection; render-only lighting/ground.
    bpy.ops.mesh.primitive_plane_add(size=450,location=(0,0,-.015));bpy.context.object.data.materials.append(mat('Preview_ground',(.19,.24,.14),1))
    scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.76,.9,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.55
    bpy.ops.object.light_add(type='SUN',location=(10,-40,40));sun=bpy.context.object;sun.rotation_euler=(math.radians(27),math.radians(-28),math.radians(-28));sun.data.energy=2.3
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=10;scene.render.resolution_x=1200;scene.render.resolution_y=740;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
    for label,loc,target,scale in [('front',(42,-103,29),(2,-24,8),88),('site',(102,118,145),(0,-3,3),156)]:
        cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
        scene.render.filepath=str(preview[0])+'_'+label+'.png';bpy.ops.render.render(write_still=True)
