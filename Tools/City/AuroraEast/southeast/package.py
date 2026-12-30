from pathlib import Path
import json,hashlib
R=Path(__file__).parent.parent;items=[];sh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for qf in sorted((R/'qa').glob('Shakhterov*.json')):
 q=json.loads(qf.read_text());items.append(dict(id=q['id'],key=q['key'],address=q['address'],fbx='models/'+q['fbx'],blend='models/'+q['sourceBlend'],lod0='LOD0',lod1='LOD1',collider='COL_Shell',scale=[1,1,1],yaw=0,worldOffset=[0,0,0],originalPivotXZ=q['footprintPivotXZ'],qa='qa/'+qf.name,sha256=q['sha256']))
(R/'manifest.json').write_text(json.dumps(dict(buildings=items,sharedTexture='models/AuroraSE_Facades.png',material='AuroraSE_Facades',textureSettings=dict(sRGB=True,mipMaps=True,maxSize=2048),physics='Static nonconvex COL_Shell as MeshCollider; no renderer; dry steps/sloping entries. LOD1 should not be active alongside LOD0. Keep standard Kemerovo negative X handedness by base-pivot loader, no rotation/scale edits.'),ensure_ascii=False,indent=2));
vr=json.loads((R/'qa/roundtrip.json').read_text());mf=R/'manifest.json';manifest=json.loads(mf.read_text());
for ent in manifest['buildings']:
 qf=R/ent['qa'];q=json.loads(qf.read_text());v=vr['Shakhterov'+ent['key']];ma=v['LOD0']['boundsBlenderXYZ'][1][2];mi=v['LOD0']['boundsBlenderXYZ'][0][2];q['heightVisualM']=round(ma-mi,4);q['roofMaxYLocalM']=round(ma,4);q['lowestYLocalM']=round(mi,4);q['colliderRoofMaxYLocalM']=v['COL_Shell']['boundsBlenderXYZ'][1][2];ent.update({name:q[name] for name in ['heightVisualM','roofMaxYLocalM','lowestYLocalM','colliderRoofMaxYLocalM']});qf.write_text(json.dumps(q,ensure_ascii=False,indent=2))
mf.write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
