"""Author the Stage 2 globe refinement Pass 2 constellation sources.

Candidate C2 (Balanced Celestial Atlas) is the working base. All nine C2
groups are preserved exactly. Three nested variants add small/medium groups,
supporting astronomical marks and an explicit star hierarchy:

* variant_a_moderate  - C2 + 6 new groups, 10 support marks, 48 background stars
* variant_b_balanced  - C2 + 8 new groups, 14 support marks, 52 background stars
* variant_c_maximum   - C2 + 10 new groups, 18 support marks, 56 background stars

Working shape labels are review notes only. They are never baked into the
textures as names, text or lore.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/author_stage2_refinement_pass2_constellations.py
"""

from __future__ import annotations

import copy
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_SOURCE = (
    ROOT
    / "review"
    / "stage2_refinement"
    / "candidate_02_balanced"
    / "constellations.json"
)
TARGET = ROOT / "review" / "stage2_refinement_pass2"
SEED = 161803

# New Pass 2 groups. All are deliberately smaller than the C2 primary groups:
# five or six stars, one subtle ringed primary, and a short connected figure.
GROUPS_NEW = [
    {
        "id": "group_10",
        "working_shape": "lantern bearer, diamond lantern with a short tail",
        "hemisphere": "north",
        "anchor": (-72.0, 38.0),
        "line_width_px": 3.2,
        "stars": [
            (-8.0, 2.0, 4.0, "gold", False),
            (-5.0, 6.0, 6.0, "ivory", False),
            (-1.0, 9.0, 10.0, "ivory", True),
            (3.0, 7.0, 6.0, "gold", False),
            (7.0, 2.0, 5.0, "ivory", False),
            (1.0, -4.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 1]],
    },
    {
        "id": "group_11",
        "working_shape": "river gate, two posts and a shallow arch",
        "hemisphere": "south",
        "anchor": (-78.0, -18.0),
        "line_width_px": 3.0,
        "stars": [
            (-8.0, 3.0, 4.0, "gold", False),
            (-5.0, 7.0, 6.0, "ivory", False),
            (0.0, 5.0, 9.0, "ivory", True),
            (5.0, 7.0, 5.0, "gold", False),
            (8.0, 3.0, 4.0, "ivory", False),
            (0.0, -4.0, 6.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 0]],
    },
    {
        "id": "group_12",
        "working_shape": "copper falcon, open wing over a small body",
        "hemisphere": "north",
        "anchor": (75.0, 38.0),
        "line_width_px": 3.2,
        "stars": [
            (-8.0, 2.0, 4.0, "gold", False),
            (-4.0, 6.0, 6.0, "ivory", False),
            (1.0, 8.0, 10.0, "ivory", True),
            (6.0, 5.0, 6.0, "gold", False),
            (8.0, -1.0, 5.0, "ivory", False),
            (0.0, -5.0, 6.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 1]],
    },
    {
        "id": "group_13",
        "working_shape": "tidal lens, shallow oval with a bright centre",
        "hemisphere": "south",
        "anchor": (82.0, -22.0),
        "line_width_px": 3.0,
        "stars": [
            (-7.0, 1.0, 4.0, "gold", False),
            (-3.0, 5.0, 6.0, "ivory", False),
            (1.0, 3.0, 9.0, "ivory", True),
            (6.0, 5.0, 5.0, "gold", False),
            (4.0, -3.0, 6.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [2, 4], [4, 0]],
    },
    {
        "id": "group_14",
        "working_shape": "north reliquary, roofed shrine with a floor star",
        "hemisphere": "north",
        "anchor": (150.0, 55.0),
        "line_width_px": 3.0,
        "stars": [
            (-8.0, 2.0, 4.0, "gold", False),
            (-4.0, 6.0, 6.0, "ivory", False),
            (0.0, 8.0, 9.0, "ivory", True),
            (5.0, 5.0, 6.0, "gold", False),
            (8.0, 0.0, 4.0, "ivory", False),
            (0.0, -4.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 1]],
    },
    {
        "id": "group_15",
        "working_shape": "southern keystone, five-star wedge",
        "hemisphere": "south",
        "anchor": (-150.0, -5.0),
        "line_width_px": 2.9,
        "stars": [
            (-7.0, 3.0, 4.0, "gold", False),
            (-3.0, 6.0, 6.0, "ivory", False),
            (1.0, 4.0, 9.0, "ivory", True),
            (6.0, 6.0, 5.0, "gold", False),
            (3.0, -3.0, 6.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [2, 4], [4, 0]],
    },
    {
        "id": "group_16",
        "working_shape": "western seal, small gate with a central jewel",
        "hemisphere": "equatorial",
        "anchor": (-58.0, 2.0),
        "line_width_px": 3.0,
        "stars": [
            (-8.0, 0.0, 4.0, "gold", False),
            (-4.0, 4.0, 6.0, "ivory", False),
            (0.0, 6.0, 9.0, "ivory", True),
            (5.0, 4.0, 6.0, "gold", False),
            (8.0, 0.0, 4.0, "ivory", False),
            (0.0, -5.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 1]],
    },
    {
        "id": "group_17",
        "working_shape": "polar crown, compact five-star diadem",
        "hemisphere": "north",
        "anchor": (-8.0, 70.0),
        "line_width_px": 2.8,
        "stars": [
            (-6.0, 0.0, 4.0, "gold", False),
            (-2.0, 4.0, 6.0, "ivory", False),
            (3.0, 5.0, 9.0, "ivory", True),
            (7.0, 1.0, 5.0, "gold", False),
            (1.0, -4.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [2, 4], [4, 0]],
    },
    {
        "id": "group_18",
        "working_shape": "eastern helm, small five-star visor",
        "hemisphere": "equatorial",
        "anchor": (62.0, -2.0),
        "line_width_px": 3.0,
        "stars": [
            (-7.0, 2.0, 4.0, "gold", False),
            (-3.0, 5.0, 6.0, "ivory", False),
            (1.0, 5.0, 9.0, "ivory", True),
            (6.0, 2.0, 5.0, "gold", False),
            (2.0, -4.0, 6.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 1]],
    },
    {
        "id": "group_19",
        "working_shape": "south lamp, low five-star lantern",
        "hemisphere": "south",
        "anchor": (30.0, -68.0),
        "line_width_px": 2.8,
        "stars": [
            (-6.0, 1.0, 4.0, "gold", False),
            (-2.0, 5.0, 6.0, "ivory", False),
            (3.0, 4.0, 9.0, "ivory", True),
            (6.0, -1.0, 5.0, "gold", False),
            (0.0, -5.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [2, 4], [4, 0]],
    },
]

# Supporting marks are intentionally quiet: tiny clusters, circular markers,
# short dotted arcs and paired points. None may exceed 0.5 opacity.
SUPPORT_A = [
    {"type": "cluster", "lon": -52.0, "lat": 52.0, "radius_deg": 1.6, "count": 5, "rotation_deg": 15.0, "opacity": 0.42},
    {"type": "circle", "lon": 58.0, "lat": -50.0, "radius_deg": 2.2, "opacity": 0.42},
    {"type": "dotted_arc", "lon": 145.0, "lat": -28.0, "radius_deg": 4.5, "start_deg": 40.0, "end_deg": 100.0, "dots": 6, "opacity": 0.38},
]
SUPPORT_B = SUPPORT_A + [
    {"type": "cluster", "lon": 55.0, "lat": 52.0, "radius_deg": 1.4, "count": 4, "rotation_deg": 40.0, "opacity": 0.40},
    {"type": "circle", "lon": -112.0, "lat": 44.0, "radius_deg": 2.0, "opacity": 0.40},
    {"type": "dotted_arc", "lon": -148.0, "lat": 18.0, "radius_deg": 4.2, "start_deg": 210.0, "end_deg": 265.0, "dots": 5, "opacity": 0.36},
    {"type": "pair", "lon": 18.0, "lat": 50.0, "spacing_deg": 1.0, "opacity": 0.40},
]
SUPPORT_C = SUPPORT_B + [
    {"type": "cluster", "lon": 45.0, "lat": 62.0, "radius_deg": 1.5, "count": 5, "rotation_deg": 0.0, "opacity": 0.38},
    {"type": "circle", "lon": 120.0, "lat": -50.0, "radius_deg": 1.9, "opacity": 0.38},
    {"type": "dotted_arc", "lon": -60.0, "lat": -60.0, "radius_deg": 4.0, "start_deg": 80.0, "end_deg": 140.0, "dots": 5, "opacity": 0.36},
    {"type": "pair", "lon": -40.0, "lat": -62.0, "spacing_deg": 1.2, "opacity": 0.36},
]

VIEW_DIRECTIONS = {
    "front": (0.0, 0.0),
    "right_three_quarter": (45.0, 10.0),
    "right": (90.0, 0.0),
    "rear": (180.0, 0.0),
    "left": (-90.0, 0.0),
    "left_three_quarter": (-45.0, 10.0),
}


def unit(lon: float, lat: float) -> tuple[float, float, float]:
    longitude = math.radians(lon)
    latitude = math.radians(lat)
    return (
        math.cos(latitude) * math.sin(longitude),
        -math.cos(latitude) * math.cos(longitude),
        math.sin(latitude),
    )


def separation(a: tuple[float, float], b: tuple[float, float]) -> float:
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(unit(*a), unit(*b)))))
    return math.degrees(math.acos(dot))


def wrap_lon(lon: float) -> float:
    return (lon + 180.0) % 360.0 - 180.0


def build_group(spec: dict) -> dict:
    anchor_lon, anchor_lat = spec["anchor"]
    cos_lat = max(0.2, math.cos(math.radians(anchor_lat)))
    stars = []
    for index, (dx, dy, size, tone, ring) in enumerate(spec["stars"]):
        stars.append(
            {
                "id": "%ss%d" % (spec["id"].replace("group_", "g"), index),
                "lon": round(wrap_lon(anchor_lon + dx / cos_lat), 3),
                "lat": round(max(-84.0, min(84.0, anchor_lat + dy)), 3),
                "size_px": size,
                "tone": tone,
                **({"ring": True} if ring else {}),
            }
        )
    for connection in spec["connections"]:
        if any(index < 0 or index >= len(stars) for index in connection):
            raise ValueError("Bad connection in %s" % spec["id"])
    return {
        "id": spec["id"],
        "working_shape": spec["working_shape"],
        "hemisphere": spec["hemisphere"],
        "line_width_px": spec["line_width_px"],
        "stars": stars,
        "connections": spec["connections"],
    }


def group_centre(group: dict) -> tuple[float, float]:
    x = y = z = 0.0
    for star in group["stars"]:
        ux, uy, uz = unit(star["lon"], star["lat"])
        x += ux
        y += uy
        z += uz
    length = math.sqrt(x * x + y * y + z * z)
    if length < 1e-9:
        star = group["stars"][0]
        return (star["lon"], star["lat"])
    x, y, z = x / length, y / length, z / length
    return (
        math.degrees(math.atan2(x, -y)),
        math.degrees(math.asin(max(-1.0, min(1.0, z)))),
    )


def classify_star(star: dict, isolated: bool = False) -> None:
    size = float(star["size_px"])
    if isolated:
        if size >= 8.0:
            star["class"] = "primary"
            star["glow"] = True
        elif size >= 5.0:
            star["class"] = "secondary"
        else:
            star["class"] = "background"
        return
    if bool(star.get("ring")) or size >= 9.0:
        star["class"] = "primary"
        if bool(star.get("ring")):
            star["glow"] = True
    elif size >= 6.0:
        star["class"] = "secondary"
    else:
        star["class"] = "background"


def add_isolated(
    rng: random.Random,
    groups: list[dict],
    annotations: list[dict],
    existing: list[dict],
    count: int,
) -> list[dict]:
    occupied = [(star["lon"], star["lat"]) for group in groups for star in group["stars"]]
    annotation_points = [(item["lon"], item["lat"]) for item in annotations]

    def acceptable(lon: float, lat: float, placed: list[dict]) -> bool:
        if abs(lat) > 84.0:
            return False
        if abs(wrap_lon(lon)) > 174.0:
            return False
        if any(separation((lon, lat), point) < 6.0 for point in occupied):
            return False
        if any(separation((lon, lat), point) < 5.0 for point in annotation_points):
            return False
        if any(separation((lon, lat), (star["lon"], star["lat"])) < 4.0 for star in placed):
            return False
        return True

    kept = [
        star
        for star in existing
        if acceptable(star["lon"], star["lat"], [])
    ]
    placed = copy.deepcopy(kept)
    attempts = 0
    while len(placed) < count and attempts < 200000:
        attempts += 1
        lon = rng.uniform(-180.0, 180.0)
        lat = math.degrees(math.asin(rng.uniform(-1.0, 1.0)))
        if not acceptable(lon, lat, placed):
            continue
        roll = rng.random()
        if roll < 0.72:
            size = rng.choice([3, 3, 4, 4, 4, 5, 5, 6])
            tone = "ivory"
        elif roll < 0.94:
            size = rng.choice([3, 4, 5, 6, 7])
            tone = "gold"
        else:
            size = rng.choice([7, 8])
            tone = "ivory"
        placed.append(
            {
                "id": "iso_%02d" % (len(placed) + 1),
                "lon": round(lon, 3),
                "lat": round(lat, 3),
                "size_px": size,
                "tone": tone,
            }
        )
    if len(placed) != count:
        raise RuntimeError("Placed %d/%d isolated stars" % (len(placed), count))
    for index, star in enumerate(placed):
        star["id"] = "iso_%02d" % (index + 1)
        classify_star(star, isolated=True)
    return placed


def validate(groups: list[dict], annotations: list[dict], inherited: int) -> dict:
    centres = [(group["id"], group_centre(group)) for group in groups]
    minimum = 999.0
    for index, (_, first) in enumerate(centres):
        for _, second in centres[index + 1:]:
            minimum = min(minimum, separation(first, second))
    if minimum < 25.0:
        raise RuntimeError("Groups too close: %.2f deg" % minimum)

    view_counts = {}
    for name, direction in VIEW_DIRECTIONS.items():
        view_counts[name] = [
            group_id
            for group_id, centre in centres
            if separation(centre, direction) <= 70.0
        ]
    for name, ids in view_counts.items():
        if not 4 <= len(ids) <= 7:
            raise RuntimeError(
                "View %s shows %d groups, expected 4-7: %s"
                % (name, len(ids), ids)
            )

    for group in groups:
        for star in group["stars"]:
            if star["size_px"] > 13.0:
                raise RuntimeError("Oversized star in %s" % group["id"])
            if star.get("class") not in {"primary", "secondary", "background"}:
                raise RuntimeError("Missing star class in %s" % group["id"])
    for item in annotations:
        if item["type"] not in {"halo", "dotted_arc", "graduated_arc", "pair", "cluster", "circle"}:
            raise RuntimeError("Unknown annotation type %s" % item["type"])
        if item["opacity"] > 0.5:
            raise RuntimeError("Annotation too strong")

    primary = sum(
        1 for group in groups for star in group["stars"] if star["class"] == "primary"
    )
    secondary = sum(
        1 for group in groups for star in group["stars"] if star["class"] == "secondary"
    )
    background = sum(
        1 for group in groups for star in group["stars"] if star["class"] == "background"
    )
    glow = sum(
        1 for group in groups for star in group["stars"] if star.get("glow")
    )
    if primary < 12 or secondary < 20 or background < 15:
        raise RuntimeError(
            "Weak star hierarchy: primary %d secondary %d background %d"
            % (primary, secondary, background)
        )
    support = sum(
        1
        for item in annotations
        if item["type"] in {"cluster", "circle", "dotted_arc", "pair"}
    )
    return {
        "group_centres": [
            {"id": group_id, "lon": round(centre[0], 3), "lat": round(centre[1], 3)}
            for group_id, centre in centres
        ],
        "minimum_group_centre_separation_deg": round(minimum, 3),
        "view_group_counts": {
            name: {"count": len(ids), "groups": ids}
            for name, ids in view_counts.items()
        },
        "front_group_count": len(view_counts["front"]),
        "front_groups": view_counts["front"],
        "new_group_count": len(groups) - inherited,
        "star_hierarchy": {
            "primary": primary,
            "secondary": secondary,
            "background": background,
            "glow": glow,
        },
        "support_detail_count": support,
    }


def make_payload(
    variant_id: str,
    label: str,
    groups: list[dict],
    isolated: list[dict],
    annotations: list[dict],
    seed: int,
    inherited: int,
    notes: list[str],
) -> dict:
    stats = validate(groups, annotations, inherited)
    return {
        "schema": "meridian_nexus_stage2_refinement_pass2_constellations_v1",
        "variant_id": variant_id,
        "variant_label": label,
        "base_candidate": "candidate_02_balanced",
        "seed": seed,
        "longitude_convention": "0 = review front (-Y), +90 = right (+X), +/-180 = back (+Y); equirectangular u = 0.5 + lon/360",
        "latitude_convention": "degrees; +90 = north (+Z); v = 0.5 + lat/180",
        "notes": "Working shape labels are review-only notes, not approved names, lore or written script. No text is baked into the asset textures.",
        "group_count": len(groups),
        "inherited_group_count": inherited,
        "constellation_star_count": sum(len(group["stars"]) for group in groups),
        "connection_count": sum(len(group["connections"]) for group in groups),
        "isolated_star_count": len(isolated),
        "annotation_count": len(annotations),
        **stats,
        "groups": groups,
        "isolated_stars": isolated,
        "annotations": annotations,
        "review_notes": notes,
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        "WROTE",
        path,
        "GROUPS",
        payload["group_count"],
        "NEW",
        payload["new_group_count"],
        "STARS",
        payload["constellation_star_count"],
        "CONNECTIONS",
        payload["connection_count"],
        "ISOLATED",
        payload["isolated_star_count"],
        "SUPPORT",
        payload["support_detail_count"],
        "FRONT",
        payload["front_group_count"],
        "MIN_SEP",
        payload["minimum_group_centre_separation_deg"],
        flush=True,
    )


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    base = json.loads(BASE_SOURCE.read_text(encoding="utf-8"))
    base_groups = copy.deepcopy(base["groups"])
    for group in base_groups:
        for star in group["stars"]:
            classify_star(star)
    base_isolated = copy.deepcopy(base["isolated_stars"])
    base_annotations = copy.deepcopy(base["annotations"])
    inherited = len(base_groups)

    new_groups = [build_group(spec) for spec in GROUPS_NEW]
    for group in new_groups:
        for star in group["stars"]:
            classify_star(star)

    variants = [
        {
            "id": "variant_a_moderate",
            "label": "Variant A - Moderate Enrichment",
            "groups": base_groups + new_groups[:6],
            "annotations": base_annotations + copy.deepcopy(SUPPORT_A),
            "isolated_count": 48,
            "seed": 161803,
            "notes": [
                "Adds six small side/back groups to C2 and retains the five established front groups.",
                "Star hierarchy is explicit: primary ringed stars carry a restrained halo; secondary and background stars stay quieter.",
                "Supporting detail is limited to one tiny cluster, one circular marker and one short dotted arc beyond C2.",
            ],
        },
        {
            "id": "variant_b_balanced",
            "label": "Variant B - Recommended Balance",
            "groups": base_groups + new_groups[:8],
            "annotations": base_annotations + copy.deepcopy(SUPPORT_B),
            "isolated_count": 52,
            "seed": 271828,
            "notes": [
                "Adds eight small groups; the front now reads six groups while the sides and rear gain extra figures.",
                "Primary stars are larger and carry subtle halos; lone bright stars are selected rather than uniformly boosted.",
                "Supporting marks add astronomical texture without competing with the connected groups.",
            ],
        },
        {
            "id": "variant_c_maximum",
            "label": "Variant C - Maximum Acceptable Density",
            "groups": base_groups + new_groups,
            "annotations": base_annotations + copy.deepcopy(SUPPORT_C),
            "isolated_count": 56,
            "seed": 314159,
            "notes": [
                "Adds ten small groups and four more support marks than Variant B, testing the upper density boundary.",
                "Every major viewing angle remains within seven connected groups.",
                "Negative space is retained around the primary front figures and the equatorial band.",
            ],
        },
    ]

    for variant in variants:
        rng = random.Random(variant["seed"])
        isolated = add_isolated(
            rng,
            variant["groups"],
            variant["annotations"],
            base_isolated,
            variant["isolated_count"],
        )
        payload = make_payload(
            variant["id"],
            variant["label"],
            variant["groups"],
            isolated,
            variant["annotations"],
            variant["seed"],
            inherited,
            variant["notes"],
        )
        write_json(TARGET / variant["id"] / "constellations.json", payload)

    print("PASS2_CONSTELLATIONS_PASS True", flush=True)


if __name__ == "__main__":
    main()
