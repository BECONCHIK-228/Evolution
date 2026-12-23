"""Sample Copernicus GLO-30 and cut surface layers on shared triangle edges."""
import numpy as np
from PIL import Image
import shapely as sh
from ground import detail,DIV
from extract import DX, DZ, LON, LAT

STEP = 75

class Relief:
    def __init__(self, path, extent, lakes, features, res):
        x0,z0,x1,z1 = extent
        self.x0,self.z0 = x0,z0
        with Image.open(path) as src:
            sx,sz,_ = src.tag_v2[33550]
            lon,lat = src.tag_v2[33922][3:5]
            dem = np.asarray(src)
        def sample(x,z):
            i = np.rint((LON+x/DX-lon)/sx).astype(int)
            j = np.rint((lat-LAT-z/DZ)/sz).astype(int)
            assert i.min()>=0 and i.max()<dem.shape[1] and j.min()>=0 and j.max()<dem.shape[0]
            return dem[j,i]
        x,z = np.meshgrid(np.arange(x0,x1+1,STEP),np.arange(z0,z1+1,STEP))
        assert x.max()==x1 and z.max()==z1
        # Reject isolated roofs, then smooth the DSM over neighbouring streets.
        h = np.median([sample(x+i,z+j) for i in (-30,0,30) for j in (-32,0,32)],axis=0)
        assert np.all((h>80)&(h<500))
        for axis in (0,1)*2:
            p = np.pad(h,1,mode='edge')
            h = ((np.roll(p,1,axis)+2*p+np.roll(p,-1,axis))/4)[1:-1,1:-1]
        # Water is 7.2 m below the bank. Keep the Tom and both decks level.
        points = sh.points(x,z)
        nearest = np.full(x.shape,np.inf)
        for lake in lakes:
            a,b,c,d = lake.bounds
            mask = (x>a-450)&(x<c+450)&(z>b-450)&(z<d+450)
            dist = sh.distance(points[mask],lake)
            level = 109 if lake.area>5e6 else float(np.median(h[mask][dist<=110]))
            use = dist < nearest[mask]
            t = np.clip((dist-110)/320,0,1)
            h[mask] = np.where(use,level+7.2+(h[mask]-level-7.2)*t*t*(3-2*t),h[mask])
            nearest[mask] = np.minimum(nearest[mask],dist)
        # Soften abrupt changes in slope along existing main roads. Move the
        # shared terrain with them, preserving banks and the rest of the map.
        from roadways import MAJOR
        main=sh.STRtree([f['geom'] for f in features if f['kind']=='road'
                         and f['tags']['highway'].removesuffix('_link') in MAJOR])
        near=np.zeros(x.size,bool)
        near[main.query(points.ravel(),predicate='dwithin',distance=78)[0]]=True
        active=near.reshape(x.shape)&(nearest>110)
        for _ in range(4):
            padded=np.pad(h,1,mode='edge')
            avg=(padded[2:,1:-1]+padded[:-2,1:-1]+padded[1:-1,2:]+padded[1:-1,:-2])/4
            delta=avg-h
            h+=np.where(active,np.sign(delta)*np.maximum(abs(delta)-.65,0)*.55,0)
        self.grid = np.round(np.maximum(h.astype(float)-116.2,0),3).tolist()
        # SW-NE diagonal, identical to DistrictData.Height.
        sw = np.stack((x[:-1,:-1],z[:-1,:-1]),axis=-1).reshape(-1,2)
        ids,offsets=detail(features,np.array(self.grid),extent,STEP,res)
        self.ids=ids.tolist()
        self.offsets=offsets.ravel().tolist()
        xx,zz=np.meshgrid(np.arange(DIV),np.arange(DIV))
        fine=sw[ids>=0,None,:]+np.stack((xx,zz),axis=-1).reshape(1,-1,2)*(STEP/DIV)
        sw=np.concatenate((sw[ids<0],fine.reshape(-1,2)))
        span=np.where(np.arange(len(sw))<sum(ids<0),STEP,STEP/DIV)[:,None]
        ne = sw+span
        self.faces = sh.polygons(np.concatenate([np.stack((sw,sw+span*offset,ne),axis=1)
                                                for offset in ((1,0),(0,1))]))
        self.index = sh.STRtree(self.faces)

    def cut(self, polygons):
        if not len(polygons): return
        shapes = np.asarray(polygons)
        a,b = self.index.query(shapes,predicate='intersects')
        yield from sh.intersection(shapes[a],self.faces[b])

    @classmethod
    def from_meta(cls,meta):
        obj=cls.__new__(cls)
        obj.x0,obj.z0,x1,z1=meta['extent']
        assert meta['step']==STEP
        obj.grid=np.array(meta['heights']).reshape(-1,1+(x1-obj.x0)//STEP).tolist()
        obj.ids=meta['patches']
        obj.offsets=meta['offsets']
        return obj

    def height(self,x,z):
        u = min(max((x-self.x0)/STEP,0),len(self.grid[0])-1)
        v = min(max((z-self.z0)/STEP,0),len(self.grid)-1)
        i,j = min(int(u),len(self.grid[0])-2),min(int(v),len(self.grid)-2)
        u,v = u-i,v-j
        lo,hi = self.grid[j:j+2]
        h=lo[i]*(1-max(u,v))+hi[i+1]*min(u,v)+abs(u-v)*(lo[i+1] if u>v else hi[i])
        index=self.ids[j*(len(lo)-1)+i]
        if index<0:return h
        def delta(a,b):
            if a==0 or b==0 or a==DIV or b==DIV:return 0
            return self.offsets[(index*(DIV-1)+b-1)*(DIV-1)+a-1]
        u*=DIV
        v*=DIV
        a,b=min(int(u),DIV-1),min(int(v),DIV-1)
        u-=a
        v-=b
        return h+delta(a,b)*(1-max(u,v))+delta(a+1,b+1)*min(u,v)+abs(u-v)*(delta(a+1,b) if u>v else delta(a,b+1))
