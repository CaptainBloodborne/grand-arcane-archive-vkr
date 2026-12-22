"""Author the editable Stage 2 refinement constellation sources.

Writes three candidate JSON files under review/stage2_refinement/:

* candidate_01_smooth: the approved Stage 2 artwork, copied unchanged as the
  material baseline.
* candidate_02_balanced: a new nine-group atlas with five primary front groups,
  four smaller side/back groups and restricted secondary markings.
* candidate_03_rich: the balanced composition plus four small groups and
  additional secondary markings, without filling the negative space.

Working shape labels are review notes only. They are never baked into the
textures as names or lore.

Run from the repository root:

    python3 assets/source/architecture/meridian_nexus/author_stage2_refinement_constellations.py
"""

from __future__ import annotations

import copy
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGE2 = ROOT / "review" / "stage2"
TARGET = ROOT / "review" / "stage2_refinement"
SEED = 314159

# Local offsets are in degrees of arc around the group anchor. Longitude
# offsets are divided by cos(anchor latitude) so the figures keep their
# proportions on the sphere instead of stretching near the poles.
GROUPS_BALANCED = [
    {
        "id": "group_01",
        "working_shape": "horned crown, open lower branches",
        "hemisphere": "north",
        "anchor": (-34.0, 30.0),
        "line_width_px": 3.8,
        "stars": [
            (-12.0, 4.0, 6.0, "gold", False),
            (-8.0, 9.0, 8.0, "ivory", False),
            (-3.0, 12.0, 11.0, "ivory", True),
            (2.0, 9.0, 8.0, "gold", False),
            (5.0, 3.0, 6.0, "ivory", False),
            (0.0, -3.0, 5.0, "gold", False),
            (-10.0, -2.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [1, 6], [6, 5]],
    },
    {
        "id": "group_02",
        "working_shape": "winged vessel, closed hull with one raised wing",
        "hemisphere": "equatorial",
        "anchor": (2.0, 14.0),
        "line_width_px": 3.6,
        "stars": [
            (-11.0, 1.0, 5.5, "gold", False),
            (-7.0, 6.0, 7.5, "ivory", False),
            (-2.0, 10.0, 10.0, "ivory", True),
            (3.0, 7.0, 8.5, "gold", False),
            (10.0, 2.0, 5.5, "ivory", False),
            (6.0, -4.0, 7.5, "gold", False),
            (0.0, -7.0, 8.5, "ivory", False),
            (-6.0, -3.0, 6.5, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 1], [2, 6]],
    },
    {
        "id": "group_03",
        "working_shape": "winged vessel, one long sweep and a hull branch",
        "hemisphere": "south",
        "anchor": (38.0, -10.0),
        "line_width_px": 3.7,
        "stars": [
            (-10.0, 2.0, 6.0, "gold", False),
            (-6.0, 6.0, 8.0, "ivory", False),
            (0.0, 4.0, 11.0, "ivory", True),
            (6.0, 1.0, 7.0, "gold", False),
            (10.0, -4.0, 5.0, "ivory", False),
            (6.0, -9.0, 6.0, "gold", False),
            (0.0, -8.0, 7.0, "ivory", False),
            (-6.0, -5.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 6], [6, 7]],
    },
    {
        "id": "group_04",
        "working_shape": "hollow lyre, unequal arms and a hanging base star",
        "hemisphere": "south",
        "anchor": (-16.0, -40.0),
        "line_width_px": 3.5,
        "stars": [
            (-9.0, 7.0, 5.0, "gold", False),
            (-6.0, -1.0, 7.0, "ivory", False),
            (0.0, -4.0, 10.0, "ivory", True),
            (6.0, 0.0, 7.0, "gold", False),
            (8.0, 8.0, 5.0, "ivory", False),
            (-3.0, 12.0, 6.0, "gold", False),
            (3.0, -10.0, 4.0, "gold", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [2, 6]],
    },
    {
        "id": "group_05",
        "working_shape": "northern circlet, closed seven-star ring",
        "hemisphere": "north",
        "anchor": (42.0, 28.0),
        "line_width_px": 3.2,
        "stars": [
            (-6.0, 3.0, 5.0, "ivory", False),
            (-4.0, 7.0, 6.0, "gold", False),
            (1.0, 8.0, 7.0, "ivory", False),
            (6.0, 4.0, 6.0, "gold", False),
            (5.0, -2.0, 5.0, "ivory", False),
            (0.0, -4.0, 5.0, "gold", False),
            (-5.0, -2.0, 5.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 0], [2, 5]],
    },
    {
        "id": "group_06",
        "working_shape": "sundered sail, open crescent",
        "hemisphere": "north",
        "anchor": (125.0, 30.0),
        "line_width_px": 3.2,
        "stars": [
            (-8.0, -2.0, 5.0, "gold", False),
            (-4.0, 6.0, 6.0, "ivory", False),
            (2.0, 9.0, 9.0, "ivory", True),
            (7.0, 4.0, 6.0, "gold", False),
            (5.0, -4.0, 5.0, "ivory", False),
            (-1.0, -7.0, 4.0, "gold", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5]],
    },
    {
        "id": "group_07",
        "working_shape": "watcher's key, shaft with two teeth",
        "hemisphere": "equatorial",
        "anchor": (160.0, 14.0),
        "line_width_px": 3.3,
        "stars": [
            (-10.0, 3.0, 5.0, "gold", False),
            (-6.0, 5.0, 6.0, "ivory", False),
            (0.0, 4.0, 9.0, "ivory", True),
            (6.0, 2.0, 6.0, "gold", False),
            (8.0, -3.0, 5.0, "ivory", False),
            (2.0, -4.0, 4.0, "gold", False),
            (-5.0, -3.0, 4.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5], [5, 6]],
    },
    {
        "id": "group_08",
        "working_shape": "drowned bell, open rim with clapper",
        "hemisphere": "south",
        "anchor": (-166.0, -36.0),
        "line_width_px": 3.2,
        "stars": [
            (-7.0, 6.0, 5.0, "gold", False),
            (-4.0, 0.0, 7.0, "ivory", False),
            (0.0, -4.0, 9.0, "ivory", True),
            (5.0, 1.0, 6.0, "gold", False),
            (7.0, 6.0, 5.0, "ivory", False),
            (2.0, -9.0, 4.0, "gold", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5]],
    },
    {
        "id": "group_09",
        "working_shape": "quiet anchor, crossbar and hooked base",
        "hemisphere": "south",
        "anchor": (-135.0, -52.0),
        "line_width_px": 3.0,
        "stars": [
            (-8.0, 4.0, 4.0, "gold", False),
            (-4.0, 0.0, 6.0, "ivory", False),
            (1.0, -3.0, 8.0, "ivory", False),
            (6.0, 2.0, 5.0, "gold", False),
            (1.0, -10.0, 4.0, "ivory", False),
            (-4.0, -8.0, 3.0, "gold", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [2, 4], [4, 5]],
    },
]

GROUPS_RICH_EXTRA = [
    {
        "id": "group_10",
        "working_shape": "ember seed, tiny three-star sprout",
        "hemisphere": "south",
        "anchor": (80.0, -38.0),
        "line_width_px": 2.8,
        "stars": [
            (-2.0, -2.0, 3.0, "gold", False),
            (2.0, 1.0, 5.0, "ivory", False),
            (-1.0, 4.0, 4.0, "gold", False),
            (4.0, -3.0, 3.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [1, 3]],
    },
    {
        "id": "group_11",
        "working_shape": "north spire, four-star zigzag",
        "hemisphere": "north",
        "anchor": (-80.0, 68.0),
        "line_width_px": 2.8,
        "stars": [
            (-3.0, -4.0, 3.0, "ivory", False),
            (0.0, 0.0, 5.0, "ivory", False),
            (2.0, 4.0, 4.0, "gold", False),
            (-2.0, 7.0, 3.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3]],
    },
    {
        "id": "group_12",
        "working_shape": "little sickle, shallow three-star curve",
        "hemisphere": "south",
        "anchor": (132.0, -48.0),
        "line_width_px": 2.9,
        "stars": [
            (-5.0, 2.0, 3.0, "gold", False),
            (-2.0, -1.0, 5.0, "ivory", False),
            (2.0, -2.0, 4.0, "ivory", False),
            (5.0, 2.0, 3.0, "gold", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3]],
    },
    {
        "id": "group_13",
        "working_shape": "pilgrim's step, small ascending fork",
        "hemisphere": "north",
        "anchor": (-95.0, 12.0),
        "line_width_px": 2.9,
        "stars": [
            (-5.0, -3.0, 3.0, "gold", False),
            (-2.0, 1.0, 5.0, "ivory", False),
            (2.0, 0.0, 4.0, "ivory", False),
            (5.0, -2.0, 3.0, "gold", False),
            (0.0, 4.0, 3.0, "ivory", False),
        ],
        "connections": [[0, 1], [1, 2], [2, 3], [1, 4]],
    },
]

ANNOTATIONS_BALANCED = [
    {"type": "halo", "lon": -45.0, "lat": 51.0, "radius_deg": 2.6, "opacity": 0.50},
    {"type": "halo", "lon": -16.0, "lat": -44.0, "radius_deg": 2.4, "opacity": 0.50},
    {"type": "halo", "lon": 145.0, "lat": 25.0, "radius_deg": 3.0, "opacity": 0.45},
    {"type": "dotted_arc", "lon": -65.0, "lat": 60.0, "radius_deg": 6.0, "start_deg": 200.0, "end_deg": 260.0, "dots": 7, "opacity": 0.45},
    {"type": "dotted_arc", "lon": 70.0, "lat": -55.0, "radius_deg": 5.0, "start_deg": 20.0, "end_deg": 80.0, "dots": 6, "opacity": 0.40},
    {"type": "graduated_arc", "lon": 20.0, "lat": 62.0, "radius_deg": 5.0, "start_deg": 180.0, "end_deg": 230.0, "ticks": 4, "opacity": 0.45},
    {"type": "graduated_arc", "lon": -55.0, "lat": -62.0, "radius_deg": 5.0, "start_deg": 300.0, "end_deg": 350.0, "ticks": 4, "opacity": 0.45},
]

ANNOTATIONS_RICH = [
    {"type": "halo", "lon": -45.0, "lat": 51.0, "radius_deg": 2.6, "opacity": 0.50},
    {"type": "halo", "lon": -16.0, "lat": -44.0, "radius_deg": 2.4, "opacity": 0.50},
    {"type": "halo", "lon": 114.0, "lat": 47.0, "radius_deg": 2.6, "opacity": 0.45},
    {"type": "halo", "lon": -150.0, "lat": 50.0, "radius_deg": 2.8, "opacity": 0.45},
    {"type": "dotted_arc", "lon": -65.0, "lat": 60.0, "radius_deg": 6.0, "start_deg": 200.0, "end_deg": 260.0, "dots": 7, "opacity": 0.45},
    {"type": "dotted_arc", "lon": 70.0, "lat": -55.0, "radius_deg": 5.0, "start_deg": 20.0, "end_deg": 80.0, "dots": 6, "opacity": 0.40},
    {"type": "dotted_arc", "lon": 140.0, "lat": -25.0, "radius_deg": 5.5, "start_deg": 240.0, "end_deg": 300.0, "dots": 6, "opacity": 0.40},
    {"type": "dotted_arc", "lon": -120.0, "lat": -25.0, "radius_deg": 5.0, "start_deg": 120.0, "end_deg": 175.0, "dots": 6, "opacity": 0.40},
    {"type": "graduated_arc", "lon": 18.0, "lat": 60.0, "radius_deg": 5.0, "start_deg": 180.0, "end_deg": 230.0, "ticks": 4, "opacity": 0.45},
    {"type": "graduated_arc", "lon": -45.0, "lat": -65.0, "radius_deg": 5.0, "start_deg": 300.0, "end_deg": 350.0, "ticks": 4, "opacity": 0.45},
    {"type": "graduated_arc", "lon": 85.0, "lat": 5.0, "radius_deg": 4.5, "start_deg": 210.0, "end_deg": 260.0, "ticks": 3, "opacity": 0.40},
]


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
    return (math.degrees(math.atan2(x, -y)), math.degrees(math.asin(max(-1.0, min(1.0, z)))))


def add_isolated(
    rng: random.Random,
    groups: list[dict],
    annotations: list[dict],
    count: int,
    min_star_sep: float,
    min_isolated_sep: float,
) -> list[dict]:
    occupied = [(star["lon"], star["lat"]) for group in groups for star in group["stars"]]
    annotation_points = [(item["lon"], item["lat"]) for item in annotations]
    isolated = []
    attempts = 0
    while len(isolated) < count and attempts < 200000:
        attempts += 1
        lon = rng.uniform(-180.0, 180.0)
        lat = math.degrees(math.asin(rng.uniform(-1.0, 1.0)))
        if abs(lat) > 84.0:
            continue
        if any(separation((lon, lat), point) < min_star_sep for point in occupied):
            continue
        if any(separation((lon, lat), point) < 5.0 for point in annotation_points):
            continue
        if any(separation((lon, lat), (star["lon"], star["lat"])) < min_isolated_sep for star in isolated):
            continue
        roll = rng.random()
        if roll < 0.74:
            size = rng.choice([3, 3, 4, 4, 4, 5, 5, 6])
            tone = "ivory"
        elif roll < 0.95:
            size = rng.choice([3, 4, 5, 6, 7])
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
    if len(isolated) != count:
        raise RuntimeError("Placed %d/%d isolated stars" % (len(isolated), count))
    return isolated


def validate(groups: list[dict], annotations: list[dict], front_limit: float = 70.0) -> dict:
    centres = [(group["id"], group_centre(group)) for group in groups]
    minimum = 999.0
    for index, (_, first) in enumerate(centres):
        for _, second in centres[index + 1:]:
            minimum = min(minimum, separation(first, second))
    if minimum < 25.0:
        raise RuntimeError("Groups too close: %.2f deg" % minimum)
    front = [
        group_id
        for group_id, centre in centres
        if separation(centre, (0.0, 0.0)) <= front_limit
    ]
    if not 4 <= len(front) <= 6:
        raise RuntimeError("Expected 4-6 primary front groups, got %s" % front)
    for group in groups:
        for star in group["stars"]:
            if star["size_px"] > 13.0:
                raise RuntimeError("Oversized star in %s" % group["id"])
    for item in annotations:
        if item["type"] not in {"halo", "dotted_arc", "graduated_arc", "pair"}:
            raise RuntimeError("Unknown annotation type %s" % item["type"])
        if item["opacity"] > 0.55:
            raise RuntimeError("Annotation too strong")
    return {
        "group_centres": [
            {"id": group_id, "lon": round(centre[0], 3), "lat": round(centre[1], 3)}
            for group_id, centre in centres
        ],
        "minimum_group_centre_separation_deg": round(minimum, 3),
        "front_group_count": len(front),
        "front_groups": front,
    }


def make_payload(
    candidate_id: str,
    candidate_label: str,
    groups: list[dict],
    isolated: list[dict],
    annotations: list[dict],
    seed: int,
    extra_notes: list[str],
) -> dict:
    stats = validate(groups, annotations)
    return {
        "schema": "meridian_nexus_stage2_refinement_constellations_v1",
        "candidate_id": candidate_id,
        "candidate_label": candidate_label,
        "seed": seed,
        "longitude_convention": "0 = review front (-Y), +90 = right (+X), +/-180 = back (+Y); equirectangular u = 0.5 + lon/360",
        "latitude_convention": "degrees; +90 = north (+Z); v = 0.5 + lat/180",
        "notes": "Working shape labels are review-only notes, not approved names, lore or written script. No text is baked into the asset textures.",
        "group_count": len(groups),
        "constellation_star_count": sum(len(group["stars"]) for group in groups),
        "connection_count": sum(len(group["connections"]) for group in groups),
        "isolated_star_count": len(isolated),
        "annotation_count": len(annotations),
        **stats,
        "groups": groups,
        "isolated_stars": isolated,
        "annotations": annotations,
        "review_notes": extra_notes,
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        "WROTE",
        path,
        "GROUPS",
        payload["group_count"],
        "STARS",
        payload["constellation_star_count"],
        "CONNECTIONS",
        payload["connection_count"],
        "ISOLATED",
        payload["isolated_star_count"],
        "ANNOTATIONS",
        payload.get("annotation_count", 0),
        "FRONT",
        payload.get("front_group_count", "-"),
        "MIN_SEP",
        payload["minimum_group_centre_separation_deg"],
        flush=True,
    )


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)

    # Candidate 1 preserves the approved Stage 2 artwork exactly. Only the
    # material baseline changes, so the candidate is a fair material study.
    approved = json.loads((STAGE2 / "constellations.json").read_text(encoding="utf-8"))
    approved_copy = copy.deepcopy(approved)
    approved_copy["candidate_id"] = "candidate_01_smooth"
    approved_copy["candidate_label"] = "Candidate 1 - Smooth Surface"
    approved_copy["refinement_note"] = (
        "Constellation positions, connections, sizes, graticule and secondary "
        "markings are preserved from the approved Stage 2 atlas; only the "
        "mineral surface maps and material response are refined."
    )
    write_json(TARGET / "candidate_01_smooth" / "constellations.json", approved_copy)

    balanced_groups = [build_group(spec) for spec in GROUPS_BALANCED]
    rich_groups = balanced_groups + [build_group(spec) for spec in GROUPS_RICH_EXTRA]

    balanced_annotations = [dict(item) for item in ANNOTATIONS_BALANCED]
    rich_annotations = [dict(item) for item in ANNOTATIONS_RICH]

    balanced_rng = random.Random(SEED)
    balanced_isolated = add_isolated(
        balanced_rng, balanced_groups, balanced_annotations, 48, 6.0, 4.0
    )
    balanced = make_payload(
        "candidate_02_balanced",
        "Candidate 2 - Balanced Celestial Atlas",
        balanced_groups,
        balanced_isolated,
        balanced_annotations,
        271828,
        [
            "Five primary groups read in the front direction; four smaller groups cover the sides and back.",
            "Secondary markings are limited to three small halos, two dotted arcs and two graduated arcs.",
        ],
    )
    write_json(TARGET / "candidate_02_balanced" / "constellations.json", balanced)

    rich_rng = random.Random(SEED + 1)
    rich_isolated = add_isolated(
        rich_rng, rich_groups, rich_annotations, 60, 6.0, 3.6
    )
    rich = make_payload(
        "candidate_03_rich",
        "Candidate 3 - Rich Celestial Atlas",
        rich_groups,
        rich_isolated,
        rich_annotations,
        271829,
        [
            "Adds four small satellite figures to the balanced composition rather than enlarging the primary groups.",
            "Secondary markings increase to four halos, four dotted arcs and three graduated arcs while negative space is retained.",
        ],
    )
    write_json(TARGET / "candidate_03_rich" / "constellations.json", rich)

    print("REFINEMENT_CONSTELLATIONS_PASS True", flush=True)


if __name__ == "__main__":
    main()
