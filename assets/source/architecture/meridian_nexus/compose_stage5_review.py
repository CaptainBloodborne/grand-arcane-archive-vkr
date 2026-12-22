#!/usr/bin/env python3
"""Compose the Stage 5 comparison plates and contact sheets.

    python3 assets/source/architecture/meridian_nexus/compose_stage5_review.py
    python3 assets/source/architecture/meridian_nexus/compose_stage5_review.py --test

The final mode reads raw renders from docs/reviews/environment/stage5/renders and the approved
Stage 2 before views from docs/reviews/environment/stage5/qa/before, writes the three
before/after plates back into docs/reviews/environment/stage5/renders (keeping the after raws
in docs/reviews/environment/stage5/qa/after) and writes contact sheets to
docs/reviews/environment/stage5/contact_sheets.
"""

from __future__ import annotations

import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
TEST = "--test" in sys.argv
if TEST:
    RENDER_DIR = "/tmp/grand-arcane-archive/stage5_test"
    BEFORE_DIR = "/tmp/grand-arcane-archive/stage5_test_before"
    SHEET_DIR = "/tmp/grand-arcane-archive/stage5_test_sheets"
else:
    RENDER_DIR = os.path.join(ROOT, "review", "stage5", "renders")
    BEFORE_DIR = os.path.join(ROOT, "review", "stage5", "qa", "before")
    SHEET_DIR = os.path.join(ROOT, "review", "stage5", "contact_sheets")
os.makedirs(SHEET_DIR, exist_ok=True)

FONT_REGULAR = "/usr/share/fonts/noto/NotoSans-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
BG = (16, 18, 21)
PANEL = (24, 27, 31)
TEXT = (232, 226, 210)
MUTED = (164, 158, 144)
ACCENT = (200, 164, 90)

GROUPS = {
    "full_monument": [
        ("01_full_monument_front", "FULL MONUMENT | FRONT ELEVATION"),
        ("02_full_monument_three_quarter", "FULL MONUMENT | THREE-QUARTER"),
        ("03_full_monument_rear_three_quarter", "FULL MONUMENT | REAR THREE-QUARTER"),
        ("04_full_monument_west_lateral", "FULL MONUMENT | WEST LATERAL"),
        ("05_full_monument_east_lateral", "FULL MONUMENT | EAST LATERAL"),
    ],
    "armillary": [
        ("06_armillary_three_quarter", "ARMILLARY | THREE-QUARTER"),
        ("07_armillary_front", "ARMILLARY | FRONT"),
        ("08_armillary_rear", "ARMILLARY | REAR"),
        ("09_armillary_top", "ARMILLARY | TOP THREE-QUARTER"),
        ("10_armillary_bearing_detail", "ARMILLARY | SOUTH BEARING AND COLUMN"),
        ("11_armillary_crown_detail", "ARMILLARY | NORTH BEARING AND CROWN HANGER"),
        ("12_armillary_guide_detail", "ARMILLARY | ECLIPTIC GUIDE ROLLER"),
    ],
    "elements": [
        ("13_element_fire", "ELEMENT | FIRE CARNELIAN"),
        ("14_element_frost", "ELEMENT | FROST QUARTZ"),
        ("15_element_nature", "ELEMENT | NATURE JADE"),
        ("16_element_arcane", "ELEMENT | ARCANE FLUORITE"),
        ("17_elements_group_south", "ELEMENTS | SOUTH-EAST GROUP"),
        ("18_elements_group_north", "ELEMENTS | NORTH-WEST GROUP"),
    ],
    "spatial": [
        ("19_context_5m_eye_level", "SPATIAL | 5 m EYE-LEVEL APPROACH"),
        ("20_context_hall_wide", "SPATIAL | HALL CONTEXT"),
        ("21_context_high_three_quarter", "SPATIAL | HIGH THREE-QUARTER WITH MOSAIC"),
        ("22_context_east_5m", "SPATIAL | 5 m EAST EYE-LEVEL"),
    ],
}

COMPARISONS = [
    ("23_compare_full_front", "FRONT ELEVATION"),
    ("24_compare_three_quarter", "THREE-QUARTER"),
    ("25_compare_bearing_detail", "SOUTH BEARING"),
]


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def fitted_font(text, size, max_width, bold=False):
    while size > 11:
        candidate = font(size, bold)
        if candidate.getbbox(text)[2] <= max_width:
            return candidate
        size -= 1
    return font(11, bold)


def thumb(path, width):
    image = Image.open(path).convert("RGB")
    ratio = width / image.width
    return image.resize((width, int(image.height * ratio)), Image.LANCZOS)


def compose_comparisons():
    plates = []
    for stem, subtitle in COMPARISONS:
        before_path = os.path.join(BEFORE_DIR, stem + ".png")
        after_path = os.path.join(RENDER_DIR, stem + ".png")
        if not os.path.exists(before_path):
            raise RuntimeError("Missing before image: %s" % before_path)
        if not os.path.exists(after_path):
            raise RuntimeError("Missing after image: %s" % after_path)
        after_dir = os.path.join(ROOT, "review", "stage5", "qa", "after")
        after_raw = os.path.join(after_dir, stem + ".png")
        # The final compose run replaces renders/23-25 with the comparison
        # plates. Keep the raw after frame in qa/after and reuse it if compose
        # is re-run, so labels can be fixed without re-rendering.
        if not TEST and os.path.exists(after_raw):
            with Image.open(after_raw) as candidate:
                if candidate.size == (1200, 1200):
                    after_path = after_raw
        before = Image.open(before_path).convert("RGB")
        after = Image.open(after_path).convert("RGB")
        if not TEST:
            os.makedirs(after_dir, exist_ok=True)
            if os.path.abspath(after_path) != os.path.abspath(after_raw):
                shutil.copy2(after_path, after_raw)
        width = 720 if TEST else 1200
        before = before.resize((width, width), Image.LANCZOS)
        after = after.resize((width, width), Image.LANCZOS)
        header = 92
        caption = 58
        gutter = 20
        plate = Image.new("RGB", (width * 2 + gutter, header + width + caption), BG)
        draw = ImageDraw.Draw(plate)
        draw.text((24, 18), "BEFORE / AFTER", font=font(34, True), fill=ACCENT)
        draw.text((24, 58), subtitle + " | approved Stage 2 source vs Stage 5 build",
                  font=font(20), fill=MUTED)
        plate.paste(before, (0, header))
        plate.paste(after, (width + gutter, header))
        draw.rectangle((width, header, width + gutter, header + width), fill=ACCENT)
        label_size = 24 if TEST else 30
        draw.rectangle((0, header + width, width, header + width + caption), fill=PANEL)
        draw.rectangle((width + gutter, header + width, width * 2 + gutter,
                        header + width + caption), fill=PANEL)
        draw.text((20, header + width + 12), "BEFORE | STAGE 2 TEMPORARY MECHANISM",
                  font=font(label_size, True), fill=MUTED)
        draw.text((width + gutter + 20, header + width + 12),
                  "AFTER | STAGE 5 PRODUCTION MECHANISM",
                  font=font(label_size, True), fill=TEXT)
        target = os.path.join(SHEET_DIR, stem + ".png")
        if not TEST:
            target = os.path.join(RENDER_DIR, stem + ".png")
        plate.save(target)
        plates.append((target, subtitle))
        print("COMPARISON", target, flush=True)
    return plates


def make_sheet(name, title, entries, columns, cell_width, notes="", cell_height=None):
    rows = (len(entries) + columns - 1) // columns
    header = 104
    pad = 20
    cell_h = cell_height if cell_height else cell_width + 60
    sheet_w = pad + columns * (cell_width + pad)
    sheet_h = header + rows * (cell_h + pad) + (38 if notes else 0) + pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 22), title, font=fitted_font(title, 34, sheet_w - 2 * pad, True), fill=TEXT)
    if notes:
        draw.text((pad, 66), notes, font=fitted_font(notes, 18, sheet_w - 2 * pad), fill=MUTED)
    for index, (path, label) in enumerate(entries):
        if not os.path.exists(path):
            raise RuntimeError("Missing sheet image: %s" % path)
        row = index // columns
        col = index % columns
        x = pad + col * (cell_width + pad)
        y = header + row * (cell_h + pad)
        image = thumb(path, cell_width)
        sheet.paste(image, (x, y))
        draw.rectangle((x, y + image.height, x + cell_width, y + cell_h), fill=PANEL)
        draw.text((x + 12, y + image.height + 12), label,
                  font=fitted_font(label, 18, cell_width - 24, True), fill=TEXT)
    target = os.path.join(SHEET_DIR, name)
    sheet.save(target)
    print("SHEET", target, flush=True)
    return target


def main():
    plates = compose_comparisons()
    comparison_entries = [
        (path, "BEFORE / AFTER | " + subtitle) for path, subtitle in plates
    ]
    full = [
        (os.path.join(RENDER_DIR, stem + ".png"), label)
        for stem, label in GROUPS["full_monument"]
    ]
    armillary = [
        (os.path.join(RENDER_DIR, stem + ".png"), label)
        for stem, label in GROUPS["armillary"]
    ]
    elements = [
        (os.path.join(RENDER_DIR, stem + ".png"), label)
        for stem, label in GROUPS["elements"]
    ]
    spatial = [
        (os.path.join(RENDER_DIR, stem + ".png"), label)
        for stem, label in GROUPS["spatial"]
    ]
    width = 320 if TEST else 560
    make_sheet("01_full_monument_contact_sheet.png",
               "MERIDIAN NEXUS | STAGE 5 | FULL MONUMENT",
               full, columns=5 if not TEST else 3, cell_width=width,
               notes="Approved monument context; Stage 5 armillary and elemental bodies replace the temporary mechanism.")
    make_sheet("02_armillary_contact_sheet.png",
               "MERIDIAN NEXUS | STAGE 5 | ARMILLARY MECHANISM",
               armillary, columns=4 if not TEST else 3, cell_width=width,
               notes="Three nested ring assemblies, central support, polar bearings and guide rollers.")
    make_sheet("03_elements_contact_sheet.png",
               "MERIDIAN NEXUS | STAGE 5 | ELEMENTAL BODIES",
               elements, columns=3, cell_width=width,
               notes="Fire, Frost, Nature and Arcane mineral bodies on one reusable shoe-arm-claw setting family.")
    make_sheet("04_spatial_readability_contact_sheet.png",
               "MERIDIAN NEXUS | STAGE 5 | SPATIAL READABILITY",
               spatial, columns=2, cell_width=width if TEST else 760,
               notes="First-person approach, hall context and mosaic visibility; review lighting only.")
    make_sheet("05_before_after_contact_sheet.png",
               "MERIDIAN NEXUS | STAGE 5 | BEFORE / AFTER",
               comparison_entries, columns=1, cell_width=width * 2 if TEST else 1120,
               cell_height=700,
               notes="Identical cameras and review lighting; before images rendered from the approved Stage 2 source.")
    master_entries = full + armillary + elements + spatial + comparison_entries
    make_sheet("00_stage5_master_contact_sheet.png",
               "MERIDIAN NEXUS | STAGE 5 | MASTER CONTACT SHEET",
               master_entries, columns=5 if not TEST else 4,
               cell_width=240 if TEST else 380,
               notes="25 review renders: 5 full monument, 7 armillary, 6 elemental, 4 spatial, 3 before/after comparisons.")


if __name__ == "__main__":
    main()
