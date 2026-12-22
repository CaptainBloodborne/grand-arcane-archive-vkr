"""Validate matched poses and assemble Stage 6.1 review plates with Pillow."""
import json
from pathlib import Path

import sys
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

COMPACT = '--compact' in sys.argv
OUT = Path(__file__).resolve().parents[1] / 'docs/reviews/environment/stage6_1'
if COMPACT:
    OUT /= 'final'
SHEETS = OUT / 'contact_sheets'
SUPPORTS = ['support_arcane', 'support_nature']
HALL = ['hall', 'basement', 'layout']
ELEMENTS = ['element_fire', 'element_frost', 'element_arcane', 'element_nature']
LABELS = {'before': 'Stage 6  /  before', 'editor': '6.1  /  editor world', 'runtime': '6.1  /  runtime'}
FONT = ImageFont.truetype('DejaVuSans-Bold.ttf', 24)


def compose():
    frames = {}
    poses = {}
    for name in ['capture', 'editor_capture']:
        report = json.loads((OUT / f'qa/{name}.json').read_text())
        for row in report['records']:
            mode, view = row['mode'], row['view']
            if (mode == 'editor') != (name == 'editor_capture') or (mode, view) in frames:
                raise ValueError(f'Unexpected source or duplicate: {mode} {view}')
            pose = {k: v for k, v in row.items() if k not in ('mode', 'file')}
            if poses.setdefault(view, pose) != pose:
                raise ValueError(f'Unmatched camera: {view}')
            frames[mode, view] = OUT / row['file']

    SHEETS.mkdir(parents=True, exist_ok=True)

    def plate(name, cells, columns=2):
        sheet = Image.new('RGB', (16 + 1296 * columns, 16 + 780 * (len(cells) // columns)), '#111923')
        draw = ImageDraw.Draw(sheet)
        for i, key in enumerate(cells):
            mode, view = key
            x, y = 16 + 1296 * (i % 2), 16 + 780 * (i // 2)
            label = f"{LABELS[mode]}    /    {view.replace('_', ' ').title()}"
            draw.text((x, y), label, '#dfc18a', FONT)
            with Image.open(frames[key]) as image:
                if image.size != (1920, 1080):
                    raise ValueError(f'Wrong size: {frames[key]}')
                sheet.paste(image.resize((1280, 720), Image.Resampling.LANCZOS), (x, y + 44))
        sheet.save(SHEETS / f'{name}.png')

    if COMPACT:
        LABELS.update(before='6.1  /  previous', runtime='6.1  /  compact', editor='6.1  /  compact editor')
        mounts = ['mount_' + e for e in ('fire', 'frost', 'nature', 'arcane')]
        views = ['front', 'rear', 'three_quarter', 'profile', 'player_west', 'player_east']
        plate('mounts', [('runtime', v) for v in mounts])
        plate('before_after', [(m, v) for v in views for m in ('before', 'runtime')])
        plate('editor_vs_runtime', [(m, v) for v in mounts + ['front', 'monument_5m'] for m in ('editor', 'runtime')])
        errors = {}
        for view in views + mounts + ['monument_3m', 'monument_5m', 'monument_10m']:
            with Image.open(frames['editor', view]) as a, Image.open(frames['runtime', view]) as b:
                diff = ImageChops.difference(a.convert('RGB'), b.convert('RGB'))
                errors[view] = ImageStat.Stat(diff).mean
        (OUT / 'qa/editor_runtime_mean_absolute_rgb.json').write_text(json.dumps(errors, indent=2) + '\n')
    else:
        plate('supports_before_after', [(m, v) for v in SUPPORTS for m in ('before', 'runtime')])
        plate('elements', [('runtime', v) for v in ELEMENTS])
        plate('editor_vs_runtime', [(m, v) for v in HALL + SUPPORTS for m in ('editor', 'runtime')])
    print(f'STAGE 6.1 SHEETS PASS: {len(frames)} frames, {len(poses)} poses')


if __name__ == '__main__':
    compose()
