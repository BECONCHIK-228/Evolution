"""One shared Kuznetsky deck and the disconnected Kommunalny remains."""
import random
from shapely.geometry import LineString, Polygon, Point

CARRIAGEWAYS=(76922941,85041829)
WALKS=(1280534812,1280746683)

def crossing(data,tile,slab,split_ground):
    from city import BRIDGE, HOME, PATH, color
    outlines=data['bridges']
    ways={f['id']:f['geom'] for f in data['items'] if f['kind']=='road'}
    assert all(f['tags']['lanes']=='3' for f in data['items'] if f['id'] in CARRIAGEWAYS and f['kind']=='road')
    # The mapped perimeter follows the centre lines of the outer footways.
    deck=Polygon(outlines['374798338']).buffer(1.55,join_style=2)
    split_ground(deck,.1,BRIDGE,True)
    split_ground(deck,-1.55,HOME,False,color('525961'))
    edge=deck.exterior.segmentize(5).coords
    for a,b in zip(edge,edge[1:]):
        tile(*a).wall(a,b,-1.55,.1,color('a6afb1'))
    for fid,side in zip(WALKS,(1,-1)):
        line=ways[fid]
        split_ground(line.buffer(1.4,cap_style=2).intersection(deck),.17,PATH)
        rail=line.offset_curve(side*1.35).segmentize(4)
        for a,b in zip(rail.coords,rail.coords[1:]):
            for p,q in ((a,b),(b,a)):
                tile(*a,True).wall(p,q,.1,1.14,color('859aa4'))
            tile(*a).wall(a,b,1.14,1.26,color('37688b'))
    tracks=[LineString(outlines[key]) for key in ('76922944','321889722')]
    median=Polygon([*tracks[0].coords,*tracks[1].coords]).buffer(1.53,join_style=2).intersection(deck)
    split_ground(median,.145,HOME,False,color('817b71'))
    for line in tracks:
        for sign in (-1,1):
            steel=line.offset_curve(sign*.762).buffer(.075,cap_style=2)
            split_ground(steel.intersection(deck),.18,HOME,False,color('414649'))
    # Continuous crossheads carry both carriageways and both tram tracks.
    axis=LineString([((a[0]+b[0])/2,(a[1]+b[1])/2)
                     for a,b in zip(tracks[0].coords,reversed(tracks[1].coords))])
    for i in range(10):
        p=axis.interpolate(58+i*58)
        q=axis.interpolate(59+i*58)
        dx,dz=(q.x-p.x)/p.distance(q),(q.y-p.y)/p.distance(q)
        slab(p.x,p.y,-dz,dx,34,3.8,-3,-1.5,'989d99')
        for side in (-10,0,10):
            slab(p.x-dz*side,p.y+dx*side,dx,dz,3.2,3.6,-15,-2.9,'898d88')
    return deck

def remains(outlines,tile,slab):
    from city import HOME, color, parts
    # Ends of the mapped ruin stop short of the banks. Damage is illustrative.
    outline=Polygon(outlines['369587086'])
    corners=outline.exterior.coords
    start=LineString(corners[:2]).centroid
    end=LineString(corners[3:5]).centroid
    length=start.distance(end)
    dx,dz=(end.x-start.x)/length,(end.y-start.y)/length
    def pos(s,r=0):
        return start.x+dx*s-dz*r,start.y+dz*s+dx*r
    rng=random.Random(1952)
    concrete=outline
    for i in range(42):
        s=rng.uniform(0,length)
        r=rng.choice((-7,7,rng.uniform(-5,5)))
        concrete=concrete.difference(Point(pos(s,r)).buffer(rng.uniform(.65,3.6),quad_segs=2))
    for poly in parts(concrete):
        m=tile(*poly.centroid.coords[0])
        m.flat(poly,0,HOME,color('817a6e'))
        m.flat(poly,-.52,HOME,color('544e45'))
        for ring in [poly.exterior,*poly.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                m.wall(a,b,-.52,0,color('aea18b',rng.uniform(.72,1.05)))
    for i in range(10):
        s=length*i/9
        slab(*pos(s),-dz,dx,13.8,3,-13,-1.65,'807767')
        slab(*pos(s),-dz,dx,15,3.5,-2.45,-1.62,'989487')
    for r in (-5.6,-2,2,5.6):
        slab(*pos(length/2,r),dx,dz,length,.52,-1.7,-.51,'63483b')
    for r in (-6.7,6.7):
        for i in range(0,int(length)-4,4):
            a,b=pos(i,r),pos(i+4,r)
            if not concrete.covers(LineString([a,b])) or rng.random()<.2:continue
            slab(*a,dx,dz,.15,.15,0,1,'77513b')
            tile(*a).wall(a,b,.8,.99,color('6f4939'))
    return outline
