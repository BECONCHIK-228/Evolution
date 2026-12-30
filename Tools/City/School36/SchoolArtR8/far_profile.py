"""Robust distant silhouette only, preserving exact prior fictional horizontal span geometry and sector identity."""
from pathlib import Path
import sys
HERE8=Path(__file__).parent;R6=HERE8.parent/'R6';R7=HERE8.parent/'R7';sys.path.insert(0,str(R6));from common import *
P=HERE8/'far-profile';P.mkdir(exist_ok=True)
# Existing R6 far rail positions; widen continuous artistic rails in Y only, using the same dark shared material, no real dimension claim.
Y={.148:.075,.212:.285,1.048:1.027,1.112:1.133,1.588:1.50,1.652:1.69}
def reinforce(b):
 parts=parse(b);out=[];stats=[]
 for r in parts:
  assert r['mat']=='SchoolFence'and not r['solid']and not r['road'];v=r['v'].copy();old=v[:,1].copy();tally=0
  # Template rail cube coordinates exact; keep all XZ and all UV/indices identical. No rebuilding of old art.
  for lo,hi in Y.items():
   yes=np.isclose(old,lo,atol=.00002,rtol=0);v[yes,1]=hi;tally+=int(yes.sum())
  ii=r['ii'];q=v[ii,:3].astype(float);norm=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);assert (norm>8e-9).all(),r['name'];assert np.array_equal(v[:,[0,2,3,4]],r['v'][:,[0,2,3,4]])
  # Continuous horizontal rail width now visually survives subpixel sampling farther away without adding triangles.
  out.append(pack(r['name'],r['mat'],v,ii,aux=r['aux']));stats.append({'name':r['name'],'changedRailVertices':tally,'triangles':len(ii),'sourceMaxY':float(old.max()),'newMaxY':float(v[:,1].max())})
 raw=encode(out);new=parse(raw);assert [q['name']for q in new]==[q['name']for q in parts];assert all(np.array_equal(a['ii'],b['ii'])for a,b in zip(parts,new));return raw,stats
paths=[(R6/'fence-low/package/far/School36ArtFence_1_1.bytes','FenceLow.bytes','Kemerovo/SchoolSports/FenceLow.bytes','c034b7e221fd170e17e9f5966457677e605ff3a683cc032c405d39780ed583da'),(R6/'fence-low/package/far/School36ArtFence_1_2.bytes','School36ArtFence_1_2_Low.bytes','Kemerovo/School36ArtFence_1_2_Low.bytes','d0a1f39e0c149f63908db630f5fe881419bc0265c70b1ace08303a0964143c22'),(R7/'dark-art/School36ArtFenceR7_1_1_Low.bytes','School36ArtFenceR7_1_1_Low.bytes','Kemerovo/School36ArtFenceR7_1_1_Low.bytes','11facf6a394e477db68ff90b66e023fed330528c7c4f4ad1eff17184938c840e')]
files=[]
for src,name,target,guard in paths:
 b=src.read_bytes();assert sha(b)==guard;t,st=reinforce(b);assert sum(q['changedRailVertices']for q in st)>100;(P/name).write_bytes(t);files.append({'file':name,'target':target,'oldSHA256':sha(b),'newSHA256':sha(t),'groupCount':len(st),'changedVertices':sum(q['changedRailVertices']for q in st),'triangles':sum(q['triangles']for q in st),'groups':st})
meta={'schema':'GameArtDarkFarProfileR8/1','files':files,'sameNearPayloads':True,'sameSectorNamesXZUVIndicesAndTriangleCount':True,'onlyFarRailHeightProfile':True,'noCollider':True,'visualOnly':True,'noActualEnclosureOrAccess':True};(P/'manifest.json').write_text(json.dumps(meta,indent=2));print([(q['file'],q['oldSHA256'],q['newSHA256'],q['groupCount'],q['changedVertices'],q['triangles'])for q in files])
