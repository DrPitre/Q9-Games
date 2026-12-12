"""Pin sources in Git and stage a single copy of each selected story."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
GAMES = ROOT/'build/DD/GAMES'
MANIFEST = json.loads((ROOT/'games/manifest.json').read_text())
LIMIT = 128 * 1024
DEFAULT = ['beacon', 'raakatu']


def fetch(url):
    print('Fetching', url)
    with urlopen(url, timeout=30) as response:
        return response.read(LIMIT + 1)


def pinned(name):
    spec = MANIFEST[name]
    rev, path = spec['revision'], spec['path']
    checkout = os.getenv(name.upper() + '_ROOT')
    if checkout:
        data = subprocess.check_output(['git', '-C', checkout, 'show', f'{rev}:{path}'])
    else:
        data = fetch(f"https://raw.githubusercontent.com/{spec['repository']}/{rev}/{path}")
    if hashlib.sha256(data).hexdigest() != spec['sha256']:
        raise ValueError(f'{name}: SHA-256 mismatch')
    return data


def catalog():
    result = {}
    for url, name, _ in csv.reader(pinned('infocom').decode('ascii').splitlines()):
        if not re.fullmatch(r'[a-z0-9_-]{1,24}\.z3', name):
            raise ValueError('Invalid catalog filename')
        match = re.fullmatch(r'https://eblong.com/infocom/gamefiles/[a-z0-9]+-r(\d+)-s(\d{6})\.z3',url)
        if not match or name[:-3] in result:
            raise ValueError(f'Invalid catalog entry {name}')
        result[name[:-3]] = (url, int(match[1]), match[2].encode())
    if set(result) != MANIFEST['infocom']['stories'].keys():
        raise ValueError('Catalog does not match pinned story list')
    return result


def validate(name, data, release=None):
    if not 64 <= len(data) <= LIMIT or data[0] != 3:
        raise ValueError(f'{name}: invalid version 3 story')
    end = int.from_bytes(data[26:28], 'big') * 2
    if end and (end > len(data) or sum(data[64:end]) % 65536 != int.from_bytes(data[28:30], 'big')):
        raise ValueError(f'{name}: invalid story checksum')
    expected = MANIFEST['infocom']['stories'].get(name)
    if name == 'raakatu':
        expected = MANIFEST[name]['sha256']
    if expected and hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f'{name}: SHA-256 mismatch')
    if release and (int.from_bytes(data[2:4], 'big'), data[18:24]) != release:
        raise ValueError(f'{name}: release or serial number does not match the pin')


def stage(names):
    sources = catalog() if set(names) - set(DEFAULT) else {}
    unknown = set(names) - set(DEFAULT) - sources.keys()
    if unknown:
        raise ValueError('Unknown stories: ' + ', '.join(sorted(unknown)))
    selected = {}
    for name in dict.fromkeys(names):
        dest = GAMES/(name+'.z3')
        release = None
        if name == 'beacon':
            compiler = os.getenv('INFORM6') or shutil.which('inform6') or shutil.which('inform')
            if not compiler:
                raise ValueError('Set INFORM6 to an Inform 6 compiler or select --games raakatu')
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp)/dest.name
                subprocess.run([compiler,'-v3',ROOT/'games'/MANIFEST[name]['inform'],output],check=True)
                data = output.read_bytes()
        elif name == 'raakatu':
            data = pinned(name)
        else:
            url, version, serial = sources[name]
            release = (version, serial)
            local = os.getenv('INFOCOM_STORY_DIR')
            data = (Path(local)/dest.name).read_bytes() if local else fetch(url)
        validate(name, data, release)
        selected[dest.name] = data

    # Validate every source before replacing the previously built selection.
    GAMES.mkdir(parents=True, exist_ok=True)
    index = GAMES.parents[1]/'stories.json'
    previous = json.loads(index.read_text()) if index.exists() else {}
    for filename in previous.keys() - selected.keys():
        if re.fullmatch(r'[a-z0-9_-]{1,24}\.z3', filename):
            old = GAMES/filename
            if old.is_file() and hashlib.sha256(old.read_bytes()).hexdigest() == previous[filename]:
                old.unlink()
    result = {}
    for filename, data in selected.items():
        (GAMES/filename).write_bytes(data)
        result[filename] = hashlib.sha256(data).hexdigest()
    index.write_text(json.dumps(result, indent=2)+'\n')
    return result
