"""Шахтёров, 68Б — independent external roofed underground parking shell.
Exact original 8-vertex KMC1 outline; Z-positive north in Blender XY.
No explorable interior: solid closed building and gate, exterior visual approach.
Generated materials are original, reference images are not embedded.
Blender -b -t 6 -P Tools/City/parking68b.py
"""
from pathlib import Path
import math, json, uuid, re
from math import sin,cos,pi,hypot,atan2
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/Parking68B'
DST=ROOT/'Game/Assets/City/Buildings/Parking68B'
DATA=json.loads(Path(__file__).with_name('parking68b_footprint.json').read_text())
RING=[tuple(v) for v in DATA['ring']]
assert sum(x*RING[(i+1)%len(RING)][1]-y*RING[(i+1)%len(RING)][0] for i,(x,y) in enumerate(RING))>0
OUT.mkdir(exist_ok=True,parents=True);DST.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC=bpy.context.scene
SC.unit_settings.system='METRIC';SC.unit_settings.scale_length=1
RNG=np.random.default_rng(68)
MATS={}; PALETTE={}
def guid(name):return uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/Parking68B/'+name).hex
def mat(key,color,rough=.8,metal=0,tex=None):
    rgb=[v/255 for v in bytes.fromhex(color)];name='P68B_'+key
    m=bpy.data.materials.new(name);m.diffuse_color=(*(v**2.2 for v in rgb),1)
    m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    if tex:
        n=512;Y,X=np.mgrid[:n,:n]
        noise=RNG.normal(0,.012,(n,n))
        # Quiet, seamless granular mineral surface. Seams on roof are long
        # and close-set like visible prefabricated paving/bituminous sheets.
        if tex=='roof':
            u=X/n*4;v=Y/n*1
            variation=RNG.uniform(-.021,.021,(1,4))[(v).astype(int),(u).astype(int)]
            t=noise+variation
            seam=(u%1<.014)|(v%1<.010)
            t[seam]-=.042
            t+=.009*np.sin(2*pi*X/n)*np.cos(2*pi*Y/n)
        elif tex=='wall':
            t=noise+.007*np.cos(2*pi*Y/n)+.008*np.sin(4*pi*X/n)
            t+=.003*np.cos(2*pi*(X+Y)/n)
        else:
            t=noise*1.6+.007*np.sin(4*pi*X/n)*np.cos(2*pi*Y/n)
        arr=np.ones((n,n,4),np.float32);arr[:,:,:3]=np.clip(np.asarray(rgb)+t[:,:,None],0,1)
        img=bpy.data.images.new(name,n,n);img.pixels.foreach_set(arr.ravel());img.filepath_raw=str(DST/(name+'.png'));img.file_format='PNG';img.save();img.pack()
        node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=img
        m.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    MATS[key]=m;PALETTE[key]=(rgb,rough,metal,tex)

for a in [
 ('Wall','b6a477',.88,0,'wall'),('Roof','b6aea2',.94,0,'roof'),
 ('Base','93845e',.9),('Trim','777972',.72,.20),('DarkTrim','454947',.69,.27),
 ('Metal','7d8584',.49,.55),('Vent','505a5a',.58,.44),
 ('Shadow','33393a',.93),('Gate','505958',.62,.31),('GateSlat','666f6d',.54,.42),
 ('Concrete','a39b88',.88,0,'concrete'),('Asphalt','525654',.94,0,'asphalt'),
 ('WhiteCap','bcbdb3',.73),('Rubber','2c2d2b',.92)
]:mat(*a)

tan=Vector((RING[2][0]-RING[1][0],RING[2][1]-RING[1][1]));tan.normalize()
side=Vector((-tan.y,tan.x))
class Mesh:
    def __init__(self,name):self.name=name;self.v=[];self.f=[];self.k=[]
    def face(self,ps,k):
        self.f.append(tuple(range(len(self.v),len(self.v)+len(ps))));self.v.extend(tuple(p) for p in ps);self.k.append(k)
    def prism(self,ps,lo,hi,k):
        ps=list(ps)
        if sum(x*ps[(i+1)%len(ps)][1]-y*ps[(i+1)%len(ps)][0] for i,(x,y) in enumerate(ps))<0:ps.reverse()
        co=[Vector((x,y,hi)) for x,y in ps]
        for tri in tessellate_polygon([co]):
            ids=[int(v) if isinstance(v,int) else min(range(len(co)),key=lambda i:(co[i]-v).length_squared) for v in tri]
            q=[ps[i] for i in ids]
            if sum(x*q[(j+1)%3][1]-y*q[(j+1)%3][0] for j,(x,y) in enumerate(q))<0:q.reverse()
            self.face([(x,y,hi) for x,y in q],k);self.face([(x,y,lo) for x,y in q[::-1]],k)
        for a,b in zip(ps,ps[1:]+ps[:1]):
            self.face([(a[0],a[1],lo),(b[0],b[1],lo),(b[0],b[1],hi),(a[0],a[1],hi)],k)
    def rod(self,a,b,r,k,n=10):
        a,b=Vector(a),Vector(b);z=(b-a).normalized();u=z.orthogonal().normalized()*r;v=z.cross(u)
        q=[a+u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
        s=[b+u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
        self.face(q[::-1],k);self.face(s,k)
        for i in range(n):j=(i+1)%n;self.face([q[i],q[j],s[j],s[i]],k)
    def box(self,p,size,k,angle=0):
        x,y,z=p;a,b,h=[v/2 for v in size]
        points=[(x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle)) for u,v in [(-a,-b),(a,-b),(a,b),(-a,b)]]
        self.prism(points,z-h,z+h,k)
    def ring(self,inner,outer,lo,hi,k):
        for i in range(len(inner)):
            j=(i+1)%len(inner)
            a,b,c,d=inner[i],outer[i],outer[j],inner[j]
            self.face([(a[0],a[1],hi),(b[0],b[1],hi),(c[0],c[1],hi),(d[0],d[1],hi)],k)
            self.face([(d[0],d[1],lo),(c[0],c[1],lo),(b[0],b[1],lo),(a[0],a[1],lo)],k)
            self.face([(b[0],b[1],lo),(c[0],c[1],lo),(c[0],c[1],hi),(b[0],b[1],hi)],k)
            self.face([(d[0],d[1],lo),(a[0],a[1],lo),(a[0],a[1],hi),(d[0],d[1],hi)],k)
    def emit(self):
        me=bpy.data.meshes.new(self.name);me.from_pydata(self.v,[],self.f);me.update()
        slots=list(dict.fromkeys(self.k))
        for k in slots:me.materials.append(MATS[k])
        uv=me.uv_layers.new(name='Metres')
        for f,k in zip(me.polygons,self.k):
            f.material_index=slots.index(k)
            ax=max(range(3),key=lambda j:abs(f.normal[j]))
            for li,vi in zip(f.loop_indices,f.vertices):
                x,y,z=self.v[vi]
                if ax==2 and k=='Roof':
                    uv.data[li].uv=((x*tan.x+y*tan.y)/4.2,(x*side.x+y*side.y)/4.4)
                else:
                    uv.data[li].uv=((y if ax==0 else x)/3,(z if ax!=2 else y)/3)
        ob=bpy.data.objects.new(self.name,me);SC.collection.objects.link(ob)
        return ob

def offset(dist):
    p=[]
    for i,b in enumerate(RING):
        a,c=RING[i-1],RING[(i+1)%len(RING)]
        u=Vector((b[0]-a[0],b[1]-a[1])).normalized();v=Vector((c[0]-b[0],c[1]-b[1])).normalized()
        n=Vector((u.y,-u.x));m=Vector((v.y,-v.x));w=(n+m)*dist/max(.35,1+n.dot(m))
        p.append((b[0]+w.x,b[1]+w.y))
    return p

def edge(e,t=.5):
    a,b=RING[e],RING[(e+1)%len(RING)]
    tx,ty=b[0]-a[0],b[1]-a[1];L=hypot(tx,ty)
    ux,uy=tx/L,ty/L;nx,ny=uy,-ux
    return (a[0]+tx*t,a[1]+ty*t),(ux,uy),(nx,ny),L
class Plane:
    def __init__(self,mesh,e,t=.5):self.m=mesh;self.o,self.u,self.n,self.len=edge(e,t);self.a=atan2(self.u[1],self.u[0])
    def at(self,u,d,z):return (self.o[0]+u*self.u[0]+d*self.n[0],self.o[1]+u*self.u[1]+d*self.n[1],z)
    def box(self,u,d,z,w,t,h,k):self.m.box(self.at(u,d,z),(w,t,h),k,self.a)
    def rod(self,a,b,r,k,n=10):self.m.rod(self.at(*a),self.at(*b),r,k,n)
    def wedge(self,u0,u1,d0,d1,lo,z0,z1,k):
        bot=[self.at(u0,d0,lo),self.at(u1,d0,lo),self.at(u1,d1,lo),self.at(u0,d1,lo)]
        top=[self.at(u0,d0,z0),self.at(u1,d0,z0),self.at(u1,d1,z1),self.at(u0,d1,z1)]
        # (tangent,outward) is clockwise; take reversed top winding
        self.m.face(top[::-1],k);self.m.face(bot,k)
        for i in range(4):j=(i+1)%4;self.m.face([bot[j],bot[i],top[i],top[j]],k)

obs=[]
# Watertight L-shaped body to the exact surveyed base. A shutter is an external
# layer in front of this wall; nothing behind it is carved away.
shell=Mesh('P68B_Shell')
shell.prism(RING,-.018,3.72,'Wall');obs.append(shell.emit())
base=Mesh('P68B_FoundationBand')
base.ring(RING,offset(.025),-.017,.18,'Base');obs.append(base.emit())
roof=Mesh('P68B_Roof')
roof.prism(offset(.11),3.72,3.89,'Roof');obs.append(roof.emit())
trim=Mesh('P68B_RoofTrim')
trim.ring(offset(-.018),offset(.17),3.70,3.83,'DarkTrim')
trim.ring(offset(-.045),offset(.19),3.83,3.925,'Trim')
trim.ring(offset(-.015),offset(.19),3.925,3.968,'WhiteCap')
obs.append(trim.emit())

# A handful of understated louvers on the wall as in actual street view.
vents=Mesh('P68B_Ventilation')
def louver(e,t,z,w,h,vert=False):
    p=Plane(vents,e,t)
    p.box(0,.041,z,w+.14,.12,h+.12,'Trim');p.box(0,.112,z,w,.040,h,'Shadow')
    count=max(4,round(h/.095))
    for j in range(count):
        q=z-h*.5+(j+.50)*h/count
        p.box(0,.148,q,w-.075,.081,.035,'Vent')
    for s in (-1,1):p.box(s*(w*.5-.035),.16,z,.055,.10,h,'Metal')
    if vert:
        p.box(0,.165,z,.044,.10,h,'Metal')
        p.box(0,.165,z,.10,.10,.055,'Metal')
# Long south façade photograph: one small upper vent, tall central shaft,
# and the pair of upper/lower grilles near the right side.
louver(1,.17,3.13,.62,.34)
louver(1,.46,1.98,.49,2.50,True)
louver(1,.64,3.10,1.02,.39)
louver(1,.64,.65,1.05,.43)
# Behind/the long outer wall: sparse practical vents; no invented windows.
louver(0,.28,3.05,.73,.38);louver(0,.72,.69,.86,.40)
louver(4,.33,3.02,.72,.38);louver(5,.51,3.06,.62,.33)
louver(6,.50,.66,.54,.34)
obs.append(vents.emit())
pipe=Mesh('P68B_Drainage')
for e,t in [(1,.94),(5,.12),(0,.08)]:
    p=Plane(pipe,e,t)
    p.rod((0,.12,.17),(0,.12,3.55),.055,'Metal')
    p.rod((0,.12,3.55),(0,.19,3.76),.055,'Metal')
    p.rod((0,.12,.17),(0,.28,.08),.055,'Metal')
    for z in (.64,1.95,3.13):
        p.box(0,.102,z,.21,.10,.07,'Trim')
obs.append(pipe.emit())

# Small roof service outlets visible from satellite, not a row of fictional huts.
svc=Mesh('P68B_RoofService')
for x,y,w in [(-7.3,1.2,.56),(-6.0,-4.6,.65)]:
    svc.box((x,y,4.035),(w,w*.86,.26),'Trim',atan2(tan.y,tan.x))
    svc.box((x,y,4.18),(w+.11,w*.86+.11,.055),'WhiteCap',atan2(tan.y,tan.x))
    svc.box((x,y,4.07),(w*.66,w*.55,.20),'Vent',atan2(tan.y,tan.x))
# Subtle round ventilation caps near the roof edges, as overhead photograph.
for e,t in [(5,.58),(1,.31)]:
    p=Plane(svc,e,t)
    a=p.at(0,-.55,3.89);b=p.at(0,-.55,4.15)
    svc.rod(a,b,.30,'Trim',12)
    svc.rod(p.at(0,-.55,4.13),p.at(0,-.55,4.205),.37,'WhiteCap',12)
obs.append(svc.emit())

# Entry is on right/end edge 2 → 3. Broad closed sectional shutter with
# robust concrete surround, slim flat eave and a dark surround; no interior.
GE=2;GT=.53;GW=7.65
gate=Mesh('P68B_ClosedGate')
p=Plane(gate,GE,GT)
p.box(0,.085,1.73,GW+.24,.16,3.25,'Shadow')
p.box(0,.18,1.72,GW,.13,3.15,'Gate')
for j in range(23):
    z=.235+j*.134
    p.box(0,.26,z,GW-.075,.052,.044,'GateSlat')
for u in (-GW*.5,GW*.5):
    p.box(u,.19,1.76,.17,.22,3.25,'DarkTrim')
    p.box(u+( .23 if u>0 else -.23),.18,1.75,.28,.41,3.33,'Concrete')
p.box(0,.24,3.34,GW+.71,.43,.20,'Concrete')
p.box(0,.28,.085,GW+.13,.42,.13,'Rubber')
# Two slender bump guards, actual closed gate remains an impenetrable shell.
for u in (-GW*.5-.19,GW*.5+.19):
    p.rod((u,.65,.02),(u,.65,.94),.07,'Metal')
obs.append(gate.emit())
eave=Mesh('P68B_GateEave')
p=Plane(eave,GE,GT)
p.box(0,.44,3.62,GW+1.25,1.05,.20,'Trim')
p.box(0,.46,3.745,GW+1.27,1.08,.055,'WhiteCap')
p.box(0,.95,3.55,GW+1.24,.11,.21,'DarkTrim')
obs.append(eave.emit())

# Grade-safe visual approach: real declining surface to the gate without
# cutting the existing terrain/roads. Outer lip has a modest return to grade.
ramp=Mesh('P68B_EntrySlope')
p=Plane(ramp,GE,GT);W=GW+.56
p.wedge(-W/2,W/2,.27,5.75,-.018,.035,.36,'Asphalt')
p.wedge(-W/2,W/2,5.75,7.30,-.018,.36,.025,'Asphalt')
obs.append(ramp.emit())
ret=Mesh('P68B_ApproachWalls')
p=Plane(ret,GE,GT)
for s in (-1,1):
    u0=s*(W/2+.18)-.19;u1=s*(W/2+.18)+.19
    p.wedge(u0,u1,.14,5.70,-.018,1.12,.52,'Concrete')
    p.wedge(u0,u1,5.70,7.30,-.018,.52,.06,'Concrete')
    # Slightly lighter metal/concrete cap seated on the sloped dividing wall.
    q0=p.at(u0-.025,.14,1.12);q1=p.at(u1+.025,.14,1.12)
    q2=p.at(u1+.025,5.70,.52);q3=p.at(u0-.025,5.70,.52)
    ret.face([q3,q2,q1,q0],'WhiteCap')
    q0=p.at(u0-.025,5.70,.52);q1=p.at(u1+.025,5.70,.52)
    q2=p.at(u1+.025,7.30,.06);q3=p.at(u0-.025,7.30,.06)
    ret.face([q3,q2,q1,q0],'WhiteCap')
obs.append(ret.emit())

# Weld coincident points, recalculate outward-facing normals and assert that
# the shell itself has only manifold edges. Gates intentionally stay shut.
for o in obs:
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.00005);bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
from collections import Counter
shellobj=obs[0];counts=Counter(tuple(sorted((v,w))) for f in shellobj.data.polygons for v,w in zip(f.vertices,list(f.vertices)[1:]+list(f.vertices)[:1]))
assert all(v==2 for v in counts.values()),'The exterior shell must be manifold and without holes'
for p0 in RING:assert any(abs(v.co.x-p0[0])<.0001 and abs(v.co.y-p0[1])<.0001 for v in shellobj.data.vertices)
SC['Asset']='Шахтёров 68Б, external closed parking, one metre per unit, pivot per KMC1'
SC['NoInterior']=True
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art/Blender/Parking68B.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in obs:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(DST/'Parking68B.fbx'),use_selection=True,object_types={'MESH'},
    apply_unit_scale=True,axis_forward='-Z',axis_up='Y',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
bounds=[tuple(o.matrix_world@Vector(v)) for o in obs for v in o.bound_box]
bb=[[min(v[i] for v in bounds) for i in (0,1,2)],[max(v[i] for v in bounds) for i in (0,1,2)]]
tri=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs)

# Unity URP material remap with exact deterministic GUIDs.
template=Path('/Users/beconchik_228/Evolution-Git/Game/Assets/City/Buildings/School34')
mat_text=(template/'Materials/S95_Asphalt34.mat').read_text()
fbx_text=(template/'School34.fbx.meta').read_text()
tex_meta=(template/'S95_Asphalt34.png.meta').read_text()
meta_t=(template/'Materials/S95_Asphalt34.mat.meta').read_text()
ids={}
for k,(rgb,rough,metal,tex) in PALETTE.items():
    name='P68B_'+k
    if not any(MATS[k] in list(o.data.materials) for o in obs):continue
    mid=guid(name+'.mat');ids[name]=mid;t=mat_text.replace('S95_Asphalt34',name)
    if tex:
        tid=guid(name+'.png');t=t.replace('d1616f756d904f33955fd8994b2e390f',tid)
        (DST/(name+'.png.meta')).write_text(re.sub(r'^guid: [0-9a-f]+','guid: '+tid,tex_meta,flags=re.M));clr=(1,1,1)
    else:
        t=t.replace('{fileID: 2800000, guid: d1616f756d904f33955fd8994b2e390f, type: 3}','{fileID: 0}');clr=rgb
    for field in ('_BaseColor','_Color'):
        t=re.sub(r'- '+field+r': \{[^}]+\}',f'- {field}: {{r: {clr[0]:.6f}, g: {clr[1]:.6f}, b: {clr[2]:.6f}, a: 1}}',t)
    t=re.sub(r'- _Metallic: .+',f'- _Metallic: {metal}',t)
    t=re.sub(r'- _Smoothness: .+',f'- _Smoothness: {1-rough:.3f}',t)
    (DST/'Materials'/(name+'.mat')).write_text(t)
    (DST/'Materials'/(name+'.mat.meta')).write_text(re.sub(r'^guid: [0-9a-f]+','guid: '+mid,meta_t,flags=re.M))
fbxguid=guid('Parking68B.fbx')
remaps='  externalObjects:\n'+''.join('  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n      name: '+n+'\n    second: {fileID: 2100000, guid: '+g+', type: 2}\n' for n,g in ids.items())
ft=re.sub(r'^guid: [0-9a-f]+','guid: '+fbxguid,fbx_text,flags=re.M)
ft=re.sub(r'  externalObjects:\n.*?(?=  materials:)',remaps,ft,flags=re.S)
ft=re.sub(r'  importAnimation: \d+', '  importAnimation: 0',ft)
(DST/'Parking68B.fbx.meta').write_text(ft)
for name,path in [('Parking68B',DST.parent/'Parking68B.meta'),('Materials',DST/'Materials.meta')]:
    path.write_text('fileFormatVersion: 2\nguid: '+guid(name+' folder')+'\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
info={'id':DATA['id'],'pivot':DATA['pivot'],'ring':RING,'mesh_count':len(obs),'triangles':tri,'bounds':bb,
      'gate_edge':GE,'gate_t':GT,'gate_width':GW,'gate_center':edge(GE,GT)[0],'closed_shell':True,
      'materials':ids,'fbx_guid':fbxguid}
(OUT/'asset_info.json').write_text(json.dumps(info,indent=2))
print('P68B_EXPORT',json.dumps(info),flush=True)

# Render external reference views only; never save preview plane/weather/camera
# into the actual game asset.
SC.render.engine='CYCLES';SC.cycles.samples=10;SC.cycles.use_denoising=True
SC.render.resolution_percentage=100
SC.world=bpy.data.worlds.new('Preview daylight');SC.world.use_nodes=True
SC.world.node_tree.nodes['Background'].inputs[0].default_value=(.63,.73,.83,1)
SC.world.node_tree.nodes['Background'].inputs[1].default_value=.55
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(.57,-.41,-.5);sun.data.energy=2.9;sun.data.angle=.13
bpy.ops.mesh.primitive_plane_add(size=160,location=(0,0,-.025));plane=bpy.context.object;plane.data.materials.append(MATS['Asphalt'])
def render(name,eye,target,ortho=None,res=(1400,900),lens=35):
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    SC.camera=cam;cam.data.lens=lens
    if ortho:cam.data.type='ORTHO';cam.data.ortho_scale=ortho
    SC.render.resolution_x,SC.render.resolution_y=res;SC.render.filepath=str(OUT/name)
    bpy.ops.render.render(write_still=True);bpy.data.objects.remove(cam,do_unlink=True)
render('01_overhead.png',(0,0,75),(0,0,0),58,(1100,1100))
p=Plane(gate,2,GT)
render('02_entry.png',p.at(3.2,15,2.9),p.at(0,0,1.7),None,(1400,900),34)
render('03_south_facade.png',(5,-40,4.0),(3,-15,2.2),None,(1400,900),38)
render('04_oblique.png',(47,-48,32),(0,0,0),65,(1400,900))
bpy.data.objects.remove(sun,do_unlink=True);bpy.data.objects.remove(plane,do_unlink=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(DST/'Parking68B.fbx'))
im=[o for o in SC.objects if o.type=='MESH'];vv=[tuple(o.matrix_world@Vector(p)) for o in im for p in o.bound_box]
dims=[max(v[i] for v in vv)-min(v[i] for v in vv) for i in (0,1,2)]
orig=[bb[1][i]-bb[0][i] for i in (0,1,2)];err=max(abs(a-b) for a,b in zip(dims,orig))
assert len(im)==info['mesh_count'] and err<.02,(dims,orig,len(im))
used={m.name.split('.')[0] for o in im for m in o.data.materials};assert set(ids)<=used
info['roundtrip']={'dimensions_m':dims,'max_error_m':err,'mesh_count':len(im),'all_materials':True}
(OUT/'asset_info.json').write_text(json.dumps(info,indent=2));print('P68B_ROUNDTRIP_PASS',info['roundtrip'],flush=True)
