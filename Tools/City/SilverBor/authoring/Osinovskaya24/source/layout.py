"""Coordinates are horizontal east/north metres relative to each KMC pivot."""
import math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def setup():
 models=json.loads((ROOT/'source/survey.json').read_text())['models']
 for n,m in enumerate(models,1):
  a,b,*_=m['kmcPolygonXZ']
  theta=math.atan2(b[1]-a[1],b[0]-a[0])
  co,si=math.cos(theta),math.sin(theta)
  x,_,z=m['pivotWorld']
  # Centre corrections from cadastral-style address map, checked with roof outlines.
  dx,dz=[(.707,-.484),(3.495,.05),(3.745,-.228),(4.531,.411),(.932,-1.407)][n-1]
  L,D,floors,doors,threshold,approach=[(69.6,15.2,16,[-23.2,0,23.2],.09,2.1),(46.8,14,13,[-10.15,10.15],.22,2.55),(51.6,14.4,10,[-12.9,12.9],.33,3.8),(33.6,16.2,16,[0],.09,2.1),(33.6,16.2,16,[0],.09,2.1)][n-1]
  s=1 if n==1 else -1
  def xyz(u,v,y=0):
   X,Z=dx+u,dz+v
   return [round(x+co*X-si*Z,4),y,round(z+si*X+co*Z,4)]
  def face(t,p,y=0):return xyz(s*(D/2+p),s*t,y)
  def bounds(t1,t2,p1,p2):return [face(t,p)[::2] for t,p in [(t1,p1),(t2,p1),(t2,p2),(t1,p2)]]
  m.update(k=n,angleDeg=math.degrees(theta),centerOffsetUV=[dx,dz],rotationY=0,length=L,depth=D,floors=floors,
   footprintWorld=[xyz(u,v)[::2] for u,v in [(-D/2,-L/2),(D/2,-L/2),(D/2,L/2),(-D/2,L/2)]],
   pivot=dict(x=x,y=0,z=z))
  for ent,t in zip(m['entrances'],doors):
   ent['mapPinWorld']=ent['thresholdWorld']
   start=.77 if n!=3 else 2.45
   end=start+approach
   center=t+(-.34 if n!=3 else -.80)
   ent.update(t=t,start=start,end=end,doorT=center,thresholdWorld=face(center,start,threshold),toeWorld=face(center,end),outwardXZ=[s*co,s*si],apronWorld=bounds(t-3.15,t+3.15,0,end))
   if n in [2,3]:
    ent.update(rampToeWorld=face(t+2 if n==2 else center,end),stepsToeWorld=face(center if n==2 else t+.61,end if n==2 else start+1.91))
  if n==3:m['waterWorld']=xyz(2.07,L/2+.5)
 return models
if __name__=='__main__':
 (ROOT/'entrances.json').write_text(json.dumps(dict(status='Locked model coordinates. Connect at toeWorld on Y=0. apronWorld is reserved. Projected map pins included for comparison.',models=setup()),ensure_ascii=False,indent=2))
