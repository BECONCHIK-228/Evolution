import sys
from pathlib import Path
D0=Path(__file__).parent;sys.path.insert(0,str(D0.parent));from common import *
p=D/'landscape/School36Landscape_1_1.bytes';b=p.read_bytes();assert sha(b)=='3ebfc88b722d46aaf0de0494e73630fd1f64e35cac057f71f619547debe02d17';d=parse(b);name='Grass_5_15_Grass';r=next(q for q in d if q['name']==name);island=[q for q in polys(geom(r))if q.covers(Point(1384.765,2047.297))];assert len(island)==1;g=island[0];assert 40<g.area<45
part=[];keep=[]
for i in r['ii']:
 t=Polygon(r['v'][i][:,[0,2]].astype(float)+1024)
 (part if g.covers(t.representative_point())else keep).append(i)
assert part and keep

def compact(name,mat,indices):
 ii=np.asarray(indices);used=np.unique(ii);lookup={int(x):j for j,x in enumerate(used)};inds=np.asarray([[lookup[int(k)]for k in row]for row in ii]);return pack(name,mat,r['v'][used],inds,aux=r['aux'])
a=compact(name,'Grass',keep);c=compact('SGArtR6_SoftIsland','FriendshipTurf',part);blocks=[q['block']if q['name']!=name else a for q in d]+[c];out=encode(blocks);read=parse(out);before=[q['block']for q in d if q['name']!=name];after=[q['block']for q in read if q['name']not in (name,'SGArtR6_SoftIsland')];assert before==after and [q['block']for q in d if q['solid']]==[q['block']for q in read if q['solid']]
ng=geom(next(q for q in read if q['name']=='SGArtR6_SoftIsland'));oldg=geom(r);merged=union([ng,geom(next(q for q in read if q['name']==name))]);assert ng.symmetric_difference(g).area<1e-8 and merged.symmetric_difference(oldg).area<1e-8
f=D0/'School36Landscape_1_1.bytes';f.write_bytes(out);meta={'beforeSHA256':sha(b),'afterSHA256':sha(out),'file':f.name,'removedPriorVisualGroup':name,'newVisualGroup':'SGArtR6_SoftIsland','mat':'FriendshipTurf','selectedM2':ng.area,'selectedTriangles':len(part),'remainingSameMaterialTriangles':len(keep),'preserveVerticesAndUvs':True,'newGeometry':False,'remainingByteExactGroups':len(before),'samePhysicalGroups':sum(q['solid']for q in d),'coverageSymmetricDifferenceM2':merged.symmetric_difference(oldg).area,'curbUnchanged':True};(D0/'manifest.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))
