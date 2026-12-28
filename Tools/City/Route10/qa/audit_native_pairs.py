"""Independent transverse spacing audit of actual Unity Bake and decorative mesh points.
Each sample uses the same native edge fraction before and after; results are directed lengths.
Close opposing track detection uses a true transverse intersection, not simply nearest vertex.
Unmatched samples remain visible (single lines, diverging curves and termini are not counted as parallel).
"""
import json,sys,math,collections,statistics,bisect
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);before=Path(sys.argv[3]) if len(sys.argv)>3 else None
data=json.loads(src.read_text());prior=json.loads(before.read_text()) if before else None
CELL=16.;PAD=10.;TARGET=3.45
def xyz(v):return (v['x'],v['y'],v['z'])
def flat(v):return (v[0],v[2])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def norm(a):return mul(a,1/max(1e-10,math.hypot(*a)))
def lerp(a,b,t):return add(a,mul(sub(b,a),t))
def q(v):return tuple(round(x,4) for x in v)
class Index:
 def __init__(self):self.grid=collections.defaultdict(list)
 def put(self,a,b,e,stage,y0,y1):
  d=sub(b,a);L=math.hypot(*d)
  if L<.004:return
  row=(a,b,norm(d),e,stage,y0,y1)
  for ix in range(math.floor((min(a[0],b[0])-PAD)/CELL),math.floor((max(a[0],b[0])+PAD)/CELL)+1):
   for iz in range(math.floor((min(a[1],b[1])-PAD)/CELL),math.floor((max(a[1],b[1])+PAD)/CELL)+1):self.grid[ix,iz].append(row)
 def near(self,p):return self.grid[(math.floor(p[0]/CELL),math.floor(p[1]/CELL))]
edges=[v for v in data['edges'] if v['route']==10];index=Index();curves={};order={}
prefix=0
for e in edges:
 i=e['index'];pts=[xyz(v) for v in e['points']];length=[0.]
 for a,b in zip(pts,pts[1:]):
  length.append(length[-1]+math.dist(a,b));index.put(flat(a),flat(b),i,e['authoredStage'],a[1]+e['railHeight'],b[1]+e['railHeight'])
 curves[i]=pts,length;order[i]=prefix;prefix+=length[-1]
for way in data['decorative']:
 for a,b in zip(way['points'],way['points'][1:]):a,b=xyz(a),xyz(b);index.put(flat(a),flat(b),-1,0,a[1],b[1])
def pose(i,f):
 pts,cum=curves[i];s=cum[-1]*f;j=min(len(cum)-2,max(0,bisect.bisect_right(cum,s)-1))
 a,b=pts[j],pts[j+1];v=lerp(a,b,(s-cum[j])/max(1e-9,cum[j+1]-cum[j]))
 tang=norm(flat(sub(b,a)));return v,tang,s
emap={e['index']:e for e in edges}
def find(i,f):
 e=emap[i];p,d,s=pose(i,f);head=p[1]+e['railHeight'];p=flat(p);n=(d[1],-d[0]);hits=[]
 for a,b,t,k,stage,y0,y1 in index.near(p):
  if k==i or (k>=0 and min(abs(k-i),2403-abs(k-i))<=3):continue
  # Tangent alignment and grade are independent of nearest distance.
  c=dot(d,t)
  if c>-.92:continue
  v=sub(b,a);den=cross(n,v)
  if abs(den)<1e-9:continue
  t0=cross(sub(a,p),n)/den
  if t0<-.00001 or t0>1.00001:continue
  lat=cross(sub(a,p),v)/den;y=y0+(y1-y0)*t0
  if abs(y-head)>.24 or abs(lat)<.65 or abs(lat)>9.5:continue
  hits.append((abs(lat),lat,k,stage,c,y))
 r=dict(edge=i,f=round(f,8),p=q(p),direction=q(d),station=round(order[i]+s,3),stage=e['authoredStage'],head=round(head,3),paired=False)
 if hits:
  v=min(hits)
  r.update(paired=True,spacing=round(v[0],4),side=1 if v[1]>0 else -1,op=v[2],opStage=v[3],heading=round(math.degrees(math.acos(max(-1,min(1,-v[4])))),3),heightDelta=round(v[5]-head,4),mid=q(add(p,mul(n,v[1]/2))))
 return r
rows=[]
if prior:
 for old in prior['rows']:
  r=find(old['edge'],old['f']);r['weight']=old['weight'];rows.append(r)
else:
 for e in edges:
  i=e['index'];L=curves[i][1][-1];N=max(1,math.ceil(L/2.5))
  for j in range(N):
   r=find(i,(j+.5)/N);r['weight']=round(L/N,5);rows.append(r)
def metric(rows):
 rs=[r for r in rows if r['paired']]
 L=sum(r['weight'] for r in rows);M=sum(r['weight'] for r in rs)
 vals=sorted(rs,key=lambda r:r['spacing'])
 def quant(p):
  acc=0
  for r in vals:
   acc+=r['weight']
   if acc>=p*M:return round(r['spacing'],3)
  return None
 def l(f):return round(sum(r['weight'] for r in rs if f(r)),2)
 return dict(samples=len(rows),directedLengthM=round(L,2),pairedSamples=len(rs),pairedM=round(M,2),unpairedM=round(L-M,2),min=round(vals[0]['spacing'],3) if vals else None,p05=quant(.05),median=quant(.5),p95=quant(.95),max=round(vals[-1]['spacing'],3) if vals else None,withinTargetPlusMinus0_15=l(lambda r:abs(r['spacing']-TARGET)<=.15),withinTargetPlusMinus0_4=l(lambda r:abs(r['spacing']-TARGET)<=.4),under2_5=l(lambda r:r['spacing']<2.5),over4_5=l(lambda r:r['spacing']>4.5),rmsError=round(math.sqrt(sum(r['weight']*(r['spacing']-TARGET)**2 for r in rs)/M),4) if M else None)
groups={'all':rows,'unprotected':[r for r in rows if r['stage']==0 and (not r['paired'] or r['opStage']==0)],'authored':[r for r in rows if r['stage'] or (r['paired'] and r['opStage'])],'activeDecorative':[r for r in rows if r['paired'] and r['op']==-1],'activeActive':[r for r in rows if r['paired'] and r['op']>=0]}
summary={k:metric(v) for k,v in groups.items()}
# Continuous exceptions along active directed order, preserve degree/spacing qualification explicitly.
clusters=[];pending=[]
for r in rows:
 bad=r['paired'] and (r['spacing']<TARGET-.4 or r['spacing']>TARGET+.4)
 if (not bad or (pending and (r['station']-pending[-1]['station']>5.5 or r['stage']!=pending[-1]['stage']))) and pending:
  if sum(v['weight'] for v in pending)>10:
   clusters.append(dict(first=pending[0]['edge'],last=pending[-1]['edge'],lengthM=round(sum(v['weight']for v in pending),2),mid=pending[len(pending)//2]['p'],range=[round(min(v['spacing']for v in pending),3),round(max(v['spacing']for v in pending),3)],stage=pending[0]['stage'],opTypes=sorted(set('decorative' if v['op']==-1 else 'active' for v in pending))))
  pending=[]
 if bad:pending.append(r)
if pending and sum(v['weight']for v in pending)>10:clusters.append(dict(first=pending[0]['edge'],last=pending[-1]['edge'],lengthM=round(sum(v['weight']for v in pending),2),mid=pending[len(pending)//2]['p'],range=[min(v['spacing']for v in pending),max(v['spacing']for v in pending)],stage=pending[0]['stage']))
report=dict(targetSpacingM=TARGET,activeHash=data['activeHash'],decorativeHash=data['visualAssetHash'],summary=summary,clusters=clusters,rows=rows)
if prior:
 same=[(a,b)for a,b in zip(prior['rows'],rows) if a['paired'] and b['paired']]
 retained=sum(a['weight']for a,b in same)
 lost=sum(a['weight']for a,b in zip(prior['rows'],rows) if a['paired'] and not b['paired'])
 gained=sum(a['weight']for a,b in zip(prior['rows'],rows) if not a['paired'] and b['paired'])
 report['comparison']=dict(retainedPairM=round(retained,2),lostPairM=round(lost,2),gainedPairM=round(gained,2),improvedM=round(sum(a['weight']for a,b in same if abs(b['spacing']-TARGET)<abs(a['spacing']-TARGET)-.05),2),worsenedM=round(sum(a['weight']for a,b in same if abs(b['spacing']-TARGET)>abs(a['spacing']-TARGET)+.05),2))
out.write_text(json.dumps(report,ensure_ascii=False))
print(json.dumps(summary,indent=2));print('clusters',len(clusters));print(*sorted(clusters,key=lambda c:-c['lengthM'])[:20],sep='\n')
if prior:print('comparison',report['comparison'])
