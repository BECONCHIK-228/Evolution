#!/usr/bin/env python3
"""Compare exported Unity mesh triangles, not just vertices, to the native rail geometry.
Usage: python3 qa_platform_footprints.py TramNetwork.asset authored-platforms-native-before-fix.json
Obtain the triangle soup by executing Panos.CityEditor.Route10QA.ExportAuthoredPlatforms in an isolated Unity batch project.
"""
from pathlib import Path
import math,sys,json
from qa_manual_polish import Network, flatten, FLAT_TOL, xz, proj2
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def opposite(x,y):return x<0<y or y<0<x
def segd2(a,b,c,d):
    if opposite(cross(a,b,c),cross(a,b,d)) and opposite(cross(c,d,a),cross(c,d,b)):return 0.
    return min(proj2(a,c,d),proj2(b,c,d),proj2(c,a,b),proj2(d,a,b))
def tri_contains(p,a,b,c):
    if abs(cross(a,b,c))<1e-8:return False
    v=(cross(a,b,p),cross(b,c,p),cross(c,a,p))
    return min(v)>=0 or max(v)<=0
def bbox(v):return (min(p[0] for p in v),min(p[1] for p in v),max(p[0] for p in v),max(p[1] for p in v))
def bb_distance(reg,box):
    vx=max(0,reg[0]-box[2],box[0]-reg[2]);vy=max(0,reg[1]-box[3],box[1]-reg[3]);return math.hypot(vx,vy)
def inspect(net,dump):
    results=[]
    for mesh in dump['platforms']:
        v=[(a['x'],a['z']) for a in mesh['vertices']]; reg=bbox(v)
        assert v and len(v)%3==0
        # Controls bound the entire cubic. Include every physically near owned track.
        rails=[]
        for i,q in enumerate(net.curves):
            if net.edges[i][2] not in (10,1010):continue
            if min(p[1] for p in q)>mesh['max']['y']+2 or max(p[1] for p in q)<mesh['min']['y']-2:continue
            ctrl=tuple(xz(p) for p in q)
            if bb_distance(reg,bbox(ctrl))>6:continue
            f=flatten(ctrl)
            for a,b in zip(f,f[1:]):
                box=bbox((a,b))
                if bb_distance(reg,box)<6:rails.append((i,a,b,box))
        bound=6;hit=None
        for j in range(0,len(v),3):
            a,b,c=v[j:j+3];box=bbox((a,b,c))
            for i,p,q,rb in rails:
                if bb_distance(box,rb)>bound:continue
                dist=0. if tri_contains(p,a,b,c) or tri_contains(q,a,b,c) else math.sqrt(min(segd2(p,q,a,b),segd2(p,q,b,c),segd2(p,q,c,a)))
                if dist<bound:bound=dist;hit=[i,j//3]
        results.append(dict(platform=mesh['parent'],cell=mesh['cell'],triangles=len(v)//3,railEdge=(hit or [None])[0],lowerBoundClearanceM=round(max(0,bound-FLAT_TOL),5)))
        if hit is None:raise ValueError('Could not find tracks near exported native boarding island: '+mesh['parent'])
    return results
if __name__=='__main__':
    rows=inspect(Network(Path(sys.argv[1])),json.loads(Path(sys.argv[2]).read_text()));print(json.dumps(rows,ensure_ascii=False,indent=2))
    sys.exit(0 if rows and all(r['lowerBoundClearanceM']>=1.40 for r in rows) else 1)
