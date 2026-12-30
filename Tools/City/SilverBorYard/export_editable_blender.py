"""Materialize the exact frozen RDS4 as editable Blender geometry plus 4K placement anchors.
Usage: blender --background --factory-startup --threads 1 --python this.py -- /input.bytes /plantings.json /output.blend
Does not write any Unity project assets. Coordinates are Blender (cell-local X, -Z, height)."""
import bpy,sys,struct,json
from pathlib import Path
import math
a=sys.argv[sys.argv.index('--')+1:];source,plants,out=map(Path,a)
assert out.suffix=='.blend'
b=source.read_bytes();pos=12;cnt=struct.unpack_from('<I',b,8)[0]
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def coll(n):
 x=bpy.data.collections.new(n);bpy.context.scene.collection.children.link(x);return x
hard=coll('SilverBor — actual editable surfaces');fixtures=coll('SilverBor — playgrounds and fence');phys=coll('SilverBor — invisible physical meshes');placement=coll('SilverBor — shared 4K prefab anchors (not geometry)')
pal={'Road':(.22,.23,.23),'Walk':(.49,.47,.44),'CourtWalk':(.58,.55,.49),'Entry':(.57,.53,.49),'PavedEntry':(.67,.61,.53),'RetailTile':(.34,.35,.34),'RetailAsphalt':(.22,.23,.23),'RetailGrout':(.18,.18,.17),'Sand':(.64,.53,.33),'FineGravel':(.43,.39,.33),'GravelWear':(.43,.39,.33),'RubberDark':(.245,.224,.205),'RubberRed':(.45,.23,.22),'RubberGreen':(.16,.37,.29),'RubberPatternRed':(.36,.25,.23),'RubberPatternGreen':(.22,.30,.24),'Curb':(.57,.55,.52),'CurbRose':(.53,.36,.33),'Paint':(.88,.88,.83),'FenceGreen':(.16,.35,.26),'FenceBlue':(.13,.31,.43),'FenceGold':(.72,.64,.38),'Board':(.84,.83,.77),'PlayBlue':(.12,.41,.68),'PlayGreen':(.18,.45,.20),'PlayRed':(.67,.14,.12),'PlayGold':(.86,.65,.14),'Deck':(.48,.34,.23),'Steel':(.42,.45,.46)}
material={}
for key,co in pal.items():
 m=bpy.data.materials.new('SBY_'+key);m.diffuse_color=(*co,1);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*co,1);m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.82;material[key]=m
groundset={'Road','Walk','CourtWalk','Entry','PavedEntry','RetailTile','RetailAsphalt','RetailGrout','Sand','FineGravel','GravelWear','RubberDark','RubberRed','RubberGreen','RubberPatternRed','RubberPatternGreen','Curb','CurbRose','Paint'}
for j in range(cnt):
 ss=[]
 for k in range(3):
  n=struct.unpack_from('<H',b,pos)[0];pos+=2;ss.append(b[pos:pos+n].decode());pos+=n
 solid,road,nv,ni=struct.unpack_from('<BBII',b,pos);pos+=10
 v=list(struct.iter_unpack('<5f',b[pos:pos+20*nv]));pos+=20*nv
 f=list(struct.iter_unpack('<3I',b[pos:pos+4*ni]));pos+=4*ni
 m=bpy.data.meshes.new(ss[0]);m.from_pydata([(x,-z,y) for x,y,z,_,_ in v],[],f);m.update()
 o=bpy.data.objects.new(ss[0],m)
 co=phys if ss[1]=='PhysicsOnly' else hard if ss[1] in groundset else fixtures
 co.objects.link(o);o['unity_material']=ss[1];o['solid']=bool(solid);o['road']=bool(road)
 if ss[1] in material:m.materials.append(material[ss[1]])
 uv=m.uv_layers.new(name='UVMap')
 for loop in m.loops:uv.data[loop.index].uv=v[loop.vertex_index][3:5]
 if ss[1]=='PhysicsOnly':o.hide_render=True;o.hide_set(True);o.display_type='WIRE'
for i,t in enumerate(json.loads(plants.read_text())):
 o=bpy.data.objects.new(f'4K anchor {i+1:02d} {t["kind"]}',None);placement.objects.link(o)
 o.location=(t['world'][0]-1024,-(t['world'][1]-2048),0)
 o.rotation_euler.z=-math.radians(t['yaw']);o.scale=(t['scale'],)*3
 o.empty_display_type='CIRCLE';o.empty_display_size=1.6;o['resource']='Street/'+t['kind']
bpy.context.scene['native_payload']=source.name
bpy.context.scene['source_cell']='1,2: world offset (1024, 2048)'
bpy.context.scene['note']='Exact RDS4 triangles; source material slots represented by neutral preview colors. Shared Unity paving textures and 4K prefabs resolved natively, not duplicated in this blend.'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('Editable meshes',cnt,'vertices',sum(len(o.data.vertices) for o in bpy.data.objects if o.type=='MESH'))
