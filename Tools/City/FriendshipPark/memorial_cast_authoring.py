# Original procedural hand-sculpted geometry. Photo consulted visually only; no source imagery.
import bpy, math, json, bmesh, sys
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,tau
ROOT=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
V=[]; F=[]
def mesh(v,f):
    m=len(V);V.extend([tuple(q) for q in v]);F.extend([tuple(m+i for i in q) for q in f])
def ring_mesh(rings):
    n=len(rings[0]);f=[]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;f.append((a,b,b+n,a+n))
    f.append(tuple(range(n-1,-1,-1)))
    f.append(tuple((len(rings)-1)*n+i for i in range(n)))
    mesh([p for ring in rings for p in ring],f)
def interp(a,b,c,d,t):
    return .5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
def smooth_sequence(k,div=8):
    a=[Vector(q) for q in k];out=[]
    for i in range(len(a)-1):
        p,q,r,s=a[max(0,i-1)],a[i],a[i+1],a[min(len(a)-1,i+2)]
        for j in range(div):out.append(interp(p,q,r,s,j/div))
    return out+[a[-1]]
# Variable-radius organic loft, in the (s,t,z) figure frame. Its transverse
# axes keep the anatomical side-to-side direction t almost exactly horizontal.
def loft(keys,n=64,div=8,fold=0.0,phase=0.0,orient='T'):
    k=smooth_sequence(keys,div);rings=[]
    for j,p in enumerate(k):
        x,y,z,r,w=p;cent=Vector((x,y,z))
        A=Vector(k[max(j-1,0)][:3]); B=Vector(k[min(j+1,len(k)-1)][:3]);d=(B-A).normalized()
        if d.length<.05:d=Vector((0,0,1))
        side=Vector((0,1,0) if orient=='T' else (1,0,0))
        side=(side-side.dot(d)*d)
        if side.length<.01:side=d.orthogonal()
        side.normalize(); normal=d.cross(side).normalized()
        q=j/max(1,len(k)-1)
        ring=[]
        for i in range(n):
            th=tau*i/n
            waves=1+fold*(.52*sin(7*th+phase+.7*q)+.30*sin(11*th-phase-.36*q)+.18*cos(15*th+phase+q))
            ring.append(cent+side*(cos(th)*max(.002,r)*waves)+normal*(sin(th)*max(.002,w)*waves))
        rings.append(ring)
    ring_mesh(rings)
def ellipse(c,rs,n=56,m=32,rot=0):
    x,y,z=c;rx,ry,rz=rs;vs=[(x,y,z-rz)]
    for j in range(1,m):
        ph=pi*j/m
        for i in range(n):
            a=tau*i/n;w=rx*sin(ph)*cos(a);h=rz*-cos(ph)
            vs.append((x+w*cos(rot)-h*sin(rot),y+ry*sin(ph)*sin(a),z+w*sin(rot)+h*cos(rot)))
    # bottom pole for rotated ellipse must be rotated as well
    vs[0]=(x+rz*sin(rot),y,z-rz*cos(rot)); vs.append((x-rz*sin(rot),y,z+rz*cos(rot)))
    fs=[(0,1+i,1+(i+1)%n)for i in range(n)]
    for j in range(m-2):
        for i in range(n):
            a=1+j*n+i;b=1+j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    fs.extend([(len(vs)-1,1+(m-2)*n+(i+1)%n,1+(m-2)*n+i) for i in range(n)])
    mesh(vs,fs)
# Actual casting stands on a thin, uneven-edged organic bronze platform.
# The slab has near-flat but not perfect ellipse profile: broad central left end.
rings=[]
n=96
for z,r in [(.446,.955),(.451,1),(.479,1.004),(.491,.966),(.499,.895)]:
    pts=[]
    for i in range(n):
        a=tau*i/n;c=cos(a);d=sin(a)
        # flattened round rectangle, trailing gently flared skirt base
        x=math.copysign(abs(c)**.66,c)*.815*r
        y=math.copysign(abs(d)**.78,d)*.365*r
        de=1+.016*sin(7*a)+.011*cos(13*a)
        pts.append((.018+x*de,y*de,z+(.0028*sin(5*a) if z>.45 else 0)))
    rings.append(pts)
ring_mesh(rings)
# Hip through a beautifully curved, relatively slender maternal body.
# Reference side silhouette goes from low right (south) hip to arched back,
# lifted shoulder and bowed head. No generic cylindrical torsos.
loft([(-.545,0,.533,.142,.082),(-.56,0,.61,.173,.125),(-.57,0,.72,.170,.145),
      (-.595,0,.84,.143,.120),(-.585,0,.97,.123,.102),
      (-.560,0,1.10,.126,.094),(-.526,0,1.21,.150,.108),
      (-.495,0,1.31,.164,.108),(-.471,0,1.40,.156,.085),
      (-.438,0,1.45,.107,.079),(-.404,0,1.51,.067,.067)],n=80,div=8,fold=.043,phase=.7)
# Upper chest/bosom shaped naturally, substantially less broad than hips.
ellipse((-.444,-.049,1.255),(.085,.104,.115),rot=.28)
ellipse((-.444,.049,1.255),(.085,.104,.115),rot=.28)
# Bent legs: upper thighs rising together towards the child. This is the
# lifted arch, not an exaggerated block or solid triangular seated pedestal.
loft([(-.545,0,.665,.162,.126),(-.463,0,.720,.187,.136),
      (-.320,0,.817,.185,.126),(-.157,0,.936,.159,.119),
      (-.015,0,1.055,.141,.116),(.045,0,1.087,.122,.103),
      (.104,0,1.040,.115,.096)],n=84,div=10,fold=.09,phase=1.1)
# A skirt-shaped lower leg drape spreads smoothly on the plinth. The open
# negative-space arch at s≈-.20…-.34, z≈.54… .74 remains genuine.
# Horizontal contours with changing obliquity and continuous pleat phases,
# with fuller drape on the photographed foreground side.
sek=[
 (.464,.360,.399,.25,.021),(.489,.338,.430,.294,.038),
 (.526,.318,.437,.325,.045),(.594,.301,.402,.320,.045),
 (.704,.272,.320,.273,.041),(.815,.219,.246,.214,.033),
 (.918,.165,.188,.155,.025),(1.004,.116,.133,.132,.020),
 (1.062,.056,.112,.128,.016),(1.108,.019,.082,.101,.010)]
sks=smooth_sequence(sek,7);rings=[]
for j,q in enumerate(sks):
    z,c,rx,ry,amp=q;ring=[]
    frac=max(0,min(1,(z-.46)/.66))
    for k in range(128):
        a=tau*k/128
        # broad directional pleats approx flowing from knee to right foot;
        # actual sculpt uses asymmetrical draped hem, not evenly ribbed tube.
        wave=(.62*sin(7*a+1.13*frac+.26*sin(frac*pi))+
              .29*cos(12*a-.72*frac+.17)+.18*sin(18*a+1.36*frac))
        ct=cos(a);st=sin(a)
        xs=c+ct*(rx+amp*wave)
        ys=st*(ry+amp*wave)*(.94+.08*cos(a+.8))
        zz=z + (1-frac)**2*.012*sin(3*a+.6) + .0025*sin(5*a+2*frac)
        ring.append((xs,ys,zz))
    rings.append(ring)
ring_mesh(rings)
# Slight second cloth train trailing from hip near the slab, no visible naked legs.
loft([(-.50,.095,.60,.115,.083),(-.42,.105,.555,.102,.072),
      (-.28,.11,.520,.085,.042),(-.08,.12,.493,.045,.02),(.02,.13,.487,.025,.012)],
     n=48,div=8,fold=.19,phase=1.9)
# Neck, subtly inclined towards the infant. The face is turned inwards.
loft([(-.445,0,1.405,.076,.073),(-.419,0,1.467,.068,.063),
      (-.381,0,1.509,.064,.059),(-.353,0,1.550,.070,.062),
      (-.337,0,1.594,.073,.065)],n=68,div=6)
# Face using ring anatomy: jaw, cheekbones, temples, forehead and scalp.
# Local forward is +s; face angled approximately 18 degrees downward.
def head(cx,cy,cz,scale=1,angle=-.30,infant=False):
    # cross-sectional levels from chin to rounded cranium
    if not infant:
        levels=[(-.108,.026,.030,.037),(-.087,.056,.061,.025),(-.052,.080,.086,.013),
            (-.009,.095,.105,.0),(.034,.091,.100,-.009),(.079,.082,.087,-.014),
            (.110,.064,.061,-.018),(.130,.021,.022,-.020)]
    else:
        levels=[(-.080,.028,.027,.014),(-.059,.064,.066,.005),(-.022,.083,.086,0),
            (.018,.089,.092,-.008),(.057,.080,.072,-.011),(.088,.061,.052,-.014),
            (.104,.020,.022,-.019)]
    def X(x,y,z):
        x*=scale;y*=scale;z*=scale
        return (cx+x*cos(angle)-z*sin(angle),cy+y,cz+x*sin(angle)+z*cos(angle))
    rings=[]
    for zz,rr,ry,cc in smooth_sequence(levels,6):
        ring=[]
        for i in range(80):
            a=tau*i/80;x=cc+rr*cos(a);y=ry*sin(a)
            if cos(a)>0:
                fac=cos(a)
                # cheeks softly rounded, but mouth/jaw narrower
                x+= .007*fac**2*cos((zz+.011)*19)
            ring.append(X(x,y,zz))
        rings.append(ring)
    ring_mesh(rings)
    # anatomical small nose with connected bridge, tip and two subtle alae.
    def E(c,r,rot=0):ellipse(X(*c),tuple(scale*z for z in r),n=44,m=24,rot=angle+rot)
    if infant:
        E((.077,0,-.015),(.023,.026,.029),.10)
        E((.067,0,-.044),(.018,.034,.010),0)
    else:
        E((.077,0,.001),(.020,.025,.041),-.04)
        E((.093,0,-.022),(.019,.024,.020),.15)
        for side in (-1,1):
            E((.087,side*.018,-.028),(.014,.019,.014),.15)
        E((.077,0,-.060),(.019,.032,.011),.02)
        E((.074,0,-.069),(.015,.031,.009),-.7)
    for side in (-1,1):
        if not infant:
            # clean brow and downward restful lids, on natural subeye shear.
            E((.066,side*.052,.023),(.020,.029,.010),-.1)
            E((.075,side*.054,.008),(.015,.022,.006),0)
            E((-.008,side*.085,-.017),(.016,.017,.041),-.35)
        else:
            E((.075,side*.047,.018),(.018,.024,.011),0)
            E((-.014,side*.079,-.020),(.019,.020,.028))
    return X
mother=head(-.343,0,1.638,scale=1,angle=-.32)
# She wears a broad sculptural headscarf/bonnet; fabric drapes from crown,
# frames left cheek, then billows behind the neck. 2026 profile shows a
# pronounced thin brim and tied trailing flaps, not hair or a helmet.
# Crown from forehead to curved rear skull, sculpted with unbroken rounded rim.
loft([(-.209,0,1.701,.051,.012),(-.254,0,1.757,.107,.038),
      (-.308,0,1.792,.134,.048),(-.378,0,1.776,.143,.058),
      (-.440,0,1.719,.142,.063),(-.478,0,1.656,.124,.036),
      (-.538,0,1.604,.115,.035),(-.616,0,1.553,.087,.021)],
     n=88,div=10,fold=.092,phase=1.7)
# Brim edges frame the face and narrow across neck into a soft knot.
for sg in (-1,1):
    loft([(-.245,sg*.087,1.72,.013,.012),(-.291,sg*.109,1.687,.014,.013),
          (-.359,sg*.113,1.624,.018,.014),(-.416,sg*.095,1.548,.026,.015),
          (-.511,sg*.080,1.513,.033,.020)],n=52,div=8,fold=.13,phase=sg*.8)
# Shoulder wrap cascades into two unmistakable short fluttering tails.
ellipse((-.538,0,1.515),(.058,.096,.038),rot=.12)
loft([(-.50,-.028,1.54,.063,.029),(-.588,-.043,1.502,.076,.025),
      (-.658,-.064,1.477,.072,.020),(-.716,-.061,1.489,.054,.014),
      (-.738,-.035,1.462,.025,.012)],n=60,div=8,fold=.20,phase=.5)
loft([(-.526,.041,1.52,.052,.022),(-.607,.056,1.472,.064,.021),
      (-.678,.073,1.435,.052,.021),(-.695,.056,1.401,.021,.012)],n=56,div=8,fold=.16,phase=2.1)
# Infant supported diagonally, face towards mother's bowed face. Head low
# and farther north (+s), hips reclined back on the elevated maternal knee.
loft([(-.115,0,1.071,.074,.077),(-.142,0,1.119,.085,.086),
      (-.120,0,1.203,.094,.084),(-.065,0,1.272,.077,.075),
      (-.006,0,1.323,.043,.040),(.022,0,1.361,.038,.040)],n=68,div=8,fold=.055)
# Face turned toward mother: use negative s direction by rotating head
# nearly 180 degrees in side view (head also reclining backwards).
def baby_head():
    before=len(V)
    # positive-facing helper then mirror s relative center, to face south.
    head(.031,0,1.408,scale=.99,angle=+.55,infant=True)
    for i in range(before,len(V)):
        a,b,c=V[i];V[i]=(2*.031-a,b,c)
baby_head()
# Infant thighs, folded shins and tiny feet rest against the lap.
for sg in (-1,1):
    loft([(-.137,sg*.051,1.103,.045,.052),(-.220,sg*.057,1.157,.054,.047),
          (-.205,sg*.061,1.208,.044,.040),(-.156,sg*.054,1.235,.035,.031),
          (-.154,sg*.048,1.187,.025,.025)],n=44,div=6)
    ellipse((-.160,sg*.048,1.178),(.037,.028,.028),rot=.45,n=36,m=18)
    # Forearms are small and bend inward. Their distance from torso lets
    # mother/child read organically rather than merging into one clenched lump.
    loft([(-.049,sg*.061,1.287,.033,.034),(-.114,sg*.089,1.278,.036,.034),
          (-.157,sg*.091,1.313,.026,.025),(-.181,sg*.063,1.355,.020,.024),
          (-.201,sg*.053,1.357,.019,.020)],n=44,div=6)
# Mother nearer arm front (t positive): lifted shoulder bends via slim elbow;
# broad soft palm cradles the child's occiput. Far arm supports upper back.
# The sculpture remains subtly asymmetric and the opening between arm and
# torso is preserved. No fused forearms.
loft([(-.472,.117,1.350,.067,.065),(-.427,.161,1.281,.061,.059),
      (-.375,.199,1.174,.047,.049),(-.326,.205,1.101,.043,.047),
      (-.270,.193,1.092,.038,.043),(-.177,.172,1.165,.038,.038),
      (-.096,.143,1.262,.033,.033),(+.006,.100,1.356,.033,.030),
      (+.055,.073,1.404,.031,.037)],n=64,div=8,fold=.027)
ellipse((.061,.070,1.408),(.043,.029,.062),rot=-.32,n=48,m=26)
# Visible hand cups the side of child's cheek, fingers grouped as separate
# soft tapered relief, not noodles.
for j in range(4):
    a=j-1.5
    loft([(.058+.010*a,.068,1.390+.010*a,.012,.014),
          (.068+.009*a,.054,1.433+.007*a,.011,.012),
          (.056+.007*a,.037,1.454+.003*a,.0085,.009)],n=30,div=5)
loft([(.055,.067,1.398,.014,.017),(.007,.063,1.412,.013,.012),
      (-.014,.042,1.400,.009,.010)],n=30,div=5)
loft([(-.493,-.120,1.343,.067,.061),(-.455,-.154,1.251,.057,.055),
      (-.423,-.152,1.166,.046,.048),(-.344,-.147,1.148,.045,.040),
      (-.245,-.119,1.207,.035,.034),(-.139,-.086,1.248,.035,.032),
      (-.080,-.062,1.293,.035,.031)],n=60,div=8,fold=.024)
ellipse((-.071,-.065,1.296),(.046,.025,.053),rot=.28,n=44,m=22)
for j in range(4):
    a=j-1.5
    loft([(-.093+.009*a,-.069,1.288+.010*a,.013,.013),
          (-.061+.009*a,-.061,1.311+.010*a,.011,.011),
          (-.017+.007*a,-.045,1.321+.008*a,.008,.008)],n=28,div=5)
# Additional broad low-relief cloth pleats are swept along thigh/cast contour
# and naturally merge into the sculpt. Rings do not mimic photographic data.
# (Detailed pleats on skirt already modelled with the continuous loft.)
def new_object(name,vs,fs):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);return o
o=new_object('MemorialCast',V,F)
bpy.context.view_layer.objects.active=o;o.select_set(True)
print('PRE',len(o.data.vertices),len(o.data.polygons),flush=True)
o.data.remesh_voxel_size=.0047
bpy.ops.object.voxel_remesh()
print('VOXEL',len(o.data.vertices),len(o.data.polygons),flush=True)
# Smooth voxelization, keep fine modeled folds and facial relief
sm=o.modifiers.new('Cast surface finishing','SMOOTH');sm.factor=.68;sm.iterations=4;bpy.ops.object.modifier_apply(modifier=sm.name)
# Remove tiny detached slivers surviving voxel union, keep the massive joined cast.
bm=bmesh.new();bm.from_mesh(o.data);seen=set();comps=[]
for v in bm.verts:
    if v in seen:continue
    q=[v];seen.add(v);i=0
    while i<len(q):
        a=q[i];i+=1
        for e in a.link_edges:
            n=e.other_vert(a)
            if n not in seen:seen.add(n);q.append(n)
    comps.append(q)
print('components pre',sorted([len(c)for c in comps],reverse=True),flush=True)
for comp in sorted(comps,key=len)[:-1]:
    bmesh.ops.delete(bm,geom=comp,context='VERTS')
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
# Conservative triangle budget for one close-up landmark. Preserve silhouette.
tri_count=sum(len(p.vertices)-2 for p in o.data.polygons)
dec=o.modifiers.new('Game mesh','DECIMATE');dec.ratio=min(1.,21900/tri_count);bpy.ops.object.modifier_apply(modifier=dec.name)
for f in o.data.polygons:f.use_smooth=True
o.data.calc_loop_triangles()
verts=[tuple(v.co)for v in o.data.vertices];faces=[tuple(p.vertices)for p in o.data.loop_triangles]
# Shift lower contact to .445 (the retained plinth top .444) if the voxelized
# lower shell falls slightly below it. The actual lowest contact is intended.
zmin=min(v[2]for v in verts)
if zmin<.441:
    shift=.444-zmin
    for v in o.data.vertices:v.co.z+=shift
    verts=[tuple(v.co)for v in o.data.vertices]
# Topology audit
bm=bmesh.new();bm.from_mesh(o.data)
nonmanifold=sum(not e.is_manifold for e in bm.edges);zero_area=sum(f.calc_area()<1e-10 for f in bm.faces)
bounds=[[min(v[i]for v in verts),max(v[i]for v in verts)]for i in range(3)]
bm.free()
report={'vertices':len(verts),'triangles':len(faces),'bounds_s_t_z':bounds,'nonmanifold_edges':nonmanifold,'near_zero_faces':zero_area,'position':'original site center s=0,t=0; C=(u=-.8,v=119.25). Cast only, retained plinth','source':'Visual side profile 22 Aug 2026 (Lori 57120062), geometry authored; no photo textures','up_axis':'Z'}
print('FINAL',report,flush=True)
# The primary builder can use these vertices directly, with local MP(s,t,z).
(ROOT/'memorial_cast.json').write_text(json.dumps({'verts':verts,'faces':faces,'report':report},separators=(',',':')))
(ROOT/'qa.json').write_text(json.dumps(report,indent=2))
# Primary game palette is FP_bronze; a single material makes no triangle patches.
bronze=bpy.data.materials.new('FP_bronze');bronze.use_nodes=True;m=bronze.node_tree.nodes.get('Principled BSDF')
m.inputs['Base Color'].default_value=(.092,.078,.064,1);m.inputs['Metallic'].default_value=.58;m.inputs['Roughness'].default_value=.39
bronze.diffuse_color=(.092,.078,.064,1);bronze.metallic=.58;bronze.roughness=.39
o.data.materials.append(bronze)
# Real preview with restrained procedural cast micro-patina, no external texture.
nt=bronze.node_tree;noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=34;noise.inputs['Detail'].default_value=4;noise.inputs['Roughness'].default_value=.67
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.16;ramp.color_ramp.elements[0].color=(.055,.046,.036,1);ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(.105,.101,.079,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],m.inputs['Base Color'])
bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.21;bump.inputs['Distance'].default_value=.0014
nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],m.inputs['Normal'])
# Standalone cast only FBX backup, no other site meshes exported.
bpy.ops.export_scene.fbx(filepath=str(ROOT/'MemorialCast.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF')
# Render plinth as contextual temporary geometry, not game asset.
def simplemat(n,rgb,metal=0,rough=.5):
    q=bpy.data.materials.new(n);q.use_nodes=True;p=q.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return q
granite=simplemat('preview_granite',(.045,.037,.033),0,.38)
def box(n,c,size,mat,bevel=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c);q=bpy.context.object;q.name=n;q.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);q.data.materials.append(mat)
    if bevel:
        b=q.modifiers.new('Subtle edge','BEVEL');b.width=bevel;b.segments=3
        q.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return q
box('Preview only - retained plinth',(0,0,.222),(2,1.2,.444),granite)
plate=simplemat('preview_plate',(.11,.105,.082),.5,.57)
box('Preview only - plaque',(0,.603,.247),(.585,.014,.263),plate,.001)
for i in range(5):box('Preview only - unreadable inscription line',(0,.612,.336-i*.029),(.43 if i else .32,.001,.005),granite,.001)
ground=simplemat('preview_walk',(.29,.27,.25),0,.8)
box('Preview only - ground',(0,0,-.025),(20,20,.05),ground,0)
def light(n,pos,power,sz):
    d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=sz;q=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(q);q.location=pos;q.rotation_euler=(Vector((0,0,.95))-q.location).to_track_quat('-Z','Y').to_euler()
light('Broad sky key',(1,3,5),580,4);light('Sky fill',(-3,1,3),325,3);light('Back reflection',(0,-3,3.8),440,3)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=False
s.world=bpy.data.worlds.new('Studio sky');s.world.color=(.38,.38,.38)
s.render.resolution_x=1200;s.render.resolution_y=900;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
camD=bpy.data.cameras.new('Reference camera');cam=bpy.data.objects.new('Camera',camD);bpy.context.collection.objects.link(cam);s.camera=cam;camD.lens=62
for name,pos,tar in [('side',(0.04,5.25,2.15),(0,0,1.01)),('threequarter',(2.75,4.4,2.05),(0,0,1.01)),('reverse',(-2.75,-4.4,2.05),(0,0,1.01)),('detail',(.00,2.35,1.83),(-.24,0,1.45))]:
    cam.location=pos;cam.rotation_euler=(Vector(tar)-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(ROOT/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'MemorialCast-preview.blend'))
