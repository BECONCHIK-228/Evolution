#!/usr/bin/env python3
"""Targeted route №10 approach repair. Only source-connected OSM highway fragments.
Keeps all earlier profiles and author's work; stages deterministic Unity-native overrides.
"""
import argparse,collections,hashlib,importlib.util,json,math,re,sys
from pathlib import Path
D=Path('/tmp/evolution-route10')
# The discovery phase uses source geometry, original profile manifest and already validated fixtures.
# Replay only requires the emitted plan, frozen ManualEdits and original CityDetails.cs.

def load(p):return json.loads(p.read_text())
def uid(s):return str(s['id']),tuple(s['cell'])
def xz(p):return p[0],p[2]
def dist(a,b):return math.dist(a,b)
def unit(a,b):
 l=dist(a,b);return ((b[0]-a[0])/l,(b[1]-a[1])/l) if l else (0,0)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def vec(a,b,k=1):return (a[0]+b[0]*k,a[1]+b[1]*k)
def project(p,a,b):
 v=unit(a,b);d=max(0,min(dist(a,b),dot((p[0]-a[0],p[1]-a[1]),v)));return dist(p,vec(a,v,d))
def samples(ps,step=3):
 for a,b in zip(ps,ps[1:]):
  n=max(1,math.ceil(dist(a,b)/step));v=unit(a,b)
  for i in range(n):yield vec(a,v,dist(a,b)*(i+.5)/n),v

def importmod(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def build(repo,root):
 base=importmod('routebase',root/'road/build_roads.py'); lighting=importmod('lightgeo',root/'lighting/build_lighting.py')
 original_manifest=load(root/'road/road_manifest.json'); originals=original_manifest['sections']; named={r['osmId']:r for r in originals if r['status']=='profile'}; old={uid(r):r for r in originals};raw=load(root/'geometry/roads_near.json');kmc=load(root/'geometry/kmc_roads_near.json');allways={r['id']:r for r in raw};graph=collections.defaultdict(set)
 for r in raw:
  for p in r['parts']:
   for n in p:graph[tuple(n)].add(r['id'])
 cover=load(root/'coverage/coverage.json');protected=set(cover['protectedKmcIds']);prOsm=set(cover['protectedOsmWayIds']);bridge=load(root/'geometry/approach_heights.json');bridge_ids=set(bridge['core'])|{int(k) for k in bridge['rows']}
 rt=load(root/'route.json');rail=base.Index()
 for tr in rt['tracks']:
  for a,b in zip(tr['points'],tr['points'][1:]):rail.line(a,b,None,30)
 obstacles=lighting.Spatial()
 # Five route-generated signal poles are being relocated by the scenery agent; never ignore authored poles.
 relocated_signals={'2344d008013652e8806e8e43e908b3da','492bf8317b7a5984b20cf324c116f221','5b885191a0f257308fa9d55cd0c35c44','575808247ded5f2eac88c7652d1e8b4d','32cceff08fc6568fab5285f312799dd9'}
 station_widening={52034580,289026104,983592027,1564672801}
 for o in load(root/'lighting/manifest.json')['objects']:p=xz(o['position']);obstacles.add(p,p,{'kind':'lamp'},18)
 for o in load(root/'streetscape/manifest.json')['objects']:
  if o['kind'] not in {'Zebra','Curb','TramPlatform'}:p=xz(o['position']);obstacles.add(p,p,{'kind':o['kind'],'id':o['id']},18)
 for s in load(root/'wires/wire_manifest.json')['supports']:
  for o in s['poles']:p=xz(o);obstacles.add(p,p,{'kind':'wire pole'},18)
 origin=[p for r in originals for p in r['points']];tiles={(math.floor((p[0]+dx)/1024),math.floor((p[1]+dz)/1024)) for p in origin for dx in [-300,0,300] for dz in [-300,0,300]}; buildings=lighting.building_grid(repo,tiles)
 existing_file=(root/'road/ManualEdits.asset').read_text();block=existing_file.split('  roads:',1)[1].split('  surfaces:',1)[0];native=set()
 for c in re.split(r'^  - ',block,flags=re.M)[1:]:
  m=re.search(r'^(?:    )?id: (\S+)\s*$',c,re.M);xy=re.search(r'cell: \{x: (-?\d+), y: (-?\d+)\}',c)
  if m and xy:native.add((m[1],(int(xy[1]),int(xy[2]))))
 rows=[];skips=[]
 for s in kmc:
  key=(str(s['kmc_id']),tuple(s['cell']));o=allways[s['osm_id']];t=o['tags'];way=o['id'];ps=[xz(p) for p in s['points']];length=sum(dist(a,b) for a,b in zip(ps,ps[1:]));hw=o['highway'];
  if key in old or key in native or key[0] in protected or way in prOsm or way in bridge_ids or s['kind']<2 or hw not in ('primary','secondary','tertiary','primary_link','tertiary_link') or not t.get('lanes','').isdigit() or t.get('bridge') or not (12<=length<=220) or o['min_distance_to_route_m']>48:continue
  nodes={tuple(p) for part in o['parts'] for p in [part[0],part[-1]]};links=sorted(set().union(*(graph[n] for n in nodes))&set(named)-{way});
  if not links:continue
  # Don't add anything to specialized authored corridors. This is intentionally a small patch.
  if any(lighting.polygon(p,z['polygon']) for p,v in samples(ps) for z in cover['zones']):skips.append((way,'authored zone'));continue
  lanes=int(t['lanes']);one=t.get('oneway')=='yes';width=float(s['width']);target=round(max(width,min(width+3,lanes*3.25)),2)
  # The only positively identified connector with explicit lanes: stock class default 9m was broad.
  # Use a conservative 6.5m two-lane road, no new sidewalks across the median, no new physical curbs.
  islink=hw.endswith('_link')
  if islink:
   if way!=134365676:continue
   target=6.5
  # Preserve as-is if the mapped lane count would need unverified large widening.
  if lanes>1 and target/lanes<2.6:skips.append((way,'ambiguous width / lane count'));continue
  same=[named[w] for w in links if named[w]['name']==o['name'] and named[w]['lanes']==lanes and named[w]['profile']['oneWay']==one]
  if same and not islink:target=min(width+3,max(width,same[0]['width']))
  unsafe=False
  if target>width+.05:
   for p,v in samples(ps,2):
    n=(v[1],-v[0]);
    for side in (-1,1):
     q=vec(p,n,side*(target/2+.1))
     if not lighting.clear_buildings(q,buildings):unsafe=True;break
     # Existing lamp, wire support, sign etc must stay out of expanded driving surface.
     for a,b,k in obstacles.grid.get(lighting.key(p),[]):
      if way in station_widening and k.get('id') in relocated_signals:continue
      d=min(project(a,c,d) for c,d in zip(ps,ps[1:]))
      if width/2-.05<d<target/2+.30:unsafe=True;break
     if unsafe:break
    if unsafe:break
    for d,alignment,_,_,_ in rail.distances(p,v):
     if alignment>.80 and width/2+1.7<d<target/2+1.7:unsafe=True;break
    if unsafe:break
   if unsafe:
    if width/lanes<2.6:skips.append((way,'widening may obstruct existing object'));continue
    target=width
  if lanes<=1 and not same:skips.append((way,'single lane ambiguous width'));continue
  # Match neighbouring native profile attributes when same arterial/lane count; otherwise preserve old sidewalk extent.
  if same and not islink:
   prof=dict(same[0]['profile']);prof['curbs']=False;prof['carriageway']=False
  else:
   prof={'lanes':lanes,'oneWay':one,'left':0. if one else 1.4,'right':1.4,'markings':True,'curbs':False,'smooth':False,'dashed':True,'avenue':False,'carriageway':False,'guardrail':False,'verge':0,'measuredBed':0}
   if islink:prof.update(left=0.,right=0.,markings=True)
  for side in ('left','right'):
   tag=t.get('sidewalk:'+side,t.get('sidewalk',''))
   if tag in ('no','none','separate'):prof[side]=0.
  rows.append({'id':key[0],'osmId':way,'cell':list(key[1]),'name':o['name'] or 'Разворотный съезд Кузнецкого проспекта','width':round(target,2),'oldWidth':width,'lanes':lanes,'points':ps,'status':'profile','tags':t,'profile':prof,'lengthM':round(length,3),'connectedProfileWays':links,'protection':'','reason':'Mapped lane count at connected approach; no new axis'})
 # Matching lane counts/widths, same-name explicit OSM shared endpoint, comparable path bearings only.
 selected=[r for r in originals+rows if r['status']=='profile'];endpts=collections.defaultdict(list)
 for r in selected:
  for end in (0,-1):
   p=tuple(r['points'][end]);adj=r['points'][1 if end==0 else -2];v=unit(p,adj)
   endpts[(tuple(r['cell']),round(p[0],2),round(p[1],2))].append((r,end,p,v))
 seams=[];probe=[]
 for (cell,_,_),values in sorted(endpts.items()):
  for i,(a,ae,p,u) in enumerate(values):
   for b,be,q,v in values[i+1:]:
    if a['id']==b['id'] or a['name']!=b['name'] or a['lanes']!=b['lanes'] or a['profile']['oneWay']!=b['profile']['oneWay'] or abs(a['width']-b['width'])>.12 or dot(u,v)>-.88 or dist(p,q)>.06:continue
    if a['osmId']!=b['osmId'] and not any(dist(p,k)<.03 for part in allways[a['osmId']]['parts'] for k in (part[0],part[-1])):continue
    if a['osmId']!=b['osmId'] and not any(dist(q,k)<.03 for part in allways[b['osmId']]['parts'] for k in (part[0],part[-1])):continue
    # Restrict to actual plan roads. Avoid join treatment at branch merges (>2 distinct main way nodes) by relying on third road Junctions.
    sm={'cell':list(cell),'a':a['id'],'b':b['id'],'endA':ae,'endB':be,'world':[round(p[0],3),round(p[1],3)],'width':a['width'],'lanes':a['lanes'],'oneWay':a['profile']['oneWay'],'directionA':u,'directionB':v,'bendDeg':round(math.degrees(math.acos(max(-1,min(1,-dot(u,v))))),3),'patch':[]}
    # Fill just the uncovered outer triangle where two butt ends meet at a bend.
    # Evaluate both candidate sides, require midpoint lies behind both arms. No convex-hull over median.
    # A branch at this node could already cover the wedge; suppress new physical patch in that case.
    hwgraph=set().union(*(graph[k] for k in graph if dist(p,k)<.03));motor=[i for i in hwgraph if allways[i]['kmc_kind']>0 and allways[i]['highway'] not in ('footway','path','steps','track')]
    if len(set(motor)-{a['osmId'],b['osmId']})==0:
     for sign in (-1,1):
      ra=vec(p,(u[1],-u[0]),sign*a['width']/2);rb=vec(q,(v[1],-v[0]),-sign*b['width']/2);mid=((ra[0]+rb[0])*.5,(ra[1]+rb[1])*.5);delta=(mid[0]-p[0],mid[1]-p[1]);
      if .05<dist(ra,rb)<2.7 and dot(delta,u)<-.02 and dot(delta,v)<-.02:
       # Use test point inside wedge and outside both old surfaces near tip, QA can inspect with native mesh ray.
       sm['patch'].append([[round(x,3),round(z,3)] for x,z in [p,ra,rb]])
       pr=((p[0]+ra[0]+rb[0])/3,(p[1]+ra[1]+rb[1])/3);probe.append({'kind':'road','name':'route 10 seam fillet','x':round(pr[0],4),'z':round(pr[1],4),'radius':0,'id':a['id']+'+'+b['id']})
    seams.append(sm)
 for r in rows:
  for p,v in samples(r['points'],10):
   for j in range(r['lanes']):
    dv=(-.5+(j+.5)/r['lanes'])*r['width'];q=vec(p,(v[1],-v[0]),dv);probe.append({'kind':'road','name':r['name'],'x':round(q[0],3),'z':round(q[1],3),'radius':0,'id':r['id']})
 return {'version':1,'baselineSHA256':hashlib.sha256((root/'road/ManualEdits.asset').read_bytes()).hexdigest(),'source':'Native OSM connections and explicit lane counts in bundled City source; limited approach fixes, no new highways.','sections':rows,'seams':seams,'probes':probe,'skips':skips,'relocatedSignals':sorted(relocated_signals)}

def patch_citydetails(source,plan):
 text=source.read_text();needle='''                        float radius = (other.Width * .5f + .35f) / Mathf.Max(.35f, sin);''';assert text.count(needle)==1
 text=text.replace(needle,'''                        if (AtEnd(path, i, a + t*v) && AtEnd(route, j, b + u*w) && Route10Continuation(road, other, a+t*v)) continue;
'''+needle)
 needle2='''            else Strip(streets, path, half, .075f);
            float left = style.left, right = style.right;''';assert text.count(needle2)==1
 text=text.replace(needle2,'''            else Strip(streets, path, half, .075f);
            Route10JoinFill(road, streets);
            float left = style.left, right = style.right;''')
 code=['', '        // Route №10: exact same-name, equal-lane OSM continuations. Never affect other road profiles.', '        private sealed class Route10Join', '        {', '            public readonly string a,b; public readonly Vector2Int cell; public readonly Vector2 xz,dirA,dirB; public readonly float width; public readonly int lanes; public readonly bool oneWay; public readonly int endA,endB; public readonly Vector2[] fill;', '            public Route10Join(string a,string b,int cx,int cz,float x,float z,float width,int lanes,bool oneWay,int endA,int endB,float ax,float az,float bx,float bz,params Vector2[] fill) { this.a=a;this.b=b;cell=new(cx,cz);xz=new(x,z);this.width=width;this.lanes=lanes;this.oneWay=oneWay;this.endA=endA;this.endB=endB;dirA=new(ax,az);dirB=new(bx,bz);this.fill=fill; }', '        }','        private static readonly Route10Join[] route10Joins = {']
 f=lambda n:f'{n:.4f}f'
 for s in plan['seams']:
  coords=[f'new Vector2({f(p[0])},{f(p[1])})' for tri in s['patch'] for p in tri];args=[f'"{s["a"]}"',f'"{s["b"]}"',str(s['cell'][0]),str(s['cell'][1]),f(s['world'][0]),f(s['world'][1]),f(s['width']),str(s['lanes']),str(s['oneWay']).lower(),str(s['endA']),str(s['endB']),*(f(v) for v in s['directionA']),*(f(v) for v in s['directionB'])]+coords
  code.append('            new('+','.join(args)+'),')
 code+=['        };', '''        private bool Route10Valid(Route10Join j,Road a,Road b)
        {
            if (j.cell!=Cell || a==null || b==null || a.Profile==null || b.Profile==null || a.Profile.smooth || b.Profile.smooth || a.Kind==0 || b.Kind==0 || a.Points.Length<2 || b.Points.Length<2) return false;
            if (a.Profile.lanes!=j.lanes || b.Profile.lanes!=j.lanes || a.Profile.oneWay!=j.oneWay || b.Profile.oneWay!=j.oneWay || Mathf.Abs(a.Width-j.width)>.05f || Mathf.Abs(b.Width-j.width)>.05f) return false;
            var x=a.Points[j.endA==0?0:a.Points.Length-1];var y=b.Points[j.endB==0?0:b.Points.Length-1];
            var p=new Vector3(j.xz.x-Cell.x*CityData.CellSize,0,j.xz.y-Cell.y*CityData.CellSize);
            var aa=(a.Points[j.endA==0?1:a.Points.Length-2]-x).normalized;var bb=(b.Points[j.endB==0?1:b.Points.Length-2]-y).normalized;
            return (x-p).sqrMagnitude<.015f && (y-p).sqrMagnitude<.015f && Vector2.Dot(new(aa.x,aa.z),j.dirA)>.999f && Vector2.Dot(new(bb.x,bb.z),j.dirB)>.999f;
        }
        private bool Route10Continuation(Road a,Road b,Vector3 position)
        {
            foreach(var j in route10Joins)
            {
                if (Cell!=j.cell || (new Vector2(position.x+Cell.x*CityData.CellSize,position.z+Cell.y*CityData.CellSize)-j.xz).sqrMagnitude>.015f) continue;
                if (a.Id==j.a && b.Id==j.b && Route10Valid(j,a,b)) return true;
                if (a.Id==j.b && b.Id==j.a && Route10Valid(j,b,a)) return true;
            }
            return false;
        }
        private void Route10JoinFill(Road road,MeshBuffer streets)
        {
            foreach(var j in route10Joins)
            {
                if (j.cell!=Cell || j.a!=road.Id || j.fill.Length==0) continue;
                var other=Roads.Find(r=>r.Id==j.b);
                if(!Route10Valid(j,road,other))continue;
                Vector3 P(Vector2 p)=>new(p.x-Cell.x*CityData.CellSize,.075f,p.y-Cell.y*CityData.CellSize);
                for(int i=0;i<j.fill.Length;i+=3)streets.Triangle(P(j.fill[i]),P(j.fill[i+1]),P(j.fill[i+2]),true);
            }
        }
''']
 end=text.rfind('\n    }\n}');assert end>0
 return text[:end]+'\n'.join(code)+text[end:]

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--data',type=Path);p.add_argument('--replay',type=Path);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--base-script',type=Path,required=True);p.add_argument('--road-generator',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);n=p.parse_args()
 if n.replay: m=load(n.replay)
 else:m=build(n.repo,n.data);n.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
 base=importmod('routebase2',n.road_generator);assert hashlib.sha256(n.baseline.read_bytes()).hexdigest()==m['baselineSHA256']
 asset=n.out/'Game/Assets/City/ManualEdits.asset';asset.parent.mkdir(parents=True,exist_ok=True);content,count=base.patch(n.baseline,m);assert count==len(m['sections']);asset.write_text(content);assert base.patch(asset,m)==(content,0)
 script=n.out/'Game/Assets/Scripts/CityDetails.cs';script.parent.mkdir(parents=True,exist_ok=True);script.write_text(patch_citydetails(n.base_script,m));print('approaches',len(m['sections']),'seams',len(m['seams']),'fill',sum(len(s['patch']) for s in m['seams']),'probes',len(m['probes']));print('skips',m['skips'])
if __name__=='__main__':main()
