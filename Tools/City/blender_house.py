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
        mesh.normal_update()
        for face in mesh.faces:
            if len(face.verts) != 4:
                continue
            edge = frozenset(key(v.co) for v in face.verts)
            outward = directions.get(edge)
            if outward is not None and face.normal.dot(outward) < 0:
                face.normal_flip()
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()


def export_house(folder):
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
    bpy.ops.export_scene.fbx(filepath=str(folder / "House.fbx"), use_selection=True,
                             object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_unit_scale=True, bake_anim=False, path_mode="COPY", embed_textures=True)


if __name__ == "__main__":
    mode, directory = sys.argv[sys.argv.index("--") + 1:]
    (create_house if mode == "create" else export_house)(Path(directory))
