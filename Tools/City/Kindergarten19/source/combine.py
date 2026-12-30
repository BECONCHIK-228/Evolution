"""Combine ornamental flower bed into the building visual LODs only. Mesh IDs unchanged."""
import bpy,math,json
from pathlib import Path
D=Path(__file__).resolve().parents[1];O=D/'output';I='House_326932763648'
P=json.load(open(D/'source/flower-placements.json'))[0];x,z=P['centerLocalXZ'];yaw=P['yaw']
bpy.ops.wm.open_mainfile(filepath=str(O/(I+'.blend')))
with bpy.data.libraries.load(str(O/'Emerald19FlowerBed.blend'),link=False) as (aa,bb):bb.objects=[n for n in aa.objects if n.startswith('Emerald19FlowerBed_LOD')]
for o in bpy.context.scene.objects:o.hide_set(False);o.hide_render=False
for f in bb.objects:
 f.hide_set(False);f.hide_render=False;bpy.context.scene.collection.objects.link(f);f.location=(x,-z,0);f.rotation_euler[2]=-math.radians(yaw)
 dest=bpy.data.objects[I+('_LOD0' if 'LOD0' in f.name else '_LOD1')]
 bpy.ops.object.select_all(action='DESELECT');f.select_set(True);dest.select_set(True);bpy.context.view_layer.objects.active=dest;bpy.ops.object.join();dest.data.name=dest.name
for nm in (I+'_LOD0',I+'_LOD1',I+'_Collision'):
 q=bpy.data.objects[nm];q.data.calc_loop_triangles();print(nm,len(q.data.loop_triangles),[m.name for m in q.data.materials])
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.fbx(filepath=str(O/(I+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
for o in (bpy.data.objects[I+'_LOD1'],bpy.data.objects[I+'_Collision']):o.hide_set(True);o.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=str(O/(I+'.blend')))
