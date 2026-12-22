"""blender -b Arcade.blend --python-exit-code 1 -P check_module.py
Read-only; temporary binary glTFs removed on exit. Run in Blender, not system Python.
"""
import json
import math
import struct
import tempfile
from collections import Counter
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree


FRAME = '01 | Common frame'
VARIANTS = {'glazed': '02 | Glass lights', 'blind': '03 | Blind infill'}
EXTENTS = ((-1.16, -.123, 3), (1.16, -.056, 5.2))  # XYZ, not W/H/D; 2 mm room-side mount clearance
TOL = .0002
errors = []


def require(ok, detail):
    if not ok:
        errors.append(detail)
        print('FAIL:', detail)


def near(a, b, tol=TOL):
    return len(a) == len(b) and all(abs(x-y) <= tol for x, y in zip(a, b))


def glb_check(path, triangles, source_mats, glazed):
    data = path.read_bytes()
    magic, version, size, length, tag = struct.unpack_from('<4sIII4s', data)
    assert (magic, version, size, tag) == (b'glTF', 2, len(data), b'JSON')
    g = json.loads(data[20:20+length]); acc = g['accessors']
    require(len(g['scenes']) == 1 and not any(k in g for k in ('animations', 'skins', 'cameras')), 'non-module content in export')
    require(all('bufferView' in im for im in g.get('images', [])), 'external GLB texture')
    count = 0; prims = 0; bounds = [[], []]; used = set(); tx = []
    # Source objects have identity world matrices; GLB coordinates should already be Y up.
    for node in g['nodes']:
        require(not any(k in node for k in ('rotation', 'translation', 'scale', 'matrix')), node['name'] + ': GLB node transform')
        if 'mesh' not in node:
            continue
        for p in g['meshes'][node['mesh']]['primitives']:
            prims += 1; a = p['attributes']; pos = acc[a['POSITION']]
            require(p.get('mode', 4) == 4 and 'indices' in p, 'not indexed triangles')
            n = acc[p['indices']]['count']; count += n // 3
            require(n % 3 == 0 and all(k in a and acc[a[k]]['count'] == pos['count'] for k in ('TEXCOORD_0', 'NORMAL', 'TANGENT')), 'incomplete GLB vertex streams')
            bounds[0].append(pos['min']); bounds[1].append(pos['max']); used.add(p['material'])
    lo = tuple(map(min, zip(*bounds[0]))); hi = tuple(map(max, zip(*bounds[1])))
    require(near(lo, (-1.16, 3, .056)) and near(hi, (1.16, 5.2, .123)), f'GLB bounds {lo} {hi}')
    require(count == triangles, f'GLB {count} != evaluated {triangles} triangles')
    mats = [g['materials'][i] for i in sorted(used)]
    require({m['name'] for m in mats} == source_mats, 'exported material set changed')
    for m in mats:
        pbr = m['pbrMetallicRoughness']; color = pbr.get('baseColorFactor', [1]*4)
        t = m.get('extensions', {}).get('KHR_materials_transmission', {}).get('transmissionFactor', 0)
        if t > 0:
            tx.append(m['name'])
            require(near(color, (1, 1, 1, 1)) is False and min(color[:3]) > 0, m['name'] + ': untinted or black transmission')
        print('GLB material:', m['name'], 'base', [round(c, 5) for c in color], 'transmission', round(t, 4))
        if 'oak' in m['name'].lower():
            require('baseColorTexture' in pbr and near(color, (.32, .26, .20, 1), .002), 'oak texture/factor differs from Meridian export standard')
    require(bool(tx) == glazed, 'transmission in wrong variant or missing')
    print('GLB:', count, 'triangles;', prims, 'primitives;', len(g.get('images', [])), 'embedded images;', len(tx), 'transmitting materials')


def inspect(obj, graph, stats, tree_list, source_mats, points):
    ev = obj.evaluated_get(graph)
    require(all(near(row, ref, 1e-6) for row, ref in zip(ev.matrix_world, Matrix.Identity(4))), obj.name + ': transform not baked')
    mesh = ev.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
    bm = bmesh.new(); bm.from_mesh(mesh)
    bad_edges = sum(not (e.is_manifold and e.is_contiguous) for e in bm.edges)
    # Signed volume per connected shell; global sum could mask a reversed small part.
    bm.faces.index_update(); seen = set(); reversed_shells = 0
    mesh.calc_loop_triangles(); volumes = Counter(); uv_bad = degens = 0
    uv = mesh.uv_layers.active; verts = [v.co.copy() for v in mesh.vertices]
    require(uv is not None, obj.name + ': missing UV layer')
    pivot = verts[0]
    for tri in mesh.loop_triangles:
        a, b, c = (verts[i] for i in tri.vertices)
        degens += (b-a).cross(c-a).length < 2e-12
        volumes[tri.polygon_index] += (a-pivot).dot((b-pivot).cross(c-pivot)) / 6
        if uv:
            s, t, u = (uv.data[i].uv for i in tri.loops)
            area = (t.x-s.x)*(u.y-s.y) - (t.y-s.y)*(u.x-s.x)
            uv_bad += not math.isfinite(area) or abs(area) < 1e-14
    for f in bm.faces:
        if f.index in seen:
            continue
        stack = [f]; seen.add(f.index); volume = 0
        while stack:
            face = stack.pop(); volume += volumes[face.index]
            for e in face.edges:
                for adj in e.link_faces:
                    if adj.index not in seen:
                        seen.add(adj.index); stack.append(adj)
        reversed_shells += volume <= 0
        stats['shells'] += 1
    mats = [m.name if m else None for m in mesh.materials]
    faces = [p.vertices[:] for p in mesh.polygons]; names = [mats[p.material_index] for p in mesh.polygons]
    require(None not in names and bool(names), obj.name + ': missing material')
    source_mats.update(names)
    tree_list.append((obj.name, BVHTree.FromPolygons(verts, faces), names))
    points.extend(verts); stats.update({'meshes': 1, 'triangles': len(mesh.loop_triangles), 'bad_edges': bad_edges, 'inward_shells': reversed_shells, 'degenerate_triangles': degens, 'collapsed_UV_tris': uv_bad})
    require(not (bad_edges or reversed_shells or degens or uv_bad), f'{obj.name}: {bad_edges} edge / {reversed_shells} volume / {degens} area / {uv_bad} UV failures')
    bm.free(); ev.to_mesh_clear()


def probes(trees, inserts):
    # Ray from room; compare nearest surface of each object, not just the union.
    exposed = Counter(); tied = Counter(); insert_hits = 0; gaps = Counter()
    for x0 in (-.765, 0, .765):
        for i in range(27):
            x = x0 + (i-13)*.0237 + .00043
            for j in range(43):
                z = 3.1019+j*.0457
                hits = []
                for name, tree, mats in trees:
                    _, _, face, d = tree.ray_cast((x, -1, z), (0, 1, 0), 1.1)
                    if face is not None:
                        hits.append((d, name, mats[face]))
                if not hits:
                    if z < 4.34:
                        gaps[x0] += 1
                    continue
                hits.sort(); d, name, mat = hits[0]; exposed[mat] += 1
                insert_hits += name in inserts
                if len(hits) > 1 and hits[1][0] - d < .00002:
                    tied[(name, hits[1][1])] += 1
    require(insert_hits > 0 and not gaps, f'insert coverage failure: {insert_hits} visible, lower field voids {gaps}')
    require(not tied, f'near-coplanar front surfaces (20 µm): {tied}')
    print('Room-side samples:', dict(exposed), 'near ties:', dict(tied), 'lower field voids:', dict(gaps))


def main():
    assert len(bpy.data.scenes) == 2
    with tempfile.TemporaryDirectory(prefix='meridian-qa-') as tmp:
        for variant, insert_name in VARIANTS.items():
            kit = bpy.data.collections['Meridian | ' + variant + ' arcade']; insert = bpy.data.collections[insert_name]
            assert set(kit.children) == {bpy.data.collections[FRAME], insert} and not kit.objects[:]
            kitscene, = [s for s in bpy.data.scenes if kit in s.collection.children[:]]
            assert set(kitscene.objects) == set(kit.all_objects)
            require(kit.instance_offset.length < 1e-7, kit.name + ': origin above floor or off plane')
            bpy.context.window.scene = kitscene; graph = bpy.context.evaluated_depsgraph_get()
            print('\nVariant:', kit.name, 'scene:', kitscene.name)
            stats = Counter(); points = []; trees = []; mats = set()
            for obj in kit.all_objects:
                assert obj.type == 'MESH', obj.name
                inspect(obj, graph, stats, trees, mats, points)
            lo = tuple(map(min, zip(*points))); hi = tuple(map(max, zip(*points)))
            print('Blender XYZ bounds:', lo, hi, dict(stats))
            require(near(lo, EXTENTS[0]) and near(hi, EXTENTS[1]), kit.name + ': mounting bounds')
            probes(trees, set(insert.all_objects.keys()))
            path = Path(tmp) / (variant + '.glb')
            result = bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True, export_apply=True, export_texcoords=True, export_normals=True, export_tangents=True, export_materials='EXPORT', export_animations=False)
            assert 'FINISHED' in result
            glb_check(path, stats['triangles'], mats, variant == 'glazed')
    assert not errors, '\n' + '\n'.join(errors)
    print('MERIDIAN UPPER ARCADE QA PASS')


main()
