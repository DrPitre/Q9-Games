"""Run all scripted moves with the same host interpreters used by the game tests."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from install import demo_plan

build = root / 'build'
for name, game, ending in (
    ('agi', 'bayou', ''),
    ('agi', 'dept', ''),
    ('zmachine', 'beacon', 'Beacon restored in 4 moves.'),
    ('zmachine', 'raakatu', 'Coin taken.'),
):
    run = subprocess.run([build/(name+'-host'), '--demo', game], cwd=build/'DD',
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'),
                         timeout=10, check=True)
    assert ending in run.stdout, (game, run.stdout)
    print('PASS', game)

paths = [p for p, _ in demo_plan()]
assert len(paths) == len(set(paths))
assert {'CMDS/agi', 'CMDS/zmachine', 'CMDS/q9demo', 'GAMES/dept.agi',
        'GAMES/bayou.agi', 'GAMES/beacon.z3', 'GAMES/raakatu.z3'} <= set(paths)
print('PASS demo install plan')
