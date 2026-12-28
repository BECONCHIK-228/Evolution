#!/usr/bin/env python3
"""Compare all 528 native Route10 fixtures with old/new exact rail curves. No repo edits."""
import argparse, json, math, sys, re, hashlib, collections
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True);ap.add_argument('--asset',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--before',type=Path);ap.add_argument('--decorative',type=Path);ap.add_argument('--revision',type=Path);a=ap.parse_args();d=a.work
sys.path.insert(0,str(d/'streetscape'));from build_streetscape import Index, right, add, load
base=d/'smooth_rail/geometry/Game/Assets/Resources/Kemerovo';before=a.before or base/'TramNetwork.asset'
parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
def add3(a,b,t=1):return tuple(x+y*t for x,y in zip(a,b))
def rails(asset):
 text=asset.read_text();nodes=[parse(l) for l in text.split('  edges:')[0].splitlines() if l.startswith('  - point: ')];idx=Index();rows={}
 for e,b in enumerate(re.split(r'^  - a: ',text.split('  edges:')[1].split('  start:')[0],flags=re.M)[1:]):
  def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
  if field('route')!='10':continue
  i=int(b.splitlines()[0]);j=int(field('b'));p=nodes[i];q=nodes[j];u=add3(p,parse(field('from')));v=add3(q,parse(field('to')));last=p;rows[e]=(p,u,v,q)
  N=max(2,math.ceil(math.dist(p,q)/.40))
  for j in range(1,N+1):
   t=j/N;s=1-t;w=tuple(s*s*s*x+3*s*s*t*y+3*s*t*t*z+t*t*t*w for x,y,z,w in zip(p,u,v,q));idx.put((last[0],last[2]),(w[0],w[2]),{'edge':e},18);last=w
 return idx,rows
old,oldc=rails(before);new,newc=rails(a.asset);changed=[k for k in oldc if oldc[k]!=newc.get(k)];deco=Index()
dd=load(a.decorative or base/'Route10DecorativeRails.json')
for ps in ([[(p['p']['x'],p['p']['z']) for p in section['points']] for section in dd['sections']] if isinstance(dd,dict) else [dd]):
 for u,v in zip(ps,ps[1:]):deco.put(u,v,{},18)
m=load(d/'streetscape/manifest.json');vis={o['id']:o for o in m['objects']};head={o['id']:m['revision'] for o in m['objects']}
for n in ['road_refinement/streetscape/delivery/Tools/City/Route10/streetscape/access_walks.json','platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json','decorative_rail/streetscape/delivery/Tools/City/Route10/streetscape/fixture_relocations.json','smooth_rail/walkways/delivery/Tools/City/Route10/streetscape/rounded_junction_signals.json']:
 doc=load(d/n)
 for c in doc['changes']:vis[c['object']['id']]=c['object'];head[c['object']['id']]=doc['revision']
for o in load(d/'lighting/manifest.json')['objects']:vis[o['id']]=o;head[o['id']]='f37f215fb06f5fbfa6bfd4500e1b096a'
for r in load(d/'decorative_rail/road/lamp_relocations.json')['relocations']:vis[r['id']]=r['value'];head[r['id']]='4f1b9e7608ec5daebb29efef6ed4d739'
original=dict(vis)
if a.revision:
 doc=load(a.revision)
 for c in doc['changes']:vis[c['object']['id']]=c['object'];head[c['object']['id']]=doc['revision']
assert len(vis)==528
# Native model ground footprints; overhead lamps have a separate non-solid high arm.
def dims(o):
 k=o['kind'];sx,_,sz=o.get('stretch',(1,1,1))
 if k=='TramPlatform': return -.425*sx,.425*sx,0,5*sz
 if k=='AccessWalk':return -1.6*sx,1.6*sx,0,5*sz
 if k=='Curb':return -.09*sx,.09*sx,0,2*sz
 if k=='Shelter':return -2.25,2.25,-.85,.85
 if k=='Zebra':return -4.31*sx,4.31*sx,0,4*sz
 if k=='TrafficLight':return -.15,.15,-.13,.13
 if k=='RoadKit/Lamp':return -.095,.095,-.095,.095
 return -.35,.35,-.1,.1

def samples(o):
 x,y,z=o['position'];h=math.radians(o['yaw']);F=(math.sin(h),math.cos(h));S=right(F);l,h,a,b=dims(o)
 for i in range(math.ceil((h-l)/.25)+1):
  for j in range(math.ceil((b-a)/.25)+1):yield add(add((x,z),S,l+(h-l)*i/max(1,math.ceil((h-l)/.25))),F,a+(b-a)*j/max(1,math.ceil((b-a)/.25)))
def sane(x):return None if x>100000 else round(x,4)
mins={};rows=[];bad=[];worse=[];platforms=[];paint=[];nq=0
for o in vis.values():
 k=o['kind'];P=list(samples(o));nq+=len(P)
 oldmin=min(old.hit(p)[0] for p in samples(original[o['id']]));newmin=min(new.hit(p)[0] for p in P);decmin=min(deco.hit(p)[0] for p in P);omin=min(oldmin,decmin);nmin=min(newmin,decmin)
 mins[k]=min(mins.get(k,1e6),nmin)
 row=dict(id=o['id'],kind=k,source=o.get('sourceId',o.get('sourceRoad')),group=o['group'],p=o['position'],yaw=o['yaw'],oldActive=sane(oldmin),newActive=sane(newmin),decorative=sane(decmin),minClearance=sane(nmin),delta=sane(newmin-oldmin),parent=head[o['id']])
 # Only nearby object movements have practical relevance. A sampled edge clearance
 # can vary without transforming the actual fixture, e.g. a shifted rail becomes farther.
 if k!='Zebra' and nmin<1.70:bad.append(row)
 if k!='Zebra' and nmin<4.2 and newmin-oldmin<-.15:worse.append(row)
 if k=='TramPlatform':
  # Compare original slab/old track against final slab/new track at
  # corresponding normalized stations. Never compare old rail to moved slab.
  def side_samples(q,idx):
   x,y,z=q['position'];F=(math.sin(math.radians(q['yaw'])),math.cos(math.radians(q['yaw'])));S=right(F);l,h,s,t=dims(q)
   return [[idx.hit(add(add((x,z),S,lat),F,lv))[0]for lv in [s+(t-s)*i/16 for i in range(17)]]for lat in (l,h)]
  beforeSides=side_samples(original[o['id']],old);afterSides=side_samples(o,new);side=min(range(2),key=lambda i:sum(beforeSides[i]));beforeEdge=beforeSides[side];afterEdge=afterSides[side]
  row['innerOldRange']=[round(min(beforeEdge),4),round(max(beforeEdge),4)];row['innerNewRange']=[round(min(afterEdge),4),round(max(afterEdge),4)]
  row['maxBoardingEdgeShift']=round(max(abs(x-y)for x,y in zip(beforeEdge,afterEdge)),4);platforms.append(row)
 if k=='Zebra' and min(nmin,omin)<1.70 and abs(nmin-omin)>.05:paint.append(row)
 rows.append(row)
result=dict(sourceSHA256=hashlib.sha256(before.read_bytes()).hexdigest(),outputSHA256=hashlib.sha256(a.asset.read_bytes()).hexdigest(),changedEdges=len(changed),fixtures=len(rows),footprintSamples=nq,kinds=dict(collections.Counter(o['kind'] for o in vis.values())),minima={k:sane(v) for k,v in mins.items()},nonpaintClearanceBelow1_7=bad,nearbyWorsened=worse,platforms=platforms,crosswalkPaintChanges=paint,rows=rows)
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('rows','platforms')},ensure_ascii=False,indent=2));print('platform changes',[(x['id'],x['group'],x['maxBoardingEdgeShift']) for x in platforms if x['maxBoardingEdgeShift']>.005])
