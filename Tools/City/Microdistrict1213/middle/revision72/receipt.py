"""Validate the independently re-opened FBX, then update only house 72's manifest rows."""
import bpy,sys,math,json,re,hashlib
from pathlib import Path
P,O,Q=map(Path,sys.argv[sys.argv.index('--')+1:][:3]); base=Path('Tools/City/Microdistrict1213'); rel=Path('Game/Assets/City/Buildings/Middle12'); receipt=json.loads((Q/'receipt.json').read_text()); claim=receipt['id'];f=O/rel/'Shakhterov72.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
result={}
for obj in bpy.context.scene.objects:
 assert obj.name in ('COL_Shell','LOD0','LOD1'); m=obj.data;v=[obj.matrix_world@x.co for x in m.vertices]
 m.calc_loop_triangles();area=[((v[t.vertices[1]]-v[t.vertices[0]]).cross(v[t.vertices[2]]-v[t.vertices[0]])).length*.5 for t in m.loop_triangles];assert min(area)>1e-8,(obj.name,min(area))
 assert len(m.materials)==1 and m.materials[0].name=='S72_Facade'
 result[obj.name]={'vertices':len(v),'triangles':len(area),'smallestArea':round(min(area),8),'boundsBlenderXYZ':[[round(fn(q[k]for q in v),4)for k in range(3)] for fn in (min,max)]}
 if obj.name=='COL_Shell':
  rim=[q for q in v if abs(q.z-35.31)<.003];err=max(min(math.hypot(q.x-x,q.y+z)for q in rim) for x,z in receipt['ringXZ'])
  assert err<.0001,err
result['originalRoofRimMaxErrorM']=round(err,8)
def save(p,doc):
 tgt=O/p;tgt.parent.mkdir(parents=True,exist_ok=True);tgt.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
def original(p):return json.loads((P/p).read_text())
for name in ('all','active-artem-map'):
 p=base/(name+'.json');doc=original(p)
 rows=[a for a in doc['models'] if a['id']==claim];assert len(rows)==1
 rows[0]['atlas']='Assets/City/Buildings/Middle12/S72_Facade.png';rows[0]['height']=receipt['crownM'];save(p,doc)
p=base/'middle/manifest.json';doc=original(p);rows=[a for a in doc['buildings'] if a['id']==claim]; assert len(rows)==1
rows[0].update({'sha256':receipt['sha256'],'unityAssetPath':'Assets/City/Buildings/Middle12/Shakhterov72.fbx','texture':'Assets/City/Buildings/Middle12/S72_Facade.png','material':'S72_Facade','qa':'revision72/receipt.json'});save(p,doc)
p=base/'middle/qa/roundtrip.json';doc=original(p);doc['Shakhterov72']=result;save(p,doc)
receipt['independentFBX']=result;save(base/'middle/revision72/receipt.json',receipt)
print('S72_MANIFEST_PASS',result)
