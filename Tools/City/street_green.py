"""Blender --background --factory-startup --python street_green.py -- output_folder"""
import bpy
import bmesh
import random
import sys
from pathlib import Path
from math import sin, cos, pi
from mathutils import Vector

out = Path(sys.argv[-1]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng = random.Random(538)
rand = rng.uniform
bark = "655140"
leaves = ["395728", "507231", "71933F", "8DA952"]
vertices, faces, colors = [], [], []
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
bm.verts.index_update()
ball = [v.co.copy() for v in bm.verts]
tri = [[v.index for v in f.verts] for f in bm.faces]
bm.free()


def shape(points, polys, color):
    first = len(vertices)
    vertices.extend(points)
    for face in polys:
        faces.append(tuple(first+i for i in face))
        colors.append(color)


def radial(angle):
    return Vector((cos(angle), sin(angle), 0))


up = Vector((0, 0, 1))


def stem(a, b, r, tip, color=bark, n=6):
    q = (b-a).to_track_quat("Z", "Y")
    pts = [p + q @ radial(i*pi*2/n)*size for p, size in [(a,r),(b,tip)] for i in range(n)]
    shape(pts, [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)], color)


def bud(p, size, color):
    shape([p+v*Vector(size)*rand(.84,1.14) for v in ball], tri, color)


def tuft(p, size, shade):
    bud(p, size, leaves[shade])
    for i in range(7):
        a = i*2.4
        v = radial(a)*.75 + up*rand(-.65,.65)
        bud(p+v*Vector(size), Vector(size)*rand(.32,.54),
            leaves[max(0,min(3,shade+(1 if v.z>.15 else -1 if v.z<-.3 else 0)))])


def save(name):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    palette=sorted(set(colors))
    for c in palette:
        mat=bpy.data.materials.get("City_"+c) or bpy.data.materials.new("City_"+c)
        mat.use_nodes=True
        rgba=[(v/255)**2.2 for v in bytes.fromhex(c)]+[1]
        mat.diffuse_color=rgba
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=rgba
        mesh.materials.append(mat)
    for poly, c in zip(mesh.polygons, colors):
        poly.material_index=palette.index(c)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.calc_loop_triangles()
    print(name,len(mesh.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(out/(name+".fbx")),use_selection=True,bake_anim=False,axis_forward="-Z",axis_up="Y")
    bpy.data.objects.remove(obj,do_unlink=True)
    vertices.clear()
    faces.clear()
    colors.clear()


for name,h,width,base,count in [("Poplar",15,1.55,3,23),("Linden",10,3.8,2.4,22),("Rowan",6,2.1,1.5,15),("Willow",8,4,2,20)]:
    trunk = up*base*.82
    stem(Vector(),trunk,h*.025,h*.015,n=10)
    stem(trunk,up*h*.94,h*.015,.028,n=8)
    for i in range(count):
        t=i/count
        d=radial(2.4*i)
        r=width*(1-t**3)*rand(.56,.85)
        z=base+(h-base)*(.08+t*.86)
        a=up*max(trunk.z,z-h*.27)
        b=d*r*.52+up*(z-h*.09)
        p=d*r+up*z
        stem(a,b,h*.009,.046)
        stem(b,p,.046,.017)
        tuft(p,(width*.37,width*.39,h*.124),1+int(t>.53))
        if name=="Rowan":
            for j in range(3):
                bud(p+d*.72-up*rand(.12,.42)+radial(j*2)*.13,(.105,.105,.115),"C84324")
        if name=="Willow":
            for j in range(6):
                q=p+d*1.1+radial(j)*.42
                stem(q,q-up*rand(1,z*.91),.22,.018,leaves[1+j%3],4)
    tuft(up*h*.94,(width*.38,width*.38,h*.13),2)
    save(name)

for name in ["Lilac","Hedge"]:
    for i in range(10):
        p=radial(i*2.4)*rand(.3,.86)+up*rand(1,1.95)
        if name=="Hedge":
            p=Vector((i*.19-.86,rand(-.12,.12),.76))
        stem(Vector((p.x*.83,p.y*.83,0)),p,.05,.016)
        tuft(p,(.41,.4,.55),1+i%2)
        if name=="Lilac":
            for j in range(4):
                bud(p+radial(j*1.57)*.37+up*.37,(.115,.115,.235),["996CA6","C19FD0"][i%2])
    save(name)

for name,n in [("Meadow",37),("Daisy",12),("Fireweed",7)]:
    for i in range(n):
        d=radial(i*2.4)
        p=d*rand(.025,.36)
        end=p+d*.095+up*rand(.35,.8)
        if name=="Meadow":
            stem(p,end,.025,.001,rng.choice(leaves[1:]+["B4AC61"]),3)
            if i%4==0:
                stem(end,end+up*.13,.018,.004,"D1BD7C",4)
        elif name=="Daisy":
            stem(p,end,.009,.006,leaves[1],3)
            bud(end,(.026,.026,.019),"E6A929")
            for j in range(9):
                a=j*pi*2/9
                w=radial(a+pi/2)*.014
                b=end+radial(a)*.063+up*.009
                shape([end,b-w,b+w],[(0,1,2),(2,1,0)],"F3F0DA")
        else:
            stem(p,end+up*.32,.013,.003,leaves[1],4)
            for j in range(10):
                bud(end+up*(j*.031)+radial(j*2.4)*.03,(.044,.044,.031),"C65186" if j<6 else "E38AAC")
    save(name)


# Summer brushes. Export individual clumps, with their origin at ground level.
def blade(p, direction, height, width, lean, base, tip):
    edge = Vector((-direction.y, direction.x, 0))*width
    mid = p + up*(height*.65) + direction*(lean*.29)
    end = p + up*height + direction*lean
    # Both sides are visible in the street library's backface-culled URP materials.
    shape([p-edge, p+edge, mid+edge*.65, mid-edge*.65], [(0,1,2,3),(3,2,1,0)], base)
    shape([mid-edge*.65, mid+edge*.65, end], [(0,1,2),(2,1,0)], tip)


def grass_patch(name, height, lawn, shade):
    count = 185 if lawn else 82
    for i in range(count):
        radius = (i/count)**.5
        p = radial(i*2.39996)*radius*(1.12 if lawn else 1.28)
        p += radial(rand(0, 2*pi))*rand(0, .08)
        h = height*rand(.84, 1.04) if lawn else height*rand(.48, 1.1)*(1-.29*radius**3)
        if lawn:
            # Overlapping tufts with a low, convex bed of cut grass.
            rim = [p+radial(k*pi/3+i)*rand(.096,.132) for k in range(6)]
            shape([p+up*h*.49]+rim, [(0,k+1,(k+1)%6+1) for k in range(6)], rng.choice(shade[:2]))
        for j in range(6):
            d = radial(j*2.4+i)
            length = h*rand(.72, 1.02)
            lean = rand(.022, .084) if lawn else length*rand(.21, .94)
            blade(p+d*rand(.01,.08), d, length, rand(.007,.015) if lawn else rand(.012,.026), lean,
                  shade[0], rng.choice(shade[1:]))
        if not lawn and i % 4 == 0:
            d = radial(i*1.3)
            end = p+up*(h*1.15)+d*.14
            stem(p,end,.008,.005,shade[1],3)
            for k in range(5):
                a = end+up*(k*.026)+d*(k*.009)
                stem(a,a+up*.048+radial(k*2.4)*.019,.014,.002,"D1BD7C",3)
    save(name)


def pine(name, height, spread, start, bend):
    def axis(t):
        return up*(height*t)+Vector((bend*t*t, .16*sin(t*7), 0))
    for k in range(12):
        t = k/12
        stem(axis(t),axis(t+1/12),.035+.31*(1-t)**1.3,
             .035+.31*(1-t-1/12)**1.3, bark if k<5 else "79523C", 10)
    # Narrow ridges follow the taper, with warm exposed bark above the lower trunk.
    for i in range(19):
        d = radial(i*2*pi/19)
        for k in range(7):
            t = (k+rand(.01,.4))/12
            v = t+rand(.03,.085)
            a = axis(t)+d*(.03+.31*(1-t)**1.3)
            b = axis(v)+d*(.03+.31*(1-v)**1.3)
            stem(a,b,rand(.016,.039),.006,"79523C" if k<4 else bark,3)
    for k in range(8):
        stem(axis(.042),radial(k*pi/4)*rand(.52,.9)+up*.035,.17,.035)
    for i in range(15):
        t = rand(.12,start)
        stem(axis(t),axis(t)+radial(i*2.4)*rand(.27,.81)+up*rand(-.32,.19),.075,.016)
    for i in range(41):
        u = i/41
        t = start+(1-start)*u
        d = radial(i*2.4+rand(-.29,.29))
        side = Vector((-d.y,d.x,0))
        length = spread*rand(.63,1.14)*(1-u**2)**.64
        length *= 1+.17*sin(i*2.4+bend*3+u*2)
        a = axis(t)
        elbow = a+d*length*.49+up*rand(-.58,.22)
        end = a+d*length+up*rand(.12,.95)
        stem(a,elbow,.115,.062,"79523C")
        stem(elbow,end,.065,.016,"79523C",4)
        for j in (-1,0,1):
            p = end if j==0 else elbow+d*length*.19+side*(j*length*.25)+up*rand(.05,.62)
            if j:
                stem(elbow,p,.044,.009,"79523C",4)
            r = (.43+length*.124)*rand(.79,1.18)
            bud(p,(r,r,r*.62),"296134")
            for k in range(5):
                q = p+radial(k*2.4+i)*r*.69+up*rand(.02,.38)
                color = "36784A" if k%3 else "395728"
                bud(q,(r*.57,r*.54,r*rand(.29,.48)),color)
                # Outward fans break up the silhouette at the ends of the boughs.
                for m in range(5):
                    w = radial(k*2.4+i+(m-2)*.49)
                    edge = Vector((-w.y,w.x,0))*r*.19
                    b = q+w*r*.29
                    tip = q+w*r*rand(.64,1.04)+up*r*rand(-.48,.57)
                    shape([b-edge,b+edge,b+up*r*.34,tip],
                          [(0,1,2),(1,0,3),(2,1,3),(0,2,3)], color)
    for i in range(6):
        end = axis(1)+radial(i*2.4)*rand(.23,.74)+up*rand(-.32,.42)
        stem(axis(.95),end,.045,.009,"79523C",4)
        bud(end,(.46,.48,rand(.37,.74)),"36784A")
    save(name)


rng.seed(3418)
grass_patch("FieldFescue", .36, False, ["507231","71933F","8DA952"])
grass_patch("FieldTimothy", .72, False, ["395728","71933F","B4AC61"])
grass_patch("FieldReed", 1.08, False, ["507231","8DA952","B4AC61"])
grass_patch("LawnBlue", .082, True, ["507231","609634","71933F"])
grass_patch("LawnFine", .105, True, ["507231","71933F","78A73D"])
grass_patch("LawnFresh", .092, True, ["507231","609634","78A73D"])
pine("PineForest", 22, 3.6, .54, .38)
pine("PineWide", 17, 4.65, .34, -.56)
pine("PineOld", 20, 4.2, .62, 1.06)
