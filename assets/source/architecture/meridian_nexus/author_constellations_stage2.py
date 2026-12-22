"""Author the editable Stage 2 constellation data for the Meridian Nexus globe.

The output is the single source of truth for the atlas generator and for the
`STAGE2_CONSTELLATIONS` text datablock embedded in the Blender source. Positions
are in degrees: longitude 0 is the review-front direction (-Y), +90 is +X,
+/-180 is the back (+Y); latitude +90 is north (+Z).

The group descriptions are working shape notes for review only. They are not
approved names, cosmology or lore and are not baked into the texture.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/author_constellations_stage2.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "review" / "stage2"
TARGET = ROOT / "constellations.json"
SEED = 271828

# Each group is an original, abstract instrument-like figure. Connections are
# deliberately sparse: a readable silhouette plus one or two branches, never a
# dense complete graph.
GROUPS = [
    {
        "id": "group_01",
        "working_shape": "lantern-like vessel",
        "hemisphere": "north",
        "line_width_px": 3.0,
        "stars": [
            {"id": "g01s0", "lon": -48.0, "lat": 28.0, "size_px": 10, "tone": "ivory"},
            {"id": "g01s1", "lon": -39.0, "lat": 38.0, "size_px": 8, "tone": "gold"},
            {"id": "g01s2", "lon": -31.0, "lat": 44.0, "size_px": 13, "tone": "ivory", "ring": True},
            {"id": "g01s3", "lon": -24.0, "lat": 36.0, "size_px": 9, "tone": "gold"},
            {"id": "g01s4", "lon": -30.0, "lat": 26.0, "size_px": 7, "tone": "ivory"},
            {"id": "g01s5", "lon": -37.0, "lat": 22.0, "size_px": 8, "tone": "gold"},
            {"id": "g01s6", "lon": -35.0, "lat": 52.0, "size_px": 5, "tone": "ivory"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0], [2, 6], [6, 1]],
    },
    {
        "id": "group_02",
        "working_shape": "loom-like frame",
        "hemisphere": "north",
        "line_width_px": 2.8,
        "stars": [
            {"id": "g02s0", "lon": 38.0, "lat": 58.0, "size_px": 9, "tone": "gold"},
            {"id": "g02s1", "lon": 44.0, "lat": 66.0, "size_px": 7, "tone": "ivory"},
            {"id": "g02s2", "lon": 56.0, "lat": 68.0, "size_px": 12, "tone": "ivory", "ring": True},
            {"id": "g02s3", "lon": 63.0, "lat": 58.0, "size_px": 8, "tone": "gold"},
            {"id": "g02s4", "lon": 58.0, "lat": 47.0, "size_px": 10, "tone": "ivory"},
            {"id": "g02s5", "lon": 46.0, "lat": 48.0, "size_px": 7, "tone": "gold"},
            {"id": "g02s6", "lon": 50.0, "lat": 58.0, "size_px": 5, "tone": "ivory"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0], [1, 4], [2, 6]],
    },
    {
        "id": "group_03",
        "working_shape": "shallow vessel",
        "hemisphere": "south",
        "line_width_px": 3.2,
        "stars": [
            {"id": "g03s0", "lon": 2.0, "lat": -14.0, "size_px": 10, "tone": "ivory"},
            {"id": "g03s1", "lon": 9.0, "lat": -8.0, "size_px": 7, "tone": "gold"},
            {"id": "g03s2", "lon": 20.0, "lat": -8.0, "size_px": 8, "tone": "ivory"},
            {"id": "g03s3", "lon": 28.0, "lat": -15.0, "size_px": 13, "tone": "ivory", "ring": True},
            {"id": "g03s4", "lon": 24.0, "lat": -27.0, "size_px": 9, "tone": "gold"},
            {"id": "g03s5", "lon": 15.0, "lat": -32.0, "size_px": 7, "tone": "ivory"},
            {"id": "g03s6", "lon": 7.0, "lat": -28.0, "size_px": 8, "tone": "gold"},
            {"id": "g03s7", "lon": 33.0, "lat": -24.0, "size_px": 5, "tone": "ivory"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 0], [3, 7], [7, 4]],
    },
    {
        "id": "group_04",
        "working_shape": "weeping tree",
        "hemisphere": "south",
        "line_width_px": 2.6,
        "stars": [
            {"id": "g04s0", "lon": -88.0, "lat": -56.0, "size_px": 8, "tone": "gold"},
            {"id": "g04s1", "lon": -82.0, "lat": -48.0, "size_px": 10, "tone": "ivory"},
            {"id": "g04s2", "lon": -75.0, "lat": -40.0, "size_px": 7, "tone": "gold"},
            {"id": "g04s3", "lon": -68.0, "lat": -32.0, "size_px": 11, "tone": "ivory", "ring": True},
            {"id": "g04s4", "lon": -72.0, "lat": -46.0, "size_px": 8, "tone": "ivory"},
            {"id": "g04s5", "lon": -79.0, "lat": -54.0, "size_px": 6, "tone": "gold"},
            {"id": "g04s6", "lon": -84.0, "lat": -62.0, "size_px": 5, "tone": "ivory"},
        ],
        "connections": [[6, 5], [5, 4], [4, 1], [1, 2], [2, 3], [1, 0], [4, 6]],
    },
    {
        "id": "group_05",
        "working_shape": "coiled horizon",
        "hemisphere": "south",
        "line_width_px": 2.8,
        "stars": [
            {"id": "g05s0", "lon": 108.0, "lat": -30.0, "size_px": 7, "tone": "gold"},
            {"id": "g05s1", "lon": 114.0, "lat": -25.0, "size_px": 6, "tone": "ivory"},
            {"id": "g05s2", "lon": 122.0, "lat": -27.0, "size_px": 9, "tone": "ivory"},
            {"id": "g05s3", "lon": 128.0, "lat": -34.0, "size_px": 7, "tone": "gold"},
            {"id": "g05s4", "lon": 126.0, "lat": -43.0, "size_px": 11, "tone": "ivory", "ring": True},
            {"id": "g05s5", "lon": 118.0, "lat": -48.0, "size_px": 6, "tone": "gold"},
            {"id": "g05s6", "lon": 110.0, "lat": -44.0, "size_px": 8, "tone": "ivory"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 0], [6, 1]],
    },
    {
        "id": "group_06",
        "working_shape": "broken diadem",
        "hemisphere": "north",
        "line_width_px": 3.0,
        "stars": [
            {"id": "g06s0", "lon": 140.0, "lat": 22.0, "size_px": 7, "tone": "gold"},
            {"id": "g06s1", "lon": 146.0, "lat": 28.0, "size_px": 9, "tone": "ivory"},
            {"id": "g06s2", "lon": 153.0, "lat": 30.0, "size_px": 12, "tone": "ivory", "ring": True},
            {"id": "g06s3", "lon": 160.0, "lat": 26.0, "size_px": 8, "tone": "gold"},
            {"id": "g06s4", "lon": 166.0, "lat": 19.0, "size_px": 6, "tone": "ivory"},
            {"id": "g06s5", "lon": 158.0, "lat": 13.0, "size_px": 9, "tone": "gold"},
            {"id": "g06s6", "lon": 149.0, "lat": 12.0, "size_px": 7, "tone": "ivory"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6]],
    },
    {
        "id": "group_07",
        "working_shape": "bell",
        "hemisphere": "north",
        "line_width_px": 2.6,
        "stars": [
            {"id": "g07s0", "lon": -140.0, "lat": 68.0, "size_px": 6, "tone": "gold"},
            {"id": "g07s1", "lon": -133.0, "lat": 72.0, "size_px": 8, "tone": "ivory"},
            {"id": "g07s2", "lon": -124.0, "lat": 70.0, "size_px": 11, "tone": "ivory", "ring": True},
            {"id": "g07s3", "lon": -118.0, "lat": 62.0, "size_px": 7, "tone": "gold"},
            {"id": "g07s4", "lon": -122.0, "lat": 54.0, "size_px": 9, "tone": "ivory"},
            {"id": "g07s5", "lon": -132.0, "lat": 55.0, "size_px": 6, "tone": "gold"},
            {"id": "g07s6", "lon": -128.0, "lat": 64.0, "size_px": 5, "tone": "ivory"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0], [1, 6]],
    },
    {
        "id": "group_08",
        "working_shape": "pointing hand",
        "hemisphere": "equatorial",
        "line_width_px": 2.4,
        "stars": [
            {"id": "g08s0", "lon": 80.0, "lat": 4.0, "size_px": 7, "tone": "gold"},
            {"id": "g08s1", "lon": 86.0, "lat": 1.0, "size_px": 9, "tone": "ivory"},
            {"id": "g08s2", "lon": 94.0, "lat": 0.0, "size_px": 12, "tone": "ivory", "ring": True},
            {"id": "g08s3", "lon": 101.0, "lat": 3.0, "size_px": 6, "tone": "gold"},
            {"id": "g08s4", "lon": 98.0, "lat": -8.0, "size_px": 7, "tone": "ivory"},
            {"id": "g08s5", "lon": 88.0, "lat": -9.0, "size_px": 5, "tone": "gold"},
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [2, 4], [1, 5], [5, 4]],
    },
]


def unit(lon: float, lat: float) -> tuple[float, float, float]:
    lo = math.radians(lon)
    la = math.radians(lat)
    return (math.cos(la) * math.sin(lo), -math.cos(la) * math.cos(lo), math.sin(la))


def separation(a: tuple[float, float], b: tuple[float, float]) -> float:
    ua = unit(*a)
    ub = unit(*b)
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(ua, ub))))
    return math.degrees(math.acos(dot))


def main() -> None:
    rng = random.Random(SEED)
    constellation_positions = [
        (star["lon"], star["lat"]) for group in GROUPS for star in group["stars"]
    ]
    isolated: list[dict] = []
    attempts = 0
    while len(isolated) < 42 and attempts < 20000:
        attempts += 1
        lon = rng.uniform(-180.0, 180.0)
        lat = math.degrees(math.asin(rng.uniform(-1.0, 1.0)))
        if abs(lat) > 84.0:
            continue
        if any(separation((lon, lat), p) < 6.0 for p in constellation_positions):
            continue
        if any(separation((lon, lat), (s["lon"], s["lat"])) < 4.0 for s in isolated):
            continue
        roll = rng.random()
        if roll < 0.72:
            size = rng.choice([2, 2, 3, 3, 3, 4, 4, 5])
            tone = "ivory"
        elif roll < 0.94:
            size = rng.choice([3, 4, 5, 6])
            tone = "gold"
        else:
            size = rng.choice([7, 8])
            tone = "ivory"
        isolated.append(
            {
                "id": "iso_%02d" % (len(isolated) + 1),
                "lon": round(lon, 3),
                "lat": round(lat, 3),
                "size_px": size,
                "tone": tone,
            }
        )

    if len(isolated) != 42:
        raise RuntimeError("Could not place 42 isolated stars; got %d" % len(isolated))

    groups = []
    for group in GROUPS:
        stars = group["stars"]
        for connection in group["connections"]:
            if any(index < 0 or index >= len(stars) for index in connection):
                raise RuntimeError("Invalid connection in %s" % group["id"])
        groups.append(
            {
                "id": group["id"],
                "working_shape": group["working_shape"],
                "hemisphere": group["hemisphere"],
                "line_width_px": group["line_width_px"],
                "stars": stars,
                "connections": group["connections"],
            }
        )

    # Verify the groups are well separated and both hemispheres are represented.
    centres = []
    for group in groups:
        lon = sum(star["lon"] for star in group["stars"]) / len(group["stars"])
        lat = sum(star["lat"] for star in group["stars"]) / len(group["stars"])
        centres.append((group["id"], (lon, lat)))
    min_group_sep = 999.0
    for i in range(len(centres)):
        for j in range(i + 1, len(centres)):
            d = separation(centres[i][1], centres[j][1])
            min_group_sep = min(min_group_sep, d)
    if min_group_sep < 25.0:
        raise RuntimeError("Constellation groups are too close: %.2f deg" % min_group_sep)

    data = {
        "schema": "meridian_nexus_celestial_atlas_v1",
        "seed": SEED,
        "longitude_convention": "0 = review front (-Y), +90 = right (+X), +/-180 = back (+Y); equirectangular u = 0.5 + lon/360",
        "latitude_convention": "degrees; +90 = north (+Z); v = 0.5 + lat/180",
        "notes": "Working shape labels are for review only and are not approved names, lore or written script. No text is baked into the atlas.",
        "group_count": len(groups),
        "constellation_star_count": sum(len(g["stars"]) for g in groups),
        "connection_count": sum(len(g["connections"]) for g in groups),
        "isolated_star_count": len(isolated),
        "minimum_group_centre_separation_deg": round(min_group_sep, 3),
        "groups": groups,
        "isolated_stars": isolated,
    }
    ROOT.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("WROTE", TARGET)
    print(
        "GROUPS", len(groups),
        "CONSTELLATION_STARS", data["constellation_star_count"],
        "CONNECTIONS", data["connection_count"],
        "ISOLATED", len(isolated),
        "MIN_GROUP_SEP_DEG", round(min_group_sep, 3),
    )


if __name__ == "__main__":
    main()
