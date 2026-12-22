#!/usr/bin/env python3
"""Render the context deliverables for THE ASTRAL WEAVE.

    blender --background --factory-startup --python render_context.py
    blender --background --factory-startup --python render_context.py -- --quick

Outputs:
    06_comparison_front.png
    07_comparison_three_quarter.png
    08_upright_copies.png
    09_in_shelf_preview.png

All scenes are assembled in memory from the editable tome source and the
read-only Meridian bookshelf. Nothing is saved back into either source.
CPU Cycles is used deliberately: the HIP path on this workstation was
unstable for long renders.
"""
from __future__ import annotations

from pathlib import Path
import math
import os
import sys
import time

import bpy
from mathutils import Vector

PROJECT = str(Path(__file__).resolve().parent)
SOURCE = os.path.join(PROJECT, "astral_weave_tome.blend")
TRIPO = str(Path(__file__).resolve().parents[3]) + "/production/items/tripo_book/tome_tripo.glb"
SHELF = (str(Path(__file__).resolve().parents[3]) + "/source/architecture/"
         "functional_bookshelf_v2/finished/meridian_bookshelf.blend")

QUICK = "--quick" in sys.argv
OUT = "/tmp/grand-arcane-archive/context_quick" if QUICK else os.path.join(PROJECT, "renders")
os.makedirs(OUT, exist_ok=True)
SAMPLES = 24 if QUICK else 96


def setup_render(scene, width, height, path):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 18
    scene.render.filepath = path


def render(scene, camera, width, height, filename):
    scene.camera = camera
    setup_render(scene, width, height, os.path.join(OUT, filename))
    start = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", filename, "seconds", round(time.time() - start, 1))


def area_light(scene, name, loc, target, energy, size, color, shape="DISK", size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.size = size
    data.color = color
    data.shape = shape
    if size_y is not None:
        data.size_y = size_y
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def make_camera(scene, name, loc, target, lens=None, ortho=None):
    data = bpy.data.cameras.new(name)
    if ortho is not None:
        data.type = "ORTHO"
        data.ortho_scale = ortho
    else:
        data.lens = lens
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def world_bbox(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(c[i] for c in corners) for i in range(3)))
    hi = Vector((max(c[i] for c in corners) for i in range(3)))
    return lo, hi


def add_dark_floor(scene):
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, -0.0008))
    floor = bpy.context.view_layer.objects.active
    floor.name = "Preview_Floor"
    floor.data.materials.append(bpy.data.materials["Studio | Dark stone"])
    return floor


def import_tripo_face_out(x, y, bottom_z):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=TRIPO)
    mesh = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
    mesh.rotation_mode = "XYZ"
    # Front cover faces -Y; verified against the comparison render.
    mesh.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    bpy.context.view_layer.update()
    lo, hi = world_bbox(mesh)
    mesh.location.x += x - (lo.x + hi.x) / 2
    mesh.location.y += y - (lo.y + hi.y) / 2
    mesh.location.z += bottom_z - lo.z
    bpy.context.view_layer.update()
    return mesh


def comparison_scene():
    bpy.ops.wm.open_mainfile(filepath=SOURCE)
    scene = bpy.context.scene

    for name in ("Studio_Cyclorama", "Studio_Floor"):
        if name in bpy.data.objects:
            bpy.data.objects[name].hide_render = True
    for name, energy in (("Studio_Key", 8.0), ("Studio_Fill", 4.0),
                         ("Studio_Rim", 20.0), ("Studio_Top", 4.0)):
        if name in bpy.data.objects:
            bpy.data.objects[name].data.energy = energy
    add_dark_floor(scene)

    area_light(scene, "Comparison_Key", (0.0, -1.7, 1.8), (0, -0.02, 0.17),
               80.0, 2.4, (1.0, 0.90, 0.78), "RECTANGLE", 1.0)
    area_light(scene, "Comparison_Fill", (1.15, -1.35, 0.55), (0, 0, 0.17),
               14.0, 1.6, (0.82, 0.86, 1.0))
    area_light(scene, "Comparison_FrontFill", (0.0, -1.5, 0.35), (0, 0, 0.16),
               4.0, 2.0, (1.0, 0.95, 0.88))

    root = bpy.data.objects["AstralWeave_Tome"]
    root.location.x = 0.14
    import_tripo_face_out(-0.145, -0.005, 0.0)

    front = make_camera(scene, "Comparison_Front", (0.0, -2.0, 0.17),
                        (0.0, 0.0, 0.17), ortho=0.60)
    render(scene, front, 1400, 1050, "06_comparison_front.png")

    three_q = make_camera(scene, "Comparison_ThreeQuarter", (0.55, -1.55, 0.64),
                          (0.0, 0.0, 0.15), lens=55.0)
    render(scene, three_q, 1400, 1000, "07_comparison_three_quarter.png")


def copies_scene():
    bpy.ops.wm.open_mainfile(filepath=SOURCE)
    scene = bpy.context.scene

    for name in ("Studio_Cyclorama", "Studio_Floor"):
        if name in bpy.data.objects:
            bpy.data.objects[name].hide_render = True
    for obj in bpy.data.objects:
        if obj.type == "LIGHT" and obj.name.startswith("Studio_"):
            obj.hide_render = True
    add_dark_floor(scene)

    tome_collection = bpy.data.collections["TOME | Astral Weave"]
    scene.collection.children.unlink(tome_collection)
    for angle, x in zip((-6.0, -2.0, 2.0, 6.0), (-0.51, -0.17, 0.17, 0.51)):
        inst = bpy.data.objects.new("Preview_Copy", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = tome_collection
        scene.collection.objects.link(inst)
        inst.location = (x, 0.0, 0.0)
        inst.rotation_euler = (0.0, 0.0, math.radians(angle))

    area_light(scene, "Preview_Group_Key", (0.0, -1.8, 1.7), (0.0, 0.0, 0.17),
               120.0, 2.4, (1.0, 0.90, 0.78))
    area_light(scene, "Preview_Group_Fill", (1.35, -1.2, 0.55), (0.0, 0.0, 0.18),
               28.0, 1.6, (0.80, 0.85, 1.0))
    area_light(scene, "Preview_Group_Rim", (0.0, 1.0, 1.0), (0.0, 0.0, 0.2),
               45.0, 1.8, (1.0, 0.95, 0.88))

    cam = make_camera(scene, "Preview_Group_Cam", (0.32, -1.95, 0.58),
                      (0.0, 0.0, 0.17), lens=50.0)
    render(scene, cam, 1600, 850, "08_upright_copies.png")


def shelf_scene():
    bpy.ops.wm.open_mainfile(filepath=SHELF)
    scene = bpy.context.scene

    bpy.ops.wm.append(filepath=SOURCE + "/Collection/TOME | Astral Weave",
                      directory=SOURCE + "/Collection/",
                      filename="TOME | Astral Weave")
    root = bpy.data.objects["AstralWeave_Tome"]
    root.location = (0.0, -0.262, 0.94)

    import_tripo_face_out(-0.235, -0.315, 0.94)
    import_tripo_face_out(0.235, -0.315, 0.94)

    cam = make_camera(scene, "Preview_Shelf_Cam", (0.20, -1.50, 1.23),
                      (0.0, -0.22, 1.17), lens=52.0)
    render(scene, cam, 1400, 1272, "09_in_shelf_preview.png")


comparison_scene()
copies_scene()
shelf_scene()
print("DONE", OUT)
