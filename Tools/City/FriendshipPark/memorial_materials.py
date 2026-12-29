"""Generate original, deterministic seamless 256px albedo tiles for the Friendship Park memorial in Kemerovo.
Uses no photographs and has no external dependencies. Regeneration is optional; the game ships baked PNGs.
Example: python3 memorial_materials.py --out Game/Assets/Resources/Kemerovo
Only the two named PNGs are written. Existing Unity importer .meta files are deliberately left untouched.
"""
import argparse,hashlib,random,statistics,struct,zlib
from math import floor
from pathlib import Path
N=256
grids={}
for i,n in enumerate([4,8,16,32,64,96,128,256]):
    rnd=random.Random(92187+i*7919)
    grids[n]=[rnd.uniform(-1,1) for _ in range(n*n)]
def field(x,y,n):
    X=x*n/N;Y=y*n/N;i=floor(X);j=floor(Y);s=X-i;t=Y-j
    s=s*s*(3-2*s);t=t*t*(3-2*t);g=grids[n]
    a=g[(j%n)*n+i%n]*(1-s)+g[(j%n)*n+(i+1)%n]*s
    b=g[((j+1)%n)*n+i%n]*(1-s)+g[((j+1)%n)*n+(i+1)%n]*s
    return a*(1-t)+b*t
def pixel(x,y,stone):
    broad=field(x,y,4); medium=field(x,y,16); fine=field(x,y,64); grain=field(x,y,128); dust=field(x,y,256)
    if stone:
        # Weathered fine-grained red-brown granite with dark mica and sparse paler feldspar.
        dx=x+2.6*field(x,y,8);dy=y+2.2*field(x+51,y-33,8)
        m=field(dx,dy,96)
        quartz=max(0,(m-.25)/.75)**1.4
        mica=max(0,(-m-.22)/.78)**1.1
        feld=max(0,(grain-.46)/.54)
        d=5*broad+5*medium+6*fine+6*grain+3*dust+31*quartz-23*mica
        return (70+d+12*feld+1.6*medium,54+d+5*feld,47+d+4*feld)
    # Subtle broken brown/olive cast surface, not bright green verdigris or fake painted shadows.
    oxide=max(0,(.58*field(x,y,8)+.42*medium-.05))
    d=3.0*broad+4.0*medium+3.1*fine+4.9*grain+2.8*dust
    return (79+d-4.1*oxide,71+d+6.6*oxide,61+d+3.9*oxide)
def make_tile(name,stone):
    raw=bytearray();pixelvals=[]
    for y in range(N):
        raw.append(0)
        for x in range(N):
            p=[max(0,min(255,round(v))) for v in pixel(x,y,stone)];raw.extend(p);pixelvals.append(p)
    def ch(key,b):return struct.pack('!I',len(b))+key+b+struct.pack('!I',zlib.crc32(key+b)&0xffffffff)
    data=b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('!2I5B',N,N,8,2,0,0,0))+ch(b'sRGB',b'\x00')+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b'')
    p=BASE/(name+'.png');p.write_bytes(data)
    for k in range(0,N,17):
        assert all(abs(a-b)<1e-8 for a,b in zip(pixel(0,k,stone),pixel(N,k,stone)))
        assert all(abs(a-b)<1e-8 for a,b in zip(pixel(k,0,stone),pixel(k,N,stone)))
    print(name,len(data),'bytes, sRGB μ',*[round(statistics.mean(c),1) for c in zip(*pixelvals)],'SHA',hashlib.sha256(data).hexdigest())
    return p

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path,help="Directory to receive only two PNG tiles")
    args=parser.parse_args()
    BASE=args.out; BASE.mkdir(parents=True,exist_ok=True)
    make_tile("FriendshipMemorialGranite",True)
    make_tile("FriendshipMemorialBronze",False)
