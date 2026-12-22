"""Read-only Blender CLI check: -b SOURCE --python-exit-code 1 -P THIS_FILE.
Frozen Stage 5 revision 1 prints dry-run results only. Final writes clearance.json.
"""
import hashlib
import json
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/source/architecture/meridian_nexus'
BASE = 'meridian_nexus_stage5_revision1.blend'
FINAL = 'meridian_nexus_stage6_1_final.blend'
ARM = '03 | Armillary mechanism (Stage 5)'
PIVOTS = ('MN5 | Pivot | Oblique ring', 'MN5 | Pivot | Ecliptic ring', 'GlobePivot')
# check_meridian_nexus_stage5_revision1_motion.py: shell/core, shoe/arm, globe spindle.
LIMITS = {'body': .010, 'mount': .005, 'trunnion': .0035, 'other': 0.0}
PAD = .00001


def geometry(obj, graph):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        faces = [tuple(t.vertices) for t in mesh.loop_triangles]
        if not faces or not all(math.isfinite(x) for v in vertices for x in v):
            raise ValueError(obj.name)
        return vertices, faces
    finally:
        evaluated.to_mesh_clear()


def bounds(points):
    # Project onto unit direction of triangle centroid. Minimum projection
    # bounds radius below everywhere by linearity; convex norm peaks at vertex.
    x, y, z = zip(*points)
    a, b = sum(x), sum(y)
    length = math.hypot(a, b)
    low = max(0, min(a*u + b*v for u, v, _ in points) / length) if length else 0
    return low, max(map(math.hypot, x, y)), min(z), max(z)


def boxes(mesh, inverse):
    vertices, faces = mesh
    local = [tuple(inverse @ v) for v in vertices]
    return [bounds([local[i] for i in face]) for face in faces]


def envelope(rectangles):
    lo, hi, bottom, top = zip(*rectangles)
    return min(lo), max(hi), min(bottom), max(top)


def gap(a, b):
    return max(0, a[0] - b[1], b[0] - a[1])


def distance(a, b):
    # Cylindrical projection cannot increase Euclidean distance. Rotation
    # changes azimuth only, so this bound holds for every angle at once.
    return math.hypot(gap(a, b), gap(a[2:], b[2:]))


def sphere(rect):
    lo, hi, bottom, top = rect
    return math.hypot(lo, max(0, bottom, -top)), math.hypot(hi, max(abs(bottom), abs(top)))


def criterion(pivot, name):
    if pivot == 'GlobePivot':
        return 'trunnion' if name.endswith(' trunnion') else 'other'
    if name.endswith((' containment shell', ' elemental core')):
        return 'body'
    return 'mount' if name.endswith((' mount arm', ' mount shoe')) else 'other'


def main():
    path = Path(bpy.data.filepath).resolve()
    if path.parent != SOURCE or path.name not in (BASE, FINAL):
        raise ValueError(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if path.name == BASE and digest != '139b89f87968f150e3166fe5e296664c89051354dd0ef04a57c57c4e9ea6f658':
        raise ValueError('Not frozen Stage 5 revision 1')
    graph = bpy.context.evaluated_depsgraph_get()
    pivots = [bpy.data.objects[n] for n in PIVOTS]
    movers = {p.name: {o.name for o in p.children_recursive if o.type == 'MESH'} for p in pivots}
    moving = set.union(*movers.values())
    fixed = {o.name for o in bpy.data.collections[ARM].all_objects if o.type == 'MESH'} - moving
    required = {'MN5 | Support | ' + part for part in ('Pedestal bearing adapter', 'Central tapered column',
                'Bearing yoke', 'Lower polar bearing', 'South polar seat', 'North polar seat', 'Upper bearing bridge')}
    for side in ('North', 'South'):
        required.add('MN5 | Spindle | ' + side + ' trunnion')
    for element in ('Fire', 'Frost', 'Nature', 'Arcane'):
        for prefix, parts in [('MN5', ('mount shoe', 'mount arm', 'claw setting')),
                              ('MN5R', ('containment shell', 'elemental core'))]:
            required.update(f'{prefix} | Element | {element} {part}' for part in parts)
    for ring in ('Oblique', 'Ecliptic'):
        required.update(f'MN5 | Guide | {ring} roller {part}' for part in ('brackets', 'wheel A', 'wheel B'))
        if movers[f'MN5 | Pivot | {ring} ring'] != {f'MN5 | Ring | {ring} {part}' for part in ('band', 'graduations', 'face keys')}:
            raise ValueError(movers)
    required.update('MN5 | Ring | Prime ' + part for part in ('band', 'graduations', 'face keys', 'outer keys'))
    if required - fixed or len(moving) != 10 or len(movers['GlobePivot']) != 4:
        raise ValueError((required - fixed, movers))
    meshes = {n: geometry(bpy.data.objects[n], graph) for n in moving | fixed}
    results, failures, shells = {}, [], {}
    for p in pivots:
        matrix = p.matrix_world
        basis = matrix.to_3x3()
        gram = basis.transposed() @ basis
        if max(abs(gram[i][j] - int(i == j)) for i in range(3) for j in range(3)) > 2e-6:
            raise ValueError('Non-rigid pivot: ' + p.name)
        inverse = matrix.inverted()
        parts = {n: boxes(meshes[n], inverse) for n in sorted(movers[p.name])}
        sweep = {n: envelope(faces) for n, faces in parts.items()}
        ranges = [sphere(face) for faces in parts.values() for face in faces]
        shells[p.name] = min(r[0] for r in ranges), max(r[1] for r in ranges)
        rows = {}
        for name in sorted(fixed):
            target = boxes(meshes[name], inverse)
            cylindrical = min(distance(rect, face) for rect in sweep.values() for face in target)
            radial = min(gap(shells[p.name], sphere(face)) for face in target)
            value = max(cylindrical, radial) - PAD
            key = criterion(p.name, name)
            rows[name] = value
            if value <= LIMITS[key]:
                failures.append([p.name, name, value, key])
        minima = {}
        results[p.name] = {'swept_r_min_max_z_min_max_m': sweep, 'sphere_radius_range_m': shells[p.name],
                           'minimum_by_class_m': minima, 'fixed_lower_bounds_m': rows}
        for key in LIMITS:
            candidates = [(v, n) for n, v in rows.items() if criterion(p.name, n) == key]
            if candidates:
                minima[key] = min(candidates)
                print(p.name, key, minima[key])
    pairs = {}
    for i, p in enumerate(pivots):
        for q in pivots[:i]:
            offset = (p.matrix_world.translation - q.matrix_world.translation).length
            value = gap(shells[p.name], shells[q.name]) - offset - PAD
            pairs[p.name + ' vs ' + q.name] = value
            if value <= 0:
                failures.append([p.name, q.name, value])
    report = {'source': path.name, 'sha256': digest, 'blender': bpy.app.version_string,
              'method': 'Independent rigid local Z spins 0–360 degrees. Evaluated moving mesh annular cylinders vs fixed triangle r,z intervals; concentric spherical shells minus center offset between rotors. Triangle radius bounded by centroid-direction projection and max vertex norm.',
              'scope': 'Stage 5 armillary and globe. No fixed-fixed or same-rotor tests: intentional seats, static mount continuity and unrelated baseline contacts outside motion check. Nonpositive bound is inconclusive, not proof of collision.',
              'numerical_margin_m': PAD, 'stage5_limits_m': LIMITS, 'rotors': results,
              'independent_rotor_lower_bounds_m': pairs, 'uncertified': failures, 'pass': not failures}
    if path.name == FINAL:
        output = ROOT / 'docs/reviews/environment/stage6_1/final/clearance.json'
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print('Independent spins', pairs)
    if failures:
        raise RuntimeError(failures)
    print('CLEARANCE PASS', path.name, len(fixed), 'fixed meshes', 'dry run' if path.name == BASE else output)


main()
