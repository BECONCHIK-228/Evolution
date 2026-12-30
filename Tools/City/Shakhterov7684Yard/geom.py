from pathlib import Path
import math,sys,struct,xml.etree.ElementTree as ET,json
from collections import Counter,defaultdict
import os
D=Path(__file__).resolve().parent
R=Path(os.environ.get('EVOLUTION_ROOT',str(D.parents[2]))).expanduser().resolve()
OUT=Path(os.environ['CITYBUILD_OUT']).expanduser().resolve()
if OUT==R or R in OUT.parents or OUT==D or D in OUT.parents or OUT in R.parents:
 raise RuntimeError('CITYBUILD_OUT must name a separate disposable directory outside the checkout')
sys.path.insert(0,str(R/'work/yardlibs'))
import numpy as np
from shapely.geometry import Polygon,Point,LineString,box,MultiPolygon
from shapely.ops import unary_union as union,transform,triangulate
from PIL import Image,ImageDraw
b=(R/'Game/Assets/Resources/Kemerovo/City.bytes').read_bytes(); headers=struct.iter_unpack('<4i',b[8:8+16*struct.unpack_from('<I',b,4)[0]])
offset=next(o for i,j,o,n in headers if (i,j)==(1,2));p=offset+1089*4
def read(fmt):
 global p
 a=struct.unpack_from('<'+fmt,b,p);p+=struct.calcsize('<'+fmt);return a[0] if len(a)==1 else a
n=read('I');p+=36*n
roads=[]
for k in range(read('I')):
 i,w,kind,n=read('qfBH'); pts=[read('3f') for _ in range(n)];roads.append((i,w,kind,LineString([(x+1024,z+2048) for x,y,z in pts])))
houses={}
for k in range(read('I')):
 i,x,y,z,h,n=read('qffffH');rings=[]
 for j in range(n):rings.append([(x+a+1024,z+c+2048) for a,c in [read('ff') for l in range(read('H'))]])
 nr=read('H');p+=24*nr;houses[i//1024]=Polygon(rings[0],rings[1:]).buffer(0)
IDs={'76':493205420,'78':152179960,'80':154198920,'82':154199923,'82А':153734093,'82Б':241409914,'84':154199924,'84А':241409916}
# Building polygons in City.bytes are simpler than mapped roof indentations: symmetric rectangle footprint, align their axes not roof shadow.
ctrl={'80':(444.5,115.5),'82':(344,286.5),'82А':(440,459.5),'84':(626.5,320.5),'84А':(632,664)}
wp=np.array([[*houses[IDs[a]].centroid.coords[0],1] for a in ctrl]);sp=np.array(list(ctrl.values()));M=np.linalg.lstsq(wp,sp,rcond=None)[0]; inv=np.linalg.inv(np.vstack((M.T,[0,0,1])))
def S(xz):return tuple((np.array([*xz,1])@M).tolist())
def W(xy):return tuple((inv@np.array([*xy,1]))[:2].tolist())
def P(sp):return Polygon([W(pt) for pt in sp]).buffer(0)
def L(sp):return LineString([W(pt) for pt in sp])
def proj(poly):return transform(lambda x,y:(M[0,0]*np.array(x)+M[1,0]*np.array(y)+M[2,0],M[0,1]*np.array(x)+M[1,1]*np.array(y)+M[2,1]),poly)
def unproj(poly):return transform(lambda x,y:(inv[0,0]*np.array(x)+inv[0,1]*np.array(y)+inv[0,2],inv[1,0]*np.array(x)+inv[1,1]*np.array(y)+inv[1,2]),poly)
def world_geo(lon,lat):return ((lon-86.106)*111320*math.cos(math.radians(55.387)),(lat-55.387)*111320)
ext={'xmin': 9587430.432390662, 'ymin': 7441280.197270947, 'xmax': 9588186.752931658, 'ymax': 7441986.096442544, 'spatialReference': {'wkid': 102100, 'latestWkid': 3857}}
def satpix(w):
 x,z=w;lon=x/111320/math.cos(math.radians(55.387))+86.106;lat=z/111320+55.387
 mx=lon*6378137*math.pi/180;my=math.asinh(math.tan(math.radians(lat)))*6378137
 return ((mx-ext['xmin'])*1500/(ext['xmax']-ext['xmin']),(ext['ymax']-my)*1400/(ext['ymax']-ext['ymin']))
def satPlan():
 if not os.environ.get('Q7684_SATELLITE_JPG'):return Image.new('RGB',(697,862),(222,224,216))
 sat=Image.open(os.environ['Q7684_SATELLITE_JPG']); a=satpix(W((0,0)));b=satpix(W((1,0)));c=satpix(W((0,1)))
 return sat.transform((697,862),Image.Transform.AFFINE,(b[0]-a[0],c[0]-a[0],a[0],b[1]-a[1],c[1]-a[1],a[1]),Image.Resampling.BICUBIC)
area=P([(0,0),(685,0),(685,848),(0,848)])
rr=[r for r in roads if r[3].intersects(area.buffer(8))]
courtRef=json.loads((D/'court-xz.json').read_text())
ow=[(courtRef['osm'],LineString(courtRef['ring']),{'sport':'basketball'})]
