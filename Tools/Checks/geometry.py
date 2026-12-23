"""Regression checks against packed float32 triangles, no editor or PBF required."""
from pathlib import Path
import struct,json,sys
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
root=Path(__file__).resolve().parents[2]
assets=root/'Game/Assets/Resources'
data=json.loads((assets/'District.json').read_text(encoding='utf-8'))
regions={0:[],2:[],5:[]}
n=0
kind=np.dtype([('pos','<f4',(3,)),('color','u1',(4,)),('uv','<f4',(2,))])
def polygons(tri):
    for verts in tri:
        p=Polygon(verts[:,[0,2]])
        if p.area>1e-8:yield p
west,south,east,north=data['extent']
step=data['step']
grid=np.array(data['heights']).reshape(1+(north-south)//step,1+(east-west)//step)
assert np.isfinite(grid).all() and np.ptp(grid)>100
ids=np.asarray(data['patches']).reshape(grid.shape[0]-1,grid.shape[1]-1)
detail=np.asarray(data['offsets']).reshape(-1,5,5)
assert sorted(ids[ids>=0])==list(range(len(detail)))
assert np.isfinite(detail).all() and abs(detail).max()<=1.6
detail=np.pad(detail,((0,1),(1,1),(1,1)))
weights=np.fromfile(assets/'GroundWeights.bytes',dtype='u1').reshape(2048,2048,4)
assert np.all(weights.max(axis=(0,1))>150)
def check_heights(verts):
    offsets={0:0,1:.016,2:-7.2,3:.065,4:.04,5:.1,11:.122,17:None}
    kinds=verts['color'][:,3]
    mask=np.isin(kinds,list(offsets))
    x,y,z=verts['pos'][mask].astype(float).T
    u=np.clip((x-west)/step,0,grid.shape[1]-1)
    v=np.clip((z-south)/step,0,grid.shape[0]-1)
    i=np.minimum(u.astype(int),grid.shape[1]-2)
    j=np.minimum(v.astype(int),grid.shape[0]-2)
    u-=i
    v-=j
    h=grid[j,i]*(1-np.maximum(u,v))+grid[j+1,i+1]*np.minimum(u,v)
    h+=abs(u-v)*np.where(u>v,grid[j,i+1],grid[j+1,i])
    patch=ids[j,i]
    u*=6
    v*=6
    a=np.minimum(u.astype(int),5)
    b=np.minimum(v.astype(int),5)
    u-=a
    v-=b
    h+=detail[patch,b,a]*(1-np.maximum(u,v))+detail[patch,b+1,a+1]*np.minimum(u,v)
    h+=abs(u-v)*np.where(u>v,detail[patch,b,a+1],detail[patch,b+1,a])
    for k,offset in offsets.items():
        dy=(y-h)[kinds[mask]==k]
        if k==5:
            assert np.all((dy>.097)&(dy<6.502)),k
        elif k==4:
            assert np.all((abs(dy-.04)<.001)|(abs(dy-6.57)<.001)),k
        elif k==17:
            assert np.all((abs(dy-.029)<.001)|(abs(dy-.052)<.001)),k
        elif k==11:
            assert np.all((abs(dy-offset)<.001)|(abs(dy-offset-6.4)<.001)),k
        else:assert np.all(abs(dy-offset)<.001),k

banks=[]
upper=[]
ruin_area=0
for side,name in enumerate(('Rudnichny.bytes','RudnichnyEast.bytes')):
    with (assets/name).open('rb') as f:
        magic,sz,ntile=struct.unpack('<4sii',f.read(12))
        assert magic==b'PE01' and sz==300
        for _ in range(ntile):
            x,z,solid,nv,ni=struct.unpack('<iiiii',f.read(20))
            verts=np.fromfile(f,dtype=kind,count=nv)
            idx=np.fromfile(f,dtype='<i4',count=ni).reshape(-1,3)
            assert np.isfinite(verts['pos']).all() and np.isfinite(verts['uv']).all()
            assert idx.min()>=0 and idx.max()<nv
            assert (x>=0)==bool(side)
            check_heights(verts)
            bank=idx[(verts['color'][idx[:,0],3]==16)&(verts['uv'][idx,1].max(axis=1)>0)]
            if len(bank):
                assert solid
                banks.append(verts['pos'][bank].astype(float))
            n+=len(idx)
            if not solid and -7<=x<=-6 and -8<=z<=-7:
                top=(verts['color'][:,3]==7)&(abs(verts['pos'][:,1]-4.7)<.001)
                faces=verts['pos'][idx[top[idx].all(axis=1)]].astype(float)
                ruin_area+=sum(p.area for p in polygons(faces))
            for k in regions:
                mask=verts['color'][idx[:,0],3]==k
                if not np.any(mask):continue
                assert bool(solid)==(k!=2)
                v=verts['pos'][idx[mask]].astype(float)
                assert np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,1].min()>-.01
                if k==5:
                    # Keep deck faces for checking the walkable level above lower roads.
                    upper.extend(v)
                regions[k].append(unary_union(list(polygons(v))))
        assert not f.read(1)
assert n==data['stats']['triangles']
assert 5000<ruin_area<7300,ruin_area
land,water,deck=[unary_union(regions[k]) for k in (0,2,5)]
assert abs(land.area+water.area-(east-west)*(north-south))<2
assert land.intersection(water).area<1
sys.path.insert(0,str(root/'Tools/City'))
from banks import BEACHES
from relief import Relief
banks=np.concatenate(banks)
stats=data['stats']
assert len(banks)==stats['bankTriangles']
assert sum(bool(p.get('small')) for p in data['lamps'])==stats['pathLamps']>0
assert len(data['lamps'])==stats['lamps']+stats['pathLamps'] and stats['railPanels']>0
# Probe consecutive metres down each approach on the physical triangles.
for x,z in BEACHES:
    x+=.19
    direction=1 if water.contains(Point(x,z+3)) else -1
    tri=banks[(banks[:,:,0].min(axis=1)<=x)&(banks[:,:,0].max(axis=1)>=x)]
    heights=[]
    for offset in range(2,61):
        y=z+direction*offset
        local=tri[(tri[:,:,2].min(axis=1)<=y)&(tri[:,:,2].max(axis=1)>=y)]
        for face in local:
            matrix=np.vstack([face[:,0],face[:,2],np.ones(3)])
            if abs(np.linalg.det(matrix))<1e-7:continue
            w=np.linalg.solve(matrix,[x,y,1])
            if w.min()>=-1e-6:
                heights.append(w@face[:,1])
                break
        else: raise AssertionError(('gap at beach',x,y))
        if heights[-1]<=-7.15:break
    assert heights[0]>-.3 and heights[-1]<=-7.15 and max(abs(np.diff(heights)))<.36,(x,z,heights)
print('Walkable beach profiles:',len(BEACHES))
terrain=Relief.from_meta(data)
upper=np.asarray(upper)
def check_deck(x,z):
    tri=upper[(upper[:,:,0].min(axis=1)<=x)&(upper[:,:,0].max(axis=1)>=x)&
              (upper[:,:,2].min(axis=1)<=z)&(upper[:,:,2].max(axis=1)>=z)]
    for face in tri:
        m=np.vstack((face[:,0],face[:,2],np.ones(3)))
        if abs(np.linalg.det(m))<1e-8:continue
        weights=np.linalg.solve(m,[x,z,1])
        if weights.min()>=-1e-6 and abs(weights@face[:,1]-terrain.height(x,z)-6.5)<.004:return
    raise AssertionError(('Missing elevated deck',x,z))
for p in [(1338.27,-1014.95),(1349.15,-1013.68),(1416.21,-1822.58),(1425.13,-1822.64),
          (5748.25,961.43),(5765.66,954.14),(5753.31,959.31)]:
    check_deck(*p)
# The two road centre lines must share a continuous solid deck across the Tom.
northbound=LineString([(-2012.38,-2258.64),(-1724.36,-1681.31)])
southbound=LineString([(-2029.86,-2247.65),(-1742.79,-1673.22)])
continuous=deck.buffer(.005)
for t in np.linspace(.015,.985,64):
    a,b=[line.interpolate(t,normalized=True) for line in (northbound,southbound)]
    section=LineString([a,b])
    assert continuous.covers(section.buffer(4)),t
    check_deck(section.centroid.x,section.centroid.y)
# Kommunalny is scenery only, never a second fast-travel or traffic crossing.
assert not deck.intersects(LineString([(-1969,-2205),(-1644,-1840)]))
assert len(data['spawns'])==6
for i,spawn in enumerate(data['spawns']):
    a=Point(spawn['x'],spawn['z'])
    assert (deck if i in (2,3) else land).covers(a.buffer(.45)),spawn
    if i in (2,3):
        assert spawn['lift']==6.4
        check_deck(a.x,a.y)
    print(spawn['name'],'OK')
# Ground coverage right through both bridge approaches. Test each lane independently.
for p,q in [((-2012.38,-2258.64),(-1724.36,-1681.31)),((-1742.79,-1673.22),(-2029.86,-2247.65)),
            ((1435.47,-2261.82),(1657.01,-2857.19)),((1667.73,-2853.34),(1445.13,-2258.59))]:
    line=LineString([p,q])
    assert water.intersection(line).length>400
    for fraction in np.linspace(.01,.99,50):
        pnt=line.interpolate(fraction,normalized=True)
        check_deck(pnt.x,pnt.y)
    assert land.covers(Point(p)) and land.covers(Point(q))
    assert deck.buffer(.005).covers(line.buffer(.4)),(p,q)
print('OK: 4 crossings, water and land, mesh winding, triangle count', n)
