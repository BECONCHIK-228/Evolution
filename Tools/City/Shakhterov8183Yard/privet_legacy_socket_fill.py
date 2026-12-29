"""Close removed old stairs' exact two reservations after new #83 corner storefront.
Run against the signed preimage. Adds no new site outside these two polygons.
2025 facade: preserve current plaza/toe grades, adjoining asphalt ownership and house masks.
"""
import json,numpy as np,math,hashlib,sys
from shapely import wkt,constrained_delaunay_triangles as cdt
from shapely.geometry import Polygon,box,Point,LineString
from shapely.ops import unary_union,split
from pathlib import Path
w=Path(__file__).parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else w/'yard_geometry.json'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='78cd1725898564869e814a788c8c2088fa6b5078640e650d94f8bef87a92148f'
d=json.load(open(src));G={k:wkt.loads(p) for k,p in d['polys'].items()}
sockets=[next(p for p in G['platform'].geoms if p.contains(Point(x,y))) for x,y in [(-20.9,-3),(-27.6,-9.6)]]
assert all(abs(p.area-4.552)<.0008 for p in sockets)
# Continue the existing straight asphalt ownership boundary across the old, no-longer-physical stair.
u=np.array([-26.2773,-9.78155]);v=np.array([-26.2773+25,-9.78155+10.43363325918528]);L=LineString([u-12*v,u+12*v])
parts=sorted(split(sockets[1],L).geoms,key=lambda p:p.centroid.y);assert len(parts)==2
assert G['road'].distance(parts[0].centroid)<G['walk'].distance(parts[0].centroid)
mask=unary_union(sockets);hold=G['road'].union(G['walk']).union(G['curb']).union(G['pavers'])
assert hold.intersection(mask).area<.0005
# WKT coordinates are local survey coordinates physically matching Unity's stage. Use exact footprints.
R=parts[0].difference(hold);W=unary_union([parts[1],sockets[0]]).difference(hold)
m=d['meta'];o=np.array(m['origin']);a=np.array([m['right'],-np.array(m['forward'])])
lands=[]
for e in json.load(open(w/'photo_entrances.json')):
 xy=np.array(e['toe']);u0=np.array(e['outward'])
 if e.get('frame')=='world':xy=(xy-o)@a.T;u0=a@u0
 if min(np.linalg.norm(xy-np.array(p.centroid.coords[0]))for p in sockets)>12:continue
 u0=u0/np.linalg.norm(u0);v0=np.array([-u0[1],u0[0]]);p=LineString([xy-v0*(float(e['width'])/2+.065),xy+v0*(float(e['width'])/2+.065)])
 lands.append((p,float(e['height'])))
assert lands
def walkheight(x,t):
 ds,h=min((g.distance(Point(x,t)),h)for g,h in lands);f=max(0,min(1,(ds-.15)/1.65))
 return h+(.19-h)*f*f*(3-2*f)
def polys(p):
 if p.geom_type=='Polygon' and p.area>1e-10:yield p
 elif hasattr(p,'geoms'):
  for c in p.geoms:yield from polys(c)
def add(g,points):
 i=len(g['vertices']);g['vertices'].extend(points);g['faces'].append(list(range(i,i+len(points))))
def fill(g,p,height):
 area=0.;n=0
 for part in polys(p):
  x,t,xx,tt=part.bounds;xs=np.linspace(x,xx,int(math.ceil((xx-x)/.16))+1);ts=np.linspace(t,tt,int(math.ceil((tt-t)/.16))+1)
  for l,r in zip(xs,xs[1:]):
   for b,h in zip(ts,ts[1:]):
    for q in polys(part.intersection(box(l,b,r,h))):
     for tr in cdt(q).geoms:
      if tr.area<1e-10:continue
      pts=np.array([(px,-py,height(px,py)) for px,py in list(tr.exterior.coords)[:-1]],np.float32)
      if np.cross(pts[1]-pts[0],pts[2]-pts[0])[2]<0:pts=pts[::-1]
      add(g,pts.tolist());area+=tr.area;n+=1
 assert abs(p.area-area)<.00005,(area,p.area)
 return n,area
gw=next(g for g in d['groups'] if g['name']=='asphalt_footways');gr=next(g for g in d['groups'] if g['name']=='west_parking_apron_reconstruction');wall=next(g for g in d['groups'] if g['name']=='photo_83_apron_step_faces')
nr,ar=fill(gr,R,lambda x,t:.075);nw,aw=fill(gw,W,walkheight)
# Match the steep existing asphalt lip only where these two surfaces now meet.
seam=L.intersection(sockets[1]);sg=[seam.interpolate(v,normalized=True).coords[0]for v in np.linspace(0,1,25)]
for (x,t),(y,s)in zip(sg,sg[1:]):
 h0=walkheight(x,t);h1=walkheight(y,s)
 if max(h0,h1)>.0756:
  p=[[x,-t,.075],[y,-s,.075],[y,-s,max(h1,.075)],[x,-t,max(h0,.075)]]
  add(wall,p);add(wall,p[::-1])
G['walk']=G['walk'].union(W);G['road']=G['road'].union(R);G['platform']=G['platform'].difference(mask)
for k in ('walk','road','platform'):d['polys'][k]=G[k].wkt
m['area'].update({k:round(G[k].area,3)for k in ('walk','road','platform')})
qa={'source':'two removed legacy stair reservations','stairCount':2,'areaSqM':mask.area,'walkSqM':aw,'roadSqM':ar,'walkTris':nw,'roadTris':nr,'overlapSqM':G['walk'].intersection(R).area,'uncoveredSqM':mask.difference(G['walk'].union(G['road'])).area,'nativePhotoFrame':'no changes to buildings, native road or tram geometry'}
assert qa['uncoveredSqM']<.0001 and qa['overlapSqM']<.0001
m['privetRetiredStairSockets']=qa
(w/'yard_geometry.json').write_text(json.dumps(d,separators=(',',':'),ensure_ascii=False));(w/'yard_meta.json').write_text(json.dumps(m,indent=2,ensure_ascii=False));(w/'socket_qa.json').write_text(json.dumps(qa,indent=2))
pts=[]
for px,pt,g in [(x,t,"asphalt_footways_Walk") for x in np.linspace(-21.7,-20.4,6) for t in np.linspace(-4.3,-1.9,7)]+[(x,t,None) for x in np.linspace(-28.9,-26.5,8) for t in np.linspace(-10.25,-8.98,7)]:
 geom=R if R.contains(Point(px,pt)) else W if W.contains(Point(px,pt)) else None
 if geom is None:continue
 expected=.075 if geom is R else walkheight(px,pt)
 pts.append({'x':float(px),'t':float(pt),'y':expected,'mesh':'west_parking_apron_reconstruction_Road' if geom is R else 'asphalt_footways_Walk'})
(w/'socket_probes.json').write_text(json.dumps(pts,indent=2));print(qa,'probe count',len(pts))
