"""Build from the pinned NitrOS-9 tree. Only finished packages go to disk."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile

from agipack import SLOTS, bundle, coco_resources

PIN = json.loads(Path(__file__).with_suffix('.json').read_text())
GAMES = PIN['games']


def inputs(names):
    directories = {GAMES[name]['path']: name for name in names}
    resources = {name: {} for name in names}
    revision = PIN['revision']
    checkout = os.getenv('NITROS9_GAMES_ROOT')
    if checkout:
        data = subprocess.check_output(['git', '-C', checkout, 'archive', revision, *directories])
    else:
        url = f"https://codeload.github.com/{PIN['repository']}/tar.gz/{revision}"
        data = subprocess.check_output(['curl', '-fsSL', '--retry', '2', url])
    with tarfile.open(fileobj=io.BytesIO(data), mode='r|*') as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            path = entry.name if checkout else entry.name.partition('/')[2]
            directory, _, filename = path.rpartition('/')
            name = directories.get(directory)
            key = filename.lower()
            if name and key in SLOTS:
                if key in resources[name] or entry.size > 0x110000:
                    raise ValueError(f'{name}: invalid resource {filename}')
                resources[name][key] = archive.extractfile(entry).read()
    return resources


def stage(names):
    from stories import GAMES as output
    output.mkdir(parents=True, exist_ok=True)
    for name, files in inputs(names).items():
        data = bundle(coco_resources(files))
        if hashlib.sha256(data).hexdigest() != GAMES[name]['sha256']:
            raise ValueError(f'{name}: pinned package checksum mismatch')
        dest = output / (name + '.agi')
        dest.write_bytes(data)
        print(dest, len(data))
