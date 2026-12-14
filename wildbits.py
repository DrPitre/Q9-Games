"""Read the WildBits color procedures and standard fonts from one pinned tree."""
import os
from pathlib import Path
import subprocess

REVISION = 'bac9811b4e937f130d8aa30a2b8e453a3dcdc8fb'
THEMES = ('booberry', 'captainkangaroo', 'countchocula', 'dragonfire',
          'foenixrising', 'frankenberry', 'fruitbrute', 'mrgreenjeans', 'yellowbrickroad')


def source(path):
    default = Path(__file__).resolve().parents[2]/'coco-shelf/nitros9'
    repo = Path(os.getenv('NITROS9_ROOT', default))
    if not (repo/'.git').exists():
        raise SystemExit('Set NITROS9_ROOT to your nitros9 checkout')
    return subprocess.check_output(['git', '-C', repo, 'show', REVISION+':'+path])


def themes():
    for name in THEMES:
        line = source('level1/wildbits/scripts/'+name).rstrip(b'\r\n')
        if not line.startswith(b'display ') or len(line.splitlines()) != 1:
            raise ValueError('Unexpected WildBits procedure '+name)
        yield 'SCRIPTS/'+name, line+b'\r'
