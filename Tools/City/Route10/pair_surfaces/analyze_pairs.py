#!/usr/bin/env python3
import argparse,collections,math,json,re,statistics
from pathlib import Path
D=Path('/tmp/evolution-route10')

def load(p):return json.loads(Path(p).read_text())
def geometry_file(root,name):
 return root/"geometry"/name if (root/"geometry").is_dir() else (Path(__file__).parent/name if name=="ways_tram.json" else root/"source"/name)
def road_manifests(root):
 return ((root/"road"/"road_manifest.json",root/"road_refinement"/"manifest.json") if (root/"geometry").is_dir() else (root/"roads"/"road_manifest.json",root/"roads"/"refinement"/"manifest.json"))
def norm(a,b):
 d=math.dist(a,b);return ((b[0]-a[0])/d,(b[1]-a[1])/d) if d else (0,0)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def vec(a,b,k=1):return (a[0]+b[0]*k,a[1]+b[1]*k)
def project(p,a,b):
 v=norm(a,b);l=math.dist(a,b);s=max(0,min(l,dot((p[0]-a[0],p[1]-a[1]),v)));return math.dist(p,vec(a,v,s)),s/l if l else 0,v
class Grid:
 def __init__(self):self.g=collections.defaultdict(list)
 def add(self,a,b,data,pad=12):
  for x in range(math.floor((min(a[0],b[0])-pad)/24),math.floor((max(a[0],b[0])+pad)/24)+1):
   for z in range(math.floor((min(a[1],b[1])-pad)/24),math.floor((max(a[1],b[1])+pad)/24)+1):self.g[x,z].append((a,b,data))
 def get(self,p):return self.g.get((math.floor(p[0]/24),math.floor(p[1]/24)),[])
def samples(a,b,step=3):
 l=math.dist(a,b);n=max(1,math.ceil(l/step));return [vec(a,norm(a,b),l*(i+.5)/n) for i in range(n)]
def plan_geom(plan):
 ps=[(r['p']['x'],r['p']['z']) for r in plan['points']];n=len(ps);routes=[]
 for i,a in enumerate(ps):
  b=ps[(i+1)%n];r=plan['points'][i];q=plan['points'][(i+1)%n];d=math.dist(a,b);base=[a,b]
  if r.get('customCurve'):
   fa=r['from_'];ta=r['to'];u=(a[0]+fa['x'],a[1]+fa['z']);v=(b[0]+ta['x'],b[1]+ta['z']);n2=max(2,math.ceil(d/2));
   base=[tuple((1-t)**3*a[k]+3*(1-t)**2*t*u[k]+3*(1-t)*t*t*v[k]+t**3*b[k] for k in (0,1)) for t in (j/n2 for j in range(n2+1))];
  routes.append({'i':i,'points':base,'bed':r['bed'],'stage':r['stage'],'flat':max(abs(r['p']['y']-.1),abs(q['p']['y']-.1))<.13,'raw':r,'direction':0 if i<plan['direction2'] else 1,'length':sum(math.dist(a,b) for a,b in zip(base,base[1:]))})
 return routes

def road_grid(root):
 ks=load(geometry_file(root,'kmc_roads_near.json'));raw={s['id']:s for s in load(geometry_file(root,'roads_near.json'))};rows={ (str(s['id']),tuple(s['cell'])):s for p in road_manifests(root) for s in load(p)['sections'] };g=Grid()
 for r in ks:
  if r['kind']<2:continue
  q=rows.get((str(r['kmc_id']),tuple(r['cell'])),{});w=q.get('width',r['width']);ps=[(p[0],p[2]) for p in r['points']]
  for a,b in zip(ps,ps[1:]):g.add(a,b,{'width':w,'name':raw[r['osm_id']]['name'],'id':r['osm_id'],'highway':raw[r['osm_id']]['highway']},16)
 return g

def legacy_grid(repo):
 # Proven surface classification in existing authored LogovoeDetails, not an external survey.
 txt=(repo/'Game/Assets/Scripts/CityLogovoeRoad.cs').read_text();s=txt[txt.index('private static readonly Vector2[][] LogovoeTram'):txt.index('private static bool LogovoeClip')];g=Grid();idx=0
 for part in re.split(r'new Vector2\[\] \{',s)[1:]:
  ps=[(float(x),float(z)) for x,z in re.findall(r'new\((-?\d+(?:\.\d+)?)f,(-?\d+(?:\.\d+)?)f\)',part)]
  for a,b in zip(ps,ps[1:]):g.add(a,b,idx,12)
  idx+=1
 return g

def analyze(plan,root,repo):
 rs=plan_geom(plan);ri=Grid();road=road_grid(root);legacy=legacy_grid(repo)
 # A bridge may now have a low road deck: protect the mapped rail/bridge corridor by source location as well as native height.
 bridge=Grid()
 for r in load(geometry_file(root,'ways_tram.json')):
  if r['tags'].get('bridge')!='yes':continue
  for part in r['parts']:
   for a,b in zip(part,part[1:]):bridge.add(a,b,{},25)
 for r in rs:
  if any(min((project(p,a,b)[0] for a,b,_ in bridge.get(p)),default=1e6)<22 for p in r['points']):r['flat']=False
 for r in rs:
  for a,b in zip(r['points'],r['points'][1:]):ri.add(a,b,r,12)
 def context(p,v):
  # Effective neighbouring highway width only where direction is aligned, never across a junction.
  best=(9999,None)
  for a,b,o in road.get(p):
   d,t,u=project(p,a,b)
   if abs(dot(u,v))<.9:continue
   d-=o['width']/2
   if d<best[0]:best=(d,o)
  l=[(project(p,a,b)[0],idx) for a,b,idx in legacy.get(p) if abs(dot(norm(a,b),v))>.88]
  if l:
   d,k=min(l)
   if d<3:
    if k>=2 and -1562<p[0]<-1047 and p[1]>-1412:return (best[0],'legacy-ballast')
    if k<2:
     if p[0]>31.62:return (best[0],'legacy-concrete')
     if p[0]<-568:return (best[0],'legacy-ballast')
  return (best[0],'')
 pairs=[];seenedges=set();stats=collections.Counter();votes=collections.defaultdict(list);allpairs={}
 for r in rs:
  if r['direction']!=0 or not r['flat'] or r['stage']!=0:continue
  for a,b in zip(r['points'],r['points'][1:]):
   v=norm(a,b)
   for p in samples(a,b,3):
    cand=[]
    for c,d,q in ri.get(p):
     if q['direction']==r['direction'] or not q['flat'] or q['stage']!=0:continue
     dis,t,u=project(p,c,d)
     if not 2.30<dis<6.5 or dot(u,v)>-.83:continue
     target=vec(c,norm(c,d),math.dist(c,d)*t);cand.append((dis,q['i'],target,u))
    if not cand:continue
    dis,j,target,u=min(cand);q=rs[j];x,y=context(p,v);x2,y2=context(target,u);mid=((p[0]+target[0])/2,(p[1]+target[1])/2);old=(r['bed'],q['bed']);desired=None;why=''
    # The source records actual bed above road only where both tracks occupy the same surface.
    if y and y==y2:
     desired=2 if y=='legacy-ballast' else 1;why=y
    elif y and not y2 and (x2>=-.7 or y=='legacy-concrete'):
     desired=2 if y=='legacy-ballast' else 1;why=y
    elif y2 and not y and (x>=-.7 or y2=='legacy-concrete'):
     desired=2 if y2=='legacy-ballast' else 1;why=y2
    elif old[0]!=old[1]:
     if x<-.55 and x2<-.55:desired=0;why='both genuinely within longitudinal roadway'
     elif min(x,x2)>-.75:
      desired=2 if 2 in old else 1;why='shared dedicated corridor'
     elif max(x,x2)<.55:desired=0;why='both near same roadway surface'
     else:why='different roadway context; preserve'
    if desired is not None:
     votes[r['i']].append(desired);votes[j].append(desired)
    if desired is not None or (old[0]==old[1] and not (min(x,x2)<-1.3 and max(x,x2)>1.3)):
     k=(r['i'],j);allpairs[k]=(p,target)
    if old[0]!=old[1] or (desired is not None and (old[0]!=desired or old[1]!=desired)):
     info={'i':r['i'],'j':j,'p':list(p),'q':list(target),'mid':list(mid),'distance':round(dis,3),'old':list(old),'roadEdges':[round(x,3),round(x2,3)],'evidence':[y,y2],'desired':desired,'reason':why};pairs.append(info);stats[(old,desired,why)]+=1
 # Per-edge vote; do not touch authored/bridge or genuinely distinct context.
 changes={i:collections.Counter(v).most_common(1)[0][0] for i,v in votes.items() if collections.Counter(v).most_common(1)[0][0]!=rs[i]['bed']}
 print('samples mismatch/reclassified',len(pairs),'edge changes',len(changes),'matched votes',len(votes));print('stats',stats);print('changes old/new',collections.Counter((rs[i]['bed'],v) for i,v in changes.items()))
 return rs,pairs,votes,changes,allpairs
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--plan',type=Path,required=True);a.add_argument('--repo',type=Path,required=True);a.add_argument('--root',type=Path,required=True);a.add_argument('--out',type=Path);n=a.parse_args();rs,pp,v,c,ap=analyze(load(n.plan),n.root,n.repo);out={'pairs':pp,'matchedPairs':len(ap),'changes':[{'edgeIndex':i,'oldBed':rs[i]['bed'],'bed':b,'points':rs[i]['points']} for i,b in c.items()]};
 if n.out:n.out.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
