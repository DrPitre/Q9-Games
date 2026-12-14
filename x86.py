"""Build both interpreters from the same pinned inputs for the PC distribution."""
import os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
osroot=Path(os.getenv('Q9_OS_ROOT',root.parent/'Q9-OS')).resolve()
sys.path.insert(0,str(osroot/'tools/image/x86'))
from private_program import build
from interpreters.agi.upstream import prepare
def commands(out,dest):
    from games.kalah.upstream import prepare as kalah
    build('kalah',[root/'games/kalah/q9.c'],out,dest,[*kalah(out),'-DKALAH_Q9'])
    build('zmachine',[root/'interpreters/zmachine/zmachine.c'],out,dest)
    src,files=prepare(root/'build')
    files.extend([root/'interpreters/agi'/name for name in ['platform.c','resources.c','synth.c']])
    build('agi',files,out,dest,['-I'+str(src),'-I'+str(osroot/'driver/video/common'),
          '-include',str(root/'interpreters/agi/compat.h'),'-Wno-deprecated-non-prototype'])
if __name__=='__main__':
    commands(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
