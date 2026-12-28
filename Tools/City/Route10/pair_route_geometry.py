#!/usr/bin/env python3
"""Systematic geometry pairing of real opposite rail centre lines, in native graph.
Stage outputs in separate directory, preserving old graph/levels and protected places.
No external numerical dependencies. Native directions and display-only counterpart
have independent sample chainages; a common locally smoothed centre and parallel
normal offsets generate a pair, not independently snapped OSM tracks.
"""
import argparse,bisect,collections,hashlib,json,math,re,statistics
from pathlib import Path
arg=argparse.ArgumentParser();arg.add_argument('--repo',type=Path,required=True);arg.add_argument('--out',type=Path,required=True);arg.add_argument('--audit-only',action='store_true');arg.add_argument('--baseline',type=Path);args=arg.parse_args();R=args.repo;OUT=args.out;S=R/'Tools/City/Route10/source';BASE=args.baseline or R;AS=Path('Game/Assets/Resources/Kemerovo/TramNetwork.asset');PL=Path('Game/Assets/Editor/Route10Data/Route10RailPlan.json');DE=Path('Game/Assets/Resources/Kemerovo/Route10DecorativeRails.json');SRC=Path('Tools/City/Route10/source')
read=lambda p:json.loads(p.read_text());dump=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
add=lambda a,b:tuple(x+y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));mul=lambda a,t:tuple(x*t for x in a);dot=lambda a,b:sum(x*y for x,y in zip(a,b));norm=lambda v:mul(v,1/max(1e-8,math.hypot(*v)));cross=lambda a,b:a[0]*b[1]-a[1]*b[0];flat=lambda a:(a[0],a[2]);lerp=lambda a,b,t:add(mul(a,1-t),mul(b,t));right=lambda v:(v[1],-v[0]);clamp=lambda x,a,b:min(b,max(a,x));smooth=lambda t:(lambda z:z*z*(3-2*z))(clamp(t,0,1));length=lambda a:math.hypot(*a)
V=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups());asset=(BASE/AS).read_text();plan=read(BASE/PL);head,tail=asset.split('  edges:',1);nodes=[V(l) for l in head.splitlines() if l.startswith('  - point: ')];blocks=re.split(r'^  - a: ',tail,flags=re.M);field=lambda b,k:re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
E={};ids=[];degree=collections.defaultdict(lambda:[0,0]);start=3+plan['direction2']
for i,b in enumerate(blocks[1:]):
 a,d=int(b.splitlines()[0]),int(field(b,'b'));degree[a][1]+=1;degree[d][0]+=1
 if field(b,'route')!='10':continue
 A,D=nodes[a],nodes[d];C=[A,add(A,V(field(b,'from'))),add(D,V(field(b,'to'))),D];ids.append(i); E[i]=dict(a=a,b=d,C=C,stage=int(field(b,'authoredStage')),bed=int(field(b,'bed')),path=0 if i<start else 1)
idx={e:i for i,e in enumerate(ids)};assert len(ids)==len(plan['points'])
def curve(C,t):
 u=1-t;return tuple(u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(*C))
def deriv(C,t):
 u=1-t;A,B,C,D=C;return tuple(3*(u*u*(b-a)+2*u*t*(c-b)+t*t*(d-c)) for a,b,c,d in zip(A,B,C,D))
class Grid:
 def __init__(self):self.g=collections.defaultdict(list)
 def put(self,a,b,o,pad):
  for x in range(math.floor((min(a[0],b[0])-pad)/24),math.floor((max(a[0],b[0])+pad)/24)+1):
   for z in range(math.floor((min(a[1],b[1])-pad)/24),math.floor((max(a[1],b[1])+pad)/24)+1):self.g[(x,z)].append((a,b,o))
 def get(self,p):return self.g[(math.floor(p[0]/24),math.floor(p[1]/24))]
def projection(p,a,b):
 v=sub(b,a);t=clamp(dot(sub(p,a),v)/max(1e-9,dot(v,v)),0,1);q=add(a,mul(v,t));return math.dist(p,q),t
class PathSamples:
 def __init__(self):self.rows=[];self.ss=[];self.end=0
 def append(self,p,edge,t):
  if self.rows:self.end+=math.dist(self.rows[-1][1],p)
  self.rows.append((self.end,p,edge,t));self.ss.append(self.end)
 def at(self,s):
  i=max(0,min(len(self.ss)-2,bisect.bisect_right(self.ss,s)-1));a,b=self.rows[i:i+2];t=clamp((s-a[0])/max(1e-8,b[0]-a[0]),0,1);p=lerp(a[1],b[1],t);v=norm(flat(sub(b[1],a[1])));return p,v,a[2]
P=[PathSamples(),PathSamples(),PathSamples()];T=Grid();stagegrid=Grid();stops=Grid()
for e,k in E.items():
 c=k['C'];a=P[k['path']];n=max(2,math.ceil(sum(math.dist(p,q) for p,q in zip(c,c[1:]))/.65))
 if not a.rows:a.append(c[0],e,0)
 k['s0']=a.end
 for j in range(1,n+1):
  p=curve(c,j/n);a.append(p,e,j/n)
 k['s1']=a.end
D=read(BASE/DE);DP=D['sections'][0]['points'];
for j,o in enumerate(DP):p=o['p'];P[2].append((p['x'],p['y'],p['z']),j,0)
for i,path in enumerate(P):
 for j,(a,b) in enumerate(zip(path.rows,path.rows[1:])):
  x,z=flat(a[1]),flat(b[1]);
  if math.dist(x,z)<.005:continue
  e=b[2];o=dict(path=i,edge=e,s0=a[0],s1=b[0],y=(a[1][1]+b[1][1])/2,stage=E[e]['stage'] if i!=2 else 0)
  T.put(x,z,o,10)
# Existing authored rail axes represent baked friend geometry, not free rails.
for typ in ('stageRails',):
 payload=read(S/'rail_axes.json')[typ]
 for points in (payload.values() if isinstance(payload,dict) else [x['rows'] for x in payload]):
  for p in points:xy=tuple(p['xz']);stagegrid.put(xy,xy,typ,12)
for o in read(R/'Tools/City/Route10/streetscape/manifest.json')['stops']:
 # The specifically identified screenshot at Кузбасскомплект requires its
 # platform and paired stop marker to move with the rails; their safe relocation
 # is provided by the independent streetscape stage. All other stops stay fixed.
 if o['stopId'] in (3286618230,3338622398,3170777598,1141232654,3338626360,906027271):continue
 p=tuple(o['anchor']);stops.put(p,p,o,46)
def station_boost(p):
 if -2280<p[0]<-2130 and -2880<p[1]<-2610:return smooth(min(p[1]+2880,-2610-p[1])/40)
 return 0.
def flyover(p):return -1740<p[0]<-1510 and -1660<p[1]<-1390
def protection(p,y,path,e):
 if path!=2 and (E[e]['stage'] or degree[E[e]['a']]!=[1,1] or degree[E[e]['b']]!=[1,1]):return 0,'authored_or_switch'
 if path!=2 and abs(y-.1)>.05 and not flyover(p):return 0,'elevated'
 # Preserve real station turns, and all platform/access precincts.
 d=min((math.dist(p,a) for a,b,o in stops.get(p)),default=1e6)
 sd=min((math.dist(p,a) for a,b,o in stagegrid.get(p)),default=1e6)
 w=smooth((d-18)/20)*smooth((sd-5)/10)
 # Real southern near-overlapping turnout and northern turning complex are
 # not ordinary opposing parallel tracks. Keep their geometry intact.
 w*=smooth((math.dist(p,(-2806.,-4750.))-24)/22)
 w*=smooth((math.dist(p,(-33.,3905.))-24)/22)
 if flyover(p):w*=smooth((p[1]+1660)/27)
 if -2150<p[0]<-1990 and -2450<p[1]<-2320:w*=smooth((-2400-p[1])/35) # protect transition from flat approach to bridge
 return w,'stop' if d<38 else 'authored_axis' if sd<15 else ''
# Widths of actual motor road profiles; one-way same-name median association.
raw={r['id']:r for r in read(S/'roads_near.json')};kmc=read(S/'kmc_roads_near.json');prof={}
for f in (R/'Tools/City/Route10/roads/road_manifest.json',R/'Tools/City/Route10/roads/refinement/manifest.json'):
 if f.exists():prof.update({(str(x['id']),tuple(x['cell'])):x for x in read(f)['sections']})
road=Grid()
for r in kmc:
 m=raw.get(r['osm_id'],{});o=prof.get((str(r['kmc_id']),tuple(r['cell'])),{});ps=o.get('points',[(x,z) for x,_,z in r['points']]);width=o.get('width',r['width']);name=m.get('name','');tags=m.get('tags',{});hw=m.get('highway','')
 if r['kind']==0 or hw in ('footway','path','pedestrian','steps','cycleway') or width<3:continue
 for a,b in zip(ps,ps[1:]):
  if math.dist(a,b)<.01:continue
  road.put(tuple(a),tuple(b),dict(id=r['osm_id'],width=width,name=name,oneway=tags.get('oneway') in ('yes','1','true','-1'),highway=hw),36)
def intersects(p,d,a,b):
 v=norm(sub(b,a));dt=dot(d,v);n=right(d);w=sub(b,a);den=cross(n,w)
 if abs(den)<1e-9:return
 ds=cross(sub(a,p),w)/den;u=cross(sub(a,p),n)/den
 if -.00001<=u<=1.00001:return ds,clamp(u,0,1),dt

def roadinfo(mid,d,spacing):
 candidates=[];embedded=[];side=[]
 for a,b,r in road.get(mid):
  hit=intersects(mid,d,a,b)
  if not hit or abs(hit[2])<.94 or abs(hit[0])>30:continue
  x,_,h=hit
  if r['oneway'] and r['name'] and r['width']>=7 and r['highway'] in ('primary','secondary','trunk','tertiary','motorway'):candidates.append((x,h,r))
  if not r['oneway'] and r['width']>=6.5 and abs(x)+spacing*.5<r['width']*.5+.35:embedded.append((abs(x),x,r))
  edge=x-math.copysign(r['width']/2,x)
  if abs(x)>r['width']/2 and .35<abs(edge)<8 and abs(edge)>spacing/2-.65 and r['width']>=5.5:side.append((abs(edge),edge,r))
 pairs=[]
 for l,ld,u in candidates:
  if l>=0:continue
  for r,rd,v in candidates:
   if r<=0 or u['name']!=v['name'] or ld*rd>=0:continue
   low=l+u['width']/2;high=r-v['width']/2;gap=high-low
   if gap<5.8 or low>-.3 or high<.3:continue
   if -spacing/2<low-.7 or spacing/2>high+.7:continue
   pairs.append((r-l,low,high,u['name'],u['id'],v['id']))
 if pairs:
  _,l,r,name,a,b=min(pairs);return dict(kind='median',lo=l,hi=r,bias=(l+r)/2,name=name,roads=[a,b])
 # A road containing both existing tracks, not a random perpendicular cross street.
 if embedded:
  _,a,r=min(embedded,key=lambda x:x[0]);return dict(kind='embedded',lo=a-r['width']/2,hi=a+r['width']/2,bias=a,name=r['name'],roads=[r['id']])
 if side:
  _,a,r=min(side,key=lambda x:x[0]);return dict(kind='side',edge=a,bias=0,name=r['name'],roads=[r['id']])
 return dict(kind='separate',bias=0)
rows=[];reason=collections.Counter();nprobes=math.ceil(P[0].end/2.0);step=P[0].end/nprobes
for k in range(nprobes+1):
 s0=k*step;p3,d,e=P[0].at(s0);p=flat(p3);n=right(d);choices=[]
 for a,b,o in T.get(p):
  if o['path']==0:continue
  hit=intersects(p,d,a,b)
  if not hit:continue
  gap,f,h=hit
  # The surveyed Logovoe/Suvorova pinch is two real continuous tracks,
  # not a turnout. Permit its unusually close spacing so the common
  # geometry solves it instead of breaking correspondence at 1.8 m.
  low=0.85 if -1535<p[0]<-1350 and -1310<p[1]<-1120 else 1.8
  if h>-.91 or not low<=abs(gap)<=8.2:continue
  # Decorative Y represents bedding rather than head; all actual flat surface.
  if o['path']==1 and abs(o['y']-p3[1])>.16:continue
  choices.append((abs(gap),gap,f,h,o))
 if not choices:reason['no_parallel_opposite']+=1;rows.append(None);continue
 dist,gap,f,h,o=min(choices,key=lambda q:q[0]);p2=add(p,mul(n,gap));s2=o['s0']+f*(o['s1']-o['s0']);mid=lerp(p,p2,.5);pp,v2,e2=P[o['path']].at(s2)
 w,r0=protection(p,p3[1],0,e);w2,r1=protection(p2,pp[1],o['path'],o['edge']);w=min(w,w2)
 rd=roadinfo(mid,d,dist)
 row=dict(s=s0,e=e,p=p,p2=p2,s2=s2,e2=o['edge'],path=o['path'],mid=mid,dir=d,dir2=v2,spacing=dist,sign=1 if gap>0 else -1,w=w,protect=r0 or r1,road=rd)
 rows.append(row)
 if w<.01:reason[row['protect'] or 'protected']+=1
# Require true longitudinal, mutually monotone pairing rather than incidental crossing.
segments=[];cur=[]
for i,row in enumerate(rows):
 if row is None:
  if cur:segments.append(cur);cur=[]
  continue
 if cur:
  prev=cur[-1]
  if row['path']!=prev['path'] or row['sign']!=prev['sign'] or not -5.8<row['s2']-prev['s2']<-.15 or math.dist(row['mid'],prev['mid'])>4.5 or abs(row['spacing']-prev['spacing'])>1.3:
   segments.append(cur);cur=[]
 cur.append(row)
if cur:segments.append(cur)
segments=[c for c in segments if len(c)>=9]
for j,c in enumerate(segments):
 for i,v in enumerate(c):v['segment']=j
print('GLOBAL BASELINE',nprobes+1,'samples',sum(map(len,segments)),'stable paired',len(segments),'segments:',dict(reason))
print('pair summaries:')
for j,c in enumerate(segments):
 w=[v for v in c if v['w']>.5];d=[v['spacing'] for v in w];bad=[v for v in w if abs(v['spacing']-3.45)>.25]
 if not d:continue
 print(j,'edges',c[0]['e'],c[-1]['e'],'opposite',c[0]['path'],c[0]['e2'],c[-1]['e2'],'len',round(c[-1]['s']-c[0]['s']), 'editable',len(w),'spacing',round(min(d),2),round(statistics.median(d),2),round(max(d),2),'bad',len(bad),'center',tuple(round(x) for x in c[len(c)//2]['mid']))
if args.audit_only:
 dump(OUT/'pair_audit_before.json',dict(segments=segments,reason=dict(reason)));raise SystemExit
# Generate stable shared centre curve and 3.45m normal offsets.
# Use a compact seven-sample smoothing kernel (12m span), not global splines.
# Original stop/bridge/author stage protection and segment endpoint taper are enforced.
fields=[[],[],[]];target_rows=[];target_spacing=3.45
for j,c in enumerate(segments):
 mids=[v['mid'] for v in c];targets=[]
 # First establish a common center from actual road cross sections where safe.
 for i,v in enumerate(c):
  rd=v['road'];bias=0.;sp=target_spacing
  if rd['kind']=='median':
   gap=rd['hi']-rd['lo'];safe=max(3.0,gap-2.95);sp=min(sp,safe)
   # Small ordinary offset is acceptable; physically near the road or obvious
   # sustained asymmetry should center. 2.5m max within the actual median.
   cap=2.5+1.8*station_boost(v['mid']);desired=clamp(rd['bias'],-cap,cap)
   if abs(desired)>.35:bias=desired
   roomlo=rd['lo']+sp/2+1.35;roomhi=rd['hi']-sp/2-1.35
   if roomlo<=roomhi:bias=clamp(bias,roomlo,roomhi)
  elif rd['kind']=='embedded':
   # Existing paired tracks share the same asphalt corridor. Keep their combined
   # common center if they already fit; correct if too close to outer lane edge.
   lo=rd['lo']+sp/2+1.38;hi=rd['hi']-sp/2-1.38
   if lo<=hi:bias=clamp(0,lo,hi)
  elif rd['kind']=='side':
   a=rd['edge'];safe=abs(a)-sp/2-1.42
   if safe<0:bias=math.copysign(min(1.7,-safe),-a)
  targets.append((add(v['mid'],mul(right(v['dir']),bias)),sp,bias))
 # Compact moving average over offsets and original midpoint. Offset averages
 # suppress abrupt lane-width-tag changes while preserving true long bends.
 smooth_mid=[];smooth_sp=[]
 for i,v in enumerate(c):
  pts=[(max(0,min(len(c)-1,i+k)),w) for k,w in zip(range(-3,4),(1,3,6,8,6,3,1))];M=tuple(sum(targets[k][0][a]*w for k,w in pts)/28 for a in range(2));
  # The actual original paired midpoint can curve. Limit change, and avoid
  # smoothing across strong road width transitions more than available room.
  smooth_mid.append(M);smooth_sp.append(sum(targets[k][1]*w for k,w in pts)/28)
 for i,v in enumerate(c):
  t=norm(sub(smooth_mid[min(len(c)-1,i+2)],smooth_mid[max(0,i-2)]));n=right(t);M=smooth_mid[i];sp=smooth_sp[i]
  # Clamp centre to actual road envelope when both lines are parallel enough.
  rd=v['road']
  if rd['kind'] in ('median','embedded'):
   oldn=right(v['dir']);available=rd['hi']-rd['lo'];clear=1.36;lo=rd['lo']+sp*.5+clear;hi=rd['hi']-sp*.5-clear
   if lo<=hi:
    signed=dot(sub(M,v['mid']),oldn);M=add(M,mul(oldn,clamp(signed,lo,hi)-signed))
  elif rd['kind']=='side':
   edge=rd['edge'];oldn=right(v['dir']);signed=dot(sub(M,v['mid']),oldn);limit=edge-math.copysign(sp/2+1.42,edge)
   wanted=min(signed,limit) if edge>0 else max(signed,limit)
   M=add(M,mul(oldn,clamp(wanted,-1.7,1.7)-signed))
  # No major deviation from physical map, and stop precincts remain immobile.
  dmid=sub(M,v['mid']);m=length(dmid)
  cap=2.65+1.8*station_boost(v['mid'])
  if m>cap:M=add(v['mid'],mul(dmid,cap/m))
  # Station clearance and protected axis conditions dominate. Stable segments
  # start/end with a gradual 28m taper. Avoid collapsing real switches/turnouts.
  w=v['w']*smooth(min(i,len(c)-1-i)*step/28)
  # Very wide diverging tracks are typically actual branches or island stop
  # entrances. Only treat sustained stable pairs. 5.8m..8.2m taper away.
  w*=1-smooth((v['spacing']-7.5)/.7)
  qA=sub(M,mul(n,v['sign']*sp*.5));qB=add(M,mul(n,v['sign']*sp*.5));dA=sub(qA,v['p']);dB=sub(qB,v['p2'])
  largest=max(length(dA),length(dB));factor=min(1.,(2.8+1.8*station_boost(v['mid']))/max(.001,largest));w*=factor
  # Project away tangential displacement (parameterization doesn't affect shape,
  # but retaining chainage station gives more stable native controls).
  a=mul(dA,w);b=mul(dB,w);fields[0].append((v['s'],a));fields[v['path']].append((v['s2'],b));target_rows.append(dict(s=v['s'],s2=v['s2'],edge=v['e'],opposite=v['e2'],path=v['path'],before=v['spacing'],target=sp,weight=w,p=v['p'],p2=v['p2'],dA=a,dB=b,road=rd['kind'],segment=j))
# Smooth displacement field on each path independently in chainage, preserving
# explicit zero-valued protected sections and maintaining common endpoint tangents.
# Fill gaps with zero, never bridge a discontinuity across independent loops.
class Field:
 def __init__(self,rows,path):
  rows=sorted(rows);clean=[]
  for s,d in rows:
   if clean and s-clean[-1][0]<.05:continue
   if clean and s-clean[-1][0]>7:
    clean.append((clean[-1][0]+.01,(0.,0.)));clean.append((s-.01,(0.,0.)))
   clean.append((s,d))
  if not clean:clean=[(0,(0.,0.)),(path.end,(0.,0.))]
  if clean[0][0]>0:clean.insert(0,(0,(0.,0.)))
  if clean[-1][0]<path.end:clean.append((path.end,(0.,0.)))
  # Re-sample to near-uniform 2m. Smooth once, but not across protected zero
  # plateaux; this removes change in correction direction at native edges.
  x=[a[0] for a in clean];v=[a[1] for a in clean];N=max(2,math.ceil(path.end/1.5));step=path.end/N;self.x=[i*step for i in range(N+1)]
  def linear(t):
   k=max(0,min(len(x)-2,bisect.bisect_right(x,t)-1));return lerp(v[k],v[k+1],clamp((t-x[k])/max(1e-8,x[k+1]-x[k]),0,1))
  samples=[linear(t) for t in self.x];radius=math.ceil(18/step);weights=[math.exp(-.5*((i*step)/6)**2) for i in range(-radius,radius+1)];total=sum(weights);pi=P.index(path)
  self.v=[]
  for i,t in enumerate(self.x):
   q=tuple(sum(samples[max(0,min(N,i+j-radius))][a]*w for j,w in enumerate(weights))/total for a in range(2));p,dir,e=path.at(t)
   # Smooth native and decorative displacement fields before differentiating;
   # prevent local lane-tag/nearest-match jitter from becoming new S kinks.
   w,_=protection(flat(p),p[1],pi,e);q=mul(q,w)
   self.v.append(q if 0<i<N else (0.,0.))
  self.m=[]
  for i,q in enumerate(self.v):
   if i==0 or i==len(self.v)-1 or length(q)<1e-8:self.m.append((0.,0.));continue
   a,b=self.v[i-1],self.v[i+1];ds=self.x[i+1]-self.x[i-1];D=mul(sub(b,a),1/max(.001,ds));L=length(D)
   self.m.append(mul(D,min(1,.12/max(1e-6,L))))
 def at(self,s):
  i=max(0,min(len(self.x)-2,bisect.bisect_right(self.x,s)-1));h=self.x[i+1]-self.x[i];t=clamp((s-self.x[i])/max(1e-7,h),0,1);a,b=self.v[i:i+2];m,n=self.m[i:i+2]
  p=add(add(mul(a,2*t**3-3*t*t+1),mul(m,h*(t**3-2*t*t+t))),add(mul(b,-2*t**3+3*t*t),mul(n,h*(t**3-t*t))));d=add(add(mul(sub(a,b),(6*t*t-6*t)/max(1e-7,h)),mul(m,3*t*t-4*t+1)),mul(n,3*t*t-2*t));return p,d
F=[Field(f,p) for f,p in zip(fields,P)]
# Node transforms plus chainage differential on native controls. One field per
# direction preserves C1 at every ordinary node. No Y value or topology changes.
newnodes=list(nodes);nodeD={};changed=[];moved={};fmt=lambda x:format(x,'.9g');vector=lambda v:'{x: '+fmt(v[0])+', y: '+fmt(v[1])+', z: '+fmt(v[2])+'}'
protected_nodes={n for e in E.values() for n in (e['a'],e['b']) if e['stage'] or any(degree[k]!=[1,1] or (abs(nodes[k][1]-.1)>.05 and not flyover(flat(nodes[k]))) for k in (e['a'],e['b']))}
for k,e in E.items():
 for n,s in ((e['a'],e['s0']),(e['b'],e['s1'])):
  d,g=F[e['path']].at(s);v=nodes[n];w,_=protection(flat(v),v[1],e['path'],k)
  if w<.001 or n in protected_nodes:d=(0.,0.);g=(0.,0.)
  if length(d)<.0001 and length(g)<.0001:d=(0.,0.);g=(0.,0.)
  if n in nodeD:
   old=nodeD[n]
   if math.dist(old[0],d)>.015: # loop seam terminal always protected
    d=(0.,0.);g=(0.,0.)
  nodeD[n]=(d,g);newnodes[n]=(round(v[0]+d[0],5),v[1],round(v[2]+d[1],5)) if length(d)>1e-8 else v
for k,e in E.items():
 a,b=e['a'],e['b'];d0,g0=nodeD[a];d1,g1=nodeD[b];block=blocks[k+1];u=V(field(block,'from'));v=V(field(block,'to'))
 if not any(length(z)>1e-8 for z in (d0,g0,d1,g1)):continue
 assert not e['stage'] and all(abs(nodes[n][1]-.1)<.055 or flyover(flat(nodes[n])) for n in (a,b)),(k,e['stage'],nodes[a],nodes[b])
 # Arc derivative: control vector horizontal length times signed displacement
 # derivative. The incoming control vector points backward in chainage.
 U=(round(u[0]+g0[0]*length(flat(u)),8),u[1],round(u[2]+g0[1]*length(flat(u)),8));W=(round(v[0]-g1[0]*length(flat(v)),8),v[1],round(v[2]-g1[1]*length(flat(v)),8))
 block=re.sub(r'^    from: .*$', '    from: '+vector(U),block,flags=re.M);block=re.sub(r'^    to: .*$', '    to: '+vector(W),block,flags=re.M);blocks[k+1]=block
 row=plan['points'][idx[k]];row.update(customCurve=True,from_=dict(x=U[0],y=U[1],z=U[2]),to=dict(x=W[0],y=W[1],z=W[2]));changed.append(dict(edge=k,a=a,b=b,from_=U,to=W,deltaA=d0,deltaB=d1))
for k,e in E.items():
 n=e['a'];A=newnodes[n]
 if A!=nodes[n]:
  plan['points'][idx[k]]['p']=dict(x=A[0],y=A[1],z=A[2]);moved[n]=dict(old=nodes[n],new=A,distance=math.dist(nodes[n],A))
n=-1
def repl(m):
 global n
 n+=1
 return '  - point: '+vector(newnodes[n]) if newnodes[n]!=nodes[n] else m.group(0)
head=re.sub(r'^  - point: \{[^}]+\}',repl,head,flags=re.M);out=head+'  edges:'+blocks[0]+''.join('  - a: '+b for b in blocks[1:]);(OUT/AS).write_text(out);(OUT/PL).write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':'))+'\n')
# Same pure visual decorative path sample count and OSM way membership. The
# bedding/crossings are regenerated by the existing renderer data prep script.
decor=[];decor_moves=[]
for i,(s,p,_,_) in enumerate(P[2].rows):
 d,g=F[2].at(s);w,_=protection(flat(p),p[1],2,i)
 if w<.001 or length(d)<.0001:d=(0.,0.)
 new=add(flat(p),d);decor.append(new)
 if length(d)>1e-8:decor_moves.append(dict(index=i,old=flat(p),new=new,distance=length(d)))
decor[-1]=decor[0];dump(OUT/SRC/'paired_decorative_points.json',decor[:-1]);dump(OUT/SRC/'paired_geometry_manifest.json',dict(version=1,sourceSHA256=hashlib.sha256((BASE/AS).read_bytes()).hexdigest(),outputSHA256=hashlib.sha256((OUT/AS).read_bytes()).hexdigest(),targetSpacingM=target_spacing,changedEdges=changed,movedNodes={str(n):v for n,v in moved.items()},activeEdgeCount=len(changed),movedNodeCount=len(moved),maxNodeMoveM=max((v['distance'] for v in moved.values()),default=0),decorativeMovedCount=len(decor_moves),maxDecorativeMoveM=max((v['distance'] for v in decor_moves),default=0),decorativeMoves=decor_moves,segments=[dict(id=j,edgeRange=[c[0]['e'],c[-1]['e']],oppositePath=c[0]['path'],oppositeRange=[c[0]['e2'],c[-1]['e2']],lengthM=c[-1]['s']-c[0]['s']) for j,c in enumerate(segments)],graphPreserved=True,allElevationExact=True,protection=dict(reason)))
dump(OUT/'pair_targets.json',target_rows)
print('PAIR_GEOMETRY',len(changed),'curves',len(moved),'nodes;',len(decor_moves),'decorative samples')
