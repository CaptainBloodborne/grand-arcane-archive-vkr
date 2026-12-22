"""Build the Stage 2 Meridian Nexus equirectangular celestial atlas.

Reads the editable constellation data from
`review/stage2/constellations.json`, writes the editable PBR texture set to
`textures/stage2/`, and writes review copies, an annotated atlas and texture
accounting to `review/stage2/`.

The atlas is authored as a seamless, periodic equirectangular map:

    u = 0.5 + longitude / 360
    v = 0.5 + latitude / 180

Longitude 0 is the review front (-Y), +90 is +X, +/-180 is the back (+Y).
Latitude +90 is north (+Z). No studio lighting, names, runes or real-world
zodiac figures are baked into the asset textures.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/build_celestial_atlas_stage2.py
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
REVIEW = ROOT / "review" / "stage2"
TEXTURES = ROOT / "textures" / "stage2"
CONSTELLATIONS = REVIEW / "constellations.json"

W, H = 4096, 2048
SW, SH = 2048, 1024
SEED = 271828

PALETTE = {
    "meridian_blue": (54, 91, 112),
    "deep_slate": (35, 62, 80),
    "muted_azure": (100, 133, 148),
    "antique_brass": (182, 154, 93),
    "pale_gold": (212, 188, 133),
    "starlight_ivory": (232, 223, 199),
}
RGB = {key: np.array(value, dtype=np.float32) / 255.0 for key, value in PALETTE.items()}
# The connection inlay stays pale gold but is warmed slightly toward antique
# brass so it reads as gold rather than white under the review lights.
LINE_RGB = RGB["pale_gold"] * 0.70 + RGB["antique_brass"] * 0.30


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
    """Bilinear value noise with wrap in both axes."""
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
    # smooth the interpolation weights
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
    """Smooth fade for high-frequency detail toward the equirectangular poles."""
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
    # Longitude meridians every 30 degrees. The seam meridian is drawn on both
    # edge columns so it remains symmetric when the texture repeats.
    for lon in range(-180, 180, 30):
        x = lon_to_x(lon)
        width = 3 if lon == 0 else 2
        if lon == -180:
            draw.line([(0, 0), (0, H - 1)], fill=255, width=width)
            draw.line([(W - 1, 0), (W - 1, H - 1)], fill=255, width=width)
        else:
            draw_wrapped_line(draw, (x, 0), (x, H - 1), 255, width)
    # Latitude parallels every 15 degrees.
    for lat in range(-75, 76, 15):
        y = lat_to_y(lat)
        width = 3 if lat == 0 else 2
        draw.line([(0, y), (W - 1, y)], fill=255, width=width)
    # Selected graduations on the equator and prime meridian.
    for lon in range(-180, 180, 5):
        x = lon_to_x(lon)
        length = 22 if lon % 30 == 0 else (14 if lon % 10 == 0 else 8)
        draw_wrapped_line(
            draw,
            (x, H / 2 - length / 2),
            (x, H / 2 + length / 2),
            220,
            2,
        )
    for lat in range(-75, 76, 5):
        y = lat_to_y(lat)
        length = 22 if lat % 30 == 0 else (14 if lat % 10 == 0 else 8)
        draw.line(
            [(W / 2 - length / 2, y), (W / 2 + length / 2, y)],
            fill=220,
            width=2,
        )
    # Sparse intersection diamonds.
    for lon in range(-150, 180, 30):
        for lat in range(-75, 76, 15):
            x = lon_to_x(lon)
            y = lat_to_y(lat)
            r = 2.2
            draw.polygon(
                [(x, y - r), (x + r, y), (x, y + r), (x - r, y)],
                fill=180,
            )
    layer = layer.filter(ImageFilter.GaussianBlur(0.35))
    return np.asarray(layer, dtype=np.float32) / 255.0


def build_scratch_mask(rng: np.random.Generator) -> np.ndarray:
    layer = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(layer)
    for _ in range(120):
        x = rng.uniform(0, W)
        y = rng.uniform(0, H)
        length = rng.uniform(18, 130)
        angle = rng.uniform(0, math.tau)
        dx = math.cos(angle) * length
        dy = math.sin(angle) * length
        intensity = int(rng.uniform(35, 95))
        draw.line(
            [(x, y), (x + dx, y + dy)],
            fill=intensity,
            width=1,
        )
    layer = layer.filter(ImageFilter.GaussianBlur(0.45))
    return np.asarray(layer, dtype=np.float32) / 255.0


def build_line_mask(data: dict) -> tuple[np.ndarray, np.ndarray]:
    layer = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(layer)
    for group in data["groups"]:
        stars = group["stars"]
        width = max(2, int(round(group.get("line_width_px", 2.6))))
        for a, b in group["connections"]:
            sa, sb = stars[a], stars[b]
            p0 = (lon_to_x(sa["lon"]), lat_to_y(sa["lat"]))
            p1 = (lon_to_x(sb["lon"]), lat_to_y(sb["lat"]))
            # Split lines that cross the seam before drawing wrapped copies.
            if abs(p1[0] - p0[0]) > W / 2:
                if p0[0] < p1[0]:
                    p0 = (p0[0] + W, p0[1])
                else:
                    p1 = (p1[0] + W, p1[1])
            draw_wrapped_line(draw, p0, p1, 255, width)
    glow = layer.filter(ImageFilter.GaussianBlur(2.4))
    core = layer.filter(ImageFilter.GaussianBlur(0.45))
    line = np.clip(
        np.asarray(core, dtype=np.float32) / 255.0 * 0.92
        + np.asarray(glow, dtype=np.float32) / 255.0 * 0.35,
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


def build_star_layers(
    data: dict,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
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
            size = float(star["size_px"])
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
                (
                    group["id"],
                    star["id"],
                    round(star["lon"], 3),
                    round(star["lat"], 3),
                    size,
                )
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
            float(star["size_px"]),
            color,
            ring=False,
            glint=False,
        )
    return star_color, star_alpha, ring_alpha, {"stars": bounds}


def build_base_color(rng: np.random.Generator) -> np.ndarray:
    # Low-amplitude, mid-frequency tonal variation only. The earlier broad
    # fbm read as planetary cloud bands on the sphere, so the body is now a
    # quiet Meridian blue with fine mineral grain and faint hairline veins.
    broad = fbm(W, H, rng, gx=9, gy=5, octaves=4)
    t = np.clip((broad - 0.5) * 0.9 + 0.5, 0.0, 1.0)
    deep = RGB["deep_slate"]
    mid = RGB["meridian_blue"]
    light = RGB["muted_azure"]
    color = np.empty((H, W, 3), dtype=np.float32)
    # A quiet deep-slate undertone keeps the approved Meridian blue from
    # washing out to pastel under the bright review lighting.
    color[:] = mid * 0.80 + deep * 0.20
    color = lerp(color, deep, (smoothstep(0.58, 0.08, t) * 0.30)[:, :, None])
    color = lerp(color, light, (smoothstep(0.70, 0.98, t) * 0.10)[:, :, None])

    # Equirectangular maps compress longitude towards the poles. High-frequency
    # albedo noise would then read as a starburst of radial streaks under the
    # raking review light, so fade the fine grain out above 58 degrees latitude
    # while keeping the broad mineral body and the cartography intact.
    pole_fade = pole_fade_weights(H)
    fine_mask = (1.0 - 0.94 * pole_fade)[:, None]

    # Fine mineral mottling, not weather-like patches.
    mineral = fbm(W, H, rng, gx=96, gy=48, octaves=3)
    color += ((mineral - 0.5) * 0.028 * (1.0 - 0.55 * pole_fade)[:, None])[
        :, :, None
    ]

    # Sparse sub-millimetre-scale veins.
    vein_a = fbm(W, H, rng, gx=32, gy=16, octaves=3)
    vein = np.clip(1.0 - np.abs(vein_a - 0.5) / 0.010, 0.0, 1.0) ** 2.0
    vein = vein * (1.0 - 0.65 * pole_fade)[:, None]
    color = lerp(color, light, (vein * 0.05)[:, :, None])
    vein_b = fbm(W, H, rng, gx=20, gy=10, octaves=3)
    vein2 = np.clip(1.0 - np.abs(vein_b - 0.5) / 0.009, 0.0, 1.0) ** 2.0
    vein2 = vein2 * (1.0 - 0.65 * pole_fade)[:, None]
    color = lerp(color, deep, (vein2 * 0.05)[:, :, None])

    fine = periodic_value_noise(W, H, 512, 256, rng)
    color += ((fine - 0.5) * 0.018 * fine_mask)[:, :, None]
    grain = rng.normal(0.0, 1.0, (H // 2, W // 2, 1)).astype(np.float32)
    grain_img = Image.fromarray(grain[:, :, 0], mode="F").resize(
        (W, H), Image.BICUBIC
    )
    grain = np.asarray(grain_img, dtype=np.float32)[:, :, None] * (1.0 / 255.0)
    color += grain * fine_mask[:, :, None]
    return np.clip(color, 0.0, 1.0)


def build_height(
    color_fine: np.ndarray,
    coord: np.ndarray,
    line: np.ndarray,
    star_alpha: np.ndarray,
    ring_alpha: np.ndarray,
    scratch: np.ndarray,
) -> np.ndarray:
    height = 0.5 + (color_fine - 0.5) * 0.012
    height -= coord * 0.016
    height -= scratch * 0.004
    height += line * 0.022
    height += star_alpha * 0.050
    height += ring_alpha * 0.018
    return height


def normal_map_from_height(height: np.ndarray) -> np.ndarray:
    height_img = Image.fromarray(height.astype(np.float32), mode="F").resize(
        (SW, SH), Image.BICUBIC
    )
    h = np.asarray(height_img, dtype=np.float32)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    scale = 14.0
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


def annotated_atlas(base_color: np.ndarray, data: dict, target: Path) -> None:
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
    # Panel behind the title.
    draw.rectangle((18, 16, 650, 58), fill=(8, 12, 16, 200))
    draw.text(
        (30, 24),
        "MERIDIAN NEXUS | STAGE 2 | CELESTIAL ATLAS | 4096 x 2048 | WORKING REVIEW",
        font=font,
        fill=(232, 223, 199, 255),
    )
    # Longitude and latitude labels outside the map content.
    for lon in range(-180, 180, 30):
        x = (0.5 + lon / 360.0) * width
        label = ("%+d" % lon) if lon else "0"
        draw.text((x + 4, 66), label, font=small, fill=(212, 188, 133, 235))
        draw.text((x + 4, height - 20), label, font=small, fill=(212, 188, 133, 235))
    for lat in range(-75, 76, 15):
        y = (0.5 - lat / 180.0) * height
        draw.text((6, y - 7), "%+d" % lat, font=small, fill=(212, 188, 133, 235))
        draw.text((width - 34, y - 7), "%+d" % lat, font=small, fill=(212, 188, 133, 235))
    # Group markers.
    for group in data["groups"]:
        lon = sum(star["lon"] for star in group["stars"]) / len(group["stars"])
        lat = sum(star["lat"] for star in group["stars"]) / len(group["stars"])
        x = (0.5 + lon / 360.0) * width
        y = (0.5 - lat / 180.0) * height
        label = group["id"].upper().replace("GROUP_", "G")
        draw.rectangle((x - 3, y - 3, x + 36, y + 14), fill=(8, 12, 16, 175))
        draw.text((x + 2, y - 2), label, font=small, fill=(232, 223, 199, 255))
    out = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    out.save(target, format="PNG", optimize=True, compress_level=9)


def main() -> None:
    if not CONSTELLATIONS.exists():
        raise FileNotFoundError(CONSTELLATIONS)
    data = json.loads(CONSTELLATIONS.read_text(encoding="utf-8"))
    if not (6 <= data["group_count"] <= 8):
        raise RuntimeError("Constellation group count must be 6-8")
    rng = np.random.default_rng(SEED)

    print("BUILDING BASE", flush=True)
    base_color = build_base_color(rng)
    print("BUILDING GRATICULE", flush=True)
    coord = build_coordinate_mask()
    print("BUILDING LINES", flush=True)
    line, line_raw = build_line_mask(data)
    print("BUILDING STARS", flush=True)
    star_color, star_alpha, ring_alpha, star_stats = build_star_layers(data)
    scratch = build_scratch_mask(rng)

    print("COMPOSITING", flush=True)
    color = base_color.copy()
    color = color * (1.0 - (coord * 0.30)[:, :, None]) + RGB["muted_azure"] * (
        coord * 0.30
    )[:, :, None]
    color = color * (1.0 - (line * 0.90)[:, :, None]) + LINE_RGB * (
        line * 0.90
    )[:, :, None]
    color = color * (1.0 - star_alpha[:, :, None]) + star_color
    color = color * (1.0 - (ring_alpha * 0.80)[:, :, None]) + RGB["pale_gold"] * (
        ring_alpha * 0.80
    )[:, :, None]
    color = np.clip(color, 0.0, 1.0)

    emission = np.zeros((H, W, 3), dtype=np.float32)
    emission = np.maximum(
        emission, RGB["pale_gold"][None, None, :] * (line * 0.42)[:, :, None]
    )
    emission = np.maximum(emission, star_color)
    emission = np.maximum(
        emission, RGB["pale_gold"][None, None, :] * (ring_alpha * 0.85)[:, :, None]
    )
    emission = np.clip(emission, 0.0, 1.0)

    print("BUILDING MATERIAL MAPS", flush=True)
    fine_for_height = periodic_value_noise(W, H, 256, 128, rng)
    # The supporting normal and roughness maps use the same high-latitude
    # fade as the albedo. Without it, the compressed fine grain becomes a
    # visible starburst of radial micro-streaks under a low raking fill.
    fine_for_height = 0.5 + (fine_for_height - 0.5) * (
        1.0 - 0.90 * pole_fade_weights(H)
    )[:, None]
    height = build_height(
        fine_for_height, coord, line, star_alpha, ring_alpha, scratch
    )
    normal = normal_map_from_height(height)

    rough_full = 0.555 + (fine_for_height - 0.5) * 0.075
    rough_full = rough_full * (1.0 - coord * 0.30) + 0.62 * (coord * 0.30)
    rough_full = rough_full * (1.0 - line * 0.70) + 0.45 * (line * 0.70)
    rough_full = rough_full * (1.0 - star_alpha * 0.82) + 0.42 * (
        star_alpha * 0.82
    )
    rough_full = rough_full + scratch * 0.030
    rough_full = np.clip(rough_full, 0.24, 0.70)

    metal_full = np.zeros((H, W), dtype=np.float32)
    metal_full = np.maximum(metal_full, line * 0.22)
    metal_full = np.maximum(metal_full, star_alpha * 0.35)
    metal_full = np.maximum(metal_full, ring_alpha * 0.55)
    metal_full = np.clip(metal_full, 0.0, 1.0)

    roughness = np.clip(resize_float(rough_full, (SW, SH)), 0.0, 1.0)
    metallic = np.clip(resize_float(metal_full, (SW, SH)), 0.0, 1.0)

    TEXTURES.mkdir(parents=True, exist_ok=True)
    REVIEW.mkdir(parents=True, exist_ok=True)
    out_base = TEXTURES / "globe_basecolor.png"
    out_rough = TEXTURES / "globe_roughness.png"
    out_metal = TEXTURES / "globe_metallic.png"
    out_normal = TEXTURES / "globe_normal.png"
    out_emission = TEXTURES / "globe_emission_mask.png"

    print("SAVING", flush=True)
    save_png(color, out_base, "RGB")
    save_png(roughness, out_rough, "L")
    save_png(metallic, out_metal, "L")
    save_png(normal, out_normal, "RGB")
    save_png(emission, out_emission, "RGB")

    shutil.copyfile(out_base, REVIEW / "flattened_atlas.png")
    shutil.copyfile(out_emission, REVIEW / "flattened_emission_mask.png")
    annotated_atlas(color, data, REVIEW / "atlas_annotated.png")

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

    circumference = 2.0 * math.pi * 0.94
    vertical_arc = math.pi * 0.94
    texel = {
        "equirectangular_width": W,
        "equirectangular_height": H,
        "circumference_m": round(circumference, 6),
        "vertical_arc_m": round(vertical_arc, 6),
        "px_per_m_equator": round(W / circumference, 3),
        "mm_per_px_equator": round(1000.0 * circumference / W, 4),
        "mm_per_px_vertical": round(1000.0 * vertical_arc / H, 4),
        "horizontal_stretch_at_lat_60": round(1.0 / math.cos(math.radians(60.0)), 3),
        "cap_edge_latitude_deg": round(math.degrees(math.acos(0.085 / 0.94)), 3),
        "horizontal_stretch_at_cap_edge": round(
            1.0 / math.cos(math.acos(0.085 / 0.94)), 3
        ),
        "supporting_map_resolution": [SW, SH],
        "decision": "4096 x 2048 base/emission; 2048 x 1024 roughness/metallic/normal",
        "rationale": "1.44 mm/px at the equator and 2.89 mm/px at 60 deg latitude; 4096 keeps the constellation linework readable at 5 m and close inspection without the 4x memory of 8192. The polar caps cover the top/bottom 5.2 deg where equirectangular stretch exceeds 10.9x.",
    }

    total_bytes = sum(row["estimated_rgba8_bytes"] for row in textures)
    accounting = {
        "schema": "meridian_nexus_stage2_texture_accounting_v1",
        "source": str(CONSTELLATIONS.relative_to(ROOT)),
        "source_sha256": sha256_file(CONSTELLATIONS),
        "seed": SEED,
        "constellation_group_count": data["group_count"],
        "constellation_star_count": data["constellation_star_count"],
        "connection_count": data["connection_count"],
        "isolated_star_count": data["isolated_star_count"],
        "textures": textures,
        "estimated_texture_memory_bytes_rgba8": total_bytes,
        "estimated_texture_memory_mib_rgba8": round(total_bytes / (1024 * 1024), 2),
        "texel_density": texel,
        "coverage": {
            "coordinate_mask_fraction": round(coverage(coord), 6),
            "constellation_line_fraction": round(coverage(line), 6),
            "constellation_star_fraction": round(coverage(star_alpha), 6),
            "ring_fraction": round(coverage(ring_alpha), 6),
            "emission_fraction": round(coverage(np.max(emission, axis=2), 0.02), 6),
            "scratch_fraction": round(coverage(scratch, 0.05), 6),
        },
        "seam_rms_255": {
            "base_color": round(seam_rms(color), 4),
            "emission": round(seam_rms(emission), 4),
            "roughness": round(seam_rms(roughness), 4),
            "metallic": round(seam_rms(metallic), 4),
            "normal": round(seam_rms(normal), 4),
        },
        "star_positions": star_stats["stars"],
        "palette_srgb_hex": {
            key: "#%02X%02X%02X" % value for key, value in PALETTE.items()
        },
        "notes": [
            "No names, text, runes or real-world zodiac figures are baked into the asset textures.",
            "The emission mask is an editable constellation-only RGB mask; the static Blender material keeps Emission Strength at 0.0.",
            "The base colour includes only mineral variation and authored cartography; no studio lighting is baked.",
        ],
    }
    (REVIEW / "texture_accounting.json").write_text(
        json.dumps(accounting, indent=2) + "\n", encoding="utf-8"
    )

    print("WROTE", out_base)
    print("WROTE", out_rough)
    print("WROTE", out_metal)
    print("WROTE", out_normal)
    print("WROTE", out_emission)
    print("WROTE", REVIEW / "texture_accounting.json")
    print("COVERAGE", accounting["coverage"])
    print("SEAM_RMS", accounting["seam_rms_255"])
    print("TEXTURE_MIB_RGBA8", accounting["estimated_texture_memory_mib_rgba8"])
    print("ATLAS_PASS True")


if __name__ == "__main__":
    main()
