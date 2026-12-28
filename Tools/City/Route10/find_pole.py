import sys,math,json,re,struct,collections
from pathlib import Path
repo,R,rail,decor,out=map(Path,sys.argv[1:6]);out.mkdir(parents=True,exist_ok=True)
refit_script=Path(__file__).with_name('realign_contact.py')
sys.argv=[str(refit_script),str(repo),str(R),str(rail),str(decor),str(out),'--audit-only']
exec(refit_script.read_text().split('cache={}',1)[0])
# load the independently verified KMC building footprint helper.
bargv=sys.argv;sys.argv=['base',str(repo),str(R),str(out/'clearance-tmp')];safe_ns={};exec((R/'wires/Tools/City/Route10/build_contact_wires.py').read_text().split('# Exact actual authored network,',1)[0],safe_ns);sys.argv=bargv
clear_building=safe_ns['clear_building'];oldp=(-2368.0751,-3094.3207)
sections={(str(s['id']),tuple(s['cell'])):s for s in read(R/'road_refinement/manifest.json')['sections']}
raw={r['id']:r for r in read(R/'geometry/roads_near.json')};roads=[]
for r in read(R/'geometry/kmc_roads_near.json'):
 kind=raw.get(r['osm_id'],{}).get('highway','');dec=sections.get((str(r['kmc_id']),tuple(r['cell'])),{});width=dec.get('width',r['width']);ps=[(x,z) for x,_,z in r['points']]
 if kind in ('footway','path','pedestrian','steps','cycleway') or r['kind']==0:continue
 for a,b in zip(ps,ps[1:]):
  if project(oldp,a,b)[0]<40:roads.append((a,b,width,r['kmc_id'],r['osm_id']))
fillets=[f for f in read(R/'smooth_rail/junctions/fillets.json')['fillets'] if math.dist(oldp,f['node'])<100]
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
obs=[(o['id'],o['kind'],xz(o['position'])) for o in fixtures.values() if o['kind'] not in ('Zebra','Curb') and math.dist(xz(o['position']),oldp)<35]
poles=[];row=None
for t in src['tiles']:
 for s in t['supports']:
  for f in ('left','right') if s['pair'] else ('left',):
   p=xz(vec(s[f]));d=math.dist(p,oldp)
   if d<.01:row=s
   elif d<35:poles.append(p)
assert row is not None
arms=[xz(vec(row[k])) for k in ('arm','arm2')]
def audit(p):
 dr,_,_,_=new_r.hit(p);dd,_,_,_=new_d.hit(p);rr=min((project(p,a,b)[0]-w/2,rid,oid) for a,b,w,rid,oid in roads);pol=min((math.dist(p,q) for q in poles),default=100);ob=min((math.dist(p,q),k,i) for i,k,q in obs) if obs else (100,'','');fdi=min((poly_dist(p,f['polygon']),f['id']) for f in fillets) if fillets else (100,'');b=clear_building(p);span=max(math.dist(p,q) for q in arms)
 return dict(p=p,rail=dr,decor=dd,road=rr,pole=pol,fixture=ob,fillet=fdi,buildingClear=b,span=span)
print('old',audit(oldp));results=[]
# Check outward alternatives, nearest first. Spatial safety constraints are unchanged.
for rad in [i*.25 for i in range(1,49)]:
 for angle in range(0,360,5):
  th=math.radians(angle);p=(oldp[0]+rad*math.cos(th),oldp[1]+rad*math.sin(th));a=audit(p)
  if a['rail']>=2.1 and a['decor']>=2.1 and a['road'][0]>=.65 and a['fillet'][0]>=.5 and a['pole']>=3 and a['fixture'][0]>=1.7 and a['buildingClear'] and a['span']<=11.5:results.append((rad,-a['road'][0],a))
 if results and rad>=min(r[0] for r in results)+.5:break
print('candidates',len(results));
if results:
 best=min(results)[2];print('BEST',json.dumps(best,ensure_ascii=False,indent=2));(out/'pole_relocation.json').write_text(json.dumps(dict(old=audit(oldp),new=best),ensure_ascii=False,indent=2)+'\n')
else:print('NO SAFE CANDIDATE')
