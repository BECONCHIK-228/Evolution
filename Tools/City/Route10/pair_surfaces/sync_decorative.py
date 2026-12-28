#!/usr/bin/env python3
'''Synchronize only decorative bed classification over confirmed flat shared parallel corridors.
Keep OSM-derived geometry, profile widths, cutouts, road crossings, and topology intact.
Recompute eased exposure and railhead only within the affected material-change neighbourhood.'''
import argparse,collections,heapq,json,math,copy
from pathlib import Path
from analyze_pairs import Grid,load,norm,dot,project,vec,plan_geom,road_grid

def smooth(t):
 a=max(0,min(1,t));return a*a*(3-2*a)

def distances(flags,s):
 m=len(flags);d=[1e9]*m;h=[]
 for i,f in enumerate(flags):
  if f:d[i]=0;h.append((0,i))
 heapq.heapify(h)
 while h:
  x,i=heapq.heappop(h)
  if x!=d[i] or x>=12:continue
  for j,l in (((i+1)%m,s[i+1]-s[i]),((i-1)%m,s[i]-s[i-1] if i else s[m]-s[m-1])):
   nd=x+l
   if nd<d[j]:d[j]=nd;heapq.heappush(h,(nd,j))
 return d

def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);a=p.parse_args()
 plan=load(a.plan);data=load(a.source);before=copy.deepcopy(data);tracks=Grid();roads=road_grid(a.root)
 for r in plan_geom(plan):
  if not r['flat'] or r['stage']!=0 or r['bed'] not in [0,1,2]:continue
  for x,y in zip(r['points'],r['points'][1:]):tracks.add(x,y,r,12)
 def road_clear(p,v):
  return min((project(p,x,y)[0]-o['width']/2 for x,y,o in roads.get(p) if abs(dot(norm(x,y),v))>=.90),default=1000)
 changes=[];reprofile=0;counts=collections.Counter()
 for part,old in zip(data['sections'],before['sections']):
  assert part['closed'];rows=part['points'];m=len(rows)-1;s=[r['s'] for r in rows];ps=[(r['p']['x'],r['p']['z']) for r in rows];assert ps[0]==ps[-1]
  flags=[False]*m
  for i,r in enumerate(rows[:-1]):
   p=ps[i];v=norm(ps[(i-1)%m],ps[(i+1)%m]);match=[]
   for x,y,q in tracks.get(p):
    ds,t,u=project(p,x,y)
    if 2.3<=ds<=6.5 and dot(u,v)<-.83:
     mate=vec(x,u,t*math.dist(x,y));match.append((ds,q['i'],q['bed'],mate,u))
   if not match:continue
   ds,ix,b,mate,u=min(match)
   if b==r['bed']:continue
   r1,r2=road_clear(p,v),road_clear(mate,u)
   if min(r1,r2)<-1.3 and max(r1,r2)>1.3 and r['blend']<.99:continue
   # At a true carriageway crossing the native crossing profile remains dominant.
   # Prevent the base classification from extending across a genuinely separate motor corridor.
   old_bed=r['bed'];r['bed']=b;flags[i]=True;counts[old_bed,b]+=1
   changes.append({'section':part['name'],'index':i,'oldBed':old_bed,'bed':b,'nativePlanIndex':ix,'p':list(p),'mate':list(mate),'distance':round(ds,3)})
  affected=distances(flags,s);opened=distances([r['bed']==2 for r in rows[:-1]],s);paved=distances([r['bed']!=2 for r in rows[:-1]],s)
  for i,r in enumerate(rows[:-1]):
   if affected[i]>12:continue
   f=.5+.5*smooth(paved[i]/6) if r['bed']==2 else .5-.5*smooth(opened[i]/6)
   cross=r['blend'];nominal=.034+.196*f;head=(.1+nominal)*(1-cross)+.1*cross;h=.034+(nominal-.034)*(1-cross)
   r['open']=round(f,5);r['top']=round(head,5);r['p']['y']=round(head-h,5);reprofile+=1
   if cross>=.99999:assert abs(r['top']-.1)<.00001
  rows[-1]={**copy.deepcopy(rows[0]),'s':s[-1]}
  assert part['crossings']==old['crossings'] and len(rows)==len(old['points'])
  for r,q in zip(rows,old['points']):
   assert all(r[k]==q[k] for k in r if k not in ('bed','open','top','p')) and all(r['p'][k]==q['p'][k] for k in ('x','z'))
 a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n');a.manifest.write_text(json.dumps({'changes':changes,'reprofiledPoints':reprofile},ensure_ascii=False,indent=2)+'\n')
 print('Decorative pair beds',dict(counts),'changed samples',len(changes),'reprofiled',reprofile)
if __name__=='__main__':main()
