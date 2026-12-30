from pathlib import Path
import math,json
root=Path(__file__).resolve().parents[1]
def write(name,data):(root/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def seg(a,b):
 x,z=b[0]-a[0],b[1]-a[1];l=math.hypot(x,z)
 return l,(x/l,z/l),(z/l,-x/l)
def layout():
 out=[]
 for raw in json.load(open(root/'src/raw-pins.json'))['models']:
  d=json.load(open(root/'src'/(raw['id']+'.json')))
  n='90M' if raw['referenceOnly'] else d['address'].split()[-1];p=d['rings'][0];cx,_,cz=d['pivot'];es=[]
  poly=[[cx+x,cz+z] for x,z in p]
  def gate(i,t,kind,no,steps,landing,w,door=0,source=None):
   a=poly[i];l,u,v=seg(a,poly[(i+1)%len(p)]);t=t if t>=0 else l+t
   def point(s,y,b):return [a[0]+u[0]*s+v[0]*b,y,a[1]+u[1]*s+v[1]*b]
   h=.15*steps if steps else .045;reach=door+landing+steps*.31
   assert t>w/2 and t<l-w/2,(n,t,w,l)
   es.append(dict(kind=kind,number=no,edge=i,offset=t,steps=steps,landing=landing,width=w,door=door,thresholdWorld=point(t,h,door),toeWorld=point(t,0,reach),outwardXZ=v,apronWorld=[point(t+s*w/2,0,b) for s,b in ((-1,door),(1,door),(1,reach),(-1,reach))],pin=source))
  for e in raw['entrances']:
   if not e['kind'].startswith('подъезд'):continue
   j=e['pin']['name'];i=e['edge'];t=e['offset']
   if n=='27' and j in ('3','8'):t=3.45 if j=='3' else -3.45
   if n in ('88','90','92'):
    t=seg(poly[i],poly[(i+1)%len(poly)])[0]*.562
    gate(i,t,'residential',j,7,1.66,3.55,source=e['pin'])
   elif n=='27':gate(i,t,'residential',j,4,1.59,3.35,source=e['pin'])
   else:gate(i,t,'residential',j,3,1.57,3.1,source=e['pin'])
  if n=='88':
   gate(3,13.3,'Синяя птица / Фармакопейка','',5,1.1,4.7,1.3)
   gate(3,26.06,'Ozon / Парикмахерская / Хмеллер','',5,1.18,2.7,1.25)
  if n=='90M':
   gate(0,-1.62,'Магнит','',0,1.9,2.05)
   gate(1,2.12,'М.Косметик / Магнит Аптека','',0,1.9,1.8)
  if n=='86А':
   gate(1,20.33,'Город мастеров','',2,1.2,2.95,2.25)
   gate(1,30.5,'детсад','',5,1.13,2.75,.65)
   gate(3,30.5,'детсад','',5,1.13,2.75,.65)
   gate(3,-2.0,'детсад','',2,.95,2.15,1.25)
   gate(3,40.5,'детсад','',1,.98,1.85)
  d.update(code=n,pivotWorld=[cx,0,cz],kmcPolygonXZ=poly,entrances=es,floors={'86':10,'25':10,'27':12,'86А':3,'90M':1}.get(n,16))
  if n=='90M':d['address']+=' — торговая пристройка'
  out.append(d)
 return out
if __name__=='__main__':write('entrances.json',dict(note='XZ in metres, flat base at Y=0. Estimated from photos and map. Roof and rings local XZ. Entrance 3/8 of 27 moved in from corners, towers centred on stairwell. See src/raw-pins.json for original map data.',models=layout()))
