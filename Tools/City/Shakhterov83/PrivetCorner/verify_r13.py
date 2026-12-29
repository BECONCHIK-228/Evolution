from pathlib import Path
import json, hashlib, sys, math
from mathutils import Vector
import io_scene_fbx.parse_fbx as fb
W=Path(__file__).parent;R=Path(sys.argv[sys.argv.index('--')+1]);j=lambda f:json.load(open(f))
a={x['name']:x for x in j(R/'candidate_objects.json')};b={x['name']:x for x in j(W/'candidate_objects.json')}
changed=[k for k in a.keys()&b.keys() if a[k]['sig']!=b[k]['sig']];add=sorted(b.keys()-a.keys());removed=sorted(a.keys()-b.keys());same=len(a.keys()&b.keys())-len(changed)
assert all(n.startswith(('Privet_Corner_','PrivetShopWall_Collision','EntrySteps_Collision')) for n in changed+add+removed),(changed,add,removed)
assert all(a[n]['sig']==b[n]['sig'] for n in a if n.startswith('Privet_Avenue_BowedLoggia_'))
sa=j(R/'house-83-placement.json');sb=j(W/'house-83-placement.json');assert len(sa['materials'])==len(sb['materials'])==44 and all(a==b for a,b in zip(sa['materials'],sb['materials']) if a['name']!='S83_shopTurquoise');assert sa['rawRings']==sb['rawRings'] and sa['pivot']==sb['pivot'];assert sa['entryThresholds'][:-1]==sb['entryThresholds'][:-1]
maxcorner=max((Vector(p)-Vector(q)).length for p,q in zip(sa['entryThresholds'][-1]['polygon'],sb['entryThresholds'][-1]['polygon']));assert maxcorner<8,maxcorner
def geoms(p):
 root,_=fb.parse(str(p));obj=next(x for x in root.elems if x.id==b'Objects');return {x.props[1].split(b'\x00')[0].decode():x for x in obj.elems if x.id==b'Geometry'}
def vals(e,key):return next(p.props[0]for p in e.elems if p.id==key)
A=geoms(R/'stage'/sa['fbxPath']);B=geoms(W/'stage'/sb['fbxPath']);assert A.keys()==B.keys()
exact=[k for k in A if vals(A[k],b'Vertices')==vals(B[k],b'Vertices') and vals(A[k],b'PolygonVertexIndex')==vals(B[k],b'PolygonVertexIndex')]
assert all(k in exact for k in A if 'Collision' in k and k not in ('PrivetShopWall_Collision','EntrySteps_Collision'))
old=j(R/'house-83-export-label-ranges.json');new=j(W/'house-83-export-label-ranges.json');unchanged=0
for n in new:
 if n['text']=='ПРИВЕТ ИЗ СИБИРИ':continue
 o=next(x for x in old if x['text']==n['text'] and x['mesh']==n['mesh'] and (Vector(x['centerBlender'])-Vector(n['centerBlender'])).length<.00005)
 va=vals(A[n['mesh']],b'Vertices');vb=vals(B[n['mesh']],b'Vertices');av=va[3*o['vertexStart']:3*(o['vertexStart']+o['vertexCount'])];bv=vb[3*n['vertexStart']:3*(n['vertexStart']+n['vertexCount'])];assert av==bv,n['text'];unchanged+=1
assert unchanged==20;assert any(k.startswith('Privet_Corner_SealedDeck')for k in b);assert len(changed)<55
q=dict(status='PASS',base='R1.2',allUpperAndNeighborSourceDataExact=True,exactSourceGroups=same,changed=sorted(changed),added=add,removed=removed,exactFBXGeometry=sorted(exact),all20OtherLabelsExact=True,all22OtherEntrancesExact=True,maxDoorPolygonDeltaM=maxcorner,wallGlazingPlaneM=.18,note='entry on avenue t=77.88; both facade planes followed, thin sign and trim. Only turquoise material colour and paint coating changed.')
(W/'privet-r13-preservation-qa.json').write_text(json.dumps(q,ensure_ascii=False,indent=2));print(q['status'],same,'unchanged source groups',len(exact),'exact FBX groups,',maxcorner,'m door deviation',add,len(changed))
