"""Portable geometric proof of continuous exact road surfaces and route sockets."""
from pathlib import Path
import math,json,collections
P=Path(__file__).parent
B=json.loads((P.parents[2]/'Game/Assets/City/Yard68/Yard68Geometry.json').read_text())
T=[];edge_to=[]
for group in B['groups']:
    for mesh in group['meshes']:
        if mesh['material']!='Road':continue
        vs=mesh['vertices'];pts=[(vs[i]+group['x'],vs[i+1],vs[i+2]+group['z']) for i in range(0,len(vs),3)]
        for i in range(0,len(mesh['triangles']),3):
            tri=[pts[j] for j in mesh['triangles'][i:i+3]]
            a,b,c=tri;cross=(b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2])
            if min(p[1] for p in tri)<.015 or cross<1e-6:continue
            T.append(tri)
def key(p):return tuple(round(p[i]*200) for i in [0,2])
parents=list(range(len(T)))
def find(i):
    while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
    return i
def union(a,b):
    a,b=find(a),find(b)
    if a!=b:parents[a]=b
edges=collections.defaultdict(list)
for i,t in enumerate(T):
    for a,b in zip(t,t[1:]+t[:1]):
        k=tuple(sorted((key(a),key(b))))
        for j in edges[k]:union(i,j)
        edges[k].append(i)
def contains(t,p):
    x,z=p
    vals=[(b[0]-a[0])*(z-a[2])-(b[2]-a[2])*(x-a[0]) for a,b in zip(t,t[1:]+t[:1])]
    return min(vals)>=-.0005 or max(vals)<=.0005
nodes={
 "north_feed":[1118.32260,2031.80151],
 "west_ring":[1102.90061,1996.21552],
 "east_ring":[1130.09099,1987.58270],
 "south_ring":[1112.25132,1944.37872],
 "south_exit":[1081.36915,1873.98315],
 "garage_apron":[1124.0,1896.4],
 "external_south_road":[1122.41650,1886.64978],
 "arch1_inner":[1101.3,2027.9],
 "arch2_inner":[1066.1,1946.56],
 "arch1_outer":[1079.56,2036.68],
 "arch2_outer":[1046.18,1954.60],
}
roots={}
for name,p in nodes.items():
    hits=[i for i,t in enumerate(T) if contains(t,p)]
    if not hits:raise SystemExit("ROAD SOCKET MISSING: "+str((name,p)))
    roots[name]=find(hits[0])
print('Road triangles:',len(T),'network socket components:',roots)
if len(set(roots.values()))!=1:
    raise SystemExit('Disconnected drive network: '+str(roots))
print('YARD68_ROAD_NETWORK_PASS all',len(nodes),'critical circulation sockets connected in same planar asphalt component')
