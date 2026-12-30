"""Public-facing original architecture for the Aurora campus (KMC X/Z), Blender 4.5+.
Run from package directory: blender -b -P sources/build.py. No map imagery used as textures.
"""
import bpy,sys,math,json,hashlib
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parents[1];S=R/'sources';O=R/'fbx';sys.path.insert(0,str(S))
import geometry as g
g.tiles=json.loads((S/'tiles.json').read_text());raw=json.loads((S/'footprints.json').read_text())
cfg={'18':('Avrory18',1,4.35,'stone','rgray'),'16':('Magnésiya113D',1,3.8,'brick','rgray'),'113':('Hospital113',4,15.10,'panel','rwine'),'auxU':('Clinic113Z',1,4.2,'offwhite','rblue'),'12':('Avrory12k4',2,7.66,'stone','rwine'),'k2':('Clinic113k2',2,7.82,'clay','rgray'),'auxS':('Hospital113Annex',2,7.88,'panel','rwine')}
points={'16':[(1150.22,2526.06)],'113':[(1088.88,2653.50),(1156.47,2618.22),(1176.35,2652.93)],'18':[(1034.91,2556.21)],'k2':[(1192.26,2520.94),(1200.78,2535.73)],'12':[(1166.13,2478.84)]}
addresses={'113':'проспект Шахтёров, 113','18':'улица Авроры, 18','16':'проспект Шахтёров, 113Д','auxU':'проспект Шахтёров, 113З (атлас)','12':'улица Авроры, 12к4','k2':'проспект Шахтёров, 113к2','auxS':'Корпус комплекса у проспекта Шахтёров, 113 (номер не подтверждён)'}
def cw(poly):
 return poly if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))<0 else list(reversed(poly))
def roof(m,p,h,k,pitch,ra,coll):
 if pitch and len(p)==4:
  a,b,c,d=map(Vector,p)
  if (b-a).length<(c-b).length:a,b,c,d=b,c,d,a
  n=(b-a).normalized();h1=h+ra;t=min((d-a).length*.33,(b-a).length*.2);v=(a+d)*.5+n*t;u=(b+c)*.5-n*t
  def xyz(p,z):return (p.x,p.y,z)
  for face in [[xyz(a,h),xyz(b,h),xyz(u,h1),xyz(v,h1)],[xyz(b,h),xyz(c,h),xyz(u,h1)],[xyz(c,h),xyz(d,h),xyz(v,h1),xyz(u,h1)],[xyz(d,h),xyz(a,h),xyz(v,h1)]]:
   m.face(face,k,(0,0,1))
 else:g.splitroof(m,p,h,k)
def pitched(m,p,H,k,rise):
 # A continuous pitched cap over the longitudinal wing, with subordinate flat returns.
 # Intersect the actual native roof triangles with 4 ridge/eave half-planes, not an overlapping roof box.
 sides=[g.Edge(m,a,b,i)for i,(a,b) in enumerate(zip(p,p[1:]+p[:1]))];e=max(sides,key=lambda e:e.L);half=(6.1 if k=='rgray'else 6.50);c=e.a-e.n*half
 def u(q):return (q-c).dot(e.n)
 def zz(q):return H+rise*max(0.,1.-abs(u(q))/half)
 def clipped(poly,bound,halfside):
  out=[]
  for a,b in zip(poly,poly[1:]+poly[:1]):
   x,y=halfside*(u(a)-bound),halfside*(u(b)-bound);ina,inb=x>=0,y>=0
   if ina:out.append(a)
   if ina!=inb:out.append(a+(b-a)*((bound-u(a))/(u(b)-u(a))))
  cleaned=[]
  for a in out:
   if not cleaned or (cleaned[-1]-a).length>.0001:cleaned.append(a)
  if len(cleaned)>1 and (cleaned[0]-cleaned[-1]).length<.0001:cleaned.pop()
  return cleaned
 vs=[Vector((x,y,H))for x,y in p]
 for tri in g.tessellate_polygon([vs]):
  src=[vs[j].xy for j in tri]
  for low,high in [(-1e4,-half),(-half,0),(0,half),(half,1e4)]:
   cf=clipped(clipped(src,low,1),high,-1)
   if len(cf)<3:continue
   for ia in range(1,len(cf)-1):
    m.face([(*q,zz(q))for q in (cf[0],cf[ia],cf[ia+1])],k,(0,0,1))
 # Gable end infill below cap on step returns.
 for edge in sides:
  pieces=[0.,edge.L];den=edge.t.dot(e.n)
  if abs(den)>.0001:
   for cut in [-half,0.,half]:
    off=(cut-u(edge.a))/den
    if .0001<off<edge.L-.0001:pieces.append(off)
  pieces.sort()
  for a,b in zip(pieces,pieces[1:]):
   h1=zz(edge.a+edge.t*a);h2=zz(edge.a+edge.t*b)
   if h1-H<.0001 and h2-H<.0001:continue
   corners=[edge.p(a,0,H),edge.p(b,0,H),edge.p(b,0,h2),edge.p(a,0,h1)]
   for tri in ((0,1,2),(0,2,3)):m.face([corners[n]for n in tri],k,(*edge.n,0))
def sign(e,s,w,low,hi,d,k):e.face(s-w/2,s+w/2,low,hi,d,k)
def entry(e,s,key,lvl,sg=None,style=0):
 coll=lvl==2;near=lvl==0; w=3.0 if key in ['113','k2']else 2.45
 if e.L<3.6:return
 s=min(e.L-w*.55,max(w*.55,s));r=.46 if key!='18' else .18;D=1.60
 e.M.group='Porch and accessible landing'
 if not coll and not near:
  e.box(s-w*.65,s+w*.65,-.01,D*.72,2.77,3.0,'trim');sign(e,s,w*.75,r,2.65,.18,'entry')
  if sg:sign(e,s,w*1.12,2.87,3.42,D*.74,sg)
  return
 for j in range(3):e.box(s-w*.5,s+w*.5,D-.02 if j<2 else -.005,D+.31*(2-j),-.04,r*(j+1)/3,'concrete')
 if key in ('113','16','k2') and near:
  # Public entry in the gallery: access ramp parallel to large clinic, centred for small MRI centre.
  if key=='16':
   m=e.M;p=[e.p(s-.48,D,r+.01),e.p(s+.48,D,r+.01),e.p(s+.48,D+3.1,.035),e.p(s-.48,D+3.1,.035)];m.face(p,'plinth',(0,0,1))
  else:
   signDir=1 if (e.L-s)>s else -1
   end=s+signDir*(w*.55);beg=end+signDir*5.2
   if min(beg,end)>.02 and max(beg,end)<e.L-.02:
    l,h=sorted([beg,end]);zl,zh=(.025,r)if beg<end else(r,.025)
    e.ramp(l,h,.34,D-.12,zl,zh,'concrete')
    for depth in (.34,D-.13):
     e.rod(l,depth,zl+.82,h,depth,zh+.82);e.rod(l,depth,zl,l,depth,zl+.82);e.rod(h,depth,zh,h,depth,zh+.82)
 if coll:
  if key=='16':
   e.M.face([e.p(s-.48,D,r+.01),e.p(s+.48,D,r+.01),e.p(s+.48,D+3.1,.035),e.p(s-.48,D+3.1,.035)],'concrete',(0,0,1))
  elif key in ('113','k2'):
   signDir=1 if e.L-s>s else -1;end=s+signDir*w*.55;beg=end+signDir*5.2;l,h=sorted([beg,end]);zl,zh=(.025,r)if beg<end else(r,.025)
   if l>.02 and h<e.L-.02:e.ramp(l,h,.34,D-.12,zl,zh,'concrete')
  return
 e.M.group='Entrance and lettering'
 e.box(s-w*.56,s+w*.56,-.012,.23,r,2.89,'trim');sign(e,s,w*.75,r+.04,2.63,.24,'entry');can='orange'if key=='18'else 'silver'if key=='16'else 'trim'
 dep=D*1.02 if key=='113'else D*.76
 e.box(s-w*.67,s+w*.67,-.05,dep,2.75,2.96,can)
 if key in ('113','16'):
  # The two light posts carry the shallow shelter.
  for u in (-1,1):e.box(s+u*w*.50-.035,s+u*w*.50+.035,dep-.15,dep-.08,r,2.78,'silver')
 if sg:
  e.box(s-w*.65,s+w*.65,dep-.04,dep+.015,2.72,3.34,'trim');sign(e,s,w*1.18,2.76,3.29,dep+.025,sg)
 if key=='16':e.face(max(.01,s-2.65),s-1.42,.60,2.63,.065,'white')
def structure(key,lvl):
 r=raw[key];M=g.Mesh();n,st,H,wall,roofk=cfg[key];near=lvl==0;coll=lvl==2
 poly=[(a,-b)for a,b in r['rings'][0]]; # keep KMC ordering for exact seam
 sections=([(cw([poly[i]for i in [0,1,2,13,14,15]]),2,7.64),(cw(poly[2:14]),4,H)] if key=='113'else[(cw(poly),st,H)])
 # Resolve real public address points to external ring, not inner seam.
 def pkey(a,b):return tuple(sorted([tuple(a),tuple(b)]))
 ext={pkey(a,b) for a,b in zip(poly,poly[1:]+poly[:1])};edges=[];bind={}
 for j,(p,_,_)in enumerate(sections):
  for i,(a,b)in enumerate(zip(p,p[1:]+p[:1])):
   if pkey(a,b) in ext:edges.append((j,i,g.Edge(M,a,b,i)))
 for ux,uz in points.get(key,[]):
  pt=Vector((ux-r['x'],-(uz-r['z'])));pick=[]
  for j,i,e in edges:
   s=max(0,min(e.L,(pt-e.a).dot(e.t)));pick.append(((e.a+e.t*s-pt).length,j,i,s))
  _,j,i,s=min(pick);bind.setdefault((j,i),[]).append(s)
 # Neutral representative entrances on unconfirmed service exteriors, no commercial names.
 if not bind:
  e=max(edges,key=lambda ji:ji[2].L);bind[(e[0],e[1])]=[e[2].L*.39]
 for j,(p,N,h)in enumerate(sections):
  for i,(a,b)in enumerate(zip(p,p[1:]+p[:1])):
   e=g.Edge(M,a,b,i);L=e.L;doors=bind.get((j,i),[]);seam=pkey(a,b)not in ext
   if seam:
    if key=='113'and N==4:e.face(0,L,7.64,h,0,wall)
    continue
   if coll:
    e.face(0,L,-.055,h,0,'concrete')
    for ss in doors:entry(e,ss,key,lvl)
    continue
   M.group='Wall panels and plinth'
   # Keep finished panel widths in world units instead of stretching one tile across a 70m wall.
   cells=max(1,math.ceil(L/(3.5 if near else 8)));basecol='panel' if key=='113' else wall
   if near:
    for c in range(cells):e.face(L*c/cells,L*(c+1)/cells,0,h,0,basecol)
   else:e.face(0,L,0,h,0,basecol)
   baseHi=3.30 if key in ['113','auxS'] else .50 if key in ['12','k2','16']else .35
   e.face(0,L,.01,baseHi,.014,'cocoa'if key in ('113','auxS')else 'plinth')
   if key=='18':e.face(0,L,h-1.06,h,.020,'dark')
   if key=='16'and doors:e.face(0,L,.32,2.95,.021,'offwhite');e.face(0,L,.13,.66,.025,'cocoa')
   if near:
    e.box(0,L,-.10,.09,h-.12,h+.06,'silver' if key!='12'else 'rwine')
    if key=='113':e.face(0,L,3.28,3.48,.028,'trim')
   elif key=='113':e.face(0,L,3.28,3.46,.025,'trim')
   M.group='Glazing'
   if L>3.0:
    span={'113':3.70,'16':5.2,'18':5.3,'auxU':4.7,'12':3.5,'k2':3.55,'auxS':3.9}[key];k=max(1,round(L/span));step=L/k
    for b in range(k):
     s=(b+.5)*step
     for fl in range(N):
      if fl==0 and any(abs(s-q)<2.35 for q in doors):continue
      if key in ('auxU','16')and not doors and i%3==0:
       if s+1.6<L and s>1.6:e.face(s-1.58,s+1.58,.075,2.60,.045,'gate')
       continue
      if key=='18'and not doors and i%2==1:continue
      if key=='16'and not doors and b%2==0:continue
      if key=='16'and doors:
       # Reference front is a large pale diagnostic panel + brick/service bays, not a row of shop windows.
       for q in doors:
        if b==0 and L-q>7.8:e.face(q+2.35,min(L-.20,q+7.61),.65,2.52,.053,'mripanel')
       continue
      z=fl*((h-.36)/N)+(.86 if key!='18'else 1.07);wh=1.60 if N>1 else 1.25;ww=min(step*.69,2.06 if key!='113'else 2.36)
      e.panel(s,ww,z,wh,.088,'w'+str((b*3+i*5+fl*7)%8),near)
   if near and L>12:
    M.group='Drips and joints'
    for s in [.29,L-.29]:e.pipe(s,.48,h-.10)
   for idx,ss in enumerate(doors):entry(e,ss,key,lvl,{'113':'hospital'if N==2 else 'kk','16':'mag','k2':'hospital','18':'number'}.get(key))
  M.group='Roof and coping'
  if key=='16' or key=='113' and N==4:
   pitched(M,p,h,roofk,1.00 if key=='16' else .96)
   if near and key=='113':
    longest=max((g.Edge(M,a,b,i)for i,(a,b)in enumerate(zip(p,p[1:]+p[:1]))),key=lambda E:E.L)
    for t in (0.18,.38,.79):
     xx=t*longest.L;longest.box(xx-.42,xx+.42,-2.74,-2.03,h+.17,h+.91,'stone')
     longest.box(xx-.52,xx+.52,-2.82,-1.96,h+.90,h+.99,'silver')
  else:roof(M,p,h,roofk,len(p)==4,1.05 if key in ('12','k2','auxS')else .55,coll)
  if not coll and near and key=='113'and j==0:
   for ei,(aa,bb)in enumerate(zip(p,p[1:]+p[:1])):
    if pkey(aa,bb)not in ext:continue
    e=g.Edge(M,aa,bb,ei);k=max(1,math.floor(e.L/3));e.rod(.08,-.13,h+.43,e.L-.08,-.13,h+.43)
    for n in range(k+1):
     xx=.08+(e.L-.16)*n/k;e.rod(xx,-.13,h,xx,-.13,h+.44,.019)
 g.splitroof(M,cw(poly),-.055,'concrete');return M
def run(key):
 bpy.ops.wm.read_factory_settings(use_empty=True);mat=bpy.data.materials.new('AuroraHospital_Facades');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.77;tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(O/'AuroraHospital_Facades.png'));nt.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
 objs=[];stats={};r=raw[key];name='AH_'+cfg[key][0].replace('é','e')
 for l,typ in enumerate(['LOD0','LOD1','COL_Shell']):
  m=structure(key,l);obj=m.create(typ,mat);objs.append(obj);obj.data.calc_loop_triangles();stats[typ]=len(obj.data.loop_triangles)
 assert 0<stats['COL_Shell']<stats['LOD1']<stats['LOD0'],str(stats)
 for obj in objs:obj.select_set(True)
 bpy.context.view_layer.objects.active=objs[0];fbx=O/(name+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,add_leaf_bones=False,mesh_smooth_type='FACE',embed_textures=False,path_mode='STRIP')
 for obj in objs[1:]:obj.hide_render=True;obj.hide_set(True)
 bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0;blend=R/'blends'/(name+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
 return dict(id=r['id'],address=addresses[key],sourceAtlasAddress=r['address'],cell=r['cell'],px=r['x'],pz=r['z'],pivotY=r['y'],height=round(cfg[key][2]+(1.05 if key in ['12','k2','auxS']else .99 if key=='113'else 1.00 if key=='16'else .06),2),rotationY=0,fbx='fbx/'+fbx.name,blend='blends/'+blend.name,atlas='fbx/AuroraHospital_Facades.png',material='AuroraHospital_Facades',stats=stats,sha256=hashlib.sha256(fbx.read_bytes()).hexdigest())
out=[run(k)for k in cfg];(R/'manifest.json').write_text(json.dumps({'models':out},indent=2,ensure_ascii=False))
for e in out:print('HOSPITAL_MODEL_OK',e['id'],e['fbx'],e['stats'])
