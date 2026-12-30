"""Decorative fictional sport equipment, no exact real facility fence, gate or access geometry."""
from context_r7 import *
from PIL import Image,ImageDraw
import uuid
Sport=D0=HERE/'sport-screens';Sport.mkdir(exist_ok=True);Assets=Sport/'assets';Assets.mkdir(exist_ok=True)
def lineparts(g):return [g]if g.geom_type=='LineString'and g.length>0 else [p for q in getattr(g,'geoms',[])for p in lineparts(q)]
# Purely game-sport art: select generic backstop/screen positions around the already created fictional playing surfaces.
# Keep screens neither facility boundaries nor actual enclosure; no gate or opening claims.
field=STYPES['SchoolTurf'];courts=union([STYPES[k]for k in ('SchoolCourtRed','SchoolCourtDark','SchoolCourtGreen')])
block=union([HARD.buffer(.12),PROTECTED.buffer(.05),OLDFENCE.buffer(.60),ROOTGUARD.buffer(.23)])
play=union(list(STYPES.values()));zones=[];runs=[];runlabel=[]
def find_edge(poly,kind,which):
 boxp=poly.minimum_rotated_rectangle;A=np.asarray(boxp.exterior.coords[:4]);mid=A.mean(0);edges=[]
 for i in range(4):
  a,b=A[i],A[(i+1)%4];L=math.dist(a,b);m=(a+b)*.5;out=m-mid;out-=np.dot(out,b-a)*(b-a)/(L*L);out/=np.linalg.norm(out);edges.append((L,a,b,out,i))
 edges=sorted(edges,key=lambda d:d[0]);want=edges[:2]if which=='short'else edges
 scored=[]
 for L,a,b,n,i in want:
  # The screens are standard game backstops or long practice rows, deliberately ending before corners.
  frac=.70 if kind=='field'else .78;u=(b-a)/L;aa=(a+b)*.5-u*L*frac*.5;bb=(a+b)*.5+u*L*frac*.5
  best=[];val=0
  for h in (.48,.85,1.25,1.8,2.4,3.0):
   q=LineString([aa+n*h,bb+n*h]);ls=[s for s in lineparts(q.difference(block))if s.length>6.2]
   if kind=='field':ls=[s for s in ls if s.length>9.0]
   # Prefer one contiguous large visual screen segment, not a string of short fragments.
   V=sum(s.length for s in ls)-4*max(0,len(ls)-1)
   if V>val:best=ls;val=V
  if best:scored.append((val,i,best))
 # Two individual practice backstops on the fictional field; up to 3 readable rows for court art.
 return sorted(scored,reverse=True)[:(2 if kind=='field'else 3)]
for k,p,which in [('field',field,'short'),('courts',courts,'all')]:
 for val,i,seq in find_edge(p,k,which):
  for l in seq:
   # Crop an artistic segment away from unrelated roots and the old dark framing. No real fence geometry.
   if l.length<7:continue
   runs.append(l);runlabel.append(k)
print('screen runs',[(k,round(l.length,2))for k,l in zip(runlabel,runs)],flush=True)
assert len(runs)>=3 and sum(l.length for l in runs)>55
# Shared procedural repeat 512 RGB-alpha grid, true alpha coverage and mipmaps; stylized visual wire width.
N=512;im=Image.new('RGBA',(N,N),(226,230,229,0));draw=ImageDraw.Draw(im);w=23
for x in (0,N):draw.rectangle((x-w//2,0,x+w//2,N),fill=(222,227,226,255))
for y in (0,N):draw.rectangle((0,y-w//2,N,y+w//2),fill=(213,220,220,255))
# Slightly bright central line gives zinc-like glint at a close game camera; texture is original, seamless.
for x in (0,N):draw.rectangle((x-2,0,x+2,N),fill=(239,241,239,255))
for y in (0,N):draw.rectangle((0,y-2,N,y+2),fill=(231,235,234,255))
tex='SchoolBallNetGrid512.png';mat='SchoolBallNetGrid.mat';solid='SchoolBallNet.mat';im.save(Assets/tex,optimize=True)
source=LIVE/'SchoolSports';tg=uuid.uuid5(uuid.NAMESPACE_DNS,'panos-evolution.art-r7-ball-screen-grid').hex;mg=uuid.uuid5(uuid.NAMESPACE_DNS,'panos-evolution.art-r7-ball-screen-gridmat').hex;sg=uuid.uuid5(uuid.NAMESPACE_DNS,'panos-evolution.art-r7-ball-screen-structure').hex
T=(source/'SchoolMarigold4K.png.meta').read_text();T=re.sub(r'^guid: [0-9a-f]{32}',f'guid: {tg}',T,flags=re.M).replace('maxTextureSize: 4096','maxTextureSize: 512').replace('compressionQuality: 50','compressionQuality: 100');(Assets/(tex+'.meta')).write_text(T)
M=(source/'SchoolMarigold.mat').read_text().replace('m_Name: SchoolMarigold','m_Name: SchoolBallNetGrid').replace('e5465bdefe66154d34f057fa140306e5',tg).replace('_Smoothness: 0.12','_Smoothness: 0.25');(Assets/mat).write_text(M)
MM=(source/'SchoolMarigold.mat.meta').read_text();(Assets/(mat+'.meta')).write_text(re.sub(r'^guid: [0-9a-f]{32}',f'guid: {mg}',MM,flags=re.M))
M=(source/'SchoolFence.mat').read_text().replace('m_Name: SchoolFence','m_Name: SchoolBallNet').replace('_Metallic: 0','_Metallic: 0.08');M=re.sub(r'(_BaseColor|_Color): \{r: [^}]*\}',r'\1: {r: 0.67, g: 0.72, b: 0.72, a: 1}',M);(Assets/solid).write_text(M);MM=(source/'SchoolFence.mat.meta').read_text();(Assets/(solid+'.meta')).write_text(re.sub(r'^guid: [0-9a-f]{32}',f'guid: {sg}',MM,flags=re.M))
# Standard fictional high sport screen scale, not a measurement of a real site fence. Visual only, no colliders.
H=3.25;panels=[];postKeys=set()
for j,l in enumerate(runs):
 n=max(1,int(round(l.length/2.5)));p=[np.array(l.interpolate(l.length*i/n).coords[0])for i in range(n+1)]
 for a,b in zip(p,p[1:]):
  foot=LineString([a,b]).buffer(.05,cap_style=2)
  if foot.intersects(block):continue
  # Raster/grid posts stay outside all playground/running surfaces and existing paths.
  if foot.intersects(play):continue
  v=dict(a=a,b=b,pa=tuple(np.round(a,3)),pb=tuple(np.round(b,3)),run=j)
  panels.append(v)
assert len(panels)>20

def emit(low):
 batches=defaultdict(lambda:[[],[],{}]);posts=set()
 def emit_tri(sec,name,mat,tr,uv=None):
  v,ids,seen=batches[(sec,name,mat)]
  for j,p in enumerate(tr):
   x,y,z=p;U,V=(x/4,z/4)if uv is None else uv[j];q=(round(x-1024,5),round(y,5),round(z-1024,5),float(U),float(V))
   if q not in seen:seen[q]=len(v);v.append(q)
   ids.append(seen[q])
 def quad(sec,name,mat,v,uv=None):
  for face in [(0,1,2),(0,2,3)]:emit_tri(sec,name,mat,[v[i]for i in face],None if uv is None else[uv[i]for i in face])
 def cuboid(sec,name,base,u,n,x0,x1,y0,y1,z0,z1):
  vv=[]
  for z in [z0,z1]:
   for y in [y0,y1]:
    for x in [x0,x1]:q=base+u*x+n*z;vv.append((q[0],y,q[1]))
  for face in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(2,6,7,3),(0,4,6,2)]:quad(sec,name,'SchoolBallNet',[vv[i]for i in face])
 for p in panels:
  a,b=p['a'],p['b'];d=b-a;L=np.linalg.norm(d);u=d/L;n=np.array([-u[1],u[0]]);c=(a+b)*.5;sec=tuple(map(int,(c-1024)//32));name=f'BallNetSector_{sec[0]:02d}_{sec[1]:02d}'
  for end,k in [(a,p['pa']),(b,p['pb'])]:
   if k in posts:continue
   posts.add(k);w=.037 if low else .032;cuboid(sec,name+'_Solid',end,u,n,-w,w,.02,H+.06,-w,w)
   if not low:cuboid(sec,name+'_Solid',end,u,n,-.052,.052,.025,.13,-.052,.052)
  for y in ([.22,H]if low else [.22,1.73,H]):
   w=.026 if low else .019;cuboid(sec,name+'_Solid',a,u,n,0,L,y-w,y+w,-.023,.023)
  # One light rectangular alpha-grid plane per panel, double-sided by material. Far uses a coarser repeated pattern, same art silhouette.
  v=[(a[0],.22,a[1]),(b[0],.22,b[1]),(b[0],H,b[1]),(a[0],H,a[1])];su=L/(.51 if low else .29);sv=(H-.22)/(.54 if low else .31)
  quad(sec,name+'_Grid','SchoolBallNetGrid',v,[(0,0),(su,0),(su,sv),(0,sv)])
 out=[];info=[]
 for (sec,name,mat),(v,ix,_)in sorted(batches.items()):
  vv=np.asarray(v,dtype=np.float32);i=np.asarray(ix,dtype=np.uint32).reshape(-1,3);q=vv[i,:3].astype(float);norm=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);assert (norm>8e-8).all()and vv[:,[0,2]].min()>=0 and vv[:,[0,2]].max()<=1024
  out.append(pack(name,mat,v,i));info.append({'name':name,'mat':mat,'triangles':len(i),'boundsLocalXZ':[vv[:,[0,2]].min(0).tolist(),vv[:,[0,2]].max(0).tolist()]})
 return encode(out),info
N0,ni=emit(False);F0,fi=emit(True);assert {(p['name'],p['mat'])for p in ni}=={(p['name'],p['mat'])for p in fi}
assert sum(p['triangles']for p in fi)<sum(p['triangles']for p in ni)
fa=Sport/'School36SportsNet_1_1.bytes';fb=Sport/'School36SportsNet_1_1_Low.bytes';fa.write_bytes(N0);fb.write_bytes(F0)
# Ground plan footprint is solely the decorative game equipment arrangement; no site operational detail.
foot=union([LineString([q['a'],q['b']]).buffer(.035,cap_style=2)for q in panels]);assert foot.intersection(play).area<1e-8 and foot.intersection(PROTECTED).area<1e-8
# Choose a sport art camera viewing a light screen against the established sport surface, not a real access point.
big=max(runs,key=lambda l:l.length);a=np.array(big.interpolate(big.length*.45).coords[0]);b=np.array(big.interpolate(big.length*.55).coords[0]);du=(b-a)/np.linalg.norm(b-a);dn=np.array([-du[1],du[0]]);mid=(a+b)*.5;corners=[mid+dn*10,mid-dn*10];cam=min(corners,key=lambda q: q[0]);target=mid+du*5
meta={'schema':'GameArtSchoolBallScreenR7/1','oldSportsSHA':sources['School36Sports_1_1'],'nearFile':fa.name,'farFile':fb.name,'nearSHA256':sha(N0),'farSHA256':sha(F0),'nearGroups':ni,'farGroups':fi,'panels':len(panels),'visualRuns':len(set(p['run']for p in panels)),'nearTriangles':sum(p['triangles']for p in ni),'farTriangles':sum(p['triangles']for p in fi),'materialAssets':{p.name:{'sha256':sha(p.read_bytes()),'length':p.stat().st_size}for p in Assets.iterdir()},'noCollider':True,'sportAreaOverlapM2':foot.intersection(play).area,'protectedOverlapM2':foot.intersection(PROTECTED).area,'nonOperationalArtScreen':True,'noRealAccessOrPerimeter':True,'cameras':[{'key':'sport-net-art-close','eye':[float(cam[0]),1.68,float(cam[1])],'target':[float(target[0]),1.8,float(target[1])],'fov':58}]}
(Sport/'manifest.json').write_text(json.dumps(meta,indent=2));print({k:v for k,v in meta.items()if k not in ('nearGroups','farGroups','materialAssets')})
