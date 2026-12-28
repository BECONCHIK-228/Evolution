"""Measured courtyard circulation, using source KMC1 survey and user satellite.
This file changes no city source data. Coordinates Unity absolute X/Z metres."""
import json, math
from pathlib import Path
ROOT=Path(__file__).parent
survey=json.loads((ROOT/'survey.json').read_text())
placement=json.loads((ROOT/'playground_registration.json').read_text())
access=json.loads((ROOT/'model_access_points.json').read_text())
result=[]
routes=[]
def add(name,poly,y=.10,grade=None,material='Road'):
    if len(poly)<3:return
    q=dict(name=name,material=material,polygon=[[round(x,5),round(z,5)] for x,z in poly],elevation=y)
    if grade:q['grade']=grade
    result.append(q)
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def addv(a,b):return (a[0]+b[0],a[1]+b[1])
def mul(a,k):return (a[0]*k,a[1]*k)
def unit(v):
    l=math.hypot(*v);return mul(v,1/l)
def side(v):return (-v[1],v[0])
def disk(p,r,n=18):return [addv(p,(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n))) for i in range(n)]
def strip(name,points,width,rounds=True):
    # Proper capsule union: segment strips plus round junctions.
    pts=[tuple(p) for p in points]
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        if math.dist(a,b)<.01:continue
        n=mul(side(unit(sub(b,a))),width*.5)
        add(name+f'_seg{i}',[addv(a,n),addv(b,n),sub(b,n),sub(a,n)])
    if rounds:
        for i,p in enumerate(pts):add(name+f'_corner{i}',disk(p,width*.5,16))
    routes.append(dict(name=name,points=points,width=width))
def complete(key):
    parts=[q['pts'] for q in survey['roads'] if q['key']==key]
    chain=list(parts.pop(0))
    while parts:
        for k,r in enumerate(parts):
            if math.dist(chain[-1],r[0])<.1:chain.extend(r[1:])
            elif math.dist(chain[-1],r[-1])<.1:chain.extend(r[-2::-1])
            elif math.dist(chain[0],r[-1])<.1:chain=r[:-1]+chain
            elif math.dist(chain[0],r[0])<.1:chain=r[:0:-1]+chain
            else:continue
            parts.pop(k);break
        else:raise ValueError(f'OSM pieces disconnected {key}')
    return chain
def nearest(p,line):
    best=9999;near=None
    for a,b in zip(line,line[1:]):
        v=sub(b,a);L=v[0]*v[0]+v[1]*v[1]
        if L<.0001:continue
        t=max(0,min(1,sum(x*y for x,y in zip(sub(p,a),v))/L))
        q=addv(a,mul(v,t));d=math.dist(q,p)
        if d<best:near=q;best=d
    return near
west=complete(209033326592)
east=complete(194385471488)
# Yard has no center markings; 5.8m travel surface, wider by parked rows.
strip('Courtyard68_WestNorthSouth',west,6.35)
strip('Courtyard68_SouthEast',east,6.20)
for row,line in [(placement['spots'][0],west),(placement['spots'][1],east),(placement['spots'][2],east)]:
    # Tie the full outward/front edge of the stalls to the lane, rather
    # than a single narrow perpendicular connector with grass between.
    a,b=row['polygon'][2:4]
    n=unit(sub(b,a))
    steps=max(2,math.ceil(math.dist(a,b)/3.2))
    seq=[addv(a,mul(sub(b,a),i/steps)) for i in range(steps+1)]
    for i,(p,q) in enumerate(zip(seq,seq[1:])):
        # overlap 6cm to guarantee no seams; both are one fused surface later.
        c,d=nearest(p,line),nearest(q,line)
        if min(math.dist(c,p),math.dist(d,q))<.035:continue
        add(row['name']+'_Aisle'+str(i),[p,q,d,c])
# Actual two through-building entrances. Maintain the model's clear arch and
# its existing paving (y=.044); pavement joins by a physically graded apron.
def graded_connector(name,mouth,direction,width,target,path=None,beg_y=.044):
    n=unit(direction);s=side(n);a=tuple(mouth);b=addv(a,mul(n,2.0))
    add(name+'_Threshold',[addv(a,mul(s,width*.5)),sub(a,mul(s,width*.5)),
                           sub(b,mul(s,width*.5)),addv(b,mul(s,width*.5))],
        grade=dict(origin=list(a),direction=list(n),length=2.0,fromY=beg_y,toY=.10),y=.10)
    # Butt joint at the slope end, extra width/turn pad exists at junction.
    chain=[b]+(path or [])+[target]
    # separate strips are fused by CDT; remove any cap extending over slope.
    strip(name+'_Approach',chain,width,False)
    add(name+'_Junction',disk(target,width*.55,18))
    routes.append(dict(name=name+'_Socket',points=[a,b],width=width))
for i,arch in enumerate(access['68']['arches'],1):
    m=arch['courtyard_paving_end_center'];e=arch['street_paving_end_center'];n=unit(sub(m,e))
    q=addv(m,mul(n,10.0))
    t=nearest(q,west)
    graded_connector('Courtyard68_Arch'+str(i),m,n,6.10,t,[q])
# 68Б apron, measured from satellite and the exact physical FBX ramp lip.
g=(1111.9574881907033,1894.1464077526562)
n=(.9569530922874802,.29024262120065936);s=(-n[1],n[0])
lip=addv(g,mul(n,7.3));outer=addv(lip,mul(n,2.3));w=4.105
add('Garage68B_ExactThreshold',[addv(lip,mul(s,w)),sub(lip,mul(s,w)),sub(outer,mul(s,w)),addv(outer,mul(s,w))],
    grade=dict(origin=list(lip),direction=list(n),length=2.3,fromY=.025,toY=.10))
# Apron follows visible pavement under northern row, then curves south into
# the existing drive. The only overlap with the actual ramp is its end edge.
add('Garage68B_EntryApron',[addv(outer,mul(s,w)),(1122.26474,1899.56416),
    (1130.89384,1901.90001),(1133.52,1905.92),(1139.10,1905.55),
    (1141.44,1903.39),(1143.60,1898.52),(1142.88,1894.74),
    (1138.83544,1891.71643),(1130.62597,1889.18311),(1122.41650,1886.64978),
    (1121.30,1889.40),sub(outer,mul(s,w))])
routes.append(dict(name='Garage68B_RampConnection',points=[lip,outer,(1125.6,1896.8),(1128.8,1892.0),(1130.62597,1889.18311)],width=8.21))
(ROOT/'inner_roads.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
(ROOT/'inner_routes.json').write_text(json.dumps(routes,ensure_ascii=False,indent=2))
print('INNER_ROADS',len(result),'polygons',len(routes),'routes; gate lip',lip)
