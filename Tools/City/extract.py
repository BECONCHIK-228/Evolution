"""Extract a small, attribution-preserving OSM subset from a regional PBF."""
import json, sys, math
from pathlib import Path
import osmium as osm
from shapely import wkb, ops, make_valid
from shapely.geometry import box, mapping, LineString
from shapely.affinity import affine_transform

# X east, Z north. Local projection around Rudnichny.
LON, LAT = 86.106, 55.387
DX, DZ = 111320 * math.cos(math.radians(LAT)), 111320
EXTENT = [-6000,-4650,6000,7350]
BOUNDS = box(*EXTENT)
ROADS = {'motorway','trunk','primary','secondary','tertiary','unclassified','residential','service',
         'living_street','pedestrian','footway','path','cycleway','steps','track'}
KEEP = {'surface','width','layer','tunnel','sidewalk','sidewalk:left','sidewalk:right','sidewalk:both','shoulder','shoulder:left','shoulder:right','ref','building','building:levels','height','highway','name','lanes','bridge','oneway','water','natural','landuse','leisure','addr:street'}
def local(x,y):
    return ((x-LON)*DX,(y-LAT)*DZ)

def main(src, dest):
    factory = osm.geom.WKBFactory()
    fp = osm.FileProcessor(src).with_locations('sparse_mem_array').with_areas()
    fp.with_filter(osm.filter.EntityFilter(osm.osm.WAY | osm.osm.AREA))
    fp.with_filter(osm.filter.KeyFilter('man_made','railway','highway','natural','building','landuse','leisure','water'))
    output=[]
    bridges={}
    for f in fp:
        t=f.tags
        if f.is_way():
            if f.id in (369587086,374798338,76922944,321889722):
                bridges[str(f.id)]=[local(n.lon,n.lat) for n in f.nodes]
                continue
            if t.get('highway','').replace('_link','') not in ROADS or t.get('area')=='yes': continue
            if len(f.nodes)<2 or not f.nodes[0].location.valid(): continue
            x,y=local(f.nodes[0].lon,f.nodes[0].lat)
            if abs(x)>7500 or abs(y)>9000: continue
            g=LineString([local(n.lon,n.lat) for n in f.nodes if n.location.valid()])
            kind='road'
        else:
            if 'building' in t and t['building']!='no': kind='building'
            elif t.get('natural')=='water' or 'water' in t: kind='water'
            elif t.get('natural') in ('wood','scrub','grassland') or t.get('landuse') in ('forest','grass','meadow','recreation_ground') or t.get('leisure') in ('park','garden'): kind='park'
            else: continue
            ring=next(iter(f.outer_rings()),None)
            if ring is None: continue
            x,y=local(ring[0].lon,ring[0].lat)
            if kind=='building' and (abs(x)>6500 or abs(y)>7850): continue
            if kind!='water' and (abs(x)>16000 or abs(y)>16000): continue
            try: g=wkb.loads(factory.create_multipolygon(f),hex=True)
            except RuntimeError: continue
            g=affine_transform(g,[DX,0,0,DZ,-LON*DX,-LAT*DZ])
        if not g.intersects(BOUNDS): continue
        if not g.is_valid: g=make_valid(g)
        g=g.intersection(BOUNDS)
        if g.is_empty: continue
        output.append(dict(kind=kind,id=f.id,tags={k:v for k,v in t if k in KEEP},geometry=mapping(g)))
    stops=[]
    for n in osm.FileProcessor(src,osm.osm.NODE).with_filter(osm.filter.TagFilter(('highway','bus_stop'))):
        x,z=local(n.location.lon,n.location.lat)
        if EXTENT[0]<x<EXTENT[2] and EXTENT[1]<z<EXTENT[3]:
            stops.append(dict(x=round(x,2),z=round(z,2),name=n.tags.get('name',''),id=n.id))
    data=dict(bridges=bridges,stops=stops,source='© OpenStreetMap contributors, ODbL 1.0',timestamp=fp.header.get('osmosis_replication_timestamp'),
              extent=EXTENT,origin=[LON,LAT],items=output)
    Path(dest).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    print(data['timestamp'],len(output),'features')
if __name__=='__main__': main(*sys.argv[1:])
