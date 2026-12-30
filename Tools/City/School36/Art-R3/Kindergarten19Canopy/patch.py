"""Fix only the visual winding of the existing thin facade awnings; no shape, materials or physics change."""
import bpy,math,json,hashlib
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1];O=D/'output';src=D/'source';I='House_326932763648'
g=json.load(open(src/'reference-shapes.json'));R=g['rings'][0];edges=[]
for i in [2,8]:
 a,b=R[i],R[(i+1)%len(R)];L=math.dist(a,b);tx=(b[0]-a[0])/L;ty=(b[1]-a[1])/L;edges.append((a,L,tx,ty))
bpy.ops.wm.open_mainfile(filepath=str(src/'base.blend'));bpy.context.preferences.filepaths.save_version=0;rows=[]
for nm in [I+'_LOD0',I+'_LOD1']:
 ob=bpy.data.objects[nm];me=ob.data;V=[tuple(v.co) for v in me.vertices];F=[tuple(p.vertices) for p in me.polygons];slots=[p.material_index for p in me.polygons];uv=me.uv_layers.active;UV=[[(uv.data[j].uv.x,uv.data[j].uv.y) for j in p.loop_indices] for p in me.polygons];clips=[]
 for j,p in enumerate(me.polygons):
  world=[ob.matrix_world@me.vertices[i].co for i in p.vertices]
  if min(v.z for v in world)<2.737 or max(v.z for v in world)>3.075:continue
  if len(world)<3:continue
  for a,L,tx,ty in edges:
   ds=[(v.x-a[0])*ty-(-v.y-a[1])*tx for v in world];us=[(v.x-a[0])*tx+(-v.y-a[1])*ty for v in world]
   if min(ds)<-.035 or max(ds)<.35 or max(ds)>1.35 or min(us)<L*.5-2.60 or max(us)>L*.5+2.60:continue
   clips.append(j);break
 assert 4<=len(clips)<=12,(nm,len(clips))
 for j in clips:
  f=F[j];start=len(V);V.extend([V[i] for i in f[::-1]]);F.append(tuple(range(start,start+len(f))));slots.append(slots[j]);UV.append(UV[j][::-1])
 new=bpy.data.meshes.new(nm+'_temp');new.from_pydata(V,[],F);new.update()
 for m in me.materials:new.materials.append(m)
 nuv=new.uv_layers.new(name=uv.name)
 for p,coords,slot in zip(new.polygons,UV,slots):
  p.material_index=slot
  for k,q in zip(p.loop_indices,coords):nuv.data[k].uv=q
 ob.data=new
 bpy.data.meshes.remove(me);new.name=nm;new.calc_loop_triangles();rows.append({'name':nm,'awingFacesReversed':len(clips),'triangles':len(new.loop_triangles),'newVertexPositionsOnlyDupOfExisting':True})
for o in bpy.context.scene.objects:o.hide_set(False);o.hide_render=False
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.fbx(filepath=str(O/(I+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
for o in (bpy.data.objects[I+'_LOD1'],bpy.data.objects[I+'_Collision']):o.hide_set(True);o.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=str(O/(I+'.blend')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r={'guardFBX':sha(src/'base.fbx'),'guardBlend':sha(src/'base.blend'),'newFBX':sha(O/(I+'.fbx')),'newBlend':sha(O/(I+'.blend')),'visualOnly':True,'rows':rows};(O/'manifest.json').write_text(json.dumps(r,indent=2));print(r)
