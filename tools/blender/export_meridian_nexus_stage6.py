"""blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6.py"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_meridian_nexus_stage3 import ROOT, parse_glb, sha256

SOURCE = ROOT / 'assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend'
DIGEST = '139b89f87968f150e3166fe5e296664c89051354dd0ef04a57c57c4e9ea6f658'
GLB = ROOT / 'staging/environment/nexus/stage6/meridian_nexus_stage6.glb'
REVIEW = ROOT / 'docs/reviews/environment/stage6'
Y_UP = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))).to_4x4()


def record(obj, world):
    basis = world.to_3x3()
    row = dict(name=obj.name, parent=obj.parent.name if obj.parent else None,
               origin=list(world.translation), basis=[list(v) for v in basis.col],
               materials=[], triangles=0)
    if obj.type == 'EMPTY' or 'roller wheel' in obj.name:
        # Blender local +Z becomes glTF local +Y, including tilted pivots.
        row['axis'] = list(basis.col[1].normalized())
    if obj.type == 'MESH':
        assert not obj.modifiers and obj.data.uv_layers, obj.name
        obj.data.calc_loop_triangles()
        row['triangles'] = len(obj.data.loop_triangles)
        used = {p.material_index for p in obj.data.polygons}
        row['source_slots'] = [s.name for s in obj.material_slots]
        row['materials'] = [s.name for i, s in enumerate(obj.material_slots) if i in used]
    return row


def verify(doc, records, worlds):
    assert len(doc['scenes']) == 1 and len(doc['nodes']) == len(records) == 97
    assert not any(doc.get(k) for k in ('images', 'textures', 'animations', 'cameras'))
    assert 'KHR_lights_punctual' not in doc.get('extensionsUsed', [])
    seen = set()

    def visit(index, parent=None, transform=Matrix.Identity(4)):
        node = doc['nodes'][index]
        name = node['name']
        row = records[name]
        assert name not in seen and row['parent'] == parent, name
        seen.add(name)
        x, y, z, w = node.get('rotation', (0, 0, 0, 1))
        local = Matrix.LocRotScale(node.get('translation'), Quaternion((w, x, y, z)), node.get('scale'))
        actual = transform @ local
        assert max(abs(v) for col in (actual - worlds[name]).col for v in col) < 2e-6, name
        slots = []
        triangles = 0
        if 'mesh' in node:
            for prim in doc['meshes'][node['mesh']]['primitives']:
                assert {'POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0'} <= prim['attributes'].keys(), name
                slots.append(doc['materials'][prim['material']]['name'])
                triangles += doc['accessors'][prim['indices']]['count'] // 3
        assert slots == row['materials'], (name, slots, row['materials'])
        assert triangles == row['triangles'], (name, triangles, row['triangles'])
        for child in node.get('children', []):
            visit(child, name, actual)

    for root in doc['scenes'][0]['nodes']:
        visit(root)
    assert seen == records.keys()


def main():
    assert sha256(SOURCE) == DIGEST
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
    scene = bpy.context.scene
    assert scene.name == 'Meridian Nexus | Review'
    scene.name = 'Meridian Nexus | Stage 6'
    objects = []
    for name in ('Foundation | origin', 'Pedestal | origin', 'Armillary | origin'):
        root = scene.objects[name]
        objects.extend([root, *root.children_recursive])
    worlds = {o.name: Y_UP @ o.matrix_world @ Y_UP.transposed() for o in objects}
    records = {o.name: record(o, worlds[o.name]) for o in objects}
    materials = {s.material for o in objects for s in o.material_slots}
    energy = {m.name: dict(rgb=list(m['emission_color']), strength=m['emission_strength'])
              for m in materials if m.get('active_emission')}
    assert len(energy) == 19
    for mat in materials:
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
    assert 'FINISHED' in result and sha256(SOURCE) == DIGEST
    doc = parse_glb(GLB)
    verify(doc, records, worlds)
    summary = dict(path=str(GLB.relative_to(ROOT)), sha256=sha256(GLB), bytes=GLB.stat().st_size,
                   node_count=len(doc['nodes']), mesh_count=len(doc['meshes']),
                   material_count=len(doc['materials']), primitive_count=sum(len(m['primitives']) for m in doc['meshes']),
                   triangle_count=sum(r['triangles'] for r in records.values()))
    report = dict(source=str(SOURCE.relative_to(ROOT)), source_sha256=DIGEST, export=summary,
                  objects=list(records.values()))
    REVIEW.mkdir(parents=True, exist_ok=True)
    (REVIEW / 'energy.json').write_text(json.dumps(energy, indent=2, sort_keys=True) + '\n')
    (REVIEW / 'export.json').write_text(json.dumps(report, indent=2) + '\n')
    print('STAGE6 EXPORT PASS', summary)


if __name__ == '__main__':
    main()
