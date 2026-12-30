from pathlib import Path
p=Path(__file__).parent/'landscape.py';s=p.read_text()
s=s.replace("'Entry' if n==1 else 'CourtWalk'","'KG238Paving' if n in (1,2,4) else 'CourtWalk'")
s=s.replace("add('CourtWalk' if name!='Front' else 'Entry',area)","add('Asphalt' if name in ('CourtsRest','WestGarden') else ('KG238Paving' if name=='Front' else 'CourtWalk'),area)")
# Explicit ornamental bright flower rows in authored art gardens. Not measured planting positions.
s=s.replace("# Plan materials disjoint in every tile",'''# Public photographs supplied by Artem confirm orange flower rows. These artistic flower ribbons run only through our
# new landscape areas, not along any real access/security line. Shared original 4K atlas, no imported photos.
flowerSites=[]
for points in [[(351,414.5),(363,412.0),(382,413.3),(404,413.2),(412,414.4)],[(389,503.8),(405,505.2),(423,505.15),(444,505.1),(457,504.8)],[(408,574.5),(423,575.0),(434,575.8)]]:
 bg=clean(project(LineString(points).buffer(.79,cap_style=1,join_style=1,quad_segs=5)).intersection(land.buffer(-.3)))
 for f in polys(bg):
  if f.area<4:continue
  add('Soil',f);flowerSites.append(f)
  add('Curb',clean(f.boundary.buffer(.09,cap_style=2,join_style=1).intersection(use)))
# Plan materials disjoint in every tile''')
s=s.replace("['Curb','Soil','Entry','CourtWalk','Grass']","['Curb','Soil','KG238Paving','CourtWalk','Asphalt','Grass']")
s=s.replace("tree=kind in ('Park4K_Leafy','Park4K_LeafyWide')","tree=kind in ('Park4K_Leafy','Park4K_LeafyWide','Park4K_PineYoung','Park4K_PineTall')")
s=s.replace("# Low hedges and shrub clusters",'''# Coherent larger grove compositions in the remaining open art landscape. Public-wide views confirm pines
# and leafy crowns; geometry is an original stylized grouping, not a reconstruction of actual positions.
groves=[
 ('PineGroveArt',rect(531,417,569,467),True),
 ('OuterMixedArt',rect(334,420,368,491),False),
 ('SportGroveArt',rect(472,486,509,532),True),
 ('SportWestArt',rect(365,518,378,580),False),
 ('SportEastArt',rect(480,533,510,592),False),
 ('NorthLawnArt',rect(376,398,524,417),True)]
hard=union([surf[k]for k in ('Curb','Soil','KG238Paving','CourtWalk','Asphalt')if k in surf])
for name,g,pine in groves:
 q=clean(g.intersection(land).difference(hard.buffer(1.35)).buffer(-1.0))
 if q.is_empty:continue
 pts=[]
 minx,minz,maxx,maxz=q.bounds
 for x in np.arange(minx+.6,maxx,2.4):
  for z in np.arange(minz+.9,maxz,2.4):
   pt=Point(x,z)
   if q.covers(pt)and wall.distance(pt)>3.5 and reserve.distance(pt)>3.0 and all(math.dist((x,z),p)>5.0 for p in treePositions):pts.append((x,z))
 target=min(12,max(2,int(q.area/35)))
 for j in range(target):
  if not pts or len(treePositions)>=48:break
  xy=max(pts,key=lambda p:min(min([math.dist(p,t)for t in treePositions],default=20),q.boundary.distance(Point(p))*2.0))
  kind=('Park4K_PineTall' if j%3!=2 else 'Park4K_PineYoung')if pine and j%4!=3 else ('Park4K_LeafyWide' if j%2==0 else 'Park4K_Leafy')
  sc=.90+.11*(j%3);addPlant(xy,kind,sc,name,'Public exterior reference confirms mixed pines and broadleaf silhouette; art grove arrangement, no exact site tree map')
  pts=[p for p in pts if math.dist(p,xy)>5.5]
# Low hedges and shrub clusters''')
s=s.replace("for zone,b in bedSites:\n q=clean(b.intersection(surf['Soil']).buffer(-.3,quad_segs=3))","for zone,b in bedSites:\n q=clean(b.intersection(surf['Soil']).difference(union(flowerSites).buffer(.35)).buffer(-.3,quad_segs=3))")
s=s.replace("surf.get('Entry',Polygon())","surf.get('KG238Paving',Polygon())")
s=s.replace("h={'Curb':.12,'Soil':.066,'Entry':.074,'CourtWalk':.074,'Grass':.054}","h={'Curb':.12,'Soil':.066,'KG238Paving':.074,'CourtWalk':.074,'Asphalt':.071,'Grass':.054}")
s=s.replace("top(k,p,h[k])\n if k in ('Entry','CourtWalk','Curb')","top('SchoolGardenCurb' if k=='Curb'else k,p,h[k])\n if k in ('KG238Paving','CourtWalk','Asphalt','Curb')")
s=s.replace("],'Curb',False,'GardenCurbSide'","],'SchoolGardenCurb',False,'GardenCurbSide'") if False else s
s=s.replace("v[2]],'Curb',False,'GardenCurbSide'","v[2]],'SchoolGardenCurb',False,'GardenCurbSide'").replace("v[3]],'Curb',False,'GardenCurbSide'","v[3]],'SchoolGardenCurb',False,'GardenCurbSide'")
s=s.replace("surf['CourtWalk'].union(surf['Entry'])","surf['CourtWalk'].union(surf['KG238Paving'])")
# Add orange flower clumps using actual 4K alpha atlas. Card UV per corner, merged by cell.
a=s.index("def packS(s):")
s=s[:a]+'''# Flowers: reusable texture cards with true 4096² atlas. Explicit atlas UVs, no duplicated texture per bed.
# Crossed staggered quads render leafy clumps with orange blossoms from near-ground; no physical meshes.
def emitFlower(verts,uvs):
 avg=np.mean(verts,axis=0);cell=tuple(map(int,avg[[0,2]]//1024));s=tuple(map(int,(avg[[0,2]]-np.multiply(cell,1024))//64))
 v,ii,d=mesh[(cell,'SchoolMarigold',f'MarigoldBed_{s[0]}_{s[1]}',0)]
 for p,uv in zip(verts,uvs):
  a=(round(p[0]-1024*cell[0],4),round(p[1],4),round(p[2]-1024*cell[1],4),float(uv[0]),float(uv[1]))
  if a not in d:d[a]=len(v);v.append(a)
  ii.append(d[a])
flowerCount=0
for site in flowerSites:
 q=clean(site.intersection(surf['Soil']).buffer(-.18))
 for w in polys(q):
  if w.area<1:continue
  minx,minz,maxx,maxz=w.bounds
  for x in np.arange(minx+.18,maxx,.48):
   for z in np.arange(minz+.14,maxz,.51):
    pt=Point(x,z)
    if flowerCount>=320:break
    if not w.covers(pt) or any(math.dist((x,z),p['worldXZ'])<.55 for p in plants):continue
    tile=(flowerCount*3)%4;u0=(tile%2)*.5+.007;u1=u0+.486;v0=(1-tile//2)*.5+.007;v1=v0+.486
    height=.27+.035*(flowerCount%5);width=.49+.038*(flowerCount%4);theta=(flowerCount*37%180)*math.pi/180
    for az in (theta,theta+math.pi/2):
     v=np.array([math.cos(az),math.sin(az)])*width/2.;ca=np.array([x,z])-v;cb=np.array([x,z])+v
     a=(ca[0],.065,ca[1]);b=(cb[0],.065,cb[1]);c=(cb[0],.065+height,cb[1]);d=(ca[0],.065+height,ca[1])
     emitFlower([a,b,c],[(u0,v0),(u1,v0),(u1,v1)]);emitFlower([a,c,d],[(u0,v0),(u1,v1),(u0,v1)])
    flowerCount+=1
''' + s[a:]
s=s.replace("'railLengthM':round(sum(math.dist(p,q)for p,q in fenceSegments),1)","'railLengthM':round(sum(math.dist(p,q)for p,q in fenceSegments),1),'marigoldClumps':flowerCount")
s=s.replace("'Entry':'Kemerovo/ApprovedWalks/Entry'","'KG238Paving':'Kemerovo/ApprovedWalks/KG238Paving','SchoolGardenCurb':'Kemerovo/SchoolSports/SchoolGardenCurb','SchoolMarigold':'Kemerovo/SchoolSports/SchoolMarigold'")
p.write_text(s)
