#!/usr/bin/env python3
"""Append the surveyed southern counter-loop as native editable tracks (no Unity caches required).
Usage: python3 native_counter_loop.py Game/Assets/Resources/Kemerovo/{Route10DecorativeRails.json,TramNetwork.asset}
Existing edges, switches, authored changes and the selected start are left byte-for-byte intact.
"""
import argparse, bisect, json, math, re
from pathlib import Path

ROUTE=1010
TOL=.015  # maximum permitted plan deviation (metres) at each survey station
MAX_SPAN=18.

def build(survey, asset):
    data=json.loads(survey.read_text())
    assert data["version"]==1 and len(data["sections"])==1
    section=data["sections"][0]; rows=section["points"]; n=len(rows)-1
    assert section["closed"] and n>=3
    xz=[complex(p["p"]["x"],p["p"]["z"]) for p in rows]; station=[p["s"] for p in rows]
    assert abs(xz[0]-xz[-1])<.001 and all(b>a for a,b in zip(station,station[1:]))
    tangent=[]
    for i in range(n):
        u=xz[i]-xz[(i-1)%n]; v=xz[(i+1)%n]-xz[i]
        t=u/max(1e-8,abs(u))+v/max(1e-8,abs(v))
        assert abs(t)>.01, "discontinuous centre line"
        tangent.append(t/abs(t))
    tangent.append(tangent[0])
    def fit(i,j):
        span=station[j]-station[i]; arm=span/3
        a=xz[i];d=xz[j]; b=a+arm*tangent[i];c=d-arm*tangent[j]
        def eval_at(t): return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
        check=[(abs(eval_at((station[k]-station[i])/span)-xz[k]),k) for k in range(i+1,j)]
        return b-a,c-d,max(check,default=(0.,i))
    cuts=set([0,n])
    for i in range(1,n):
        if rows[i]["bed"]!=rows[i-1]["bed"] or rows[i]["mask"]!=rows[i-1]["mask"]:cuts.add(i)
    jobs=list(zip(sorted(cuts),sorted(cuts)[1:]))
    curves=[]
    while jobs:
        i,j=jobs.pop();span=station[j]-station[i]
        if span>MAX_SPAN: mid=(station[j]+station[i])/2;k=bisect.bisect_left(station,mid,i+1,j)
        else:
            u,v,(err,k)=fit(i,j)
            if err<=TOL or j==i+1:
                curves.append((i,j,u,v,err));continue
        k=max(i+1,min(k,j-1));jobs.extend([(i,k),(k,j)])
    curves.sort()
    assert all(abs(xz[i]-xz[j])>.10 for i,j,_,_,_ in curves)
    src=asset.read_bytes()
    if re.search(rb'^    route: '+str(ROUTE).encode()+b'\s*$',src,re.M):
        raise SystemExit("Counter-loop already exists; no changes made.")
    nblock,rest=src.split(b'  edges:\n',1);eblock,start=rest.rsplit(b'  start: ',1)
    first=nblock.count(b'  - point: ');base=eblock.count(b'  - a: ')
    assert first>=4 and base>=3
    def vec(p,y):return "{x: %.6f, y: %.6f, z: %.6f}"%(p.real,y,p.imag)
    nn=[];ee=[];cross_count=0;bad=0;refs=set()
    for pos,(i,j,u,v,err) in enumerate(curves):
        nn+=["  - point: "+vec(xz[i],.1),"    second: 0"]
        # The field belongs to native Edge, not a second driving representation.
        bed=rows[i]["bed"]
        ee += ["  - a: "+str(first+pos),"    b: "+str(first+(pos+1)%len(curves)),"    route: "+str(ROUTE),"    authoredStage: 0"]
        crossings=[]
        for k,r in enumerate(section["crossings"]):
            if any(i<=s<j for s in r["segments"]):crossings.append(r);refs.add(k)
        ee.append("    crossings:"+("" if crossings else " []"))
        for r in crossings:
            cross_count+=1
            for key in ("point","normal"):
                ee.append(("    - " if key=="point" else "      ")+key+": {x: %.7f, y: %.7f}"%(r[key]["x"],r[key]["y"]))
            for key in ("halfWidth","sine","top"):
                ee.append("      %s: %.7f"%(key,r[key]))
        ee+=["    from: "+vec(u,0),"    to: "+vec(v,0),"    bed: "+str(bed),"    limit: 40","    width: 0.07","    groove: 0.035","    spacing: 0.65","    rust: 0.55","    surfaceTransition: 3",f"    counterStart: {station[i]:.5f}",f"    counterEnd: {station[j]:.5f}",f"    counterBed: {bed}"]
    assert len(refs)==len(section["crossings"])
    result=nblock+("\n".join(nn)+"\n").encode()+b'  edges:\n'+eblock+("\n".join(ee)+"\n").encode()+b'  start: '+start
    asset.write_bytes(result)
    print(f"Native counter-loop: {len(curves)} nodes/edges appended after {base} existing edges, closed length {station[-1]:.3f}m, max centre error {max(e[-1] for e in curves):.4f}m; {len(refs)} crossing profiles, {cross_count} memberships")
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("survey",type=Path);ap.add_argument("network",type=Path)
    opt=ap.parse_args();build(opt.survey,opt.network)
