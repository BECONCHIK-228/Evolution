#!/usr/bin/env python3
"""Read-only static check against the actual KMC1 binary and selected source axes."""
import hashlib
import math
import re
import struct
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[2]
src = (root / "Game/Assets/Scripts/CityLogovoeRoad.cs").read_text()
way_map_text = src.split("LogovoeLanes = new()",1)[1].split(";",1)[0]
ways = dict((int(w),int(l)) for w,l in re.findall(r"\{(\d+),(\d+)\}",way_map_text))
assert len(ways)==22
file = root / "Game/Assets/Resources/Kemerovo/City.bytes"
raw=file.read_bytes()
assert raw[:4]==b"KMC1"
count,=struct.unpack_from("<I",raw,4)
seen = defaultdict(list)
cells=set()
road_records=0
end=8+count*16
for i in range(count):
    x,z,off,size=struct.unpack_from("<iiii",raw,8+i*16)
    assert off==end and size>0 and off+size<=len(raw)
    end=off+size; assert (x,z) not in cells; cells.add((x,z))
    p=off+1089*4
    water,=struct.unpack_from("<I",raw,p); p+=4+36*water
    n,=struct.unpack_from("<I",raw,p); p+=4; road_records+=n
    for _ in range(n):
        id_,width,kind,num=struct.unpack_from("<qfBH",raw,p); p+=15
        pts=[(x*1024+a,z*1024+c) for a,b,c in struct.iter_unpack("<fff",raw[p:p+num*12])]
        p+=num*12
        if id_//1024 not in ways: continue
        if id_//1024 in (252258539,1331173811):
            if (x,z)!=(0,1): continue
            # The existing detail layer owns stations >= 0. Check only the
            # original axis section south of the join, interpolating the cutoff.
            s=lambda q:(q[0]-675.1151)*.452590+(q[1]-1394.116)*.891719
            cut=[]
            for a,b in zip(pts,pts[1:]):
                sa,sb=s(a),s(b)
                if sa>0 and sb>0:continue
                if sa*sb<0:
                    t=-sa/(sb-sa)
                    q=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
                    if sa>0:a=q
                    else:b=q
                if not cut or math.dist(cut[-1],a)>.001:cut.append(a)
                cut.append(b)
            pts=cut
        if len(pts)<2:continue
        assert kind==2 and width>0
        assert all(math.isfinite(a) and math.isfinite(b) for a,b in pts)
        length=sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))
        assert length>.001
        assert width/ways[id_//1024]>=3.0
        seen[id_//1024].append(((x,z),pts,length))
assert end==len(raw)
assert set(seen)==set(ways), set(ways)-set(seen)
seams=0
# Original way split at cell boundaries; points from same source have to meet.
for w,pieces in seen.items():
    if len(pieces)<2: continue
    for cell,pts,length in pieces:
        for p in (pts[0],pts[-1]):
            if abs(p[0]/1024-round(p[0]/1024))<1e-4 or abs(p[1]/1024-round(p[1]/1024))<1e-4:
                assert any(c!=cell and min(math.dist(p,q[0]),math.dist(p,q[-1]))<.15 for c,q,_ in pieces), (w,cell,p)
                seams+=1
# Six game validation cells retained, and both source bridge records exist.
for x,z in [(1576,1937),(658,1365),(-1797,-1825),(1580,-2649),(-1205,3753),(1351,3852)]:
    assert (math.floor(x/1024),math.floor(z/1024)) in cells
assert {76922941,85041829}<=set(seen) # two carriageways of Kuznetsky bridge
length=sum(l for ps in seen.values() for _,_,l in ps)
print("LOGOVOE_STATIC_PASS",count,"KMC1 tiles;",road_records,"road records;",
      len(seen),"OSM ways;",sum(len(ps) for ps in seen.values()),"tile segments;",
      round(length),"m summed carriageways;",seams,"stitched cell endpoints; 6/6 start tiles.")
print("City.bytes SHA256", hashlib.sha256(raw).hexdigest())
print("Unity runtime, physical collision, panorama fidelity and Windows not tested by this script.")
