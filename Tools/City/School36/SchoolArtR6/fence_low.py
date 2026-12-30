"""Strengthen distant low silhouette of the existing fictional R4 ornament only. No added spans or real perimeter."""
from common import *
import sys
oldD=D.parent/'R4';sys.path.insert(0,str(oldD));src=(oldD/'fence_r4.py').read_text();p=src[:src.index('near=emit_parts(False);far=emit_parts(True)')];e=src[src.index('def encode(groups,dst):'):src.index('N=encode(near,NEAR);F=encode(far,FAR)')]
# Keep all spans/design and existing world partition logic; substitute lower-detail wider visual profiles in far only.
p=p.replace('OUT=B/\'package\'','B=Path("'+str(D/'fence-low')+'"); B.mkdir(exist_ok=True)\nOUT=B/\'package\'')
p=p.replace('for yy in [.18,1.08,1.62]:cube(0,yy-.019,-.020,1,yy+.019,.020)','for yy in [.18,1.08,1.62]:cube(0,yy-(.032 if low else .019),-.020,1,yy+(.032 if low else .019),.020)')
p=p.replace('7 if low else 12','5 if low else 12').replace('u-.006','u-.018').replace('u+.006','u+.018').replace('.014 if low else .012','.038 if low else .012')
# Low wave motif remains recognizably dark crossing, with same span endpoints. No more details, fewer rods.
ns={};exec(p,ns);F=ns['emit_parts'](True);exec(e,ns)
# The R4 source stage is frozen; verify every group and bound against old near and low. If the context moved, abort.
oldNear={};oldFar={};basePaths={}
for cell in [(1,1),(1,2)]:
 suffix='School36ArtFence_%d_%d.bytes'%cell
 rn,rf=(oldD/'package/near'/suffix).read_bytes(),(oldD/'package/far'/suffix).read_bytes()
 assert sha(rn) in ('357d89eb3d3b4a33d722f4294ddb2feda1c9e49c198e637c1ab020c4b810748f','7a914f7b80466e46ca01c8789471f0fb2a48d91e4e491d9b515423b073e39ecc')
 assert sha(rf) in ('a0a083cf9c9354f082581171ff32114d0dbf6015a6a76116df22ac2ebd68ee72','4e1e979781add38fb9258931bc169ed0686313063e84f0b71ebe682957b2cf4b')
 for r in parse(rn):oldNear[(cell,r['name'])]=r
 for r in parse(rf):oldFar[(cell,r['name'])]=r
 basePaths[cell]=(sha(rn),sha(rf))
assert set(oldNear)==set(oldFar)
for k in set(F)-set(oldFar):del F[k]
for k in set(oldFar)-set(F):
 r=oldFar[k];F[k]=[r['v'].tolist(),r['ii'].flatten().tolist(),{}]
files=ns['encode'](F,ns['FAR']);info=[]
for f in files:
 cell=tuple(f['cell']);p=ns['FAR']/f['file'];r=parse(p.read_bytes());assert len(r)==sum(1 for k in oldFar if k[0]==cell)
 checks=[]
 for q in r:
  k=(cell,q['name']);a=q['v'][:,[0,2]];b=oldFar[k]['v'][:,[0,2]];n=oldNear[k]['v'][:,[0,2]];err=max(np.max(np.abs(a.min(0)-b.min(0))),np.max(np.abs(a.max(0)-b.max(0))))
  assert err<.08,(cell,q['name'],err);assert len(q['ii'])<len(oldNear[k]['ii']);checks.append(dict(name=q['name'],prevFarTris=len(oldFar[k]['ii']),newFarTris=len(q['ii']),nearTris=len(oldNear[k]['ii']),boundsDeltaM=float(err)))
 assert sum(v['newFarTris']for v in checks)<=sum(v['prevFarTris']for v in checks)
 info.append({'file':f['file'],'newSHA256':f['sha256'],'sourceNearSHA256':basePaths[cell][0],'sourceFarSHA256':basePaths[cell][1],'groups':checks,'newFarTriangles':sum(v['newFarTris']for v in checks)})
report={'schema':'GameArtFarFenceProfile/1','files':info,'nearUnchanged':True,'sameSectorMapping':True,'preservePhysics':True,'sameArtSpanGeneration':True,'scope':'existing fictional R4 artwork only, decorative; no actual perimeter/access details'};jwrite('fence-low/manifest.json',report);print([(a['file'],a['newSHA256'],a['newFarTriangles'],max(b['boundsDeltaM']for b in a['groups']))for a in info]);print('total',sum(a['newFarTriangles']for a in info))
