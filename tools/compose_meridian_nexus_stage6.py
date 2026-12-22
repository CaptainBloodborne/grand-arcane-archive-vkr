"""Compose Stage 6 review sheets from capture.json. Run with Python 3 and Pillow."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/reviews/environment/stage6'
SHEETS = OUT / 'contact_sheets'
PAIRS = OUT / 'comparisons'
BG = '#111923'
GOLD = '#dfc18a'
WHITE = '#e8edf1'
TITLE = ImageFont.truetype('DejaVuSans-Bold.ttf', 32)
LABEL = ImageFont.truetype('DejaVuSans.ttf', 22)


def compose():
    report = json.loads((OUT / 'qa/capture.json').read_text())
    source = json.loads((ROOT / report['reference_manifest'].removeprefix('res://')).read_text())
    approved = {r['file']: r for r in source['records']}
    records = report['records']
    expected = {'01', '02', '03', '04', '07', '12'}
    if len({r['file'] for r in records}) != 20 or len(records) != 20 or {
        approved[r['reference']]['id'] for r in records if r['reference']
    } != expected:
        raise ValueError('Incomplete Stage 6 capture set')
    SHEETS.mkdir(parents=True, exist_ok=True)
    PAIRS.mkdir(parents=True, exist_ok=True)
    master = Image.new('RGB', (3000, 2260), BG)
    draw = ImageDraw.Draw(master)
    draw.text((30, 24), 'MERIDIAN NEXUS    /    STAGE 6     ·     GRAND HALL', GOLD, TITLE)
    draw.text((30, 74), f"Godot   /   {report['renderer']}   /   {report['adapter']}     ·     1.70 m eye height for distance series", WHITE, LABEL)
    for i, row in enumerate(records):
        file = OUT / row['file']
        with Image.open(file) as frame:
            if list(frame.size) != row['resolution']:
                raise ValueError(f'Wrong resolution: {file}')
            if row['reference']:
                ref = ROOT / row['reference']
                if hashlib.sha256(ref.read_bytes()).hexdigest() != approved[row['reference']]['sha256']:
                    raise ValueError(f'Reference hash mismatch: {ref}')
                plate = Image.new('RGB', (2460, 1330), BG)
                text = ImageDraw.Draw(plate)
                text.text((20, 12), 'MERIDIAN NEXUS    /    ' + row['label'], GOLD, TITLE)
                text.text((20, 64), 'BLENDER    /    STAGE 5 REVISION 1', WHITE, LABEL)
                text.text((1240, 64), 'GODOT    /    STAGE 6', WHITE, LABEL)
                with Image.open(ref) as original:
                    if original.size != frame.size or frame.size != (1200, 1200):
                        raise ValueError(f'Unmatched frames: {ref}, {file}')
                    plate.paste(original, (20, 110))
                plate.paste(frame, (1240, 110))
                plate.save(PAIRS / ref.name)
            # Two landscape rows, then two square rows. Never crop or stretch.
            x = 12 + 600 * (i % 5)
            y = 132 + 400 * (i // 5) if i < 10 else 948 + 670 * ((i - 10) // 5)
            frame.thumbnail((576, 576), Image.Resampling.LANCZOS)
            master.paste(frame, (x, y))
            draw.text((x, y + frame.height + 10), row['label'], WHITE, LABEL)
    master.save(SHEETS / 'master.png')
    print(f'STAGE 6 SHEETS PASS: {SHEETS / "master.png"}, 6 plates in {PAIRS}')


if __name__ == '__main__':
    compose()
