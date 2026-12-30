"""Constrain invented art to previously authored game envelopes; no real facility access data."""
from common import *
sys.path.insert(0,str(D.parent/'R4'));import context_art as ca
from collections import Counter,defaultdict
plans={}
for c in [(1,1),(1,2)]:
 p=R5/f'RedDistrict/Plan_{c[0]}_{c[1]}.json';plans[c]=json.loads(p.read_text())
allplants=[];allGround=[];landgrass=[];hard=[];sports=[];benches=[];flowers=[]
landscape={}
for cell,plan in plans.items():
 for l in plan['layers']:
  for p in l.get('plants',[]):allplants.append((np.array([p['x']+cell[0]*1024,p['z']+cell[1]*1024]),p['kind'],p['scale']))
  if not l['resource'].startswith('School36')or 'ArtFence'in l['resource']:continue
  pp,b=load_resource(l['resource']+'.bytes');parts=parse(b)
  if l['resource'].startswith('School36Landscape_'):landscape[cell]=(pp,b,parts)
  for r in parts:
   if 'GardenBench_'in r['name']:
    for i in r['ii']:benches.append(MultiPoint((r['v'][i][:,[0,2]].astype(float)+1024*np.array(cell))).convex_hull.buffer(.09))
   if r['mat']=='SchoolMarigold':
    for i in r['ii']:flowers.append(MultiPoint((r['v'][i][:,[0,2]].astype(float)+1024*np.array(cell))).convex_hull.buffer(.1))
   if r['solid']or r['road']or r['v'][:,1].max()>.15:continue
   g=geom(r,cell)
   if g.is_empty:continue
   allGround.append(g)
   if 'Sports' in l['resource']:sports.append(g)
   elif r['mat']=='Grass'and 'Landscape'in l['resource']:landgrass.append(g)
   elif r['mat'] not in ('Grass','Soil','SchoolNaturalTurf'):hard.append(g)
# Existing art footprints only. Do not locate actual trees on satellite, real enclosure, or routes.
U=union(allGround);G=union(landgrass);H=union(hard);SP=union(sports);BG=union(benches);FL=union(flowers)
# Artist's broad buffer around previously generated artwork, not a tracing of actual parcel, road, or campus layout.
FRAME=union([U,ca.school]).buffer(14,quad_segs=8,join_style=1).buffer(-10,quad_segs=8,join_style=1).buffer(4,quad_segs=5)
FRAME=FRAME.intersection(ca.district.buffer(-1.0));guard=union([ca.nativeBuilding.buffer(1.0),ca.ST.buffer(.8),ca.OG.buffer(.5)])
# Avoid all existing fictional fences by buffered vertices; this isn't an actual enclosure map. A low mesh's local vertex samples suffice for clearance.
fenceFeet=[]
for c in [(1,1),(1,2)]:
 f=D.parent/'R4/package/far'/('School36ArtFence_%d_%d.bytes'%c)
 for r in parse(f.read_bytes()):
  vv=r['v'];q=vv[np.abs(vv[:,1]-.18)<.05][:,[0,2]].astype(float)+1024*np.array(c);q=np.unique(np.round(q,0),axis=0);fenceFeet.extend([Point(*v).buffer(.65)for v in q])
FG=union(fenceFeet)
# Art lawn candidates: existing (already authored) lawn or visually vacant native green space in the game envelope.
BARE=FRAME.difference(union([U.buffer(.18),guard,FG,BG.buffer(.25),FL.buffer(.4)]))
BARE=BARE.buffer(0)
# Plant trunks remain well away from every authored hard surface, sports field, building mass, old decor, and painted flowers.
PLANT=BARE.union(G).difference(union([ca.nativeBuilding.buffer(3.0),ca.ST.buffer(1.3),ca.OG.buffer(1.0),SP.buffer(1.1),H.buffer(1.05),BG.buffer(.75),FL.buffer(.7),FG.buffer(.45)]))
PLANT=PLANT.buffer(0)
if __name__=='__main__':
 print('GAME ART ground',U.area,'grass',G.area,'hard',H.area,'sport',SP.area,'invented frame',FRAME.area,'bare',BARE.area,'plant art',PLANT.area,'prior plants',len(allplants))
 print('PS',[(round(a.area),np.round(a.centroid.coords[0]))for a in sorted(polys(PLANT),key=lambda p:-p.area)[:15]])
 print('BS',[(round(a.area),np.round(a.centroid.coords[0]))for a in sorted(polys(BARE),key=lambda p:-p.area)[:15]])
