"""Blender -b --factory-startup --python Tools/City/domingo.py (from repo root).
89A, KMC1 370604470272. Local +X faces Rio, +Y faces Mamontova.
Satellite 55.402678,86.116254, Yandex panoramas 2025 at 55.402517,86.117058,
55.402282,86.116838, 55.402904,86.116325 and 55.402930,86.115068.
Heights estimated from door and glazing. Unseen service wall left plain.
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
from collections import defaultdict

root=Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
colors=dict(orange='e56423',edge='ac471f',steel='929da4',dark='323c44',glass='375267',
            glint='577589',roof='c8c8c0',grey='c5ccce',white='f5f4ed',blue='184899',
            green='25965a',red='d4422b',screen='907f73',base='888887',asphalt='494a4d',
            brick='87746b',wire='234235',sky='a6d0dc',yellow='f0b549')
mats={}
for k,c in colors.items():
    m=bpy.data.materials.new('Domingo_'+k)
    m.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(c))+(1,)
    m.roughness=.21 if k in ('glass','glint','sky') else .68
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=m.roughness
    mats[k]=m
groups=defaultdict(lambda:([],[],[]))
def add(c,pts,faces):
    v,f,s=groups[group]
    n=len(v)
    v.extend(pts)
    for face in faces:
        f.append([n+i for i in face])
        s.append(c)
def box(c,x,y,z,w,d,h):
    add(c,[(x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in
           ((-1,-1),(1,-1),(1,1),(-1,1))],
        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Black.ttf')
def title(c,txt,x,y,z,w,h,side=False):
    a=bpy.data.curves.new(txt,'FONT')
    a.font=font
    a.body=txt
    a.resolution_u=4
    a.extrude=.03
    o=bpy.data.objects.new(txt,a)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    coords=[v.co for v in mesh.vertices]
    def norm(i):
        lo=min(p[i] for p in coords)
        hi=max(p[i] for p in coords)
        return [(p[i]-lo)/(hi-lo)-.5 for p in coords]
    pts=[(x-u*w,y+t*.042,z+v*h) if side else (x+t*.14,y+u*w,z+v*h)
         for u,v,t in zip(norm(0),norm(1),norm(2))]
    add(c,pts,[p.vertices[:] for p in mesh.polygons])
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.curves.remove(a)

group='Domingo_Shell'
box('orange',0,0,4.52,86.3,38.8,9.12)
box('base',0,0,.24,86.44,38.94,.56)
box('orange',-37.45,-21.95,4.52,11.4,5.1,9.12)
for i in range(1,10):
    box('edge',43.16,0,i,.025,38.8,.021)
    box('edge',0,19.41,i,86.3,.025,.02)
for i in range(15):
    box('edge',-42.9+i*6.13,19.43,4.75,.095,.075,8.52)
for i in range(7):
    box('edge',43.19,i*6-18,4.75,.09,.11,8.5)
# Continuous ribbon windows and grey infill on the parking side
box('grey',0,19.47,3.54,64,.1,6.08)
for i in range(32):
    x=-31+i*2
    tall=i in (0,10,21,31)
    box('glint' if i%4==0 else 'glass',x,19.55,3.6 if tall else 6.05,1.94,.09,6.1 if tall else 1.2)
    if tall:
        for j in range(1,5): box('steel',x,19.61,.55+j*1.22,2,.05,.06)
for i in range(11): box('steel',-30+i*6,19.55,3,.08,.09,4.95)
for z in (5.43,6.69): box('steel',0,19.61,z,64,.08,.09)
box('dark',36,19.55,1.67,1.32,.19,2.52)
box('steel',36,19.66,1.67,1.2,.06,2.4)
box('dark',36,20.36,3.24,3.85,1.92,.1)
box('glass',36,19.46,5.75,1.4,.15,2.37)
for y in (-15,-12,-9,-6,-3,0,3,6,9,12,15):
    box('steel',43.21,y,5.94,.14,1.94,1.18)
    for j in (-.45,.45): box('glass',43.29,y+j,5.94,.04,.82,1.02)
group='Domingo_Roof'
box('roof',0,0,9.11,86.3,38.8,.08)
box('roof',-37.45,-21.95,9.11,11.4,5.1,.08)
for x in (-43.11,43.11): box('orange',x,0,9.25,.17,38.96,.4)
for y in (-19.36,19.36): box('orange',0,y,9.25,86.3,.17,.4)
for x,w in [(-27,12),(-7,15),(14,15),(32,8)]:
    box('steel',x,-.6,9.38,w,3.4,.48)
    box('sky',x,-.6,9.64,w-.18,3.18,.08)
    for i in range(1,w): box('grey',x-w/2+i,-.6,9.7,.045,3.25,.06)
    box('grey',x,-.6,9.7,w,.07,.07)
for i in range(17): box('grey',0,-16+i*2,9.16,86,.025,.025)
group='Domingo_Entrance'
box('dark',43.23,0,1.86,.18,7.44,3.4)
for i in range(8):
    y=-3.15+.9*i
    box('glass' if i%3 else 'glint',43.35,y,1.5,.1,.86,2.56)
    box('glint',43.35,y,3.16,.1,.86,.71)
    box('steel',43.43,y-.45,1.85,.1,.057,3.36)
for z in (.24,1.21,2.79,3.55): box('steel',43.44,0,z,.1,7.3,.065)
for y in (-1.88,-1.7,1.7,1.88): box('grey',43.55,y,1.32,.065,.037,.5)
for y in (-10.45,-5.22,0,5.22,10.45):
    box('grey',46.34,y,.32,.88,.88,.27)
    box('steel',46.34,y,5,.18,.18,9.5)
    box('steel',44.76,y,8.99,3.26,.12,.17)
for z in (3.77,4.26,9.86): box('grey',46.36,0,z,.18,21.5,.14)
box('steel',44.75,0,9.74,3.45,21.45,.11)
for i in range(22): box('dark',44.76,i-10.5,9.61,3.3,.075,.14)
box('screen',46.44,0,7.06,.08,21.42,5.54)
for i in range(11): box('steel',46.49,i*2.12-10.6,7.06,.035,.038,5.6)
for i,c in enumerate(('blue','red','orange','green')):
    box(c,46.6,-9.41+1.68*(i%2),7.68-1.09*(i//2),.2,1.54,.99)
title('orange','ДОМИНГО',46.61,1.86,7.62,16.28,1.5)
title('blue','ЦЕНТР ДОМАШНИХ УЛУЧШЕНИЙ',46.61,1.86,6.14,16.25,.69)
# Simplified advertising panels, no invented store offers.
group='Domingo_Signs'
for i,x in enumerate((-26,-19,-12,-4,4,12,19,26)):
    c=('blue','green','orange','sky')[i%4]
    box('dark',x,19.68,3,5.97,.13,3.14)
    box('white',x,19.76,3,5.8,.06,2.96)
    box(c,x-1.63,19.81,3,2.46,.06,2.91)
    box('yellow',x-1.63,19.86,3,1.33,.06,1.39)
    title('dark','ДОМИНГО!',x+1.19,19.84,2,2.86,.4,True)
for y in (-15,15):
    box('dark',43.26,y,2.86,.19,6,3)
    box('white',43.38,y,2.86,.08,5.86,2.88)
    box('sky' if y<0 else 'blue',43.44,y-1.4,2.86,.06,3,2.8)
    title('dark','БОНУСЫ' if y<0 else '−70%',43.53,y+1.46,3,2.42,.54)
    if y<0:
        title('blue','ВЫБЕРИ СВОЮ ВЫГОДУ',43.55,y,3.83,5.2,.36)
        title('white','−30%',43.55,y-1.42,2.77,2.15,.59)
    else:
        title('white','ТЕХНО',43.55,y-1.4,3.6,2.21,.38)
        title('blue','СКИДКА',43.55,y+1.47,3.79,2.1,.33)
        title('dark','НА ЧЕРЕПИЦУ',43.55,y+1.47,2.18,2.43,.22)
group='Domingo_Yard'
for i in range(17): box('glass',-43.2,-16+i*2,6.23,.14,1.92,1.08)
box('dark',-43.23,-13,2.36,.2,3.88,4.46)
box('steel',-43.36,-13,2.36,.1,3.44,4)
box('base',-49,6.9,.2,11.7,24.9,.45)
for x in (-54.5,-51.8,-46.1,-43.5):
    for i in range(6): box('dark',x,-5+i*4.85,2.55,.11,.11,4.45)
    for z in (1.72,3.34,4.65): box('steel',x,7,z,.14,24.75,.1)
for x in (-53.15,-44.8): box('steel',x,7,4.82,3.16,25,.15)
box('steel',-49,-4,4.82,5.3,2.5,.15)
for i in range(100): box('wire',-54.73,-5.35+i*.248,1.56,.032,.032,2.36)
for z in (.51,1.55,2.7): box('wire',-54.73,6.9,z,.06,24.8,.06)
for i in range(6):
    for y in (-5.35,19.15): box('wire',-54.6+i*2.25,y,1.57,.09,.09,2.4)
for y in (-5.35,19.15):
    for z in (.54,1.56,2.72): box('wire',-49,y,z,11.4,.08,.07)
# Garden canopy
for i in range(6):
    x=26.85+i*3.23
    for y in (-29.45,-24.4): box('dark',x,y,2.96,.16,.16,5.81)
    box('steel',x,-24.53,5.79,.11,10.36,.19)
    box('wire',x,-29.47,1.18,.11,.11,2.28)
for y in (-29.48,-24.44,-19.58): box('steel',34.95,y,5.68,16.33,.16,.2)
box('orange',34.95,-22.02,5.94,16.42,5.22,.14)
box('sky',34.95,-27.16,5.93,16.42,5.05,.11)
for i in range(1,16): box('grey',26.75+i,-27.16,6.01,.066,5.08,.075)
for z in (.36,1.24,2.29):
    box('wire',34.96,-29.5,z,16.35,.07,.07)
    box('wire',43.04,-24.43,z,.07,10.12,.07)
group='Domingo_Paving'
box('asphalt',0,27.34,.028,86.4,16,.146)
box('asphalt',51.6,-.1,.028,16.8,70.88,.146)
# Join Rio at the west wall and under the existing parking (Rio z=.105).
box('asphalt',66.65,-7.77,.018,13.3,55.54,.146)
box('asphalt',68.1,25.85,.017,16.2,11.9,.146)
for i in range(9): box('white',62.68,1+i*2.6,.098,5.25,.09,.009)
box('white',60,11.4,.109,.09,20.9,.009)
for i in range(4):
    y=-33+i*3.62
    box('white',62.68,y,.098,5.25,.09,.009)
    box('white',62.68,y+1,.098,5.25,.09,.009)
box('asphalt',-53.6,6,.028,20.8,58.68,.146)
box('asphalt',34.96,-24.5,.028,16.45,10.21,.146)
box('brick',45.89,0,.104,5.52,39,.2)
box('grey',48.65,0,.145,.16,39,.14)
box('base',0,20.08,.09,86.29,1.35,.17)
for i in range(33): box('white',-41.6+i*2.6,32.67,.107,.094,5.2,.009)
for i in range(9): box('white',57.32,1+i*2.6,.107,5.25,.09,.009)
for i in range(10): box('white',51.78,19.98+i*.49,.107,4.7,.26,.009)
for i in range(4):
    y=-33+i*3.62
    box('white',57.32,y,.107,5.25,.09,.009)
    box('white',57.32,y+1,.107,5.25,.09,.009)
for i in range(3):
    y=-14+i*4.8
    for dy in (-2,2): box('orange',55,y+dy,.43,.105,.1,.69)
    box('orange',55,y,.75,.11,4.1,.1)
for i in range(7):
    y=4.75+.39*i
    for x in (43.8,44.36): box('orange',x,y,.54,.035,.035,.68)
    box('orange',44.08,y,.87,.59,.035,.035)
for y in (-4.2,4.2): box('dark',44,y,.69,.49,.49,.96)

# Brick joints and raised curb returns
for i in range(22): box('screen',43.23+i*.25,0,.205,.009,38.94,.002)
for i in range(95): box('screen',45.88,-19.27+i*.41,.206,5.41,.008,.002)
for y in (-19.44,19.44): box('grey',45.92,y,.14,5.56,.14,.15)
def pot(c,x,y,z,r0,r1,h):
    n=14
    add(c,[(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),a)
           for r,a in ((r0,z),(r1,z+h)) for i in range(n)],
        [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n,2*n))])
for y in (-6.14,4.35):
    pot('brick',46.29,y,.205,.21,.34,.39)
    pot('base',46.29,y,.55,.36,.36,.07)
    pot('wire',46.29,y,.62,.31,.25,.12)
    for i in range(9):
        pot(('red','white','yellow')[i%3],46.29+.2*math.cos(i*2.4),y+.2*math.sin(i*2.4),.734,.046,.069,.061+i*.006)
objects=[]
for name,(v,f,s) in groups.items():
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    keys=list(dict.fromkeys(s))
    for k in keys: mesh.materials.append(mats[k])
    for p,k in zip(mesh.polygons,s): p.material_index=keys.index(k)
    mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        axes=sorted(range(3),key=lambda j:abs(poly.normal[j]))[:2]
        for li in poly.loop_indices:
            p=mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv=tuple(p[j] for j in axes)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    objects.append(ob)
    ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.render.resolution_x=1440
scene.render.resolution_y=810
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Summer')
scene.world.color=(1.03,1.08,1.18)
bpy.ops.object.light_add(type='SUN',location=(40,30,40))
sun=bpy.context.object
sun.rotation_euler=(-.5,.85,0)
sun.data.energy=2.2
bpy.ops.object.camera_add(location=(84,32,12))
cam=bpy.context.object
scene.camera=cam
cam.data.lens=33
cam.rotation_euler=(Vector((41,0,4.9))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.select_all(action='DESELECT')
scene.view_settings.view_transform='Standard'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Art/Blender/Domingo89A.blend'))
if '--preview' in sys.argv:
    scene.render.filepath='/tmp/domingo89.png'
    bpy.ops.render.render(write_still=True)
convert=Matrix.Diagonal((1,-1,1,1)) @ Matrix.Rotation(math.radians(-28.36),4,'Z')
for ob in objects:
    ob.data.transform(convert)
    ob.data.flip_normals()
    ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
bpy.ops.export_scene.fbx(filepath=str(root/'Game/Assets/City/Buildings/Domingo89A.fbx'),
    use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',bake_anim=False)
