"""Street furniture on open verges, with gaps at crossings and driveways."""
import math
import numpy as np
from shapely import prepare, STRtree, Point, LineString

def furnish(lines,tile,column,slab,color,lamps,stats,free,road,paths,deck):
    for surface in (free,road,paths,deck):prepare(surface)
    lights=STRtree([Point(l['x'],l['z']) for l in lamps])
    used=set()
    def clear(g):
        return free.contains(g) and not any(s.intersects(g) for s in (road,paths,deck))
    for edge,rail in lines:
        if edge.length<8:continue
        if rail:
            # Short paired steel rails with a pedestrian gap every 36 metres.
            for s in np.arange(4,edge.length-6,3):
                if s%36<5:continue
                a,b=edge.interpolate(s),edge.interpolate(s+3)
                if a.distance(b)<2.9 or not clear(LineString([a,b])):continue
                m=tile(a.x,a.y)
                for h in (.45,.91):
                    m.wall((a.x,a.y),(b.x,b.y),h,h+.078,color('65787c'),14)
                for p in (a,b):
                    key=(round(p.x,2),round(p.y,2))
                    if key in used:continue
                    used.add(key)
                    column(p.x,p.y,-.06,1.04,.055,color('35484a'))
                stats['railPanels']+=1
        else:
            for s in np.arange(9,edge.length-3,22):
                p=edge.interpolate(s)
                x,z=p.x,p.y
                key=(math.floor(x/7),math.floor(z/7))
                if key in used or not clear(p.buffer(.15,quad_segs=1)):continue
                if len(lights.query(p,predicate='dwithin',distance=7)):continue
                used.add(key)
                column(x,z,-.08,3.05,.069,color('304449'))
                slab(x,z,1,0,.24,.24,0,.34,'455354',14)
                slab(x,z,1,0,.31,.31,2.88,3.28,'fff0c7',13)
                slab(x,z,1,0,.46,.46,3.28,3.37,'304449',14)
                lamps.append(dict(x=round(x,2),z=round(z,2),small=True))
                stats['pathLamps']+=1
