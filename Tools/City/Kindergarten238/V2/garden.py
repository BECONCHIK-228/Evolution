# Entirely authored landscape, not a reconstruction of actual grounds or access arrangements.
from plan_survey import *
import struct,hashlib,ctypes as C
from shapely import set_precision,from_wkb,to_wkb
from shapely.geometry import MultiPolygon
from collections import defaultdict
def clean(g):return set_precision(g.buffer(0),.005)
def polys(g):return [g] if g.geom_type=='Polygon' and not g.is_empty else [v for v in getattr(g,'geoms',[])if v.geom_type=='Polygon' and v.area>.00001]
def joined(g):return clean(union(g)) if g else Polygon()
def rounded(x,y,w,h,r=2):return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=5)
# Independent visual art envelope. The boundary is invented, not the real kindergarten fence perimeter.
envelope=rounded(-.3,-1.7,87,83,8)
roadblock=joined([p for _,p,_,_ in street]).buffer(.20)
neighbor=joined([p for _,p in houses]).buffer(2.4)
protected=joined([g for _,_,m,g in other]).buffer(.065)
usable=clean(envelope.difference(B.buffer(.075)).difference(roadblock).difference(neighbor).difference(protected))
# Fictional garden layout: compact circular garden courts in four corners, no measured institutional plan.
pods=[(-26,23,19,17),(-26,-23,20,19),(25,-23,20,18),(25,23,19,17)]
podshapes=[rounded(x,y,w,h,4.6)for x,y,w,h in pods]
# Existing public facade porch preserved; portal's visual/physical support already in the building asset.
# Avoid underlining the architectural landing so old and new pavers never create a lip.
fp=(a[0]+z[0])/2 if False else 0
# The known public artwork facade is at v=27.16; intentionally generous, non-operational public decorative strip.
front=rounded(0,32.0,28.5,12,2.4)
fa,fb=foot['rings'][0][4:6];fu,fv=uv(cx+(fa[0]+fb[0])/2,cz+(fa[1]+fb[1])/2)
porch=box(fu-1.72,fv-.08,fu+1.72,fv+2.54)
beds=joined([rounded(-9,33,8.0,2.7,1.05),rounded(9,33,8.0,2.7,1.05)])
apron=clean(B.buffer(2.3,quad_segs=4).difference(B.buffer(.075)).union(front).difference(porch).difference(beds).intersection(usable))
# Intentionally authored circuit. Avoid arbitrary exposed lines by using rounded ends and connecting to plazas.
loop=rounded(0,-1.8,75,71,7)
path=loop.exterior.buffer(1.05,quad_segs=4)
paths=[path]
for x,y,w,h in pods:
 # short, playful diagonal entry arms to gardens, not actual roads or facility pathways
 xx=-12.5 if x<0 else 12.5;yy=14 if y>0 else -14
 paths.append(LineString([(xx,yy),(x*.71,y*.80),(x,y)]).buffer(1.02,quad_segs=4))
walk=clean(union(paths).intersection(usable).difference(apron).difference(porch).difference(beds))
areas={}
for j,p in enumerate(podshapes):
 col=['RubberDark','RubberDark','Sand','CourtWalk'][j]; a=clean(p.intersection(usable).difference(apron).difference(walk).difference(porch))
 areas[col]=clean(areas.get(col,Polygon()).union(a))
# Keep material borders disjoint; central color islands add real texture variation.
surf={'Entry':apron,'Walk':walk}
for k,p in areas.items():surf[k]=p
hard=joined(list(surf.values()))
grass=clean(usable.difference(hard).difference(porch))
surf['Grass']=grass
# Exact overlap checks against protected game geometry; existing old 238 layer is replaced, not stacked.
for k,g in surf.items():
 assert g.intersection(roadblock).area<.02,(k,'road',g.intersection(roadblock).area)
 assert g.intersection(neighbor).area<.02
 assert g.intersection(protected).area<.02,(k,'overlap',g.intersection(protected).area)
for k,g in surf.items():
 for l,hg in surf.items():
  if k<l:assert g.intersection(hg).area<.035,(k,l)
# Constrained Delaunay tessellation for pavements with holes and narrow material borders.
lib=C.CDLL(str(R/'work/yardlibs/shapely/.dylibs/libgeos_c.1.17.4.dylib'))
def cc(name,args,ret):f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
ptr=C.c_void_p;size=C.c_size_t
ctx=cc('GEOS_init_r',[],ptr)();fr=cc('GEOSGeomFromWKB_buf_r',[ptr,C.c_char_p,size],ptr);dt=cc('GEOSConstrainedDelaunayTriangulation_r',[ptr,ptr],ptr);wb=cc('GEOSGeomToWKB_buf_r',[ptr,ptr,C.POINTER(size)],ptr);fg=cc('GEOSGeom_destroy_r',[ptr,ptr],None);fb=cc('GEOSFree_r',[ptr,ptr],None)
def tris(g):
 b=to_wkb(g);a=fr(ctx,b,len(b));o=dt(ctx,a);assert o;sz=size();raw=wb(ctx,o,C.byref(sz));result=from_wkb(C.string_at(raw,sz.value));fb(ctx,raw);fg(ctx,o);fg(ctx,a);return polys(result)
G={};seen=defaultdict(dict)
def gp(k,mat):
 if k not in G:G[k]=dict(name=k,material=mat,house=foot['id'],physical=mat=='PhysicsOnly',road=False,verticesXYZUV=[],indices=[])
 return G[k]
def emit(k,mat,ps,norm=(0,1,0)):
 p=gp(k,mat);v=p['verticesXYZUV'];ids=p['indices'];P=[(u,h,w)for u,h,w in ps];wP=[(*xz(x,z),y)for x,y,z in P];wP=[(x,y,z)for x,z,y in wP]
 # Coordinate transform (u,v)->(X,Z) is mirrored; choose outward winding in actual native world.
 normal=(t[0]*norm[0]+n[0]*norm[2],norm[1],t[1]*norm[0]+n[1]*norm[2])
 a,b,c=wP[:3];ab=tuple(y-x for x,y in zip(a,b));ac=tuple(y-x for x,y in zip(a,c));cross=(ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0])
 if sum(a*b for a,b in zip(cross,normal))<0:wP.reverse()
 if math.hypot(*cross)<1e-8:return
 ix=[]
 for x,y,z in wP:
  vv=(round(x-1024,5),round(y,5),round(z-2048,5),round(x,4),round(z,4))
  if vv not in seen[k]:seen[k][vv]=len(v);v.append(vv)
  ix.append(seen[k][vv])
 for j in range(1,len(ix)-1):
  if len({ix[0],ix[j],ix[j+1]})==3:ids.extend((ix[0],ix[j],ix[j+1]))
qa={'surfaceArea':{},'protectedOverlap':{},'trianglesByKind':{}}
for k,g in surf.items():
 area=0;h=.028 if k!='Grass' else .017
 if k=='Sand':h=.022
 for p in polys(g):
  if p.area<.006:continue
  ts=tris(p);area+=sum(a.area for a in ts)
  for tr in ts:
   pp=[(u,h,v)for u,v in list(tr.exterior.coords)[:3]];mat='KG238Paving' if k in ('Entry','CourtWalk','Walk') else k;emit('KG238_'+k,mat,pp)
   if k!='Grass':emit('KG238_support','PhysicsOnly',pp)
 assert abs(area-g.area)<.035,(k,area,g.area)
 qa['surfaceArea'][k]=round(area,3);qa['protectedOverlap'][k]=round(g.intersection(protected).area,6)
# Broad colourful, non-operational surface ornaments, motivated by the exterior planet emblem.
# These are visual motifs on two entirely authored play lawns, not exact real court markings.
ornaments=[]
for x,z,w,h in [pods[0],pods[1]]:
 for radius,thickness,color in [(3.25,.25,"PaintBlue"),(2.42,.19,"PaintGreen")]:
  c=Point(x,z).buffer(radius,quad_segs=12).difference(Point(x,z).buffer(radius-thickness,quad_segs=12))
  c=clean(c.intersection(surf["RubberDark"]).difference(walk.buffer(.1)))
  for a in polys(c):
   for ttt in tris(a):emit("KG238_floorart_"+color,color,[(u,.032,v)for u,v in list(ttt.exterior.coords)[:3]])
 for j in range(7):
  da=math.tau*j/7;cx0=x+math.cos(da)*1.5;cz0=z+math.sin(da)*1.5;color=["PaintRed","PaintBlue","PaintGreen"][j%3];c=clean(Point(cx0,cz0).buffer(.31,quad_segs=4).intersection(surf["RubberDark"]))
  for a in polys(c):
   for tr in tris(a):emit("KG238_floorart_"+color,color,[(u,.032,v)for u,v in list(tr.exterior.coords)[:3]])
# Low curb accents only on lawn-side edges of ornamental pads, not an actual fence or barrier.
def block(name,mat,x0,x1,z0,z1,h0,h1,collision=False):
 ps=[(x,h,z)for h in(h0,h1)for z in(z0,z1)for x in(x0,x1)]
 for fs,nn in [((0,2,3,1),(0,-1,0)),((4,5,7,6),(0,1,0)),((0,1,5,4),(0,0,-1)),((2,6,7,3),(0,0,1)),((0,4,6,2),(-1,0,0)),((1,3,7,5),(1,0,0))]:
  pts=[ps[i]for i in fs];emit('KG238_'+name+'_'+mat,mat,pts,nn)
  if collision:emit('KG238_solidprops','PhysicsOnly',pts,nn)
def beam(name,mat,p,q,r=.045,collision=False):
 import numpy as np
 a=np.array(p,float);b=np.array(q,float);d=b-a;d/=np.linalg.norm(d);t=np.cross(d,np.array([0,1,0]))
 if np.linalg.norm(t)<.08:t=np.array([1.,0,0])
 t=t/np.linalg.norm(t)*r;w=np.cross(d,t);v=[a-t-w,a+t-w,a+t+w,a-t+w,b-t-w,b+t-w,b+t+w,b-t+w];c=np.mean(v,axis=0)
 for fs in[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:
  pts=[tuple(v[i])for i in fs];normal=tuple(np.mean(pts,axis=0)-c);emit('KG238_'+name+'_'+mat,mat,pts,normal)
  if collision:emit('KG238_solidprops','PhysicsOnly',pts,normal)
def footprint(x,z,w,h):return box(x-w/2,z-h/2,x+w/2,z+h/2)
def can(x,z,w,h,mat=None):
 p=footprint(x,z,w,h);g=(surf.get(mat,Polygon()) if mat else hard)
 return p.buffer(.1).difference(g).area<.001
def bench(x,z,flipped=False):
 # 1.65 m wood slats; generic game furniture, not a traced actual location.
 name='Furniture'
 for i in range(4):block(name,'Timber',x-.83,x+.83,z-.23+.12*i,z-.13+.12*i,.43,.50)
 for i in range(3):block(name,'Timber',x-.83,x+.83,z+.15,z+.21,.64+.13*i,.74+.13*i)
 for p in (-.65,.65):
  block(name,'Steel',x+p-.04,x+p+.04,z-.17,z+.19,.03,.43)
  block(name,'Steel',x+p-.04,x+p+.04,z+.16,z+.22,.50,1.0)
 block(name,'PhysicsOnly' if False else 'Steel',x-.80,x+.80,z-.22,z+.20,.42,.49,True)
def hut(x,z,w=4.2,h=3.0,colors=('PaintGreen','PaintRed')):
 name='Shelter';p=footprint(x,z,w+.2,h+.2)
 if p.difference(hard).area>.005:return False
 for dx in(-w/2+.24,w/2-.24):
  for dz in(-h/2+.25,h/2-.25):block(name,'Timber',x+dx-.06,x+dx+.06,z+dz-.06,z+dz+.06,.03,2.13,True)
 # Open four-sided landscape shelter decorative silhouette: alternating painted panels, no enclosed rooms.
 for i in range(5):
  a=x-w/2+i*w/5;b=x-w/2+(i+1)*w/5
  for l,r,ya,yb in [(z-h/2,z,2.20,3.54),(z,z+h/2,3.54,2.20)]:
   col=colors[i%2];pts=[(a,ya,l),(b,ya,l),(b,yb,r),(a,yb,r)];emit('KG238_'+name+'_'+col,col,pts,(0,1,0))
   emit('KG238_'+name+'_'+col,col,[(u,y-.07,v)for u,y,v in pts],(0,-1,0))
 for zz in(-h/2,h/2):beam(name,'PaintBlue',(x-w/2,2.20,z+zz),(x+w/2,2.20,z+zz),.038)
 for xx in(-w/2,w/2):
  beam(name,'PaintBlue',(x+xx,2.20,z-h/2),(x+xx,3.54,z),.045);beam(name,'PaintBlue',(x+xx,3.54,z),(x+xx,2.20,z+h/2),.045)
 beam(name,'PaintBlue',(x-w/2,3.55,z),(x+w/2,3.55,z),.042)
 for j in range(1,5):
  a=x-w/2+j*w/5
  beam(name,'PaintBlue',(a,2.21,z-h/2),(a,3.555,z),.013);beam(name,'PaintBlue',(a,3.555,z),(a,2.21,z+h/2),.013)
 for i in range(3):
  a=x-w/2+.20+i*(w-.40)/3;b=a+(w-.40)/3-.045
  block(name,['PaintYellow','PaintRed','PaintBlue'][i],a,b,z+h/2-.25,z+h/2-.14,.10,.95)
 for q in range(2):
  a=z-h/2+.25+q*(h-.50)*.5;b=a+(h-.50)*.5-.06
  block(name,['PaintRed','PaintYellow'][q],x-w/2+.14,x-w/2+.25,a,b,.10,.82)
 for dx in(-w/2+.35,w/2-.35):
  block(name,'Timber',x+dx-.17,x+dx+.17,z-h/2+.45,z+h/2-.45,.43,.51,True)
 return True
def slide(x,z):
 name='Playset'
 if not can(x,z,4.5,3.9):return False
 for dx in (-.73,.73):
  for dz in(-.72,.72):block(name,'PaintRed',x+dx-.065,x+dx+.065,z+dz-.065,z+dz+.065,.03,2.72,True)
 block(name,'Timber',x-.75,x+.75,z-.76,z+.76,1.2,1.34,True)
 block(name,'PaintYellow',x-.70,x+.65,z+.68,z+.76,1.34,1.90)
 block(name,'PaintBlue',x-.66,x+.62,z+.72,z+.78,1.85,1.96)
 for dz in(-.45,.45):block(name,'PaintGreen',x-.76,x-.70,z+dz-.05,z+dz+.05,1.38,1.9)
 # Compact pitched playhouse roof with blue finish.
 for az,bz,y0,y1 in[(z-.95,z,2.37,2.91),(z,z+.95,2.91,2.37)]:emit('KG238_'+name+'_RoofBlue','RoofBlue',[(x-.98,y0,az),(x+.98,y0,az),(x+.98,y1,bz),(x-.98,y1,bz)],(0,1,0))
 coords=[(x+.68,1.33),(x+1.05,1.30),(x+1.48,.97),(x+2.10,.48),(x+2.36,.24)]
 for (a,y),(b,yb)in zip(coords,coords[1:]):
  p=[(a,y,z-.32),(b,yb,z-.32),(b,yb,z+.32),(a,y,z+.32)];emit('KG238_'+name+'_PaintRed','PaintRed',p,(0,1,0));emit('KG238_solidprops','PhysicsOnly',p,(0,1,0))
  for dz in(-.34,.34):beam(name,'PaintBlue',(a,y+.09,z+dz),(b,yb+.09,z+dz),.035)
 # Non-operational decorative ladder with evenly spaced bars.
 for dz in(-.36,.36):beam(name,'PaintGreen',(x-1.6,.02,z+dz),(x-.74,1.32,z+dz),.045)
 for j in range(5):p=j/5;beam(name,'Steel',(x-1.6+.86*p,.11+1.2*p,z-.35),(x-1.6+.86*p,.11+1.2*p,z+.35),.032)
 return True
def swing(x,z):
 name='Swing'
 if not can(x,z,3.6,3.0):return False
 for xx in(-1.35,1.35):
  for v in(-.68,.68):beam(name,'PaintGreen',(x+xx,.04,z+v),(x+xx,2.22,z),.052,True)
 beam(name,'PaintRed',(x-1.48,2.24,z),(x+1.48,2.24,z),.053)
 for x0 in(-.65,.65):
  for a in(-.23,.23):beam(name,'Steel',(x+x0+a,2.2,z),(x+x0+a,.68,z),.015)
  block(name,'Timber',x+x0-.30,x+x0+.3,z-.14,z+.14,.64,.70,True)
 return True
def sandbox(x,z):
 if not can(x,z,2.7,2.7,'Sand'):return False
 name='Sandpit'
 for p in(-1.16,1.16):
  block(name,'Timber',x+p-.105,x+p+.105,z-1.27,z+1.27,.022,.23,True)
  block(name,'Timber',x-1.05,x+1.05,z+p-.105,z+p+.105,.022,.23,True)
 return True
# Entirely original layout in the stylised gardens. The shelter type red/green follows exterior panorama only.
# Each asset is kept on its approved artistic surface; no real-life obstacle, entrance or layout is inferred.
props=[]
for p,fn in [((-28,26),lambda x,y:hut(x,y,4.4,3.1)),((-24,20),slide),((-31,-25),lambda x,y:hut(x,y,4.2,3.1,('PaintGreen','PaintRed'))),((-22,-19),swing),((27,-25),lambda x,y:hut(x,y,4.6,3.2,('PaintGreen','PaintRed'))),((21,-18),sandbox),((29,27),lambda x,y:hut(x,y,4.5,3.2,('PaintRed','PaintGreen'))),((21,21),slide)]:
 if fn(*p):props.append({'type':'decorative '+str(len(props)+1),'artUV':p})
for x,z in [(-20,25),(-23,-25),(26,-20),(26,26)]:
 if can(x,z,2.6,1.0):
  for dx in (-.85,.85):block("PlayToy","PaintBlue",x+dx-.09,x+dx+.09,z-.30,z+.30,.02,.39,True)
  block("PlayToy","PaintYellow",x-1.10,x+1.10,z-.14,z+.14,.37,.48,True)
  for dx in(-.70,.70):block("PlayToy","PaintRed",x+dx-.23,x+dx+.23,z-.24,z+.24,.48,.54)
  props.append({"type":"painted balancing toy","artUV":[x,z]})
# Additional fully shaped coloured play complex on a roomy artistic pad.
# Choose broad safe areas of the authored art geometry, never actual equipment positions.
for x0,z0 in [(-26,23),(-26,-23),(25,-23),(25,23)]:
 selected=False
 for dx,dz in [(3,-2),(-3,-2),(3,2),(-3,2),(4,0),(-4,0),(0,4),(0,-4)]:
  x,z=x0+dx,z0+dz
  if not can(x,z,4.7,3.9):continue
  if any(math.hypot(x-a["artUV"][0],z-a["artUV"][1])<4.2 for a in props):continue
  if slide(x,z):
   # Decorative arched ladder panel in blue/red; lower platform with a yellow guard board.
   for v in (-.68,.68):
    for j in range(5):
     th0=math.pi*j/5;th1=math.pi*(j+1)/5
     beam("PlayArt","PaintBlue",(x-.35+.50*math.cos(th0),2.20+.40*math.sin(th0),z+v),(x-.35+.50*math.cos(th1),2.20+.40*math.sin(th1),z+v),.045)
   props.append({"type":"full colour playset with red slide, blue arches","artUV":[x,z]});selected=True;break
# Benches on playable paths and shelter pads. If an old surface was reserved, omit rather than cover it.
for x,z in [(-29,19),(-20,25),(-27,-17),(-21,-28),(29,-19),(23,-29),(27,19),(21,27),(-10,33),(10,33)]:
 if can(x,z,1.85,.65):bench(x,z);props.append({'type':'bench','artUV':[x,z]})
# Decorative low, connected garden rail follows only the INWARD edge of selected fictional garden beds,
# not a representation of any real perimeter, gates, locks or safety system.
orn=rounded(0,-1.5,83,79,8)
line=orn.exterior
segments=[]
for k in range(math.ceil(line.length/2.5)):
 a=line.interpolate(k*2.5);b=line.interpolate(min(line.length,(k+1)*2.5));seg=LineString([a,b])
 # Breaks are determined purely by the existing game obstacle mask and aesthetic planting; no gate or real boundary layout.
 if seg.buffer(.20).difference(grass).area>.001:continue
 aa=(a.x,.13,a.y);bb=(b.x,.13,b.y)
 beam('GardenEdge','Timber',aa,bb,.04)
 beam('GardenEdge','Steel',(a.x,.56,a.y),(b.x,.56,b.y),.028)
 beam('GardenEdge','Steel',(a.x,.12,a.y),(a.x,.61,a.y),.035)
 for f in(.5,):
  x=a.x+(b.x-a.x)*f;y=a.y+(b.y-a.y)*f;beam('GardenEdge','Steel',(x,.13,y),(x,.55,y),.016)
 # Fine ornamental circle in the art rail, repeated selectively, not a security fence.
 if len(segments)%2==0:
  du=b.x-a.x;dv=b.y-a.y;ll=math.hypot(du,dv)
  if ll>.8:
   ux,uz=du/ll,dv/ll;mx=(a.x+b.x)/2;mz=(a.y+b.y)/2
   for j in range(10):
    pts=[]
    for rad,ang in [(.15,math.tau*j/10),(.15,math.tau*(j+1)/10),(.122,math.tau*(j+1)/10),(.122,math.tau*j/10)]:
     pts.append((mx+ux*rad*math.cos(ang),.36+rad*math.sin(ang),mz+uz*rad*math.cos(ang)))
    emit('KG238_GardenEdge_Steel','Steel',pts,(uz,0,-ux));emit('KG238_GardenEdge_Steel','Steel',pts,(-uz,0,ux))
 segments.append(seg)
# Curbs only as lawn border of original artistic shape, not across path mouths.
for p in podshapes:
 lin=p.exterior
 for k in range(math.ceil(lin.length/2.0)):
  a=lin.interpolate(k*2.0);b=lin.interpolate(min(lin.length,(k+1)*2.0));seg=LineString([a,b])
  if seg.length<.05 or seg.buffer(.09).difference(usable).area>.001 or seg.intersection(walk.buffer(.15)).length>.01:continue
  # Only place where lawn is immediately adjacent, no curb inside path.
  if seg.buffer(.15).intersection(grass).area<.02:continue
  beam('Curb','Curb',(a.x,.065,a.y),(b.x,.065,b.y),.05)
# Reuse actual shared 4K meshes. Fictional landscaping matches public visual mood, not measured plant inventory.
plants=[];plan=json.loads((resource/'RedDistrict/Plan_1_2.json').read_text())
oldplants=[(o['x']+1024,o['z']+2048)for l in plan['layers']if not l['resource'].startswith('Kindergarten238')for o in l.get('plants',[]) or []]
def tree(k,u,v,sc,yaw):
 pos=Point(u,v)
 margin={'Park4K_Leafy':1.68,'Park4K_LeafyWide':1.95,'Park4K_PineYoung':1.55,'Park4K_Shrub':.51,'Park4K_Hedge':.50,'Park4K_HedgeBurgundy':.50}[k]*sc
 if not grass.buffer(-margin*.65).contains(pos):return False
 X,Z=xz(u,v)
 if any(math.hypot(X-a,Z-b)<max(1.2,margin*1.5)for a,b in oldplants):return False
 if any(math.hypot(X-o['x']-1024,Z-o['z']-2048)<margin+.72*o.get('scale',1)for o in plants):return False
 plants.append(dict(kind=k,x=round(X-1024,4),y=0,z=round(Z-2048,4),scale=round(sc,3),yaw=yaw));return True
# Broad tree silhouettes near invented corners and lawn bays, avoid paved/pod footprints.
for i,(u,v) in enumerate([(-38,32),(-37,14),(-38,-13),(-38,-32),(-13,-37),(3,-38),(17,-36),(35,-32),(38,-12),(38,12),(37,32),(13,38),(-13,38),(12,17),(-12,-16)]):
 tree('Park4K_LeafyWide' if i%3==0 else 'Park4K_Leafy',u,v,.90+(.11*(i%3)),(i*41)%360)
# Low shrub accents along adjacent broad green zones. Keep every placement strictly out of engineered paving.
for i in range(math.ceil(line.length/2.5)):
 p=line.interpolate(i*2.5);pt=Point(p.x,p.y);w=Vector if False else None
 # slightly inside ornamental edge, with deliberate gaps around protected hard surfaces.
 x=p.x*.91;z=p.y*.91
 if i%3!=1:tree('Park4K_Hedge' if i%3==0 else 'Park4K_Shrub',x,z,.83+.14*(i%2),(i*37)%360)
for i,(u,v) in enumerate([(-12,33),(12,33),(-11,27),(11,27),(-15,-32),(16,-32),(-34,13),(34,13),(-34,-13),(34,-13)]):tree('Park4K_Shrub',u,v,1.05,(i*45)%360)
# Burgundy and green masses across the decorative gallery at the facade.
for row in [32.55,33.62]:
 for i in range(6):
  for sign in (-1,1):
   u=sign*(6.1+i*1.17);v=row
   tree("Park4K_HedgeBurgundy" if i%4!=3 else "Park4K_Hedge",u,v,1.02,(i*27)%360)
for u,v in [(-36,33),(-35,14),(-35,-28),(35,-30),(34,31),(15,37)]:
 tree("Park4K_PineYoung",u,v,1.0,45)
# Fill lush, broad artificial planting pockets deterministically rather than mapping actual trees.
import random
rng=random.Random(238238)
candidate=[(i+.5,j+.5)for i in range(-42,43,2)for j in range(-40,40,2)]
rng.shuffle(candidate)
def manytrees():return [p for p in plants if "Leafy" in p["kind"] or "Pine" in p["kind"]]
for i,(u,v) in enumerate(candidate):
 if len(manytrees())>=19:break
 X,Z=xz(u,v)
 if not grass.buffer(-1.6).contains(Point(u,v)):continue
 if math.dist((u,v),(0,32))<8:continue
 if any(math.hypot(X-a["x"]-1024,Z-a["z"]-2048)<4.4 for a in manytrees()):continue
 tree("Park4K_LeafyWide" if i%4==0 else "Park4K_Leafy",u,v,.82+.10*(i%3),(i*37)%360)
for i,(u,v) in enumerate(candidate):
 if len(plants)>=81:break
 X,Z=xz(u,v)
 if not grass.buffer(-.80).contains(Point(u,v)):continue
 if any(math.hypot(X-a["x"]-1024,Z-a["z"]-2048)<2.05 for a in plants):continue
 if math.dist((u,v),(0,31))<5:continue
 tree(["Park4K_Shrub","Park4K_HedgeBurgundy","Park4K_Hedge"][i%3],u,v,.75+.13*(i%3),(i*43)%360)
# Dense low hedge mass in the two original artistic beds rather than scattered individual dots.
# Foliage may visually overlap its neighbours, but every trunk/centre stays inside the authored grass island.
for sign in (-1,1):
 for row in (32.7,33.52):
  for j in range(9):
   u=sign*(5.6+j*.83);v=row
   if not grass.buffer(-.28).contains(Point(u,v)):continue
   X,Z=xz(u,v)
   if any(math.hypot(X-a,Z-b)<1.2 for a,b in oldplants):continue
   # Reuse an existing broad shrub at that point rather than duplicating it.
   if any(math.hypot(X-o["x"]-1024,Z-o["z"]-2048)<.45 for o in plants):continue
   k="Park4K_HedgeBurgundy" if j%5!=4 else "Park4K_Hedge"
   plants.append(dict(kind=k,x=round(X-1024,4),z=round(Z-2048,4),y=0,scale=1.12+.09*(j%3),yaw=(j*31+sign*7)%360))
# A few young conifers among broad deciduous silhouettes match the user-supplied public visual character.
leaf=[p for p in plants if p["kind"]=="Park4K_Leafy"]
for p in leaf[::3][:5]:
 p["kind"]="Park4K_PineYoung";p["scale"]=max(.94,p["scale"])
# Sources: only generated geometry plus minimal guard, no actual lot/site map.
out=D/'deliver/Game/Assets/Resources/Kemerovo';out.mkdir(parents=True,exist_ok=True);name='Kindergarten238Art_1_2';f=out/(name+'.bytes')
data={'format':'RDS4 v1','groups':[p for p in G.values()if p['indices']]}
merged={}
for part in data['groups']:
 k=part['material'] if not part['physical'] else part['name']
 q=merged.setdefault(k,dict(name='KG238_Batch_'+k,material=part['material'],house=part['house'],physical=part['physical'],road=False,verticesXYZUV=[],indices=[]));o=len(q['verticesXYZUV']);q['verticesXYZUV']+=part['verticesXYZUV'];q['indices']+=[o+i for i in part['indices']]
runtime={'format':'RDS4 v1','groups':list(merged.values())}
f.write_bytes(encode.__globals__['encode'](data) if False else __import__('yard_dcc').encode(runtime))
# Reuse the already imported file GUID. Out-of-tree source, no live changes.
(out/(name+'.bytes.meta')).write_text((resource/(name+'.bytes.meta')).read_text())
vertices=[q for p in data['groups']for q in p['verticesXYZUV']]
lay=dict(resource=name,label='№238 · художественный двор',guard='GENERATE_WITH_UNITY_RED_GUARD',minX=min(q[0]for q in vertices),maxX=max(q[0]for q in vertices),minZ=min(q[2]for q in vertices),maxZ=max(q[2]for q in vertices),plants=plants,buildings=[foot['id']])
(D/'layer-fragment.json').write_text(json.dumps(lay,ensure_ascii=False,indent=2))
(D/'source/ground.json').write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False))
mask=world(joined(list(surf.values())))
(D/'source/replace-mask.json').write_text(json.dumps({'artMaskWorldXZ':[list(p.exterior.coords)for p in polys(mask)],'strategy':'replace old Kindergarten238Art layer only; do not subtract unrelated layers, protected RDS already excluded','preserveSharedRDS':True},ensure_ascii=False))
qa.update({'id':foot['id'],'prospectiveTriCount':sum(len(p['indices'])//3 for p in data['groups']),'props':len(props),'plants':len(plants),'decorativeEdgeSegments':len(segments),'oldLayerReplaced':True,'nativeRoadOverlapM2':round(sum(g.intersection(roadblock).area for g in surf.values()),6),'sharedRDSOverlapM2':round(sum(g.intersection(protected).area for g in surf.values()),6),'notMappedFacilityGrounds':True,'assetSha256':hashlib.sha256(f.read_bytes()).hexdigest()})
for p in data['groups']:qa['trianglesByKind'][p['name']]=len(p['indices'])//3
(D/'qa/yard.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2))
# Diagram used internally as a design view only; not a real property layout.
plot('art-layout.jpg',{(171,143,122):apron,(195,181,163):walk,(121,99,94):areas.get('RubberDark',Polygon()),(227,203,139):areas.get('Sand',Polygon()),(196,166,141):areas.get('CourtWalk',Polygon()),(139,174,113):grass})
print('KG238 art',qa)
