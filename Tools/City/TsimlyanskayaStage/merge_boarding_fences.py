#!/usr/bin/env python3
"""Merge only Tsimlyanskaya's four generated boarding-edge mesh blocks into its verified RDS4 predecessor.

After prepare_junction_geometry.py and Blender export, run:
  python3 merge_boarding_fences.py PREDECESSOR.bytes GENERATED.bytes OUTPUT.bytes
For Blender 5 the Eevee engine ID in the preview is BLENDER_EEVEE, not BLENDER_EEVEE_NEXT.
Original road/crossing/stop signs/bus pavilion and 62 unedited blocks are carried byte-for-byte, independent of exporter version.
"""
import argparse, hashlib, struct
from pathlib import Path
BASE='ade4cc04e654e31bc5050938138ed1d5ebe9edeb9a3be6117870580efaa9636d'
FINAL='79823a1aaba507f5e7d20eedf39ca10902851f9fa11007b61166a3b5189b34b5'
GROUPS=frozenset(('tram_platform_barrier_White','tram_platform_barrier_Dark','tram_platform_barrier_Steel','boarding_edge_CurbRose'))
def sha(blob):
    return hashlib.sha256(blob).hexdigest()
def unpack(blob):
    magic,version,count=struct.unpack_from('<4sII',blob)
    if (magic,version,count)!=(b'RDS4',1,66): raise ValueError('Unexpected Tsimlyanskaya RDS4 header')
    offset=12; result={}
    for _ in range(count):
        start=offset; labels=[]
        for _ in range(3):
            size=struct.unpack_from('<H',blob,offset)[0];offset+=2
            labels.append(blob[offset:offset+size].decode());offset+=size
        _,_,nv,ni=struct.unpack_from('<BBII',blob,offset); offset+=10+nv*20+ni*4
        if not nv or not ni or ni%3 or labels[0] in result or offset>len(blob): raise ValueError('Malformed RDS4 block')
        result[labels[0]]=blob[start:offset]
    if offset!=len(blob):raise ValueError('Unexpected trailing bytes')
    return result
def merge(base,generated):
    if sha(base) not in (BASE,FINAL):raise ValueError('Resource differs from verified predecessors')
    a=unpack(base);b=unpack(generated)
    if a.keys()!=b.keys() or not GROUPS.issubset(a):raise ValueError('Unexpected mesh set')
    out=base[:12]+b''.join(b[k] if k in GROUPS else v for k,v in a.items())
    if sha(out)!=FINAL:raise ValueError('Unexpected output; review geometry and update downstream digests only after validation')
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('generated',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    if a.output.resolve() in (a.base.resolve(),a.generated.resolve()):p.error('Write a separate output before installing')
    out=merge(a.base.read_bytes(),a.generated.read_bytes());a.output.write_bytes(out);print(sha(out),'62/66 blocks preserved, 4 validated')
