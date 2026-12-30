"""Generate individual park-approved vegetation, using the existing FriendshipPark botanical authoring.
Blender: --background --factory-startup --python-exit-code 5 --python build_botany.py
One independent FBX per plant, no texture pixels or whole-park geometry copied.
"""
import bpy, math, random, json
from pathlib import Path
from math import sin,cos,tau,sqrt,dist
from mathutils import Vector,Matrix
from collections import defaultdict
root=Path(__file__).resolve().parents[3]
partcode=root/'Tools/City/FriendshipPark/botanical_geometry.py'
out=root/'Game/Assets/City/ApprovedPool/Models';out.mkdir(parents=True,exist_ok=True)
batches=defaultdict(lambda:([],[],[],[]))
def add(mat,pts,faces,uv=None,part=None):
    verts,polys,colors,mapping=batches[part];n=len(verts);verts.extend(pts)
    for f in faces:
        polys.append(tuple(i+n for i in f));colors.append(mat);mapping.append(uv)
def rod(m,a,b,r,n=8,r2=None,part=None):
    a,b=Vector(a),Vector(b);v=(b-a).normalized();u=v.orthogonal().normalized();w=v.cross(u)
    add(m,[p+size*(u*cos(tau*i/n)+w*sin(tau*i/n)) for p,size in [(a,r),(b,r if r2 is None else r2)] for i in range(n)],[(i,(i+1)%n,n+(i+1)%n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))],part=part)
# Explicitly run only reusable definitions; never execute the park's planting layout.
src=partcode.read_text();boundary='# Plant only mapped park lawns, not private adjacent plot or hard surfaces.'
assert src.count(boundary)==1
exec(compile(src.split(boundary)[0],str(partcode),'exec'))
settings=[('Park4K_PineYoung',pine_tree,4.0,1.53,560107),('Park4K_PineTall',pine_tree,6.1,1.92,560108),('Park4K_Leafy',leafy_tree,4.5,1.72,560109),('Park4K_LeafyWide',leafy_tree,5.0,2.0,560110),('Park4K_Shrub',shrub,.82,.69,560111),('Park4K_Hedge',shrub,.54,.67,560112)]
import sys
yard='--yard-variants' in sys.argv
if yard:
    settings=[
        ('Park4K_PineSlim',pine_tree,5.1,1.24,60101),
        ('Park4K_PineBroad',pine_tree,5.6,2.13,60102),
        ('Park4K_PineSmall',pine_tree,2.8,1.05,60103),
        ('Park4K_LeafyHigh',leafy_tree,6.4,2.12,60104),
        ('Park4K_LeafySmall',leafy_tree,3.2,1.21,60105),
        ('Park4K_LeafyRound',leafy_tree,4.2,2.22,60106),
        ('Park4K_ShrubWide',shrub,.74,1.07,60107),
        ('Park4K_ShrubTall',shrub,1.44,.88,60108),
        ('Park4K_ShrubLow',shrub,.45,.51,60109)]
receipt={}
for name,fn,height,radius,seed in settings:
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    batches.clear();veg_rng.seed(seed);fn(0,0,height,radius,0)
    parts={}
    for part,(verts,faces,colors,mapping) in batches.items():
        # A true simple capsule/cylinder in Unity is used for trunks for cheap collision.
        if 'Collision' in part:continue
        lod='LOD0' if 'VegHi_' in part else 'LOD1' if 'VegLow_' in part else None
        assert lod is not None,part
        mesh=bpy.data.meshes.new(name+'_'+lod);mesh.from_pydata(verts,[],faces);mesh.validate(verbose=False);mesh.update()
        slots=list(dict.fromkeys(colors))
        for c in slots:
            m=bpy.data.materials.get('FP_'+c) or bpy.data.materials.new('FP_'+c)
            mesh.materials.append(m)
        tex=mesh.uv_layers.new(name='UVMap')
        for p,c,uv in zip(mesh.polygons,colors,mapping):
            p.material_index=slots.index(c)
            if c in ('bark','pineBark') and len(p.vertices)==4:p.use_smooth=True
            for i,j in enumerate(p.loop_indices):
                x,y,z=mesh.vertices[mesh.loops[j].vertex_index].co;tex.data[j].uv=uv[i] if uv else (x/4,y/4)
        o=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(o);o.select_set(True)
        mesh.calc_loop_triangles();tris=len(mesh.loop_triangles)
        parts[lod]={'triangles':tris,'vertices':len(mesh.vertices),'materials':slots}
    assert sorted(parts)==['LOD0','LOD1'];assert parts['LOD1']['triangles']<parts['LOD0']['triangles']
    bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,mesh_smooth_type='OFF',embed_textures=False,add_leaf_bones=False)
    receipt[name]={'height':height,'radius':radius,'seed':seed,'parts':parts}
print(json.dumps(receipt,indent=2))
(root/'Tools/City/ApprovedPool'/('yard-inventory.json' if yard else 'botany-inventory.json')).write_text(json.dumps(receipt,indent=2)+'\n')
