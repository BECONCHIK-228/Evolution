# Re-open the supplied binary, not the pre-export polygons. Independent checks of actual float precision, winding, stock overlaps and ground connectivity.
from geom import *
from shapely import set_precision
from shapely.geometry import MultiPoint
import itertools,io
J=OUT
f=io.BytesIO((J/'Game/Assets/Resources/Kemerovo/Shakhterov7684Yard.bytes').read_bytes());magic,ver,N=struct.unpack('<4sII',f.read(12));assert magic==b'RDS4' and ver==1
def st():return f.read(struct.unpack('<H',f.read(2))[0]).decode()
grps={};floor={};errors=[];validSet={'Entry','Rubber','CourtEdge','RosePavers','CourtWalk','Bed','Walk','Road','Sand','FineGravel'}
for j in range(N):
 name,mat,h=st(),st(),st();on,owner,nv,ni=struct.unpack('<BBII',f.read(10));assert not h
 v=np.frombuffer(f.read(20*nv),dtype='<f4').reshape(nv,5).astype('float64');v[:,0]+=1024;v[:,2]+=2048;ix=np.frombuffer(f.read(ni*4),dtype='<i4').reshape(-1,3)
 assert np.isfinite(v).all() and ix.min()>=0 and ix.max()<nv and ni%3==0
 tris=v[ix,:3];cross=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);ar=np.linalg.norm(cross,axis=1)*.5
 if (ar<.0000005).any():errors.append([mat,'degenerate',(ar<.0000005).sum().item()])
 if mat in validSet:
  if (cross[:,1]<0).any():errors.append([mat,'wrong-side'])
  fs=[Polygon([(float(x),float(z)) for x,y,z in t]).buffer(0) for t in tris]
  floor[mat]=union(fs)
 assert name not in grps;grps[name]=(on,owner,len(ix),nv)
assert f.tell()==len(f.getvalue());assert len(validSet)==len(floor)
overlap=sum(floor[a].intersection(floor[b]).area for a,b in itertools.combinations(floor.keys(),2))
if overlap>.04:errors.append(['coverlap',overlap])
stock=union([ls.buffer(w/2+(1.4 if k>=2 else 0),cap_style=2,join_style=2) for i,w,k,ls in rr]);domains=union(list(floor.values()));intr=domains.intersection(stock).area
# A few centimetre rounding allowance on curves and third-party reference offsets.
if intr>1.8:errors.append(['source-road overlap m2',intr])
garage=json.loads((D/'west-garage.json').read_text());frm=garage['frame'];u=np.array(frm['uWorld']);v=np.array(frm['vWorld']);gc=np.array(garage['pivot']);gp=lambda a,b:gc+u*a+v*b;l=frm['long']/2;w=frm['short']/2;r=min(frm['short']*.244,9.78)
g78=union([Polygon([gp(a,b) for a,b in [(garage['rectNearU'],-w),(garage['rectFarU'],-w),(garage['rectFarU'],w),(garage['rectNearU'],w)]]),*[Point(gp(-l+7,k)).buffer(r,quad_segs=12) for k in [-w*.494,w*.494]]])
foot=union([p for i,p in houses.items() if i!=IDs['78'] and p.intersects(area)]+[g78])
fp=domains.intersection(foot).area
if fp>.2:errors.append(['footprint intrusion m2',fp])
# link to connected existing site network, not just a small isolated polygon at the toe.
network=union([stock,*list(floor.values())]).buffer(.15,quad_segs=1)
allparts=sorted([p for p in getattr(network,'geoms',[network]) if p.geom_type=='Polygon'],key=lambda x:-x.area)
ss=json.loads((OUT/'qa/sockets.json').read_text());dist=[];bad=[]
for s in ss:
 toe=Point(s['toe']); d=allparts[0].distance(toe);dist.append(d)
 if d>.24:bad.append([s['building'],s['id'],round(d,3),[round(x,2) for x in s['toe']]])
if bad:errors.append(['socket disconnected',bad])
# Flush entryways have no steps: probe all the way from toe to threshold; stock/asphalt acceptable, grass/bed is not.
sinfo=json.loads((D/'west-sockets.json').read_text())
walkable=union([stock,*[floor[k] for k in ('Walk','Road','Entry','RosePavers','CourtWalk')]])
contacts=[]
for sock in sinfo:
 a=np.array(sock['threshold']); b=np.array(sock['toe'])
 for t in (0.10,0.25,0.50,0.75,0.90):
  z=a*t+b*(1-t); d=Point(z).distance(walkable)
  contacts.append(round(d,3))
  if d>.012:errors.append(['flush entry gap',sock['a'],sock['name'],t,float(d)])
o={'RDS4_parts':N,'triangles':sum(s[2] for s in grps.values()),'nativeStripApproxOverlap_m2':round(intr,4),'perMaterialOverlap_m2':round(overlap,4),'intrusionFootprints_m2':round(fp,4),'flushEntrySampleCount':len(contacts),'flushEntryMaxGap_m':max(contacts),'footThresholds':len(ss),'worstToeDistance_m':round(max(dist),3),'groups':grps,'errors':errors}
print(json.dumps(o,indent=2,ensure_ascii=False));(OUT/'qa/yq.json').write_text(json.dumps(o,indent=2,ensure_ascii=False));assert not errors,errors
