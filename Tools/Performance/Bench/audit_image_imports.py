#!/usr/bin/env python3
"""Read-only Evolution texture audit; no importer or asset write.
Usage:
 python3 audit_import_policy.py /path/to/Game [--native /path/to/asset-audit.json]
 python3 audit_import_policy.py /path/to/candidate/Game --compare /path/to/baseline/Game
Use a native Unity CityAssetPerfAudit JSON for actual imported memory, formats and sizes.
A flag is advisory, never an instruction to reduce art or replace asset GUIDs.
"""
import argparse,collections,hashlib,json,re,struct
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('game',type=Path);p.add_argument('--native',type=Path);p.add_argument('--compare',type=Path)
a=p.parse_args();root=a.game.resolve();assert (root/'Assets').is_dir()
sha=lambda b:hashlib.sha256(b).hexdigest()
def setting(s,k):
    return next(iter(re.findall(r'^\s*'+k+r':\s*([^\n]*)$',s,re.M)),None)
def png_size(f):
    b=f.read_bytes()[:26]
    assert b[:8]==b'\x89PNG\r\n\x1a\n'
    return struct.unpack('>IIBB',b[16:26])
def inventory(game):
    for image in sorted((game/'Assets').rglob('*.png')):
        rel=image.relative_to(game).as_posix()
        meta=image.with_name(image.name+'.meta')
        if not meta.is_file():
            raise SystemExit('MISSING META '+rel)
        s=meta.read_text();guid=setting(s,'guid')
        if not guid or not re.fullmatch('[a-f0-9]{32}',guid):
            raise SystemExit('INVALID GUID '+rel)
        w,h,depth,color=png_size(image)
        # Compare importer bytes with GUID removed, deliberately include every setting.
        imp=re.sub(r'^guid: [0-9a-f]{32}\n','',s,flags=re.M)
        yield dict(path=rel,width=w,height=h,depth=depth,colorType=color,guid=guid,
                    sha=sha(image.read_bytes()),importerHash=sha(imp.encode()),
                    streaming=setting(s,'streamingMipmaps'),mips=setting(s,'enableMipMap'),
                    maxSize=setting(s,'maxTextureSize'),npot=setting(s,'nPOTScale'),
                    textureType=setting(s,'textureType'),alpha=setting(s,'alphaIsTransparency'),
                    coverage=setting(s,'mipMapsPreserveCoverage'),meta=s)
data={r['path']:r for r in inventory(root)}
if len({r['guid'] for r in data.values()})!=len(data):
    raise SystemExit('DUPLICATE TEXTURE GUID')
dups=collections.defaultdict(list)
for r in data.values():
    dups[r['sha'],r['importerHash']].append(r['path'])
for paths in dups.values():
    if len(paths)>1: print('EXACT_DUPLICATE_ADVISORY',json.dumps(paths,ensure_ascii=False))
print('PNG_COUNT',len(data))
if a.native:
    n=json.loads(a.native.read_text()); rs=n.get('textures',[])
    loaded=[r for r in rs if r.get('materialRefCount',0)>0]
    print('NATIVE_TEXTURES',len(rs),'SCENE_MIB',round(n['sceneTextureBytes']/1048576,2))
    print('NATIVE_PIPELINE',n['pipeline'],n['configuredShadowDistance'],n['cascadeN'],n['streamingQuality'])
    for row in rs:
        r=data.get(row['path'])
        if not r: continue
        if row['width']>r['width'] or row['height']>r['height']:
            print('UPSCALED_SOURCE',row['path'],r['width'],r['height'],'->',row['width'],row['height'],row['graphicsFormat'])
        # Uncompressed sign panels may intentionally preserve the original type;
        # report rather than automatically changing them.
        if row['materialRefCount']>0 and not any(k in row['graphicsFormat'] for k in ('DXT','BC')):
            print('UNCOMPRESSED_ADVISORY',row['path'],row['graphicsFormat'],round(row['runtimeBytes']/1048576,2))
        if row['read'] and row['materialRefCount']>0:
            print('CPU_READBACK_ADVISORY',row['path'])
    possible=0
    by_path={r['path']:r for r in loaded}
    for paths in dups.values():
        loads=[by_path[k] for k in paths if k in by_path]
        if len(loads)>1 and len({(r['width'],r['height'],r['graphicsFormat'],r['mipCount']) for r in loads})==1:
            possible+=sum(r['runtimeBytes'] for r in loads[1:])
    print('DUPLICATE_TEXTURE_POTENTIAL_MIB_PROFILER_NOT_GPU',round(possible/1048576,2))
if a.compare:
    baseline={r['path']:r for r in inventory(a.compare.resolve())}
    if set(data)!=set(baseline): raise SystemExit('ASSET_PATH_SET_CHANGED')
    changed=[]
    for k,r in data.items():
        b=baseline[k]
        if r['guid']!=b['guid'] or r['sha']!=b['sha']:
            raise SystemExit('SOURCE_OR_GUID_CHANGED '+k)
        if r['meta']!=b['meta']:
            if b['meta'].count('streamingMipmaps: 0')!=1 or r['meta']!=b['meta'].replace('streamingMipmaps: 0','streamingMipmaps: 1',1):
                raise SystemExit('UNEXPECTED_IMPORT_CHANGE '+k)
            if 'Assets/City/Buildings/Textures/' not in k or r['colorType']==6:
                raise SystemExit('OUTSIDE_OPAQUE_SCOPE '+k)
            changed.append(k)
    print('STREAMING_ONLY_METADATA_GUARD_PASS',len(changed))
