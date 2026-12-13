"""Check the shared game launcher without requiring any game resources."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game_scripts import allgames


files = [('SYS/motd', None)] + [(f'GAMES/title{i}.agi', None) for i in range(16)]
files += [('GAMES/beacon.z3', None), ('GAMES/raakatu.z3', None)]
for wildcard in (True, False):
    script = allgames(files, wildcard=wildcard)
    assert b'\n' not in script and script.endswith(b'window /w1 select\r')
    lines = script.decode('ascii').splitlines()
    assert ('load -d /dd/SYS/gamewins' in lines) == (not wildcard)
    assert len([line for line in lines if line.endswith(' &')]) == 18
    for unit, (name, _) in enumerate(files[1:], 2):
        command = 'agi' if unit < 18 else 'zmachine'
        device = '/w' if wildcard and unit > 7 else f'/w{unit}'
        assert f'{command} {Path(name).stem} <>>>{device} &' in lines
        assert f'window /w{unit} title {Path(name).stem}' in lines
    assert ('iniz -k w' if wildcard else 'iniz -k w20') in lines
    assert 'window /w20 title Controls' in lines

assert b'gamewins' not in allgames(files[-2:], wildcard=False)
try:
    allgames(files + [('GAMES/extra.agi', None)])
except ValueError:
    pass
else:
    raise AssertionError('Accepted more titles than fit in the overview')
print('PASS game launchers, control windows and collection limits')
