"""Install detail_sever.py outputs into Unity, keeping existing FBX/material GUIDs."""
import json,re,shutil,sys,uuid
from pathlib import Path
src=Path(sys.argv[1])
root=Path(__file__).resolve().parents[2]
dst=root/'Game/Assets/City/Buildings/Sever'
mats=dst/'Materials'
meta=dst/'TRC_Sever.fbx.meta'
template=(mats/'Sever_00.mat').read_text()
guid=lambda:uuid.uuid4().hex
tex=dst/'Sever_Glass.png'
texmeta=tex.with_suffix('.png.meta')
if not texmeta.exists():
    texmeta.write_text(f"""fileFormatVersion: 2
guid: {guid()}
TextureImporter:
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: 1
  textureSettings:
    serializedVersion: 2
    filterMode: 2
    aniso: 4
    mipBias: 0
    wrapU: 0
    wrapV: 0
    wrapW: 0
  textureType: 0
  textureShape: 1
  maxTextureSize: 1024
  alphaSource: 0
  alphaIsTransparency: 0
  userData:
  assetBundleName:
  assetBundleVariant:
""")
texguid=re.search(r'^guid: (\w+)',texmeta.read_text(),re.M)[1]
shutil.copy2(src/'Sever_Glass.png',tex)
mappings=[]
entries=json.loads((src/'palette.json').read_text())
for e in entries:
    name=e['name'];path=mats/(name+'.mat');mp=path.with_suffix('.mat.meta')
    if not mp.exists():mp.write_text(f"""fileFormatVersion: 2
guid: {guid()}
NativeFormatImporter:
  externalObjects: {{}}
  mainObjectFileID: 2100000
  userData:
  assetBundleName:
  assetBundleVariant:
""")
    g=re.search(r'^guid: (\w+)',mp.read_text(),re.M)[1]
    t=path.read_text() if path.exists() else template
    t=re.sub(r'(?m)^  m_Name: Sever_\w+',f'  m_Name: {name}',t,count=1)
    c='{'+', '.join(f'{k}: {v:.6g}' for k,v in zip('rgba',e['color']))+'}'
    for prop in ('_BaseColor','_Color'):
        t=re.sub(r'(?m)^(    - '+prop+r': ).*$',lambda m:m[1]+c,t)
    for prop,val in [('_Metallic',e['metal']),('_Smoothness',1-e['rough'])]:
        t=re.sub(r'(?m)^(    - '+prop+r': ).*$',lambda m:m[1]+f'{val:.6g}',t)
    if e['texture']:
        for prop in ('_BaseMap','_MainTex'):
            t=re.sub(r'(    - '+prop+r':\n        m_Texture: )\{[^}]*\}',lambda m:m[1]+f'{{fileID: 2800000, guid: {texguid}, type: 3}}',t)
    path.write_text(t)
    mappings.append(f"""  - first:
      type: UnityEngine:Material
      assembly: UnityEngine.CoreModule
      name: {name}
    second: {{fileID: 2100000, guid: {g}, type: 2}}
""")
t=meta.read_text()
meta.write_text(re.sub(r'(?s)  externalObjects:\n.*?(?=  materials:)', '  externalObjects:\n'+''.join(mappings),t,count=1))
shutil.copy2(src/'TRC_Sever.fbx',dst/'TRC_Sever.fbx')
shutil.copy2(src/'TRC_Sever_Detailed.blend',root/'Art/Blender/TRC_Sever_Detailed.blend')
print('Installed',len(entries),'explicit mappings')
