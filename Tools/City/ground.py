"""Generate local height residuals and continuous material weights from OSM."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import shapely as sh

DIV=6

def detail(features,grid,extent,step,res):
    west,south,east,north=extent
    size=2048
    scale=size/(east-west)
    layers={k:Image.new('L',(size,size)) for k in ('water','park','dirt')}
    pens={k:ImageDraw.Draw(im) for k,im in layers.items()}
    def pixels(coords):
        return [((x-west)*scale,(z-south)*scale) for x,z in coords]
    def draw(g,k,width):
        if g.geom_type=='Polygon':
            pens[k].polygon(pixels(g.exterior.coords),255)
            for hole in g.interiors:pens[k].polygon(pixels(hole.coords),0)
        elif g.geom_type=='LineString':
            pens[k].line(pixels(g.coords),255,width)
        elif hasattr(g,'geoms'):
            for sub in g.geoms:draw(sub,k,width)
    for f in features:
        k=f['kind']
        if k in ('water','park'):draw(f['geom'],k,6)
        if f['tags'].get('highway') in ('path','track'):
            draw(f['geom'],'dirt',2)
    # A raster of numeric weights, south row first for Unity's texture UVs.
    shore=layers['water'].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.4))
    woods=layers['park'].filter(ImageFilter.GaussianBlur(2))
    dz,dx=np.gradient(grid,step)
    slope=np.hypot(dx,dz)
    steep=Image.fromarray(np.uint8(np.clip(slope*680,0,255))).resize((size,size),Image.Resampling.BILINEAR)
    dirt=layers['dirt'].filter(ImageFilter.GaussianBlur(1))
    (res/'GroundWeights.bytes').write_bytes(Image.merge('RGBA',(shore,woods,steep,dirt)).tobytes())

    # Subdivide selected undeveloped squares. Zero boundary offsets preserve the
    # original coarse edges. Every interior vertex has its own metre offset.
    nx,nz=grid.shape[1]-1,grid.shape[0]-1
    cells=sh.box(*[a.ravel() for a in np.broadcast_arrays(
        west+np.arange(nx)*step,south+np.arange(nz)[:,None]*step,
        west+(np.arange(nx)+1)*step,south+(np.arange(nz)[:,None]+1)*step)])
    obstacles=sh.STRtree([f['geom'] for f in features if f['kind']!='park'])
    free=np.ones(nx*nz,bool)
    free[obstacles.query(cells,predicate='dwithin',distance=14)[0]]=False
    rng=np.random.default_rng(3625)
    def noise(n):
        return np.asarray(Image.fromarray(rng.random((n,n),dtype=np.float32)).resize(
            (nx,nz),Image.Resampling.BICUBIC))
    score=noise(52)+.25*noise(112)+np.minimum(slope[:-1,:-1],.3)*1.25
    score.ravel()[~free]=-1
    selected=np.sort(np.argsort(score.ravel())[-2450:])
    assert free[selected].all()
    ids=np.full(nx*nz,-1,dtype=int)
    ids[selected]=np.arange(len(selected))
    patch=rng.normal(size=(len(selected),DIV+1,DIV+1))
    smooth=sum(np.roll(patch,i,axis) for i in (-1,1) for axis in (1,2))
    offsets=(patch*.35+smooth*.32)[:,1:-1,1:-1]
    strength=np.clip(.55+2*slope[:-1,:-1].ravel()[selected],.55,1.1)
    offsets=np.clip(offsets*strength[:,None,None],-1.6,1.6)
    return ids,np.round(offsets,3)
