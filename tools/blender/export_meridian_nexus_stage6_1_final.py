"""blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6_1_final.py"""
import json
import sys
from itertools import combinations
from math import cos, sin, radians, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_meridian_nexus_stage6_1 as prior

base = prior.base
sys.path.insert(0, str(base.SOURCE.parent))
NAME = 'meridian_nexus_stage6_1_final'
SOURCE = base.SOURCE.with_name(NAME + '.blend')
GLB = base.ROOT / 'assets/production/architecture/meridian_nexus/final' / (NAME + '.glb')
REVIEW = prior.REVIEW / 'final'
Z = Vector((0, 0, 1))
OFFSET = .314


def build(obj, parts):
    verts, faces, slots, spans = [], [], [], {}
    for label, slot, (v, f) in parts:
        start = len(verts)
        verts.extend(v)
        spans[label] = range(start, len(verts))
        faces.extend(tuple(start + i for i in face) for face in f)
        slots.extend([slot] * len(f))
    mesh = bpy.data.meshes.new('MN6.1 | Shared ' + obj['part'])
    mesh.from_pydata(verts, [], faces)
    assert not mesh.validate()
    for mat in obj.data.materials:
        mesh.materials.append(mat)
    for p, slot in zip(mesh.polygons, slots, strict=True):
        p.material_index = slot
    obj.data = mesh
    stage.recalc_normals(obj)
    stage.make_uv_box(obj)
    return spans


def finger(radial):
    # One continuous swept claw. Last two sections turn inward to grip glass.
    tangent = Z.cross(radial)
    verts, faces = [], []
    for i, (angle, radius, width) in enumerate([(28, .221, .009), (31, .204, .008),
            (39, .202, .0075), (48, .201, .007), (57, .200, .0065),
            (66, .199, .006), (73, .194, .0065), (75, .193, .0045)]):
        normal = radial * sin(radians(angle)) - Z * cos(radians(angle))
        for j in range(10):
            a = tau * j / 10
            verts.append(normal * (radius + width * cos(a)) + tangent * (width * sin(a)))
            if i:
                k, l = 10*i + j, 10*i + (j+1)%10
                faces.append((k-10, l-10, l, k))
    faces.extend([tuple(range(10)), tuple(range(70, 80))])
    return verts, faces


def prototype(objects):
    _, shoe, arm, claw, _ = [objects[n] for n in prior.chain('Fire')]
    cyl = stage.cylinder_between
    plate = stage.box_vertices((0, 0, .006), (.080, .116, .014)), stage.BOX_FACES
    spans = [build(shoe, [('plate', 0, plate), ('boss', 1, cyl(.010*Z, .027*Z, .034, .031, 24)),
        *[(f'stud{i}', 0, cyl((0,y,.011), (0,y,.020), .008, .007, 12)) for i,y in enumerate((-.044,.044))]])]
    spans.append(build(arm, [('cuff', 1, cyl(0*Z, .010*Z, .033, .030, 24)),
                             ('taper', 0, cyl(.005*Z, .042*Z, .026, .016, 24))]))
    v, f = stage.torus_around_y(.105, .012, -.195)
    setting = [('collar', 0, ([(p.x,-p.z,p.y) for p in v], f)),
               ('hub', 1, cyl(-.211*Z, -.196*Z, .035, .032, 32))]
    for i in range(4):
        a = radians(45 + i*90)
        radial = Vector((cos(a), sin(a), 0))
        setting.append((f'spoke{i}', 1, cyl(.028*radial-.203*Z, .105*radial-.195*Z, .008, .006, 12)))
        setting.append((f'claw{i}', 0, finger(Vector((cos(i*tau/4), sin(i*tau/4), 0)))))
    spans.append(build(claw, setting))
    return [shoe.data, arm.data, claw.data], spans


def position(objects, element, meshes):
    ring, shoe, arm, claw, shell = [objects[n] for n in prior.chain(element)]
    origin = ring.matrix_world.translation
    axis = ring.matrix_world.col[2].xyz.normalized()
    delta = shell.matrix_world.translation - origin
    if axis.dot(delta) < 0:
        axis.negate()
    radial = (delta - axis * delta.dot(axis)).normalized()
    basis = Matrix((radial, axis.cross(radial), axis)).transposed().to_4x4()
    seat = origin + radial * 1.370
    center = seat + axis * OFFSET
    pivot = shell.parent
    pivot.matrix_world = Matrix.Translation(center)
    pivot['measured_radius_from_globe_center_m'] = (center-origin).length
    pivot['ring_plane_offset_m'] = OFFSET
    for obj in [pivot, *pivot.children]:
        if 'center_world_m' in obj:
            obj['center_world_m'] = list(center)
    bpy.context.view_layer.update()
    for obj, mesh, height in zip((shoe, arm, claw), meshes, (.0428, .066, OFFSET)):
        obj.data = mesh
        # Each fixed elemental pivot carries the entire fitting, shell and core.
        obj.parent = pivot
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = pivot.matrix_world.inverted() @ Matrix.Translation(seat + axis*height) @ basis
    shoe['ring_face_world_y'] = (seat + axis*.0428).y
    shoe['clamp_plate_m'] = [.080, .116, .014]
    arm['root_world_m'] = list(seat + axis*.066)
    arm['end_world_m'] = list(seat + axis*.108)
    arm['arm_length_m'] = .042
    claw['setting_axis_world'] = list(-axis)
    del claw['claw_tip_clearance_m'], claw['clamp_clearance_m']
    bpy.context.view_layer.update()


def joints(objects, element, spans):
    ring, shoe, arm, claw, shell = [objects[n] for n in prior.chain(element)]
    trees = {}
    for obj, groups in zip((ring, shoe, arm, claw, shell), [{'band': None}, *spans, {'glass': None}]):
        verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        obj.data.calc_loop_triangles()
        for label, span in groups.items():
            faces = [tuple(t.vertices) for t in obj.data.loop_triangles if not span or t.vertices[0] in span]
            trees[label] = BVHTree.FromPolygons(verts, faces, all_triangles=True)
    expected = ['band:plate', 'plate:boss', 'plate:stud0', 'plate:stud1', 'boss:cuff', 'cuff:taper', 'taper:hub']
    for i in range(4):
        expected.extend([f'hub:spoke{i}', f'collar:spoke{i}', f'collar:claw{i}', f'claw{i}:glass'])
    hits = {f'{a}:{b}': len(pairs) for a,b in combinations(trees, 2) if (pairs := trees[a].overlap(trees[b]))}
    assert set(hits) == set(expected), (element, set(hits) ^ set(expected))
    return hits


def main():
    global stage
    assert base.sha256(base.SOURCE) == base.DIGEST
    bpy.ops.wm.open_mainfile(filepath=str(base.SOURCE), load_ui=False)
    import build_meridian_nexus_stage5 as stage
    objects = bpy.context.scene.objects
    meshes, spans = prototype(objects)
    checks = {}
    for element in prior.ELEMENTS:
        position(objects, element, meshes)
        checks[element] = joints(objects, element, spans)
    assert all(m.users == 4 for m in meshes)
    bpy.context.preferences.filepaths.save_version = 0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE), compress=True)
    # Reopen editable file through frozen Stage 6 exporter; shader reduction stays in memory only.
    base.SOURCE, base.DIGEST, base.GLB, base.REVIEW = SOURCE, base.sha256(SOURCE), GLB, REVIEW
    base.main()
    after, points, updated = prior.measure(GLB)
    _, original, transforms = prior.geometry(prior.GLB)
    changed = sorted(n for n in original if original[n] != points[n])
    assert len(changed) == 20 and all('| Element |' in n for n in changed)
    assert all(updated[n] == t for n,t in transforms.items() if '| Element |' not in n)
    trees, _, _ = prior.geometry(GLB)
    rows = []
    for e,r in after.items():
        print(e, [p['triangle_pairs'] for p in r['contacts']], r['non_chain_crossings'])
        assert not r['non_chain_crossings'] and all(p['triangle_pairs'] for p in r['contacts'])
        ring, shoe, arm, claw, shell = prior.chain(e)
        center = Matrix(updated[shell]['world']).translation
        radius = max((p-center).length for p in points[shell])
        assert abs(radius-.19) < 1e-6
        r['joint_triangle_pairs_blender'] = checks[e]
        r['center_y_up_m'] = list(center)
        r['diameter_m'] = 2*radius
        gaps = {n: trees[n].find_nearest(center)[3]-radius for n in trees if '| Element |' not in n}
        r['shell_to_structure_lower_m'] = min(gaps.values())
        assert r['shell_to_structure_lower_m'] > 0
        rows.append(f"| {e} | {', '.join(f'{v:.6f}' for v in center)} | {min(gaps.values())*1000:.2f} | {r['core_clearance_lower_m']*1000:.2f} | {len(checks[e])} |")
    evidence = dict(before_sha256=base.sha256(prior.GLB), after_sha256=base.sha256(GLB), changed=changed,
                    shared_meshes=[bpy.context.scene.objects[n].data.name for n in prior.chain('Fire')[1:4]],
                    materials=[m.name for m in bpy.context.scene.objects[prior.chain('Fire')[1]].data.materials],
                    dimensions_mm=dict(plate=[80,116,14], arm=42, taper_diameters=[52,32], collar_major=210,
                                       collar_section=24, claws=4, claw_diameters=[18,9], shell=380), after=after)
    (REVIEW/'mounts.json').write_text(json.dumps(evidence, indent=2)+'\n')
    (REVIEW/'mounts.md').write_text('''# Stage 6.1 final — static mount checks

Four instances of each linked mesh in Blender. Antique brass and aged bronze, same dimensions throughout (mm): Prime radius 1370, normal offset ±314, plate 80 × 116 × 14 seated 1 into rail, arm 42 including cuff, taper Ø52–32, collar Ø210 centreline / Ø24 section, four continuous claws Ø18–9 with inward grip, shell Ø380. Each core translates with its shell; Prime and moving pivots unchanged.

| Element | GLB centre XYZ (Y up, m) | Shell–structure min bound (mm) | Core–glass min bound (mm) | Verified joints |
|---|---|---:|---:|---:|
''' + '\n'.join(rows) + '''

Blender: all component pairs checked for triangle crossings. Only listed joints meet, including each spoke at both ends and each claw at collar and glass. GLB: all four node interfaces per mount connected, no non-chain crossings against exported scene. Bounds subtract enclosing sphere radius from nearest triangle distance. Static pose only; see mounts.json for individual witnesses.
''')
    print('STAGE6.1 FINAL PASS')


if __name__ == '__main__':
    main()
