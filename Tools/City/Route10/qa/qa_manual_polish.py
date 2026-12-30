#!/usr/bin/env python3
"""Independent audit of a *geometry-only* polish of an already hand-placed Unity tram network.
Usage: python3 qa_manual_polish.py baseline.asset candidate.asset [--report path] [--expect-change]
Compares the serialized data, not node indices in a generated approximation. No dependencies.
Both directions of a curve-to-curve bound are measured; sliding a Bezier control along a straight
doesn't count as moving the physical track. Distances are in Unity metres. This complements
Route10QA.Run and the actual Unity Play, contact-wire, stop and editor checks; it does not replace them.
"""
import argparse, collections, hashlib, json, math, re, sys
from pathlib import Path
VEC = r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}'
FLAT_TOL = .002
def vec(s):
    v=tuple(map(float,re.fullmatch(VEC,s).groups()))
    if not all(map(math.isfinite,v)): raise ValueError('Non-finite control')
    return v
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def mul(a,x): return tuple(v*x for v in a)
def xz(a): return (a[0],a[2])
def mid(a,b): return mul(add(a,b),.5)
def unit(a):
    s=math.hypot(*a); return mul(a,1/s) if s>1.e-10 else (0.,0.)
def ang(a,b):
    if not math.hypot(*a)*math.hypot(*b)>1.e-12: return 180.
    return math.degrees(math.atan2(abs(a[0]*b[1]-a[1]*b[0]),dot(a,b)))
def proj2(p,a,b):
    u=sub(b,a); w=sub(p,a)
    t=max(0.,min(1.,dot(w,u)/max(1.e-18,dot(u,u))))
    q=sub(w,mul(u,t)); return dot(q,q)
def split(q):
    a,b,c,d=q; ab=mid(a,b);bc=mid(b,c);cd=mid(c,d); x=mid(ab,bc);y=mid(bc,cd);m=mid(x,y)
    return (a,ab,x,m),(m,y,cd,d)
def at(q,t):
    a,b,c,d=q;u=1-t; w=(u*u*u,3*u*u*t,3*u*t*t,t*t*t)
    return tuple(sum(w[j]*q[j][k] for j in range(4)) for k in range(len(a)))
def flatten(q,out=None,depth=0):
    if out is None:out=[q[0]]
    if depth>20: raise ValueError('Unflattenable curve')
    if max(proj2(q[1],q[0],q[3]),proj2(q[2],q[0],q[3]))<=FLAT_TOL**2:
        out.append(q[3]); return out
    a,b=split(q);flatten(a,out,depth+1);flatten(b,out,depth+1); return out
def one_side(poly,other):
    # For any chord, distance to one fixed target segment is convex, hence bounded
    # by its endpoint maximum. Taking the best target segment is a valid upper bound.
    # Bisect where that conservative bound is appreciably above the measured distance.
    seg=list(zip(other,other[1:])); maxlo=0.;maxhi=0.
    def distances(p): return [math.sqrt(proj2(p,a,b)) for a,b in seg]
    def visit(a,b,da,db):
        nonlocal maxlo,maxhi
        lo=max(min(da),min(db)); maxlo=max(maxlo,lo)
        hi=min(max(x,y) for x,y in zip(da,db))
        if hi<=maxlo+.004:
            maxhi=max(maxhi,hi); return
        c=mid(a,b); dc=distances(c)
        visit(a,c,da,dc); visit(c,b,dc,db)
    da=distances(poly[0])
    for a,b in zip(poly,poly[1:]):
        db=distances(b); visit(a,b,da,db);da=db
    return maxlo,maxhi
def radius(q):
    # Dense analytical derivatives, flag cusps; not a certified global minimum.
    a,b,c,d=q;v=(sub(b,a),sub(c,b),sub(d,c)); acc=(sub(v[1],v[0]),sub(v[2],v[1])); best=1.e12
    for i in range(65):
        t=i/64.;u=1-t
        dx,dy=(3*(u*u*v[0][j]+2*u*t*v[1][j]+t*t*v[2][j]) for j in range(2))
        ddx,ddy=(6*(u*acc[0][j]+t*acc[1][j]) for j in range(2))
        speed=math.hypot(dx,dy)
        if speed<1.e-7:return 0.
        best=min(best,speed**3/max(1.e-17,abs(dx*ddy-dy*ddx)))
    return best
class Network:
    def __init__(self,path):
        s=path.read_text();ns,es=s.split('\n  nodes:\n',1)[1].split('\n  edges:\n',1)
        self.start=int(es.split('\n  start: ')[1].strip())
        self.nodes=[vec(m) for m in re.findall(r'^  - point: (\{[^\n]+\})$',ns,re.M)]
        self.second=[int(i) for i in re.findall(r'^    second: (\d+)$',ns,re.M)]
        self.nodesMeta=re.sub(r'^  - point: \{[^\n]+\}$','  - point: XYZ',ns,flags=re.M)
        self.edges=[];self.curves=[];self.meta=[];self.out=collections.defaultdict(list);self.inc=collections.defaultdict(list)
        for block in re.split(r'^  - a: ',es.partition('\n  start: ')[0],flags=re.M)[1:]:
            a=int(block.splitlines()[0]);fields=dict(re.findall(r'^    (\w+): (.*)$',block,re.M))
            b=int(fields['b']); f=vec(fields['from']);t=vec(fields['to'])
            n,m=self.nodes[a],self.nodes[b]; q=(n,add(n,f),add(m,t),m)
            i=len(self.edges); self.out[a].append(i);self.inc[b].append(i)
            self.edges.append((a,b,int(fields['route'])));self.curves.append(q)
            self.meta.append(re.sub(r'^    (from|to): \{[^\n]+\}$',r'    \1: CONTROL',block,flags=re.M))
        assert len(self.second)==len(self.nodes) and self.edges
    def trace(self,route):
        start=self.start if route==10 else next(i for i,e in enumerate(self.edges) if e[2]==route)
        result=[];seen=set(); i=start
        while i not in seen:
            if i<0: raise ValueError('Route terminated')
            seen.add(i);result.append(i);_,node,_=self.edges[i];opts=self.out[node]
            if not opts: raise ValueError('Route ends at '+str(node))
            j=1 if len(opts)>1 and self.second[node] else 0
            if route==1010 and len(opts)>1:
                inroute=[k for k in range(len(opts)) if self.edges[opts[k]][2]==route]
                if len(inroute)==1: j=inroute[0]
            i=opts[j]
        if i!=start or set(result)!={k for k,e in enumerate(self.edges) if e[2]==route}:raise ValueError('Route not an exact closed cycle: '+str(route))
        return result
class PairIndex:
    # Paired candidates are opposite tangent, comparable rail elevations and intersect a transverse.
    def __init__(self,net):
        self.grid=collections.defaultdict(list);self.net=net
        for i,q0 in enumerate(net.curves):
            if net.edges[i][2] not in (10,1010): continue
            q=tuple(xz(p) for p in q0); span=sum(math.dist(a,b) for a,b in zip(q,q[1:])); n=max(1,math.ceil(span/.65)); a=q0[0]
            for j in range(n):
                b=at(q0,(j+1)/n);flatA=xz(a);flatB=xz(b)
                self.grid[math.floor((a[0]+b[0])/24),math.floor((a[2]+b[2])/24)].append((i,flatA,sub(flatB,flatA),a[1],b[1]))
                a=b
    def probe(self,edge,t):
        q=self.net.curves[edge];p=at(q,t); d=unit(sub(xz(at(q,min(1,t+.0001))),xz(at(q,max(0,t-.0001))))); r=(-d[1],d[0]);f=xz(p)
        key=(math.floor(p[0]/12),math.floor(p[2]/12));hits=[]
        for ix in range(key[0]-1,key[0]+2):
            for iz in range(key[1]-1,key[1]+2):
                for i,a,v,h0,h1 in self.grid.get((ix,iz),()):
                    # Exclude only the own edge. Adjacent edges of the same travel direction
                    # are naturally excluded by the negative heading criterion.
                    den=dot(v,d)
                    if i==edge or den>=-.92*math.hypot(*v): continue
                    u=-dot(sub(a,f),d)/den
                    if not -.00001<=u<=1.00001 or abs(p[1]-(h0+u*(h1-h0)))>.30:continue
                    lateral=dot(add(sub(a,f),mul(v,u)),r)
                    if .65<abs(lateral)<9.5:hits.append((abs(lateral),i))
        return min(hits) if hits else None
def pctl(s,p):
    return sorted(s)[round((len(s)-1)*p)] if s else 0
def run(o,n,expect,stop790=False):
    # At stop 790 only, the owner requested removal of a false S kink without moving the street.
    # This explicit bounded allowance does not apply to the rest of the circuit or other stops.
    local_ids=(set(range(785,805))|set(range(1660,1681))) if stop790 else set()
    local_nodes={nd for nd in range(len(o.nodes)) if (o.inc[nd] or o.out[nd]) and all(e in local_ids for e in o.inc[nd]+o.out[nd])} if stop790 else set()
    if o.edges!=n.edges or o.meta!=n.meta or o.nodesMeta!=n.nodesMeta or o.start!=n.start:raise ValueError('Node/switch/edge topology or authored metadata changed')
    routes={r:o.trace(r) for r in (10,1010)}
    assert all(v==n.trace(r) for r,v in routes.items())
    changed=[i for i,(a,b) in enumerate(zip(o.curves,n.curves)) if a!=b];fail=[]
    if expect and not changed:fail.append('No curve was changed')
    nodeDrift=max(math.dist(a,b) for a,b in zip(o.nodes,n.nodes))
    vertical=max(abs(a[1]-b[1]) for x,y in zip(o.curves,n.curves) for a,b in zip(x,y))
    if vertical>1e-4:fail.append('Elevation/grade control changed')
    if any(math.dist(a,b)>(1. if i in local_nodes else .4) for i,(a,b) in enumerate(zip(o.nodes,n.nodes))):fail.append('Manual node outside named bound')
    move=[];rad=[];knees=[]
    for i in changed:
        q,p=[tuple(xz(v) for v in net.curves[i]) for net in (o,n)]
        a,b=flatten(q),flatten(p);f,g=one_side(a,b),one_side(b,a)
        bound=max(f[1],g[1])+2*FLAT_TOL
        move.append((round(bound,5),i))
        rad.append((radius(q),radius(p),i))
    if any(d>(1. if i in local_ids else .4) for d,i in move):fail.append('Physical track axis exceeds per-edge certified plan bound; inspect exact edge')
    changedset=set(changed)
    for route,path in routes.items():
        for i,j in zip(path,path[1:]+path[:1]):
            if i not in changedset and j not in changedset:continue
            def k(net):
                a,b=net.curves[i][2:];c,d=net.curves[j][:2]
                return ang(sub(xz(b),xz(a)),sub(xz(d),xz(c)))
            knees.append((k(o),k(n),i,j))
    worsened=[x for x in knees if x[1]>max(2.,x[0]+1.) and x[1]>x[0]+1.]
    newCusps=[x for x in rad if x[1]<.05 and x[0]>=.1]
    if newCusps:fail.append('New cusp/near-zero sampled radius')
    # Aggregate and list individual changes; smoothing need not improve every curvature sample.
    if worsened:fail.append('New or worsened >2 degree joint kink')
    if expect and not (sum(x[0]-x[1] for x in knees)>1 or sum(1 for a,b,i in rad if a<200 and b>a*1.1)>0):fail.append('No independently measurable smoothing')
    pi0=PairIndex(o);pi1=PairIndex(n);before=[];after=[];local_before=[];local_after=[];lost=added=0;bad=[];nq=0
    for i,e in enumerate(o.edges):
        if e[2] not in (10,1010):continue
        L=sum(math.dist(a,b) for a,b in zip(o.curves[i],o.curves[i][1:]));count=max(1,math.ceil(L/4))
        for j in range(count):
            tq=(j+.5)/count;a=pi0.probe(i,tq);b=pi1.probe(i,tq);nq+=1
            if a and not b:lost+=1
            if b and not a:added+=1
            if not a or not b:continue
            before.append(abs(a[0]-3.45));after.append(abs(b[0]-3.45))
            if i in local_ids:local_before.append(a[0]);local_after.append(b[0])
            if b[0]<2.5 and b[0]<a[0]-.04:bad.append((i,round(tq,3),round(a[0],3),round(b[0],3)))
    if bad:fail.append('New/worsened very tight opposing pair')
    def aggregate(x):
        return dict(samples=len(x),median=round(pctl(x,.5),4),p95=round(pctl(x,.95),4),rms=round(math.sqrt(sum(v*v for v in x)/max(1,len(x))),4))
    local_report=None
    if local_ids:
        region=[(radius(tuple(xz(p) for p in o.curves[i])),radius(tuple(xz(p) for p in n.curves[i]))) for i in sorted(local_ids)]
        min0,min1=min(a for a,b in region),min(b for a,b in region)
        if min1<300 or min1<=min0*2:fail.append('Named stop jog not replaced by a gentle curve')
        if not local_after or min(local_after)<3.15 or max(local_after)>4.4:fail.append('Named stop approach left double-track spacing envelope')
        local_report={'edgeRanges':[[785,804],[1660,1680]],'numberOfEdges':len(local_ids),'sampledMinRadiusM':[round(min0,2),round(min1,2)],'probedSeparationM':{'baseline':[min(local_before),max(local_before)],'candidate':[min(local_after),max(local_after)]},'maxCertifiedM':max(d for d,i in move if i in local_ids),'restMaxCertifiedM':max((d for d,i in move if i not in local_ids),default=0)}
    return {'stop790Exception':local_report,'changedEdges':len(changed),'nodes':len(o.nodes),'edges':len(o.edges),'circuits':{r:len(p) for r,p in routes.items()},'maxManualNodeMoveM':nodeDrift,'maxVerticalControlMoveM':vertical,'upperBoundMaxPlanDeviationM':max(move,default=(0,None))[0],'worstEdgesPlanBound':sorted(move,reverse=True)[:8],'changedJointCount':len(knees),'jointsOver5degBefore':sum(a>5 for a,b,*ix in knees),'jointsOver5degAfter':sum(b>5 for a,b,*ix in knees),'jointAngleSumImprovedDeg':round(sum(a-b for a,b,*ix in knees),3),'worstNewJointRegressions':sorted(worsened,key=lambda t:t[1]-t[0],reverse=True)[:8],'sampledRadiusUnder12mBefore':sum(a<12 for a,b,i in rad),'sampledRadiusUnder12mAfter':sum(b<12 for a,b,i in rad),'pairProbes':nq,'bothDetectedOpposingTrackAbsoluteSpacingErrorM':{'baseline':aggregate(before),'candidate':aggregate(after)},'lostPairProbes':lost,'newPairProbes':added,'worstTightening':bad[:12],'failures':fail}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--expect-change',action='store_true');p.add_argument('--stop-790',action='store_true',help='Only allow the bounded local S-kink correction at named stop 790');p.add_argument('--report',type=Path)
    opt=p.parse_args();o=Network(opt.baseline);n=Network(opt.candidate)
    result=run(o,n,opt.expect_change,opt.stop_790);result['baselineSHA256']=hashlib.sha256(opt.baseline.read_bytes()).hexdigest();result['candidateSHA256']=hashlib.sha256(opt.candidate.read_bytes()).hexdigest()
    s=json.dumps(result,indent=2); print(s)
    if opt.report:opt.report.write_text(s+'\n')
    sys.exit(bool(result['failures']))
