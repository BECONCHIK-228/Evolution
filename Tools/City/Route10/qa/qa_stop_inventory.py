#!/usr/bin/env python3
"""Independent inventory: logical stop vs physical slab segment, bus vs tram, age-tagged authored geometry."""
from pathlib import Path
import argparse,collections,hashlib,json
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('output',type=Path);p.add_argument('--plan',type=Path);a=p.parse_args()
r=a.repo/'Tools/City/Route10'; read=lambda p:json.loads(p.read_bytes())
g=read(r/'source/route.json');streets=r/'streetscape';manifest=read(streets/'manifest.json')
priority={v['id']:v for v in read(streets/'paired_fixture_final_audit.json')['rows']}
if a.plan:
 plan=read(a.plan)
 for key in ('alignedPlatforms','pairedAligned','fixtureChanges'):
  for u in plan.get(key,[]):
   if u.get('id') in priority and isinstance(u.get('position'),dict):
    q=priority[u['id']];q['p']=[u['position'][axis] for axis in ('x','y','z')];q['yaw']=u.get('yaw',q['yaw'])
group={};mobj={v['id']:v for v in manifest['objects']}
sr={v['stopId']:v for v in manifest['stops']}
for s in g['stops']:
 i=s['id'];key=(s['name'],s['direction']); assert key not in group
 owned=[dict(id=q['id'],kind=q['kind'],xz=q['p'][::2],yaw=q['yaw'],detail=mobj.get(q['id'],{}).get('detail')) for q in priority.values() if q.get('source')==i and q['kind'] in ('TramSign','TramPlatform')]
 platforms=[q['detail'] for q in owned if q['kind']=='TramPlatform']
 if len(platforms)>1:assert i in (906027271,3338626360) and set(platforms)==set('bridge-pad-'+str(j) for j in range(4))
 group[key]=dict(name=sr[i]['name'],osm=s['name'],direction=s['direction'],id=i,anchor=[s['x'],s['z']],type=sr[i]['status'],fixtureDetails=owned)
labels=collections.Counter(k[0] for k in group); assert len(group)==41 and max(labels.values())<=2
bus=[dict(id=q['id'],kind=q['kind'],source=q['source'],xz=q['p'][::2]) for q in priority.values() if q['kind'] in ('BusSign','Shelter')]
assert len(bus)==38
report=dict(routeStops=len(group),nameGroups=len(labels),rows=list(group.values()),classificationCounts=dict(collections.Counter(v['type'] for v in group.values())),unrelatedGeneratedBusFixtures=bus,sourceNotes=[
  'Физический мост Набережная: четыре коротких секции на каждую сторону следуют уклону одной протяжённой площадки; два source ID.',
  'Серебряный бор: две отдельные авторские площадки s308–338 и 398–428, внешняя автобусная остановка отдельно.',
  'Сельская больница: s1137–1166 и 1180–1210, две разнесённые посадочные площадки.',
  'Линейная: северный s1725–1756 и южный s1768–1800; пересечение границы двух стриминговых ячеек второй платформы не создаёт лишней остановки.',
  'ТЦ Радуга: четыре исходных защитных ограждения по обоим краям до и после перехода, а не четыре расписанных трамвайных остановки.',
  'Цимлянская/Детская поликлиника: западная и восточная посадочные зоны. Два старых ограждения шли рядом на участке 44.2м; визуальный patch снова разносит их, не сдвигая трамвай, посадочную точку или знак.',
  'Сырые источники и ручная привязка могут различаться; фиксированные координаты именованных остановок относятся к route.json, геометрия рельсов проверяется отдельно.'
]);a.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print({k:v for k,v in report.items() if k not in ('rows','sourceNotes','unrelatedGeneratedBusFixtures')})
