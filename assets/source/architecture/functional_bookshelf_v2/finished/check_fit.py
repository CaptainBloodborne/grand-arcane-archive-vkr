"""blender -b meridian_bookshelf.blend --python-exit-code 1 -P check_fit.py"""
import bpy
from mathutils import Vector

kit = bpy.data.collections['Meridian Bookshelf | furniture']
scene = next(s for s in bpy.data.scenes if kit in s.collection.children[:])
bpy.context.window.scene = scene
graph = bpy.context.evaluated_depsgraph_get()
points = []
for obj in kit.all_objects:
    if obj.type == 'EMPTY':
        continue
    obj = obj.evaluated_get(graph)
    mesh = obj.to_mesh()
    points.extend(obj.matrix_world @ v.co for v in mesh.vertices)
    obj.to_mesh_clear()
for axis, expected in enumerate((2.38, .44, 2.80)):
    assert abs(max(v[axis] for v in points) - min(v[axis] for v in points) - expected) < .001
assert min(v.z for v in points) >= -.0001
# Eye at standing height, 1.20 m in front of plinth. Targets 2 cm behind spine.
eye = Vector((0, -1.64, 1.70))
for x in (-.75, 0, .75):
    for z in (.58, 1.08, 1.58):
        delta = Vector((x, -.32, z)) - eye
        assert delta.length < 2.5
        assert not scene.ray_cast(graph, eye, delta.normalized(), distance=delta.length)[0], (x, z)
# Slide an upright tome-sized envelope through each mouth, including the largest
# 5% gameplay size variation. Face samples catch projecting lips or dividers.
for x in (-.75, 0, .75):
    for deck in (.44, .94, 1.44):
        for dx in (-.04, 0, .04):
            for dz in (.001, .13, .263):
                start = Vector((x + dx, -.50, deck + dz))
                assert not scene.ray_cast(graph, start, Vector((0, 1, 0)), distance=.33)[0], (x, deck)
print('FURNITURE FIT PASS: envelope, floor, nine sightlines and nine tome insertion paths')
