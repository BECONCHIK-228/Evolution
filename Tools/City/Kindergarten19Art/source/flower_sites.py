"""Small stylized flowering clusters, using shared SchoolMarigold atlas."""
from pathlib import Path
import math,json
from shapely import Point,from_wkt,set_precision,union_all
from shapely.affinity import scale,translate,rotate
D=Path(__file__).resolve().parents[1];O=D/'output';R=json.load(open(O/'design.json'));G=json.load(open(O/'ownership.json'));grass=from_wkt(R['surfaces']['Grass']);hard=union_all([from_wkt(v) for k,v in R['surfaces'].items() if k!='Grass']);bld=from_wkt(G['buildingLocalWKT']);bed=from_wkt(G['flowerLocalWKT']);plants=R['plants'];sites=[]
cands=[(-19,-36,3.8,1.8,-12),(11,-41,3.4,1.4,16),(-34,-24,3.5,1.6,20),(-39,12,3,1.4,14),(-47,-14,3,1.6,-40),(22,-17,4.0,1.5,0),(26,-31,3.2,1.3,30),(10,-52,3.2,1.5,-8),(-22,38,3,1.5,5),(21,33,3,1.2,20),(-36,-50,3.1,1.5,0),(-6,-64,3,1.4,12)]
for i,(x,z,w,h,ang) in enumerate(cands):
 if len(sites)>=6:break
 e=translate(rotate(scale(Point(0,0).buffer(1,quad_segs=12),w/2,h/2),ang,origin=(0,0)),x,z)
 if not grass.buffer(-.25).covers(e) or bld.distance(e)<.9 or bed.distance(e)<.7 or any(e.distance(Point(*r['localXZ']))<.45 for r in plants) or any(e.distance(q)<1.1 for q in sites):continue
 sites.append(e)
assert len(sites)>=3,len(sites)
soil=set_precision(union_all(sites),.008);R['surfaces']['Soil']=soil.wkt;R['surfaces']['Grass']=set_precision(grass.difference(soil),.008).wkt;R['areaM2']['Soil']=round(soil.area,3);R['areaM2']['Grass']=round(grass.difference(soil).area,3);R['flowerSites']=[e.wkt for e in sites]
json.dump(R,open(O/'design.json','w'));print('flower sites',len(sites),'soil',round(soil.area,2))
