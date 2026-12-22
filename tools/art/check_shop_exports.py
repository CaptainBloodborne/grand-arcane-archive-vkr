"""Run: python3 tools/art/check_shop_exports.py"""
import json
import struct
from pathlib import Path

root = Path(__file__).resolve().parents[2]
for asset, surface_count in [('apothecary_cabinet', 5), ('celestial_globe', 2)]:
    folder = root / ('staging/containers/shared' if asset == 'apothecary_cabinet' else 'staging/environment/shop') / asset
    raw = (folder / f'{asset}.glb').read_bytes()
    magic, version, length = struct.unpack_from('<4sII', raw)
    assert magic == b'glTF' and version == 2 and length == len(raw)
    json_length, kind = struct.unpack_from('<II', raw, 12)
    assert kind == 0x4E4F534A
    doc = json.loads(raw[20:20 + json_length])
    assert len(doc['meshes']) == 1
    assert len(doc['meshes'][0]['primitives']) == surface_count
    assert not doc.get('cameras')
    assert all('uri' not in image for image in doc.get('images', []))
    assert not any('Raw' in node.get('name', '') or node.get('name') == 'Cube' for node in doc['nodes'])
    audit = json.loads((folder / 'geometry_audit.json').read_text())
    assert audit['degenerate_faces'] == 0
    if asset == 'celestial_globe':
        assert abs(audit['dimensions_m'][2] - .45) < 1e-6
        assert audit['protected_vertices_unchanged_except_scale'] > 0
    else:
        assert audit['source_mesh_objects'] == 87, 'Crown backing missing'
        assert audit['nonmanifold_edges'] == 0
    print(f'{asset}: GLB checks passed, {len(raw):,} bytes; engine review pending')
