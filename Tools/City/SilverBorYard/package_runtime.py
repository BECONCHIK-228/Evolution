from pathlib import Path
import json,hashlib,uuid,sys,math,shutil,os
D=Path(__file__).parent
OUT=Path(os.environ.get('CITYBUILD_OUT',str(D))).expanduser().resolve()
repo=Path(os.environ.get('EVOLUTION_ROOT',str(Path.home()/'Documents/GitHub/Evolution'))).expanduser().resolve()
if OUT==repo or repo in OUT.parents or OUT in repo.parents:raise RuntimeError('CITYBUILD_OUT must be an isolated directory outside checkout')
P=OUT/'package'
R=D/'inputs'
data=json.loads((R/'runtime-tile.json').read_text())
models=json.loads((R/'west.json').read_text())['models']+json.loads((R/'east.json').read_text())['models']
stats=json.loads((OUT/'qa/stats.json').read_text());trees=json.loads((OUT/'qa/plantings.json').read_text())
t=(D/'runtime.cs.template').read_text()
def num(x):return f'{float(x):.6f}f'
roads=[]
for r in data['roads']:
 if r['id'] not in stats['guardRoadIds']:continue
 v=r['local']; pts=[v[0],v[len(v)//2],v[-1]]
 fields=[repr(str(r['id'])).replace("'",'"'),str(len(v)),str(r['kind']),num(r['width'])]+['new Vector2('+num(p['x'])+','+num(p['z'])+')' for p in pts]
 roads.append('      new SilverBorRoadSig('+','.join(fields)+'),')
plant=[]
for a in trees:plant.append('      ("'+a['kind']+'",'+','.join(map(num,[a['world'][0]-1024,a['world'][1]-2048,a['yaw'],a['scale']]))+'),')
# Conservative bounds for unexpected new manual surfaces/roads; fixed localized area only.
for key,value in dict(HOUSES=','.join('"'+str(m['id'])+'"' for m in models),ROADS='\n'.join(roads),PLANTS='\n'.join(plant),MINX=num(1320-1024),MAXX=num(1950-1024),MINZ=num(2500-2048),MAXZ=num(2878-2048)).items():t=t.replace('__'+key+'__',value)
cs=P/'Game/Assets/Scripts/CitySilverBorYard.cs';cs.parent.mkdir(parents=True,exist_ok=True);cs.write_text(t)
asset=P/'Game/Assets/Resources/Kemerovo/SilverBorYard.bytes'
def guid(path):return uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/SilverBorYard/'+str(path.relative_to(P))).hex
cs.with_suffix('.cs.meta').write_text('fileFormatVersion: 2\nguid: '+guid(cs)+'\n')
asset.with_suffix('.bytes.meta').write_text('fileFormatVersion: 2\nguid: '+guid(asset)+'\nTextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
# Reproducible authoring source and source summaries.
tool=P/'Tools/City/SilverBorYard';tool.mkdir(parents=True,exist_ok=True)
for nm in ['site_plan.py','narrow_fixes.py','build_site.py','runtime.cs.template','package_runtime.py','verify_binary.py','export_editable_blender.py','retail_tiles.py','README.md']:
 shutil.copy2(D/nm,tool/nm)
inp2=tool/'inputs';inp2.mkdir(exist_ok=True)
for nm in ['runtime-tile.json','west.json','east.json']:
 shutil.copy2(R/nm,inp2/nm)
qa2=tool/'qa';qa2.mkdir(exist_ok=True)
for nm in ['stats.json','yard-probes.json','entrances-resolved.json','plantings.json','surfaces.json','plan.png']:
 shutil.copy2(OUT/'qa'/nm,qa2/nm)
(OUT/'HOOK.txt').write_text('Add exactly after PrepareQuarter7684Yard(edits, materials, physics, collision); in CityChunk.Build:\n            PrepareSilverBorYard(edits, materials, physics, collision);\n')
manifest={'format':'SilverBorYard R1.4','source_cell':[1,2],'hook':'PrepareSilverBorYard(edits, materials, physics, collision);','activeFlag':'SilverBorYardActive','preference':'Panos.SilverBor.YardEnabled','stage_names':'SBY_','targetIds':[str(m['id']) for m in models],'inputs':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in R.iterdir() if f.is_file() and f.name!='Shakhterov7684Yard.bytes'},'protectedLegacySha256':'f76661849a6c640b5a09e6fbbbf66ca891c61a60943a4e291a961abe8160842c','files':{str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.rglob('*') if f.is_file()}}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in manifest['files'].items() if k.startswith('Game/')},indent=2))
