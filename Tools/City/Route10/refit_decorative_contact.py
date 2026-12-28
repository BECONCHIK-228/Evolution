#!/usr/bin/env python3
"""Visual contact-wire addition for the mapped supplementary counter-loop.
Preserves EVERY original conductor segment. Relocate only posts which actually
intersect the second alignment; use existing cross-spans or cantilever.
Run with REPO original_workdir output_dir. OSM geodata ODbL.
"""
from pathlib import Path
import sys,json,hashlib,copy
repo,R,out=map(Path,sys.argv[1:])
# Reuse verified producer's spatial helpers, rail/road/footprint import and projection.
base_generator=R/'wires/Tools/City/Route10/build_contact_wires.py'
if not base_generator.exists():base_generator=repo/'Tools/City/Route10/build_contact_wires.py'
exec(compile(base_generator.read_text().split('data=collections.defaultdict',1)[0],str(base_generator),'exec'))
D=read(choose(R/'decorative_rail/reference/southern_counter_loop.json',repo/'Tools/City/Route10/source/southern_counter_loop.json'))
poles_info=read(choose(R/'road_refinement/reference/wire_manifest_refined.json',R/'wires/wire_manifest.json',repo/'Tools/City/Route10/wire_manifest.json'))
source=choose(R/'wires/Game/Assets/Resources/Kemerovo/Route10ContactWires.json',repo/'Game/Assets/Resources/Kemerovo/Route10ContactWires.json')
assert hashlib.sha256(source.read_bytes()).hexdigest()=='20e7f4414005187d47aa2258ac2893ca5e16f4fbf8f63ef92d3ebdbcf81f8be8', 'Supply original Route10ContactWires.json in workdir/wires/Game/Assets/Resources/Kemerovo; do not refit a prior refit.'
survey=read(source);original_lines=[(t['x'],t['z'],copy.deepcopy(q)) for t in survey['tiles'] for q in t['lines']]
# Authoritative refined road width decisions for candidate curb clearance.
r2=R/'road_refinement/manifest.json'
if r2.exists():
 for r in read(r2)['sections']:
  sections[(str(r['id']),tuple(r['cell']))]=r
roads=Grid()
for r in read(choose(R/'geometry/kmc_roads_near.json',repo/'Tools/City/Route10/source/kmc_roads_near.json')):
 dec=sections.get((str(r['kmc_id']),tuple(r['cell'])),{});width=dec.get('width',r['width']);ps=[(x,z) for x,_,z in r['points']]
 tags=raw.get(r['osm_id'],{});kind=tags.get('highway','')
 if kind in ('footway','path','pedestrian','steps','cycleway') or r['kind']==0:continue
 for a,b in zip(ps,ps[1:]):roads.put(a,b,dict(width=width,road=r['kmc_id']),45)
secondary=Grid();chain=0.
for w in D['ways']:
 ps=w['points']
 for a,b in zip(ps,ps[1:]):
  length=math.dist(a,b);secondary.put(tuple(a),tuple(b),dict(s=chain,t=chain+length,osm=w['osmId'],a=tuple(a),b=tuple(b)),35);chain+=length
def XZ(v):return (v['x'],v['z'])
def seq(v):return [v['x'],v['y'],v['z']]
def nearest2(p):
 d,q,t,o=secondary.hit(p)
 return (d,q,o['s']+(o['t']-o['s'])*t,o) if o else (d,q,0,None)
# Keep clear of the actual active fixtures; account for newly refitted props if available.
objects=read(choose(R/'streetscape/manifest.json',repo/'Tools/City/Route10/streetscape/manifest.json'))['objects']
objects+=read(choose(R/'lighting/manifest.json',repo/'Tools/City/Route10/lighting/manifest.json'))['objects']
# Include final fixture and lamp relocations, not their previous positions.
relocations={}
for f in (R/'decorative_rail/streetscape/fixture_relocations.json',R/'decorative_rail/road/lamp_relocations.json'):
 if f.exists():
  for q in read(f)['relocations']:relocations[q['id']]=q['after']
for o in objects:o['position']=relocations.get(o['id'],o['position'])
obs=Grid()
for o in objects:
 p=xz(o['position'])
 if o['kind'] in ('TramPlatform','Shelter'):
  yaw=math.radians(o.get('yaw',0));dir=(math.sin(yaw),math.cos(yaw))
  sx,_,sz=o.get('stretch',[1,1,1]);L=(5.0*sz if o['kind']=='TramPlatform' else 4.0*sz);width=(.85*sx+1.5 if o['kind']=='TramPlatform' else 3.0*sx)
  q=add(p,dir,L)
  obs.put(p,q,dict(width=width,kind=o['kind']),4)
 elif o['kind'] not in ('Zebra','RoadKit/Crossing','RoadKit/LaneDash','RoadKit/LaneSolid','RoadKit/ArrowStraight','RoadKit/StopLine','LineSolid','LineDash'):
  obs.put(p,add(p,(.001,.001)),dict(width=1.6,kind=o['kind']),5)
all_support=[]
def skey(q):return tuple(round(x,3) for x in seq(q['left'])+seq(q['right']))
for t in survey['tiles']:
 for q in t['supports']:
  if q['legacy'] not in (0,2):continue
  all_support.append((t,q,skey(q)))
old_record={}
for s in poles_info['supports']:
 p=s['poles'][0];q=s['poles'][-1];old_record[tuple(round(x,3) for x in p+q)]=s
ob_poles=Grid()
for _,row,k in all_support:
 for p in (seq(row['left']), seq(row['right'])) if row['pair'] else [seq(row['left'])]:
  if nearest2(xz(p))[0]>=1.6:ob_poles.put(xz(p),add(xz(p),(.001,.001)),dict(key=k),4)
def safe(p,key):
 return (roads.hit(p,weighted=True)[0]>=1.0 and clear_building(p)
         and rails.hit(p)[0]>=2.0 and nearest2(p)[0]>=2.0
         and obs.hit(p,weighted=True)[0]>=1.15 and ob_poles.hit(p,lambda o:o['key']!=key)[0]>=3.0)
def Vground(q):return dict(x=round(q[0],4),y=0,z=round(q[1],4))
records=[];unresolved=[];redundantRemoved=[];attached=[];changed=0;replaced=0;removed=0;originalCount=0
for tile,row,k in all_support:
 orig=[XZ(row['left'])]+([XZ(row['right'])] if row['pair'] else [])
 bad=[i for i,q in enumerate(orig) if nearest2(q)[0]<1.6]
 arm=XZ(row['arm']);dr,decor,sdec,info=nearest2(arm)
 if dr>10 or not info:
  if bad:unresolved.append(dict(key=k,reason="no nearby second axis",poles=orig))
  continue
 # Only attach the new wire where it physically follows the active line near enough.
 # Use both track centers and existing structures, no extra posts.
 outerAxis=unit(arm,decor)
 target=[arm,decor]
 if row['twotrack']:target.append(XZ(row['arm2']))
 candidate=list(orig)
 if bad:
  originalCount+=len(bad)
  for i in bad:
   p=orig[i]
   # Keep post on the same lateral side and move beyond the outer track.
   sign=1 if dot(sub(p,arm),outerAxis)>=0 else -1
   anchor=max(target,key=lambda q:dot(sub(q,arm),outerAxis)*sign)
   candidates=[]
   for longitudinal in (0,2,-2,4,-4,6,-6):
    for lateral in (2.,2.2,2.4,2.7,3.,3.3,3.8,4.2,4.8,5.5,6.5,7.5,8.5,10,12,14,16,18,21,24,27):
     q=add(add(anchor,outerAxis,lateral*sign),perp(outerAxis),longitudinal)
     if not safe(q,k):continue
     other=[q2 for j,q2 in enumerate(candidate) if j!=i and q2 is not None and j not in bad]
     if other and math.dist(q,other[0])>45:continue
     if not other and max(math.dist(q,d) for d in target)>11.5:continue
     candidates.append((math.dist(q,p)+abs(longitudinal)*.2,q))
   if candidates:
    candidate[i]=min(candidates)[1];replaced+=1
   else:
    # A safe one-post cantilever still supports active wire. No intrusive fake pole.
    others=[q for j,q in enumerate(candidate) if j!=i and q is not None and j not in bad]
    if others and all(math.dist(others[0],q)<=11.5 for q in target):
     candidate[i]=None;removed+=1
    else:
     # Test a different safe curb position on either side for this one post.
     found=None
     for sign2 in (-1,1):
      anchor2=max(target,key=lambda q:dot(sub(q,arm),outerAxis)*sign2)
      for m in (2.1,2.8,3.5,4.5,5.5,6.5,7.5,8.5,9.5,11):
       q=add(anchor2,outerAxis,m*sign2)
       if safe(q,k) and all(math.dist(q,d)<=11.5 for d in target):
        found=q;break
      if found:break
     if found:
      candidate[i]=found;replaced+=1
     else:
      if len(orig)==1:
       # Insufficient free median/curb for a short isolated cantilever. Remove only
       # the conflicting redundant post; preserve the active conductor and let
       # adjacent transverse supports carry this visually approximated straight span.
       redundantRemoved.append(dict(key=k,p=p,nearDecor=decor,chainage=round(sdec,3),reason="adjacent support span"))
       tile['supports'].remove(row);candidate[i]=None;removed+=1
      else:
       unresolved.append(dict(key=k,reason="no safe outer curb bracket",p=p,nearDecor=decor))
       candidate[i]=p
  if None in candidate:candidate=[q for q in candidate if q is not None]
  if not candidate:continue
  row['left']=Vground(candidate[0]);row['right']=Vground(candidate[-1]);row['pair']=len(candidate)==2
  changed+=1
  for q in candidate:
   if q not in orig:ob_poles.put(q,add(q,(.001,.001)),dict(key=k),4)
 # Attach the second conductor to an existing/new safe span. A short
 # secondary arm can branch from the span or existing cantilever, without
 # inserting a third upright or modifying either active wire's dropper.
 good=not any(nearest2(c)[0]<1.6 for c in candidate)
 can_add=good
 if can_add:
  # Select the actual crossing or closest point on the second mapped conductor
  # relative to the existing arm/span, rather than a dangling vertical dropper.
  a=candidate[0];b=candidate[1] if row['pair'] else (XZ(row['arm2']) if row['twotrack'] and math.dist(a,XZ(row['arm2']))>math.dist(a,arm) else arm)
  u=sub(b,a)
  choices=[]
  for kk in boxes(a,b,10):
   for c,d,o in secondary.g.get(kk,()):
    v=sub(d,c);den=cross(u,v)
    if abs(den)>1e-8:
     f=cross(sub(c,a),v)/den;t=cross(sub(c,a),u)/den
     if 0<=f<=1 and 0<=t<=1:
      q=add(a,u,f)
      if math.dist(q,decor)<8:choices.append((0.,math.dist(q,decor),q,o['s']+(o['t']-o['s'])*t))
    for f,q in ((0,c),(1,d)):
     dis,_,_=project(q,a,b)
     if math.dist(q,decor)<8:choices.append((dis,math.dist(q,decor),q,o['s']+(o['t']-o['s'])*f))
    for endpoint in (a,b):
     dis,q,t=project(endpoint,c,d)
     if math.dist(q,decor)<8:choices.append((dis,math.dist(q,decor),q,o['s']+(o['t']-o['s'])*t))
  if choices:
   extra,_,decor,sdec=min(choices)
   can_add=extra<=7.5 and (row['pair'] or math.dist(a,decor)<=12.5)
  else:can_add=False
 if can_add:
  row['hasDecorativeArm']=True;row['decorativeArm']=dict(x=round(decor[0],4),y=5.8,z=round(decor[1],4))
  attached.append(round(sdec,3))
 if bad or can_add:
  record=old_record.get(k)
  records.append(dict(key=k,reason="physical counter-loop",original=orig,positions=[list(p) for p in candidate],legacy=row['legacy'],nearDecor=decor,decorativeArm=bool(can_add),oldSupport=record))
print('conflict posts',originalCount,'replacement',replaced,'cantilever removals',removed,'unresolved',len(unresolved),'support rows changed',changed,'added cross-span droppers',len(attached))
# No missing support or collision may be hidden. For unresolved cases with old posts on
# the indicated secondary path, report bounded visual omission intervals for the rail worker.
# Keep actual active wire geometry unmodified even if visual path needs a short omission.
blocked=[]
for e in unresolved:
 if 'p' in e:
  _,_,s,o=nearest2(e['p']);blocked.append(dict(s=round(s,3),start=round(max(0,s-3),3),end=round(min(chain,s+3),3),why=e['reason']))
# Secondary contact lines are visually attached to the newly two-track span where feasible.
# Use native tiled lines, retain active records unchanged, and do not bridge omitted rails.
tiles={(t['x'],t['z']):t for t in survey['tiles']}
def linepiece(a,b):
 cuts={0.,1.}
 for ax in (0,2):
  if abs(b[ax]-a[ax])<1e-6:continue
  for k in range(math.floor(min(a[ax],b[ax])/1024)+1,math.ceil(max(a[ax],b[ax])/1024)):
   t=(k*1024-a[ax])/(b[ax]-a[ax])
   if 0<t<1:cuts.add(t)
 for t,u in zip(sorted(cuts),sorted(cuts)[1:]):
  p=add(a,sub(b,a),t);q=add(a,sub(b,a),u);m=add(p,sub(q,p),.5)
  k=basecell(xz(m))
  if k not in tiles:tiles[k]=dict(x=k[0],z=k[1],lines=[],supports=[])
  tiles[k]['lines'].append(dict(a=V(p),b=V(q),legacy=0))
length=0.;secondary_segments=0;at=0.
# A mapped KEMZ return connector diverges far from active overhead structure.
# Do not leave an unsupported 228m floating wire or invent dangerous new poles.
# Terminate the decorative conductor exactly at its first/last supported hangers.
first,last=min(attached),max(attached)
holes=[dict(start=a,end=b,why="no existing support near isolated decorative connector")
       for a,b in zip(sorted(attached),sorted(attached)[1:]) if b-a>90]
holes+=blocked
for w in D['ways']:
 for a,b in zip(w['points'],w['points'][1:]):
  L=math.dist(a,b);count=max(1,math.ceil(L/2))
  for i in range(count):
   lo=max(first,at+i*L/count);hi=min(last,at+(i+1)*L/count)
   if lo>=hi or any(lo<e['end'] and e['start']<hi for e in holes):continue
   p=add(a,sub(b,a),(lo-at)/L);q=add(a,sub(b,a),(hi-at)/L)
   linepiece((p[0],5.8,p[1]),(q[0],5.8,q[1]));length+=math.dist(p,q);secondary_segments+=1
  at+=L
# Verify all existing conductor lines equal bytewise in their original order per tile.
original_lookup=collections.defaultdict(list)
for x,z,l in original_lines:original_lookup[x,z].append(l)
assert all(tiles[k]['lines'][:len(lines)]==lines for k,lines in original_lookup.items())
# Position ownership: move support to tile containing its new mean, retaining correct world coordinates.
for t in list(tiles.values()):
 for q in list(t['supports']):
  a,b=XZ(q['left']),XZ(q['right']);k=basecell(add(a,sub(b,a),.5))
  if k!=(t['x'],t['z']):
   t['supports'].remove(q)
   if k not in tiles:tiles[k]=dict(x=k[0],z=k[1],lines=[],supports=[])
   tiles[k]['supports'].append(q)
survey['tiles']=sorted(tiles.values(),key=lambda t:(t['x'],t['z']))
dest=out/'Game/Assets/Resources/Kemerovo/Route10ContactWires.json';dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps(survey,separators=(',',':'))+'\n')
meta=source.with_suffix('.json.meta')
if meta.exists():dest.with_suffix('.json.meta').write_text(meta.read_text())
# Audit actual new/old active positions. Existing active lines never changed.
new_active=[q for t in survey['tiles'] for q in t['supports'] if q['legacy'] in (0,2)]
reloc=dict(source=str(source.name),activeConductorCount=len(original_lines),activeWireGeometryUnchanged=True,secondaryLengthM=round(length,3),secondarySegments=secondary_segments,attachedSupportCount=len(attached),attachedChainageM=sorted(attached),conflictingPoles=originalCount,movedPoles=replaced,removedForCantilever=removed,unresolved=unresolved,redundantRemoved=redundantRemoved,omissionIntervals=blocked,unsupportedDecorativeWireM=round(chain-length,3),wireTerminalChainagesM=[first,last],records=records,activePoles=sum(2 if q['pair'] else 1 for q in new_active),finalAssetSHA256=hashlib.sha256(dest.read_bytes()).hexdigest())
(out/'wire_refit_manifest.json').write_text(json.dumps(reloc,ensure_ascii=False,indent=2)+'\n')
print('secondary length',length,'segments',secondary_segments,'manifest',reloc['activePoles'],reloc['finalAssetSHA256'])
