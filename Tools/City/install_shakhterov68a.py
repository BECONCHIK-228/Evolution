"""Install generated Shakhterov68A model assets; registration is a separate reviewed patch.
Usage: python3 Tools/City/install_shakhterov68a.py [--templates /path/to/checkout]
Does not touch ManualEdits, scene, source city data, or pre-existing models.
"""
from pathlib import Path
import argparse, json, re, shutil, uuid
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--templates',type=Path,default=root)
a=parser.parse_args()
base=root/'Game/Assets/City/Buildings'
templates=a.templates/'Game/Assets/City/Buildings'
src=root/'outputs/Shakhterov68A'
dst=base/'Shakhterov68A'
ID_NAMESPACE=uuid.UUID('942838d5-0370-4d3c-98d1-a03b6482cfaa')

def meta(path,template):
    m=Path(str(path)+'.meta')
    if not m.exists():
        guid=uuid.uuid5(ID_NAMESPACE,path.relative_to(root).as_posix()).hex
        m.write_text(re.sub(r'^guid: \w+', 'guid: '+guid,template,count=1,flags=re.M))
    return re.search(r'^guid: (\w+)',m.read_text(),re.M)[1]

for folder in [dst,dst/'Materials']:
    folder.mkdir(parents=True,exist_ok=True)
    meta(folder,(templates/'Sever.meta').read_text())
mapping=[]
for key,rgb,rough,metal,texture in json.loads((src/'palette.json').read_text()):
    path=dst/'Materials'/(key+'.mat')
    guid=meta(path,(templates/'Sever/Materials/Sever_00.mat.meta').read_text())
    mat=(templates/'Sever/Materials/Sever_00.mat').read_text().replace('Sever_00',key)
    if texture:
        tex=dst/(key+'.png')
        shutil.copyfile(src/tex.name,tex)
        tg=meta(tex,(templates/'Sever/Sever_Glass.png.meta').read_text())
        mat=re.sub(r'(    - _(BaseMap|MainTex):\n        m_Texture: )\{[^}]*\}',lambda m:m[1]+f'{{fileID: 2800000, guid: {tg}, type: 3}}',mat)
        rgb=[1,1,1]
    color='{'+', '.join(f'{k}: {v:.6g}' for k,v in zip('rgba',rgb+[1]))+'}'
    for prop,val in [('BaseColor',color),('Color',color),('Metallic',metal),('Smoothness',1-rough)]:
        mat=re.sub(r'(?m)^    - _'+prop+': .*',f'    - _{prop}: {val}',mat)
    mat=mat.replace('m_EnableInstancingVariants: 0','m_EnableInstancingVariants: 1')
    path.write_text(mat)
    mapping.append(f"""  - first:
      type: UnityEngine:Material
      assembly: UnityEngine.CoreModule
      name: {key}
    second: {{fileID: 2100000, guid: {guid}, type: 2}}
""")
fbx=dst/'Shakhterov68A.fbx'
shutil.copyfile(src/fbx.name,fbx)
guid=meta(fbx,(templates/'Sever/TRC_Sever.fbx.meta').read_text())
mp=fbx.with_suffix('.fbx.meta')
mp.write_text(re.sub(r'(?s)  externalObjects:\n.*?(?=  materials:)', '  externalObjects:\n'+''.join(mapping),mp.read_text(),count=1))
print(guid)
