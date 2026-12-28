#!/usr/bin/env python3
"""Bounded visual contact-line refit. Input existing active/decorative geometry and revised curves.
Preserve every unaffected legacy line and pole; no new wire path or support. OSM geodata ODbL.
Invocation: realign_contact.py REPO WORK_DIR NEW_TRAM_ASSET NEW_DECOR_ASSET OUTPUT_DIR [--audit-only]
"""
import collections,math,re,json,hashlib,sys,copy,shutil
from pathlib import Path
repo,R,rail_dest,decor_dest,out=map(Path,sys.argv[1:6]);audit_only='--audit-only' in sys.argv
baseline_wire=R/'straight_rail/wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json'
prev_wire=R/'decorative_rail/wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json'
first_wire=R/'wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json'
source_rail=R/'straight_rail/geometry/Game/Assets/Resources/Kemerovo/TramNetwork.asset'
source_decor=R/'smooth_rail/geometry/Game/Assets/Resources/Kemerovo/Route10DecorativeRails.json'
read=lambda p:json.loads(p.read_text()); sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(baseline_wire)=='8c7e96186eeaeca1e643eafb05fcf0939de090d05eedade840e737129c908ac8'
assert sha(source_rail)=='ba93723157696b30b5c1086e8d4a287c984b35b50314acc842e21f21e47a5850'
assert sha(source_decor)=='eab73bbbedfa720995199f6690e9450b104d2ce58d89f62027094d26a3dc3ffb'
assert sha(first_wire)=='20e7f4414005187d47aa2258ac2893ca5e16f4fbf8f63ef92d3ebdbcf81f8be8'
def add(a,b,f=1.):return tuple(u+v*f for u,v in zip(a,b))
def sub(a,b):return tuple(u-v for u,v in zip(a,b))
def dot(a,b):return sum(u*v for u,v in zip(a,b))
def xz(p):return (p[0],p[2])
def vec(p):return tuple(p[k] for k in ('x','y','z'))
def obj(p):return dict(zip(('x','y','z'),(round(v,4) for v in p)))
def planarobj(p,y):return obj((p[0],y,p[1]))
def parse_asset(p):
 yaml=p.read_text();parse=lambda l:tuple(float(q) for q in re.search(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',l).groups())
 nodes=[parse(l) for l in yaml.split('  edges:')[0].splitlines() if l.startswith('  - point: ')]
 edges={}
 for idx,b in enumerate(re.split(r'^  - a: ',yaml.split('  edges:')[1],flags=re.M)[1:]):
  def field(k):return re.search(r'^    '+k+r': (.*)$',b,re.M)[1]
  if field('route')!='10':continue
  i=int(b.splitlines()[0]);j=int(field('b'));a=nodes[i];c=nodes[j];u=add(a,parse(field('from')));v=add(c,parse(field('to')))
  edges[idx]=(a,u,v,c,(i,j),int(field('authoredStage')))
 return edges
def curve(e,t):
 a,b,c,d,_,_=e;u=1-t
 return tuple(u*u*u*x+3*u*u*t*y+3*u*t*t*z+t*t*t*w for x,y,z,w in zip(a,b,c,d))
def project(p,a,b):
 dx=b[0]-a[0];dz=b[1]-a[1];t=((p[0]-a[0])*dx+(p[1]-a[1])*dz)/max(dx*dx+dz*dz,1e-14)
 t=0. if t<0. else 1. if t>1. else t
 q=(a[0]+dx*t,a[1]+dz*t)
 return math.hypot(q[0]-p[0],q[1]-p[1]),q,t
class Grid:
 def __init__(self):self.data=collections.defaultdict(list);self.size=12.
 def key(self,p):return tuple(math.floor(w/self.size) for w in p)
 def put(self,a,b,o,pad=6):
  for i in range(math.floor((min(a[0],b[0])-pad)/self.size),math.floor((max(a[0],b[0])+pad)/self.size)+1):
   for j in range(math.floor((min(a[1],b[1])-pad)/self.size),math.floor((max(a[1],b[1])+pad)/self.size)+1):self.data[i,j].append((a,b,o))
 def hit(self,p,accept=lambda o:True):
  best=(9999,p,0,None)
  for a,b,o in self.data.get(self.key(p),[]):
   if not accept(o):continue
   d,q,t=project(p,a,b)
   if d<best[0]:best=d,q,t,o
  return best

def railgrid(edges):
 g=Grid()
 for idx,e in edges.items():
  n=max(1,math.ceil(sum(math.dist(u,v) for u,v in zip(e[:3],e[1:4]))/.35))
  ps=[(curve(e,i/n),i/n) for i in range(n+1)]
  for (a,u),(b,v) in zip(ps,ps[1:]):g.put(xz(a),xz(b),(idx,u,v))
 return g

def decorgrid(p):
 g=Grid()
 for sec in read(p)['sections']:
  ps=sec['points']
  for a,b in zip(ps,ps[1:]):g.put(xz(vec(a['p'])),xz(vec(b['p'])),(a['osmWay'],a['s'],b['s']))
 return g
old_e=parse_asset(source_rail);new_e=parse_asset(rail_dest)
assert old_e.keys()==new_e.keys(), 'Unexpected topology change'
assert all(e[4:]==new_e[k][4:] for k,e in old_e.items()), 'Unexpected active node/legacy change'
changed=[k for k,e in old_e.items() if new_e[k][:4]!=e[:4]]
old_r=railgrid(old_e);new_r=railgrid(new_e);old_d=decorgrid(source_decor);new_d=decorgrid(decor_dest)
old_decor_len=read(source_decor)['sections'][0]['lengthM'];new_decor_len=read(decor_dest)['sections'][0]['lengthM']
print('changed active edge IDs',changed,flush=True)
# Original pre-smoothing layer labels, then classify the previous smoothed asset
# by exact unchanged rows and nearest existing director within the active-first tile ordering.
first_legacy=read(first_wire);prev=read(prev_wire);src=read(baseline_wire);result=copy.deepcopy(src)
def keytile(t):return t['x'],t['z']
def linekey(l):return (vec(l['a']),vec(l['b']),l['legacy'])
oldfirst={keytile(t):t['lines'] for t in first_legacy['tiles']}
known={}
for t in prev['tiles']:
 o=oldfirst.get(keytile(t),[]);assert t['lines'][:len(o)]==o
 for i,l in enumerate(t['lines']):known[linekey(l)]=0 if i<len(o) else 1
orig={}
for t in src['tiles']:
 scores=[]
 for l in t['lines']:
  oldkind=known.get(linekey(l),None)
  if oldkind is not None:scores.append((-1000. if oldkind==0 else 1000.))
  else:
   a,b=vec(l['a']),vec(l['b']);ps=[xz(a),xz(b),xz(add(a,sub(b,a),.5))]
   scores.append(sum(old_r.hit(p)[0]**2-old_d.hit(p)[0]**2 for p in ps))
 running=0.;best=(0.,0)
 for i,d in enumerate(scores,1):
  running+=d
  if running<best[0]:best=running,i
 n=best[1];assert all(known.get(linekey(l),0)==0 for l in t['lines'][:n]);assert all(known.get(linekey(l),1)==1 for l in t['lines'][n:]);orig[keytile(t)]=t['lines'][:n]
assert sum(len(v) for v in orig.values())==13357
first=dict(tiles=[dict(x=k[0],z=k[1],lines=v) for k,v in orig.items()])
cache={};maxshift=collections.defaultdict(float);changes=collections.Counter();projection_old=collections.defaultdict(float)
def map_vertex(p,kind,count=True):
 k=(vec(p),kind)
 if k in cache:return cache[k]
 q=xz(k[0]);y=p['y'];g0,g1=(old_r,new_r) if kind=='active' else (old_d,new_d)
 d0,v,t,ident=g0.hit(q);projection_old[kind]=max(projection_old[kind],d0)
 if not ident:raise RuntimeError('No old rail for wire %s'%str(k))
 p2=copy.deepcopy(p)
 if kind=='active':
  idx,u,v=ident
  if idx in changed:
   # Old curve parameter maps to same exact native directed edge. Membership is
   # retained even around turnout/shared points. No jumping to another rail.
   tt=u+(v-u)*t
   target=curve(new_e[idx],tt)
   prev=curve(old_e[idx],tt)
   delta=sub(target,prev)
   if math.dist((0,0),xz(delta))>.020 or abs(delta[1])>.015:
    p2=obj((target[0],y+delta[1],target[2]))
 else:
  # Stable OSM way membership prohibits snapping to a crossing rail or other arm.
  way,s0,s1=ident
  chain=(s0+(s1-s0)*t)*new_decor_len/old_decor_len
  # A small directed chainage window includes neighboring OSM ways at a shared
  # vertex without allowing a switch to an unrelated geographically close track.
  def near_chain(o):
   mid=(o[1]+o[2])*.5;d=abs(mid-chain)
   return min(d,new_decor_len-d)<12
  d1,v1,_,newid=g1.hit(q,near_chain)
  if newid is not None and d1-d0>.020:
   p2=planarobj(v1,y)
 shift=math.dist(vec(p),vec(p2))
 if count:
  maxshift[kind]=max(maxshift[kind],shift)
  if p!=p2:changes[kind]+=1
 cache[k]=p2;return p2

def tileof(p):return tuple(math.floor(w/1024) for w in xz(p))
# Preserve ordering within each tile wherever possible. Split moved pieces only
# when the new centreline actually crosses a streamed tile boundary.
def remap_line(item,kind):
 out=copy.deepcopy(item);a=out['a']=map_vertex(item['a'],kind);b=out['b']=map_vertex(item['b'],kind)
 if out==item:return [(None,out)]
 av,bv=vec(a),vec(b);cuts={0.,1.}
 for axis in (0,2):
  mn,mx=sorted((av[axis],bv[axis]));d=bv[axis]-av[axis]
  if abs(d)<1e-7:continue
  for x in range(math.floor(mn/1024)+1,math.ceil(mx/1024)):
   f=(x*1024-av[axis])/d
   if 1e-8<f<1-1e-8:cuts.add(f)
 div=sorted(cuts);parts=[]
 for lo,hi in zip(div,div[1:]):
  u=add(av,sub(bv,av),lo);v=add(av,sub(bv,av),hi)
  if math.dist(u,v)<.0001:continue
  parts.append((tileof(add(u,sub(v,u),.5)),dict(a=obj(u),b=obj(v),legacy=item['legacy'])))
 return parts
linegrid={'active':Grid(),'decorative':Grid()};linepoints=collections.defaultdict(list);new_lines=collections.defaultdict(lambda:[[],[]]);stats=collections.Counter();wire_error=collections.defaultdict(float);prev_wire_error=collections.defaultdict(float);wire_error_over=collections.defaultdict(list);vertical_error=collections.defaultdict(float)
for t in src['tiles']:
 tk=keytile(t);n=len(orig.get(tk,[]))
 for i,line in enumerate(t['lines']):
  kind='active' if i<n else 'decorative';bucket=0 if i<n else 1
  ag0,ag1=(old_r,new_r) if i<n else (old_d,new_d)
  av,bv=vec(line['a']),vec(line['b'])
  for p in (av,bv,add(av,sub(bv,av),.5)):prev_wire_error[kind]=max(prev_wire_error[kind],ag0.hit(xz(p))[0])
  pieces=remap_line(line,kind)
  if len(pieces)!=1 or pieces[0][1]!=line:
   stats[kind+'LinesChanged']+=1
   if kind=='active' and line['legacy']:stats['changedLegacy'+str(line['legacy'])]+=1
  for tile,l in pieces:
   av,bv=vec(l['a']),vec(l['b']);a,b=xz(av),xz(bv);dest=tk if tile is None else tile
   new_lines[dest][bucket].append(l);linegrid[kind].put(a,b,(av,bv))
   for f in (0.,.25,.5,.75,1.):
    p=add(a,sub(b,a),f);d,near,tt,ident=ag1.hit(p);wire_error[kind]=max(wire_error[kind],d)
    if kind=='active' and ident:
     idx,u,v=ident;expected=curve(new_e[idx],u+(v-u)*tt)[1]+5.70
     y=av[1]+(bv[1]-av[1])*f;vertical_error[kind]=max(vertical_error[kind],abs(y-expected))
    if d>.20:wire_error_over[kind].append((round(d,4),tuple(round(x,4) for x in p)))
print('original contact max rail errors',dict(prev_wire_error),'new',dict(wire_error),'over .20', {k:len(v) for k,v in wire_error_over.items()},flush=True)
# Keep old supports precisely where they were. Affected wire contact droppers only
# follow their already existing conductor if its path has moved away from them.
# Full fallback-stage posts also checked, even if currently masked by authored stage.
polestats={};unsafe=[];supportchanges=collections.Counter();supportshift=collections.defaultdict(float);dropped=[];poles=[]
repaired=[];removedSupport=[]
bridgeEnvelope=read(R/'pair_finish/bridge/flyover_deck_envelope.json')['sections']
import bisect
bridgeZ=[q['z'] for q in bridgeEnvelope]
def deck_section(z):
 i=bisect.bisect_left(bridgeZ,z)
 if i<=0 or i>=len(bridgeZ):return None
 a,b=bridgeEnvelope[i-1],bridgeEnvelope[i];t=(z-a['z'])/(b['z']-a['z'])
 return {k:a[k]+(b[k]-a[k])*t for k in ('xMin','xMax','y')}
def deck_margin(p):
 row=deck_section(p[1]);return min(p[0]-row['xMin'],row['xMax']-p[0]) if row else 9999
repair_f=out/'pole_relocations.json'
repairs=read(repair_f).get('relocations',[]) if repair_f.exists() else []
repair_map={tuple(round(v,4) for v in q['before']):q for q in repairs}
new_support=collections.defaultdict(list)
old_linegrid={'active':Grid(),'decorative':Grid()}
for t in src['tiles']:
 n=len(orig.get(keytile(t),[]))
 for i,l in enumerate(t['lines']):
  av,bv=vec(l['a']),vec(l['b']);old_linegrid['active' if i<n else 'decorative'].put(xz(av),xz(bv),(av,bv))
for t in src['tiles']:
 for s in t['supports']:
  outS=copy.deepcopy(s);tk=keytile(t)
  # One verified redundant single cantilever has no safe 11.5m arm reach.
  # Adjacent paired supports at active chain distances 36.973m on each side
  # and their decorative droppers remain. Both continuous conductors intact.
  pp=xz(vec(s['left']))
  if s['legacy']==0 and not s['pair'] and math.dist(pp,(-2269.612,-4754.9798))<.001:
   assert s.get('hasDecorativeArm') and new_d.hit(pp)[0]<1.6
   removedSupport.append(dict(point=pp,reason='No safe cantilever location; adjacent paired supports span 73.946m',activeBefore=[-2306.5444,-4757.7016],activeAfter=[-2232.6089,-4756.4574],decorativeBefore=[-2306.6042,-4753.877],decorativeAfter=[-2232.6434,-4752.8319],approxAdjacentSpanM=73.946));supportchanges['redundantUprightRemoved']+=1
   continue
  for fld,kind in [('arm','active'),('arm2','active')]+([('decorativeArm','decorative')] if s.get('hasDecorativeArm') else []):
   p=vec(s[fld]);xy=xz(p);d0,_,ot,oo=old_linegrid[kind].hit(xy)
   # Preserve original conductor/edge membership even when the new common pair
   # centre has moved further than the previous inter-track distance.
   mapped=map_vertex(s[fld],kind,count=False);mappedXY=xz(vec(mapped))
   d1,v,f,o=linegrid[kind].hit(mappedXY)
   if o is not None:
    av,bv=o;y=av[1]+(bv[1]-av[1])*f
    oldY=(oo[0][1]+(oo[1][1]-oo[0][1])*ot) if oo else p[1]
    horizontal=math.dist(mappedXY,xy)>.012 or d1-d0>.012
    vertical=abs(y-oldY)>.012 and abs(y-p[1])>.020
    if horizontal or vertical:
     target=planarobj(v if horizontal else xy,y);outS[fld]=target;supportchanges[fld]+=1
     supportshift[fld]=max(supportshift[fld],math.dist(vec(target),p))
  armFields=['arm','arm2']+(['decorativeArm'] if s.get('hasDecorativeArm') else [])
  oldMax=max(s[k]['y'] for k in armFields);newMax=max(outS[k]['y'] for k in armFields)
  if abs(oldMax-newMax)>.012:outS['top']=round(s['top']+newMax-oldMax,4);supportchanges['topY']+=1
  for fld in ('left','right') if s['pair'] else ('left',):
   p=xz(vec(s[fld]));a0=old_r.hit(p)[0];a1=new_r.hit(p)[0];d0=old_d.hit(p)[0];d1=new_d.hit(p)[0]
   repair=repair_map.get(tuple(round(v,4) for v in p))
   if repair and (repair.get('forceNativeRoad',False) or min(a1,d1)<1.6 or s['bridge'] and deck_margin(p)<.15):
    q=tuple(repair['after']);ra=new_r.hit(q)[0];rd=new_d.hit(q)[0]
    span=max(math.dist(q,xz(vec(outS[k]))) for k in ('arm','arm2'))
    if s.get('hasDecorativeArm'):span=max(span,math.dist(q,xz(vec(outS['decorativeArm']))))
    check=repair['clearanceAudit']
    if s['bridge'] and deck_section(q[1]):
     assert ra>=1.48 and rd>=1.48 and deck_margin(q)>=.145 and check['pole']>=3 and check['fixture'][0]>=1.0
    else:assert ra>=2.1 and rd>=2.1 and (s['pair'] or span<=11.5) and check['road'][0]>=.65 and check['fillet'][0]>=.5 and check['pole']>=3 and check['fixture'][0]>=1.7 and check['buildingClear']
    if s['pair']:
     other=xz(vec(outS['right' if fld=='left' else 'left']));assert math.dist(q,other)<=45.
     outS[fld]=planarobj(q,.19 if repair.get('forceNativeRoad',False) else s[fld]['y'])
    else:outS['left']=outS['right']=planarobj(q,s[fld]['y'])
    repaired.append(dict(before=list(p),after=list(q),oldClearanceM=min(a0,d0),shiftedClearanceM=min(a1,d1),finalClearanceM=min(ra,rd),spanM=span,clearanceAudit=check));p=q;a1=ra;d1=rd;supportchanges['poleRelocated']+=1
   category='enabled' if s['legacy'] in (0,2) else 'fallback'
   key=category+'Active';polestats[key]=min(polestats.get(key,9999),a1)
   key=category+'Decorative';polestats[key]=min(polestats.get(key,9999),d1)
   # Focus changed unsafe locations; existing very close legacy bridge geometry is
   # not altered unless smoothing introduced a new conflict.
   if (a0-a1>.02 and a1<(1.48 if s['bridge'] else 1.6)) or (d0-d1>.02 and d1<1.6) or (s['bridge'] and deck_margin(p)<.15):
    unsafe.append(dict(tile=tk,field=fld,point=p,oldActive=a0,newActive=a1,oldDecor=d0,newDecor=d1,legacy=s['legacy'],bridge=s['bridge'],deckMargin=deck_margin(p)))
   poles.append((p,s['legacy']))
    # Changed common bridge slab is flat; tram-only flyover supports follow
  # the independently supplied final deck profile and lane footprints.
  if outS['bridge']:
   for fld in ('left','right') if outS['pair'] else ('left',):
    p=vec(outS[fld]);row=deck_section(p[2]);height=row['y'] if row else .092
    if abs(p[1]-height)>.012:
     outS[fld]=obj((p[0],height,p[2]));supportchanges['bridgeBaseY']+=1
   if not outS['pair']:outS['right']=copy.deepcopy(outS['left'])
  owner=tileof(add(vec(outS['left']),sub(vec(outS['right']),vec(outS['left'])),.5));new_support[owner].append(outS)
print('pole minima',polestats,'changed unsafe',len(unsafe),'support moves',dict(supportchanges),flush=True)
# Check the same already-authored street fixtures against the updated rails.
# Retain known final repositionings, not the pre-countertrack manifests.
fixtures={}
for name in ('streetscape','lighting'):
 for o in read(R/name/'manifest.json')['objects']:fixtures[o['id']]=o
aligned=R/'platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json'
if aligned.exists():
 for q in read(aligned)['changes']:
  if 'object' in q:fixtures[q['object']['id']]=q['object']
for f in (R/'decorative_rail/road/lamp_relocations.json',R/'decorative_rail/streetscape/fixture_relocations.json'):
 for row in read(f)['relocations']:
  if row['id'] in fixtures:fixtures[row['id']]['position']=row['after']
pairFix=R/'pair_finish/streetscape/delivery/Tools/City/Route10/streetscape/paired_fixture_relocations.json'
if pairFix.exists():
 for row in read(pairFix)['relocations']:
  if row['id'] in fixtures:fixtures[row['id']]['position']=row['after']
fixture_unsafe=[];fixture_close=[]
for o in fixtures.values():
 if o['kind'] not in ('Shelter','TramSign','BusSign','TrafficLight','CrossingSign','RoadKit/Lamp'):continue
 xy=xz(o['position']);a0=old_r.hit(xy)[0];a1=new_r.hit(xy)[0];d0=old_d.hit(xy)[0];d1=new_d.hit(xy)[0]
 oldm=min(a0,d0);newm=min(a1,d1)
 if oldm-newm>.02:
  e=dict(id=o['id'],kind=o['kind'],pos=o['position'],oldM=round(oldm,4),newM=round(newm,4))
  if newm<1.6:fixture_unsafe.append(e)
  elif newm<3.0:fixture_close.append(e)
print('changed unsafe fixtures',len(fixture_unsafe),'close fixtures',len(fixture_close),flush=True)

# Assemble only after validation; unchanged material/renderer and stage flags.
def degree_summary(all_lines):
 degrees=collections.Counter();length=0.;duplicates=0;seen=set()
 for l in all_lines:
  a,b=vec(l['a']),vec(l['b']);degrees[a]+=1;degrees[b]+=1;length+=math.dist(a,b)
  edge=tuple(sorted((a,b)))
  if edge in seen:duplicates+=1
  seen.add(edge)
 return dict(nodes=len(degrees),segments=len(seen)+duplicates,duplicateSegments=duplicates,degreeHistogram=dict(collections.Counter(degrees.values())),lengthM=round(length,3))
old_degree={'active':degree_summary(l for t in first['tiles'] for l in t['lines']), 'decorative':degree_summary(l for t in src['tiles'] for l in t['lines'][len(orig.get(keytile(t),[])):])}
new_degree={kind:degree_summary(l for q in new_lines.values() for l in q[i]) for i,kind in enumerate(('active','decorative'))}
for kind in ('active','decorative'):
 assert new_degree[kind]['duplicateSegments']<=old_degree[kind]['duplicateSegments'], 'Duplicate new conductor segments'
 # A continuous loop must remain degree-two; the decorative line has two open ends.
 assert all(n<=old_degree[kind]['degreeHistogram'].get(k,0) for k,n in new_degree[kind]['degreeHistogram'].items() if k!=2), 'Wire junction/gap introduced'
audit=dict(degreesBefore=old_degree,degreesAfter=new_degree,sourceWireSHA256=sha(baseline_wire),oldRailSHA256=sha(source_rail),newRailSHA256=sha(rail_dest),oldDecorativeSHA256=sha(source_decor),newDecorativeSHA256=sha(decor_dest),changedEdges=changed,changedVertices=dict(changes),changedLines=dict(stats),maxVertexShiftM=dict(maxshift),oldWireProjectionMaxM=dict(projection_old),oldWireErrorM=dict(prev_wire_error),newWireErrorM=dict(wire_error),verticalContactErrorM=dict(vertical_error),wireErrorsOver20cm={k:sorted(v,reverse=True)[:50] for k,v in wire_error_over.items()},supportChanges=dict(supportchanges),supportShiftMaxM=dict(supportshift),poleMinimumM=polestats,newUnsafe=unsafe,repairedPolePositions=repaired,removedSupport=removedSupport,totalPoles=len(poles),fixtureUnsafe=fixture_unsafe,fixtureClose=fixture_close)
print(json.dumps(audit,ensure_ascii=False,indent=2),flush=True)
out.mkdir(parents=True,exist_ok=True)
if audit_only:(out/'wire_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
if not audit_only:
 if unsafe:raise RuntimeError('Smoothing causes newly unsafe pole clearance; inspect before delivering')
 if any(k in ('changedLegacy3','changedLegacy4','changedLegacy5') and v for k,v in stats.items()):raise RuntimeError('Refit would change a protected RDS authored-stage conductor; explicitly reconcile before delivery')
 if any(wire_error[k]>.2 and wire_error[k]-prev_wire_error[k]>.02 for k in wire_error):raise RuntimeError('New wire chord has excessive offset; resample affected segments')
 new=[]
 for tk in sorted(set(new_lines)|set(new_support)):
  a,b=new_lines[tk];new.append(dict(x=tk[0],z=tk[1],lines=a+b,supports=new_support[tk]))
 result['tiles']=new
 dest=out/'Game/Assets/Resources/Kemerovo/Route10ContactWires.json';dest.parent.mkdir(parents=True,exist_ok=True)
 dest.write_text(json.dumps(result,separators=(',',':'))+'\n');shutil.copyfile(baseline_wire.with_suffix('.json.meta'),dest.with_suffix('.json.meta'))
 audit['finalAssetSHA256']=sha(dest);audit['finalLineCount']=sum(len(t['lines']) for t in new)
 (out/'wire_pair_manifest.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
