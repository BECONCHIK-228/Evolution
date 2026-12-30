"""Build the dressed resident with Blender 5.3 from CC0 inputs (Docs/Residents)."""
import bpy as b
from mathutils import Vector as V
from pathlib import Path
from collections import defaultdict
import json,re,subprocess
root=Path.cwd()
src=root/'work/mh'
out=root/'work/ResidentQA/Assets/Residents'
out.mkdir(parents=True,exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
scene=b.context.scene

def obj(path,body=False):
    v,uv,faces=[],[],[]
    active=not body
    for line in path.read_text().splitlines():
        p=line.split()
        if not p:continue
        if p[0]=='v':v.append(V(list(map(float,p[1:4]))))
        if p[0]=='vt':uv.append(list(map(float,p[1:3])))
        if p[0]=='g' and body:active=p[1]=='body'
        if active and p[0]=='f':
            faces.append([(int(i)-1,int(j)-1) for i,j,*_ in (q.split('/') for q in p[1:])])
    return v,uv,faces

base,uv,faces=obj(src/'base.obj',True)
shapes={'caucasian-male-young':1,'universal-male-young-maxmuscle-averageweight':.32,
        'chin-width-incr':.38,'chin-cleft-incr':.42,'nose-hump-incr':.37,
        'nose-scale-depth-incr':.24,'l-cheek-bones-incr':.42,'r-cheek-bones-incr':.33}
for shape,amount in shapes.items():
    for line in (src/(shape+'.target')).read_text().splitlines():
        if line and line[0].isdigit():
            index,*delta=line.split()
            base[int(index)]+=amount*V(list(map(float,delta)))
skel=json.loads((src/'default.mhskel').read_text())
bones=skel['bones']
keep={n for n in bones if n.startswith(('root','spine','neck','head','clavicle','shoulder','upper','lower','wrist','foot','finger','pelvis','metacarpal'))}
def joint(name):
    ids=skel['joints'][name]
    return sum((base[i] for i in ids),V())/len(ids)
weights=[defaultdict(float) for p in base]
for name,arr in json.loads((src/'default_weights.mhw').read_text())['weights'].items():
    while name not in keep:name=bones[name]['parent']
    for i,w in arr:weights[i][name]+=w

hidden=set()
def garment(folder):
    folder=src/folder
    path=next(folder.glob('*.mhclo'))
    spec=path.read_text().split('delete_verts')
    if len(spec)>1:
        for i,j in re.findall(r'(\d+)(?:\s*-\s*(\d+))?',spec[1]):
            hidden.update(range(int(i),int(j or i)+1))
    v,uv,faces=obj(next(folder.glob('*.obj')))
    result=[]
    scale=V((1,1,1))
    for line in spec[0].splitlines():
        a=line.split()
        if not a:continue
        if a[0].endswith('_scale'):
            k='xyz'.index(a[0][0])
            scale[k]=abs(base[int(a[1])][k]-base[int(a[2])][k])/float(a[3])
        if not a[0].isdigit():continue
        i=len(result)
        w=defaultdict(float)
        v[i]=V()
        for index,t in zip(a[:3],a[3:6] or [1]):
            v[i]+=base[int(index)]*float(t)
            for name,value in weights[int(index)].items():w[name]+=value*float(t)
        if len(a)>6:v[i]+=V(list(map(float,a[6:9])))*scale
        result.append(w)
    assert len(result)==len(v)
    return v,uv,faces,result
parts=[('Fabric',garment('clothes/male_casualsuit01')),('Boot',garment('clothes/shoes01')),
       ('Hair',garment('hair/short02')),('Brow',garment('eyebrows/eyebrow009')),('Eye',garment('eyes/high-poly'))]
parts.extend([('Lash',garment('eyelashes/eyelashes01'))])
visible=[f for f in faces if not all(i in hidden for i,j in f)]
parts.insert(0,('Skin',(base,uv,visible,weights)))
floor=min(p.y for p in parts[2][1][0])
factor=1.816/(max(p.y for p in parts[3][1][0])-floor)
def world(p):return V((p.x,-p.z,p.y-floor))*factor
def locks(hair):
    """Short overlapping ribbons swept from the crown. Distances in metres."""
    from random import Random
    from math import sin,pi
    rng=Random(412)
    pts,tex,quads=[],[],[]
    for p in rng.sample(hair[0],min(1250,len(hair[0]))):
        a=world(p)
        n=V((a.x,(a.y+.048)*.82,(a.z-1.715)*.94)).normalized()
        if a.z<1.755:continue
        # Hair at the temples follows the ear. The fringe parts off-centre.
        d=V((.95 if a.x>-.042 else -.88,.32 if a.y<-.062 else .75,-.38))
        d.x+=rng.uniform(-.24,.24)
        d=(d-n*d.dot(n)).normalized()
        side=n.cross(d)
        length=rng.uniform(.016,.039)
        width=rng.uniform(.0015,.004)
        lift=rng.uniform(.002,.005)
        curl=rng.uniform(-.006,.006)
        for k in range(6):
            t=k/5
            v=len(pts)
            pos=a+d*length*t+n*(-.002+lift*sin(t*pi*.8)-length**2*t*t/.24+.004*t)+side*curl*t*t
            for sign in (-1,1):
                q=pos+side*sign*width*(1-.58*t)
                pts.append(V((q.x/factor,q.z/factor+floor,-q.y/factor)))
                tex.append(((sign+1)/2,t))
            if k:quads.append([(j,j) for j in (v-2,v,v+1,v-1)])
    return pts,tex,quads,[{'head':1}]*len(pts)
parts.append(('Strands',locks(parts[3][1])))

# Only retain UV islands used by the clothed model.
(out.parent.parent/'mask.json').write_text(json.dumps([[uv[j] for i,j in f] for f in visible]))
subprocess.run(['/usr/bin/python3',str(root/'Tools/Residents/textures.py')],check=True)
arm=b.data.armatures.new('Resident')
rig=b.data.objects.new('Armature',arm)
scene.collection.objects.link(rig)
b.context.view_layer.objects.active=rig
b.ops.object.mode_set(mode='EDIT')
for n in sorted(keep):
    e=arm.edit_bones.new(n)
    e.head=world(joint(bones[n]['head']))
    e.tail=world(joint(bones[n]['tail']))
for n in sorted(keep):
    p=bones[n]['parent']
    if p:arm.edit_bones[n].parent=arm.edit_bones[p]
b.ops.object.mode_set(mode='OBJECT')
models=[]
for label,(points,coords,polys,ws) in parts:
    if label=='Boot':polys=[f for f in polys if min(world(points[i]).z for i,k in f)<.115]
    remap={i:j for j,i in enumerate(sorted({i for f in polys for i,k in f}))}
    mesh=b.data.meshes.new(label)
    mesh.from_pydata([world(points[i]) for i in remap],[],[[remap[i] for i,k in f] for f in polys])
    mesh.update()
    layer=mesh.uv_layers.new()
    for poly,f in zip(mesh.polygons,polys):
        poly.use_smooth=True
        for loop,(i,k) in zip(poly.loop_indices,f):layer.data[loop].uv=coords[k]
    ob=b.data.objects.new(label,mesh)
    scene.collection.objects.link(ob)
    for n in sorted(keep):ob.vertex_groups.new(name=n)
    for i,j in remap.items():
        w=sorted(((v,n) for n,v in ws[i].items() if v>.001),reverse=True)[:4]
        if label in ['Hair','Eye','Brow','Strands','Lash']:w=[(1,'head')]
        assert w,(label,i)
        for v,n in w:ob.vertex_groups[n].add([j],v/sum(a for a,k in w),'REPLACE')
    m=b.data.materials.new(label)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    shader=nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value={'Skin':.52,'Eye':.23}.get(label,.76)
    def texture(path):
        t=nodes.new('ShaderNodeTexImage')
        t.image=b.data.images.load(str(path))
        return t
    t=texture(out/(label+'.png'))
    link=m.node_tree.links.new
    link(t.outputs[0],shader.inputs[0])
    if label in ['Hair','Brow','Eye','Strands','Lash']:link(t.outputs[1],shader.inputs['Alpha'])
    if (out/(label+'N.png')).exists():
        normal=texture(out/(label+'N.png'))
        normal.image.colorspace_settings.name='Non-Color'
        converter=nodes.new('ShaderNodeNormalMap')
        converter.inputs['Strength'].default_value=.21 if label=='Skin' else .9
        link(normal.outputs[0],converter.inputs['Color'])
        link(converter.outputs[0],shader.inputs['Normal'])
    mesh.materials.append(m)
    models.append(ob)
    print(label,len(mesh.vertices),min(v.co.z for v in mesh.vertices),max(v.co.z for v in mesh.vertices))
def select(objects):
    b.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    b.context.view_layer.objects.active=objects[0]
select(models[:-1])
b.ops.object.join()
near=models[0]
near.name=near.data.name='Ilya_LOD0'
far=near.copy()
far.data=near.data.copy()
far.name=far.data.name='Ilya_LOD1'
scene.collection.objects.link(far)
select([far])
dec=far.modifiers.new('Distance','DECIMATE')
dec.ratio=.28
b.ops.object.modifier_apply(modifier=dec.name)
select([near,models[-1]])
b.ops.object.join()
for model in (near,far):
    model.parent=rig
    model.modifiers.new('Skin','ARMATURE').object=rig
    print(model.name,sum(len(p.vertices)-2 for p in model.data.polygons))
b.ops.export_scene.fbx(filepath=str(out/'Ilya.fbx'),apply_scale_options='FBX_SCALE_ALL',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
# Pose for the portfolio views only, keep bind pose in FBX.
from mathutils import Matrix
for side,angle in [('L',.52),('R',-.54)]:
    bone=rig.pose.bones['upperarm01.'+side]
    origin=Matrix.Translation(bone.head)
    bone.matrix=origin @ Matrix.Rotation(angle,4,'Y') @ origin.inverted() @ bone.matrix
    b.context.view_layer.update()
far.hide_render=True
far.hide_viewport=True
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.world=b.data.worlds.new('Studio')
scene.world.color=(.16,.19,.23)
def aim(o,p):o.rotation_euler=(V(p)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,power,size in [((-3,-4,5),315,2.4),((2,-3,2),65,2),((1,2,3),210,2)]:
    b.ops.object.light_add(type='AREA',location=pos)
    lamp=b.context.object
    lamp.data.energy=power
    lamp.data.shape='DISK'
    lamp.data.size=size
    aim(lamp,(0,0,1))
b.ops.object.camera_add()
cam=scene.camera=b.context.object
cam.data.type='ORTHO'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
for name,x,y,z,scale,width,height in [('face',1.75,-5,1.673,.392,940,940),('front',1,-5,.9,1.98,1050,1200),('back',-3,5,.9,1.98,1050,1200),('far',1,-5,.9,1.98,400,480)]:
    near.hide_render=name=='far'
    far.hide_render=name!='far'
    cam.location=(x,y,z+(.06 if name=='face' else .32))
    aim(cam,(0,0,z))
    cam.data.ortho_scale=scale
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.filepath=str(Path('work',name+'.png').resolve())
    b.ops.render.render(write_still=True)
