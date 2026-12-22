#!/usr/bin/env python3
"""Export the approved Meridian review assets for Godot.

Run from the repository root:
    blender -b --factory-startup --python-exit-code 1 \
        -P tools/blender/export_meridian_review_assets.py

Outputs:
    staging/environment/meridian_upper_arcade/models/frame.glb
    staging/environment/meridian_upper_arcade/models/glazed_insert.glb
    staging/environment/meridian_upper_arcade/models/blind_insert.glb
    staging/environment/meridian_upper_arcade/meridian_bay_open.glb
    assets/production/containers/meridian_bookshelf/meridian_bookshelf.glb

The frame and both inserts are exported from one Blender source with shared
origins, so Godot can instance either insert without re-aligning anything.
The open bay and bookshelf are review context only; the production wall and
the sandbox bookshelf remain unchanged.
"""
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
ARCHITECTURE = ROOT / 'assets/source/architecture'
REVIEW_OUT = ROOT / 'staging/environment/meridian_upper_arcade'
ARCADE_OUT = REVIEW_OUT / 'models'

EXPORTS = [
    (
        ARCHITECTURE / 'meridian_upper_arcade/Arcade.blend',
        '01 | Common frame',
        ARCADE_OUT / 'frame.glb',
    ),
    (
        ARCHITECTURE / 'meridian_upper_arcade/Arcade.blend',
        '02 | Glass lights',
        ARCADE_OUT / 'glazed_insert.glb',
    ),
    (
        ARCHITECTURE / 'meridian_upper_arcade/Arcade.blend',
        '03 | Blind infill',
        ARCADE_OUT / 'blind_insert.glb',
    ),
    (
        ARCHITECTURE / 'meridian_upper_arcade/review/Window_bay_shell.blend',
        'Preview | open Meridian shell',
        REVIEW_OUT / 'meridian_bay_open.glb',
    ),
    (
        ARCHITECTURE / 'functional_bookshelf_v2/clean_backing/Bookshelf.blend',
        'Meridian Bookshelf | furniture',
        ROOT / 'assets/production/containers/meridian_bookshelf/meridian_bookshelf.glb',
    ),
]


def export_collection(blend, collection_name, destination):
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    collection = bpy.data.collections[collection_name]
    scene = next(s for s in bpy.data.scenes if collection.name in {c.name for c in s.collection.children_recursive})
    bpy.context.window.scene = scene
    objects = [obj for obj in collection.all_objects if obj.type in {'MESH', 'EMPTY', 'FONT', 'CURVE'}]
    assert objects, f'{collection_name}: no exportable objects'

    for obj in bpy.data.objects:
        obj.select_set(False)
    for obj in objects:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = next((o for o in objects if o.type == 'MESH'), objects[0])

    # The approved bookshelf keeps its classification legend as a live Blender
    # text object. Convert it in memory so the glTF contains the approved label.
    for obj in objects:
        if obj.type in {'FONT', 'CURVE'}:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.convert(target='MESH')
            print(f'CONVERTED {obj.name} to mesh')

    destination.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(destination),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials='EXPORT',
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_yup=True,
    )
    assert 'FINISHED' in result, result
    print(f'EXPORTED {destination.relative_to(ROOT)} ({destination.stat().st_size} bytes)')


if __name__ == '__main__':
    for blend, collection, destination in EXPORTS:
        export_collection(blend, collection, destination)
    print('MERIDIAN GODOT EXPORT PASS')
