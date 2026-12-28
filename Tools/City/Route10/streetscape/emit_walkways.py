#!/usr/bin/env python3
"""Create scoped native walk connector class; no live scene changes."""
import argparse,uuid,json
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('manifest','template','out'):p.add_argument('--'+k,type=Path,required=True)
n=p.parse_args();d=json.loads(n.manifest.read_text())
def f(v):return str(round(v,4))+'f'
rows=[];seen=set()
for k,t in [('filletCandidates',2),('cornerCandidates',0),('crosswalkCandidates',1)]:
 for r in d[k]:
  pts=r['points'];c=r['cell'];proof=r.get('positive',[0,0]);key=(t,c[0],c[1],tuple(tuple(p) for p in pts))
  if key in seen:continue
  seen.add(key)
  rows.append('            new('+str(c[0])+','+str(c[1])+','+f(r['width'])+','+str(t)+','+f(proof[0])+','+f(proof[1])+','+','.join('new Vector2('+f(x)+','+f(z)+')' for x,z in pts)+'),')
src=n.template.read_text().replace('__ROWS__','\n'.join(rows));out=n.out/'Game/Assets/Scripts/CityRoute10Walkways.cs';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(src)
Path(str(out)+'.meta').write_text('fileFormatVersion: 2\nguid: '+uuid.uuid5(uuid.NAMESPACE_URL,'https://evolution.local/kmr/tram10/walkway-connections').hex+'\n')
print('candidate records',len(seen),'class length',len(src))
