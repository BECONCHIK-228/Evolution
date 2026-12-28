#!/usr/bin/env python3
"""Build a small, adaptive, watertight riverbed from the source OSM Tom River polygons.

Requires Python 3 (stdlib only), existing City.bytes and OSM-derived source rings.
Ground outside water stays exactly zero; neither road nor water XY is altered.
"""
import argparse
import bisect
import collections
import gzip
import json
import math
import struct
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
STEP = 2
BANK = 9.0
DEPTH = 5.5
CELL = 1024
WATER = -2.35

def bounds(edges):
    return min(e[0] for e in edges), min(e[1] for e in edges), max(e[2] for e in edges), max(e[3] for e in edges)

class River:
    def __init__(self, source):
        # Shared border between the two Tom multipolygons is an internal seam, not a bank.
        counts = collections.Counter()
        for polygon in source["polygons"]:
            for ring in polygon["rings"]:
                pts = [tuple(p) for p in ring]
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    if a != b:
                        counts[tuple(sorted((a, b)))] += 1
        self.edges = []
        self.spatial = collections.defaultdict(list)
        for (a, b), n in counts.items():
            if n % 2 == 0:
                continue
            e = min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), a, b
            self.edges.append(e)
            for x in range(math.floor((e[0] - BANK)/32), math.floor((e[2] + BANK)/32)+1):
                for z in range(math.floor((e[1] - BANK)/32), math.floor((e[3] + BANK)/32)+1):
                    self.spatial[x, z].append(e)
        self.bounds = bounds(self.edges)

    @lru_cache(maxsize=16384)
    def row(self, z):
        hits = []
        for *_, a, b in self.edges:
            if (a[1] > z) != (b[1] > z):
                hits.append(a[0] + (b[0]-a[0])*(z-a[1])/(b[1]-a[1]))
        return sorted(hits)

    def inside(self, x, z):
        return bool(bisect.bisect_right(self.row(z), x) % 2)

    @lru_cache(maxsize=300000)
    def height(self, x, z):
        if not self.inside(x, z):
            return 0
        best = BANK*BANK
        for *_, a, b in self.spatial.get((math.floor(x/32), math.floor(z/32)), ()):
            dx, dz = b[0]-a[0], b[1]-a[1]
            t = max(0, min(1, ((x-a[0])*dx + (z-a[1])*dz)/(dx*dx+dz*dz)))
            best = min(best, (x-a[0]-dx*t)**2 + (z-a[1]-dz*t)**2)
        q=math.sqrt(best)/BANK
        return -DEPTH*q*q*(3-2*q)

    def relevant(self, x, z, s, edges, pad=BANK):
        # A long diagonal source segment may have a very large bounding box. Intersect the actual
        # segment with a buffered square before recursively subdividing; never refine its empty box.
        xmin,xmax,zmin,zmax=x-pad,x+s+pad,z-pad,z+s+pad
        out=[]
        for e in edges:
            if e[0] > xmax or e[2] < xmin or e[1] > zmax or e[3] < zmin:
                continue
            a,b=e[4:]
            lo,hi=0.0,1.0
            for v,w,mn,mx in ((a[0],b[0],xmin,xmax),(a[1],b[1],zmin,zmax)):
                d=w-v
                if d == 0:
                    if v < mn or v > mx:
                        lo,hi=1,0
                        break
                else:
                    n,f=sorted(((mn-v)/d,(mx-v)/d))
                    lo=max(lo,n)
                    hi=min(hi,f)
                    if hi<lo:break
            if hi>=lo:
                out.append(e)
        return out

    def leaves(self, tx, tz):
        ox, oz = CELL*tx, CELL*tz
        leaf=[]
        def rec(x, z, s, candidates):
            relevant=self.relevant(x,z,s,candidates)
            # A wholly dry block needs no shoreline refinement even if water is nearby.
            # This is exact: without any boundary crossing the convex block, the center fixes its side.
            refine=bool(relevant and s > STEP and (self.inside(x+s*.5,z+s*.5) or self.relevant(x,z,s,relevant,pad=0)))
            if refine:
                m=s//2
                for a,b in ((0,0),(m,0),(0,m),(m,m)):
                    rec(x+a,z+b,m,relevant)
                return
            # A larger leaf is allowed only if its entire AABB is beyond the bank falloff.
            # Its height then is a mathematical constant and no T-junction can crack the mesh.
            hs=[round(self.height(x+a,z+b)*100) for a,b in ((0,0),(0,s),(s,s),(s,0))]
            leaf.append((x-ox,z-oz,s,*hs))
        edges=self.relevant(ox,oz,CELL,self.edges)
        if not edges and not self.inside(ox+512,oz+512):
            return []
        for x in range(ox,ox+CELL,256):
            for z in range(oz,oz+CELL,256):
                rec(x,z,256,edges)
        return leaf

def city_tiles(raw):
    magic,count=struct.unpack_from("<4sI", raw, 0)
    assert magic==b"KMC1","Wrong original city resource"
    for i in range(count):
        tx,tz,at,size=struct.unpack_from("<4i",raw,8+i*16)
        at+=1089*4
        n=struct.unpack_from("<I",raw,at)[0]
        at+=4
        triangles=[[(x+tx*CELL,z+tz*CELL) for x,y,z in struct.iter_unpack("<fff",raw[at+j*36:at+(j+1)*36])] for j in range(n)]
        yield tx,tz,triangles

def build(source,raw):
    river=River(source)
    tiles=[]
    dropped=0
    for tx,tz,tris in city_tiles(raw):
        x,z=tx*CELL,tz*CELL
        # The source defines the actual continuous river: classify original rendered water faces
        # by centroids. Source paths and original face order/geometry remain unchanged.
        if x>river.bounds[2]+BANK or x+CELL<river.bounds[0]-BANK or z>river.bounds[3]+BANK or z+CELL<river.bounds[1]-BANK:
            continue
        selected=bytearray((len(tris)+7)//8)
        wet=0
        for j,t in enumerate(tris):
            cx,cz=(sum(p[k] for p in t)/3 for k in (0,1))
            if river.inside(cx,cz):
                selected[j>>3] |= 1<<(j&7)
                wet+=1
        leaves=river.leaves(tx,tz)
        if not leaves:
            assert not wet,(tx,tz,wet)
            continue
        if not any(min(l[3:]) < 0 for l in leaves):
            assert not wet,(tx,tz,wet)
            continue
        if wet==0 and any(min(l[3:])<0 for l in leaves):
            # Cardinal tile boundaries and narrow shoreline fragments may have <0.1 m coverage;
            # never create a lowered terrain-only channel outside original rendered water.
            dropped+=1
            continue
        payload=bytearray(struct.pack("<iiII",tx,tz,len(tris),len(leaves)))+selected
        for l in leaves:payload.extend(struct.pack("<HHHhhhh",*l))
        tiles.append((bytes(payload),tx,tz,wet,len(leaves)))
    print("River terrain:",len(tiles),"tiles,",sum(t[3] for t in tiles),"original water faces;",
          sum(t[4] for t in tiles),"terrain quads; max",max(t[4] for t in tiles),"quads/tile; omitted near-empty",dropped)
    print("Native world extent",river.bounds,"surface",WATER,"bed",-DEPTH)
    return gzip.compress(b"TOM1"+struct.pack("<I",len(tiles))+b"".join(t[0] for t in tiles),compresslevel=9,mtime=0)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=HERE/"river_polygons.json")
    parser.add_argument("--city",type=Path,default=PROJECT/"Game/Assets/Resources/Kemerovo/City.bytes")
    parser.add_argument("--out",type=Path,default=PROJECT/"Game/Assets/Resources/Kemerovo/TomRiverTerrain.bytes")
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    data=build(json.loads(args.source.read_text()),args.city.read_bytes())
    if args.check:
        if gzip.decompress(data) != gzip.decompress(args.out.read_bytes()):raise SystemExit("River asset needs regeneration.")
    else:
        args.out.write_bytes(data)
    print("Packed compressed resource",len(data),"bytes")
if __name__=="__main__":
    main()
