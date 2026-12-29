"""Independent, photo-matched pavilions & playground for Friendship Park.
Executed in build.py's helper namespace IN PLACE OF old tower..spinner and kiosk..calls.
No terrain, OSM, buildings, source roads, trees or existing furniture changed.
References: Yandex Panorama 2025, 86.120114,55.402131 az≈210.5 + zoomed views;
Yandex satellite exact points reported by independent reference reviewer. Dimensions except
surveyed footprints are visual estimates. Text that is too small to read is not invented.
"""

# Coordinate conventions: u=eastwards (Institutskaya), v=northwards (Kuzbassky), meters,
# z=height. All physical proxy meshes use the same existing Furniture_Collision batch.
# Retain exact original measured tower/corridor arrangement; improve photo-specific shapes.

group='Playground'
PLAY_Z=.098
DECK=1.54

# All components use existing FP_* palette, no additional Unity materials or texture assets.
def _fp_rot(u,v,z,p,q,orientation):
    # p along face, q outward; orientations N/E/S/W in site frame.
    a,b={'N':(-1,0),'E':(0,1),'S':(1,0),'W':(0,-1)}[orientation]
    return (u+a*p+b*q,v+b*p-a*q,z)

def _fp_fbox(mat,u,v,z,p,q,w,d,h,ori,part=None):
    x,y,z=_fp_rot(u,v,z,p,q,ori)
    box(mat,x,y,z,w if ori in ('N','S') else d,d if ori in ('N','S') else w,h,part=part)

def _fp_bolts(u,v,ori,q,zlist,ps):
    for z in zlist:
        for p in ps:
            a=_fp_rot(u,v,z,p,q,ori);b=_fp_rot(u,v,z,p,q+.017,ori)
            rod('tin',a,b,.019,8)

def _fp_castle_panel(u,v,ori,q=.72,mat='redPlay',width=1.34):
    # Red/ochre sheet guard with six square crenellations in the photographed castle motif.
    # Single face segments, not a row of decorative cubes covering a doorway.
    bottom=DECK+.06; top=2.22; tooth=.18
    _fp_fbox(mat,u,v,(bottom+top)/2,0,q,width,.07,top-bottom,ori)
    n=6; step=width/n
    for i in range(n):
        p=-width/2+(i+.5)*step
        _fp_fbox(mat,u,v,top+tooth/2,p,q,step*.59,.07,tooth,ori)
    # Distinct shield-shaped pale insert seen on several solid panels; flush, no text.
    # It is decorative only, with recessed border and four real fasteners.
    cx=.0; z=1.99; h=.30; w=.27
    P=[(-w/2,z+h/2),(w/2,z+h/2),(w/2,z+.02),(0,z-h/2),(-w/2,z+.02)]
    for m,qq,scale in [('darkMetal',q+.040,1.0),('tin',q+.044,.83)]:
        vs=[_fp_rot(u,v,z+(Z-z)*scale,cx+X*scale,qq,ori) for X,Z in P]
        # Single outward-facing tiny shield plaque; no duplicate coincident faces.
        add(m,vs,[tuple(reversed(range(5)))])
    _fp_bolts(u,v,ori,q+.037,(bottom+.08,top-.10),(-width*.39,width*.39))
    # No new proxy wall is generated at the routes/doors. Guard panel is physical.
    _fp_fbox('collision',u,v,(bottom+top)/2,0,q,width,.071,top-bottom,ori,part='Furniture_Collision')

def _fp_arch_header(u,v,ori,q=.72,open_width=.74,mat='yellowPlay'):
    # Tall framed portal and toothed yellow lintel. Sides leave wide actual bridge/tunnel.
    for side in (-1,1):
        _fp_fbox(mat,u,v,2.39,side*.61,q,.14,.085,.80,ori)
    _fp_fbox(mat,u,v,2.67,0,q,1.34,.08,.18,ori)
    for i in range(7):
        _fp_fbox(mat,u,v,2.84,-.57+i*.19,q,.11,.08,.19,ori)
    # Lintels remain a visual shell above head height (no arbitrary low proxy).
    _fp_bolts(u,v,ori,q+.050,(2.50,2.64),(-.52,.52))

def _fp_roof(u,v,variant=0):
    # Steep, vertically pointed square/stepped canopy with alternating cream and
    # dark brown/yellow bands. This matches the small striped roofs in the 2025 zoom.
    levels=[(2.84,.93),(2.93,.96),(3.20,.74),(3.34,.59),(3.59,.34),(3.76,.16),(3.83,.045)]
    colors=['yellowPlay','bench','cream','bench','yellowPlay','darkMetal']
    for j in range(len(levels)-1):
        rings=[[(u+sx*r,v+sy*r,z) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]] for z,r in levels[j:j+2]]
        skin(colors[j],rings,close=False)
    skin('bench',[[(u+sx*.93,v+sy*.93,2.84) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]],
                  [(u+sx*.89,v+sy*.89,2.79) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]],close=True)
    for sx,sy in [(-1,-1),(-1,1),(1,-1),(1,1)]:
        for (z,r),(Z,R) in zip(levels,levels[1:]):
            rod('darkMetal',(u+sx*r,v+sy*r,z),(u+sx*R,v+sy*R,Z),.010,6)
    lathe('yellowPlay',u,v,[(3.80,.056),(3.92,.025),(3.95,.005)],10)

def _fp_tower(u,v,access,roof=True):
    # Yellow square laminated columns visible all the way from asphalt to roofs,
    # charcoal steel shoe and flush fixing heads. Deck and parapet separate meshes.
    for x in (-.69,.69):
        for y in (-.69,.69):
            box('yellowPlay',u+x,v+y,(PLAY_Z+2.86)/2,.145,.145,2.86-PLAY_Z)
            box('darkMetal',u+x,v+y,PLAY_Z+.065,.175,.175,.13)
            box('tin',u+x,v+y,PLAY_Z+.012,.22,.22,.024)
            for z in (.38,1.18,1.61,2.52):
                rod('darkMetal',(u+x+.074,v+y,z),(u+x+.092,v+y,z),.018,8)
                rod('darkMetal',(u+x,v+y+.074,z),(u+x,v+y+.092,z),.018,8)
            # Slim clean collision proxies for support posts, unobstructed access between.
            box('collision',u+x,v+y,(PLAY_Z+2.86)/2,.146,.146,2.86-PLAY_Z,part='Furniture_Collision')
    box('bench',u,v,DECK-.074,1.53,1.53,.145)
    # Stable board seams, black underside joints, no duplicated walking faces.
    for j in range(8):
        y=v-.71+(j+.50)*1.42/8
        box('oak',u,y,DECK+.004,1.43,1.42/8-.009,.021)
    box('collision',u,v,DECK-.055,1.54,1.54,.12,part='Furniture_Collision')
    for ori in ('N','E','S','W'):
        if ori in access:
            _fp_arch_header(u,v,ori)
        else:
            _fp_castle_panel(u,v,ori,mat='redPlay' if ori in ('N','S') else 'yellowPlay')
    if roof:_fp_roof(u,v)

def _fp_bridge(A,B):
    """Between linked towers: wooden walkway, twin dark red castellated parapets."""
    a=Vector((*A,DECK));b=Vector((*B,DECK));D=b-a;U=D.normalized();S=Vector((-U.y,U.x,0))
    aa=a+U*.75;bb=b-U*.75;L=(bb-aa).length
    if L<.10:return
    n=ceil(L/.17)
    for j in range(n):
        p0=aa.lerp(bb,j/n);p1=aa.lerp(bb,(j+1)/n)
        gap=.003*U;p0+=gap;p1-=gap
        vs=[p+s*S*.49+Vector((0,0,z)) for z in(-.11,.006) for p in(p0,p1) for s in(-1,1)]
        faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)]
        add('bench',vs,faces)
    vs=[p+s*S*.49+Vector((0,0,z)) for z in(-.105,.008) for p in(aa,bb) for s in(-1,1)]
    add('collision',vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)],part='Furniture_Collision')
    for side in (-1,1):
        # Horizontal frame with solid lower panels and open small rails resembling real parts.
        A0=aa+side*S*.505;B0=bb+side*S*.505
        for z,r in ((.075,.032),(.64,.032),(.86,.033)):
            rod('yellowPlay',A0+Vector((0,0,z)),B0+Vector((0,0,z)),r,8)
        for k in range(ceil(L/.16)+1):
            p=A0.lerp(B0,k/max(1,ceil(L/.16)))
            rod('redPlay',p+Vector((0,0,.12)),p+Vector((0,0,.86)),.020,8)
        # Long collision side strip over lower edge only; full walking width clear.
        vv=[p+side*S*.55+s*S*.04+Vector((0,0,z)) for z in(.07,.87) for p in(aa,bb) for s in(-1,1)]
        add('collision',vv,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)],part='Furniture_Collision')

def _fp_tunnel(A,B):
    # Single cream-white crawl tube (two exterior molded halves with visible ribs),
    # no solid blocker across its aperture. It is the route between two towers.
    a=Vector((*A,DECK+.45));b=Vector((*B,DECK+.45));U=(b-a).normalized()
    start=a+U*.76;end=b-U*.76;L=(end-start).length
    S=Vector((-U.y,U.x,0));V=Vector((0,0,1));rad=.484;inner=.438;N=40
    def ring(p,r):return [tuple(p+r*(S*cos(tau*k/N)+V*sin(tau*k/N))) for k in range(N)]
    pts=ring(start,rad)+ring(end,rad)+ring(start,inner)+ring(end,inner)
    faces=[]
    for i in range(N):
        j=(i+1)%N
        faces += [(i,j,N+j,N+i),(2*N+j,2*N+i,3*N+i,3*N+j),(i,2*N+i,2*N+j,j),(N+j,3*N+j,3*N+i,N+i)]
    add('cream',pts,faces)
    # Mesh lip and molded segmentation; dark flexible collars spaced at equal joints.
    for t in (0,.25,.5,.75,1):
        c=start.lerp(end,t);p0=c-U*.027;p1=c+U*.027
        skin('tin',[ring(p0,rad+.007),ring(p1,rad+.007)],close=False)
    # Inner bottom (collision solution) follows tube without a transverse plug.
    # Support floor also makes a clean join to the existing decks.
    v=[tuple(p+s*.31*S+Vector((0,0,-.416))) for p in (start,end) for s in (-1,1)]
    if ((Vector(v[1])-Vector(v[0])).cross(Vector(v[3])-Vector(v[0]))).z<0:
        f=(0,2,3,1)
    else:f=(0,1,3,2)
    add('collision',v,[f],part='Furniture_Collision')
    # Red support portal and lower braces, not additional guessed tunnel structures.
    for t in (.20,.80):
        c=start.lerp(end,t)
        for side in (-1,1):
            p=c+side*S*.53
            rod('yellowPlay',(p.x,p.y,PLAY_Z),(p.x,p.y,c.z+.10),.046,10)
        rod('redPlay',c-S*.54-Vector((0,0,.47)),c+S*.54-Vector((0,0,.47)),.045,8)

def _fp_slide(u,v):
    # Smooth molded pale descending slide with continuous curved safety rails and
    # rounded exit, not a sharp plane ending above the ground.
    control=[(-.745,DECK+.008),(-1.04,DECK+.004),(-1.30,1.45),(-1.66,1.26),(-2.04,1.02),(-2.44,.70),(-2.78,.44),(-3.12,.25),(-3.46,.13),(-3.76,.115)]
    for j,((s,z),(t,Z)) in enumerate(zip(control,control[1:])):
        x=u+s;X=u+t
        # Top chamfered channel: flat central walking/chute face, curved shoulders.
        offs=[(-.43,.10),(-.38,.038),(-.32,0),(.32,0),(.38,.038),(.43,.10)]
        pts=[(xx,v+dy,zz+dz) for xx,zz in ((x,z),(X,Z)) for dy,dz in offs]
        fs=[]
        for k in range(5):fs.append((k,k+1,6+k+1,6+k))
        # Facing up: x decreasing, y increasing => +z for face order above.
        add('tin',pts,fs)
        add('collision',[(x,v-.32,z),(X,v-.32,Z),(X,v+.32,Z),(x,v+.32,z)],[(0,3,2,1)],part='Furniture_Collision')
        for side in (-1,1):
            rod('redPlay',(x,v+side*.435,z+.105),(X,v+side*.435,Z+.105),.028,10)
    for s,z in (control[1],control[5],control[-2]):
        for side in (-1,1):
            rod('yellowPlay',(u+s,v+side*.30,PLAY_Z),(u+s,v+side*.30,z-.025),.046,10)

def _fp_stairs(u,v,side=1):
    # Two distinct climbing stair runs, original footprint and complete tread/handrails.
    # Small steel perforation seams rendered geometrically only where visible.
    n=8;run=1.82;dx=run/n
    base=.11
    for i in range(n):
        x=u+side*(.76+(i+.5)*dx);height=DECK-(i+1)*(DECK-base)/n
        box('darkMetal',x,v,height-.032,dx-.012,.69,.064)
        box('tin',x,v,height+.006,dx-.015,.64,.012)
        for yy in (-.28,.28):box('darkMetal',x,v+yy,height-.055,dx-.007,.045,.086)
        box('collision',x,v,height/2,dx,.69,height,part='Furniture_Collision')
    for sgn in (-1,1):
        y=v+sgn*.385
        for h in (.18,.72):rod('yellowPlay',(u+side*.78,y,DECK+h),(u+side*(.76+run),y,base+h),.030,9)
        for i in (0,4,8):
            x=u+side*(.76+i*dx);z=DECK-i*(DECK-base)/n
            rod('darkMetal',(x,y,z),(x,y,z+.72),.025,8)

def _fp_climbing_grid(u,v,ori='E'):
    # Photographed tall rectangular dark climbing grille, yellow perforated side panel.
    # Open bars individually, no opaque wall or solid invisible proxy filling the ladder.
    q=.79;lo=PLAY_Z+.14;hi=2.43;width=1.22
    for s in (-1,1):
        _fp_fbox('yellowPlay',u,v,(lo+hi)/2,s*(width/2+.065),q,.145,.11,hi-lo,ori)
        # repeated dark bolt holes on the yellow panels
        for i in range(6):
            z=lo+.20+i*.34;rod('darkMetal',_fp_rot(u,v,z,s*(width/2+.065),q+.058,ori),_fp_rot(u,v,z,s*(width/2+.065),q+.075,ori),.023,8)
    for i in range(12):
        z=lo+(hi-lo)*i/11
        rod('darkMetal',_fp_rot(u,v,z,-width/2,q,ori),_fp_rot(u,v,z,width/2,q,ori),.023,8)
    for j in range(5):
        p=-width/2+width*j/4
        rod('darkMetal',_fp_rot(u,v,lo,p,q,ori),_fp_rot(u,v,hi,p,q,ori),.023,8)
    # The climbing lattice does not occupy stairs/tube or the deck entrance.

# Exact surveyed play equipment envelope/centres shared with the existing site.
_T1=(24.95,206.44);_T2=(28.92,206.55);_T3=(28.95,199.03);_T4=(24.93,198.94)
_fp_tower(*_T1,{'E','W'})
_fp_tower(*_T2,{'W','S','E','N'})
_fp_tower(*_T3,{'N','W','E','S'})
_fp_tower(*_T4,{'E','W'})
_fp_bridge(_T1,_T2);_fp_bridge(_T3,_T4)
_fp_tunnel(_T2,_T3)
_fp_slide(*_T1);_fp_slide(*_T4)
_fp_stairs(*_T2,1);_fp_stairs(*_T3,1)
_fp_climbing_grid(_T2[0],_T2[1],'N');_fp_climbing_grid(_T3[0],_T3[1],'S')
# Low red/yellow spinner at the confirmed SW position. More accurate seat/handle geometry.
_u,_v=20.5,195.4
lathe('darkMetal',_u,_v,[(PLAY_Z,.13),(.23,.18)],16)
lathe('redPlay',_u,_v,[(.18,.54),(.24,.63),(.30,.63),(.33,.56)],36)
lathe('yellowPlay',_u,_v,[(.30,.105),(.76,.105),(.79,.088)],18)
for i in range(4):
    a=tau*i/4;x=_u+.42*cos(a);y=_v+.42*sin(a)
    rod('yellowPlay',(_u,_v,.65),(x,y,.65),.038,10)
    rod('darkMetal',(x,y,.31),(x,y,.46),.045,10)
    lathe('redPlay',x,y,[(.45,.12),(.48,.16),(.51,.16),(.54,.13)],20)
box('collision',_u,_v,.225,.95,.95,.15,part='Furniture_Collision')

# The exactly observed playground benches; long axis u, same palette as older park bench.
# Northern bench photographed on lawn edge: its foot placement height matches existing lawn.
# Do not create speculative urns beside the two other benches.
group='ParkDetails'
def _fp_bench(u,v,sign=1,ground=.094):
    def p(x,y,z):return (u+x,v+sign*y,ground+z)
    def B(m,x,y,z,w,d,h):box(m,*p(x,y,z),w,d,h)
    # Setback curved steel arms/end supports and rail under slats.
    for x in (-.76,.76):
        for yy in (-.25,.25):B('darkMetal',x,yy,.028,.16,.13,.056)
        chain('darkMetal',[p(x,-.25,.03),p(x,-.21,.18),p(x,-.12,.41),p(x,.15,.41),p(x,.25,.15),p(x,.25,.03)],.029,12)
        chain('darkMetal',[p(x,-.24,.40),p(x,-.27,.55),p(x,-.21,.62),p(x,.11,.62),p(x,.22,.56)],.025,12)
        chain('darkMetal',[p(x,.14,.42),p(x,.18,.60),p(x,.22,.81),p(x,.27,.87)],.024,10)
        for y in(-.13,.13):rod('darkMetal',p(x,y,.10),p(x,y,.41),.018,7)
    for y in (-.20,.0,.20):rod('iron',p(-.78,y,.407),p(.78,y,.407),.02,8)
    # Softly rounded painted timber slats rendered as separate real pieces; realistic gaps.
    for j in range(6):B('bench',0,-.225+j*.087,.46,1.91,.068,.054)
    for j in range(5):B('oak',0,.235+j*.012,.595+j*.066,1.91,.044,.052)
    for x in (-.76,.76):
        for j in range(6):rod('tin',p(x,-.225+j*.087,.489),p(x,-.225+j*.087,.500),.012,7)
    box('collision',u,v+sign*.0,ground+.458,1.91,.51,.085,part='Furniture_Collision')
_fp_bench(25.85,190.58,-1)
_fp_bench(34.76,190.77,-1)
_fp_bench(35.82,214.4,1,.065)
# Dark tapered refuse basket visible next to nearest bench in the 2025 photo.
_u,_v=35.82-1.30,214.4
lathe('darkMetal',_u,_v,[(.065,.16),(.12,.19),(.76,.252),(.80,.258)],16)
lathe('bench',_u,_v,[(.79,.258),(.84,.262),(.85,.225)],16)
lathe('iron',_u,_v,[(.83,.222),(.88,.223),(.89,.18)],16)
for q in range(13):
    a=q*tau/13
    rod('iron',(_u+.188*cos(a),_v+.188*sin(a),.13),(_u+.248*cos(a),_v+.248*sin(a),.76),.008,6)
box('collision',_u,_v,.46,.39,.39,.79,part='Furniture_Collision')

# Pavilion source dimensions measured from satellite; front facade +v is the one
# visible from Kuzbassky street in the 2025 zoom. Detailed sign is not copied bitmap.
group='ParkDetails'

def _fp_text_north(text0,cx,y,z,w,h,mat='cream'):
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
    if not Path(fontpath).exists():fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    if not Path(fontpath).exists():fontpath='/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf'
    font=bpy.data.fonts.load(fontpath,check_existing=True)
    cu=bpy.data.curves.new('temporary north facade type','FONT');cu.font=font;cu.body=text0;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.004
    ob=bpy.data.objects.new('temporary north facade type',cu);bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.update();tmp=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=tmp.to_mesh()
    if me.vertices:
       vs=[q.co.copy() for q in me.vertices];x0=min(q.x for q in vs);x1=max(q.x for q in vs);z0=min(q.y for q in vs);z1=max(q.y for q in vs)
       out=[(cx-(q.x-(x0+x1)/2)*w/(x1-x0),y+q.z,z+(q.y-(z0+z1)/2)*h/(z1-z0)) for q in vs]
       me.calc_loop_triangles()
       faces=[]
       for t in me.loop_triangles:
           A,B,C=(Vector(out[i]) for i in t.vertices)
           if (B-A).cross(C-A).length>2e-8:faces.append(tuple(t.vertices))
       add(mat,out,faces)
    tmp.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True)


def _fp_kiosk_shell(cx,cy,w,d,ybase,h,mat,door=None):
    # Base geometry with actual recessed doorway north, no coplanar wall across the door.
    T=ybase+h;wn=cy+d/2
    box('concrete',cx,cy,ybase+.043,w,d,.086)
    # back and side panels provide opaque safe silhouette, independent front opening.
    box(mat,cx,cy-d/2+.08,ybase+h/2,w,.16,h)
    for x in (cx-w/2+.08,cx+w/2-.08):box(mat,x,cy,ybase+h/2,.16,d-.32,h)
    L=cx-w/2;R=cx+w/2
    if door is None:box(mat,cx,wn-.08,ybase+h/2,w,.16,h)
    else:
        a,b,doorTop=door
        for x0,x1 in ((L,a),(b,R)):
            if x1>x0:box(mat,(x0+x1)/2,wn-.08,ybase+h/2,x1-x0,.16,h)
        box(mat,(a+b)/2,wn-.08,(doorTop+T)/2,b-a,.16,T-doorTop)
        box('darkMetal',(a+b)/2,wn-.122,(doorTop+ybase+.10)/2,b-a-.035,.13,doorTop-ybase-.10)
        # jambs and handle sit at recessed plane, not across the whole front.
        for x in (a+.04,b-.04):box('iron',x,wn+.004,(doorTop+ybase+.10)/2,.08,.075,doorTop-ybase-.10)
        box('iron',(a+b)/2,wn+.005,doorTop-.04,b-a,.09,.08)
        box('tin',(a+b)/2+.36,wn+.038,1.10,.062,.060,.24)
        box('concrete',(a+b)/2,wn+.06,ybase+.06,b-a+.18,.26,.12)
    # Entire closed business footprint uses existing collider. No mismatched duplicate shell.
    box('collision',cx,cy,ybase+h/2,w,d,h,part='Furniture_Collision')


def _fp_rental():
    cx,cy,w,d=4.26,195.5,7.0,9.0;zbase=.065;h=2.79;T=zbase+h;y=cy+d/2
    door=(cx-1.49,cx-.18,zbase+2.05)
    _fp_kiosk_shell(cx,cy,w,d,zbase,h,'concretePale',door)
    # White cassettes with actual square horizontal cladding seams, no wall through door.
    n=8;panelW=w/n;rowH=.49
    for i in range(n):
        A=cx-w/2+i*panelW+.012;B=cx-w/2+(i+1)*panelW-.012
        for j in range(5):
            z0=zbase+.10+j*rowH;z1=min(z0+rowH-.015,zbase+2.40)
            if z1-z0<.03:continue
            spans=[(A,B)]
            if z0<door[2]:
                spans=[]
                if A<door[0]-.035:spans.append((A,min(B,door[0]-.035)))
                if B>door[1]+.035:spans.append((max(A,door[1]+.035),B))
            for a,b in spans:
                if b-a>.025:box('snow',(a+b)/2,y+.016,(z0+z1)/2,b-a,.031,z1-z0)
    # Side and rear matching pale panel cladding, no invented text/store brands.
    for side in (-1,1):
        x=cx+side*(w/2+.012)
        for i in range(10):
            for j in range(5):
                v=cy-d/2+(i+.5)*d/10;zz=zbase+.10+(j+.5)*.454
                box('snow',x,v,zz,.025,d/10-.02,.439)
    for i in range(n):
        for j in range(5):box('snow',cx-w/2+(i+.5)*panelW,cy-d/2-.012,zbase+.10+(j+.5)*.455,panelW-.025,.025,.44)
    # Pale orange frieze, thin steel edge, modest corrugated sheet roof projecting over front.
    box('orange',cx,y+.042,T-.185,w+.035,.083,.37)
    box('concretePale',cx+1.66,y+.089,T-.19,2.43,.014,.26)
    # Unreadable phone/brand retained as quiet original light sign field, no invented characters.
    box('cream',cx+.52,y+.091,T-.19,.18,.018,.23)
    _fp_text_north('СЕТЬ ПРОКАТОВ',cx-1.63,y+.094,T-.191,2.91,.202,'cream')
    for x in (cx-w/2-.052,cx+w/2+.052):box('orange',x,cy,T-.17,.095,d+.10,.35)
    # Slightly pitched corrugation metal plane, red fascia and dark roof edge as photographed.
    roofW=w+.56;roofD=d+.58
    vv=[(cx+a*roofW/2,cy+b*roofD/2,T+.09+(b+1)*.025) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    add('Burgundy',vv,[(0,1,2,3)])
    for j in range(ceil(roofW/.133)+1):
        x=cx-roofW/2+roofW*j/ceil(roofW/.133)
        rod('Burgundy',(x,cy-roofD/2,T+.095),(x,cy+roofD/2,T+.145),.025,7)
    for s in (-1,1):box('orange',cx,cy+s*roofD/2,T+.018,roofW,.09,.18)
    # Recognizable original cyclist line art: large red wheel arc / rider silhouette and
    # bike frame, based solely on visible 2025 facade. No photo texture or fictitious logo.
    y+=.041
    def p(x,z):return (x,y,z)
    def arc(x,z,r,a,b,width=.027):
        chain('redPlay',[p(x+r*cos(radians(a+(b-a)*i/32)),z+r*sin(radians(a+(b-a)*i/32))) for i in range(33)],width,10)
    # Screen-left is positive site-u. Main visible wheel strongly outlined, open arc.
    X=cx+1.90;Z=1.10
    arc(X,Z,.61,52,334,.031)
    arc(cx+.15,.81,.50,230,285,.020) # only visible fragment by jamb
    P=[p(X,1.10),p(cx+.64,1.51),p(cx+.55,1.22),p(cx+1.12,1.30),p(X,1.10)]
    chain('redPlay',P,.022,10)
    chain('redPlay',[p(cx+.78,1.54),p(cx+1.02,1.64),p(cx+1.20,1.74),p(cx+1.12,1.90),p(cx+1.09,2.00)],.034,12)
    chain('redPlay',[p(cx+1.17,1.79),p(cx+.79,1.76),p(cx+.48,1.61)],.030,10)
    chain('redPlay',[p(cx+1.07,1.78),p(cx+.93,1.57),p(cx+.72,1.42)],.030,10)
    rod('redPlay',p(cx+1.13,1.941),p(cx+1.13,2.012),.052,12)
    # thin dark mark/handle on upper portion of bike composition in the visible close view.
    for zz,ww in ((1.85,.27),(1.74,.19)):rod('darkMetal',p(cx+.24,zz),p(cx+.24-ww,zz),.013,8)


def _fp_small_kiosk():
    cx,cy,w,d=1.56,205.16,3.5,5.0;zbase=.065;h=2.48;T=zbase+h;y=cy+d/2
    _fp_kiosk_shell(cx,cy,w,d,zbase,h,'wood',None)
    # Lower black skirting, corner steel mullions, wide flat black fascia and roof.
    box('black',cx,cy,zbase+.10,w+.035,d+.035,.20)
    for su in(-1,1):
        for sv in(-1,1):box('darkMetal',cx+su*(w/2-.03),cy+sv*(d/2-.03),zbase+h/2,.14,.14,h)
    box('black',cx,cy,T+.10,w+.55,d+.48,.37)
    box('darkMetal',cx,cy,T+.30,w+.59,d+.52,.050)
    # Actual closed brown horizontal rolling shutter; dark alternating narrow seams and guides.
    shutterCenter=cx+.58;shutterW=1.91;z0=zbase+.19;z1=T-.26
    box('darkMetal',shutterCenter,y+.022,(z0+z1)/2,shutterW+.14,.045,z1-z0)
    nj=26
    for j in range(nj):
        z=z0+(j+.5)*(z1-z0)/nj
        box('oak',shutterCenter,y+.052,z,shutterW,.045,(z1-z0)/nj-.009)
    for x in (shutterCenter-shutterW/2,shutterCenter+shutterW/2):box('darkMetal',x,y+.064,(z0+z1)/2,.058,.065,z1-z0)
    box('iron',shutterCenter,y+.077,z0+.065,shutterW,.035,.075)
    # Remaining warm horizontal cladding panels, front and both sides, no fictitious brand.
    for i in range(24):
        z=zbase+.19+i*.085
        tx=cx-1.08;tw=.97
        box('bench',tx,y+.021,z,tw,.035,.073)
        for su in(-1,1):box('oak',cx+su*(w/2+.016),cy,z,.038,d-.20,.074)
        box('bench',cx,cy-d/2-.018,z,w-.19,.035,.075)
    # Real unlettered hanging green cup/trapezoidal sign mounted at far fascia corner.
    x=cx-w/2-.19;yy=y+.125;top=T+.105;bot=T-.35
    verts=[(x-.19,yy,top),(x+.19,yy,top),(x+.133,yy,bot),(x-.133,yy,bot)]
    add('snow',verts,[(0,1,2,3)])
    inner=[(x+(a-x)*.78,yy+.018,(top+bot)/2+(z-(top+bot)/2)*.82) for a,_,z in verts]
    add('roof',inner,[(0,1,2,3)])
    rod('darkMetal',(x+.22,yy,top),(cx-w/2+.10,yy,top),.030,8)
_fp_rental();_fp_small_kiosk()

# End of external module. Integration removes ONLY the old Playground geometry and old kiosk
# block; independent play surface, former skating site's circle, flowerbed and all other objects remain.
