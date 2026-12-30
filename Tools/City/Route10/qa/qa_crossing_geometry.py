#!/usr/bin/env python3
"""Replay the scoped crossing-polish geometry test against the exact manually-polished baseline.
Use the paired-road/stop/overhead Unity gates as well; this only proves geometric invariants.
The scope file lists approved named local windows. It is not synthesized from the tested candidate.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
from qa_manual_polish import Network,PairIndex,flatten,one_side,FLAT_TOL,xz,radius,ang,sub,at,pctl
from qa_crossing_wiggles import inspect,rows
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fail(msg):raise ValueError(msg)
def verify(base,candidate,scope):
    original=Network(base);new=Network(candidate);policy=json.loads(scope.read_text());errors=[]
    if sha(base)!=policy['base']:fail('Wrong independent baseline')
    if original.edges!=new.edges or original.meta!=new.meta or original.nodesMeta!=new.nodesMeta or original.start!=new.start:fail('Changed topology, fixed crossing descriptors, elevations profile or metadata')
    rings={route:original.trace(route)for route in(10,1010)}
    if any(v!=new.trace(r)for r,v in rings.items()):fail('Native route lost or reordered edges')
    scopes={}
    for site in policy['sites']:
        # Sites are fixed baseline geometry around explicitly named adjacent/opposite edges.
        for i in site['edges']:
            if i in scopes:fail('Overlapping approval windows')
            if original.edges[i][2] not in rings:fail('Unrelated route in scope')
            p=xz(at(original.curves[i],.5))
            if math.dist(p,site['baselineCenterXZ'])>180.:fail('Site scope not local '+site['id'])
            scopes[i]=site
    def limit(i):
        d=scopes[i]['maxPlanShiftM']
        if original.edges[i][2]==1010:d=min(d,policy['southernMaxPlanShiftM'])
        if '    - point: ' in original.meta[i]:d=min(d,policy['crossingEdgeMaxPlanShiftM'])
        return d
    changes=[i for i,(a,b) in enumerate(zip(original.curves,new.curves))if a!=b];bound={};radi={}
    if not changes:fail('Nothing changed')
    if any(i not in scopes for i in changes):fail('Unapproved edge outside local windows')
    if any(abs(a[1]-b[1])>1e-4 for x,y in zip(original.curves,new.curves)for a,b in zip(x,y)):fail('Height/grade control changed')
    for i in changes:
        aa,bb=[tuple(xz(v)for v in q.curves[i])for q in(original,new)]
        a,b=flatten(aa),flatten(bb);f,g=one_side(a,b),one_side(b,a)
        bound[i]=max(f[1],g[1])+2*FLAT_TOL;radi[i]=(radius(aa),radius(bb))
        if bound[i]>limit(i):errors.append(f'{scopes[i]["id"]} edge{i}: {bound[i]:.5f} > {limit(i)}')
    node_max=0
    for i,(p,q)in enumerate(zip(original.nodes,new.nodes)):
        d=math.dist(p,q);node_max=max(node_max,d)
        if d<1.e-7:continue
        connected=set(original.inc[i]+original.out[i])
        if not connected or any(k not in scopes or d>limit(k)+1e-7 for k in connected):errors.append(f'Node{i} left approved footprint')
    turns=[];changed=set(changes)
    for r,path in rings.items():
        for i,j in zip(path,path[1:]+path[:1]):
            if i not in changed and j not in changed:continue
            def k(net):
                a,b=net.curves[i][2:];c,d=net.curves[j][:2]
                return ang(sub(xz(b),xz(a)),sub(xz(d),xz(c)))
            a,b=k(original),k(new);turns.append((a,b,i,j))
            if b>max(2.,a+1.) and b>a+1.:errors.append(f'New sharp seam {i}->{j}: {a:.3f} to {b:.3f}')
    if any(a>=.1 and b<.05 for a,b in radi.values()):errors.append('New cusp')
    pi0,pi1=PairIndex(original),PairIndex(new);p0=[];p1=[];lost=added=tightened=0
    group={site['id']:[] for site in policy['sites']}
    for i,e in enumerate(original.edges):
        if e[2] not in rings:continue
        q=original.curves[i];L=sum(math.dist(a,b)for a,b in zip(q,q[1:]));num=max(1,math.ceil(L/4))
        for j in range(num):
            t=(j+.5)/num;a,b=pi0.probe(i,t),pi1.probe(i,t)
            lost+=bool(a and not b);added+=bool(b and not a)
            if not (a and b):continue
            x,y=abs(a[0]-3.45),abs(b[0]-3.45);p0.append(x);p1.append(y)
            if i in scopes:group[scopes[i]['id']].append((a[0],b[0]))
            if b[0]<2.5 and b[0]<a[0]-.04:tightened+=1
    if len(p0)<8100 or lost>3 or tightened:errors.append(f'Paired route probes deteriorated: {len(p0)} matched / {lost} lost / {tightened} worse tight spacing')
    def aggregate(x):
        return dict(count=len(x),median=round(pctl(x,.5),4),p95=round(pctl(x,.95),4),rms=round(math.sqrt(sum(v*v for v in x)/max(1,len(x))),4))
    x,y=aggregate(p0),aggregate(p1)
    if y['rms']>=x['rms'] or y['median']>=x['median']:errors.append('No global spacing improvement')
    crossing=inspect(original,new);oldrefs=rows(original);newrefs=rows(new)
    if oldrefs!=newrefs:errors.append('Lost or changed crossing metadata')
    for r in crossing:
        d=r['candidateToSameRoadAnchorM']-r['baselineNearM']
        allowed=policy['southernMaxPlanShiftM'] if r['route']==1010 else policy['crossingEdgeMaxPlanShiftM']
        if d>allowed+.01:errors.append(f'Rasterized rails moved away from fixed socket {r["crossing"]}: {d:.3f} > {allowed}')
    leads=[r for r in crossing if r.get('suspectedS')]
    better=sum(sum(w['after']['opposedHeadingDeg']for w in r['windows'])+.05<sum(w['before']['opposedHeadingDeg']for w in r['windows'])for r in leads)
    if better<10:errors.append('No measured improvement on candidate straight-crossing leads')
    info=[]
    for site in policy['sites']:
        i=site['id'];ids=[e for e in site['edges']if e in bound]
        p=group[i];q0=[abs(a-3.45)for a,b in p];q1=[abs(b-3.45)for a,b in p]
        info.append(dict(site=i,changedEdges=len(ids),certifiedMaxMoveM=round(max((bound[e]for e in ids),default=0),5),minSampledRadiusBeforeM=round(min((radi[e][0]for e in ids),default=9999),3),minSampledRadiusAfterM=round(min((radi[e][1]for e in ids),default=9999),3),pairErrorBefore=aggregate(q0),pairErrorAfter=aggregate(q1)))
    return dict(baselineSHA256=sha(base),candidateSHA256=sha(candidate),edges=len(original.edges),nodes=len(original.nodes),routeEdges={k:len(v)for k,v in rings.items()},fixedCrossingRefs=len(oldrefs),changedEdges=len(changes),maxCertifiedPlanShiftM=round(max(bound.values()),5),maxCertifiedSouthernShiftM=round(max((v for i,v in bound.items()if original.edges[i][2]==1010),default=0),5),maxCertifiedCrossingEdgeShiftM=round(max((v for i,v in bound.items()if '    - point: ' in original.meta[i]),default=0),5),maxNodeShiftM=node_max,baselineSampledRadiiUnder12M=sum(a<12 for a,b in radi.values()),candidateSampledRadiiUnder12M=sum(b<12 for a,b in radi.values()),pairedSpacingErrorBefore=x,pairedSpacingErrorAfter=y,lostPairProbes=lost,additionalPairProbes=added,tighterUnder2_5m=tightened,baselineSLeads=len(leads),improvedLeads=better,windowReports=info,failures=errors)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('baseline',type=Path);a.add_argument('candidate',type=Path);a.add_argument('--scope',type=Path,default=Path(__file__).with_name('qa_crossing_scope.json'));a.add_argument('--report',type=Path);p=a.parse_args();d=verify(p.baseline,p.candidate,p.scope)
    if p.report:p.report.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in d.items()if k!='windowReports'},ensure_ascii=False,indent=2));sys.exit(bool(d['failures']))
