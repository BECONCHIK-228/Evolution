"""One coherent ornamental VISUAL landscape frame derived from prior fictional game art.
No surveying/copying of real school fence, property, access, gates, locks, heights, or security detail.
All previous non-fence resources stay byte-identical.
"""
from context_art import *
from collections import defaultdict,Counter
from io import BytesIO
from shapely.ops import linemerge
OUT=B/'package';OUT.mkdir(exist_ok=True);NEAR=OUT/'near';FAR=OUT/'far';REPL=OUT/'replacement'
for p in (NEAR,FAR,REPL):p.mkdir(exist_ok=True)
sha=lambda data:hashlib.sha256(data).hexdigest()
# Broad artistic envelope formed ONLY by the existing authored art scene + model silhouette.
# Smooth / simplify into a stylistic setting, never trace a real fence/property map.
base=union([AG,school]).buffer(14,quad_segs=8,join_style=1).buffer(-11,quad_segs=8,join_style=1)
base=max(polys(base),key=lambda p:p.area).simplify(3.2,preserve_topology=True)
frame=max(polys(base.buffer(1.0,quad_segs=7,join_style=1)),key=lambda p:p.area).boundary
# Preserve all road/neighbor/accepted-stage surfaces. Shrubs may sit beside the artistic fence; keep tree trunks free.
trees=union([Point(*p).buffer(.37)for p,k,s in priorPlants if 'Leafy'in k or 'Pine'in k])
bad=union([hard.buffer(.28),trees])
cut=frame.intersection(district.buffer(-1.0)).difference(bad)
# Prefer several substantial connected artistic arcs across all outer visual zones; no exact access/gate locations,
# no attempts to infer or fill the perimeter of the actual institution. Avoid decorative stubs.
runs0=lineparts(cut)
# GEOS ring start may split same continuous arc. Join exact abutting straight line strings if possible.
merged=linemerge(runs0)if len(runs0)>1 else runs0[0]
runs=[q for q in lineparts(merged)if q.length>=14]
runs=sorted(runs,key=lambda p:-p.length)
# Panels on smooth arcs; skip individual unsafe chords rather than visually crossing artwork/roads.
# Respect cell boundaries (including chunky seam) and native free-space margin.
panels=[]
def split_cell(a,b):
 a=np.array(a);b=np.array(b);d=b-a;ts=[0.,1.]
 for k in (0,1):
  if abs(d[k])<1e-10:continue
  for v in range(math.floor(min(a[k],b[k])/1024)+1,math.floor(max(a[k],b[k])/1024)+1):
   t=(v*1024-a[k])/d[k]
   if 1e-8<t<1-1e-8:ts.append(t)
 ts=sorted(ts);return [(a+d*l,a+d*r)for l,r in zip(ts,ts[1:])if math.dist(a+d*l,a+d*r)>.016]
def add_chord(a,b,run,i):
 ln=LineString([a,b])
 if ln.length<.28:return
 if not ln.buffer(.085,cap_style=2).intersection(hard).is_empty or ln.buffer(.085).intersects(trees):return
 for a1,b1 in split_cell(a,b):
  if math.dist(a1,b1)<.07:continue
  panels.append({'a':a1,'b':b1,'run':run,'idx':i})
for j,ln in enumerate(runs):
 L=ln.length;n=max(1,int(round(L/2.42)));q=[np.array(ln.interpolate(L*i/n).coords[0])for i in range(n+1)]
 for i,(a,b)in enumerate(zip(q,q[1:])):
  if not LineString([a,b]).buffer(.09,cap_style=2).intersects(bad):add_chord(a,b,j,i)
  else:
   # Where a long curve bends, use a mid-point on the same broad art arc, not a bypass around obstacles.
   mid=np.array(ln.interpolate(L*(i+.5)/n).coords[0]);add_chord(a,mid,j,i);add_chord(mid,b,j,i)
# Connect adjoining spans via one shared post (no overlapping duplicate posts); end caps are decorative only.
posts=set()
for q in panels:
 for k in ('a','b'):
  key=tuple(np.round(q[k],3));q[k+'post']=key not in posts
  posts.add(key)
assert len(panels)>100
frameLen=sum(math.dist(q['a'],q['b'])for q in panels)
assert frameLen>380
# Ample dark iron vertical silhouette with photographed diamond/wavy band and scroll motif. Approximate art height,
# not the actual school fence dimensions. Use shared mesh *template* and stamp it into modest sector batches.
def buildTemplate(low=False):
 tris=[]
 def Q(v):tris.extend([(v[0],v[1],v[2]),(v[0],v[2],v[3])])
 def cube(x1,y1,z1,x2,y2,z2):
  v=[(x,y,z)for z in[z1,z2]for y in[y1,y2]for x in[x1,x2]]
  for n in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(2,6,7,3),(0,4,6,2)]:Q([v[i]for i in n])
 def ribbon(ps,w,thin=False):
  # Near: continuous four-sided physical-looking profile. Far: two separated front/back silhouettes; no coincident normals.
  rings=[]
  for j,p in enumerate(ps):
   a=np.array(ps[max(0,j-1)]);b=np.array(ps[min(j+1,len(ps)-1)]);d=b-a;L=np.linalg.norm(d[:2]);n=np.array([-d[1],d[0],0.])*w/(2*max(L,.00001));p=np.array(p);z=np.array([0.,0.,w*.38]);rings.append([tuple(p-n-z),tuple(p+n-z),tuple(p+n+z),tuple(p-n+z)])
  for a,b in zip(rings,rings[1:]):
   if low or thin:
    Q([a[0],a[1],b[1],b[0]]);Q([a[3],b[3],b[2],a[2]])
   else:
    for j in range(4):k=(j+1)%4;Q([a[j],a[k],b[k],b[j]])
  if not low and not thin:Q(list(reversed(rings[0])));Q(rings[-1])
 # public style: lower horizontal runner, vertical iron rods, raised diamond/wave crest band.
 for yy in [.18,1.08,1.62]:cube(0,yy-.019,-.020,1,yy+.019,.020)
 for u in np.linspace(.075,.925,7 if low else 12):
  if low:
   Q([(u-.006,.18,-.008),(u+.006,.18,-.008),(u+.006,1.08,-.008),(u-.006,1.08,-.008)]);Q([(u-.006,.18,.008),(u-.006,1.08,.008),(u+.006,1.08,.008),(u+.006,.18,.008)])
  else:cube(u-.006,.18,-.011,u+.006,1.08,.011)
 for sign in (-1,1):
  # Rounded interlaced diamonds, independently spaced in visual depth. No arrowheads or security detail.
  ps=[(t,1.35+sign*.231*math.sin(4*math.pi*t),sign*.006)for t in np.linspace(0,1,13 if low else 25)];ribbon(ps,.014 if low else .012)
 if not low:
  for cc in (.25,.75):
   for s in (-1,1):
    ts=np.linspace(0,1.85*math.pi,11);ps=[(cc+s*.073*(1-.45*t/(1.85*math.pi))*math.cos(t),.67+.17*(1-.45*t/(1.85*math.pi))*math.sin(t),s*.004)for t in ts];ribbon(ps,.01,True)
 return tris
def postTemplate():
 v=[(-.045,.025,-.042),(.045,.025,-.042),(.045,1.70,-.042),(-.045,1.70,-.042),(-.045,.025,.042),(.045,.025,.042),(.045,1.70,.042),(-.045,1.70,.042)]
 return [tuple(v[z]for z in t)for q in[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,4,7,3)]for t in[(q[0],q[1],q[2]),(q[0],q[2],q[3])]]
# Grouping by cell+32m sector for cheap LOD and culling. Near/far use identical names for native LODGroup matching.
def pack(q):b=q.encode();return struct.pack('<H',len(b))+b
def emit_parts(low=False):
 templ=buildTemplate(low);post=postTemplate();groups=defaultdict(lambda:[[],[],{}]);stats=Counter()
 # Clip triangle polygons at tile boundary horizontally; normals valid, no panel per-object allocations.
 def clip_axis(poly,k,bound,high):
  ans=[]
  if not poly:return ans
  for a,b in zip(poly,poly[1:]+poly[:1]):
   aa=(a[k]<=bound if high else a[k]>=bound);bb=(b[k]<=bound if high else b[k]>=bound)
   if aa:ans.append(a)
   if aa!=bb:
    t=(bound-a[k])/(b[k]-a[k]);ans.append(a+(b-a)*t)
  return ans
 def write_tri(t,originalCell,sector):
  # Posts/rails can have thickness crossing the seam. Split exactly there.
  for X in range(math.floor(min(p[0]for p in t)/1024),math.floor(max(p[0]for p in t)/1024)+1):
   for Z in range(math.floor(min(p[2]for p in t)/1024),math.floor(max(p[2]for p in t)/1024)+1):
    poly=list(np.array(t));poly=clip_axis(poly,0,1024*X,False);poly=clip_axis(poly,0,(X+1)*1024,True);poly=clip_axis(poly,2,1024*Z,False);poly=clip_axis(poly,2,(Z+1)*1024,True)
    if len(poly)<3:continue
    # The sector is derived from the panel centre, identical near/far. At boundary thinner fragments use same
    # seam-oriented sector index clamped inside each touched cell.
    if (X,Z)==originalCell:sx,sz=sector
    else:
     m=np.mean(poly,axis=0);sx=max(0,min(31,int((m[0]-1024*X)//32)));sz=max(0,min(31,int((m[2]-1024*Z)//32)))
    v,ii,seen=groups[((X,Z),f'ArtFenceSector_{sx:02d}_{sz:02d}')]
    for j in range(1,len(poly)-1):
     pts=[poly[0],poly[j],poly[j+1]];vs=[(round(float(p[0]-1024*X),5),round(float(p[1]),5),round(float(p[2]-1024*Z),5),round(float(p[0]/4),5),round(float(p[2]/4),5))for p in pts]
     # Remove rare subprecision triangles on the chunk seam.
     ar=np.linalg.norm(np.cross(np.subtract(vs[1][:3],vs[0][:3]),np.subtract(vs[2][:3],vs[0][:3])))
     if ar<.00000006:continue
     for a in vs:
      if a not in seen:seen[a]=len(v);v.append(a)
      ii.append(seen[a])
 for p in panels:
  a,b=p['a'],p['b'];diff=b-a;L=np.linalg.norm(diff);u=diff/L;n=np.array([-u[1],u[0]])
  avg=(a+b)*.5;C=tuple(map(int,avg//1024));S=tuple(map(int,(avg-np.multiply(C,1024))//32))
  for t in templ:
   vs=[]
   for x,y,z in t:
    q=a+diff*x+n*z;vs.append(np.array([q[0],y,q[1]]))
   write_tri(vs,C,S)
  for endpoint,enabled in [(a,p['apost']),(b,p['bpost'])]:
   if not enabled:continue
   for t in post:
    vs=[]
    for x,y,z in t:
     q=endpoint+u*x+n*z;vs.append(np.array([q[0],y,q[1]]))
    write_tri(vs,C,S)
 return groups
near=emit_parts(False);far=emit_parts(True)
# Every near sector has the same named far sector, including tile splits. If only a microscopic near profile crosses
# a seam, reuse a minimal low visual subset there, no extra collision, no active standalone layer.
for g in set(near)-set(far):
 vv,ii,_=near[g];v=vv;ids=ii[:max(3,(len(ii)//12)*3)];far[g]=[v,ids,{}]
for g in set(far)-set(near):
 # Near contains the same visible extent for typical groups; any microscopic far-only sliver is discarded.
 del far[g]
assert set(near)==set(far)
def encode(groups,dst):
 files=[]
 for cell in sorted(set(k[0]for k in groups)):
  ps=sorted([(k,v)for k,v in groups.items()if k[0]==cell and v[1]],key=lambda q:q[0][1]);f=BytesIO();f.write(struct.pack('<4sII',b'RDS4',1,len(ps)));bounds=[];out=[]
  for (_,name),(v,ii,_) in ps:
   for s in [name,'SchoolFence','']:f.write(pack(s))
   x=np.array(v,dtype='<f4');idx=np.array(ii,dtype='<u4');assert np.max(x[:,[0,2]])<=1024.0001 and np.min(x[:,[0,2]])>=-.0001 and idx.max()<len(x)
   xyz=x[idx.reshape(-1,3)][:,:,:3].astype(float);nr=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);assert np.min(np.linalg.norm(nr,axis=1))>1.e-9,('tri degenerate',cell,name)
   f.write(struct.pack('<BBII',0,0,len(v),len(ii)));f.write(x.tobytes());f.write(idx.tobytes())
   lo=x[:,[0,2]].min(0);hi=x[:,[0,2]].max(0);assert max(hi-lo)<80
   bounds.extend([lo.tolist(),hi.tolist()]);out.append({'name':name,'tris':len(ii)//3,'boundsLocalXZ':[lo.tolist(),hi.tolist()]})
  name='School36ArtFence_%d_%d.bytes'%cell;b=f.getvalue();(dst/name).write_bytes(b);files.append({'file':name,'cell':cell,'originWorldXZ':[1024*q for q in cell],'sha256':sha(b),'boundsLocalXZ':[np.min(bounds,0).tolist(),np.max(bounds,0).tolist()],'groups':out})
 return files
N=encode(near,NEAR);F=encode(far,FAR)
assert set((q['cell'][0],q['cell'][1],p['name'])for q in N for p in q['groups'])==set((q['cell'][0],q['cell'][1],p['name'])for q in F for p in q['groups'])
for a,b in zip(N,F):assert sum(g['tris']for g in b['groups'])<sum(g['tris']for g in a['groups'])
# Remove only prior disconnected ornamental geometry from the current installed files. Do NOT mutate them.
def parse(data):
 p=12;out=[];magic,v,n=struct.unpack_from('<4sII',data);assert magic==b'RDS4'and v==1
 for j in range(n):
  st=p;labels=[]
  for k in range(3):ss=struct.unpack_from('<H',data,p)[0];p+=2;labels.append(data[p:p+ss].decode());p+=ss
  so,ro,nv,ni=struct.unpack_from('<BBII',data,p);p+=10+nv*20+ni*4;out.append((labels,so,ro,nv,ni,data[st:p]))
 assert p==len(data);return out
replaces=[]
for nm in ['School36Sports_1_1','School36Landscape_1_1','School36Landscape_1_2']:
 p=Root/(nm+'.bytes');raw=p.read_bytes();old=parse(raw);removed=[v for v in old if v[0][1]=='SchoolFence'];keep=[v for v in old if v[0][1]!='SchoolFence']
 assert all(not v[1]and not v[2]for v in removed)
 new=struct.pack('<4sII',b'RDS4',1,len(keep))+b''.join(v[-1]for v in keep);assert [v[-1]for v in parse(new)]==[v[-1]for v in keep]
 (REPL/p.name).write_bytes(new)
 replaces.append({'file':p.name,'beforeSHA256':sha(raw),'afterSHA256':sha(new),'removedNames':[v[0][0]for v in removed],'removedTriangles':sum(v[4]//3 for v in removed),'unchangedBlocks':len(keep),'unchangedDigest':sha(b''.join(v[-1]for v in keep)),'unchangedPhysicsBlocks':sum(1 for v in keep if v[1])})
# Independent broad geometry QA. All new art panels avoid current existing game roads, pavements, neighbors.
newFoot=union([LineString([p['a'],p['b']]).buffer(.068,cap_style=2)for p in panels])
over=newFoot.intersection(hard).area;assert over<.005,over
bounds=frame.bounds
# Relative counts, no real-world access/perimeter schema in metadata.
manifest={'schema':'School36ArtFenceR4/1','scope':'Original visual artistic landscape surround in existing game art. Not an actual institution/property/security perimeter or access map. Never add colliders or gate/access geometry.','replacements':replaces,'nearResources':N,'farResources':F,'nearTriangles':sum(g['tris']for q in N for g in q['groups']),'farTriangles':sum(g['tris']for q in F for g in q['groups']),'decorativePanels':len(panels),'decorativeArcs':len(runs),'artLengthM':round(frameLen,1),'nativeGroundRoadOverlapM2':round(over,9),'noNewColliders':True,'materialMapping':{'SchoolFence':'Kemerovo/SchoolSports/SchoolFence'},'nearFarNamesIdentical':True,'sourceGuards':guards,'existingPlantPlacementsUnchanged':True}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('READY',manifest['artLengthM'],'m panels',len(panels),'arcs',len(runs),'near/far tris',manifest['nearTriangles'],manifest['farTriangles'],'files',[(r['file'],r['sha256'])for r in N],[(r['file'],r['sha256'])for r in F], 'old',[(r['file'],r['afterSHA256'],len(r['removedNames']))for r in replaces],'overlap',over)
