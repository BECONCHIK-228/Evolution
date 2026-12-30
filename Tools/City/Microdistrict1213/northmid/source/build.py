"""North-mid buildings. Run with Blender -b -P build.py. No operator touches the Unity working tree."""
import bpy,math,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
P=Path(__file__).resolve().parents[1]; S=P/'sources'; A=P/'models'
palette=json.loads((S/'palette.json').read_text());UV={k:((i%8)*128,(i//8)*128,128,128) for i,k in enumerate(palette)};UV['sign']=(0,640,512,128)
def uv(k,u,v):
 x,y,w,h=UV.get(k,UV['concrete']); return ((x+4+u*(w-8))/1024,1-(y+4+(1-v)*(h-8))/1024)
exec((S/'primitives.py').read_text())
def mat():
 bpy.ops.wm.read_factory_settings(use_empty=True);m=bpy.data.materials.new('NorthMid_Atlas');m.use_nodes=True;nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');im=bpy.data.images.load(str(A/'NorthMid_Atlas.png'));im.pack();t.image=im;bs=nt.nodes.get('Principled BSDF');nt.links.new(t.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.84;return m
def CC(r):return r if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(r,r[1:]+r[:1]))>0 else list(reversed(r))
def cut(r,f):
 out=[];p=r[-1];ap=f(p)
 for q in r:
  aq=f(q)
  if (ap>=0)!=(aq>=0):u=ap/(ap-aq);out.append(tuple(p[k]+(q[k]-p[k])*u for k in (0,1)))
  if aq>=0:out.append(q)
  p=q;ap=aq
 return out
def nm(e,s,d):p=e.p(s,d,0);return [p[0],-p[1]]
def polybox(b,r,base,h,k,roof='roof'):
 r=CC(r);prism(b,r,h,base,roof,False)
 for i,a in enumerate(r):
  e=Edge(a,r[(i+1)%len(r)]);e.quad(b,0,e.L,base,h,0,k)
def colblock(c,e,s0,s1,d0,d1,z0,z1):
 if c is not None:e.box(c,s0,s1,d0,d1,z0,z1,'concrete')
def slot(b,e,c,s,w,piv,doors):
 h=.32; e.box(b,s-w/2-.08,s+w/2+.08,0,.12,h,h+2.18,'steel');e.quad(b,s-w/2,s+w/2,h+.03,2.44,.125,'door')
 e.box(b,s-w/2-.50,s+w/2+.5,-.02,1.35,2.52,2.71,'ivory');e.box(b,s-w/2-.40,s+w/2+.40,0,.70,0,h,'step')
 colblock(c,e,s-w/2-.40,s+w/2+.40,0,.70,0,h);colblock(c,e,s-w/2-.50,s+w/2+.50,0,1.35,2.52,2.71)
 e.stairs(b,c,s-w/2-.35,w+.70,.70,h,piv,'residential entrance',doors,b.lod==0)
 if b.lod==0:
  for side in (-1,1):
   a=s+side*(w/2+.32);e.box(b,a-.03,a+.03,.55,.61,0,1.23,'steel')
def ramp(b,e,c,s):
 h=.32;w=1.30;d0=.08;d1=1.38;D=1 if e.L-s>7.5 else -1
 x=s+D*1.22;y=x+D*5.8
 def v(q,dep,z):return e.p(q,dep,z)
 for t in (b,c):
  if t is None:continue
  # Level approach along the facade meets the upper landing; no riser across the foot of the ramp.
  e.box(t,s-1.22,s+1.22,d0,d1,0,h,'step')
  ps=[v(x,d0,0),v(x,d1,0),v(x,d0,h),v(x,d1,h),v(y,d0,0),v(y,d1,0)]
  mid=sum((Vector(k) for k in ps),Vector())/6
  for f in [(0,1,3,2),(4,5,1,0),(2,3,5,4),(0,2,4),(1,5,3)]:
   pts=[ps[i] for i in f];t.face(pts,'step',sum((Vector(k) for k in pts),Vector())/len(pts)-mid)
 if b.lod==0:
  for f in [0,.333,.666,1]:
   a=x+(y-x)*f;z=h*(1-f);e.box(b,a-.025,a+.025,d1-.04,d1+.015,z,z+.93,'steel')
  for hh in (.72,.92):
   b.face([v(x,d1-.04,h+hh),v(y,d1-.04,hh),v(y,d1+.01,hh),v(x,d1+.01,h+hh)],'steel',(0,0,1))
def landing(b,e,s,w,z,d,facing,openbal,near,style):
 # Open recessed shadow opening or enclosed glazed balcony. LOD1 uses silhouette strip and atlas face.
 k='bal' if not openbal else 'shadow';e.quad(b,s-w/2,s+w/2,z+.34,z+2.47,d,k)
 if near:
  if openbal:e.quad(b,s-w/2+.14,s+w/2-.14,z+.97,z+2.16,d+.008,'window')
  e.box(b,s-w/2,s+w/2,d-.015,d+.38,z+.05,z+1.00,facing if openbal else style)
  e.box(b,s-w/2,s+w/2,d,d+.39,z+2.56,z+2.72,'ivory')
  e.box(b,s-w/2,s-w/2+.10,d,d+.35,z+1.0,z+2.56,facing);e.box(b,s+w/2-.10,s+w/2,d,d+.35,z+1.0,z+2.56,facing)
  if not openbal:e.quad(b,s-w/2+.10,s+w/2-.10,z+1,z+2.56,d+.34,'glaze')
 else:
  e.quad(b,s-w/2,s+w/2,z+.05,z+1.01,d+.01,facing if openbal else style)
  e.quad(b,s-w/2,s+w/2,z+2.56,z+2.72,d+.013,'ivory')
def residential(h,b,c,doors):
 n=h['name']; raw=h['rings'][0];r=CC(raw);edges=[Edge(raw[i],raw[(i+1)%len(raw)]) for i in range(len(raw))]
 assert r==raw,('reverse',n)
 floors={'74':16,'74А':18,'74Б':16,'74В':9}[n];pitch={'74':2.98,'74А':2.96,'74Б':2.91,'74В':2.85}[n]
 axis=Vector((.875,-.484));coord=lambda v:Vector(v).dot(axis)
 # Section heights: projected intervals of one connected native footprint, not separate invented houses.
 spec=[(-1e5,1e5,floors)] if n!='74Б' else [(-1e5,-20,16),(-20,0,15),(0,21,13),(21,1e5,12)]
 def H(f):return f*pitch+.68
 entry={}
 for d in json.loads((S/'doorpoints.json').read_text())[n]:entry.setdefault(d['edge'],[]).append(d['t'])
 for si,(lo,hi,f) in enumerate(spec):
  seg=cut(cut(r,lambda p:coord(p)-lo),lambda p:hi-coord(p));top=H(f);prism(b,seg,top,0,'roof',False)
  if c is not None:polybox(c,seg,0,top,'concrete')
  for aa,bb in zip(seg,seg[1:]+seg[:1]):
   e=Edge(aa,bb);is_split=(abs(coord(aa)-lo)<1e-4 and abs(coord(bb)-lo)<1e-4) or (abs(coord(aa)-hi)<1e-4 and abs(coord(bb)-hi)<1e-4)
   if is_split:
    maxi=hi if abs(coord(aa)-hi)<1e-4 else lo
    other=next(j for l,u,j in spec if ((abs(l-maxi)<1e-5 or abs(u-maxi)<1e-5) and j!=f))
    if f<other:continue
    e.quad(b,0,e.L,H(other),top,0,'sand')
   e.box(b,0,e.L,-.15,.016,top,top+.24,'ivory')
 # Cap/tall service shafts on towers, lower four lift overruns on longer homes.
 for i in (0,2) if len(edges)==4 else ([1,5] if n=='74Б' else [3,4]):
  e=edges[i];ks=([.47] if len(edges)==4 else ([.33,.68] if e.L>29 else [.5]))
  for k in ks:
   x=e.L*k; depth=min(3.1,e.L*.15);ff=next(v for lo,hi,v in spec if lo<=coord(nm(e,x,-3.1))<=hi)
   ht=2.15 if n in ('74','74А') else 1.65;t=H(ff);w=min(e.L*.15,4.35);e.box(b,x-w/2,x+w/2,-depth-3.25,-depth,t,t+ht,'plaster');e.box(b,x-w/2-.1,x+w/2+.1,-depth-3.35,-depth+.10,t+ht,t+ht+.14,'roof')
 for i,e in enumerate(edges):
  splits=[0,e.L]; a=coord(nm(e,0,0));v=coord(nm(e,e.L,0))-a
  if abs(v)>1e-5:
   for lo,hi,_ in spec[:-1]:
    u=(hi-a)/v*e.L
    if .01<u<e.L-.01:splits.append(u)
  splits.sort()
  centers=[e.L*t for t in entry.get(i,[])]
  for start,end in zip(splits,splits[1:]):
   F=next(f for l,u,f in spec if l<=coord(nm(e,(start+end)/2,0))<=u);top=H(F)
   facing={'74':'limestone','74А':'ochre','74Б':'sand','74В':'plaster'}[n];low={'74':'earth','74А':'earth','74Б':'clay','74В':'sand'}[n];lower=pitch*(4 if n in ('74','74А') else 3 if n=='74В' else 1)
   e.quad(b,start,end,0,.38,0,'plinth');e.quad(b,start,end,.38,lower,0,low,b.lod==0);e.quad(b,start,end,lower,top,0,facing,b.lod==0)
   bays=max(1,round((end-start)/(3.3 if n.startswith('74') else 3.2)));st=(end-start)/bays
   for j in range(bays):
    s=start+st*(j+.5);band=any(abs(s-ent)<=st*.51 for ent in centers); w=min(1.48,.57*st); typ='window' if (j+i)%6 else 'win2'
    # Continuous lift/stair glazing and side pilasters seen along tower corners.
    glazed=(len(r)==4 and ((e.L>27 and j in [0,bays-1]) or (i==1 and j==bays//2))) or band
    broad=(len(r)==4 and (e.L>26 and j in [2,3]) or n=='74Б' and (j+i)%5 in [1,2] and e.L>15 or n=='74В' and (j+i)%5==2 and e.L>18)
    if glazed and not band and len(r)==4:
     w0=min(st*.81,2.30);e.box(b,s-w0/2-.08,s+w0/2+.08,0,.38,.50,top-.24,'ivory')
    for f in range(F):
     z=.22+pitch*f
     if f==0 and band:continue
     if glazed:
      width=min(st*.82,2.22) if len(r)==4 and not band else min(st*.56,1.46);D=.39 if len(r)==4 and not band else .037
      e.quad(b,s-width/2,s+width/2,z+.16 if len(r)==4 else z+.55,z+pitch-.18,D,'stairs')
     elif broad and f>0:landing(b,e,s,min(st*.94,3.8),z,.035,facing,((f+j)%7!=1),b.lod==0,low)
     else:
      e.quad(b,s-w/2,s+w/2,z+.71,z+2.12,.030,typ)
      if b.lod==0:e.box(b,s-w/2-.045,s+w/2+.045,.035,.15,z+.62,z+.71,'silver')
  for s in centers:
   slot(b,e,c,s,1.76,h['pivot'],doors)
   if n=='74Б':ramp(b,e,c,s)
 return H(max(f for _,_,f in spec))+2.29
def market(h,b,c,doors):
 r=h['rings'][0];top=5.80;prism(b,r,top,0,'roof_light',False)
 if c is not None:polybox(c,r,0,top,'concrete')
 for i in range(4):
  e=Edge(r[i],r[(i+1)%4]);L=e.L;e.quad(b,0,L,0,.48,0,'plinth');e.quad(b,0,L,.48,top,0,'panel',b.lod==0);e.box(b,0,L,-.2,.03,top,top+.20,'silver')
  # Photo exterior includes irregular green/yellow frieze along three public sides.
  count=max(5,round(L/2.5))
  for j in range(count):
   for k in range(2):e.quad(b,j*L/count,(j+1)*L/count,top-.85+k*.425,top-.425+k*.425,.018,('grassgreen','yellow','green','yellow','panel')[(j*3+k*2+i)%5])
  if i==3:
   mid=L*json.loads((S/'doorpoints.json').read_text())['76'][0]['t']
   for j in range(14):
    s=(j+.5)*L/14; wid=L/14-.18
    if abs(s-mid)<2.5 or j in (0,13):continue
    e.quad(b,s-wid/2,s+wid/2,.83,3.56,.026,'shop')
   e.box(b,mid-3.65,mid+3.65,0,.36,.15,4.20,'yellow');e.quad(b,mid-3.20,mid+3.20,.16,3.70,.37,'shop');e.quad(b,mid-1.42,mid+1.42,.16,2.61,.39,'door')
   e.box(b,mid-2.85,mid+2.85,0,2.3,3.66,3.95,'steel');e.box(b,mid-2.9,mid+2.9,0,1.4,0,.145,'step');colblock(c,e,mid-2.9,mid+2.9,0,1.4,0,.145);colblock(c,e,mid-2.85,mid+2.85,0,2.3,3.66,3.95)
   if c is not None:doors.append({'kind':'public market entrance','front':e.world(mid,1.6,h['pivot'])})
   e.box(b,mid-5,mid+5,0,.16,top+.14,top+1.35,'grassgreen');e.quad(b,mid-4.95,mid+4.95,top+.18,top+1.31,.172,'sign')
  elif b.lod==0:
   for j in (.24,.59,.79):
    s=L*j;e.box(b,s-.46,s+.46,.014,.38,3.60,4.30,'silver');e.quad(b,s-.38,s+.39,3.68,4.19,.385,'vent')
 return top+1.35
def garage(h,b,c,doors):
 r=h['rings'][0]; e=Edge(r[2],r[3]); W=e.L;D=(Edge(r[1],r[2]).L+Edge(r[3],r[0]).L)/2; dep=3.10;H=5*dep+1.0;rr=W/4-.18
 # Paired circular ramps at western end stay within the main source's extreme coordinates.
 def rect(s0,s1,d0,d1):return CC([nm(e,s0,d0),nm(e,s1,d0),nm(e,s1,d1),nm(e,s0,d1)])
 body=rect(0,W,-D,-rr+.15);prism(b,body,H,0,'roof',False)
 if c is not None:polybox(c,body,0,H,'concrete')
 for i,a in enumerate(body):
  f=Edge(a,body[(i+1)%len(body)]);L=f.L;f.quad(b,0,L,0,H,0,'limestone',b.lod==0)
  for level in range(5):
   z=.45+level*dep
   # Narrow continuous ventilation slots, grey panel band and visible vertical mullions, per panorama.
   f.quad(b,.05,L-.05,z+.32,z+1.00,.025,'steel');f.quad(b,.06,L-.06,z+.38,z+.78,.032,'shadow')
   if b.lod==0:
    for j in range(1,math.ceil(L/2.1)):s=j*2.1;f.quad(b,s,min(s+.072,L),z+.34,z+.98,.043,'silver')
  f.box(b,0,L,-.12,.01,H,H+.22,'steel')
 # Tesselated twin ramp drums. Exposed arc has a continuous cream rainscreen, recessed transfer slots and mullions.
 for sx in (W*.25,W*.75):
  segs=32 if b.lod==0 else 16
  cir=CC([nm(e,sx+math.cos(math.tau*j/segs)*rr,-rr+math.sin(math.tau*j/segs)*rr) for j in range(segs)])
  prism(b,cir,H+.10,0,'roof',False)
  if c is not None:
   simple=CC([nm(e,sx+math.cos(math.tau*j/16)*rr,-rr+math.sin(math.tau*j/16)*rr) for j in range(16)]);polybox(c,simple,0,H+.1,'concrete')
  for j,a in enumerate(cir):
   f=Edge(a,cir[(j+1)%segs]);L=f.L;f.quad(b,0,L,0,H+.10,0,'limestone');f.quad(b,0,L,.18,2.58,.012,'plinth');f.quad(b,0,L,2.55,3.05,.021,'shadow');f.quad(b,0,L,6.45,7.50,.021,'panel')
   if j%(2 if b.lod==0 else 1)==0:
    f.quad(b,L*.42,L*.64,3.12,H-.2,.026,'steel')
    if b.lod==0:
     for z in [3.3,6.6,9.7,12.8]:f.quad(b,L*.46,L*.60,z,z+1.65,.029,'stairs')
 # Narrow entrance portal as visible at base of the junction between volume and round ramps.
 side=Edge(r[3],r[0]);s=side.L*.17;side.quad(b,s-2.10,s+2.10,.10,2.72,.035,'garage')
 if c is not None:doors.append({'kind':'closed parking gate','front':side.world(s,.4,h['pivot'])})
 return H+.22
def build(h):
 material=mat();c=Batch(2);doors=[];objs=[];count={};fn=market if h['name']=='76' else garage if h['name']=='78' else residential
 for i in (0,1):
  b=Batch(i);H=fn(h,b,c if i==0 else None,doors);o=b.object('LOD'+str(i),material);objs.append(o);count[o.name]=sum(len(f)-2 for f in b.faces)
  if i==0:height_actual=max(v.z for v in b.verts)
 o=c.object('COL_Shell',material);objs.append(o);count[o.name]=sum(len(f)-2 for f in c.faces)
 for o in objs:o.select_set(True)
 bpy.context.view_layer.objects.active=objs[0];name='House_'+str(h['id']);bpy.ops.export_scene.fbx(filepath=str(A/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,bake_space_transform=False,add_leaf_bones=False,path_mode='STRIP',embed_textures=False)
 for o in objs[1:]:o.hide_set(True);o.hide_render=True
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(S/(name+'.blend')),compress=True)
 return dict(id=str(h['id']),address='Шахтёров, '+h['name'],pivot=h['pivot'],cell=h['cell'],ring=h['rings'][0],height=round(height_actual,4),triangles=count,entrances=doors,fbx='models/'+name+'.fbx',blend='sources/'+name+'.blend',rotation=[0,0,0],placement='native blenderModel mirror X (Unity scale -1,1,1); ground on pivot; FBX axis -Z/+Y')
rec=[]
for h in json.loads((S/'houses.json').read_text()):
 rec.append(build(h));(P/'manifest.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False));print('NORTHMID',rec[-1]['address'],rec[-1]['triangles'],flush=True)
