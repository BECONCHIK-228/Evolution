import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).parent;src=json.load(open(R/'source/raw/House_89918237696-source.json'));site=json.load(open(R/'comfort-site.json'));oldman=json.load(open(R/'before/Shakhterov81B.json'));newman=json.load(open(R/'models/Shakhterov81B.json'));pv=src['pivot'];rr=src['rings'][0]['vertices'];a=Vector((rr[1]['x'],-rr[1]['y'],0));b=Vector((rr[2]['x'],-rr[2]['y'],0));t=(b-a).normalized();out=Vector((-t.y,t.x,0));L=(b-a).length;F=lambda s:11.5+(36.4-s)*.014+1.2*max(0,-s)/5.4;P=lambda s:F(s)+6.69;U=lambda s:.70-.25*max(0,min(1,(s-18)/27.))
checks=[]
def check(ok,label,detail=None):checks.append({'name':label,'pass':bool(ok),'detail':detail})
def coords(v):return tuple(float(q) for q in v)
def sdh(v):
 p=Vector(v)-a;return p.dot(t),p.dot(out),v[2]
def point(s,d,h):return a+t*s+out*d+Vector((0,0,h))
def world(v):return [float(v[0]+pv['x']),float(v[2]),float(-v[1]+pv['z'])]
def signature(o,filter=None,transform=None,uv=False):
 m=o.data;res=[];uvd=m.uv_layers.active.data
 for g in m.polygons:
  vs=[m.vertices[i].co.copy() for i in g.vertices];
  if filter and not filter(vs):continue
  arr=[]
  for idx,v in enumerate(vs):
   if transform:v=transform(v)
   q=tuple(round(float(x),4) for x in v)
   if uv:q=q+tuple(round(float(x),5) for x in uvd[g.loop_indices[idx]].uv)
   arr.append(q)
  res.append((m.materials[g.material_index].name,tuple(sorted(arr))))
 return sorted(res)
def load(path):bpy.ops.wm.open_mainfile(filepath=str(path));return {o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
def structural_filter(name):
 def yes(vs):
  if name in ('Collision','Roof') or name.endswith('_Collision') or name.endswith('_Roof'):return all(v.z>7.5 for v in vs)
  return all(v.z>=6.38-1e-4 and sdh(v)[1]<2.1 for v in vs)
 return yes
old=load(R/'before/Shakhterov81B.blend');base={};prefix='Shakhterov81B_'
for k in ('Shell','Trim','Fixtures','Balconies'):base[k]=signature(old[prefix+k],uv=True)
hi={k:signature(old[prefix+k],filter=structural_filter(k),uv=True) for k in ('Frames','Glazing','Entrances','Collision','Roof')}
oldroof=signature(old[prefix+'Collision'],filter=lambda vs:all(v.z>18.54 for v in vs));oldsign=signature(old[prefix+'Signage'],transform=lambda v:v+out*(F(sdh(v)[0])-.557),uv=True)
# Preserve exact older residential door arrays and every material name/path.
check(all(newman['materials'].get(k)==v for k,v in oldman['materials'].items()),'all original material definitions exact (new photo-detail slots explicitly additive)');check(oldman['pivot']==newman['pivot'] and oldman['footprint']==newman['footprint'],'original tower pivot and KMC1 footprint exact');check([q for q in oldman['entrances'] if q['edge']==3]==[q for q in newman['entrances'] if q['edge']==3],'four residential entries exact')
new=load(R/'models/Shakhterov81B.blend');
for k,s in base.items():check(signature(new[prefix+k],uv=True)==s,k+' all original geometry and UV exact',len(s))
for k,s in hi.items():check(signature(new[prefix+k],filter=structural_filter(k),uv=True)==s,k+' unchanged upper story geometry and UV',len(s))
check(signature(new[prefix+'Collision'],filter=lambda vs:all(v.z>18.54 for v in vs))==oldroof,'original tower collision roof exact',len(oldroof))
 # Original names retained; corrected placement based on independent 2025 panorama rays, new logos only on verified cards/photos.
sign=new[prefix+'Signage'];M=sign.data;by={};uv=M.uv_layers.active.data
for poly in M.polygons:
 k=M.materials[poly.material_index].name
 if not k.startswith('S81_Sign_'):continue
 ds=[sdh(M.vertices[i].co) for i in poly.vertices];uvs=[tuple(uv[j].uv) for j in poly.loop_indices];by.setdefault(k,[]).append((ds,uvs))
expected={'bakery':(-5.28,11.73),'begemag':(11.85,20.66),'papa':(20.85,26.12),'komfort':(26.30,35.02),'meitan':(35.18,38.12),'directory':(38.26,41.32),'akvarelik':(41.52,44.62),'rossko':(45.46,L-.27)}
for k,(a0,b0) in expected.items():
 faces=by.get('S81_Sign_'+k,[]);pts=[v for ds,_ in faces for v in ds];uvs=[u for _,us in faces for u in us];ok=bool(pts) and abs(min(v[0] for v in pts)-a0)<.0002 and abs(max(v[0] for v in pts)-b0)<.0002 and max(abs(v[1]-(F(v[0])+.003)) for v in pts)<.0002 and min(u[0] for u in uvs)>=-.0001 and max(u[0] for u in uvs)<=1.0001 and min(u[1] for u in uvs)>=-.0001 and max(u[1] for u in uvs)<=1.0001
 check(ok,'verified brand frontage and UV: '+k,{'s':[a0,b0],'faces':len(faces)})
check(len(by.get('S81_Sign_bakery',[]))==2,'bakery continuous texture across short building seam')
check('S81_Sign_rossko_window' in by and 'S81_Sign_bikerack' in by,'observed window graphic and bicycle rack sign preserved')
# Direct optical sightline onto every storefront logo: opacity/geometry not overlapped by roof overhang, cap or neighbouring sign.
Trees=[]
for o in new.values():
 if o.name.endswith('_Collision'):continue
 m=o.data;m.calc_loop_triangles();Trees.append((o.name,BVHTree.FromPolygons([v.co.copy() for v in m.vertices],[tuple(u.vertices) for u in m.loop_triangles],all_triangles=True)))
for k,(aa,bb) in expected.items():
 for ss in (aa+(bb-aa)*.20,aa+(bb-aa)*.50,aa+(bb-aa)*.80):
  target=point(ss,F(ss)+.003,5.1);eye=point(ss,F(ss)+9.,5.1);v=target-eye;dist=v.length;hits=[]
  for n,B in Trees:
   h=B.ray_cast(eye,v.normalized(),dist+.02)
   if h[0] is not None:hits.append((h[3],n))
  first=min(hits) if hits else None;check(first is not None and first[1].endswith('_Signage') and abs(first[0]-dist)<.003,'logo face unobstructed '+k,first)
# Actual physical ray sampling through the new generated geometry.
o=new[prefix+'Collision'];m=o.data;m.calc_loop_triangles();C=BVHTree.FromPolygons([v.co.copy() for v in m.vertices],[tuple(u.vertices) for u in m.loop_triangles],all_triangles=True)
roofSamples=[];retailRoofSamples=[];podiumSamples=[];stepSamples=[];outsideSamples=[];wallSamples=[]
def down(s,d,z0,y,tag,arr):
 p=point(s,d,z0);hit=C.ray_cast(p,Vector((0,0,-1)),30);got=None if hit[0] is None else float(hit[0].z);ok=got is not None and abs(got-y)<.003;w=world(point(s,d,y));check(ok,tag,{'s':s,'d':d,'world':w,'actual':got});arr.append({'world':w,'s':s,'d':d,'expected':y})
for i in range(0,len(src['roof']),3):
 vs=src['roof'][i:i+3];v=Vector((sum(q['x'] for q in vs)/3,-sum(q['y'] for q in vs)/3,18.55));s,d,_=sdh(v);down(s,d,30,18.55,'original tower roof surface',roofSamples)
for s in (-4.2,-2.5,1.0,12,25,36.4,47,59,L-1):
 for d in (1.3,5.25,F(s)-.45):down(s,d,10,6.32,'new physically continuous flat retail roof',retailRoofSamples)
 for d in (F(s)+.8,F(s)+3.3,P(s)-.18):down(s,d,2.4,U(s),'upper red podium surface',podiumSamples)
 # horizontal physical fascia from pedestrian height, not a floating facade
 start=point(s,F(s)+1.2,2.2);hit=C.ray_cast(start,-out,4);got=None if hit[0] is None else sdh(hit[0])[1];check(got is not None and abs(got-(F(s)-.077))<.003,'new retail body physical external wall',{'s':s,'d':got});wallSamples.append({'origin':world(start),'direction':[-out.x,0,out.y],'expectedDistance':1.277})
 # no new invisible surface past lower walkway toe.
 d=P(s)+1.50;hit=C.ray_cast(point(s,d,2.5),Vector((0,0,-1)),5);check(hit[0] is None,'no ghost geometry on lower plaza beyond podium and stairs',{'world':world(point(s,d,.19))});outsideSamples.append({'world':world(point(s,d,.19))})
for ss in (17.98,18.02,44.98,45.02):down(ss,F(ss)+3.4,2.4,U(ss),'exact continuous podium gradient joint',podiumSamples)
for q in site['entrances']:
 s=q['s'];toe=q['run'];n=q['stepCount'];ra=s-q['width']/2+(.68 if s==15 else 0);bb=s+q['width']/2
 for ss in (ra+(bb-ra)*.20,(ra+bb)/2,ra+(bb-ra)*.80):
  for i in range(n):down(ss,P(ss)+toe*(i+.5)/n,2.4,U(ss)-(i+1)*(U(ss)-.19)/n,'actual step tread physical grade',stepSamples)
 newq=next(d for d in newman['entrances'] if abs(d['s']-s)<.0001 and d['edge']==1);err=max(abs(w-v) for key in ('toeWorld','thresholdWorld') for w,v in zip(q[key],newq[key]));check(err<.0002,'shared courtyard exact toe/threshold',err);down(s,F(s)+.30,2.4,U(s),'new retail entrance landing',podiumSamples)
for k in (.15,.45,.75,.95):
 s=15-3.8/2+.34;down(s,P(s)+1.28*k,2.4,U(s)-k*(U(s)-.19),'short confirmed stroller ramp physical approach',stepSamples)
result={'passed':sum(c['pass'] for c in checks),'total':len(checks),'checks':checks,'roofSamples':roofSamples,'retailRoofSamples':retailRoofSamples,'podiumSamples':podiumSamples,'stepSamples':stepSamples,'outsideSamples':outsideSamples,'wallSamples':wallSamples};(R/'extension-qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('COMFORT EXTENSION QA',result['passed'],'/',result['total']);print('FAILURES',[c for c in checks if not c['pass']]);assert result['passed']==result['total']
