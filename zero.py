"""Stage the selected games for an ARM32 Q9 /dd volume."""
import os
import sys
from pathlib import Path

from game_package import package, GAME_COMMANDS
from paramblock_games import commands, osroot, root

sys.path.insert(0, str(osroot/'kernel/ports/arm32'))
sys.path.insert(0, str(osroot/'tools/image/common'))
from program_builder import ProgramBuilder
from distribution import stage


def main():
    out = root/'build/zero'
    tools = Path(os.getenv('Q9_TOOLS_ROOT', osroot.parent/'Q9-Tools')).resolve()
    builder = ProgramBuilder(out, tools)
    files = dict(package(GAME_COMMANDS))

    def compile_game(name, sources, extra=()):
        # The pinned engines predate GCC's signedness and unused checks.
        flags = ['-fwrapv', '-Wno-sign-compare', '-Wno-unused-parameter']
        if name == 'kalah':
            flags.extend(['-Wno-char-subscripts', '-Wno-unused-variable'])
        if name == 'agi':
            flags.extend(['-Wno-implicit-fallthrough', '-Wno-type-limits',
                          '-Wno-unused-but-set-variable', '-Wno-unused-variable'])
        files['CMDS/'+name] = builder.build(name, sources, [*extra, *flags])

    commands(out, compile_game)
    stage(out/'DD', files, link=True)
    print('Staged', len(files), 'files in', out/'DD')


if __name__ == '__main__':
    main()
