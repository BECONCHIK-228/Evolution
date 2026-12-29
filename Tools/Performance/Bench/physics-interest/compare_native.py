#!/usr/bin/env python3
import csv,sys,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageChops,ImageDraw
A,B,O=map(Path,sys.argv[1:]); O.mkdir(parents=True,exist_ok=True)
def rows(p,name,key):return {r[key]:r for r in csv.DictReader(open(p/name))}
a=rows(A,'probes.csv','probe');b=rows(B,'probes.csv','probe');missing=sorted(set(a)-set(b));extra=sorted(set(b)-set(a));diffs=[]
for k in sorted(set(a)&set(b)):
 if a[k]!=b[k]:diffs.append(dict(probe=k,A_hits=a[k]['hits'],B_hits=b[k]['hits'],A=a[k]['signature'],B=b[k]['signature']))
with open(O/'probe-differences.json','w') as f:json.dump(dict(missing=missing,extra=extra,diffs=diffs),f,indent=2,ensure_ascii=False)
ra=list(csv.DictReader(open(A/'scenarios.csv')));rb=rows(B,'scenarios.csv','stage');scenarios=[]
for r in ra:
 k=r['stage'];q=rb.get(k,{});scenarios.append(dict(stage=k,loaded_A=r['loaded'],loaded_B=q.get('loaded',''),active_A=r['activeColliders'],active_B=q.get('activeColliders',''),registered_B=q.get('registered',''),disabled_B=q.get('disabled','')))
imgs=[]
for p in sorted(A.glob('*.png')):
 q=B/p.name
 if not q.exists():continue
 ia=Image.open(p).convert('RGB');ib=Image.open(q).convert('RGB');assert ia.size==ib.size;d=np.abs(np.array(ia).astype('int16')-np.array(ib).astype('int16'));dr=d.max(axis=2);n=int(np.count_nonzero(dr));n1=int(np.count_nonzero(dr>1));n3=int(np.count_nonzero(dr>3));r=dict(image=p.name,changed=n,significant=n1,strong=n3,max_channel=int(d.max()),mean_channel=float(d.mean()));imgs.append(r)
 if n1>0:
  w,h=ia.width//2,ia.height//2;c=Image.new('RGB',(w*2,h*2+40),'white');txt=ImageDraw.Draw(c);txt.text((6,5),f'{p.name}; {n1} of {ia.width*ia.height} pixels RGB>1. A left; B right',fill='black');c.paste(ia.resize((w,h)),(0,20));c.paste(ib.resize((w,h)),(w,20));txt.text((6,h+22),'Original A left; diff amplified x4 right',fill='black');c.paste(ia.resize((w,h)),(0,h+40));diff=ImageChops.difference(ia,ib).point(lambda v:min(255,v*4));c.paste(diff.resize((w,h)),(w,h+40));c.save(O/(p.stem+'.jpg'),quality=92)
with open(O/'matched-images.csv','w') as f:
 if imgs:
  w=csv.DictWriter(f,fieldnames=imgs[0].keys());w.writeheader();w.writerows(imgs)
summary=dict(probe_A=len(a),probe_B=len(b),exact_probes=len(set(a)&set(b))-len(diffs),probe_mismatch=len(diffs),missing=missing,extra=extra,scenarios=scenarios,image_A=len(list(A.glob('*.png'))),image_B=len(list(B.glob('*.png'))),image_matches=len(imgs),image_max_channel=max((r['max_channel'] for r in imgs),default=-1),image_max_significant=max((r['significant'] for r in imgs),default=-1),image_max_changed=max((r['changed'] for r in imgs),default=-1))
with open(O/'summary.json','w') as f:json.dump(summary,f,indent=2)
print(json.dumps(summary,indent=2));print('probe mismatch examples:',[(x['probe'],x['A_hits'],x['B_hits']) for x in diffs[:10]])
