"""Detailed exterior of проспект Шахтёров, 68А, Kemerovo.
Native Blender source and deterministic export. Exact nine-vertex KMC1 footprint.
X is world X, D is minus world Z, Z is height; Unity rotation is zero.
No panorama textures or inferred interiors. Residential and service entrance details are exterior only.
"""
from pathlib import Path
import math,random,json,sys
from math import sin,cos,pi,hypot
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs'/'Shakhterov68A';OUT.mkdir(parents=True,exist_ok=True)
DATA=json.loads(Path(__file__).with_name('shakhterov68a_footprint.json').read_text())
RING=[tuple(v) for v in DATA['local']]
FIRST=3.45;PITCH=2.95;HEIGHT=30.02;FLOORS=9
# The overhead image shows a true transverse pedestrian portal near the elbow.
# Approximate 9.38 m from the inner turn; marked map coordinates are not survey-level.
ARCH_BACK=9.38;ARCH_WIDTH=4.60;ARCH_HEIGHT=3.35
bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE=bpy.context.scene
random.seed(6801)
RNG=np.random.default_rng(6801)
MATS={}; PALETTE=[]; UVSIZE={}
GROUPS={}
def shade(k,code,rough=.7,metal=0,tile=None):
    rgb=[v/255 for v in bytes.fromhex(code)]
    m=bpy.data.materials.new('S68A_'+k)
    m.diffuse_color=(*(v**2.2 for v in rgb),1)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    MATS[k]=m
    PALETTE.append([m.name,rgb,rough,metal,bool(tile)])
    if not tile: return
    w,h,nx,ny=tile; UVSIZE[k]=w,h
    size=512
    y,x=np.mgrid[:size,:size]; u=x*nx/size; v=y*ny/size
    quiet=k in ('Wall','LightWall','Plinth','Mustard','BasePlinth','GrayBand')
    noise=RNG.normal(0,.026 if quiet else .022,x.shape)
    multiplier=RNG.uniform(.96 if quiet else .91,1.04 if quiet else 1.08,(ny,nx))[v.astype(int),u.astype(int)]
    col=(multiplier+noise)[:,:,None]*rgb
    if k=='Glazing':
        sky=.72+.27*y/size+.05*np.sin(x/size*23+y/size*8)
        col=(sky+noise*.4)[:,:,None]*rgb
        reflections=((x/size*8)%1<.52)&((y/size*6)%1<.22)
        col[reflections]*=.77
    elif nx>1:
        seam=(u%1<(.009 if quiet else .014)*nx/w)|(v%1<(.009 if quiet else .014)*ny/h)
        col[seam]=np.clip(col[seam]*.57+.12,0,1)
    rgba=np.ones((size,size,4),np.float32);rgba[:,:,:3]=np.clip(col,0,1)
    img=bpy.data.images.new(m.name,size,size)
    img.pixels.foreach_set(rgba.ravel());img.filepath_raw=str(OUT/(m.name+'.png'))
    img.file_format='PNG';img.save();img.pack()
    tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img
    m.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
for args in [
 ('Wall','c5c3b6',.84,0,(3,3,1,1)),('LightWall','e3e1d6',.82,0,(3,3,1,1)),
 ('Mustard','bfa04d',.82,0,(3,3,1,1)),('Plinth','b5a170',.84,0,(2,1.6,1,1)),
 ('BasePlinth','b29b8c',.85),('GrayBand','b8b8b1',.84),('Roof','686e76',.88),
 ('Vent','c9c6b6',.85),('WhiteFrame','e7e7e1',.46),('Silver','b5b9b8',.39,.24),
 ('Glazing','86a1af',.28,.15,(5,6,1,1)),('DarkGlass','5e7684',.32,.2),
 ('Curtain','b4bdb7',.65),('Opaque','8e989c',.66),('Shadow','383c3e',.9),
 ('Concrete','aaa49a',.88),('Paving','a29382',.9,0,(2.4,1.6,8,6)),
 ('Steel','717c7c',.47,.36),('Door','455b61',.5),('BrownShutter','55453b',.76),
 ('RedStep','a16756',.82),('RedRail','a32c32',.52,.25),('Ivory','f2ebd6',.72),
 ('Green','26843e',.43),('DeepGreen','427348',.58),('RedSign','b91f24',.58),
 ('OzonBlue','2860da',.50),('Gasket','354247',.78),('Weathered','a9a092',.78),
 ('BowOchre','b89d60',.81),('StairCore','c1a060',.8),('EntryPeach','bc9e82',.82),('Burgundy','783a40',.82)]:shade(*args)
def face(group,points,k):
    vs,fs,ms=GROUPS.setdefault(group,([],[],[]))
    fs.append(tuple(range(len(vs),len(vs)+len(points))))
    vs.extend((float(x),float(-d),float(z)) for x,d,z in points)
    ms.append(k)
def box(group,x,d,z,w,t,h,k,angle=0):
    if min(w,t,h)<=0:return
    ca,sa=cos(angle),sin(angle)
    pts=[(x+i*w*ca/2-j*t*sa/2,d+i*w*sa/2+j*t*ca/2,z+l*h/2)
         for l in (-1,1) for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]]
    for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(group,[pts[i] for i in f],k)
def plane(group,x,d,angle):
    def part(u,y,z,w,t,h,k):
        box(group,x+u*cos(angle)-y*sin(angle),d+u*sin(angle)+y*cos(angle),z,w,t,h,k,angle)
    return part
def build_meshes():
    for k,(vs,fs,ms) in GROUPS.items():
        mesh=bpy.data.meshes.new(k);mesh.from_pydata(vs,[],fs);mesh.update()
        slots=list(dict.fromkeys(ms))
        for mat in slots:mesh.materials.append(MATS[mat])
        uv=mesh.uv_layers.new(name='Metres')
        for f,mat in zip(mesh.polygons,ms):
            f.material_index=slots.index(mat)
            w,h=UVSIZE.get(mat,(1,1))
            axis=max(range(3),key=lambda j:abs(f.normal[j]))
            for li,vi in zip(f.loop_indices,f.vertices):
                x,y,z=vs[vi]
                uv.data[li].uv=((y if axis==0 else x)/w,(y if axis==2 else z)/h)
        o=bpy.data.objects.new('S68A_'+k,mesh);SCENE.collection.objects.link(o)
def preview(filename,eye,target,lens=40,samples=6,res=(1100,620)):
    world=bpy.data.worlds.new('Preview sky');world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs[0].default_value=(.64,.77,.94,1)
    world.node_tree.nodes.get('Background').inputs[1].default_value=.5;SCENE.world=world
    bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,-.045))
    plane_obj=bpy.context.object;plane_obj.data.materials.append(MATS['Concrete'])
    bpy.ops.object.light_add(type='SUN');sun=bpy.context.object
    sun.rotation_euler=(.65,-.48,-.38);sun.data.energy=2.6;sun.data.angle=.13
    bpy.ops.object.camera_add();cam=bpy.context.object;SCENE.camera=cam
    cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
    SCENE.render.engine='CYCLES';SCENE.cycles.samples=samples;SCENE.cycles.use_denoising=True
    SCENE.render.resolution_percentage=100;SCENE.render.resolution_x,SCENE.render.resolution_y=res
    SCENE.render.filepath=str(OUT/filename)
    bpy.ops.render.render(write_still=True)
    for o in (cam,sun,plane_obj):bpy.data.objects.remove(o,do_unlink=True)

def window(p,u,z,w=1.48,h=1.57):
    # Independent sash, mullion, reveal and sill, with restrained shades of glazing.
    p(u,.034,z,w+.14,.065,h+.13,'Shadow')
    p(u,.073,z,w,.049,h,'Glazing' if random.random()<.66 else random.choice(['DarkGlass','Curtain','Opaque']))
    for side in (-1,1):
        p(u+side*(w*.5-.035),.124,z,.071,.11,h,'WhiteFrame')
        p(u,.124,z+side*(h*.5-.034),w,.11,.068,'WhiteFrame')
    p(u,.128,z,.064,.11,h,'WhiteFrame')
    p(u,.17,z-h*.5-.07,w+.22,.31,.095,'Silver')
    # A minority of housings and curtains, typical lived-in residential façades.
    if random.random()<.055:
        p(u+.35,.28,z-h*.55-.28,.65,.38,.43,'Ivory')
        p(u+.35,.493,z-h*.55-.28,.48,.024,.27,'Opaque')

TEXTS=[]
FONTS={}
def letter(text,x,d,z,w,h,k,angle=0,font='Arial Bold'):
    if font not in FONTS:
        path=Path('/System/Library/Fonts/Supplemental')/(font+'.ttf')
        if not path.exists():path=Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
        FONTS[font]=bpy.data.fonts.load(str(path))
    cu=bpy.data.curves.new('Label '+text,'FONT');cu.body=text;cu.font=FONTS[font]
    cu.align_x='CENTER';cu.align_y='CENTER';cu.resolution_u=4;cu.extrude=.009
    obj=bpy.data.objects.new(text,cu);SCENE.collection.objects.link(obj)
    bpy.context.view_layer.update()
    low,high=map(Vector,(obj.bound_box[0],obj.bound_box[6]))
    mid=(low+high)*.5
    # Maintain recognizable letter shapes. Banners may be slightly extended horizontally
    # (as on actual fascia signs), but never squash/widen glyphs just to fill a panel.
    natural_w=max(.001,high.x-low.x);natural_h=max(.001,high.y-low.y)
    sy=min(h/natural_h,w/natural_w*1.12)
    sx=min(w/natural_w,sy*1.35)
    obj.scale=(sx,sy,1)
    obj.rotation_euler=(pi/2,0,-angle)
    obj.location=(x-mid.x*obj.scale.x*cos(angle),-d+mid.x*obj.scale.x*sin(angle),z-mid.y*obj.scale.y)
    cu.materials.append(MATS[k]);TEXTS.append(obj)

def prism(group,points,bottom,top,mat):
    pts=list(points)
    clean=[]
    for p in pts:
        if not clean or math.dist(clean[-1],p)>.002:clean.append(p)
    if len(clean)>2 and math.dist(clean[0],clean[-1])<.002:clean.pop()
    if len(clean)<3:return
    area=sum(x*clean[(i+1)%len(clean)][1]-d*clean[(i+1)%len(clean)][0] for i,(x,d) in enumerate(clean))
    if abs(area)<.005:return
    if area>0:clean.reverse()
    face(group,[(x,d,top) for x,d in clean],mat)
    face(group,[(x,d,bottom) for x,d in clean[::-1]],mat)
    for a,b in zip(clean,clean[1:]+clean[:1]):
        face(group,[(a[0],a[1],bottom),(b[0],b[1],bottom),(b[0],b[1],top),(a[0],a[1],top)],mat)
def rod(group,a,b,r,mat):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized();u=axis.orthogonal().normalized()*r;v=axis.cross(u)
    arr=[u*cos(2*pi*i/8)+v*sin(2*pi*i/8) for i in range(8)]
    for i,k in enumerate(arr):
        j=arr[i-1]
        face(group,[a+k,a+j,b+j,b+k],mat)
    face(group,[a+k for k in arr],mat)
    face(group,[b+k for k in arr[::-1]],mat)

def edge_pose(edge,t):
    a,b=RING[edge],RING[(edge+1)%len(RING)]
    dx,dd=b[0]-a[0],b[1]-a[1]
    return a[0]+t*dx,a[1]+t*dd,math.atan2(dd,dx),hypot(dx,dd)
def edge_length(edge):return edge_pose(edge,.5)[3]
def normal(edge):
    a=edge_pose(edge,.5)[2];return (-sin(a),cos(a))
def world(x,d,angle,u,v,z=0):
    return (x+u*cos(angle)-v*sin(angle),d+u*sin(angle)+v*cos(angle),z)
def miter(vertex,offset):
    x,d=RING[vertex];a=normal((vertex-1)%len(RING));b=normal(vertex)
    den=1+a[0]*b[0]+a[1]*b[1]
    return x+offset*(a[0]+b[0])/den,d+offset*(a[1]+b[1])/den

def arch_geometry():
    A,B=RING[4],RING[5];l=hypot(B[0]-A[0],B[1]-A[1]);axis=((B[0]-A[0])/l,(B[1]-A[1])/l)
    center=(B[0]-axis[0]*ARCH_BACK,B[1]-axis[1]*ARCH_BACK)
    inward=(axis[1],-axis[0])
    def crossing(edge):
        a,b=RING[edge],RING[(edge+1)%len(RING)];v=(b[0]-a[0],b[1]-a[1]);den=inward[0]*v[1]-inward[1]*v[0]
        if abs(den)<1e-8:return None
        r=(a[0]-center[0],a[1]-center[1]);s=(r[0]*v[1]-r[1]*v[0])/den;t=(r[0]*inward[1]-r[1]*inward[0])/den
        return (s,t)
    depth=crossing(2)[0]
    return center,axis,inward,depth
ARCH_CENTER,ARCH_AXIS,ARCH_INWARD,ARCH_DEPTH=arch_geometry()
def arch_coordinate(p):return (p[0]-ARCH_CENTER[0])*ARCH_AXIS[0]+(p[1]-ARCH_CENTER[1])*ARCH_AXIS[1]
def clip_footprint(ring,bound,keep_left):
    result=[]
    def good(p):return arch_coordinate(p)<=bound+1e-8 if keep_left else arch_coordinate(p)>=bound-1e-8
    for a,b in zip(ring,ring[1:]+ring[:1]):
        ai,bi=good(a),good(b);aa,bb=arch_coordinate(a),arch_coordinate(b)
        if ai:result.append(a)
        if ai!=bi and abs(bb-aa)>1e-9:
            t=(bound-aa)/(bb-aa);result.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    clean=[]
    for p in result:
        if not clean or math.dist(clean[-1],p)>1e-6:clean.append(p)
    if len(clean)>2 and math.dist(clean[0],clean[-1])<1e-6:clean.pop()
    return clean

def shell():
    # The full union remains exactly the original nine-point footprint, but the
    # portal interval starts at ARCH_HEIGHT. All surfaces are genuinely closed.
    if 'base' in sys.argv:pieces=[(RING,0)]
    else:
        w=ARCH_WIDTH*.5
        pieces=[(clip_footprint(RING,-w,True),0),(clip_footprint(clip_footprint(RING,-w,False),w,True),ARCH_HEIGHT),(clip_footprint(RING,w,False),0)]
    for ring,bottom in pieces:
        if len(ring)<3:raise ValueError('Empty shell piece')
        for a,b in zip(ring,ring[1:]+ring[:1]):
            atcut=abs(arch_coordinate(a)-arch_coordinate(b))<.0001 and abs(abs(arch_coordinate(a))-ARCH_WIDTH*.5)<.001
            face('Shell',[(a[0],a[1],bottom),(b[0],b[1],bottom),(b[0],b[1],HEIGHT),(a[0],a[1],HEIGHT)],'Concrete' if atcut else 'Wall')
        coords=[Vector((x,-d,0)) for x,d in ring]
        for tri in tessellate_polygon([coords]):
            ids=[int(i) if isinstance(i,int) else min(range(len(coords)),key=lambda j:(coords[j]-i).length_squared) for i in tri]
            pts=[ring[i] for i in ids]
            if sum(x*pts[(i+1)%3][1]-d*pts[(i+1)%3][0] for i,(x,d) in enumerate(pts))>0:pts.reverse()
            face('Shell',[(x,d,HEIGHT) for x,d in pts],'Roof')
            face('Shell',[(x,d,bottom) for x,d in pts[::-1]],'Concrete' if bottom>0 else 'Plinth')
    for i in range(len(RING)):
        j=(i+1)%len(RING);l=edge_length(i);n=normal(i)
        # The nine original shell vertices remain unchanged. The real facade
        # projections supply their own extended roof boundary, so the parapet
        # must not leave a second interior white line across their bases.
        blocked=[]
        if 'base' not in sys.argv:
            blocked.extend((t-(OUTER_WIDTH*.5+.05)/l,t+(OUTER_WIDTH*.5+.05)/l) for e,t in OUTER_BAYS if e==i)
            blocked.extend((t-(tower_width(q)*.5+.05)/l,t+(tower_width(q)*.5+.05)/l) for q,e,t in ENTRY_ANCHORS if e==i)
        runs=[];last=0.0
        for a,b in sorted(blocked):
            a=max(0,a);b=min(1,b)
            if a>last+.00001:runs.append((last,a))
            last=max(last,b)
        if last<1-.00001:runs.append((last,1.0))
        def at(t,offset):
            if t<1e-6:return miter(i,offset)
            if t>1-1e-6:return miter(j,offset)
            a,b=RING[i],RING[j]
            return a[0]+(b[0]-a[0])*t+offset*n[0],a[1]+(b[1]-a[1])*t+offset*n[1]
        for a,b in runs:
            poly=[at(a,-.18),at(b,-.18),at(b,.042),at(a,.042)]
            prism('RoofParapet',poly,HEIGHT,HEIGHT+.38,'LightWall')
            prism('RoofParapet',[at(a,-.20),at(b,-.20),at(b,.06),at(a,.06)],HEIGHT+.38,HEIGHT+.455,'Ivory')

# Placement calibrated from the courtyard/satellite map. Numbering is on the
# inner side of the L; the clinic is a separate exterior entrance.
ENTRY_ANCHORS=[(1,4,.263),(2,4,.762),(3,5,.65),(4,7,.268),(5,7,.755)]
CLINIC=(2,.30)
# One primary 3-step projection per actual section (two along each wing, one corner).
OUTER_BAYS=[(0,.178),(0,.550),(1,.323),(2,.335),(2,.759)]
# The photograph has additional slender glazing strips without a deep roof projection.
OUTER_FLAT=[(0,.37),(0,.82),(2,.11),(2,.54),(2,.92)]
OUTER_WIDTH=8.55
SOFFIT_PROBES=[]; ENTRY_PROBES=[]; ROOF_PROBES=[]; MED_PROBES={}
def entry_poses():return [(i,e,*edge_pose(e,t)[:3]) for i,e,t in ENTRY_ANCHORS]
def bay_poses():return [(e,*edge_pose(e,t)[:3]) for e,t in OUTER_BAYS]
def tower_width(i):return 7.6 if i!=3 else 6.0

def façade():
    doors=entry_poses();bays=bay_poses();flat=[(e,*edge_pose(e,t)[:3]) for e,t in OUTER_FLAT];ce,cx,cd,ca=CLINIC[0],*edge_pose(*CLINIC)[:3]
    for e in range(len(RING)):
        x,d,a,l=edge_pose(e,.5);p=plane('CourtyardWall' if e in (4,5,6,7) else 'ExteriorWall',x,d,a)
        courtyard=e in (4,5,6,7)
        runs=[(-l*.5,l*.5)]
        if e in (2,4):
            aa,bb=arch_coordinate(RING[e]),arch_coordinate(RING[(e+1)%len(RING)])
            t0,t1=sorted(((-ARCH_WIDTH*.5-aa)/(bb-aa),(ARCH_WIDTH*.5-aa)/(bb-aa)))
            u0,u1=(t0-.5)*l,(t1-.5)*l
            runs=[(-l*.5,u0),(u1,l*.5)]
        for u0,u1 in runs:
            w=u1-u0;u=(u0+u1)*.5
            if w<=.01:continue
            p(u,.022,.34,w,.065,.68,'Burgundy' if courtyard else 'BasePlinth')
            p(u,.039,.69,w,.090,.07,'LightWall')
            p(u,.026,(.68+FIRST)*.5,w,.064,FIRST-.68,'Plinth')
        p(0,.045,FIRST-.045,l+.015,.105,.10,'LightWall')
        for k in range(1,FLOORS,2):p(0,.022,FIRST+k*PITCH,l,.064,.06,'GrayBand')
        # Mustard vertical panels flank the direct-glazed rectangular stacks.
        targets=[(bx,bd,2.1,4.35) for be,bx,bd,ba in bays if be==e]
        if courtyard:targets += [(bx,bd,1.3,tower_width(i)) for i,be,bx,bd,ba in doors if be==e]
        for bx,bd,pw,bw in targets:
            u=(bx-x)*cos(a)+(bd-d)*sin(a)
            for s in (-1,1):
                c=u+s*(bw*.5+pw*.5+.15)
                if abs(c)+pw*.5<l*.5-.25:p(c,.027,(FIRST+HEIGHT)*.5,pw,.062,HEIGHT-FIRST,'Mustard')
        def covered(wx,wd,ground=False):
            if ground:
                if e in (2,4) and abs(arch_coordinate((wx,wd)))<ARCH_WIDTH*.5+.85:return True
                if any(be==e and hypot(wx-bx,wd-bd)<2.35 for i,be,bx,bd,ba in doors):return True
                return e==ce and hypot(wx-cx,wd-cd)<6.00
            return any(be==e and hypot(wx-bx,wd-bd)<OUTER_WIDTH*.5+.86 for be,bx,bd,ba in bays) or any(be==e and hypot(wx-bx,wd-bd)<2.05+.86 for be,bx,bd,ba in flat) or any(be==e and hypot(wx-bx,wd-bd)<tower_width(i)*.5+.86 for i,be,bx,bd,ba in doors)
        count=max(1,int((l-.9)/3.12));spacing=(l-1.0)/count
        for j in range(count):
            u=-(l-1.0)*.5+spacing*(j+.5);wx,wd,_=world(x,d,a,u,0)
            # End walls on the reference have a wider uninterrupted plaster panel.
            if e in (3,8) and count>=3 and abs(u)<l*.24:continue
            if not covered(wx,wd):
                for k in range(FLOORS):
                    z=FIRST+(k+.5)*PITCH
                    window(p,u,z,min(1.67,spacing*.71),1.51)
            if not covered(wx,wd,True):
                window(p,u,2.03,min(1.42,spacing*.70),1.32)


def solid_soffit(group,x,d,a,u,width,depth,bottom,thickness=.15):
    p=plane(group,x,d,a);p(u,depth*.5-.012,bottom+thickness*.5,width+.06,depth+.045,thickness,'LightWall')
    SOFFIT_PROBES.append([group,x,d,a,u,width,depth,bottom])

def glazing(p,u,z,w,depth,h=2.24,panes=4,lower=True):
    # Closed glass-colored panels on a solid wall – never see through to empty mesh.
    v=depth+.025;dw=(w-.14)/panes;ww=w-.14
    p(u,v,z,w,.06,h+.07,'Gasket')
    for i in range(panes):
        c=u-ww*.5+dw*(i+.5)
        p(c,v+.045,z,dw-.045,.06,h-.12,random.choices(['Glazing','DarkGlass','Curtain','Opaque'],[.60,.14,.15,.11])[0])
        if lower:p(c,v+.052,z-h*.35,dw-.030,.073,h*.23,random.choice(['Opaque','Curtain','Glazing']))
    for i in range(panes+1):p(u-ww*.5+dw*i,v+.091,z,.055,.085,h,'WhiteFrame')
    for q in (-h*.5,h*.5):p(u,v+.092,z+q,w+.045,.10,.060,'WhiteFrame')
    if lower:p(u,v+.092,z-h*.22,w,.10,.065,'WhiteFrame')

def step_cap(group,x,d,a,w,mid,depth,side_depth):
    # Integrated dark roof and white parapet following the true stepped outer
    # outline. The back edge joins the main roof with no duplicate interior lip.
    C=mid*.5+.06;U=w*.5+.05;ds=side_depth+.06;dc=depth+.06;back=-.18
    if mid>=w-.01:outline=[(-U,back),(U,back),(U,dc),(-U,dc)]
    else:outline=[(-U,back),(U,back),(U,ds),(C,ds),(C,dc),(-C,dc),(-C,ds),(-U,ds)]
    inn=[];rim=.18
    for k,b in enumerate(outline):
        aa=outline[k-1];cc=outline[(k+1)%len(outline)]
        n=lambda v:(-v[1]/hypot(*v),v[0]/hypot(*v))
        n0=n((b[0]-aa[0],b[1]-aa[1]));n1=n((cc[0]-b[0],cc[1]-b[1]))
        inn.append((b[0]+rim*(n0[0]+n1[0]),b[1]+rim*(n0[1]+n1[1])))
    # The return strips at both rearward ends run all the way to the main roof's
    # inner parapet edge. Every added roof surface is a solid, upward-facing cap.
    inn[0]=(inn[0][0],back);inn[1]=(inn[1][0],back)
    pos=lambda q:world(x,d,a,*q)[:2]
    prism(group,list(map(pos,outline)),HEIGHT-.06,HEIGHT+.018,'Roof')
    for k in range(1,len(outline)):
        j=(k+1)%len(outline);poly=list(map(pos,[outline[k],outline[j],inn[j],inn[k]]))
        prism(group,poly,HEIGHT+.018,HEIGHT+.38,'LightWall')
        prism(group,poly,HEIGHT+.38,HEIGHT+.455,'Ivory')

def exterior_bays():
    # The photographed outer facades have full-height mustard projecting strips
    # on either side of the glazed rectangular shaft – a true stepped plan, not
    # simply a window frame floating in front of one flat wall.
    for seq,(e,x,d,a) in enumerate(bay_poses(),1):
        g='ExteriorGlazing_%d'%seq;p=plane(g,x,d,a);w=OUTER_WIDTH;mid=4.35;side=(w-mid)*.5-.045;dep=1.38;sd=.72
        solid_soffit('ExteriorSoffits',x,d,a,0,mid,dep,FIRST-.14)
        p(0,dep*.5-.012,(FIRST+HEIGHT)*.5,mid,dep+.025,HEIGHT-FIRST,'LightWall')
        for f in (-1,1):
            u=f*(mid*.5+side*.5+.018)
            solid_soffit('ExteriorSoffits',x,d,a,u,side,sd,FIRST-.14)
            p(u,sd*.5-.012,(FIRST+HEIGHT)*.5,side,sd+.025,HEIGHT-FIRST,'Mustard')
        for k in range(FLOORS):
            z=FIRST+(k+.50)*PITCH
            glazing(p,0,z,mid-.19,dep,2.46,4,True)
            for s in (-1,1):
                u=s*(mid*.5+.035);size=dep-sd-.05
                p(u,sd+size*.5,z,.062,size,2.34,'Glazing')
                p(u+s*.041,sd+size*.5,z,.075,.061,2.40,'WhiteFrame')
                for dd in (-size*.45,size*.45):p(u+s*.041,sd+size*.5+dd,z,.075,.06,2.45,'WhiteFrame')
                for zz in (-1.20,1.20):p(u+s*.041,sd+size*.5,z+zz,.075,size,.061,'WhiteFrame')
                wu=s*(mid*.5+side*.5+.018)
                window(lambda u,v,z,w,t,h,k:p(u,v+sd,z,w,t,h,k),wu,z,min(1.48,side-.22),1.51)
        step_cap(g,x,d,a,w,mid,dep,sd)
    for seq,(e,t) in enumerate(OUTER_FLAT,1):
        x,d,a,_=edge_pose(e,t);g='FlatGlazing_%d'%seq;p=plane(g,x,d,a);w=3.82;dep=.24
        solid_soffit('ExteriorSoffits',x,d,a,0,w,dep,FIRST-.14)
        top=HEIGHT-.10;p(0,dep*.5-.012,(FIRST+top)*.5,w,dep+.025,top-FIRST,'LightWall')
        for k in range(FLOORS):glazing(p,0,FIRST+(k+.5)*PITCH,w-.19,dep,2.38,4,True)

def rear_towers():
    for i,e,x,d,a in entry_poses():
        w=tower_width(i);mid=w*.57;side=(w-mid)*.5-.045;dep=1.27;sd=.74;g='Stairwell_%d'%i
        p=plane(g,x,d,a)
        solid_soffit('StairSoffits',x,d,a,0,mid,dep,FIRST-.14)
        p(0,dep*.5-.012,(FIRST+HEIGHT)*.5,mid,dep+.025,HEIGHT-FIRST,'LightWall')
        for k in range(FLOORS):
            z=FIRST+(k+.5)*PITCH
            # The central glazed rectangular shaft follows the actual architectural
            # vocabulary of 68A; no circular projection or tall commercial fascia.
            glazing(p,0,z+.12,mid-.30,dep,1.82,5,False)
            for s in (-1,1):
                u=s*(mid*.5+side*.5+.018);floor=FIRST+k*PITCH+.015
                solid_soffit('LoggiaSoffits',x,d,a,u,side,sd,floor)
                p(u,sd*.5-.012,floor+.15+.50,side,sd+.026,1.00,'Mustard')
                p(u,sd*.5-.012,floor+1.15+.81,side,sd+.026,1.62,'LightWall')
                glazing(p,u,floor+1.15+.81,side-.08,sd,1.62,3,False)
                for f in (-1,1):
                    su=u+f*(side*.5+.035);p(su,sd*.50,floor+1.96,.06,sd*.78,1.50,'Glazing')
                    p(su+f*.038,sd*.50,floor+1.96,.07,.058,1.56,'WhiteFrame')
                # Close the small interval between the upper glass and the next slab.
                p(u,sd*.5-.012,floor+2.86,side,sd+.026,.18,'Mustard')
        step_cap(g,x,d,a,w,mid,dep,sd)


def inside(pt):
    x,d=pt;odd=False
    for a,b in zip(RING,RING[1:]+RING[:1]):
        if (a[1]>d)!=(b[1]>d) and x<(b[0]-a[0])*(d-a[1])/(b[1]-a[1])+a[0]:odd=not odd
    return odd

def rooftop():
    # Five roof service housings, aligned to the five sections. Rooted in the
    # actual footprint with light perimeter strips, no disconnected shafts.
    centres=[]
    for i,e,x,d,a in entry_poses():
        pxy=None
        for depth in (6.6,7.3,5.8,8.0,5.0):
            for u in (0,-2.5,2.5,-4,4):
                center=world(x,d,a,u,-depth)[:2]
                if all(inside(world(*center,a,dx,dd)[:2]) for dx in (-2.55,2.55) for dd in (-2.55,2.55)) and all(hypot(center[0]-q[0],center[1]-q[1])>6 for q in centres):
                    pxy=center;break
            if pxy:break
        if pxy is None:raise ValueError(('Roof shaft outside footprint',i))
        cx,cd=pxy;centres.append(pxy);p=plane('RoofShaft_%d'%i,cx,cd,a)
        p(0,0,HEIGHT+.39,4.55,4.55,.78,'Vent')
        p(0,0,HEIGHT+.83,4.36,4.36,.10,'Roof')
        for s in (-1,1):p(s*2.28,0,HEIGHT+.83,.20,4.76,.10,'Ivory');p(0,s*2.28,HEIGHT+.83,4.36,.20,.10,'Ivory')
        for u in (-.68,0,.68):p(u,2.29,HEIGHT+.48,.24,.055,.26,'Shadow')
        ROOF_PROBES.append([i,cx,cd,a,HEIGHT+.88])
        for u,v in ((-3.4,0),(3.4,.2),(0,-3.3),(0,3.3)):
            vx,vd,_=world(cx,cd,a,u,v)
            if all(inside(world(vx,vd,a,dx,dd)[:2]) for dx in (-.55,.55) for dd in (-.55,.55)):
                q=plane('SmallVents',vx,vd,a);q(0,0,HEIGHT+.22,.78,.81,.44,'Vent');q(0,0,HEIGHT+.49,.96,.98,.12,'Ivory')
    # Four subtle roof division seams at the five section boundaries.
    for e,t in ((4,.5125),(4,.94),(7,.06),(7,.5115)):
        x,d,a,_=edge_pose(e,t);nx,nd=normal(e);dx,dd=-nx,-nd
        distances=[]
        for j,(A,B) in enumerate(zip(RING,RING[1:]+RING[:1])):
            if j==e:continue
            sx,sd=B[0]-A[0],B[1]-A[1];den=dx*sd-dd*sx
            if abs(den)<1e-8:continue
            rx,rd=A[0]-x,A[1]-d
            u=(rx*sd-rd*sx)/den;v=(rx*dd-rd*dx)/den
            if u>.25 and -.00001<=v<=1.00001:distances.append(u)
        if distances:
            l=min(distances)-.40
            if l>2:box('RoofSeams',x+dx*(l*.5+.20),d+dd*(l*.5+.20),HEIGHT+.025,l,.078,.050,'GrayBand',math.atan2(dd,dx))
    print('S68A_ROOF',ROOF_PROBES,flush=True)

# Entry/access geometry is kept parametric. The actual anchored entries are
# generated only on courtyard edges; the separate clinic has its own exterior stair.
def residences():
    # The photographed 68A entry is a projecting peach/beige rectangular tambour,
    # not the shallow three-door commercial-like canopy of the other address.
    for i,e,x,d,a in entry_poses():
        g='Entrance_%d'%i;p=plane(g,x,d,a);width=3.48;platform=3.80
        p(0,.65,1.55,width,1.32,3.10,'EntryPeach')
        p(0,.65,.31,width+.025,1.34,.62,'Burgundy')
        p(0,.65,.655,width+.055,1.38,.075,'LightWall')
        for u,w,m in ((-.79,1.08,'BrownShutter'),(.79,1.08,'BrownShutter')):
            p(u,1.335,1.55,w+.11,.12,2.30,'Shadow');p(u,1.405,1.55,w,.11,2.24,m)
            p(u+w*.29,1.49,1.42,.09,.10,.24,'Steel')
            p(u,1.47,2.68,w+.06,.10,.08,'BrownShutter')
        p(0,1.44,2.85,.54,.07,.29,'DeepGreen')
        px,pd,_=world(x,d,a,0,1.50);letter(str(i),px,pd,2.85,.23,.20,'Ivory',a)
        # Brick and gray tiled platform, three shallow risers, left access ramp.
        for dep,center,y in ((1.50,2.04,.42),(.36,2.96,.28),(.34,3.30,.14),(.26,3.59,.04)):
            p(0,center,(y-.025)*.5,platform,dep,y-.025,'RedStep');p(0,center,y-.0125,platform,dep,.025,'Paving')
        p(0,.69,3.16,width+.16,1.54,.12,'Roof')
        p(0,1.45,3.14,width+.20,.13,.14,'GrayBand')
        # Vertical silver downspout at the projecting corner, with small bend.
        rod(g,world(x,d,a,width*.5+.055,1.20,.18),world(x,d,a,width*.5+.055,1.20,3.16),.055,'Silver')
        for flank in (-1,1):
            u=flank*(platform*.5-.14);mounts=[(2.06,.42),(2.70,.42),(2.96,.28),(3.30,.14),(3.60,.04)]
            if flank==-1:mounts=mounts[2:]
            for v,z in mounts:p(u,v,z+.42,.052,.052,.84,'Steel')
            for (v0,z0),(v1,z1) in zip(mounts,mounts[1:]):rod(g,world(x,d,a,u,v0,z0+.84),world(x,d,a,u,v1,z1+.84),.038,'Steel')
        residence_ramp(i,e,x,d,a,platform)
        print('S68A_ENTRANCE',i,e,x,d,flush=True)

def residence_ramp(i,e,x,d,a,platform):
    g='EntranceRamp_%d'%i;p=plane(g,x,d,a);wide=1.35;half=wide*.5;v0=2.04;lo=.04;hi=.42
    edge=-platform*.5;run=4.70 if i==3 else 5.2;toplen=1.22;lowerlen=.95 if i==3 else 1.1
    # If the entrance is too close to the left corner, the slope follows the
    # adjoining edge, joined by a solid mitered level platform like real construction.
    leftdist=hypot(x-RING[e][0],d-RING[e][1]);bend=leftdist<abs(edge)+toplen+run+lowerlen+.55
    def ws(u,v,z=0):return world(x,d,a,u,v,z)
    if bend:
        q=RING[e];pe=(e-1)%len(RING);pa=edge_pose(pe,.5)[2];pc,ps=cos(pa),sin(pa);n0=(-ps,pc);n1=normal(e)
        den=1+n0[0]*n1[0]+n0[1]*n1[1]
        def local(wx,wd):return ((wx-x)*cos(a)+(wd-d)*sin(a),-(wx-x)*sin(a)+(wd-d)*cos(a))
        def at(s,v):return local(q[0]-s*pc+v*n0[0],q[1]-s*ps+v*n0[1])
        def mit(v):return local(q[0]+v*(n0[0]+n1[0])/den,q[1]+v*(n0[1]+n1[1])/den)
        lead=.70 if i==3 else .85;high=at(lead,v0);low=at(lead+run,v0);lower=at(lead+run+lowerlen*.5,v0);corner=mit(v0);top=(edge-.62,v0)
        vi,vo=v0-half,v0+half
        poly=[(edge,vi),(edge,vo),mit(vo),at(lead,vo),at(lead,vi),mit(vi)]
        prism(g,[ws(*q)[:2] for q in poly],0,hi,'Concrete')
        poly=[at(lead+run,vi),at(lead+run,vo),at(lead+run+lowerlen,vo),at(lead+run+lowerlen,vi)]
        prism(g,[ws(*q)[:2] for q in poly],0,lo,'Concrete')
    else:
        high=(edge-toplen,v0);low=(high[0]-run,v0);lower=(low[0]-lowerlen*.5,v0);top=(edge-toplen*.5,v0);corner=top
        p(*top,hi*.5,toplen,wide,hi,'Concrete');p(*lower,lo*.5,lowerlen,wide,lo,'Concrete')
    du,dv=(high[0]-low[0])/run,(high[1]-low[1])/run;pu,pv=-dv,du
    def uv(t,side):return (low[0]+(high[0]-low[0])*t+pu*side,low[1]+(high[1]-low[1])*t+pv*side)
    def z(t):return lo+(hi-lo)*t
    def strip(s0,s1,raise0,raise1,material,base_ground=False):
        cs=[(0,s1),(1,s1),(1,s0),(0,s0)];t=[ws(*uv(k,s),z(k)+raise1) for k,s in cs];b=[ws(*uv(k,s),0 if base_ground else z(k)+raise0) for k,s in cs]
        face(g,t,material);face(g,b[::-1],'Concrete')
        for i in range(4):j=(i+1)%4;face(g,[b[i],b[j],t[j],t[i]],'RedStep' if base_ground else material)
    strip(-half,half,0,0,'Concrete',True);strip(-half,-half+.10,0,.085,'LightWall');strip(half-.10,half,0,.085,'LightWall')
    for side in (-half+.045,half-.045):
        for j in range(6):
            t=j/5;u,v=uv(t,side);p(u,v,z(t)+.47,.055,.055,.90,'Steel')
            if j:
                t0=(j-1)/5
                for rise,r in ((.92,.037),(.49,.026)):rod(g,ws(*uv(t0,side),z(t0)+rise),ws(*uv(t,side),z(t)+rise),r,'Steel')
    for v in (v0-half+.045,v0+half-.045):
        pts=[at(lead,v),mit(v),(edge-.08,v)] if bend else [(high[0],v),(edge-.08,v)]
        for u,w in pts:p(u,w,hi+.45,.055,.055,.90,'Steel')
        for aa,bb in zip(pts,pts[1:]):rod(g,ws(*aa,hi+.90),ws(*bb,hi+.90),.037,'Steel')
    # Brick planters: rim flush with the 0.42 m entry terrace, soil 7 cm below.
    plant=(top[0],3.25);fp=plane('EntrancePlanters',x,d,a);u,v=plant;pw=.95;pd=.75;b=.09
    fp(u,v,.175,pw,pd,.35,'BrownShutter')
    for s in (-1,1):fp(u+s*(pw*.5-b*.5),v,.21,b,pd,.42,'RedStep');fp(u,v+s*(pd*.5-b*.5),.21,pw-2*b,b,.42,'RedStep')
    ENTRY_PROBES.append(dict(number=i,edge=e,x=x,d=d,angle=a,low=low,high=high,corner=corner,top=top,lower=lower,exit=(edge+.68,v0),run=run,planter=plant,bend=bend))

def beam_between(g,x,d,a,u0,z0,u1,z1,v,w,t,k):
    # Rectangular angled supports in the facade plane, e.g. the photographed V sign.
    dx,dz=u1-u0,z1-z0;l=hypot(dx,dz);nu,nz=-dz/l*w*.5,dx/l*w*.5
    poly=[(u0+nu,z0+nz),(u1+nu,z1+nz),(u1-nu,z1-nz),(u0-nu,z0-nz)]
    def p(q,dd):return world(x,d,a,q[0],dd,q[1])
    low=[p(q,v-t*.5) for q in poly];high=[p(q,v+t*.5) for q in poly]
    face(g,low,k);face(g,high[::-1],k)
    for i in range(4):j=(i+1)%4;face(g,[low[i],high[i],high[j],low[j]],k)

def pedestrian_arch():
    center,axis,into,depth=ARCH_CENTER,ARCH_AXIS,ARCH_INWARD,ARCH_DEPTH
    # Straight paved path reaches beyond both portals, not a texture over a wall.
    a=math.atan2(into[1],into[0]);cx=center[0]+into[0]*(depth*.5+.0);cd=center[1]+into[1]*(depth*.5+.0)
    box('PassagePaving',cx,cd,.022,depth+2.25,ARCH_WIDTH-.08,.044,'Paving',a)
    for e in (4,2):
        A,B=RING[e],RING[(e+1)%len(RING)];aa,bb=arch_coordinate(A),arch_coordinate(B)
        t=(-aa)/(bb-aa);x,d,angle,l=edge_pose(e,t);width=ARCH_WIDTH*l/abs(bb-aa)
        p=plane('PassageTrim',x,d,angle)
        p(0,.075,ARCH_HEIGHT+.15,width+.20,.17,.30,'LightWall')
        for s in (-1,1):p(s*(width*.5+.15),.065,ARCH_HEIGHT*.5,.26,.14,ARCH_HEIGHT,'LightWall')
    # Reinforced soffit is the actual shell bottom, at ARCH_HEIGHT; narrow pale
    # beams repeat inside the pedestrian corridor, outside the character envelope.
    for t in (.23,.50,.77):
        px=center[0]+into[0]*depth*t;pd=center[1]+into[1]*depth*t
        box('PassageTrim',px,pd,ARCH_HEIGHT-.035,ARCH_WIDTH-.13,.12,.07,'Concrete',math.atan2(axis[1],axis[0]))
    print('S68A_ARCH',center,axis,into,depth,ARCH_WIDTH,ARCH_HEIGHT,flush=True)

def clinic():
    e,t=CLINIC;x,d,a,_=edge_pose(e,t);g='Clinic';p=plane(g,x,d,a);base=1.35;steps=10;rise=base/steps;tread=.33
    # Raised medical entrance, actual red-brown broad stair, red side ramp, pale
    # silver railings and white pergola. This is not a second residential lobby.
    p(0,.08,1.75,6.65,.21,3.50,'Mustard')
    p(0,.27,base+1.02,1.83,.19,2.08,'WhiteFrame')
    for s in (-1,1):
        p(s*.44,.395,base+1.03,.82,.11,2.00,'DarkGlass')
        p(s*.12,.48,base+.93,.07,.14,.30,'Silver')
    p(0,.49,base+1.02,.08,.08,2.05,'WhiteFrame')
    sw=4.45;vtop=1.42;end=vtop+steps*tread
    p(0,vtop*.5,base*.5,sw,vtop,base,'Concrete')
    for j in range(steps):
        h=base-(j+1)*rise;v=vtop+tread*(j+.5)
        if h>0:p(0,v,(h-.034)*.5,sw,tread,h-.034,'RedStep');p(0,v,h-.017,sw,tread,.034,'Paving')
    p(0,end+.17,.022,sw+.06,.35,.044,'Paving')
    ru=-sw*.5-.57;rw=1.10
    # Red supported ramp runs alongside the stairs, exactly as pictured. It is
    # intentionally steeper than wheelchair-accessibility standard; visual reference.
    pts=[(ru-rw*.5,vtop,base),(ru-rw*.5,end,.04),(ru+rw*.5,end,.04),(ru+rw*.5,vtop,base)]
    top=[world(x,d,a,u,v,z) for u,v,z in pts];bottom=[world(x,d,a,u,v,0) for u,v,z in pts]
    face('ClinicRamp',top,'RedSign');face('ClinicRamp',bottom[::-1],'Concrete')
    for j in range(4):k=(j+1)%4;face('ClinicRamp',[bottom[j],bottom[k],top[k],top[j]],'RedStep')
    q=plane('ClinicRamp',x,d,a);q(ru,vtop*.5,base*.5,rw,vtop,base,'RedStep');q(ru,end+.20,.02,rw,.4,.04,'Concrete')
    for u in (sw*.5-.08,-sw*.5+.08,ru-rw*.5+.06):
        mounts=[(.75,base),(vtop,base),*[(vtop+tread*j,base-rise*j) for j in range(2,steps+1,2)]]
        # Ramp and steps share the elevated platform; handrails must not separate
        # the upper entrance route from the narrow photographed side ramp.
        if abs(u-(-sw*.5+.08))<.001:mounts=mounts[2:]
        for v,h in mounts:p(u,v,h+.47,.056,.056,.94,'Silver')
        for (v0,h0),(v1,h1) in zip(mounts,mounts[1:]):rod(g,world(x,d,a,u,v0,h0+.94),world(x,d,a,u,v1,h1+.94),.034,'Silver')
    # White canopy fascia and individual thin rafters; actual clinic lettering.
    p(0,1.58,3.91,6.55,.24,.39,'LightWall')
    for j in range(11):p(-3.12+j*.624,.84,3.78,.075,1.48,.10,'WhiteFrame')
    p(0,.18,3.80,6.58,.20,.13,'LightWall')
    px,pd,_=world(x,d,a,0,1.714);letter('МЕДИЦИНСКИЙ ЦЕНТР',px,pd,3.91,6.00,.24,'RedSign',a)
    # Distinct photographed left V element and simple blue/red name board.
    center=-4.85
    for u0,z0,u1,z1 in ((center-.16,.05,center-1.40,3.70),(center+.16,.05,center+1.45,3.70)):
        beam_between(g,x,d,a,u0,z0,u1,z1,.82,.35,.20,'WhiteFrame')
    p(center,1.0,3.58,3.1,.20,.54,'WhiteFrame')
    for u,t,k in ((center-.77,'ВИТА','OzonBlue'),(center+.77,'КОР+','RedSign')):
        px,pd,_=world(x,d,a,u,1.115);letter(t,px,pd,3.58,1.36,.30,k,a)
    MED_PROBES.update(dict(x=x,d=d,angle=a,edge=e,base=base,steps=steps,tread=tread,vtop=vtop,rampU=ru,end=end))
    print('S68A_CLINIC',MED_PROBES,flush=True)

def export():
    build_meshes()
    (OUT/'palette.json').write_text(json.dumps(PALETTE,ensure_ascii=False,indent=2))
    (OUT/'qa_probes.json').write_text(json.dumps(dict(entrances=ENTRY_PROBES,soffits=SOFFIT_PROBES,roof=ROOF_PROBES,clinic=MED_PROBES,arch=dict(center=ARCH_CENTER,axis=ARCH_AXIS,inward=ARCH_INWARD,depth=ARCH_DEPTH,width=ARCH_WIDTH,height=ARCH_HEIGHT)),ensure_ascii=False,indent=2))
    bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art/Blender/Shakhterov68A.blend'))
    if TEXTS:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in TEXTS:ob.select_set(True)
        bpy.context.view_layer.objects.active=TEXTS[0];bpy.ops.object.convert(target='MESH');bpy.ops.object.join()
        bpy.context.object.name='S68A_Lettering';bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    meshes=[o for o in SCENE.objects if o.type=='MESH']
    bpy.ops.export_scene.fbx(filepath=str(OUT/'Shakhterov68A.fbx'),object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
    print('S68A_EXPORT',len(meshes),sum(len(o.data.vertices) for o in meshes),sum(len(o.data.polygons) for o in meshes),flush=True)

if 'base' in sys.argv:
    shell();build_meshes();preview('progress_01_base.png',(113,155,102),(0,0,15),36,8,(1600,900))
    print('S68A_BASE',len(RING),'vertices, true footprint',flush=True)
else:
    shell();façade();exterior_bays();rear_towers();rooftop();residences();pedestrian_arch();clinic();export()
    if 'clinicfinish' in sys.argv:
        m=MED_PROBES;x,d,a=m['x'],m['d'],m['angle'];eye=world(x,d,a,-4,13,5.0);target=world(x,d,a,-1,1.5,2.0)
        preview('04_clinic.png',(eye[0],-eye[1],eye[2]),(target[0],-target[1],target[2]),33,8,(1600,900))
    if 'preview' in sys.argv:
        preview('01_courtyard.png',(-153,-96,62),(1,0,13),34,8,(1600,900))
        preview('02_exterior.png',(132,115,55),(2,0,14),34,8,(1600,900))
        preview('03_roof.png',(-15,35,180),(0,0,13),34,8,(1600,900))
        m=MED_PROBES;x,d,a=m['x'],m['d'],m['angle']
        eye=world(x,d,a,-4,13,5.0);target=world(x,d,a,-1,1.5,2.0)
        preview('04_clinic.png',(eye[0],-eye[1],eye[2]),(target[0],-target[1],target[2]),33,8,(1600,900))
        eye=(ARCH_CENTER[0]-ARCH_INWARD[0]*6,ARCH_CENTER[1]-ARCH_INWARD[1]*6,1.9);target=(ARCH_CENTER[0]+ARCH_INWARD[0]*6,ARCH_CENTER[1]+ARCH_INWARD[1]*6,1.7)
        preview('06_arch.png',(eye[0],-eye[1],eye[2]),(target[0],-target[1],target[2]),35,8,(1440,810))
        i,e,x,d,a=entry_poses()[1];eye=world(x,d,a,-5,13,5.2);target=world(x,d,a,-3.5,1.5,2.2)
        preview('05_entry.png',(eye[0],-eye[1],eye[2]),(target[0],-target[1],target[2]),35,8,(1440,810))
