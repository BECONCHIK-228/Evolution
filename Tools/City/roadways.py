"""OSM street cross sections and connections between grade-separated ways."""
from collections import defaultdict
from shapely import STRtree
from shapely.geometry import Point
from shapely.ops import substring

FOOT={'path','steps','footway','cycleway','pedestrian'}
MAJOR={'motorway','trunk','primary','secondary','tertiary'}
LOOSE={'gravel','ground','unpaved','compacted','grass','dirt','pebblestone','sand'}
CLEARANCE=6.4

def loose(t):
    return t.get('surface') in LOOSE or ('surface' not in t and t['highway'] in ('track','path'))

def sides(t,key,default):
    value=t.get(key+':both',t.get(key))
    for sign,side in ((1,'left'),(-1,'right')):
        enabled=sign in default if value is None else value in ('yes','both',side)
        if t.get(key+':'+side,'yes' if enabled else 'no')=='yes':
            yield sign

def margins(line,t,w,walks,shoulders,curbs,stats,furniture):
    road=t['highway']
    main=road.removesuffix('_link')
    if main not in MAJOR and road not in ('residential','unclassified','living_street'):return
    route='ref' in t or main in ('motorway','trunk') or road.endswith('_link')
    outer=(-1,) if t.get('oneway')=='yes' else (-1,1)
    urban=not route and not loose(t) and (main in MAJOR or t.get('name')=='улица Серебряный Бор')
    sidewalk=set(sides(t,'sidewalk',outer if urban else ()))
    for sign in sorted(sidewalk):
        radius=1.15 if main in MAJOR else .9
        edge=line.offset_curve(sign*(w/2+radius+1.25))
        if main in ('primary','secondary'):
            curbs.append(line.offset_curve(sign*(w/2+.11)).buffer(.1,cap_style=2))
        furniture.append((line.offset_curve(sign*(w/2+2*radius+1.65)),False))
        if main in MAJOR:
            furniture.append((line.offset_curve(sign*(w/2+.84)),True))
        walks.append(edge.buffer(radius,quad_segs=2))
        stats['sidewalkSegments']+=1
    for sign in sides(t,'shoulder',outer):
        if sign in sidewalk:continue
        depth=1.9 if route else 1.15 if main in MAJOR else .65
        edge=line.offset_curve(sign*(w/2+depth/2))
        if route:
            furniture.append((line.offset_curve(sign*(w/2+depth-.2)),True))
        shoulders.append(edge.buffer(depth/2+.04,quad_segs=2))
        stats['shoulderSegments']+=1

def connections(items):
    roads=[f for f in items if f['kind']=='road']
    tree=STRtree([f['geom'] for f in roads])
    raised={}
    ramps=defaultdict(list)
    for f in roads:
        t=f['tags']
        if t.get('bridge','no')=='no':continue
        line=f['geom']
        if t['bridge']!='viaduct' and not len(tree.query(line,predicate='crosses')):continue
        raised[f['id']]=line
        for end in (line.coords[0],line.coords[-1]):
            p=Point(end)
            for i in tree.query(p,predicate='intersects'):
                other=roads[i]
                g=other['geom']
                if other==f or g.geom_type!='LineString':continue
                if (other['tags']['highway'] in FOOT)!=(t['highway'] in FOOT):continue
                if end not in (g.coords[0],g.coords[-1]):continue
                # Follow the actual adjoining way, including stairs at footbridges.
                length=min(g.length,35 if t['highway'] in FOOT else 85)
                reverse=end==g.coords[-1]
                ramp=substring(g,g.length if reverse else 0,g.length-length if reverse else length)
                ramps[other['id']].append((ramp,reverse))
    return raised,ramps
