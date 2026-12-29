"""Exact bounded cross-section fit for Artem's Raduga RDS1. Coordinates: X right, t south (metres).

The inner shoulder moves; the outer edge, sidewalks, lane count, city props,
authored topology, material assignments, gauge and all stage2 sockets do not.
Used by Blender and the deterministic, version-guarded packed-asset update.
"""
from pathlib import Path
import hashlib
import struct

L = 243.2196058257023
LEGACY_HALF_MEDIAN = 5.2348056 / 2
HALF_AVENUE = 23.234806 / 2
ORIGINAL_HASH = '1e5f4efef1fda8d288eea4e29f1b178cee93807645624568294fb522ac9a0ad9'
TARGET = {
    'road_east_Road','road_west_Road','paint_lanes_Paint','paint_edges_Paint',
    'median_foundation_Grass','median_slabs_Bed','median_slabs_Pavers',
    'rail_grooves_Groove','four_continuous_rails_Rail',
    'contact_spans_Dark','contact_wires_Dark',
}

def smooth(t, span, quintic):
    q = max(0., min(1., (t-L+span)/span))
    return q*q*q*(10.+q*(-15.+6.*q)) if quintic else q*q*(3.-2.*q)

def blend(a,b,h):
    return a+(b-a)*h

def rail_x(e,t):
    # Derivative and curvature vanish before the real junction, no S-jog.
    end = 1.7755898 if e > 0 else -1.0408888
    return blend(e*1.725,end,smooth(t,24.,True))

def dimensions(e,t):
    end_shift = .47655 if e>0 else -.38038
    original = smooth(t,13.,False)*end_shift
    old_inner = e*LEGACY_HALF_MEDIAN + original
    new_inner = blend(e*3.35, e*LEGACY_HALF_MEDIAN+end_shift, smooth(t,24.,True))
    return old_inner,new_inner,e*HALF_AVENUE+original

def refit_x(name,x,t):
    """No y/z changes, no warp for buildings, signs, sidewalks or mast anchors."""
    if name not in TARGET:return x
    e = 1 if x >= 0. else -1
    if name.startswith(('four_continuous_rails','rail_grooves')):
        old_x = e*1.24 + (.5355898 if e>0 else .1991112)*smooth(t,13.,False)
        # Gauge is measured between inside rail faces. Match the native 1.524 m
        # inner-edge gauge and its 0.070m steel; blend to stage2's actual steel
        # (+/-0.762m centres, 0.066m full head) at the surveyed southern socket.
        rail_sign = 1 if x >= old_x else -1
        h = smooth(t,24.,True)
        d = x - old_x - rail_sign*.76
        half_width = blend(.035,.033,h)
        if name.startswith('four_continuous_rails'):
            d *= half_width/.0325
        return rail_x(e,t)+rail_sign*blend(.797,.762,h)+d
    if name.startswith('contact_'):
        # Longitudinal wires and droppers only. Cross-spans have their two ends at masts.
        return x + (rail_x(e,t)-e*1.24) if abs(abs(x)-1.24)<.07 else x
    old,new,outer = dimensions(e,t)
    if name.startswith('road_'):
        return x + (new-old)*(outer-x)/(outer-old)
    if name.startswith('paint_lanes'):
        # Preserve physical stripe thickness while recentering each lane divider.
        return x + .5*(new-old)
    if name.startswith('paint_edges'):
        return x + (new-old) if abs(x-old)<1. else x
    # Preserve the pattern and continuous shared edges of the individual median slabs.
    old_l,new_l,_=dimensions(-1,t)
    old_r,new_r,_=dimensions(1,t)
    return blend(new_l,new_r,(x-old_l)/(old_r-old_l))

def update_packed(src,dst):
    if Path(src).resolve()==Path(dst).resolve():
        raise ValueError('Use distinct input/output paths and retain the original')
    buf=bytearray(Path(src).read_bytes())
    if hashlib.sha256(buf).hexdigest()!=ORIGINAL_HASH:
        raise ValueError('Unexpected input: rebuild from Blender source or use the original RDS4')
    magic,version,n=struct.unpack_from('<4sII',buf)
    if magic!=b'RDS4' or version!=1: raise ValueError('Expected RDS4')
    groups={}; pos=12
    for _ in range(n):
        names=[]
        for _ in range(3):
            size=struct.unpack_from('<H',buf,pos)[0];pos+=2
            names.append(buf[pos:pos+size].decode()); pos+=size
        _,_,nv,ni=struct.unpack_from('<BBii',buf,pos);pos+=10
        name=names[0]
        if name in TARGET:
            count=0
            for j in range(nv):
                off=pos+20*j; x,y,z=struct.unpack_from('<3f',buf,off)
                new=refit_x(name,x,-z)
                if new!=x:
                    struct.pack_into('<f',buf,off,new);count+=1
            groups[name]=count
        pos+=20*nv+4*ni
    if pos!=len(buf) or set(groups)!=TARGET:raise ValueError('Mesh extent or scoped groups mismatch')
    Path(dst).write_bytes(buf)
    return groups

if __name__=='__main__':
    import sys
    if len(sys.argv)!=3:raise SystemExit('usage: raduga_reservation.py baseline.bytes destination.bytes')
    print(update_packed(*sys.argv[1:]))
