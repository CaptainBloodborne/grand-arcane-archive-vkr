#!/usr/bin/env python3
"""Add bookshelf-context measurements to measurements.json.

Reads the tome measurements and the read-only Meridian bookshelf source. It
does not save or modify either blend file.
"""
from __future__ import annotations

from pathlib import Path
import json
import os

import bpy
from mathutils import Vector

PROJECT = str(Path(__file__).resolve().parent)
MEASUREMENTS = os.path.join(PROJECT, "measurements.json")
SHELF = (str(Path(__file__).resolve().parents[3]) + "/source/architecture/"
         "functional_bookshelf_v2/finished/meridian_bookshelf.blend")

with open(MEASUREMENTS) as f:
    data = json.load(f)

bpy.ops.wm.open_mainfile(filepath=SHELF)


def bbox_world(name: str):
    o = bpy.data.objects[name]
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(c[i] for c in corners) for i in range(3)))
    hi = Vector((max(c[i] for c in corners) for i in range(3)))
    return lo, hi


# Middle row uses liner 1.1 (centre bay). It is the clean 0.70 x 0.46 opening.
liner_lo, liner_hi = bbox_world("Teal fitted liner 1.1")
muntin_lo, muntin_hi = bbox_world("Muntin 1")
bay_w = liner_hi.x - liner_lo.x
bay_h = liner_hi.z - liner_lo.z
clear_depth = liner_lo.y - muntin_lo.y  # front frame plane to back-liner front face
bay_front_y = muntin_lo.y
bay_back_y = liner_lo.y

# Top row for the taller 0.48 m opening.
top_liner_lo, top_liner_hi = bbox_world("Teal fitted liner 2.1")
top_h = top_liner_hi.z - top_liner_lo.z

# Swap X/Y for spine-out storage; protrusions travel with their faces.
dims = data["overall_dims_m"]
face_out = {"width": dims[0], "depth": dims[1], "height": dims[2]}
spine_out = {"width": dims[1], "depth": dims[0], "height": dims[2]}

height = dims[2]
cover_h = 0.46
cover_h_top = top_h
tripo_h = 0.25

report = {
    "bookshelf_source": SHELF,
    "compartment_middle_m": {
        "width": round(bay_w, 4),
        "height": round(bay_h, 4),
        "clear_depth": round(clear_depth, 4),
        "front_opening_y": round(bay_front_y, 4),
        "back_liner_front_y": round(bay_back_y, 4),
    },
    "compartment_top_m": {"height": round(cover_h_top, 4)},
    "height_ratio_pct": {
        "middle_row_0_46m": round(height / cover_h * 100, 2),
        "top_row_0_48m": round(height / cover_h_top * 100, 2),
        "existing_tripo_0_46m": round(tripo_h / cover_h * 100, 2),
        "existing_tripo_0_48m": round(tripo_h / cover_h_top * 100, 2),
    },
    "clearances_m": {
        "face_out": {
            "width_total": round(bay_w - face_out["width"], 4),
            "width_per_side": round((bay_w - face_out["width"]) / 2, 4),
            "height_total": round(cover_h - height, 4),
            "height_top_row": round(cover_h_top - height, 4),
            "depth_total": round(clear_depth - face_out["depth"], 4),
        },
        "spine_out": {
            "width_total": round(bay_w - spine_out["width"], 4),
            "width_per_side": round((bay_w - spine_out["width"]) / 2, 4),
            "height_total": round(cover_h - height, 4),
            "height_top_row": round(cover_h_top - height, 4),
            "depth_total": round(clear_depth - spine_out["depth"], 4),
        },
    },
    "orientation_dims_m": {
        "face_out_wdh": [round(face_out["width"], 4), round(face_out["depth"], 4), round(height, 4)],
        "spine_out_wdh": [round(spine_out["width"], 4), round(spine_out["depth"], 4), round(height, 4)],
    },
    "notes": (
        "Clear depth is the middle-row opening: front frame plane y=-0.42 to "
        "back liner front y=-0.14. Spine-out depth uses the full 0.2474 m cover "
        "width including the 2.36 mm spine-emblem relief; its critical depth "
        "margin is ~32.6 mm. Face-out depth includes the 5.13 mm cover-badge relief."
    ),
}

data["context"] = report
with open(MEASUREMENTS, "w") as f:
    json.dump(data, f, indent=2)
print(json.dumps(report, indent=2))
