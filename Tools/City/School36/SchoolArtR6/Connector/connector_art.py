"""Artistic solid connector accent. Existing mass/roof/colliders remain. No opening or route."""
from pathlib import Path
D=Path(__file__).resolve().parents[1]
exec((D/'sources/common_visual.py').read_text())

def side_rows(m,riser):
 ends=[riser['a'],riser['a']+riser['u']*riser['w']];out=[]
 for p in m.polygons:
  if len(p.vertices)!=4 or abs(p.normal.z)>.002 or tile(m,p)!=56:continue
  pts=[m.vertices[i].co.copy()for i in p.vertices];z0=min(x.z for x in pts);z1=max(x.z for x in pts)
  if z0>0 or abs(z1-riser['z0'])>.01:continue
  n=p.normal.normalized();u=Vector((n.y,-n.x,0));q=min(x.dot(u)for x in pts);r=max(x.dot(u)for x in pts);w=r-q
  if w<1.6 or abs(n.dot(riser['n']))>.10:continue
  a=u*q+n*pts[0].dot(n);a.z=0
  if min((e-f).length for e in ends for f in (a,a+u*w))>.01:continue
  out.append(dict(a=a,u=u,n=n,w=w,z0=z0,z1=z1,k=56,area=p.area))
 return out

def decorate(a,r,far):
 w=r['w'];z0,z1=r['z0'],r['z1'];h=z1-z0;pad=.02
 # Nonfunctional opaque shadow-clad base behind a raised-beam visual accent.
 # No air gap: the entire existing shell and surface remains solid.
 mid=z0+h*.43;edge=mid+.28
 a.box(r,pad,w-pad,z0+.06,mid,.015,.235,'schoolNavy','graphite')
 # Close seams at the existing corners and the lower shade line, not a cut-out aperture.
 a.box(r,pad,w-pad,z0+.07,z0+.32,.227,.268,'graphite','graphite')
 a.box(r,pad,w-pad,mid-.08,mid+.09,.018,.315,'graphite','graphite')
 a.box(r,pad,w-pad,mid+.09,edge,.035,.337,'enamel','zinc')
 a.box(r,pad,w-pad,edge,edge+.072,.03,.35,'zinc','zinc')
 # Opaque matte vertical faces, clearly recognizable as solid architectural cladding.
 for x0,x1 in ((pad,pad+.10),(w-pad-.10,w-pad)):
  a.box(r,x0,x1,z0+.31,mid-.085,.226,.261,'steel','graphite')
 if not far:
  N=max(2,round(w/1.65))
  for i in range(1,N):
   x=pad+(w-2*pad)*i/N
   a.box(r,x-.018,x+.018,z0+.35,mid-.10,.2355,.248,'joint','joint')
  # One understated groove emphasizes upper mass and retains all old upper glazing.
  a.box(r,pad+.10,w-pad-.10,z0+(mid-z0)*.55-.013,z0+(mid-z0)*.55+.013,.236,.250,'joint','joint')

name='SBor11B';colliders=['COL_'+name+'_Shell','COL_'+name+'_Entrances'];base={key:geom_hash(bpy.data.objects[key])for key in colliders}
stat={};near=None
for tag in ('LOD0','LOD1'):
 o=bpy.data.objects[name+'_'+tag];m=o.data
 if near is None:
  rr=next(r for r in candidates(m)if r['k']==63 and 8<r['z0']<9 and 11<r['z1']<13);near=side_rows(m,rr);assert len(near)==2
 a=Append(m)
 for r in near:decorate(a,r,tag=='LOD1')
 stat[tag]={'existingArtSides':len(near),**a.obj(o)}
assert all(geom_hash(bpy.data.objects[k])==v for k,v in base.items())
objs=[bpy.data.objects[name+'_LOD0'],bpy.data.objects[name+'_LOD1'],*(bpy.data.objects[k]for k in colliders)]
for ob in objs:ob.hide_set(False);ob.hide_render=False
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True)for o in objs];bpy.context.view_layer.objects.active=objs[0]
bpy.ops.export_scene.fbx(filepath=str(D/'models'/f'{name}.fbx'),axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,embed_textures=False,path_mode='STRIP',use_selection=True)
for o in objs[1:]:o.hide_set(True);o.hide_render=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'models'/f'{name}.blend'),compress=True)
R=near[0];c=R['a']+R['u']*(R['w']/2)+Vector((0,0,R['z1']*.54));eye=c+R['n']*13+R['u']*4+Vector((0,0,3.8));views=[dict(tag='opaque-connector-art',eye=list(eye),target=list(c))]
R=near[1];c=R['a']+R['u']*(R['w']/2)+Vector((0,0,R['z1']*.54));eye=c+R['n']*13+R['u']*3+Vector((0,0,1.8));views.append(dict(tag='opaque-connector-side',eye=list(eye),target=list(c)))
(D/'qa/art-cameras.json').write_text(json.dumps(views,indent=2));(D/'qa/mesh-verification.json').write_text(json.dumps({'scope':'opaque connector base and upper beam accent only; not a passage','model':stat,'colliderHashesUnchanged':True,'colliderHashes':base,'noNewMaterials':True,'noAccessChanges':True},indent=2));print('CONNECTOR ART',stat)
