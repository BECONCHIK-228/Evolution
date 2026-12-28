#!/usr/bin/env python3
"""Refit native street fixtures to the final approach-road widths, preserving parent IDs."""
import argparse,sys,math,json,collections
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('repo','work','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args();d=a.work
sys.path.insert(0,str(d/'streetscape'))
from build_streetscape import *
roads=load(d/'road/road_manifest.json');ref=load(d/'road_refinement/manifest.json');base=load(d/'geometry/kmc_roads_near.json');mapped=load(d/'geometry/roads_near.json');route=load(d/'route.json');m=load(d/'streetscape/manifest.json');am=load(a.manifest)
old=Index();rd=Index();rail=Index();secs={(s['id'],tuple(s['cell'])):s for s in roads['sections']};new={(s['id'],tuple(s['cell'])):s for s in ref['sections']};raw={s['id']:s for s in mapped};geo=Index()
for tr in route['tracks']:
 for u,v in zip(tr['points'],tr['points'][1:]):rail.put(u,v,{})
for row in base:
 osm=row['osm_id'];key=(str(row['kmc_id']),tuple(row['cell']));sc=secs.get(key,{});sr=new.get(key,{});o={'width':sc.get('width',row['width']),'id':osm,'category':raw.get(osm,{}).get('highway',''),'name':raw.get(osm,{}).get('name',''),'bridge':raw.get(osm,{}).get('tags',{}).get('bridge')=='yes','profile':sc.get('profile',{}),'status':sc.get('status','base')};ps=[(x,z) for x,_,z in row['points']]
 if row['kind']==0:continue
 for u,v in zip(ps,ps[1:]):old.put(u,v,o)
 os=dict(o);os['width']=sr.get('width',o['width']);os['changed']=key in new;os['profile']=sr.get('profile',o['profile'])
 ps=sr.get('points',ps)
 for u,v in zip(ps,ps[1:]):rd.put(u,v,os)
fp=route['projection'];fixtures={x['id']:x for x in load(d/'streetscape/source/fixtures.json')['elements'] if 'lat' in x}
def world(el):return ((el['lon']-fp['lon0'])*fp['lonFactor'],(el['lat']-fp['lat0'])*fp['latFactor'])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def xz(o):return o['position'][0],o['position'][2]
def vdir(o):return math.sin(math.radians(o['yaw'])),math.cos(math.radians(o['yaw']))
def boxdist(p,o):
 x,z=xz(o);sx,_,sz=o['stretch'];v=vdir(o);r=right(v)
 k=o['kind']
 if k=='TramPlatform':l,h,u,w=-.425*sx,.425*sx,0,5*sz
 elif k=='Curb':l,h,u,w=-.09*sx,.09*sx,0,2*sz
 elif k=='Shelter':l,h,u,w=-2.25,2.25,-.85,.85
 elif k=='Zebra':l,h,u,w=-4.31*sx,4.31*sx,0,4*sz
 else:l,h,u,w=-.35,.35,-.2,.2
 rel=(p[0]-x,p[1]-z);dx=dot(rel,r);dz=dot(rel,v)
 return math.hypot(max(l-dx,dx-h,0),max(u-dz,dz-w,0))
fixedpts=[(p[0],p[2]) for s in load(d/'wires/wire_manifest.json')['supports'] for p in s['poles']]+[xz(o) for o in load(d/'lighting/manifest.json')['objects']]
tiles={(math.floor(o['position'][0]/1024),math.floor(o['position'][2]/1024)) for o in m['objects']};bg=building_grid(a.repo,tiles)
visible={o['id']:o for o in m['objects']}
for c in am['changes']:visible[c['object']['id']]=c['object']
original=am['parent'];updates=[];fail=[]
def revise(o,o1,proof):
 visible[o1['id']]=o1
 am['changes'].append(dict(object=o1,parents=[original]))
 updates.append(dict(id=o['id'],kind=o['kind'],sourceId=o['sourceId'],before=o['position'],after=o1['position'],**proof))
f=lambda k:k['category'] not in ('service','track','steps','footway','path')
# Keep marked crossing width in step with the documented source carriageway, same OSM node.
for o in m['objects']:
 if o['kind']!='Zebra':continue
 p=world(fixtures[o['sourceId']]);a0=old.hit(p,False,f);b0=rd.hit(p,False,lambda k:k['id']==a0[3].get('id') and f(k))
 if not b0[3] or not b0[3]['changed'] or abs(a0[3]['width']-b0[3]['width'])<.05:continue
 _,q,v,owner=b0;r=right(v);sst=o['stretch'][2]
 # preserve 3.4m longitudinal depth, use only actual asphalt up to curb.
 best=None
 for frac in [1,.99,.97,.95,.93,.9,.87,.85]:
  wx=(owner['width']-.25)*frac/8.62
  anchor=add(q,v,-2*sst)
  pts=[add(add(anchor,r,i*wx),v,j*sst) for i in [i*.82+r for i in range(-5,6) for r in [-.21,0,.21]] for j in [0,1,2,3,4]]
  edge=max(rd.hit(t,True)[0] for t in pts);clear=min(rail.hit(t)[0] for t in pts)
  if edge<=.12 and clear>=1.65:
   best=(wx,edge,clear,anchor);break
 if best is None:fail.append([o['id'],'crossing insufficient asphalt or rail clearance']);continue
 wx,edge,clear,anchor=best;o1=dict(o);o1['position']=[round(anchor[0],3),o['position'][1],round(anchor[1],3)];o1['yaw']=round(yaw(v),4);o1['stretch']=[round(wx,5),1,sst];o1['source']=o['source']+'; refitted to final verified four-lane road width'
 revise(o,o1,dict(way=owner['id'],oldCarriagewayWidth=a0[3]['width'],newCarriagewayWidth=owner['width'],paintWidth=round(wx*8.62,3),maxAsphaltOverhang=round(edge,3),minRailClearance=round(clear,3)))
# Move only roadside posts newly obstructed by a widened asphalt envelope.
for o in m['objects']:
 if o['kind'] not in ('TrafficLight','CrossingSign','BusSign','TramSign'):continue
 p=xz(o);h=rd.hit(p,True);h0=old.hit(p,True)
 if not h[3].get('changed') or h[0]>=.4 or h[0]>=h0[0]-.2:continue
 _,q,v,obstacle=h
 src=fixtures.get(o['sourceId'])
 owner=old.hit(world(src),False,f)[3] if src else h0[3]
 oth=[w for w in visible.values() if w['id']!=o['id'] and math.dist(p,xz(w))<18]
 fix=[v for v in fixedpts if math.dist(p,v)<18]
 oldSide=rd.hit(p,False,lambda k:k['id']==owner.get('id'))
 def sideSign(pos,q,v):return dot((pos[0]-q[0],pos[1]-q[1]),right(v))
 side0=sideSign(p,oldSide[1],oldSide[2])
 candidates=[]
 for rad in [i*.25 for i in range(1,37)]:
  for i in range(72):
   ang=i*math.pi/36
   c=(p[0]+rad*math.sin(ang),p[1]+rad*math.cos(ang));r=rd.hit(c,True)[0];t=rail.hit(c)[0]
   if r<.60 or t<2.1 or inside(c,bg):continue
   if any(boxdist(c,w)<.50 for w in oth) or any(math.dist(c,w)<1.5 for w in fix):continue
   ss=rd.hit(c,False,lambda k:k['id']==owner.get('id'))
   if side0*sideSign(c,ss[1],ss[2])<0:continue
   # stay near existing road edge, preserve approach orientation.
   cost=rad+.12*abs(r-.8)+.06*abs(ss[0]-oldSide[0])
   candidates.append((cost,rad,c,r,t))
  if candidates and rad>min(candidates)[0]+.5:break
 if not candidates:fail.append([o['id'],'no clear relocated signal']);continue
 _,rad,c,r,t=min(candidates)
 o1=dict(o);o1['position']=[round(c[0],3),o['position'][1],round(c[1],3)];o1['source']=o['source']+'; moved to exterior of refined road'
 revise(o,o1,dict(widenedWay=obstacle['id'],displacementM=round(rad,3),oldClearance=round(h0[0],3),newClearance=round(r,3),minRailClearance=round(t,3)))
am['roadFixtureUpdates']=updates;am['refinementFailures']=fail;am['counts']=dict(collections.Counter(c['object']['kind'] for c in am['changes']))
dump(a.out,am)
print(json.dumps(updates,ensure_ascii=False,indent=2));print('failures',fail);print(am['counts'])
if fail:raise SystemExit(2)
