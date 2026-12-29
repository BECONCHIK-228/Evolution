from pathlib import Path
import csv,sys,json,collections,math
from PIL import Image,ImageChops
a,b=map(Path,sys.argv[1:3])
def read(p):
 r=list(csv.DictReader((p/'ride.csv').open()))
 assert r and 'ray misses=' in (p/'env.txt').read_text()
 return {(x['mode'],x['phase'],int(x['frame'])):x for x in r}
x,y=read(a),read(b);assert set(x)==set(y),(len(x),len(y))
bad=[];nray=0;nposes=0;counts=collections.Counter()
for k in x:
 A,B=x[k],y[k];nposes+=1
 for name in ['bodyx','bodyy','bodyz','camx','camy','camz','speed','dist']:
  if abs(float(A[name])-float(B[name]))>.003:bad.append((k,name,A[name],B[name]))
 if A['raySignature']=='unsampled':continue
 nray+=5
 if A['raySignature']!=B['raySignature']:bad.append((k,'ray',A['raySignature'],B['raySignature']))
 if int(B['missingGround'])!=int(A['missingGround']):bad.append((k,'missingGround',A['missingGround'],B['missingGround']))
 if int(B['nearTriggerDisabled'])>int(A['nearTriggerDisabled']):bad.append((k,'trigger',A['nearTriggerDisabled'],B['nearTriggerDisabled']))
 if int(B['nearColliderDisabled'])>int(A['nearColliderDisabled']):
  # This is not absolute policy membership: transform pivot can be separate from actual shape bounds.
  counts['near_disabled_increased']+=1
imgs={}
for f in a.glob('ride-*.png'):
 if not (b/f.name).is_file():continue
 x1,y1=Image.open(f).convert('RGB'),Image.open(b/f.name).convert('RGB');assert x1.size==y1.size
 d=ImageChops.difference(x1,y1);ch=d.split();mx=ImageChops.lighter(ImageChops.lighter(ch[0],ch[1]),ch[2]);hh=mx.histogram();n=sum(hh);imgs[f.name]={'changed':n-hh[0],'over4':sum(hh[5:]),'max':max(i for i,v in enumerate(hh) if v)}
out={'samples':nposes,'ray_probes':nray,'bad_count':len(bad),'bad_examples':bad[:30],'review_counts':dict(counts),'images':imgs}
if len(sys.argv)>3:Path(sys.argv[3]).write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2));sys.exit(1 if bad or any(v['over4']>50 for v in imgs.values()) else 0)
