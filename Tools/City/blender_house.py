"""Edit a generated house in Blender coordinates and return selected scene geometry."""
import json
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*color, 1)
    return mat


def create_house(folder):
    source = json.loads((folder / "source.json").read_text())
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    vertex_indices = {}
    vertices, faces, materials = [], [], []

    def face(points, mat):
        indices = []
        for point in points:
            if point not in vertex_indices:
                vertex_indices[point] = len(vertices)
                vertices.append(point)
            indices.append(vertex_indices[point])
        faces.append(indices)
        materials.append(mat)

    height = source["height"]
    for entry in source["rings"]:
        ring = entry["vertices"]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            face([(a["x"], -a["y"], 0), (a["x"], -a["y"], height),
                  (b["x"], -b["y"], height), (b["x"], -b["y"], 0)], 0)
    roof = source["roof"]
    for start in range(0, len(roof), 3):
        triangle = [(p["x"], -p["y"], height) for p in roof[start:start + 3]]
        a, b, c = triangle
        if (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) < 0:
            triangle.reverse()
        face(triangle, 1)

    mesh = bpy.data.meshes.new("Дом")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material("Фасад", (.64, .54, .42)))
    mesh.materials.append(material("Крыша", (.26, .27, .29)))
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon, mat in zip(mesh.polygons, materials):
        polygon.material_index = mat
        normal = polygon.normal
        for li in polygon.loop_indices:
            p = mesh.vertices[mesh.loops[li].vertex_index].co
            u, v = (p.x, p.y) if mat else (p.x if abs(normal.y) > abs(normal.x) else p.y, p.z)
            uv.data[li].uv = (u * .2, v * .2)

    obj = bpy.data.objects.new("Дом", mesh)
    obj["panos_outward_walls"] = True
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                region = area.spaces.active.region_3d
                region.view_location = (0, 0, height / 2)
                region.view_distance = max(obj.dimensions) * 2.2
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "House.blend"))


def repair_legacy_walls(obj, folder):
    source_path = folder / "source.json"
    if obj.name != "Дом" or obj.get("panos_outward_walls") or not source_path.exists():
        return
    source = json.loads(source_path.read_text())

    def key(point):
        return round(point[0], 4), round(point[1], 4)

    directions = {}
    for entry in source["rings"]:
        ring = [(p["x"], -p["y"]) for p in entry["vertices"]]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            directions[frozenset((key(a), key(b)))] = Vector((a[1] - b[1], b[0] - a[0], 0))
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        # The legacy generator wound the walls inward and the roof outward.
        # Shared edges still identify edited walls after their vertices move.
        roof_slots = {i for i, slot in enumerate(obj.material_slots)
                      if slot.material and slot.material.name.split(".")[0] == "Крыша"}
        wall_slots = {i for i, slot in enumerate(obj.material_slots)
                      if slot.material and slot.material.name.split(".")[0] == "Фасад"}
        pending = [face for face in mesh.faces if face.material_index in roof_slots]
        oriented = set(pending)
        while pending:
            face = pending.pop()
            for edge in face.edges:
                if not edge.is_manifold:
                    continue
                first, second = edge.link_faces
                wall = second if first == face else first
                if wall in oriented or wall.material_index not in wall_slots:
                    continue
                if not edge.is_contiguous:
                    wall.normal_flip()
                oriented.add(wall)
                pending.append(wall)

        mesh.normal_update()
        for face in mesh.faces:
            if face in oriented or len(face.verts) != 4:
                continue
            edge = frozenset(key(v.co) for v in face.verts)
            outward = directions.get(edge)
            if outward is not None and face.normal.dot(outward) < 0:
                face.normal_flip()
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()


def fit_height(metres):
    """Match CityChunk's vertical stretch around the lowest visible point, in memory."""
    import math
    from mathutils import Matrix

    scene = bpy.context.scene
    target = metres / scene.unit_settings.scale_length
    if not math.isfinite(target) or target <= 0:
        raise ValueError("Некорректная высота дома.")
    active = bpy.context.view_layer.objects.active
    editing = active and active.mode == "EDIT"
    if editing:
        bpy.ops.object.mode_set(mode="OBJECT")
    try:
        meshes = [o for o in scene.objects if o.type == "MESH" and o.visible_get() and o.data.polygons]
        if not meshes or any(o.mode != "OBJECT" or o.library or o.data.library or o.modifiers for o in meshes):
            raise ValueError("Для подгонки нужны видимые локальные меши без модификаторов.")
        low, high = math.inf, -math.inf
        for obj in meshes:
            world = obj.matrix_world
            for vertex in obj.data.vertices:
                z = (world @ vertex.co).z
                low, high = min(low, z), max(high, z)
        height = high - low
        if not math.isfinite(height) or height < 1e-6:
            raise ValueError("Не удалось измерить высоту дома.")
        if math.isclose(height, target, rel_tol=1e-6, abs_tol=1e-6):
            return
        stretch = Matrix.Identity(4)
        stretch[2][2] = target / height
        stretch[2][3] = low * (1 - target / height)
        # Work in mesh space so the object pivots, hierarchy and horizontal axes stay intact.
        transforms = [(o, o.matrix_world.inverted() @ stretch @ o.matrix_world) for o in meshes]
        for obj, transform in transforms:
            if obj.data.users > 1:
                obj.data = obj.data.copy()
            obj.data.transform(transform, shape_keys=True)
            obj.data.update()
        bpy.context.view_layer.update()
        return True
    finally:
        if editing:
            bpy.ops.object.mode_set(mode="EDIT")


def open_at_height(metres):
    try:
        changed = fit_height(metres)
        if changed and not bpy.app.background and bpy.ops.ed.undo_push.poll():
            bpy.ops.ed.undo_push(message="Высота дома из Unity")
    except Exception as error:
        if bpy.app.background:
            raise
        message = str(error)

        def warning(menu, context):
            menu.layout.label(text=message)

        bpy.context.window_manager.popup_menu(warning, title="Проверь высоту дома", icon="ERROR")


def export_house(folder, output=None):
    active = bpy.context.view_layer.objects.active
    if active and active.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.visible_get()]
    if not meshes or not any(len(obj.data.polygons) for obj in meshes):
        raise ValueError("Дом должен содержать хотя бы один видимый меш с гранями.")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        repair_legacy_walls(obj, folder)
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(output or folder / "House.fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_unit_scale=True, bake_anim=False, path_mode="COPY", embed_textures=True)


if __name__ == "__main__":
    mode, directory, *args = sys.argv[sys.argv.index("--") + 1:]
    if mode == "height":
        open_at_height(float(args[0]))
    elif mode == "geometry":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for part in json.loads((Path(directory) / "geometry.json").read_text())["parts"]:
            vertices = [(-p["x"], -p["z"], p["y"]) for p in part["vertices"]]
            faces = []
            slots = []
            for i, sub in enumerate(part["slots"]):
                indices = sub["indices"]
                faces.extend(zip(*[iter(indices)]*3))
                slots.extend([i]*(len(indices)//3))
            mesh = bpy.data.meshes.new(part["name"])
            mesh.from_pydata(vertices, [], faces)
            for i, sub in enumerate(part["slots"]):
                c = sub["color"]
                mesh.materials.append(material("Surface_"+str(i), [c[k] for k in "rgb"]))
            for poly, index in zip(mesh.polygons, slots):
                poly.material_index = index
            if len(part["uv"]) == len(vertices):
                layer = mesh.uv_layers.new()
                for loop in mesh.loops:
                    uv = part["uv"][loop.vertex_index]
                    layer.data[loop.index].uv = (uv["x"], uv["y"])
            obj = bpy.data.objects.new(part["name"], mesh)
            bpy.context.collection.objects.link(obj)
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(directory) / "House.blend"))
    elif mode in {"prop", "house-model"}:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=args[0])
        meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        if not meshes:
            raise ValueError("Нет видимых мешей в FBX")
        bpy.context.view_layer.objects.active = meshes[0]
        for obj in meshes:
            obj.select_set(True)
        if mode == "house-model":
            points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
            low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
            high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type == "VIEW_3D":
                        region = area.spaces.active.region_3d
                        region.view_location = (low + high) / 2
                        region.view_distance = max(high - low) * 2.2
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(directory) / "House.blend"))
    elif mode == "create":
        create_house(Path(directory))
    else:
        export_house(Path(directory), *args)
