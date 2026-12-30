"""Author deterministic .meta and shared URP materials for only Aurora4/14.
Run in standalone candidate; never modifies ManualEdits or scene.
"""
from pathlib import Path
import json,re,uuid,sys
ROOT=Path(__file__).resolve().parents[2]
T=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
BASE=ROOT/'Game/Assets/City/Buildings';SRC=T/'Game/Assets/City/Buildings'
SH=BASE/'AuroraShared';ns=uuid.UUID('7630c3ea-7450-43a8-88b6-4d38b745542b')
def meta(path,template):
    path=Path(path);meta=Path(str(path)+'.meta')
    guid=uuid.uuid5(ns,path.relative_to(ROOT).as_posix()).hex
    meta.write_text(re.sub(r'^guid: \w+', 'guid: '+guid,template,count=1,flags=re.M))
    return guid
for path in [BASE/'Aurora4',BASE/'Aurora14',SH]:meta(path,(SRC/'School34.meta').read_text())
normal_template=(SRC/'Textures/Shakhterov81/S81_brick_pale_normal.png.meta').read_text().replace('maxTextureSize: 2048','maxTextureSize: 1024')
maps={}
for p in sorted(SH.glob('*.png')):
    template=normal_template if p.stem.endswith('_normal') else (SRC/'Sever/Sever_Glass.png.meta').read_text()
    maps[p.stem]=meta(p,template)
mapping=[]
for key,code,tex,rough,metal,tile in json.loads((SH/'palette.json').read_text()):
    rgb=[v/255 for v in bytes.fromhex(code)]
    path=SH/(key+'.mat')
    guid=meta(path,(SRC/'Sever/Materials/Sever_00.mat.meta').read_text())
    mat=(SRC/'Sever/Materials/Sever_00.mat').read_text().replace('Sever_00',key)
    if tex:
        for prop,t in [('_BaseMap',tex),('_MainTex',tex),('_BumpMap',tex+'_normal')]:
            if t not in maps:raise RuntimeError('missing shared texture '+t)
            mat=re.sub(r'(    - '+re.escape(prop)+r':\n        m_Texture: )\{[^}]*\}',lambda m:m[1]+f'{{fileID: 2800000, guid: {maps[t]}, type: 3}}',mat)
        mat=mat.replace('m_ValidKeywords: []','m_ValidKeywords:\n  - _NORMALMAP')
        mat=re.sub(r'(?m)^    - _BumpScale: .*','    - _BumpScale: '+('0.78' if tex=='brick' else '0.42'),mat)
    color='{'+', '.join(f'{k}: {v:.6g}' for k,v in zip('rgba',rgb+[1]))+'}'
    for prop,val in [('BaseColor',color),('Color',color),('Metallic',metal),('Smoothness',1-rough)]:mat=re.sub(r'(?m)^    - _'+prop+': .*',f'    - _{prop}: {val}',mat)
    mat=mat.replace('m_EnableInstancingVariants: 0','m_EnableInstancingVariants: 1')
    path.write_text(mat)
    mapping.append(f"""  - first:
      type: UnityEngine:Material
      assembly: UnityEngine.CoreModule
      name: {key}
    second: {{fileID: 2100000, guid: {guid}, type: 2}}
""")
for name in ['Aurora4','Aurora14']:
    p=BASE/name/(name+'.fbx')
    template=(SRC/'Sever/TRC_Sever.fbx.meta').read_text().replace('addColliders: 1','addColliders: 0')
    template=re.sub(r'(?s)  externalObjects:\n.*?(?=  materials:)', '  externalObjects:\n'+''.join(mapping),template,count=1)
    guid=meta(p,template)
    print(name,guid)
for p in [*SH.glob('*.json'),*(BASE/'Aurora14').glob('*.json'),*(BASE/'Aurora4').glob('*.json')]:meta(p,(T/'Game/Assets/Resources/Kemerovo/Route10ContactWires.json.meta').read_text())
p=ROOT/'Game/Assets/Editor/CityAurora4And14Editor.cs'
if p.exists():meta(p,(T/'Game/Assets/Editor/CitySchool34Editor.cs.meta').read_text())
