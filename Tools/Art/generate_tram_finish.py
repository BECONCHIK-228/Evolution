"""Generate original tileable tram finishes. Python 3 + NumPy; no downloads.
Usage: python generate_tram_finish.py <output folder>. All detail is physical, not a photograph upscale.
"""
from pathlib import Path
import struct
import sys
import zlib
import numpy as np


def write_png(path, rgb):
    h, w, channels = rgb.shape
    assert channels in (3,4) and rgb.dtype == np.uint8
    def chunk(tag, data):
        return struct.pack('>I',len(data)) + tag + data + struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    # Sub filter decorrelates neighboring pixels and is reversed losslessly by PNG readers.
    delta = rgb.copy()
    delta[:,1:,:] -= rgb[:,:-1,:]
    rows = b''.join(b'\x01' + row.tobytes() for row in delta)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2 if channels==3 else 6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,7))+chunk(b'IEND',b''))


def noise(x, y, nx, ny, rng):
    n = rng.uniform(-1,1,(ny,nx)).astype('f')
    px, py = x*nx + rng.uniform(.14,.86), y*ny + rng.uniform(.14,.86)
    i,j = np.floor(px).astype('i'), np.floor(py).astype('i')
    f,g=px-i,py-j
    f=(f*f*(3-2*f)).astype('f'); g=(g*g*(3-2*g)).astype('f')
    return ((n[j%ny,i%nx]*(1-f)+n[j%ny,(i+1)%nx]*f)*(1-g)
        +(n[(j+1)%ny,i%nx]*(1-f)+n[(j+1)%ny,(i+1)%nx]*f)*g)


def make_bed():
    rng=np.random.default_rng(744810)
    N=2048
    y,x=(np.arange(N,dtype='f')[:,None]+.5)/N,(np.arange(N,dtype='f')[None,:]+.5)/N
    def layer(n): return noise(x,y,n,n,rng)
    grit=layer(800)
    pores=np.maximum(0,np.abs(layer(370))-.52)*1.8
    chips=np.maximum(0,layer(640)-.47)*2.1
    # Red: warm concrete's cement paste, siliceous flecks and irregular casting pores. No drawn slab seams.
    paste=.50+.11*layer(4)+.065*layer(24)+.045*layer(83)+.077*grit-.26*pores+.24*chips
    # Green/blue: separate albedo and relief of crushed stone in tamped fines. Warp is periodic.
    X=(x+.0015*layer(83))*67; Y=(y+.0015*layer(91))*67
    i=np.floor(X).astype('i'); j=np.floor(Y).astype('i')
    grids=rng.random((8,67,67),dtype='f')
    best=np.full((N,N),3,dtype='f'); hchip=np.zeros_like(best); col=np.zeros_like(best)
    sx=X-i; sy=Y-j
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            q=grids[:,(j+dy)%67,(i+dx)%67]
            u=sx-dx-.12-.76*q[0]; v=sy-dy-.12-.76*q[1]
            ang=q[2]*np.pi
            a=(u*np.cos(ang)+v*np.sin(ang))/(.18+.53*q[3])
            b=(-u*np.sin(ang)+v*np.cos(ang))/(.17+.47*q[4])
            dist=np.maximum(np.maximum(np.abs(a),np.abs(b)*.91),.69*np.abs(a+b*.89))
            take=dist<best
            # Angular, randomly tilted faces fade into dark fine material, not continuous Voronoi grout.
            height=(np.clip((1.17-dist)*4,0,1)*(.51+.30*q[5]+.15*a-.12*b))
            hchip=np.where(take,height,hchip).astype('f')
            col=np.where(take,.22+.44*q[6]+.10*q[7],col).astype('f')
            best=np.minimum(best,dist).astype('f')
    fines=.32+.080*layer(190)+.060*grit
    stone=np.clip((1.19-best)*5,0,1)
    gravel=fines*(1-stone)+(col+.145*hchip+.055*grit)*stone+.06*layer(13)
    height=.20+.68*hchip+.057*grit+.035*layer(120)
    return (np.clip(np.stack([paste,gravel,height],-1),0,1)*255+.5).astype('B')


def make_wood():
    rng=np.random.default_rng(23004)
    w,h=1024,256
    x=(np.arange(w,dtype='f')[None,:]+.5)/w; y=(np.arange(h,dtype='f')[:,None]+.5)/h
    bend=noise(x,y,5,4,rng)*.010+noise(x,y,12,3,rng)*.003
    run=y+bend
    fibers=noise(x,run,10,120,rng)
    growth=np.abs(np.sin((run*28+noise(x,run,4,9,rng)*.24)*np.pi))
    splits=np.maximum(0,noise(x,run,8,80,rng)-.56)*2.1
    v=.89+.08*noise(x,y,4,8,rng)+.12*fibers-.17*(1-growth)**7-.24*splits+.05*noise(x,run,500,130,rng)
    # Neutral variation modulates existing authored sleeper paint; don't bake lighting.
    return (255*np.clip(np.stack([v*1.013,v,v*.98],-1),0,1)+.5).astype('B')


def make_grass():
    # Short mown turf, irregular blade bundles and a little dry brown thatch.
    # This is ground colour/height shading only, no expensive per-grass-blade geometry.
    rng=np.random.default_rng(692726); N=2048
    y,x=(np.arange(N,dtype='f')[:,None]+.5)/N,(np.arange(N,dtype='f')[None,:]+.5)/N
    def layer(q): return noise(x,y,q,q,rng)
    low=layer(7); medium=layer(49); blades=noise(x,y,530,350,rng)
    diagonals=noise((x+y)%1,(x-y)%1,320,510,rng)
    bright=np.maximum(0,(blades*.58+diagonals*.42)-.2)
    dark=np.maximum(0,-blades-.32)
    dry=np.maximum(0,medium+.4*low-.33)
    v=np.clip(.76+.085*low+.10*medium+.15*bright-.14*dark+.07*layer(880),.36,1)
    # Neutral to cream/green modifiers, authored ground colour remains the palette tint.
    return (np.clip(np.stack([v*(.97+.19*dry),v*1.03,v*(.94+.10*dry)],-1),0,1)*255+.5).astype('B')


def make_metal(polished):
    # U along rail cross-section, V along running direction; alpha = surface smoothness.
    rng=np.random.default_rng(5150 if polished else 5151)
    w,h=512,2048
    x=(np.arange(w,dtype='f')[None,:]+.5)/w; y=(np.arange(h,dtype='f')[:,None]+.5)/h
    def layer(nx,ny): return noise(x,y,nx,ny,rng)
    if polished:
        # Longitudinal wheel polishing marks, steel burnish, tiny scratches and oxide haze.
        scratches=layer(211,8)
        grooves=np.maximum(0,-scratches-.42)
        broad=layer(15,9)
        v=np.clip(.93+.035*broad+.055*scratches-.14*grooves+.024*layer(210,850),.65,1)
        alpha=np.clip(.92+.045*broad-.23*grooves+.026*layer(38,370),.55,.99)
        rgb=(v*.99,v,v*1.003)
    else:
        # Fine flaky oxide and stained old steel, with irregular pits; preserve editor rust tint.
        oxide=layer(39,77); grain=layer(240,430)
        pits=np.maximum(0,-grain-.40)*1.5
        v=np.clip(.79+.16*oxide+.090*layer(85,160)+.10*grain-.24*pits,.34,1)
        alpha=np.clip(.55-.16*oxide-.26*pits+.065*grain,.16,.78)
        rgb=(v*(1.015+.05*oxide),v*.995,v*(.98-.04*oxide))
    return (np.clip(np.stack([*rgb,alpha],-1),0,1)*255+.5).astype('B')


if __name__=='__main__':
    target=Path(sys.argv[1]); target.mkdir(parents=True,exist_ok=True)
    write_png(target/'BedMineral2k.png',make_bed())
    write_png(target/'SleeperGrain.png',make_wood())
    write_png(target/'GrassTurf2k.png',make_grass())

    write_png(target/'RailPolished2k.png',make_metal(True))
    write_png(target/'RailWeathered2k.png',make_metal(False))
