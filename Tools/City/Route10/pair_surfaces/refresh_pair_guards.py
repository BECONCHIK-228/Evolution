#!/usr/bin/env python3
'''Refresh only exact guard endpoint positions after a separately approved common-axis correction.
No reclassification, links, curve, road, width, or height changes are performed.'''
from pathlib import Path
import argparse,json,math,re,hashlib,copy
p=argparse.ArgumentParser();p.add_argument('--pairs',type=Path,required=True);p.add_argument('--asset',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--distance-limit',type=float,default=2);p.add_argument('--max-rows',type=int,default=50);a=p.parse_args()
old=json.loads(a.pairs.read_text());data=copy.deepcopy(old);plan=json.loads(a.plan.read_text());raw=a.asset.read_text();head,edges=raw.split('  edges:',1)
V=lambda s:tuple(map(float,re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',s).groups()));nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];chunks=re.split(r'^  - a: ',edges,flags=re.M)[1:];f=lambda c,k:re.search(r'^    '+k+r': (.*)$',c,re.M)[1]
native=[i for i,c in enumerate(chunks)if f(c,'route')=='10'];assert len(native)==len(plan['points']);lookup={k:i for i,k in enumerate(native)}
changed=[]
for g in data['edges']:
 k=g['index'];i=lookup[k];c=chunks[k];assert int(f(c,'bed'))==g['bed']==plan['points'][i]['bed'] and f(c,'authoredStage')=='0'
 endpts=[(nodes[int(c.splitlines()[0])],plan['points'][i]['p']),(nodes[int(f(c,'b'))],plan['points'][(i+1)%len(native)]['p'])]
 oldrow=copy.deepcopy(g);d=0
 for label,(n,q) in zip(('a','b'),endpts):
  assert math.dist(n,(q['x'],q['y'],q['z']))<.004
  dist=math.dist((g[label]['x'],g[label]['y']),(q['x'],q['z']));d=max(d,dist)
  if dist>.0002:g[label]={'x':q['x'],'y':q['z']}
 if d>.0002:
  assert d<=a.distance_limit,(k,d);changed.append({'index':k,'old':oldrow,'new':g,'maxShiftM':d})
assert 0<len(changed)<=a.max_rows,(len(changed),a.max_rows)
assert data['pairs']==old['pairs'] and all(x['index']==y['index'] and x['bed']==y['bed'] for x,y in zip(old['edges'],data['edges']))
a.out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n');a.manifest.write_text(json.dumps({'nativeSHA':hashlib.sha256(a.asset.read_bytes()).hexdigest(),'planSHA':hashlib.sha256(a.plan.read_bytes()).hexdigest(),'inputPairSHA':hashlib.sha256(a.pairs.read_bytes()).hexdigest(),'outputPairSHA':hashlib.sha256(a.out.read_bytes()).hexdigest(),'rows':changed,'linksUnchanged':len(data['pairs'])},ensure_ascii=False,indent=2)+'\n');print('pair guards updated',len(changed),'links unchanged',len(data['pairs']))
