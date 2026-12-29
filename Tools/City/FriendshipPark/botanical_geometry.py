"""High-density 3-D branch/crown geometry. Uses original two 2048px branch motifs in one
4096x2048 alpha atlas, not tree sprites. Branch plane sizes and orientations vary per crown.
Mesh sectors provide separate near/far LOD, physical trunks only."""
tree_report=[];veg_rng=random.Random(560107)
def rv(a,b):return veg_rng.uniform(a,b)
def sector(u,v):return f'{int((u+50)//24):02d}_{int((v-58)//24):02d}'
def branchcard(part,a,b,width,pine=True,roll=0,crop=None):
    a=Vector(a);b=Vector(b);d=b-a
    if d.length<.05:return
    q=d.normalized()
    # Broad radial card, then tilted about its branch direction rather than billboards
    # facing camera. The lower texture edge includes the transparent root margin.
    w=q.cross(Vector((0,0,1)))
    if w.length<.08:w=q.cross(Vector((1,0,0)))
    w.normalize()
    if roll:w=Matrix.Rotation(roll,3,q)@w
    start=a-d*.08;end=b+d*.03
    pts=[start-w*width*.5,start+w*width*.5,end+w*width*.5,end-w*width*.5]
    off=.5 if pine else 0
    u0,v0,u1,v1=crop if crop is not None else (off+.001,.001,off+.499,.999)
    add('Branches',pts,[(0,1,2,3)],uv=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)],part=part)
def pine_tree(u,v,h,r,ground_z=.066):
    key=sector(u,v);hi='VegHi_'+key;lo='VegLow_'+key
    lean=(rv(-.10,.10),rv(-.10,.10));base=(u,v,ground_z);top=(u+lean[0],v+lean[1],ground_z+h)
    br=max(.045,h*.018)
    # Root flare, proper taper and a lightly curved trunk. Physics one simpler cylinder.
    for part in(hi,lo):
        P=[base,(u,v,ground_z+h*.22),(u+lean[0]*.45,v+lean[1]*.45,ground_z+h*.62),top]
        for j,(A,B) in enumerate(zip(P,P[1:])):rod('pineBark',A,B,br*[1.25,1,.51][j],9 if part==hi else 6,br*[.99,.51,.025][j],part=part)
    rod('collision',base,(u,v,ground_z+h*.87),br*.99,8,br*.43,part='Trunk_Collision')
    rings=12
    for j in range(rings):
        t=.105+j*.067;z=ground_z+h*t;n=(7 if j<7 else 5);phase=rv(0,tau)
        reach=r*(1-t)**.73*rv(.86,1.23)
        for k in range(n):
            angle=phase+k*tau/n+rv(-.22,.22);a=Vector((u,v,z+rv(-.12,.13)));D=Vector((cos(angle),sin(angle),0))
            b=a+D*reach+Vector((0,0,h*.012*(j-3)+rv(-.22,.17)))
            if j<6:rod('pineBark',a,b,max(.012,br*.31*(1-t)),6,.006,part=hi)
            # Multiple actual branch plates along tapered radial wood. Side shoots
            # forma rounded triangular crown even from directly above.
            branchcard(hi,a+D*.10,b,reach*rv(.43,.64)*.68,True,rv(-.63,.63))
            branchcard(hi,a+D*(reach*.20),a+D*(reach*.92)+Vector((0,0,reach*.13)),reach*.31,True,rv(.58,1.10))
            branchcard(hi,a+D*(reach*.45),b+Vector((0,0,reach*.14)),reach*.25,True,rv(-1.05,1.05))
            for sign in(-1,1):
                q=angle+sign*rv(.38,.60);start=a+D*(reach*.33);end=start+Vector((cos(q)*reach*.66,sin(q)*reach*.66,reach*.12))
                branchcard(hi,start,end,reach*.31,True,rv(-.84,.84))
            # Fine three-dimensional outer needle shoots. Each samples the original
            # pine motif's top tuft with no flat oversized repeating fan. Geometry
            # is deterministic; does not consume any placement RNG or change stems.
            for i in range(5):
                t=.23+i*.15;side=-1 if (i+k+j)%2 else 1
                theta=angle+side*(.42+.09*(i%3));q=a+D*(reach*t)+Vector((0,0,.03*side))
                vec=Vector((cos(theta),sin(theta),.19+.03*(i%2)))
                end=q+vec*(reach*(.32-.025*(i%3)))
                crop=(.61 if i%2 else .72,.53,.80 if i%2 else .90,.99)
                branchcard(hi,q,end,reach*.19,True,side*(.50+.14*(i%3)),crop)
            # lower level is still independent 3-D whorls, not a single crossed quad.
            if k%2==0:
                branchcard(lo,a,b,reach*.72,True,rv(-.28,.28))
                branchcard(lo,a+D*(reach*.13),a+D*(reach*.94)+Vector((0,0,reach*.28)),reach*.56,True,rv(.60,1.05))
    for k in range(6):
        a=k*tau/6; leader=k in (0,3)
        q=(u+lean[0]*.9+cos(a)*r*.012,v+lean[1]*.9+sin(a)*r*.012,ground_z+h*(.862+.009*(k%3)))
        spread=(.014 if leader else (.13+.032*(k%2)))*r
        tip=(u+lean[0]+cos(a)*spread,v+lean[1]+sin(a)*spread,ground_z+h*(1.0 if leader else (.930+.014*(k%3))))
        branchcard(hi,q,tip,r*(.085 if leader else .142),True,rv(-.9,.9))
        if k%2==0:branchcard(lo,q,tip,r*(.11 if leader else .165),True,rv(-.7,.7))
    tree_report.append({'kind':'pine','site':[u,v],'height':h,'radius':r,'sector':key})
def leafy_tree(u,v,h,r,ground_z=.066):
    key=sector(u,v);hi='VegHi_'+key;lo='VegLow_'+key;base=Vector((u,v,ground_z));head=base+Vector((rv(-.12,.12),rv(-.12,.12),h*.75));br=max(.04,h*.021)
    for part in(hi,lo):rod('bark',base,head,br,9 if part==hi else 6,br*.18,part=part)
    rod('collision',base,base+Vector((0,0,h*.74)),br*.92,8,br*.2,part='Trunk_Collision')
    for j in range(4):
        t=.34+j*.15;z=ground_z+h*t;phase=rv(0,tau)
        ring_r=r*sqrt(max(.15,1-((t-.72)/.46)**2))
        for k in range(9):
            a=phase+k*tau/9;D=Vector((cos(a),sin(a),0));root=Vector((u,v,z - h*.09));tip=root+D*ring_r+Vector((0,0,h*.15))
            rod('bark',root,tip,.019,6,.007,part=hi)
            branchcard(hi,root+D*ring_r*.25,tip,ring_r*.90,False,rv(-.8,.8))
            for i in range(3):
                q=a+(i-1)*.52;start=root+D*ring_r*.46
                end=start+Vector((cos(q)*ring_r*.70,sin(q)*ring_r*.70,h*rv(.12,.22)))
                branchcard(hi,start,end,ring_r*.65,False,rv(-1.25,1.25))
            if k%2==0:
                branchcard(lo,root,tip,ring_r*1.2,False,rv(-.65,.65))
                branchcard(lo,root+D*ring_r*.4,tip+Vector((0,0,h*.10)),ring_r*.80,False,rv(.7,1.3))
    tree_report.append({'kind':'deciduous','site':[u,v],'height':h,'radius':r,'sector':key})
def leaf_skin(part,p,angle,ln,wide,shade):
    D=Vector((cos(angle),sin(angle),rv(-.20,.20))).normalized()
    S=D.cross(Vector((0,0,1))).normalized()
    H=D.cross(S).normalized()
    P=[p,p+D*ln*.31+S*wide*.52,p+D*ln*.66+S*wide*.38,p+D*ln,
       p+D*ln*.66-S*wide*.38,p+D*ln*.31-S*wide*.52,p+D*ln*.48+H*wide*.20]
    add(shade,P,[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)],part=part)
def shrub(u,v,h,r,z0=.062,clipped=True):
    key=sector(u,v);hi='VegHi_'+key;lo='VegLow_'+key
    base=Vector((u,v,z0));rod('bark',base,base+Vector((0,0,h*.62)),.026,6,.009,part=hi)
    # Twigs fill the body from ground near the root to outer clipped canopy; real
    # cards dispersed across the volume, not all converging to the same point.
    N=64
    for j in range(N):
        a=rv(0,tau);t=rv(.20,.80);rl=r*sqrt(max(.28,1-((t-.52)/.67)**2))
        frac=rv(.48,.92);P=Vector((u+cos(a)*rl*frac,v+sin(a)*rl*frac,z0+h*t))
        q=a+rv(-1.1,1.1);D=Vector((cos(q),sin(q),rv(-.55,.55))).normalized()
        A=P-D*rv(.10,.19);B=P+D*rv(.12,.22)
        branchcard(hi,A,B,r*rv(.45,.70)*.74,False,rv(-1.55,1.55))
        # Small independent leaf-clusters around the same twig (no artificial large fans).
        # No additional random calls; exactly preserves both stem and shrub allocation.
        for k in (-1,1):
            d=Vector((cos(q+k*.80),sin(q+k*.80),.27*k)).normalized()
            center=P+D*.055*k
            branchcard(hi,center-d*.095,center+d*.135,r*.32,False,k*.85)
        if j%3==0:branchcard(lo,A,B,r*.68,False,rv(-1.4,1.4))
    # True individually curved leaf silhouettes near external surface, small and variegated.
    for i in range(58):
        a=rv(0,tau);t=rv(.16,.91);rr=r*sqrt(max(.22,1-((t-.50)/.63)**2))*rv(.83,.99)
        P=Vector((u+cos(a)*rr,v+sin(a)*rr,z0+h*t))
        leaf_skin(hi,P,a+rv(-.9,.9),rv(.052,.085),rv(.023,.042),veg_rng.choice(['foliage','leafLight','foliage','leafDark']))
    # irregular flat top/rounded cap, light exact outer profile.
    for j in range(12):
        a=j*tau/12
        P=Vector((u+cos(a)*r*.43,v+sin(a)*r*.43,z0+h*.84));D=Vector((cos(a),sin(a),rv(-.2,.25)))
        branchcard(hi,P-D*.12,P+D*.18,r*.42,False,rv(-1.3,1.3))
        if j%3==0:branchcard(lo,P-D*.13,P+D*.20,r*.54,False,.4)
# Plant only mapped park lawns, not private adjacent plot or hard surfaces.
used=[]
no_plant=union_all([rect(-.19,202.21,3.31,208.11),rect(.2,190.4,8.35,200.6),play.buffer(.42)])
def canplant(u,v,spacing=2.65,zone=grass):
    p=Point(u,v)
    return zone.buffer(-.44).covers(p) and not no_plant.buffer(.55).covers(p) and all(dist((u,v),q)>spacing for q in used)
# 2022 rows visible from above, 2025 actual mature pine alleys: variable but closely spaced
# four-five metre spruce/young pine rows with some deciduous, no free random filling roads.
for jj,(u0,v0,v1,step) in enumerate([(-25.5,86,232,4.7),(-18.9,82,233,5.1),(-12.2,85,231,4.8),(-6.3,84,232,5.0),(5.18,84,233,4.75),(10.1,83,234,5.65)]):
    k=0;v=v0
    while v<v1:
        u=u0+rv(-.60,.60);vv=v+rv(-.4,.4)
        if canplant(u,vv,3.0):
            if (k+jj*2)%12 in(4,8):leafy_tree(u,vv,rv(3.2,4.5),rv(1.25,1.70))
            else:pine_tree(u,vv,rv(4.0,6.12),rv(1.49,1.98))
            used.append((u,vv))
        k+=1;v+=step+rv(-.35,.35)
# East of main alley north lawn boundary; evidence visible rows but not exact individual stems.
for row,(u,v0,v1,step) in enumerate([(16.9,212,230,5.8),(48.0,213,229,6.8),(68.4,214,231,6.9),(84.2,213,229,6.3)]):
    v=v0
    while v<=v1:
        vv=v+rv(-.4,.4);uu=u+rv(-.5,.5)
        if canplant(uu,vv,3.6):
            leafy_tree(uu,vv,rv(3.5,5.0),rv(1.4,2.0));used.append((uu,vv))
        v+=step
# Precisely observed continuous clipped inner hedge and lower rounded outward row along
# Shakhterov; gaps left at all crosswalk ties and park entrances.
axis=LineString([(-33,82),(-30,94),(-29,159),(-28.5,221),(-29,236)])
for j in range(0,155):
    dist0=1.05*j
    if dist0>axis.length-1.1:break
    P=axis.interpolate(dist0);T=axis.interpolate(min(axis.length,dist0+.2));U=axis.interpolate(max(0,dist0-.2))
    dx=T.x-U.x;dy=T.y-U.y;L=sqrt(dx*dx+dy*dy)
    if L<.001:continue
    for sign in(-1,1):
        gap=min(abs(P.y-y) for y in [82,119.25,159.8,198.2,221.3,235.6])
        if gap<2.8:continue
        # East inner side continuous waist-high flat hedge; outer side actual rounded
        # topiary alternates high spherical shapes with low trimmed connecting box.
        t=2.45 if sign==1 else 3.32
        u=P.x+sign*dy/L*t;v=P.y-sign*dx/L*t
        if sign>0 and not grass.buffer(.12).covers(Point(u,v)):continue
        if sign<0 and (walk.distance(Point(u,v))<.30 or drive.distance(Point(u,v))<.6):continue
        if sign<0:
            high=(j%3==0)
            shrub(u,v,rv(.93,1.08) if high else rv(.44,.55),rv(.66,.79) if high else rv(.61,.67),.048)
        else:shrub(u,v,rv(.70,.84),rv(.67,.77),.065)
# Old church garden: carefully preserve photographed ornamental mature green clusters
# without covering either front stairs or side gate. No plants in the construction site.
for u,v,h,r,kind in [(27.8,76.8,3.1,1.2,0),(27.5,95.5,3.8,1.4,0),(30.9,107.8,3.7,1.4,1),(34.5,111.7,4.2,1.6,1),(43.0,121.4,5.0,2.1,1),(75.2,118.4,4.7,1.9,1),(84.6,128,3.4,1.3,0),(90,110.8,3.5,1.3,0),(109.8,115.5,5.1,1.8,1),(109.7,130.3,4.2,1.8,1),(75.2,81,4.5,1.7,1),(104.5,78.6,4.0,1.5,0)]:
    if green.buffer(-.75).covers(Point(u,v)) and all(dist((u,v),q)>2.7 for q in used):
        (leafy_tree if kind else pine_tree)(u,v,h,r,.085);used.append((u,v))
# small ornamental shrubs at actual planting edges away from walk
for j in range(50):
    u=rv(39.6,81.4);v=rv(108.5,131.2)
    if j%2==0 and green.buffer(-.6).covers(Point(u,v)) and all(dist((u,v),q)>2.3 for q in used):
        shrub(u,v,rv(.55,.88),rv(.44,.65),.085);used.append((u,v))

# A few mature blue/green spruce and ornamental crowns clearly visible in 2026 garden
# behind the memorial and beside the old church. Never in paved yard or flower-bed center.
for u,v,h,r,kind in [(27.3,111.1,3.9,1.6,0),(31.3,116.5,4.7,1.8,0),(40.1,128.8,4.4,1.6,0),
                     (70.1,108.8,3.7,1.5,1),(90.8,126.3,4.9,1.8,0),(110.2,90.8,4.6,1.7,1)]:
    if green.buffer(-.8).covers(Point(u,v)) and all(dist((u,v),q)>2.8 for q in used):
        (leafy_tree if kind else pine_tree)(u,v,h,r,.085);used.append((u,v))
