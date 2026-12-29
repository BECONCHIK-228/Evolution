"""Current 2024–26 changes following independent Yandex satellite/panoramas:
unfinished brick храм 56Б, removed skate course, replacement play equipment, kiosk footprints.
No speculative finished temple or restored skate ramps."""
# Construction has an exact measured irregular footprint and three eastern apses.
# In 2025 exposed four 2x2 concrete columns considerably above unfinished red masonry.
group='NewChurchSite'
new_outline=[(40.46,172.5),(59.99,172.66),(62.32,171.63),(63.71,170.23),(63.78,168.62),(62.91,167.15),(61.73,166.27),(63.41,165.27),(64.29,163.47),(64.01,161.31),(62.53,159.51),(61.35,158.63),(63.13,157.31),(63.51,155.37),(62.85,153.25),(61.5,152.16),(40.65,152.18)]
new_church_poly=Polygon(new_outline)
surface('soil',rect(12.50,135.65,97.95,182.35),.048)
surface('concretePale',new_church_poly.buffer(.41),.165)
# Main white concrete slab + incomplete red wall, actual arc at west entry.
wallH=8.15
def wallspan(A,B,h=wallH,z0=.16,w=.53,mat='Brick',physics=True):
    ax,ay=A;bx,by=B;L=dist(A,B)
    if L<.02 or h<=z0:return
    nx=-(by-ay)/L*w/2;ny=(bx-ax)/L*w/2
    P=[(ax+nx,ay+ny),(ax-nx,ay-ny),(bx-nx,by-ny),(bx+nx,by+ny)]
    vs=[(u,v,z)for z in(z0,h)for u,v in P]
    fs=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    add(mat,vs,fs)
    if physics:add('collision',vs,fs,part='Construction_Collision')
# genuinely curved apses polygon (short segment chord geometry) and alternating taller unfinished
# courses near square bays; doorway central western arch, incomplete opening.
for i,(A,B) in enumerate(zip(new_outline,new_outline[1:]+new_outline[:1])):
    if i==len(new_outline)-1:
        # west segment roughly x=40.5, v152–172. entrance arch 4.65m wide.
        W=162.35;g0=W-2.27;g1=W+2.27
        def at(y):
            t=(y-A[1])/(B[1]-A[1]);return (A[0]+(B[0]-A[0])*t,y)
        wallspan(A,at(g0),wallH);wallspan(at(g1),B,wallH)
        # narrow rings of arch bricks following semicircle around genuine passage.
        x=(A[0]+B[0])/2;spring=3.48;r=2.27;segments=29
        prev=None
        for j in range(segments):
            a=pi*j/segments;b=pi*(j+1)/segments;y0=W-r*cos(a);y1=W-r*cos(b);zA=spring+r*sin(a);zB=spring+r*sin(b)
            if y1-y0>.015:
                # masonry spandrel only ABOVE arch curve, clear rectangular lower opening
                verts=[(x+d,y,z)for d in(-.265,.265)for y,z in[(y0,zA),(y1,zB),(y1,wallH),(y0,wallH)]]
                fs=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
                add('Brick',verts,fs)
                add('collision',verts,fs,part='Construction_Collision')
        continue
    L=dist(A,B)
    if L>8:
        # Long square wall openings observed in side elevations; retain incomplete masonry,
        # no cathedral windows, arches/dome ornament without photo evidence.
        U=(B[0]-A[0])/L;V=(B[1]-A[1])/L
        intervals=[(L*.24,L*.24+1.25),(L*.54,L*.54+1.25),(L*.78,L*.78+1.25)]
        prev=0
        for s0,s1 in intervals:
            if s1>L-.4:continue
            aa=(A[0]+U*prev,A[1]+V*prev);bb=(A[0]+U*s0,A[1]+V*s0);cc=(A[0]+U*s1,A[1]+V*s1)
            wallspan(aa,bb,wallH)
            wallspan(bb,cc,2.1);wallspan(bb,cc,wallH,5.25)
            prev=s1
        wallspan((A[0]+U*prev,A[1]+V*prev),B,wallH)
    else:wallspan(A,B,wallH-rv(0,.27))
cols=[(46.65,166.45),(54.66,166.38),(46.58,158.44),(54.56,158.44)]
for u,v in cols:
    box('concretePale',u,v,.44,1.53,1.53,.55)
    box('concretePale',u,v,8.35,.93,.93,16.3)
    box('concretePale',u,v,16.73,1.68,1.68,.37)
    box('concretePale',u,v,16.97,1.52,1.52,.11)
    for k in range(1,8):
        box('concrete',u,v,k*2.08,.937,.937,.017)
    box('collision',u,v,8.25,.93,.93,16.5,part='Construction_Collision')
# pallets/boards visible satellite: distinguish repeated realistic bricks/wood; no workers or cranes.
def pallet(u,v,w=1.2,d=.9,h=.72):
    for x in(-.43,0,.43):box('oak',u+x,v,.107,.095,d,.12)
    for i in range(7):box('oak',u,v-d/2+(i+.5)*d/7,.18,w,.085,.045)
    box('Brick',u,v,.21+h/2,w-.08,d-.08,h)
    for j in range(4):box('stone',u-w/2+.065+j*(w-.13)/3,v,.24+h/2,.016,d-.04,h+.05)
for u,v,n in[(23.9,153.7,7),(29.3,166.5,6),(74.2,159.8,8),(80.5,167.3,5),(38.0,176.4,3)]:
    for j in range(n):
        xx=u+(j%3)*1.38;yy=v+(j//3)*1.06
        pallet(xx,yy,1.18,.88,rv(.53,.87))
for i in range(12):box('oak',58.3,169.5,.20+i*.025,3.8,.66,.026)
# 2024 removal of skate/pumptrack confirmed by municipality. Former flat asphalt ring remains
# visible in satellite, painted 3.8m radius, no equipment/obstructions.
group='ParkDetails'
for i in range(90):
    a=tau*i/90;b=tau*(i+1)/90
    xx,yy=50.83,202.71
    pts=[(xx+cos(a)*r,yy+sin(a)*r,.097)for r in(3.75,3.85)]+[(xx+cos(b)*r,yy+sin(b)*r,.097)for r in(3.85,3.75)]
    add('cream',pts,[(0,1,2,3)])
# circular flower bed at north documented color bands, warm marigolds, no invented object.
cx,cy=6.36,228.75
surface('soil',Point(cx,cy).buffer(1.7,quad_segs=32),.077)
for rad,mat,N in[(.36,'yellow',14),(.76,'orange',31),(1.19,'bud',42),(1.54,'yellow',49)]:
    for j in range(N):
        a=tau*j/N;x=cx+cos(a)*rad;y=cy+sin(a)*rad;h=rv(.20,.34)
        rod('foliage',(x,y,.08),(x,y,h),.012,5)
        lathe(mat,x,y,[(h,.045),(h+.035,.071),(h+.06,.036)],8)
# Independently photo-matched playground and rental pavilions; no duplicate old elements.
exec(compile((Path(__file__).parent/'pavilions_play_upgrade.py').read_text(),'pavilions_play_upgrade.py','exec'),globals())
