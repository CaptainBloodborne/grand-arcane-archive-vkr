"""blender -b --factory-startup --python-exit-code 1 -P check_intersections.py
Read-only. Verifies the upper-arcade module does not intersect the production
Meridian wall or the approved bookshelf, using evaluated world-space geometry.
Run in Blender, not system Python.
"""
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / 'Arcade.blend'
WALL = ROOT.parent / 'meridian_bay.blend'
SHELF = ROOT.parent / 'functional_bookshelf_v2/plaque_and_arcade_checkpoint/Bookshelf.blend'


def load_collection(path, name):
    with bpy.data.libraries.load(str(path)) as (source, data):
        assert name in source.collections, f'{name} missing from {path.name}'
        data.collections = [name]
    return data.collections[0]


def bvh(collection, graph):
    vertices, faces = [], []
    for obj in collection.all_objects:
        if obj.type == 'EMPTY':
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        offset = len(vertices)
        vertices.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
        faces.extend([offset + i for i in p.vertices] for p in mesh.polygons)
        evaluated.to_mesh_clear()
    assert faces, f'{collection.name}: no polygons'
    return BVHTree.FromPolygons(vertices, faces)


module = load_collection(MODULE, 'Meridian | glazed arcade')
wall = load_collection(WALL, 'KIT | Meridian archive bay')
shelf = load_collection(SHELF, 'Meridian Bookshelf | furniture')

scene = bpy.data.scenes.new('QA | intersections')
for collection in (module, wall, shelf):
    scene.collection.children.link(collection)
bpy.context.window.scene = scene
scene.view_layers[0].update()
graph = bpy.context.evaluated_depsgraph_get()

module_tree = bvh(module, graph)
checks = {
    'module vs production wall': len(module_tree.overlap(bvh(wall, graph))),
    'module vs bookshelf': len(module_tree.overlap(bvh(shelf, graph))),
}
for label, count in checks.items():
    print(f'{label}: {count} overlapping triangle pairs')
assert not any(checks.values()), checks
print('MERIDIAN UPPER ARCADE INTERSECTION CHECK PASS')
