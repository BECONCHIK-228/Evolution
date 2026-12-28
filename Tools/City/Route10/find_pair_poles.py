#!/usr/bin/env python3
"""Find safe outer-verge positions only for post conflicts introduced by rail-centering."""
import sys,math,json,re,struct,collections
from pathlib import Path
repo,R,rail,decor,out=map(Path,sys.argv[1:6]);out.mkdir(parents=True,exist_ok=True)
refit_script=Path(__file__).with_name('realign_pair_contact.py');sys.argv=[str(refit_script),str(repo),str(R),str(rail),str(decor),str(out),'--audit-only'];exec(refit_script.read_text().split('cache={}',1)[0])
conflicts=read(out/'wire_audit.json')['newUnsafe'];oldPacket=read(out/'pole_relocations.json') if (out/'pole_relocations.json').exists() else dict(relocations=[]);print('new conflicts',len(conflicts),'existing candidates',len(oldPacket['relocations']))
if not conflicts:
 (out/'pole_relocations.json').write_text(json.dumps(dict(relocations=oldPacket['relocations'],unresolved=[]),indent=2)+'\n');exit(0)
# Existing KMC building footprint helper and exact road geometry; no carriageway
# centerline or broad width was changed during current straight-track task.
bargv=sys.argv;sys.argv=['base',str(repo),str(R),str(out/'clearance-tmp')];safe_ns={};exec((R/'wires/Tools/City/Route10/build_contact_wires.py').read_text().split('# Exact actual authored network,',1)[0],safe_ns);sys.argv=bargv
clear_building=safe_ns['clear_building'];sections={}
for f in (R/'road/road_manifest.json',R/'road_refinement/manifest.json'):
 for s in read(f)['sections']:sections[(str(s['id']),tuple(s['cell']))]=s
raw={r['id']:r for r in read(R/'geometry/roads_near.json')};roads=[];walks=[]
for r in read(R/'geometry/kmc_roads_near.json'):
 kind=raw.get(r['osm_id'],{}).get('highway','');dec=sections.get((str(r['kmc_id']),tuple(r['cell'])),{});width=dec.get('width',r['width']);ps=[(x,z) for x,_,z in r['points']]
 for a,b in zip(ps,ps[1:]):
  if not any(project(tuple(c['point']),a,b)[0]<40 for c in conflicts):continue
  q=(a,b,width,r['kmc_id'],r['osm_id'])
  if kind in ('footway','path','pedestrian','steps','cycleway') or r['kind']==0:walks.append(q)
  else:roads.append(q)
fillets=read(R/'smooth_rail/junctions/fillets.json')['fillets']
joined=read(R/'pair_finish/roads/joined_highway.json')['polygons']
for i,poly in enumerate(joined):
 fillets.append(dict(id='JoinedHighway'+str(i),node=tuple(sum(p[j] for p in poly)/len(poly) for j in range(2)),polygon=poly))
import bisect
env=read(R/'pair_finish/bridge/flyover_deck_envelope.json')['sections'];zz=[q['z'] for q in env]
def deck(z):
 i=bisect.bisect_left(zz,z)
 if not 0<i<len(zz):return None
 a,b=env[i-1],env[i];t=(z-a['z'])/(b['z']-a['z']);return {k:a[k]+(b[k]-a[k])*t for k in ('xMin','xMax','y')}
def deckmargin(p):
 r=deck(p[1]);return min(p[0]-r['xMin'],r['xMax']-p[0]) if r else -9999
def poly_dist(p,P):
 inside=False
 for a,b in zip(P,P[1:]+P[:1]):
  if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<a[0]+(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1]):inside=not inside
 return (-1 if inside else 1)*min(project(p,a,b)[0] for a,b in zip(P,P[1:]+P[:1]))
fixtures={}
for name in ('streetscape','lighting'):
 for o in read(R/name/'manifest.json')['objects']:fixtures[o['id']]=o
aligned=R/'platform_alignment/streetscape/delivery/Tools/City/Route10/streetscape/platform_alignment.json'
for q in read(aligned)['changes']:
 if 'object' in q:fixtures[q['object']['id']]=q['object']
for f in (R/'decorative_rail/road/lamp_relocations.json',R/'decorative_rail/streetscape/fixture_relocations.json'):
 for row in read(f)['relocations']:
  if row['id'] in fixtures:fixtures[row['id']]['position']=row['after']
pairFix=R/'pair_finish/streetscape/delivery/Tools/City/Route10/streetscape/paired_fixture_relocations.json'
if pairFix.exists():
 for row in read(pairFix)['relocations']:
  if row['id'] in fixtures:fixtures[row['id']]['position']=row['after']
obs=[(o['id'],o['kind'],xz(o['position'])) for o in fixtures.values() if o['kind'] not in ('Zebra','Curb')]
poles={};rows={}
for t in src['tiles']:
 for j,s in enumerate(t['supports']):
  for f in ('left','right') if s['pair'] else ('left',):
   p=xz(vec(s[f]));key=tuple(round(v,4) for v in p);poles[key]=p;rows[key]=(s,f)
relocs=oldPacket['relocations'].copy();unresolved=[]
for q in relocs:poles[tuple(round(v,4) for v in q['before'])]=tuple(q['after'])
poles.pop((-2269.612,-4754.9798),None)
for c in conflicts:
 p=tuple(c['point']);key=tuple(round(v,4) for v in p);s,f=rows[key];isBridge=s['bridge'] and deck(p[1]) is not None
 arms=[]
 for fld in ['arm','arm2']+(['decorativeArm'] if s.get('hasDecorativeArm') else []):
  xy=xz(vec(s[fld]));g=new_d if fld=='decorativeArm' else new_r
  if fld!='decorativeArm':
   d0,_,t0,o=old_r.hit(xy)
   if o:
    idx,u,v=o;xy=xz(curve(new_e[idx],u+(v-u)*t0))
  _,q,_,_=g.hit(xy);arms.append(q)
 other=xz(vec(s['right' if f=='left' else 'left'])) if s['pair'] else None
 if other:other=poles.get(tuple(round(v,4) for v in other),other)
 others=[q for k,q in poles.items() if k!=key and math.dist(q,p)<50]
 localobs=[(i,k,q) for i,k,q in obs if math.dist(q,p)<45];localroads=[r for r in roads if project(p,r[0],r[1])[0]<40];localwalks=[r for r in walks if project(p,r[0],r[1])[0]<25];localfillets=[r for r in fillets if math.dist(p,r['node'])<60]
 def audit(q):
  dr=new_r.hit(q)[0];dd=new_d.hit(q)[0];rr=min(((project(q,a,b)[0]-w/2,rid,oid) for a,b,w,rid,oid in localroads),default=(100,-1,-1));ww=min((project(q,a,b)[0]-w/2 for a,b,w,rid,oid in localwalks),default=100.);pp=min((math.dist(q,u) for u in others),default=100);ob=min((math.dist(q,u),k,i) for i,k,u in localobs) if localobs else (100,'','');fdi=min((poly_dist(q,f['polygon']),f['id']) for f in localfillets) if localfillets else (100,'');b=clear_building(q);span=max(math.dist(q,a) for a in arms)
  # Pair cross span should still cross the actual overhead arm(s), not put
  # both posts on the same side of both rails.
  sameSide=False
  if other:
   m=tuple(sum(a[j] for a in arms)/len(arms) for j in range(2));sameSide=dot(sub(other,m),sub(q,m))>0
  return dict(p=q,rail=dr,decor=dd,road=rr,walkway=ww,pole=pp,fixture=ob,fillet=fdi,buildingClear=b,span=span,spanPair=math.dist(q,other) if other else None,sameSide=sameSide,bridge=isBridge,deckMargin=deckmargin(q) if isBridge else None)
 results=[]
 if isBridge:
  # Candidate points lie on the independently frozen final deck shoulders.
  # Existing narrow support clearance was 1.49m; target >=1.55 when room permits.
  for i in range(-24,25):
   z=p[1]+i*.5;r=deck(z)
   if not r:continue
   for side in (-1,1):
    for inset in (.16,.20,.25,.32,.40,.48,.60,.75):
     q=(r['xMin']+inset if side<0 else r['xMax']-inset,z);rad=math.dist(p,q)
     if rad>14:continue
     a=audit(q)
     if a['rail']>=1.48 and a['decor']>=1.48 and a['deckMargin']>=.15 and a['pole']>=3 and a['fixture'][0]>=1.0 and (a['spanPair']<=45 if other else a['span']<=11.5) and not a['sameSide']:
      score=rad+3*max(0.,1.62-a['rail']);results.append((score,rad,-a['rail'],a))
 else:
  for rad in [i*.25 for i in range(1,81)]:
   for ang in range(0,360,5):
    th=math.radians(ang);q=add(p,(math.cos(th),math.sin(th)),rad)
    if new_r.hit(q)[0]<2.1 or new_d.hit(q)[0]<2.1:continue
    a=audit(q)
    if a['rail']>=2.1 and a['decor']>=2.1 and a['road'][0]>=.65 and a['fillet'][0]>=.5 and a['pole']>=3 and a['fixture'][0]>=1.7 and a['buildingClear'] and not a['sameSide'] and (a['spanPair']<=45 if other else a['span']<=11.5):
     score=rad+.25*max(0.,-.25-a['walkway'])+.03*max(0.,2-a['road'][0]);results.append((score,rad,-a['road'][0],a))
   if results and rad>=min(r[1] for r in results)+1:break
 if results:
  best=min(results)[3];q=best['p'];relocs.append(dict(before=list(p),after=list(q),legacy=s['legacy'],field=f,pair=s['pair'],moveM=math.dist(p,q),clearanceAudit=best,originalConflict=c));poles[key]=q;print('moved',p,'→',q,'rail',round(best['rail'],3),'road',round(best['road'][0],3),'span',round(best['span'],3))
 else:unresolved.append(c);print('UNRESOLVED',c)
(out/'pole_relocations.json').write_text(json.dumps(dict(relocations=relocs,unresolved=unresolved),ensure_ascii=False,indent=2)+'\n')
