"""Build both interpreters from the same pinned inputs for the 32-bit distributions."""
import os
from pathlib import Path
root=Path(__file__).resolve().parent
osroot=Path(os.getenv('Q9_OS_ROOT',root.parent/'Q9-OS')).resolve()
from interpreters.agi.upstream import prepare
def commands(out,build):
    from games.kalah.upstream import prepare as kalah
    build('kalah',[root/'games/kalah/q9.c'],[*kalah(out),'-DKALAH_Q9'])
    build('zmachine',[root/'interpreters/zmachine/zmachine.c'])
    src,files=prepare(root/'build')
    files.extend([root/'interpreters/agi'/name for name in ['platform.c','resources.c','synth.c']])
    build('agi',files,['-I'+str(src),'-I'+str(osroot/'driver/video/common'),
          '-include',str(root/'interpreters/agi/compat.h')])
