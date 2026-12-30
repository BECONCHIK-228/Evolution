"""Ordinary independent public-street game sidewalk. No school route, gate, entrance, or real access layout."""
from context_r7 import *
p=Point(1518.2596,1913.5741);road=next(r for r in ca.roads if r['id']==1102299823104);axis=LineString(road['points']);offs=5.8;side=min([axis.offset_curve(offs),axis.offset_curve(-offs)],key=lambda q:q.distance(p));m=side.project(p)
# Existing public street geometry only. Begin/end at existing public crossing pavement (not a school entrance).
# The strip never turns toward the institution. Generic independent parallel street promenade.
lo=73.0;hi=220.0;L=substring(side,lo,hi);whole=L.buffer(.95,cap_style=2,join_style=2)
# Existing public roads/walks and all accepted visual art remain identical. Clip exact intersections instead of overlays.
protected=union([ca.ST.buffer(.015),GAME.buffer(.015),ca.nativeBuilding.buffer(.50),ROOTGUARD.buffer(.22),OLDFENCE.buffer(.55),SG.buffer(1.0)])
W=whole.difference(protected).intersection(ca.district.buffer(-.5));W=union([q for q in polys(W)if q.area>.07]);assert W.area>230 and W.intersection(protected).area<1e-8
assert W.distance(SG)>8.0,('not independent public sidewalk',W.distance(SG))
# Local strip grouping within one cell, visual only; preserve existing native terrain and cross-street physics.
cell=(1,1);parts=[];cov=[];info=[];bounds=W.bounds
for ix in range(int((bounds[0]-1024)//64),int((bounds[2]-1024)//64)+1):
 for iz in range(int((bounds[1]-1024)//64),int((bounds[3]-1024)//64)+1):
  q=W.intersection(box(1024+64*ix,1024+64*iz,1024+64*(ix+1),1024+64*(iz+1)))
  if q.area<.0005:continue
  # Guard high-frequency intersections but preserve visible pavement alignment; old roads are entirely unchanged.
  name=f'PublicWalkArt_{ix:02d}_{iz:02d}';b,g,n=emit_top(name,'Walk',q,.073,cell);assert b
  err=q.symmetric_difference(g).area;assert err<.010,(name,err);parts.append(b);cov.append(g);info.append({'name':name,'mat':'Walk','triangles':n,'areaM2':g.area})
U=union(cov);assert U.symmetric_difference(W).area<.03 and U.intersection(protected).area<.015 and U.intersection(GAME).area<.015 and U.intersection(ca.ST).area<.015
out=encode(parts);q=parse(out);assert all(not r['solid']and not r['road']for r in q);v=np.vstack([r['v'][:,[0,2]]for r in q]);assert v.min()>=0 and v.max()<=1024.0
P=HERE/'public-walk';P.mkdir(exist_ok=True);name='School36PublicWalk_1_1.bytes';f=P/name;f.write_bytes(out)
# Ordinary public-street camera looking forward along its own pavement, not toward a school entrance.
t=side.project(p);a=np.array(side.interpolate(t-12).coords[0]);b=np.array(side.interpolate(t+9).coords[0]);look=(a+b)*.5
meta={'schema':'GameArtPublicStreetWalkR7/1','file':name,'sha256':sha(out),'cell':cell,'boundsLocalXZ':[v.min(0).tolist(),v.max(0).tolist()],'parts':info,'visualTriangles':sum(r['triangles']for r in info),'visualAreaM2':U.area,'publicStreetGameLengthM':L.length,'widthM':1.9,'previousVisualOverlapM2':U.intersection(GAME).area,'previousNativeRoadOverlapM2':U.intersection(ca.ST).area,'guardReadbackOverlapM2':U.intersection(protected).area,'coverageErrorM2':U.symmetric_difference(W).area,'minDistanceToSchoolArtM':W.distance(SG),'noPhysicalChange':True,'publicStreetOnly':True,'noBranchOrSchoolAccess':True,'materials':['Walk'],'sourcePlanSHA':sha((R6/'RedDistrict/Plan_1_1.json').read_bytes()),'cameras':[{'key':'public-street-walk','eye':[float(a[0]),1.68,float(a[1])],'target':[float(b[0]),1.15,float(b[1])],'fov':58}]}
(P/'manifest.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))
