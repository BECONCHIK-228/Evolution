#!/usr/bin/env python3
"""Check all 2 m adaptive tile boundaries and native face counts independently."""
import argparse,gzip,struct
from collections import Counter
from pathlib import Path
from generate import city_tiles, CELL, STEP
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
def run(asset,city):
    raw=gzip.decompress(asset.read_bytes())
    magic,n=struct.unpack_from('<4sI',raw)
    assert magic==b'TOM1' and 0<n<10000
    known={(x,z):len(t) for x,z,t in city_tiles(city.read_bytes())}
    edges={}
    changed=0
    vertices=0
    total=0
    maxquads=0
    at=8
    for _ in range(n):
        tx,tz,nwater,leaves=struct.unpack_from('<iiII',raw,at)
        at+=16
        assert known[(tx,tz)]==nwater
        mask=raw[at:at+(nwater+7)//8]
        assert sum(b.bit_count() for b in mask)>0
        changed+=sum(b.bit_count() for b in mask)
        at+=(nwater+7)//8
        edge=[{} for _ in range(4)]  # left,right,bottom,top
        coords={}
        coverage=bytearray((CELL//STEP)**2)
        def record(p,h):
            assert coords.setdefault(p,h)==h
        def segment(i,k,s,a,b):
            # exact linear interpolation along all tile-edge samples
            for k0 in range(k,k+s+1,STEP):
                y=a+(b-a)*(k0-k)/s
                assert abs(edge[i].setdefault(k0,y)-y)<1e-8
        for i in range(leaves):
            x,z,s,h0,h1,h2,h3=struct.unpack_from('<HHHhhhh',raw,at)
            at+=14
            assert -550<=min(h0,h1,h2,h3)<=max(h0,h1,h2,h3)<=0
            assert s>=STEP and s&(s-1)==0 and x%s==0 and z%s==0 and x+s<=CELL and z+s<=CELL
            if s>STEP:assert h0==h1==h2==h3,'variable heights in coarse leaf'
            for p,h in zip(((x,z),(x,z+s),(x+s,z+s),(x+s,z)),(h0,h1,h2,h3)):record(p,h)
            nsteps=s//STEP
            for j in range(z//STEP,(z+s)//STEP):
                off=j*(CELL//STEP)+x//STEP
                assert not any(coverage[off:off+nsteps]),'overlapping quads'
                coverage[off:off+nsteps]=b'\1'*nsteps
            if x==0:segment(0,z,s,h0,h1)
            if x+s==CELL:segment(1,z,s,h3,h2)
            if z==0:segment(2,x,s,h0,h3)
            if z+s==CELL:segment(3,x,s,h1,h2)
        assert all(coverage),'terrain hole'
        assert all(len(e)==CELL//STEP+1 for e in edge)
        vertices+=len(coords);total+=leaves
        maxquads=max(maxquads,leaves)
        edges[(tx,tz)]=[list(e[i] for i in range(0,CELL+1,STEP)) for e in edge]
    assert at==len(raw)
    checks=0
    for key,es in edges.items():
        tx,tz=key
        for dx,dz,j,k in ((-1,0,0,1),(1,0,1,0),(0,-1,2,3),(0,1,3,2)):
            neighbor=(tx+dx,tz+dz)
            if neighbor in edges:
                assert es[j]==edges[neighbor][k],('river seam mismatch',key,neighbor)
                checks+=len(es[j])
            elif neighbor in known:
                assert all(y==0 for y in es[j]),('river seam meets unaffected tile',key,neighbor)
                checks+=len(es[j])
    print(f'PASS {n} cells, {total*2} triangles, {vertices} unique vertices across all cells, max {maxquads*2} triangles per tile, {checks} exact seam samples, {changed} lowered native water faces, {len(raw)} bytes uncompressed.')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--asset',type=Path,default=PROJECT/'Game/Assets/Resources/Kemerovo/TomRiverTerrain.bytes')
    p.add_argument('--city',type=Path,default=PROJECT/'Game/Assets/Resources/Kemerovo/City.bytes')
    a=p.parse_args()
    run(a.asset,a.city)
if __name__=='__main__':main()
