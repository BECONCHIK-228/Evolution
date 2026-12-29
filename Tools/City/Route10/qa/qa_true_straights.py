#!/usr/bin/env python3
"""Read-only straight-corridor audit. Needs qa_manual_polish and qa_crossing_wiggles on PYTHONPATH.
Scope contains only named, reviewer-approved track ID sets; no supplied geometry, angles, or fit coefficients are used.
Run this alongside the unmodified Unity clearance / road / contact / stop / play gates.
"""
import argparse, hashlib, json, math
from pathlib import Path
from qa_manual_polish import Network, flatten, one_side, FLAT_TOL, xz, sub, dot, unit, ang, proj2, at, radius
from qa_crossing_wiggles import rows
BASE_SHA='485e98f2241cff56cd319667ba4f02eb666d7cda7d32468ce0b9b745760d65ad'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pts(n,k):return [xz(p) for p in n.curves[k]]
def line_data(n,path):
    # Derive a line solely from endpoint positions of the ACTUAL serialized cubics.
    p=pts(n,path[0])[0];q=pts(n,path[-1])[-1];axis=unit(sub(q,p));side=(-axis[1],axis[0]);projections=[];steps=[];res=[];length=math.dist(p,q)
    assert length>5 and all(n.edges[k][1]==n.edges[j][0]for k,j in zip(path,path[1:])),path
    for k in path:
        poly=pts(n,k);projections.extend(poly)
        res.extend(abs(dot(sub(pt,p),side))for pt in poly)
        steps.extend(dot(sub(v,u),axis)for u,v in zip(poly,poly[1:]))
    return p,q,axis,side,projections,min(steps),max(res),length
def geometry(n,paths):
    a,b=(line_data(n,path) for path in paths)
    p,q,d,t,controls,step,r,L=a;p1,q1,d1,t1,other,step1,r1,L1=b
    # Longitudinal overlap avoids a false positive for end-to-end extensions.
    s=[dot(sub(pt,p),d)for pt in (p1,q1)];overlap=min(L,max(s))-max(0,min(s))
    offsets=[dot(sub(pt,p),t)for pt in other];commonAxisResidual=max(r,max(offsets)-min(offsets))
    return dict(longitudinalOverlapM=overlap,axisLengthsM=[L,L1],axisMaxResidualM=[r,r1],opposingAngleErrorDeg=180-ang(d,d1),constantNormalSpacingM=[min(map(abs,offsets)),max(map(abs,offsets))],commonAxisDeviationM=commonAxisResidual,minForwardControlStepM=min(step,step1))
def ordered(n,ids):
    orig=list(ids)
    if n.edges[orig[0]][1]!=n.edges[orig[1]][0]:orig.reverse()
    if any(n.edges[k][1]!=n.edges[j][0] for k,j in zip(orig,orig[1:])):raise ValueError('Non-contiguous core '+str(ids))
    return orig
def main(base,cand,scope):
    if sha(base)!=BASE_SHA:raise ValueError('Wrong baseline: supply immutable manual-polish snapshot')
    o,n=Network(base),Network(cand)
    if o.edges!=n.edges or o.meta!=n.meta or o.start!=n.start or o.nodesMeta!=n.nodesMeta:raise ValueError('Changed native graph or crossing/bed/switch metadata')
    rings={r:o.trace(r)for r in(10,1010)}
    if any(path!=n.trace(r)for r,path in rings.items()):raise ValueError('Route topology changed')
    errors=[];notes=[];owners={};cores=set()
    for site in scope:
        for i in site['permitted']:
            if i in owners:raise ValueError('Overlapping scope '+str(i))
            owners[i]=site
        paths=[ordered(o,g)for g in site['cores']];cores.update(sum(paths,[]))
        if not set(sum(paths,[]))<=set(site['permitted']):raise ValueError('Core touch outside reviewed scope')
        if not all(n.edges[i][2] in rings for i in site['permitted']):raise ValueError('Unrelated edge in scope')
        old,new=geometry(o,paths),geometry(n,paths)
        gap=site['spacingM']
        if gap=='fixed-portals':
            # Use frozen serialized author coordinates, never candidate-reported spacing.
            p,q=(xz(o.nodes[i])for i in site['portals'])
            gap=math.dist(p,q)
            if any(o.nodes[i]!=n.nodes[i]for i in site['portals']):errors.append(site['name']+': detailed-stage portal moved')
        if any(o.nodes[i]!=n.nodes[i] for i in site.get("portals",[])):errors.append(site["name"]+": authored portal was moved")
        for label,failed in [
                ('noncollinear controls',max(new['axisMaxResidualM'])>.001),
                ('axes not parallel',new['opposingAngleErrorDeg']>.0015),
                ('variable spacing',new['commonAxisDeviationM']>.002),
                ('invalid target spacing',max(abs(d-gap)for d in new['constantNormalSpacingM'])>.002),
                ('reversing cubic/tangent',new['minForwardControlStepM']<1e-6),
                ('under-covered screenshot/core',new['longitudinalOverlapM']<site['minOverlapM'])]:
            if failed:errors.append(site['name']+': '+label)
        notes.append(dict(site=site['name'],coreEdgeCounts=list(map(len,paths)),before=old,after=new,targetSpacingM=gap))
    changes={i for i in range(len(o.edges))if o.curves[i]!=n.curves[i]}
    if not changes or changes-set(owners):errors.append('Unexpected geometry outside frozen scope '+str(sorted(changes-set(owners))))
    vertical=max(abs(p[1]-q[1]) for a,b in zip(o.curves,n.curves) for p,q in zip(a,b))
    if vertical>1e-8:errors.append('Changed native vertical geometry')
    for i,(p,q)in enumerate(zip(o.nodes,n.nodes)):
        if p!=q and (not (o.inc[i] or o.out[i]) or any(k not in owners for k in o.inc[i]+o.out[i])):errors.append('Unrelated node moved: '+str(i))
    maxMove={};tangent=[];newCusps=[];physicalCrossing=[];changedRadii=[]
    for i in sorted(changes):
        aa,bb=pts(o,i),pts(n,i);a,b=flatten(aa),flatten(bb)
        dist=max(one_side(a,b)[1],one_side(b,a)[1])+2*FLAT_TOL
        site=owners.get(i)
        if site:
            maxMove[site['name']]=max(maxMove.get(site['name'],0),dist)
            if dist>site['maxMoveM']:errors.append(f'e{i} exceeds authored-site movement bound: {dist:.5f}')
        ro,rn=radius(aa),radius(bb);changedRadii.append((rn,ro,i))
        if rn<.05 and ro>=.1:newCusps.append(i)
    for r,path in rings.items():
        for i,j in zip(path,path[1:]+path[:1]):
            if i not in changes and j not in changes:continue
            def k(net):
                a,b=pts(net,i)[2:];c,d=pts(net,j)[:2]
                return ang(sub(b,a),sub(d,c))
            before,after=k(o),k(n);tangent.append((after,before,i,j))
            if after>max(.05,before+.05):errors.append(f'New sharp seam e{i}->e{j} {after:.3f}deg')
    if newCusps:errors.append('New cusp(s) '+str(newCusps))
    refs=rows(o)
    if refs!=rows(n):errors.append('Lost at-grade reference')
    for (r,ref),ids in refs.items():
        if not changes.intersection(ids):continue
        def nearest(net):
            polylines=[flatten(pts(net,i))for i in ids]
            return min(math.sqrt(proj2(ref,a,b))for poly in polylines for a,b in zip(poly,poly[1:]))
        pre,post=nearest(o),nearest(n);physicalCrossing.append(dict(route=r,xz=ref,edges=ids,oldM=pre,newM=post))
        if post-pre>(.25 if r==1010 else .67)+2*FLAT_TOL:errors.append(f'Crossing {ids} moved away from its original road anchor')
    return dict(inputSHA=sha(base),candidateSHA=sha(cand),nativeRoutes={k:len(v)for k,v in rings.items()},totalEdges=len(o.edges),unchangedEdges=len(o.edges)-len(changes),changedEdges=len(changes),exactCoreEdges=len(cores),blendEdgesChanged=len(changes-cores),outsideScopeChanged=sorted(changes-set(owners)),maxVerticalDeltaM=vertical,sharedCrossingDescriptors=len(refs),checkedMovedCrossings=physicalCrossing,certifiedMaxMoveM=maxMove,maxAffectedKinkDeg_before_after=([max(y[1]for y in tangent),max(y[0]for y in tangent)] if tangent else []),maxSeamAfter=sorted(tangent,reverse=True)[:3],minRadiiAfter=list(sorted(changedRadii)[:3]),sites=notes,failures=errors)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('baseline',type=Path);a.add_argument('candidate',type=Path);a.add_argument('scope',type=Path);a.add_argument('-o','--output',type=Path);x=a.parse_args()
    d=main(x.baseline,x.candidate,json.loads(x.scope.read_text()));s=json.dumps(d,indent=2,ensure_ascii=False)
    if x.output:x.output.write_text(s+'\n')
    print(s);raise SystemExit(bool(d['failures']))
