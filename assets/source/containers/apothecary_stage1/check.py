# blender -b Apothecary.blend --python-exit-code 1 -P check.py
import bpy, bmesh
from mathutils import Vector

scene = bpy.context.scene
root = scene.objects['Grand Arcane Apothecary']
assert root.location.length == 0 and root.scale[:] == (1, 1, 1)
assert all(im.packed_file for im in bpy.data.images if im.source == 'FILE')
graph = bpy.context.evaluated_depsgraph_get()
points, materials = [], set()
triangles = 0
for obj in root.children_recursive:
    if obj.type == 'EMPTY':
        continue
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in mesh.vertices]
    points.extend(verts)
    materials.update(mesh.materials)
    triangles += len(mesh.loop_triangles)
    if obj.type == 'MESH':
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
        assert bm.calc_volume(signed=True) > 0 and mesh.uv_layers.active, obj.name
        bm.free()
        if obj.name.startswith('Insert '):
            uv = [loop.uv[:] for loop in mesh.uv_layers.active.data]
            assert all(-.001 <= x <= 1.001 for pair in uv for x in pair), obj.name
    lo, hi = [list(map(fn, zip(*verts))) for fn in (min,max)]
    for z in (.55,.85,1.15):
        for x in (-.42,-.21,0,.21,.42):
            box = [(x-.085,x+.085),(-.165,.005),(z,z+.273)]
            assert any(hi[i] <= a+1e-6 or lo[i] >= b-1e-6 for i,(a,b) in enumerate(box)), (obj.name,x,z)
    ev.to_mesh_clear()
for axis, (a,b) in zip(zip(*points), [(-.625,.625),(-.2,.2),(0,1.75)]):
    print(min(axis),max(axis))
    assert abs(min(axis)-a)<.0001 and abs(max(axis)-b)<.0001
print('PASS', triangles, 'triangles', len(materials), 'materials')
