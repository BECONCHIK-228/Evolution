"""Reconstruct Kemerovo, Avrory 4 and kindergarten 14 (Avrory 4A).
Exact KMC1 rings, metre units, Unity yaw zero, Blender XY = Unity XZ.
Run: Blender -b -t 2 -P Tools/City/aurora4_14.py -- [preview]
Public photographs are references only; textures and lettering are original geometry.
"""
from pathlib import Path
import math,random,json,sys
from math import sin,cos,pi,hypot
import bpy,numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parents[2]
DATA=json.loads(Path(__file__).with_name('aurora4_14_geometry.json').read_text())
OUT=ROOT/'Game/Assets/City/Buildings'
SHARED=OUT/'AuroraShared';SHARED.mkdir(parents=True,exist_ok=True)
PREVIEW=ROOT.parent/'previews';PREVIEW.mkdir(parents=True,exist_ok=True)
random.seed(414)
PALETTE=[
 ('A4_GrayBrick','938f86','brick',.88,0,(1.04,.544)),
 ('A4_RedBrick','a85b42','brick',.86,0,(1.04,.544)),
 ('A4_Plaster','c4c0b9','plaster',.80,0,(2,2)),
 ('A4_BlueBase','6d7880','plaster',.86,0,(2,2)),
 ('KG14_Pink','d1b3c5','plaster',.86,0,(2,2)),
 ('KG14_Yellow','e9dfa2','plaster',.86,0,(2,2)),
 ('KG14_Plenth','b795b7','plaster',.86,0,(2,2)),
 ('Aur_Concrete','b8b2a5','plaster',.88,0,(2,2)),
 ('Aur_White','e8e5de',None,.54,0,(1,1)),
 ('Aur_Roof','676b70','roof',.88,0,(3,3)),
 ('Aur_Metal','8b969b',None,.47,.35,(1,1)),
 ('Aur_Dark','27363a',None,.64,.20,(1,1)),
 ('Aur_Glass','7f949e',None,.25,.19,(1,1)),
 ('Aur_GlassDark','55646f',None,.31,.16,(1,1)),
 ('Aur_GlassLight','adb8ba',None,.39,.08,(1,1)),
 ('Aur_Asphalt','5e6263','asphalt',.92,0,(3,3)),
 ('Aur_Gravel','86857e','asphalt',.94,0,(2,2)),
 ('Aur_Pavers','aaa6a0','pavers',.88,0,(1.2,1.2)),
 ('Aur_Wood','bba267','plaster',.82,0,(1,1)),
 ('Aur_Fence','243932',None,.53,.27,(1,1)),
 ('Aur_Copper','92503b',None,.59,.22,(1,1)),
 ('Aur_Red','b63b40',None,.60,0,(1,1)),
 ('Aur_Yellow','e6b83d',None,.55,0,(1,1)),
 ('Aur_Green','328552',None,.56,0,(1,1)),
 ('Aur_Blue','3475ae',None,.52,0,(1,1)),
 ('Aur_Violet','7d4ca5',None,.56,0,(1,1)),
 ('Aur_Orange','e18a3d',None,.55,0,(1,1)),
 ('Aur_Grass','6a8a43','plaster',.92,0,(2,2)),
 ('Aur_RedSign','8d3344',None,.62,0,(1,1)),
 ('Aur_Collision','777777',None,.95,0,(1,1))]
RGB={k:tuple(v/255 for v in bytes.fromhex(c)) for k,c,*_ in PALETTE}
UV={k:tile for k,c,t,r,m,tile in PALETTE}
MATS={}; GROUPS={}; TEXTS=[]; HIDDEN=[]; SCENE=None; NAME=''; rng=np.random.default_rng(414)
def prepare_materials():
    # 5 shared repeating procedural detail maps. No reference photo pixels.
    n=1024;y,x=np.mgrid[:n,:n];u=x/n;v=y/n
    noise=rng.normal(0,.028,(n,n))
    brick_cols,brick_rows=4,8
    bx=(u*brick_cols+(np.floor(v*brick_rows)%2)*.5)%1;by=(v*brick_rows)%1
    mortar=(bx<.023)|(bx>.977)|(by<.045)|(by>.955)
    brick=0.88+noise+.025*np.sin(23*u)+.014*np.cos(17*v)
    brick[mortar]=.59+noise[mortar]*.42
    plaster=.94+noise*.39+.004*np.sin(2*pi*(3*u+2*v))+.003*np.cos(2*pi*7*v)
    roof=.89+noise*.9
    roof[(u*5)%1<.014] *=.81; roof[(v*4)%1<.012]*=.82
    asphalt=.89+noise*.95+.004*np.sin(2*pi*(7*u+3*v))
    pavers=.9+noise*.75
    pavers[((u*6)%1<.025)|((v*6)%1<.025)]*=.72
    maps=dict(brick=brick,plaster=plaster,roof=roof,asphalt=asphalt,pavers=pavers)
    for k,data in maps.items():
        path=SHARED/(k+'.png')
        if not path.exists():
            rgba=np.ones((n,n,4),dtype=np.float32);rgba[:,:,:3]=np.clip(data[:,:,None],0,1)
            img=bpy.data.images.new('Aurora_'+k,n,n);img.pixels.foreach_set(rgba.ravel());img.filepath_raw=str(path);img.file_format='PNG';img.save()
    for k,c,tex,rough,metal,tile in PALETTE:
        col=tuple(a**2.2 for a in RGB[k])
        m=bpy.data.materials.new(k);m.diffuse_color=(*col,1);m.use_nodes=True
        nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color
        p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
        if tex:
            t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(SHARED/(tex+'.png')),check_existing=True)
            t.image.pack();t.extension='REPEAT'
            mul=nt.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[1].default_value=m.diffuse_color
            nt.links.new(t.outputs['Color'],mul.inputs[2]);nt.links.new(mul.outputs[0],p.inputs['Base Color'])
            bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22 if tex=='brick' else .10
            bump.inputs['Distance'].default_value=.012 if tex=='brick' else .002
            nt.links.new(t.outputs['Color'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],p.inputs['Normal'])
        MATS[k]=m
    (SHARED/'palette.json').write_text(json.dumps(PALETTE,indent=2))
def fresh(name):
    global SCENE,NAME,GROUPS,TEXTS,HIDDEN,MATS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    NAME=name;SCENE=bpy.context.scene;GROUPS={};TEXTS=[];HIDDEN=[];MATS={}
    prepare_materials()
def face(g,pts,k):
    vs,fs,ms=GROUPS.setdefault(g,([],[],[]))
    f=tuple(range(len(vs),len(vs)+len(pts)));vs.extend([tuple(map(float,p)) for p in pts]);fs.append(f);ms.append(k)
def box(g,c,w,d,h,k,a=0):
    if min(w,d,h)<=1e-5:return
    x,z,y=c;ca,sa=cos(a),sin(a)
    q=[(x+u*w/2*ca-v*d/2*sa,z+u*w/2*sa+v*d/2*ca,y+t*h/2) for t in [-1,1] for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(g,[q[i] for i in f],k)
def rod(g,a,b,width,k):
    va,vb=Vector(a),Vector(b);t=vb-va
    if t.length<.0001:return
    t.normalize();u=t.orthogonal().normalized()*width/2;v=t.cross(u).normalized()*width/2
    pts=[c+du*u+dv*v for c in [va,vb] for du,dv in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(g,[pts[i] for i in f],k)
def area(r):return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(r,r[1:]+r[:1]))/2
def polygon(g,r,y,k,up=True):
    r=list(r)
    if area(r)<0:r=r[::-1]
    uv=[Vector((x,z,0)) for x,z in r]
    for t in tessellate_polygon([uv]):
        pts=[(uv[p].x,uv[p].y,y) if isinstance(p,int) else (p.x,p.y,y) for p in t]
        if ((Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[2])-Vector(pts[0])).z>0)!=up: pts.reverse()
        face(g,pts,k)
def shell(g,r,h,k,roof='Aur_Roof',base=0):
    q=list(r)
    if area(q)<0:q.reverse()
    for a,b in zip(q,q[1:]+q[:1]):
        face(g,[(a[0],a[1],base),(b[0],b[1],base),(b[0],b[1],h),(a[0],a[1],h)],k)
    polygon(g,q,h,roof);polygon(g,q,base,k,False)
def inside(p,r):
    x,z=p
    return sum((a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0] for a,b in zip(r,r[1:]+r[:1]))%2==1
def dist_edge(p,a,b):
    v=Vector(b)-Vector(a);c=Vector(p)-Vector(a);t=max(0,min(1,c.dot(v)/v.length_squared))
    return (c-v*t).length,t
class Wall:
    def __init__(self,a,b,sign):
        self.a=Vector(a);d=Vector(b)-self.a;self.L=d.length;self.t=d.normalized()
        self.n=Vector((self.t.y,-self.t.x))*sign
    def point(self,u,d,y):
        p=self.a+self.t*u+self.n*d;return (p.x,p.y,y)
    def plate(self,g,u,d,y,w,t,h,k):box(g,self.point(u,d,y),w,t,h,k,math.atan2(self.t.y,self.t.x))
    def panel(self,g,u,y,w,h,k,d=.014):
        q=[self.point(u+q*w/2,d,y+r*h/2) for q,r in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        # ensure normal faces outward
        if Vector((Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0]))[:2]).dot(self.n)<0:q.reverse()
        face(g,q,k)
    def bar(self,g,u0,d0,y0,u1,d1,y1,w,k):rod(g,self.point(u0,d0,y0),self.point(u1,d1,y1),w,k)
def walls(r):return [Wall(a,b,1 if area(r)>0 else -1) for a,b in zip(r,r[1:]+r[:1])]
def frame(w,g,u,y,bw,bh,near,d=.055,panes=4,glass=None,transom=True):
    glass=glass or random.choice(['Aur_Glass','Aur_Glass','Aur_Glass','Aur_GlassDark','Aur_GlassLight'])
    if near:
        w.plate(g,u,d,y,bw+.13,.09,bh+.13,'Aur_Dark')
        w.plate(g,u,d+.055,y,bw,.035,bh,glass)
        for s in [-1,1]:
            w.plate(g,u+s*(bw/2-.038),d+.09,y,.076,.065,bh,'Aur_White')
            w.plate(g,u,d+.09,y+s*(bh/2-.037),bw,.065,.074,'Aur_White')
        for j in range(1,panes):w.plate(g,u+bw*(j/panes-.5),d+.10,y,.055,.05,bh,'Aur_White')
        if transom:w.plate(g,u,d+.101,y+bh*.215,bw,.052,.065,'Aur_White')
        w.plate(g,u,d+.13,y-bh/2-.065,bw+.20,.30,.075,'Aur_Concrete')
    else:
        w.panel(g,u,y,bw+.05,bh+.05,'Aur_White',d)
        w.panel(g,u,y,bw-.10,bh-.10,glass,d+.004)
        if panes>=3:w.panel(g,u,y,.05,bh,'Aur_White',d+.01)
def round_window(w,g,u,h,r,near,d=.08):
    n=28 if near else 12
    pts=[w.point(u+r*cos(2*pi*i/n),d,h+r*sin(2*pi*i/n)) for i in range(n)]
    if Vector((Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[2])-Vector(pts[0]))[:2]).dot(w.n)<0:pts.reverse()
    face(g,pts,'Aur_Glass')
    for i in range(n):
        a,b=2*pi*i/n,2*pi*(i+1)/n
        w.bar(g,u+r*cos(a),d+.048,h+r*sin(a),u+r*cos(b),d+.048,h+r*sin(b),.085,'Aur_White')
    if near:
        w.bar(g,u-r+.06,d+.05,h,u+r-.06,d+.05,h,.075,'Aur_White')
        w.bar(g,u,d+.05,h-r+.06,u,d+.05,h+r-.06,.075,'Aur_White')
def railing(w,g,u0,u1,d0,d1,y0,y1,near,k='Aur_Copper',count=None):
    if near:
        n=count or max(2,math.ceil(hypot(u1-u0,d1-d0)/.42))
        for i in range(n+1):
            t=i/n;u=u0+(u1-u0)*t;d=d0+(d1-d0)*t;y=y0+(y1-y0)*t
            w.bar(g,u,d,y,u,d,y+.91,.042,k)
        w.bar(g,u0,d0,y0+.91,u1,d1,y1+.91,.05,k)
        w.bar(g,u0,d0,y0+.18,u1,d1,y1+.18,.034,k)
    else:w.bar(g,u0,d0,y0+.86,u1,d1,y1+.86,.08,k)
def step_entry(w,g,u,near,collision=False,kind='KG',rise=.82,depth=2.0,width=2.3):
    key='Aur_Collision' if collision else 'Aur_Concrete'
    n=math.ceil(rise/.16);tread=depth/n;step=rise/n
    # actual solid individual step boxes with exact rise and no sloping phantom.
    for i in range(n):
        h=(i+1)*step;d=depth+.72-i*tread-tread/2
        w.plate(g,u,d,h*.5,width,tread+.008,h,key)
    w.plate(g,u,.40,rise*.5,width,.86,rise,key)
    if not collision and near:
        for i in [-1,1]:railing(w,g,u+i*(width/2-.04),u+i*(width/2-.04),.82,depth+.72,rise,0,True)
def ramp(w,g,u0,u1,d,width,rise,near,collision=False):
    key='Aur_Collision' if collision else 'Aur_Concrete'
    q=[w.point(u0,d-width/2,0),w.point(u1,d-width/2,rise),w.point(u1,d+width/2,rise),w.point(u0,d+width/2,0)]
    if (Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0])).z<0:q.reverse()
    face(g,q,key)
    for i in range(4):
        a,b=q[i-1],q[i];face(g,[a,b,(b[0],b[1],0),(a[0],a[1],0)],key)
    if near and not collision:
        for s in [-1,1]:railing(w,g,u0,u1,d+s*(width/2-.03),d+s*(width/2-.03),0,rise,True)
def text(w,g,label,u,h,width,height,k,d=.12,font=None):
    # Vector lettering, not a crop of a photographed sign.
    curve=bpy.data.curves.new('Aurora_text','FONT');curve.body=label;curve.align_x='CENTER';curve.align_y='CENTER'
    curve.extrude=.010 if g.startswith('Near_') and height>.25 else 0;curve.bevel_depth=0;curve.resolution_u=2;curve.size=1
    font=font or '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    try:curve.font=bpy.data.fonts.load(font,check_existing=True)
    except:pass
    ob=bpy.data.objects.new(g+'_Text',curve);SCENE.collection.objects.link(ob)
    ob.data.materials.append(MATS[k]);bpy.context.view_layer.update()
    dx,dz=ob.dimensions.x,ob.dimensions.y
    ob.scale=(width/max(dx,.001),height/max(dz,.001),1)
    # local +X = horizontal along visible facade; local +Y = vertical;
    # normal must face outward, so choose correct tangent orientation.
    view_t=Vector((w.n.y,-w.n.x))
    # right for viewer is +cross(up,look); X towards -n_y,+n_x
    xdir=Vector((-w.n.y,w.n.x,0));ydir=Vector((0,0,1));zdir=xdir.cross(ydir)
    from mathutils import Matrix
    ob.rotation_euler=Matrix((xdir,ydir,zdir)).transposed().to_euler()
    ob.location=w.point(u,d,h)
    TEXTS.append((ob,g))
def text_group_convert():
    for ob,g in list(TEXTS):
        bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.object.convert(target='MESH');ob=bpy.context.object
        me=ob.data
        for p in me.polygons:
            pts=[tuple(ob.matrix_world@me.vertices[i].co) for i in p.vertices]
            ma=me.materials[p.material_index].name
            face(g,pts,ma)
        bpy.data.objects.remove(ob,do_unlink=True)
    TEXTS.clear()
def build_objects():
    text_group_convert()
    for g,(vs,fs,ms) in GROUPS.items():
        if not fs:continue
        mesh=bpy.data.meshes.new(g);mesh.from_pydata(vs,[],fs);mesh.update()
        sl=list(dict.fromkeys(ms))
        for k in sl:mesh.materials.append(MATS[k])
        uv=mesh.uv_layers.new(name='Metres')
        for f,k in zip(mesh.polygons,ms):
            f.material_index=sl.index(k);w,d=UV[k]
            ax=max(range(3),key=lambda j:abs(f.normal[j]))
            # brick U follows actual facade tangent, continuous along each face.
            a=Vector(f.normal);h=Vector((a.y,-a.x,0))
            if h.length>1e-6:h.normalize()
            for li,vi in zip(f.loop_indices,f.vertices):
                x,z,y=vs[vi]
                if ax==2:val=(x/w,z/d)
                else:val=((Vector((x,z,y)).dot(h))/w,y/d)
                uv.data[li].uv=val
        ob=bpy.data.objects.new(g,mesh);SCENE.collection.objects.link(ob)
def export(name):
    build_objects()
    dest=OUT/name;dest.mkdir(exist_ok=True,parents=True)
    # All geometry groups exported; assembler binds LOD0/LOD1 and collision-only layers.
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=str(dest/(name+'.fbx')),object_types={'MESH'},
        axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
    info={}
    for o in SCENE.objects:
        if o.type=='MESH':
            o.data.calc_loop_triangles();info[o.name]={'triangles':len(o.data.loop_triangles),'vertices':len(o.data.vertices),'materials':len(o.data.materials)}
    (dest/'MeshInventory.json').write_text(json.dumps(info,indent=2))
    print(name,'inventory', {prefix:sum(v['triangles'] for k,v in info.items() if k.startswith(prefix)) for prefix in ['Near_','Far_','Collision_']},flush=True)
    # Editable scene shows only LOD0; collision and far objects remain in source.
    for o in SCENE.objects:
        if o.name.startswith(('Far_','Collision_')):o.hide_render=True;o.hide_set(True)
    bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art/Blender'/(name+'.blend')))
def preview(name,eye,target,lens=45,res=(1280,760)):
    w=bpy.data.worlds.new('Aurora preview sky');w.use_nodes=True;w.node_tree.nodes.get('Background').inputs[0].default_value=(.68,.78,.96,1);w.node_tree.nodes.get('Background').inputs[1].default_value=.7;SCENE.world=w
    bpy.ops.mesh.primitive_plane_add(size=350,location=(0,0,-.045));p=bpy.context.object;p.data.materials.append(MATS['Aur_Grass'])
    bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(.65,-.42,-.38);sun.data.energy=2.5;sun.data.angle=.13
    bpy.ops.object.camera_add();cam=bpy.context.object;SCENE.camera=cam;cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
    SCENE.render.engine='CYCLES';SCENE.cycles.samples=6;SCENE.cycles.use_denoising=True
    SCENE.render.threads_mode='FIXED';SCENE.render.threads=2
    SCENE.render.resolution_percentage=100;SCENE.render.resolution_x,SCENE.render.resolution_y=res;SCENE.render.filepath=str(PREVIEW/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    for o in [p,sun,cam]:bpy.data.objects.remove(o,do_unlink=True)
def facade_KG(r):
    h=7.15
    W=walls(r)
    for near in (True,False):
        pre='Near_' if near else 'Far_';body=pre+'KG_Shell';windows=pre+'KG_Windows';roof=pre+'KG_Roof';details=pre+'KG_Entrances'
        shell(body,r,h,'KG14_Pink')
        for i,w in enumerate(W):
            L=w.L
            w.panel(body,L/2,.45,L,.90,'KG14_Plenth',.018)
            w.plate(roof,L/2,.025,h+.13,L+.15,.18,.27,'Aur_Concrete')
            if i==8: # Actual central gable and circular window, east face from main gate.
                w.panel(body,L/2,3.79,L-2.2,5.75,'KG14_Yellow',.022)
                # shallow gabled decorative parapet on centre, flat usable roof behind
                q=[w.point(L*.27,0,h),w.point(L*.73,0,h),w.point(L*.50,0,h+.64)]
                face(roof,q,'KG14_Pink');face(roof,[w.point(L*.27,-.23,h),w.point(L*.50,-.23,h+.64),w.point(L*.73,-.23,h)],'KG14_Pink')
                for t in [(L*.27,h,L*.50,h+.64),(L*.50,h+.64,L*.73,h)]:w.bar(roof,t[0],.02,t[1],t[2],.02,t[3],.09,'Aur_Metal')
                for u in [L*.19,L*.81]:
                    frame(w,windows,u,2.07,3.7,1.56,near,panes=4)
                    frame(w,windows,u,5.02,3.7,1.49,near,panes=4)
                for u in [L*.355,L*.645]:frame(w,windows,u,5.08,1.65,1.44,near,panes=2)
                frame(w,windows,L*.5,4.0,1.25,1.38,near,panes=2)
                frame(w,windows,L*.5,5.65,1.05,1.24,near,panes=2)
                round_window(w,windows,L*.5,7.05,.48,near)
                # central four-part, glazed main door with separate low vestibule and awnings
                u=L*.5
                w.plate(details,u,.08,1.17,4.0,.13,2.27,'Aur_Dark')
                for j in range(4):
                    uu=u+(j-1.5)*.98
                    w.plate(details,uu,.19,1.53,.91,.08,1.41,'Aur_GlassLight')
                    w.plate(details,uu,.203,.39,.91,.10,.72,'Aur_White')
                    w.plate(details,uu-.45,.26,1.17,.055,.065,2.14,'Aur_White')
                    if near:w.plate(details,uu+.31,.28,1.05,.06,.12,.19,'Aur_Metal')
                for hh in [.045,2.24]:w.plate(details,u,.27,hh,4.04,.07,.07,'Aur_White')
                w.plate(details,u,1.05,2.99,5.0,2.05,.27,'Aur_White')
                w.plate(details,u,.59,3.55,9.3,1.28,.25,'Aur_White')
                for s in [-1,1]:
                    w.plate(details,u+s*4.2,1.10,1.78,.13,.13,3.55,'Aur_Metal')
                    w.plate(details,u+s*2.48,.06,1.42,.83,.08,.56,'Aur_RedSign')
                    w.plate(details,u+s*3.48,.32,1.61,.95,.08,2.8,'Aur_GlassLight')
                    if near:
                        text(w,pre+'KG_Lettering','РАДУЖНАЯ КАРУСЕЛЬ',u+s*2.48,1.43,.74,.075,'Aur_White',.121)
                        text(w,pre+'KG_Lettering','ДЕТСКИЙ САД № 14',u+s*2.48,1.57,.69,.08,'Aur_White',.121)
                    step_entry(w,details,u+s*4.2,near,rise=.65,width=1.5,depth=1.55)
                ramp(w,details,u+7.6,u+3.45,1.25,1.15,.62,near)
                ramp(w,details,u-7.6,u-3.45,1.25,1.15,.62,near)
                if near:
                    for s in [-1,1]:
                        step_entry(w,'Collision_KG_Entries',u+s*4.2,True,True,rise=.65,width=1.5,depth=1.55)
                    ramp(w,'Collision_KG_Entries',u+7.6,u+3.45,1.25,1.15,.62,True,True)
                    ramp(w,'Collision_KG_Entries',u-7.6,u-3.45,1.25,1.15,.62,True,True)
                if near:
                    w.plate(details,u,1.92,.025,5.2,2.3,.05,'Aur_Concrete')
                    w.bar(details,u,.9,3.70,u,.9,4.65,.045,'Aur_Metal')
                    # entrance flag, no copied image
                    for j,k in enumerate(['Aur_Red','Aur_Blue','Aur_White']):w.panel(details,u+.52,4.05+j*.19,1.05,.19,k,1.01)
                continue
            if L>7:
                margin=.9 if L<20 else 1.15
                w.panel(body,L/2,3.78,L-2*margin,5.74,'KG14_Yellow',.022)
                # Wide classroom windows, narrower utility bays at actual inner returns
                n=max(1,round((L-1.7)/4.3));pitch=(L-2*margin)/n
                for j in range(n):
                    u=margin+(j+.5)*pitch
                    width=min(3.55,pitch-.62)
                    for fh in [2.05,5.05]:
                        skip=(i in (1,7,10) and j==0 and fh<3)
                        if skip:continue
                        if i==6 and j==0 and fh>3:width=min(width,3.28)
                        frame(w,windows,u,fh,width,1.46,near,panes=4 if width>2.65 else 2)
                if i in (1,7,10):
                    u=margin+pitch/2
                    w.plate(details,u,.055,1.80,1.48,.12,2.12,'Aur_Dark')
                    w.plate(details,u,.15,1.88,1.35,.07,1.94,'Aur_White')
                    frame(w,details,u,2.23,1.13,1.22,near,d=.19,panes=2)
                    w.plate(details,u,1.1,3.1,3.45,2.15,.25,'Aur_White')
                    w.plate(details,u+1.25,1.51,1.60,.11,.11,3.2,'Aur_Metal')
                    step_entry(w,details,u,near,rise=.78,depth=1.9,width=1.75)
                    if near:step_entry(w,'Collision_KG_Entries',u,True,True,rise=.78,depth=1.9,width=1.75)
                if i==6: # exact colorful current sign on the south-east side wall.
                    u=L*.34;label1='РАДУЖНАЯ';label2='КАРУСЕЛЬ';colors=['Aur_Red','Aur_Orange','Aur_Yellow','Aur_Green','Aur_Blue','Aur_Violet']
                    letterw=.57;front=.075
                    for txt,start in [(label1,u-4.9),(label2,u+1.7)]:
                        for j,ch in enumerate(txt):
                            text(w,pre+'KG_Lettering',ch,start+j*letterw,6.53,letterw*.91,.60,colors[j%len(colors)],front)
                    text(w,pre+'KG_Lettering','ДЕТСКИЙ',u-2.9,7.0,2.5,.29,'Aur_Blue',front)
                    text(w,pre+'KG_Lettering','САД',u+3.3,7.0,1.04,.29,'Aur_Blue',front)
                    # Multi-colour carousel tent emblem from exact facade photo.
                    for j,k in enumerate(colors):
                        v0=u-.86+j*.285;v1=v0+.285
                        face(pre+'KG_Lettering',[w.point(u,.11,7.04),w.point(v0,.11,6.52),w.point(v1,.11,6.52)],k)
                        w.plate(pre+'KG_Lettering',(v0+v1)/2,.125,6.41,.25,.035,.15,k)
                    w.bar(pre+'KG_Lettering',u-.86,.126,6.33,u+.85,.126,6.33,.045,'Aur_White')
            if near and L>12:
                for u in [L*.15,L*.85]:
                    w.plate(roof,u,.06,h-.44,.34,.11,.32,'Aur_Metal')
                    for j in range(4):w.plate(roof,u,.12,h-.55+j*.065,.29,.04,.027,'Aur_Dark')
                # Downpipe at one actual exterior edge, avoids windows/door.
                w.bar(details,L-.32,.12,.22,L-.32,.12,h-.09,.09,'Aur_Metal')
        # Vents and drain curbs on flat roof observed in aerial.
        rnd=random.Random(310)
        for j in range(22 if near else 10):
            for attempt in range(100):
                x,z=rnd.uniform(-25,25),rnd.uniform(-25,25)
                if inside((x,z),r) and min(dist_edge((x,z),a,b)[0] for a,b in zip(r,r[1:]+r[:1]))>2:break
            width=.65 if j%4 else 1.3
            box(roof,(x,z,h+.24),width,.65,.48,'Aur_Metal')
            box(roof,(x,z,h+.50),width+.15,.82,.08,'Aur_Concrete')
    shell('Collision_KG_Shell',r,h,'Aur_Collision','Aur_Collision')
def ribbon(group,pts,width,k,y=.045,edge=False):
    if len(pts)<2:return
    q=[Vector(p) for p in pts];left=[];right=[]
    for i,p in enumerate(q):
        a=(q[max(0,i-1)]-p).normalized() if i else (p-q[1]).normalized()
        b=(q[min(i+1,len(q)-1)]-p).normalized() if i<len(q)-1 else (p-q[i-1]).normalized()
        if i==len(q)-1:b=-a
        t=(-a+b).normalized()
        if t.length<.05:t=b
        n=Vector((-t.y,t.x))
        left.append(tuple(p+n*width/2));right.append(tuple(p-n*width/2))
    r=left+right[::-1]
    if abs(area(r))>.02:polygon(group,r,y,k)
    if edge:
        for side in [left,right]:
            for a,b in zip(side,side[1:]):
                w=Wall(a,b,1)
                w.plate(group,w.L/2,0,y+.045,w.L,.10,.10,'Aur_Concrete')
def strip_ring(group,r,k,y=.035,near=True):
    ws=walls(r);outer=[]
    for i,p in enumerate(r):
        na=ws[i-1].n;nb=ws[i].n;v=(na+nb)
        denom=max(.25,1+na.dot(nb))
        pt=Vector(p)+v*2.15/denom
        outer.append(tuple(pt))
    for i in range(len(r)):
        j=(i+1)%len(r)
        pts=[r[i],r[j],outer[j],outer[i]]
        if area(pts)<0:pts.reverse()
        polygon(group,pts,y,k)
        if near:
            w=Wall(outer[i],outer[j],1);w.plate(group,w.L/2,0,y+.035,w.L+.02,.11,.08,'Aur_Concrete')
    return outer
def ring_ornament(w,g,u,h,r,near,d=0):
    n=10 if near else 6
    for i in range(n):
        a,b=2*pi*i/n,2*pi*(i+1)/n
        pts=[w.point(u+rad*cos(t),d,h+rad*sin(t)) for rad,t in [(r-.025,a),(r+.025,a),(r+.025,b),(r-.025,b)]]
        face(g,pts,'Aur_Fence');face(g,[w.point(u+rad*cos(t),d+.006,h+rad*sin(t)) for rad,t in [(r-.025,b),(r+.025,b),(r+.025,a),(r-.025,a)]],'Aur_Fence')
def fence_section(w,g,lo,hi,near,gate=False):
    L=hi-lo
    if L<.02:return
    n=max(1,math.ceil(L/(2.25 if near else 4.5)));s=L/n
    for i in range(n+1):
        u=lo+i*s
        yy=1.63 if not gate else 1.65+.42*sin(pi*(u-lo)/L)
        w.plate(g,u,0,yy*.5,.087,.085,yy,'Aur_Fence')
    if gate:
        # exact arched leaf tops, larger circle motif, two small rows.
        for j in range(2):
            a=lo+L*j/2;b=lo+L*(j+1)/2
            for k in range(12 if near else 6):
                t0=k/(12 if near else 6);t1=(k+1)/(12 if near else 6)
                h0=1.55+.45*sin(pi*t0);h1=1.55+.45*sin(pi*t1)
                w.bar(g,a+(b-a)*t0,0,h0,a+(b-a)*t1,0,h1,.058,'Aur_Fence')
            for k in range(5 if near else 2):
                u=a+(k+1)/(6 if near else 3)*(b-a);f=(u-a)/(b-a)
                top=1.55+.45*sin(pi*f);w.plate(g,u,0,top*.5,.045,.045,top,'Aur_Fence')
            ring_ornament(w,g,(a+b)/2,.72,.44,near)
            if near:
                for k in range(6):ring_ornament(w,g,a+(k+.5)*(b-a)/6,1.30,.125,True)
        for h in [.18,1.16,1.44]:w.plate(g,(lo+hi)/2,0,h,L,.058,.048,'Aur_Fence')
    else:
        for h in [.16,1.04,1.36,1.60]:w.plate(g,(lo+hi)/2,0,h,L,.048,.045,'Aur_Fence')
        for i in range(n):
            l=lo+i*s
            bars=8 if near else 3
            for j in range(1,bars+1):
                u=l+j*s/(bars+1)
                w.plate(g,u,0,.81,.039,.037,1.58,'Aur_Fence')
            if near:
                for j in range(6):ring_ornament(w,g,l+(j+.5)*s/6,1.20,min(.145,s/13.4),True)
def rect_by(c,t,n,w,d,forward=0):
    return [tuple(Vector(c)+t*u*w/2+n*(v*d/2+forward)) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def shelter(g,c,t,n,near):
    # Six-colour timber veranda with dark-red/green corrugated gable roof, as
    # photographed on this campus. Verandas follow the roof marks in satellite.
    a=math.atan2(t.y,t.x);p=Vector(c);w=5.5;d=4.5;wall=1.80;ridge=3.12
    def P(u,v,h):q=p+t*u+n*v;return (q.x,q.y,h)
    box(g,P(0,0,.075),w,d,.15,'Aur_Concrete',a)
    for u in [-w/2+.1,w/2-.1]:
        for v in [-d/2+.1,d/2-.1]:box(g,P(u,v,wall*.5),.13,.13,wall,'Aur_Wood',a)
    for u in [-w/2+.1,w/2-.1]:
        for j in range(3):box(g,P(u,-d/2+(j+.5)*d/3,.68),.085,d/3-.055,1.14,['Aur_Green','Aur_Yellow','Aur_Red'][j],a)
    for j in range(4):box(g,P(-w/2+(j+.5)*w/4,-d/2+.08,.73),w/4-.045,.09,1.28,['Aur_Red','Aur_Yellow','Aur_Green','Aur_Blue'][j],a)
    # roof ridge along long axis; narrow alternating stripes run along slopes
    roofw=w+.52;roofD=d+.48;nstripe=12 if near else 5
    for j in range(nstripe):
        ua=-roofw*.5+j*roofw/nstripe;ub=-roofw*.5+(j+1)*roofw/nstripe
        for s in [-1,1]:
            q=[P(ua,0,ridge),P(ub,0,ridge),P(ub,s*roofD/2,wall+.02),P(ua,s*roofD/2,wall+.02)]
            if (Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0])).z<0:q.reverse()
            face(g,q,'Aur_Red' if j%3==0 else 'Aur_Green')
        if near:
            for s in [-1,1]:rod(g,P(ua,0,ridge+.015),P(ua,s*roofD/2,wall+.04),.025,'Aur_Metal')
    for s in [-1,1]:
        face(g,[P(s*w/2,-d/2,wall),P(s*w/2,d/2,wall),P(s*w/2,0,ridge-.10)],'Aur_GlassLight')
    if near:
        for i in range(3):box(g,P(-1.9+i*.65,-1.7,.50),.61,.36,.065,'Aur_Wood',a)
    return w,d
def play_slide(g,c,t,n,near):
    p=Vector(c);a=math.atan2(t.y,t.x)
    def P(u,v,h):q=p+t*u+n*v;return(q.x,q.y,h)
    for u in [-.58,.58]:
        for v in [-.55,.55]:box(g,P(u,v,.92),.105,.105,1.82,'Aur_Wood',a)
    box(g,P(0,0,1.15),1.25,1.22,.11,'Aur_Wood',a)
    for s in [-1,1]:
        rod(g,P(s*.52,-.65,1.20),P(s*.52,-2.14,.12),.065,'Aur_Red')
        rod(g,P(s*.52,.66,1.19),P(s*.52,2.7,.19),.08,'Aur_Blue')
        rod(g,P(s*.55,.66,1.58),P(s*.55,.66,1.20),.06,'Aur_Yellow')
    for j in range(6 if near else 3):
        q=j/(5 if near else 2);rod(g,P(-.52,-2.05+q*1.35,.17+q*.96),P(.52,-2.05+q*1.35,.17+q*.96),.07,'Aur_Metal')
    face(g,[P(-.52,.62,1.22),P(.52,.62,1.22),P(.52,2.7,.20),P(-.52,2.7,.20)],'Aur_Red')
    if near:
        for s in [-1,1]:face(g,[P(s*.52,.62,1.22),P(s*.52,2.70,.20),P(s*.52,2.70,.36),P(s*.52,.62,1.40)],'Aur_Red')
def seesaw(g,c,t,n,near):
    p=Vector(c);a=math.atan2(t.y,t.x)
    def P(u,v,h):q=p+t*u+n*v;return(q.x,q.y,h)
    box(g,P(0,0,.34),.22,.70,.68,'Aur_Yellow',a);box(g,P(0,0,.68),3.7,.16,.12,'Aur_Wood',a)
    for s in [-1,1]:
        box(g,P(s*1.58,0,.79),.39,.38,.085,'Aur_Red',a)
        if near:
            rod(g,P(s*1.25,-.17,.77),P(s*1.25,-.17,1.12),.043,'Aur_Orange')
            rod(g,P(s*1.25,.17,.77),P(s*1.25,.17,1.12),.043,'Aur_Orange')
            rod(g,P(s*1.25,-.17,1.12),P(s*1.25,.17,1.12),.043,'Aur_Orange')
def sandbox(g,c,t,n,near):
    a=math.atan2(t.y,t.x);p=Vector(c)
    for s in [-1,1]:
        q=p+t*s*1.40;box(g,(q.x,q.y,.22),.15,2.8,.44,'Aur_Yellow' if s>0 else 'Aur_Green',a)
        q=p+n*s*1.40;box(g,(q.x,q.y,.22),2.8,.15,.44,'Aur_Red' if s>0 else 'Aur_Blue',a)
    polygon(g,rect_by(p,t,n,2.64,2.64),.10,'Aur_Wood')
def tree_playhouse(g,c,t,n,near):
    # Fir-tree silhouette canopy visible in the recent gate photo.
    p=Vector(c);a=math.atan2(t.y,t.x)
    def P(u,v,h):q=p+t*u+n*v;return(q.x,q.y,h)
    for u in [-.65,.65]:
        for v in [-.55,.55]:box(g,P(u,v,1.05),.13,.13,2.10,'Aur_Wood',a)
    outline=[(-1.30,1.55),(-.91,2.10),(-.98,2.10),(-.55,2.58),(-.61,2.58),(0,3.15),(.61,2.58),(.55,2.58),(.98,2.10),(.91,2.10),(1.30,1.55)]
    for s in [-1,1]:
        q=[P(u,s*.63,h) for u,h in outline]
        inner=[P(u,s*.58,h) for u,h in outline]
        uv=[Vector((u,h,0)) for u,h in outline]
        for tri in tessellate_polygon([uv]):
            ids=[v if isinstance(v,int) else min(range(len(uv)),key=lambda i:(uv[i]-v).length_squared) for v in tri]
            fa=[q[v] for v in ids];fb=[inner[v] for v in ids]
            if Vector((Vector(fa[1])-Vector(fa[0])).cross(Vector(fa[2])-Vector(fa[0]))[:2]).dot(n*s)<0:fa.reverse();fb.reverse()
            face(g,fa,'Aur_Green');face(g,fb[::-1],'Aur_Green')
        for i in range(len(q)):
            j=(i+1)%len(q);face(g,[q[i],q[j],inner[j],inner[i]],'Aur_Green')
    for i in range(3):box(g,P(0,-.55+i*.55,1.53),2.40,.54,.07,'Aur_Green',a)
    box(g,P(0,-.64,.42),1.3,.085,.68,'Aur_Green',a)
def site_KG(r,pivot):
    conv=lambda p:(p[0]-pivot[0],p[1]-pivot[2]);site=DATA['site'];F=[conv(p) for p in site['fence']]
    fw=walls(F);center=Vector((0,0));huts=[];plants=[]
    # Fit the twelve verified shed centers within the fenced parcel. Satellite
    # roof parallax is compensated only at the two close boundary cases.
    for i,p in enumerate(site['huts']):
        q=Vector(conv(p));e=min(range(len(fw)),key=lambda j:dist_edge(q,tuple(fw[j].a),tuple(fw[j].a+fw[j].t*fw[j].L))[0])
        w=fw[e];inn=-w.n
        for j in range(30):
            if all(inside(c,F) for c in rect_by(q,w.t,inn,6.12,5.10)):break
            q+=inn*.22
        if not all(inside(c,F) for c in rect_by(q,w.t,inn,6.12,5.10)):
            q=Vector(conv(p))+inn*3.4
        huts.append((q,w.t,inn))
    gate=conv(site['gate']['center']);service=conv(site['service']['center'])
    main=[gate,conv((787.5,1922.8)),conv((778.2,1924.5)),conv((766.0,1925.1))]
    driveway=[service,conv((706.7,1960.5)),conv((717.8,1956.7)),conv((728.4,1957.1)),conv((748.0,1953.2)),conv((765.1,1942.8)),conv((777.0,1936.2)),conv((785.0,1925.0))]
    connections=[]
    def segment_distance(q,route):
        return min(dist_edge(q,a,b)[0] for a,b in zip(route,route[1:]))
    def road_clear(pad):
        for route,radius in [(main,1.32),(driveway,1.63)]:
            for a,b in zip(route,route[1:]):
                a,b=Vector(a),Vector(b)
                for j in range(max(2,math.ceil((b-a).length/.48)) + 1):
                    q=a.lerp(b,j/max(2,math.ceil((b-a).length/.48)))
                    if inside(q,pad) or min(dist_edge(q,u,v)[0] for u,v in zip(pad,pad[1:]+pad[:1]))<radius+.12:return False
        return True
    for near in (True,False):
        pre='Near_' if near else 'Far_';fenceG=pre+'KG_Fence';ground=pre+'KG_SitePaving';playG=pre+'KG_Playground'
        walkOuter=strip_ring(ground,r,'Aur_Asphalt',near=near)
        ribbon(ground,main,2.65,'Aur_Asphalt',.055,near)
        ribbon(ground,driveway,3.25,'Aur_Asphalt',.052,near)
        for i,w in enumerate(fw):
            split=[0,w.L]
            spec=site['gate'] if site['gate']['edge']==i else (site['service'] if site['service']['edge']==i else None)
            gatewidth=0
            if spec:
                u=(Vector(conv(spec['center']))-w.a).dot(w.t)
                gatewidth=spec['width'];split=[0,max(0,u-gatewidth/2),min(w.L,u+gatewidth/2),w.L]
            for j,(lo,hi) in enumerate(zip(split,split[1:])):
                fence_section(w,fenceG,lo,hi,near,gate=spec is not None and j==1)
            if near:
                # One simple physical panel strip per side, not thousands of ring colliders.
                w.plate('Collision_KG_Fence',w.L/2,0,.81,w.L,.10,1.62,'Aur_Collision')
        for i,(q,t,n) in enumerate(huts):
            # Leave open front toward the internal play area; pad corners clipped
            # conservatively rather than crossing any fence or building.
            d=11.0;wpad=9.5;shift=2.0
            pad=rect_by(q,t,n,wpad,d,shift)
            while d>5.1 and (not all(inside(c,F) and not inside(c,r) for c in pad) or not road_clear(pad)):
                d-=.32;wpad=max(6.0,wpad-.18)
                pad=rect_by(q,t,n,wpad,d,shift)
            if all(inside(c,F) and not inside(c,r) for c in pad):
                # Connect every isolated play plot to asphalt circuit / drive,
                # using nearest unobstructed line and preserving other verandas.
                start=q+n*(d*.5+shift-.20)
                candidates=[]
                for route in [walkOuter+walkOuter[:1],main,driveway]:
                    for a,b in zip(route,route[1:]):
                        dist,t0=dist_edge(start,a,b)
                        dest=Vector(a).lerp(Vector(b),t0)
                        candidates.append((dist,dest))
                for dist,dest in sorted(candidates,key=lambda v:v[0]):
                    cut=False
                    for j in range(max(2,math.ceil(dist/.42))+1):
                        sample=start.lerp(dest,j/max(2,math.ceil(dist/.42)))
                        if not inside(sample,F) or inside(sample,r) or any((sample-other).length<3.30 for k,(other,_,__) in enumerate(huts) if k!=i):
                            cut=True;break
                    if cut:continue
                    if dist>.35:
                        ribbon(ground,[tuple(start),tuple(dest)],1.35,'Aur_Asphalt',.048,near)
                        if near:ribbon('Collision_KG_Paving',[tuple(start),tuple(dest)],1.35,'Aur_Collision',.048)
                    if near:connections.append({'hut':i+1,'from':list(start),'to':list(dest),'length':dist})
                    break
                polygon(ground,pad,.036,'Aur_Gravel')
                if near:
                    for side,(a,b) in enumerate(zip(pad,pad[1:]+pad[:1])):
                        w=Wall(a,b,1);w.plate(ground,w.L*.5,0,.065,w.L,.10,.13,'Aur_Concrete')
                if near:
                    # hedge placements are short reused existing plant instances.
                    a,b=Vector(pad[0]),Vector(pad[3]);p=(a+b)*.5
                    tangent=(b-a).normalized()
                    plants.append({'kind':'Hedge','x':float(p.x),'z':float(p.y),'yaw':float(math.degrees(math.atan2(-tangent.y,tangent.x))),'width':round(min(4,(b-a).length-.2),2),'depth':.72,'height':.68})
            shelter(playG,q,t,n,near)
            eq=q+n*4.45
            if inside(eq,F) and not inside(eq,r) and min(dist_edge(eq,a,b)[0] for a,b in zip(r,r[1:]+r[:1]))>3.1:
                if i in (0,4,8):sandbox(playG,eq,t,n,near)
                elif i in (2,6,9):seesaw(playG,eq,t,n,near)
                else:play_slide(playG,eq,t,n,near)
            if near:
                a=math.atan2(t.y,t.x)
                # The actual roof/bench shelter is walkable under its roof, use
                # only base and back/side walls as physical meshes.
                box('Collision_KG_Play',(q.x,q.y,.075),5.5,4.5,.15,'Aur_Collision',a)
                p=q-n*2.17
                box('Collision_KG_Play',(p.x,p.y,.68),5.5,.10,1.36,'Aur_Collision',a)
                for s in [-1,1]:
                    p=q+t*s*2.70
                    box('Collision_KG_Play',(p.x,p.y,.60),.10,4.5,1.20,'Aur_Collision',a)
        # Recognizable entrance-side playground pieces from gallery 2,5,7 and 1.
        east=Vector(conv((778.2,1924.5)))
        for p in [Vector(conv((774.0,1931.8))),Vector(conv((776.0,1916.7)))]:
            tree_playhouse(playG,p,Vector((0,1)),Vector((-1,0)),near)
        seesaw(playG,Vector(conv((769.0,1909.9))),Vector((0,1)),Vector((-1,0)),near)
        if near:
            ribbon('Collision_KG_Paving',main,2.65,'Aur_Collision',.055)
            ribbon('Collision_KG_Paving',driveway,3.25,'Aur_Collision',.052)
            strip_ring('Collision_KG_Paving',r,'Aur_Collision',.035,False)
    # Actual larger trees along site perimeter from satellite and 2025 panorama.
    # Shared existing vegetation only, not a bespoke 4K texture per tree.
    for px,py,height in [(412,554,7.5),(420,652,7.2),(531,431,7.5),(648,394,7.5),(879,517,7.5),(967,550,7.3),(1100,590,7.6),(648,900,7.5),(825,968,7.5),(514,880,7.4)]:
        rr=6378137;ml=111320*cos(math.radians(55.387))
        x0=rr*math.radians(86.11745);y0=rr*math.log(math.tan(pi/4+math.radians(55.40425)/2))
        lo=math.degrees((x0-210+px*.3)/rr);la=math.degrees(2*math.atan(math.exp((y0+210-py*.3)/rr))-pi/2)
        q=Vector(conv(((lo-86.106)*ml,(la-55.387)*111320)))
        for k in range(9):
            if inside(q,F):break
            q=q.lerp(center,.08)
        if inside(q,F) and not inside(q,r) and min((q-a).length for a,_,_ in huts)>4.8 and min(dist_edge(q,a,b)[0] for a,b in zip(r,r[1:]+r[:1]))>3.4:
            plants.append({'kind':'Birch','x':q.x,'z':q.y,'yaw':float((px+py)%360),'width':4.4,'depth':4.0,'height':height})
    (OUT/'Aurora14'/'SiteLayout.json').write_text(json.dumps({'pivot':pivot,'fence':site['fence'],'gate':site['gate'],'service':site['service'],'huts':[{'position':[float(q.x+pivot[0]),float(q.y+pivot[2])], 'tangent':[float(t.x),float(t.y)],'inward':[float(n.x),float(n.y)]} for q,t,n in huts],'approach':[list(p) for p in main],'serviceDrive':[list(p) for p in driveway],'connections':connections},indent=2))
    (OUT/'Aurora14'/'Vegetation.json').write_text(json.dumps({'plants':plants},indent=2))
    print('KG14 huts',len(huts),'connections',len(connections),'reused plants',len(plants),'gate',gate,service,flush=True)
def facade_A4(r):
    W=walls(r);height=28.65;floors=10;pitch=2.72
    entries={15,20,21}
    for near in (True,False):
        pre='Near_' if near else 'Far_';body=pre+'A4_Shell';windows=pre+'A4_Facades';roof=pre+'A4_Roof';details=pre+'A4_Entries'
        shell(body,r,height,'A4_GrayBrick')
        for i,w in enumerate(W):
            L=w.L
            if L<.6:continue
            w.panel(body,L/2,.67,L,1.34,'A4_BlueBase',.022)
            w.plate(body,L/2,.06,1.34,L+.02,.17,.11,'Aur_Concrete')
            w.plate(roof,L/2,.02,height+.20,L+.06,.19,.40,'A4_GrayBrick')
            if L<2.8:continue
            n=max(1,round((L-.3)/3.45));ismain=i in entries
            if ismain and n%2==0:n+=1
            bay=L/n
            mid=(n-1)//2
            for j in range(n):
                u=(j+.5)*bay
                # deep red-brick vertical bays between grey loggia towers.
                stair=ismain and j==mid
                red=not stair and (j%3==1 or (i in [7,15,20,21] and j%4==0))
                balcony=not stair and not red and bay>2.45
                if red:w.panel(body,u,14.95,min(1.94,bay*.65),27.15,'A4_RedBrick',.018)
                elif stair:
                    w.plate(body,u,.17,15.10,bay-.20,.34,27.3,'A4_GrayBrick')
                    # rounded roof opening in prominent stair tower.
                    w.plate(roof,u,.17,height+.82,bay+.02,.34,1.75,'A4_GrayBrick')
                    for s in [-1,1]:
                        w.plate(roof,u+s*(bay*.50-.12),.17,height+1.55,.23,.38,1.1,'A4_GrayBrick')
                    round_window(w,roof,u,height+.77,min(.66,bay*.24),near,.37)
                for f in range(floors):
                    y=2.28+f*pitch
                    if f==0 and stair:continue
                    if stair:
                        for s in [-1,1]:frame(w,windows,u+s*bay*.20,y+.18,min(.78,bay*.35),.60,near,.38,1,glass='Aur_GlassDark',transom=False)
                    elif balcony and f>=1:
                        # photo's projecting grey brick balcony bands with glazing
                        # and occasional individual open/smoked sashes.
                        bw=bay-.29;d=.64 if i in [3,7,15,20,21] else .38
                        if f in (1,9) or (j+f)%7==0:d+=.25
                        if not near:
                            w.panel(windows,u,y-.72,bw,.71,'A4_GrayBrick',d)
                            w.panel(windows,u,y+.23,bw,1.25,'Aur_Glass',d+.01)
                            w.panel(windows,u,y+.25,.055,1.28,'Aur_White',d+.018)
                            w.panel(windows,u,y-1.11,bw,.18,'Aur_Concrete',d+.02)
                            for s in [-1,1]:
                                w.plate(windows,u+s*(bw/2-.08),d*.5,y,.13,d+.06,2.1,'A4_GrayBrick')
                            continue
                        w.plate(windows,u,d*.52,y-1.11,bw,d+.06,.23,'Aur_Concrete')
                        w.plate(windows,u,d,y-.72,bw,.14,.71,'A4_GrayBrick')
                        w.plate(windows,u,d,y+.23,bw,.08,1.25,random.choice(['Aur_Glass','Aur_GlassDark','Aur_GlassLight']))
                        for s in [-1,1]:w.plate(windows,u+s*(bw/2-.08),d*.55,y,.15,d+.07,2.14,'A4_GrayBrick')
                        if near:
                            for q in range(5):w.plate(windows,u+(q/4-.5)*(bw-.14),d+.09,y+.25,.055,.07,1.28,'Aur_White')
                            for yy in [y-.40,y+.86]:w.plate(windows,u,d+.09,yy,bw,.07,.07,'Aur_White')
                            if f in [1,9]:
                                w.plate(windows,u,d+.09,y+.24,bw,.065,.060,'Aur_White')
                                for s in [-1,1]:w.plate(windows,u+s*(bw/2-.075),d*.58,y+.24,.060,d+.06,1.24,'Aur_GlassLight')
                        if near and f in (1,6,9):w.plate(windows,u,d+.12,y+.91,bw+.13,.22,.11,'Aur_Metal')
                    else:
                        bw=min(bay-.44,2.30) if not red else min(1.47,bay-.35)
                        frame(w,windows,u,y,bw,1.32 if not red else 1.43,near,.092,panes=3 if bw>1.8 else 2,transom=False)
            # Original striking south-end elliptical side infills (street view).
            if i==21:
                midu=L*.5;ys=8.0;ye=25.8
                for s in [-1,1]:
                    uc=midu+s*4.8
                    end=uc+s*4.05
                    arc=[]
                    count=24 if near else 12
                    for k in range(count+1):
                        t=k/count;yy=ys+(ye-ys)*t
                        uu=uc+s*3.25*sin(pi*t)
                        arc.append((uu,yy))
                    for (aa,bb),(cc,dd) in zip(arc,arc[1:]):
                        q=[w.point(aa,.72,bb),w.point(end,.72,bb),w.point(end,.72,dd),w.point(cc,.72,dd)]
                        if Vector((Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0]))[:2]).dot(w.n)<0:q.reverse()
                        face(windows,q,'A4_Plaster')
                        if near:w.bar(windows,aa,.80,bb,cc,.80,dd,.09,'Aur_Metal')
            if ismain:
                # Actual entrances open into a short exterior landing. Interior
                # intentionally not invented; original source has no interiors.
                u=(mid+.5)*bay;rise=.86
                w.plate(details,u,.25,rise+1.02,1.52,.16,2.04,'Aur_Dark')
                w.plate(details,u,.36,rise+1.03,1.33,.08,2.0,'Aur_Dark')
                w.plate(details,u,.41,rise+1.48,.96,.04,.32,'Aur_GlassDark')
                if near:w.plate(details,u+.52,.45,rise+.98,.06,.10,.19,'Aur_Metal')
                for s in [-1,1]:
                    w.plate(details,u+s*1.36,1.03,(rise+2.7)*.5,.21,2.02,rise+2.7,'A4_GrayBrick')
                    w.plate(details,u+s*1.25,1.02,.52,.33,1.89,1.04,'A4_GrayBrick')
                # grey sheet metal sloping shelter, observed exact side walls.
                q=[w.point(u-1.46,.025,rise+2.75),w.point(u+1.46,.025,rise+2.75),w.point(u+1.46,2.10,rise+2.29),w.point(u-1.46,2.10,rise+2.29)]
                if (Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0])).z<0:q.reverse()
                face(details,q,'Aur_Metal')
                w.plate(details,u,2.10,rise+2.19,2.99,.11,.22,'Aur_Metal')
                w.plate(details,u,.78,rise*.5,2.53,1.57,rise,'Aur_Concrete')
                # Actual staircase extends out from canopy, with blue-gray rails,
                # not an inaccessible block; add red cheek plates.
                nstep=6;run=1.92
                for st in range(nstep):
                    d=1.57+run-(st+.5)*run/nstep;h=rise*(st+1)/nstep
                    w.plate(details,u,d,h*.5,2.2,run/nstep+.012,h,'Aur_Concrete')
                    if near:w.plate('Collision_A4_Entries',u,d,h*.5,2.2,run/nstep+.012,h,'Aur_Collision')
                for s in [-1,1]:
                    railing(w,details,u+s*1.15,u+s*1.15,1.56,1.56+run,rise,0,near,'Aur_Metal')
                    w.bar(details,u+s*1.15,1.56,rise+.05,u+s*1.15,1.56+run,.045,.13,'A4_RedBrick')
                if near:
                    w.plate('Collision_A4_Entries',u,.78,rise*.5,2.53,1.57,rise,'Aur_Collision')
                    w.plate(details,u,2.18,rise+2.18,1.04,.05,.31,'Aur_Blue')
                    text(w,pre+'A4_Address','АВРОРЫ 4',u,rise+2.18,.92,.19,'Aur_White',2.22)
            if near and L>12:
                for u in [L*.06,L*.94]:w.bar(details,u,.13,.23,u,.13,height-.15,.095,'Aur_Metal')
        rnd=random.Random(44)
        for j in range(10 if near else 5):
            for attempt in range(200):
                x,z=rnd.uniform(min(p[0] for p in r),max(p[0] for p in r)),rnd.uniform(min(p[1] for p in r),max(p[1] for p in r))
                if inside((x,z),r) and min(dist_edge((x,z),a,b)[0] for a,b in zip(r,r[1:]+r[:1]))>2:break
            box(roof,(x,z,height+.62),1.26,.84,1.24,'A4_GrayBrick');box(roof,(x,z,height+1.27),1.48,1.07,.15,'Aur_Metal')
    shell('Collision_A4_Shell',r,height,'Aur_Collision','Aur_Collision')
def run():
    record=DATA['194199488512'];r=[tuple(p) for p in record['rings'][0]]
    if 'only4' not in sys.argv:
        fresh('Aurora14');facade_KG(r);site_KG(r,record['pivot']);export('Aurora14')
        if 'preview' in sys.argv:
            preview('KG14_aerial',(125,-80,105),(3,0,1),43)
            preview('KG14_gate',(66,-7,7),(27,1,3.8),39)
            preview('KG14_sign',(49,-40,6),(15,-17,4.3),45)
    if 'only14' not in sys.argv:
        record=DATA['89918318592'];r=[tuple(p) for p in record['rings'][0]]
        fresh('Aurora4');facade_A4(r);export('Aurora4')
        if 'preview' in sys.argv:
            preview('Aurora4_street',(-98,-70,24),(0,0,13),37)
            preview('Aurora4_north',(-75,69,20),(0,4,14),37)
if __name__=='__main__':run()
