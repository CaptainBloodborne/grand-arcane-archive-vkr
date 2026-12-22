"""blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6_1.py"""
import json
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_meridian_nexus_stage6 as base

REVIEW = base.ROOT / 'docs/reviews/environment/stage6_1'
GLB = base.ROOT / 'staging/environment/nexus/stage6_1/meridian_nexus_stage6_1.glb'
PRIME = 'MN5 | Ring | Prime band'
ELEMENTS = ('Fire', 'Frost', 'Nature', 'Arcane')


def chain(element):
    prefix = 'MN5 | Element | ' + element
    return [PRIME, prefix + ' mount shoe', prefix + ' mount arm', prefix + ' claw setting',
            'MN5R | Element | ' + element + ' containment shell']


def repair(objects, element):
    ring, shoe, arm, claw, shell = (objects[n] for n in chain(element))
    center = shell.matrix_world.translation
    side = 1 if center.y > 0 else -1
    short = abs(center.y) < 0.3
    assert len(shoe.data.vertices) == 96 and len(arm.data.vertices) == 80
    for obj in (arm, shoe):
        assert obj.data.users == 1 and obj.matrix_world.to_3x3() == Matrix.Identity(3)
    # Seat plate back 0.8 mm inside the face. The near pair has only 27.565 mm
    # between band and glass; keep the boss and bolt heads behind the claw hub.
    for v in shoe.data.vertices:
        if v.index < 8 and abs(v.co.y) < 1e-6:
            v.co.y = -side * .001
        elif short:
            v.co.y *= .29
    shoe.data.update()
    radial = center - ring.matrix_world.translation
    radial.y = 0
    radial.normalize()
    root = arm.matrix_world.translation
    start = root.copy()
    if short:
        start.y = side * .058
    # Use the real torus centreline, not the globe's Y plane.
    end = center - radial * .105 - Vector((0, side * .195, 0))
    axis = (end - start).normalized()
    verts = arm.data.vertices
    old = sum((verts[i].co for i in range(72, 80)), Vector()) / 8
    rotate = old.normalized().rotation_difference(axis)
    for v in verts:
        i = v.index
        # Frozen shaft rings, cuff rings, then terminal block. Preserve UVs and topology.
        if 16 <= i < 32 or i >= 72:
            v.co = end - root + (rotate @ (v.co - old)) * (.39 if short else .78 if i >= 72 else 1)
        else:
            v.co = start - root + (rotate @ v.co) * (.34 if short else 1)
    arm.data.update()


def geometry(path):
    """Decode actual exported triangles (including exporter triangulation and TRS)."""
    doc = base.parse_glb(path)
    data = path.read_bytes()
    binary = 28 + struct.unpack_from('<I', data, 12)[0]
    trees, points, transforms = {}, {}, {}

    def read(index):
        acc = doc['accessors'][index]
        view = doc['bufferViews'][acc['bufferView']]
        fmt = '<' + {5126: '3f', 5123: 'H', 5125: 'I'}[acc['componentType']]
        offset = binary + view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        assert 'byteStride' not in view
        return struct.iter_unpack(fmt, data[offset:offset + acc['count'] * struct.calcsize(fmt)])

    def visit(index, parent=None, inherited=Matrix.Identity(4)):
        node = doc['nodes'][index]
        name = node['name']
        x, y, z, w = node.get('rotation', (0, 0, 0, 1))
        local = Matrix.LocRotScale(node.get('translation'), Quaternion((w, x, y, z)), node.get('scale'))
        world = inherited @ local
        transforms[name] = dict(parent=parent, local=list(map(list, local)), world=list(map(list, world)))
        if 'mesh' in node:
            vertices, triangles = [], []
            for p in doc['meshes'][node['mesh']]['primitives']:
                offset = len(vertices)
                vertices.extend(world @ Vector(v) for v in read(p['attributes']['POSITION']))
                indices = (offset + i for i, in read(p['indices']))
                triangles.extend(zip(indices, indices, indices, strict=True))
            trees[name] = BVHTree.FromPolygons(vertices, triangles, all_triangles=True)
            points[name] = vertices
        for child in node.get('children', []):
            visit(child, name, world)

    for i in doc['scenes'][0]['nodes']:
        visit(i)
    return trees, points, transforms


def measure(path):
    trees, points, transforms = geometry(path)
    results = {}
    for element in ELEMENTS:
        names = chain(element)
        _, shoe, arm, claw, shell = names
        contacts, forbidden = [], []
        for a, b in zip(names, names[1:]):
            hits = trees[a].overlap(trees[b])
            # Both directions: vertex-to-triangle witness is an upper bound if disjoint.
            distance, p, q = min(((d, v, u) for src, dst in ((a, b), (b, a)) for v in points[src]
                                   for u, _, _, d in [trees[dst].find_nearest(v)]), key=lambda r: r[0])
            # A separating projection bounds every point on both triangle soups.
            axis = Vector((0, 0, 1)) if a == PRIME else (q - p).normalized()
            lower = max(0, min(v.dot(axis) for v in points[a]) - max(v.dot(axis) for v in points[b]),
                        min(v.dot(axis) for v in points[b]) - max(v.dot(axis) for v in points[a]))
            contacts.append(dict(pair=[a, b], triangle_pairs=len(hits), gap_lower_m=lower, gap_upper_m=0 if hits else distance,
                                 nearest_vertex_face_m=distance, witness=[list(p), list(q)]))
        allowed = {frozenset(pair) for pair in zip(names, names[1:])}
        for a in names[1:]:
            for b in trees:
                if b == a or (b in names[1:] and b < a) or frozenset((a, b)) in allowed:
                    continue
                hits = trees[a].overlap(trees[b])
                if hits:
                    forbidden.append([a, b, len(hits)])
        center = Matrix(transforms[shell]['world']).translation
        core = shell.replace('containment shell', 'elemental core')
        inner = trees[shell].find_nearest(center)[3]
        outer = max((v - center).length for v in points[core])
        assert outer < inner
        results[element] = dict(contacts=contacts, non_chain_crossings=forbidden,
                                core_clearance_lower_m=inner - outer)
    return results, points, transforms


def main():
    assert base.sha256(base.SOURCE) == base.DIGEST
    bpy.ops.wm.open_mainfile(filepath=str(base.SOURCE), load_ui=False)
    scene = bpy.context.scene
    objects = []
    for name in ('Foundation | origin', 'Pedestal | origin', 'Armillary | origin'):
        root = scene.objects[name]
        objects.extend([root, *root.children_recursive])
    for element in ELEMENTS:
        repair(scene.objects, element)
    bpy.context.view_layer.update()
    worlds = {o.name: base.Y_UP @ o.matrix_world @ base.Y_UP.transposed() for o in objects}
    records = {o.name: base.record(o, worlds[o.name]) for o in objects}
    assert list(records.values()) == json.loads((base.REVIEW / 'export.json').read_text())['objects']
    for mat in {s.material for o in objects for s in o.material_slots}:
        mat.node_tree.nodes.clear()
        shader = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Base Color'].default_value = (*mat.diffuse_color[:3], 1.0)
        out = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(shader.outputs[0], out.inputs[0])
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.hide_set(False)
        obj.select_set(True)
        if obj.type == 'MESH':
            mod = obj.modifiers.new('STAGE6_EXPORT_TRIANGULATE', 'TRIANGULATE')
            mod.quad_method = mod.ngon_method = 'BEAUTY'
            mod.keep_custom_normals = True
    GLB.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(GLB), export_format='GLB', use_selection=True, use_active_scene=True,
        export_yup=True, export_apply=True, export_texcoords=True, export_normals=True,
        export_tangents=True, export_materials='EXPORT', export_image_format='NONE',
        export_cameras=False, export_lights=False, export_animations=False, export_extras=False,
        export_unused_images=False, export_unused_textures=False, export_meshopt_compression_enable=False)
    assert 'FINISHED' in result and base.sha256(base.SOURCE) == base.DIGEST
    doc = base.parse_glb(GLB)
    base.verify(doc, records, worlds)
    summary = dict(path=str(GLB.relative_to(base.ROOT)), sha256=base.sha256(GLB), bytes=GLB.stat().st_size,
                   node_count=len(doc['nodes']), mesh_count=len(doc['meshes']),
                   material_count=len(doc['materials']), primitive_count=sum(len(m['primitives']) for m in doc['meshes']),
                   triangle_count=sum(r['triangles'] for r in records.values()))
    report = dict(source=str(base.SOURCE.relative_to(base.ROOT)), source_sha256=base.DIGEST, export=summary,
                  objects=list(records.values()))
    before, original, transforms = measure(base.GLB)
    after, current, updated = measure(GLB)
    assert transforms == updated
    changed = sorted(n for n in original if original[n] != current[n])
    assert changed == sorted(n for e in ELEMENTS for n in chain(e)[1:3]), changed
    for e, r in after.items():
        print(e, [p['triangle_pairs'] for p in r['contacts']], r['non_chain_crossings'])
    assert all(not r['non_chain_crossings'] and all(p['triangle_pairs'] for p in r['contacts']) for r in after.values())
    evidence = dict(before_sha256=base.sha256(base.GLB), after_sha256=summary['sha256'], changed=changed,
                    identical_transforms=transforms, before=before, after=after)
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, value in [('export', report), ('mounts', evidence)]:
        (REVIEW / (name + '.json')).write_text(json.dumps(value, indent=2) + '\n')
    print('STAGE6.1 EXPORT PASS', summary)


if __name__ == '__main__':
    main()
