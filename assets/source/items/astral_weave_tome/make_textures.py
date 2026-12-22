#!/usr/bin/env python3
"""Generate tileable PBR textures for the Astral Weave tome prototype.

All maps are authored from deterministic procedural noise. They are baked to
PNG so the Blender source uses export-compatible image textures.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / "textures"
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(20261206)


def _resize(arr: np.ndarray, size: int) -> np.ndarray:
    img = Image.fromarray(arr.astype(np.float32), mode="F")
    img = img.resize((size, size), resample=Image.Resampling.BICUBIC)
    return np.asarray(img, dtype=np.float32)


def value_noise(size: int, grid: int, rng: np.random.Generator) -> np.ndarray:
    base = rng.random((grid, grid)).astype(np.float32)
    # Wrap edges for tileability before resizing.
    base = np.pad(base, ((1, 1), (1, 1)), mode="wrap")
    base = _resize(base, size)[1:-1, 1:-1]
    return _resize(base, size) if base.shape[0] != size else base


def fbm(size: int, octaves: list[tuple[int, float]], rng: np.random.Generator) -> np.ndarray:
    total = np.zeros((size, size), dtype=np.float32)
    weight = 0.0
    for grid, amp in octaves:
        total += value_noise(size, grid, rng) * amp
        weight += amp
    return total / weight


def normalize(arr: np.ndarray) -> np.ndarray:
    lo, hi = float(arr.min()), float(arr.max())
    return (arr - lo) / max(hi - lo, 1e-6)


def gaussian_blur(arr: np.ndarray, sigma: float) -> np.ndarray:
    """Periodic Gaussian blur without SciPy, so seams stay tileable."""
    if sigma <= 0:
        return arr.astype(np.float32)
    h, w = arr.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    transfer = np.exp(-2.0 * np.pi * np.pi * sigma * sigma * (fx * fx + fy * fy))
    return np.real(np.fft.ifft2(np.fft.fft2(arr.astype(np.float32)) * transfer)).astype(np.float32)


def make_pores(size: int, rng: np.random.Generator) -> np.ndarray:
    """Soft leather pores and grain from blurred impulses at several scales."""
    out = np.zeros((size, size), dtype=np.float32)
    configs = [(6500, 0.55, 0.55), (2600, 0.95, 0.7), (1200, 1.7, 0.55)]
    for count, radius, amp in configs:
        impulse = np.zeros((size, size), dtype=np.float32)
        ys = rng.integers(0, size, count)
        xs = rng.integers(0, size, count)
        impulse[ys, xs] += rng.uniform(0.5, 1.0, count).astype(np.float32) * amp
        blurred = gaussian_blur(impulse, radius)
        out += blurred
    return normalize(out)


def make_scratches(size: int, count: int, rng: np.random.Generator) -> np.ndarray:
    """Sparse hairline scuffs, wrapped by drawing on a padded canvas."""
    canvas = Image.new("L", (size * 2, size * 2), 0)
    draw = ImageDraw.Draw(canvas)
    for _ in range(count):
        x = rng.uniform(0, size * 2)
        y = rng.uniform(0, size * 2)
        length = rng.uniform(3, 22)
        angle = rng.uniform(-0.6, 0.6) + (math.pi if rng.random() < 0.18 else 0)
        wobble = rng.uniform(-1.2, 1.2)
        pts = []
        for t in np.linspace(0, 1, 6):
            px = x + math.cos(angle) * length * t + wobble * math.sin(t * math.pi * 2)
            py = y + math.sin(angle) * length * t
            pts.append((px, py))
        value = int(rng.integers(70, 160))
        draw.line(pts, fill=value, width=1)
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.35))
    arr = np.asarray(canvas, dtype=np.float32) / 255.0
    # Fold the 2x canvas back to a tile.
    folded = arr[:size, :size] + arr[size:, :size] + arr[:size, size:] + arr[size:, size:]
    return np.clip(folded, 0, 1)


def save_rgb(path: Path, rgb: np.ndarray) -> None:
    arr = np.clip(np.asarray(rgb) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(path, optimize=True)


def save_gray(path: Path, arr: np.ndarray) -> None:
    data = np.clip(np.asarray(arr) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(data, mode="L").save(path, optimize=True)


def normal_from_height(height: np.ndarray, strength: float) -> np.ndarray:
    dx = np.gradient(height, axis=1)
    dy = np.gradient(height, axis=0)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= length
    ny /= length
    nz /= length
    return np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)


def build_leather() -> None:
    size = 1024
    low = fbm(size, [(5, 0.32), (9, 0.22), (17, 0.16), (33, 0.12), (65, 0.09), (129, 0.06), (257, 0.03)], RNG)
    mid = fbm(size, [(5, 0.2), (13, 0.25), (29, 0.25), (61, 0.2), (127, 0.1)], RNG)
    pores = make_pores(size, RNG)
    scratches = make_scratches(size, 70, RNG)
    fine = normalize(gaussian_blur(RNG.random((size, size)).astype(np.float32), 0.55))

    # Keep the large hide undulation subtle; fine pore structure should lead.
    height = normalize(0.20 * low + 0.25 * mid + 0.48 * pores + 0.07 * fine)
    normal = normal_from_height(height, strength=4.6)
    save_rgb(OUT / "leather_violet_normal_1024.png", normal)

    base = np.array([0.080, 0.050, 0.148], dtype=np.float32)  # dark muted violet, sRGB
    mottle = (low - 0.5) * 0.16 + (mid - 0.5) * 0.07
    grain = (fine - 0.5) * 0.045
    shade = (height - 0.5) * 0.08
    rgb = base[None, None, :] * (1.0 + mottle[..., None] + grain[..., None] + shade[..., None])
    # Sparse pale wear at scuffs and along high pore ridges.
    wear = np.clip(scratches * 0.75 + np.clip(pores - 0.72, 0, 1) * 0.55, 0, 1)
    wear_rgb = np.array([0.24, 0.195, 0.35], dtype=np.float32)
    rgb = rgb * (1.0 - wear[..., None] * 0.55) + wear_rgb[None, None, :] * wear[..., None] * 0.55
    # Slight warm age in the deep grain.
    age = np.clip(1.0 - height, 0, 1)[..., None]
    rgb = rgb * (1.0 - age * 0.06) + np.array([0.10, 0.068, 0.145])[None, None, :] * age * 0.06
    save_rgb(OUT / "leather_violet_albedo_1024.png", rgb)

    rough = 0.52 + (low - 0.5) * 0.12 + (mid - 0.5) * 0.06 + (fine - 0.5) * 0.04
    rough += wear * 0.12 - np.clip(height - 0.6, 0, 1) * 0.04
    save_gray(OUT / "leather_violet_roughness_1024.png", np.clip(rough, 0.25, 0.80))


def build_gold() -> None:
    size = 512
    low = fbm(size, [(7, 0.35), (19, 0.3), (47, 0.2), (97, 0.15)], RNG)
    fine = normalize(gaussian_blur(RNG.random((size, size)).astype(np.float32), 0.6))
    scratches = make_scratches(size, 38, RNG)
    rough = 0.50 + (low - 0.5) * 0.13 + (fine - 0.5) * 0.04 + scratches * 0.16
    save_gray(OUT / "gold_roughness_512.png", np.clip(rough, 0.28, 0.78))
    normal = normal_from_height(normalize(low * 0.7 + fine * 0.3), strength=1.4)
    save_rgb(OUT / "gold_normal_512.png", normal)


def build_pages() -> None:
    size = 512
    low = fbm(size, [(8, 0.4), (21, 0.3), (64, 0.2), (128, 0.1)], RNG)
    fiber = normalize(gaussian_blur(RNG.random((size, size)).astype(np.float32), 0.4))
    # Vertical page-grain striations, strongest along one axis.
    stripe = 0.5 + 0.5 * np.sin(np.linspace(0, math.pi * 2 * 90, size, dtype=np.float32))
    stripe = stripe[None, :]
    height = normalize(0.45 * low + 0.30 * fiber + 0.25 * stripe)
    normal = normal_from_height(height, strength=1.8)
    save_rgb(OUT / "paper_normal_512.png", normal)

    base = np.array([0.38, 0.310, 0.190], dtype=np.float32)
    mottle = (low - 0.5) * 0.10 + (fiber - 0.5) * 0.05
    rgb = base[None, None, :] * (1.0 + mottle[..., None])
    # Age spots: a few soft warm brown blooms.
    spots = np.zeros((size, size), dtype=np.float32)
    for _ in range(22):
        cx, cy = RNG.integers(0, size, 2)
        r = RNG.uniform(2, 12)
        yy, xx = np.mgrid[0:size, 0:size]
        spots += np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))).astype(np.float32)
    spots = np.clip(spots, 0, 1)
    rgb = rgb * (1.0 - spots[..., None] * 0.18) + np.array([0.26, 0.19, 0.10])[None, None, :] * spots[..., None] * 0.18
    save_rgb(OUT / "paper_albedo_512.png", rgb)
    save_gray(OUT / "paper_roughness_512.png", np.clip(0.66 + (low - 0.5) * 0.1 + spots * 0.08, 0.45, 0.9))


if __name__ == "__main__":
    build_leather()
    build_gold()
    build_pages()
    print("Wrote textures to", OUT)
    for p in sorted(OUT.glob("*.png")):
        with Image.open(p) as im:
            print(f"  {p.name}: {im.size[0]}x{im.size[1]} {im.mode}")
