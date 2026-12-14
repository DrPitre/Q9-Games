"""Run AGI games from both AGI directory and bundle layouts, including failure cases."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from agipack import bundle, coco_resources
from games.bayou.demo import resources
from install import plan

expected = 'AGI frames=130 x=114 score=1 checksum=1823351106'


def play(path, error=None, expected=expected):
    p = subprocess.run([root/'build/agi-host', '--test', path],
                       capture_output=True, timeout=10, text=True,
                       env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
    if error:
        assert p.returncode == 1 and error in p.stderr, (p.returncode, p.stderr)
    else:
        assert p.returncode == 0 and p.stdout.strip() == expected, (p.stdout, p.stderr)


# CoCo headers repeat the resource length. Rebuild offsets across directories
# and retain aliases without duplicating resources.
first = b'\x12\x34\x00\x03\x00\x03\x00abc'
second = b'\x12\x34\x00\x02\x00\x02\x00xy'
zero = bytes(3)
source = {'logdir': zero + b'\xff'*3, 'viewdir': len(first).to_bytes(3, 'big') + zero,
          'vol.0': first + second}
normalized = coco_resources(source)
assert normalized['vol.0'] == first[:5]+b'abc'+second[:5]+b'xy'
assert normalized['viewdir'] == bytes([0, 0, 8])+zero
assert source['vol.0'] == first+second and source['logdir'] == normalized['logdir']
for bad in (first[:-1], first[:5]+b'\x01\x00abc'+second, b''):
    try:
        coco_resources({**source, 'vol.0': bad})
    except ValueError:
        pass
    else:
        raise AssertionError('accepted invalid CoCo volume')

dept = root/'build/DD/GAMES/dept.agi'
play(dept, expected='AGI frames=131 x=98 score=0 checksum=2506402717')
assert plan(agi='dept')[1] == ('GAMES/dept.agi', dept.read_bytes())

with tempfile.TemporaryDirectory() as tmp:
    directory = Path(tmp)
    files = resources()
    for name, data in files.items():
        (directory/name).write_bytes(data)
    play(directory)
    package = directory/'test.agi'
    package.write_bytes(bundle(files))
    play(package)
    targets = plan(agi='bayou')
    assert [n for n, _ in targets] == ['CMDS/agi', 'GAMES/bayou.agi']
    assert targets[1][1] == package.read_bytes()
    for name in ('../bad', 'a'*25, 'demo.cmd'):
        try:
            plan(agi=name)
        except ValueError:
            pass
        else:
            raise AssertionError(name)
    package.write_bytes(package.read_bytes()[:-1])
    play(package, 'Invalid game length')
    (directory/'vol.0').write_bytes(b'\x12\x34')
    play(directory, 'Invalid volume offset')
    for invalid in ({'logdir':b'xx'}, {'vol.0':b'bad'}, {'words.tok':b''}):
        try:
            bundle({**files, **invalid})
        except ValueError:
            pass
        else:
            raise AssertionError(invalid)
print('PASS AGI v2, LOOK, arrow input, animation, scoring, bundle, directory and invalid files')
