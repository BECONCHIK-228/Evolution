"""Reproducible, hand-authored architectural grammar based on photographs of these specific addresses, not map pin symbols."""
import json, math, random
from pathlib import Path
ROOT=Path(__file__).parent.parent
NAMES={'84':'Shakhterov84','84a':'Shakhterov84A','82b':'Shakhterov82B'}
H=30.80; P=1.22; FL=2.91
def color(n,i,s,h,typ='wall',L=20):
 # Glazed balconies sit above continuous navy-grey steel plinth and repeat the colours of the neighbouring bays.
 terra=(192,105,73); ochre=(210,191,142); white=(222,218,206); cream=(224,213,181); red=(175,83,56)
 if h<P:return (111,128,143)
 if n=='82b':
  col=terra if ((i==0 and s<3) or (i==1 and s<15) or (i==3 and s>39)) else cream if typ=='bay' else white
  if i in (2,5): col=white if s/L>.20 else terra
  if h<11.15 and typ!='bay':col=terra
  if 6.85<h<7.64 or 9.73<h<10.64:col=cream
  if i==0 and 1<s<31 and typ=='bay':col=cream
  return col
 col=ochre if n=='84a' else (202,170,123)
 if typ=='bay':col=(214,199,151) if n=='84a' else (207,184,141)
 if n=='84' and typ=='wall':col=terra
 if h<4.2 or (n=='84a' and 11.6<h<13.2) or (n=='84' and 5.9<h<7):col=terra
 if n=='84a' and i in (0,2):col=terra if h<12 or s/L<.16 else (226,220,200)
 if n=='84' and i in (0,2):col=terra if h<11 or s/L>.77 else (220,209,182)
 return col
def plan(n,src):
 out=[]
 for ei,(edge,vert) in enumerate(zip(src['edges'],src['rings'][0]['vertices'])):
  rr=src['rings'][0]['vertices'];q=rr[(ei+1)%len(rr)];L=math.dist((vert['x'],vert['y']),(q['x'],q['y'])); ents=[e.copy() for e in src['entries'] if e['edge']==ei]
  for e in ents:
   e['s']=max(2.6,min(L-2.6,e['s']))
  if n=='84a' and ei==1:
   # Exact organization point is 0.13 m from residential entry 4 (opposite facade). One physical flight, no duplicate porch.
   for en in ents:
    if en['name']=='4':en.update(kind='lash_studio_shared_address',width=2.21,height=1.37,depth=3.63)
  if n=='84a' and ei==3:
   # Ozon + Avito have the same photo and 0.3 m separation on Yandex; one portal physically shared.
   ents.append({'name':'Ozon / Avito','kind':'ozon_avito','lonLat':[86.12996137,55.40957089],'azimuth':28,
    'edge':3,'s':80.80,'width':2.38,'height':1.58,'depth':4.22,'sourceOffsetM':1.80})
  bays=[]; slits=[]; ends=L<18
  if not ends:
   centers=sorted([e['s'] for e in ents if e['kind'] in ('residential','lash_studio_shared_address')])
   if not centers:
    centers=[(j+.5)*L/max(1,round(L/19.4)) for j in range(max(1,round(L/19.4)))]
   if n=='82b' and ei==0:centers=[13.4,32.8,51.2]
   limits=[.42]+[.5*(s+t) for s,t in zip(centers,centers[1:])]+[L-.42]
   for j,c in enumerate(centers):
    if n=='82b' and ei==0: # Reference commercial southern wing: broad cream frontage, modules interrupted by entrance only at ground.
     pass
    a,b=limits[j],limits[j+1]
    core=2.4 if n!='82b' else 1.52
    for p,r in ((a+.13,c-core),(c+core,b-.13)):
     if r-p>1.3:bays.append((p,r))
    slits.append(c)
  win=[]
  for f in range(10):
   y=P+f*FL
   for j,(a,b) in enumerate(bays):
    if n=='82b' and ei==0 and f==0 and a<7 and b>2:
     for c,d in ((a,3.10),(6.67,b)):
      if d-c>1.18:win.append((c+.09,d-.1,y+.14,y+2.10,'ribbon',f,j))
    elif not (f==0 and any(e['kind']=='residential' and e['s']>a-.7 and e['s']<b+.7 for e in ents)):
     win.append((a+.15,b-.15,y+.18,y+2.19,'ribbon',f,j))
   if not ends:
    for j,c in enumerate(slits):
     if f==0 and any(abs(e['s']-c)<2.1 for e in ents):continue
     if n!='82b' and any(e['kind']=='residential' for e in ents):
      for s0,sh in ((c-1.6,.25),(c+.16,1.58)):
       if .1<s0<L-1.65:win.append((s0,s0+1.48,y+.13+sh,y+.81+sh,'stair',f,j))
     elif .95<c<L-.95:win.append((c-.78,c+.78,y+.62,y+2.12,'window',f,j))
  if n=='84a':
   portals=[(e['s']-(3.02 if e['kind']=='ozon_avito' else 1.65),e['s']+(1.40 if e['kind']=='ozon_avito' else 1.65)) for e in ents if e['kind'] in ('lash_studio_shared_address','ozon_avito')]
   win2=[]
   for a,b,c,d,ty,f,j in win:
    iv=[(a,b)]
    if f==0:
     for o,z in portals:iv=[(q,r) for l,u in iv for q,r in [(l,min(u,o)),(max(l,z),u)] if r-q>.5]
    for q,r in iv:win2.append((q,r,c,d,ty,f,j))
   win=win2
  out.append(dict(L=L,doors=ents,bays=bays,windows=win))
 return out
