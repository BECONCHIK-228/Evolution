"""Refine the owner's existing Sever site and adapt it to the flat KMC1 city.
Run: blender -b TRC_Sever_Site.blend --python Tools/City/refine_sever.py -- <blend> <fbx> <palette.json> <preview.png>
The input remains untouched. Reference terrain/roads are excluded from export.
"""
import bpy
import sys, math, json, random
from pathlib import Path
from mathutils import Vector
from mathutils import Matrix

blend, fbx, palette, *previews = map(Path, sys.argv[sys.argv.index("--")+1:])
rng = random.Random(87)
scene = bpy.context.scene
groups = {c.name[:2]:c for c in bpy.data.collections if c.name[:2] in {f"{i:02}" for i in range(1,9)}}
assert len(groups)==8
for obj in list(scene.objects):
    if any(c.name.startswith("Карта Unity") for c in obj.users_collection):
        bpy.data.objects.remove(obj, do_unlink=True)
# Bake old terrain slopes in world coordinates, retaining all architectural geometry.
def world_mesh(o):
    o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
for key in ("04","05","06","07","08"):
    for o in groups[key].objects:
        if o.type != "MESH": continue
        world_mesh(o)
        vs=o.data.vertices
        lo=min(v.co.z for v in vs); hi=max(v.co.z for v in vs)
        if key in ("04","05","06"):
            z={"04":.105,"05":.18,"06":.12}[key]
            for v in vs: v.co.z=z
        elif key=="07" and ("Бордюр" in o.name or "Край входной" in o.name or "Обрамление" in o.name):
            # Old sloping curb was up to half a metre high; regularise its top and foot.
            for v in vs: v.co.z=.08 + (.18 if (v.co.z-lo)> (hi-lo)*.5 else 0)
        else:
            dz=(.105 if key=="08" else .13)-lo
            for v in vs: v.co.z+=dz
        o.data.update()
# Remove old below-ground foundation and add a flat, unobstructed pavement.
for o in list(groups["01"].objects):
    if o.name.startswith("Цоколь в рельефе"): bpy.data.objects.remove(o,do_unlink=True)

def mat(name, rgb, rough=.55, metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*rgb,1)
    p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metal
    return m
def setmat(m,rgb,rough,metal):
    m.diffuse_color=(*rgb,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*rgb,1)
    p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metal
def box(name,loc,dim,m,group="02"):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for c in list(o.users_collection):c.objects.unlink(o)
    groups[group].objects.link(o);o.data.materials.append(m);return o
def rod(name,a,b,r,m,group="03"):
    a,b=Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=r,depth=(b-a).length,location=(a+b)*.5)
    o=bpy.context.object;o.name=name;o.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
    for c in list(o.users_collection):c.objects.unlink(o)
    groups[group].objects.link(o);o.data.materials.append(m);return o
steel=mat("Sever | roof seams",(.42,.47,.49),.46,.65)
silver=mat("Sever | inspection panels",(.52,.56,.58),.48,.46)
dark=mat("Sever | dark blue wall",(.065,.13,.20),.77)
light=mat("Sever | lamp lens",(.82,.83,.72),.35)
white=mat("Sever | sign white",(.86,.88,.86),.5)
colors=[mat("Sever | directory "+str(i),c,.7) for i,c in enumerate([(.53,.07,.17),(.11,.29,.45),(.12,.34,.15),(.85,.65,.16),(.38,.17,.34),(.65,.23,.09)])]
for m in bpy.data.materials:
    if m.name.startswith("Кровля |"):setmat(m,(.47,.52,.54),.43,.6)
    if m.name.startswith("Витрины |"):setmat(m,(.09,.18,.22),.24,.22)
    if m.name.startswith("Пояс |"):setmat(m,(.065,.16,.20),.28,.25)
    if m.name.startswith("Обшивка | фирменный"):setmat(m,(.035,.13,.33),.62,.08)
# Roof seams and small projecting floodlights visible in the July 2018 panorama.
roof=next(o for o in groups["03"].objects if o.name.startswith("Арочная кровля"))
roofverts=[roof.matrix_world@v.co for v in roof.data.vertices]
profile={}
for v in roofverts:
    ky=round(v.y,3);profile[ky]=max(v.z,profile.get(ky,-100))
section=sorted(profile.items())
for x in [i*3.1 for i in range(-10,11)]:
    verts=[];faces=[]
    for y,z in section:
        verts.extend([(x-.035,y,z+.035),(x+.035,y,z+.035)])
    for i in range(len(section)-1):faces.append((2*i,2*i+1,2*i+3,2*i+2))
    mesh=bpy.data.meshes.new("Roof standing seam");mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new("Фальц крыши",mesh);groups["03"].objects.link(o);mesh.materials.append(steel)
for x in (-30,-20,-10,0,10,20,30):
    y=-12.5;z=min(section,key=lambda p:abs(p[0]-y))[1]
    rod("Кронштейн прожектора", (x,y,z),(x,y-.55,z+1.25),.035,steel)
    box("Прожектор на своде",(x,y-.61,z+1.22),(.27,.18,.15),dark,"03")
    box("Стекло прожектора",(x,y-.71,z+1.22),(.20,.025,.095),light,"03")
# Central directory between the two curved silver canopies, as seen from Shakhterov.
for row in range(2):
    for col in range(5):
        x=-2.2+col*2.85; z=7.03+row*1.14
        box("Панель каталога", (x,-23.65,z), (2.65,.12,.95),colors[(row*5+col)%len(colors)])
        box("Строка каталога", (x,-23.73,z+.14), (1.95,.025,.12),white)
        box("Подстрока каталога", (x-.18,-23.73,z-.15), (1.4,.025,.075),white)
# Vertical joints in the blue lower central cladding and ventilated service panels.
box("Центральная синяя обшивка",(4.0,-23.70,2.4),(16.0,.13,4.6),dark)
for x in range(-4,13,2):
    box("Шов синей панели",(x,-23.78,2.4),(.035,.025,4.57),steel)
for x in (-31,30):
    for z in (4.4,6.1):
        box("Рамка рекламной панели",(x,-23.54,z),(2.5,.12,1.3),silver)
        box("Рекламная вставка",(x,-23.62,z),(2.31,.035,1.12),colors[rng.randrange(len(colors))])
        box("Строка вставки",(x,-23.65,z),(1.6,.02,.15),white)
# Rear wall / service facade: simple industrial facade details, not a fictional interior.
for x in (-25,-12,1,14,27):
    box("Задняя стеновая панель",(x,23.12,5.7),(12.65,.15,9.4),silver,"01")
    box("Шов задней стены",(x+6.35,23.22,5.7),(.065,.05,9.4),steel,"01")
for x in (-20,20):
    box("Служебные ворота",(x,23.25,2.05),(3.8,.12,4),dark,"01")
    for j in range(1,10):box("Ребро ворот",(x,23.33,j*.39),(3.7,.05,.035),steel,"01")
# Entrance steps are not added on the flat map: leave pedestrian routes barrier-free.
# Add thin bollards beside plaza, never in the central crossing.
for x in (-29,-24,-19,19,24,29):
    rod("Защитный столбик",(x,-29.3,.18),(x,-29.3,1.0),.075,steel,"07")
    box("Светлая полоса столбика",(x,-29.3,.83),(.155,.155,.13),white,"07")
# Give every material an explicit stable ASCII name for Unity FBX remapping.
used=sorted({m for c in groups.values() for o in c.objects if o.type=="MESH" for m in o.data.materials if m},key=lambda m:m.name)
entries=[]
for i,m in enumerate(used):
    p=m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
    entries.append(dict(name=f"Sever_{i:02}",label=m.name,color=list(m.diffuse_color),rough=float(p.inputs["Roughness"].default_value) if p else .55,metal=float(p.inputs["Metallic"].default_value) if p else 0))
    m.name=entries[-1]["name"]
palette.write_text(json.dumps(entries,ensure_ascii=False,indent=2))
# Save the editable source before batching the export.
scene.unit_settings.system="METRIC"
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_location=(0,-15,6)
            area.spaces.active.region_3d.view_distance=115
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
# Combine per collection, preserving materials and UVs, for a small number of renderers.
batch=[]
for key,c in groups.items():
    objs=[o for o in c.objects if o.type=="MESH"]
    if not objs:continue
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.join()
    o=bpy.context.object;o.name="Sever_"+key
    batch.append(o)
bpy.ops.object.select_all(action="DESELECT")
for o in batch:o.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=True,object_types={"MESH"},axis_forward="-Z",axis_up="Y",apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode="STRIP")
print("SEVER_EXPORT",len(batch),sum(len(o.data.polygons) for o in batch))
# Optional CPU-rendered preview (never used as a model texture).
if previews:
    preview=previews[0]
    bpy.ops.object.camera_add(location=(73,-113,53))
    cam=bpy.context.object;cam.rotation_euler=(Vector((0,-15,6))-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO";cam.data.ortho_scale=122; scene.camera=cam
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12
    scene.render.resolution_x=1000;scene.render.resolution_y=650;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath=str(preview)
    bpy.ops.render.render(write_still=True)
