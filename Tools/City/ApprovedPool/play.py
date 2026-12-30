"""Blender background authoring of the three static play structures."""
from pathlib import Path
import bpy
from mathutils import Vector

out=Path(__file__).resolve().parents[3]/'Game/Assets/City/ApprovedPool/Models'
out.mkdir(parents=True,exist_ok=True)
def finish(mat,edge=0):
    ob=bpy.context.object
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    name='FP_'+mat
    ob.data.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
    if near and edge:
        mod=ob.modifiers.new('Round','BEVEL')
        mod.width=edge
        mod.segments=2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    parts.append(ob)

def block(mat,p,size,edge=.012):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    bpy.context.object.dimensions=size
    finish(mat,edge)

def tube(mat,a,b,r,edge=0):
    delta=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12 if near else 6,radius=r,depth=delta.length,location=(Vector(a)+Vector(b))*.5)
    ob=bpy.context.object
    ob.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
    for poly in ob.data.polygons:poly.use_smooth=len(poly.vertices)==4
    finish(mat,edge)

def post(x,y,h):
    tube('redPlay',(x,y,0),(x,y,h),.055,.006)
    if near:
        tube('darkMetal',(x,y,0),(x,y,.11),.072,.005)
        tube('yellowPlay',(x,y,h-.018),(x,y,h+.01),.059,.006)

def bars():
    for s in [-1,1]:
        y=s*.43
        for x in [-1.4,1.4]:post(x,y,2.18)
        tube('redPlay',(-1.4,y,2.07),(1.4,y,2.07),.05)
    for i in range(-4,5):
        x=i*.31
        tube('yellowPlay',(x,-.43,2.07),(x,.43,2.07),.022)
        if near:
            for y in [-.38,.38]:tube('iron',(x,y-.025,2.07),(x,y+.025,2.07),.03)
    for x in [-1.4,1.4]:
        for i in range(1,5):tube('yellowPlay',(x,-.43,.27*i),(x,.43,.27*i),.024)

def steps():
    for i in range(7):
        x=(i-3)*.65
        z=.18+.075*(3-abs(i-3))
        tube('oak',(x,0,0),(x,0,z-.04),.162)
        tube('redPlay' if i%2 else 'yellowPlay',(x,0,z-.06),(x,0,z),.217,.01)
        if near:
            tube('darkMetal',(x,0,z),(x,0,z+.006),.185,.002)
            for y in [-.11,.11]:tube('iron',(x,y,z+.006),(x,y,z+.012),.013)
    for x in [-1.95,0,1.95]:post(x,.48,1.03)
    tube('yellowPlay',(-1.95,.48,.96),(1.95,.48,.96),.035)

def balance():
    for s in [-1,1]:
        block('redPlay',(0,s*.16,.28),(.28,.08,.56),.028)
        block('yellowPlay',(s*1.29,0,.643),(.47,.38,.066),.025)
        block('yellowPlay',(s*1.5,0,.725),(.065,.38,.22),.02)
        tube('redPlay',(s*.96,0,.59),(s*.96,0,.91),.03)
        tube('redPlay',(s*.96,-.24,.91),(s*.96,.24,.91),.026)
        tube('darkMetal',(s*1.28,0,.31),(s*1.28,0,.49),.087,.012)
        if near:
            for j in [-1,1]:
                tube('darkMetal',(s*.96,.085*j,.91),(s*.96,.245*j,.91),.034,.006)
                for x in [1.15,1.39]:tube('iron',(s*x,j*.13,.675),(s*x,j*.13,.682),.012)
            block('darkMetal',(s*1.29,0,.68),(.365,.322,.016),.006)
    tube('iron',(0,-.245,.505),(0,.245,.505),.072,.01)
    block('oak',(0,0,.55),(3.04,.22,.12))
    if near:
        for y in [-.245,.245]:tube('yellowPlay',(0,y-.012,.505),(0,y+.012,.505),.048,.008)

for name,build in [('YardSteps',steps),('YardBalance',balance),('YardBars',bars)]:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for near in (True,False):
        parts=[]
        build()
        for ob in parts:ob.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        bpy.ops.object.join()
        ob=bpy.context.object
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        ob.name=ob.data.name=name+('_LOD0' if near else '_LOD1')
        ob.data.calc_loop_triangles()
        print(ob.name,len(ob.data.loop_triangles))
        bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),object_types={'MESH'},axis_forward='-Z',axis_up='Y',bake_anim=False,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF')
