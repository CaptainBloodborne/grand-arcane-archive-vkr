"""Build the Stage 2 globe refinement Pass 2 atlases.

The approved mineral surface and material response from Pass 1 C2 are reused.
Only the celestial artwork changes: three nested variants add groups, support
marks and an explicit primary/secondary/background star hierarchy.

Outputs per variant:

    textures/stage2_refinement_pass2/<variant_id>/globe_*.png
    review/stage2_refinement_pass2/<variant_id>/flattened_atlas.png
    review/stage2_refinement_pass2/<variant_id>/flattened_emission_mask.png
    review/stage2_refinement_pass2/<variant_id>/atlas_annotated.png
    review/stage2_refinement_pass2/<variant_id>/texture_accounting.json

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/build_celestial_atlas_stage2_refinement_pass2.py
"""

from __future__ import annotations

import copy
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import build_celestial_atlas_stage2_refinement as base

ROOT = Path(__file__).resolve().parent
REVIEW = ROOT / "review" / "stage2_refinement_pass2"
TEXTURES_ROOT = ROOT / "textures" / "stage2_refinement_pass2"
W, H = base.W, base.H
SW, SH = base.SW, base.SH
RGB = base.RGB
PALETTE = base.PALETTE
SURFACE_SEED = base.SURFACE_SEED

VARIANTS = [
    {
        "id": "variant_a_moderate",
        "label": "Variant A - Moderate Enrichment",
        "source": REVIEW / "variant_a_moderate" / "constellations.json",
        "graticule_strength": 0.240,
        "line_scale": 1.22,
        "star_scale": 1.44,
        "line_core": 0.95,
        "line_glow": 0.24,
        "line_opacity": 0.93,
        "line_pale": 0.76,
        "line_brass": 0.24,
        "annotation_strength": 1.00,
        "note": "C2 plus six small side/back groups and three support marks.",
    },
    {
        "id": "variant_b_balanced",
        "label": "Variant B - Recommended Balance",
        "source": REVIEW / "variant_b_balanced" / "constellations.json",
        "graticule_strength": 0.235,
        "line_scale": 1.22,
        "star_scale": 1.44,
        "line_core": 0.95,
        "line_glow": 0.22,
        "line_opacity": 0.93,
        "line_pale": 0.76,
        "line_brass": 0.24,
        "annotation_strength": 1.00,
        "note": "C2 plus eight small groups; six groups read from the front.",
    },
    {
        "id": "variant_c_maximum",
        "label": "Variant C - Maximum Acceptable Density",
        "source": REVIEW / "variant_c_maximum" / "constellations.json",
        "graticule_strength": 0.230,
        "line_scale": 1.22,
        "star_scale": 1.44,
        "line_core": 0.95,
        "line_glow": 0.20,
        "line_opacity": 0.93,
        "line_pale": 0.76,
        "line_brass": 0.24,
        "annotation_strength": 1.00,
        "note": "C2 plus ten groups and the fullest support mark set.",
    },
]

STAR_PROFILES = {
    "primary": {
        "class_scale": 1.18,
        "core_sigma": 0.36,
        "core_gain": 1.16,
        "halo_sigma": 1.55,
        "halo_gain": 0.34,
        "glow_sigma": 2.80,
        "glow_gain": 0.075,
        "ring_gain": 0.54,
        "tint": 0.14,
    },
    "secondary": {
        "class_scale": 1.00,
        "core_sigma": 0.32,
        "core_gain": 1.00,
        "halo_sigma": 1.02,
        "halo_gain": 0.16,
        "glow_sigma": 0.0,
        "glow_gain": 0.0,
        "ring_gain": 0.38,
        "tint": 0.05,
    },
    "background": {
        "class_scale": 0.86,
        "core_sigma": 0.28,
        "core_gain": 0.90,
        "halo_sigma": 0.78,
        "halo_gain": 0.060,
        "glow_sigma": 0.0,
        "glow_gain": 0.0,
        "ring_gain": 0.30,
        "tint": 0.0,
    },
}


def star_class(star: dict, isolated: bool = False) -> str:
    explicit = star.get("class")
    if explicit in STAR_PROFILES:
        return explicit
    size = float(star["size_px"])
    if isolated:
        return "primary" if size >= 8.0 else "secondary" if size >= 5.0 else "background"
    if bool(star.get("ring")) or size >= 9.0:
        return "primary"
    return "secondary" if size >= 6.0 else "background"


def splat_star(
    star_color: np.ndarray,
    star_alpha: np.ndarray,
    ring_alpha: np.ndarray,
    glow_alpha: np.ndarray,
    x: float,
    y: float,
    size: float,
    color: np.ndarray,
    star_type: str = "secondary",
    ring: bool = False,
    glint: bool = False,
    glow: bool = False,
) -> None:
    profile = STAR_PROFILES[star_type]
    effective = max(1.0, size * profile["class_scale"])
    radius = int(math.ceil(effective * max(2.2, profile["glow_sigma"] + 0.8) + 4))
    x_center = x % W
    y_center = y
    x_start = int(math.floor(x_center)) - radius
    x_end = int(math.floor(x_center)) + radius
    y_start = max(0, int(math.floor(y_center)) - radius)
    y_end = min(H - 1, int(math.floor(y_center)) + radius)
    if y_end < y_start:
        return
    xs = np.arange(x_start, x_end + 1)
    ys = np.arange(y_start, y_end + 1)
    xs_mod = xs % W
    dx = xs[None, :] - x_center
    dy = ys[:, None] - y_center
    d = np.sqrt(dx * dx + dy * dy)

    core = np.exp(-((d / max(0.8, effective * profile["core_sigma"])) ** 2)) * profile["core_gain"]
    halo = np.exp(-((d / max(1.2, effective * profile["halo_sigma"])) ** 2)) * profile["halo_gain"]
    glow_layer = np.zeros_like(core)
    if glow and profile["glow_gain"] > 0.0:
        glow_layer = (
            np.exp(-((d / max(2.0, effective * profile["glow_sigma"])) ** 2))
            * profile["glow_gain"]
        )
    alpha = np.clip(core + halo + glow_layer, 0.0, 1.0)
    bright = np.clip(
        color * (1.0 - profile["tint"]) + np.ones(3, dtype=np.float32) * profile["tint"],
        0.0,
        1.0,
    )
    patch_color = bright[None, None, :] * alpha[:, :, None]
    idx = np.ix_(ys, xs_mod)
    star_color[idx] = np.maximum(star_color[idx], patch_color)
    star_alpha[idx] = np.maximum(star_alpha[idx], alpha)
    glow_alpha[idx] = np.maximum(glow_alpha[idx], glow_layer)
    if ring:
        ring_d = np.abs(d - effective * 1.14)
        ring_layer = (
            np.exp(-((ring_d / max(0.55, effective * 0.055 + 0.45)) ** 2))
            * profile["ring_gain"]
        )
        ring_alpha[idx] = np.maximum(ring_alpha[idx], ring_layer)
    if glint:
        cross = (
            np.exp(-((np.abs(dx) / max(0.5, effective * 0.08 + 0.35)) ** 2))
            * np.exp(-((np.abs(dy) / max(2.0, effective * 1.55)) ** 2))
            + np.exp(-((np.abs(dy) / max(0.5, effective * 0.08 + 0.35)) ** 2))
            * np.exp(-((np.abs(dx) / max(2.0, effective * 1.55)) ** 2))
        ) * 0.14
        glint_alpha = np.clip(cross, 0.0, 1.0)
        glint_color = RGB["pale_gold"][None, None, :] * glint_alpha[:, :, None]
        star_color[idx] = np.maximum(star_color[idx], glint_color)
        star_alpha[idx] = np.maximum(star_alpha[idx], glint_alpha)


def build_star_layers(
    data: dict, scale: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict]:
    star_color = np.zeros((H, W, 3), dtype=np.float32)
    star_alpha = np.zeros((H, W), dtype=np.float32)
    ring_alpha = np.zeros((H, W), dtype=np.float32)
    glow_alpha = np.zeros((H, W), dtype=np.float32)
    bounds = []
    for group in data["groups"]:
        for star in group["stars"]:
            tone = star.get("tone", "ivory")
            color = RGB["starlight_ivory"] if tone == "ivory" else RGB["pale_gold"]
            kind = star_class(star)
            splat_star(
                star_color,
                star_alpha,
                ring_alpha,
                glow_alpha,
                base.lon_to_x(star["lon"]),
                base.lat_to_y(star["lat"]),
                float(star["size_px"]) * scale,
                color,
                star_type=kind,
                ring=bool(star.get("ring")),
                glint=kind == "primary" and bool(star.get("ring")),
                glow=bool(star.get("glow")),
            )
            bounds.append(
                (
                    group["id"],
                    star["id"],
                    round(star["lon"], 3),
                    round(star["lat"], 3),
                    round(float(star["size_px"]) * scale, 3),
                    kind,
                    bool(star.get("glow")),
                )
            )
    isolated_scale = 1.0 + (scale - 1.0) * 0.65
    for star in data["isolated_stars"]:
        tone = star.get("tone", "ivory")
        color = RGB["starlight_ivory"] if tone == "ivory" else RGB["pale_gold"]
        kind = star_class(star, isolated=True)
        splat_star(
            star_color,
            star_alpha,
            ring_alpha,
            glow_alpha,
            base.lon_to_x(star["lon"]),
            base.lat_to_y(star["lat"]),
            float(star["size_px"]) * isolated_scale,
            color,
            star_type=kind,
            ring=False,
            glint=False,
            glow=bool(star.get("glow")),
        )
        bounds.append(
            (
                "isolated",
                star["id"],
                round(star["lon"], 3),
                round(star["lat"], 3),
                round(float(star["size_px"]) * isolated_scale, 3),
                kind,
                bool(star.get("glow")),
            )
        )
    return star_color, star_alpha, ring_alpha, glow_alpha, {"stars": bounds}


def draw_special_annotations(items: list[dict]) -> np.ndarray:
    if not items:
        return np.zeros((H, W), dtype=np.float32)
    layer = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(layer)
    px_per_deg_y = H / 180.0

    def wrapped_dot(cx: float, cy: float, radius: float, value: int) -> None:
        for offset in (-W, 0, W):
            draw.ellipse(
                [cx + offset - radius, cy - radius, cx + offset + radius, cy + radius],
                fill=value,
            )

    def wrapped_ellipse(cx: float, cy: float, rx: float, ry: float, value: int) -> None:
        for offset in (-W, 0, W):
            draw.ellipse(
                [cx + offset - rx, cy - ry, cx + offset + rx, cy + ry],
                outline=value,
                width=max(1, int(round(W / 1700.0))),
            )

    for item in items:
        lon, lat = float(item["lon"]), float(item["lat"])
        opacity = max(0.0, min(1.0, float(item.get("opacity", 0.40))))
        value = int(round(255.0 * opacity))
        cos_lat = max(0.25, math.cos(math.radians(lat)))
        cx = base.lon_to_x(lon)
        cy = base.lat_to_y(lat)
        if item["type"] == "cluster":
            count = max(3, int(item.get("count", 4)))
            radius = float(item.get("radius_deg", 1.5))
            rotation = math.radians(float(item.get("rotation_deg", 0.0)))
            for index in range(count):
                angle = rotation + 2.0 * math.pi * index / count
                r = radius * (0.58 + 0.42 * ((index * 3) % 5) / 4.0)
                px = cx + math.cos(angle) * r * (W / 360.0) / cos_lat
                py = cy - math.sin(angle) * r * px_per_deg_y
                wrapped_dot(px, py, max(1.7, W / 2000.0), value)
        elif item["type"] == "circle":
            radius = float(item.get("radius_deg", 2.0))
            rx = radius * (W / 360.0) / cos_lat
            ry = radius * px_per_deg_y
            wrapped_ellipse(cx, cy, rx, ry, value)
            wrapped_dot(cx, cy, max(1.5, W / 2200.0), int(round(value * 0.8)))
        else:
            raise RuntimeError("Unknown special annotation type %s" % item["type"])
    layer = layer.filter(ImageFilter.GaussianBlur(0.35))
    return np.asarray(layer, dtype=np.float32) / 255.0


def build_annotation_mask(data: dict) -> np.ndarray:
    known_types = {"halo", "dotted_arc", "graduated_arc", "pair"}
    known = [item for item in data.get("annotations", []) if item["type"] in known_types]
    special = [item for item in data.get("annotations", []) if item["type"] not in known_types]
    mask = base.build_annotation_mask({"annotations": known}) if known else np.zeros((H, W), dtype=np.float32)
    mask = np.maximum(mask, draw_special_annotations(special))
    return mask


def build_candidate(
    spec: dict,
    surface: tuple[np.ndarray, np.ndarray, np.ndarray],
    coord: np.ndarray,
) -> dict:
    data = json.loads(spec["source"].read_text(encoding="utf-8"))
    source_hash = base.sha256_file(spec["source"])
    base_color, surface_height, surface_roughness = surface

    line, line_raw = base.build_line_mask(
        data,
        spec["line_scale"],
        spec["line_core"],
        spec["line_glow"],
    )
    line_rgb = (
        RGB["pale_gold"] * spec["line_pale"]
        + RGB["antique_brass"] * spec["line_brass"]
    )
    star_color, star_alpha, ring_alpha, glow_alpha, star_stats = build_star_layers(
        data, spec["star_scale"]
    )
    annotation = build_annotation_mask(data)
    annotation *= spec["annotation_strength"]

    color = base_color.copy()
    color = color * (1.0 - (coord * spec["graticule_strength"])[:, :, None]) + RGB[
        "muted_azure"
    ] * (coord * spec["graticule_strength"])[:, :, None]
    if annotation.any():
        annotation_color = RGB["pale_gold"] * 0.90 + RGB["antique_brass"] * 0.10
        color = color * (1.0 - (annotation * 0.95)[:, :, None]) + annotation_color * (
            annotation * 0.95
        )[:, :, None]
    color = color * (1.0 - (line * spec["line_opacity"])[:, :, None]) + line_rgb * (
        line * spec["line_opacity"]
    )[:, :, None]
    color = color * (1.0 - star_alpha[:, :, None]) + star_color
    color = color * (1.0 - (ring_alpha * 0.80)[:, :, None]) + RGB["pale_gold"] * (
        ring_alpha * 0.80
    )[:, :, None]
    color = np.clip(color, 0.0, 1.0)

    # Editable emission preparation only. The Blender material keeps static
    # Emission Strength at 0.0; the halo is carried by colour and roughness.
    emission = np.zeros((H, W, 3), dtype=np.float32)
    emission = np.maximum(
        emission, RGB["pale_gold"][None, None, :] * (line * 0.42)[:, :, None]
    )
    emission = np.maximum(emission, star_color)
    emission = np.maximum(
        emission, RGB["pale_gold"][None, None, :] * (ring_alpha * 0.85)[:, :, None]
    )
    emission = np.maximum(
        emission, RGB["pale_gold"][None, None, :] * (annotation * 0.26)[:, :, None]
    )
    emission = np.clip(emission, 0.0, 1.0)

    height = surface_height.copy()
    height -= coord * 0.014
    height += line * 0.020
    height += star_alpha * 0.052
    height += glow_alpha * 0.008
    height += ring_alpha * 0.016
    height += annotation * 0.004
    normal = base.normal_map_from_height(height)

    roughness_full = surface_roughness.copy()
    roughness_full = roughness_full * (1.0 - coord * 0.26) + 0.545 * (
        coord * 0.26
    )
    roughness_full = roughness_full * (1.0 - line * 0.66) + 0.455 * (
        line * 0.66
    )
    roughness_full = roughness_full * (1.0 - star_alpha * 0.80) + 0.420 * (
        star_alpha * 0.80
    )
    roughness_full = roughness_full * (1.0 - glow_alpha * 0.45) + 0.390 * (
        glow_alpha * 0.45
    )
    roughness_full = roughness_full * (1.0 - ring_alpha * 0.72) + 0.400 * (
        ring_alpha * 0.72
    )
    roughness_full = roughness_full * (1.0 - annotation * 0.30) + 0.480 * (
        annotation * 0.30
    )
    roughness_full = np.clip(roughness_full, 0.360, 0.580)

    metal_full = np.zeros((H, W), dtype=np.float32)
    metal_full = np.maximum(metal_full, line * 0.18)
    metal_full = np.maximum(metal_full, star_alpha * 0.20)
    metal_full = np.maximum(metal_full, glow_alpha * 0.10)
    metal_full = np.maximum(metal_full, ring_alpha * 0.35)
    metal_full = np.maximum(metal_full, annotation * 0.15)
    metal_full = np.clip(metal_full, 0.0, 1.0)

    roughness = np.clip(base.resize_float(roughness_full, (SW, SH)), 0.0, 1.0)
    metallic = np.clip(base.resize_float(metal_full, (SW, SH)), 0.0, 1.0)

    texture_dir = TEXTURES_ROOT / spec["id"]
    review_dir = REVIEW / spec["id"]
    texture_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)
    out_base = texture_dir / "globe_basecolor.png"
    out_rough = texture_dir / "globe_roughness.png"
    out_metal = texture_dir / "globe_metallic.png"
    out_normal = texture_dir / "globe_normal.png"
    out_emission = texture_dir / "globe_emission_mask.png"

    print("SAVING", spec["id"], flush=True)
    base.save_png(color, out_base, "RGB")
    base.save_png(roughness, out_rough, "L")
    base.save_png(metallic, out_metal, "L")
    base.save_png(normal, out_normal, "RGB")
    base.save_png(emission, out_emission, "RGB")

    shutil.copyfile(out_base, review_dir / "flattened_atlas.png")
    shutil.copyfile(out_emission, review_dir / "flattened_emission_mask.png")
    base.annotated_atlas(color, data, review_dir / "atlas_annotated.png", spec["label"])

    textures = []
    for path, colorspace, channels in [
        (out_base, "sRGB", "RGB"),
        (out_rough, "Non-Color", "R"),
        (out_metal, "Non-Color", "R"),
        (out_normal, "Non-Color", "RGB"),
        (out_emission, "sRGB", "RGB"),
    ]:
        with Image.open(path) as image:
            size = list(image.size)
        textures.append(
            {
                "path": str(path.relative_to(ROOT)),
                "width": size[0],
                "height": size[1],
                "channels": channels,
                "colorspace": colorspace,
                "png_bytes": path.stat().st_size,
                "sha256": base.sha256_file(path),
                "estimated_rgba8_bytes": size[0] * size[1] * 4,
            }
        )

    total_bytes = sum(row["estimated_rgba8_bytes"] for row in textures)
    accounting = {
        "schema": "meridian_nexus_stage2_refinement_pass2_texture_accounting_v1",
        "variant_id": spec["id"],
        "variant_label": spec["label"],
        "base_candidate": data["base_candidate"],
        "source": str(spec["source"].relative_to(ROOT)),
        "source_sha256": source_hash,
        "surface_seed": SURFACE_SEED,
        "palette_srgb_hex": {
            key: "#%02X%02X%02X" % value for key, value in PALETTE.items()
        },
        "surface": {
            "base_color_mean_srgb": [
                round(float(value), 4) for value in color.mean(axis=(0, 1)) * 255.0
            ],
            "base_color_std_srgb": [
                round(float(value), 4) for value in color.std(axis=(0, 1)) * 255.0
            ],
            "body_roughness_mean": round(float(surface_roughness.mean()), 4),
            "body_roughness_min": round(float(surface_roughness.min()), 4),
            "body_roughness_max": round(float(surface_roughness.max()), 4),
            "normal_strength": 9.0,
            "notes": [
                "Same Pass 1 C2 surface seed, palette and satin range.",
                "No painted cloud bands, broad mottling or hairline vein network.",
            ],
        },
        "artwork": {
            "graticule_strength": spec["graticule_strength"],
            "line_scale": spec["line_scale"],
            "star_scale": spec["star_scale"],
            "annotation_strength": spec["annotation_strength"],
            "group_count": data["group_count"],
            "new_group_count": data["new_group_count"],
            "inherited_group_count": data["inherited_group_count"],
            "constellation_star_count": data["constellation_star_count"],
            "connection_count": data["connection_count"],
            "isolated_star_count": data["isolated_star_count"],
            "annotation_count": data["annotation_count"],
            "support_detail_count": data["support_detail_count"],
            "minimum_group_centre_separation_deg": data[
                "minimum_group_centre_separation_deg"
            ],
            "front_group_count": data["front_group_count"],
            "view_group_counts": data["view_group_counts"],
            "star_hierarchy": data["star_hierarchy"],
        },
        "textures": textures,
        "estimated_texture_memory_bytes_rgba8": total_bytes,
        "estimated_texture_memory_mib_rgba8": round(total_bytes / (1024 * 1024), 2),
        "coverage": {
            "coordinate_mask_fraction": round(base.coverage(coord), 6),
            "constellation_line_fraction": round(base.coverage(line), 6),
            "constellation_star_fraction": round(base.coverage(star_alpha), 6),
            "ring_fraction": round(base.coverage(ring_alpha), 6),
            "glow_fraction": round(base.coverage(glow_alpha, 0.02), 6),
            "annotation_fraction": round(base.coverage(annotation, 0.03), 6),
            "emission_fraction": round(base.coverage(np.max(emission, axis=2), 0.02), 6),
        },
        "seam_rms_255": {
            "base_color": round(base.seam_rms(color), 4),
            "emission": round(base.seam_rms(emission), 4),
            "roughness": round(base.seam_rms(roughness), 4),
            "metallic": round(base.seam_rms(metallic), 4),
            "normal": round(base.seam_rms(normal), 4),
        },
        "star_positions": star_stats["stars"],
        "notes": [
            "No names, text, runes or real-world zodiac figures are baked into the asset textures.",
            "The emission mask is editable preparation only; the static material uses Emission Strength 0.0.",
            "Primary stars carry a restrained halo in base colour and a lower-roughness response; no bloom is used.",
        ],
    }
    (review_dir / "texture_accounting.json").write_text(
        json.dumps(accounting, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "BUILT",
        spec["id"],
        "GROUPS",
        data["group_count"],
        "NEW",
        data["new_group_count"],
        "STARS",
        data["constellation_star_count"],
        "SUPPORT",
        data["support_detail_count"],
        "SEAM_RMS",
        accounting["seam_rms_255"],
        flush=True,
    )
    return accounting


def main() -> None:
    REVIEW.mkdir(parents=True, exist_ok=True)
    TEXTURES_ROOT.mkdir(parents=True, exist_ok=True)

    print("BUILDING SHARED C2 SURFACE", flush=True)
    rng = np.random.default_rng(SURFACE_SEED)
    surface = base.build_refined_surface(rng)
    print("BUILDING GRATICULE", flush=True)
    coord = base.build_coordinate_mask()
    summary = []
    for spec in VARIANTS:
        summary.append(build_candidate(spec, surface, coord))
    (REVIEW / "refinement_pass2_texture_summary.json").write_text(
        json.dumps(
            {
                "schema": "meridian_nexus_stage2_refinement_pass2_texture_summary_v1",
                "base_candidate": "candidate_02_balanced",
                "surface_seed": SURFACE_SEED,
                "variants": summary,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("REFINEMENT_PASS2_ATLAS_PASS True", flush=True)


if __name__ == "__main__":
    main()
