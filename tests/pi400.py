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
    assert 'SYS/startup' not in index
    assert {'startup', 'q9boot', 'q9pi400.img', 'CMDS/games', 'CMDS/wlayer',
            'CMDS/play', 'CMDS/q9demo', 'CMDS/zmachine', 'CMDS/agi',
            'GAMES/beacon.z3', 'GAMES/raakatu.z3', 'GAMES/dept.agi', 'GAMES/bayou.agi'} <= index.keys()
    for path, digest in index.items():
        assert hashlib.sha256(archive.read(path)).hexdigest() == digest, path
    assert (b'echo cgfx ' in archive.read('CMDS/games')) == ('CMDS/cgfx' in index)
    if 'CMDS/cgfx' in index:
        module = archive.read('CMDS/cgfx')
        assert crc24(module) == CRC_RESIDUE
        assert module == (build/'DD/CMDS/cgfx').read_bytes()
        assert not any(path.endswith(('.a', '.h', '.o')) for path in index)
    assert ('CMDS/walk' in index) == ('SYS/walk.ike' in index) == (b'echo walk ' in archive.read('CMDS/games'))
    if 'CMDS/walk' in index:
        from games.walk.upstream import HASHES
        assert index['SYS/walk.ike'] == HASHES['sys/walk.ike']
        assert crc24(archive.read('CMDS/walk')) == CRC_RESIDUE
        assert len(archive.read('SYS/walk.ike')) == 32*(2+512)
    script = archive.read('CMDS/allgames')
    assert script.endswith(b'\r') and b'\n' not in script
    assert {'CMDS/iniz', 'CMDS/deiniz'} <= index.keys()
    assert script.startswith(b'iniz -k w20\r')
    jobs = re.findall(rb'(agi|zmachine) (\w+) <>>>/w(\d+) &\r', script)
    for cmd, name, unit in jobs:
        assert script.index(cmd+b' '+name+b' <>>>/w'+unit+b' &') < script.index(b'window /w'+unit+b' title ')
    assert [int(unit) for _, _, unit in jobs] == list(range(2,20))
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
