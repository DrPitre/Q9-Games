"""Build the pinned engine and play one round of each variant."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, 'build.py', '--kalah', '--host', '--sanitize'],
               cwd=root, check=True)
for game, move in [('k', '3'), ('p', '1')]:
    result = subprocess.run([root/'build/kalah-host'], text=True, timeout=10,
                            input=f'{game}\ninvalid\n2\n1\n1\n-1\n-1\nq\n',
                            capture_output=True, check=True)
    assert not result.stderr, result.stderr
    assert 'Enter a number' in result.stdout and 'My Move' in result.stdout
    assert f'is: {move}.' in result.stdout, result.stdout
    assert result.stdout.count("or 'q' to quit") == 2
    print('PASS', game, 'computer move', move)
subprocess.run([root/'build/kalah-host'], input=b'', stdout=subprocess.DEVNULL,
               timeout=5, check=True)
