#!/usr/bin/env python3
"""Compare physical spacing using cross-sections on the native graph; not an assumption that all corridors must be collinear.
Requires qa_manual_polish on PYTHONPATH. Test the original whole-route safeguards and prohibit extending a historical
locked narrow throat into a new lengthy encounter conflict. The documented vehicle's side geometry extends about 1.31m.
"""
import argparse,hashlib,json,math
from pathlib import Path
from qa_manual_polish import Network,PairIndex,xz,at,pctl
BASE='485e98f2241cff56cd319667ba4f02eb666d7cda7d32468ce0b9b745760d65ad'
def stats(x):return dict(median=pctl(x,.5),p95=pctl(x,.95),rms=math.sqrt(sum(i*i for i in x)/max(1,len(x))))
def portal(net,ix):
    length=0.;near={str(v):0. for v in(2.5,2.625,2.65)}
    for i in range(951,969):
        q=net.curves[i];p=q[0];K=120
        for j in range(1,K+1):
            b=at(q,j/K);ds=math.dist(xz(p),xz(b));p=b;hit=ix.probe(i,(j-.5)/K)
            if hit is None:continue
            length+=ds
            for key in near:
                if hit[0]<float(key):near[key]+=ds
    return dict(sampledLengthM=length,subThresholdMetres=near)
def check(base,can):
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(base)!=BASE:raise ValueError('Incorrect manual baseline')
    a,b=Network(base),Network(can);ia,ib=PairIndex(a),PairIndex(b);before=[];after=[];tighter=[];lost=added=0
    for i,e in enumerate(a.edges):
        if e[2] not in(10,1010):continue
        L=sum(math.dist(p,q)for p,q in zip(a.curves[i],a.curves[i][1:]));K=max(1,math.ceil(L/4))
        for j in range(K):
            t=(j+.5)/K;u,v=ia.probe(i,t),ib.probe(i,t);lost+=bool(u and not v);added+=bool(v and not u)
            if not (u and v):continue
            before.append(abs(u[0]-3.45));after.append(abs(v[0]-3.45))
            if v[0]<2.5 and v[0]<u[0]-.04:tighter.append((i,t,u[0],v[0]))
    p,q=portal(a,ia),portal(b,ib);errors=[]
    if tighter:errors.append(f'{len(tighter)} new/worsened <2.5m passing gaps')
    if lost>3 or len(after)<8100:errors.append(f'Whole-route pair probe loss: {lost}, total {len(after)}')
    # Dense numerical integration has maximum 0.11m step; reserve only two mesh sampling steps, not metres of newly tight track.
    for key in p['subThresholdMetres']:
        if q['subThresholdMetres'][key]>p['subThresholdMetres'][key]+.25:errors.append(f'Raduga: extra track tighter than {key}m')
    return dict(sha=sha(can),probes=len(before),lost=lost,added=added,before=stats(before),after=stats(after),tightenedCount=len(tighter),worst=sorted(tighter,key=lambda x:x[3]-x[2])[:6],radugaBefore=p,radugaAfter=q,failures=errors)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('baseline',type=Path);a.add_argument('candidate',type=Path);a.add_argument('--report',type=Path);p=a.parse_args();d=check(p.baseline,p.candidate);s=json.dumps(d,indent=2)
    if p.report:p.report.write_text(s+'\n')
    print(s);raise SystemExit(bool(d['failures']))
