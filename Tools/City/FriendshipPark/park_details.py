"""Public furniture, confirmed playground and cleared former skate area, construction staging,
bronze memorial from measured catalogue and dated photos."""
# Actual park seat: dark curved iron armrests/end supports, close-set individual wooden slats,
# low metal feet. No new fantastical street lamps/ads.
def bench(u,v,ang=0,shelter=False):
    c,s=cos(ang),sin(ang)
    def p(x,y,z):return (u+c*x-s*y,v+s*x+c*y,z)
    for x in(-.70,.70):
        # two dark curved cast legs/armrest loop from back to front
        P=[p(x,.25,.10),p(x,.18,.31),p(x,.14,.48),p(x,-.10,.48),p(x,-.30,.38),p(x,-.31,.10)]
        chain('darkMetal',P,.032,10)
        C=[p(x,.27,.11),p(x,.28,.52),p(x,.22,.73),p(x,.06,.69),p(x,-.13,.64),p(x,-.30,.59)]
        chain('darkMetal',C,.029,10)
        rod('iron',p(x,.19,.10),p(x,.19,.48),.035,8)
    for i in range(7):
        y=-.255+i*.077
        for sign in(-1,1):rod('darkMetal',p(sign*.71,y,.437),p(sign*.71,y,.49),.017,6)
        rod('bench',p(-.89,y,.486),p(.89,y,.486),.037,4)
    for i in range(5):
        h=.64+i*.085;y=.26+(.035*i)
        rod('bench',p(-.89,y,h),p(.89,y,h),.034,4)
    # physical seat simplified; access remains unobstructed.
    pts=[p(x,y,z) for z in(.41,.51) for x,y in[(-.90,-.29),(.90,-.29),(.90,.23),(-.90,.23)]]
    add('collision',pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],part='Furniture_Collision')
    if shelter:
        for x in(-1.07,1.07):
            for y in(-.62,.50):rod('darkMetal',p(x,y,.10),p(x,y,2.28),.056,8)
        pts=[p(x,y,2.30+z*.17) for z,y in[(0,-.8),(1,.68)] for x in(-1.25,1.25)]
        add('paleRoof',pts,[(0,1,3,2),(2,3,1,0)])
        for i in range(7):rod('darkMetal',p(-1.25+i*.42,-.8,2.31),p(-1.25+i*.42,.68,2.48),.017,6)
def bin0(u,v):
    # dark outdoor cylindrical perforated/slot-bin silhouette, separate cap and stand
    lathe('bench',u,v,[(.095,.185),(.14,.20),(.64,.21),(.68,.21)],16)
    lathe('iron',u,v,[(.69,.23),(.74,.17),(.77,.12)],16)
    for j in range(12):
        a=j*tau/12;rod('tin',(u+.206*cos(a),v+.206*sin(a),.22),(u+.211*cos(a),v+.211*sin(a),.62),.008,5)
# Original bench pockets from prior measured geometry.
group='ParkDetails'
for i,(u,v) in enumerate(benches):
    for sign in(-1,1):
        bench(u,v+sign*2.7,0 if sign==1 else pi)
        if sign==1:bin0(u+1.24,v+2.7)
# near circle photo shelter to east, open walk kept at center
bench(8.15,121.72,0,True);bin0(9.70,121.72)
# Actual no skatepark after June 2024. Plain existing paved area under construction fence,
# and four dark benches; newer use remains unspecified. Keep smooth paving and path.
for u in(18.9,35.9,56.9,78.8):bench(u,186.88,pi)
# Two turquoise three-tier flower bowls flanking church main approach, July 2024 photo.
for u,v in[(29.30,86.50),(29.30,92.35)]:
    lathe('flowerPot',u,v,[(.075,.23),(.20,.24),(.22,.15),(.47,.13),(.51,.42),(.76,.38),(.80,.13),(.98,.11),(1.00,.30),(1.19,.25)],20)
    for i in range(16):
        a=tau*i/16;x=u+cos(a)*rv(.13,.31);y=v+sin(a)*rv(.13,.31)
        lathe('foliage',x,y,[(.71,.06),(.91,.10),(.97,.03)],6)
        lathe(rng.choice(['pink','red','snow','yellow']),x,y,[(.94,.035),(1.04,.05)],7)
    for i in range(8):
        a=tau*i/8;x=u+cos(a)*.16;y=v+sin(a)*.16
        lathe('foliage',x,y,[(1.18,.04),(1.32,.08)],6)
        lathe('pink',x,y,[(1.30,.03),(1.38,.05)],7)
# Open central space remains pedestrian. Statue built from a measured pose: seated mother,
# raised knees under draped long cloth, hair flowing behind, baby face-to-face in her arms.
# Original bronze sculpt (Konstantin Zinich) recreated as true organic lofted forms.
group='Memorial'
ox,oy=hub
# body local s along north (v), t in perpendicular depth (u), height.
def MP(s,t,z):return (ox+t,oy+s,z)
def ell(m,centre,rad,angle=0,N=32,M=18):
    x,y,z=centre;rx,ry,rz=rad;vs=[MP(x,y,z-rz)]
    for j in range(1,M):
        th=pi*j/M
        for k in range(N):
            a=tau*k/N;u=rx*sin(th)*cos(a);v=ry*sin(th)*sin(a)
            vs.append(MP(x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),z-rz*cos(th)))
    vs.append(MP(x,y,z+rz))
    fs=[(0,1+(i+1)%N,1+i)for i in range(N)]
    for j in range(M-2):
        for i in range(N):
           a=1+j*N+i;b=1+j*N+(i+1)%N;fs.append((a,b,b+N,a+N))
    fs += [(len(vs)-1,1+(M-2)*N+i,1+(M-2)*N+(i+1)%N) for i in range(N)]
    add(m,vs,[f[::-1] for f in fs])
def sculpt_loft(m,P,R,N=28,wave=0):
    points=[Vector(MP(*q)) for q in P];rings=[]
    for i,p in enumerate(points):
        tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        U=tangent.cross(Vector((0,1,0)))
        if U.length<.1:U=tangent.cross(Vector((1,0,0)))
        U.normalize();V=tangent.cross(U).normalized()
        rx,ry=R[i]
        rings.append([p+U*(cos(tau*k/N)*rx*(1+wave*sin(7*tau*k/N+i*.53)))+V*(sin(tau*k/N)*ry*(1+wave*cos(5*tau*k/N-i*.61)))for k in range(N)])
    skin(m,rings)
# Granite plinth exact catalogue plan, intentionally no invented dedication text.
box('granite',ox,oy,.21,1.20,2.0,.42)
box('granite',ox,oy,.432,1.22,2.02,.024)
box('collision',ox,oy,.21,1.20,2.0,.42,part='Furniture_Collision')
# Original observed engraved brass plate; exact inscription too small to transcribe.
box('plate',ox-.606,oy,.242,.025,.584,.265)
for j in range(7):box('stone',ox-.621,oy,.337-j*.029,.003,.43 if j!=0 else .30,.005)
# Bronze cast base under cloth, soft organic edge (not slab-shaped cartoon).
ell('bronzeDark',(0,0,.47),(.87,.41,.070),0,40,16)
# Sweeping skirt cloth folds, two raised bent knees. Original sculpture silhouette in side view.
sculpt_loft('bronze',[(-.52,0,.58),(-.37,0,.70),(-.10,0,.90),(.12,0,1.13),(.24,0,1.20),(.43,0,.94),(.58,0,.66),(.72,0,.50)],
[(.17,.23),(.24,.23),(.27,.29),(.26,.26),(.205,.205),(.19,.18),(.11,.14),(.08,.14)],36,.13)
# Second leg under drapery, right foot/socked silhouette
sculpt_loft('bronze',[(-.42,-.17,.57),(-.11,-.19,.80),(.11,-.20,1.01),(.32,-.20,.80),(.52,-.19,.58),(.69,-.19,.49)],[(.17,.18),(.16,.18),(.16,.17),(.13,.14),(.075,.075),(.045,.075)],24,.07)
ell('bronzeDark',(.73,-.17,.49),(.13,.09,.045),-.08,24,16)
# Torso leans forward, relaxed shoulder. Continuous organic torso, narrow neck under hair.
sculpt_loft('bronze',[(-.48,0,.62),(-.50,0,.81),(-.56,0,1.05),(-.48,0,1.31),(-.39,0,1.48),(-.31,.01,1.55)],
[(.21,.19),(.17,.18),(.14,.16),(.18,.17),(.15,.16),(.08,.08)],32,.04)
sculpt_loft('bronze',[(-.39,0,1.44),(-.37,0,1.56),(-.29,.0,1.65)],[(.081,.084),(.079,.075),(.073,.073)],24)
# Head angled towards baby; actual smooth cheeks, modest nose, closed mouth and eyebrow ridges.
ell('bronze',(-.25,0,1.709),(.124,.114,.163),.07,36,22)
ell('bronzeLight',(-.139,0,1.707),(.043,.047,.050),0,22,14)
ell('bronze',(-.144,0,1.638),(.047,.063,.029),0,20,12)
for side in(-1,1):
    ell('bronzeDark',(-.172,side*.075,1.745),(.041,.015,.013),side*.16,20,10)
    ell('bronze',(-.273,side*.104,1.684),(.031,.025,.038),0,18,14)
# Broad hair mass sweeps behind head and down her shoulder like the real silhouette.
sculpt_loft('bronzeDark',[(-.27,0,1.844),(-.377,0,1.78),(-.48,0,1.68),(-.60,0,1.58),(-.70,-.012,1.55)],
[(.079,.10),(.13,.13),(.14,.115),(.075,.083),(.021,.055)],34,.12)
for k in range(8):
    t=(k-3.5)*.021
    sculpt_loft('bronze',[(-.24,t,1.838),(-.39,t*1.15,1.77),(-.52,t*.9,1.65),(-.66,t*.66,1.57)],[(.012,.011),(.017,.015),(.013,.012),(.007,.006)],12)
# Infant supported upright against raised knees, head near mother's eyes, smaller rounded
# cheeks. No anatomy invented beyond observed silhouette and wrapped posture.
sculpt_loft('bronzeLight',[(.06,0,.98),(.043,0,1.14),(.02,0,1.32),(-.026,0,1.47)],[(.10,.105),(.115,.10),(.086,.08),(.055,.058)],28,.05)
ell('bronzeLight',(.005,0,1.523),(.096,.093,.125),-.08,28,21)
ell('bronze',(-.085,0,1.511),(.030,.038,.033),0,18,12)
for side in(-1,1):
    ell('bronzeLight',(.017,side*.087,1.505),(.021,.015,.033),0,16,12)
    # mother forearm and cupped hands curve around baby; one supports back.
    sculpt_loft('bronze',[(-.42,side*.143,1.391),(-.45,side*.213,1.23),(-.24,side*.247,1.13),(.04,side*.135,1.34),(.08,side*.072,1.41)],[(.077,.072),(.057,.062),(.045,.05),(.043,.037),(.038,.038)],24)
    ell('bronzeLight',(.07,side*.066,1.399),(.050,.038,.068),.20,22,15)
    sculpt_loft('bronzeLight',[(.02,side*.058,1.32),(-.09,side*.084,1.39),(-.17,side*.058,1.43)],[(.032,.035),(.028,.028),(.022,.023)],18)
# Unite overlapping lofts into a coherent game-ready casting, smooth and preserve profile;
# pedestal is retained as separate mesh. Only sculpt materials joined; not scene geometry.
b=batches[group]
indexes=[i for i,c in enumerate(b[2]) if c.startswith('bronze')]
verts=b[0];polys=b[1];keep_idx=[i for i,c in enumerate(b[2]) if not c.startswith('bronze')]
# other plinth geometry keeps its original indices; unused vertices removed on export QA
sv=set(v for i in indexes for v in polys[i]);inds=sorted(sv);rel={v:i for i,v in enumerate(inds)}
m=bpy.data.meshes.new('sculpt_internal');m.from_pydata([verts[v]for v in inds],[],[[rel[v]for v in polys[i]]for i in indexes]);m.update()
o=bpy.data.objects.new('sculpt_internal',m);bpy.context.collection.objects.link(o);bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
# Voxel union solves intersection seams at arm/torso/cloth. Decimate to about 8–12k faces.
try:
    o.data.remesh_voxel_size=.0095
    bpy.ops.object.voxel_remesh()
    smooth=o.modifiers.new('Cast surface','SMOOTH');smooth.factor=.42;smooth.iterations=3;bpy.ops.object.modifier_apply(modifier=smooth.name)
    dec=o.modifiers.new('Game mesh','DECIMATE');dec.ratio=.082;bpy.ops.object.modifier_apply(modifier=dec.name)
    kk=sorted(set(v for i in keep_idx for v in polys[i]));rr={v:j for j,v in enumerate(kk)}
    batches[group]=([verts[v]for v in kk],[[rr[v]for v in polys[i]]for i in keep_idx],[b[2][i]for i in keep_idx],[b[3][i]for i in keep_idx])
    vv=[tuple(v.co)for v in o.data.vertices]
    poly=[tuple(p.vertices)for p in o.data.polygons]
    # coherent fine patina (small tone variation, not noisy multicolor polygon paint)
    n0=len(batches[group][0]);bv,bf,bc,bu=batches[group];bv.extend(vv)
    for face in poly:
        X=sum(vv[i][0]for i in face)/len(face);Y=sum(vv[i][1]for i in face)/len(face);Z=sum(vv[i][2]for i in face)/len(face)
        k=sin(X*13.8+Z*8.6)+cos(Y*11.4-Z*10.2)+sin((X+Y)*21.1)
        color='bronzeDark' if k<-1.85 else 'bronzeLight' if k>2.14 else 'bronze'
        bf.append(tuple(n0+i for i in face));bc.append(color);bu.append(None)

finally:
    bpy.data.objects.remove(o,do_unlink=True)
