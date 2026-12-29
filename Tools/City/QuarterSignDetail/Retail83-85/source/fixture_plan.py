"""Local package geometry: thin new metal fascia/decals only, tiny spacing over verified old generic boards. Native prefabs use reflected X at runtime; .mesh data uses the opposite. Existing artwork/geometry never removed."""
import json,sys,math
from PIL import Image,ImageOps
from pathlib import Path
src=Path(__file__).parent.resolve();WK=src.parent;dst=Path(sys.argv[1]);dst.mkdir(parents=True,exist_ok=True)
data=[]
info={str(k):json.loads((WK/'refs'/f'{k}.json').read_text()) for k in (83,85)}
def panel(h,face,t0,t1,z0,z1,n,key,dep=.008):
 j=info[str(h)]; ring=j['rawRings'][0]['vertices'];a,b=[ring[i] for i in face]
 # Use coordinate values relative to exact current pivot (not world-camera coords).
 L=math.hypot(b['x']-a['x'], b['y']-a['y']);u=(b['x']-a['x'])/L,(b['y']-a['y'])/L;v=-u[1],u[0]
 def pt(t,z,depth):return [-float(a['x']+u[0]*t+v[0]*depth),float(z),float(a['y']+u[1]*t+v[1]*depth)]
 data.append(dict(h=str(h),tile=key,corners=[pt(t0,z0,n),pt(t1,z0,n),pt(t1,z1,n),pt(t0,z1,n)], back=[pt(t0,z0,n+dep),pt(t1,z0,n+dep),pt(t1,z1,n+dep),pt(t0,z1,n+dep)],normal=[v[0],0,-v[1]], capture=(key in ('commission','krasotka','krugermain','notary'))))
# Commercial row faces and doors in the authored base geometry; avoid neighbouring corner «Привет».
N=(10,0);A=(6,10);panel(83,N,11.575,17.325,2.695,3.265,-.397,'commission',.116)
panel(83,N,17.475,27.075,2.695,3.265,-.342,'triumf',.061)
panel(83,A,36.175,48.475,2.735,3.305,-.342,'krasotka',.061)
# Verified 3 red placements; actual printed small type is not legible and not invented.
panel(83,N,12.25,12.99,.60,1.88,-.232,'takeall')
panel(83,N,13.43,13.66,.58,2.35,-.273,'cash')
panel(83,N,15.95,16.76,.64,1.96,-.232,'zero')
# House 85: two actual fronts of a single tenant; image-verified mug directly on existing raised badge.
ring=info['85']['rawRings'][0]['vertices'];a,b=ring[8],ring[9];end=math.hypot(a['x']-b['x'],a['y']-b['y'])+.58
panel(85,(8,9),15.46,end-.012,2.821,3.318,-.786,'krugerside',.083)
panel(85,(9,10),-.565,9.288,2.821,3.318,-.788,'krugermain',.084)
panel(85,(9,10),-.446,.344,2.653,3.477,-.945,'tankard',.016)
panel(85,(9,10),12.525,16.263,2.974,3.298,-.605,'notary',.061)
# Atlas packed with duplicated edge gutters to avoid bright seams at coarse mipmap levels, no stock materials.
W=4096;H=2048;atlas=Image.new('RGB',(W,H),(67,59,48));x=8;y=8;shelf=0;cells={}
for e in data:
 k=e['tile']
 if k in cells:continue
 im=Image.open(WK/'tiles'/(k+'.png')).convert('RGB');w,h=im.size
 if x+w+8>W:x=8;y+=shelf+16;shelf=0
 assert y+h+8<=H
 atlas.paste(im,(x,y));atlas.paste(im.crop((0,0,w,1)).resize((w,8)),(x,y-8));atlas.paste(im.crop((0,h-1,w,h)).resize((w,8)),(x,y+h));atlas.paste(im.crop((0,0,1,h)).resize((8,h)),(x-8,y));atlas.paste(im.crop((w-1,0,w,h)).resize((8,h)),(x+w,y))
 cells[k]=[(x+.5)/W,1-(y+h-.5)/H,(x+w-.5)/W,1-(y+.5)/H]; x+=w+16;shelf=max(shelf,h)
for e in data:
 e['uv']=cells[e['tile']]
 for k in ('corners','back'):e[k]=[dict(zip(('x','y','z'),v)) for v in e[k]]
 e['normal']=dict(zip(('x','y','z'),e['normal']))
atlas.save(dst/'RetailFrontPrint.png',optimize=True)
(WK/'fixture-plan.json').write_text(json.dumps({'panels':data,'frame':'Unity mirrored-X prefab, not FBX child axes'},ensure_ascii=False))
