"""Detailed exterior of проспект Шахтёров, 68, Kemerovo.
Blender -b -t 6 -P Tools/City/shakhterov68.py -- [base|preview]
X is along the avenue to the southwest; D toward the avenue (west); Z up.
KMC1 data and placement remain unchanged. V12 locally straightens the courtyard corner at entrance 5.
"""
from pathlib import Path
import math, random, json, sys
from math import sin,cos,pi,hypot
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs'/'Shakhterov68'
OUT.mkdir(parents=True,exist_ok=True)
DATA=json.loads((Path(__file__).with_name('shakhterov68_footprint.json')).read_text())
ORIGINAL_RING=[tuple(v) for v in DATA['local']]
# Correct only the acute triangular fold in the photographed courtyard wall,
# without editing KMC1, its pivot/rotation or any other vertex. Keep indices so
# all existing five avenue bows, north/south shops and both passages are intact.
RING=ORIGINAL_RING.copy()
_v4,_v5,_v6=RING[4:7]
RING[5]=(_v5[0],_v4[1]+(_v5[0]-_v4[0])/(_v6[0]-_v4[0])*(_v6[1]-_v4[1]))

# Real measured reference: a variable-height ten-to-twelve-story block, seven entrances.
# Positions are approximate where the photographed rear/roof are occluded.
LEFT=min(x for x,d in RING); RIGHT=max(x for x,d in RING)
ARCHES=[(-49.3367,7.72,7.35),(39.2654,7.72,7.35)]
WINGS=[(LEFT,-80.0,10),(-80.0,-52.7,12),(-52.7,-23.0,12),
       (-23.0,6.6,12),(6.6,35.6,12),(35.6,67.1,12),(67.1,RIGHT,10)]
PITCH=2.82
FIRST=3.75
# Courtyard entrance anchors from the user's annotated map, projected onto the
# original OSM boundary. The last two columns are ring edge and fraction A→B.
# #5 now occupies the entire former acute bend: the new straight chord 4→6
# is 12.037 m long, so its standard 8.90 m bay has 1.57 m clearance each side.
ENTRANCE_ANCHORS=[(7,7,.53670320),(6,6,.58500993),(5,5,.20230893805946),
                  (4,3,.77056423),(3,3,.49804846),(2,3,.17504427),(1,2,.56497493)]
def entry_pose(edge,t,ring=RING):
    a,b=ring[edge],ring[(edge+1)%len(ring)]
    return a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),math.atan2(b[1]-a[1],b[0]-a[0])
ENTRANCES=[(i,e,*entry_pose(e,t)) for i,e,t in ENTRANCE_ANCHORS]
def rear_band(i):return 8.90
def entrance_width(i):return 5.65
def near_rear_tower(edge,x,d,half):
    return any((e==edge or (i==5 and edge in (4,5))) and hypot(x-ex,d-ed)<rear_band(i)*.5+half for i,e,ex,ed,_ in ENTRANCES)
def near_rear_door(edge,x,d,half):
    return any((e==edge or (i==5 and edge in (4,5))) and hypot(x-ex,d-ed)<entrance_width(i)*.5+half for i,e,ex,ed,_ in ENTRANCES)
def roof_height(n):
    return min(34.85,FIRST+(n-1)*PITCH+.06)
def top_at(x):
    return roof_height(next((n for a,b,n in WINGS if a-.01<=x<=b+.01),12))
def low_at(x):
    return next((z for c,w,z in ARCHES if abs(x-c)<w*.5-.001),0.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE=bpy.context.scene
random.seed(68)
RNG=np.random.default_rng(68)
MATS={}; PALETTE=[]; UVSIZE={}
GROUPS={}
def shade(k,code,rough=.7,metal=0,tile=None):
    rgb=[v/255 for v in bytes.fromhex(code)]
    m=bpy.data.materials.new('S68_'+k)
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
    quiet=k in ('Wall','LightWall','Plinth')
    noise=RNG.normal(0,.012 if quiet else .026,x.shape)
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
    ('Wall','c9b18f',.82,0,(3,3,6,6)),('LightWall','e3d6b7',.81,0,(3,3,6,6)),
    ('Olive','a1a575',.8),('Plinth','ac9775',.82,0,(2,1.6,5,4)),
    ('Roof','777c7d',.87),('Arch','b0a18a',.9),('Shadow','383c3e',.9),
    ('WhiteFrame','e2e4df',.45),('Silver','b5b9b8',.39,.22),
    ('Glazing','86a1af',.27,.15,(5,6,1,1)),('DarkGlass','5e7684',.32,.2),
    ('Curtain','b4bdb7',.65),('Opaque','8e989c',.66),
    ('Green','26843e',.43),('SignYellow','f8bd3d',.55),('RedStep','a16756',.82),
    ('Concrete','aaa49a',.88),('Steel','717c7c',.47,.36),('Door','455b61',.5),
    ('Asphalt','62676a',.9),('Gasket','354247',.78),('Ivory','f2ebd6',.72),
    ('Salmon','bb927a',.77),('BowOchre','b79874',.81),('Paving','a29382',.9,0,(2.4,1.6,8,6)),('StairCore','d1ba7d',.8),('Vent','c9b786',.85),('Weathered','a9a092',.78),('DeepGreen','427348',.58),('RedSign','b91f24',.58),('OzonBlue','2860da',.50),('BrownShutter','55453b',.76),('ShutterEdge','786257',.81),('Berry','7b2c8a',.58),('HippoGreen','84b440',.53),('Amber','d19a42',.78),('RedRail','a32c32',.52,.25),('PinkSign','ab527b',.58),('Wine','8a2851',.58),('TradeOrange','c38013',.58),('OwlTeal','194f50',.59),('OwlGold','e0c371',.50,.08)]:
    shade(*args)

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
def clip(ring,limit,keep_left):
    result=[]
    def inside(p):return p[0]<=limit+1e-8 if keep_left else p[0]>=limit-1e-8
    for a,b in zip(ring,ring[1:]+ring[:1]):
        ai,bi=inside(a),inside(b)
        if ai:result.append(a)
        if ai!=bi and abs(b[0]-a[0])>1e-9:
            t=(limit-a[0])/(b[0]-a[0]);result.append((limit,a[1]+(b[1]-a[1])*t))
    clean=[]
    for p in result:
        if not clean or math.dist(clean[-1],p)>1e-6:clean.append(p)
    if len(clean)>2 and math.dist(clean[0],clean[-1])<1e-6:clean.pop()
    return clean
def slab(a,b,bottom,top,group='Shell',wall='Wall'):
    ring=clip(clip(RING,a,False),b,True)
    if len(ring)<3:return
    # In Blender (X,-D,Z) the original ring is counterclockwise.
    for p,q in zip(ring,ring[1:]+ring[:1]):
        face(group,[(p[0],p[1],bottom),(q[0],q[1],bottom),(q[0],q[1],top),(p[0],p[1],top)],wall)
    coords=[Vector((x,-d,0)) for x,d in ring]
    for tri in tessellate_polygon([coords]):
        ids=[int(i) if isinstance(i,int) else min(range(len(coords)),key=lambda j:(coords[j]-i).length_squared) for i in tri]
        # Blender's tessellator returns local indices (or vertex references, handled separately below).
        pts=[ring[i] for i in ids]
        if sum(x*pts[(i+1)%3][1]-d*pts[(i+1)%3][0] for i,(x,d) in enumerate(pts))>0:pts.reverse()
        face(group,[(x,d,top) for x,d in pts],'Roof')
        face(group,[(x,d,bottom) for x,d in pts[::-1]],'Arch' if bottom>0 else 'Wall')

def massing():
    cuts=sorted({LEFT,RIGHT,*[a for a,b,n in WINGS],*[b for a,b,n in WINGS],*[c+s*w*.5 for c,w,z in ARCHES for s in (-1,1)]})
    for a,b in zip(cuts,cuts[1:]):
        if b-a>.001:
            mid=(a+b)*.5
            slab(a,b,low_at(mid),top_at(mid))
massing()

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
        o=bpy.data.objects.new('S68_'+k,mesh);SCENE.collection.objects.link(o)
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

# Architecture follows the actual boundary rather than a rectangular proxy.
def edge_sections():
    cuts=sorted({*[a for a,b,n in WINGS],*[b for a,b,n in WINGS],
                 *[c+s*w*.5 for c,w,z in ARCHES for s in (-1,1)]})
    for edge,(a,b) in enumerate(zip(RING,RING[1:]+RING[:1])):
        dx,dd=b[0]-a[0],b[1]-a[1]
        l=hypot(dx,dd)
        if l<.15:continue
        angle=math.atan2(dd,dx)
        ts=[0,1]+[(x-a[0])/dx for x in cuts if abs(dx)>1e-8 and .00001<(x-a[0])/dx<.99999]
        ts=sorted(set(ts))
        for t,u in zip(ts,ts[1:]):
            length=(u-t)*l
            if length<.1:continue
            mid=(t+u)*.5
            cx,cd=a[0]+mid*dx,a[1]+mid*dd
            yield edge,cx,cd,length,angle,low_at(cx),top_at(cx)

def window(p,u,z,w=1.48,h=1.57,air_conditioning=True):
    # Independent sash, mullion, reveal and sill, with restrained shades of glazing.
    p(u,.034,z,w+.14,.065,h+.13,'Shadow')
    p(u,.073,z,w,.049,h,'Glazing' if random.random()<.66 else random.choice(['DarkGlass','Curtain','Opaque']))
    for side in (-1,1):
        p(u+side*(w*.5-.035),.124,z,.071,.11,h,'WhiteFrame')
        p(u,.124,z+side*(h*.5-.034),w,.11,.068,'WhiteFrame')
    p(u,.128,z,.064,.11,h,'WhiteFrame')
    p(u,.17,z-h*.5-.07,w+.22,.31,.095,'Silver')
    # A minority of housings and curtains, typical lived-in residential façades.
    if random.random()<.055 and air_conditioning:
        p(u+.35,.28,z-h*.55-.28,.65,.38,.43,'Ivory')
        p(u+.35,.493,z-h*.55-.28,.48,.024,.27,'Opaque')

SOFFIT_BOWS=[]
SOFFIT_LOGGIAS=[]
SOFFIT_STAIRS=[]
OLD_REAR_BANDS=[]
def loggia(p,u,z,w=2.3,h=2.49,soffit=None):
    # White aluminium multi-pane enclosure, floor rail, lower opaque spandrel.
    p(u,.11,z,w+.28,.27,h+.23,'LightWall')
    p(u,.27,z,w+.03,.065,h-.06,'Shadow')
    panes=max(3,round(w/.66));dw=w/panes
    for j in range(panes):
        px=u-w*.5+dw*(j+.5)
        p(px,.315,z+.22,dw-.035,.052,h*.76,random.choices(['Glazing','DarkGlass','Curtain','Opaque'],[.60,.14,.12,.14])[0])
        p(px,.328,z-h*.39,dw-.025,.083,h*.22,random.choice(['Opaque','Curtain','Glazing']))
    for j in range(panes+1):
        p(u-w*.5+j*dw,.372,z,.062,.105,h,'WhiteFrame')
    for v in [-h*.5+.03,-h*.23,h*.5-.03]:
        p(u,.37,z+v,w+.08,.11,.069,'WhiteFrame')
    p(u,.38,z-h*.5-.06,w+.35,.25,.105,'LightWall')
    # Close the entire bottom from the original wall to the outer sill. It tucks
    # into the existing frame, with its own underside below the old sill (no z-fight).
    if soffit:soffit(u,.245,z-h*.5-.158,w+.35,.53,.12,'LightWall')

def rounded_bow(group,x,d,angle,centre,w,depth,bottom,hi):
    # Repeating bow-window towers confirmed by the long exact-address 2025 exterior.
    # Faceted convex arcs are generated as geometry, not photographs or normal-map illusions.
    # Each tower has a wider central five-pane bow and two narrower side bows.
    ca,sa=cos(angle),sin(angle)
    def world(u,v,z):return (x+u*ca-v*sa,d+u*sa+v*ca,z)
    p=plane(group,x,d,angle)
    width=min(w,9.3)
    central=width*.54
    side=(width-central)*.5
    spans=[(centre-width*.5+side*.5,side,2,.75*depth),
           (centre,central,5,depth),
           (centre+width*.5-side*.5,side,2,.75*depth)]
    # The wide solid mullion between the two glazed columns and white outer piers
    # are prominent on the close-up panorama, not just thin window sash.
    pier_lo=max(bottom,FIRST)
    if hi>pier_lo+.5:
        p(centre,.19+depth+.05,(pier_lo+hi)*.5,.26,.22,hi-pier_lo,'WhiteFrame')
        for side_i in (-1,1):
            p(centre+side_i*(width*.5-.11),.26,(pier_lo+hi)*.5,.25,.30,hi-pier_lo,'WhiteFrame')
    # True closed light-concrete bottom slab follows every segment of all three
    # bows. Previously only the vertical glazing / rails and crowns were present;
    # looking up from the sidewalk revealed the empty space behind the glass.
    levels=[FIRST+i*PITCH for i in range(11) if FIRST+i*PITCH>=bottom-1e-6 and FIRST+(i+1)*PITCH<=hi+.2]
    # Include the first residential level when its base equals FIRST.
    # The canopy slab on these five towers ends at 3.38 m; the new soffit
    # begins at FIRST-.12 (3.63 m), well clear of it.
    if levels:
        z=levels[0]
        zb,zt=z-.12,z+.055
        outline=[]
        for c,span,count,bump in spans:
            profile=[(c+(i/count-.5)*span,.19+.09+bump*sin(pi*i/count)**.68) for i in range(count+1)]
            outline.extend(profile if not outline else profile[1:])
        back=-.018
        for (u,v),(q,r) in zip(outline,outline[1:]):
            # In Blender coordinates (X,-D,Z) this ordering faces downward.
            # Adjacent strips share their exact boundary; no overlapping coplanar faces.
            footprint=[(u,back),(q,back),(q,r),(u,v)]
            face('BowSoffits',[world(a,b,zb) for a,b in footprint],'LightWall')
            face('BowSoffits',[world(a,b,zt) for a,b in footprint[::-1]],'LightWall')
            face('BowSoffits',[world(u,v,zb),world(q,r,zb),world(q,r,zt),world(u,v,zt)],'LightWall')
            face('BowSoffits',[world(q,back,zb),world(u,back,zb),world(u,back,zt),world(q,back,zt)],'LightWall')
        u,v=outline[0];q,r=outline[-1]
        face('BowSoffits',[world(u,back,zb),world(u,v,zb),world(u,v,zt),world(u,back,zt)],'LightWall')
        face('BowSoffits',[world(q,r,zb),world(q,back,zb),world(q,back,zt),world(q,r,zt)],'LightWall')
        SOFFIT_BOWS.append([x,d,angle,centre,width,depth,zb])
    # Seed only the previously omitted floor separately. Preserve the exact
    # historical materials/random sequence in every upper floor and shop.
    base_rng=random.Random(6811+round(x*100))
    for center,span,count,bump in spans:
        profile=[(center+(i/count-.5)*span, .19+bump*sin(pi*i/count)**.68) for i in range(count+1)]
        for z in levels:
            rng=base_rng if abs(z-FIRST)<1e-6 else random
            for j,(a,b) in enumerate(zip(profile,profile[1:])):
                u,v=a; q,r=b
                face(group,[world(u,v,z+.16),world(q,r,z+.16),world(q,r,z+PITCH-.13),world(u,v,z+PITCH-.13)],
                    rng.choices(['Glazing','DarkGlass','Curtain','Opaque'],[.60,.14,.15,.11])[0])
                # Opaque lower apron and a slim second horizontal rail on each floor.
                face(group,[world(u,v+.026,z+.08),world(q,r+.026,z+.08),
                      world(q,r+.026,z+.72),world(u,v+.026,z+.72)],rng.choice(['Opaque','Curtain','LightWall']))
                dl=hypot(q-u,r-v);phi=angle+math.atan2(r-v,q-u)
                mid_u,mid_v=(u+q)*.5,(v+r)*.5
                for zz,hh in [(z+.08,.105),(z+.74,.083),(z+PITCH-.10,.095)]:
                    wx,wd,_=world(mid_u,mid_v+.045,zz)
                    box(group,wx,wd,zz,dl+.04,.13,hh,'WhiteFrame',phi)
            for u,v in profile:
                p(u,v+.060,z+PITCH*.5,.087,.17,PITCH-.06,'WhiteFrame')
        # Rounded pale horizontal crown and broad blank ochre parapet above the main roof.
        for a,b in zip(profile,profile[1:]):
            u,v=a; q,r=b
            dl=hypot(q-u,r-v);phi=angle+math.atan2(r-v,q-u)
            for zz,hh,t,k in [(hi-.12,.36,.25,'WhiteFrame'),(hi+.47,.80,.24,'BowOchre'),(hi+.88,.07,.29,'Silver')]:
                wx,wd,_=world((u+q)*.5,(v+r)*.5+.06,zz)
                box('BowCrowns',wx,wd,zz,dl+.055,t,hh,k,phi)
        # Close sides back to the original face so silhouettes do not show holes.
        for u,v in (profile[0],profile[-1]):
            p(u,v*.5,max(bottom,FIRST)+(hi-max(bottom,FIRST))*.5,.11,v+.05,hi-max(bottom,FIRST),'LightWall')

def facades():
    for edge,x,d,l,angle,lo,hi in edge_sections():
        outside_d=cos(angle)
        front=outside_d>.34 and d>8
        rear=outside_d<-.35
        g='Avenue' if front else ('Courtyard' if rear else 'EndWalls')
        p=plane(g,x,d,angle)
        trim=plane('FacadeBands',x,d,angle)
        if lo<.01:
            trim(0,.026,.29,l,.066,.58,'Plinth')
            trim(0,.027,2.1,l,.055,3.04,'Plinth')
            trim(0,.06,3.68,l,.12,.17,'LightWall')
        trim(0,.055,hi+.18,l,.19,.36,'LightWall')
        trim(0,.085,hi+.37,l+.015,.25,.078,'Weathered')
        # Broad painted zones and bay glazing visible in the actual courtyard/avenue photographs.
        if front and d>23.8 and l>7.5:
            # Broad convex bays with the characteristic three-part white glazed tower.
            band=min(9.3,l*.75)
            offset=0
            rounded_bow('BowTowers',x,d,angle,offset,band,1.55,max(lo,FIRST),hi)
            for side in (-1,1):
                trim(side*(band*.5+.21),.029,(hi+max(lo,FIRST))*.5,.44,.061,hi-max(lo,FIRST),'Olive')
            zones=[(-l*.5+.48,-band*.5-.31),(band*.5+.31,l*.5-.48)]
        elif rear and l>10:
            band=min(3.35,l*.22)
            offset=0
            # Consume the exact historical random sequence without creating the
            # old arbitrarily spaced narrow glazing; new shafts are above the 7 doors.
            OLD_REAR_BANDS.append((edge,x,d,angle,band,lo,hi))
            for i in range(11):
                z=FIRST+(i+.50)*PITCH
                if z-1.28>=lo+.04 and z+1.32<hi-.02:
                    loggia(lambda *args:None,offset,z,band,2.50)
            zones=[(-l*.5+.5,-band*.5-.45),(band*.5+.45,l*.5-.5)]
        else:
            zones=[(-l*.5+.52,l*.5-.52)]
            if l>=5 and edge%3==0:
                trim(0,.025,(hi+max(lo,FIRST))*.5,min(l*.49,3.5),.05,hi-max(lo,FIRST),'Salmon' if front and edge%4==0 else ('Olive' if front or rear else 'StairCore'))
        for left,right in zones:
            width=right-left
            if width<1.10:continue
            num=max(1,int((width+.24)/2.95))
            cell=width/num
            for j in range(num):
                u=left+cell*(j+.5)
                for i in range(11):
                    z=FIRST+(i+.50)*PITCH
                    if z-.85<lo+.03 or z+.9>hi-.03:continue
                    if front and abs(x+u*cos(angle)-47.0)<1.9 and abs(z-9.10)<1.75:continue
                    ww=min(1.58,cell*.72)
                    if ww>=.78:
                        wx,wd=x+u*cos(angle),d+u*sin(angle)
                        covered=edge==1 or (rear and near_rear_tower(edge,wx,wd,ww*.5+.12))
                        if edge==9:
                            # Preserve random choices while replacing only the three generic
                            # columns underlying the photographed northern glazed bay.
                            a,b=RING[9:11]
                            el=hypot(b[0]-a[0],b[1]-a[1])
                            dot=((wx-a[0])*(b[0]-a[0])+(wd-a[1])*(b[1]-a[1]))/el
                            covered=covered or abs(dot-.50*el)<.12*el+ww*.5+.12
                        window((lambda *args:None) if covered else p,u,z,ww,1.56)
                if lo<.01 and cell>1.3 and not front:
                    # No cellar/transom window protruding through a real entrance.
                    # Consume the old random draws even when suppressing geometry;
                    # all upper floors and front facade keep their original variants.
                    w=min(1.42,cell*.73)
                    wx,wd=x+u*cos(angle),d+u*sin(angle)
                    overlaps=edge==1 or (rear and near_rear_door(edge,wx,wd,w*.5+.12))
                    # A protruding cellar A/C at the newly restored #5 ramp
                    # occupied the real player capsule at v=.47; suppress only
                    # those low service boxes in its access lane, never the glazing.
                    _,_,ex,ed,ea=next(e for e in ENTRANCES if e[0]==5)
                    eu=(wx-ex)*cos(ea)+(wd-ed)*sin(ea)
                    clear_of_fifth_ramp=not (edge in (3,4,5) and -11.1<eu<-2.25)
                    window((lambda *args:None) if overlaps else p,u,2.07,w,1.35,air_conditioning=clear_of_fifth_ramp)
        # Exact south gable is a solid sandy wall with horizontal seams, not a row
        # of apartment windows or a second glass shop facade. Preserve its OSM wall.
        if edge==1:
            for i in range(1,11,2):
                z=FIRST+i*PITCH
                if lo+.05<z<hi-.14:trim(0,.025,z,l,.060,.075,'Weathered')
        # Discreet joints mark floor slabs on recessed portions; no false seams across arches.
        if l>3 and front and d<=22:
            for i in range(1,11,2):
                z=FIRST+i*PITCH
                if lo+.05<z<hi-.14:trim(0,.018,z,l,.05,.077,'LightWall')

def perimeter(x,front,ring=RING):
    crossings=[]
    for edge,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
        if abs(b[0]-a[0])<1e-8:continue
        t=(x-a[0])/(b[0]-a[0])
        if -.00001<=t<=1.00001:
            d=a[1]+t*(b[1]-a[1])
            crossings.append((d,math.atan2(b[1]-a[1],b[0]-a[0]),edge))
    if not crossings:raise ValueError(x)
    return (max if front else min)(crossings,key=lambda a:a[0])

def courtyard_towers():
    # Photographic reference: white stairwell belt directly above each numbered
    # entrance, horizontal rows of gray windows separated by solid white spandrels;
    # adjacent rectangular bays with ochre lower walls and white aluminum frames.
    rng=random.Random(6804)
    panes=['Glazing','DarkGlass','Curtain','Opaque']
    def shadepane():return rng.choices(panes,[.62,.13,.15,.10])[0]
    for i,edge,x,d,angle in ENTRANCES:
        width=rear_band(i)
        legacy5_rng=rng.getstate() if i==5 else None
        mid=width*.58
        side=(width-mid)*.5-.07
        side_depth=.90
        hi=top_at(x);base=FIRST-.018
        # Identical seven projecting stair cores: centre foremost, both matching
        # ochre balcony wings recessed, ordinary windows at the original wall.
        depth=1.42
        g='Stairwell_%d'%i
        p=plane(g,x,d,angle);slabp=plane('StairBaySoffits',x,d,angle)
        slabp(0,depth*.5-.008,base-.075,mid+.12,depth+.045,.15,'LightWall')
        p(0,depth*.5-.008,(base+hi)*.5,mid+.10,depth+.04,hi-base,'LightWall')
        SOFFIT_STAIRS.append([x,d,angle,mid,depth,base-.15])
        # A restrained ochre cap, under the established maximum roof elevation.
        # Continuous stepped cap with a dark closed roof and a white parapet lip,
        # traced from the latest overhead reference. Orthogonal miters prevent
        # coplanar-overlapping boxes or gaps at the two re-entrant corners.
        C=mid*.5+.065;U=mid*.5+side+.075
        ds=side_depth+.065;dc=depth+.065;back=-.038
        outline=[(-U,back),(U,back),(U,ds),(C,ds),(C,dc),(-C,dc),(-C,ds),(-U,ds)]
        inset=[];rim=.12
        for k,b in enumerate(outline):
            a=outline[k-1];c=outline[(k+1)%len(outline)]
            norm=lambda v:(-v[1]/hypot(*v),v[0]/hypot(*v))
            n0=norm((b[0]-a[0],b[1]-a[1]));n1=norm((c[0]-b[0],c[1]-b[1]))
            inset.append((b[0]+rim*(n0[0]+n1[0]),b[1]+rim*(n0[1]+n1[1])))
        ca,sa=cos(angle),sin(angle)
        world=lambda pt:(x+pt[0]*ca-pt[1]*sa,d+pt[0]*sa+pt[1]*ca)
        prism(g,list(map(world,outline)),hi-.02,hi+.57,'BowOchre')
        prism(g,list(map(world,inset)),hi+.57,hi+.62,'Roof')
        for k,a in enumerate(outline):
            j=(k+1)%len(outline)
            prism(g,list(map(world,[a,outline[j],inset[j],inset[k]])),hi+.57,hi+.69,'LightWall')
        for k in range(11):
            z=FIRST+(k+.5)*PITCH
            if z+1.32>=hi-.02:continue
            # Horizontal window belt: real glass only in the opening, substantial
            # solid white material above and below it on every storey.
            ww=mid-.39;wh=1.48;v=depth+.04;sz=z+.12
            p(0,v,sz,ww+.08,.075,wh+.10,'Gasket')
            columns=max(4,min(6,round(ww/.74)));dw=ww/columns
            for j in range(columns):
                u=-ww*.5+dw*(j+.5)
                p(u,v+.044,sz,dw-.035,.045,wh-.04,shadepane())
            for j in range(columns+1):p(-ww*.5+dw*j,v+.086,sz,.052,.09,wh,'WhiteFrame')
            for dz in (-wh*.5,wh*.5):p(0,v+.086,sz+dz,ww+.08,.09,.062,'WhiteFrame')
            for flank in (-1,1):
                u=flank*(mid*.5+side*.5+.03)
                dep=side_depth;floor=z-PITCH*.5+.054;top=floor+.145
                sp=plane('LoggiaSoffits',x,d,angle)
                sp(u,dep*.5-.008,floor+.075,side+.03,dep+.03,.15,'LightWall')
                SOFFIT_LOGGIAS.append([x,d,angle,u,side,dep,floor])
                p(u,dep*.5-.008,top+.48,side,dep+.01,.96,'StairCore')
                wh=1.60;wz=top+.96+wh*.5
                p(u,dep*.5-.008,wz,side,dep+.012,wh,'LightWall')
                gl=dep+.025;n=max(1,min(3,round((side-.12)/.51)));dw=(side-.12)/n
                for j in range(n):p(u-(side-.12)*.5+dw*(j+.5),gl,wz,dw-.046,.065,wh-.11,shadepane())
                for j in range(n+1):p(u-(side-.12)*.5+dw*j,gl+.044,wz,.052,.082,wh,'WhiteFrame')
                for dz in (-wh*.5,wh*.5):p(u,gl+.044,wz+dz,side+.03,.082,.061,'WhiteFrame')
                for f in (-1,1):
                    su=u+f*(side*.5+.032)
                    p(su,dep*.50,wz,.06,dep*.78,wh-.11,shadepane())
                    p(su+f*.036,dep*.50,wz,.066,.054,wh,'WhiteFrame')
                    for dd in (-dep*.38,dep*.38):p(su+f*.036,dep*.50+dd,wz,.066,.065,wh,'WhiteFrame')
                    for zz in (-wh*.5,wh*.5):p(su+f*.036,dep*.50,wz+zz,.066,dep*.80,.058,'WhiteFrame')
        if legacy5_rng is not None:
            # Old narrow #5 used four main, two return and six loggia panes
            # per visible level. Keep downstream #4→#1 material variants bit exact.
            rng.setstate(legacy5_rng)
            for k in range(11):
                z=FIRST+(k+.5)*PITCH
                if z+1.32<hi-.02:
                    for _ in range(12):shadepane()
    # The former two fictitious corner towers may leave an empty window bay.
    # Restore simple ordinary windows at old band sites not occupied by the real 7.
    state=random.getstate();random.seed(6805)
    for e,x,d,angle,band,lo,hi in OLD_REAR_BANDS:
        p=plane('Courtyard',x,d,angle)
        for u in (-.80,.80):
            wx,wd=x+u*cos(angle),d+u*sin(angle)
            old5x,old5d,_=entry_pose(4,.65103679,ORIGINAL_RING)
            oldcovered=any(ee==e and ii!=5 and hypot(wx-ex,wd-ed)<rear_band(ii)*.5+.85
                           for ii,ee,ex,ed,_ in ENTRANCES)
            oldcovered=oldcovered or (e==4 and hypot(wx-old5x,wd-old5d)<3.42*.5+.85)
            covered=(e==1 or near_rear_tower(e,wx,wd,.85))
            if oldcovered and covered:continue
            prior=random.getstate()
            for j in range(11):
                z=FIRST+(j+.50)*PITCH
                if z-.85>=lo+.03 and z+.9<=hi-.03:window((lambda *args:None) if covered else p,u,z,1.32,1.56)
            if oldcovered:random.setstate(prior)
    random.setstate(state)
def entrances():
    # True courtyard entrance style: wide low brown flat canopy, metal doors,
    # beige plaster below, brick steps and simple dark railings. #5 now shares
    # the standard geometry on its straight section.
    for i,edge,x,d,angle in ENTRANCES:
        group='Entrance_%d'%i;p=plane(group,x,d,angle)
        width=entrance_width(i);platform=width-.30
        ca,sa=cos(angle),sin(angle)
        def ws(u,v,z):return (x+u*ca-v*sa,d+u*sa+v*ca,z)
        p(0,.13,1.55,width-.25,.31,3.10,'StairCore')
        doors=[(0,1.08,'BrownShutter'),(-1.64,.95,'BrownShutter'),(1.64,.95,'Door')]
        for u,w,m in doors:
            p(u,.34,1.55,w+.11,.12,2.30,'Shadow')
            p(u,.405,1.55,w,.11,2.24,m)
            p(u+w*.29,.49,1.42,.09,.10,.24,'Steel')
            for s in (-1,1):p(u+s*w*.5,.47,1.55,.055,.10,2.24,'BrownShutter')
        p(.73,.32,1.60,.31,.06,.54,'Ivory')
        # Three supported shallow risers. Wide red-brick faced podium, paved treads.
        p(0,.74,.195,platform,1.50,.39,'RedStep')
        p(0,.74,.405,platform,1.50,.03,'Paving')
        p(0,1.66,.125,platform,.36,.25,'RedStep');p(0,1.66,.265,platform,.36,.03,'Paving')
        p(0,2.00,.055,platform,.34,.11,'RedStep');p(0,2.00,.125,platform,.34,.03,'Paving')
        p(0,2.29,.020,platform,.26,.04,'Paving')
        # Solid brown fascia and dark flat roof; slim matching support columns at sides.
        p(0,.87,3.105,width,2.03,.22,'BowOchre')
        p(0,1.84,3.105,width,.12,.25,'BrownShutter')
        for side in (-1,1):
            p(side*(width*.5-.11),.87,3.105,.18,2.03,.25,'BrownShutter')
            p(side*(width*.5-.21),1.52,1.66,.095,.095,2.62,'BrownShutter')
        p(0,.87,3.25,width+.04,2.07,.06,'Roof')
        # Stair side rail posts meet each real step; preserve clear central approach.
        for flank in (-1,1):
            u=flank*(platform*.5-.14)
            mounts=[(.76,.42),(1.40,.42),(1.66,.28),(2.00,.14),(2.30,.04)]
            # Keep the left edge of the upper landing open to its side ramp;
            # the lower stair treads retain their side handrail.
            if flank==-1:mounts=mounts[2:]
            for v,z in mounts:p(u,v,z+.42,.052,.052,.84,'Steel')
            for (v0,z0),(v1,z1) in zip(mounts,mounts[1:]):
                rod(group,ws(u,v0,z0+.84),ws(u,v1,z1+.84),.038,'Steel')
        p(0,.49,2.83,.60,.075,.28,'DeepGreen')
        letter(str(i), x-.55*sin(angle), d+.55*cos(angle),2.83,.23,.20,'Ivory',angle)
        courtyard_ramp(i,x,d,angle,platform)
        print('S68_ENTRANCE',i,edge,round(x,3),round(d,3),flush=True)
    # Trim the actual two rectangular drive-through openings, not closed decorative arches.
    for x,w,h in ARCHES:
        for front in (True,False):
            d,angle,_=perimeter(x,front)
            p=plane('Passages',x,d,angle)
            short=w*.92
            p(0,.057,h+.19,short,.20,.38,'LightWall')
            for side in (-1,1):
                p(side*(short*.5+.27),.075,h*.5,.34,.18,h,'LightWall')
        # Narrow joint lines under the lintel are above the traffic envelope.
        df,_,_=perimeter(x,True);dr,_,_=perimeter(x,False)
        # Actual traversable road bed, a thin asphalt slab rather than landscape geometry.
        sample=[x-w*.5+.04,x,x+w*.5-.04]
        road_back=min(perimeter(v,False)[0] for v in sample)-.85
        road_front=max(perimeter(v,True)[0] for v in sample)+1.25
        box('PassagePaving',x,(road_back+road_front)*.5,.022,w-.08,road_front-road_back,.044,'Asphalt')
        for t in (.20,.50,.80):
            box('Passages',x,dr+(df-dr)*t,h-.035,w*.78,.13,.07,'Concrete')

def rooftop():
    # Roof shaft housings and vents from the courtyard reference, no speculative rooftop interiors.
    for i,(a,b,n) in enumerate(WINGS):
        x=(a+b)*.5;hi=roof_height(n)
        d1,_,_=perimeter(x,False,ORIGINAL_RING);d2,_,_=perimeter(x,True,ORIGINAL_RING)
        d=d1+(d2-d1)*.49
        # Seven nearly square shaft caps visible in the satellite image. Same center
        # and height as V3; 4.62 m overall, flat dark roofing and a pale perimeter.
        box('RoofShafts',x,d,hi+.42,4.40,4.40,.84,'Vent')
        box('RoofShafts',x,d,hi+.88,4.26,4.26,.15,'Roof')
        for side in (-1,1):
            box('RoofShafts',x+side*2.22,d,hi+.88,.18,4.62,.15,'LightWall')
            box('RoofShafts',x,d+side*2.22,hi+.88,4.26,.18,.15,'LightWall')
        for v in (-.65,0,.65):box('RoofShafts',x+v,d-2.215,hi+.49,.28,.15,.28,'Shadow')
        for j in range(3):
            px=x+(j-1)*4.8
            if not (a+.6<px<b-.6):continue
            df,_,_=perimeter(px,True,ORIGINAL_RING);dr,_,_=perimeter(px,False,ORIGINAL_RING)
            pd=dr+(df-dr)*(.31 if j%2 else .66)
            box('RoofDetails',px,pd,hi+.28,.81,.82,.56,'Vent')
            box('RoofDetails',px,pd,hi+.60,.98,.99,.10,'Roof')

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

# North to south: local X increases toward southwest. Store ranges follow the supplied
# 2025 panorama/map sequence. Boundaries within angled wing returns are approximate.
# x0, x1, label, fascia colour, lettering, back wall, construction
SHOPS=[
 # Edge 9 uses the measured glazed northern retail frontage below. Keep its
 # historical ranges solely for the legacy RNG sequence and adjacent sign logic.
 (-108.64,-94,'СЕНСАЦИЯ','Ivory','Wine','Plinth','normal'),
 (-94,-78,'САНТЕХРЕСУРС','RedSign','Ivory','Plinth','plumbing'),
 (-78,-68,'ЗОО ЦЕНТР Minikus','Ivory','Green','Plinth','normal'),
 (-68,-58,'КРАСНОЕ&БЕЛОЕ','RedSign','Ivory','Salmon','normal'),
 (-58,-53.20,'МИР ВКУСА','StairCore','RedSign','Plinth','normal'),
 (-45.46,-37.5,'ЗОЛОТАЯ СОВА','OwlTeal','OwlGold','Concrete','owl'),
 (-37.5,-28.5,'ТВИАНИ','BrownShutter','Ivory','Plinth','normal'),
 (-28.5,-18,'ЭЛЕКТРИКА ДЛЯ ДОМА','Ivory','TradeOrange','LightWall','normal'),
 (-18,-10.5,'КОСМО СУШИ','Shadow','Ivory','Plinth','normal'),
 (-10.5,-3,'ДА АПТЕКА','Ivory','Green','Plinth','normal'),
 (-3,6.8,'АПТЕКАПЛЮС','OzonBlue','Ivory','LightWall','normal'),
 (6.8,16.5,'БИРМА','SignYellow','Shadow','Plinth','normal'),
 (16.5,23.0,'ФАБРИКА ДВЕРЕЙ','RedSign','Ivory','Plinth','normal'),
 (23,27.7,'АПТЕКА','Ivory','Green','Plinth','normal'),
 (27.7,31.0,'','Shadow','SignYellow','Plinth','dog'),
 (31.0,35.40,'КОТОПЁС ЗООМАГАЗИН','Ivory','DeepGreen','Plinth','normal'),
 (43.13,49.25,'WILDBERRIES','Berry','Ivory','Plinth','normal'),
 (49.25,62.8,'МАРИЯ-РА','StairCore','Green','StairCore','maria'),
 (62.8,68.4,'СЛАВИЦА','Ivory','DeepGreen','Plinth','normal'),
 (68.4,80.0,'','StairCore','Ivory','Concrete','service'),
 (80.0,88.25,'Бочковое','RedSign','Ivory','Amber','beer'),
 (88.25,93.2,'OZON','Ivory','OzonBlue','LightWall','ozon'),
 (93.2,106.0,'бегемаг','RedSign','Ivory','LightWall','begemag'),
]
def unit_at(x):
    return next((u for u in SHOPS if u[0]-1e-5<=x<=u[1]+1e-5),None)
def normal(edge):
    a,b=RING[edge%len(RING)],RING[(edge+1)%len(RING)]
    dx,dy=b[0]-a[0],b[1]-a[1]
    l=hypot(dx,dy)
    return (-dy/l,dx/l)
def offset_vertex(i,d):
    i%=len(RING)
    a,b=normal((i-1)%len(RING)),normal(i)
    denom=max(.25,1+a[0]*b[0]+a[1]*b[1])
    v=((a[0]+b[0])*d/denom,(a[1]+b[1])*d/denom)
    scale=min(1,abs(d)*1.8/max(.001,hypot(*v)))
    p=RING[i]
    return (p[0]+v[0]*scale,p[1]+v[1]*scale)
def portal_region(x):
    lo,hi=-1e9,1e9
    for c,w,_ in ARCHES:
        if x<c:hi=min(hi,c-w*.5)
        else:lo=max(lo,c+w*.5)
    return lo,hi
def gallery_segments():
    cuts=sorted({*[a for a,b,*_ in SHOPS],*[b for a,b,*_ in SHOPS],
                 *[c+s*w*.5 for c,w,z in ARCHES for s in (-1,1)]})
    for edge in [*range(9,36),0,1]:
        a,b=RING[edge],RING[(edge+1)%len(RING)];dx,dd=b[0]-a[0],b[1]-a[1];l=hypot(dx,dd)
        angle=math.atan2(dd,dx)
        ts=[0,1]+[(x-a[0])/dx for x in cuts if abs(dx)>1e-8 and .000001<(x-a[0])/dx<.999999]
        ts=sorted(set(ts))
        for t,u in zip(ts,ts[1:]):
            middle=(t+u)*.5;x=a[0]+middle*dx;d=a[1]+middle*dd
            spec=unit_at(x)
            if not spec or low_at(x)>.01 or (u-t)*l<.065:continue
            yield edge,t,u,x,d,(u-t)*l,angle,spec
# Actual center retail arcade runs straight across the recess behind
# Электрика для дома – Космо Суши – Да аптека. Its residential wall
# still follows the exact KMC1 footprint. Only the projecting bands and
# supports span the existing recess; adjacent gallery miters remain intact.
STRAIGHT_GALLERY_EDGES=range(17,22)
STRAIGHT_GALLERY_X=(RING[17][0],RING[22][0])
STRAIGHT_GALLERY_POSTS=(-36.4,-32.0,-28.5,-23.25,-18.0,-14.25,-10.5,-6.75,-3.0,1.3)

def straight_gallery_point(x,offset):
    a=offset_vertex(17,offset);b=offset_vertex(22,offset)
    t=(x-STRAIGHT_GALLERY_X[0])/(STRAIGHT_GALLERY_X[1]-STRAIGHT_GALLERY_X[0])
    return (a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))

# Adjacent BirMa recess: keep V13's segment 17→22 bit for bit and
# join the next straight segment at the identical original miter vertex 22.
# Only outer arcade geometry gets stretched; the rear shops and apartments
# retain every original residential contour vertex, window and doorway.
BIRMA_GALLERY_EDGES=range(22,26)
BIRMA_GALLERY_X=(RING[22][0],RING[26][0])
BIRMA_GALLERY_POSTS=(5.3,9.8,14.4,19.1,23.7,28.2)
def birma_gallery_point(x,offset):
    a=offset_vertex(22,offset);b=offset_vertex(26,offset)
    t=(x-BIRMA_GALLERY_X[0])/(BIRMA_GALLERY_X[1]-BIRMA_GALLERY_X[0])
    return (a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))

def segment_point(edge,t,offset,reg):
    if edge in STRAIGHT_GALLERY_EDGES and offset>=3.0:
        wallx=RING[edge][0]+t*(RING[edge+1][0]-RING[edge][0])
        x,y=straight_gallery_point(wallx,offset)
    elif edge in BIRMA_GALLERY_EDGES and offset>=3.0:
        wallx=RING[edge][0]+t*(RING[edge+1][0]-RING[edge][0])
        x,y=birma_gallery_point(wallx,offset)
    else:
        a=offset_vertex(edge,offset);b=offset_vertex(edge+1,offset)
        x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1])
    return (max(reg[0],min(reg[1],x)),y)

def straight_gallery_supports():
    a,b=(straight_gallery_point(x,3.36) for x in STRAIGHT_GALLERY_X)
    angle=math.atan2(b[1]-a[1],b[0]-a[0])
    # Consistent spacing, supports at tenant divisions instead of at
    # every little angled rear-wall subdivision. Leave a free aisle.
    for x in STRAIGHT_GALLERY_POSTS:
        cx,cd=straight_gallery_point(x,3.36)
        cp=plane('GalleryColumns',cx,cd,angle)
        cp(0,0,1.84,.70,.76,2.84,'StairCore')
        cp(0,0,.74,.76,.80,.62,'Ivory')
        cp(0,.14,3.89,.78,.70,.16,'StairCore')
        cp(0,0,.47,.86,.88,.10,'Plinth')
    print(f'S68_STRAIGHT_GALLERY_PASS: {len(STRAIGHT_GALLERY_POSTS)} posts, continuous frontage A={a} B={b}',flush=True)
def birma_gallery_supports():
    a,b=(birma_gallery_point(x,3.36) for x in BIRMA_GALLERY_X)
    angle=math.atan2(b[1]-a[1],b[0]-a[0])
    for x in BIRMA_GALLERY_POSTS:
        cx,cd=birma_gallery_point(x,3.36)
        cp=plane('GalleryColumns',cx,cd,angle)
        cp(0,0,1.84,.70,.76,2.84,'StairCore')
        cp(0,0,.74,.76,.80,.62,'Ivory')
        cp(0,.14,3.89,.78,.70,.16,'StairCore')
        cp(0,0,.47,.86,.88,.10,'Plinth')
    # Join exactly across the previous endpoint, for every fascia/floor depth.
    for offset in (3.71,3.75,3.98,3.99,4.0,4.02,4.08,4.34,4.60,4.73,5.08):
        assert math.dist(straight_gallery_point(STRAIGHT_GALLERY_X[1],offset),birma_gallery_point(BIRMA_GALLERY_X[0],offset))<1e-8
    print(f'S68_BIRMA_GALLERY_PASS: {len(BIRMA_GALLERY_POSTS)} posts, continuous frontage A={a} B={b}',flush=True)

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
def band(seg,group,inside,outside,low,high,mat):
    edge,t,u,x,d,l,angle,spec=seg;reg=portal_region(x)
    prism(group,[segment_point(edge,t,inside,reg),segment_point(edge,u,inside,reg),
                 segment_point(edge,u,outside,reg),segment_point(edge,t,outside,reg)],low,high,mat)
def stencil(p,centre,z,w,h,style,wall):
    """Shop glass or solid panels fitted to the back wall, never the outer column line."""
    face_offset=.26 if style!='begemag' else 3.36
    p(centre,face_offset-.09,z,w,.16,h+.27,wall)
    p(centre,face_offset+.009,z,w-.10,.042,h-.08,random.choice(['Glazing','DarkGlass','Curtain']))
    p(centre,face_offset+.06,z,.067,.09,h,'WhiteFrame')
    for s in (-1,1):
        p(centre+s*(w*.5-.045),face_offset+.064,z,.085,.12,h+.06,'WhiteFrame')
        p(centre,face_offset+.065,z+s*(h*.5-.035),w,.12,.07,'WhiteFrame')

def entrance_door(p,style,u=0,width=1.80):
    depth=3.36 if style=='begemag' else .31
    p(u,depth-.08,1.79,width+.14,.12,2.38,'WhiteFrame')
    for side in (-1,1):
        p(u+side*width*.25,depth+.07,1.79,width*.48,.065,2.25,'DarkGlass')
        p(u+side*.15,depth+.155,1.53,.042,.12,.38,'Silver')
        p(u+side*width*.5,depth+.12,1.77,.066,.12,2.38,'WhiteFrame')
    p(u,depth+.115,1.79,.084,.11,2.36,'WhiteFrame')

def shutter(p,u,width,depth=.34):
    p(u,depth-.070,1.79,width+.16,.17,2.46,'Shadow')
    p(u,depth+.023,1.79,width,.063,2.35,'BrownShutter')
    for j in range(22):
        p(u,depth+.064,.69+j*.105,width,.045,.026,'ShutterEdge')
    p(u,depth+.1,2.99,width+.24,.17,.22,'BrownShutter')
    for s in (-1,1):p(u+s*(width*.5+.026),depth+.074,1.79,.082,.14,2.44,'Steel')

def rod(group,a,b,r,mat):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized();u=axis.orthogonal().normalized()*r;v=axis.cross(u)
    arr=[u*cos(2*pi*i/8)+v*sin(2*pi*i/8) for i in range(8)]
    for i,k in enumerate(arr):
        j=arr[i-1]
        face(group,[a+k,a+j,b+j,b+k],mat)
    face(group,[a+k for k in arr],mat)
    face(group,[b+k for k in arr[::-1]],mat)
COURTYARD_RAMPS=[]
def courtyard_ramp(i,x,d,angle,platform):
    # Left means negative local u when viewed from the courtyard. All ramps lead
    # to the same 0.42 m-high entry terrace; the lower end rests on the ground.
    # Now every landing follows its own straight facade, including #5. #6 ends
    # before the first portal, leaving its full vehicle opening untouched.
    group='EntranceRamp_%d'%i;rp=plane(group,x,d,angle)
    ca,sa=cos(angle),sin(angle)
    def ws(u,v,z):return (x+u*ca-v*sa,d+u*sa+v*ca,z)
    v0=.78;wide=1.35;half=wide*.5;lo=.04;hi=.42
    edge=-platform*.5
    top_len=1.00 if i==6 else 1.22
    run=4.70 if i==6 else 5.20
    low_len=.95 if i==6 else 1.10
    high=(edge-top_len,v0)
    # On #5 only, angle the ramp's lower end half a metre outward so its
    # inner rail clears the adjacent edge 3 without hiding inside the wall.
    low=(high[0]-run,v0+(.50 if i==5 else 0))
    top=(edge-top_len*.5,v0);lower=(low[0]-low_len*.5,low[1])
    corner=top
    rp(*top,hi*.5,top_len,wide,hi,'Concrete')
    rp(*lower,lo*.5,low_len,wide,lo,'Concrete')
    exit_points=[(edge+.68,v0)]
    planter=(top[0],1.99)
    du,dv=(high[0]-low[0])/run,(high[1]-low[1])/run
    pu,pv=(0,1) if i==5 else (-dv,du)
    def uv(t,side):return (low[0]+(high[0]-low[0])*t+pu*side,low[1]+(high[1]-low[1])*t+pv*side)
    def z(t):return lo+(hi-lo)*t
    def strip(s0,s1,raise0,raise1,material,base_ground=False):
        corners=[(0,s1),(1,s1),(1,s0),(0,s0)]
        top_face=[ws(*uv(t,s),z(t)+raise1) for t,s in corners]
        bottom_face=[ws(*uv(t,s),0 if base_ground else z(t)+raise0) for t,s in corners]
        face(group,top_face,material)
        face(group,bottom_face[::-1],'Concrete')
        for k in range(4):
            j=(k+1)%4
            face(group,[bottom_face[k],bottom_face[j],top_face[j],top_face[k]],'RedStep' if base_ground else material)
    strip(-half,half,0,0,'Concrete',True)
    # Low support kerbs along the incline: closed matching wedges; no suspended sheet.
    strip(-half,-half+.10,0,.085,'LightWall')
    strip(half-.10,half,0,.085,'LightWall')
    for side in (-half+.045,half-.045):
        mounts=[j/5 for j in range(6)]
        for t in mounts:
            u,v=uv(t,side);rp(u,v,z(t)+.47,.055,.055,.90,'Steel')
        for t0,t1 in zip(mounts,mounts[1:]):
            for rise,r in ((.92,.037),(.49,.026)):
                rod(group,ws(*uv(t0,side),z(t0)+rise),ws(*uv(t1,side),z(t1)+rise),r,'Steel')
    # Short guard rails on the landing edges, without any rail across the usable
    # route from the incline to the doorway or back to the courtyard.
    for v in (v0-half+.045,v0+half-.045):
        u=edge-.08
        rp(u,v,hi+.45,.055,.055,.90,'Steel')
        rod(group,ws(high[0],v,hi+.92),ws(u,v,hi+.90),.037,'Steel')
    # Small brown soil bed with low brick surround seen beside the side ramp.
    # Keep it outside the access lane and stairs; no invented plants.
    fp=plane('EntrancePlanters',x,d,angle);u,v=planter;pw=.95;pd=.75;b=.09
    fp(u,v,.175,pw,pd,.35,'BrownShutter')
    for s in (-1,1):
        fp(u+s*(pw*.5-b*.5),v,.21,b,pd,.42,'RedStep')
        fp(u,v+s*(pd*.5-b*.5),.21,pw-2*b,b,.42,'RedStep')
    COURTYARD_RAMPS.append(dict(number=i,x=x,d=d,angle=angle,low=low,high=high,corner=corner,top=top,lower=lower,
                                  exit=exit_points,width=wide,run=run,elevations=[lo,hi],planter=planter))
def rails(p,group,x,d,angle,centres,mat='Steel',wide=False):
    ca,sa=cos(angle),sin(angle)
    def world(u,v,z):return (x+u*ca-v*sa,d+u*sa+v*ca,z)
    mounts=[(3.82,.42),(4.19,.28),(4.52,.14),(4.92,.045)] if not wide else [(4.61,.42),(4.97,.28),(5.23,.14),(5.51,.045)]
    for u in centres:
        for v,z in mounts:
            p(u,v,z+.45,.066,.066,.90,mat)
        # A continuous sloped upper rail with vertical supports terminating in the step treads.
        for (v0,z0),(v1,z1) in zip(mounts,mounts[1:]):
            rod(group,world(u,v0,z0+.90),world(u,v1,z1+.90),.043,mat)
            rod(group,world(u,v0,z0+.44),world(u,v1,z1+.44),.029,mat)

def access_ramp(p,x,d,angle,l):
    # Walkable, fully supported wedge; rise from ground-level landing (.045)
    # to the elevated store terrace (.42). 0.375 / 5.4 = 6.94% slope.
    ca,sa=cos(angle),sin(angle)
    def ws(u,v,z):return (x+u*ca-v*sa,d+u*sa+v*ca,z)
    half=min(l*.37,2.7)
    high,low=.42,.045
    inner,outer=5.62,6.86
    corners=[(-half,inner,high),(-half,outer,high),(half,outer,low),(half,inner,low)]
    top=[ws(*q) for q in corners]
    bottom=[ws(u,v,0) for u,v,z in corners]
    face('RetailRamp',top,'Concrete')
    face('RetailRamp',bottom[::-1],'Concrete')
    for i in range(4):
        j=(i+1)%4
        face('RetailRamp',[bottom[i],bottom[j],top[j],top[i]],'Concrete')
    rp=plane('RetailRamp',x,d,angle)
    # Wide upper turn platform joins the terrace without a step or unsupported sheet.
    rp(-half-.71,5.575,.21,1.45,2.65,.42,'Concrete')
    rp(half+.64,6.15,.0225,1.30,1.42,.045,'Paving')
    for side in (inner+.07,outer-.07):
        for j in range(6):
            u=-half+2*half*j/5;z=high-(high-low)*j/5
            p(u,side,z+.45,.066,.066,.90,'Silver')
            if j:
                a=-half+2*half*(j-1)/5;h=high-(high-low)*(j-1)/5
                rod('RetailRailings',ws(a,side,h+.90),ws(u,side,z+.90),.043,'Silver')
                rod('RetailRailings',ws(a,side,h+.44),ws(u,side,z+.44),.027,'Silver')
    # Guard the outer edge of the upper resting platform; leave the entrance end open.
    for u in (-half-1.36,-half-.71,-half-.02):p(u,outer-.07,high+.45,.066,.066,.90,'Silver')
    rod('RetailRailings',ws(-half-1.36,outer-.07,high+.90),ws(-half-.02,outer-.07,high+.90),.043,'Silver')

def disk_on(group,x,d,angle,u,v,z,rx,rz,k):
    ca,sa=cos(angle),sin(angle)
    face(group,[(x+(u+rx*cos(i*2*pi/36))*ca-v*sa,
                 d+(u+rx*cos(i*2*pi/36))*sa+v*ca,z+rz*sin(i*2*pi/36)) for i in range(36)],k)

# 2025 panorama: one straight Begemag storefront, a single perpendicular
# gray service return at the southern end. It must not trace the apartment
# footprint recesses. Keep the adjoining Ozon cut and existing gable edge.
BEGEMAG_START_X=93.2
BEGEMAG_T=(BEGEMAG_START_X-RING[34][0])/(RING[35][0]-RING[34][0])
_bg0=RING[1]
_bg1=RING[2]
_bglen=hypot(_bg1[0]-_bg0[0],_bg1[1]-_bg0[1])
BEGEMAG_SIDE=((_bg0[0]-_bg1[0])/_bglen,(_bg0[1]-_bg1[1])/_bglen)
def begemag_start(offset):
    return segment_point(34,BEGEMAG_T,offset,portal_region(BEGEMAG_START_X))
_bga=begemag_start(3.99)
_bgb=(_bg0[0]+BEGEMAG_SIDE[0]*3.99,_bg0[1]+BEGEMAG_SIDE[1]*3.99)
_bgl=hypot(_bgb[0]-_bga[0],_bgb[1]-_bga[1])
BEGEMAG_F=((_bgb[0]-_bga[0])/_bgl,(_bgb[1]-_bga[1])/_bgl)
BEGEMAG_N=(-BEGEMAG_F[1],BEGEMAG_F[0])
BEGEMAG_ANGLE=math.atan2(BEGEMAG_F[1],BEGEMAG_F[0])
def begemag_span(offset):
    a=begemag_start(offset)
    # Intersect the parallel front with the actual side-wall line.
    n=BEGEMAG_N;s=BEGEMAG_SIDE
    depth=((a[0]-_bg0[0])*n[0]+(a[1]-_bg0[1])*n[1])/(s[0]*n[0]+s[1]*n[1])
    b=(_bg0[0]+s[0]*depth,_bg0[1]+s[1]*depth)
    return a,b
def begemag_point(offset,station):
    a,b=begemag_span(offset)
    return (a[0]+station*(b[0]-a[0]),a[1]+station*(b[1]-a[1]))
def begemag_strip(group,inner,outer,low,high,mat,stop=0.0):
    a,b=begemag_span(inner);c,d=begemag_span(outer)
    f=BEGEMAG_F
    if stop:
        b=(b[0]-stop*f[0],b[1]-stop*f[1]);d=(d[0]-stop*f[0],d[1]-stop*f[1])
    prism(group,[a,b,d,c],low,high,mat)
def begemag_fill(group,outer,low,high,mat):
    # The rear follows the existing residential shell; all front edges are
    # mathematically straight and close against the unchanged gable.
    a,b=begemag_span(outer)
    rear=[begemag_start(.035),offset_vertex(35,.035),offset_vertex(0,.035),offset_vertex(1,.035)]
    prism(group,rear+[b,a],low,high,mat)
def begemag_storefront():
    # Keep the existing .42m terrace height and two steps. The steps stop
    # before the end pier; the grey return has no red fascia or fine glazing.
    begemag_fill('GalleryFloor',4.72,0,.42,'Paving')
    begemag_strip('GallerySteps',4.49,5.08,0,.28,'RedStep',1.25)
    begemag_strip('GallerySteps',4.85,5.44,0,.14,'RedStep',1.25)
    begemag_strip('GalleryLanding',5.32,5.80,0,.045,'Paving',1.25)
    begemag_fill('GalleryCanopy',3.99,3.10,3.38,'Weathered')
    # One uninterrupted fascia terminates at the gray pier.
    begemag_strip('GalleryFascia',3.72,4.0,3.04,3.84,'RedSign',.48)
    begemag_strip('GalleryFascia',3.71,4.02,3.81,3.90,'RedSign',.48)
    # Close the terminal half-metre of the header with gray trim, exactly
    # sharing the planar red end cut; no exposed open roof edge.
    for inner,outer,low,high in ((3.72,4.0,3.04,3.84),(3.71,4.02,3.81,3.90)):
        _,b=begemag_span(inner);_,d=begemag_span(outer);f=BEGEMAG_F
        prism('BegemagEndCap',[(b[0]-.48*f[0],b[1]-.48*f[1]),b,d,(d[0]-.48*f[0],d[1]-.48*f[1])],low,high,'Weathered')

    begemag_fill('BegemagShell',3.34,.42,3.10,'LightWall')
    begemag_strip('BegemagShell',3.25,3.42,.42,.67,'Shadow')
    a,b=begemag_span(3.36);L=math.dist(a,b)
    F=BEGEMAG_F;N=BEGEMAG_N
    x,d=(a[0]+b[0])*.5-N[0]*3.36,(a[1]+b[1])*.5-N[1]*3.36
    p=plane('ShopFronts',x,d,BEGEMAG_ANGLE)
    # Retain entry near the historic central frontage; use evenly spaced
    # tall windows and restrained solid pale piers seen in the panorama.
    door_u=(96.618728-x)*F[0]+(10.812849-d)*F[1]
    # Use isolated RNG; every unaffected tenant keeps the legacy seed sequence.
    rng=random.getstate();random.seed(681401)
    for left,right in ((-L*.5+.32,door_u-1.10),(door_u+1.10,L*.5-.64)):
        n=max(1,round((right-left)/2.0));w=(right-left)/n
        for j in range(n):
            u=left+(j+.5)*w
            stencil(p,u,1.81,w-.17,2.30,'begemag','LightWall')
            p(left+j*w,3.44,1.85,.21,.17,2.74,'Weathered')
    random.setstate(rng)
    entrance_door(p,'begemag',door_u,2.08)
    p(L*.5-.33,3.52,2.12,.66,.42,3.40,'Weathered')
    p(L*.5-.33,3.75,3.805,.66,.53,.19,'Weathered')
    # New ramp frame follows the same straight facade. Offset planes of the
    # main deck and the ramp intersect within 2 cm, retaining the .375m rise.
    rx,rd=x+door_u*F[0],d+door_u*F[1]
    rp=plane('RetailRailings',rx,rd,BEGEMAG_ANGLE)
    rails(rp,'RetailRailings',rx,rd,BEGEMAG_ANGLE,(-1.65,1.65),'Silver',wide=True)
    access_ramp(rp,rx,rd,BEGEMAG_ANGLE,10.0)
    # Geometric assertions on all parallel layers and gable alignment.
    for offset in (3.36,3.72,3.99,4.72,5.44):
        i,j=begemag_span(offset)
        assert abs((j[0]-i[0])*N[0]+(j[1]-i[1])*N[1])<1e-8
        assert abs((j[0]-_bg0[0])*BEGEMAG_SIDE[1]-(j[1]-_bg0[1])*BEGEMAG_SIDE[0])<1e-8
    print('S68_BEGEMAG_STRAIGHT_PASS:',L,'metres; ramp origin',rx,rd,'cos sin',*F,flush=True)

def sign_placement(seg):
    edge,t,u,x,d,l,angle,spec=seg
    a,b,label,bg,fg,wall,style=spec
    if (not label and style!='dog') or l<1.6:return None
    # True mitered external edge, with enough end margin for neighboring fascia.
    reg=portal_region(x)
    if style=='begemag':
        left=begemag_point(4.021,.07);right=begemag_point(4.021,.43)
        x,d=(left[0]+right[0])*.5,(left[1]+right[1])*.5
        return x,d,BEGEMAG_ANGLE,6.6,spec
    if edge in STRAIGHT_GALLERY_EDGES and STRAIGHT_GALLERY_X[0]<=a<b<=STRAIGHT_GALLERY_X[1]:
        # A tenant may span several walls behind the straight fascia.
        # Its single sign uses the full contiguous frontal span, rather than
        # being stuck to one of the former angled fragments.
        left=straight_gallery_point(a,4.021);right=straight_gallery_point(b,4.021)
    elif edge in BIRMA_GALLERY_EDGES and BIRMA_GALLERY_X[0]<=a<b<=BIRMA_GALLERY_X[1]:
        left=birma_gallery_point(a,4.021);right=birma_gallery_point(b,4.021)
    else:
        left=segment_point(edge,t,4.021,reg);right=segment_point(edge,u,4.021,reg)
    x,d=(left[0]+right[0])*.5,(left[1]+right[1])*.5
    ext=hypot(right[0]-left[0],right[1]-left[1])
    angle=math.atan2(right[1]-left[1],right[0]-left[0])
    pad=.70 if style in ('beer','ozon','begemag') else .34
    width=min(ext-pad, max(2.1,(b-a)*(.70 if style=='beer' else .85)))
    if style=='ozon':width=min(width,3.05)
    elif style=='begemag':width=min(width,6.6)
    elif style=='maria':width=min(width,7.4)
    elif style=='plumbing':width=min(width,8.5)
    elif label:width=min(width,max(2.4,min(9.0,len(label)*.53+1.0)))
    if width<1.12:return None
    return x,d,angle,width,spec

def validate_signs(sign_segments):
    # Every documented tenant gets an external sign, none physically intersect in plan.
    # Include the 0.20 m projection of its board and volume lettering.
    signs=[]
    for seg in sign_segments.values():
        if seg[0]==9:continue  # replaced by independently measured northern signs
        data=sign_placement(seg)
        if data is None:continue
        x,d,a,w,spec=data
        c,s=cos(a),sin(a)
        pts=[(x+i*w*.5*c-j*s,d+i*w*.5*s+j*c) for i,j in [(-1,.005),(1,.005),(1,.20),(-1,.20)]]
        signs.append((spec[2] or 'Пиктограмма собаки',pts))
    for label,x,d,a,w in north_sign_plan():
        c,s=cos(a),sin(a)
        pts=[(x+i*w*.5*c-j*s,d+i*w*.5*s+j*c) for i,j in [(-1,.005),(1,.005),(1,.20),(-1,.20)]]
        signs.append((label,pts))
    expected=sum(bool(u[2]) or u[-1]=='dog' for u in SHOPS)+2
    if len(signs)!=expected:raise ValueError(f'S68 signage incomplete: {len(signs)}/{expected}')
    def overlap(a,b):
        for ring in (a,b):
            for p,q in zip(ring,ring[1:]+ring[:1]):
                nx,ny=q[1]-p[1],p[0]-q[0]
                u=[x*nx+y*ny for x,y in a];v=[x*nx+y*ny for x,y in b]
                if max(u)<=min(v)+.001 or max(v)<=min(u)+.001:return False
        return True
    pairs=[(name,other) for i,(name,a) in enumerate(signs) for other,b in signs[i+1:] if overlap(a,b)]
    if pairs:raise ValueError(f'S68 signs overlap: {pairs}')
    print(f'S68_SIGNS_PASS: {len(signs)} separate signage panels; no intersections',flush=True)

def storefront_sign(seg):
    data=sign_placement(seg)
    if data is None:return
    x,d,angle,width,spec=data
    _,_,label,bg,fg,wall,style=spec
    p=plane('RetailSigns',x,d,angle)
    p(0,.063,3.49,width,.115,.70,bg)
    def text_here(s,at=0,z=3.49,w=width*.90,h=.47,k=fg,font='Arial Bold'):
        letter(s,x+at*cos(angle)-.149*sin(angle),d+at*sin(angle)+.149*cos(angle),z,w,h,k,angle,font)
    if style=='maria':
        disk_on('RetailSigns',x,d,angle,-width*.29,.151,3.49,.195,.195,'SignYellow')
        for i in range(12):
            q=i*pi/6;p(-width*.29+.27*cos(q),.165,3.49+.27*sin(q),.065,.042,.065,'SignYellow')
        text_here('МАРИЯ-РА',width*.08,w=width*.73,h=.44)
    elif style=='begemag':
        # Bright green hippo symbol as geometry, white geometric lettering on red.
        at=-width*.29
        disk_on('RetailSigns',x,d,angle,at,.153,3.49,.28,.19,'HippoGreen')
        for s in (-1,1):disk_on('RetailSigns',x,d,angle,at+s*.18,.154,3.66,.08,.08,'HippoGreen')
        disk_on('RetailSigns',x,d,angle,at,.159,3.41,.24,.11,'HippoGreen')
        for s in (-1,1):disk_on('RetailSigns',x,d,angle,at+s*.11,.166,3.56,.025,.025,'Shadow')
        text_here('бегемаг',width*.10,w=width*.70,h=.49)
    elif style=='ozon':
        text_here('OZON',w=width*.67,h=.52)
        p(width*.37,.151,3.49,.12,.04,.48,'RedSign')
        p(-width*.37,.151,3.49,.12,.04,.48,'RedSign')
    elif style=='owl':
        # The user supplied a nearby branded storefront as the visual example:
        # dark turquoise panels, two lines of gold text, restrained light owl/grain motifs.
        text_here('ЗОЛОТАЯ',z=3.63,w=width*.65,h=.26)
        text_here('СОВА',z=3.34,w=width*.40,h=.27)
        at=-width*.355
        disk_on('RetailSigns',x,d,angle,at,.151,3.47,.15,.22,'OwlGold')
        disk_on('RetailSigns',x,d,angle,at,.157,3.61,.14,.12,'Ivory')
        for side in (-1,1):
            disk_on('RetailSigns',x,d,angle,at+side*.075,.163,3.64,.055,.037,'OwlTeal')
            p(at+side*.10,.167,3.72,.052,.045,.10,'Ivory')
        disk_on('RetailSigns',x,d,angle,at,.165,3.58,.035,.043,'OwlGold')
        at=width*.365
        p(at,.164,3.48,.028,.043,.38,'OwlGold')
        for j in range(3):
            for side in (-1,1):
                disk_on('RetailSigns',x,d,angle,at+side*.068,.164,3.40+j*.10,.046,.057,'OwlGold')
    elif style=='beer':
        text_here('Бочковое',h=.51,font='Arial Bold Italic')
    elif style=='dog':
        # The black/yellow dog pictogram in the supplied frontage panorama.
        disk_on('RetailSigns',x,d,angle,0,.151,3.54,.21,.17,'SignYellow')
        disk_on('RetailSigns',x,d,angle,-.18,.157,3.49,.08,.17,'SignYellow')
        disk_on('RetailSigns',x,d,angle,.18,.157,3.49,.08,.17,'SignYellow')
        disk_on('RetailSigns',x,d,angle,0,.163,3.43,.14,.08,'SignYellow')
        disk_on('RetailSigns',x,d,angle,0,.165,3.46,.043,.039,'Shadow')
        for side in (-1,1):disk_on('RetailSigns',x,d,angle,side*.09,.165,3.57,.026,.026,'Shadow')
    elif label=='КОТОПЁС ЗООМАГАЗИН':
        text_here('КОТОПЁС',z=3.63,w=width*.84,h=.27)
        text_here('ЗООМАГАЗИН',z=3.34,w=width*.85,h=.25)
    elif style=='plumbing':
        text_here('СантехРесурс',width*.16,w=width*.65,h=.39)
        # White-backed radiator, pipes, valve and plumbing fixture pictograms.
        for j in range(4):
            at=-width*.41+j*width*.087
            p(at,.159,3.51,.50,.038,.45,'Ivory')
            if j==0:
                for k in range(5):p(at-.17+k*.085,.184,3.51,.048,.045,.30,'RedSign')
                for side in (-1,1):p(at,.184,3.51+side*.11,.41,.035,.037,'RedSign')
            elif j==1:
                p(at-.10,.184,3.52,.082,.043,.32,'RedSign')
                p(at+.064,.184,3.63,.32,.043,.075,'RedSign')
                p(at+.17,.184,3.51,.075,.043,.27,'RedSign')
            elif j==2:
                p(at,.184,3.53,.39,.043,.09,'RedSign')
                p(at,.184,3.53,.10,.043,.32,'RedSign')
                p(at,.184,3.68,.22,.043,.07,'RedSign')
            else:
                p(at,.184,3.46,.40,.043,.08,'RedSign')
                for side in (-1,1):p(at+side*.16,.184,3.53,.07,.043,.21,'RedSign')
    elif label=='ЭЛЕКТРИКА ДЛЯ ДОМА':
        text_here('ЭЛЕКТРИКА',z=3.64,w=width*.91,h=.25)
        text_here('ДЛЯ ДОМА',z=3.34,w=width*.75,h=.22)
    elif label=='ЗОО ЦЕНТР Minikus':
        text_here('ЗОО ЦЕНТР',z=3.63,w=width*.85,h=.25)
        text_here('Minikus',z=3.34,w=width*.67,h=.26)
    else:
        text_here(label,h=.40 if len(label)>13 else .47)

# Correct north end from the user's 2025 panorama. Unlike the long avenue
# colonnade, the three stores are enclosed full-height glazed frontage with a
# shallow fascia and a small shared terrace. The actual corner returns to the
# deeper gallery beside SantehResource. No other OSM edge is changed.
NORTH_EDGE=9
NORTH_SPLIT=.83
NORTH_BAYS=((.026,.146),(.174,.306),(.334,.466),(.494,.626),(.654,.812))
def north_point(t,depth):
    a,b=RING[NORTH_EDGE],RING[NORTH_EDGE+1]
    nx,nd=normal(NORTH_EDGE)
    x=a[0]+t*(b[0]-a[0])+depth*nx
    d=a[1]+t*(b[1]-a[1])+depth*nd
    # Deliberately never miter the uncontinued left tip. Finish the corner on
    # the far right exactly against edge 10's existing miter instead.
    if t>NORTH_SPLIT:
        f=(t-NORTH_SPLIT)/(1-NORTH_SPLIT)
        q=offset_vertex(NORTH_EDGE+1,depth)
        x+=f*(q[0]-b[0]-depth*nx)
        d+=f*(q[1]-b[1]-depth*nd)
    return (x,d)

def north_band(t,u,group,inside,outside,low,high,k):
    ins=inside if isinstance(inside,tuple) else (inside,inside)
    outs=outside if isinstance(outside,tuple) else (outside,outside)
    prism(group,[north_point(t,ins[0]),north_point(u,ins[1]),
                 north_point(u,outs[1]),north_point(t,outs[0])],low,high,k)

def north_sign_plan():
    a,b=RING[NORTH_EDGE],RING[NORTH_EDGE+1]
    angle=math.atan2(b[1]-a[1],b[0]-a[0])
    # Three actual signboards. The wide unmarked adjacent window bays are
    # deliberately unlabelled (no guessed commercial tenants).
    items=(('Палитра',.087,3.55),('Прядки в порядке',.4,4.35),('Сенсация',.733,6.45))
    return [(label,*north_point(t,.74),angle,w) for label,t,w in items]

def north_signs():
    for label,x,d,a,w in north_sign_plan():
        p=plane('RetailSigns',x,d,a)
        bg='OzonBlue' if label=='Палитра' else 'RedSign' if label=='Прядки в порядке' else 'Ivory'
        p(0,.063,3.51,w,.115,.70,bg)
        def txt(s,u=0,z=3.51,ww=w*.9,h=.4,k='Ivory',font='Arial Bold'):
            letter(s,x+u*cos(a)-.149*sin(a),d+u*sin(a)+.149*cos(a),z,ww,h,k,a,font)
        if label=='Палитра':
            txt('Палитра',-.16,3.52,w*.78,.43,'SignYellow','Arial Bold Italic')
            # Small original paint-splash motif, not a copied raster logo.
            for j,(xx,zz,k) in enumerate(((w*.34,3.72,'RedSign'),(w*.39,3.43,'SignYellow'),(w*.30,3.39,'Ivory'))):
                disk_on('RetailSigns',x,d,a,xx,.151,zz,.07,.07,k)
        elif label=='Прядки в порядке':
            # Narrow orange lower rim and two lines of warm-white text.
            p(0,.122,3.21,w,.027,.077,'TradeOrange')
            txt('ПРЯДКИ В ПОРЯДКЕ',0,3.58,w*.91,.33,'Ivory')
            txt('ПАРИКМАХЕРСКАЯ',0,3.30,w*.63,.15,'Ivory')
        else:
            txt('БУЛОЧНАЯ',-w*.31,3.53,w*.37,.27,'RedSign')
            txt('КОНДИТЕРСКАЯ',w*.30,3.53,w*.42,.23,'RedSign')
            disk_on('RetailSigns',x,d,a,0,.151,3.51,.31,.31,'TradeOrange')
            txt('СЕНСАЦИЯ',0,3.51,.52,.085,'Ivory')
            p(-w*.30,.152,3.30,w*.37,.027,.034,'RedSign')
            p(w*.30,.152,3.30,w*.42,.027,.034,'RedSign')

def north_residential_bay():
    # The upper north elevation over the shallow shopfront is flat, not
    # another curved avenue stack. Two banks of frames, broad white piers
    # and pale spandrels are visible above the photographed shop sign line.
    a,b=RING[9:11]; dx,dd=b[0]-a[0],b[1]-a[1];L=hypot(dx,dd)
    az=math.atan2(dd,dx);x,d=north_point(.50,0)
    z0=3.93; z1=top_at(x)+.10; width=.24*L
    p=plane('EndWalls',x,d,az)
    p(0,.098,(z0+z1)*.5,width,.198,z1-z0,'WhiteFrame')
    # Deterministic pane colours avoid changing any neighbouring paint,
    # glass, decals, signage or seed-dependent apartment details.
    panes=('Glazing','Curtain','DarkGlass','Glazing','Opaque','Glazing')
    wa=width*.438;dw=wa/3
    for f in range(11):
        z=FIRST+(f+.5)*PITCH
        if z+1.08>z1:break
        for sign in (-1,1):
            u=sign*width*.237
            p(u,.209,z,wa+.085,.036,2.19,'Shadow')
            for j in range(3):
                uu=u+(j-1)*dw
                p(uu,.236,z,dw-.030,.039,2.10,panes[(f*2+j+(sign+1))%len(panes)])
            for j in range(4):p(u+(j-1.5)*dw,.262,z,.054,.047,2.17,'WhiteFrame')
            for v in (-1.07,.42,1.07):p(u,.266,z+v,wa+.095,.052,.059,'WhiteFrame')
        p(0,.235,z-1.14,width*.944,.11,.08,'Silver')
    # Faded house number printed on masonry in the gap between residential
    # window rows (not a raised commercial sign, no new material or mesh).
    hx,hd=north_point(.137,.076)
    letter('68',hx,hd,FIRST+2*PITCH,2.05,1.08,'DeepGreen',az)


def north_storefront():
    a,b=RING[NORTH_EDGE],RING[NORTH_EDGE+1]
    angle=math.atan2(b[1]-a[1],b[0]-a[0]);L=hypot(b[0]-a[0],b[1]-a[1])
    # Closed, continuous shallow deck with square end caps. The long
    # tongue of mitered pavement/canopy that was visible beyond vertex 9 is gone.
    for group,i,o,lo,hi,k in (
        ('GalleryFloor',.04,1.52,0,.42,'Paving'),
        ('GallerySteps',1.40,1.91,0,.28,'RedStep'),
        ('GallerySteps',1.83,2.24,0,.14,'RedStep'),
        ('GalleryLanding',2.13,2.57,0,.045,'Paving'),
        ('GalleryCanopy',.04,.73,3.10,3.38,'StairCore'),
        ('GalleryFascia',.52,.73,3.04,3.84,'StairCore'),
        ('GalleryFascia',.51,.75,3.81,3.90,'Ivory')):
        north_band(0,NORTH_SPLIT,group,i,o,lo,hi,k)
    # Right corner transitions smoothly onto the adjoining original gallery.
    # End coordinates match the old offset_vertex(10, offset) exactly, and
    # every prism has end faces. No degenerate wedge protrudes behind the tip.
    for group,i,o,lo,hi,k in (
        ('GalleryFloor',.04,(1.52,3.98),0,.42,'Paving'),
        ('GallerySteps',(1.40,3.75),(1.91,4.34),0,.28,'RedStep'),
        ('GallerySteps',(1.83,4.08),(2.24,4.73),0,.14,'RedStep'),
        ('GalleryLanding',(2.13,4.60),(2.57,5.08),0,.045,'Paving'),
        ('GalleryCanopy',.04,(.73,3.99),3.10,3.38,'StairCore'),
        ('GalleryFascia',(.52,3.72),(.73,4.0),3.04,3.84,'StairCore'),
        ('GalleryFascia',(.51,3.71),(.75,4.02),3.81,3.90,'Ivory')):
        north_band(NORTH_SPLIT,1,group,i,o,lo,hi,k)
    # Solid back of retail facade, recessed glass and substantial piers.
    x,d=north_point(NORTH_SPLIT*.5,0)
    p=plane('ShopFronts',x,d,angle)
    p(0,.10,1.82,L*NORTH_SPLIT,.18,2.80,'Plinth')
    cp=plane('GalleryColumns',*north_point(.5,0),angle)
    for t in (.013,.16,.32,.48,.64,.829):
        u=(t-.5)*L
        cp(u,.40,1.82,.48,.59,2.80,'StairCore')
        cp(u,.41,.53,.52,.63,.22,'Plinth')
        cp(u,.49,3.28,.53,.40,.96,'StairCore')
    # Shop front glass is along the masonry line, not behind a forest of
    # columns. Five window/door bays correspond to visible vertical mullions.
    for bi,(t,u) in enumerate(NORTH_BAYS):
        mid=(t+u)*.5;x,d=north_point(mid,0);w=(u-t)*L
        facep=plane('ShopFronts',x,d,angle)
        facep(0,.25,1.80,w,.17,2.52,'Shadow')
        facep(0,.35,1.80,w-.12,.06,2.43,
              ('DarkGlass','Glazing','Curtain','DarkGlass','Glazing')[bi])
        facep(0,.43,.52,w+.11,.23,.14,'Concrete')
        # Broad white window frames, distinct upper transom and lower panes.
        for j in range(5):
            xx=-w*.5+j*w/4
            facep(xx,.415,1.80,.085,.12,2.50,'WhiteFrame')
        for z in (.61,1.48,2.53,3.025):
            facep(0,.415,z,w+.055,.12,.064,'WhiteFrame')
        # Certain entry doors in known storefronts; do not fabricate signs on
        # the remaining window-only bays. Extra white doorway frame + handles.
        if bi in (1,2,4):
            q=-.33*w if bi==4 else w*.10
            dw=min(1.34,w*.43)
            facep(q,.49,1.66,dw+.14,.12,2.24,'WhiteFrame')
            for side in (-1,1):
                facep(q+side*dw*.25,.573,1.66,dw*.48,.055,2.14,'DarkGlass')
                facep(q+side*.12,.629,1.41,.039,.096,.27,'Silver')
            facep(q,.627,1.66,.067,.11,2.2,'WhiteFrame')
        if bi==0:
            # Green display objects seen behind Palitra's window. Kept generic.
            for j in range(3):
                facep((j-1)*w*.22,.394,1.13,.37,.025,.66,'DeepGreen')
        if bi==4:
            # Light frosting on bakery glazing, arranged as small leaf marks
            # around the pane edges, without using the photographed pixels.
            for j in range(7):
                xx=w*.16+(j-3)*w*.12
                if xx<-w*.12:continue
                for z in (2.12,2.78):
                    facep(xx,.466,z,.056,.025,.16,'Ivory')
    # Neutral return under the deeper departing gallery; no unverified name.
    x,d=north_point((NORTH_SPLIT+1)*.5,0)
    p=plane('ShopFronts',x,d,angle)
    p(0,.105,1.80,L*(1-NORTH_SPLIT),.19,2.8,'Plinth')
    p(0,.27,1.80,min(2.55,L*(1-NORTH_SPLIT)-.50),.15,2.32,'Shadow')
    # Square supported transition post, no post intersecting the glazing.
    x,d=north_point(.94,2.95)
    cp=plane('GalleryColumns',x,d,angle)
    cp(0,0,1.83,.58,.67,2.82,'StairCore')
    cp(0,0,.54,.65,.75,.22,'Plinth')
    north_signs()
    # Geometric sanity checks: the left endpoint is truly perpendicular
    # to the original facade, and the far-right taper shares every offset
    # with the original commercial strip. The sign boxes are nonoverlapping.
    nx,nd=normal(NORTH_EDGE)
    for dep in (.04,.75,1.52,2.57,4.02,5.08):
        q=north_point(0,dep);target=(a[0]+nx*dep,a[1]+nd*dep)
        assert hypot(q[0]-target[0],q[1]-target[1])<1e-8
        q=north_point(1,dep);target=offset_vertex(NORTH_EDGE+1,dep)
        assert hypot(q[0]-target[0],q[1]-target[1])<1e-8
    print('S68_NORTH_FRONT_PASS: 3 named tenants, 5 glazed bays, square capped entrance terrace, watertight corner connection',flush=True)

# South-end correction from the user's latest panorama. The shop frontage ends
# at vertex 1; the short gray side is enclosed and the large end wall (edge 1)
# is unglazed. No broad red gallery wraps behind the end of the actual shop.
SOUTH_RETURN_EDGES=(1,)
def south_end_details():
    # The gray end of the store closes the existing *actual* mitered deck exactly.
    # It extends only from the original wall to the outward edge of the red fascia.
    i=1;v0=RING[i];v1=begemag_span(3.99)[1]
    vx,vd=v1[0]-v0[0],v1[1]-v0[1];l=hypot(vx,vd);a=math.atan2(vd,vx)
    x,d=(v0[0]+v1[0])*.5,(v0[1]+v1[1])*.5
    p=plane('BegemagEndCap',x,d,a)
    p(0,0,.33,l+.025,.20,.66,'Concrete')
    p(0,0,2.235,l+.025,.20,3.15,'Weathered')
    p(0,0,3.805,l+.060,.24,.14,'Weathered')
    p(0,0,.72,l+.055,.23,.12,'Weathered')
    # A narrow maintenance path replaces the fictitious expansive wrap-around
    # red steps/canopy, from the end return to the bare gable. True end caps.
    for e in SOUTH_RETURN_EDGES:
        a,b=RING[e],RING[(e+1)%len(RING)]
        p0=offset_vertex(e,.035);p1=offset_vertex((e+1)%len(RING),.035)
        q0=offset_vertex(e,.94);q1=offset_vertex((e+1)%len(RING),.94)
        prism('SouthServicePaving',[p0,p1,q1,q0],0,.045,'Concrete')
    # Real metal utility cage attached to the blank end wall, in the position
    # visible in the panorama. Solid dark vent backing; not a new window opening.
    e=1;A,B=RING[e],RING[e+1];ang=math.atan2(B[1]-A[1],B[0]-A[0]);L=hypot(B[0]-A[0],B[1]-A[1])
    x,d=A[0]+.43*(B[0]-A[0]),A[1]+.43*(B[1]-A[1]);g='SouthUtilityCage';p=plane(g,x,d,ang)
    w=4.68;dep=.83;bot=2.40;top=3.92;mid=(bot+top)*.5
    p(0,.085,mid,w-.10,.14,top-bot-.10,'Shadow')
    for s in (-1,1):
        p(s*w*.5,.48,mid,.075,.95,top-bot,'Steel')
        for z in (bot,top):p(s*w*.5,.48,z,.075,.95,.07,'Steel')
    for z in (bot,top):p(0,.91,z,w+.075,.075,.075,'Steel')
    cols=14;rows=5
    for j in range(cols+1):
        u=-w*.5+w*j/cols;p(u,.91,mid,.041,.060,top-bot,'Ivory')
    for j in range(1,rows):
        z=bot+(top-bot)*j/rows;p(0,.91,z,w,.058,.043,'Ivory')
    for s in (-1,1):
        u=s*w*.5
        for j in range(1,4):p(u,.12+dep*j/4,mid,.058,.044,top-bot,'Ivory')
        for j in range(1,rows):p(u,.48,bot+(top-bot)*j/rows,.055,.86,.043,'Ivory')
    p(0,.49,top+.035,w+.12,.99,.09,'Roof')
    for j in range(15):p(-w*.5+w*j/14,.48,top+.085,.042,.98,.035,'Weathered')
    # Low basement/service hatch at the foot of the wall, with a solid support
    # and gently sloping gray lid. No invented shop doors or business signs.
    x,d=A[0]+.69*(B[0]-A[0]),A[1]+.69*(B[1]-A[1]);g='SouthServiceHatch';p=plane(g,x,d,ang)
    ca,sa=cos(ang),sin(ang)
    def ws(u,v,z):return (x+u*ca-v*sa,d+u*sa+v*ca,z)
    pts=[(-1.09,.025,.51),(-1.09,.99,.34),(1.09,.99,.34),(1.09,.025,.51)]
    upper=[ws(*q) for q in pts];lower=[ws(u,v,0) for u,v,z in pts]
    face(g,upper,'Weathered');face(g,lower[::-1],'Concrete')
    for j in range(4):
        k=(j+1)%4;face(g,[lower[j],lower[k],upper[k],upper[j]],'Plinth')
    print('S68_SOUTH_END_PASS: gray side cap, blank gable, enclosed utility cage, narrow service path',flush=True)

def commercial_strip():
    # The exterior gallery is a real solid canopy over empty walkable space.
    # Shop doors/windows stay at the original wall, 2.7–3.1 m behind outer posts.
    # Only the modern end Begemag shop is projected forward to the fascia.
    segments=list(gallery_segments())
    preferred={};sign_preferred={}
    def door_score(seg):
        if seg[-1][-1]=='begemag' and seg[0]==34:return 100+seg[5]
        return seg[5]*(1.0 if cos(seg[6])>.15 else .75)
    def sign_score(seg):
        data=sign_placement(seg)
        if data is None:return -1
        x,d,a,w,spec=data
        # Prefer the directly visible plane over an angled corner return.
        if spec[-1]=='begemag' and seg[0]==34:return 100+w
        if spec[-1] in ('beer','ozon','begemag'):return door_score(seg)
        return w*(.45+.55*max(0,cos(a))**2)
    for seg in segments:
        spec=seg[-1]
        if spec not in preferred or door_score(seg)>door_score(preferred[spec]):preferred[spec]=seg
        if spec not in sign_preferred or sign_score(seg)>sign_score(sign_preferred[spec]):sign_preferred[spec]=seg
    validate_signs(sign_preferred)
    for spec,seg in sign_preferred.items():
        if spec[2] in ('АПТЕКАПЛЮС','БИРМА','ФАБРИКА ДВЕРЕЙ'):
            print('S68_BIRMA_SIGN',spec[2],sign_placement(seg)[:4],flush=True)
    for seg in segments:
        edge,t,u,x,d,l,angle,spec=seg
        a,b,label,bg,fg,wall,style=spec
        if style=='begemag':
            # Suppress all legacy kinked panels/roof/steps, preserving the
            # old seed sequence for unrelated facade faces. Build once.
            if edge==34:
                begemag_storefront()
                storefront_sign(seg)
            n=max(1,round(l/1.76));step=l/n;longest=preferred[spec]==seg
            for j in range(n):
                off=(j-(n-1)*.5)*step
                if l<.6 or step<.75 or (longest and abs(off)<.72):continue
                random.choice(['Glazing','DarkGlass','Curtain'])
            continue
        if edge==9:
            n=max(1,round(l/1.76));step=l/n;longest=preferred[spec]==seg
            for j in range(n):
                off=(j-(n-1)*.5)*step
                if step<.75 or (longest and abs(off)<.72):continue
                random.choice(['Glazing','DarkGlass','Curtain'])
            continue
        p=plane('ShopFronts',x,d,angle)
        if style=='begemag':
            # Additional accessible walking width in front of projecting modern shop.
            band(seg,'GalleryFloor',.04,4.72,0,.42,'Paving')
            band(seg,'GallerySteps',4.49,5.08,0,.28,'RedStep')
            band(seg,'GallerySteps',4.85,5.44,0,.14,'RedStep')
            band(seg,'GalleryLanding',5.32,5.80,0,.045,'Paving')
        else:
            band(seg,'GalleryFloor',.04,3.98,0,.42,'Paving')
            band(seg,'GallerySteps',3.75,4.34,0,.28,'RedStep')
            band(seg,'GallerySteps',4.08,4.73,0,.14,'RedStep')
            band(seg,'GalleryLanding',4.60,5.08,0,.045,'Paving')
        band(seg,'GalleryCanopy',.04,3.99,3.10,3.38,'StairCore')
        band(seg,'GalleryFascia',3.72,4.0,3.04,3.84,'RedSign' if style=='begemag' else 'StairCore')
        band(seg,'GalleryFascia',3.71,4.02,3.81,3.90,'Ivory' if style!='begemag' else 'RedSign')
        if style=='begemag':
            band(seg,'BegemagShell',.04,3.34,.42,3.10,'LightWall')
            band(seg,'BegemagShell',3.25,3.42,.42,.67,'Concrete')
        elif edge not in STRAIGHT_GALLERY_EDGES and edge not in BIRMA_GALLERY_EDGES:
            # Roof supports are on the outside; a free continuous route runs behind them.
            count=max(1,int(l/4.45+.2)) if l>2.6 else 0
            cp=plane('GalleryColumns',x,d,angle)
            for j in range(count):
                off=(j-(count-1)*.5)*l/count
                wx=x+off*cos(angle)-3.36*sin(angle)
                if any(abs(wx-c)<w*.5+.48 for c,w,h in ARCHES):continue
                cp(off,3.36,1.84,.70,.76,2.84,'StairCore')
                cp(off,3.36,.74,.76,.80,.62,'Ivory')
                cp(off,3.5,3.89,.78,.70,.16,'StairCore')
                cp(off,3.36,.47,.86,.88,.10,'Plinth')
        if l<.6:continue
        # Ground wall has distinct solid or glass construction by tenant.
        if style not in ('begemag',):
            p(0,.097,1.82,l,.18,2.80,wall)
        n=max(1,round(l/1.76));step=l/n
        longest=preferred[spec]==seg
        if style=='utility':
            if l>1.8:shutter(p,0,min(l-.36,3.0))
        elif style=='owl':
            if l>1.8:shutter(p,-l*.16,min(l*.53,3.0))
            if longest:entrance_door(p,'owl',l*.30,min(1.48,l*.34))
        elif style=='service':
            # Real quiet dark service section after Maria-Ra: closed steel doors and blank walls.
            for j in range(max(1,round(l/3.2))):
                off=(j-(max(1,round(l/3.2))-1)*.5)*min(3.2,l)
                w=min(1.38,l*.76)
                p(off,.23,1.66,w+.13,.15,2.38,'Shadow')
                p(off,.33,1.66,w,.12,2.27,'Steel' if (j+edge)%2 else 'DeepGreen')
                p(off+w*.36,.42,1.62,.043,.07,.29,'Silver')
        elif style=='ozon':
            if l>1.65:shutter(p,-l*.17,min(l*.53,3.0))
            if longest:entrance_door(p,'ozon',l*.32,min(1.48,l*.34))
            if longest:
                p(l*.31,.38,2.85,.72,.44,.37,'Ivory');p(l*.31,.62,2.85,.54,.035,.23,'Weathered')
                # Small salon sign at utility-side door.
                p(l*.32,.40,2.55,.91,.08,.24,'PinkSign')
        elif style=='beer':
            # Ochre solid jambs, glazed white doors and red railings at isolated business bay.
            for j in range(n):
                off=(j-(n-1)*.5)*step
                if longest and abs(off)<min(1.09,l*.22):continue
                stencil(p,off,1.83,step-.12,2.30,'normal','Amber')
            if longest:entrance_door(p,'beer',0,min(1.95,l*.50))
        else:
            for j in range(n):
                off=(j-(n-1)*.5)*step
                if step<.75:continue
                if longest and abs(off)<.72:continue
                stencil(p,off,1.81,step-.10,2.30,style,wall)
            if longest:entrance_door(p,style,0,min(2.08,l*.54))
        if sign_preferred[spec]==seg:
            storefront_sign(seg)
        if longest:
            rp=plane('RetailRailings',x,d,angle)
            if style=='maria':rails(rp,'RetailRailings',x,d,angle,(-min(1.65,l*.29),min(1.65,l*.29)),'Green')
            elif style=='beer':rails(rp,'RetailRailings',x,d,angle,(-min(1.65,l*.29),min(1.65,l*.29)),'RedRail')
            elif style=='ozon':
                rails(rp,'RetailRailings',x,d,angle,(-min(1.65,l*.29),min(1.65,l*.29)),'Silver')
            elif style=='begemag' and l>4:
                rails(rp,'RetailRailings',x,d,angle,(-min(1.65,l*.29),min(1.65,l*.29)),'Silver',wide=True)
                access_ramp(rp,x,d,angle,l)
    straight_gallery_supports();birma_gallery_supports()
    north_storefront();north_residential_bay();south_end_details()
    # Painted address left of neighboring curved balcony stack, not a floating text plaque.
    nx=47.0;nd,na,_=perimeter(nx,True)
    letter('68',nx-.105*sin(na),nd+.105*cos(na),9.10,2.28,2.05,'Olive',na)

def export():
    build_meshes()
    (OUT/'palette.json').write_text(json.dumps(PALETTE,ensure_ascii=False,indent=2))
    (OUT/'soffit_probes.json').write_text(json.dumps({'bows':SOFFIT_BOWS,'loggias':SOFFIT_LOGGIAS,'stairs':SOFFIT_STAIRS},indent=2))
    print('S68_SOFFITS',len(SOFFIT_BOWS),'bow towers',len(SOFFIT_LOGGIAS),'loggias',flush=True)
    (OUT/'entry_ramp_probes.json').write_text(json.dumps(COURTYARD_RAMPS,indent=2))
    print('S68_ENTRANCE_RAMPS',len(COURTYARD_RAMPS),flush=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art/Blender/Shakhterov68.blend'))
    # Font curves stay editable in .blend; FBX receives their triangulated mesh.
    if TEXTS:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in TEXTS:obj.select_set(True)
        bpy.context.view_layer.objects.active=TEXTS[0]
        bpy.ops.object.convert(target='MESH')
        bpy.ops.object.join()
        bpy.context.object.name='S68_Lettering'
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    meshes=[o for o in SCENE.objects if o.type=='MESH']
    bpy.ops.export_scene.fbx(filepath=str(OUT/'Shakhterov68.fbx'),object_types={'MESH'},
        axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
    print('S68_EXPORT',len(meshes),sum(len(o.data.vertices) for o in meshes),sum(len(o.data.polygons) for o in meshes),flush=True)

if 'base' in sys.argv:
    build_meshes()
    preview('progress_01_base.png',(0,-242,95),(0,-5,13),34)
    print('S68_BASE_READY',flush=True)
else:
    facades();courtyard_towers();entrances();rooftop();commercial_strip()
    export()
    if 'birmagallery' in sys.argv:
        preview('v14_birma_front.png',(15,-65,5.6),(15,-25,3.8),35,8,(1600,900))
        preview('v14_birma_overhead.png',(15,-50,21),(15,-25,2.1),32,8,(1600,900))
        preview('v14_birma_inside.png',(6,-27.1,2.10),(28,-27.3,1.95),19,8,(1440,810))
    if 'straightgallery' in sys.argv:
        preview('v13_gallery_front.png',(-16,-65,5.6),(-16,-25,3.8),35,8,(1600,900))
        preview('v13_gallery_overhead.png',(-16,-50,21),(-16,-25,2.1),32,8,(1600,900))
        preview('v13_gallery_inside.png',(-30,-27.1,2.10),(-13,-27.3,1.95),19,8,(1440,810))
    if 'entry5v12' in sys.argv:
        _,edge,x,d,a=next(e for e in ENTRANCES if e[0]==5);ca,sa=cos(a),sin(a)
        preview('v12_entry5_corner.png',(x-15*sa,-(d+15*ca),6.2),(x,-d,9.1),29,8,(1600,900))
        preview('v12_entry5_ground.png',(x-5*ca-12*sa,-(d-5*sa+12*ca),3.0),(x,-d,2.1),29,8,(1600,900))
    if 'combinedv11' in sys.argv:
        a,b=RING[9:11];x,d=(a[0]+b[0])*.5,(a[1]+b[1])*.5
        az=math.atan2(b[1]-a[1],b[0]-a[0]);ca,sa=cos(az),sin(az)
        preview('v11_north_upper.png',(x-42*sa,-(d+42*ca),14),(x,-d,13),35,8,(1600,900))
        x,d,ang,u,w,depth,z=SOFFIT_BOWS[2];ca,sa=cos(ang),sin(ang)
        preview('v11_bow_bottom.png',(x-17*sa,-(d+17*ca),2.2),(x,-d,6.0),30,8,(1600,900))
    if 'entry5v11' in sys.argv:
        _,edge,x,d,a=next(e for e in ENTRANCES if e[0]==5);ca,sa=cos(a),sin(a)
        preview('v11_entry5_wide.png',(x-16*sa,-(d+16*ca),9.2),(x,-d,10.5),28,10,(1440,900))
        preview('v11_entry5_corner.png',(x+5*ca-20*sa,-(d+5*sa+20*ca),22.0),(x,-d,13),32,10,(1600,900))
        preview('v11_entry5_overview.png',(x-8*ca-49*sa,-(d-8*sa+49*ca),24),(x,-d,15),34,10,(1600,1000))
        preview('v11_entry5_ground.png',(x-5*ca-11*sa,-(d-5*sa+11*ca),3.0),(x,-d,2.1),29,10,(1440,810))
    if 'northv10' in sys.argv:
        a,b=RING[9],RING[10]; x,d=(a[0]+b[0])*.5,(a[1]+b[1])*.5
        az=math.atan2(b[1]-a[1],b[0]-a[0]);ca,sa=cos(az),sin(az)
        preview('v10_north_front.png',(x-39*sa,-(d+39*ca),5.5),(x,-d,4.0),37,10,(1600,900))
        preview('v10_north_corner.png',(x-15*ca-20*sa,-(d-15*sa+20*ca),12),(x,-d,3.2),36,10,(1440,810))
        preview('v10_north_level.png',(x-15*sa,-(d+15*ca),1.75),(x,-d,2.0),22,10,(1600,900))
    if 'entryramps9' in sys.argv:
        for r in COURTYARD_RAMPS:
            i=r['number']
            if i not in (4,5):continue
            x,d,a=r['x'],r['d'],r['angle'];ca,sa=cos(a),sin(a)
            eye=(x-5*ca-13*sa,-(d-5*sa+13*ca),5.2)
            look=(x-4*ca-1.6*sa,-(d-4*sa+1.6*ca),1.1)
            preview('v9_ramp_%d.png'%i,eye,look,30,8,(1440,810))
            eye=(x-4*ca-8*sa,-(d-4*sa+8*ca),16)
            preview('v9_ramp_top_%d.png'%i,eye,look,30,8,(1440,810))
    if 'entryramps' in sys.argv:
        for r in COURTYARD_RAMPS:
            i=r['number']
            if i not in (4,5,6):continue
            x,d,a=r['x'],r['d'],r['angle'];ca,sa=cos(a),sin(a)
            eye=(x-6*ca-10*sa,-(d-6*sa+10*ca),5.0)
            look=(x-3.5*ca-1.6*sa,-(d-3.5*sa+1.6*ca),1.1)
            preview('v8_ramp_%d.png'%i,eye,look,32,8,(1440,810))
            eye=(x-4*ca-5*sa,-(d-4*sa+5*ca),14)
            preview('v8_ramp_top_%d.png'%i,eye,look,32,8,(1440,810))
    if 'begemagfix' in sys.argv:
        preview('v15_begemag_corner.png',(133,-10,5.8),(104,-9,4),32,8,(1600,900))
        preview('v15_begemag_top.png',(137,-35,31),(104,-9,5),38,8,(1600,900))
    if 'southfix' in sys.argv:
        preview('v11_south_end.png',(133,3,6.2),(100,-4,5),32,8,(1600,900))
        preview('v11_south_overhead.png',(132,9,37),(100,-2,7),38,8,(1600,900))
    if 'profile' in sys.argv:
        preview('v7_profile_roof.png',(-3,36,65),(-4,-7,31),32,8,(1440,810))
        for number,edge,x,d,angle in ENTRANCES:
            if number not in (4,5,7):continue
            ca,sa=cos(angle),sin(angle)
            eye=(x+10*ca-13*sa,-(d+10*sa+13*ca),8.0)
            look=(x-1.4*sa,-(d+1.4*ca),9.2)
            preview('v7_profile_%d.png'%number,eye,look,31,8,(1440,810))
    if 'rearfinish' in sys.argv:
        preview('v6_01_courtyard.png',(0,239,64),(0,0,15),36,8,(1800,1000))
        preview('v6_02_stairwells.png',(-3,45,5),(-12,-7,11),26,8,(1600,900))
        preview('v6_03_corner_5.png',(-32,24,4),(-30,-5,9),28,8,(1440,810))
        preview('v6_04_entry.png',(-4,12,2.2),(-4,-7.5,2.0),31,8,(1440,810))
    if 'soffits' in sys.argv:
        # Look up from close to the facade, not from a drone/bird's-eye view.
        for i,(x,d,angle,u,w,depth,z) in enumerate(SOFFIT_BOWS):
            e=(x-4*sin(angle),-(d+4*cos(angle)),2.0)
            target=(x-1.0*sin(angle),-(d+1.0*cos(angle)),z+.6)
            preview('v5_soffit_bow_%d.png'%(i+1),e,target,23,8,(1280,720))
    if 'satellite' in sys.argv:
        preview('v4_01_roof_overview.png',(0,78,215),(0,-7,15),32,8,(1800,1000))
        preview('v4_02_roof_detail.png',(-58,24,72),(-35,-15,34),33,8,(1440,810))
    if 'courtyard' in sys.argv:
        preview('v3_01_courtyard.png',(0,205,60),(0,0,15),36,8,(1600,900))
        preview('v3_02_courtyard_middle.png',(-3,48,4.3),(-4,-7.5,4),32,8,(1440,810))
        preview('v3_03_north_entries.png',(-83,48,5),(-72,-1,4.0),30,8,(1440,810))
        preview('v3_04_south_entries.png',(82,48,5),(75,-3,4.0),30,8,(1440,810))
    if 'namefix' in sys.argv:
        preview('v2_05_signs_center_west.png',(-28,-65,4.5),(-25,-22,3.5),32,8,(1600,900))
        preview('v2_09_signs_first_arch.png',(-52,-53,4.2),(-43,-22,3.5),36,7,(1280,720))
    if 'rampfinish' in sys.argv:
        preview('v2_01_south_shops.png',(98,-42,7),(91,-8,4),31,8,(1440,810))
        preview('v2_11_ramp_detail.png',(104,-24,3.8),(100,-13,1.5),30,9,(1440,810))
    if 'finaltouch' in sys.argv:
        preview('v2_01_south_shops.png',(98,-42,7),(91,-8,4),31,8,(1440,810))
        preview('v2_11_ramp_detail.png',(104,-24,3.3),(100,-13,1.5),30,9,(1440,810))
        preview('v2_05_signs_center_west.png',(-28,-65,4.5),(-25,-22,3.5),32,8,(1600,900))
        preview('v2_09_signs_first_arch.png',(-52,-53,4.2),(-43,-22,3.5),36,8,(1280,720))
    if 'preview' in sys.argv:
        preview('v2_01_south_shops.png',(98,-42,7),(91,-8,4),31,8,(1440,810))
        preview('v2_02_gallery.png',(53,-27.45,1.95),(62,-27.35,2.05),20,8,(1440,810))
        preview('v2_03_overview.png',(12,-242,62),(0,-5,18),36,8,(1600,900))
        preview('v2_04_signs_north.png',(-100,-60,6),(-77,-18,3.8),31,8,(1600,900))
        preview('v2_05_signs_center_west.png',(-28,-65,4.5),(-25,-22,3.5),32,8,(1600,900))
        preview('v2_06_signs_center_east.png',(11,-65,4.5),(13,-22,3.5),32,8,(1600,900))
        preview('v2_07_signs_south.png',(55,-61,4),(55,-24,3.5),30,8,(1600,900))
        preview('v2_08_signs_north_tip.png',(-123,-37,4.4),(-101,-8,3.5),36,7,(1280,720))
        preview('v2_09_signs_first_arch.png',(-52,-53,4.2),(-43,-22,3.5),36,7,(1280,720))
        preview('v2_10_signs_second_arch.png',(37,-54,4.2),(35,-22,3.5),36,7,(1280,720))
