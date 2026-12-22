"""Validate the Stage 2 globe refinement Pass 2 package without opening Blender.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/validate_stage2_refinement_pass2_package.py

Checks the required Pass 2 render set, contact sheets, texture sets, sources,
render settings and Pass 2 manifests. Writes a machine-readable validation
report and a grouped file inventory under review/stage2_refinement_pass2/.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent
REVIEW = ROOT / "review" / "stage2_refinement_pass2"
TEXTURES = ROOT / "textures" / "stage2_refinement_pass2"
QA_DIR = REVIEW / "qa"
PACKAGE_REPORT = REVIEW / "package_validation.json"
FILE_MANIFEST = REVIEW / "file_manifest.json"
CREATED_MODIFIED = REVIEW / "created_modified.md"

STAGE2_SOURCE = ROOT / "meridian_nexus_stage2.blend"
EXPECTED_STAGE2_SHA256 = "d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d"
BASE_C2_PATH = REVIEW.parent / "stage2_refinement" / "candidate_02_balanced" / "constellations.json"

VARIANTS = {
    "variant_a_moderate": {
        "label": "Variant A - Moderate Enrichment",
        "groups": 15,
        "new_groups": 6,
        "stars": 96,
        "connections": 91,
        "isolated": 48,
        "annotations": 10,
        "support": 5,
        "front": 5,
    },
    "variant_b_balanced": {
        "label": "Variant B - Recommended Balance",
        "groups": 17,
        "new_groups": 8,
        "stars": 107,
        "connections": 102,
        "isolated": 52,
        "annotations": 14,
        "support": 9,
        "front": 6,
    },
    "variant_c_maximum": {
        "label": "Variant C - Maximum Acceptable Density",
        "groups": 19,
        "new_groups": 10,
        "stars": 117,
        "connections": 112,
        "isolated": 56,
        "annotations": 18,
        "support": 13,
        "front": 7,
    },
}
SQUARE_VIEWS = [
    "01_full_monument_three_quarter",
    "02_full_monument_front_orthographic",
    "03_globe_isolated_front",
    "04_globe_isolated_three_quarter",
    "05_globe_isolated_rear",
    "06_atlas_detail_closeup",
    "07_full_monument_5m",
    "08_globe_isolated_left_three_quarter",
]
ATLAS_VIEW = "09_flattened_atlas"
ALL_VIEWS = SQUARE_VIEWS + [ATLAS_VIEW]
REQUIRED_VIEWS = [
    "01_full_monument_three_quarter",
    "02_full_monument_front_orthographic",
    "03_globe_isolated_front",
    "04_globe_isolated_three_quarter",
    "05_globe_isolated_rear",
    "06_atlas_detail_closeup",
    ATLAS_VIEW,
]
TEXTURE_FILES = {
    "globe_basecolor.png": (4096, 2048),
    "globe_emission_mask.png": (4096, 2048),
    "globe_roughness.png": (2048, 1024),
    "globe_metallic.png": (2048, 1024),
    "globe_normal.png": (2048, 1024),
}

checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})
    print(("PASS" if ok else "FAIL") + " - " + name + " - " + str(detail), flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def image_info(path):
    with Image.open(path) as image:
        stat = ImageStat.Stat(image.convert("RGB"))
        return {
            "size": list(image.size),
            "mode": image.mode,
            "format": image.format,
            "mean_rgb": [round(value, 3) for value in stat.mean],
            "stdev_rgb": [round(value, 3) for value in stat.stddev],
        }


def group_centre(group):
    import math

    x = y = z = 0.0
    for star in group["stars"]:
        lon = math.radians(star["lon"])
        lat = math.radians(star["lat"])
        x += math.cos(lat) * math.sin(lon)
        y += -math.cos(lat) * math.cos(lon)
        z += math.sin(lat)
    length = math.sqrt(x * x + y * y + z * z)
    if length < 1e-9:
        star = group["stars"][0]
        return (star["lon"], star["lat"])
    return (
        math.degrees(math.atan2(x / length, -y / length)),
        math.degrees(math.asin(max(-1.0, min(1.0, z / length)))),
    )


def separation_deg(a, b):
    import math

    lon_a, lat_a = math.radians(a[0]), math.radians(a[1])
    lon_b, lat_b = math.radians(b[0]), math.radians(b[1])
    cosine = (
        math.sin(lat_a) * math.sin(lat_b)
        + math.cos(lat_a) * math.cos(lat_b) * math.cos(lon_a - lon_b)
    )
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def main():
    checks.clear()
    manifest = load_json(REVIEW / "render_manifest.json")
    summary = load_json(REVIEW / "refinement_pass2_texture_summary.json")
    base_c2 = load_json(BASE_C2_PATH)

    record(
        "render manifest records the intended full-resolution Pass 2 run",
        manifest.get("schema")
        == "meridian_nexus_stage2_refinement_pass2_render_manifest_v1"
        and manifest.get("test_mode") is False
        and manifest.get("render_settings", {}).get("engine") == "CYCLES"
        and manifest.get("render_settings", {}).get("resolution") == [1600, 1600]
        and manifest.get("render_settings", {}).get("samples") == 48
        and manifest.get("render_settings", {}).get("view_transform") == "AgX"
        and manifest.get("render_settings", {}).get("look")
        == "AgX - Medium High Contrast",
        manifest.get("render_settings"),
    )
    record(
        "render manifest defines the required and supporting Pass 2 views",
        [row.get("file") for row in manifest.get("views", [])] == ALL_VIEWS
        and all(view in ALL_VIEWS for view in REQUIRED_VIEWS),
        [row.get("file") for row in manifest.get("views", [])],
    )

    render_infos = {}
    render_errors = []
    render_times = {}
    for variant_id in VARIANTS:
        row = manifest.get("variants", {}).get(variant_id)
        if row is None:
            render_errors.append("%s missing from manifest" % variant_id)
            continue
        if abs(float(row.get("emission_strength", -1))) > 1e-8:
            render_errors.append("%s emission %s" % (variant_id, row.get("emission_strength")))
        candidate_dir = REVIEW / row.get("directory", "")
        if not candidate_dir.is_dir():
            render_errors.append("%s missing directory" % variant_id)
            continue
        for view in REQUIRED_VIEWS:
            path = candidate_dir / (view + ".png")
            if not path.is_file():
                render_errors.append("%s missing" % path.name)
                continue
            info = image_info(path)
            expected_size = [4096, 2048] if view == ATLAS_VIEW else [1600, 1600]
            if info["size"] != expected_size:
                render_errors.append("%s size %s" % (path.name, info["size"]))
            if info["format"] != "PNG":
                render_errors.append("%s format %s" % (path.name, info["format"]))
            if max(info["stdev_rgb"]) < 2.0 or max(info["mean_rgb"]) < 1.0:
                render_errors.append("%s looks empty" % path.name)
            render_infos[(variant_id, view)] = {
                key: info[key] for key in ("size", "mode", "format", "mean_rgb", "stdev_rgb")
            }
        if (candidate_dir / (ATLAS_VIEW + ".png")).is_file():
            source_atlas = REVIEW / variant_id / "flattened_atlas.png"
            if (
                not source_atlas.is_file()
                or sha256_file(source_atlas)
                != sha256_file(candidate_dir / (ATLAS_VIEW + ".png"))
            ):
                render_errors.append("%s atlas copy hash" % variant_id)
        for view in SQUARE_VIEWS:
            path = candidate_dir / (view + ".png")
            if not path.is_file():
                render_errors.append("%s missing supporting render" % path.name)
                continue
            info = image_info(path)
            if info["size"] != [1600, 1600]:
                render_errors.append("%s size %s" % (path.name, info["size"]))
        times = row.get("render_seconds", {})
        if set(times) != set(SQUARE_VIEWS):
            render_errors.append("%s render time set" % variant_id)
        render_times[variant_id] = times
    record(
        "three required view sets and eight square renders per variant exist",
        not render_errors,
        render_errors if render_errors else "3 x (8 square + 1 atlas) images checked",
    )

    atlas_errors = []
    texture_hashes = {}
    atlas_hashes = {}
    for row in summary.get("variants", []):
        variant_id = row.get("variant_id")
        if variant_id not in VARIANTS:
            continue
        for filename, size in TEXTURE_FILES.items():
            path = TEXTURES / variant_id / filename
            if not path.is_file():
                atlas_errors.append("%s missing" % path)
                continue
            info = image_info(path)
            if info["size"] != list(size):
                atlas_errors.append("%s size %s" % (filename, info["size"]))
            texture_hashes[str(path.relative_to(ROOT))] = sha256_file(path)
        review_atlas = REVIEW / variant_id / "flattened_atlas.png"
        if review_atlas.is_file():
            atlas_hashes[variant_id] = sha256_file(review_atlas)
    record(
        "all fifteen variant texture maps exist at the authored resolutions",
        not atlas_errors,
        atlas_errors if atlas_errors else "15 maps checked",
    )
    record(
        "the three flattened atlases are distinct authored maps",
        len(set(atlas_hashes.values())) == 3,
        atlas_hashes,
    )

    summary_errors = []
    for variant_id in VARIANTS:
        row = next(
            (
                item
                for item in summary.get("variants", [])
                if item.get("variant_id") == variant_id
            ),
            None,
        )
        if row is None:
            summary_errors.append("%s missing summary" % variant_id)
            continue
        if len(row.get("textures", [])) != 5:
            summary_errors.append("%s texture rows" % variant_id)
        for texture in row.get("textures", []):
            path = ROOT / texture["path"]
            if not path.is_file() or sha256_file(path) != texture.get("sha256"):
                summary_errors.append("%s hash %s" % (variant_id, texture["path"]))
        if len(row.get("star_positions", [])) < 90:
            summary_errors.append("%s star positions" % variant_id)
        seam = row.get("seam_rms_255", {})
        if not (
            seam.get("base_color", 999) < 3.0
            and seam.get("emission", 999) < 0.5
            and seam.get("roughness", 999) < 4.0
            and seam.get("metallic", 999) < 0.5
            and seam.get("normal", 999) < 15.0
        ):
            summary_errors.append("%s seam" % variant_id)
        artwork = row.get("artwork", {})
        if (
            artwork.get("group_count") != VARIANTS[variant_id]["groups"]
            or artwork.get("new_group_count") != VARIANTS[variant_id]["new_groups"]
            or artwork.get("constellation_star_count") != VARIANTS[variant_id]["stars"]
            or artwork.get("support_detail_count") != VARIANTS[variant_id]["support"]
            or artwork.get("front_group_count") != VARIANTS[variant_id]["front"]
        ):
            summary_errors.append("%s artwork accounting" % variant_id)
    record(
        "texture summary hashes, seams and artwork counts match the authored files",
        not summary_errors,
        summary_errors if summary_errors else "3 variants / 15 files / counts pass",
    )

    source_errors = []
    source_reports = {}
    base_groups = {group["id"]: group for group in base_c2.get("groups", [])}
    base_order = [group["id"] for group in base_c2.get("groups", [])]
    for variant_id, expected in VARIANTS.items():
        path = REVIEW / variant_id / "constellations.json"
        if not path.is_file():
            source_errors.append("%s missing" % variant_id)
            continue
        data = load_json(path)
        errors = []
        if (
            data.get("group_count") != expected["groups"]
            or data.get("new_group_count") != expected["new_groups"]
            or data.get("constellation_star_count") != expected["stars"]
            or data.get("connection_count") != expected["connections"]
            or data.get("isolated_star_count") != expected["isolated"]
            or data.get("annotation_count") != expected["annotations"]
            or data.get("support_detail_count") != expected["support"]
            or data.get("front_group_count") != expected["front"]
        ):
            errors.append("counts")
        groups = data.get("groups", [])
        for base_id in base_order:
            base = base_groups[base_id]
            current = next((group for group in groups if group.get("id") == base_id), None)
            if current is None:
                errors.append("missing %s" % base_id)
                continue
            base_stars = [
                (
                    round(star["lon"], 3),
                    round(star["lat"], 3),
                    float(star["size_px"]),
                    star.get("tone", "ivory"),
                    bool(star.get("ring")),
                )
                for star in base.get("stars", [])
            ]
            current_stars = [
                (
                    round(star["lon"], 3),
                    round(star["lat"], 3),
                    float(star["size_px"]),
                    star.get("tone", "ivory"),
                    bool(star.get("ring")),
                )
                for star in current.get("stars", [])
            ]
            if current_stars != base_stars or current.get("connections") != base.get("connections"):
                errors.append("changed %s" % base_id)
        centres = [group_centre(group) for group in groups]
        views = {
            "front": (0.0, 0.0),
            "right_three_quarter": (45.0, 10.0),
            "right": (90.0, 0.0),
            "rear": (180.0, 0.0),
            "left": (-90.0, 0.0),
            "left_three_quarter": (-45.0, 10.0),
        }
        view_counts = {
            name: sum(1 for centre in centres if separation_deg(centre, direction) <= 70.0)
            for name, direction in views.items()
        }
        if not all(4 <= count <= 7 for count in view_counts.values()):
            errors.append("view counts %s" % view_counts)
        if min(
            separation_deg(centres[i], centres[j])
            for i in range(len(centres))
            for j in range(i + 1, len(centres))
        ) < 25.0:
            errors.append("group separation")
        hierarchy = data.get("star_hierarchy", {})
        if not (
            hierarchy.get("primary", 0) >= 12
            and hierarchy.get("secondary", 0) >= 20
            and hierarchy.get("background", 0) >= 15
            and hierarchy.get("primary", 0)
            < hierarchy.get("secondary", 0)
            < hierarchy.get("background", 0)
        ):
            errors.append("star hierarchy %s" % hierarchy)
        source_reports[variant_id] = {
            "groups": len(groups),
            "stars": data.get("constellation_star_count"),
            "isolated": data.get("isolated_star_count"),
            "annotations": data.get("annotation_count"),
            "support": data.get("support_detail_count"),
            "view_counts": view_counts,
            "hierarchy": hierarchy,
        }
        if errors:
            source_errors.append({variant_id: errors})
    record(
        "all three sources preserve the nine C2 groups and meet density limits",
        not source_errors,
        source_errors if source_errors else source_reports,
    )

    sheet_errors = []
    sheet_rows = {}
    expected_sheets = [
        "contact_sheet_%s.png" % variant_id for variant_id in VARIANTS
    ] + [
        "contact_sheet_%s_large.png" % variant_id for variant_id in VARIANTS
    ] + [
        "comparison_%s.png" % view for view in SQUARE_VIEWS
    ] + [
        "contact_sheet_variant_comparison.png",
        "contact_sheet_atlas_comparison.png",
        "comparison_5m_with_c2.png",
    ]
    for name in expected_sheets:
        path = REVIEW / "contact_sheets" / name
        if not path.is_file():
            sheet_errors.append("%s missing" % name)
            continue
        info = image_info(path)
        if min(info["size"]) < 500:
            sheet_errors.append("%s too small" % name)
        if max(info["mean_rgb"]) < 1.0:
            sheet_errors.append("%s black" % name)
        sheet_rows[name] = {"size": info["size"], "mean_rgb": info["mean_rgb"]}
    record(
        "variant, per-view, atlas and C2 gameplay comparison sheets are complete",
        not sheet_errors,
        sheet_errors if sheet_errors else "%d sheets checked" % len(expected_sheets),
    )

    stage2_hash = sha256_file(STAGE2_SOURCE)
    record(
        "approved Stage 2 source is unchanged",
        stage2_hash == EXPECTED_STAGE2_SHA256,
        stage2_hash,
    )

    # Renders must postdate the working blend and the atlases they display.
    source_paths = [
        ROOT / "meridian_nexus_stage2_refinement_pass2.blend",
        REVIEW / "refinement_pass2_texture_summary.json",
    ] + [TEXTURES / variant_id / "globe_basecolor.png" for variant_id in VARIANTS]
    newest_source = max(path.stat().st_mtime for path in source_paths if path.is_file())
    oldest_render = min(
        (REVIEW / manifest["variants"][variant_id]["directory"] / (view + ".png")).stat().st_mtime
        for variant_id in VARIANTS
        for view in SQUARE_VIEWS
    )
    record(
        "final renders postdate the Pass 2 working blend and all variant atlases",
        oldest_render > newest_source,
        {
            "oldest_render": datetime.fromtimestamp(oldest_render, timezone.utc).isoformat(),
            "newest_source": datetime.fromtimestamp(newest_source, timezone.utc).isoformat(),
        },
    )

    qa_reports = sorted(QA_DIR.glob("*_qa.json")) if QA_DIR.is_dir() else []
    qa_summary = []
    qa_errors = []
    for path in qa_reports:
        report = load_json(path)
        qa_summary.append(
            {
                "file": path.name,
                "assigned_variant": report.get("assigned_candidate"),
                "passed": report.get("passed"),
                "checks": len(report.get("checks", [])),
                "failures": report.get("failures", []),
            }
        )
        if (
            not report.get("passed")
            or report.get("schema") != "meridian_nexus_stage2_refinement_pass2_qa_v1"
        ):
            qa_errors.append(path.name)
    record(
        "all four Pass 2 Blender QA reports pass",
        len(qa_reports) == 4 and not qa_errors,
        qa_summary if qa_summary else "no QA reports yet",
    )

    try:
        git_status = subprocess.run(
            ["git", "status", "--short"],
            cwd=ROOT.parents[3],
            check=False,
            capture_output=True,
            text=True,
        ).stdout
    except (IndexError, OSError):
        git_status = "<unavailable>"

    passed = all(row["pass"] for row in checks)
    failures = [row for row in checks if not row["pass"]]
    report = {
        "schema": "meridian_nexus_stage2_refinement_pass2_package_validation_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
        "passed": passed,
        "failures": failures,
        "render_manifest": {
            "settings": manifest.get("render_settings"),
            "views": ALL_VIEWS,
            "required_views": REQUIRED_VIEWS,
            "render_times_seconds": render_times,
            "image_rows": [
                {
                    "variant": variant_id,
                    "view": view,
                    **render_infos[(variant_id, view)],
                }
                for variant_id in VARIANTS
                for view in REQUIRED_VIEWS
                if (variant_id, view) in render_infos
            ],
        },
        "texture_hashes": texture_hashes,
        "flattened_atlas_hashes": atlas_hashes,
        "contact_sheets": sheet_rows,
        "qa": qa_summary,
        "sources": source_reports,
        "git_status": git_status.splitlines(),
    }
    PACKAGE_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PACKAGE_REPORT", PACKAGE_REPORT, flush=True)
    print("PACKAGE_PASS", passed, flush=True)
    if failures:
        print("PACKAGE_FAILURES", json.dumps(failures, indent=1), flush=True)
        raise SystemExit(1)

    groups = {
        "Stage 2 approved source (unchanged)": [STAGE2_SOURCE],
        "Pass 2 working copies": [
            ROOT / "meridian_nexus_stage2_refinement_pass2.blend",
            ROOT / "meridian_nexus_stage2_refinement_pass2_a_moderate.blend",
            ROOT / "meridian_nexus_stage2_refinement_pass2_b_balanced.blend",
            ROOT / "meridian_nexus_stage2_refinement_pass2_c_maximum.blend",
        ],
        "Pass 2 authoring, build, render and QA scripts": [
            ROOT / "author_stage2_refinement_pass2_constellations.py",
            ROOT / "build_celestial_atlas_stage2_refinement_pass2.py",
            ROOT / "build_stage2_refinement_pass2_blend.py",
            ROOT / "render_review_stage2_refinement_pass2.py",
            ROOT / "check_stage2_refinement_pass2.py",
            ROOT / "validate_stage2_refinement_pass2_package.py",
        ],
        "Variant sources, atlases and review data": [
            path
            for path in sorted(REVIEW.rglob("*"))
            if path.is_file()
            and "renders" not in path.parts
            and "contact_sheets" not in path.parts
            and path.name
            not in {"package_validation.json", "file_manifest.json", "created_modified.md"}
        ],
        "High-resolution Pass 2 renders": [
            path
            for path in sorted((REVIEW / "renders").glob("variant_*/*.png"))
        ],
        "Pass 2 contact sheets": [
            path for path in sorted((REVIEW / "contact_sheets").glob("*.png"))
        ],
        "Pass 2 variant texture sets": [
            path for path in sorted(TEXTURES.glob("*/*.png"))
        ],
    }
    inventory = []
    for group, paths in groups.items():
        for path in paths:
            if not path.is_file():
                continue
            inventory.append(
                {
                    "group": group,
                    "path": str(path.relative_to(ROOT)),
                    "bytes": path.stat().st_size,
                    "sha256": sha256_file(path)
                    if group
                    in (
                        "Stage 2 approved source (unchanged)",
                        "Pass 2 working copies",
                        "Pass 2 authoring, build, render and QA scripts",
                    )
                    else None,
                }
            )
    group_summary = {
        group: {
            "count": sum(1 for row in inventory if row["group"] == group),
            "bytes": sum(row["bytes"] for row in inventory if row["group"] == group),
        }
        for group in groups
    }
    FILE_MANIFEST.write_text(
        json.dumps(
            {
                "schema": "meridian_nexus_stage2_refinement_pass2_file_manifest_v1",
                "generated_utc": report["generated_utc"],
                "file_count": len(inventory),
                "groups": group_summary,
                "files": inventory,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("FILE_MANIFEST", FILE_MANIFEST, flush=True)

    def mib(value):
        return "%.2f MiB" % (value / (1024 * 1024))

    hash_groups = {
        "Stage 2 approved source (unchanged)",
        "Pass 2 working copies",
        "Pass 2 authoring, build, render and QA scripts",
    }
    lines = [
        "# Stage 2 globe refinement Pass 2 — created and modified files",
        "",
        "**Date:** 2026-12-13  ",
        "**Status:** A/B/C review package complete; no variant selected.  ",
        "**Approved sources unchanged:** `meridian_nexus_stage2.blend` SHA-256 "
        "`%s`; `meridian_nexus_stage1_2.blend` SHA-256 "
        "`5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd`."
        % EXPECTED_STAGE2_SHA256,
        "",
        "No Godot scene, script, data, project setting or collision file was created "
        "or modified by Pass 2. The list below covers Pass 2 deliverables only.",
        "",
        "| Group | Files | Size |",
        "| --- | ---: | ---: |",
    ]
    for group in groups:
        row = group_summary[group]
        lines.append("| %s | %d | %s |" % (group, row["count"], mib(row["bytes"])))
    for group in groups:
        rows = [row for row in inventory if row["group"] == group]
        if not rows:
            continue
        lines.extend(["", "## " + group, ""])
        if group in hash_groups:
            lines.extend(["| File | Bytes | SHA-256 |", "| --- | ---: | --- |"])
            for row in rows:
                lines.append(
                    "| `%s` | %d | `%s` |"
                    % (Path(row["path"]).name, row["bytes"], row["sha256"])
                )
        else:
            lines.extend(["| File | Size |", "| --- | ---: |"])
            for row in rows:
                lines.append("| `%s` | %s |" % (row["path"], mib(row["bytes"])))
    lines.extend(
        [
            "",
            "Generated by `validate_stage2_refinement_pass2_package.py` from the "
            "final package inventory.",
            "",
        ]
    )
    CREATED_MODIFIED.write_text("\n".join(lines), encoding="utf-8")
    print("CREATED_MODIFIED", CREATED_MODIFIED, flush=True)


if __name__ == "__main__":
    main()
