"""Build both interpreters from the same pinned inputs for the PC distribution."""
import os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
osroot=Path(os.getenv('Q9_OS_ROOT',root.parent/'Q9-OS')).resolve()
sys.path.insert(0,str(osroot/'tools/image/x86'))
from private_program import build
import paramblock_games

def commands(out,dest):
    def compile_game(name,sources,extra=()):
        flags = ['-Wno-deprecated-non-prototype'] if name == 'agi' else []
        build(name,sources,out,dest,[*extra,*flags])
    paramblock_games.commands(out,compile_game)

if __name__=='__main__':
    commands(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
