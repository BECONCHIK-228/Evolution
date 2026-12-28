#!/usr/bin/env python3
"""Build a native, editable road-profile plan along Kemerovo tram 10. Standard library only.
Input: geometry/{route_raw,roads_near,kmc_roads_near}.json from the OSM city source.
Update only matched motor roads, never lay fictitious roadway under separated tram tracks.
Outputs are separate files. The shared input ManualEdits is never overwritten by this tool.
"""
import argparse, collections, hashlib, json, math, re, statistics
from pathlib import Path
C=64
AUTHORED={258312743936,1363121982464,101240769536,188397187072,34903646208,365260446720,191095838720,191135047680}
MOTOR={'motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street','service'}
def num(x):
    m=re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*m?\s*',str(x or ''))
    return float(m[1].replace(',','.')) if m else None
def cells(a,b,pad):
    for x in range(math.floor((min(a[0],b[0])-pad)/C),math.floor((max(a[0],b[0])+pad)/C)+1):
        for z in range(math.floor((min(a[1],b[1])-pad)/C),math.floor((max(a[1],b[1])+pad)/C)+1):yield x,z
class Index:
    def __init__(self):self.grid=collections.defaultdict(list)
    def line(self,a,b,key,pad):
        vx=b[0]-a[0];vz=b[1]-a[1];l2=vx*vx+vz*vz
        if l2<.0004:return
        entry=(a[0],a[1],vx,vz,l2,1/math.sqrt(l2),key)
        for k in cells(a,b,pad):self.grid[k].append(entry)
    def distances(self,p,d=None):
        for ax,az,vx,vz,l2,inv,key in self.grid.get((math.floor(p[0]/C),math.floor(p[1]/C)),()):
            t=min(1.,max(0.,((p[0]-ax)*vx+(p[1]-az)*vz)/l2))
            x,z=ax+t*vx,az+t*vz
            yield math.hypot(x-p[0],z-p[1]),abs((vx*d[0]+vz*d[1])*inv) if d else 1.,key,x,z
def sections(points,step=12):
    for a,b in zip(points,points[1:]):
        l=math.dist(a,b)
        if l<.02:continue
        n=math.ceil(l/step); dx=(b[0]-a[0])/l; dz=(b[1]-a[1])/l
        for i in range(n):
            t=(i+.5)/n
            yield (a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])),(dx,dz),l/n
def roadplan(path,route=None):
    rr=lambda f:json.loads((path/f).read_text())
    refs=([t['points'] for t in json.loads(route.read_text())['tracks']] if route else rr('route_raw.json')['parts']); ways={r['id']:r for r in rr('roads_near.json')}
    fragments=rr('kmc_roads_near.json')
    rail=Index(); drive=Index()
    for i,part in enumerate(refs):
        for a,b in zip(part,part[1:]):rail.line(a,b,i,65)
    profiles=[]; allwidths={}
    for segi,s in enumerate(fragments):
        way=ways[s['osm_id']]; hw=way['highway']; tags=way['tags']; name=way.get('name') or ''
        if s['kind']==0 or hw.removesuffix('_link') not in MOTOR:continue
        if tags.get('access') in ('private','no') or tags.get('motor_vehicle')=='no':continue
        pts=[[p[0],p[2]] for p in s['points']]
        original=s['width']; allwidths[segi]=original
        for a,b in zip(pts,pts[1:]):drive.line(a,b,segi,125)
        if not name or hw=='service' or hw.endswith('_link'):continue
        length=aligned=0; dists=[]
        # An isolated perpendicular intersection does not turn a whole side street into a route corridor.
        # Tighter tolerances on residential streets prevent unrelated back alleys getting marked.
        threshold=45 if hw in ('primary','secondary','trunk','motorway') else 24 if hw=='tertiary' else 17
        for p,d,l in sections(pts):
            length+=l
            best=min((dist for dist,dot,*_ in rail.distances(p,d) if dot>=.82),default=1000)
            if best<threshold:aligned+=l;dists.append(best)
        if not length or aligned/length<.63 or aligned<min(16,length*.8):continue
        roadid=s['kmc_id']; authored=(roadid in AUTHORED and tuple(s['cell']) in ((0,1),(0,2),(1,1),(1,2),(1,3)))
        lanetag=num(tags.get('lanes')); widthtag=num(tags.get('width')); oneway=tags.get('oneway') in ('yes','1','true','-1')
        lanes=int(lanetag) if lanetag and 1<=lanetag<=8 and int(lanetag)==lanetag else (max(1,min(3,round(original/3.5))) if oneway else (2 if original>=5 else 1))
        # Never narrow a source lane, and limit inferred widths; there is no street survey.
        width=original if authored or not lanetag else round(max(original,min(original+3.0,lanes*3.25)),2)
        if widthtag and 1<=widthtag<=32:width=widthtag
        walk=tags.get('sidewalk','')
        def sidewalk(side):
            v=tags.get('sidewalk:'+side,tags.get('sidewalk:both',walk))
            if v in ('both','yes',side):return round(num(tags.get('sidewalk:'+side+':width')) or 1.65,2)
            if v in ('no','none','separate','left','right'):return 0.
            # No extra walks on median; preserve conservative baseline at the outside kerb.
            if original<5:return 0.
            return 0. if oneway and side==('right' if tags.get('oneway')=='-1' else 'left') else 1.4
        profile={'lanes':lanes,'oneWay':oneway,'left':sidewalk('left'),'right':sidewalk('right'),'markings':lanes>=2 and tags.get('lane_markings')!='no' and tags.get('surface','asphalt') not in ('gravel','ground','unpaved','dirt'), 'curbs':False,'smooth':False}
        # Map editor represents 'oneWay' along the centerline only; a reverse way shouldn't be reversed by a road override.
        status='reused' if authored or tags.get('oneway')=='-1' else 'profile'
        profiles.append(dict(id=str(roadid),osmId=way['id'],cell=s['cell'],name=name,width=width if status=='profile' else original,lanes=lanes,points=pts,status=status,tags={k:v for k,v in tags.items() if k in ('lanes','oneway','width','surface','bridge','layer','sidewalk','highway')},profile=profile,alignedM=round(aligned,2),lengthM=round(length,2),matchDistanceM=round(statistics.median(dists),2)))
        allwidths[segi]=width if status=='profile' else original
    checks=[]
    # Classify by actual vehicle surface; do not extend a road into ballast to fill a nominal gap.
    for i,part in enumerate(refs):
        for p,dr,l in sections(part,15):
            near=min(drive.distances(p),default=None)
            if near is None:
                checks.append(dict(part=i,x=round(p[0],2),z=round(p[1],2),way=None,embedded=False,lengthM=round(l,2)))
            else:
                d,_,j,x,z=near; s=fragments[j]
                checks.append(dict(part=i,x=round(p[0],2),z=round(p[1],2),roadX=round(x,2),roadZ=round(z,2),distance=round(d,2),way=s['osm_id'],embedded=d<=allwidths[j]/2,roadWidth=allwidths[j],lengthM=round(l,2)))
    return {'version':1,'projection':'KMC1, x east/z north, metres; flat ground 0, asphalt +0.075 m','source':'OpenStreetMap contributors (ODbL), route relation 4581087 and road ways in city source','sections':sorted(profiles,key=lambda v:(v['cell'],v['id'])),'checks':checks}
def patch(src,plan):
    text=src.read_text(); road_start=text.index('  roads:'); surf=text.index('\n  surfaces:',road_start)
    block=text[road_start:surf]
    if block.strip() not in ('roads: []','roads:') and not block.startswith('  roads:\n'):raise ValueError('Unexpected hand-edited roads YAML')
    pairs=set(); refs=set(map(int,re.findall(r'^    - rid: (-?\d+)\s*$',text,re.M)))
    for chunk in re.split(r'^  - ',block,flags=re.M)[1:]:
        id_m=re.search(r'^(?:    )?id: *[\x22\x27]?([^ \n\x22\x27]+)',chunk,re.M);cell_m=re.search(r'cell: \{x: (-?\d+), y: (-?\d+)\}',chunk)
        if id_m and cell_m:pairs.add((id_m[1],int(cell_m[1]),int(cell_m[2])))
    extra=[]; declarations=[]; inserted=0
    for s in plan['sections']:
        if s['status']!='profile':continue
        ident=s['id'];x,z=s['cell']; key=(ident,x,z)
        if key in pairs: continue  # preserve any individual manual edit, even an edit predating this generator
        rid=int.from_bytes(hashlib.sha256(f'panos/R10/road/{x},{z}/{ident}'.encode()).digest()[:8],'big')&0x7fffffffffffffff
        if not rid or rid in refs:raise ValueError(f'Unrelated managed-reference collision {rid}')
        refs.add(rid);pairs.add(key);inserted+=1;p=s['profile']
        extra.extend((f'  - id: {ident}',f'    cell: {{x: {x}, y: {z}}}','    points: []','    flatCoordinates: 0','    footpath: 0',f'    width: {s["width"]}','    profile:',f'      rid: {rid}'))
        declarations.extend((f'    - rid: {rid}','      type: {class: CityOverrides/RoadProfile, ns: Panos.City, asm: Assembly-CSharp}','      data:'))
        for k,v in {**p,'lamps':False,'fences':False,'crossing':False,'parking':False,'stop':False,'signal':False,'sign':False,'crossingAt':.5}.items():declarations.append(f'        {k}: {int(v) if isinstance(v,bool) else v}')
    if inserted:
        if re.search(r'^  references:\n    version: 2\n    RefIds:',text,re.M) is None: raise ValueError('Unexpected managed references section')
        block=block.replace('  roads: []','  roads:',1)
        text=text[:road_start]+block+'\n'+'\n'.join(extra)+text[surf:]
        text=text.rstrip()+'\n'+'\n'.join(declarations)+'\n'
    return text,inserted
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--geometry',type=Path);ap.add_argument('--plan',type=Path);ap.add_argument('--route',type=Path,help='Repaired ordered directional circuit JSON with tracks[].points X/Z');ap.add_argument('--manual-edits',type=Path);ap.add_argument('--out',type=Path,required=True)
    arg=ap.parse_args(); arg.out.mkdir(exist_ok=True,parents=True)
    if arg.geometry:
        if arg.route is None or arg.manual_edits is None:ap.error('--geometry also needs --route and --manual-edits from the reference checkout')
        from guard_profiles import build
        build(arg.manual_edits.resolve().parents[3],arg.geometry,arg.route,arg.out);return
    elif arg.plan:plan=json.loads(arg.plan.read_text())
    else:ap.error('Supply --geometry or --plan')
    print(collections.Counter(s['status'] for s in plan['sections']))
    if arg.manual_edits:
        out=arg.out/'ManualEdits.asset'
        if out.resolve()==arg.manual_edits.resolve():raise ValueError('Refusing to overwrite input; stage output in another directory')
        result,n=patch(arg.manual_edits,plan); out.write_text(result); print('new native road overrides:',n)
        assert patch(out,plan)==(result,0),'Non-idempotent patch'
if __name__=='__main__':main()
