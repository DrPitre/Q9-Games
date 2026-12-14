"""Verify the combined SD bundle and run each Sierra title for 130 cycles."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from games.coco import lzw, picture
from games.sierra import GAMES
from install import CRC_RESIDUE, crc24, plan

# Little-endian 9-bit clear, A, B, AB, end. No game bytes in the fixtures.
codes = [256, 65, 66, 258, 257]
stream = sum(c << (i*9) for i, c in enumerate(codes)).to_bytes(6, 'little')
assert lzw(stream, 4) == b'ABAB'
assert picture(bytes.fromhex('f0 3f 24 ff'), 5) == bytes.fromhex('f0 03 f2 04 ff')
for fn, data, n in [(lzw, stream, 3), (lzw, stream[:2], 5), (picture, b'\xf0', 2)]:
    try:
        fn(data, n)
    except ValueError:
        continue
    raise AssertionError('Accepted malformed input')

build = root/'build'
index = json.loads((build/'pi400-sierra.json').read_text())
with ZipFile(build/'pi400-sierra.zip') as archive:
    assert len(archive.namelist()) == len(index) == len(set(k.lower() for k in index))
    from wildbits import THEMES, source
    for path in index:
        if path.startswith('SCRIPTS/'):
            assert path.replace('SCRIPTS/', 'CMDS/') not in index
            assert archive.read(path).endswith(b'\r') and b'\n' not in archive.read(path)
        elif path.startswith('CMDS/'):
            assert crc24(archive.read(path)) == CRC_RESIDUE, path
    for name in THEMES:
        script = archive.read('SCRIPTS/'+name)
        assert script == source('level1/wildbits/scripts/'+name).rstrip(b'\r\n')+b'\r'
        assert 'CMDS/'+name not in index and 'SYS/'+name not in index
    assert 'SYS/startup' not in index
    assert {'startup', 'q9boot', 'q9pi400.img', 'SCRIPTS/games', 'SCRIPTS/wlayer',
            'CMDS/play', 'CMDS/q9demo', 'CMDS/zmachine', 'CMDS/agi',
            'GAMES/beacon.z3', 'GAMES/raakatu.z3', 'GAMES/dept.agi', 'GAMES/bayou.agi'} <= index.keys()
    for path, digest in index.items():
        assert hashlib.sha256(archive.read(path)).hexdigest() == digest, path
    assert (b'echo cgfx ' in archive.read('SCRIPTS/games')) == ('CMDS/cgfx' in index)
    if 'CMDS/cgfx' in index:
        module = archive.read('CMDS/cgfx')
        assert crc24(module) == CRC_RESIDUE
        assert module == (build/'DD/CMDS/cgfx').read_bytes()
        assert not any(path.endswith(('.a', '.h', '.o')) for path in index)
    assert ('CMDS/walk' in index) == ('SYS/walk.ike' in index) == (b'echo walk ' in archive.read('SCRIPTS/games'))
    if 'CMDS/walk' in index:
        from games.walk.upstream import HASHES
        assert index['SYS/walk.ike'] == HASHES['sys/walk.ike']
        assert crc24(archive.read('CMDS/walk')) == CRC_RESIDUE
        assert len(archive.read('SYS/walk.ike')) == 32*(2+512)
    assert ('CMDS/solitaire' in index) == (b'echo solitaire ' in archive.read('SCRIPTS/games'))
    if 'CMDS/solitaire' in index:
        game = archive.read('CMDS/solitaire')
        assert game == (build/'DD/CMDS/solitaire').read_bytes() and crc24(game) == CRC_RESIDUE
        assert b'Zack C. Sessions' in game and b'ColorSystems' in game and b'Begware' in game
    script = archive.read('SCRIPTS/allgames')
    assert script.endswith(b'\r') and b'\n' not in script
    assert {'CMDS/iniz', 'CMDS/deiniz'} <= index.keys()
    assert b'iniz -k w\rwindow /w20 title Controls\r' in script
    jobs = re.findall(rb'(agi|zmachine) (\w+) <>>>/w(\d*) &\r', script)
    for unit,(cmd,name,suffix) in enumerate(jobs,2):
        assert suffix == (str(unit).encode() if unit <= 7 else b'')
        assert script.index(cmd+b' '+name+b' <>>>/w'+suffix+b' &') < script.index(f'window /w{unit} title '.encode())
    assert {'GAMES/'+name.decode()+('.agi' if cmd==b'agi' else '.z3') for cmd,name,_ in jobs} == {
        p for p in index if p.startswith('GAMES/')}
    assert archive.read('startup').endswith(b'q9sh <>>>/t0 &\r')
    assert b'/dd/startup\0' in archive.read('q9boot')
    print('PASS SD archive', len(index), 'files and root startup')
for name, spec in GAMES.items():
    path, data = plan(agi=name)[1]
    assert hashlib.sha256(data).hexdigest() == index[path] == spec['sha256']
    p = subprocess.run([build/'agi-host', '--smoke', build/'DD'/path], timeout=10,
                       capture_output=True, env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
    assert not p.returncode and not p.stderr and re.search(rb'AGI frames=[1-9]\d* .*checksum=\d+', p.stdout), (name, p.stderr)
    print('PASS', name, p.stdout.splitlines()[-1].decode())
