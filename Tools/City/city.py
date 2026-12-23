"""Bake the playable district. Coordinates are Unity metres (+X east, +Z north)."""
from collections import defaultdict, Counter
from pathlib import Path
from roadways import FOOT, MAJOR, CLEARANCE, connections, margins, loose
from shapely.ops import substring
import math, json, struct, random, re, sys
import numpy as np
from mapbox_earcut import triangulate_float64
from shapely.geometry import shape, Point, LineString, box, Polygon
from shapely.ops import unary_union
from shapely import contains_xy, prepare, STRtree
from shapely.geometry.polygon import orient

ROOT=Path(__file__).resolve().parents[2]
RES=ROOT/'Game/Assets/Resources'
LAND,WOOD,WATER,ASPHALT,PATH,BRIDGE,ROOF,HOME,WINDOW,TREE,TRUNK,MARK=range(12)
COLORS=['a2b579','6f995e','458ba1','535965','b6b0a2','616873','697078','e1cfae','e6d5bd','56854c','6b5648','e9e3cb']
FACADES=['d4c8ad','d5ae8a','d9c5b4','ba8871','d9d4c6','bcbfc0','e0b770','c19b86']
PINES=['345f49','457951','40725a','578345','658c49','4b7843']
SHADE=12
COLORS.append('53744d')
TILE=300
def parts(g,kind='Polygon'):
    if g.is_empty: return
    if g.geom_type==kind: yield g
    elif hasattr(g,'geoms'):
        for sub in g.geoms: yield from parts(sub,kind)
def color(hexcode,light=1):
    return tuple(min(255,round(c*light)) for c in bytes.fromhex(hexcode))
def triangulate(g):
    rings=[np.asarray(r.coords,dtype=np.float64)[:-1] for r in [g.exterior,*g.interiors]]
    vs=np.concatenate(rings)
    idx=triangulate_float64(vs,np.cumsum(list(map(len,rings)),dtype=np.uint32)).reshape(-1,3)
    return vs,idx
def width(t):
    typ=t.get('highway','').replace('_link','')
    if re.fullmatch(r'\d+(?:\.\d+)?',t.get('width','')):
        if .6<=float(t['width'])<=25:return float(t['width'])
    w={'motorway':10,'trunk':9,'primary':9,'secondary':8,'tertiary':7,'residential':5.7,'unclassified':5,'service':3.7,'pedestrian':3.5,'track':3}.get(typ,2.1)
    if t['highway'].endswith('_link'):w=4.5
    if t.get('lanes','').isdigit(): w=max(w,int(t['lanes'])*3.35+0.9)
    return w
def bridge(f):
    t=f['tags']
    return t.get('bridge','no')!='no'
def load(path):
    d=json.loads(Path(path).read_text(encoding='utf-8'))
    for f in d['items']: f['geom']=shape(f.pop('geometry'))
    return d

class Mesh:
    def __init__(self,relief=None):
        self.relief=relief
        self.base=None
        self.v=bytearray()
        self.t=bytearray()
    def vertex(self,x,y,z,c,k,u=0,v=0):
        if self.relief:
            y+=self.relief.height(x,z) if self.base is None else self.base(x,z) if callable(self.base) else self.base
        self.v+=struct.pack('<fffBBBBff',x,y,z,*c,k,u,v)
    def tri(self,a,b,c): self.t+=struct.pack('<iii',a,b,c)
    def quad(self,a,b,c,d,rgb,k=HOME,w=0,h=0):
        i=len(self.v)//24
        for p,(u,v) in zip((a,b,c,d),[(0,0),(w,0),(w,h),(0,h)]):
            self.vertex(*p,rgb,k,u,v)
        self.tri(i,i+1,i+2)
        self.tri(i,i+2,i+3)
    def flat(self,poly,y,k,rgb=None):
        pts,faces=triangulate(poly)
        j=len(self.v)//24
        for x,z in pts: self.vertex(x,y,z,rgb or color(COLORS[k]),k)
        # earcut winds CCW in XZ. Reverse it to face positive Y in Unity.
        for a,b,c in faces: self.tri(j+int(a),j+int(c),j+int(b))
    def wall(self,a,b,start,end,rgb,k=HOME,w=0,h=0):
        x,z=a;xx,zz=b
        self.quad((x,start,z),(xx,start,zz),(xx,end,zz),(x,end,z),rgb,k,w,h)

def bake(src,dem):
    from relief import Relief,STEP
    d=load(src)
    tiles=defaultdict(lambda: Mesh(relief))
    base=None
    stats=Counter()
    def tile(x,z,solid=False):
        m=tiles[(math.floor(x/TILE),math.floor(z/TILE),int(solid))]
        m.base=base
        return m
    def column(x,z,y,h,r,paint):
        m=tile(x,z)
        for dx,dz in [(0,r),(r,0)]:
            m.wall((x-dx,z-dz),(x+dx,z+dz),y,h,paint)
    def split_ground(g,y,k,solid=False,rgb=None):
        polys=g if isinstance(g,list) else list(parts(g))
        for piece in relief.cut(polys):
            for p in parts(piece):
                if p.area<1e-6:continue
                x,z=p.centroid.coords[0]
                tile(x,z,solid).flat(p,y,k,rgb)
    def slab(cx,cz,dx,dz,width,depth,base,h,c,k=HOME,solid=False):
        sides=[(cx+dx*x-dz*z,cz+dz*x+dx*z) for x,z in [(-width/2,-depth/2),(-width/2,depth/2),(width/2,depth/2),(width/2,-depth/2)]]
        m=tile(cx,cz,solid)
        for i in range(4):m.wall(sides[i],sides[(i+1)%4],base,h,color(c,1 if i%2 else .8),k)
        m.quad(*[(x,h,z) for x,z in sides],color(c,1.08),k)
    items=d['items']
    water=unary_union([f['geom'] for f in items if f['kind']=='water']).simplify(.4)
    relief=Relief(dem,d["extent"],list(parts(water)),items,RES)
    land=box(*d['extent']).difference(water)
    woods=unary_union([f['geom'] for f in items if f['kind']=='park']).intersection(land).simplify(.55)
    split_ground(land,0,LAND,True)
    split_ground(woods,.016,WOOD)
    split_ground(water,-7.2,WATER)
    from banks import banks
    for p in parts(water):
        if p.area>5e6:
            banks(p,d['extent'],tile,parts,triangulate,stats)
            continue
        for ring in [p.exterior,*p.interiors]:
            corners=LineString(ring).segmentize(12).coords
            for a,b in zip(corners,corners[1:]):tile(*a,True).wall(a,b,-7.5,0,color('817a5d'),16)
    raised,ramps=connections(items)
    furniture=[]
    gravel=[];shoulders=[];low=[];curbs=[]
    lower=STRtree([f['geom'].buffer(width(f['tags'])/2+1.6) for f in items
                   if f['kind']=='road' and not bridge(f)])
    def span(line,w,t,ramp=False):
        nonlocal base
        foot=t['highway'] in FOOT
        radius=w/2+(.18 if foot else .65)
        # Sample the profile every 3 m, meeting the shared terrain at the toe.
        points=line.segmentize(3).coords
        def profile(x,z):
            lift=CLEARANCE
            if ramp:lift*=1-line.project(Point(x,z))/line.length
            return relief.height(x,z)+lift
        base=profile
        strip=line.buffer(radius,quad_segs=3,cap_style=2)
        if not ramp:
            split_ground(strip,-.72,HOME,False,color('525a61'))
            if not foot and line.length<400:
                for s in np.arange(10,line.length-6,24):
                    p=line.interpolate(s)
                    if len(lower.query(p,predicate='intersects')):continue
                    slab(p.x,p.y,1,0,1.8,1.8,-7,-.68,'878785',solid=True)
                    stats['piers']+=1
        if ramp:
            # Split the continuous ribbon across the local tangent.
            from shapely.ops import split
            remaining=strip
            for dist in np.arange(3,line.length,3):
                p,q=line.interpolate(dist),line.interpolate(dist+.1)
                dx,dz=q.x-p.x,q.y-p.y
                scale=2*radius/max(.00001,math.hypot(dx,dz))
                cut=LineString([(p.x-dz*scale,p.y+dx*scale),(p.x+dz*scale,p.y-dx*scale)])
                pieces=list(parts(split(remaining,cut)))
                if len(pieces)!=2:continue
                pieces.sort(key=lambda g:g.distance(Point(line.coords[-1])))
                remaining,section=pieces
                split_ground(section,.1,BRIDGE,True)
            strip=remaining
        split_ground(strip,.1,BRIDGE,True,color('b6b0a2') if foot else None)
        for a,b in zip(points,points[1:]):
            dx,dz=b[0]-a[0],b[1]-a[1]
            length=math.hypot(dx,dz)
            if length<.001:continue
            nx,nz=-dz/length,dx/length
            def offset(p,r):return (p[0]+nx*r,p[1]+nz*r)
            for side in (-radius,radius):
                u,v=offset(a,side),offset(b,side)
                if ramp:
                    top=lambda p:(p[0],.1,p[1])
                    bottom=lambda p:(p[0],relief.height(*p)-profile(*p)-.1,p[1])
                    tile(*a).quad(bottom(u),bottom(v),top(v),top(u),color('817e76'))
                else:tile(*a).wall(u,v,-.72,.1,color('646d73'))
                if not ramp:
                    for p,q in ((u,v),(v,u)):
                        tile(*a,True).wall(p,q,.1,1.08,color('8b959b'))
        if ramp:
            # Cover small angular gaps at the joint with the elevated span.
            split_ground(Point(line.coords[0]).buffer(radius,quad_segs=4),.099,BRIDGE,True)
        base=None
        return line.buffer(radius,quad_segs=3)
    roads=[];homes=[];spawns=[];deck=[];mark=[];walk=[];rows=[];pavements=[];lamps=[];stopways=[];stops=[];shelters=[]
    from kuznetsky import CARRIAGEWAYS,WALKS,crossing,remains
    base=lambda x,z:relief.height(x,z)+CLEARANCE
    deck.append(crossing(d,tile,slab,split_ground))
    base=4.7
    ruins=remains(d['bridges'],tile,slab)
    base=None
    for f in items:
        if f['kind']!='road':continue
        tags=f['tags']; w=width(tags); isbridge=bridge(f)
        for line in parts(f['geom'],'LineString'):
            if line.length<.6:continue
            t=tags['highway']
            foot=t in FOOT
            stats['roads']+=1
            if isbridge:
                stats['footbridges' if foot else 'bridgeCarriageways']+=1
                if tags['bridge']=='viaduct':stats['viaducts']+=1
            if f['id'] in raised:
                if f['id'] not in CARRIAGEWAYS+WALKS:
                    deck.append(span(line,w,tags))
                stats['raisedSpans']+=1
            elif f['id'] in ramps:
                start,end=0,line.length
                for ramp,reverse in ramps[f['id']]:
                    g=span(ramp,w,tags,True)
                    deck.append(g)
                    if reverse:end-=ramp.length
                    else:start+=ramp.length
                if end-start<.6:continue
                line=substring(line,start,end)
            if not foot and t not in ('service','track'):stopways.append((line,w))
            g=line.buffer(w*.5,quad_segs=2)
            high=f['id'] in raised
            if high:base=lambda x,z:relief.height(x,z)+CLEARANCE
            elif isbridge:deck.append(g);low.append(g)
            elif foot:walk.append(g)
            elif loose(tags):gravel.append(g)
            else:roads.append(g)
            avenue=t in ('motorway','trunk','primary','secondary') or tags.get('name')=='улица Серебряный Бор'
            if not foot and not isbridge:
                margins(line,tags,w,pavements,shoulders,curbs,stats,furniture)
            elif foot and not isbridge and t!='steps':
                furniture.append((line.offset_curve(w*.5+.43),False))
            if avenue and not isbridge and 'ref' not in tags:
                for sign in ([-1] if tags.get('oneway')=='yes' else [-1,1]):
                    row=line.offset_curve(sign*(w*.5+6.6))
                    for s in np.arange(6,row.length-4,14):
                        a=row.interpolate(s)
                        rows.append((a.x,a.y))
            if (avenue or t in ('tertiary','residential')) and line.length>21 and not loose(tags):
                for s in np.arange(17,line.length-2,34):
                    a,b=line.interpolate(s),line.interpolate(s+1)
                    nx,nz=b.y-a.y,a.x-b.x
                    x,z=a.x+nx*(w*.5+.45),a.y+nz*(w*.5+.45)
                    if not high and len(lower.query(Point(x,z),predicate='intersects'))>1:continue
                    column(x,z,0,8.35,.115,color('536268'))
                    slab(x,z,1,0,.36,.36,0,.65,'414c51',14)
                    tile(x,z).wall((x,z),(x-2.25*nx,z-2.25*nz),8.22,8.35,color('747b7c'))
                    tile(x,z).wall((x-2*nx,z-2*nz),(x-2.95*nx,z-2.95*nz),8.04,8.27,color('e6dbc0'))
                    lx,lz=x-2.5*nx,z-2.5*nz
                    slab(lx,lz,nx,nz,1.17,.48,8.19,8.36,'46545b',14)
                    slab(lx,lz,nx,nz,1.04,.39,8.04,8.2,'ffedc5',13)
                    tile(x,z).quad(*[(lx+nx*u-nz*v,8.04,lz+nz*u+nx*v)
                                     for u,v in [(-.52,-.195),(.52,-.195),(.52,.195),(-.52,.195)]],color('ffedc5'),13)
                    lamps.append(dict(lift=CLEARANCE if high else 0,x=round(lx,2),z=round(lz,2)))
                    stats['lamps']+=1
                if high and line.length>400 and f['id'] not in CARRIAGEWAYS:
                    for s in np.arange(145,line.length-120,36):
                        a=line.interpolate(s)
                        a2=line.interpolate(s+1)
                        nx,nz=a2.y-a.y,a.x-a2.x
                        for q in (-3.15,3.15):
                            column(a.x+q*nx,a.y+q*nz,-15,-.05,1.35,color('939793'))
                        tile(a.x,a.y).wall((a.x-5*nx,a.y-5*nz),(a.x+5*nx,a.y+5*nz),-2.1,-.12,color('838987'))
            stripes=[]
            if w>=7 and not foot and not loose(tags):
                nlanes=int(tags.get('lanes','2')) if tags.get('lanes','2').isdigit() else 2
                for j in range(1,nlanes):
                    stripe=line.offset_curve(w*(j/nlanes-.5)) if j*2!=nlanes else line
                    for s in np.arange(2,stripe.length-2,9):
                        a,b=stripe.interpolate(s),stripe.interpolate(s+3.6)
                        stripes.append(LineString([a,b]).buffer(.10,cap_style=2))
                if avenue or t in MAJOR and "ref" in tags:
                    for side in (-1,1):
                        edge=line.offset_curve(side*(w*.5-.4))
                        stripes.append(edge.buffer(.1,cap_style=2))
            if high:split_ground(stripes,.122,MARK)
            else:mark.extend(stripes)
            base=None
    print('Road profiles ready',stats,flush=True)
    road=unary_union(roads)
    mapped=unary_union(walk)
    paths=mapped.union(unary_union(pavements).difference(mapped.buffer(1.25,quad_segs=2))).simplify(.08)
    # A raised kerb at the street edge stops where another road joins.
    kerb=unary_union(curbs).difference(road)
    split_ground(kerb,.145,HOME,False,color('c9c4b8'))
    for edge in parts(kerb.boundary,'LineString'):
        pts=edge.segmentize(7).coords
        for a,b in zip(pts,pts[1:]):tile(*a).wall(a,b,0,.145,color('aaa69c'))
    shoulder=unary_union(shoulders).simplify(.13)
    dirt=unary_union(gravel)
    low=unary_union(low)
    deck=unary_union(deck)
    buildings=unary_union([f['geom'] for f in items if f['kind']=='building'])
    free=land.difference(buildings)
    from streetscape import furnish
    furnish(furniture,tile,column,slab,color,lamps,stats,free,road.union(dirt),paths,deck)
    split_ground(shoulder.intersection(free),.029,17,False,color('a49680'))
    split_ground(paths.intersection(free),.04,PATH)
    split_ground(dirt.intersection(land),.052,17,False,color('918371'))
    split_ground(road.intersection(land),.065,ASPHALT)
    split_ground(low,.10,BRIDGE,True)
    split_ground(mark,.122,MARK)
    print('Surfaces ready',flush=True)
    road=unary_union([road,dirt,shoulder])
    for f in items:
        if f['kind']!='building':continue
        tags=f['tags']
        for p in parts(f['geom']):
            if p.area<10:continue
            g=orient(p.simplify(.24),sign=-1)
            x,z=g.centroid.coords[0]
            rng=random.Random(f['id'])
            levels=re.match(r'\d+',tags.get('building:levels',''))
            industrial=tags.get('building') in ('garage','garages','industrial','retail','school','sports_centre','kindergarten')
            n=int(levels[0]) if levels else (1 if g.area<160 or industrial else 2 if g.area<400 else rng.choice([5,9,10]) if x>0 and z>500 else rng.choice([3,5]))
            n=max(1,min(26,n))
            h=3.12*n+(.7 if n>1 else 1.4)
            # A single level for the whole building, with a buried foundation.
            samples=[relief.height(*q) for q in g.exterior.segmentize(12).coords]
            base=max(samples)
            m=tile(x,z,True)
            rgb=rng.choice(FACADES)
            for ring in [g.exterior,*g.interiors]:
                for a,b in zip(ring.coords,ring.coords[1:]):
                    dx=b[0]-a[0];dz=b[1]-a[1];l=math.hypot(dx,dz)
                    if l<.03:continue
                    fac=.78+.21*abs(.78*dx/l+.63*dz/l)
                    m.wall(a,b,min(samples)-base-.35,0,color('777475'))
                    m.wall(a,b,0,h,color(rgb,fac),WINDOW if l>2.7 else HOME,max(1,round(l/3.3)),n)
                    if n>=3 and l>=4:
                        ux,uz=dx/l,dz/l
                        nn=(-uz,ux)
                        # Concrete plinth, roof fascia, drainpipes and accent panels.
                        A=(a[0]+nn[0]*.036,a[1]+nn[1]*.036)
                        B=(b[0]+nn[0]*.036,b[1]+nn[1]*.036)
                        m.wall(A,B,.0,.78,color('777475'))
                        m.wall(A,B,h-.25,h+.11,color('a19e94'))
                        for j in np.arange(2.3,l,18):
                            ex,ez=a[0]+j*ux+nn[0]*.11,a[1]+j*uz+nn[1]*.11
                            column(ex,ez,.6,h,.085,color('7b8587'))
                        if f['id']%3==0:
                            m.wall(A,B,2.77,3.04,color('856450'))
                    if n==1 and g.area<185 and l>2.1:
                        mid=g.representative_point()
                        roof=tile(x,z)
                        if g.area>32:
                            t=len(roof.v)//24
                            for q,y0 in ((a,h),(b,h),((mid.x,mid.y),h+1.85)):
                                roof.vertex(q[0],y0,q[1],color(['884d38','5e7668','555964'][f['id']%3],fac),ROOF)
                            roof.tri(t,t+1,t+2)
                    if n>2 and l>14:
                        # Repeated stairwell entrances and projecting concrete canopies.
                        ux,uz=dx/l,dz/l
                        for span in np.arange(6,l-3,23):
                            ex,ez=a[0]+ux*span,a[1]+uz*span
                            slab(ex-uz*.08,ez+ux*.08,ux,uz,1.65,.18,0,2.38,'354958')
                            slab(ex-uz*.77,ez+ux*.77,ux,uz,2.7,1.7,2.42,2.64,'8c8882')
                            slab(ex-uz*.12,ez+ux*.12,ux,uz,1.06,.22,1.37,2.01,'7194a1')
                            slab(ex-uz*.81,ez+ux*.81,ux,uz,2.85,1.74,0,.19,'797d7d')
                    if n>=5 and l>14:
                        # Recessed-looking stacks of glazed balconies along longer facades.
                        for along in np.arange(4.5,l-1.6,10.2):
                            nx,nz=-dz/l,dx/l
                            x0,z0=a[0]+dx*along/l,a[1]+dz*along/l
                            lx,lz=dx*1.35/l,dz*1.35/l
                            u,v=(x0-lx,z0-lz),(x0+lx,z0+lz)
                            left,right=(u[0]+nx,u[1]+nz),(v[0]+nx,v[1]+nz)
                            m.wall(u,left,3.2,h-.2,color('909795'))
                            m.wall(right,v,3.2,h-.2,color('b7b4a8'))
                            m.wall(left,right,3.2,h-.2,color('a5b1b2'),WINDOW,1,n-1)
                            m.quad((u[0],h-.2,u[1]),(v[0],h-.2,v[1]),(right[0],h-.2,right[1]),(left[0],h-.2,left[1]),color('79796f'),ROOF)
            m.flat(g,h,ROOF,color(rng.choice(['636977','87827c','795c50','6b7777','898c87'])))
            if n>3 and g.area>430:
                # Small rooftop service housing.
                p0=g.representative_point()
                hut=box(p0.x-2,p0.y-1.6,p0.x+2,p0.y+1.6)
                if g.contains(hut):
                    for a,b in zip(hut.exterior.coords,hut.exterior.coords[1:]):
                        m.wall(a,b,h,h+2.55,color('94968b'))
                    m.flat(hut,h+2.55,ROOF)
            homes.append(g)
            stats['buildings']+=1
            if levels:stats['knownLevels']+=1
    base=None
    # Keep vegetation out of mapped buildings, footways, roads and water.
    streets=STRtree([r[0] for r in stopways])
    built=unary_union([road,deck,buildings,water])
    prepare(built)
    for stop in d['stops']:
        pt=Point(stop['x'],stop['z'])
        line,w=stopways[streets.nearest(pt)]
        distance=line.project(pt)
        a,b=line.interpolate(max(0,distance-2)),line.interpolate(min(line.length,distance+2))
        if a.distance(b)<.01:continue
        ux,uz=(b.x-a.x)/a.distance(b),(b.y-a.y)/a.distance(b)
        center=line.interpolate(distance)
        if (pt.x-center.x)*(-uz)+(pt.y-center.y)*ux<0:ux,uz=-ux,-uz
        # The shelter opens toward the nearest mapped road. Do not pave over a house.
        for shift in (0,3,-3,6,-6):
            offset=max(w/2+2.25,pt.distance(center))
            x,z=center.x-uz*offset+ux*shift,center.y+ux*offset+uz*shift
            footprint=Polygon([(x+ux*a-uz*b,z+uz*a+ux*b) for a,b in [(-2.7,-1.2),(2.7,-1.2),(2.7,1.2),(-2.7,1.2)]])
            if not built.intersects(footprint) and not any(g.intersects(footprint) for g in shelters):break
        else:continue
        shelters.append(footprint)
        def panel(off,alt,wide,deep,y0,y1,c,solid=False):
            slab(x+ux*off-uz*alt,z+uz*off+ux*alt,ux,uz,wide,deep,y0,y1,c,HOME,solid)
        panel(0,0,5.4,2.45,.02,.13,'a7a5a0')
        panel(0,.84,4.7,.12,.19,2.56,'537984',True)
        for j in (-1.6,-.81,0,.81,1.6):panel(j,.76,.045,.06,1.06,2.55,'303b48')
        panel(0,.74,4.55,.04,1.51,1.6,'e9b64d')
        panel(1.48,.685,.87,.045,1.28,2.27,'edf0e7')
        panel(1.48,.65,.87,.045,2.04,2.27,'205193')
        for k in range(7):panel(1.48,.65,.72,.03,1.37+k*.09,1.39+k*.09,'6b7074')
        panel(-2.95,-.63,.47,.48,.06,1.03,'384957')
        panel(-2.95,-.63,.51,.51,.8,.86,'c8ad66')
        panel(0,0,5,2.2,2.53,2.77,'236890',True)
        panel(0,-1.1,5,.075,2.55,2.66,'ffbd4f')
        for side in (-2.25,2.25):
            panel(side,0,.12,1.7,.13,2.55,'6c99a2',True)
            panel(side,-.82,.13,.13,.11,2.57,'2c4b60',True)
        panel(0,.3,3.8,.52,.45,.61,'bd8048',True)
        panel(0,.65,3.8,.1,.66,1.09,'c28c54')
        for side in (-1.6,1.6):panel(side,.3,.13,.28,.13,.5,'344355')
        panel(2.45,-1,.1,.1,0,3.42,'647680')
        panel(2.45,-1,.69,.14,2.87,3.73,'1362a7')
        panel(2.45,-1.08,.54,.04,3.06,3.64,'e6eeed')
        panel(2.45,-1.11,.38,.04,3.21,3.39,'253743')
        stops.append(dict(x=round(x,2),z=round(z,2),yaw=round(math.degrees(math.atan2(ux,uz)),2),name=stop['name'] or 'Остановка',id=stop['id']))
    stats['stops']=len(stops)
    blocked=unary_union([road,paths,deck,ruins,*homes,*shelters])
    for g in (blocked,woods,land): prepare(g)
    clearance=blocked.buffer(1.6,quad_segs=1)
    prepare(clearance)
    seeds=[]
    rng=random.Random(7410)
    west,south,east,north=d['extent']
    count=round(82000*(east-west)*(north-south)/9000**2)
    candidates=[(rng.uniform(west+5,east-5),rng.uniform(south+5,north-5)) for _ in range(count)]
    # Mixed understory in the parks and a planted second row on the two priority streets.
    for _ in range(75000):
        x,z=rng.uniform(-1700,2750),rng.uniform(-1800,2750)
        if contains_xy(woods,x,z):candidates.append((x,z))
    for x,z in rows.copy():
        if 160<x<2000 and 900<z<2740:
            candidates.extend((x+rng.uniform(-8,8),z+rng.uniform(-8,8)) for _ in range(3))
    for i,(x,z) in enumerate(candidates+rows):
        forest=contains_xy(woods,x,z)
        if i<count and not forest and rng.random()>.084:continue
        if not contains_xy(land,x,z) or contains_xy(blocked,x,z):continue
        if contains_xy(clearance,x,z):continue
        h=rng.uniform(6,16) if forest else rng.uniform(6,12)
        r=h*rng.uniform(.16,.27)
        kind=rng.choice([0,2,3,3] if forest else [0,0,1,1,2])
        if i>=len(candidates):kind=0 if x>1200 else 1
        if count<=i<len(candidates) and not forest:
            kind=2
            h=rng.uniform(1.35,4.35)
        seeds.append((kind+rng.choice([0,4]),x,z,h/10,rng.random()*360,rng.uniform(.91,1.14)))
        stats['trees']+=1
    # Snap fast travel to real carriageways. Offsets and orientation in local map metres.
    for fid,frac,name in [(1076464671,.4,'Серебряный Бор'),(252258539,.13,'Проспект Шахтёров'),(76922941,.75,'Кузнецкий мост'),(374799117,.65,'Кузбасский мост'),(98234617,.48,'Крутой'),(34085791,.55,'Шахта «Северная»')]:
        ln=next(f['geom'] for f in items if f['kind']=='road' and f['id']==fid)
        a,b=[ln.interpolate(ln.length*frac+i) for i in (0,3)]
        assert (deck if 'мост' in name else land).covers(a)
        assert not any(g.distance(a)<1 for g in homes)
        spawns.append(dict(name=name,lift=CLEARANCE if fid in raised else 0,x=round(a.x,2),z=round(a.y,2),yaw=round(math.degrees(math.atan2(b.x-a.x,b.y-a.y)),2)))
    RES.mkdir(parents=True,exist_ok=True)
    tiles={k:m for k,m in tiles.items() if m.t}
    for name,east in [('Rudnichny',False),('RudnichnyEast',True)]:
        sector={key:m for key,m in tiles.items() if (key[0]>=0)==east}
        with (RES/(name+'.bytes')).open('wb') as out:
            out.write(struct.pack('<4sii',b'PE01',TILE,len(sector)))
            for (i,j,solid),m in sorted(sector.items()):
                out.write(struct.pack('<iiiii',i,j,solid,len(m.v)//24,len(m.t)//4))
                out.write(m.v);out.write(m.t)
                stats['triangles']+=len(m.t)//12
    from trees import bake_forest
    bake_forest(seeds)
    meta=dict(patches=relief.ids,offsets=relief.offsets,step=STEP,heights=sum(relief.grid,[]),spawns=spawns,stats=stats,lamps=lamps,stops=stops,source=d['source'],timestamp=d['timestamp'],extent=d['extent'],origin=d['origin'])
    (RES/'District.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(stats,spawns)
if __name__=='__main__':bake(*sys.argv[1:])
