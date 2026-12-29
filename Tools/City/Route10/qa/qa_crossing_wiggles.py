#!/usr/bin/env python3
"""Measure short direction reversals at each unique editable road crossing, on both route circuits.
Window probes are located in the original arc-length frame to compare the same authored IDs.
Report flags are geometry leads, not proof of defects: only the live road/pedestrian scene can validate a change.
"""
import argparse,bisect,json,math,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from qa_manual_polish import Network, at, xz, radius, flatten,one_side,FLAT_TOL, sub, dot, unit
V2=r'\{x: ([^,]+), y: ([^}]+)\}'
def rows(n):
    u={}
    for i,block in enumerate(n.meta):
        a,b,r=n.edges[i]
        if r not in (10,1010):continue
        for line in re.findall(r'    - point: ('+V2+r')',block):
            pt=(float(line[1]),float(line[2]));key=(r,pt)
            if key not in u:u[key]=[]
            u[key].append(i)
    return u
class Track:
    def __init__(self,n,r):
        self.n=n;self.r=r;self.edges=n.trace(r);self.points=[];self.arc=[];self.edge={} ; a=0
        for i in self.edges:
            local=flatten(tuple(xz(v) for v in n.curves[i]));p=local[0];ds=0
            # Re-sample curve so direction, chord departure and route station use smooth analytic tangents.
            length=sum(math.dist(v,w) for v,w in zip(local,local[1:]));steps=max(1,math.ceil(length/.30))
            local=[xz(at(n.curves[i],j/steps))for j in range(steps+1)]
            for j,q in enumerate(local[:-1]):
                self.points.append(q);self.arc.append(a+ds)
                ds+=math.dist(q,local[j+1])
            self.edge[i]=(a,a+ds);a+=ds
        self.length=a;self.points.append(self.points[0]);self.arc.append(a)
    def p(self,a):
        a=a%self.length;i=bisect.bisect_right(self.arc,a)-1;t=(a-self.arc[i])/max(1e-10,self.arc[i+1]-self.arc[i])
        p,q=self.points[i:i+2];return (p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1]))
    def near(self,q,ids):
        best=(1e9,0,None)
        for e in ids:
            lo,hi=self.edge[e];i,j=bisect.bisect_left(self.arc,lo),bisect.bisect_right(self.arc,hi)
            for k in range(i,min(j,len(self.arc)-1)):
                p,b=self.points[k:k+2];v=sub(b,p);t=max(0.,min(1.,dot(sub(q,p),v)/max(1e-12,dot(v,v))))
                d=math.dist(q,(p[0]+t*v[0],p[1]+t*v[1]))
                if d<best[0]:best=(d,self.arc[k]+t*(self.arc[k+1]-self.arc[k]),e)
        return best
    def metrics(self,arc,w):
        pts=[self.p(arc+i*.5) for i in range(-2*w,2*w+1)];tangs=[unit(sub(pts[i+2],pts[i-2])) for i in range(2,len(pts)-2)]
        if len(tangs)<5:return {}
        delta=[]
        for a,b in zip(tangs,tangs[1:]):delta.append(math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],dot(a,b))))
        c0,c1=(sum(max(0,d)for d in delta),sum(max(0,-d)for d in delta));signed=c0-c1;mutual=min(c0,c1)
        # Compare straight chord across the window; curved corridors can also have one-sign large total.
        a,b=pts[0],pts[-1];axis=unit(sub(b,a));lat=lambda p:(p[0]-a[0])*axis[1]-(p[1]-a[1])*axis[0];lats=list(map(lat,pts));heads=lambda t:math.degrees(math.atan2(axis[0]*t[1]-axis[1]*t[0],dot(axis,t)))
        return dict(width=w,opposedHeadingDeg=round(mutual,3),netHeadingDeg=round(signed,3),chordDeviationM=round(max(abs(x)for x in lats),4),positiveM=round(max(lats),4),negativeM=round(-min(lats),4),peakSteerDeg=round(max(abs(heads(t)) for t in tangs),3))
def inspect(base,candidate):
    out=[]
    tb,tn={r:Track(base,r)for r in(10,1010)},{r:Track(candidate,r)for r in(10,1010)};ref=rows(base);new=rows(candidate)
    for (r,pt),ids in ref.items():
        b=tb[r];n=tn[r];d,s,e=b.near(pt,ids);dn,sn,en=n.near(pt,ids)
        rec=dict(route=r,crossing=pt,crossingEdges=ids,nearestEdge=e,baselineNearM=round(d,4),candidateToSameRoadAnchorM=round(dn,4),windows=[])
        for w in (12,20,30):
            u,v=b.metrics(s,w),n.metrics(sn,w)
            bflag=(abs(u['netHeadingDeg'])<12 and u['opposedHeadingDeg']>6 and u['chordDeviationM']>.28)
            if bflag and not rec.get('suspectedS'):rec['suspectedS']=True
            rec['windows'].append(dict(before=u,after=v))
        out.append(rec)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline',type=Path);p.add_argument('candidate',nargs='?',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    base=Network(a.baseline);cand=Network(a.candidate or a.baseline);res=inspect(base,cand); sus=[r for r in res if r.get('suspectedS')]
    for x in sorted(sus,key=lambda r:max(w['before']['opposedHeadingDeg'] for w in r['windows']),reverse=True):
        print(x['route'],x['nearestEdge'], x['crossing'], x['crossingEdges'],[(w['before']['width'],w['before']['opposedHeadingDeg'],w['before']['netHeadingDeg'],w['before']['chordDeviationM'],w['after']['opposedHeadingDeg'],w['after']['chordDeviationM'])for w in x['windows']])
    print(f'{len(res)} unique road-center references; {len(sus)} inspection leads: not all necessarily defects')
    if a.report:a.report.write_text(json.dumps(res,indent=2)+'\n')
