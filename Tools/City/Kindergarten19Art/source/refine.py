"""Visual enrichment only. Do not alter paths, ownership, or actual real-world layout."""
from pathlib import Path
import math,json
from shapely import Point,from_wkt,union_all
D=Path(__file__).resolve().parents[1];O=D/'output';R=json.load(open(O/'design.json'));G=json.load(open(O/'ownership.json'))
grass=from_wkt(R['surfaces']['Grass']);hard=union_all([from_wkt(v) for k,v in R['surfaces'].items() if k!='Grass']);bld=from_wkt(G['buildingLocalWKT']);bed=from_wkt(G['flowerLocalWKT']);cx,cz=R['originWorldXZ'];plants=R['plants']
for i,r in enumerate(plants):
 p=Point(*r['localXZ']);k=r['kind']
 if 'Leafy' in k:r['scale']=round(min(1.48 if 'Wide' in k else 1.57,max(1.0,bld.distance(p)/3.2)),2)
 elif 'PineTall' in k:r['scale']=.91
 elif 'PineYoung' in k:r['scale']=1.04
 else:r['scale']=.82 if i%2 else .94
# Small varied shrub groupings enrich the landscaped spaces near the decorative patio borders.
candidates=[(26,-15),(25,-18),(32,-20),(29,-26),(18,-21),(16,-15),(11,-41),(7,-42),(-1,-42),(-1,-46),(2,-48),(-5,-45),(-17,-34),(-19,-34),(-23,-27),(-33,-23),(-39,-17),(-44,-8),(-48,-14),(-37,5),(-35,14),(-19,35),(-24,38),(11,34),(15,35),(22,32),(29,25),(34,22),(41,19),(31,8),(-14,-49),(-17,-55),(-19,-52),(-3,-61),(-4,-59)]
added=0
for j,(x,z) in enumerate(candidates):
 if added>=14:break
 pt=Point(x,z)
 if not grass.buffer(-.80).covers(pt) or hard.distance(pt)<.78 or bld.distance(pt)<1.9 or bed.distance(pt)<.8:continue
 if any(pt.distance(Point(*p['localXZ']))<1.6 for p in plants):continue
 kind='Park4K_Shrub' if j%3!=0 else 'Park4K_Hedge'
 plants.append(dict(kind=kind,localXZ=[x,z],yaw=(j*31)%360,scale=.94 if j%2 else .82,worldXZ=[round(x+cx,4),round(z+cz,4)],cell=[1,1]));added+=1
print('approved placements',len(plants),'added',added)
json.dump(R,open(O/'design.json','w'),ensure_ascii=False)
