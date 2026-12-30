"""Generate Авроры 10, 10А, 14 against their unique dataset rings (metres)."""
from pathlib import Path
import bpy,math,json,sys
from mathutils import Vector
D=Path(__file__).resolve().parents[1]
DATA=json.loads((D/'source/footprints.json').read_text()); DOORS=json.loads((D/'source/doors.json').read_text());IDX=json.loads((D/'source/atlas-index.json').read_text())
ATLAS='AuroraNorthFacade';AP='Assets/City/Buildings/AuroraEastNorth';TFILE=D/'assets/Textures/AuroraNorthFacade.png'
exec(compile((D/'source/primitives.py').read_text(), 'primitives.py','exec'))
def ramp(w,s,d,base):
 # A simple sloped plate in each near residential approach; closed sides & top, shared collider.
 p=[w.P(a,b,c) for a,b,c in [(s,1.05,base),(s+.91,1.05,base),(s+.91,d,.025),(s,d,.025)] ]
 w.m.face(p,'concrete',(0,0,1))
 for f in ((0,3),(1,2),(0,1)):
  a,b=p[f[0]],p[f[1]];w.m.face([a,b,(b[0],b[1],-.045),(a[0],a[1],-.045)],'concrete')
def arch(w,c,h,wide,depth):
 # Solid circular-segment orange-brick crown on №14's public portals.
 steps=10;rise=.91
 def p(x,d):return w.P(c+wide*x,d,h+math.sqrt(max(0.,1-x*x))*rise)
 for i in range(steps):
  a=-1+2*i/steps;b=-1+2*(i+1)/steps
  am=p(a,depth);bm=p(b,depth);b0=w.P(c+wide*b,depth,h-.07);a0=w.P(c+wide*a,depth,h-.07)
  w.m.face([a0,b0,bm,am],'amber',(*w.n,0));w.m.face([p(a,.08),p(b,.08),bm,am],'cap',(0,0,1))
def roof(q,m,col,H):
 for j in range(0,len(q['roof']),3):
  a=[(x,-z,H) for x,z in q['roof'][j:j+3]];m.face(a,'roof',(0,0,1))
  if col:col.face(a,'concrete',(0,0,1));col.face([(x,y,-.06)for x,y,z in a],'concrete',(0,0,-1))
def projectbal(w,l,r,h,top,key,variant,near,bullet):
 s=l+.048;t=r-.048;d=.48 if bullet else .3; bot=h+.09;rail=h+.84;cap=top-.09
 # Missing house shells are preserved behind the glazing for oblique views; lip+2 side faces model bow.
 w.quad(l,r,h,top,0,key);frac=.12;L=t-s
 edge=[(s,.045),(s+frac*L,d),(t-frac*L,d),(t,.045)] if bullet else [(s,.045),(s+.045,d),(t-.045,d),(t,.045)]
 if near:
  for (a,e),(b,f) in zip(edge,edge[1:]):
   if b<=a:continue
   def panel(z,z1,mat):
    w.m.face([w.P(a,e,z),w.P(b,f,z),w.P(b,f,z1),w.P(a,e,z1)],mat,(*w.n,0))
   front=(b-a)>L*.5
   panel(bot,rail,'pale' if key!='clay' else ('clay' if variant%3==0 else 'pale'));panel(rail,cap,'w%d_%d'%((max(2,min(6,round((t-s)/.76))) if front else 1),variant%4));panel(cap,top,'cap')
  w.m.face([w.P(s,0,top),w.P(t,0,top),w.P(t-frac*L,d,top),w.P(s+frac*L,d,top)],'cap',(0,0,1))
 else:w.quad(s,t,bot,rail,.06,'pale');w.pane(s,t,rail,cap,.064,4,variant)
def draw(q,near):
 nm=q['name']; kindergarten=nm=='10A'; H={'10':29.50,'14':29.65,'10A':7.45}[nm];m=Mesh();col=Mesh()if near else None;P=[(x,-z)for x,z in q['rings'][0]];is14=nm=='14'
 for i,(a,b) in enumerate(zip(P,P[1:]+P[:1])):
  w=Wall(m,a,b);c=Wall(col,a,b)if near else None;L=w.L
  if c:c.quad(0,L,-.06,H,0,'concrete')
  doors=[(d['t']*L,d['index']) for d in DOORS[nm] if d['edge']==i]
  if kindergarten:
   w.quad(0,L,-.06,.53,0,'rose')
   facade=(i==7);main='cream';fin=.53
   if facade:
    # Main entrance: two broad classroom bays outside, narrow burgundy pilasters, central pediment and pitched canopy.
    pivot=L*.44; span=3.10;w.quad(0,L,fin,H,0,main)
    for k in (-1,1):
     v=pivot+k*2.50;w.quad(v-.51,v+.51,fin,H,.031,'rose');v2=pivot+k*4.05;w.quad(v2-.67,v2+.67,fin,H-.57,.032,'rose')
    for f in (0,1):
     bot=fin+f*3.17
     for cc,wd in [(L*.145,2.77),(L*.30,.99),(L*.65,1.17),(L*.815,2.94)]:
      w.pane(cc-wd/2,cc+wd/2,bot+.64,bot+2.18,.052,3 if wd>2 else 1,f+round(cc))
      if near:w.box(cc-wd/2-.035,cc+wd/2+.035,-.03,.095,bot+.61,bot+.65,'cap')
    w.quad(pivot-.63,pivot+.63,3.8,5.45,.058,'w1_2');w.box(pivot-.94,pivot+.94,-.05,.55,.013,.17,'concrete')
    if near:c.box(pivot-.94,pivot+.94,-.05,.55,-.06,.17,'concrete')
    w.quad(pivot-.88,pivot+.88,.18,2.30,.07,'door0')
    w.m.face([w.P(pivot-1.54,0,2.88),w.P(pivot+1.54,0,2.88),w.P(pivot+1.54,1.1,2.65),w.P(pivot-1.54,1.1,2.65)],'rose',(0,0,1));w.box(pivot-1.56,pivot+1.56,.91,1.1,2.50,2.65,'rose')
    w.quad(0,L,H-.96,H-.77,.022,'rose')
    tri=[w.P(pivot-span,.09,H-.16),w.P(pivot+span,.09,H-.16),w.P(pivot,.09,H+.98)]
    w.m.face(tri,'rose',(*w.n,0));w.box(pivot-span,pivot+span,-.20,.095,H-.30,H-.12,'rose');w.quad(pivot-2.09,pivot+2.09,H-.95,H-.49,.07,'planet')
   else:
    # Continuous sill lintel bands and broad group-room glazing rather than apartment loggias.
    cnt=max(1,round(L/3.75))
    for f in (0,1):
     h0=fin+f*3.24;ht=h0+3.24
     for j in range(cnt):
      l=L*j/cnt;r=L*(j+1)/cnt;vd=(l+r)/2;wd=min((r-l)*.76,2.65)
      if L<6 or (i in (2,12)and j%6==0):w.quad(l,r,h0,ht,0,main);continue
      if near:w.cutwindow(l,r,h0,ht,vd-wd*.5,vd+wd*.5,h0+.66,h0+2.22,main,True,j+f,3)
      else:w.quad(l,r,h0,ht,0,main);w.pane(vd-wd*.5,vd+wd*.5,h0+.66,h0+2.22,.012,3,j+f)
    w.quad(0,L,fin+2*3.24,H,0,main);w.quad(0,L,H-.67,H-.44,.022,'rose')
    if i in (0,2,12,15):w.quad(L*.09,L*.16,fin,H-.42,.024,'rose')
   w.box(0,L,-.14,.045,H-.13,H+.065,'cap')
   continue
  fH=(H-.49)/10; end=L<20;mods=split_modules(L,doors,nm) if not end else []
  w.quad(0,L,-.06,.50,0,'plinth' if is14 else 'red')
  for f in range(10):
   h=.49+fH*f;top=h+fH
   if end:
    base=('clay' if is14 and f<5 else 'sand' if is14 else 'red' if i in [1,9] else 'pale');w.quad(0,L,h,top,0,base)
    if i in ([0,4] if is14 else [1,9]) and L>12:
     w.quad(.18*L,.36*L,h,top,.009,'pale' if not is14 else 'cream')
     if f>0:w.pane(.225*L,.305*L,h+.91,h+2.1,.023,1,f+i)
    if near:w.quad(0,L,h+.01,h+.026,.010,'grey')
    continue
   for j,(l,r,st,idx,count)in enumerate(mods):
    ww=r-l;center=(r+l)/2; key='sand' if is14 and st else 'clay' if is14 and (j//3+i)%3!=0 and f<7 else 'cream' if is14 else 'red' if (j//2+i)%4 in (1,2) and not st else 'pale'
    bal=not st and (idx%7 in (0,1,3,4) if not is14 else idx%6 in (0,1,3,4));bal=bal and ww>2.32 and not (is14 and f==0 and i==5 and center>L*.67)
    if bal:projectbal(w,l,r,h,top,key,i+j*2+f,near,is14)
    else:
     wid=min(ww*.77,.99 if st and is14 else 1.15 if st else 1.82 if idx%3 else 2.12);z0,z1=(h+1.07,h+1.92)if st else(h+.73,h+2.15)
     if st and f==0:w.quad(l,r,h,top,0,key)
     elif near:w.cutwindow(l,r,h,top,center-wid/2,center+wid/2,z0,z1,key,True,i+f+j,1 if st else 2 if wid<2 else 3)
     else:w.quad(l,r,h,top,0,key);w.pane(center-wid/2,center+wid/2,z0,z1,.016,1 if st else 2,i+f+j)
    if near and not bal:w.quad(l+.007,l+.028,h+.01,top-.015,.014,'grey')
   if near:w.quad(0,L,h+.005,h+.024,.008,'grey')
  w.box(0,L,-.16,.045,H-.04,H+.28,('clay'if is14 else 'pale'))
  if near:w.box(0,L,-.19,.075,H+.275,H+.335,'cap')
  for t,num in doors:
   t=max(2.16,min(L-2.16,t));entrance(w,t,num,1.54 if is14 else 1.20,near,c,3.0)
   if near:ramp(w,t-1.42,3.48,.42);ramp(c,t-1.42,3.48,.42)
   if is14:
    w.box(t-1.54,t-1.30,.04,1.50,.02,3.00,'amber');w.box(t+1.30,t+1.54,.04,1.50,.02,3.00,'amber');arch(w,t,2.99,1.47,1.51)
   # lift heads only once where front and back share same apartment core.
   if not (is14 and i==8 and num in [4,5,6]):w.box(t-2.34,t+2.34,-8.6,-5.25,H,H+1.15,'concrete');w.box(t-2.43,t+2.43,-8.7,-5.16,H+1.15,H+1.26,'cap')
  if i==(5 if is14 else 10):
   t=L*(.77 if is14 else .55);w.quad(t-.48,t+.48,4.0,4.63,.081,'num14' if is14 else 'num10')
  if is14 and i==5:
   t=L*.86;w.quad(t-1.46,t+1.46,.40,2.65,.108,'w3_2');w.quad(t-.51,t+.51,.42,2.55,.116,'door0');w.box(t-1.62,t+1.62,-.03,.35,2.64,3.06,'schoolBlue',front='clinic');w.box(t-1.23,t+1.23,-.025,1.20,-.06,.4,'concrete')
   if c:c.box(t-1.23,t+1.23,-.025,1.20,-.06,.40,'concrete')
   for k in range(3):
    st=1.20+k*.29;z=.30-k*.10;w.box(t-1.23,t+1.23,st,st+.29,-.06,z,'concrete')
    if c:c.box(t-1.23,t+1.23,st,st+.29,-.06,z,'concrete')
 roof(q,m,col,H)
 return m,col
def run(q):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0;bpy.context.scene.unit_settings.system='METRIC';name='Aurora'+q['name']+('_Kindergarten238' if q['name']=='10A' else '_Residential'); mat=bpy.data.materials.new(ATLAS);mat.diffuse_color=(.7,.64,.52,1);mat.use_nodes=True;nt=mat.node_tree;pi=nt.nodes.get('Principled BSDF');pi.inputs['Roughness'].default_value=.79;tx=nt.nodes.new('ShaderNodeTexImage');img=bpy.data.images.load(str(TFILE));tx.image=img;nt.links.new(tx.outputs['Color'],pi.inputs['Base Color'])
 a,c=draw(q,True);b,_=draw(q,False);objects=[a.obj('LOD0',mat),b.obj('LOD1',mat),c.obj('COL_Body',mat)]; objects[2].display_type='WIRE';objects[2].hide_render=True;objects[1].hide_render=True
 for o in objects:o['osmKmcId']=q['id'];o['address']='улица Авроры '+q['name'].replace('A','А').replace('B','Б');o.select_set(True)
 bpy.context.view_layer.objects.active=objects[0]
 # pack original exterior atlas into editable blend, turn off both hidden duplicate visual / collider there.
 img.pack();objects[1].hide_set(True);objects[2].hide_set(True)
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'blend'/(name+'.blend')),compress=True)
 for o in objects:o.hide_set(False);o.hide_render=False;o.select_set(True)
 bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP')
 vals=[float(v.co.z) for v in objects[0].data.vertices];bounds=[min(vals),max(vals)]
 tr=[sum(len(f)-2 for f in x.f)for x in(a,b,c)]
 assert tr[2]<900 and tr[0]>tr[1] and len(set(a.key))>9 and bounds[0]>-.08
 rec=dict(id=q['id'],address=objects[0]['address'],name=name,pivot={'x':q['x'],'z':q['z']},modelHeight=0,expectedHeight=round(bounds[1]-bounds[0],3),blenderModel=True,modelScale=[1,1],offset=[0,0,0],rotationY=0,kind='public building' if q['name']=='10A' else 'residential',fbx=AP+'/'+name+'.fbx',prefab=AP+'/'+name+'.prefab',blend='blend/'+name+'.blend',renderNodes=['LOD0','LOD1'],colliders=['COL_Body'],materials={ATLAS:AP+'/Textures/AuroraNorthFacade.png'},triangles=tr,footprintXZ=q['rings'][0],entranceFacades=[dict(edge=d['edge'],fraction=d['t'],entrance=d['index'])for d in DOORS[q['name']]])
 return rec
if __name__=='__main__':
 report=[];tmp=D/'manifest.json'
 for q in sorted(DATA,key=lambda x:(x['name']=='10A',x['name'])):
  rec=run(q);report.append(rec);tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2));print('MODEL_OK',q['name'],rec['triangles'],flush=True)
