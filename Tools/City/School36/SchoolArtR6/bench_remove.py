"""Remove only two fictional bench components explicitly identified in owner's Unity screenshot."""
from common import *
p,b=load_resource('School36Landscape_1_1.bytes');assert sha(b)=='6d991005b02094f82fd5f596de62ca7f2db076017066fd95b44e6f03912fd89f';old=parse(b);r=[q for q in old if q['name'].startswith('GardenBench_')]
def cluster(rs):
 return polys(union([MultiPoint((v['v'][idx][:,[0,2]].astype(float)+1024)).convex_hull.buffer(.09)for v in rs for idx in v['ii']]))
cl=cluster(r);assert len(cl)==17
# Match the supplied game's camera, not geography: left bench (61,472); right (877,723) in native 1240x780 frame.
view=json.loads((D.parent.parent/'SchoolRefineR5/checkpoints/after-views.json').read_text())['views'][1];eye=np.array(view['eye']);f=np.array(view['target'])-eye;f/=np.linalg.norm(f);right=np.cross([0,1,0],f);right/=np.linalg.norm(right);up=np.cross(f,right);scale=390/math.tan(view['fov']*.5*math.pi/180)
def proj(c):
 x,z=c.centroid.coords[0];dv=np.array([x,.55,z])-eye;den=dv@f
 if den<=0:return np.array([-10000,-10000])
 return np.array([620+scale*(dv@right)/den,390-scale*(dv@up)/den])
want=[np.array([61.,472.]),np.array([877.,723.])];chosen=[min(cl,key=lambda q:np.linalg.norm(proj(q)-xy))for xy in want];assert chosen[0]!=chosen[1]and all(np.linalg.norm(proj(c)-xy)<2 for c,xy in zip(chosen,want));mask=union(chosen);blocks=[];changed=[];nremoved=0
for q in old:
 if not q['name'].startswith('GardenBench_'):blocks.append(q['block']);continue
 keep=[];rm=[];v=q['v']
 for i in q['ii']:
  pp=MultiPoint(v[i][:,[0,2]].astype(float)+1024).convex_hull
  (rm if mask.covers(pp) else keep).append(i)
 if not rm:blocks.append(q['block']);continue
 nremoved+=len(rm)
 if keep:
  ii=np.asarray(keep);used=np.unique(ii);lookup={int(x):j for j,x in enumerate(used)};inds=np.asarray([[lookup[int(k)]for k in row]for row in ii]);bb=pack(q['name'],q['mat'],v[used],inds,aux=q['aux']);blocks.append(bb)
 changed.append(dict(name=q['name'],removedTris=len(rm),keptTris=len(keep)))
assert nremoved==264,nremoved
out=encode(blocks);read=parse(out);nc=cluster([q for q in read if q['name'].startswith('GardenBench_')]);assert len(nc)==15
before=[q['block']for q in old if q['name']not in {x['name']for x in changed}];after=[q['block']for q in read if q['name']not in {x['name']for x in changed}];assert before==after and [q['block']for q in old if q['solid']]==[q['block']for q in read if q['solid']]
file='landscape/School36Landscape_1_1.bytes';ss=save(file,out)
meta={'resource':'Kemerovo/School36Landscape_1_1.bytes','baseSHA256':sha(b),'newSHA256':ss,'changedVisualGroups':changed,'removedTriangles':nremoved,'removedBenchCount':2,'remainingBenchCount':len(nc),'matchedScreenPixels':[proj(c).tolist()for c in chosen],'unchangedBlocks':len(before),'unchangedPhysicalBlocks':sum(1 for q in old if q['solid']),'noBenchCollidersInSource':True};jwrite('landscape/bench-manifest.json',meta);print(json.dumps(meta,indent=2))
