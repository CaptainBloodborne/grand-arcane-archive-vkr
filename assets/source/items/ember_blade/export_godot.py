"""Export approved ember_blade_shape.blend (read-only) to Godot GLB."""

import hashlib
import json
import pathlib
import struct

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[4]
SRC = ROOT / "assets/source/items/ember_blade/ember_blade_shape.blend"
GLB = ROOT / "staging/items/ember_blade/ember_blade.glb"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_glb_json(path: pathlib.Path) -> dict:
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2 and length == len(data)
    chunk_len, chunk_type = struct.unpack_from("<II", data, 12)
    assert chunk_type == 0x4E4F534A  # JSON
    return json.loads(data[20 : 20 + chunk_len].decode("utf-8"))


def main() -> None:
    src_hash = sha256(SRC)
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    root = bpy.data.objects["EB_Root"]
    export_objs = [root, *root.children_recursive]
    meshes = [o for o in export_objs if o.type == "MESH"]
    assert len(meshes) == 16, f"Expected 16 meshes, got {len(meshes)}"

    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_objs:
        obj.hide_set(False)
        obj.select_set(True)

    GLB.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(GLB),
        export_format="GLB",
        use_selection=True,
        use_active_scene=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_materials="EXPORT",
        export_extras=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_unused_images=False,
        export_unused_textures=False,
    )
    assert "FINISHED" in result, f"Export failed: {result}"
    assert sha256(SRC) == src_hash, "Source blend hash changed"

    doc = parse_glb_json(GLB)
    pos_mins = [a["min"] for a in doc["accessors"] if a["type"] == "VEC3" and "min" in a and a.get("count", 0) > 0]
    pos_maxs = [a["max"] for a in doc["accessors"] if a["type"] == "VEC3" and "max" in a and a.get("count", 0) > 0]
    # Position accessors are referenced by primitives' attributes["POSITION"]
    pos_ids = {p["attributes"]["POSITION"] for m in doc["meshes"] for p in m["primitives"]}
    mins = [min(doc["accessors"][i]["min"][k] for i in pos_ids) for k in range(3)]
    maxs = [max(doc["accessors"][i]["max"][k] for i in pos_ids) for k in range(3)]
    size = [round(maxs[k] - mins[k], 6) for k in range(3)]
    center = [round(0.5 * (mins[k] + maxs[k]), 6) for k in range(3)]

    summary = {
        "glb": str(GLB.relative_to(ROOT)),
        "bytes": GLB.stat().st_size,
        "sha256": sha256(GLB),
        "source_sha256": src_hash,
        "nodes": len(doc.get("nodes", [])),
        "meshes": len(doc.get("meshes", [])),
        "materials": len(doc.get("materials", [])),
        "images": len(doc.get("images", [])),
        "cameras": len(doc.get("cameras", [])),
        "animations": len(doc.get("animations", [])),
        "bounds_size_xyz_m": size,
        "bounds_center_xyz_m": center,
    }
    assert summary["nodes"] == 17 and summary["meshes"] == 16 and summary["materials"] == 6
    assert summary["images"] == 0 and summary["cameras"] == 0 and summary["animations"] == 0
    assert abs(size[1] - 0.55) <= 0.0005 and max(abs(c) for c in center) <= 0.0001
    print("EMBER_BLADE_GLB_EXPORT_PASS", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
