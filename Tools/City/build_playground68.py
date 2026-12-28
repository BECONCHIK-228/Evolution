"""Standalone courtyard playground, based on the user's overhead photograph.
Scale: one Blender unit is one metre. X right in reference, Y towards north tip.
Original game geometry, no photos as textures, no buildings/vehicles/parking.
"""
from pathlib import Path
import math, json, random, re, uuid, sys, os
from math import sin, cos, pi, hypot, sqrt, atan2
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

REPO=Path(__file__).resolve().parents[2]
ROOT=Path(os.environ.get('PLAYGROUND68_OUTPUT_DIR', str(REPO/'outputs'/'Playground68')))
OUT=ROOT/'Unity'/'Playground68'
PREV=ROOT/'Previews'
(OUT/'Materials').mkdir(parents=True, exist_ok=True)
PREV.mkdir(parents=True, exist_ok=True)
random.seed(68)
rng=np.random.default_rng(68)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1
MATS={}; DATA={}
def guid(name): return uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/Playground68/'+name).hex
def srgb(code): return tuple(v/255 for v in bytes.fromhex(code))
def mat(key,color,rough=.7,metal=0,tex=None):
    rgb=srgb(color); name='P68_'+key
    m=bpy.data.materials.new(name); m.diffuse_color=(*(v**2.2 for v in rgb),1)
    m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    if tex:
        n=512; yy,xx=np.mgrid[:n,:n]
        noise=rng.normal(0,.040,(n,n))
        spots=rng.uniform(-.07,.07,(16,16))[(yy*16/n).astype(int),(xx*16/n).astype(int)]
        if tex=='rubber':
            v=noise*.68+spots*.032+.003*np.sin(xx/23)+.003*np.cos(yy/19)
        elif tex=='pave':
            row=(yy*8/n).astype(int); sx=(xx/n*6+.5*(row%2))%1; sy=yy/n*8%1
            v=noise*.45+spots*.4; v[(sx<.027)|(sy<.035)]-=.15
        else:
            v=noise*.58+.016*np.sin(xx/20+yy/22)+spots*.30
        pixels=np.ones((n,n,4),np.float32)
        pixels[:,:,:3]=np.clip(np.asarray(rgb)[None,None,:]+v[:,:,None],0,1)
        img=bpy.data.images.new(name,n,n); img.pixels.foreach_set(pixels.ravel())
        img.filepath_raw=str(OUT/(name+'.png')); img.file_format='PNG'; img.save(); img.pack()
        node=m.node_tree.nodes.new('ShaderNodeTexImage'); node.image=img
        bs.inputs['Base Color'].default_value=(1,1,1,1)
        m.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    MATS[key]=m; DATA[key]=(rgb,rough,metal,tex)
for args in [
 ('Rubber','474348',.94,0,'rubber'),('Pavers','9b8173',.93,0,'pave'),
 ('Sand','b69b76',.94,0,'sand'),('Curb','aca39a',.91),('Foundation','6b665f',.94),
 ('Steel','6b7778',.52,.46),('DarkSteel','353f42',.58,.36),('Silver','a4b0b0',.38,.55),
 ('Green','277b73',.63),('Lime','78a558',.64),('Yellow','eba923',.53),
 ('Red','cb4d45',.52),('Purple','8f487f',.57),('Blue','3986a6',.47),
 ('Sky','60adbf',.46),('Wood','946b46',.78),('Deck','b89564',.85),
 ('Rope','4f4940',.83),('Black','292b2d',.87),('Ivory','d2c8a9',.65)
]:mat(*args)

class Mesh:
    def __init__(self,name):
        self.name=name; self.verts=[]; self.faces=[]; self.keys=[]
    def f(self,pts,k):
        self.faces.append(tuple(range(len(self.verts),len(self.verts)+len(pts))))
        self.verts.extend(tuple(p) for p in pts); self.keys.append(k)
    def prism(self,pts,lo,hi,k):
        # CCW planar polygon; triangle tessellation avoids non-convex n-gon issues.
        pts=list(pts)
        if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts.reverse()
        coords=[Vector((x,y,hi)) for x,y in pts]
        for tri in tessellate_polygon([coords]):
            inds=[int(i) if isinstance(i,int) else min(range(len(coords)),key=lambda j:(coords[j]-i).length_squared) for i in tri]
            pp=[pts[i] for i in inds]
            if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pp,pp[1:]+pp[:1]))<0:pp.reverse()
            self.f([(x,y,hi) for x,y in pp],k);self.f([(x,y,lo) for x,y in reversed(pp)],k)
        for a,b in zip(pts,pts[1:]+pts[:1]):
            self.f([(a[0],a[1],lo),(b[0],b[1],lo),(b[0],b[1],hi),(a[0],a[1],hi)],k)
    def box(self,xyz,sz,k,angle=0):
        x,y,z=xyz; a,b,c=(v*.5 for v in sz)
        pts=[(x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle)) for u,v in [(-a,-b),(a,-b),(a,b),(-a,b)]]
        self.prism(pts,z-c,z+c,k)
    def rod(self,a,b,r,k,n=8,r2=None):
        a,b=Vector(a),Vector(b); axis=b-a
        if axis.length<1e-5:return
        z=axis.normalized(); u=z.cross(Vector((0,0,1)))
        if u.length<.05:u=z.cross(Vector((1,0,0)))
        u.normalize(); v=z.cross(u); r2=r if r2 is None else r2
        q=[a+r*(cos(2*pi*i/n)*u+sin(2*pi*i/n)*v) for i in range(n)]
        s=[b+r2*(cos(2*pi*i/n)*u+sin(2*pi*i/n)*v) for i in range(n)]
        self.f(q[::-1],k); self.f(s,k)
        for i in range(n):j=(i+1)%n; self.f([q[i],q[j],s[j],s[i]],k)
    def ring(self,p,r0,r1,lo,hi,k,n=40):
        x,y=p
        a=[(x+r0*cos(i*2*pi/n),y+r0*sin(i*2*pi/n)) for i in range(n)]
        b=[(x+r1*cos(i*2*pi/n),y+r1*sin(i*2*pi/n)) for i in range(n)]
        self.ring_poly(a,b,lo,hi,k)
    def ring_poly(self,a,b,lo,hi,k):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.f([(a[i][0],a[i][1],hi),(b[i][0],b[i][1],hi),(b[j][0],b[j][1],hi),(a[j][0],a[j][1],hi)],k)
            self.f([(b[i][0],b[i][1],lo),(b[j][0],b[j][1],lo),(b[j][0],b[j][1],hi),(b[i][0],b[i][1],hi)],k)
            self.f([(a[j][0],a[j][1],lo),(a[i][0],a[i][1],lo),(a[i][0],a[i][1],hi),(a[j][0],a[j][1],hi)],k)
    def globe(self,c,r,k,segments=12,rings=6,sz=None):
        x,y,z=c; sx,sy,sz=sz or (r,r,r)
        rows=[]
        for j in range(1,rings):
            t=pi*j/rings
            rows.append([(x+sx*sin(t)*cos(2*pi*i/segments),y+sy*sin(t)*sin(2*pi*i/segments),z+sz*cos(t)) for i in range(segments)])
        for i in range(segments):
            n=(i+1)%segments;self.f([(x,y,z+sz),rows[0][i],rows[0][n]],k);self.f([rows[-1][n],rows[-1][i],(x,y,z-sz)],k)
        for a,b in zip(rows,rows[1:]):
            for i in range(segments):
                n=(i+1)%segments;self.f([a[i],b[i],b[n],a[n]],k)
    def emit(self):
        mesh=bpy.data.meshes.new(self.name); mesh.from_pydata(self.verts,[],self.faces);mesh.update()
        keys=list(dict.fromkeys(self.keys))
        for k in keys:mesh.materials.append(MATS[k])
        uv=mesh.uv_layers.new(name='MetreUV')
        for f,k in zip(mesh.polygons,self.keys):
            f.material_index=keys.index(k)
            scale=3.0 if k=='Rubber' else 1.8 if k=='Pavers' else 2.4
            ax=max(range(3),key=lambda j:abs(f.normal[j]))
            f.use_smooth=False
            for li,vi in zip(f.loop_indices,f.vertices):
                x,y,z=self.verts[vi]
                uv.data[li].uv=((y if ax==0 else x)/scale,(z if ax!=2 else y)/scale)
        obj=bpy.data.objects.new(self.name,mesh);sc.collection.objects.link(obj)
        return obj

def inward(poly,d):
    off=[]
    for i,b in enumerate(poly):
        a=poly[i-1];c=poly[(i+1)%len(poly)]
        u=Vector((b[0]-a[0],b[1]-a[1]));v=Vector((c[0]-b[0],c[1]-b[1]));u.normalize();v.normalize()
        n=Vector((-u.y,u.x));m=Vector((-v.y,v.x))
        w=(n+m)*d/max(.01,1+n.dot(m))
        off.append((b[0]+w.x,b[1]+w.y))
    return off

def rounded(poly,cut=2.1,n=10):
    pts=[]
    for i,b in enumerate(poly):
        a,c=poly[i-1],poly[(i+1)%len(poly)]
        def step(p):
            x,y=p[0]-b[0],p[1]-b[1];l=hypot(x,y)
            return b[0]+x*min(cut,l*.3)/l,b[1]+y*min(cut,l*.3)/l
        l,r=step(a),step(c)
        for j in range(n+1):
            t=j/n;u=1-t;pts.append((u*u*l[0]+2*u*t*b[0]+t*t*r[0],u*u*l[1]+2*u*t*b[1]+t*t*r[1]))
    return pts

def pix(x,y):return ((x-334)/12.4,(755-y)/12.4)
outline=[pix(97,1025),pix(549,887),pix(387,351)]
outer=rounded(outline,2.7); inner=rounded(inward(outline,1.02),2.1)
base=Mesh('P68_01_Foundation_And_Rubber')
base.prism(outer,-.14,-.035,'Foundation')
base.prism(inner,-.035,.035,'Rubber')
# narrow brick/curb border; true ring, not an overlapping plane
b=Mesh('P68_02_Rounded_Border')
b.ring_poly(inner,outer,-.035,.055,'Pavers')
# light curb along edge; beveled top silhouette via narrow rim
rim=rounded(inward(outline,.13),2.6)
b.ring_poly(rim,outer,.055,.095,'Curb')
objects=[base.emit(),b.emit()]

class Local:
    def __init__(self,mesh,p,angle=0):
        self.m=mesh;self.p=p;self.a=angle
    def w(self,p):
        u,v,z=p; return self.p[0]+u*cos(self.a)-v*sin(self.a),self.p[1]+u*sin(self.a)+v*cos(self.a),z+.035
    def box(self,p,size,k,a=0):self.m.box(self.w(p),size,k,self.a+a)
    def rod(self,a,b,r,k,n=8,r2=None): self.m.rod(self.w(a),self.w(b),r,k,n,r2)
    def face(self,ps,k):self.m.f([self.w(p) for p in ps],k)
    def globe(self,p,r,k,sz=None):self.m.globe(self.w(p),r,k,sz=sz)
    def prism(self,p,lo,hi,k):self.m.prism([self.w((x,y,0))[:2] for x,y in p],lo+.035,hi+.035,k)

def hiproof(l,x,y,z,w=1.98,d=1.98,k='Yellow'):
    # Four gently sloped solid plastic panels, protruding eave and ridge.
    a,b=w/2,d/2
    pts=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)]
    q=[(x-.25,y-.15,z+.53),(x+.25,y-.15,z+.53),(x+.25,y+.15,z+.53),(x-.25,y+.15,z+.53)]
    for i in range(4):
        j=(i+1)%4;l.face([pts[i],pts[j],q[j],q[i]],k)
        l.rod(pts[i],pts[j],.055,k,6)
    l.face(q,k);l.face(pts[::-1],k)
    l.rod(q[0],q[1],.035,k,6)
def rail(l,a,b,z,k='Green',infill=True):
    x,y=a;u,v=b; n=max(1,int(hypot(u-x,v-y)/.32))
    l.rod((x,y,z+.92),(u,v,z+.92),.045,k)
    l.rod((x,y,z+.13),(u,v,z+.13),.032,'Steel')
    if infill:
        for i in range(n+1):
            t=i/n; px=x+(u-x)*t;py=y+(v-y)*t
            l.rod((px,py,z+.14),(px,py,z+.91),.023,'Steel',6)
def tower(l,x,y,z,roof='Yellow',w=1.65,d=1.60,open_side=('N','S'),panel='Green'):
    a,b=w/2,d/2
    for u,v in [(-a,-b),(a,-b),(a,b),(-a,b)]:
        l.rod((x+u,y+v,-.01),(x+u,y+v,z+1.6),.065,'Steel',10)
        l.globe((x+u,y+v,z+1.60),.082,'Black')
        l.box((x+u,y+v,.065),(.23,.23,.13),'Curb')
    l.box((x,y,z-.08),(w+.11,d+.11,.16),'DarkSteel')
    for j in range(7):l.box((x,y+(j-3)*d/7,z+.015),(w,.18,.04),'Deck')
    if roof:hiproof(l,x,y,z+1.62,w+.43,d+.43,roof)
    for name,p,q in [
        ('S',(x-a,y-b),(x+a,y-b)),('N',(x-a,y+b),(x+a,y+b)),
        ('W',(x-a,y-b),(x-a,y+b)),('E',(x+a,y-b),(x+a,y+b))]:
        if name in open_side:continue
        rail(l,p,q,z,panel)
        # small colored molded infill with decorative circular holes implied by disks
        if name in ('E','W'):
            xx=(p[0]+q[0])/2;yy=(p[1]+q[1])/2
            l.box((xx,yy,z+.48),(.10,.62,.49),panel)
            for vv in (-.17,.17):l.globe((xx+(.055 if name=='E' else -.055),yy+vv,z+.48),.10,'Ivory',(.026,.10,.10))
def stairs(l,x,y_ground,y_top,z,w=.78,k='Steel'):
    n=max(4,round(z/.24))
    for i in range(n):
        t=(i+1)/n;y=y_ground+(y_top-y_ground)*t
        l.box((x,y,z*t-.035),(w,abs(y_top-y_ground)/n*.7,.08),'Deck')
    for s in (-1,1):
        u=x+s*(w/2+.055)
        l.rod((u,y_ground,.09),(u,y_top,z+.01),.05,k)
        l.rod((u,y_ground,.91),(u,y_top,z+.92),.043,'Green')
        l.rod((u,y_ground,.08),(u,y_ground,.91),.038,k)
        l.rod((u,y_top,z),(u,y_top,z+.92),.038,k)
def bridge(l,x,y0,y1,z0,z1,w=.93):
    n=max(6,int(abs(y1-y0)/.22))
    for i in range(n):
        t=(i+.5)/n;z=z0+(z1-z0)*t-.18*sin(pi*t)
        l.box((x,y0+(y1-y0)*t,z),(w,.19,.08),'Deck')
    for s in (-1,1):
        u=x+s*w/2
        for i in range(n+1):
            t=i/n;y=y0+(y1-y0)*t;z=z0+(z1-z0)*t
            if i<n:
                t2=(i+1)/n;l.rod((u,y,z+.8),(u,y0+(y1-y0)*t2,z0+(z1-z0)*t2+.8),.032,'Purple')
            if i%2==0:l.rod((u,y,z-.10),(u,y,z+.8),.024,'Steel')
def slide(l,path,w=.67,k='Blue'):
    rows=[]
    for i,(x,y,z) in enumerate(path):
        prev=path[max(i-1,0)];nxt=path[min(i+1,len(path)-1)]
        dx,dy=nxt[0]-prev[0],nxt[1]-prev[1];L=hypot(dx,dy);ux,uy=-dy/L,dx/L
        rows.append([(x+ux*w*t,y+uy*w*t,z+h) for t,h in [(-.56,.18),(-.49,.07),(-.36,0),(.36,0),(.49,.07),(.56,.18)]])
    # Closed molded slide shell: upward-facing riding surface and downward
    # underside, sealed sides and end caps. Unity backface culling is safe.
    def under(p):return (p[0],p[1],p[2]-.065)
    for a,b in zip(rows,rows[1:]):
        for j in range(5):
            l.face([a[j],b[j],b[j+1],a[j+1]],k)
            l.face([under(a[j]),under(a[j+1]),under(b[j+1]),under(b[j])],k)
        l.face([under(a[0]),under(b[0]),b[0],a[0]],k)
        l.face([a[-1],b[-1],under(b[-1]),under(a[-1])],k)
        for j in (0,-1):l.rod(a[j],b[j],.055,k,8)
    for j in range(5):
        a,b=rows[0][j],rows[0][j+1];l.face([a,b,under(b),under(a)],k)
        a,b=rows[-1][j],rows[-1][j+1];l.face([under(a),under(b),b,a],k)
    for i in (0,len(path)//2):
        x,y,z=path[i]
        if z>.38:l.rod((x,y,.04),(x,y,z-.06),.047,'Steel')
def straight_slide(l,start,heading,length,z,k='Blue',w=.70):
    path=[]
    for i in range(20):
        t=i/19; s=3*t*t-2*t*t*t
        path.append((start[0]+heading[0]*length*t,start[1]+heading[1]*length*t,.16+(z-.16)*(1-s)))
    slide(l,path,w,k)
def swing(l,x,y,w=3,depth=1.7,height=2.45,seats=2):
    for u in (-w/2,w/2):
        for v in (-depth/2,depth/2):
            l.rod((x+u,y+v,.04),(x+u,y,height),.052,'Steel',10)
        l.rod((x+u,y-depth*.35,.66),(x+u,y+depth*.35,.66),.032,'DarkSteel')
    l.rod((x-w/2-.06,y,height),(x+w/2+.06,y,height),.065,'Green',10)
    for i in range(seats):
        u=x+(i-(seats-1)/2)*(w/(seats+1))
        for a in (-.19,.19):l.rod((u+a,y,height-.04),(u+a,y,.48),.015,'Silver',6)
        l.box((u,y,.46),(.48,.26,.075),'Black')
        l.rod((u-.24,y,.46),(u+.24,y,.46),.038,'Green',8)
def ladder(l,x,y,z,w=.58,lean=.65):
    for s in (-1,1):l.rod((x+s*w/2,y-lean,.06),(x+s*w/2,y,z+.61),.043,'Steel')
    n=max(4,int(z/.23))
    for i in range(n):
        t=(i+1)/(n+1);v=y-lean*(1-t)
        l.rod((x-w/2,v,z*t),(x+w/2,v,z*t),.033,'Steel')
def net(l,x0,y0,x1,y1,zmax):
    for i in range(5):
        t=i/4; x=x0+(x1-x0)*t;y=y0+(y1-y0)*t
        l.rod((x,y,.13),(x,y,zmax),.022,'Rope',6)
    for j in range(6):
        z=.15+j*(zmax-.15)/5;l.rod((x0,y0,z),(x1,y1,z),.023,'Rope',6)
def bench(l,x,y,angle=0):
    b=Local(l.m,l.w((x,y,0))[:2],l.a+angle)
    # seated-facing direction +Y; separate slats, steel curved support.
    for i in range(4):b.box((0,(i-1.5)*.11,.47),(1.85,.096,.065),'Green')
    for i in range(3):b.box((0,-.25,.78+i*.11),(1.85,.07,.092),'Green')
    for s in (-1,1):
        u=s*.68;b.rod((u,.20,.04),(u,.20,.47),.038,'DarkSteel')
        b.rod((u,-.25,.04),(u,-.25,1.04),.038,'DarkSteel')
        b.rod((u,-.25,.43),(u,.26,.43),.034,'DarkSteel')
        b.rod((u,-.25,.65),(u,.20,.65),.027,'DarkSteel')
        b.box((u,0,.055),(.16,.60,.09),'Curb')

# Large multilevel complex in the lower-left: yellow roofs, colored panels and purple spiral chute.
m=Mesh('P68_03_Main_Multilevel_Playset')
l=Local(m,pix(260,809),-25*pi/180)
tower(l,0,-3.45,1.04,'Yellow',1.72,1.63,('N','S','E'),'Lime')
tower(l,0,.65,1.52,'Yellow',1.76,1.64,('N','S','W'),'Purple')
tower(l,0,4.1,1.82,None,1.52,1.50,('S','N','E'),'Green')
bridge(l,0,-2.61,-.18,1.04,1.52)
bridge(l,0,1.48,3.35,1.52,1.82)
stairs(l,0,-5.75,-4.29,1.04,.88)
ladder(l,-.42,-.19,1.52,.58,1.0)
# Curved magenta slide as a continuous channel, high launch, descending curved profile.
path=[]
for i in range(29):
    t=i/28;theta=pi*.95*t
    x=.78+1.66*sin(theta);y=4.18+1.80*(1-cos(theta))
    z=.18+(1.82-.18)*(1-(3*t*t-2*t*t*t))
    path.append((x,y,z))
slide(l,path,.74,'Purple')
straight_slide(l,(.9,-3.45),(1,0),2.18,1.04,'Green',.65)
# Climbing net and ladder at side of central stack.
l.rod((-2.35,.17,.06),(-2.35,.17,2.05),.06,'Steel');l.rod((-2.35,1.68,.06),(-2.35,1.68,2.05),.06,'Steel')
l.rod((-2.35,.17,2.05),(-2.35,1.68,2.05),.06,'Green')
net(l,-2.35,.17,-2.35,1.68,2.02)
l.rod((-2.35,.17,1.52),(-.88,.17,1.52),.04,'Steel')
l.rod((-2.35,1.68,1.52),(-.88,1.48,1.52),.04,'Steel')
# Monkey bars/swing rails along side, visible as rectangular bars in overhead image.
swing(l,-2.83,-3.65,2.7,1.55,2.35,2)
objects.append(m.emit())

# Small central toddler tower with cyan slide, pink eave, and two-swing stand.
m=Mesh('P68_04_Toddler_Slide_And_Swings')
l=Local(m,pix(328,615),-18*pi/180)
tower(l,0,1.30,1.05,'Purple',1.38,1.36,('S','E'),'Blue')
straight_slide(l,(.70,1.30),(1,0),2.2,1.05,'Sky',.62)
stairs(l,0,-.76,.62,1.05,.60)
swing(l,-.45,-2.1,3.05,1.6,2.25,2)
objects.append(m.emit())

# Metallic climbing / fitness frame near the narrow north end.
m=Mesh('P68_05_Monkey_Bars_Climber')
l=Local(m,pix(384,524),-20*pi/180)
for x in (-1.65,0,1.65):
    for y in (-1.35,1.35):
        l.rod((x,y,0),(x,y,2.18),.054,'Green',10)
        l.box((x,y,.05),(.22,.22,.11),'Curb')
    l.rod((x,-1.35,2.18),(x,1.35,2.18),.043,'Steel')
for y in (-1.35,1.35):l.rod((-1.65,y,2.18),(1.65,y,2.18),.052,'Green')
for y in (-1,-.60,-.20,.20,.60,1.0):l.rod((-.8,y,2.18),(.8,y,2.18),.036,'Steel')
for j in range(7):
    z=.2+j*.25;l.rod((-1.65,-1.35,z),(-1.65,1.35,z),.035,'Steel')
net(l,1.65,-1.35,1.65,1.35,1.95)
l.rod((0,1.35,1.16),(0,-1.35,1.16),.043,'Lime')
objects.append(m.emit())

# Red-roofed two-slide structure, centre-right.
m=Mesh('P68_06_Double_Blue_Slide')
l=Local(m,pix(428,730),-25*pi/180)
tower(l,0,0,1.28,'Red',1.54,1.54,('N','E','S'),'Sky')
straight_slide(l,(.8,.0),(1,0),2.6,1.28,'Blue',.68)
straight_slide(l,(0,.8),(0,1),2.4,1.28,'Sky',.66)
stairs(l,0,-2.18,-.78,1.28,.68)
objects.append(m.emit())

# Compact carousel, low seat and a ring handrail.
m=Mesh('P68_07_Carousel')
l=Local(m,pix(416,622),0)
l.rod((0,0,.04),(0,0,.27),.20,'Steel',12)
l.rod((0,0,.26),(0,0,.39),.72,'Curb',24)
l.rod((0,0,.385),(0,0,.44),.66,'DarkSteel',24)
for i in range(6):
    a=2*pi*i/6;x=.55*cos(a);y=.55*sin(a)
    l.rod((x,y,.42),(x,y,.92),.032,'Silver')
    b=2*pi*(i+1)/6
    l.rod((x,y,.92),(.55*cos(b),.55*sin(b),.92),.033,'Silver')
    if i%2==0:l.box((.42*cos(a),.42*sin(a),.59),(.31,.24,.08),'Purple',a+pi/2)
l.rod((0,0,.40),(0,0,.96),.07,'Silver',12)
objects.append(m.emit())

# Sand pit on circular tan paved apron, hexagonal wooden edge.
m=Mesh('P68_08_Sandbox')
p=pix(501,861);l=Local(m,p,0)
m.rod((p[0],p[1],.023),(p[0],p[1],.058),3.62,'Pavers',48)
m.rod((p[0],p[1],.059),(p[0],p[1],.09),2.74,'Sand',36)
m.ring(p,1.80,2.16,.09,.38,'Wood',6)
m.ring(p,1.69,2.25,.36,.45,'Deck',6)
m.rod((p[0],p[1],.09),(p[0],p[1],.13),1.75,'Sand',30)
for j in range(6):
    t=j*pi/3; x=2.31*cos(t);y=2.31*sin(t)
    l.box((x,y,.20),(.25,.25,.30),'Wood',t)
# little green parent bench at sandbox's outer edge
bench(l,2.85,.15,pi/2)
objects.append(m.emit())

# Small seesaw and spring rider near southwest corner.
m=Mesh('P68_09_Seesaw_And_Spring_Rider')
l=Local(m,pix(171,964),-13*pi/180)
l.rod((0,-.32,.03),(0,0,.58),.07,'DarkSteel');l.rod((0,.32,.03),(0,0,.58),.07,'DarkSteel')
l.rod((-1.18,0,.35),(1.18,0,.77),.08,'Red',10)
for x,z in [(-.99,.39),(.99,.74)]:
    l.box((x,0,z+.055),(.35,.29,.12),'Red')
    l.rod((x,0,z+.10),(x,0,z+.46),.038,'Steel')
    l.rod((x,-.15,z+.46),(x,.15,z+.46),.04,'Steel')
# coil and small shaped rocker, green grab bar
x,y=-.8,3.1
for i in range(52):
    a=2*pi*5*i/52;b=2*pi*5*(i+1)/52
    l.rod((x+.10*cos(a),y+.10*sin(a),.08+i*.011),(x+.10*cos(b),y+.10*sin(b),.08+(i+1)*.011),.033,'DarkSteel',6)
l.globe((x,y,.81),.30,'Red',(.43,.20,.22))
l.globe((x+.28,y,.95),.12,'Yellow',(.19,.12,.19))
l.rod((x+.20,y-.22,.95),(x+.20,y+.22,.95),.038,'Steel')
l.rod((x-.13,y-.19,.65),(x-.13,y+.19,.65),.037,'Steel')
objects.append(m.emit())

# Green benches positioned around rubber perimeter from visible photo.
m=Mesh('P68_10_Perimeter_Benches')
l=Local(m,(0,0))
for px,py,a in [(245,969,14),(386,924,16),(446,599,-72)]:
    x,y=pix(px,py);bench(l,x,y,a*pi/180)
objects.append(m.emit())

# Weld coincident points within each editable module, clean its shading normals.
for o in objects:
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.00005)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)

# Asset metadata and Blender source. All ten logical modules stay editable.
def bounds(obs):
    vv=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box]
    return [[min(p[i] for p in vv) for i in range(3)],[max(p[i] for p in vv) for i in range(3)]]
bb=bounds(objects)
tris=sum(sum(max(0,len(p.vertices)-2) for p in o.data.polygons) for o in objects)
sc['Source']='User-supplied satellite reference; approximate scale from 2.5 m parking bays.'
sc['Asset']='Playground68; no parking, cars or buildings. Z up, metres.'
sc['ApproximateDimensions']='36.5 × 54.4 m, actual inside triangle is smaller due to rounded corners.'
sc['TriangleCount']=tris
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Playground68.blend'))

bpy.ops.object.select_all(action='DESELECT')
for o in objects:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(OUT/'Playground68.fbx'),use_selection=True,
    object_types={'MESH'},apply_unit_scale=True,axis_forward='-Z',axis_up='Y',
    bake_space_transform=False,add_leaf_bones=False,mesh_smooth_type='FACE',path_mode='RELATIVE',embed_textures=False)
print('P68_EXPORT',len(objects),tris,bb,flush=True)

# Exact material names, linked Unity URP .mat files and FBX externalObjects remaps.
template=REPO/'Game'/'Assets'/'City'/'Buildings'/'School34'
mat_text=(template/'Materials/S95_Asphalt34.mat').read_text()
fbx_text=(template/'School34.fbx.meta').read_text()
tex_meta=(template/'S95_Asphalt34.png.meta').read_text()
meta_t=(template/'Materials/S95_Asphalt34.mat.meta').read_text()
ids={}
for key,(rgb,rough,metal,tex) in DATA.items():
    name='P68_'+key
    if not any(MATS[key] in list(o.data.materials) for o in objects):continue
    mid=guid(name+'.mat');ids[name]=mid
    t=mat_text.replace('S95_Asphalt34',name)
    if tex:
        tid=guid(name+'.png')
        t=t.replace('d1616f756d904f33955fd8994b2e390f',tid)
        (OUT/(name+'.png.meta')).write_text(re.sub(r'^guid: [0-9a-f]+','guid: '+tid,tex_meta,flags=re.M))
        clr=(1,1,1)
    else:
        t=t.replace('{fileID: 2800000, guid: d1616f756d904f33955fd8994b2e390f, type: 3}','{fileID: 0}')
        clr=rgb
    for field in ('_BaseColor','_Color'):
        t=re.sub(r'- '+field+r': \{[^}]+\}',f'- {field}: {{r: {clr[0]:.6f}, g: {clr[1]:.6f}, b: {clr[2]:.6f}, a: 1}}',t)
    t=re.sub(r'- _Metallic: .+',f'- _Metallic: {metal}',t)
    t=re.sub(r'- _Smoothness: .+',f'- _Smoothness: {1-rough:.3f}',t)
    (OUT/'Materials'/(name+'.mat')).write_text(t)
    (OUT/'Materials'/(name+'.mat.meta')).write_text(re.sub(r'^guid: [0-9a-f]+','guid: '+mid,meta_t,flags=re.M))
remaps='  externalObjects:\n'+''.join('  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n      name: '+n+'\n    second: {fileID: 2100000, guid: '+g+', type: 2}\n' for n,g in ids.items())
ft=re.sub(r'^guid: [0-9a-f]+','guid: '+guid('Playground68.fbx'),fbx_text,flags=re.M)
ft=re.sub(r'  externalObjects:\n.*?(?=  materials:)',remaps,ft,flags=re.S)
ft=re.sub(r'  importAnimation: \d+', '  importAnimation: 0',ft)
(OUT/'Playground68.fbx.meta').write_text(ft)
for name,path in [('Playground68',OUT.parent/'Playground68.meta'),('Materials',OUT/'Materials.meta')]:
    path.write_text('fileFormatVersion: 2\nguid: '+guid(name+' folder')+'\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')

info={'meters_bounds':bb,'dimensions_m':[bb[1][i]-bb[0][i] for i in range(3)],'modules':[o.name for o in objects],
 'triangles':tris,'material_count':len(ids),'ref_scale_px_per_m':12.4,'materials':ids,'source':'Original model from supplied satellite photo, approximate scale.'}
(ROOT/'asset_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False))

# Render previews without adding cameras, lights or scenery to the saved asset.
sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Preview daylight');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.62,.73,.85,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.55
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(.57,-.41,-.5);sun.data.energy=2.9;sun.data.angle=.13
bpy.ops.mesh.primitive_plane_add(size=150,location=(0,0,-.17));plane=bpy.context.object;plane.data.materials.append(MATS['Foundation'])
def render(name,eye,target,ortho=None,res=(1100,900),lens=32):
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.camera=cam;cam.data.lens=lens
    if ortho:cam.data.type='ORTHO';cam.data.ortho_scale=ortho
    sc.render.resolution_x,sc.render.resolution_y=res;sc.render.filepath=str(PREV/name)
    bpy.ops.render.render(write_still=True);bpy.data.objects.remove(cam,do_unlink=True)
render('01_overhead.png',(0,1,92),(0,3,0),65,(1000,1200))
render('02_ground_view.png',(-16,-19,1.72),(-3,1,1.65),None,(1400,850),36)
render('03_oblique.png',(37,-40,42),(0,3,0),67,(1400,1050))
bpy.data.objects.remove(sun,do_unlink=True);bpy.data.objects.remove(plane,do_unlink=True)

# FBX roundtrip import, compare scale and object count; confirm remap names.
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(OUT/'Playground68.fbx'))
imported=[o for o in sc.objects if o.type=='MESH']; bbi=bounds(imported)
dim=[bbi[1][i]-bbi[0][i] for i in range(3)]
orig=info['dimensions_m']
used={m.name.split('.')[0] for o in imported for m in o.data.materials}
deltas=[abs(a-b) for a,b in zip(dim,orig)]
assert len(imported)==len(objects), (len(imported),len(objects))
assert max(deltas)<.03,(dim,orig,deltas)
assert set(ids)<=used,(set(ids)-used)
info['roundtrip']={'mesh_count':len(imported),'dimensions_m':dim,'max_scale_error_m':max(deltas),'all_materials':True}
(ROOT/'asset_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False))
print('P68_ROUNDTRIP',info['roundtrip'],flush=True)
