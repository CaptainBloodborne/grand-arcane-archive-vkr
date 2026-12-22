"""Run from project root, before import. Check literal dependencies, not computed paths."""
from pathlib import Path
import re
import subprocess

paths = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')[:-1]
available = set(paths) | set(Path('local-assets.txt').read_text().splitlines())
seen, ids, classes, sources, errors = {}, {}, {}, {}, []


def register(table, key, path):
    if table.setdefault(key, path) != path:
        errors.append(f'{key}: {table[key]} conflicts with {path}')


for name in paths:
    register(seen, name.casefold(), name)
    p = Path(name)
    with p.open('rb') as stream:
        if stream.read(42).startswith(b'version https://git-lfs.github.com/spec/'):
            errors.append(f'LFS pointer: {name}')
    if name.startswith(('archive/', 'assets/source/', 'docs/')):
        continue
    if p.suffix not in ('.gd', '.tscn', '.tres', '.uid', '.import', '.gdshader', '.gdshaderinc', '.godot'):
        continue
    text = p.read_text()
    header = text.split('[deps]')[0] if p.suffix == '.import' else text.split('\n')[0]
    if p.suffix in ('.uid', '.tscn', '.tres', '.import'):
        for uid in re.findall(r'uid://\w+', header):
            register(ids, uid, name.removesuffix('.uid').removesuffix('.import'))
    if p.suffix == '.gd':
        for cls in re.findall(r'^class_name\s+(\w+)', text, re.M):
            register(classes, cls, name)
    if not name.startswith(('addons/', 'tools/', 'tests/')):
        sources[name] = text

for name, text in sources.items():
    if name.endswith('.import'):
        text = '\n'.join(line for line in text.splitlines() if line.startswith('source_file='))
    for ref in re.findall(r'["\']((?:uid|res)://[^"\'\n]+)["\']', text):
        target = ids.get(ref, ref.removeprefix('res://'))
        if '%' in target or target.endswith('/'):
            continue
        if not name.startswith('staging/') and target.startswith(('staging/', 'tools/', 'tests/', 'archive/', 'assets/source/', 'docs/')):
            errors.append(f'{name}: forbidden {target}')
        if not Path(target).is_file():
            errors.append(f'{name}: missing {target}')
        elif target not in available:
            errors.append(f'{name}: untracked and not in local-assets.txt: {target}')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'PATHS PASS: {len(ids)} UIDs, {len(classes)} global classes')
