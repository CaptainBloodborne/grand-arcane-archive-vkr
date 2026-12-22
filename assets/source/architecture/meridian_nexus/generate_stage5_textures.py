#!/usr/bin/env python3
"""Generate the Stage 5 export-ready mineral PBR maps.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/generate_stage5_textures.py

The four minerals are tileable 512 x 512 sets: base colour (sRGB),
roughness (Non-Color) and tangent-space normal (OpenGL +Y).  Metallic is a
constant 0.0 and is documented rather than baked.  The Blender build wires
these maps into the new mineral materials so the review file and the export
path share one texture set.
"""

from __future__ import annotations

import hashlib
import json
import math
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures", "stage5")
SIZE = 512

MATERIAL_NAMES = {
    "fire_carnelian": "MN5 | Fire carnelian",
    "frost_quartz": "MN5 | Frost quartz",
    "nature_jade": "MN5 | Nature jade",
    "arcane_fluorite": "MN5 | Arcane fluorite",
}

MINERALS = {
    "fire_carnelian": {
        "dark": (0.075, 0.008, 0.003),
        "mid": (0.36, 0.055, 0.018),
        "light": (0.78, 0.24, 0.07),
        "roughness": (0.10, 0.20),
        "seed": 11,
        "vein_freq": (3, 5),
        "vein_strength": 0.55,
    },
    "frost_quartz": {
        "dark": (0.035, 0.11, 0.14),
        "mid": (0.33, 0.56, 0.64),
        "light": (0.86, 0.96, 0.99),
        "roughness": (0.06, 0.15),
        "seed": 23,
        "vein_freq": (2, 7),
        "vein_strength": 0.45,
    },
    "nature_jade": {
        "dark": (0.006, 0.030, 0.014),
        "mid": (0.035, 0.16, 0.07),
        "light": (0.16, 0.44, 0.20),
        "roughness": (0.12, 0.22),
        "seed": 37,
        "vein_freq": (4, 3),
        "vein_strength": 0.62,
    },
    "arcane_fluorite": {
        "dark": (0.018, 0.006, 0.045),
        "mid": (0.13, 0.055, 0.27),
        "light": (0.50, 0.34, 0.76),
        "roughness": (0.08, 0.16),
        "seed": 51,
        "vein_freq": (2, 4),
        "vein_strength": 0.58,
    },
}


def tileable_noise(size: int, seed: int, octaves: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float64) / size
    field = np.zeros((size, size), dtype=np.float64)
    amplitude = 1.0
    total = 0.0
    for octave in range(octaves):
        fx = int(rng.integers(2, 5 + octave * 3))
        fy = int(rng.integers(2, 5 + octave * 3))
        px = float(rng.uniform(0.0, 2.0 * math.pi))
        py = float(rng.uniform(0.0, 2.0 * math.pi))
        wave = np.sin(2.0 * math.pi * (fx * x + fy * y) + px)
        wave += 0.6 * np.sin(2.0 * math.pi * (fy * x - fx * y) + py)
        field += amplitude * wave
        total += amplitude
        amplitude *= 0.55
    field /= total
    field = (field - field.min()) / max(field.max() - field.min(), 1e-9)
    return field


def veins(size: int, frequency: tuple[int, int], seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float64) / size
    fx, fy = frequency
    phase = float(rng.uniform(0.0, 2.0 * math.pi))
    band = np.sin(2.0 * math.pi * (fx * x + fy * y) + phase)
    band += 0.35 * np.sin(2.0 * math.pi * (2 * fy * x - fx * y) + phase * 1.7)
    band = np.exp(-np.abs(band) * 5.0)
    return (band - band.min()) / max(band.max() - band.min(), 1e-9)


def colorize(field: np.ndarray, vein: np.ndarray, spec: dict) -> np.ndarray:
    dark = np.array(spec["dark"], dtype=np.float64)
    mid = np.array(spec["mid"], dtype=np.float64)
    light = np.array(spec["light"], dtype=np.float64)
    t = np.clip(0.65 * field + 0.35 * vein, 0.0, 1.0)
    color = np.empty((*field.shape, 3), dtype=np.float64)
    lower = t < 0.5
    upper = ~lower
    a = t[lower][:, None]
    color[lower] = dark * (1.0 - a) + mid * a
    b = ((t[upper] - 0.5) * 2.0)[:, None]
    color[upper] = mid * (1.0 - b) + light * b
    grain = (field - 0.5) * 0.10
    color = np.clip(color + grain[..., None], 0.0, 1.0)
    return color


def normal_from_height(height: np.ndarray, strength: float = 1.4) -> np.ndarray:
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= length
    ny /= length
    nz /= length
    rgb = np.stack([nx, ny, nz], axis=-1) * 0.5 + 0.5
    return np.clip(rgb, 0.0, 1.0)


def save_png(path: str, array: np.ndarray) -> None:
    data = np.clip(array * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(data, mode="RGB").save(path, optimize=True)


def sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    records = []
    for name, spec in MINERALS.items():
        field = tileable_noise(SIZE, spec["seed"])
        vein = veins(SIZE, spec["vein_freq"], spec["seed"] + 100)
        base = colorize(field, vein, spec)
        roughness = spec["roughness"][0] + field * (
            spec["roughness"][1] - spec["roughness"][0]
        )
        height = 0.7 * field + 0.3 * vein
        normal = normal_from_height(height)
        maps = {
            "%s_basecolor.png" % name: (base, "sRGB", "base_color"),
            "%s_roughness.png" % name: (
                np.repeat(roughness[..., None], 3, axis=-1),
                "Non-Color",
                "roughness",
            ),
            "%s_normal.png" % name: (normal, "Non-Color", "normal"),
        }
        for filename, (array, colorspace, role) in maps.items():
            path = os.path.join(OUT, filename)
            save_png(path, array)
            records.append(
                {
                    "file": filename,
                    "material": MATERIAL_NAMES[name],
                    "role": role,
                    "colorspace": colorspace,
                    "resolution": [SIZE, SIZE],
                    "metallic": 0.0,
                    "sha256": sha256(path),
                    "bytes": os.path.getsize(path),
                }
            )
    manifest = {
        "stage": 5,
        "source": "generate_stage5_textures.py",
        "resolution": [SIZE, SIZE],
        "encoding": "PNG RGB8",
        "normal_convention": "OpenGL tangent space, +Y up",
        "metallic_strategy": "constant 0.0 for all four polished minerals",
        "records": records,
    }
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    print("WROTE", len(records), "maps to", OUT)


if __name__ == "__main__":
    main()
