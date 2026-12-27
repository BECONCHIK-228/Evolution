"""Install Blender export in the local Unity project, preserving asset references."""
from pathlib import Path
import json,re,shutil,uuid,sys

root=Path(__file__).resolve().parents[2]
name='Shakhterov97' if '--97' in sys.argv else 'Shakhterov95'
if '--school34' in sys.argv: name='School34'
src=root/'outputs'/name
base=root/'Game/Assets/City/Buildings'
dst=base/name
def meta(path,template):
    path=Path(str(path)+'.meta')
    if not path.exists():
        path.write_text(re.sub(r'^guid: \w+', 'guid: '+uuid.uuid4().hex,template,count=1,flags=re.M))
    return re.search(r'^guid: (\w+)',path.read_text(),re.M)[1]

for folder in [dst,dst/'Materials']:
    folder.mkdir(exist_ok=True)
    meta(folder,(base/'Sever.meta').read_text())
mapping=[]
for key,rgb,rough,metal,texture in json.loads((src/'palette.json').read_text()):
    shared=base/'Shakhterov95/Materials'/(key+'.mat')
    if name=='School34' and not shared.exists(): shared=base/'Shakhterov97/Materials'/(key+'.mat')
    if name!='Shakhterov95' and shared.exists():
        guid=re.search(r'^guid: (\w+)',Path(str(shared)+'.meta').read_text(),re.M)[1]
    else:
        path=dst/'Materials'/(key+'.mat')
        guid=meta(path,(base/'Sever/Materials/Sever_00.mat.meta').read_text())
        mat=(base/'Sever/Materials/Sever_00.mat').read_text().replace('Sever_00',key)
        if texture:
            tex=dst/(key+'.png')
            shutil.copyfile(src/tex.name,tex)
            tg=meta(tex,(base/'Sever/Sever_Glass.png.meta').read_text())
            mat=re.sub(r'(    - _(BaseMap|MainTex):\n        m_Texture: )\{[^}]*\}',lambda m:m[1]+f'{{fileID: 2800000, guid: {tg}, type: 3}}',mat)
            rgb=[1,1,1]
        color='{'+', '.join(f'{k}: {v:.6g}' for k,v in zip('rgba',rgb+[1]))+'}'
        for prop,val in [('BaseColor',color),('Color',color),('Metallic',metal),('Smoothness',1-rough)]:
            mat=re.sub(r'(?m)^    - _'+prop+': .*',f'    - _{prop}: {val}',mat)
        path.write_text(mat)
    mapping.append(f"""  - first:
      type: UnityEngine:Material
      assembly: UnityEngine.CoreModule
      name: {key}
    second: {{fileID: 2100000, guid: {guid}, type: 2}}
""")
fbx=dst/(name+'.fbx')
shutil.copyfile(src/fbx.name,fbx)
guid=meta(fbx,(base/'Sever/TRC_Sever.fbx.meta').read_text())
mp=fbx.with_suffix('.fbx.meta')
mp.write_text(re.sub(r'(?s)  externalObjects:\n.*?(?=  materials:)', '  externalObjects:\n'+''.join(mapping),mp.read_text(),count=1))
print(guid)
