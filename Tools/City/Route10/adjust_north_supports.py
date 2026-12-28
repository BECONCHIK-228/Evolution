#!/usr/bin/env python3
"""Final authored North platform fallback supports; use true widened native road geometry."""
import sys,json,math,collections
from pathlib import Path
repo,R,rail,decor,out=map(Path,sys.argv[1:6])
# Use existing geometry/clearance machinery without re-running unbounded searches.
path=Path(__file__).with_name('find_pair_poles.py');argv=list(sys.argv);sys.argv=[str(path),str(repo),str(R),str(rail),str(decor),str(out)]
ns={"__file__":str(path)};exec(path.read_text().split('for c in conflicts:',1)[0],ns);sys.argv=argv
for k in ('read','xz','vec','project','new_r','new_e','curve','clear_building','obs','rows','poles','roads','walks','fillets','poly_dist','dot','sub','add'):
 globals()[k]=ns[k]
previous=read(R/'pair_finish/wires/pole_relocations.json')['relocations'];previousKeys={tuple(p['before']) for p in previous};poles={k:v for k,v in poles.items() if k not in {(849.0547,1734.1235),(866.9123,1766.4933),(835.5805,1741.5669),(852.1729,1774.6697)}}
# Exact centreline evaluator used by CityRaduga.Sample/Across/At. The author road
# geometry is unmodified; only the narrow west boarding bay shifts inner edge.
ns2={"__file__":str(R/'pair_finish/native_stops/sample_native_north_median.py')};p=R/'pair_finish/native_stops/sample_native_north_median.py';sys.argv=[str(p),'--repo',str(repo),'--out',str(out/'ignored.json')];exec(p.read_text().split('rows=[]',1)[0].replace('rows=[]','rows=[]'),ns2);sys.argv=argv
native_at=ns2['at'];north,west=ns2['north'],ns2['south'];nw,sw=ns2['nw'],ns2['sw'];stationF=ns2['station']
def busbay(s): return 1.6*max(0,min(1,(s-396)/10,(452-s)/10))
def width(side,s):return max(nw if side=='east' else sw,10.95)+(busbay(s) if side=='east' else 0)
def sidepos(side,s,d):return native_at(north,s,d-nw/2) if side=='east' else native_at(west,s,-d+sw/2)
# Author bus shelter and bus sign remain enabled even when contact support lamps are masked.
fixtures=[('nativeBusShelter',sidepos('east',425,width('east',425)+2.5),3.4),('nativeBusSign',sidepos('east',415,width('east',415)+.55),2.0)]
# True platform plate, guardrail and marker occupy this compact west bay.
platform=[sidepos('west',s,d) for s in (398+i*.5 for i in range(61)) for d in (-.05,.8)]
# Exact actual nearest rail distances: grid outside its envelope returns sentinel9999.
localrails=[]
for e in new_e.values():
 if math.dist(xz(e[0]),(860,1760))>100 and math.dist(xz(e[3]),(860,1760))>100:continue
 n=max(1,math.ceil(sum(math.dist(u,v) for u,v in zip(e[:3],e[1:4]))/.25));ps=[xz(curve(e,i/n)) for i in range(n+1)];localrails.extend(zip(ps,ps[1:]))
# Existing original source arms are mapped to same directed final track.
change=[];clusters=[((849.0547,1734.1235),(835.5805,1741.5669)),((866.9123,1766.4933),(852.1729,1774.6697))]
for pairIndex,cluster in enumerate(clusters):
 origs=cluster;pair=[]
 for old,side in zip(cluster,('east','west')):
  sup,f=rows[old];assert sup['legacy']==6 and sup['pair'];s0=stationF(old);sref=sum(stationF(q) for q in cluster)/2
  arms=[]
  for field in ('arm','arm2'):
   p=xz(vec(sup[field]));d,_,t,o=ns['old_r'].hit(p);assert o
   idx,u,v=o;arms.append(xz(curve(new_e[idx],u+(v-u)*t)))
  opts=[]
  for k in range(-20,21):
   s=sref+k*.5
   for margin in (.85,1.05,1.25,1.45):
    p=sidepos(side,s,width(side,s)+margin);rb=min(project(p,a,b)[0] for a,b in localrails)
    rr=min(((project(p,a,b)[0]-w/2,rid,oid) for a,b,w,rid,oid in roads),default=(100,-1,-1));ww=min((project(p,a,b)[0]-w/2 for a,b,w,*_ in walks),default=100.);pp=min((math.dist(p,q) for q in poles.values()),default=100);ob=min(((math.dist(p,q),k,i) for i,k,q in obs),default=(100,'',''));fdi=min(((poly_dist(p,f['polygon']),f['id']) for f in fillets if math.dist(p,f['node'])<80),default=(100,''));nsafe=min((math.dist(p,q)-d for _,q,d in fixtures),default=100);pl=min(math.dist(p,q) for q in platform);span=max(math.dist(p,q) for q in arms)
    if rb<2.1 or rr[0]<.65 or pp<3 or ob[0]<1.7 or fdi[0]<.5 or nsafe<.3 or pl<1.4 or not clear_building(p):continue
    audit=dict(p=p,rail=rb,decor=9999,road=rr,walkway=ww,pole=pp,fixture=ob,fillet=fdi,buildingClear=True,span=span,spanPair=0,sameSide=False,bridge=False,deckMargin=None,nativeStation=s,nativeSide=side,nativeWidth=width(side,s),nativeCurbMargin=margin,nativeBusFixtureSafety=nsafe,platformMinimumM=pl)
    # Align same span to its original cross-section instead of creating diagonal
    # cable runs merely to save metres of pole displacement.
    opts.append((abs(s-sref)*2+margin+.08*math.dist(old,p),audit))
  if not opts:raise RuntimeError('No valid outer verge '+str(old))
  best=min(opts,key=lambda x:x[0])[1];pair.append((old,f,best));poles[old]=best['p']
 # Verify paired masts opposite correct sides, joint span, supports and footings.
 a,b=(z[2]['p'] for z in pair);span=math.dist(a,b);assert span<45
 for old,f,best in pair:
  best['spanPair']=span;best['pole']=min(best['pole'],span)
  change.append(dict(before=list(old),after=list(best['p']),legacy=6,field=f,pair=True,forceNativeRoad=True,moveM=math.dist(old,best['p']),clearanceAudit=best,originalConflict=dict(reason='Native 3-lane widening and platform pair; exact author road edge, fallback-only.')))
  print('North exact',old,'→',best['p'],'station',round(best['nativeStation'],2),'native margin',best['nativeCurbMargin'],'track clearance',round(best['rail'],3),'platform',round(best['platformMinimumM'],2),'cross span',round(span,2),flush=True)
assert len(previous)==71 and len(change)==4
(out/'pole_relocations.json').write_text(json.dumps(dict(relocations=previous+change,unresolved=[]),ensure_ascii=False,indent=2)+'\n')
(out/'north_support_audit.json').write_text(json.dumps(dict(prior71Unchanged=True,exactFourNewChanges=change),ensure_ascii=False,indent=2)+'\n')
