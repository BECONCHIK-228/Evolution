"""Blender -b -t 6 -P Tools/City/shakhterov95.py -- [preview]
Local coordinates x along avenue to NE, d toward avenue, z up, in metres.
"""
import bpy, math, sys, random, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from math import sin, cos, pi

root=Path(__file__).resolve().parents[2]
out=root/'outputs'/('Shakhterov95' if __name__=='__main__' else getattr(sys, 'city_export_name', 'Shakhterov97'))
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
random.seed(95)
rng=np.random.default_rng(95)
mats={}
sizes={}
palette=[]
def material(key,hexcolor,rough=.65,metal=0,tile=None):
    m=bpy.data.materials.new('S95_'+key)
    rgb=[v/255 for v in bytes.fromhex(hexcolor)]
    m.diffuse_color=(*(v**2.2 for v in rgb),1)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    mats[key]=m
    palette.append([m.name,rgb,rough,metal,bool(tile)])
    if not tile:return
    # Mortar courses, aggregate and staggered joints in real-world UV units.
    w,h,nx,ny=tile
    sizes[key]=(w,h)
    y,x=np.mgrid[:1024,:1024]
    v=y*ny/1024
    u=x*nx/1024+(v.astype(int)%2)*.5
    noise=rng.normal(0,.034,x.shape)
    shade=rng.uniform(.91,1.08,(ny,nx))[v.astype(int),u.astype(int)%nx]
    color=(shade+noise)[:,:,None]*rgb
    if key=='Glass':
        # Stylised reflected skyline and curtains. Repeat over several panes.
        a=x/1024
        b=y/1024
        sky=.5+b*.6+.08*np.sin(17*a+6*b)
        wall=b<(.39+.11*np.floor(2.2*np.sin(15*a))+a*.15)
        panes=((a*32)%1<.52)&((b*12)%1<.6)
        color=(sky+noise*.22)[:,:,None]*rgb
        color[wall]=((.62-.117*panes+noise*.3)[wall,None])*[.72,.79,.84]
    elif nx>1:
        seam=(u%1<.009*nx/w)|(v%1<.009*ny/h)
        color[seam]=((noise[seam]+1)[:,None])*([.66,.59,.51] if key=='Brick' else [.36,.35,.34])
    img=bpy.data.images.new(m.name,1024,1024)
    rgba=np.ones((1024,1024,4),np.float32)
    rgba[:,:,:3]=np.clip(color,0,1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw=str(out/(m.name+'.png'))
    img.file_format='PNG'
    img.save()
    img.pack()
    tex=m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    m.node_tree.links.new(tex.outputs[0],p.inputs[0])

material('Brick','b76648',tile=(2.08,1.2,8,16))
material('Stone','c0c2c0',tile=(2.4,.8,4,4))
material('Paving','a39b89',tile=(2.4,1.6,10,12))
material('Granite','403a3c',.4,tile=(2.4,1.2,4,3))
material('Glass','8baabe',.21,.26,(9,8,1,1))
for k,c in dict(Ivory='ede9df',Clay='cb895d',Gold='ceb489',Champagne='dbccaa',
    Frame='d4d7d4',White='fffdfa',Shadow='373639',Bronze='482c29',Black='181d25',
    Slate='495865',Pale='aec7cb',Teal='688691',Smoke='63727b',Roof='757574',
    Red='df102b',Wine='990f24',Blue='1447af',Navy='14366b',Green='167968',
    Pink='be1686',Yellow='ffe391',Stripe='ae7461',Steel='929a9e').items():
    material(k,c,.24 if k in ['Pale','Smoke','Teal','Slate'] else .52,.32 if k in ['Gold','Steel','Champagne'] else 0)

groups={}
group='Shell'
def poly(points,key):
    verts,faces,colors=groups.setdefault(group,([],[],[]))
    faces.append(tuple(range(len(verts),len(verts)+len(points))))
    verts.extend((x,-d,z) for x,d,z in points)
    colors.append(key)

def box(x,d,z,w,t,h,k,angle=0):
    a,b=cos(angle),sin(angle)
    pts=[(x+i*w*a/2-j*t*b/2,d+i*w*b/2+j*t*a/2,z+l*h/2)
         for l in (-1,1) for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]]
    for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        poly([pts[i] for i in face],k)

def disk(x,d,z,r,k,angle=0):
    poly([(x+cos(angle)*r*cos(i*pi/24),d+sin(angle)*r*cos(i*pi/24),z+r*sin(i*pi/24)) for i in range(48)],k)

fonts={}
def text(s,x,d,z,w,h,k,font='Arial Bold',angle=0):
    if font not in fonts:fonts[font]=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/'+font+'.ttf')
    cu=bpy.data.curves.new(s,'FONT')
    cu.body=s
    cu.font=fonts[font]
    cu.align_x='CENTER'
    cu.align_y='CENTER'
    cu.resolution_u=5
    cu.extrude=.016
    cu.bevel_depth=0
    cu.bevel_resolution=1
    obj=bpy.data.objects.new(s,cu)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    low,high=map(Vector,(obj.bound_box[0],obj.bound_box[6]))
    mid=(low+high)/2
    obj.scale=(w/(high.x-low.x),h/(high.y-low.y),1)
    obj.rotation_euler=(pi/2,0,-angle)
    obj.location=(x-mid.x*obj.scale.x*cos(angle),-d+mid.x*obj.scale.x*sin(angle),z-mid.y*obj.scale.y)
    cu.materials.append(mats[k])

def plane(x,d,angle):
    def part(u,y,z,w,t,h,k):
        box(x+u*cos(angle)-y*sin(angle),d+u*sin(angle)+y*cos(angle),z,w,t,h,k,angle)
    return part

def windows(x,d,angle=0,clad='Brick'):
    p=plane(x,d,angle)
    p(0,.035,17.92,3.38,.074,26.35,clad)
    for i in range(9):
        z=6.38+i*2.9
        p(0,.094,z,1.51,.08,1.59,'Shadow')
        p(0,.145,z,1.39,.06,1.5,'Frame')
        for j in [-1,1]:p(.329*j,.182,z,.61,.033,1.38,random.choice(['Smoke','Slate','Glass','Pale']))
        p(0,.22,z-.77,1.59,.32,.06,'Frame')
        if random.random()<.19:
            p(.68,.33,z-1.11,.76,.44,.49,'Frame')
            for j in range(6):p(.55,.565,z-1.27+j*.063,.42,.02,.025,'Smoke')

def bay(x,d,w,angle=0,roundel=False,double=True):
    p=plane(x,d,angle)
    p(0,.26,18.3,w+.28,.62,27.1,'Ivory')
    # Curtain wall with continuous vertical mullions, varied panes and projecting folds.
    count=12 if double else 6
    step=w/count
    for i in range(9):
        z=6.28+i*2.9
        for j in range(count):
            u=(j-(count-1)/2)*step
            k=random.choice(['Glass','Glass','Slate','Smoke','Pale','Teal'])
            p(u,.61,z,step,.1,2.86,k)
            p(u,.68,z-.98,step,.05,.84,random.choice(['Pale','Steel','Teal','Glass']))
            p(u,.735,z-.53,step,.085,.055,'Frame')
        p(0,.72,z+1.415,w,.21,.115,'Frame')
    for j in range(count+1):
        p((j-count/2)*step,.73,17.88,.085,.18,26.12,'Frame')
    for u in ([-w*.25,w*.25] if double else [0]):
        half=step*1.14
        reach=.76
        for side in (-1,1):
            a=angle-side*math.atan2(reach,half)
            cx=x+(u+side*half/2)*cos(angle)-(reach/2+.83)*sin(angle)
            cd=d+(u+side*half/2)*sin(angle)+(reach/2+.83)*cos(angle)
            q=plane(cx,cd,a)
            for i in range(1,8):
                z=6.28+i*2.9
                q(0,0,z,math.hypot(half,reach),.1,2.88,'Champagne' if side<0 else 'Pale')
                for level in (-1.43,1.43):q(0,.05,z+level,math.hypot(half,reach)+.07,.15,.07,'Frame')
            q(side*math.hypot(half,reach)/2,.04,17.88,.08,.13,20.37,'Frame')
        p(u,1.21,17.88,.085,.84,20.38,'Frame')
        for z in (7.72,28.04):p(u,1.16,z,half*1.9,.85,.085,'Steel')
    for level,scale in enumerate([1.25,1,.52]):
        p(0,.45,31.38+.78*level,w*scale,.9,.81,'Ivory')
        p(0,.45,31.8+.78*level,w*scale+.07,1,.075,'Steel')
    if roundel:
        for y,r,k in [(.915,1.09,'Frame'),(.93,.98,'Steel')]:
            disk(x-y*sin(angle),d+y*cos(angle),32.16,r,k,angle)
        p(0,.955,32.16,.045,.04,1.95,'Frame')
    else:
        p(0,.94,32.12,w*.48,.12,2.12,'Smoke')
        for j in range(5):p((j-2)*w*.12,1,32.12,.08,.09,2.18,'Frame')
        p(0,1,32.12,w*.48,.09,.08,'Frame')

def export(name,prefix):
    # Each group shares one mesh. Project UVs in metres on the dominant face plane.
    for key,(verts,faces,colors) in groups.items():
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        slots=list(dict.fromkeys(colors))
        for k in slots:mesh.materials.append(mats[k])
        uv=mesh.uv_layers.new()
        for f,k in zip(mesh.polygons,colors):
            f.material_index=slots.index(k)
            if k not in sizes:continue
            w,h=sizes[k]
            axis=max(range(3),key=lambda j:abs(f.normal[j]))
            for li,vi in zip(f.loop_indices,f.vertices):
                x,y,z=verts[vi]
                uv.data[li].uv=((y if axis==0 else x)/w,(y if axis==2 else z)/h)
        scene.collection.objects.link(bpy.data.objects.new(prefix+key,mesh))
    (out/'palette.json').write_text(json.dumps(palette))
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Art/Blender'/(name+'.blend')))
    bpy.ops.object.select_all(action='DESELECT')
    labels=[o for o in scene.objects if o.type=='FONT']
    for o in labels:o.select_set(True)
    bpy.context.view_layer.objects.active=labels[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    obj=bpy.context.object
    obj.name=prefix+'Lettering'
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
    print(name,len(scene.objects),sum(len(o.data.polygons) for o in scene.objects),flush=True)

def preview(views):
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.61,.76,.96,1)
    bpy.ops.mesh.primitive_plane_add(size=350,location=(0,0,-.013))
    bpy.context.object.data.materials.append(mats['Roof'])
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.object
    sun.rotation_euler=(.69,-.38,-.16)
    sun.data.energy=2.7
    sun.data.angle=.13
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    scene.render.engine='CYCLES'
    scene.cycles.samples=6
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1440
    scene.render.resolution_y=810
    for name,eye,target,lens in views:
        cam.location=eye
        cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        scene.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    # Stepped plan follows the three wings of KMC1 house 89918258176.
    for left,right,back,front in [(-35.8,-21.9,-12.4,9.5),(-21.9,-18.6,.2,9.5),
            (-18.6,20.5,.2,13.2),(20.5,38.7,-4.1,10.9)]:
        x=(left+right)/2
        w=right-left
        top=31.9 if front==13.2 else 31.3
        box(x,(back+front)/2,top/2,w,front-back,top,'Ivory')
        box(x,(back+front)/2,top+.04,w-.12,front-back-.12,.08,'Roof')
        for d in (front,back):
            box(x,d,top+.19,w,.22,.46,'Ivory')
            box(x,d,top+.45,w+.08,.28,.065,'Steel')
        for xx in (left+.1,right-.1):box(xx,(front+back)/2,top+.19,.2,front-back,.46,'Ivory')
    for x,d in [(-29,-4),(-10,4),(10,4),(30,1)]:
        box(x,d,32.62,6,4.7,2.2,'Ivory')
        box(x,d,33.78,6.3,5,.16,'Roof')
        for dx in [-2,0,2]:
            box(x+dx,d+2.36,32.8,1.3,.07,.63,'Slate')
            for j in range(5):box(x+dx,d+2.41,32.55+j*.12,1.34,.1,.036,'Steel')
        box(x+2,d,35,.055,.055,2.5,'Shadow')
        for z in [35.5,36]:box(x+2,d,z,1.45,.05,.04,'Steel')

    group='Avenue'
    for x,d,w,multi in [(-25,9.5,6.4,False),(-9,13.2,12.4,True),(10.9,13.2,12.4,True),(28.9,10.9,12.2,True)]:
        bay(x,d,w,roundel=d==13.2,double=multi)
    for x,d in [(-20.32,9.5),(-16.9,13.2),(-.78,13.2),(2.62,13.2),(18.78,13.2),(22.22,10.9),(36.97,10.9)]:
        windows(x,d)
    box(-33.68,9.56,17.9,4.2,.15,26.3,'Clay')
    for i in range(9):box(-33.68,9.66,4.85+i*2.9,4.22,.08,.09,'Ivory')
    text('95',-33.65,9.78,8.35,2.1,1.78,'Black','Arial Black')
    box(-33.68,9.74,5.92,2.58,.1,.43,'Blue')
    text('пр. ШАХТЁРОВ',-33.68,9.81,5.92,2.27,.23,'White')
    group='Courtyard'
    bay(-35.8,-1.7,12.2,pi/2,True)
    for d in (-10.63,6.83):windows(-35.8,d,pi/2,'Clay')
    for j in range(4):windows(38.7,-2.16+j*3.67,-pi/2,'Clay' if j in (0,3) else 'Ivory')
    for x,d in [(-28.9,-12.4),(-11,.2),(9,.2),(29.7,-4.1)]:
        bay(x,d,5.2,pi,False,False)
        for side in (-1,1):
            windows(x+side*4.68,d,pi,'Clay')
            if x!=-28.9:windows(x+side*8.15,d,pi,'Ivory')
        box(x,d-.42,1.46,2,.48,2.92,'Shadow')
        box(x,d-.7,1.3,1.44,.15,2.6,'Teal')
        box(x,d-1,3.05,3.9,2.1,.19,'Steel')
        text(str([29.7,9,-11,-28.9].index(x)+1),x,d-1.01,3.68,.34,.52,'Navy',angle=pi)
    for j in range(3):windows(-21.9,-10.54+j*3.6,-pi/2,'Ivory')

    group='Shops'
    # Glazed commercial plinth. Align doors with shop bays, leave returns under the apartments.
    box(1.45,12.42,2.38,74.9,6.94,4.76,'Granite')
    box(1.45,12.48,4.77,75.1,7.18,.13,'Roof')
    box(-35.92,4.6,2.38,2.6,12.8,4.76,'Gold')
    for j in range(3):
        p=plane(-37.24,1.1+3.1*j,pi/2)
        p(0,0,2.2,1.95,.1,2.8,'Shadow')
        p(0,.06,2.2,1.74,.07,2.65,'Glass')
        p(0,.1,2.2,.06,.05,2.65,'Frame')
    text('МЕДИКУС С',-37.32,4.5,4.14,6.7,.58,'Wine',angle=pi/2)
    for i in range(60):
        box(-35.38+i*1.25,16.09,4.25,1.236,.74,1.24,'Gold')
    box(1.48,16.11,4.9,75.1,.81,.079,'Steel')
    for x in (-35.65,-22,-9.6,1.35,20.2,31.2,38.52):
        box(x,16.07,2.15,.78,.74,3.98,'Gold')
        box(x,16.1,.61,.8,.8,.65,'Granite')
    doors=[-29.9,-20.3,-15.5,-4.7,5.25,16.5,23.7,33.8]
    for i in range(50):
        x=-35.25+1.5*i
        if min(abs(x-t) for t in doors)<.79:continue
        box(x,15.97,2.29,1.48,.13,2.64,'Pale' if 2<x<12 else 'Glass')
        for s in (-1,1):box(x+s*.728,16.066,2.29,.052,.11,2.68,'Bronze')
        box(x,16.07,1,1.49,.18,.065,'Bronze')
        box(x,16.07,3.52,1.49,.13,.1,'Bronze')
    for x in doors:
        box(x,16.075,2.09,1.57,.28,3.08,'Bronze')
        box(x,16.23,3.31,1.34,.04,.42,'Glass')
        for s in (-1,1):
            box(x+s*.335,16.24,1.84,.591,.05,2.18,'Glass')
            box(x+s*.092,16.32,1.8,.034,.1,.49,'Steel')
        box(x,16.34,.6,1.61,.48,.08,'Stone')
        box(x,16.32,3.585,1.68,.22,.07,'White')
        box(x+.33,16.29,2.16,.52,.025,.59,'Slate')
        text('9–22',x+.33,16.318,2.16,.43,.142,'White')
    def sign(s,x,w,k,base,h=.58):
        box(x,16.53,4.24,w,.146,1.04,base)
        text(s,x,16.64,4.24,w*.87,h,k)

    sign('ВТБ',-29,13,'White','Navy')
    # Reserve the wide blue bank fascia for the compact mark.
    bpy.data.objects['ВТБ'].scale.x*=.22
    for i in range(3):box(-31.36-.08*i,16.645,4.48-i*.18,.97,.072,.118,'Pale')
    sign('Friends',-20.2,3.28,'White','Green',.47)
    sign('АКАДЕМИКА',-15.98,4.77,'White','Navy',.4)
    sign('SneakNFresh',-11.79,3.22,'Green','White',.33)
    box(-4.42,16.56,4.25,10.22,.19,1.12,'White')
    text('СОВКОМ',-5.77,16.7,4.25,4.48,.62,'Red')
    text('БАНК',-1.94,16.7,4.25,3.06,.62,'Navy')
    for x in (-8.73,-.015):
        disk(x,16.69,4.26,.39,'Blue')
        disk(x-.105,16.71,4.32,.29,'Red')
    sign('ХИМЧИСТКА',13.28,4.16,'White','Blue',.34)
    sign('НОТАРИУС',17.72,4.24,'White','Green',.38)
    sign('OZON',22.37,3.03,'White','Blue',.44)
    sign('Wildberries',27.48,6.93,'White','Pink',.55)
    sign('Волна',35.12,6.65,'Blue','White')
    text('ХОББИ',35.12,16.65,3.87,2.44,.14,'Pink')
    # Smaller shop-window placards, including names still visible in the older panorama.
    for x,label,k in [(-24.75,'БАНК','Navy'),(-17.25,'ШТОРЫ','Wine'),(-12.75,'АТЕЛЬЕ','Green'),
                       (14.25,'РЕМОНТ','Blue'),(26.25,'ЭДЕМ','Navy'),(29.25,'ПУНКТ ВЫДАЧИ','Pink')]:
        box(x,16.11,2.29,1.21,.04,.48,k)
        text(label,x,16.16,2.29,1.06,.196,'White')
    group='KB'
    text('Красное',4.61,16.55,4.23,3.8,.76,'Red','Georgia Bold')
    text('&',6.87,16.56,4.23,.58,.65,'White','Georgia Bold')
    text('Белое',8.66,16.55,4.23,2.88,.73,'White','Georgia Bold')
    for x,s in [(4.16,'ТАБАК'),(6.31,'ЯЙЦО'),(6.75,'МОЛОКО'),(7.19,'МАСЛО'),(7.63,'ШОКОЛАД')]:
        box(x,16.15,2.15,.377,.032,1.96,'Yellow')
        for i,c in enumerate(s):text(c,x,16.189,2.94-i*1.58/(len(s)-1),.18,.186,'Bronze','Georgia Bold')
    for j in range(4):
        disk(5.43+(j%2)*.24,16.314,2.76-(j//2)*.19,.084,'Wine' if j%2 else 'Slate')
        text(['18+','К','!','Б'][j],5.43+(j%2)*.24,16.341,2.76-(j//2)*.19,.115,.075,'White')
    for x,d,z in [(5.57,16.31,1.25),(3.83,17.26,1.77)]:
        disk(x,d,z,.277,'Red')
        disk(x,d+.012,z,.226,'White' if x>5 else 'Wine')
        text('К&Б',x,d+.05,z,.387,.17,'Red' if x>5 else 'White','Georgia Bold')
    for x in [3.59,4.07]:
        box(x,17.19,1.14,.056,.06,1.16,'Red')
        box(x,17.19,.597,.12,.19,.05,'Wine')
    box(3.83,17.16,1.025,.58,.41,.51,'Red')
    box(3.83,17.16,1.29,.52,.34,.026,'Shadow')
    box(3.83,17.374,1.03,.47,.02,.32,'Wine')
    text('К&Б',3.83,17.419,1.03,.36,.15,'White','Georgia Bold')
    box(2.78,16.16,1.04,1.04,.1,.54,'Shadow')
    for j in range(7):box(2.78,16.23,.826+j*.073,1,.063,.029,'Steel')

    group='Promenade'
    box(1.44,17.08,.285,75,2.34,.57,'Paving')
    box(1.44,19.34,.044,75,2.26,.088,'Paving')
    for d in [19.54,20.05]:box(1.44,d,.092,75,.16,.012,'Stripe')
    box(1.44,20.46,.064,75,.16,.128,'Stone')
    # Three shallow curved risers cut into the stone parapet between shopfronts.
    start=-36.06
    for x in [-28,-14,-2,8,18,28,36]:
        end=x-2.44
        if end>start:
            width=end-start
            mid=(start+end)/2
            box(mid,18.64,.285,width,.81,.57,'Paving')
            box(mid,18.96,.435,width,.26,.7,'Stone')
            box(mid,18.96,.81,width+.02,.32,.067,'Stone')
        for i in range(16):
            lo=-2.44+i*.305
            hi=lo+.305
            for level in range(3):
                z=.25+level*.16
                front=lambda u:19.21-.328*level-.24*(1-(u/2.44)**2)
                a,b=front(lo),front(hi)
                def pt(u,d,h):return (x+u,d,h)
                poly([pt(lo,a,z),pt(hi,b,z),pt(hi,18.24,z),pt(lo,18.24,z)],'Paving')
                poly([pt(lo,a,z-.162),pt(hi,b,z-.162),pt(hi,b,z),pt(lo,a,z)],'Stone')
        start=x+2.44
    box(38.69,18.64,.285,.5,.81,.57,'Paving')

    export('Shakhterov95','S95_')
    if 'preview' in sys.argv:preview([('front',(-20,-97,12),(1,-9,15),35),('kb',(11,-26,2.6),(6,-16,2.64),32),('yard',(55,78,53),(0,0,13),36)])
