from layout import *
from hashlib import sha256
import re,uuid
def guid(key):return uuid.uuid5(uuid.NAMESPACE_URL,'panos:SilverBor:west-north:'+key).hex
def meta(path,source):
 key=path.relative_to(root).as_posix()
 content=re.sub('(?m)^guid: .*','guid: '+guid(key),source)
 (root/(key+'.meta')).write_text(content)
for folder in ('Models','Textures'):
 meta(root/folder,'fileFormatVersion: 2\nguid: x\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
temp=lambda k:(root/'src'/(k+'.template')).read_text()
meta(root/'Textures/SilverWest.png',temp('atlas'))
data=json.load(open(root/'qa/candidate.json'))
reports=json.load(open(root/'qa/roundtrip.json'))
assert [d['id'] for d in data['models']]==[r['id'] for r in reports]
for d in data['models']:
 f=root/d['fbx'];assert sha256(f.read_bytes()).hexdigest()==d['sha256']
 meta(f,temp('model'))
data['textureSha256']=sha256((root/'Textures/SilverWest.png').read_bytes()).hexdigest()
data['triangles']={k:sum(d['triangles'][k] for d in data['models']) for k in ('LOD0','LOD1','Collision')}
print(data['triangles'],sum(len(d['entrances']) for d in data['models']),sum(r['hitRays'] for r in reports),sum(r['clearRays'] for r in reports))
write('integration_manifest.json',data)
write('manifest.json',data)
