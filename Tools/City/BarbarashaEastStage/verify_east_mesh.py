"""Offline RDS4 binary and previous-stage seam assertions; does not replace Unity physics verification."""
import sys,struct,json,math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point
from shapely import STRtree
ROOT=Path(__file__).parent
def read(p):
 with open(p,'rb') as f:
  def take(fmt):return struct.unpack(fmt,f.read(struct.calcsize(fmt)))
  def txt():return f.read(take('<H')[0]).decode()
  assert f.read(4)==b'RDS4';version,n=take('<2I');assert version==1
  for i in range(n):
   name,mat,house=txt(),txt(),txt();solid,owner=take('<BB');nv,ni=take('<II')
   assert not house and nv and ni%3==0
   data=np.frombuffer(f.read(nv*20),'<f4').reshape(nv,5);tri=np.frombuffer(f.read(ni*4),'<u4').reshape(-1,3)
   assert np.isfinite(data).all() and tri.max()<nv;yield name,mat,solid,owner,data[:,:3].copy(),tri
  assert not f.read(1)
def smooth(a,b,z):f=np.clip((z-a)/(b-a),0,1);return f*f*(3-2*f)
def oldWarp(verts):
 x,y,z=verts.T;t=-z;c=266.551258-(x-55.)*.01359;old=3.5+3.1*(1-smooth(39,55,x));sel=(x>=27)&(x<=56.1)&(t>=249)&(t<=271)
 verts[sel,2]+=(smooth(27,39,x)*(9-old)*np.clip((c+3.5-t)/(3.5+old),0,1)*smooth(249,254,t))[sel];return verts
def verify(a,b):
 areas=[];boundaries=[];names=[];ntri=0
 for old,path in enumerate([a,b]):
  polys=[]
  for name,mat,solid,owner,v,tri in read(path):
   if not old:names.append(name);ntri+=len(tri)
   if not(name.startswith('road_surface') and solid and owner):continue
   if old:v=oldWarp(v)
   for tr in tri:
    q=v[tr];geom=Polygon([(p[0],-p[2])for p in q])
    if geom.area>1e-8:polys.append(geom);assert np.max(np.abs(q[:,1]-.075))<1e-4
  areas.append(STRtree(polys))
 J=json.loads((ROOT/'east_reference.json').read_text());main=sorted(next(r['stage']for r in J['roads'] if r['id']=='188392946688'))
 # Surround the exact generated seam and test lane body rather than centerline boundary and triangulation edge.
 for loc in [54.21,54.68,54.89,54.97,55.03,55.17,55.4,55.83,71.47,90.23,116.39,168.23,205.32,229.9,237.65,246.1]:
  center=np.interp(loc,*np.array(main).T)
  for offset in ([-8.23,-4.21,-.37,2.4]if loc<90 else [-3.02,-.31,2.53]):
   pt=Point(loc,center+offset)
   hits=sum(len(A.query(pt,predicate='within'))for A in areas)
   assert hits==1,('Road seam count',loc,offset,hits)
 # Every group from approved subset; geometry metrics limited to right tile.
 for prefix in ['single_tram_railheads','tactile_warning','gutter_grate','continuous_footpaths','opposing_direction_line','pedestrian_X','road_surface','pedestrian_zebra','joint_contact_lamp','priority_diamond']:
  assert any(n.startswith(prefix) for n in names),prefix
 # Grade and uninterrupted longitudinal lips at the former x54.65–55.35 gap:
 geom=[]
 for old,path in enumerate([a,b]):
  polys=[]
  for name,mat,solid,owner,v,tri in read(path):
   if not (solid and owner and (name.startswith('corner_curb') or name.startswith('curb_caps') or name.startswith('curb_unit_joints'))):continue
   if old:v=oldWarp(v)
   for tr in tri:
    q=v[tr]
    if np.min(q[:,0])>58 or np.max(q[:,0])<53:continue
    polys.append(Polygon([(p[0],-p[2])for p in q]))
  from shapely.ops import unary_union
  geom.append(unary_union(polys))
 from shapely.geometry import LineString
 for station in [54.5,54.64,54.7,54.79,54.85,54.96,55.02,55.13,55.24,55.34,55.45,55.7,56.15]:
  both=unary_union(geom).intersection(LineString([(station,254),(station,271.25)]))
  assert .345<=both.length<=.384,(station,both.length)
 audit=json.loads((ROOT/'audit.json').read_text())
 assert max(audit['road_walk'],audit['road_curb'],audit['walk_grass'],audit['buildings_road'])<1e-4
 print('EAST_BINARY_SEAM_PASS',len(names),ntri,'triangles, 16 road sections and 13 curb-seam sections, x55 join and OSM corridors')
if __name__=='__main__':verify(*sys.argv[1:3])
