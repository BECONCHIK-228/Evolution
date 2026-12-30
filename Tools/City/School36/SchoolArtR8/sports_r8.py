"""Three complete independent decorative GAME court screen frames; no actual gate, entrance, height, or access reconstruction."""
from pathlib import Path
import sys
HERE8=Path(__file__).parent;R7WORK=HERE8.parent/'R7';sys.path.insert(0,str(R7WORK));from context_r7 import *
from collections import defaultdict
# All R7 scene resources preserved except the requested sport-screen visual payload.
R7SEALED=HERE8.parent.parent/'SchoolRefineR7/package-final/payload/Game/Assets/Resources/Kemerovo';source=(R7WORK/'sport-screens/manifest.json');prev=json.loads(source.read_text());oldNear=(R7WORK/'sport-screens'/prev['nearFile']).read_bytes();oldFar=(R7WORK/'sport-screens'/prev['farFile']).read_bytes();assert sha(oldNear)==prev['nearSHA256']and sha(oldFar)==prev['farSHA256']
def lineparts(g):return [g]if g.geom_type=='LineString'and g.length>0 else [p for q in getattr(g,'geoms',[])for p in lineparts(q)]
# Reuse original R7 aesthetically invented field-only backstops exactly; no real source location or field access.
field=STYPES['SchoolTurf'];courts=union([STYPES[k]for k in ('SchoolCourtRed','SchoolCourtDark','SchoolCourtGreen')]);block=union([HARD.buffer(.12),PROTECTED.buffer(.05),OLDFENCE.buffer(.60),ROOTGUARD.buffer(.23)]);play=union(list(STYPES.values()));zones=[];runs=[];runlabel=[]
src=(R7WORK/'sport_screens.py').read_text();f=src[src.index('def find_edge'):src.index("for k,p,which in [('field',field,'short')")];exec(f)
for val,i,seq in find_edge(field,'field','short'):
 for l in seq:
  if l.length>=7:runs.append(l);runlabel.append('field')
H=3.25;panels=[];postKeys=set()
for j,l in enumerate(runs):
 n=max(1,int(round(l.length/2.5)));p=[np.array(l.interpolate(l.length*i/n).coords[0])for i in range(n+1)]
 for a,b in zip(p,p[1:]):
  foot=LineString([a,b]).buffer(.05,cap_style=2)
  if foot.intersects(block)or foot.intersects(play):continue
  panels.append({'a':a,'b':b,'pa':tuple(np.round(a,3)),'pb':tuple(np.round(b,3)),'run':j,'court':'field'})
numField=len(panels);assert numField>4
# Independent generic complete artwork screens on decorative borders of already-authored three game courts.
# These are visual enclosures only: closed artistic loops, no actual perimeter survey or access/lock details, no colliders.
keys=['SchoolCourtRed','SchoolCourtDark','SchoolCourtGreen'];short=['Red','Dark','Green'];rects=[];infos=[];newFoot=[]
_,sportData=load('School36Sports_1_1.bytes');sportParts=parse(sportData);courtMark={k:union([geom(q)for q in sportParts if q['name'].startswith('SportFlush_'+k+'_Line_')])for k in keys}
# Include R7's added ornamental elements as visual exclusion only, never trace them as a real property boundary.
newDark=[]
for p in (R7WORK/'dark-art').glob('*_Low.bytes'):
 for r in parse(p.read_bytes()):
  v=r['v'];t=v[r['ii']]
  for tri in t[np.all((t[:,:,1]>1.58)&(t[:,:,1]<1.67),axis=1)]:
   q=tri[:,[0,2]].astype(float)+1024;L,i,j=max((math.dist(q[i],q[j]),i,j)for i,j in [(0,1),(1,2),(0,2)])
   if L>.5:newDark.append(LineString([q[i],q[j]]))
DARK=OLDFENCE.union(union(newDark));# Existing accepted GAME courts already visually obscure any native terrain/footway under their artwork.
# Protect all native street surfaces exposed outside these old art surfaces; forbid visual blockers on them.
visibleNative=ca.ST.difference(courts)
guard=union([ca.nativeBuilding.buffer(.45),OTHER.buffer(.25),visibleNative,ROOTGUARD.buffer(.07),DARK.buffer(.12),STYPES['SchoolTrack'].buffer(.08),field.buffer(.10)])
for key,label in zip(keys,short):
 court=STYPES[key];rect=court.minimum_rotated_rectangle;other=union([STYPES[k]for k in keys if k!=key]);sc=None
 # Generic small art border around the game rectangle. Tight adjacent decorative frames use independent posts (no user ingress geometry).
 for off in (.13,.10,.08,.065,.045,-.06,-.12,-.18,-.24,-.30,-.38,-.44,-.50,-.56,-.62,-.68):
  ring=rect.buffer(off,join_style=2).boundary;F=ring.buffer(.048,cap_style=2)
  if F.intersection(other).area<1e-8 and F.intersection(courtMark[key]).area<1e-8 and F.intersection(guard).area<1e-8 and all(F.intersection(q).area<1e-8 for q in newFoot):sc=ring;break
  print('art border trial',label,off,round(F.intersection(other).area,4),round(F.intersection(courtMark[key]).area,4),round(F.intersection(guard).area,4),flush=True)
 if sc is None:raise AssertionError(('no safe game-only art border',label,rect.bounds))
 rects.append(sc);newFoot.append(F);pos=np.asarray(sc.coords);start=len(panels)
 for i,(a,b)in enumerate(zip(pos,pos[1:])):
  a=np.asarray(a);b=np.asarray(b);L=np.linalg.norm(b-a);n=max(1,int(round(L/2.45)))
  pp=[a+(b-a)*t/n for t in range(n+1)]
  for u,v in zip(pp,pp[1:]):
   panels.append({'a':u,'b':v,'pa':tuple(np.round(u,3)),'pb':tuple(np.round(v,3)),'run':i,'court':label})
 count=len(panels)-start;infos.append({'artCourt':label,'completeVisualLoop':True,'visualPanels':count,'sameGenericArtHeight':True,'noCollider':True,'outerCourtArtSurfaceOverlapM2':F.intersection(court).area,'paintedCourtMarkingOverlapM2':F.intersection(courtMark[key]).area,'guardOverlapM2':F.intersection(guard).area})
# Reuse R7 visual mesh recipes and toned material GUIDs. Every court has a separate sector identity for editing/LOD.
emitSrc=src[src.index('def emit(low):'):src.index('N0,ni=emit(False);F0,fi=emit(True)')]
emitSrc=emitSrc.replace("name=f'BallNetSector_{sec[0]:02d}_{sec[1]:02d}'","name=(f'BallNetSector_{sec[0]:02d}_{sec[1]:02d}' if p['court']=='field' else f'BallNetCourt{p[\"court\"]}_{sec[0]:02d}_{sec[1]:02d}')")
exec(emitSrc);N0,ni=emit(False);F0,fi=emit(True);assert {(p['name'],p['mat'])for p in ni}=={(p['name'],p['mat'])for p in fi}
# Confirm exact old game field meshes preserved where original sectors were pure field. For sectors that formerly mixed court art, field component is generated identically.
def byname(b):return {r['name']:r for r in parse(b)}
A,B,C,E=byname(oldNear),byname(oldFar),byname(N0),byname(F0);fieldnames=[p['name']for p in ni if p['name'].startswith('BallNetSector_')];samefield=[n for n in fieldnames if n in A and C[n]['block']==A[n]['block']and E[n]['block']==B[n]['block']]
assert sum(p['triangles']for p in fi)<sum(p['triangles']for p in ni)
P=HERE8/'sport-enclosures';P.mkdir(exist_ok=True);name=prev['nearFile'];name2=prev['farFile'];(P/name).write_bytes(N0);(P/name2).write_bytes(F0)
# Game-only artistic close camera, facing the three sports compositions from a neutral external point. No gate/route camera.
center=np.array(courts.centroid.coords[0]);view={'key':'independent-court-art','eye':[float(center[0]-34),18,float(center[1]-31)],'target':[float(center[0]),2,float(center[1])],'fov':58}
meta={'schema':'GameArtSchoolCourtFramesR8/1','oldNearSHA256':sha(oldNear),'oldFarSHA256':sha(oldFar),'nearFile':name,'farFile':name2,'nearSHA256':sha(N0),'farSHA256':sha(F0),'nearGroups':ni,'farGroups':fi,'gameCourts':infos,'oldFieldBackstopPanelsRetained':numField,'oldPureFieldGroupsByteExact':samefield,'nearTriangles':sum(p['triangles']for p in ni),'farTriangles':sum(p['triangles']for p in fi),'panels':len(panels),'sameR7MaterialsAndTexture':True,'noNewAssets':True,'noCollider':True,'noActualGateOrAccess':True,'cameras':[view]};(P/'manifest.json').write_text(json.dumps(meta,indent=2));print({k:v for k,v in meta.items()if k not in ('nearGroups','farGroups')})
