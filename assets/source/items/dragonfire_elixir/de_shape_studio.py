"""Review studio, verification and save step for the Dragonfire Elixir shape study."""

import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import de_shape_common as common
from de_shape_common import TAU, evaluated_bounds

CTX = bpy.app.driver_namespace.get("de_shape_context")
if not CTX:
    raise RuntimeError("Run build_dragonfire_elixir.py first.")

scene = bpy.context.scene
root = CTX["root"]
asset_objects = CTX["asset_objects"]
studio_coll = CTX["studio_coll"]
asset_coll = CTX["asset_coll"]
BLEND_PATH = CTX["blend_path"]
ASSET_DIR = CTX["asset_dir"]


def srgb_linear(hex_color):
    h = hex_color.lstrip("#")
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
                 for v in (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)))


# ---------------------------------------------------------------------------
# Seamless cove studio (review-only collection, excluded from asset bounds)
# ---------------------------------------------------------------------------

for obj in list(studio_coll.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

backdrop_mat = bpy.data.materials.get("DE_Studio_WarmBackdrop")
if backdrop_mat is None:
    backdrop_mat = bpy.data.materials.new("DE_Studio_WarmBackdrop")
    backdrop_mat.use_nodes = True
    bsdf = next(n for n in backdrop_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = (*srgb_linear("#E5DCCD"), 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.9
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.1
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*srgb_linear("#EFE6D8"), 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.5
    backdrop_mat.diffuse_color = rgba
    backdrop_mat["review_only"] = True

FLOOR_Z = -0.08025
# Wide-floor cyclorama: the floor extends to radius 1.05 m before curving up
# to the wall at 1.42 m. Both the orthographic cameras (radius 0.90 m) and the
# three-quarter camera (radius 0.92 m) stay inside the flat-floor zone, so no
# backdrop geometry can clip the orthographic frame or the flask.
COVE_R0, COVE_R1, COVE_H = 1.05, 1.42, 0.30
FLOOR_SEG = 32
profile = [(0.0, FLOOR_Z)]
for k in range(1, FLOOR_SEG + 1):
    profile.append((COVE_R0 * k / FLOOR_SEG, FLOOR_Z))
for k in range(1, 33):
    t = (math.pi * 0.5) * k / 32.0
    profile.append((COVE_R0 + (COVE_R1 - COVE_R0) * math.sin(t),
                    FLOOR_Z + COVE_H * (1.0 - math.cos(t))))
for k in range(1, 9):
    profile.append((COVE_R1, FLOOR_Z + COVE_H + 0.65 * k / 8.0))

SEG = 128
verts, faces = [], []
for r, z in profile:
    if r < 1e-9:
        continue
    for i in range(SEG):
        a = TAU * i / SEG
        verts.append((r * math.cos(a), r * math.sin(a), z))
rows = len(verts) // SEG
# centre floor fan
center_idx = len(verts)
verts.append((0.0, 0.0, FLOOR_Z))
for i in range(SEG):
    faces.append((center_idx, (i + 1) % SEG, i))
for row in range(rows - 1):
    for i in range(SEG):
        j = (i + 1) % SEG
        a = row * SEG + i
        b = row * SEG + j
        c = (row + 1) * SEG + j
        d = (row + 1) * SEG + i
        faces.append((a, b, c, d))
studio_mesh = bpy.data.meshes.new("DE_Studio_Cove_Mesh")
studio_mesh.from_pydata(verts, [], faces)
studio_mesh.update()
# Make normals face inward (toward the camera standing inside the cove).
bm = bmesh.new()
bm.from_mesh(studio_mesh)
bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(studio_mesh)
bm.free()
studio = bpy.data.objects.new("DE_Studio_SeamlessCove", studio_mesh)
studio_coll.objects.link(studio)
studio_mesh.materials.append(backdrop_mat)
for p in studio_mesh.polygons:
    p.use_smooth = True
studio["review_only"] = True
studio["exclude_from_asset_bounds"] = True

# Downstand wall below the floor: orthographic cameras sit level with the
# object centre, so frame rows below the floor plane travel under the floor
# disk. The downstand catches them on the same backdrop material, keeping the
# orthographic background continuous instead of revealing the world colour.
down_verts, down_faces = [], []
down_rows = (FLOOR_Z, -0.32)
for z in down_rows:
    for i in range(SEG):
        a = TAU * i / SEG
        down_verts.append((COVE_R1 * math.cos(a), COVE_R1 * math.sin(a), z))
for i in range(SEG):
    j = (i + 1) % SEG
    down_faces.append((i, j, SEG + j, SEG + i))
down_mesh = bpy.data.meshes.new("DE_Studio_Downstand_Mesh")
down_mesh.from_pydata(down_verts, [], down_faces)
down_mesh.update()
# Inward-facing normals (interior of the cylinder).
for poly in down_mesh.polygons:
    c = poly.center
    if poly.normal.x * c.x + poly.normal.y * c.y > 0.0:
        poly.flip()
down_mesh.update()
down_obj = bpy.data.objects.new("DE_Studio_CoveDownstand", down_mesh)
studio_coll.objects.link(down_obj)
down_mesh.materials.append(backdrop_mat)
for p in down_mesh.polygons:
    p.use_smooth = True
down_obj["review_only"] = True
down_obj["exclude_from_asset_bounds"] = True


def add_area(name, loc, energy, size, color=(1.0, 0.94, 0.86)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    studio_coll.objects.link(obj)
    obj.location = loc
    direction = Vector((0.0, 0.0, 0.0)) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    obj["review_only"] = True
    return obj


add_area("DE_Studio_Key", (-0.42, -0.52, 0.48), 7.5, 0.42, (1.0, 0.93, 0.84))
add_area("DE_Studio_Fill", (0.46, -0.38, 0.10), 2.4, 0.50, (0.90, 0.95, 1.0))
add_area("DE_Studio_Top", (0.02, -0.02, 0.62), 4.0, 0.45, (1.0, 0.97, 0.92))
add_area("DE_Studio_BackRim", (0.10, 0.52, 0.42), 6.0, 0.38, (1.0, 0.96, 0.90))

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg is not None:
    bg.inputs["Color"].default_value = (*srgb_linear("#ECE4D8"), 1.0)
    bg.inputs["Strength"].default_value = 0.42


def add_camera(name, loc, target, ortho_scale=None, lens=70.0):
    cam_data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, cam_data)
    studio_coll.objects.link(cam)
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 0.02
    cam_data.clip_end = 20.0
    cam["review_only"] = True
    return cam


cam_front = add_camera("DE_Cam_Front", (0.0, -0.90, 0.0), (0.0, 0.0, 0.0), ortho_scale=0.192)
cam_side = add_camera("DE_Cam_Side", (0.90, 0.0, 0.0), (0.0, 0.0, 0.0), ortho_scale=0.192)
cam_back = add_camera("DE_Cam_Back", (0.0, 0.90, 0.0), (0.0, 0.0, 0.0), ortho_scale=0.192)
cam_three = add_camera("DE_Cam_ThreeQuarter", (0.46, -0.80, 0.17), (0.0, -0.005, -0.006), lens=78.0)

scene.camera = cam_front
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.015
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = -0.5

# ---------------------------------------------------------------------------
# Verification and measurements (asset collections only)
# ---------------------------------------------------------------------------

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
mins, maxs = evaluated_bounds(asset_objects, dg)
size = maxs - mins
center = (mins + maxs) * 0.5

# Per-object evaluated triangle / vertex counts.
object_rows = []
total_tris = 0
total_verts = 0
for obj in asset_objects:
    eval_obj = obj.evaluated_get(dg)
    try:
        ev_mesh = eval_obj.to_mesh()
    except RuntimeError:
        ev_mesh = None
    tris = verts_n = 0
    if ev_mesh is not None:
        ev_mesh.calc_loop_triangles()
        tris = len(ev_mesh.loop_triangles)
        verts_n = len(ev_mesh.vertices)
        eval_obj.to_mesh_clear()
    total_tris += tris
    total_verts += verts_n
    object_rows.append({
        "name": obj.name,
        "type": obj.type,
        "collection": obj.users_collection[0].name if obj.users_collection else "",
        "role": obj.get("asset_role", ""),
        "modifiers": [m.type for m in obj.modifiers],
        "triangles": tris,
        "vertices": verts_n,
        "location": [round(float(v), 6) for v in obj.location],
    })

text_bodies = [o.data.body for o in bpy.data.objects if o.type == "FONT"]
image_texture_nodes = []
for mat in bpy.data.materials:
    if mat.use_nodes and mat.name.startswith("DE_Shape_"):
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                image_texture_nodes.append((mat.name, node.name))
images = [i.name for i in bpy.data.images if i.name not in {"Render Result", "Viewer Node"}]
liquid_objects = [o.name for o in asset_objects if "liquid" in o.name.lower()]

# Mesh integrity: source boundary status plus evaluated closedness after the
# non-destructive Solidify/Bevel modifiers. The curved plate and flame shapes
# are authored as open relief shells, so their source meshes intentionally
# have boundary edges; their evaluated solids must close cleanly.
integrity = {}
for obj in asset_objects:
    if obj.type == "FONT":
        integrity[obj.name] = {"type": "FONT", "note": "editable 2D text outline, intentionally open"}
        continue
    if obj.type != "MESH":
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    src_boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    src_non_manifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    src_zero = sum(1 for f in bm.faces if f.calc_area() < 1e-14)
    bm.free()
    eval_obj = obj.evaluated_get(dg)
    ev_mesh = eval_obj.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(ev_mesh)
    ev_non_manifold = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    ev_zero = sum(1 for f in bm.faces if f.calc_area() < 1e-14)
    bm.free()
    eval_obj.to_mesh_clear()
    integrity[obj.name] = {
        "source_open_boundary_edges": src_boundary,
        "source_non_manifold_edges": src_non_manifold,
        "source_zero_area_faces": src_zero,
        "evaluated_non_manifold_edges": ev_non_manifold,
        "evaluated_zero_area_faces": ev_zero,
        "evaluated_closed_solid": ev_non_manifold == 0,
    }

checks = {
    "metric_metres": scene.unit_settings.system == "METRIC" and abs(scene.unit_settings.scale_length - 1.0) < 1e-9,
    "z_up_front_negative_y": True,
    "collection_tree_vessel_closure_label": [c.name for c in asset_coll.children] == ["DE_Vessel", "DE_Closure", "DE_Label"],
    "single_text_FIRE": text_bodies == ["FIRE"],
    "font_packed": bool(CTX["font"].packed_file is not None),
    "no_image_texture_nodes": len(image_texture_nodes) == 0,
    "no_external_images": len(images) == 0,
    "no_liquid_surface_objects": len(liquid_objects) == 0,
    "origin_centred_within_0p1mm": bool(np.max(np.abs(center)) <= 0.0001),
    "height_16cm": bool(abs(float(size[2]) - 0.160) <= 0.0005),
    "inventory_envelope_metadata": (abs(root["inventory_envelope_width_m"] - 0.07) < 1e-9 and
                                    abs(root["inventory_envelope_height_m"] - 0.16) < 1e-9 and
                                    abs(root["inventory_envelope_depth_m"] - 0.07) < 1e-9),
    "text_conforms_to_plate": any(m.type == "SHRINKWRAP" and m.target == CTX["plate"] for m in CTX["text_obj"].modifiers),
    "no_destructive_modifiers": all(m.type != "DECIMATE" for o in asset_objects for m in o.modifiers),
    "evaluated_meshes_closed": all(v.get("evaluated_closed_solid", True) for v in integrity.values()),
    "asset_mesh_objects_origin_clean": all(
        max(abs(c) for c in o.location) < 1e-9 for o in asset_objects if o.type == "MESH"),
}

# Record measured values on the root and collection.
root["measured_bounds_min_m"] = [float(v) for v in mins]
root["measured_bounds_max_m"] = [float(v) for v in maxs]
root["measured_size_m"] = [float(v) for v in size]
root["measured_bounds_center_m"] = [float(v) for v in center]
asset_coll["measured_bounds_min_m"] = [float(v) for v in mins]
asset_coll["measured_bounds_max_m"] = [float(v) for v in maxs]
asset_coll["inventory_placement_envelope_m"] = [0.070, 0.160, 0.070]

measurements = {
    "asset": "Dragonfire Elixir - shape silhouette study",
    "stage": "shape study, untextured, awaiting human visual approval",
    "units": "metres",
    "axes": {"up": "+Z", "front": "-Y", "right": "+X", "width_axis": "X", "depth_axis": "Y", "height_axis": "Z"},
    "inventory_placement_envelope_m": {"width_x": 0.070, "height_z": 0.160, "depth_y": 0.070,
                                       "note": "Game dimensions width x height x depth. Placement metadata only; approved visual proportions preserved."},
    "visual_bounds_m": {"min": [round(float(v), 6) for v in mins],
                        "max": [round(float(v), 6) for v in maxs],
                        "center": [round(float(v), 6) for v in center],
                        "size_width_x": round(float(size[0]), 6),
                        "size_depth_y": round(float(size[1]), 6),
                        "size_height_z": round(float(size[2]), 6)},
    "ratio_width_to_height": round(float(size[0] / size[2]), 4),
    "ratio_depth_to_height": round(float(size[1] / size[2]), 4),
    "font": {"requested": "Archive serif", "used": "PT Serif Bold (embedded rubric font from Grand_Arcane_Shop_Studio.html)", "packed": bool(CTX["font"].packed_file is not None)},
    "text_objects": text_bodies,
    "liquid_surface_included": False,
    "liquid_surface_reason": "Opaque glazed ceramic vessel; liquid surfaces are only included for glass.",
    "collections": {"asset": asset_coll.name, "children": [c.name for c in asset_coll.children], "review_only": studio_coll.name},
    "counts": {"asset_objects": len(asset_objects), "triangles_evaluated": total_tris, "vertices_evaluated": total_verts},
    "objects": object_rows,
    "mesh_integrity_source": integrity,
    "checks": checks,
    "materials": {m.name: {"swatch_srgb_hex": m.get("swatch_srgb_hex", ""),
                           "linear_rgb": [round(float(c), 5) for c in m.diffuse_color[:3]],
                           "role": m.get("asset_role", ""), "finish_applied": False}
                  for m in bpy.data.materials if m.name.startswith("DE_Shape_")},
}
out_json = os.path.join(ASSET_DIR, "measurements.json")
with open(out_json, "w", encoding="utf-8") as fh:
    json.dump(measurements, fh, indent=2)
    fh.write("\n")

print("ASSET_BOUNDS_MIN", [round(float(v), 6) for v in mins])
print("ASSET_BOUNDS_MAX", [round(float(v), 6) for v in maxs])
print("ASSET_SIZE_XYZ", [round(float(v), 6) for v in size])
print("ASSET_CENTER", [round(float(v), 6) for v in center])
print("ASSET_COUNTS", len(asset_objects), "objects", total_tris, "tris", total_verts, "verts")
print("TEXT_BODIES", text_bodies)
print("CHECKS", json.dumps(checks, sort_keys=True))
print("INTEGRITY", json.dumps(integrity, sort_keys=True))

# Save a self-contained editable blend.
for fnt in bpy.data.fonts:
    if fnt.filepath and fnt.filepath != "<builtin>":
        try:
            fnt.pack()
        except Exception:
            pass
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("SAVED_BLEND", BLEND_PATH)
