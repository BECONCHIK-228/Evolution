"""Additional non-operational ornamental game-art spans, not a tracing of actual enclosure, gates or access."""
from context_r7 import *
def lineparts(g):return [g]if g.geom_type=='LineString'and g.length>0 else [p for q in getattr(g,'geoms',[])for p in lineparts(q)]
# R4 already invented a stylized artistic framing composition from the existing game's architecture and art footprint.
# Retain those specific blocks and add only a few visual returns in empty game-art zones where views lacked framing.
base=union([ca.AG,ca.school]).buffer(14,quad_segs=8,join_style=1).buffer(-11,quad_segs=8,join_style=1);base=max(polys(base),key=lambda p:p.area).simplify(3.2,preserve_topology=True);center=np.array(base.centroid.coords[0])
sp=[]
for r in parse((HERE/'sport-screens/School36SportsNet_1_1.bytes').read_bytes()):
 if r['mat']!='SchoolBallNet':continue
 t=r['v'][r['ii']]
 for tri in t[np.all((t[:,:,1]>.19)&(t[:,:,1]<.26),axis=1)]:
  q=tri[:,[0,2]].astype(float)+1024
  ll,i,j=max((math.dist(q[i],q[j]),i,j)for i,j in [(0,1),(1,2),(0,2)])
  if ll>.5:sp.append(LineString([q[i],q[j]]))
SPNET=union(sp);pub=union([geom(r)for r in parse((HERE/'public-walk/School36PublicWalk_1_1.bytes').read_bytes())]);block=union([HARD.buffer(.21),PROTECTED.buffer(.16),ROOTGUARD.buffer(.52),OLDFENCE.buffer(4.0),SPNET.buffer(.55),pub.buffer(.2)])
# Select different broad views of the original fictional artwork, with art gaps kept at old hard surfaces.
# Coordinates are generic game art from previously authored geometry, not observed real boundary lines.
choices=[(2.4,'SE'),(-1.7,'NW'),(-2.8,'SW'),(5.0,'N')];runs=[];run_labels=[]
def dirtest(v,label):
 x,z=v
 if label=='SE':return x>20 and z<-20
 if label=='NW':return x<-20 and z>20
 if label=='SW':return x<-20 and z<-20
 return z>55
def candidates(off,label):
 g=base.buffer(off,quad_segs=6,join_style=1)
 if g.is_empty:return []
 q=max(polys(g),key=lambda p:p.area).boundary.intersection(FRAME).difference(block)
 if runs:q=q.difference(union(runs).buffer(3.2))
 return [l for l in lineparts(q)if l.length>10 and dirtest(np.array(l.interpolate(.5,normalized=True).coords[0])-center,label)]
for off,label in choices:
 cs=candidates(off,label)
 if not cs:
  for o in [3.8,-1.7,-2.8,2.4]:
   cs.extend(candidates(o,label))
 if not cs:continue
 l=max(cs,key=lambda p:p.length);runs.append(l);run_labels.append(label)
print('extra decorative spans',[(s,round(l.length,2))for s,l in zip(run_labels,runs)],flush=True)
assert len(runs)>=3 and sum(l.length for l in runs)>45
# Reuse the exact existing artistic wave/diamond motif and R6 low silhouette, not new real fence features.
# Same generic scale as R4. Do not add any gate, lock, access, or functional collision.
text=(HERE.parent/'R4/fence_r4.py').read_text();templ=text[text.index('def buildTemplate(low=False):'):text.index('# Grouping by cell+32m sector')]
templ=templ.replace('for yy in [.18,1.08,1.62]:cube(0,yy-.019,-.020,1,yy+.019,.020)','for yy in [.18,1.08,1.62]:cube(0,yy-(.032 if low else .019),-.020,1,yy+(.032 if low else .019),.020)').replace('7 if low else 12','5 if low else 12').replace('u-.006','u-.018').replace('u+.006','u+.018').replace('.014 if low else .012','.038 if low else .012')
# R6's near rods actually remain the old R4 original; only low visual planes use wider rods. Reuse originals for near.
origtempl=text[text.index('def buildTemplate(low=False):'):text.index('# Grouping by cell+32m sector')]
ns={'np':np,'math':math};exec(origtempl,ns);nearT=ns['buildTemplate'];exec(templ,ns);lowT=ns['buildTemplate'];postT=ns['postTemplate'];ns['buildTemplate']=lambda low=False:lowT(low)if low else nearT(low);ns['postTemplate']=postT
# Same existing R4 packing, cell seam split and 32m artistic groups. Use new names, never mutate old near/far blocks.
source=text[text.index('def emit_parts(low=False):'):text.index('near=emit_parts(False);far=emit_parts(True)')];source=source.replace('ArtFenceSector_','ArtR7Sector_')
panels=[];postKeys=set()
for j,l in enumerate(runs):
 n=max(1,int(round(l.length/2.42)));ps=[np.array(l.interpolate(l.length*i/n).coords[0])for i in range(n+1)]
 for a,b in zip(ps,ps[1:]):
  if math.dist(a,b)<.3:continue
  q=LineString([a,b]).buffer(.09,cap_style=2)
  if q.intersects(block):continue
  p={'a':a,'b':b,'run':j};
  for k in ('a','b'):
   v=tuple(np.round(p[k],3));p[k+'post']=v not in postKeys;postKeys.add(v)
  panels.append(p)
assert len(panels)>=15
ns.update({'panels':panels,'defaultdict':defaultdict,'Counter':Counter});exec(source,ns);N=ns['emit_parts'](False);F=ns['emit_parts'](True)
# Preserve matching names across any cell clipping; negligible far-only seam pieces are ignored.
for k in set(F)-set(N):del F[k]
for k in set(N)-set(F):
 v,i,_=N[k];F[k]=[v,i[:max(3,(len(i)//12)*3)],{}]
assert set(N)==set(F)
P=HERE/'dark-art';P.mkdir(exist_ok=True);files=[]
for cell in sorted(set(k[0]for k in N)):
 inf=[];near=[];far=[]
 for k in sorted([q for q in N if q[0]==cell]):
  name=k[1];m=[]
  for q in [N[k],F[k]]:
   v,i,_=q;v=np.asarray(v,dtype=np.float32);i=np.asarray(i,dtype=np.uint32).reshape(-1,3);tr=v[i,:3].astype(float);norm=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1);assert (norm>8e-9).all()and v[:,[0,2]].min()>=-.00001 and v[:,[0,2]].max()<=1024.0001
   m.append((pack(name,'SchoolFence',v,i),len(i),v[:,[0,2]].min(0).tolist(),v[:,[0,2]].max(0).tolist()))
  assert m[1][1]<m[0][1];near.append(m[0][0]);far.append(m[1][0]);inf.append({'name':name,'nearTris':m[0][1],'farTris':m[1][1],'boundsLocalXZ':[m[0][2],m[0][3]]})
 a,b=encode(near),encode(far);st='School36ArtFenceR7_%d_%d'%cell;(P/(st+'.bytes')).write_bytes(a);(P/(st+'_Low.bytes')).write_bytes(b);files.append({'resource':st,'cell':cell,'nearFile':st+'.bytes','farFile':st+'_Low.bytes','nearSHA256':sha(a),'farSHA256':sha(b),'groups':inf,'nearTriangles':sum(q['nearTris']for q in inf),'farTriangles':sum(q['farTris']for q in inf)})
foot=union([LineString([p['a'],p['b']]).buffer(.07,cap_style=2)for p in panels]);assert foot.intersection(block).area<1e-8
# Four high-level views are game artwork inspection perspectives, not real navigation/entrance geometry.
X,Z=center;V=[(0,-195),(195,0),(0,195),(-195,0)];cameras=[{'key':'art-ornament-overview-'+s,'eye':[float(X+dx),120,float(Z+dz)],'target':[float(X),5,float(Z)],'fov':58}for s,(dx,dz)in zip(['south','east','north','west'],V)]
meta={'schema':'GameArtSchoolOrnamentR7/1','files':files,'oldR6ArtFenceNearUnchanged':True,'oldR6ArtFenceFarUnchanged':True,'existing28GroupsUnchanged':True,'decorativeRunsByView':run_labels,'visualLengthM':sum(math.dist(p['a'],p['b'])for p in panels),'panelCount':len(panels),'visualOnly':True,'noCollider':True,'noGateAccessOrActualPerimeter':True,'existingGameGuardOverlapM2':foot.intersection(block).area,'nearTriangles':sum(f['nearTriangles']for f in files),'farTriangles':sum(f['farTriangles']for f in files),'cameras':cameras};(P/'manifest.json').write_text(json.dumps(meta,indent=2));print({k:v for k,v in meta.items()if k not in ('files','cameras')});print([(f['resource'],f['nearSHA256'],f['farSHA256'],len(f['groups']))for f in files])
