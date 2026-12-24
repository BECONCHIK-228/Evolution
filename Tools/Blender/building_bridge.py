"""Run by Blender with --python ... -- import|export folder. Coordinates are Unity local metres."""
import bpy,sys,json
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]; mode=args[0]; folder=Path(args[1])
if mode=='import':
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    data=json.loads((folder/'source.json').read_text())
    mesh=bpy.data.meshes.new('Building');mesh.from_pydata([(v['x'],-v['z'],v['y']) for v in data['vertices']],[],[data['indices'][i:i+3] for i in range(0,len(data['indices']),3)]);mesh.update()
    obj=bpy.data.objects.new('Building',mesh);bpy.context.collection.objects.link(obj);bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    for i in range(0,len(data['colors']),4):
        c=data['colors'][i:i+4]
        name='Pe_'+'_'.join(str(int(x)) for x in c)
        mat=bpy.data.materials.get(name) or bpy.data.materials.new(name);mat.diffuse_color=tuple(x/255 for x in c[:3])+(1,);mesh.materials.append(mat)
    uv=mesh.uv_layers.new()
    for poly,mi in zip(mesh.polygons,data['materials']):
        poly.material_index=mi
        for li in poly.loop_indices: uv.data[li].uv=(data['uv'][mesh.loops[li].vertex_index]['x'],data['uv'][mesh.loops[li].vertex_index]['y'])
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Building.blend'))
elif mode=='export':
    verts=[];faces=[];colors=[];materials=[];uvs=[]
    deps=bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        ev=obj.evaluated_get(deps);mesh=ev.to_mesh();mesh.calc_loop_triangles();layer=mesh.uv_layers.active
        for tri in mesh.loop_triangles:
            mat=mesh.materials[tri.material_index] if mesh.materials else None
            try: color=[int(x.split('.')[0]) for x in mat.name.split('_')[1:5]]
            except (AttributeError,ValueError): color=[150,150,150,7]
            if len(color)!=4:color=[150,150,150,7]
            if color not in colors:colors.append(color)
            materials.append(colors.index(color));face=[]
            for li in tri.loops:
                v=ev.matrix_world@mesh.vertices[mesh.loops[li].vertex_index].co
                face.append(len(verts));verts.append([v.x,v.z,-v.y]);uvs.append(list(layer.data[li].uv) if layer else [0,0])
            faces.append(face)
        ev.to_mesh_clear()
    (folder/'result.json').write_text(json.dumps(dict(vertices=[dict(x=v[0],y=v[1],z=v[2]) for v in verts],indices=[i for f in faces for i in f],colors=[i for c in colors for i in c],materials=materials,uv=[dict(x=v[0],y=v[1]) for v in uvs])))
