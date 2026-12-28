"""Refine the base road plan for the authored stages in the Evolution checkout."""
import collections, json, math, re, sys, hashlib
from pathlib import Path
import build_roads as base
def build(repo,geom,route,out):
    scripts=repo/'Game/Assets/Scripts';source=repo/'Game/Assets/City/ManualEdits.asset'
    stages={}
    stage_names=['CityMinersSouthStage','CityRadugaSouthStage','CityBarbarashaEastStage','CityTsimlyanskayaStage','CityRadugaFrontSite','CityRadugaMallRear','CityShakhterovYard']
    for name in stage_names:
        for i in re.findall(r'"(\d{7,18})"',(scripts/(name+'.cs')).read_text()):stages.setdefault(int(i),name)
    code=(scripts/'CityLogovoeRoad.cs').read_text()
    lane_section=re.search(r'LogovoeLanes\s*=\s*new\(\)\s*\{(.*?)\};',code,re.S)
    corridors={int(i):int(l) for i,l in re.findall(r'\{\s*(\d+)\s*,\s*(\d+)\s*\}',lane_section[1])}
    assert len(corridors)>=22
    source_text=source.read_text()
    road_block=source_text.split('  roads:',1)[1].split('\n  surfaces:',1)[0]
    existing={}
    for c in re.split(r'^  - ',road_block,flags=re.M)[1:]:
        m=re.search(r'^(?:    )?id: (\S+)\s*$',c,re.M); xy=re.search(r'cell: \{x: (-?\d+), y: (-?\d+)\}',c)
        assert m and xy,'cannot recognize existing road'
        existing[(m[1],int(xy[1]),int(xy[2]))]=c
    plan=base.roadplan(geom,route); tr=json.loads(route.read_text())
    rail=base.Index()
    for track in tr['tracks']:
        for a,b in zip(track['points'],track['points'][1:]):rail.line(a,b,None,30)
    for row in plan['sections']:
        way=row['osmId'];id=int(row['id']);key=(row['id'],*row['cell'])
        reason=('preceding authored corridor' if row['status']=='reused' else '')
        if id in stages:reason=stages[id]
        if way in corridors:reason='LogovoeLanes'
        if key in existing:reason='native author edit'
        row['protection']=reason
        if reason:row['status']='reused';continue
        p=row['profile']; new={'dashed':True,'avenue':False,'carriageway':False,'guardrail':False,'verge':0,'measuredBed':0}
        # Native carriageway suppresses the median kerb. If either prospective outer
        # edge intersects a two-metre vehicle envelope of either track, suppress the kerb.
        one=p['oneWay'] and p['right']>0 and p['left']==0
        both=p['left']>0 and p['right']>0 and not p['oneWay']
        sides=(-1,) if one else (-1,1) if both else ()
        okay=bool(sides)
        if okay:
            for pos,d,l in base.sections(row['points'],3):
                for sign in sides:
                    edge=(pos[0]-sign*d[1]*row['width']/2,pos[1]+sign*d[0]*row['width']/2)
                    if min((res[0] for res in rail.distances(edge)),default=1e6)<2.4:okay=False;break
                if not okay:break
        row['profile'].update(new,curbs=okay,carriageway=(one and okay))
    # Preserve the measured existing widths and lane counts in every protected section.
    originals={(str(s['kmc_id']),*s['cell']):s['width'] for s in json.loads((geom/'kmc_roads_near.json').read_text())}
    for r in plan['sections']:
        if r['status']=='reused':
            r['width']=originals[(r['id'],*r['cell'])]
            if r['osmId'] in corridors:r['lanes']=corridors[r['osmId']]
    effective={(r['osmId'],*r['cell']):r['width'] for r in plan['sections']}
    for c in plan['checks']:
        if c['way'] is None:continue
        tile=(math.floor(c['roadX']/1024),math.floor(c['roadZ']/1024))
        c['roadWidth']=effective.get((c['way'],*tile),c['roadWidth'])
        c['embedded']=c['distance']<=c['roadWidth']/2
    plan['sourceManualEditsSHA256']=hashlib.sha256(source.read_bytes()).hexdigest()
    result,n=base.patch(source,plan)
    assert n==sum(r['status']=='profile' for r in plan['sections'])
    assert road_block in result
    for c in existing.values():assert c in result
    assert (source_text.split('  roads:',1)[0] in result and source_text.split('\n  surfaces:',1)[1] in result)
    for t in (s for s in plan['sections'] if s['status']=='profile'):
        assert t['osmId'] not in corridors and int(t['id']) not in stages and (t['id'],*t['cell']) not in existing
    dst=out/'ManualEdits.asset'; assert dst.resolve()!=source.resolve()
    dst.write_text(result);assert base.patch(dst,plan)==(result,0)
    (out/'road_manifest.json').write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':'))+'\n')
    ref={'version':1,'source':plan['source'],'sourceManualEditsSHA256':plan['sourceManualEditsSHA256'],'sections':[{k:s[k] for k in ('id','cell','name','width','status','protection','profile')} for s in plan['sections']]}
    (out/'road_plan.json').write_text(json.dumps(ref,ensure_ascii=False,indent=2)+'\n')
    print('PROFILE',n,'PRESERVED',len(plan['sections'])-n,'curbs',sum(r['status']=='profile' and r['profile']['curbs'] for r in plan['sections']))
    print({k:round(sum(s['lengthM'] for s in plan['sections'] if s['status']==k),2) for k in ('profile','reused')})
    print('ManualEdits',hashlib.sha256(dst.read_bytes()).hexdigest(),'baseline',plan['sourceManualEditsSHA256'])
if __name__=='__main__':build(*(Path(s) for s in sys.argv[1:]))
