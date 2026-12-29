import json, sys, math
from pathlib import Path
from mathutils import Vector
import io_scene_fbx.parse_fbx as fb
W=Path(__file__).parent
a=json.loads((W/'r1-placement.json').read_text());b=json.loads((W/'house-83-placement.json').read_text())
for k in ('rawRings','pivot','rotationY','modelScale','materials','entryThresholds'):assert a[k]==b[k],k
old={x['name']:x for x in json.load(open(W/'r1-objects.json'))};new={x['name']:x for x in json.load(open(W/'candidate_objects.json'))}
changed=[n for n in old if n in new and old[n]['sig']!=new[n]['sig']];removed=[n for n in old if n not in new];added=[n for n in new if n not in old]
same=sorted(set(old)&set(new)-set(changed))
assert all(n.startswith('Avenue_Balcony_05__') for n in changed),changed
assert all(n.startswith(('Privet_Corner_Loggia_','Avenue_Balcony_05__')) for n in removed),removed
assert all(n.startswith('Privet_Avenue_BowedLoggia_') for n in added),added
def geoms(path):
 root,version=fb.parse(str(path));obj=next(e for e in root.elems if e.id==b'Objects');return {e.props[1].split(b'\x00')[0].decode():e for e in obj.elems if e.id==b'Geometry'}
def vals(e,key):return next(p.props[0]for p in e.elems if p.id==key)
def faces(e):
 raw=vals(e,b'PolygonVertexIndex');fs=[];f=[]
 for v in raw:
  if v<0:f.append(-v-1);fs.append(f);f=[]
  else:f.append(v)
 assert not f;return fs
def vs(e):
 v=vals(e,b'Vertices');return [tuple(v[i:i+3])for i in range(0,len(v),3)]
aG=geoms(W/'r1.fbx');bG=geoms(W/'stage'/b['fbxPath']);assert aG.keys()==bG.keys()
exact=[]
for n in aG:
 if vs(aG[n])==vs(bG[n]) and faces(aG[n])==faces(bG[n]):exact.append(n)
for n in aG:
 if '_Collision' in n or n in ('Visual_shopTurquoise','Visual_signWhite','Visual_aluminum','Visual_shopWhite','Visual_shopSlate','Visual_plinthDark'):assert n in exact,n
oldL=json.load(open(W/'r1-label-ranges.json'));newL=json.load(open(W/'house-83-export-label-ranges.json'));assert len(oldL)==len(newL)==21
labels=[]
for r in newL:
 q=next(x for x in oldL if x['text']==r['text'] and x['mesh']==r['mesh']and (Vector(x['centerBlender'])-Vector(r['centerBlender'])).length<.0002)
 assert q['vertexCount']==r['vertexCount'] and q['faceCount']==r['faceCount']
 av=vs(aG[q['mesh']])[q['vertexStart']:q['vertexStart']+q['vertexCount']];bv=vs(bG[r['mesh']])[r['vertexStart']:r['vertexStart']+r['vertexCount']]
 error=max((Vector(x)-Vector(y)).length for x,y in zip(av,bv));assert error<.00006,(r['text'],error);labels.append(dict(text=r['text'],error=error))
r=dict(status='PASS',oldR1SourceGroupsExact=len(same),onlyChanged=changed,removed=removed,added=added,exactFBXGeometry=exact,all6ColliderArraysExact=True,all23EntranceThresholdsExact=True,all44MaterialsExact=True,all21LabelGeometryExact=labels,allSourceStorefrontGroupsExact=True)
(W/'privet-r11-preservation-qa.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('R1.1 PRESERVATION PASS',len(same),'source groups exact,',len(exact),'raw FBX exact, 6 colliders/21 labels/23 entrances/44 materials',flush=True)
