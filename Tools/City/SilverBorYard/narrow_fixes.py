"""R1.3 independently verified local corrections only, using existing materials and exact model edges."""
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union as union
from site_plan import w,p,l,fillet
import numpy as np
# Annex and #88 public approaches, true footprint/threshold positions from model manifests.
def retail_band(points,width):
 line=LineString(points);return line.buffer(width,cap_style=2,join_style=1,quad_segs=8)
# Northern and northwest faces of the low commercial annex; all underneath railings and into arcade.
mag=[(1452.01662,2716.43062),(1438.12429,2714.61610),(1430.06839,2702.32638),(1429.818,2700.60)]
magTiles=retail_band(mag,2.95)
magAsphalt=retail_band(mag,6.1)
# Small green rectangle with real conifer, toward southwest pharmacy end, outside the entrance slab.
n=np.array([-.8363,.5482]);u=np.array([-.5482,-.8363]);center=np.array([1430.0684,2702.3264])+n*2.4+u*1.65
pocket=Polygon([center-u*1.45-n*1.05,center+u*1.45-n*1.05,center+u*1.45+n*1.05,center-u*1.45+n*1.05])
# #88 west storefront façade, shared sidewalk beneath both approaches. Keep lawn under non-entrance windows.
u88=np.array([-.3142185,.9493507]);v88=np.array([-.9493507,-.3142185])
a=np.array([1444.626586,2636.650828])-u88*4.2;b=np.array([1440.569690,2648.748832])+u88*5.2
face=LineString([a,b])
store88Asphalt=retail_band([a,b],5.85)
store88Tile=retail_band([a,b],3.05)
# Small narrow planting strip at the windows between porches; outer continuous route remains 2.8+ m.
q0=np.array([1444.626586,2636.650828])+u88*4.0
q1=np.array([1440.569690,2648.748832])-u88*4.4
pocket88=Polygon([q0+v88*.3,q1+v88*.3,q1+v88*1.1,q0+v88*1.1])
# Real narrow green strip along the parking apron on the southern side of Osinovskaya,
# not the primary carriageway. Preserve only observed visible median, not a random garden.
northMedian=p('W',[(560,112),(598,101),(638,89),(669,80),(711,68),(746,58),(787,48),(792,60),(746,72),(712,82),(673,94),(640,101),(601,114),(562,124)])
reserves=union([pocket,pocket88,northMedian])
magTiles=magTiles.difference(pocket);magAsphalt=magAsphalt.difference(pocket)
store88Tile=store88Tile.difference(pocket88);store88Asphalt=store88Asphalt.difference(pocket88)
# South of No.25, measured east path wraps around the true ground corner. Do not retain orphan segment
# from roof displacement in the aerial. Existing residential threshold connections remain.
A=np.array([1717.67176485,2602.02705383]);B=np.array([1731.89922523,2606.25721359]);C=np.array([1707.21300077,2689.12382507])
out=np.array([.95838,.28550]);south=np.array([.28550,-.95838])
southernWalk=LineString([C+out*5.0,B+out*5.0,B+out*5.0+south*2.15,B+south*2.15,A+south*2.15,A+south*2.15-out*2.35]).buffer(.90,quad_segs=5,cap_style=1,join_style=1)
# Seeds for actual public forecourt checks; author builder filters exact old road/porch.
retailSurface=[("Magnit90",[(1446.1,2719.1),(1441.0,2719.6),(1437.9,2717.8),(1433.6,2714.9),(1432,2708.8)]),
 ("Shakhterov88",[(1441.8,2636.4),(1440.0,2643.7),(1436.2,2649.5),(1435.1,2653.1)])]
# 2025 panorama and mini-map identify this public 4-metre asphalt access from the
# southern drive to the school approach. Only this connector, not arbitrary new paths.
schoolGate=LineString([(1495.4641,2534.7564),(1498.0,2539.65),(1501.1551,2549.2280),(1504.7,2553.8),(1507.1,2555.2)]).buffer(2.0,cap_style=1,join_style=1,quad_segs=6)
