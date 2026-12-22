#!/usr/bin/env python3
"""Compose the Stage 5 revision 1 comparison plate and contact sheets.

    python3 assets/source/architecture/meridian_nexus/compose_stage5_revision1_review.py
    python3 assets/source/architecture/meridian_nexus/compose_stage5_revision1_review.py --test

Final mode reads the 1200 px after renders from
docs/reviews/environment/stage5_revision1/renders and the matching before renders from
docs/reviews/environment/stage5_revision1/qa/before. It writes:

    docs/reviews/environment/stage5_revision1/renders/14_before_after_orb_revision.png
    docs/reviews/environment/stage5_revision1/contact_sheets/00_stage5_revision1_contact_sheet.png
    docs/reviews/environment/stage5_revision1/contact_sheets/01_elements_contact_sheet.png
    docs/reviews/environment/stage5_revision1/contact_sheets/02_armillary_monument_contact_sheet.png
"""

from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
TEST = "--test" in sys.argv
if TEST:
    RENDER_DIR = "/tmp/grand-arcane-archive/stage5_revision1_test"
    BEFORE_DIR = "/tmp/grand-arcane-archive/stage5_revision1_test_before"
    SHEET_DIR = "/tmp/grand-arcane-archive/stage5_revision1_test_sheets"
else:
    RENDER_DIR = os.path.join(ROOT, "review", "stage5_revision1", "renders")
    BEFORE_DIR = os.path.join(ROOT, "review", "stage5_revision1", "qa", "before")
    SHEET_DIR = os.path.join(ROOT, "review", "stage5_revision1", "contact_sheets")
os.makedirs(SHEET_DIR, exist_ok=True)

FONT_REGULAR = "/usr/share/fonts/noto/NotoSans-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
BG = (16, 18, 21)
PANEL = (24, 27, 31)
TEXT = (232, 226, 210)
MUTED = (164, 158, 144)
ACCENT = (200, 164, 90)
REJECT = (186, 108, 96)

AFTER = [
    ("01_element_fire", "ELEMENT CLOSE-UP | FIRE"),
    ("02_element_frost", "ELEMENT CLOSE-UP | FROST"),
    ("03_element_nature", "ELEMENT CLOSE-UP | NATURE"),
    ("04_element_arcane", "ELEMENT CLOSE-UP | ARCANE"),
    ("05_elements_group_south_east", "ELEMENTS | SOUTH-EAST GROUP"),
    ("06_elements_group_north_west", "ELEMENTS | NORTH-WEST GROUP"),
    ("07_armillary_three_quarter", "ARMILLARY | THREE-QUARTER"),
    ("08_armillary_front", "ARMILLARY | FRONT"),
    ("09_armillary_rear", "ARMILLARY | REAR"),
    ("10_armillary_mechanical_detail", "ARMILLARY | ELEMENT MOUNT INTEGRATION"),
    ("11_monument_front", "MONUMENT | FRONT"),
    ("12_monument_three_quarter", "MONUMENT | THREE-QUARTER"),
    ("13_hall_context", "MONUMENT | HALL CONTEXT"),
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


def compose_comparison():
    entries = [
        (
            "before_armillary_three_quarter",
            "07_armillary_three_quarter",
            "ARMILLARY | THREE-QUARTER",
            "BEFORE | STAGE 5 ARMILLARY",
            "AFTER | REVISION 1 (BODIES ONLY)",
        ),
        (
            "before_element_fire",
            "01_element_fire",
            "FIRE ELEMENTAL BODY",
            "BEFORE | STAGE 5 MINERAL CARNELIAN (REJECTED)",
            "AFTER | REVISION 1 CONTAINED FLAME",
        ),
    ]
    width = 720 if TEST else 1200
    margin = 24
    gutter = 24
    header = 112
    label_bar = 46
    caption_bar = 56
    row_gap = 30
    row_height = label_bar + width + caption_bar
    plate_w = margin * 2 + width * 2 + gutter
    plate_h = header + row_height * 2 + row_gap + margin
    plate = Image.new("RGB", (plate_w, plate_h), BG)
    draw = ImageDraw.Draw(plate)
    draw.text((margin, 22), "MERIDIAN NEXUS | STAGE 5 REVISION 1", font=font(34, True), fill=ACCENT)
    draw.text(
        (margin, 64),
        "Before / after: approved monument and armillary, revised elemental bodies only",
        font=font(20),
        fill=MUTED,
    )
    for row, (before_stem, after_stem, title, before_caption, after_caption) in enumerate(entries):
        y = header + row * (row_height + row_gap)
        draw.rectangle((margin, y, plate_w - margin, y + label_bar), fill=PANEL)
        draw.text((margin + 14, y + 10), title, font=font(22, True), fill=TEXT)
        before_path = os.path.join(BEFORE_DIR, before_stem + ".png")
        after_path = os.path.join(RENDER_DIR, after_stem + ".png")
        for path in (before_path, after_path):
            if not os.path.exists(path):
                raise RuntimeError("Missing comparison image: %s" % path)
        before = Image.open(before_path).convert("RGB")
        after = Image.open(after_path).convert("RGB")
        if before.size != (width, width) or after.size != (width, width):
            before = before.resize((width, width), Image.LANCZOS)
            after = after.resize((width, width), Image.LANCZOS)
        image_y = y + label_bar
        plate.paste(before, (margin, image_y))
        plate.paste(after, (margin + width + gutter, image_y))
        draw.rectangle((margin + width, image_y, margin + width + gutter, image_y + width), fill=ACCENT)
        caption_y = image_y + width
        draw.rectangle((margin, caption_y, margin + width, caption_y + caption_bar), fill=PANEL)
        draw.rectangle(
            (margin + width + gutter, caption_y, plate_w - margin, caption_y + caption_bar),
            fill=PANEL,
        )
        draw.text((margin + 14, caption_y + 14), before_caption, font=fitted_font(before_caption, 22, width - 28, True), fill=REJECT)
        draw.text(
            (margin + width + gutter + 14, caption_y + 14),
            after_caption,
            font=fitted_font(after_caption, 22, width - 28, True),
            fill=TEXT,
        )
    footer = (
        "Same cameras and review lighting. Static emission only; no bloom, particles, animation "
        "or scene-lighting changes. Monument and armillary approved; orb revision pending."
    )
    draw.text((margin, plate_h - 22), footer, font=fitted_font(footer, 16, plate_w - 2 * margin), fill=MUTED)
    target = os.path.join(
        SHEET_DIR if TEST else RENDER_DIR, "14_before_after_orb_revision.png"
    )
    plate.save(target)
    print("COMPARISON", target, flush=True)
    return target


def make_sheet(name, title, entries, columns, cell_width, notes=""):
    rows = (len(entries) + columns - 1) // columns
    header = 108
    pad = 18
    cell_h = cell_width + 58
    sheet_w = pad + columns * (cell_width + pad)
    sheet_h = header + rows * (cell_h + pad) + (46 if notes else 0) + pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 22), title, font=fitted_font(title, 32, sheet_w - 2 * pad, True), fill=TEXT)
    if notes:
        draw.text((pad, 66), notes, font=fitted_font(notes, 17, sheet_w - 2 * pad), fill=MUTED)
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
        draw.text(
            (x + 10, y + image.height + 10),
            label,
            font=fitted_font(label, 17, cell_width - 20, True),
            fill=TEXT,
        )
    target = os.path.join(SHEET_DIR, name)
    sheet.save(target)
    print("SHEET", target, flush=True)
    return target


def main():
    comparison = compose_comparison()
    width = 300 if TEST else 380
    master = [
        (os.path.join(RENDER_DIR, stem + ".png"), label) for stem, label in AFTER
    ]
    make_sheet(
        "00_stage5_revision1_contact_sheet.png",
        "MERIDIAN NEXUS | STAGE 5 REVISION 1 | MASTER CONTACT SHEET",
        master,
        columns=4,
        cell_width=width,
        notes=(
            "13 review renders: 4 elemental close-ups, 2 group views, 3 armillary views, "
            "1 mount integration, 3 monument views. Before/after plate: 14_before_after_orb_revision.png."
        ),
    )
    elements = [
        (os.path.join(RENDER_DIR, "01_element_fire.png"), "ELEMENT | FIRE"),
        (os.path.join(RENDER_DIR, "02_element_frost.png"), "ELEMENT | FROST"),
        (os.path.join(RENDER_DIR, "03_element_nature.png"), "ELEMENT | NATURE"),
        (os.path.join(RENDER_DIR, "04_element_arcane.png"), "ELEMENT | ARCANE"),
        (os.path.join(RENDER_DIR, "05_elements_group_south_east.png"), "ELEMENTS | SOUTH-EAST GROUP"),
        (os.path.join(RENDER_DIR, "06_elements_group_north_west.png"), "ELEMENTS | NORTH-WEST GROUP"),
    ]
    make_sheet(
        "01_elements_contact_sheet.png",
        "MERIDIAN NEXUS | STAGE 5 REVISION 1 | CONTAINED ELEMENTAL BODIES",
        elements,
        columns=3,
        cell_width=width,
        notes=(
            "One family: 0.380 m glass shell, luminous core and radiating element-specific forms. "
            "Static emission inside the approved mounts; no particles or post effects."
        ),
    )
    armillary = [
        (os.path.join(RENDER_DIR, "07_armillary_three_quarter.png"), "ARMILLARY | THREE-QUARTER"),
        (os.path.join(RENDER_DIR, "08_armillary_front.png"), "ARMILLARY | FRONT"),
        (os.path.join(RENDER_DIR, "09_armillary_rear.png"), "ARMILLARY | REAR"),
        (os.path.join(RENDER_DIR, "10_armillary_mechanical_detail.png"), "ARMILLARY | MOUNT INTEGRATION"),
        (os.path.join(RENDER_DIR, "11_monument_front.png"), "MONUMENT | FRONT"),
        (os.path.join(RENDER_DIR, "12_monument_three_quarter.png"), "MONUMENT | THREE-QUARTER"),
        (os.path.join(RENDER_DIR, "13_hall_context.png"), "MONUMENT | HALL CONTEXT"),
    ]
    make_sheet(
        "02_armillary_monument_contact_sheet.png",
        "MERIDIAN NEXUS | STAGE 5 REVISION 1 | ARMILLARY AND MONUMENT",
        armillary,
        columns=4,
        cell_width=width,
        notes="Approved monument, rings, bearings and mounts preserved; only the four bodies were replaced.",
    )
    print("COMPARISON_READY", comparison, flush=True)


if __name__ == "__main__":
    main()
