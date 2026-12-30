"""Game-art only: existing authored sport surfaces, fictional ornament and public street scene."""
from pathlib import Path
import sys
HERE=Path(__file__).parent;sys.path.insert(0,str(HERE.parent/'R6'));from common import *
sys.path.insert(0,str(HERE.parent/'R4'));import context_art as ca
from shapely.ops import nearest_points,linemerge,substring
from collections import defaultdict,Counter
R6=HERE.parent.parent/'SchoolRefineR6/package-final/payload/Game/Assets/Resources/Kemerovo'
def load(name):
 p=R6/name
 if not p.exists():p=LIVE/name
 return p,p.read_bytes()
plans={c:json.loads((R6/('RedDistrict/Plan_%d_%d.json'%c)).read_text())for c in [(1,1),(1,2)]}
roots=[];allGround=[];schoolGround=[];hard=[];sportHard=[];artLawn=[];knownVisual=[];other=[];treeRoots=[];sportTypes={};oldFenceLines=[];publicPave=[];sources={}
# R6 artwork/scene only; native roads and building footprints solely to prevent overlap.
for cell,plan in plans.items():
 for l in plan['layers']:
  pp,b=load(l['resource']+'.bytes');sources[l['resource']]=sha(b);isSchool=l['resource'].startswith('School36');parts=parse(b)
  for p in l.get('plants',[]):
   q=np.array([p['x']+cell[0]*1024,p['z']+cell[1]*1024]);roots.append((q,p['kind'],p['scale']));
   if 'Pine'in p['kind']or 'Leafy'in p['kind']:treeRoots.append(q)
  if 'ArtFence'in l['resource']:
   # Use the actual previously invented game module geometry, never public-site boundaries.
   far,_b=load('SchoolSports/FenceLow.bytes'if cell==(1,1)else'School36ArtFence_1_2_Low.bytes');off=np.array(cell)*1024
   for r in parse(_b):
    v=r['v'];t=v[r['ii']]
    for tri in t[np.all((t[:,:,1]>1.58)&(t[:,:,1]<1.67),axis=1)]:
     q=tri[:,[0,2]].astype(float)+off;ss=[(math.dist(q[i],q[j]),i,j)for i,j in [(0,1),(1,2),(0,2)]];L,i,j=max(ss)
     if L>.5:oldFenceLines.append(LineString([q[i],q[j]]))
   continue
  for r in parts:
   if l['resource']=='School36Sports_1_1' and r['name'].startswith('SportFlush_'):
    t=r['name'].split('_')[1];sportTypes.setdefault(t,[]).append(geom(r,cell))
   if r['solid']or r['road']or r['v'][:,1].max()>.15:continue
   g=geom(r,cell)
   if g.is_empty:continue
   allGround.append(g)
   if isSchool:schoolGround.append(g)
   else:other.append(g)
   if r['mat']in ('Walk','CourtWalk','Entry','KG238Paving','Asphalt'):publicPave.append(g)
   if isSchool and r['mat']in ('Grass','FriendshipTurf','SchoolNaturalTurf'):artLawn.append(g)
   else:hard.append(g)
   if l['resource']=='School36Sports_1_1' and r['mat'] not in ('SchoolNaturalTurf','Grass','Soil'):
    sportHard.append(g)
STYPES={k:union(v)for k,v in sportTypes.items()};GAME=union(allGround);SG=union(schoolGround);HARD=union(hard);LAWNS=union(artLawn);SPORT=union(sportHard);OTHER=union(other);PAVES=union(publicPave)
OLDFENCE=union(oldFenceLines);assert len(oldFenceLines)>100
ROOTGUARD=union([Point(*q).buffer(.52 if 'Leafy'in k or 'Pine'in k else .34)for q,k,s in roots])
# Broad invented artistic setting, previous art geometry only, not a real parcel/perimeter.
FRAME=union([SG,ca.school]).buffer(14,quad_segs=8,join_style=1).buffer(-10,quad_segs=8,join_style=1).buffer(4,quad_segs=5)
FRAME=FRAME.intersection(ca.district.buffer(-1.0));PROTECTED=union([ca.nativeBuilding.buffer(.45),ca.ST.buffer(.30),OTHER.buffer(.25)])
if __name__=='__main__':
 print('sport types',[(k,round(v.area),[round(x,2)for x in v.bounds])for k,v in STYPES.items()]);print('old art fence lines',len(oldFenceLines),'oldFenceLength',OLDFENCE.length,'game',GAME.area,'frame',FRAME.area)
