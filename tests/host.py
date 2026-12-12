"""Run in an isolated save directory with an optional local Raaka-Tu checkout."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
if not (root/'build/DD/GAMES/beacon.z3').exists():
    raise SystemExit('Build the default SD package first with python3 build.py')
exe = root/'build/zmachine-host'
os.environ['UBSAN_OPTIONS'] = 'halt_on_error=1'


def play(commands, story=None, expected=0):
    p = subprocess.run([exe] + ([story] if story else []), input=commands,
                       text=True, cwd=work, timeout=20, capture_output=True)
    assert p.returncode == expected, (p.returncode, p.stderr)
    return p.stdout if not expected else p.stderr


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work/'GAMES').symlink_to(root/'build/DD/GAMES',target_is_directory=True)
    assert 'No matching save' in play('restore\n#quit\n')
    assert 'Tower' in play('#status\nDOWN\nsave\n#quit\n')
    solved = play('restore\ntake fuse\nup\nfix lamp\n',root/'build/DD/GAMES/beacon.z3')
    assert 'Beacon restored in' in solved
    save, = work.glob('*.sav')
    save.write_bytes(save.read_bytes()[:-1])
    assert 'No matching save' in play('restore\n#quit\n')
    bad = work/'invalid.z3'
    for data in (bytes(8), bytes([5])+bytes(100), bytes([3])+bytes(100)):
        bad.write_bytes(data)
        assert 'zmachine:' in play('', bad, 1)
    print('PASS Beacon, save/restore, truncated save and invalid headers')
    if 'RAAKATU_ROOT' in os.environ:
        src = Path(os.environ['RAAKATU_ROOT']).resolve()
        story = root/'build/DD/GAMES/raakatu.z3'
        moves = (src/'full_playthrough.txt').read_text().split('Full command list\n')[1].splitlines()[2:]
        assert len(moves) == 100
        transcript = play('\n'.join(moves)+'\n', story)
        assert 'your score is 50.' in transcript.lower()
        result = play('north\nsave\nsouth\nrestore\nlook\nrestart\nscore\n',story)
        assert result.count('dense damp dark jungle') >= 2 and result.count('RAAKA-TU') == 2
        print('PASS Raaka-Tu, 100 moves, 50/50, save/restore and restart')
