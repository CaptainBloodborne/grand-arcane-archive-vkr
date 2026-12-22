"""Validate the Stage 2 refinement comparison package without opening Blender.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/validate_stage2_refinement_package.py

Checks the ten-view high-resolution render set, contact sheets, texture sets,
render settings and C1/C2/C3 manifests. Writes a machine-readable validation
report and a grouped file inventory under review/stage2_refinement/.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageStat
import numpy as np

ROOT = Path(__file__).resolve().parent
REVIEW = ROOT / "review" / "stage2_refinement"
TEXTURES = ROOT / "textures" / "stage2_refinement"
QA_DIR = REVIEW / "qa"
PACKAGE_REPORT = REVIEW / "package_validation.json"
FILE_MANIFEST = REVIEW / "file_manifest.json"
CREATED_MODIFIED = REVIEW / "created_modified.md"

STAGE2_SOURCE = ROOT / "meridian_nexus_stage2.blend"
EXPECTED_STAGE2_SHA256 = "d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d"

CANDIDATES = {
    "candidate_01_smooth": "Candidate 1 - Smooth Surface",
    "candidate_02_balanced": "Candidate 2 - Balanced Celestial Atlas",
    "candidate_03_rich": "Candidate 3 - Rich Celestial Atlas",
}
VIEWS = [
    "01_full_monument_three_quarter",
    "02_full_monument_front_orthographic",
    "03_globe_isolated_front",
    "04_globe_isolated_three_quarter",
    "05_globe_isolated_rear",
    "06_constellation_closeup",
    "07_full_monument_5m",
    "08_full_monument_10m",
    "09_full_monument_15m",
    "10_surface_detail",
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


def main():
    checks.clear()
    manifest = load_json(REVIEW / "render_manifest.json")
    summary = load_json(REVIEW / "refinement_texture_summary.json")

    record(
        "render manifest records the intended full-resolution pass",
        manifest.get("schema") == "meridian_nexus_stage2_refinement_render_manifest_v1"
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
        "render manifest defines all ten required views",
        [row.get("file") for row in manifest.get("views", [])] == VIEWS,
        [row.get("file") for row in manifest.get("views", [])],
    )

    render_infos = {}
    render_errors = []
    render_times = {}
    for candidate_id in CANDIDATES:
        row = manifest.get("candidates", {}).get(candidate_id)
        if row is None:
            render_errors.append("%s missing from manifest" % candidate_id)
            continue
        if abs(float(row.get("emission_strength", -1))) > 1e-8:
            render_errors.append("%s emission %s" % (candidate_id, row.get("emission_strength")))
        candidate_dir = REVIEW / row.get("directory", "")
        if not candidate_dir.is_dir():
            render_errors.append("%s missing directory" % candidate_id)
            continue
        for view in VIEWS:
            path = candidate_dir / (view + ".png")
            if not path.is_file():
                render_errors.append("%s missing" % path.name)
                continue
            info = image_info(path)
            if info["size"] != [1600, 1600]:
                render_errors.append("%s size %s" % (path.name, info["size"]))
            if info["format"] != "PNG":
                render_errors.append("%s format %s" % (path.name, info["format"]))
            if max(info["stdev_rgb"]) < 2.0 or max(info["mean_rgb"]) < 1.0:
                render_errors.append("%s looks empty" % path.name)
            render_infos[(candidate_id, view)] = {
                key: info[key] for key in ("size", "mode", "format", "mean_rgb", "stdev_rgb")
            }
        times = row.get("render_seconds", {})
        if set(times) != set(VIEWS):
            render_errors.append("%s render time set" % candidate_id)
        render_times[candidate_id] = times
    record(
        "thirty 1600 x 1600 PNG renders exist with non-empty image statistics",
        not render_errors,
        render_errors if render_errors else "30 renders checked",
    )

    atlas_errors = []
    texture_hashes = {}
    for row in summary.get("candidates", []):
        candidate_id = row.get("candidate_id")
        if candidate_id not in CANDIDATES:
            continue
        for filename, size in TEXTURE_FILES.items():
            path = TEXTURES / candidate_id / filename
            if not path.is_file():
                atlas_errors.append("%s missing" % path)
                continue
            info = image_info(path)
            if info["size"] != list(size):
                atlas_errors.append("%s size %s" % (filename, info["size"]))
            texture_hashes[str(path.relative_to(ROOT))] = sha256_file(path)
    record(
        "all fifteen candidate texture maps exist at the authored resolutions",
        not atlas_errors,
        atlas_errors if atlas_errors else "15 maps checked",
    )

    summary_errors = []
    for candidate_id in CANDIDATES:
        row = next(
            (item for item in summary.get("candidates", []) if item.get("candidate_id") == candidate_id),
            None,
        )
        if row is None:
            summary_errors.append("%s missing summary" % candidate_id)
            continue
        if len(row.get("textures", [])) != 5:
            summary_errors.append("%s texture rows" % candidate_id)
        for texture in row.get("textures", []):
            path = ROOT / texture["path"]
            if not path.is_file() or sha256_file(path) != texture.get("sha256"):
                summary_errors.append("%s hash %s" % (candidate_id, texture["path"]))
        if len(row.get("star_positions", [])) < 1:
            summary_errors.append("%s star positions" % candidate_id)
        seam = row.get("seam_rms_255", {})
        if not (
            seam.get("base_color", 999) < 3.0
            and seam.get("emission", 999) < 0.5
            and seam.get("roughness", 999) < 4.0
            and seam.get("metallic", 999) < 0.5
            and seam.get("normal", 999) < 15.0
        ):
            summary_errors.append("%s seam" % candidate_id)
    record(
        "texture summary hashes and seam thresholds match the authored files",
        not summary_errors,
        summary_errors if summary_errors else "3 candidates / 15 files / seam pass",
    )

    stage2_emission_path = ROOT / "textures" / "stage2" / "globe_emission_mask.png"
    c1_emission_path = TEXTURES / "candidate_01_smooth" / "globe_emission_mask.png"
    if stage2_emission_path.is_file() and c1_emission_path.is_file():
        with Image.open(stage2_emission_path) as image:
            stage2_emission = np.asarray(image.convert("L"), dtype=np.float32)
        with Image.open(c1_emission_path) as image:
            c1_emission = np.asarray(image.convert("L"), dtype=np.float32)
        difference = np.abs(stage2_emission - c1_emission)
        correlation = float(np.corrcoef(stage2_emission.ravel(), c1_emission.ravel())[0, 1])
        c1_artwork_detail = {
            "mean_abs_8bit": round(float(difference.mean()), 6),
            "max_abs_8bit": int(difference.max()),
            "correlation": round(correlation, 8),
            "stage2_nonzero_fraction": round(float((stage2_emission > 0).mean()), 6),
            "c1_nonzero_fraction": round(float((c1_emission > 0).mean()), 6),
        }
        record(
            "C1 keeps the approved Stage 2 constellation/graticule mask",
            difference.mean() < 0.1 and difference.max() <= 2 and correlation > 0.999,
            c1_artwork_detail,
        )
    else:
        record(
            "C1 keeps the approved Stage 2 constellation/graticule mask",
            False,
            "Stage 2 or C1 emission mask missing",
        )

    sheet_errors = []
    sheet_rows = {}
    expected_sheets = [
        "contact_sheet_candidate_01_smooth.png",
        "contact_sheet_candidate_01_smooth_large.png",
        "contact_sheet_candidate_02_balanced.png",
        "contact_sheet_candidate_02_balanced_large.png",
        "contact_sheet_candidate_03_rich.png",
        "contact_sheet_candidate_03_rich_large.png",
        "contact_sheet_candidate_comparison.png",
        "contact_sheet_atlas_comparison.png",
    ] + ["comparison_%s.png" % view for view in VIEWS]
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
        "candidate, per-view comparison and atlas contact sheets are complete",
        not sheet_errors,
        sheet_errors if sheet_errors else "%d sheets checked" % len(expected_sheets),
    )

    stage2_hash = sha256_file(STAGE2_SOURCE)
    record(
        "approved Stage 2 source is unchanged",
        stage2_hash == EXPECTED_STAGE2_SHA256,
        stage2_hash,
    )

    # Renders must be newer than the atlas and material sources they display.
    source_paths = [
        ROOT / "meridian_nexus_stage2_refinement.blend",
        REVIEW / "refinement_texture_summary.json",
    ] + [TEXTURES / candidate_id / "globe_basecolor.png" for candidate_id in CANDIDATES]
    newest_source = max(path.stat().st_mtime for path in source_paths if path.is_file())
    oldest_render = min(
        (REVIEW / manifest["candidates"][candidate_id]["directory"] / (view + ".png")).stat().st_mtime
        for candidate_id in CANDIDATES
        for view in VIEWS
    )
    record(
        "final renders postdate the working blend and all candidate atlases",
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
                "assigned_candidate": report.get("assigned_candidate"),
                "passed": report.get("passed"),
                "checks": len(report.get("checks", [])),
                "failures": report.get("failures", []),
            }
        )
        if not report.get("passed"):
            qa_errors.append(path.name)
    record(
        "all four Blender QA reports pass",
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
        "schema": "meridian_nexus_stage2_refinement_package_validation_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
        "passed": passed,
        "failures": failures,
        "render_manifest": {
            "settings": manifest.get("render_settings"),
            "views": VIEWS,
            "render_times_seconds": render_times,
            "image_rows": [
                {
                    "candidate": candidate_id,
                    "view": view,
                    **render_infos[(candidate_id, view)],
                }
                for candidate_id in CANDIDATES
                for view in VIEWS
                if (candidate_id, view) in render_infos
            ],
        },
        "texture_hashes": texture_hashes,
        "contact_sheets": sheet_rows,
        "qa": qa_summary,
        "git_status": git_status.splitlines(),
    }
    PACKAGE_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PACKAGE_REPORT", PACKAGE_REPORT, flush=True)
    print("PACKAGE_PASS", passed, flush=True)
    if failures:
        print("PACKAGE_FAILURES", json.dumps(failures, indent=1), flush=True)
        raise SystemExit(1)

    # Grouped inventory of this package. Hashes cover sources and deliverables;
    # large render files are inventoried by size and count.
    groups = {
        "Stage 2 approved source (unchanged)": [STAGE2_SOURCE],
        "Refinement working copies": [
            ROOT / "meridian_nexus_stage2_refinement.blend",
            ROOT / "meridian_nexus_stage2_refinement_c1_smooth.blend",
            ROOT / "meridian_nexus_stage2_refinement_c2_balanced.blend",
            ROOT / "meridian_nexus_stage2_refinement_c3_rich.blend",
        ],
        "Authoring, build, render and QA scripts": [
            ROOT / "author_stage2_refinement_constellations.py",
            ROOT / "build_celestial_atlas_stage2_refinement.py",
            ROOT / "build_stage2_refinement_blend.py",
            ROOT / "render_review_stage2_refinement.py",
            ROOT / "check_stage2_refinement.py",
            ROOT / "validate_stage2_refinement_package.py",
        ],
        "Candidate sources, atlases and review data": [
            path
            for path in sorted(REVIEW.rglob("*"))
            if path.is_file()
            and "renders" not in path.parts
            and "contact_sheets" not in path.parts
        ],
        "High-resolution candidate renders": [
            path
            for path in sorted((REVIEW / "renders").glob("candidate_*/*.png"))
        ],
        "Contact sheets": [
            path for path in sorted((REVIEW / "contact_sheets").glob("*.png"))
        ],
        "Candidate texture sets": [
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
                        "Refinement working copies",
                        "Authoring, build, render and QA scripts",
                    )
                    else None,
                }
            )
    FILE_MANIFEST.write_text(
        json.dumps(
            {
                "schema": "meridian_nexus_stage2_refinement_file_manifest_v1",
                "generated_utc": report["generated_utc"],
                "file_count": len(inventory),
                "groups": {
                    group: {
                        "count": sum(1 for row in inventory if row["group"] == group),
                        "bytes": sum(
                            row["bytes"] for row in inventory if row["group"] == group
                        ),
                    }
                    for group in groups
                },
                "files": inventory,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("FILE_MANIFEST", FILE_MANIFEST, flush=True)


if __name__ == "__main__":
    main()
