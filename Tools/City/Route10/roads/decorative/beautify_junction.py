#!/usr/bin/env python3
"""Bounded Lenin × Dzerzhinsky junction cleanup, preserving existing route 10 native roads."""
import argparse,collections,hashlib,json,math,re,bisect
from pathlib import Path

def load(p):return json.loads(p.read_text())
def norm(a,b):
 d=math.dist(a,b);return ((b[0]-a[0])/d,(b[1]-a[1])/d) if d else (0.,0.)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def vec(a,b,k=1):return (a[0]+b[0]*k,a[1]+b[1]*k)
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def project(q,a,b):
 v=norm(a,b);s=max(0,min(math.dist(a,b),dot((q[0]-a[0],q[1]-a[1]),v)));return math.dist(q,vec(a,v,s)),s,v

def inside(p,poly):
 ok=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if ((a[1]>p[1])!=(b[1]>p[1])) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:ok=not ok
 return ok

def hull(ps):
 def turn(o,a,b):return cross((a[0]-o[0],a[1]-o[1]),(b[0]-o[0],b[1]-o[1]))
 ss=sorted(set(ps));lo=[];hi=[]
 for p in ss:
  while len(lo)>=2 and turn(lo[-2],lo[-1],p)<=1e-8:lo.pop()
  lo.append(p)
 for p in reversed(ss):
  while len(hi)>=2 and turn(hi[-2],hi[-1],p)<=1e-8:hi.pop()
  hi.append(p)
 return lo[:-1]+hi[:-1]

def build(root):
 r10=load(root/'road/road_manifest.json')['sections']+load(root/'road_refinement/manifest.json')['sections'];prof={(str(s['id']),tuple(s['cell'])):s for s in r10 if s['status']=='profile'};kmc={(str(s['kmc_id']),tuple(s['cell'])):s for s in load(root/'geometry/kmc_roads_near.json')};raw={s['id']:s for s in load(root/'geometry/roads_near.json')};cell=(-2,-5);rows={k:s for k,s in kmc.items() if s['kind']>0 and k[1]==cell and min(math.dist((-1968,-4748),(x,z)) for x,y,z in s['points'])<95}
 def data(k):
  s=kmc[k];return prof.get(k,{}).get('width',s['width']),[(x,z) for x,y,z in s['points']]
 def chain(ps):
  d=[0.]
  for a,b in zip(ps,ps[1:]):d.append(d[-1]+math.dist(a,b))
  return d
 def at(ps,d,s):
  i=max(1,min(len(ps)-1,bisect.bisect_right(d,s)));v=norm(ps[i-1],ps[i]);return vec(ps[i-1],v,s-d[i-1]),v
 def strip(ps,width):
  E=[]
  for i,q in enumerate(ps):
   a=norm(ps[max(0,i-1)],q);b=norm(q,ps[min(len(ps)-1,i+1)]);a=(-a[1],a[0]);b=(-b[1],b[0]);v=norm((0,0),(a[0]+b[0],a[1]+b[1]));d=max(.45,dot(v,a),dot(v,b));E.append((v[0]*width/2/d,v[1]*width/2/d))
  return [[vec(p,e,-1),vec(p,e),vec(q,f),vec(q,f,-1)] for p,q,e,f in zip(ps,ps[1:],E,E[1:])]
 polys=[]
 for k in rows:
  w,ps=data(k)
  for p in strip(ps,w):polys.append(((min(x for x,z in p),min(z for x,z in p),max(x for x,z in p),max(z for x,z in p)),p))
 def paved(q):return any(a<=q[0]<=c and b<=q[1]<=d and inside(q,p) for (a,b,c,d),p in polys)
 # The actual enclosed grass triangle between three connected turning strips, not the surrounding medians.
 x0,z0=-1990.,-4770.;step=.15;nx,nz=347,327;blank={(i,j) for i in range(nx) for j in range(nz) if not paved((x0+(i+.5)*step,z0+(j+.5)*step))};closed=[]
 while blank:
  q=blank.pop();front=[q];comp=[q];edge=False
  while front:
   x,z=front.pop();edge|=x==0 or x==nx-1 or z==0 or z==nz-1
   for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
    if n in blank:blank.remove(n);front.append(n);comp.append(n)
  if not edge and len(comp)*step**2>2:closed.append(comp)
 assert len(closed)==1 and 28<len(closed[0])*step**2<38,'unexpected junction layout: do not fill medians'
 comp=closed[0];corners=[(x0+(i+di)*step,z0+(j+dj)*step) for i,j in comp for di,dj in [(0,0),(0,1),(1,0),(1,1)]];poly=hull(corners);center=(sum(x for x,z in poly)/len(poly),sum(z for x,z in poly)/len(poly));poly=[vec(p,norm(center,p),.09) for p in poly]
 # Simplify the raster-sampled convex hull to natural chamfer edges: remove a vertex only if area loss tiny.
 while len(poly)>5:
  i=min(range(len(poly)),key=lambda i:abs(cross((poly[i][0]-poly[i-1][0],poly[i][1]-poly[i-1][1]),(poly[(i+1)%len(poly)][0]-poly[i-1][0],poly[(i+1)%len(poly)][1]-poly[i-1][1]))))
  if abs(cross((poly[i][0]-poly[i-1][0],poly[i][1]-poly[i-1][1]),(poly[(i+1)%len(poly)][0]-poly[i-1][0],poly[(i+1)%len(poly)][1]-poly[i-1][1])))>.10:break
  poly.pop(i)
 area=abs(sum(cross(a,b) for a,b in zip(poly,poly[1:]+poly[:1])))/2;assert area<39
 # Every new pavement point remains in the enclosed conflict area; no fill of open grass toward avenues.
 patch={'owner':'1040442494976','cell':list(cell),'vertices':[[round(x,3),round(z,3)] for x,z in poly],'sourceHoleAreaM2':round(len(comp)*step**2,3),'patchAreaM2':round(area,3),'guard':[['1040442494976',9.75,-1975.922,-4741.13],['1623524230144',7.,-1970.724,-4759.208],['1623524231168',7.,-1956.282,-4741.019]]}
 masks=[]
 def add_interval(k,a,b,mode,reason):
  w,ps=data(k);ch=chain(ps);a,b=max(0,a),min(ch[-1],b)
  if b-a<.08:return
  mid,_=at(ps,ch,(a+b)/2);masks.append({'id':k[0],'cell':list(k[1]),'width':w,'profile':k in prof,'p':[round(v,3) for v in mid],'radius':round((b-a)/2+.12,3),'mode':mode,'reason':reason})
 # All short internal connectors are channelization geometry, not separate pedestrian sidewalks through the conflict.
 for id in ('1040442494976','1623524230144','1623524231168','1339458398208','1623524229120','1629064752128','1629064750080'):
  k=(id,cell);w,ps=data(k);add_interval(k,0,chain(ps)[-1],0,'no raised sidewalks/longitudinal strip across enclosed junction')
 # approach marking cutoff at the inner edge of the real crosswalk; native striped crosswalk sits independently.
 end_spans=[('34903931904',-1,12.6),('1246192400384',-1,8.0),('1210750901248',-1,2.4),('1629064751104',0,10.1),('1040442492928',0,19.5),('1081922479104',-1,20.0),('34903857152',0,14.4)]
 for id,end,length in end_spans:
  k=(id,cell);w,ps=data(k);l=chain(ps)[-1];add_interval(k,l-length if end==-1 else 0,l if end==-1 else length,5,'paint ends at pedestrian crossing/clear conflict boundary')
 # Tiny independent stop bars on four signal-controlled INCOMING approaches. Confirm footprint on existing road.
 scene=load(root/'streetscape/manifest.json')['objects'];zs={o['id']:o for o in scene if o['kind']=='Zebra'};bars=[]
 for id,zid,incoming,half in [('34903931904','83615ca5661156aea65531fc5e4b3e04',1,False),('1081922479104','32cd7d813fec56458f0c1f04bd532db7',1,False),('1210750901248','42ddd76a0a4c57c6b89cbffd5f27c643',1,False),('34903857152','a850009971585f1e903d04c4aea4184c',-1,True)]:
  k=(id,cell);w,ps=data(k);o=zs[zid];theta=math.radians(o['yaw']);u=(math.sin(theta),math.cos(theta));start=(o['position'][0],o['position'][2]);origin=vec(start,u,-1.15 if incoming==1 else 4*o['stretch'][2]+1.15);pr=min((project(origin,a,b)[0],i,project(origin,a,b)[1]) for i,(a,b) in enumerate(zip(ps,ps[1:])));i=pr[1];t=norm(ps[i],ps[i+1]);q=vec(ps[i],t,pr[2]);f=u if incoming==1 else (-u[0],-u[1]);n=(f[1],-f[0]);
  if half:q=vec(q,n,w/4)
  hw=w/4-.18 if half else w/2-.20;v=[vec(vec(q,n,hw),f,.16),vec(vec(q,n,-hw),f,.16),vec(vec(q,n,-hw),f,-.16),vec(vec(q,n,hw),f,-.16)]
  if not all(paved(p) for p in v):continue
  bars.append({'id':id,'width':w,'cell':list(cell),'profile':k in prof,'vertices':[[round(x,3),round(z,3)] for x,z in v],'zebra':zid})
 # Existing ordinary double median, sidewalks and traffic furniture untouched. Validate sample points of patch.
 probes=[]
 for i,j in comp[::110]:
  q=(x0+(i+.5)*step,z0+(j+.5)*step)
  if inside(q,poly):probes.append({'kind':'road','name':'Lenina/Dzerzhinsky enclosed conflict paving','x':round(q[0],3),'z':round(q[1],3),'radius':0,'id':patch['owner']})
 # Negative probes deep in the two real open tram medians outside the intersection.
 negative=[{'x':-2010.,'z':-4752.,'reason':'western tram median outside junction'},{'x':-1966.5,'z':-4690.,'reason':'northern tram median outside junction'}]
 assert all(not inside((s['x'],s['z']),poly) for s in negative)
 # Add crossing-clearance for decorative opposing mapped rails only where the actual car surface is traversed obliquely.
 decorative=root/'decorative_rail/reference/southern_counter_loop.json';new_rail=load(decorative)['ways'];bridge=load(root/'geometry/approach_heights.json');exclude=set(bridge['core'])|{int(k) for k in bridge['rows']};cover=load(root/'coverage/coverage.json');protected=set(cover['protectedKmcIds']);pways=set(cover['protectedOsmWayIds']);seen=[]
 for way in new_rail:
  for a,b in zip(way['points'],way['points'][1:]):
   v=(b[0]-a[0],b[1]-a[1]);L=math.dist(a,b)
   if L<.02:continue
   for k,r in kmc.items():
    if r['kind']==0 or k[0] in protected or r['osm_id'] in pways or r['osm_id'] in exclude or raw[r['osm_id']]['tags'].get('bridge'):continue
    w,ps=data(k);ch=chain(ps)
    if not any(min(a[0],b[0])-12<=p[0]<=max(a[0],b[0])+12 and min(a[1],b[1])-12<=p[1]<=max(a[1],b[1])+12 for p in ps):continue
    for i,(c,d) in enumerate(zip(ps,ps[1:])):
     u=(d[0]-c[0],d[1]-c[1]);det=cross(v,u);R=math.dist(c,d)
     if R<.02 or abs(det)<.5:continue
     angle=abs(det)/(L*R)
     if angle<.40:continue
     ca=(c[0]-a[0],c[1]-a[1]);t=cross(ca,u)/det;s=cross(ca,v)/det
     if not -.001<=t<=1.001 or not -.001<=s<=1.001:continue
     q=vec(a,v,t);distance=ch[i]+s*R
     if any(o[0]==k and math.dist(q,o[1])<.8 for o in seen):continue
     seen.append((k,q));radius=3.45/max(.55,angle)+.35;add_interval(k,distance-radius,distance+radius,0,'mapped opposing decorative track crossing')
 print('local conflict masks',14,'decorative crossings',len(seen),'bars',len(bars),'pavement area',round(area,3))
 return {'schema':1,'junction':'Ленина × Дзержинского','patch':patch,'masks':masks,'stopBars':bars,'roadProbes':probes,'medianProbes':negative,'decorativeCrossings':[{'id':k[0],'cell':list(k[1]),'point':q} for k,q in seen]}

def generate(m,details,crossings,out):
 f=lambda n:f'{n:.4f}f';t=crossings.read_text();d=details.read_text();n='        private static readonly Route10Mask[] route10Masks={';assert t.count(n)==1;xs=[]
 for a in m['masks']:
  args=[f'"{a["id"]}"',str(a['cell'][0]),str(a['cell'][1]),f(a['width']),f(a['p'][0]),f(a['p'][1]),f(a['radius']),str(a['mode']),str(a['profile']).lower()];xs.append('            new('+','.join(args)+'),')
 t=t.replace(n,n+'\n            // Local Lenin/Dzerzhinsky conflict and the physically mapped decorative opposing track.\n'+'\n'.join(xs))
 p=m['patch'];pts=','.join(f'new Vector2({f(v[0])},{f(v[1])})' for v in p['vertices']);cs=['        private static readonly Vector2[] leninaConflict={'+pts+'};','''        private bool LeninaRoadGuard(string id,float width,float x,float z)
        {
            var r=Roads.Find(r=>r.Id==id);if(r==null||r.Profile==null||r.Profile.smooth||Mathf.Abs(r.Width-width)>.055f)return false;
            var a=new Vector3(x-Cell.x*CityData.CellSize,0,z-Cell.y*CityData.CellSize);
            foreach(var q in r.Points)if((a-q).sqrMagnitude<.015f)return true;return false;
        }
        private void Route10LeninaConflict(Road road,MeshBuffer asphalt)
        {
            if(Cell!=new Vector2Int(-2,-5)||road.Id!="1040442494976")return;''']
 cond=' || '.join('!LeninaRoadGuard('+','.join([f'"{x[0]}"',f(x[1]),f(x[2]),f(x[3])])+')' for x in p['guard']);cs.append('            if('+cond+')return;');cs+=['''            Vector3 P(Vector2 p)=>new(p.x-Cell.x*CityData.CellSize,.075f,p.y-Cell.y*CityData.CellSize);
            for(int i=1;i<leninaConflict.Length-1;i++)asphalt.Triangle(P(leninaConflict[0]),P(leninaConflict[i]),P(leninaConflict[i+1]),true);
        }
        // Stop bars follow the incoming approach only, separate from the existing signal and pedestrian zebra.
        private void Route10LeninaStopBars(Road road,MeshBuffer lines)
        {
            if(Cell!=new Vector2Int(-2,-5))return;
            Vector3 P(float x,float z)=>new(x-Cell.x*CityData.CellSize,.095f,z-Cell.y*CityData.CellSize);''']
 for b in m['stopBars']:
  args=','.join('P('+f(x)+','+f(z)+')' for x,z in b['vertices']);cs.append(f'            if(road.Id=="{b["id"]}"&&(road.Profile!=null)=={str(b["profile"]).lower()}&&Mathf.Abs(road.Width-{f(b["width"])})<.055f)lines.Quad('+args+',true);')
 cs+=['        }'];idx=t.rfind('\n    }\n}');assert idx>0;t=t[:idx]+'\n'+'\n'.join(cs)+t[idx:]
 n='            foreach(var span in OpenSpans(path,painted))Strip(lines,span,.055f,.09f);';assert t.count(n)==1;t=t.replace(n,n+'\n            Route10LeninaStopBars(road,lines);')
 n='            Route10GaugeInfill(road, streets);';assert d.count(n)==1;d=d.replace(n,n+'\n            Route10LeninaConflict(road, streets);\n            Route10LeninaStopBars(road, lines);')
 out.mkdir(parents=True,exist_ok=True);(out/'CityDetails.cs').write_text(d);(out/'CityRoute10RoadCrossings.cs').write_text(t)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path);a.add_argument('--replay',type=Path);a.add_argument('--details',type=Path,required=True);a.add_argument('--crossings',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);n=a.parse_args();m=load(n.replay) if n.replay else build(n.root);n.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');generate(m,n.details,n.crossings,n.out);print('masks',len(m['masks']),'probes',len(m['roadProbes']),'patch',m['patch']['patchAreaM2'])
