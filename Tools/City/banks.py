"""Walkable Tom banks inside the water polygon. Keep road and bridge levels intact."""
import numpy as np
import shapely as sh

# Approximate centres of broad sandy approaches on both shores.
BEACHES=[(-5000,-418),(-3500,-1421),(-2500,-1300),(-500,-2529),
         (500,-3189),(1500,-2358),(3000,-2108),(4000,-1318),(5500,-976)]

def banks(river,extent,tile,parts,triangulate,stats):
    # Exclude artificial closing edges where the river leaves the map.
    coast=river.boundary.difference(sh.box(*extent).boundary)
    segments=sh.linestrings([(a,b) for line in parts(coast.segmentize(24),'LineString')
                             for a,b in zip(line.coords,line.coords[1:])])
    tree=sh.STRtree(segments)
    def distance(xz):
        pts=sh.points(xz)
        return sh.distance(pts,segments[tree.nearest(pts)])
    # Shared 2 m lattice. Clip only the outside cells to the actual shoreline.
    x,z=np.meshgrid(np.arange(extent[0],extent[2],2),np.arange(
        2*np.floor(river.bounds[1]/2),river.bounds[3],2))
    # Limit clipping to cells inside a narrow corridor around the shoreline.
    strip=coast.buffer(54)
    sh.prepare(strip)
    ids=np.flatnonzero(sh.contains_xy(strip,x+1,z+1))
    x,z=x.ravel()[ids],z.ravel()[ids]
    cells=sh.box(x,z,x+2,z+2)
    sh.prepare(river)
    inner=sh.contains_properly(river,cells)
    cells[~inner]=sh.intersection(cells[~inner],river)
    vertices=[]
    faces=[]
    for cell in cells:
        for poly in parts(cell):
            if poly.area<1e-5:continue
            pts,idx=triangulate(poly)
            faces.append(idx+len(vertices))
            vertices.extend(pts)
    pts,reverse=np.unique(vertices,axis=0,return_inverse=True)
    x,z=pts.T
    d=distance(pts)
    beach=np.maximum.reduce([np.clip(1-((x-a)**2+(z-b)**2)/220**2,0,1)**2 for a,b in BEACHES])
    wave=np.sin(x/147+z/207)+.48*np.cos(z/69-x/87)
    width=17+10*wave+1.1*np.sin(x/16+z/21)
    width=np.maximum(width,6)*(1-beach)+46*beach
    t=np.minimum(d/width,1)
    y=-7.65*t*t*(3-2*t)
    # Store sand weight per vertex in UV.x. Fade into wet stone below water.
    sand=np.clip((width-15)/18,0,1)
    cache={}
    for face in reverse.reshape(-1)[np.concatenate(faces)]:
        if np.max(y[face]) < -7.3:continue
        m=tile(*pts[face[0]],True)
        indices=cache.setdefault(m,{})
        for i in face:
            if i not in indices:
                indices[i]=len(m.v)//24
                m.vertex(x[i],y[i],z[i],(160,148,121),16,sand[i],t[i])
        m.tri(indices[face[0]],indices[face[2]],indices[face[1]])
        stats['bankTriangles']+=1
