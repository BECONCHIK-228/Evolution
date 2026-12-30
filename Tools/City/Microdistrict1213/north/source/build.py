"""North estate geometric facade kit. Blender 4+/5, one render material for all LODs.
Rebuild: blender -b -P source/build.py. World x,z mirrored by the standard house importer.
Residential floor module, per-wing geometry, entrance fractions and colours stay editable here.
"""
import bpy,json,math,sys,random,hashlib,time
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1]; DATA=json.load(open(D/'source/footprints.json'));DOORS=json.load(open(D/'source/doors.json'));IDX=json.load(open(D/'source/atlas-index.json'))
ATLAS='NorthPanels'; AP='Assets/City/Buildings/QuarterNorth'; TFILE=D/'assets/Textures/NorthPanels.png'
STYLE={'80':(.95,'cream','rust'),'82':(.44,'sand','rust'),'82A':(.38,'sand','clay'),'82B':(.52,'cream','red'),'84':(.46,'buff','rust'),'84A':(.46,'cream','clay'),'86':(.95,'pale','rust'),'86A':(0,'cream','olive')}
def uv(key):
 i=IDX[key]; c=i%8; r=i//8;u=(c+.018)/8;v=1-(r+.982)/8;t=(c+.982)/8;w=1-(r+.018)/8
 return [(u,v),(t,v),(t,w),(u,w)]
class Mesh:
 def __init__(self):self.v=[];self.f=[];self.u=[];self.key=[];self.index={}
 def face(self,points,key='cream',normal=None):
  points=list(map(tuple,points));a,b,c=[Vector(x) for x in points[:3]];nor=(b-a).cross(c-a)
  if nor.length<.0000001:return
  coords=uv(key)[:len(points)]
  if normal is not None and nor.dot(Vector(normal))<0:points.reverse();coords.reverse()
  ids=[]
  for point in points:
   p=tuple(round(q,6)for q in point)
   if p not in self.index:self.index[p]=len(self.v);self.v.append(p)
   ids.append(self.index[p])
  if len(set(ids))!=len(ids):return
  self.f.append(tuple(ids));self.u.append(coords);self.key.append(key)
 def obj(self,name,mat):
  m=bpy.data.meshes.new(name);m.from_pydata(self.v,[],self.f);m.update(); m.materials.append(mat)
  l=m.uv_layers.new(name='Atlas');ar=[a for f in self.u for pair in f for a in pair];l.uv.foreach_set('vector',ar) if hasattr(l,'uv') else l.data.foreach_set('uv',ar)
  obj=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(obj);return obj
class Wall:
 def __init__(self,m,a,b):
  self.m=m;self.a=Vector(a);self.b=Vector(b);self.t=(self.b-self.a).normalized();self.n=Vector((-self.t.y,self.t.x));self.L=(self.b-self.a).length
 def P(self,s,d,z):p=self.a+self.t*s+self.n*d;return (p.x,p.y,z)
 def quad(self,s,t,a,b,d,key):
  if t-s<.001 or b-a<.001:return
  self.m.face([self.P(s,d,a),self.P(t,d,a),self.P(t,d,b),self.P(s,d,b)],key,normal=(*self.n,0))
 def box(self,s,t,d,e,a,b,key,front=None):
  if t-s<.001 or b-a<.001 or e-d<.001:return
  p=[self.P(v,w,h)for h in (a,b)for w in (d,e)for v in(s,t)]
  for f,k,n in [((0,1,3,2),key,(0,0,-1)),((4,5,7,6),key,(0,0,1)),((0,1,5,4),key,(-self.n.x,-self.n.y,0)),((2,3,7,6),front or key,(*self.n,0)),((0,2,6,4),key,(-self.t.x,-self.t.y,0)),((1,3,7,5),key,(*self.t,0))]:self.m.face([p[i]for i in f],k,n)
 def reveal(self,s,t,a,b,d,e,key='concrete'):
  for u,n in ((s,self.t),(t,-self.t)): self.m.face([self.P(u,d,a),self.P(u,e,a),self.P(u,e,b),self.P(u,d,b)],key,(*n,0))
  for z,n in ((a,(0,0,1)),(b,(0,0,-1))):self.m.face([self.P(s,d,z),self.P(t,d,z),self.P(t,e,z),self.P(s,e,z)],key,n)
 def pane(self,s,t,a,b,d,panes,var):self.quad(s,t,a,b,d,'w%d_%d'%(max(1,min(6,panes)),var%4))
 def cutwindow(self,l,r,h,top,s,t,a,b,key,near,var,panes):
  # Partition wall around actual recessed aperture (no double faces behind glass).
  for v in [(l,s,h,top),(t,r,h,top),(s,t,h,a),(s,t,b,top)]:self.quad(*v,0,key)
  depth=-.13 if near else -.01
  if near:
   self.reveal(s,t,a,b,depth,0,key);self.box(s-.035,t+.035,-.14,.074,a-.045,a+.008,'cap')
  self.pane(s,t,a,b,depth,panes,var)
def split_modules(L,spots,design):
 # Reserve staircase bay centred at each documented entrance rather than approximate it with a uniform grid.
 gaps=[];s=0
 for p,i in sorted(spots)+[(L+1.25,None)]:
  l=max(s,min(L,p-1.25));r=min(L,p+1.25);n=max(1,round((l-s)/3.3))
  if l-s>.6:gaps.extend([(s+(l-s)*k/n,s+(l-s)*(k+1)/n,False,k,n)for k in range(n)])
  if i is not None and r-l>.3:gaps.append((l,r,True,i,n))
  s=r
 return gaps
def painted(name,fl,col,side,bal,stair):
 x=STYLE[name]
 if name=='86A':return 'pale'
 if name=='82B':return ('red' if fl in (1,2,4,5,7) else 'buff' if fl in (0,3,6,8) else 'pale')
 if name in ('80','86'):
  return x[2] if fl<2 or ((col//3+side)%3==1 and fl<8) else ('buff' if fl in (4,8) and col%4==1 else x[1])
 if name=='82A':return 'clay' if (stair or ((col//3+side)%3==2 and fl<9) or fl<2) else 'sand'
 if name=='84':return 'rust' if stair or (fl<=1 and col%8 not in (6,7)) or (fl in (3,4,7) and col%7<3) else 'buff'
 if name=='84A':return 'rust' if (fl in (0,1,2) and col%7<4) or (fl>6 and col%8<3) else 'pale' if fl>7 else 'buff'
 return 'rust' if col%7 in (2,3) and fl<5 else 'buff' if fl not in (8,9) else 'cream'
def entrance(w,c,s,hood,near,col,wide):
 half=min(1.47,wide*.48);pc=min(2.07,max(1.47,wide*.63));h=.42
 # Shallow gallery landing, public-facing porch and low bed/planter as seen in courtyard photos.
 w.box(c-half,c+half,-.05,1.08,-.06,h,'concrete')
 if col:col.box(c-half,c+half,-.05,1.08,-.06,h,'concrete')
 for k in range(1,4):
  d=1.08+(k-1)*.29; ht=h*(1-k/4);w.box(c-half,c+half,d,d+.29,-.06,ht,'concrete')
  if col: col.box(c-half,c+half,d,d+.29,-.06,ht,'concrete')
 w.quad(c-.64,c+.64,h,h+2.10,.038,'door'+str(s%3));w.box(c-pc,c+pc,-.035,hood,2.77,3.04,'entry')
 if near:
  w.box(c-pc-.03,c+pc+.03,.02,hood+.045,3.04,3.087,'cap')
  w.box(c-pc,c-pc+.12,.02,hood*.85,.01,2.77,'entry');w.box(c+pc-.12,c+pc,.02,hood*.85,.01,2.77,'entry')
  for ds in (.22,.79):w.box(c-half+.04,c-half+.075,ds,ds+.035,h,h+.77,'rail')
  w.box(c-half+.035,c-half+.082,.19,.85,h+.75,h+.794,'rail')
  w.box(c+.77,c+.91,.018,.052,1.17,1.38,'socle')
class Build:
 def __init__(self,q):
  self.q=q; self.name=q['name'];self.P=[(a,-b) for a,b in q['rings'][0]];self.H=10.6 if self.name=='86A' else 29.5;self.floor=3 if self.name=='86A' else 10
 def draw(self,near):
  q=self.q;name=self.name;P=self.P;H=self.H;fls=self.floor; m=Mesh();col=Mesh() if near else None;doors=DOORS[name]
  for i,(a,b)in enumerate(zip(P,P[1:]+P[:1])):
   w=Wall(m,a,b);c=Wall(col,a,b) if near else None;L=w.L;islong=L>19;zs=.53 if name!='86A' else .42;floor=(H-zs)/fls; main=STYLE[name][1];base='socle' if name in ('80','86') else 'plinth'
   w.quad(0,L,-.06,zs,0,base)
   pts=[(x['t']*L,x['index']) for x in doors if x['edge']==i]
   starts=split_modules(L,pts,name) if islong else []
   for f in range(fls):
    h=zs+floor*f;top=h+floor
    if not islong:
     k=painted(name,f,1,i,False,False); w.quad(0,L,h,top,0,k)
     if name=='82A' and f<=1:w.quad(0,L,h,top,.009,'dusty')
     if name in ('82A','80','86','82','84A') and f>1:
      w.quad(L*.30,L*.66,h,top,.012,'clay' if name in ('82A','82') else ('buff' if f>4 else 'rust'))
     if name=='82A' and f==1 and i==3:w.quad(L*.48,L*.58,h+.45,h+1.35,.03,'82A_label')
     if name=='82B' and i==2 and f not in (0,9):w.pane(.31*L-.52,.31*L+.52,h+.96,h+2.1,.033,1,f*3)
     if near:w.quad(0,L,h+.005,h+.021,.01,'grey')
     continue
    for j,(l,r,st,idx,n)in enumerate(starts):
     width=r-l;cnt=idx;familiar=(name in ('80','86') and not pts)
     if name=='86A':bal=False;st=False
     elif familiar:bal=idx%7!=5 or f<4
     elif name in ('84','84A'):bal=not st and width>2.65 and (idx%7 not in (2,5) or f in (0,1,2))
     elif name=='82':bal=not st and width>2.65 and idx%5 not in (2,3)
     elif name=='82B':bal=not st and width>2.65 and idx%4 in (0,1,3)
     else:bal=not st and (idx%3==0 and width>2.65 and f>0)
     key=painted(name,f,j,i,bal,st)
     if st and f==0:
      w.quad(l,r,h,top,0,key);continue
     if bal:
      # projecting loggia, patterned upstands full-width glass and independent corner glazing
      s=l+.085;t=r-.085;d=.48 if familiar else (.62 if name=='82B' else .52);pz=h+(.56 if familiar else .69);gz=top-.27
      w.quad(l,r,h,top,0,key)
      if near:
       w.box(s,t,.01,d+.055,h+.01,h+.12,'concrete');w.box(s+.02,t-.02,.02,d,pz-.61 if pz-h>.65 else h+.12,pz,key)
       w.reveal(s,t,pz,gz,.005,d,key);w.box(s-.015,t+.015,.015,d+.025,gz,gz+.12,key)
       # side glazing on outer projecting cheek surfaces
       for ss,no in ((s,-w.t),(t,w.t)):
        w.m.face([w.P(ss,.06,pz+.05),w.P(ss,d-.01,pz+.05),w.P(ss,d-.01,gz-.09),w.P(ss,.06,gz-.09)],'w1_1',(*no,0))
      else:w.quad(s,t,h+.07,pz,d*.7,key)
      w.pane(s,t,pz,gz,d if near else d*.7, min(6,max(3,round(width/.78))),j*19+f*7+i)
     else:
      wid=min(width*.80,1.08 if st else min(width*.73,2.1 if idx%3==0 else 1.65));center=(l+r)/2
      h0,h1=((h+.78,h+1.51) if st else (h+floor*.30,h+floor*.80))
      if name=='86A':
       wid=min(width*.70,2.22);h0=h+.84;h1=top-.56
       band=['schoolGreen','schoolGreen','schoolYellow','schoolOrange','schoolGreen','schoolBlue'][(j//3+i)%6]
       # The primary frontage has intermittent woven colour frames, not a fully painted wall plane.
       if f==0 and j%5 in (1,2):band='schoolIndigo'
       w.quad(l,l+.34,h,top,.035,band)
       w.quad(l,r,h,h+.24,.039,band)
       if (j//3+i)%2==0 and f<2:w.quad(l,r,h+.25,h+.72,.035,band)
       if near:
        for zz in (h+1.07,h+2.17):w.quad(l,center-wid/2,zz,zz+.012,.05,'grey');w.quad(center+wid/2,r,zz,zz+.012,.05,'grey')
      w.cutwindow(l,r,h,top,center-wid/2,center+wid/2,h0,h1,key,near,(j+2)*(f+3)+i,2 if wid<2 else 3)
     if near and width>1 and not familiar: w.quad(l+.004,l+.018,h+.018,top-.026,.006,'grey')
    if near:w.quad(0,L,h+.002,h+.018,.007,'grey')
    if near and islong and name!='86A' and f in (2,5,7) and i%2==0 and L>25:
     for ss in ([L*.23] if f!=5 else [L*.56,L*.81]):
      w.box(ss-.26,ss+.26,.045,.30,h+.31,h+.67,'cap',front='plinth')
   if near:c.quad(0,L,-.06,H,0,'concrete')
   for k,(s,idx) in enumerate(pts):
    safe=max(1.95,min(L-1.95,s));entrance(w,safe,idx,(1.60 if name in ('84','84A','82A') else 1.35),near,c,3.05)
    if near and name in ('84','84A') and safe+2.65<L:
     w.box(safe+1.57,safe+2.47,.10,1.18,.02,.36,'brick');w.quad(safe+1.65,safe+2.40,.11,.29,1.185,'brick');w.m.face([w.P(ss,dd,.37) for ss,dd in ((safe+1.65,.18),(safe+2.4,.18),(safe+2.4,1.06),(safe+1.65,1.06))],'soil',(0,0,1))
   w.box(0,L,-.14,.035,H-.05,H+.27,'pale');
   if near:w.box(0,L,-.19,.075,H+.27,H+.32,'cap')
   # Satellite shows repeated sizeable stair/elevator roof heads and small adjacent flues.
   if pts and (name not in ('84','84A') or i==min(t['edge']for t in doors)):
    for s,idx in pts:
     s=max(2.6,min(L-2.6,s));w.box(s-2.35,s+2.35,-8.7,-5.4,H,H+1.35,'sand');w.box(s-2.44,s+2.44,-8.8,-5.3,H+1.35,H+1.49,'cap')
     if near:w.box(s+1.30,s+2.30,-3.6,-2.67,H,H+.78,'concrete');w.box(s+1.24,s+2.36,-3.68,-2.60,H+.78,H+.88,'cap')
   if name=='86A':
    if i==3:
     for s in (L*.30,L*.62):
      w.box(s-1.50,s+1.50,-.02,1.25,2.94,3.25,'schoolBlue' if s>L*.5 else 'schoolOrange')
      w.box(s-1.30,s+1.30,.01,.16,.03,2.93,'schoolIndigo');w.quad(s-.85,s+.85,.08,2.52,.17,'door1')
     s=L*.54;w.box(s-2.85,s+2.85,-5.7,-2.8,H,H+1.42,'schoolYellow');w.box(s-2.91,s+2.91,-5.74,-2.75,H+1.42,H+1.50,'cap')
    if i==0:
     s=L*.46;w.box(s-2.26,s+2.26,-.04,.82,2.86,3.22,'schoolBlue');w.quad(s-.75,s+.75,.03,2.45,.055,'door1')
  for i in range(0,len(q['roof']),3):
   pts=[(x,-z,H) for x,z in q['roof'][i:i+3]];m.face(pts,'roof',(0,0,1))
   if near:col.face(pts,'concrete',(0,0,1));col.face([(x,y,-.06)for x,y,z in pts],'concrete',(0,0,-1))
  return m,col
def run(q):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0;bpy.context.scene.unit_settings.system='METRIC';model=Build(q);name='North_Shakhterov'+q['name']; mat=bpy.data.materials.new(ATLAS);mat.diffuse_color=(.7,.64,.52,1);mat.use_nodes=True;nt=mat.node_tree;pi=nt.nodes.get('Principled BSDF');pi.inputs['Roughness'].default_value=.79;tx=nt.nodes.new('ShaderNodeTexImage');img=bpy.data.images.load(str(TFILE));tx.image=img;nt.links.new(tx.outputs['Color'],pi.inputs['Base Color'])
 a,c=model.draw(True);b,_=model.draw(False);objects=[a.obj('LOD0',mat),b.obj('LOD1',mat),c.obj('COL_Body',mat)]; objects[2].display_type='WIRE';objects[2].hide_render=True;objects[1].hide_render=True
 for o in objects:o['osmKmcId']=q['id'];o['address']='проспект Шахтёров '+q['name'].replace('A','А').replace('B','Б');o.select_set(True)
 bpy.context.view_layer.objects.active=objects[0]
 # pack original exterior atlas into editable blend, turn off both hidden duplicate visual / collider there.
 img.pack();objects[1].hide_set(True);objects[2].hide_set(True)
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'blend'/(name+'.blend')),compress=True)
 for o in objects:o.hide_set(False);o.hide_render=False;o.select_set(True)
 bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 vals=[float(v.co.z) for v in objects[0].data.vertices];bounds=[min(vals),max(vals)]
 tr=[sum(len(f)-2 for f in x.f)for x in(a,b,c)]
 assert tr[2]<900 and tr[0]>tr[1] and len(set(a.key))>12 and bounds[0]>-.08
 rec=dict(id=q['id'],address=objects[0]['address'],name=name,pivot={'x':q['x'],'z':q['z']},modelHeight=0,expectedHeight=round(bounds[1]-bounds[0],3),blenderModel=True,modelScale=[1,1],offset=[0,0,0],rotationY=0,kind='public building' if q['name']=='86A' else 'residential',fbx=AP+'/'+name+'.fbx',prefab=AP+'/'+name+'.prefab',blend='blend/'+name+'.blend',renderNodes=['LOD0','LOD1'],colliders=['COL_Body'],materials={ATLAS:AP+'/Textures/NorthPanels.png'},triangles=tr,footprintXZ=q['rings'][0],entranceFacades=[dict(edge=d['edge'],fraction=d['t'],entrance=d['index'])for d in DOORS[q['name']]])
 return rec
if __name__=='__main__':
 report=[];tmp=D/'manifest.json'
 for q in sorted(DATA,key=lambda x:(x['name']=='86A',x['name'])):
  rec=run(q);report.append(rec);tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2));print('MODEL_OK',q['name'],rec['triangles'],flush=True)
