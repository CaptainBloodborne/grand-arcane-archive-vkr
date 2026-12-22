# Run in Blender with Apothecary_190.blend open.
import bpy
import bmesh

scene = bpy.context.scene
root = scene.objects['Grand Arcane Apothecary']
assert root.location.length == 0 and root.scale[:] == (1,1,1)
assert all(im.packed_file for im in bpy.data.images if im.source == 'FILE')
graph = bpy.context.evaluated_depsgraph_get()
boxes = {}
triangles = 0
materials = set()
for obj in root.children_recursive:
    if obj.type == 'EMPTY':
        continue
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    coords = list(zip(*(ev.matrix_world @ v.co for v in mesh.vertices)))
    boxes[obj.name] = [(min(axis), max(axis)) for axis in coords]
    triangles += len(mesh.loop_triangles)
    materials.update(mesh.materials)
    if obj.type == 'MESH':
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
        assert bm.calc_volume(signed=True) > 0 and mesh.uv_layers.active, obj.name
        bm.free()
    ev.to_mesh_clear()

for i,(a,b) in enumerate([(-.625,.625),(-.2,.2),(0,1.9)]):
    assert abs(min(v[i][0] for v in boxes.values())-a)<1e-6
    assert abs(max(v[i][1] for v in boxes.values())-b)<1e-6
for deck, ceiling in zip(['Deck 640','Deck 960','Deck 1280'],['Deck 960','Deck 1280','Lintel']):
    z = boxes[deck][2][1]
    gap = boxes[ceiling][2][0]-z
    assert abs(z-int(deck.split()[1])/1000)<1e-6 and abs(gap-.295)<1e-6
    print(deck,'opening',round(gap,6),'minimum headroom',round(gap-.273,6))
    for x in (-.42,-.21,0,.21,.42):
        test = [(x-.085,x+.085),(-.165,.005),(z,z+gap)]
        for name,bounds in boxes.items():
            assert any(hi<=a+1e-6 or lo>=b-1e-6 for (lo,hi),(a,b) in zip(bounds,test)), (name,x,z)
        assert boxes[deck][0][0]<=x-.085 and boxes[deck][0][1]>=x+.085
        assert boxes[deck][1][0]<=-.165 and boxes[deck][1][1]>=.005
assert abs(boxes['Lintel'][2][0]-1.575)<1e-6
print('PASS',triangles,'triangles',len(materials),'materials')
