"""Build the Stage 2 celestial-globe refinement atlas candidates.

The three candidates share one refined mineral surface and material response so
the comparison isolates the celestial composition:

* candidate_01_smooth   - approved Stage 2 constellations and graticule,
                          unchanged, on the refined surface.
* candidate_02_balanced - nine groups with five primary front groups, four
                          smaller side/back groups and restrained secondary
                          astronomical markings.
* candidate_03_rich     - the balanced composition plus four small satellite
                          groups and a few more secondary markings.

Outputs, per candidate:

    textures/stage2_refinement/<candidate_id>/globe_*.png
    review/stage2_refinement/<candidate_id>/flattened_atlas.png
    review/stage2_refinement/<candidate_id>/flattened_emission_mask.png
    review/stage2_refinement/<candidate_id>/atlas_annotated.png
    review/stage2_refinement/<candidate_id>/texture_accounting.json

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/build_celestial_atlas_stage2_refinement.py
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
REVIEW = ROOT / "review" / "stage2_refinement"
TEXTURES_ROOT = ROOT / "textures" / "stage2_refinement"

W, H = 4096, 2048
SW, SH = 2048, 1024
SURFACE_SEED = 161803

# Refined Meridian palette. The body moves one step deeper and slightly bluer
# than the approved Stage 2 atlas so it sits with the limestone and teal enamel
# instead of reading as a pale painted sphere under the review key.
PALETTE = {
    "deep_meridian": (18, 39, 55),
    "meridian_blue": (34, 64, 86),
    "muted_azure": (68, 100, 120),
    "antique_brass": (182, 154, 93),
    "pale_gold": (214, 190, 136),
    "starlight_ivory": (233, 225, 204),
}
RGB = {key: np.array(value, dtype=np.float32) / 255.0 for key, value in PALETTE.items()}
LINE_RGB = RGB["pale_gold"] * 0.70 + RGB["antique_brass"] * 0.30

CANDIDATES = [
    {
        "id": "candidate_01_smooth",
        "label": "Candidate 1 - Smooth Surface",
        "source": REVIEW / "candidate_01_smooth" / "constellations.json",
        "graticule_strength": 0.30,
        "line_scale": 1.00,
        "star_scale": 1.00,
        "line_core": 0.92,
        "line_glow": 0.35,
        "line_opacity": 0.90,
        "line_pale": 0.70,
        "line_brass": 0.30,
        "annotation_strength": 0.00,
        "legacy_artwork": True,
        "note": (
            "Approved Stage 2 constellation positions, sizes, graticule and "
            "absence of secondary markings are preserved exactly. Only the "
            "mineral surface and material response are refined."
        ),
    },
    {
        "id": "candidate_02_balanced",
        "label": "Candidate 2 - Balanced Celestial Atlas",
        "source": REVIEW / "candidate_02_balanced" / "constellations.json",
        "graticule_strength": 0.24,
        "line_scale": 1.22,
        "star_scale": 1.34,
        "line_core": 0.95,
        "line_glow": 0.24,
        "line_opacity": 0.93,
        "line_pale": 0.76,
        "line_brass": 0.24,
        "annotation_strength": 1.00,
        "legacy_artwork": False,
        "note": (
            "Five primary groups read from the front; four smaller groups "
            "cover the sides and back. Three small halos, two dotted arcs and "
            "two graduated arcs supply restrained secondary markings."
        ),
    },
    {
        "id": "candidate_03_rich",
        "label": "Candidate 3 - Rich Celestial Atlas",
        "source": REVIEW / "candidate_03_rich" / "constellations.json",
        "graticule_strength": 0.23,
        "line_scale": 1.18,
        "star_scale": 1.26,
        "line_core": 0.95,
        "line_glow": 0.22,
        "line_opacity": 0.93,
        "line_pale": 0.76,
        "line_brass": 0.24,
        "annotation_strength": 1.00,
        "legacy_artwork": False,
        "note": (
            "Adds four small satellite groups and a few more secondary "
            "markings to the balanced composition without enlarging the "
            "primary groups or filling the negative space."
        ),
    },
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    return a + (b - a) * t


def periodic_value_noise(
    width: int, height: int, gx: int, gy: int, rng: np.random.Generator
) -> np.ndarray:
    gx = max(2, int(gx))
    gy = max(2, int(gy))
    base = rng.random((gy, gx), dtype=np.float32)
    x = (np.arange(width, dtype=np.float32) + 0.5) * gx / width
    y = (np.arange(height, dtype=np.float32) + 0.5) * gy / height
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    fx = x - x0
    fy = y - y0
    x0 %= gx
    y0 %= gy
    x1 = (x0 + 1) % gx
    y1 = (y0 + 1) % gy
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    top = lerp(base[y0][:, x0], base[y0][:, x1], fx[None, :])
    bottom = lerp(base[y1][:, x0], base[y1][:, x1], fx[None, :])
    return lerp(top, bottom, fy[:, None])


def fbm(
    width: int,
    height: int,
    rng: np.random.Generator,
    gx: int,
    gy: int,
    octaves: int,
) -> np.ndarray:
    out = np.zeros((height, width), dtype=np.float32)
    amplitude = 1.0
    total = 0.0
    for octave in range(octaves):
        frequency = 1 << octave
        out += periodic_value_noise(
            width, height, gx * frequency, max(2, gy * frequency), rng
        ) * amplitude
        total += amplitude
        amplitude *= 0.5
    out /= total
    low, high = float(out.min()), float(out.max())
    if high - low < 1e-6:
        return np.zeros_like(out)
    return (out - low) / (high - low)


def lon_to_x(lon_deg: float) -> float:
    return (0.5 + float(lon_deg) / 360.0) * W


def lat_to_y(lat_deg: float) -> float:
    return (0.5 - float(lat_deg) / 180.0) * H


def pole_fade_weights(height: int, start: float = 58.0, end: float = 85.0) -> np.ndarray:
    latitude = ((np.arange(height, dtype=np.float32) + 0.5) / height) * 180.0 - 90.0
    fade = np.clip((np.abs(latitude) - start) / (end - start), 0.0, 1.0)
    return fade * fade * (3.0 - 2.0 * fade)


def angular_distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    lo1, la1 = math.radians(a[0]), math.radians(a[1])
    lo2, la2 = math.radians(b[0]), math.radians(b[1])
    dot = (
        math.sin(la1) * math.sin(la2)
        + math.cos(la1) * math.cos(la2) * math.cos(lo1 - lo2)
    )
    return math.degrees(math.acos(max(-1.0, min(1.0, dot))))


def draw_wrapped_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    fill: int,
    width: int,
) -> None:
    for offset in (-W, 0, W):
        draw.line(
            [(p0[0] + offset, p0[1]), (p1[0] + offset, p1[1])],
            fill=fill,
            width=width,
        )


def build_coordinate_mask() -> np.ndarray:
    layer = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(layer)
    for lon in range(-180, 180, 30):
        x = lon_to_x(lon)
        width = 3 if lon == 0 else 2
        if lon == -180:
            draw.line([(0, 0), (0, H - 1)], fill=255, width=width)
            draw.line([(W - 1, 0), (W - 1, H - 1)], fill=255, width=width)
        else:
            draw_wrapped_line(draw, (x, 0), (x, H - 1), 255, width)
    for lat in range(-75, 76, 15):
        y = lat_to_y(lat)
        width = 3 if lat == 0 else 2
        draw.line([(0, y), (W - 1, y)], fill=255, width=width)
    for lon in range(-180, 180, 5):
        x = lon_to_x(lon)
        length = 22 if lon % 30 == 0 else (14 if lon % 10 == 0 else 8)
        draw_wrapped_line(
            draw, (x, H / 2 - length / 2), (x, H / 2 + length / 2), 220, 2
        )
    for lat in range(-75, 76, 5):
        y = lat_to_y(lat)
        length = 22 if lat % 30 == 0 else (14 if lat % 10 == 0 else 8)
        draw.line(
            [(W / 2 - length / 2, y), (W / 2 + length / 2, y)],
            fill=220,
            width=2,
        )
    for lon in range(-150, 180, 30):
        for lat in range(-75, 76, 15):
            x = lon_to_x(lon)
            y = lat_to_y(lat)
            r = 2.2
            draw.polygon(
                [(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=180
            )
    layer = layer.filter(ImageFilter.GaussianBlur(0.35))
    return np.asarray(layer, dtype=np.float32) / 255.0


def build_annotation_mask(data: dict) -> np.ndarray:
    """Draw restrained secondary astronomical markings as one alpha mask."""
    if not data.get("annotations"):
        return np.zeros((H, W), dtype=np.float32)
    layer = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(layer)
    px_per_deg_y = H / 180.0

    def project(lon: float, lat: float) -> tuple[float, float]:
        return lon_to_x(lon), lat_to_y(lat)

    def draw_wrapped_ellipse(bbox, fill=None, outline=None, width=1):
        for offset in (-W, 0, W):
            draw.ellipse(
                [bbox[0] + offset, bbox[1], bbox[2] + offset, bbox[3]],
                fill=fill,
                outline=outline,
                width=width,
            )

    def draw_wrapped_dot(cx: float, cy: float, radius: float, fill: int):
        for offset in (-W, 0, W):
            draw.ellipse(
                [cx + offset - radius, cy - radius, cx + offset + radius, cy + radius],
                fill=fill,
            )

    for item in data["annotations"]:
        kind = item["type"]
        lon, lat = float(item["lon"]), float(item["lat"])
        opacity = max(0.0, min(1.0, float(item.get("opacity", 0.45))))
        value = int(round(255.0 * opacity))
        if kind == "halo":
            radius = float(item["radius_deg"])
            cos_lat = max(0.25, math.cos(math.radians(lat)))
            rx = radius * (W / 360.0) / cos_lat
            ry = radius * px_per_deg_y
            cx, cy = project(lon, lat)
            draw_wrapped_ellipse(
                [cx - rx, cy - ry, cx + rx, cy + ry],
                outline=value,
                width=max(1, int(round(W / 1600.0))),
            )
        elif kind in {"dotted_arc", "graduated_arc"}:
            radius = float(item["radius_deg"])
            start = math.radians(float(item.get("start_deg", 0.0)))
            end = math.radians(float(item.get("end_deg", 180.0)))
            cos_lat = max(0.25, math.cos(math.radians(lat)))
            cx, cy = project(lon, lat)
            if kind == "dotted_arc":
                count = max(2, int(item.get("dots", 6)))
                for index in range(count):
                    angle = start + (end - start) * index / (count - 1)
                    px = cx + math.cos(angle) * radius * (W / 360.0) / cos_lat
                    py = cy - math.sin(angle) * radius * px_per_deg_y
                    draw_wrapped_dot(px, py, max(1.8, W / 1800.0), value)
            else:
                ticks = max(2, int(item.get("ticks", 4)))
                points = []
                for index in range(33):
                    angle = start + (end - start) * index / 32.0
                    px = cx + math.cos(angle) * radius * (W / 360.0) / cos_lat
                    py = cy - math.sin(angle) * radius * px_per_deg_y
                    points.append((px, py))
                for offset in (-W, 0, W):
                    draw.line(
                        [(x + offset, y) for x, y in points],
                        fill=value,
                        width=max(1, int(round(W / 1600.0))),
                    )
                for index in range(ticks):
                    angle = start + (end - start) * index / (ticks - 1)
                    inner = radius - 0.55
                    outer = radius + 0.55
                    p0 = (
                        cx + math.cos(angle) * inner * (W / 360.0) / cos_lat,
                        cy - math.sin(angle) * inner * px_per_deg_y,
                    )
                    p1 = (
                        cx + math.cos(angle) * outer * (W / 360.0) / cos_lat,
                        cy - math.sin(angle) * outer * px_per_deg_y,
                    )
                    draw_wrapped_line(draw, p0, p1, value, max(1, int(round(W / 1600.0))))
        elif kind == "pair":
            spacing = float(item.get("spacing_deg", 1.2))
            cos_lat = max(0.25, math.cos(math.radians(lat)))
            cx, cy = project(lon, lat)
            for sign in (-1.0, 1.0):
                px = cx + sign * spacing * 0.5 * (W / 360.0) / cos_lat
                draw_wrapped_dot(px, cy, max(1.8, W / 1800.0), value)
        else:
            raise RuntimeError("Unknown annotation type %s" % kind)
    layer = layer.filter(ImageFilter.GaussianBlur(0.35))
    return np.asarray(layer, dtype=np.float32) / 255.0


def build_line_mask(
    data: dict,
    scale: float,
    core_weight: float,
    glow_weight: float,
) -> tuple[np.ndarray, np.ndarray]:
    layer = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(layer)
    for group in data["groups"]:
        stars = group["stars"]
        width = max(2, int(round(group.get("line_width_px", 2.6) * scale)))
        for a, b in group["connections"]:
            sa, sb = stars[a], stars[b]
            p0 = (lon_to_x(sa["lon"]), lat_to_y(sa["lat"]))
            p1 = (lon_to_x(sb["lon"]), lat_to_y(sb["lat"]))
            if abs(p1[0] - p0[0]) > W / 2:
                if p0[0] < p1[0]:
                    p0 = (p0[0] + W, p0[1])
                else:
                    p1 = (p1[0] + W, p1[1])
            draw_wrapped_line(draw, p0, p1, 255, width)
    glow = layer.filter(ImageFilter.GaussianBlur(2.4))
    core = layer.filter(ImageFilter.GaussianBlur(0.45))
    line = np.clip(
        np.asarray(core, dtype=np.float32) / 255.0 * core_weight
        + np.asarray(glow, dtype=np.float32) / 255.0 * glow_weight,
        0.0,
        1.0,
    )
    return line, np.asarray(layer, dtype=np.float32) / 255.0


def splat_star(
    star_color: np.ndarray,
    star_alpha: np.ndarray,
    ring_alpha: np.ndarray,
    x: float,
    y: float,
    size: float,
    color: np.ndarray,
    ring: bool = False,
    glint: bool = False,
) -> None:
    radius = int(math.ceil(size * 2.2 + 3))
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
    core = np.exp(-((d / max(0.8, size * 0.30)) ** 2))
    halo = np.exp(-((d / max(1.2, size * 0.88)) ** 2)) * 0.24
    alpha = np.clip(core + halo, 0.0, 1.0)
    patch_color = color[None, None, :] * alpha[:, :, None]
    idx = np.ix_(ys, xs_mod)
    star_color[idx] = np.maximum(star_color[idx], patch_color)
    star_alpha[idx] = np.maximum(star_alpha[idx], alpha)
    if ring:
        ring_d = np.abs(d - size * 1.08)
        rd = np.exp(-((ring_d / max(0.55, size * 0.055 + 0.45)) ** 2)) * 0.42
        ring_alpha[idx] = np.maximum(ring_alpha[idx], rd)
    if glint:
        cross = (
            np.exp(-((np.abs(dx) / max(0.5, size * 0.08 + 0.35)) ** 2))
            * np.exp(-((np.abs(dy) / max(2.0, size * 1.55)) ** 2))
            + np.exp(-((np.abs(dy) / max(0.5, size * 0.08 + 0.35)) ** 2))
            * np.exp(-((np.abs(dx) / max(2.0, size * 1.55)) ** 2))
        ) * 0.16
        glint_alpha = np.clip(cross, 0.0, 1.0)
        glint_color = RGB["pale_gold"][None, None, :] * glint_alpha[:, :, None]
        star_color[idx] = np.maximum(star_color[idx], glint_color)
        star_alpha[idx] = np.maximum(star_alpha[idx], glint_alpha)


def build_star_layers(data: dict, scale: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    star_color = np.zeros((H, W, 3), dtype=np.float32)
    star_alpha = np.zeros((H, W), dtype=np.float32)
    ring_alpha = np.zeros((H, W), dtype=np.float32)
    bounds = []
    glints = {("group_01", 2), ("group_03", 3), ("group_06", 2)}
    for group in data["groups"]:
        for index, star in enumerate(group["stars"]):
            x = lon_to_x(star["lon"])
            y = lat_to_y(star["lat"])
            tone = star.get("tone", "ivory")
            color = RGB["starlight_ivory"] if tone == "ivory" else RGB["pale_gold"]
            size = float(star["size_px"]) * scale
            splat_star(
                star_color,
                star_alpha,
                ring_alpha,
                x,
                y,
                size,
                color,
                ring=bool(star.get("ring")),
                glint=(group["id"], index) in glints,
            )
            bounds.append(
                (group["id"], star["id"], round(star["lon"], 3), round(star["lat"], 3), round(size, 3))
            )
    for star in data["isolated_stars"]:
        x = lon_to_x(star["lon"])
        y = lat_to_y(star["lat"])
        tone = star.get("tone", "ivory")
        color = RGB["starlight_ivory"] if tone == "ivory" else RGB["pale_gold"]
        splat_star(
            star_color,
            star_alpha,
            ring_alpha,
            x,
            y,
            float(star["size_px"]) * (1.0 + (scale - 1.0) * 0.55),
            color,
            ring=False,
            glint=False,
        )
    return star_color, star_alpha, ring_alpha, {"stars": bounds}


def build_refined_surface(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return base colour, a quiet height field and roughness for the body.

    The body is deliberately calm: a deep Meridian blue with only a few RGB
    counts of lapidary drift, very fine mineral grain and no cloud bands or
    visible hairline veins. The polish comes from the material response and a
    low-amplitude normal, not from painted noise.
    """
    base = RGB["meridian_blue"] * 0.88 + RGB["deep_meridian"] * 0.12
    color = np.empty((H, W, 3), dtype=np.float32)
    color[:] = base

    pole_fade = pole_fade_weights(H, 60.0, 86.0)
    fine_fade = (1.0 - 0.92 * pole_fade)[:, None]

    # Broad lapidary drift: at most about two RGB counts, so it cannot read as
    # weather or cloud banding at any viewing distance.
    drift = fbm(W, H, rng, gx=5, gy=3, octaves=3)
    drift = (drift - 0.5) * 0.008
    color = lerp(
        color,
        RGB["deep_meridian"],
        np.clip(-drift * 0.65, 0.0, 0.02)[:, :, None],
    )
    color = lerp(
        color,
        RGB["muted_azure"],
        np.clip(drift * 0.55, 0.0, 0.02)[:, :, None],
    )

    # Fine mineral tone, heavily faded near the equirectangular poles.
    mineral = fbm(W, H, rng, gx=128, gy=64, octaves=2)
    color += ((mineral - 0.5) * 0.010 * fine_fade)[:, :, None]

    grain = rng.normal(0.0, 1.0, (H // 2, W // 2, 1)).astype(np.float32)
    grain_img = Image.fromarray(grain[:, :, 0], mode="F").resize(
        (W, H), Image.BICUBIC
    )
    grain = np.asarray(grain_img, dtype=np.float32)[:, :, None] * (1.0 / 255.0)
    color += grain * 0.0045 * fine_fade[:, :, None]
    color = np.clip(color, 0.0, 1.0)

    # A shallow polish height: mineral micro-relief only. Constellation relief
    # is added later at the line/star masks.
    height = 0.5 + (mineral - 0.5) * 0.0035 * fine_fade
    height += grain[:, :, 0] * 0.0012 * fine_fade

    roughness = (
        0.545
        + (mineral - 0.5) * 0.018
        + (drift - 0.5) * 0.014
        - 0.002
    )
    roughness = np.clip(roughness, 0.520, 0.568)
    return color, height, roughness


def normal_map_from_height(height: np.ndarray) -> np.ndarray:
    height_img = Image.fromarray(height.astype(np.float32), mode="F").resize(
        (SW, SH), Image.BICUBIC
    )
    h = np.asarray(height_img, dtype=np.float32)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    scale = 9.0
    nx = -dx * scale
    ny = dy * scale
    nz = np.ones_like(h)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack((nx / length, ny / length, nz / length), axis=-1)
    return np.clip(normal * 0.5 + 0.5, 0.0, 1.0)


def resize_float(array: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    if array.ndim == 2:
        img = Image.fromarray(array.astype(np.float32), mode="F")
        return np.asarray(img.resize(size, Image.BICUBIC), dtype=np.float32)
    out = []
    for channel in range(array.shape[2]):
        out.append(resize_float(array[:, :, channel], size))
    return np.stack(out, axis=-1)


def coverage(array: np.ndarray, threshold: float = 0.1) -> float:
    return float((array > threshold).mean())


def seam_rms(array: np.ndarray) -> float:
    if array.ndim == 2:
        diff = array[:, 0] - array[:, -1]
    else:
        diff = array[:, 0, :] - array[:, -1, :]
    return float(np.sqrt(np.mean(diff * diff)) * 255.0)


def save_png(array: np.ndarray, path: Path, mode: str) -> None:
    if mode == "L":
        image = Image.fromarray(np.clip(array * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="L")
    else:
        image = Image.fromarray(
            np.clip(array * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG", optimize=True, compress_level=9)


def annotated_atlas(base_color: np.ndarray, data: dict, target: Path, label: str) -> None:
    image = Image.fromarray(
        np.clip(base_color * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB"
    ).resize((2048, 1024), Image.LANCZOS)
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        font = ImageFont.truetype(font_path, 15)
        small = ImageFont.truetype(font_path, 12)
    except Exception:
        font = ImageFont.load_default()
        small = font
    width, height = image.size
    draw.rectangle((18, 16, 820, 58), fill=(8, 12, 16, 210))
    draw.text(
        (30, 24),
        "MERIDIAN NEXUS | %s | CELESTIAL ATLAS | 4096 x 2048 | WORKING REVIEW" % label,
        font=font,
        fill=(232, 223, 199, 255),
    )
    for lon in range(-180, 180, 30):
        x = (0.5 + lon / 360.0) * width
        text = ("%+d" % lon) if lon else "0"
        draw.text((x + 4, 66), text, font=small, fill=(212, 188, 133, 235))
        draw.text((x + 4, height - 20), text, font=small, fill=(212, 188, 133, 235))
    for lat in range(-75, 76, 15):
        y = (0.5 - lat / 180.0) * height
        draw.text((6, y - 7), "%+d" % lat, font=small, fill=(212, 188, 133, 235))
        draw.text((width - 34, y - 7), "%+d" % lat, font=small, fill=(212, 188, 133, 235))
    for group in data["groups"]:
        lon = sum(star["lon"] for star in group["stars"]) / len(group["stars"])
        lat = sum(star["lat"] for star in group["stars"]) / len(group["stars"])
        x = (0.5 + lon / 360.0) * width
        y = (0.5 - lat / 180.0) * height
        text = group["id"].upper().replace("GROUP_", "G")
        draw.rectangle((x - 3, y - 3, x + 36, y + 14), fill=(8, 12, 16, 175))
        draw.text((x + 2, y - 2), text, font=small, fill=(232, 223, 199, 255))
    out = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    out.save(target, format="PNG", optimize=True, compress_level=9)


def build_candidate(
    spec: dict,
    surface: tuple[np.ndarray, np.ndarray, np.ndarray],
    coord: np.ndarray,
) -> dict:
    data = json.loads(spec["source"].read_text(encoding="utf-8"))
    source_hash = sha256_file(spec["source"])
    rng = np.random.default_rng(SURFACE_SEED)

    base_color, surface_height, surface_roughness = surface
    line, line_raw = build_line_mask(
        data,
        spec["line_scale"],
        spec["line_core"],
        spec["line_glow"],
    )
    line_rgb = (
        RGB["pale_gold"] * spec["line_pale"]
        + RGB["antique_brass"] * spec["line_brass"]
    )
    star_color, star_alpha, ring_alpha, star_stats = build_star_layers(
        data, spec["star_scale"]
    )
    annotation = build_annotation_mask(data)
    annotation *= spec["annotation_strength"]

    color = base_color.copy()
    if spec["graticule_strength"] > 0.0:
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

    # Editable emission preparation only. The static Blender material keeps
    # Emission Strength at 0.0.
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
    height += star_alpha * 0.048
    height += ring_alpha * 0.016
    height += annotation * 0.004
    normal = normal_map_from_height(height)

    roughness_full = surface_roughness.copy()
    roughness_full = roughness_full * (1.0 - coord * 0.26) + 0.545 * (
        coord * 0.26
    )
    roughness_full = roughness_full * (1.0 - line * 0.66) + 0.455 * (
        line * 0.66
    )
    roughness_full = roughness_full * (1.0 - star_alpha * 0.80) + 0.430 * (
        star_alpha * 0.80
    )
    roughness_full = roughness_full * (1.0 - ring_alpha * 0.72) + 0.420 * (
        ring_alpha * 0.72
    )
    roughness_full = roughness_full * (1.0 - annotation * 0.30) + 0.480 * (
        annotation * 0.30
    )
    roughness_full = np.clip(roughness_full, 0.380, 0.580)

    metal_full = np.zeros((H, W), dtype=np.float32)
    metal_full = np.maximum(metal_full, line * 0.18)
    metal_full = np.maximum(metal_full, star_alpha * 0.20)
    metal_full = np.maximum(metal_full, ring_alpha * 0.35)
    metal_full = np.maximum(metal_full, annotation * 0.15)
    metal_full = np.clip(metal_full, 0.0, 1.0)

    roughness = np.clip(resize_float(roughness_full, (SW, SH)), 0.0, 1.0)
    metallic = np.clip(resize_float(metal_full, (SW, SH)), 0.0, 1.0)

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
    save_png(color, out_base, "RGB")
    save_png(roughness, out_rough, "L")
    save_png(metallic, out_metal, "L")
    save_png(normal, out_normal, "RGB")
    save_png(emission, out_emission, "RGB")

    shutil.copyfile(out_base, review_dir / "flattened_atlas.png")
    shutil.copyfile(out_emission, review_dir / "flattened_emission_mask.png")
    annotated_atlas(color, data, review_dir / "atlas_annotated.png", spec["label"])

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
                "sha256": sha256_file(path),
                "estimated_rgba8_bytes": size[0] * size[1] * 4,
            }
        )

    total_bytes = sum(row["estimated_rgba8_bytes"] for row in textures)
    accounting = {
        "schema": "meridian_nexus_stage2_refinement_texture_accounting_v1",
        "candidate_id": spec["id"],
        "candidate_label": spec["label"],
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
                "No painted cloud bands, broad mottling or hairline vein network.",
                "Mineral tone varies by only a few RGB counts at 4096 x 2048.",
                "Satin response relies on roughness 0.520-0.568 and low-amplitude normal detail.",
            ],
        },
        "artwork": {
            "graticule_strength": spec["graticule_strength"],
            "line_scale": spec["line_scale"],
            "star_scale": spec["star_scale"],
            "annotation_strength": spec["annotation_strength"],
            "group_count": data["group_count"],
            "constellation_star_count": data["constellation_star_count"],
            "connection_count": data["connection_count"],
            "isolated_star_count": data["isolated_star_count"],
            "annotation_count": data.get("annotation_count", 0),
            "minimum_group_centre_separation_deg": data.get(
                "minimum_group_centre_separation_deg"
            ),
            "front_group_count": data.get("front_group_count"),
            "legacy_artwork_preserved": spec["legacy_artwork"],
        },
        "textures": textures,
        "estimated_texture_memory_bytes_rgba8": total_bytes,
        "estimated_texture_memory_mib_rgba8": round(total_bytes / (1024 * 1024), 2),
        "coverage": {
            "coordinate_mask_fraction": round(coverage(coord), 6),
            "constellation_line_fraction": round(coverage(line), 6),
            "constellation_star_fraction": round(coverage(star_alpha), 6),
            "ring_fraction": round(coverage(ring_alpha), 6),
            "annotation_fraction": round(coverage(annotation, 0.03), 6),
            "emission_fraction": round(coverage(np.max(emission, axis=2), 0.02), 6),
        },
        "seam_rms_255": {
            "base_color": round(seam_rms(color), 4),
            "emission": round(seam_rms(emission), 4),
            "roughness": round(seam_rms(roughness), 4),
            "metallic": round(seam_rms(metallic), 4),
            "normal": round(seam_rms(normal), 4),
        },
        "star_positions": star_stats["stars"],
        "notes": [
            "No names, text, runes or real-world zodiac figures are baked into the asset textures.",
            "The emission mask is editable preparation only; the static material uses Emission Strength 0.0.",
            "Secondary markings are original abstract astronomical accents, not zodiac symbols.",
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
        "STARS",
        data["constellation_star_count"],
        "ANNOTATIONS",
        data.get("annotation_count", 0),
        "SEAM_RMS",
        accounting["seam_rms_255"],
        flush=True,
    )
    return accounting


def main() -> None:
    REVIEW.mkdir(parents=True, exist_ok=True)
    TEXTURES_ROOT.mkdir(parents=True, exist_ok=True)

    print("BUILDING SHARED SURFACE", flush=True)
    rng = np.random.default_rng(SURFACE_SEED)
    surface = build_refined_surface(rng)
    print("BUILDING GRATICULE", flush=True)
    coord = build_coordinate_mask()
    summary = []
    for spec in CANDIDATES:
        summary.append(build_candidate(spec, surface, coord))
    (REVIEW / "refinement_texture_summary.json").write_text(
        json.dumps(
            {
                "schema": "meridian_nexus_stage2_refinement_texture_summary_v1",
                "surface_seed": SURFACE_SEED,
                "candidates": summary,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("REFINEMENT_ATLAS_PASS True", flush=True)


if __name__ == "__main__":
    main()
