#!/usr/bin/env python3
"""Compare exact native geometry, hit triangle identity, road IDs and selected corners."""
from pathlib import Path
import collections,json,math,struct,statistics,sys
def read(p):return json.loads(Path(p).read_text())
def traces(p):
    rows={}
    for line in Path(str(p)+".faces.txt").read_text().splitlines():
        bits=line.split("|");k=tuple(bits[:2]);assert k not in rows;rows[k]=bits[2:]
    return rows
def vec(word):
    return [struct.unpack(">f", bytes.fromhex(x))[0]for x in word.split(",")]
def err(a,b):
    if a==b:return 0
    return max(abs(x-y)for x,y in zip(vec(a),vec(b)))
a,b=map(Path,sys.argv[1:3]);A,B=map(read,(a,b))
for k in ['geometrySha','meshes','triangles','colliders','rays','raysHit','selected','roots','decodedBytes','fallbackChecks']:
    assert A[k]==B[k],(k,A[k],B[k])
x,y=traces(a),traces(b);assert x.keys()==y.keys()
diff=collections.Counter(); examples={};max_error=collections.defaultdict(float)
for k,p in x.items():
    q=y[k]
    if p==q:continue
    def mark(n):diff[n]+=1;examples.setdefault(n,{"key":k,"a":p,"b":q})
    if p==["MISS"] or q==["MISS"]:
        mark("miss");continue
    names=["hitTriangle","hitPoint","normal","roadID","corners"]
    for i,n in enumerate(names):
        if p[i]==q[i]:continue
        mark(n)
        if n in ("hitPoint","normal"):max_error[n]=max(max_error[n],err(p[i],q[i]))
        elif n=="corners" and p[i] and q[i]:
            pp,qq=p[i].split(";"),q[i].split(";")
            if len(pp)!=len(qq):mark("cornerCount")
            else:max_error[n]=max(max_error[n],*(err(u,v)for u,v in zip(pp,qq)))
fail=[k for k in ("miss","hitTriangle","roadID","cornerCount") if diff[k]]
# Every coordinate, normal and corner must match exactly, not merely nearby.
for k in ("hitPoint","normal","corners"):
    if diff[k]:fail.append(k)
if A["selectSha"]!=B["selectSha"]:fail.append("selectionSha")
r={"status":"FAIL" if fail else "PASS","exactGeometry":A["geometrySha"],"rays":len(x),
   "differences":dict(diff),"maxFloatError":dict(max_error),"failures":fail,"examples":examples,
   "AmedianMs":statistics.median(A["warmMs"]),"BmedianMs":statistics.median(B["warmMs"]),
   "cacheInvalidationChecks":B["cacheInvalidationChecks"]}
print(json.dumps(r,ensure_ascii=False,indent=2))
if len(sys.argv)>3:Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2))
sys.exit(bool(fail))
