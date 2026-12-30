from pathlib import Path
import re,hashlib
P=Path(__file__).resolve().parents[1];m=P/'models';ref=Path.home()/'Evolution-Git/Game/Assets/City/Buildings/Aurora93'
def guid(s):return hashlib.sha256(('Evolution/12-13/NorthMid/'+s).encode()).hexdigest()[:32]
for suffix in ('.png.meta','.mat','.mat.meta'):
 st=(ref/('Aurora93_Atlas'+suffix)).read_text().replace('Aurora93_Atlas','NorthMid_Atlas').replace('1f357fcc3929442ddcee407957a69558',guid('texture')).replace('8514c2e00de8aa9b47d60d780235a0a3',guid('material')).replace('isReadable: 1','isReadable: 0');(m/('NorthMid_Atlas'+suffix)).write_text(st)
template=next(ref.glob('House*.fbx.meta')).read_text().replace('Aurora93_Atlas','NorthMid_Atlas').replace('8514c2e00de8aa9b47d60d780235a0a3',guid('material'))
for f in m.glob('*.fbx'):(m/(f.name+'.meta')).write_text(re.sub(r'^guid: .*$', 'guid: '+guid(f.name),template,flags=re.M))
