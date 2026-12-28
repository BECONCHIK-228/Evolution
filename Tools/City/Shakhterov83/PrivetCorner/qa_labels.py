import json,math
from pathlib import Path
from mathutils import Vector
import io_scene_fbx.parse_fbx as fb
W=Path(__file__).parent
p=json.load(open(W/'house-83-placement.json'));old=json.load(open(W/'base-placement.json'))
assert p['rawRings']==old['rawRings'] and p['pivot']==old['pivot'] and p['rotationY']==old['rotationY'] and p['modelScale']==old['modelScale']
oldE=[e for e in old['entryThresholds'] if e['kind'] not in ('Avenue_Shop_10-entrance','North_Shop_01-entrance')];assert p['entryThresholds'][:-1]==oldE and p['entryThresholds'][-1]['kind']=='Privet_Corner_Entrance-flat'
# Mat GUID/remap stays same except exact targeted tint parameters.
A={v['name']:v for v in old['materials']};B={v['name']:v for v in p['materials']};assert A.keys()==B.keys();assert [k for k in A if A[k]!=B[k]]==['S83_shopTurquoise']
D=json.load(open(W/'delta_objects.json'));assert len(D['unchanged'])==642;assert all(n.startswith(('north-outer-6-balconies__','RetailEmblems__signWhite','EntrySteps_Collision')) for n in D['changed']);assert all(n.startswith(('north-outer-6-balconies__','North_Shop_01-','North_Shop_01__','Avenue_Shop_10-','Avenue_Shop_10__','North_RetailEmblem__')) for n in D['removed']);assert all(n.startswith(('Privet_Corner_','PrivetShopWall_Collision')) for n in D['added'])
def geoms(path):
 r,version=fb.parse(str(path));obj=next(e for e in r.elems if e.id==b'Objects');return {e.props[1].split(b'\x00')[0].decode():e for e in obj.elems if e.id==b'Geometry'}
def vals(e,key):return next(p.props[0]for p in e.elems if p.id==key)
def faces(e):
 raw=vals(e,b'PolygonVertexIndex');fs=[];f=[]
 for v in raw:
  if v<0:f.append(-v-1);fs.append(f);f=[]
  else:f.append(v)
 assert not f;return fs
def vs(e):
 v=vals(e,b'Vertices');return [tuple(v[i:i+3])for i in range(0,len(v),3)]
oldG=geoms(W/'base.fbx');newG=geoms(W/'stage'/p['fbxPath']);oldL=json.load(open(W/'base-label-ranges.json'));newL=json.load(open(W/'house-83-export-label-ranges.json'));assert len(newL)==21 and sum(r['text']=='ПРИВЕТ ИЗ СИБИРИ' for r in newL)==1
R=[]
for r in newL:
 if r['text']=='ПРИВЕТ ИЗ СИБИРИ':continue
 occ=[q for q in oldL if q['text']==r['text'] and q['mesh']==r['mesh'] and (Vector(q['centerBlender'])-Vector(r['centerBlender'])).length<.0002];assert len(occ)==1,(r,occ);q=occ[0];assert q['vertexCount']==r['vertexCount'] and q['faceCount']==r['faceCount'];av=vs(oldG[q['mesh']])[q['vertexStart']:q['vertexStart']+q['vertexCount']];bv=vs(newG[r['mesh']])[r['vertexStart']:r['vertexStart']+r['vertexCount']];err=max((Vector(a)-Vector(b)).length for a,b in zip(av,bv));assert err<.00006,(r['text'],err);af=faces(oldG[q['mesh']])[q['faceStart']:q['faceStart']+q['faceCount']];bf=faces(newG[r['mesh']])[r['faceStart']:r['faceStart']+r['faceCount']];assert all((len(a)==len(b) and any([v-q['vertexStart'] for v in a]==([v-r['vertexStart'] for v in b][i:]+[v-r['vertexStart'] for v in b][:i])for i in range(len(b))))for a,b in zip(af,bf)),(r['text'],'winding');R.append(dict(text=r['text'],maxError=err,orientation='same'))
# Raw FBX geometry of all old material/collision groups not used by target is
# exact; shared groups have source-level object preservation above.
untouched=[]
for n in oldG.keys()&newG.keys():
 if vs(oldG[n])==vs(newG[n]) and faces(oldG[n])==faces(newG[n]):untouched.append(n)
for n in ('HouseRoof_Collision','HouseWall_Collision','RoofStepWall_Collision','EntryRamp_Collision'):assert n in untouched,n
(W/'privet-preservation-qa.json').write_text(json.dumps({'unchangedExactSourceObjects':642,'oldEntriesExact':22,'materialChangeOnly':'S83_shopTurquoise','oldFBXLabelsRetained':R,'unchangedFBXGeometries':untouched,'oldColliderGeometriesExact':['HouseRoof_Collision','HouseWall_Collision','RoofStepWall_Collision','EntryRamp_Collision']},ensure_ascii=False,indent=2));print('PRESERVATION PASS',len(R),'old native label ranges retained,',len(untouched),'FBX geometry arrays exact, 642 source groups exact',flush=True)
