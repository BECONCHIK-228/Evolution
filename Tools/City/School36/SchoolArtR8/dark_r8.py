"""One safe fictional art continuity link and deliberate ornament finials; existing dark artwork near unchanged, robust low silhouette."""
from dark_graph import *
# Current graph is entirely old game-art mesh topology. Join only the one safe short art break, never reconstruct a real property boundary.
chosen=[];used=set()
for _,i,j,q,L,u,v in sorted(cands,key=lambda z:z[0]):
 if i in used or j in used:continue
 if tuple(map(int,cluster[i]//1024))!=(1,1)or tuple(map(int,cluster[j]//1024))!=(1,1):continue
 chosen.append((i,j,q));used.update([i,j]);break
panels=[];postKeys=set()
for j,(i,k,l)in enumerate(chosen):
 n=max(1,int(round(l.length/2.42)));ps=[np.array(l.interpolate(l.length*u/n).coords[0]) for u in range(n+1)]
 for ii,(a,b)in enumerate(zip(ps,ps[1:])):
  q=LineString([a,b]).buffer(.09,cap_style=2)
  if q.intersects(BAD):continue
  # Same ornamental motif; no additional post at any pre-existing decorative endpoint.
  p={'a':a,'b':b,'run':j,'apost':ii>0,'bpost':False};panels.append(p)
# Select finite decorative caps for visible independent art ends. Never add anything across an existing game path.
ends=[]
for i in END:
 p=cluster[i]
 if i in used or tuple(map(int,p//1024))!=(1,1)or Point(*p).buffer(.09).intersects(BAD):continue
 ends.append(i)
caps=[]
for j in range(12):
 q=[i for i in ends if i not in caps and all(math.dist(cluster[i],cluster[k])>12 for k in caps)]
 if not q:break
 k=max(q,key=lambda i:min([math.dist(cluster[i],cluster[w])for w in caps],default=50)+min(20,len(comps[labels[i]])))
 caps.append(k)
print('ornamental join',len(chosen),'panels',len(panels),'decorative terminal cap accents',len(caps),flush=True)
assert panels or caps
# R4 shared art module recipe, robust lower level profile for new link matching the R8 distant silhouette.
text=(HERE8.parent/'R4/fence_r4.py').read_text();orig=text[text.index('def buildTemplate(low=False):'):text.index('# Grouping by cell+32m sector')];new=orig.replace('for yy in [.18,1.08,1.62]:cube(0,yy-.019,-.020,1,yy+.019,.020)','for y0,y1 in ([(.075,.285),(1.027,1.133),(1.50,1.69)] if low else [(.161,.199),(1.061,1.099),(1.601,1.639)]):cube(0,y0,-.020,1,y1,.020)').replace('7 if low else 12','5 if low else 12').replace('u-.006','u-.018').replace('u+.006','u+.018').replace('.014 if low else .012','.038 if low else .012')
ns={'np':np,'math':math};exec(orig,ns);nearT=ns['buildTemplate'];exec(new,ns);lowT=ns['buildTemplate'];postT=ns['postTemplate'];ns['buildTemplate']=lambda low=False:lowT(low)if low else nearT(low);ns['postTemplate']=postT
source=text[text.index('def emit_parts(low=False):'):text.index('near=emit_parts(False);far=emit_parts(True)')].replace('ArtFenceSector_','ArtR8LinkSector_');ns.update({'panels':panels,'defaultdict':defaultdict,'Counter':Counter});exec(source,ns);N=ns['emit_parts'](False);F=ns['emit_parts'](True)
for k in set(F)-set(N):del F[k]
for k in set(N)-set(F):
 v,i,_=N[k];F[k]=[v,i[:max(3,(len(i)//12)*3)],{}]
assert set(N)==set(F)
# Decorative rounded post cap shape on EXISTING artwork terminals, no support/collider or access mechanism.
# Generic standardized ornamental dome, not based on a real security post. Keep XZ footprint close to old art post.
def add_caps(g,low=False):
 for i in caps:
  p=cluster[i];sec=tuple(map(int,(p-1024)//32));name=f'ArtR8Finial_{sec[0]:02d}_{sec[1]:02d}';k=((1,1),name)
  if k not in g:g[k]=[[],[],{}]
  v,ids,seen=g[k];n=5 if low else 8;M=2 if low else 3
  # Rounded ornamental bead resting on the old post, with small finite art crown. No extra vertical panel through walkable space.
  rings=[]
  for j in range(1,M+1):
   theta=math.pi*j/(M+1);r=.087*math.sin(theta);y=1.77-.069*math.cos(theta);rings.append([(p[0]+r*math.cos(a*2*math.pi/n),y,p[1]+r*math.sin(a*2*math.pi/n))for a in range(n)])
  lowp=(p[0],1.701,p[1]);hip=(p[0],1.839,p[1]);tris=[]
  for j in range(n):k1=(j+1)%n;tris.append((lowp,rings[0][j],rings[0][k1]));tris.append((hip,rings[-1][k1],rings[-1][j]))
  for a,b in zip(rings,rings[1:]):
   for j in range(n):k1=(j+1)%n;tris.extend([(a[j],b[j],b[k1]),(a[j],b[k1],a[k1])])
  for tri in tris:
   for x,y,z in tri:
    w=(round(x-1024,5),round(y,5),round(z-1024,5),round(x/4,5),round(z/4,5))
    if w not in seen:seen[w]=len(v);v.append(w)
    ids.append(seen[w])
add_caps(N,False);add_caps(F,True);assert set(N)==set(F)
# R7 extra decorative resource near remains byte-identical for all existing blocks; far uses R8 robust rail profiles, same groups, plus new LOD art.
baseNear=(R7WORK/'dark-art/School36ArtFenceR7_1_1.bytes').read_bytes();baseFar=(R7WORK/'dark-art/School36ArtFenceR7_1_1_Low.bytes').read_bytes();farRob=(HERE8/'far-profile/School36ArtFenceR7_1_1_Low.bytes').read_bytes();assert sha(baseNear)=='0f79958ae4b4a06c9db1da38420a443ae07b18efdf030f87986dccb56a4be749' and sha(baseFar)=='11facf6a394e477db68ff90b66e023fed330528c7c4f4ad1eff17184938c840e';assert sha(farRob)=='94b9bc3b7617340785c003031b8799fba6e12e8f6babb53c9dad28e39f3de3da'
nb=[q['block']for q in parse(baseNear)];fb=[q['block']for q in parse(farRob)];info=[]
for k in sorted(N):
 cell,name=k;assert cell==(1,1);parts=[]
 for G in (N,F):
  v,i,_=G[k];v=np.asarray(v,dtype=np.float32);i=np.asarray(i,dtype=np.uint32).reshape(-1,3);q=v[i,:3].astype(float);norm=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1);assert (norm>8e-9).all() and v[:,[0,2]].min()>=-.000001 and v[:,[0,2]].max()<=1024.0001;parts.append((pack(name,'SchoolFence',v,i),len(i),v))
 assert parts[1][1]<parts[0][1];nb.append(parts[0][0]);fb.append(parts[1][0]);info.append({'name':name,'nearTriangles':parts[0][1],'farTriangles':parts[1][1],'boundsLocalXZ':[parts[0][2][:,[0,2]].min(0).tolist(),parts[0][2][:,[0,2]].max(0).tolist()]})
a,b=encode(nb),encode(fb);ra,rb=parse(a),parse(b);assert len(ra)==len(rb)and [r['name']for r in ra]==[r['name']for r in rb]and [r['block']for r in ra[:5]]==[r['block']for r in parse(baseNear)]
P=HERE8/'dark-art';P.mkdir(exist_ok=True);name='School36ArtFenceR7_1_1.bytes';name2='School36ArtFenceR7_1_1_Low.bytes';(P/name).write_bytes(a);(P/name2).write_bytes(b)
foot=union([LineString([p['a'],p['b']]).buffer(.07,cap_style=2)for p in panels]);assert foot.intersection(BAD).area<1e-8
# Witnesses of the same invented decorative run at increasing art-camera distances (not entrance/navigation information).
if chosen:
 l=chosen[0][2];m=np.array(l.interpolate(.5,normalized=True).coords[0]);q0=np.array(l.interpolate(.3,normalized=True).coords[0]);q1=np.array(l.interpolate(.7,normalized=True).coords[0]);u=(q1-q0)/np.linalg.norm(q1-q0);n=np.array([-u[1],u[0]])
else:m=cluster[caps[0]];u=np.array([.6,.8]);n=np.array([-u[1],u[0]])
cam=[]
for label,dist,h in [('close',12,1.7),('medium',48,6),('far',110,19)]:
 p=m+n*dist-u*dist*.18;cam.append({'key':'dark-art-same-view-'+label,'eye':[float(p[0]),h,float(p[1])],'target':[float(m[0]),1.25,float(m[1])],'fov':58})
meta={'schema':'GameArtDarkFinishingR8/1','nearFile':name,'farFile':name2,'oldNearSHA256':sha(baseNear),'oldFarSHA256':sha(baseFar),'nearSHA256':sha(a),'farSHA256':sha(b),'existingFiveNearGroupsByteExact':True,'existingFiveFarProfilesSameXZUVIndicesReinforcedYOnly':True,'groups':[{'name':r['name'],'nearTriangles':len(r['ii']),'farTriangles':len(rb[i]['ii'])}for i,r in enumerate(ra)],'addedOnly':info,'artConnectorLengthM':sum(math.dist(p['a'],p['b'])for p in panels),'newArtConnectorPanels':len(panels),'decorativeEndFinials':len(caps),'guardOverlapM2':foot.intersection(BAD).area,'noChangeToPriorPlantsRoadsSportOrOtherGround':True,'noActualGateOrAccess':True,'noCollider':True,'noNewMaterials':True,'cameras':cam};(P/'manifest.json').write_text(json.dumps(meta,indent=2));print({k:v for k,v in meta.items()if k not in ('groups','addedOnly')})
