"""Independent planar centerline curvature from the raw serialized Unity Bezier controls."""
import sys,json,math
from pathlib import Path
old,new,manifest=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
def xz(q):return (q['x'],q['z'])
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mult(a,s):return tuple(x*s for x in a)
def radius(e):
    p=xz(e['start']);q=xz(e['end']);c=add(p,xz(e['from']));d=add(q,xz(e['to']))
    a=sub(c,p);b=sub(d,c);c1=sub(q,d);r=1e9
    for i in range(1001):
        t=i/1000;u=1-t
        v=mult(add(add(mult(a,u*u),mult(b,2*u*t)),mult(c1,t*t)),3)
        w=mult(add(mult(sub(b,a),u),mult(sub(c1,b),t)),6)
        speed=math.hypot(*v)
        assert speed>1e-6,f"degenerate derivative on edge {e['index']}"
        cross=abs(v[0]*w[1]-v[1]*w[0])
        if cross>1e-12:r=min(r,speed**3/cross)
    return r
fields=['start','end','from','to']
actual=[a['index'] for a,b in zip(old['edges'],new['edges']) if any(math.dist(tuple(a[k].values()),tuple(b[k].values()))>1e-5 for k in fields)]
expected=set(x['edge'] for x in manifest['changedEdges'])
assert set(actual)==expected,(actual,sorted(expected))
rows=[]
for i in actual:
    a=old['edges'][i];b=new['edges'][i]
    o,n=radius(a),radius(b)
    rows.append(dict(edge=i,oldRadius=o,newRadius=n))
for i in [2276,2279,2280,1820]:
    row=next(x for x in rows if x['edge']==i)
    assert row['newRadius']>row['oldRadius'],row
print(json.dumps(dict(checked=len(rows),minOld=min(x['oldRadius'] for x in rows),minNew=min(x['newRadius'] for x in rows),tightOld=sum(x['oldRadius']<12 for x in rows),tightNew=sum(x['newRadius']<12 for x in rows),extra=[x for x in rows if x['edge'] in [2276,2279,2280,1820]],rows=rows),indent=2))
assert min(x['newRadius'] for x in rows if x['edge'] not in [1820,2276,2279,2280])>12.0
assert sum(x['newRadius']<12 for x in rows)<sum(x['oldRadius']<12 for x in rows)
print('ROUTE10_RAW_CUBICS_PASS')
