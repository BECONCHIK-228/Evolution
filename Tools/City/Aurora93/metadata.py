import re,hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parents[3]; a=r/'Game/Assets/City/Buildings/Aurora93'; live=Path.home()/'Evolution-Git/Game/Assets/City/Buildings'
def guid(k):return hashlib.sha256(('Evolution/Aurora93/'+k).encode()).hexdigest()[:32]
def write(p,s):p.write_text(s)
def standard(p):write(p, f'fileFormatVersion: 2\nguid: {guid(p.name)}\n')
tex=(live/'Textures/QuarterEast/QE_brick_red.png.meta').read_text();tex=re.sub(r'^guid: .*$',f'guid: {guid("Atlas")}',tex,flags=re.M);tex=tex.replace('streamingMipmaps: 0','streamingMipmaps: 1');tex=tex.replace('wrapU: 0','wrapU: 1').replace('wrapV: 0','wrapV: 1').replace('wrapW: 0','wrapW: 1');write(a/'Aurora93_Atlas.png.meta',tex)
mat=(live/'Mamontova25.mat').read_text().replace('m_Name: Mamontova25','m_Name: Aurora93_Atlas').replace('933e7a51612541dea89723bb5ad7f59f',guid('Atlas')); mat=re.sub(r'(- _Smoothness: )[^\n]+',r'\g<1>0.17',mat);mat=re.sub(r'(- _Metallic: )[^\n]+',r'\g<1>0',mat);write(a/'Aurora93_Atlas.mat',mat)
write(a/'Aurora93_Atlas.mat.meta',f'fileFormatVersion: 2\nguid: {guid("Material")}\nNativeFormatImporter:\n  externalObjects: {{}}\n  mainObjectFileID: 2100000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
tmpl=(live/'House_89918212096.fbx.meta').read_text(); start=tmpl.index('  externalObjects:');end=tmpl.index('  materials:',start);mapping=f'  externalObjects:\n  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n      name: Aurora93_Atlas\n    second: {{fileID: 2100000, guid: {guid("Material")}, type: 2}}\n';tmpl=tmpl[:start]+mapping+tmpl[end:]
for f in a.glob('*.fbx'):
 meta=re.sub(r'^guid: .*$',f'guid: {guid(f.name)}',tmpl,flags=re.M);write(Path(str(f)+'.meta'),meta)
write(a.with_suffix('.meta'),f'fileFormatVersion: 2\nguid: {guid("Folder")}\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
editor=r/'Game/Assets/Editor/Aurora93Installer.cs.meta';write(editor,f'fileFormatVersion: 2\nguid: {guid("Editor")}\n')
# Preserve stable FBX and material IDs, generated prefab IDs reported by Unity.
write(r/'generated/guids.json',json.dumps({'atlas':guid('Atlas'),'material':guid('Material'),'fbx':{f.stem.split('_')[1]:guid(f.name) for f in a.glob('*.fbx')}},indent=2))
