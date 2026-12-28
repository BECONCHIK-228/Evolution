import json, math, collections, heapq, pathlib, hashlib, csv
import sys
P=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(__file__).parent/'source'
d=json.load(open(P/'osm10.json')); wide=json.load(open(P/'osm10_rail.json'))
ns={v['id']:v for v in wide['elements']+d['elements'] if v['type']=='node'}; ws={v['id']:v for v in wide['elements']+d['elements'] if v['type']=='way'}
r=next(e for e in d['elements'] if e['type']=='relation'); relw=[m['ref'] for m in r['members'] if m['type']=='way']; stops=[m['ref'] for m in r['members'] if m['type']=='node']; rels=set(relw)
def xy(i):
 n=ns[i];return ((n['lon']-86.106)*111320*math.cos(math.radians(55.387)),(n['lat']-55.387)*111320)
G=collections.defaultdict(list);U=collections.defaultdict(list)
for wid,w in ws.items():
 for a,b in zip(w['nodes'],w['nodes'][1:]):
  cost=math.dist(xy(a),xy(b));G[a].append((b,cost,wid));U[a].append((b,cost,wid));U[b].append((a,cost,wid))
  if w['tags'].get('oneway') not in ('yes','1','true'): G[b].append((a,cost,wid))
def path(a,b,graph):
 Q=[(0,a)];ds={a:0};prev={}
 while Q:
  cost,i=heapq.heappop(Q)
  if i==b:break
  if cost!=ds[i]:continue
  for j,l,w in graph[i]:
   c=cost+l
   if c<ds.get(j,1e50):
    ds[j]=c;prev[j]=(i,w);heapq.heappush(Q,(c,j))
 if b not in ds:return [],[]
 ids=[b]; ways=[]
 while ids[-1]!=a:
  i,w=prev[ids[-1]];ids.append(i);ways.append(w)
 return ids[::-1],ways[::-1]
route=[];pairs=[];gaps=[]
for wi in relw:
 w=ws[wi];pp=w['nodes']
 if route and route[-1]!=pp[0]:
  a,b=route[-1],pp[0];nn,ww=path(a,b,G);nn1,ww1=path(a,b,U)
  print('GAP',a,b,math.dist(xy(a),xy(b)),len(nn),[(t,len(list(v))) for t,v in __import__('itertools').groupby(ww)],'vs undirected',len(nn1),[(t,len(list(v))) for t,v in __import__('itertools').groupby(ww1)])
  gaps.append(dict(start=a,end=b,worldDistance=math.dist(xy(a),xy(b)),ways=list(dict.fromkeys(ww))))
  if not nn:continue
  pairs.extend(ww);route.extend(nn[1:])
 if not route:route=[pp[0]]
 assert route[-1]==pp[0]
 route.extend(pp[1:]);pairs.extend([wi]*(len(pp)-1))
print('nodes',len(route),'ways',len(set(pairs)),'closed',route[0]==route[-1])
print('stop indices',[(i,ns[i].get('tags',{}).get('name'),(route.index(i) if i in route else None), round(min(math.dist(xy(n),xy(i)) for n in route),1)) for i in stops])
idx=route.index(3336729976); ids=route[idx:-1]+route[:idx]+[route[idx]]; ways=pairs[idx:]+pairs[:idx];assert len(ids)==len(ways)+1
k=ids.index(1143772569); ranges=[(0,k,'Железнодорожный вокзал → Шахта Северная'),(k,len(ids)-1,'Шахта Северная → Железнодорожный вокзал')];tracks=[]; blocks=[];allstops=[]
for di,(a,b,title) in enumerate(ranges):
 ns2=ids[a:b+1];es=ways[a:b];chain=[0.]
 for n,j in zip(ns2,ns2[1:]):chain.append(chain[-1]+math.dist(xy(n),xy(j)))
 t=dict(name=title, direction=di,points=[[round(k,3) for k in xy(n)] for n in ns2],osmNodeIds=ns2,lonLat=[[ns[n]['lon'],ns[n]['lat']] for n in ns2],wayIds=es,chainage=[round(v,3) for v in chain],lengthM=round(chain[-1],3));tracks.append(t)
 for j,n in enumerate(ns2):
  tag=ns[n].get('tags',{})
  if j==len(ns2)-1:continue
  if tag.get('railway')!='tram_stop':continue
  x,z=xy(n);nm=tag.get('name') or ('Дворец культуры шахтёров' if n==11074159372 else None)
  allstops.append(dict(id=n,name=nm,osmName=tag.get('name'),x=round(x,3),z=round(z,3),lon=ns[n]['lon'],lat=ns[n]['lat'],direction=di,trackIndex=j,chainage=round(chain[j],3),relationMember=n in stops,source='OSM railway=tram_stop on physical track'))
 for j,w in enumerate(es):
  if j and es[j-1]==w:continue
  end=j+1
  while end<len(es) and es[end]==w:end+=1
  blocks.append(dict(wayId=w,direction=di,fromIndex=j,toIndex=end,fromNode=ns2[j],toNode=ns2[end],fromM=round(chain[j],3),toM=round(chain[end],3),relationMember=w in rels,tags=ws[w].get('tags',{})))
 assert all(math.dist(xy(x),xy(y))>0 for x,y in zip(ns2,ns2[1:]))
out=dict(schema=1,selection='Full ordinary historical №10 via the station, NOT the temporary KEMZ service in Dec 2026',source=dict(url='https://www.openstreetmap.org/relation/4581087',date=wide['osm3s']['timestamp_osm_base'],license='© OpenStreetMap contributors, ODbL 1.0; https://www.openstreetmap.org/copyright',confidence='Mapped alignments, not a survey. Ordered OSM oneway loop with two missing member gaps filled only along matching real directed tram rails. Three off-route or obsolete OSM stop roles not used; named tram_stop nodes on actual line used instead.'),projection=dict(lon0=86.106,lat0=55.387,lonFactor=111320*math.cos(math.radians(55.387)),latFactor=111320,unit='metres'),tracks=tracks,stops=allstops,segments=blocks,repairedRelationGaps=gaps,turnouts=[dict(id=n,x=round(xy(n)[0],3),z=round(xy(n)[1],3),source='OSM railway=switch, physical branches external to this itinerary not auto-added') for n in dict.fromkeys(ids) if ns[n].get('tags',{}).get('railway')=='switch'])
tmp=P/'route.new.json';tmp.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')));tmp.replace(P/'route.json')
print('COMPLETE',[(t['name'],len(t['points']),t['lengthM']) for t in tracks],len(allstops),len(out['turnouts']));print('stops',[(n['id'],n['name'],n['direction']) for n in allstops]);print('max chord',max(math.dist(xy(a),xy(b)) for a,b in zip(ids,ids[1:])))
