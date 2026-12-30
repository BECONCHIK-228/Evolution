"""Portable Blender 5 CLI: blender -b -t 2 -P sources/build.py. Isolated, georegistered native city rings; no network."""
from pathlib import Path
import bpy,math,sys,json,hashlib,random
D=Path(__file__).resolve().parents[1]
src=json.load(open(D/'sources/selected.json'));evidence=json.load(open(D/'sources/address-evidence.json'));pal=json.load(open(D/'sources/palette.json'))
X=lambda lon:(lon-86.106)*111320*math.cos(math.radians(55.387))
Z=lambda lat:(lat-55.387)*111320
def lbl(k):return k.lower().rstrip('12') if k.startswith(('13A','15A')) else k.lower()
def cc(p):return (p[0],-p[1])
def area(poly):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))*.5
def safe(poly):
 out=[]
 for p in poly:
  if not out or math.dist(out[-1],p)>.0001:out.append(p)
 if len(out)>1 and math.dist(out[-1],out[0])<.0001:out.pop()
 return out
def clip(poly,x,sign):
 if not poly:return []
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=(a[0]-x)*sign;db=(b[0]-x)*sign
  if da>=0:out.append(a)
  if (da>0 and db<0) or (db>0 and da<0):
   t=da/(da-db);out.append((x,a[1]+(b[1]-a[1])*t))
 return safe(out)
class Batch:
 def __init__(self):self.v=[];self.vm={};self.f=[];self.uv=[]
 def face(self,points,key='membrane',uv=None):
  if len(points)<3:return
  vi=[]
  for p in points:
   q=tuple(round(x,5) for x in p)
   if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
   vi.append(self.vm[q])
  if len(set(vi))<3:return
  idx=pal.index(key);u,v=(idx%8)/8,(7-idx//8)/8; lo=4.5/1024;sz=119/1024
  if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)] if len(vi)==4 else [( .5+.48*math.cos(i*2*math.pi/len(vi)), .5+.48*math.sin(i*2*math.pi/len(vi))) for i in range(len(vi))]
  self.uv.append([(u+lo+su*sz,v+lo+sv*sz) for su,sv in uv]);self.f.append(vi)
 def obj(self,name,withmat=True):
  me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update();ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
  if withmat:
   me.materials.append(M);layer=me.uv_layers.new(name='UVMap')
   import array
   flat=array.array('f',(float(z)for face in self.uv for pair in face for z in pair));layer.data.foreach_set('uv',flat)
  return ob
class Edge:
 def __init__(self,a,b):self.a=a;self.b=b;self.L=math.dist(a,b);self.dx=(b[0]-a[0])/self.L;self.dy=(b[1]-a[1])/self.L
 def p(self,u,o,z):return (self.a[0]+self.dx*u-self.dy*o,self.a[1]+self.dy*u+self.dx*o,z)
 def face(self,q,l,r,b,t,o,key):
  if r<=l or t<=b:return
  q.face([self.p(l,o,b),self.p(l,o,t),self.p(r,o,t),self.p(r,o,b)],key,[(0,0),(0,1),(1,1),(1,0)])
 def box(self,q,l,r,b,t,back,front,key,side=None):
  if r<=l or t<=b:return
  side=side or key
  f=[self.p(l,front,b),self.p(l,front,t),self.p(r,front,t),self.p(r,front,b)];h=[self.p(l,back,b),self.p(l,back,t),self.p(r,back,t),self.p(r,back,b)]
  q.face(f,key,[(0,0),(0,1),(1,1),(1,0)]);q.face(h[::-1],side)
  for i in range(4):j=(i+1)%4;q.face([f[j],f[i],h[i],h[j]],side)
def horizontal(q,poly,z,key,up=True):
 if len(poly)<3 or abs(area(poly))<1e-6:return
 if (area(poly)>0)!=up:poly=poly[::-1]
 q.face([(*p,z) for p in poly],key)
def material():
 global M
 M=bpy.data.materials.new('SBor_Facades');M.use_nodes=True;nt=M.node_tree;pr=nt.nodes.get('Principled BSDF');im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(D/'textures/SBor_Facades.png'));im.interpolation='Linear';nt.links.new(im.outputs['Color'],pr.inputs['Base Color']);pr.inputs['Roughness'].default_value=.79;im.image.pack()
def prop(k):
 return {'13':(9,3.0,'stone','umber'),'13a':(9,3.0,'cream','clay'),'15':(10,2.95,'stone','pink'),'15a':(9,3.0,'sand','brown'),'19':(10,2.92,'lemon','terracotta'),'19a':(10,2.94,'butter','terracotta'),'21':(10,3.02,'butter','terracotta'),'11b':(3,3.7,'schoolbrick','poolblue')}[lbl(k)]
def floors(k,x):
 if k=='21' and x>24:return 16
 if k=='11B' and x<0:return 2
 return prop(k)[0]
def levels(k,x):return .62+floors(k,x)*prop(k)[1]+.28
def section(k):return 24 if k=='21' else 0 if k=='11B' else None
def nearest(projects):
 best=None
 for k,e,i,point in projects:
  x,y=point;u=max(.01,min(e.L-.01,(x-e.a[0])*e.dx+(y-e.a[1])*e.dy));d=math.dist(e.p(u,0,0)[:2],point);cand=(d,k,i,u)
  if best is None or cand<best:best=cand
 return best
def location(k,coord):
 lon,lat=coord;px,_,pz=src[k]['pivot'];return X(lon)-px,-(Z(lat)-pz)
def getedges(k):
 ring=[cc(p) for p in src[k]['rings'][0]];return [Edge(a,b) for a,b in zip(ring,ring[1:]+ring[:1])]
entries={k:[] for k in src}
for lab,ad in evidence.items():
 ks=[k for k in src if lbl(k)==lab]
 if not ks:continue
 for j,ent in enumerate(ad.get('entrances') or []):
  d,k,i,u=nearest((k,e,i,location(k,ent['coordinates'])) for k in ks for i,e in enumerate(getedges(k)));e=getedges(k)[i]
  if e.L<1.5 or d>12:continue
  name=ent.get('name',str(j+1));entries[k].append(dict(number=name,edge=i,u=round(u,3),mapProjectionError=round(d,3)))
def extra_positions(k):return [{'type':n,'edge':i,'u':u,'error':round(d,2)}for n,coord,_ in evidence[lbl(k)]['businesses'] if (k=='13' and n=='Алиса') or (k=='11B' and n=='Бассейн') for d,_,i,u in [nearest((k,e,i,location(k,coord))for i,e in enumerate(getedges(k)))]]
def addwall(k,e,n,i,rr,near,far,coll):
 name=lbl(k);fl,fh,base,accent=prop(k);h=.62+n*fh+.28;L=e.L;at=e.a[0]+e.dx*L*.5; school=name=='11b'
 # Blank gables at 13A: the panoramic end wall is two broad bands framing cream stucco.
 blank=(name in ('13a','15a') and 10<L<15.4 and rr==0 and (i%2==0 or len(src[k]['rings'][0])==4))
 for q in (near,far,coll):e.face(q,0,L,-.2,h,0,base)
 for q in (near,far):
  e.face(q,0,L,0,.79,.014,'base')
  if blank:
   e.face(q,0,L,1.3,1.65,.018,accent);e.face(q,0,L,3.0,4.0,.018,accent);e.face(q,L*.47,L*.56,4.0,h-.3,.018,accent)
  if name in ('19','19a','21'):
   for a,b in [(1.0,3.45),(h*.42,h*.46),(h*.69,h*.73)]:e.face(q,0,L,a,b,.018,accent)
  if school:
   e.face(q,0,L,.85,1.35,.02,'brickred');e.face(q,0,L,h-.64,h-.22,.02,'poolblue')
 # Parapet with an outer metal flashing. Never climb over the courtyard or span a hole.
 e.box(near,0,L,h-.06,h+.24,-.20,.045,'zinc');e.face(far,0,L,h-.06,h+.22,.013,'zinc')
 if L<2.1 or blank:return
 # Vary actual architecture with address and facade length; never put fake windows down the side of bay nibs.
 if L<2.8 and name in ('15','13','13a','15a','11b'):return
 count=max(1,int(round(L/(3.55 if school else 3.75))));spacing=L/count
 if L<6.2:count=1;spacing=L
 if rr:count=max(1,int(L//3.85));spacing=L/count
 for b in range(count):
  c=(b+.5)*spacing;od=(b+i)%6;glazing=False;vertical=False
  if name=='13':glazing=(od in (0,1,4) and L>12);vertical=od in (2,5)
  elif name=='13a':glazing=(od in (0,3,4) and L>14);vertical=od in (1,2)
  elif name=='15':glazing=(i%5 in (1,4) and L>=4)or(L>10 and b==1);vertical=(i%5 in (0,2))
  elif name=='15a':glazing=od in (0,3,4) and L>=7;vertical=od in (1,2)
  elif name in ('19','19a','21'):glazing=(od in (0,1,3,4) and L>=12);vertical=od==2 or (L<18 and b in (0,count-1))
  elif school:vertical=od==1;glazing=False
  if rr:vertical=False
  if vertical:
   w=spacing*(.89 if name=='15' else .73);e.face(near,c-w/2,c+w/2,.83,h-.22,.022,accent);e.face(far,c-w/2,c+w/2,.83,h-.22,.022,accent)
  bw=min(3.24,spacing*.85); ww=min(1.72,spacing*.62); protrude=(.44 if name in ('19','19a','21') else .29) if glazing else .036
  if glazing:
   if near:e.box(near,c-bw/2,c+bw/2,1.12,h-.24,.028,protrude,base,'concrete')
   e.face(far,c-bw/2,c+bw/2,1.12,h-.24,.030,base)
  for s in range(n):
   z=.62+s*fh;win='window'+str(1+(s*3+b*7+i)%5);g='loggia'+str(1+(s+b+i)%4)
   if school:
    w=min(spacing*.9,4.5);l,r=c-w/2,c+w/2;lo=z+.75;hi=z+fh-.43
    if n==2 and s==0 and L>18:hi=z+fh-.16
    texture='ribbon'
   elif glazing:
    l,r=c-bw*.47,c+bw*.47;lo=z+(.53 if name in ('13','15') else .70);hi=z+fh-.19;texture=g
   else:
    l,r=c-ww/2,c+ww/2;lo=z+.78;hi=z+fh-.55;texture=win
   # Physical recess frames/sills on near, same opening pattern cheaply as a single quad at far.
   e.face(near,l,r,lo,hi,protrude+.015,texture);e.face(far,l,r,lo,hi,.054,texture)
   if glazing:
    e.box(near,l-.035,r+.035,z+.21,z+.35,.03,protrude+.07,'enamel' if name in ('19','19a','21') else 'concrete')
   else:
    e.box(near,l-.055,r+.055,lo-.077,lo-.001,.025,.13,'zinc')
   if (name in ('13a','15a','15') and s>0 and not glazing):
    e.face(near,c-spacing*.495,c+spacing*.495,z-.025,z+.018,.025,'joint')
 if name=='19a' and L<20 and i==min((j for j,x in enumerate(getedges(k)) if x.L<20),key=lambda j:-sum(getedges(k)[j].p(getedges(k)[j].L/2,0,0)[:2])):
  # Real painted address number in the near-end panorama, not a map tag.
  for q in (near,far):e.face(q,L*.68,L*.89,3.55,5.25,.075,'number19a')
def entry(k,e,p,near,far,col):
 u=p['u'];w=min(2.6,e.L*.82);u=min(e.L-w/2,max(w/2,u));school=k=='11B';bw=min(w,1.75 if school else 1.2)
 for q in (near,far):
  if k in ('19','19A','21'):e.face(q,u-w/2,u+w/2,.15,2.95,.072,'entryrust')
  e.face(q,u-bw/2,u+bw/2,.18,2.43,.09,'double' if school else 'door')
  e.box(q,u-w/2,u+w/2,2.65,2.84,-.015,1.37 if school else 1.11,'concrete','zinc')
  e.box(q,u-w/2,u+w/2,0,.19,-.015,1.12,'concrete')
 e.box(near,u-w/2,u+w/2,0,.095,1.10,1.36,'concrete');e.box(col,u-w/2,u+w/2,-.12,.19,-.015,1.35,'concrete')
 if k=='15' and w>2:
  for pos in (u-w*.43,u+w*.43):e.box(near,pos-.065,pos+.065,.18,2.67,.88,1.01,'steel')
def block(k):
 global M
 bpy.ops.wm.read_factory_settings(use_empty=True);material();near,far,col,porch=(Batch() for _ in range(4));d=src[k];rings=[[cc(p)for p in ring]for ring in d['rings']];roof=[cc(p)for p in d['roof']];cut=section(k)
 for rr,ring in enumerate(rings):
  for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
   pairs=[(a,b)]
   if cut is not None and (a[0]-cut)*(b[0]-cut)<0:
    t=(cut-a[0])/(b[0]-a[0]);m=(cut,a[1]+(b[1]-a[1])*t);pairs=[(a,m),(m,b)]
   for aa,bb in pairs:
    x=(aa[0]+bb[0])/2;addwall(k,Edge(aa,bb),floors(k,x),i,rr,near,far,col)
 for i in range(0,len(roof),3):
  poly=roof[i:i+3];pieces=[(poly,levels(k,sum(p[0]for p in poly)/3))]
  if cut is not None:pieces=[(clip(poly,cut,-1),levels(k,cut-.2)),(clip(poly,cut,1),levels(k,cut+.2))]
  for pp,h in pieces:
   if pp:
    for q in (near,far,col):horizontal(q,pp,h,'membrane')
    # Split the collider floor at roof section boundaries as well.
    horizontal(col,pp,-.2,'base',False)
 if cut is not None:
  # Recover continuous stepped elevation where the section cut crosses the native polygon, including any openings.
  yy=[]
  for ring in rings:
   for a,b in zip(ring,ring[1:]+ring[:1]):
    if (a[0]<cut<=b[0])or(b[0]<cut<=a[0]):
     yy.append(a[1]+(b[1]-a[1])*(cut-a[0])/(b[0]-a[0]))
  yy.sort()
  for lo,hi in zip(yy[::2],yy[1::2]):
   if hi-lo<.001:continue
   e=Edge((cut,lo),(cut,hi)) if levels(k,cut+.1)>levels(k,cut-.1) else Edge((cut,hi),(cut,lo));h1,h2=sorted([levels(k,cut+.1),levels(k,cut-.1)])
   for q in (near,far,col):e.face(q,0,e.L,h1,h2,0,prop(k)[2])
   if k=='21':
    for s in range(10,16):
     for b in range(max(1,round(e.L/3.5))):
      u=(b+.5)*e.L/max(1,round(e.L/3.5));z=.62+s*prop(k)[1]
      for q in (near,far):e.face(q,u-.78,u+.78,z+.76,z+2.42,.022,'window3')
 edges=getedges(k)
 for p in entries[k]:entry(k,edges[p['edge']],p,near,far,porch)
 for ent in extra_positions(k):
  e=edges[ent['edge']];u=ent['u']
  if k=='13':alisa(e,u,near,far,porch)
 if k=='11B':
  main=next((x for x in entries[k] if x['edge']==63),None)
  if main:schoolportal(edges[main['edge']],main['u'],near,far,porch)
 # Compact roof plant over the mapped residential access sections; no large repeated dummy plant on low school wing.
 if k!='11B':
  seen=set()
  for ent in entries[k]:
   e=edges[ent['edge']];u=ent['u'];p=e.p(u,-2.62,0)
   if any(math.dist(p[:2],s)<8 for s in seen) or e.L<4:continue
   seen.add(p[:2]);h=levels(k,p[0])
   # check complete footprint using all 4 vertices, including near concave corners
   def inside(p,R):
    x,y=p;return sum((a[1]<=y<b[1] or b[1]<=y<a[1]) and x<a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a,b in zip(R,R[1:]+R[:1]))%2
   if all(inside(e.p(u+s,o,0)[:2],rings[0]) for s in (-1.35,1.35) for o in (-4.2,-2.05)):
    for q in (near,far):e.box(q,u-1.3,u+1.3,h,h+1.22,-4.15,-2.1,'rooflight')
    e.box(near,u-1.36,u+1.36,h+1.21,h+1.32,-4.2,-2.05,'zinc');e.face(near,u-.62,u+.62,h+.26,h+.89,-2.07,'vent')
 name='SBor'+k;ob0=near.obj(name+'_LOD0');ob1=far.obj(name+'_LOD1');ob2=col.obj('COL_'+name+'_Shell',False);objs=[ob0,ob1,ob2]
 if porch.f:objs.append(porch.obj('COL_'+name+'_Entrances',False))
 ob0['cityBuildingId']=d['id'];ob0['sourceAddress']='Кемерово, улица Серебряный Бор '+lbl(k).upper().replace('A','А').replace('B','Б');ob0['nativePivot']=d['pivot'];ob0['roofReconstructed']=True
 bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=ob0
 fbx=D/'models'/f'{name}.fbx';blend=D/'models'/f'{name}.blend';bpy.ops.export_scene.fbx(filepath=str(fbx),axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 ob1.hide_set(True);ob1.hide_render=True
 for c in objs[2:]:c.hide_set(True);c.hide_render=True;c.display_type='WIRE'
 bpy.ops.object.select_all(action='DESELECT');ob0.select_set(True);bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
 def triangles(q):return sum(len(f)-2 for f in q.f)
 h=max(p[2] for p in near.v);ar=abs(area(rings[0]))-sum(abs(area(r))for r in rings[1:])
 obj=dict(key=k,id=d['id'],address=ob0['sourceAddress'],pivot=d['pivot'],tile=d['tile'],footprintArea=round(ar,2),height=round(h,3),modelPath=f'models/{name}.fbx',blendPath=f'models/{name}.blend',assetPath=f'Assets/City/Models/District1213/SilverNorth/{name}.fbx',texture='textures/SBor_Facades.png',material='SBor_Facades',near=ob0.name,far=ob1.name,colliders=[z.name for z in objs[2:]],triangles=[triangles(q) for q in (near,far,col,porch)],entrances=entries[k],additional=extra_positions(k),rotation=[0,0,0],scale=[1,1,1],blenderLocalOrigin='native centroid X,-Z; rootY=0',fbxSHA256=hashlib.sha256(fbx.read_bytes()).hexdigest())
 print('SB_DONE',k,obj['triangles'],h,flush=True);return obj
exec((D/'sources/specials.py').read_text())
keys=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(src)
old={d['key']:d for d in json.load(open(D/'manifest.json'))} if (D/'manifest.json').exists() else {}
out=[]
for k in src:
 out.append(block(k) if k in keys or k not in old else old[k]);(D/'manifest.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
