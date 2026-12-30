"""Purely fictional landscape composition on pre-existing game artwork and vacant game lawn.
No observed real-tree coordinates, real site routes, enclosure, gates, locks, or access geometry.
"""
from green_context import *
from shapely.ops import nearest_points
from shapely import prepare
from shapely.affinity import rotate,scale as stretch
from collections import defaultdict,Counter
rng=np.random.default_rng(63202)
# Existing plants never move, grow, or disappear. Add only a measured budget of mature 4K pool plants.
oldpos=np.array([p for p,k,s in allplants]);oldtree=np.array([p for p,k,s in allplants if 'Leafy'in k or 'Pine'in k]);new=[];newtree=[]
prepare(PLANT);prepare(BARE);plantBoundary=PLANT.boundary
def tree(p):return any(math.dist(p,q)<4.45 for q in newtree)
def plant(p,kind,sc,yaw,why):
 p=np.array(p,dtype=float);cell=tuple(map(int,p//1024));assert cell in plans
 q=Point(*p);assert (PLANT.covers(q) if 'Leafy'in kind or 'Pine'in kind else BARE.covers(q));assert np.min(np.linalg.norm(oldpos-p,axis=1))>.74 and all(math.dist(p,x['worldXZ'])>.74 for x in new)
 rec={'id':f'School36GreenArt_R6_{len(new):03d}','kind':kind,'worldXZ':p.tolist(),'cell':cell,'x':float(p[0]-1024*cell[0]),'y':0.0,'z':float(p[1]-1024*cell[1]),'yaw':float(yaw),'scale':float(sc),'witness':why};new.append(rec)
 if 'Leafy'in kind or 'Pine'in kind:newtree.append(tuple(p))
 return rec
# Coherent, deliberate grove clusters around the fictional open artwork rather than sprinkling a grid of trees.
plantland=PLANT.buffer(-.78,quad_segs=3);prepare(plantland)
minx,minz,maxx,maxz=plantland.bounds;P=[]
for x in np.arange(minx+.36,maxx,2.1):
 for z in np.arange(minz+.61,maxz,2.1):
  p=np.array([x,z]);q=Point(*p)
  if not plantland.covers(q):continue
  dist=float(np.min(np.linalg.norm(oldtree-p,axis=1)))
  if dist<4.8 or np.min(np.linalg.norm(oldpos-p,axis=1))<1.6:continue
  # Prefer vivid open grass near existing planted art vistas, not the inner narrow recesses or game road edges.
  clr=plantBoundary.distance(q);score=min(clr,3.8)*1.25+min(dist,15)*.6
  if clr<1.55:continue
  P.append((p,score))
seeds=[];cluster_meta=[]
for g in range(10):
 a=[(p,sc)for p,sc in P if not tree(p)and all(math.dist(p,s)>15 for s in seeds)]
 if not a:break
 # Distinct clustered anchor in a different visual zone; choose larger open pocket first.
 p=max(a,key=lambda v:v[1]+(min([math.dist(v[0],s)for s in seeds],default=20)/10))[0];seeds.append(tuple(p));cluster=[]
 # Alternate the public visual palette (mature broadleaf & pine) at natural varied scales.
 variants=['Park4K_LeafyWide','Park4K_PineTall','Park4K_Leafy'] if g%3!=1 else ['Park4K_PineTall','Park4K_LeafyWide','Park4K_PineYoung']
 def addtree(q,j):
  r=plant(q,variants[j%3],(1.38 if j==0 else 1.14)+.13*((g+j)%3),rng.uniform(0,360),'Invented game grove: mature deciduous and pine silhouette from supplied general exterior style; not a mapped tree position.');cluster.append(r['id'])
 addtree(p,0)
 for j in (1,2):
  c=[(q,sc)for q,sc in P if 4.55<math.dist(q,p)<8.6 and not tree(q)and min(math.dist(q,s)for s in seeds)>=4.5]
  if not c:break
  q=max(c,key=lambda v:v[1]-.65*abs(math.dist(v[0],p)-5.9))[0];addtree(q,j)
  if len(newtree)>=26:break
 cluster_meta.append({'cluster':g,'numTrees':len(cluster),'ids':cluster})
 if len(newtree)>=26:break
print('R6 grove trees',len(newtree),flush=True)
# Short decorative seam fillets ONLY between near-adjacent already-authored art pavings;
# no new route design, no real access. Keep entirely off existing old ground/RDS/roads.
PG=union([geom(r,cell)for cell,(_,_,parts) in landscape.items()for r in parts if r['mat']in ('KG238Paving','CourtWalk','Asphalt')]);ps=[p for p in polys(PG.buffer(.008).buffer(-.008))if p.area>12]
validSeam=FRAME.difference(union([U,guard,FG.buffer(.7),BG.buffer(.15),FL.buffer(.4)]));validSeamMargin=validSeam.buffer(.002);seams=[]
for j,a in enumerate(ps):
 for b in ps[j+1:]:
  dis=a.distance(b)
  if not .35<dis<1.65:continue
  x,y=nearest_points(a,b);m=np.mean([x.coords[0],y.coords[0]],axis=0);p=Point(*m)
  if ca.school.distance(p)<3.5 or FG.distance(p)<1.9:continue
  fg=LineString([x,y]).buffer(.76,cap_style=1,quad_segs=5).difference(U)
  if fg.area<1.0 or fg.area>5.5 or not validSeamMargin.covers(fg)or fg.distance(union(seams))<2:continue
  if any(fg.distance(Point(*r['worldXZ']))<1.3 for r in new):continue
  # Existing neighbouring surfaces touch this little artistic inlay. Not used to infer access.
  if fg.distance(a)>.015 or fg.distance(b)>.015:continue
  seams.append(fg)
  if len(seams)>=3:break
 if len(seams)>=3:break
# Landscaped islands formed along existing artwork, not around an actual perimeter.
# Intentionally more planting mass in broad visual zones, rather than tiny random shrubs on hard surfaces.
rootmask=union([Point(*p).buffer(.75 if not ('Leafy'in k or 'Pine'in k) else 1.25)for p,k,s in allplants]+[Point(*p).buffer(1.45)for p in newtree]);bedSpace=BARE.buffer(-.13,quad_segs=4).difference(rootmask.buffer(.2)).difference(union(seams).buffer(.3))
nearArt=PG.buffer(8).difference(PG.buffer(.7));bedSpace=bedSpace.intersection(nearArt).buffer(0);prepare(bedSpace);bedBoundary=bedSpace.boundary
beds=[];bedMeta=[];bedCandidates=[]
if not bedSpace.is_empty:
 a0,b0,a1,b1=bedSpace.bounds
 for x in np.arange(a0+.35,a1,2.2):
  for z in np.arange(b0+.75,b1,2.2):
   p=Point(x,z)
   if not bedSpace.covers(p)or bedBoundary.distance(p)<1.05:continue
   dist=PG.distance(p);target=nearest_points(p,PG)[1];dp=np.array(p.coords[0])-np.array(target.coords[0]);L=np.linalg.norm(dp)
   if L<.65:continue
   tangent=np.array([-dp[1],dp[0]])/L;center=np.array([x,z]);length=3.0+1.4*min(1.0,bedBoundary.distance(p)/3.2);halfwidth=1.03+.16*(int(x+z)%3)
   g=LineString([center-tangent*length*.5,center+tangent*length*.5]).buffer(halfwidth,quad_segs=6,cap_style=1)
   if bedSpace.covers(g)and 7<g.area<21:bedCandidates.append((center,tangent,g,bedBoundary.distance(p)))
# Nearby existing wide terraces get (limited) grouped islands. Avoid any repeat along actual facility boundary.
for j in range(13):
 cc=[q for q in bedCandidates if all(q[2].distance(b)>4.4 for b in beds)]
 if not cc:break
 cand=max(cc,key=lambda q:q[2].area+min([q[2].distance(b)for b in beds],default=25)*.37+q[3]*.4)
 center,tangent,g,_=cand;beds.append(g);bedMeta.append({'center':center,'tangent':tangent,'shape':g})
# Keep every added plant purposeful; 2/3 lush shrubs per bed, and a short composition of orange marigolds.
flowersPlaced=[]
for j,rec in enumerate(bedMeta):
 c,t,g=rec['center'],rec['tangent'],rec['shape'];n=np.array([-t[1],t[0]]);picks=[]
 for i,dx in enumerate([-1.15,1.15,0.]):
  if i==2 and j%2==0:continue
  p=c+t*dx+n*(.25 if i==2 else .0)
  if not g.buffer(-.36).covers(Point(*p))or np.min(np.linalg.norm(oldpos-p,axis=1))<.8 or any(math.dist(p,x['worldXZ'])<.92 for x in new):continue
  kind='Park4K_HedgeBurgundy' if (j+i)%7==0 else ('Park4K_Hedge' if i==2 else 'Park4K_Shrub')
  plant(p,kind,.95+.12*((i+j)%3),rng.uniform(0,360),'Invented rounded garden island: established green/burgundy 4K shrubs, exterior color/style reference only.');picks.append(p)
 q=g.buffer(-.19)
 for s in (-1,1):
  for dx in [-1.6,-1.03,-.46,.11,.68,1.25,1.72]:
   p=c+t*dx+n*s*.67
   if not q.covers(Point(*p))or any(math.dist(p,z['worldXZ'])<.73 for z in new)or any(math.dist(p,z)<.36 for z in flowersPlaced):continue
   flowersPlaced.append(tuple(p))
print('R6 beds/shrubs/flowers',len(beds),len(new)-len(newtree),len(flowersPlaced),flush=True)
assert len(newtree)>=18 and len(beds)>=6,('art budget insufficient',len(newtree),len(beds))
# New lawn material is existing shared Park Druzhby natural turf, in large free game-art pockets only.
# Keep old visual surfaces exact; don't lay one mesh over the whole scene. Smooth only visually vacant patches.
safe=FRAME.difference(union([U,guard.buffer(.005)]));BEDS=union(beds).intersection(safe);SEAM=union(seams).intersection(safe)
L=union([p.buffer(-.11,quad_segs=4).buffer(.11,quad_segs=4).intersection(p)for p in polys(BARE)if p.area>30]).difference(BEDS).difference(SEAM).buffer(0).intersection(safe)
RIM=union([g.difference(g.buffer(-.14,quad_segs=4))for g in beds]).intersection(safe);SOIL=BEDS.difference(RIM)
# Rounded boolean masks often contain microscopic arc vertices. Retain the broad lawn composition,
# but shrink the final boundary conservatively before simplification, so the cheaper mesh stays entirely in vacant game art.
L0=L
for inset,tol in [(.20,.115),(.32,.18),(.46,.26)]:
 small=L0.buffer(-inset,quad_segs=2).simplify(tol,preserve_topology=True)
 trial=union([p for p in polys(small)if p.area>5.0])
 count=sum(len(p.exterior.coords)+sum(len(h.coords)for h in p.interiors)for p in polys(trial))
 if count<3800 and trial.intersection(U).area<.00001 and trial.intersection(guard).area<.00001 and trial.intersection(BEDS.union(SEAM)).area<.00001:
  L=trial;print('R6 optimized lawn vertices',count,'area',round(L.area),'inset',inset,flush=True);break
else:raise AssertionError(('unable to simplify vacant art lawn',count))
assert L.area>L0.area*.7

# Exact existing art and empty game ground guard: all new visual pieces are disjoint, no change to physical or old surfaces.
parts_for_mat={'FriendshipTurf':(L,.049),'Soil':(SOIL,.066),'SchoolGardenCurb':(RIM,.108),'KG238Paving':(SEAM,.074)}
vis_union=union([g for g,y in parts_for_mat.values()]);oldOverlap=vis_union.intersection(U).area;guardOverlap=vis_union.intersection(guard).area
print("R6 new shapes",{k:round(g.area,2)for k,(g,y) in parts_for_mat.items()},flush=True)
assert oldOverlap<.00001 and guardOverlap<.00001,(oldOverlap,guardOverlap)
for i,(na,(a,ha))in enumerate(parts_for_mat.items()):
 for nb,(b,hb)in list(parts_for_mat.items())[i+1:]:assert a.intersection(b).area<1e-6,(na,nb,a.intersection(b).area)
# Batch by tile+64m sectors; source surfaces retain correct world-scale UVs and upward normals.
blocks=defaultdict(list);metrics=defaultdict(list);cov_all=[]
for cell in plans:
 cx,cz=cell
 for mat,(shape,y) in parts_for_mat.items():
  if shape.is_empty:continue
  q=shape.intersection(box(1024*cx,1024*cz,1024*(cx+1),1024*(cz+1)))
  if q.is_empty:continue
  x0,z0,x1,z1=q.bounds
  for ix in range(int((x0-1024*cx)//64),int((x1-1024*cx)//64)+1):
   for iz in range(int((z0-1024*cz)//64),int((z1-1024*cz)//64)+1):
    g=q.intersection(box(1024*cx+ix*64,1024*cz+iz*64,1024*cx+(ix+1)*64,1024*cz+(iz+1)*64));name=f'GreenArt_{mat}_{ix:02d}_{iz:02d}'
    if g.area<.000001:continue
    block,cov,n=emit_top(name,mat,g,y,cell);assert block or g.area<.00001
    if not block:continue
    err=g.symmetric_difference(cov).area;assert err<.06,(cell,name,err)
    blocks[cell].append(block);metrics[cell].append({'name':name,'mat':mat,'triangles':n,'m2':cov.area,'errorM2':err});cov_all.append(cov)
# Low curb skirts, with solid-looking red-brown sides without creating physical obstructions or duplicate tops.
mesh=defaultdict(lambda:[[],[],{}]);defemit=lambda *x:None
def emit_tri(cell,name,mat,tr,uvs=None):
 v,ids,seen=mesh[(cell,name,mat)];off=np.array(cell)*1024
 for i,p in enumerate(tr):
  x,y,z=map(float,p);u,w=(x/4,z/4)if uvs is None else uvs[i];a=(round(x-off[0],5),round(y,5),round(z-off[1],5),u,w)
  if a not in seen:seen[a]=len(v);v.append(a)
  ids.append(seen[a])
for g in beds:
 for ring in [g.exterior,g.buffer(-.14).exterior]:
  for a,b in zip(ring.coords,list(ring.coords)[1:]):
   if math.dist(a,b)<.012:continue
   cell=tuple(map(int,np.mean([a,b],axis=0)//1024));# bed capsules are kept within one game chunk; skip vanishing seam faces
   if any(tuple(map(int,np.array(p)//1024))!=cell for p in (a,b)):continue
   sx,sz=tuple(map(int,(np.mean([a,b],axis=0)-np.array(cell)*1024)//64));name=f'GreenArt_CurbSide_{sx:02d}_{sz:02d}'
   vs=[(a[0],.044,a[1]),(a[0],.108,a[1]),(b[0],.108,b[1]),(b[0],.044,b[1])]
   emit_tri(cell,name,'SchoolGardenCurb',[vs[0],vs[1],vs[2]]);emit_tri(cell,name,'SchoolGardenCurb',[vs[0],vs[2],vs[3]])
for j,(x,z) in enumerate(flowersPlaced):
 cell=tuple(map(int,np.array([x,z])//1024));sx,sz=tuple(map(int,(np.array([x,z])-np.array(cell)*1024)//64));name=f'GreenArt_Marigold_{sx:02d}_{sz:02d}'
 tile=j%4;u0=(tile%2)*.5+.007;u1=u0+.486;v0=(1-tile//2)*.5+.007;v1=v0+.486;w=.46+.034*(j%4);h=.27+.026*(j%4);theta=(j*37%180)*math.pi/180
 for angle in (theta,theta+math.pi/2):
  t=np.array([math.cos(angle),math.sin(angle)])*w/2.;a=np.array([x,z])-t;b=np.array([x,z])+t;v=[(a[0],.065,a[1]),(b[0],.065,b[1]),(b[0],.065+h,b[1]),(a[0],.065+h,a[1])]
  if any(tuple(map(int,np.array([q[0],q[2]])//1024))!=cell for q in v):continue
  emit_tri(cell,name,'SchoolMarigold',[v[0],v[1],v[2]],[(u0,v0),(u1,v0),(u1,v1)]);emit_tri(cell,name,'SchoolMarigold',[v[0],v[2],v[3]],[(u0,v0),(u1,v1),(u0,v1)])
for (cell,name,mat),(v,ids,_)in mesh.items():
 i=np.asarray(ids,dtype=np.uint32).reshape(-1,3);vv=np.asarray(v,dtype=np.float32);tr=vv[i,:3].astype(float);norm=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1);i=i[norm>8e-8]
 if not len(i):continue
 blocks[cell].append(pack(name,mat,v,i));metrics[cell].append({'name':name,'mat':mat,'triangles':len(i),'m2':0,'verticalOrnament':True})
files=[]
for cell in sorted(blocks):
 q=encode(blocks[cell]);d=parse(q);assert len(d)<=400 and sum(len(r['ii'])for r in d if r['mat']=='FriendshipTurf')<7000 and all(not r['solid']and not r['road']for r in d)
 for m in d:
  assert m['v'][:,[0,2]].min()>=-.0001 and m['v'][:,[0,2]].max()<=1024.0001 and np.isfinite(m['v']).all()
  tt=m['v'][m['ii'],:3].astype(float);cross=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);assert np.min(np.linalg.norm(cross,axis=1))>7.9e-8
  if m['mat'] not in ('SchoolMarigold',)and not 'CurbSide'in m['name']:assert (cross[:,1]>7.9e-8).all()
 pp=[r for r in new if tuple(r['cell'])==cell];vv=np.vstack([m['v'][:,[0,2]]for m in d]+[np.asarray([[r['x'],r['z']]for r in pp]).reshape(-1,2)]);name='School36GreenArt_%d_%d.bytes'%cell;ss=save('green-art/'+name,q)
 files.append({'file':name,'cell':cell,'sha256':ss,'boundsLocalXZ':[vv.min(0).tolist(),vv.max(0).tolist()],'parts':metrics[cell],'visualTriangles':sum(len(z['ii'])for z in d),'plants':pp,'plantCount':len(pp)})
# One-cell/plant invariants, no R5 layer modifications or actual route mapping.
assert len(new)==sum(f['plantCount']for f in files);pdist=min(np.min(np.linalg.norm(oldpos-np.array(p['worldXZ']),axis=1))for p in new);assert pdist>.74
nearTreeMin=min(np.min(np.linalg.norm(oldtree-np.array(p),axis=1))for p in newtree);assert nearTreeMin>=4.8-1e-6
cov=union(cov_all);newError=vis_union.symmetric_difference(cov).area;assert newError<.25;assert cov.intersection(U).area<.02 and cov.intersection(guard).area<.02
# Public game-art witnesses only: choose broad existing terrace view toward a bed, not a real door or access.
views=[]
for r in bedMeta[:4]:
 c,t,g=r['center'],r['tangent'],r['shape'];n=np.array([-t[1],t[0]]);a,b=(c+n*8,c-n*8)
 safe=PG.buffer(-.6);desired=a if PG.distance(Point(*a))<=PG.distance(Point(*b))else b
 if safe.is_empty:continue
 eye=np.array(nearest_points(Point(*desired),safe)[1].coords[0]);d0=math.dist(eye,c)
 if d0<3.2 or d0>18:continue
 views.append({'key':f'green-art-eye-{len(views)}','eye':[float(eye[0]),1.68,float(eye[1])],'target':[float(c[0]),.80,float(c[1])],'fov':58})
meta={'schema':'GameArtGreenR6/1','sourcePlanSHA':{str(k):sha((R5/('RedDistrict/Plan_%d_%d.json'%k)).read_bytes())for k in plans},'sourceLayerSHA':{str(c):sha(v[1])for c,v in landscape.items()},'files':files,'artOnly':True,'noRealSiteLayoutOrAccess':True,'renderOnly':True,'disableNewPlantColliders':True,'oldPlantsUnchanged':True,'numNewTrees':len(newtree),'numNewShrubs':len(new)-len(newtree),'newPlantTypes':dict(Counter(p['kind']for p in new)),'artGroves':cluster_meta,'gardenIslands':len(beds),'orangeClumps':len(flowersPlaced),'minorDecorativeSeams':len(seams),'newSurfaceByMaterialM2':{k:g.area for k,(g,y) in parts_for_mat.items()},'oldVisualOverlapM2':oldOverlap,'protectedGameOverlapM2':guardOverlap,'coverageReadbackErrorM2':newError,'minRootDistanceToPreviousPlantM':pdist,'minTreeDistanceToPriorTreeM':nearTreeMin,'newTextures':0,'cameras':views}
jwrite('green-art/manifest.json',meta);jwrite('green-art/cameras.json',{'views':views});jwrite('green-art/placements.json',{'placements':new});print({k:v for k,v in meta.items()if k not in ('files','artGroves','cameras')});print([(f['file'],f['sha256'],f['visualTriangles'],f['plantCount'],len(f['parts']))for f in files]);print('views',views)
