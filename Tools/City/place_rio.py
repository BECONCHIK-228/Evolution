"""Adapt the optimized TRC_Rio Blender prefab to the flat KMC1 city.

Usage: blender -b /path/to/Префабы Unity/TRC_Rio.blend --python-exit-code 1 \
    --python Tools/City/place_rio.py -- Game/Assets/City/Buildings/TRC_Rio.fbx
The original Blender file is not modified. The corresponding ManualEdits entry
uses building 558412733440, blenderModel=true, zero offset/rotation.
"""
import bpy, math, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
source=bpy.context.scene
objs=[o for o in source.objects if o.type=='MESH']
# Relocate the Sever-facing vestibule from the edge of the old back wall
# to the recessed wall (x=2.45..13.53, y=-19.76). The optimized prefab
# batches by material, so use connected pieces, not whole material meshes.
ENTRANCE_SHIFT = Vector((7.9, 4.54, 0))

def connected_parts(mesh, positions):
    parent=list(range(len(positions)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]; i=parent[i]
        return i
    for edge in mesh.edges:
        a,b=edge.vertices; parent[root(a)]=root(b)
    # FBX preparation duplicates vertices at material/UV seams.
    seen={}
    for i, v in enumerate(positions):
        key=tuple(round(float(c),5) for c in v)
        if key in seen: parent[root(i)]=root(seen[key])
        else: seen[key]=i
    parts={}
    for i in range(len(positions)): parts.setdefault(root(i),[]).append(i)
    return parts.values()

moved=0
for o in list(objs):
    if o.name=='COL_SouthEntry':
        # Old entrance ramp is replaced by the full-width new porch below.
        objs.remove(o); bpy.data.objects.remove(o,do_unlink=True); continue
    if not o.name.startswith(('06','07')): continue
    matrix=o.matrix_world.copy()
    positions=[matrix@v.co for v in o.data.vertices]
    parts=connected_parts(o.data,positions)
    if o.name.startswith('06') and not any(t in o.name for t in ('Оливковая обшивка','Штукатурка двора')):
        selected=set()
        for part in parts:
            lo=[min(positions[i][axis] for i in part) for axis in range(3)]
            hi=[max(positions[i][axis] for i in part) for axis in range(3)]
            if lo[0]>=-3.1 and hi[0]<=3.2 and lo[1]<-24.25 and hi[1]<-24.25 and lo[2]>=.19 and hi[2]<4.1:
                selected.update(part)
        if selected:
            inverse=matrix.inverted()
            for i in selected: o.data.vertices[i].co=inverse@(positions[i]+ENTRANCE_SHIFT)
            moved+=len(selected)
            o.data.update()
    elif o.name.startswith('07') and 'Бетон цоколя' in o.name:
        # Remove the obsolete ramp's little concrete ribs, not the terrace or emergency exit.
        import bmesh
        selected=[]
        for part in parts:
            lo=[min(positions[i][axis] for i in part) for axis in range(3)]
            hi=[max(positions[i][axis] for i in part) for axis in range(3)]
            if lo[0]>=-5 and hi[0]<=3.6 and lo[1]<-26.7 and hi[1]<-24.3 and hi[2]<.4:
                selected.extend(part)
        if selected:
            bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[bm.verts[i] for i in selected],context='VERTS')
            bm.to_mesh(o.data); bm.free(); o.data.update()
assert moved>2500, f'Entrance selection too small: {moved}'
print('RIO_ENTRANCE_MOVED',moved)

# Preserve the old working-map plan: Blender Z yaw -28°, at the OSM pivot.
# CityBlender exchange expects (east, -north, height); its Unity wrapper mirrors X.
angle=math.radians(-28)
convert=Matrix.Diagonal((1,-1,1,1)) @ Matrix.Rotation(angle,4,'Z')
parking=next(o for o in objs if o.name=='COL_Parking')
verts=[parking.matrix_world@v.co for v in parking.data.vertices]
bvh=BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in parking.data.polygons])
for o in objs:
 mat=o.matrix_world.copy(); mesh=o.data.copy(); o.data=mesh
 for v in mesh.vertices:
  p=mat@v.co
  if o.name=='COL_Parking': p.z=.105
  elif o.name=='COL_ApproachNorth': p.z=.27-(.27-.105)*max(0,min(1,(p.y-12.14)/5.5))
  elif o.name=='COL_ApproachEast': p.z=.27-(.27-.105)*max(0,min(1,(p.x-32.05)/3.2))
  elif o.name.startswith('COL_South'): p.z=.105+(.27-.105)*max(0,min(1,(p.y+26.8)/2.35))
  elif o.name.startswith('07') and p.y>=17.64:
   loc,_,_,_=bvh.ray_cast(Vector((p.x,p.y,5)),Vector((0,0,-1)),10)
   if loc is not None:p.z+=.105-loc.z
  v.co=convert@p
 # Reverse winding after reflection; keep UV attached to polygon corners.
 for poly in mesh.polygons: poly.flip()
 mesh.update()
 o.parent=None; o.matrix_world=Matrix.Identity(4)
 # Give meshes stable unique names for importer and editor selection.
 mesh.name=o.name
# Join the parking to the existing access road, no extra geometry on the main avenue.
# The parking's north edge already borders the local OSM access road; this east connector bridges the remaining gap.
def quad(name, pts, material):
 m=bpy.data.meshes.new(name); m.from_pydata([convert@Vector(p) for p in pts],[],[(3,2,1,0)]); m.update(); m.materials.append(bpy.data.materials[material]); uv=m.uv_layers.new(name='UVMap');
 for poly in m.polygons:
  for li in poly.loop_indices:
   p=m.vertices[m.loops[li].vertex_index].co;uv.data[li].uv=(p.x*.25,p.y*.25)
 o=bpy.data.objects.new(name,m);source.collection.objects.link(o);objs.append(o)
quad('COL_Въезд к парковке',[(31.9,19.5,.105),(46.5,19.5,.105),(46.5,24.5,.105),(31.9,24.5,.105)],'Площадка · асфальт')
# Pedestrian connection to the internal access road, separated from the sign pole.
quad('COL_Пешеходный подход',[(35.2,-4.5,.105),(47.0,-4.5,.105),(47.0,-2.5,.105),(35.2,-2.5,.105)],'Тротуар · плиты')
# Raised entrance terrace with side faces and a step-free approach to the
# existing Sever circulation road; the road edge is about y=-25.6 at this x.
# Build joined surfaces with explicit orientation and UV, using original materials.
def slab(name, x0, x1, y0, y1, h0, h1, mat):
    # h0/h1 are the top elevations at y0/y1; lower edge is embedded in the ground.
    pts=[(x0,y0,h0),(x1,y0,h0),(x1,y1,h1),(x0,y1,h1),
         (x0,y0,-.045),(x1,y0,-.045),(x1,y1,-.045),(x0,y1,-.045)]
    faces=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    m=bpy.data.meshes.new(name);m.from_pydata([convert@Vector(p) for p in pts],[],[f[::-1] for f in faces]);m.update()
    m.materials.append(bpy.data.materials[mat]);m.materials.append(bpy.data.materials['Бетон цоколя'])
    uv=m.uv_layers.new(name='UVMap')
    for poly in m.polygons:
        poly.material_index=0 if poly.index==0 else 1
        for li in poly.loop_indices:
            p=m.vertices[m.loops[li].vertex_index].co;uv.data[li].uv=(p.x*.5,p.y*.5)
    o=bpy.data.objects.new(name,m);source.collection.objects.link(o);objs.append(o)

slab('COL_Рио_Крыльцо',3.3,12.9,-23.25,-19.74,.27,.27,'Тротуар · плиты')
slab('COL_Рио_ПлавныйПодход',3.3,12.9,-25.72,-23.25,.115,.27,'Тротуар · плиты')
# Raised curb at the lateral borders, stops short of the road to keep the route open.
slab('Рио_ЛевыйБордюр',3.12,3.3,-23.25,-19.76,.33,.33,'Светлый алюминий')
slab('Рио_ПравыйБордюр',12.9,13.08,-23.25,-19.76,.33,.33,'Светлый алюминий')
bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
out=sys.argv[sys.argv.index('--')+1]
bpy.ops.export_scene.fbx(filepath=out,use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,bake_anim=False,path_mode='COPY',embed_textures=True)
print('RIO_EXPORT',len(objs),sum(len(o.data.polygons) for o in objs),out)
