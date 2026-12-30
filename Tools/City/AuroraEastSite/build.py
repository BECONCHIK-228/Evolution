"""Generate native stage & plan. Usage: python build.py ROOT_CHECKOUT OUTPUT_PACKAGE [QA_DIR]
Dependencies: python 3.11+, shapely>=2.1, Pillow. Never writes to the input checkout."""
import sys,json,math,struct,hashlib,uuid,datetime
from collections import defaultdict,Counter
from pathlib import Path
from shapely import constrained_delaunay_triangles,set_precision,make_valid
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union as U,nearest_points
from PIL import Image,ImageDraw
from kmc import *
from plan import *
HERE=Path(__file__).parent
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();QA=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else OUT/'qa'
if ROOT==OUT or ROOT in OUT.parents or ROOT in QA.parents:raise SystemExit('Generate in isolated output, not the live checkout.')
QA.mkdir(parents=True,exist_ok=True)
CS=OUT/'Game/Assets/Scripts';RES=OUT/'Game/Assets/Resources/Kemerovo';CS.mkdir(parents=True,exist_ok=True);RES.mkdir(parents=True,exist_ok=True)
def uvp(x,y):return(x/2.5-95,157-y/2.5)
def px(p):return((p[0]+95)*2.5,(157-p[1])*2.5)
def geo(poly):return Polygon([uvp(*p) for p in poly]).buffer(0)
def clean(g):return set_precision(make_valid(g),.001)
def children(g,typ):
 if g.is_empty:return []
 if g.geom_type==typ:return [g]
 return [p for h in getattr(g,'geoms',[]) for p in children(h,typ)]
def rounded(poly,r=.5):
 s=poly.buffer(-r,quad_segs=3);return clean(s.buffer(r,quad_segs=3)) if not s.is_empty else clean(poly)
def smooth(p,span):
 q=[p[0]]
 for i in range(1,len(p)-1):
  a,b,c=p[i-1:i+2];u=math.dist(a,b);v=math.dist(b,c)
  if min(u,v)<.001:continue
  t=min(u*.4,v*.4,span)
  g=[b[j]+(a[j]-b[j])*t/u for j in (0,1)];h=[b[j]+(c[j]-b[j])*t/v for j in (0,1)]
  for it in range(6):
   t=it/5;q.append(tuple((1-t)**2*g[j]+2*(1-t)*t*b[j]+t*t*h[j] for j in (0,1)))
 q.append(p[-1]);return q
def band(p,w):return LineString(smooth([uvp(*x) for x in p],2.2)).buffer(w/2,quad_segs=3)
domain=geo([(9,379),(144,356),(166,338),(181,318),(178,45),(202,19),(428,12),(649,12),(798,10),(847,21),(865,21),(879,29),(904,32),(1036,28),(1102,43),(1310,39),(1397,27),(1398,501),(1375,531),(909,557),(873,570),(836,582),(600,582),(354,589),(13,596)])
roads,hs=read_city(ROOT)
# Include source geometry and current manually moved street centrelines (do not duplicate or replace any city road).
# Curved avenue/sidewalks, school site and hospital north public road excluded at scope boundary.
import re
edited={};raw=(ROOT/'Game/Assets/City/ManualEdits.asset').read_text();ra=raw.split('\n  roads:',1)[1].split('\n  surfaces:',1)[0]
for m in re.finditer(r'\n    id: ([^\n]+)\n    cell: \{x: (-?\d+), y: (-?\d+)\}\n    points:\n((?:    - \{x: [^\n]+\n)+)',ra):
 key,x,z,text=m.groups();cell=(int(x),int(z));pts=[]
 if cell not in ((0,2),(1,2)):continue
 for sx,sz in re.findall(r'    - \{x: ([^,]+), y: [^,]+, z: ([^}]+)\}',text):pts.append(uv(float(sx)+cell[0]*1024,float(sz)+cell[1]*1024))
 h=ra[m.end():m.end()+240];wm=re.search(r'\n    width: ([.\d]+)',h);foot=re.search(r'footpath: ([01])',h)
 if len(pts)>=2:edited[(key,cell)]=(LineString(pts),float(wm[1]) if wm else 0, bool(foot and foot[1]=='1'))
stock=[];guards=[];seen=set()
for key,k,w,line,cell in roads:
 if (key,cell) in edited:line,wnew,_=edited[(key,cell)];w=wnew if wnew>0 else w
 seen.add((key,cell))
 if not line.intersects(domain.buffer(30)):continue
 stock.append(line.buffer(w/2+(1.4 if k>=2 else 0)+.03,join_style='mitre',mitre_limit=2.2,cap_style='flat'));guards.append((key,line,w,k,cell))
for (key,cell),(line,w,foot) in edited.items():
 if (key,cell) not in seen and key.startswith('manual-') and line.intersects(domain.buffer(20)):stock.append(line.buffer(w/2+(0 if foot else 1.4)+.04));guards.append((key,line,w,int(not foot),cell))
roadcut=U(stock)
hh={key:g for key,g in hs.items() if g.intersects(domain.buffer(7))}
bld=clean(U(list(hh.values())));extent=clean(domain.difference(bld.buffer(.16)).difference(roadcut))
# Reserve thresholds (approach centerline originates at actual projected entry landing, not building centre).
doors=json.loads((HERE/'entrances.json').read_text());toes=[];aprons=[]
for key,x,z,l,section in doors:
 q=Point(uv(x,z));h=hs.get(str(key))
 if h is None:h=min(hh.values(),key=lambda g:g.distance(q))
 poly=max(children(h,'Polygon'),key=lambda g:g.area);rr=list(poly.exterior.coords);a,b=min(zip(rr,rr[1:]),key=lambda e:LineString(e).distance(q))
 src=LineString([a,b]).interpolate(LineString([a,b]).project(q));s=src.coords[0];L=math.dist(a,b);t=((b[0]-a[0])/L,(b[1]-a[1])/L);n=(-t[1],t[0])
 if poly.covers(Point(s[0]+n[0]*.1,s[1]+n[1]*.1)):n=(-n[0],-n[1])
 def pos(w,d):return(s[0]+w*t[0]+d*n[0],s[1]+w*t[1]+d*n[1])
 toe=pos(0,l); apron=Polygon([pos(-1.85,-.03),pos(1.85,-.03),pos(1.85,l),pos(-1.85,l)]);aprons.append(apron);toes.append((toe,n,str(key),section))
stairs=U(aprons);extent=extent.difference(stairs)
layers={}
layers['Road']=clean(U([rounded(geo(g),.75) for _,g in LOTS]).intersection(extent))
for name in ('Walk','CourtWalk'):
 paths=[band(p,w) for m,w,p in WALKS if m==name]
 if name=='Walk':paths.extend(rounded(geo(pg),.25) for pg in PLAZAS)
 layers[name]=clean(U(paths).intersection(extent).difference(U(list(layers.values()))))
for name in ('Sand','FineGravel','RubberDark'):
 layers[name]=clean(U([rounded(geo(p),.6) for m,p in PADS if m==name]).intersection(extent).difference(U(list(layers.values()))))
# Regular grass native terrain remains visible between these surfaces.
targets=U([roadcut,layers['Walk'],layers['CourtWalk'],layers['Road']]);entry=[];entranceTests=[]
for toe,n,key,section in toes:
 a=Point(toe);b=nearest_points(a,targets)[1]
 if a.distance(b)>.15:
  e=(toe[0]+n[0]*1.3,toe[1]+n[1]*1.3);b=nearest_points(Point(e),targets)[1];line=LineString([toe,e,b.coords[0]]);p=line.buffer(1.15 if section!='hospital' else 1.45,cap_style='flat',join_style='round')
 else:p=a.buffer(1.3)
 entry.append(p);entranceTests.append(dict(id=key,xz=list(map(lambda x:round(x,3),world(*toe))),gapM=round(a.distance(targets),2),sector=section))
layers['PavedEntry']=clean(U(entry).intersection(extent).difference(U(list(layers.values()))))
# Actual parking pocket dimensions visible in orthophoto. Source asphalt itself is not repainted.
# Markings only over laid site asphalt; minute gaps outside or near door aprons removed.
paint=[];nmarks=0
for x,y,n,angle,dx,dy in [(262,131,12,90,6.45,0),(266,108,11,90,6.55,0),(168,548,15,88,7,0),(22,398,19,0,0,7.8),(280,461,10,5,0,7.8),(311,470,9,175,0,7.8),(319,355,7,4,0,7.2),(435,329,15,93,7.1,-.38),(667,533,6,6,0,-8),(713,549,17,89,7.15,-.3),(678,119,10,88,7.3,-.08),(846,71,22,6,.22,7.2),(849,386,14,2,.08,7.8),(977,206,6,84,7.2,0),(1115,205,4,84,9.0,0)]:
 for i in range(n):
  a=uvp(x+i*dx,y+i*dy);dir=(math.cos(math.radians(angle)),-math.sin(math.radians(angle)));g=LineString([a,(a[0]+dir[0]*4.45,a[1]+dir[1]*4.45)]).buffer(.045,cap_style='flat')
  gs=clean(g.intersection(layers['Road'].buffer(-.08)))
  if gs.area>.22:paint.append(gs);nmarks+=1
# Accessible bay access aisle hash in bounded hospital pocket, no signs implying verified exact stall assignment.
for i in range(6):
 x=1146+i*1.3;y=193+i*.4
 stripe=band([(x,y),(x+6,y+5)],.12).intersection(layers['Road']);paint.append(stripe)
layers['Paint']=clean(U(paint))
combined=clean(U(list(layers.values())));built=combined.union(stairs).union(roadcut).union(bld)
block=roadcut.union(stairs).union(bld).union(layers['Walk']).union(layers['PavedEntry']).buffer(.22)
curb=[];fences=[]
for pts in CURBS:
 ln=LineString(smooth([uvp(*q) for q in pts],1.3)).intersection(domain).difference(block)
 for l in children(ln,'LineString'):
  if l.length>2.3:curb.append(l)
for tag,path in FENCES:
 ln=LineString([uvp(*q) for q in path]).intersection(domain).difference(built.buffer(.52))
 for l in children(ln,'LineString'):
  if l.length>2.5:fences.append((tag,l))
# Only observed canopies/lower shrubs. Collision/access guards use exact stock and authored layouts.
plants=[];sources=[('tree',p) for p in TREES]+[('shrub',p) for p in SHRUBS]
fenceUnion=U([f for _,f in fences])
for i,(kind,p) in enumerate(sources):
 q=Point(uvp(*p));d=built.distance(q)
 if not domain.buffer(-1.3).contains(q) or d<(1.10 if kind=='tree' else .42) or bld.distance(q)<(2.5 if kind=='tree' else 1.0):continue
 if fenceUnion.distance(q)<.63:continue
 if any(Point(t[0]).distance(q)<(3.0 if kind=='tree' else 1.1) for t in plants):continue
 # texture/model rotation and moderate crown scale are deterministic, locations are not scattered
 prim='Park4K_Shrub' if kind=='shrub' else ('Park4K_LeafyWide' if i%3 else 'Park4K_Leafy')
 sc=(.85+.22*(i%4)) if kind=='tree' else (.83+.09*(i%4))
 plants.append((q.coords[0],prim,round(sc,2),i*53%360))
# Physical object and visual shape data; no global or cross-cell geometry.
cells={(tx,2):Polygon([uv(tx*1024,2048),uv((tx+1)*1024,2048),uv((tx+1)*1024,3072),uv(tx*1024,3072)]) for tx in (0,1)}
mesh=defaultdict(lambda:defaultdict(lambda:([],[])));colors=['#858580','#d6c3a8','#d0bfa5','#cbbeaa','#bda26d','#aa9a89','#966761','#f6f5ee'];tri_area=0;join={}
def vert2(p,y):return(p[0],p[1],y)
def face(cell,mat,pos):
 vs,ii=mesh[cell][mat]; inds=[]
 for u,v,h in pos:
  x,z=world(u,v);p=(x-cell[0]*1024,h,z-cell[1]*1024,x*.25,z*.25)
  cache=join.setdefault((cell,mat),{});key=tuple(round(v,5) for v in p)
  if key not in cache:cache[key]=len(vs);vs.append(p)
  inds.append(cache[key])
 for k in range(1,len(inds)-1):ii.extend((inds[0],inds[k],inds[k+1]))
Y={'Road':.075,'Walk':.041,'CourtWalk':.041,'PavedEntry':.042,'Sand':.023,'FineGravel':.028,'RubberDark':.042,'Paint':.081}
for cell,poly in cells.items():
 for mat,g in layers.items():
  g=clean(g.intersection(poly));ys=Y[mat]
  for pg in children(g,'Polygon'):
   for tr in constrained_delaunay_triangles(pg).geoms:
    if tr.area<.000003:continue
    q=list(tr.exterior.coords)[:3]
    if tr.exterior.is_ccw:q.reverse()
    face(cell,mat,[(*p,ys) for p in q])
# Rectangular solids in local survey basis. Geometry and physics separated for furniture/fencing.
def cub(c,dir,L,W,h0,h1,mat,cell=None):
 u,v=c;dx,dv=dir;wx,wv=-dv,dx
 worldx,worldz=world(u,v);cell=cell or (math.floor(worldx/1024),math.floor(worldz/1024))
 if cell not in cells:return
 pts=[(u+dx*i*L/2+wx*j*W/2,v+dv*i*L/2+wv*j*W/2,h) for h in [h0,h1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 for f in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:face(cell,mat,[pts[k] for k in f])
def strut(a,b,w,y0,y1,mat):
 L=math.dist(a,b)
 if L>.012:cub(((a[0]+b[0])/2,(a[1]+b[1])/2),((b[0]-a[0])/L,(b[1]-a[1])/L),L,w,y0,y1,mat)
for ln in curb:
 for cell,poly in cells.items():
  for l in children(ln.intersection(poly),'LineString'):
   pts=list(l.coords)
   for a,b in zip(pts,pts[1:]):
    strut(a,b,.15,.018,.12,'Curb')
for tag,l in fences:
 for a,b in zip(l.coords,list(l.coords)[1:]):
  L=math.dist(a,b)
  if L<.02:continue
  D0=((b[0]-a[0])/L,(b[1]-a[1])/L); dir=D0
  def pos(i):return(a[0]+dir[0]*i,a[1]+dir[1]*i)
  typ='MetalGarden' if tag=='garden' else 'MetalOlive';h=1.48 if tag=='garden' else 1.3
  strut(a,b,.062,.27,.325,typ);strut(a,b,.066,h-.15,h-.085,typ);strut(a,b,.12,.02,h,'PhysicsOnly')
  for i in range(math.ceil(L/2.8)+1):
   q=pos(L*i/math.ceil(L/2.8));cub(q,dir,.082,.082,.01,h+.04,typ)
  for i in range(1,int(L/.25)):
   cub(pos(i*.25),dir,.033,.031,.18,h-.04,typ)
def itemspace(pt,angle):
 a,b=uvp(*pt);an=math.radians(-angle);c,s=math.cos(an),math.sin(an)
 return lambda x,y:(a+x*c-y*s,b+x*s+y*c),(c,s)
# Broad playground shelters as in 10A gallery; deliberately no imaginary themed characters etc.
for x,y,angle in SHELTERS:
 oc,di=itemspace((x,y),angle);room=Polygon([oc(*q) for q in [(-3,-1.7),(3,-1.7),(3,1.7),(-3,1.7)]])
 if bld.buffer(.2).intersects(room):continue
 cub(oc(0,0),di,5.25,3.15,.048,.12,'Deck');cub(oc(0,0),di,5.25,3.15,.05,.12,'PhysicsOnly')
 for a in [-2.4,0,2.4]:
  for b in [-1.4,1.4]:cub(oc(a,b),di,.1,.1,.12,2.09,'GardenTimber');cub(oc(a,b),di,.10,.10,.12,2.08,'PhysicsOnly')
 cub(oc(0,1.39),di,4.92,.1,.17,1.33,'GardenTimber');cub(oc(0,1.39),di,4.92,.12,.17,1.35,'PhysicsOnly')
 cub(oc(0,.96),di,4.55,.47,.42,.49,'BenchWood')
 rr=[(-2.87,-1.71,2.02),(2.87,-1.71,2.02),(2.87,1.71,2.02),(-2.87,1.71,2.02),(2.87,0,2.74),(-2.87,0,2.74)]
 centre=(math.floor(world(*oc(0,0))[0]/1024),2);pts=[(*oc(a,b),h) for a,b,h in rr]
 for f in [(0,5,4,1),(3,2,4,5),(0,3,5),(2,1,4)]:face(centre,'CherryRoof',[pts[k] for k in f])
 cub(oc(0,0),di,5.65,3.35,2.03,2.11,'PhysicsOnly')
for x,y,angle in BENCHES:
 oc,di=itemspace((x,y),angle);p=Point(oc(0,0))
 if p.distance(roadcut)<1.55 or p.distance(bld)<.8 or p.distance(stairs)<.8:continue
 for j in range(4):cub(oc(0,-.17+j*.11),di,1.7,.095,.43,.48,'BenchWood')
 for j in range(3):cub(oc(0,.22),di,1.68,.041,.59+j*.099,.674+j*.099,'BenchWood')
 for a in [-.63,.63]:
  for b in [-.145,.17]:cub(oc(a,b),di,.075,.075,.04,.45 if b<0 else .86,'BenchMetal')
 cub(oc(0,0),di,1.69,.45,.05,.48,'PhysicsOnly');cub(oc(0,.22),di,1.68,.056,.48,.86,'PhysicsOnly')
def label(mat):return {'Road':'Асфальт','Walk':'Тротуар','CourtWalk':'Тротуар','PavedEntry':'Тротуар','Paint':'Разметка','Curb':'Бордюр','RubberDark':'Ручное покрытие','Sand':'Ручное покрытие','FineGravel':'Ручное покрытие'}.get(mat,'Предметы')+' · Аврора Восток · '+mat
def meta(path,typ):
 guid=uuid.uuid5(uuid.NAMESPACE_URL,'Evolution/Kemerovo/AuroraEastSite/v1/'+path.name).hex
 t='fileFormatVersion: 2\nguid: '+guid+'\n'
 if typ=='bytes':t+='TextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n'
 path.with_suffix(path.suffix+'.meta').write_text(t)
for cell,data in mesh.items():
 pieces={k:p for k,p in data.items() if p[1]};buf=bytearray(struct.pack('<4sII',b'RDS4',1,len(pieces)))
 for mat,(vv,ii) in pieces.items():
  for string in (label(mat),mat,''):
   bb=string.encode();buf+=struct.pack('<H',len(bb))+bb
  solid=mat in set(layers)-{'Paint'} or mat in ('PhysicsOnly','Curb')
  buf+=struct.pack('<BBii',solid,0,len(vv),len(ii));buf+=b''.join(struct.pack('<5f',*p) for p in vv);buf+=struct.pack('<%sI'%len(ii),*ii)
 p=RES/f'AuroraEastSite_{cell[0]}_{cell[1]}.bytes';p.write_bytes(buf);meta(p,'bytes')
plantCS=[];hids=[]
for pt,kind,s,ang in plants:
 x,z=world(*pt);tx,tz=math.floor(x/1024),math.floor(z/1024)
 plantCS.append(f'            ({tx},"{kind}",{x-tx*1024:.4f}f,{z-tz*1024:.4f}f,{ang}f,{s:.3f}f),')
for key,h in hh.items():
 if h.intersection(domain).area>1:hids.append('"'+key+'"')
cs=(HERE/'site.cs.template').read_text().replace('__PLANTS__','\n'.join(plantCS)).replace('__IDS__',','.join(hids))
# Current ground-reset API registers stage surfaces by material. Keep old checkouts importable.
ground_impl=ROOT/'Game/Assets/Scripts/CityGroundClearanceMeshes.cs'
if ground_impl.exists() and re.search(r'\bvoid\s+AttachStageMesh\s*\(\s*GameObject\s+\w+\s*,\s*Mesh\s+\w+\s*,\s*StagePart\s+',ground_impl.read_text()):
 cs=cs.replace('o.AddComponent<MeshFilter>().sharedMesh=m; // AURORA_EAST_GROUND_HOOK','AttachStageMesh(o,m,p); // Registered with the ground-reset brush.')
p=CS/'CityAuroraEastSite.cs';p.write_text(cs);meta(p,'cs')
# Simple non-photographic review plan.
im=Image.new('RGB',(1425,613),'#859e69');dr=ImageDraw.Draw(im)
def drawpg(g,col):
 for p in children(g,'Polygon'):
  dr.polygon([px(q) for q in p.exterior.coords],fill=col)
  for r in p.interiors:dr.polygon([px(q) for q in r.coords],fill='#859e69')
drawpg(roadcut.intersection(domain.buffer(5)),'#686d72')
for (m,g),col in zip(layers.items(),colors):drawpg(g,col)
drawpg(bld.intersection(domain.buffer(10)),'#d7cdb5')
for l in curb:dr.line([px(q) for q in l.coords],fill='#dddac9',width=1)
for tag,l in fences:dr.line([px(q) for q in l.coords],fill='#345a49',width=2)
for p,k,s,ang in plants:
 x,y=px(p);r=2 if k.endswith('Shrub') else 4*s;dr.ellipse((x-r,y-r,x+r,y+r),fill='#416842',outline='#aac38b')
for toe,n,key,sector in toes:
 x,y=px(toe);dr.ellipse((x-2,y-2,x+2,y+2),fill='#d76231')
im.save(QA/'site-plan.png')
stats={'source':'AVR-E/1','cells':{},'grossAreaM2':{m:round(g.area,2) for m,g in layers.items()},'newGroundAreaM2':round(combined.area,2),'parkingSeparators':nmarks,'stockRoadWitnesses':len(guards),'protectedHouses':len(hh),'entrances':entranceTests,'plantCounts':dict(Counter(p[1] for p in plants)),'fenceM':round(sum(l.length for _,l in fences),1),'curbM':round(sum(l.length for l in curb),1),'noBuildingAreaOverlapM2':round(combined.intersection(bld).area,6),'noExistingRoadAreaOverlapM2':round(combined.intersection(roadcut).area,4)}
for c,ds in mesh.items():stats['cells'][str(c)]={m:{'v':len(v),'t':len(i)//3} for m,(v,i) in ds.items()}
(QA/'stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
(QA/'plants.json').write_text(json.dumps([[k,*[round(x,3) for x in world(*p)],s,ang] for p,k,s,ang in plants]))
print({k:v for k,v in stats.items() if k not in ('cells','entrances')})
